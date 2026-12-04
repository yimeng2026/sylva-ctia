"""
CTIA access control + tamper-evident audit log (standard library only).

Design goals:
- RBAC: least-privilege roles for an institutional compliance product.
- Audit log: append-only, HASH-CHAINED (each entry commits to the previous one),
  so any edit/deletion/reorder of history is detectable. This reuses the
  lineage integrity idea proven in FLORA (TOE/Contracts.lean: append-only,
  no-self-loop, monotonic size) but as a runtime artifact, not a paper claim.

This is a *demonstration-grade* implementation of the control patterns, not a
production auth system: it stores salted SHA-256 password hashes (no external
KMS), uses in-memory sessions with a secret token, and is intentionally auditable
and testable. For real deployments, front with the institution's IdP/SSO.
"""
import json, os, hashlib, secrets, time, threading, hmac

ROLES = {
    # role: set of allowed actions
    "viewer":   {"trials.read", "trials.triage", "audit.verify"},
    "reviewer": {"trials.read", "trials.triage", "trials.adjudicate",
                 "trials.export", "audit.verify"},
    "auditor":  {"trials.read", "trials.triage", "audit.verify",
                 "audit.export", "config.read"},
    "admin":    {"trials.read", "trials.triage", "trials.adjudicate",
                 "trials.export", "audit.verify", "audit.export",
                 "config.read", "config.write", "user.manage"},
}

_LOCK = threading.Lock()


def _hashpw(pw: str, salt: str) -> str:
    return hashlib.sha256((salt + "::" + pw).encode("utf-8")).hexdigest()


class AuditLog:
    """Hash-chained, append-only JSONL audit log."""
    def __init__(self, path: str):
        self.path = path
        self.last_hash = "GENESIS"
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        rec = json.loads(line)
                        self.last_hash = rec.get("entry_hash", self.last_hash)

    def append(self, actor: str, action: str, detail: dict) -> dict:
        with _LOCK:
            rec = {
                "seq": self._count() + 1,
                "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "actor": actor,
                "action": action,
                "detail": detail,
                "prev_hash": self.last_hash,
            }
            payload = json.dumps(rec, sort_keys=True, ensure_ascii=False)
            rec["entry_hash"] = hashlib.sha256(
                (self.last_hash + "|" + payload).encode("utf-8")).hexdigest()
            self.last_hash = rec["entry_hash"]
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            return rec

    def _count(self):
        if not os.path.exists(self.path):
            return 0
        with open(self.path, "r", encoding="utf-8") as f:
            return sum(1 for ln in f if ln.strip())

    def verify(self):
        """Recompute the chain; return (ok, first_bad_seq, reason)."""
        prev = "GENESIS"
        if not os.path.exists(self.path):
            return True, None, "empty"
        with open(self.path, "r", encoding="utf-8") as f:
            for ln in f:
                ln = ln.strip()
                if not ln:
                    continue
                rec = json.loads(ln)
                stored = rec.pop("entry_hash", None)
                payload = json.dumps(rec, sort_keys=True, ensure_ascii=False)
                recomputed = hashlib.sha256(
                    (prev + "|" + payload).encode("utf-8")).hexdigest()
                if rec.get("prev_hash") != prev:
                    return False, rec.get("seq"), "broken_link"
                if stored != recomputed:
                    return False, rec.get("seq"), "tampered_content"
                prev = stored
        return True, None, "intact"


class AccessControl:
    def __init__(self, users_path: str, audit_path: str, secret_path: str = None):
        self.users_path = users_path
        self.audit = AuditLog(audit_path)
        self._sessions = {}  # token -> {user, role, exp}
        self.secret = self._load_secret(secret_path or users_path + ".secret")
        if not os.path.exists(users_path):
            self._save({})

    def _load_secret(self, path):
        if os.path.exists(path):
            return open(path, "r", encoding="utf-8").read().strip()
        s = secrets.token_hex(32)
        with open(path, "w", encoding="utf-8") as f:
            f.write(s)
        return s

    def _load(self):
        return json.load(open(self.users_path, "r", encoding="utf-8"))

    def _save(self, d):
        json.dump(d, open(self.users_path, "w", encoding="utf-8"),
                  indent=2, ensure_ascii=False)

    def create_user(self, actor, username, password, role):
        if role not in ROLES:
            return False, "bad_role"
        with _LOCK:
            db = self._load()
            if username in db:
                return False, "exists"
            salt = secrets.token_hex(16)
            db[username] = {"salt": salt, "pw": _hashpw(password, salt),
                            "role": role, "created": time.time()}
            self._save(db)
        self.audit.append(actor, "user.create", {"target": username, "role": role})
        return True, "ok"

    def login(self, username, password):
        db = self._load()
        u = db.get(username)
        if not u or not hmac.compare_digest(_hashpw(password, u["salt"]), u["pw"]):
            self.audit.append(username, "auth.fail", {"reason": "bad_credentials"})
            return None
        token = secrets.token_urlsafe(32)
        with _LOCK:
            self._sessions[token] = {"user": username, "role": u["role"],
                                     "exp": time.time() + 8 * 3600}
        self.audit.append(username, "auth.login", {"role": u["role"]})
        return token

    def whoami(self, token):
        s = self._sessions.get(token or "")
        if not s or s["exp"] < time.time():
            return None
        return s

    def authorize(self, token, action):
        s = self.whoami(token)
        if not s:
            return False, s, "unauthenticated"
        if action not in ROLES.get(s["role"], set()):
            self.audit.append(s["user"], "authz.deny", {"action": action, "role": s["role"]})
            return False, s, "forbidden"
        return True, s, "ok"
