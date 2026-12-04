import json, csv, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'modules'))
from ensemble import build_record
import numpy as np

SRC = 'D:/SYLVA-ACCOUNT/pilot/data'
OUT = os.path.join(os.path.dirname(__file__), 'data/audit_dataset.json')

def load_rows():
    seen = {}
    for fn in ['gold_withinjournal.csv', 'gold_withinjournal2.csv']:
        for r in csv.DictReader(open(f'{SRC}/{fn}', encoding='utf-8')):
            if not r.get('abstract'): continue
            seen.setdefault(r['pmid'], r)   # 去重，先到先得
    return list(seen.values())

def strat_auc(cards, key):
    """期刊内分层 AUC：同刊内比较，控制期刊混杂。key in {'ria','final'}"""
    bj = {}
    for c in cards:
        s = c['signals']['ria_score'] if key == 'ria' else c['final_risk']
        if s is None: continue
        bj.setdefault(c['journal'], []).append((s, 1 if c['label'] == 'problematic' else 0))
    num = den = 0
    for j, ss in bj.items():
        pos = [x for x, l in ss if l == 1]; neg = [x for x, l in ss if l == 0]
        if not pos or not neg: continue
        num += sum((p > n) + 0.5*(p == n) for p in pos for n in neg); den += len(pos)*len(neg)
    return round(num/den, 3) if den else None

def strat_auc_null_p(cards, key, B=3000, seed=2):
    bj = {}
    for c in cards:
        s = c['signals']['ria_score'] if key == 'ria' else c['final_risk']
        if s is None: continue
        bj.setdefault(c['journal'], []).append({'s': s, 'label': 1 if c['label'] == 'problematic' else 0})
    def stat(groups):
        num = den = 0
        for ss in groups:
            pos = [d['s'] for d in ss if d['label'] == 1]; neg = [d['s'] for d in ss if d['label'] == 0]
            if not pos or not neg: continue
            num += sum((p > n) + 0.5*(p == n) for p in pos for n in neg); den += len(pos)*len(neg)
        return num/den if den else float('nan')
    obs = stat(bj.values()); rg = np.random.default_rng(seed); vals = []
    for _ in range(B):
        groups = []
        for ss in bj.values():
            lab = [d['label'] for d in ss]; rg.shuffle(lab)
            groups.append([{'s': d['s'], 'label': l} for d, l in zip(ss, lab)])
        v = stat(groups)
        if v == v: vals.append(v)
    vals = np.array(vals)
    return round((np.sum(vals >= obs) + 1)/(len(vals) + 1), 4) if vals.size else None

def base_rate_frontier(cards, key='ria'):
    pos = [c['signals']['ria_score'] if key == 'ria' else c['final_risk'] for c in cards if (c['signals']['ria_score'] if key == 'ria' else c['final_risk']) is not None and c['label'] == 'problematic']
    neg = [c['signals']['ria_score'] if key == 'ria' else c['final_risk'] for c in cards if (c['signals']['ria_score'] if key == 'ria' else c['final_risk']) is not None and c['label'] == 'clean']
    pos, neg = np.array(pos), np.array(neg)
    out = {}
    for pi in [0.005, 0.01, 0.05, 0.10, 0.15, 0.25]:
        row = {}
        for rec in [0.8, 0.5]:
            thr = np.quantile(pos, 1-rec)
            tpr = (pos >= thr).mean(); fpr = (neg >= thr).mean()
            ppv = pi*tpr/(pi*tpr+(1-pi)*fpr) if (pi*tpr+(1-pi)*fpr) else 0
            row[f'ppv@r{int(rec*100)}'] = round(float(ppv), 3)
        out[f'{pi}'] = row
    return out

def main():
    rows = load_rows()
    ria = json.load(open(f'{SRC}/ria_cache.json')); bare = json.load(open(f'{SRC}/bare_cache.json'))
    # 期刊 RIA 分数池（供百分位）
    byj = {}
    for r in rows:
        s = ria.get(r['pmid']+'#0', {}).get('problematic_score')
        if s is not None: byj.setdefault(r['journal'], []).append(float(s))
    cards = []
    for r in rows:
        cards.append(build_record(r, ria.get(r['pmid']+'#0', {}), bare.get(r['pmid']+'#0', {}), byj.get(r['journal'], [])))
    scored = [c for c in cards if c['signals']['ria_score'] is not None]
    n_pos = sum(1 for c in scored if c['label'] == 'problematic')
    n_neg = sum(1 for c in scored if c['label'] == 'clean')
    carma_stats = {}
    for c in cards:
        f = c['signals']['carma']['flag']; carma_stats[f] = carma_stats.get(f, 0)+1
    tiers = {}
    for c in scored:
        tiers[c['tier']] = tiers.get(c['tier'], 0)+1
    eval_block = {
        'n_journals': len({c['journal'] for c in scored}),
        'n_scored': len(scored), 'n_pos': n_pos, 'n_neg': n_neg,
        'within_journal_auc_ria': strat_auc(cards, 'ria'),
        'within_journal_auc_final': strat_auc(cards, 'final'),
        'p_auc_ria': strat_auc_null_p(cards, 'ria'),
        'base_rate_frontier': base_rate_frontier(cards, 'ria'),
    }
    dataset = {
        'meta': {
            'name': 'CTIA — Clinical Trial Integrity Audit',
            'version': '0.1.0',
            'generated': '2026-12-04',
            'n_trials': len(cards),
            'n_journals': len({c['journal'] for c in cards}),
            'description': '可运行的临床试验研究诚信智能审计原型：多信号融合(RIA+CARMA+元数据)+期刊内混杂控制+基率感知分诊。',
            'disclaimer': '本系统仅辅助人工复核排序，不作独立判定；CARMA 基于摘要为近似，生产需全文。',
        },
        'summary': {
            'tiers': tiers, 'carma_flags': carma_stats,
            'suspicious_carma': sum(1 for c in cards if c['signals']['carma']['flag'] == 'suspicious'),
            'with_nct': sum(1 for c in cards if c['nct']),
        },
        'evaluation': eval_block,
        'trials': sorted(cards, key=lambda c: (-(c['within_journal_percentile'] or -1), -(c['final_risk'] or -1))),
    }
    json.dump(dataset, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
    print('trials', len(cards), 'scored', len(scored))
    print('journals', eval_block['n_journals'], 'pos/neg', n_pos, n_neg)
    print('within-journal AUC  RIA=', eval_block['within_journal_auc_ria'], ' FINAL=', eval_block['within_journal_auc_final'], ' p=', eval_block['p_auc_ria'])
    print('CARMA flags', carma_stats)
    print('tiers', tiers)
    print('WROTE', OUT, os.path.getsize(OUT), 'bytes')

if __name__ == '__main__':
    main()
