import sys, os, json, tempfile
sys.path.insert(0, r'D:\CTIA')
from modules.access import AccessControl, ROLES

d = tempfile.mkdtemp()
users = os.path.join(d, 'users.json'); audit = os.path.join(d, 'audit.jsonl')
ac = AccessControl(users, audit)

ok = True
def chk(name, cond):
    global ok
    print(('PASS' if cond else 'FAIL'), name); ok = ok and cond

# bootstrap admin directly
ac.create_user('SYSTEM', 'admin', 'Admin#123', 'admin')
tok_admin = ac.login('admin', 'Admin#123')
chk('admin login', tok_admin is not None)

# admin creates viewer + reviewer
ac.create_user('admin', 'viewer1', 'View#123', 'viewer')
ac.create_user('admin', 'reviewer1', 'Rev#123', 'reviewer')
tok_v = ac.login('viewer1', 'View#123'); tok_r = ac.login('reviewer1', 'Rev#123')
chk('viewer login', tok_v); chk('reviewer login', tok_r)

# RBAC decisions
chk('viewer CAN read', ac.authorize(tok_v, 'trials.read')[0])
chk('viewer CANNOT adjudicate', ac.authorize(tok_v, 'trials.adjudicate')[0] == False)
chk('reviewer CAN adjudicate', ac.authorize(tok_r, 'trials.adjudicate')[0])
chk('reviewer CANNOT user.manage', ac.authorize(tok_r, 'user.manage')[0] == False)
chk('admin CAN user.manage', ac.authorize(tok_admin, 'user.manage')[0])
chk('bad token denied', ac.authorize('nope', 'trials.read')[0] == False)

# wrong password
chk('wrong password rejected', ac.login('viewer1', 'WRONG') is None)

# audit chain intact
good, seq, why = ac.audit.verify()
chk('audit chain intact', good and why in ('intact', 'empty'))
n_before = ac.audit._count()

# simulate tamper: change one field in the middle of the log
lines = open(audit, 'r', encoding='utf-8').read().splitlines()
if len(lines) >= 3:
    rec = json.loads(lines[1]); rec['action'] = 'TAMPERED'; rec.pop('entry_hash')
    # rewrite line1 without recompute (attack) -> keep its stored hash mismatched
    lines2 = open(audit, 'r', encoding='utf-8').read().splitlines()
    r1 = json.loads(lines2[1]); oldh = r1['entry_hash']; r1['action'] = 'TAMPERED'
    lines2[1] = json.dumps(r1, ensure_ascii=False)  # same entry_hash but changed content
    open(audit, 'w', encoding='utf-8').write("\n".join(lines2) + "\n")
    good2, seq2, why2 = ac.audit.verify()
    chk('TAMPER DETECTED', (good2 == False) and why2 in ('tampered_content', 'broken_link'))
    print('   tamper result:', good2, 'seq', seq2, why2)

# append-only: log captured login/create/deny/fail events
chk('append-only recorded events', n_before >= 8)
print('\nROLES:', list(ROLES))
print('\nALL', 'PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)
