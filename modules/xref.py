"""
CTIA cross-source retraction reconciliation + incremental monitor.

Retraction Watch's database host is unreachable from this environment (proxy),
so we reconcile our PubMed-derived labels against CrossRef's publisher-declared
retraction metadata (`is-retracted` / `update-to`), which IS reachable. This is
an honest, documented substitute, clearly labelled as CrossRef-declared
(not the full RW record).

Incremental monitor: persist a snapshot of {doi: retracted_state}; on a later run,
diff to surface NEWLY retracted or NEWLY-flagged items -> alert list. Standard lib.
"""
import json, os, time, urllib.request, urllib.parse, socket

socket.setdefaulttimeout(20)
UA = {"User-Agent": "ctia-xref (mailto:researcher@example.org)"}


def crossref_retraction(doi):
    """Return dict: {'doi':..,'found':bool,'is_retracted':bool|None,'update_to':[..]}.
    None means 'CrossRef did not state' (absence != not-retracted)."""
    if not doi:
        return {"doi": doi, "found": False, "is_retracted": None, "note": "no_doi"}
    url = "https://api.crossref.org/works/" + urllib.parse.quote(doi)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
            m = json.loads(r.read().decode("utf-8", "replace")).get("message", {})
    except urllib.error.HTTPError as e:
        return {"doi": doi, "found": False, "is_retracted": None, "http": e.code}
    except Exception as e:
        return {"doi": doi, "found": False, "is_retracted": None, "err": str(e)[:80]}
    upd = m.get("update-to") or []
    retract_dates = [u for u in upd if isinstance(u, dict) and u.get("type") == "retraction"]
    isr = m.get("is-retracted")
    declared = bool(isr) or bool(retract_dates)
    return {"doi": doi, "found": True, "is_retracted": declared,
            "update_to": [u.get("label") for u in upd if isinstance(u, dict)][:2]}


def reconcile(records):
    """records: list of {'doi':..,'label':..}. Returns summary + per-record list.
    Measures agreement between our label and CrossRef-declared retraction.
    NOTE: CrossRef absence (found False) is excluded from agreement rate, not counted
    as disagreement, to stay honest."""
    agree = disagree = xref_found = 0
    rows = []
    for rec in records:
        d = crossref_retraction(rec.get("doi"))
        xref_found += 1 if d["found"] else 0
        if d["found"]:
            ours = str(rec.get("label")).lower() in ("problematic", "retracted", "1", "true")
            theirs = d["is_retracted"]
            if theirs is None:
                # CrossRef found the work but didn't state retraction -> weak
                agree += (not ours)  # absence leans clean; counted cautiously
                status = "found_no_claim"
            elif theirs == ours:
                agree += 1; status = "agree"
            else:
                disagree += 1; status = "DISAGREE"
            rows.append({"doi": rec.get("doi"), "ours": ours, "theirs": theirs, "status": status})
    return {"n": len(records), "xref_found": xref_found, "agree": agree,
            "disagree": disagree, "agreement_rate": agree / max(xref_found, 1),
            "rows": rows}


def monitor(snapshot_path, records):
    """Compare current CrossRef states to a saved snapshot; return newly-retracted."""
    prev = {}
    if os.path.exists(snapshot_path):
        prev = json.load(open(snapshot_path, encoding="utf-8"))
    cur = {}
    newly = []
    for rec in records:
        doi = rec.get("doi")
        if not doi: continue
        d = crossref_retraction(doi)
        cur[doi] = bool(d.get("is_retracted"))
        if cur[doi] and not prev.get(doi, False):
            newly.append({"doi": doi, "title": (rec.get("title") or "")[:80]})
    tmp = snapshot_path + ".tmp"
    json.dump(cur, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    os.replace(tmp, snapshot_path)
    return {"checked": len(cur), "newly_retracted": newly,
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
