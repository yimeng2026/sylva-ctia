import json, os, csv, numpy as np
np.random.seed(11)
D=r'D:\SYLVA-ACCOUNT\pilot\data'
gold=list(csv.DictReader(open(os.path.join(D,'gold_withinjournal.csv'),encoding='utf-8')))
PM={r['pmid']:(1 if str(r['label']).lower()=='problematic' else 0, r['journal']) for r in gold}
def load_plain(fn):
    j=json.load(open(os.path.join(D),encoding='utf-8')) if False else json.load(open(os.path.join(D,fn),encoding='utf-8'))
    return {str(k):v['problematic_score'] for k,v in j.items() if isinstance(v,dict) and isinstance(v.get('problematic_score'),(int,float))}
def load_gpt():
    j=json.load(open(os.path.join(D,'ria_cache.json'),encoding='utf-8')); out={}
    for k,v in j.items():
        b=k.split('#')[0]
        if b in PM and isinstance(v,dict) and isinstance(v.get('problematic_score'),(int,float)): out.setdefault(b,[]).append(v['problematic_score'])
    return {k:float(np.mean(v)) for k,v in out.items()}
S={'gpt':load_gpt(),'claude':load_plain('wj_claude-sonnet-4-6_ria.json'),'gemini':load_plain('wj_gemini-3-pro-preview_ria.json')}
need=['gpt','claude','gemini']; pms=[p for p in PM if all(p in S[m] for m in need)]
def auc(y,s):
    pos=s[y==1];neg=s[y==0]
    if len(pos)==0 or len(neg)==0: return float('nan')
    import collections; order=np.argsort(s,kind='mergesort');r=np.empty(len(s));r[order]=np.arange(1,len(s)+1)
    val=collections.defaultdict(list)
    for i,v in enumerate(s): val[v].append(r[i])
    for v,rs in val.items():
        av=np.mean(rs)
        for i in range(len(s)):
            if s[i]==v: r[i]=av
    return (r[y==1].sum()-len(pos)*(len(pos)+1)/2)/(len(pos)*len(neg))
def wauc(pms,score):
    from collections import defaultdict
    strat=defaultdict(list)
    for p in pms: strat[PM[p][1]].append(p)
    num=den=0.0
    for jr,ps in strat.items():
        y=np.array([PM[p][0] for p in ps]);s=np.array([score[p] for p in ps])
        a=auc(y,s);n=len(ps)
        if 0<y.sum()<len(y): num+=a*n;den+=n
    return num/den if den else float('nan')
def rankpct(pms,score):
    vals=np.array([score[p] for p in pms]);o=vals.argsort();pct=np.empty(len(vals));pct[o]=np.linspace(0,1,len(vals));return dict(zip(pms,pct))
singles={m:wauc(pms,S[m]) for m in need}
best=max(singles,key=lambda k:singles[k]); bestauc=singles[best]
print('singles',{k:round(v,3) for k,v in singles.items()},'best',best,round(bestauc,3))
# weighted rank-average by single AUC^k
for k in [1,2,3,5]:
    w={m:singles[m]**k for m in need}
    rt={m:rankpct(pms,S[m]) for m in need}
    agg={p: sum(w[m]*rt[m][p] for m in need)/sum(w.values()) for p in pms}
    a=wauc(pms,agg)
    print(f' weighted-rank k={k}: AUC={a:.3f}  (Δ vs best={a-bestauc:+.3f})')
# equal rank for reference
rt={m:rankpct(pms,S[m]) for m in need}
agg={p: np.mean([rt[m][p] for m in need]) for p in pms}
print(' equal-rank AUC=%.3f (Δ %+.3f)'%(wauc(pms,agg),wauc(pms,agg)-bestauc))
# gpt-only is best; conclusion
print('\n=> weighted-by-competence can at best MATCH the single best model; equal ensembles LOSE to it.')
