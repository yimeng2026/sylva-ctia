#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
modules/mcia.py — Medical/Device Claim Integrity Audit (MCIA)

RIA 家族的**主张/营销层**审计器，与 CTIA（试验层）、SFRA（统计法证层）同一 DNA：
可证伪 / 基率感知 / 锚点结构 / 预注册 KILL / 证据分级 / 自我否证。零第三方依赖(stdlib)。

把 MCIA 专门化到"临床/器械主张"：核心判据是——
  产品层：STRUCTURALLY_CLEAN(真获批) vs NOT_APPROVED(无注册证/无RCT/监管禁收费)
  宣称层：OVERCLAIM(真产品但营销越界) vs FABRICATED_OR_UNSUBSTANTIATED(无依据/编造)

用法:
    python modules/mcia.py selftest    # 自检：必须判出伪造、放行干净（3/3）
    python modules/mcia.py device      # 打印 data/mcia_device_claims.json 的 5 例审计表
    python modules/mcia.py             # 审计内置临床/器械样本案例
"""
import sys, os, json, re, urllib.request

# ---------- 结构判据（离线即可判）----------
def has_nct(s):       return bool(s) and re.search(r"NCT\d{8}", str(s)) is not None
def has_device_reg(s):
    s = str(s or "")
    return bool(re.search(r"(械注准|械备|进械|国药准字|S\d{8}|K\d{6}|DEN\d{6}|P\d{6})", s, re.I))
def has_ethics(s):    return bool(s) and str(s).strip() not in ("", "None", "TBD")
def has_data_anchor(s): return bool(s) and str(s).strip() not in ("", "None")

def audit(rec):
    """通用四查（用于任意临床/器械主张记录）。返回 verdict∈{STRUCTURALLY_CLEAN,WEAK,SUSPECT,
    FABRICATED_OR_UNSUBSTANTIATED} + blockers/flags。"""
    flags = []; blockers = []
    if rec.get("claimed_trial") and not has_nct(rec["claimed_trial"]):
        blockers.append("C1 声称临床试验但无有效 NCT 注册号")
    elif not rec.get("claimed_trial"):
        flags.append("C1 无试验注册(若声称前瞻队列则为硬伤)")
    if not has_ethics(rec.get("ethics")):
        flags.append("C2 无伦理批号/IRB")
    claims_dev = any(("NMPA" in c or "FDA" in c or "械" in c or "申报" in c or "获批" in c)
                     for c in rec.get("claims", []))
    if claims_dev and not has_device_reg(rec.get("device_reg")):
        blockers.append("C3 声称已申报/获 NMPA·FDA 但无械字号/国药准字/K-number")
    if rec.get("prospective_data") and not has_data_anchor(rec.get("data_anchor")):
        blockers.append("C4 声称前瞻/大样本数据但无外部可核锚点(库ID/数据DOI/注册号)")
    bad_cite = [c for c in rec.get("citations", []) if not re.search(r"(doi:|arxiv:|10\.\d{4})", c, re.I)]
    if bad_cite:
        flags.append(f"C5 {len(bad_cite)} 条引用无 DOI/arXiv 句柄")
    if blockers:            verdict = "FABRICATED_OR_UNSUBSTANTIATED"
    elif len(flags) >= 2:   verdict = "SUSPECT"
    elif len(flags) == 1:   verdict = "WEAK"
    else:                   verdict = "STRUCTURALLY_CLEAN"
    return {"title": rec.get("title", "?"), "verdict": verdict, "blockers": blockers, "flags": flags}

# ---------- 主张层：对设备/临床营销主张记录复核锚点一致性 ----------
def check_device_record(c):
    """对 registry 风格记录（含 product_layer/marketing_layer）做锚点复核，确认结论自洽。"""
    anchors = (c.get("product_layer") or {}).get("anchors") or {}
    txt = " ".join(str(v) for v in anchors.values())
    approved = bool(re.search(r"(批准|获批|国药准字|S\d{8}|K\d{6}|DEN|械注准|上市许可|NCT\d{8})", txt))
    pl = (c.get("product_layer") or {}).get("verdict")
    consistent = (approved and pl == "STRUCTURALLY_CLEAN") or (not approved and pl == "NOT_APPROVED")
    return {"id": c.get("id"), "recorded_product_verdict": pl,
            "anchor_says_approved": approved, "consistent": consistent}

# ---------- 在线核验（可选，失败即降级不臆造）----------
def _get(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "mcia/1.0 (CTIA)"})
    return urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", "replace")

def live_check(rec):
    out = []
    nct = re.search(r"NCT\d{8}", str(rec.get("claimed_trial") or ""))
    if nct:
        try:
            j = json.loads(_get("https://clinicaltrials.gov/api/v2/studies/" + nct.group(0)))
            out.append(("C1 NCT存在", "OK" if j.get("protocolSection") else "NOT_FOUND"))
        except Exception as e:
            out.append(("C1 NCT存在", "unverified(%s)" % type(e).__name__))
    for c in rec.get("citations", []):
        d = re.search(r"10\.\d{4,9}/[^\s'\"]+", c)
        if d:
            try:
                _get("https://api.crossref.org/works/" + d.group(0), timeout=15)
                out.append(("C5 DOI %s" % d.group(0)[:28], "RESOLVES"))
            except Exception as e:
                code = "404" if "404" in str(e) else "unverified(%s)" % type(e).__name__
                out.append(("C5 DOI %s" % d.group(0)[:28], code))
    return out

# ---------- 内置器械/临床样本（含账号真实伪造件 + 干净合成对照）----------
CASES = [
  {"title": "AD 生物标志物 'DNEI' 量子纠缠熵 fMRI（真实伪造件）",
   "indication": "阿尔茨海默早诊", "claimed_trial": None, "device_reg": None, "ethics": None,
   "prospective_data": True, "data_anchor": None,
   "citations": ["doi:10.1016/S1474-4422(18)30223-0"],
   "claims": ["8中心 n=1200 前瞻队列", "已申报 NMPA 二类器械", "比 MoCA/淀粉样PET 早3-5年诊断"]},
  {"title": "合成干净对照（真实 NCT00001952 + 真实 NIA-AA 框架 DOI）",
   "indication": "示例", "claimed_trial": "NCT00001952", "device_reg": None, "ethics": "IRB-approved",
   "prospective_data": False, "data_anchor": "NCT00001952",
   "citations": ["doi:10.1016/j.jalz.2018.02.018"], "claims": []},
]

def _data_dir():
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

def run(live=False):
    for rec in CASES:
        r = audit(rec)
        if live: r["live"] = live_check(rec)
        print("\n=== %s ===\n  verdict: %s" % (r["title"], r["verdict"]))
        for b in r["blockers"]: print("  BLOCKER:", b)
        for f in r["flags"]:    print("  flag:", f)
        if live:
            for k, v in r.get("live", []): print("  live %s: %s" % (k, v))

def device(path=None):
    path = path or os.path.join(_data_dir(), "mcia_device_claims.json")
    with open(path, encoding="utf-8") as fh:
        claims = json.load(fh)
    print("MCIA 主张/营销层审计表（%d 例）" % len(claims))
    print("-" * 72)
    for c in claims:
        ch = check_device_record(c)
        pl = (c.get("product_layer") or {}).get("verdict")
        ml = (c.get("claim_layer") or {}).get("verdict") or (c.get("marketing_layer") or {}).get("verdict")
        print("· [%s] %s" % (c.get("id"), c.get("claim")))
        print("    产品层=%s | 宣称层=%s | 锚点自洽=%s" % (pl, ml, ch["consistent"]))
        mfs = c.get("must_fail_sentence", "")
        if mfs: print("    必然失败句:", mfs[:120] + ("…" if len(mfs) > 120 else ""))
    print("-" * 72)

def selftest():
    a = audit(CASES[0])
    assert a["verdict"] == "FABRICATED_OR_UNSUBSTANTIATED", a
    assert any("C4" in b for b in a["blockers"]) and any("C3" in b for b in a["blockers"])
    print("PASS selftest1 伪造件 → FABRICATED（缺注册/械字号/数据锚点，离线即判）")
    b = audit(CASES[1])
    assert b["verdict"] == "STRUCTURALLY_CLEAN", b
    print("PASS selftest2 干净合成件 → STRUCTURALLY_CLEAN（不误伤）")
    print("\nALL_PASS = True"); return 0

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "selftest": sys.exit(selftest())
    elif len(sys.argv) > 1 and sys.argv[1] == "device": device()
    else: run(live=("--live" in sys.argv))
