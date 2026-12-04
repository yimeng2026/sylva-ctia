"""
CTIA online multi-model orchestrator.

Runs the RIA judge against several provider backends IN PARALLEL, then:
  - records per-model latency and success/timeout,
  - degrades gracefully (a model that times out is marked absent, not faked),
  - integrates the available scores by median (robust to one flaky model),
  - flags disagreement (large cross-model spread) -> recommend human review.

API keys are read from environment (RELAY_API_KEYS, comma-separated) or a file
pointed to by CTIA_KEYS_FILE. They are NEVER hardcoded, so this module is safe to
commit. Without keys it returns a clear NO_KEYS status instead of guessing.
"""
import os, json, time, statistics, urllib.request, concurrent.futures as cf

RELAY_URL = os.environ.get("RELAY_BASE_URL", "https://api.relayrouter.app/v1")
# default provider->model map; can be overridden by env CTIA_MODELS (JSON)
DEFAULT_MODELS = {
    "gpt": "gpt-5.4",
    "claude": "claude-sonnet-4-6",
    "gemini": "gemini-3.1-pro-preview",
    "qwen": "qwen3.8-flash",
}

RIA_SYSTEM = (
    "You are a research-integrity auditor for randomized controlled trials. "
    "You will see ONLY title, abstract, journal, year, author-count. You do NOT "
    "know whether the paper was retracted. Assess six domains 0-100 (higher = more "
    "integrity CONCERN): (1) pre-registration/transparency, (2) sample-size/power "
    "plausibility, (3) statistical reporting soundness, (4) outcome/measurement rigor, "
    "5) claim-evidence alignment (overclaiming), (6) conflict/consistency signals. "
    "Return STRICT JSON: {\"problematic_score\":0-100,\"domains\":{...},\"reasons\":[...]}"
)


def load_keys():
    ks = os.environ.get("RELAY_API_KEYS", "").strip()
    if ks:
        return [k.strip() for k in ks.split(",") if k.strip()]
    fp = os.environ.get("CTIA_KEYS_FILE", "")
    if fp and os.path.exists(fp):
        return [l.strip() for l in open(fp, encoding="utf-8") if l.strip()]
    return []


def _build_user_text(rec):
    t = (rec.get("title") or "")[:600]
    a = (rec.get("abstract") or rec.get("abs") or "")[:1500]
    return (f"Title: {t}\nJournal: {rec.get('journal','?')}\nYear: {rec.get('year','?')}\n"
            f"Authors: {rec.get('n_authors','?')}\nAbstract: {a}")


def _call_model(model, keys, rec, idx, timeout):
    key = keys[idx % len(keys)]
    body = json.dumps({
        "model": model,
        "messages": [{"role": "system", "content": RIA_SYSTEM},
                     {"role": "user", "content": _build_user_text(rec)}],
        "temperature": 0,
        "response_format": {"type": "json_object"},
    }).encode()
    req = urllib.request.Request(RELAY_URL + "/chat/completions", data=body, headers={
        "Authorization": "Bearer " + key, "Content-Type": "application/json",
        "User-Agent": "ctia-orch"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            j = json.loads(r.read().decode("utf-8", "replace"))
        txt = j["choices"][0]["message"]["content"]
        parsed = json.loads(txt) if isinstance(txt, str) else txt
        sc = parsed.get("problematic_score")
        return {"model": model, "ok": isinstance(sc, (int, float)),
                "score": sc, "lat": round(time.time() - t0, 1),
                "reasons": parsed.get("reasons", [])[:3] if isinstance(parsed, dict) else []}
    except Exception as e:
        return {"model": model, "ok": False, "score": None,
                "lat": round(time.time() - t0, 1), "err": str(e)[:80]}


def adjudicate(rec, keys=None, models=None, timeout=40, workers=4):
    keys = keys or load_keys()
    models = models or json.loads(os.environ.get("CTIA_MODELS", "null")) or DEFAULT_MODELS
    if not keys:
        return {"status": "NO_KEYS", "detail": "set RELAY_API_KEYS or CTIA_KEYS_FILE",
                "final": None, "members": {}}
    names = list(models.keys())
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(_call_model, models[n], keys, rec, i, timeout): n
                for i, n in enumerate(names)}
        members = {}
        for f in cf.as_completed(futs):
            n = futs[f]
            try:
                members[n] = f.result()
            except Exception as e:
                members[n] = {"model": models[n], "ok": False, "err": str(e)[:80]}
    scores = [m["score"] for m in members.values() if m.get("ok") and m.get("score") is not None]
    present = [n for n, m in members.items() if m.get("ok") and m.get("score") is not None]
    absent = [n for n in members if n not in present]
    out = {"status": "ok" if scores else "all_failed",
           "present": present, "absent": absent,
           "members": {n: {"score": m.get("score"), "lat": m.get("lat"),
                           "err": m.get("err")} for n, m in members.items()}}
    if scores:
        out["median"] = round(statistics.median(scores), 1)
        out["mean"] = round(statistics.fmean(scores), 1)
        out["spread"] = round(max(scores) - min(scores), 1)
        out["disagreement"] = out["spread"] >= 40  # wide gap -> human review
        # Evidence (Ensemble-Calibration-RIA study, this repo research/):
        # ensembling does NOT beat the best single model; equal-weight ensembles
        # are significantly worse and even stacking assigns NEGATIVE weight to weak
        # models. So we default to MODEL SELECTION (strongest model if present),
        # keep median only as a reference. Absolute scores are overconfident -> use
        # percentile / high-prior subgroups, never a raw score>50 decision.
        STRONGEST = "gpt"
        if STRONGEST in present and members[STRONGEST].get("score") is not None:
            out["final"] = members[STRONGEST]["score"]
            out["strategy"] = "model-selection"
        else:
            out["final"] = out["median"]
            out["strategy"] = "median-fallback"
        out["guidance"] = ("集成不敌最佳单模型(见 research/Ensemble-Calibration-RIA)；"
                           "默认用最强模型，median 仅对照；绝对分 overconfident，"
                           "请配合百分位/高先验子群，勿用 score>50 独立判定。")
    else:
        out["final"] = None
    return out
