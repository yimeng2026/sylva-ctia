"""统计取证模块（确定性、离线、可复算）。

两个可运行信号：
 1) CARMA (Carlson 2017) = 组内样本量 / 连续结局标准差；n 大、SD 异常小 → 疑编造。
    摘要层面 mean±SD 极少，故本模块从多来源近似 SD：
      · 显式 "±"/"+/-"/"SD=" 数值
      · 95% CI 反推：SD ≈ (上界−下界)/2 · √n / 1.96
    无法算时诚实标 unknown（“需全文”），并报告覆盖率，绝不臆造。
 2) 数值透明度 transparency：摘要是否给出可核查的定量证据（n / CI / SD / p / 效应量）。
"""
import re

_N = [r'(?i)\bn\s*[=＝]\s*(\d{2,4})', r'\(\s*n\s*=\s*(\d{2,4})',
      r'(\d{2,4})\s*(?:patients|subjects|participants|cases|women|men|individuals)',
      r'(?i)sample size (?:of )?(\d{2,4})']
_PM = [r'\d+(?:\.\d+)?\s*[±]\s*(\d+(?:\.\d+)?)', r'\d+(?:\.\d+)?\s*(?:\+/-|/\s*-\s*)\s*(\d+(?:\.\d+)?)',
       r'(?i)sd\s*[=:]?\s*(\d+(?:\.\d+)?)', r'(?i)standard deviation(?: of)?\s*(\d+(?:\.\d+)?)']
_CI = r'(?i)(?:95\s*%\s*(?:ci|confidence)[^0-9\-–]{0,12})?(\d+\.?\d*)\s*(?:to|-|–)\s*(\d+\.?\d*)'
_P = r'(?i)\bp\s*[<>=]\s*0?\.?\d+'
_NCT = r'(?i)\b(NCT\d{8})\b'
_EFF = r'(?i)\b(odds ratio|risk ratio|hedge|cohen|effect size|mean difference)\b'

def _nums(pats, text):
    out = []
    for p in pats:
        for m in re.findall(p, text):
            try: out.append(float(m if not isinstance(m, tuple) else m[0]))
            except Exception: pass
    return out

def parse_stats(abstract):
    a = (abstract or '').replace(',', '')
    ns = _nums(_N, a)
    n = int(max(ns)) if ns else None
    # 显式 ±/SD
    sd = [x for x in _nums(_PM, a) if 0 < x < 1000]
    # CI 反推 SD
    implied = []
    if n:
        for lo, hi in re.findall(_CI, a):
            try:
                lo, hi = float(lo), float(hi)
                if hi > lo and (hi-lo) < 1e4:
                    sds = (hi-lo)/2*(n**0.5)/1.96
                    if 0 < sds < 1e4: implied.append(round(sds, 3))
            except Exception: pass
    all_sd = sd + implied
    return {'n': n, 'sd_explicit': sd[:6], 'sd_from_ci': implied[:6],
            'mean_sd': round(sum(all_sd)/len(all_sd), 3) if all_sd else None,
            'sd_source': ('ci' if (implied and not sd) else 'explicit' if sd else 'both' if implied and sd else None),
            'nct': (re.search(_NCT, a).group(1).upper() if re.search(_NCT, a) else None),
            'has_p': bool(re.search(_P, a)), 'has_eff': bool(re.search(_EFF, a))}

def transparency(st):
    """0-3：摘要定量透明度（可核查程度）。"""
    score = 0
    if st['n'] is not None: score += 1
    if st['mean_sd'] is not None or st['sd_explicit']: score += 1
    if st['has_p'] or st['has_eff'] or st['sd_from_ci']: score += 1
    return score

def carma(abstract):
    st = parse_stats(abstract)
    n, msd = st['n'], st['mean_sd']
    if n is None or msd in (None, 0):
        return {**st, 'carma': None, 'flag': 'unknown', 'transparency': transparency(st),
                'note': '摘要无足够 SD/CI 信息，需全文核算 CARMA'}
    c = round(n/msd, 1)
    return {**st, 'carma': c, 'flag': 'suspicious' if c < 20 else 'plausible',
            'transparency': transparency(st),
            'note': f'n={n}/平均SD={msd}→CARMA_proxy={c}'
                    + ('（<20 疑编造，需全文）' if c < 20 else '（正常区间）')}
