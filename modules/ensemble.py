"""多信号融合与证据卡片装配。

把 LLM 结构化 RIA 分数 + 确定性统计取证(CARMA) + 元数据旗标，
合成一个“审计风险分(final_risk, 0-100 越高越可疑)”，并给出期刊内百分位
(confound 控制的诚实排序指标)。全字段进入可追溯证据卡片。
"""
from carma import carma as carma_score

# 权重（保守、可解释；非黑箱）
W_CARMA_SUSPICIOUS = 10   # 摘要层面统计异常的小幅上调
W_NO_REG_MENTION   = 5    # 摘要未提注册号（弱信号，≠确未注册）

def _pct_rank(val, pool):
    if not pool: return None
    return round(100*sum(1 for x in pool if x < val)/len(pool), 1)

def build_record(trial, ria_meta, bare_meta, journal_pool):
    """
    trial: {pmid,label,journal,title,year,n_authors,pubtype_clean,doi,abstract}
    ria_meta: cache[pmid#0] -> {problematic_score, decision, domains, rationale} 或 {}
    """
    rs = ria_meta.get('problematic_score')
    rs = float(rs) if rs is not None else None
    cm = carma_score(trial.get('abstract'))
    has_reg_mention = bool(cm.get('nct'))
    ret_risk = (ria_meta.get('domains') or {}).get('retraction_risk')

    final = None
    if rs is not None:
        final = rs + (W_CARMA_SUSPICIOUS if cm['flag'] == 'suspicious' else 0) \
                    + (W_NO_REG_MENTION if not has_reg_mention else 0)
        final = round(max(0, min(100, final)), 1)

    wjp = _pct_rank(rs, journal_pool) if rs is not None else None

    tier = None
    if wjp is not None:
        tier = 'A' if wjp >= 90 else 'B' if wjp >= 75 else 'C' if wjp >= 50 else 'D'

    card = {
        'pmid': trial['pmid'],
        'title': trial.get('title'),
        'journal': trial.get('journal'),
        'year': trial.get('year'),
        'doi': trial.get('doi'),
        'nct': cm.get('nct'),
        'n_authors': trial.get('n_authors'),
        'label': trial.get('label'),                       # gold 真值（演示/评估用）
        'signals': {
            'ria_score': rs,
            'bare_score': float(bare_meta['problematic_score']) if bare_meta.get('problematic_score') is not None else None,
            'decision': ria_meta.get('decision'),
            'domains': ria_meta.get('domains'),
            'rationale': ria_meta.get('rationale'),
            'retraction_risk_domain': ret_risk,
            'carma': cm,
            'registration_mentioned': has_reg_mention,
        },
        'final_risk': final,
        'within_journal_percentile': wjp,
        'tier': tier,
    }
    return card
