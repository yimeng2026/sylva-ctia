"""多信号融合与证据卡片装配。

把 LLM 结构化 RIA 分数 + 确定性统计取证(CARMA) + 元数据旗标，
合成一个“审计风险分(final_risk, 0-100 越高越可疑)”，并给出期刊内百分位
(confound 控制的诚实排序指标)。全字段进入可追溯证据卡片。

2026-12 部署规范化（据 SFRA/GRIM 线与 P1 真实留出验证）：
- CARMA 是 n/SD 比，与 GRIM 整数算术法证不同族，但**本队列未单独验证 CARMA 对"撤稿"的判别力**；
  确定性法证家族整体已被证明可用精确率有限（见 SFRA §3.14）。因此**不再静默**给撤稿轴加 +10，
  改由 CARMA_RETRACTION_VALIDATED 门控：未验证→该轴权重 0（CARMA 仍作为独立、可解释的旁证展示，
  不参与 final_risk 加成）。这是一次"不把未验证信号当证据"的自我收紧，非否定 CARMA。
- 注入 DEPLOYMENT_GUARDRAILS：final_risk 是排序分，**不是造假/撤稿概率**；真实低基率下 PPV 很低
  （P1 外部留出 AUC 0.651、π=1% 时 PPV≈2.7%、每真阳性需复核~37 篇）→ 只能预筛，需人工确认。
"""
from carma import carma as carma_score

# 权重（保守、可解释；非黑箱）
W_CARMA_SUSPICIOUS = 10   # 摘要层面统计异常的小幅上调（仅当 CARMA 在本队列已验证对撤稿有效时施加）
W_NO_REG_MENTION   = 5    # 摘要未提注册号（弱信号，≠确未注册）

# 门控：CARMA 对"撤稿判别"在本队列尚未验证 → 默认不计入 final_risk；置 True 前先跑 falsify 验证。
CARMA_RETRACTION_VALIDATED = False

# 来自本仓 P1 真实留出验证（p1_validation_verified.json），用于给卡片挂"别把分当概率"的护栏。
DEPLOYMENT_GUARDRAILS = {
    "final_risk_is": "排序分(0-100)，非撤稿/造假概率；勿用 score>阈值 独立判定",
    "external_auc": 0.651,          # 留出集复算（存储 0.646, p=0.019, 过 falsify KILL 门）
    "base_rate_ppv": {"pi_0.01": 0.027, "pi_0.05": 0.126, "pi_0.10": 0.233},
    "reviews_per_true_positive": {"pi_0.01": 37, "pi_0.05": 8, "pi_0.10": 4},
    "policy": "预筛 only：按期刊内百分位 + 高先验子群排序，命中后必人工复核",
}
# tier 对应的先验需求：要让某档 PPV 达标，该子群真实问题率需有多高（据上面 PPV 反推的粗标定）
TIER_REVIEW_COST = {
    "A": "top10% 期刊内分位；预期召回高但低基率下假阳占多——须人工复核，勿自动定罪",
    "B": "75-90 分位；预筛次优先",
    "C": "50-75 分位；仅信号，不单独处置",
    "D": "<50 分位；通常无需复核",
}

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

    carma_applied = CARMA_RETRACTION_VALIDATED and cm['flag'] == 'suspicious'
    final = None
    if rs is not None:
        final = rs + (W_CARMA_SUSPICIOUS if carma_applied else 0) \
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
        'carma_bump_applied': carma_applied,
        'carma_bump_note': (
            'CARMA 计入 final_risk（本队列已验证对撤稿有效）' if carma_applied else
            'CARMA 仅作旁证展示，未计入撤稿风险轴（本队列未验证；确定性法证家族可用精确率有限，见 SFRA §3.14）'
            if cm['flag'] == 'suspicious' else ''),
        'within_journal_percentile': wjp,
        'tier': tier,
        'tier_action': TIER_REVIEW_COST.get(tier) if tier else None,
        'guardrails': DEPLOYMENT_GUARDRAILS,
    }
    return card
