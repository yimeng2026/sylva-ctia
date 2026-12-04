import json, os, csv, numpy as np
np.random.seed(11)
D=r'D:\SYLVA-ACCOUNT\pilot\data'
gold=list(csv.DictReader(open(os.path.join(D,'gold_withinjournal.csv'),encoding='utf-8')))
PM={r['pmid']:(1 if str(r['label']).lower()=='problematic' else 0, r['journal']) for r in gold}

def load_plain(fn):
    j=json.load(open(os.path.join(D,fn),encoding='utf-8')); out={}
    for k,v in j.items():
        if isinstance(v,dict) and isinstance(v.get('problematic_score'),(int,float)): out[str(k)]=v['problematic_score']
    return out
def load_gpt():
    j=json.load(open(os.path.join(D,'ria_cache.json'),encoding='utf-8')); out={}
    for k,v in j.items():
        base=k.split('#')[0]
        if base in PM and isinstance(v,dict) and isinstance(v.get('problematic_score'),(int,float)):
            # average over seeds present for this pmid
            out.setdefault(base,[]).append(v['problematic_score'])
    return {k:float(np.mean(v)) for k,v in out.items()}
def load_decision(fn):
    j=json.load(open(os.path.join(D,fn),encoding='utf-8')); out={}
    for k,v in j.items():
        if isinstance(v,dict): out[str(k)]=1 if str(v.get('decision','')).lower()=='problematic' else 0
    return out

S={'gpt':load_gpt(),'claude':load_plain('wj_claude-sonnet-4-6_ria.json'),
   'gemini':load_plain('wj_gemini-3-pro-preview_ria.json'),'qwen':load_plain('wj_qwen-flash_ria.json')}
DEC={'claude':load_decision('wj_claude-sonnet-4-6_ria.json'),'gemini':load_decision('wj_gemini-3-pro-preview_ria.json'),
     'qwen':load_decision('wj_qwen-flash_ria.json')}
for m in S: print(m,'scores',len(S[m]))

def within_auc(pms, score):
    # stratify by journal, weight by stratum n (only strata with both classes)
    from collections import defaultdict
    strat=defaultdict(list)
    for p in pms: strat[score_and_label(p)[1]].append(p)
    num=den=0.0
    for jr,ps in strat.items():
        y=np.array([score_and_label(p)[0] for p in ps]); s=np.array([score[p] for p in ps])
        a=auc(y,s); n=len(ps)
        if 0<y.sum()<len(y): num+=a*n; den+=n
    return num/den if den else float('nan')
def score_and_label(p): return PM[p]

def auc(y,s):
    pos=s[y==1]; neg=s[y==0]
    if len(pos)==0 or len(neg)==0: return float('nan')
    # rank-based Mann-Whitney
    order=np.argsort(s,kind='mergesort'); ranks=np.empty(len(s)); ranks[order]=np.arange(1,len(s)+1)
    # ties: average ranks
    import collections
    val=collections.defaultdict(list)
    for i,v in enumerate(s): val[v].append(ranks[i])
    for v,rs in val.items():
        av=np.mean(rs)
        for i in range(len(s)):
            if s[i]==v: ranks[i]=av
    rpos=ranks[y==1].sum()
    return (rpos - len(pos)*(len(pos)+1)/2)/(len(pos)*len(neg))

def rank_transform(pms,score):
    # percentile rank of each model's score over the common set -> comparable scale
    vals=np.array([score[p] for p in pms]); order=vals.argsort(); pct=np.empty(len(vals))
    pct[order]=np.linspace(0,1,len(vals)); return dict(zip(pms,pct))

def integrate(pms, method):
    models=[m for m in S if all(p in S[m] for p in pms)]
    if method=='vote':
        avail=[m for m in DEC if all(p in DEC[m] for p in pms)]
        return {p: np.mean([DEC[m][p] for m in avail]) for p in pms}, avail
    if method in ('median','mean'):
        common=[m for m in S if all(p in S[m] for p in pms)]
        arr=np.array([[S[m][p] for p in pms] for m in common])  # models x pms
        agg=np.median(arr,axis=0) if method=='median' else arr.mean(axis=0)
        return dict(zip(pms,agg)), common
    if method=='rank':
        common=[m for m in S if all(p in S[m] for p in pms)]
        rt=[rank_transform(pms,S[m]) for m in common]
        agg=np.mean(np.array([[d[p] for p in pms] for d in rt]),axis=0)
        return dict(zip(pms,agg)), common

def paired_boot(pms, sA, sB, B=1000):
    # bootstrap resample within-journal, diff AUC(A)-AUC(B)
    from collections import defaultdict
    strat=defaultdict(list)
    for p in pms: strat[PM[p][1]].append(p)
    diffs=[]
    for _ in range(B):
        samp=[]
        for jr,ps in strat.items():
            idx=np.random.randint(0,len(ps),len(ps)); samp+= [ps[i] for i in idx]
        ya=auc(np.array([PM[p][0] for p in samp]), np.array([sA[p] for p in samp]))
        yb=auc(np.array([PM[p][0] for p in samp]), np.array([sB[p] for p in samp]))
        if not np.isnan(ya) and not np.isnan(yb): diffs.append(ya-yb)
    diffs=np.array(diffs); obs=within_auc(pms,sA)-within_auc(pms,sB)
    p=2*min((diffs<=0).mean(),(diffs>=0).mean())
    return obs, np.percentile(diffs,2.5), np.percentile(diffs,97.5), min(p,1.0)

results={}
for tag,need in [('3model',['gpt','claude','gemini']),('4model',['gpt','claude','gemini','qwen'])]:
    pms=[p for p in PM if all(p in S[m] for m in need)]
    print(f"\n=== {tag} common n={len(pms)} (pos={sum(PM[p][0] for p in pms)}) ===")
    singles={m:within_auc(pms,S[m]) for m in need}
    ens={meth:integrate(pms,meth)[0] for meth in ['median','mean','rank','vote']}
    ens_auc={meth:within_auc(pms,ens[meth]) for meth in ens}
    best_single=max(singles,key=lambda k:singles[k])
    print(" singles:", {k:round(v,3) for k,v in singles.items()})
    print(" ensemble:", {k:round(v,3) for k,v in ens_auc.items()})
    # calibration: mean absolute score vs true prevalence
    prev=np.mean([PM[p][0] for p in pms])
    cal={m:round(float(np.mean([S[m][p] for p in pms]))/100,3) for m in need}
    cal_rank_note="rank-integration is scale-free"
    # paired diff: rank-ensemble vs best single
    obs,lo,hi,pv=paired_boot(pms,ens['rank'],S[best_single])
    obs2,lo2,hi2,pv2=paired_boot(pms,ens['median'],S[best_single])
    print(f" best_single={best_single}({singles[best_single]:.3f})")
    print(f" rank-ens vs best: Δ={obs:+.3f} CI[{lo:.3f},{hi:.3f}] p={pv:.4f}")
    print(f" median-ens vs best: Δ={obs2:+.3f} CI[{lo2:.3f},{hi2:.3f}] p={pv2:.4f}")
    print(f" true prevalence={prev:.2f}; mean abs score/100 by model={cal} (all >> prevalence => overconfidence)")
    results[tag]={'n':len(pms),'pos':int(sum(PM[p][0] for p in pms)),'singles':{k:round(v,4) for k,v in singles.items()},
                  'ensemble':{k:round(v,4) for k,v in ens_auc.items()},'best_single':best_single,
                  'rank_vs_best':{'delta':round(float(obs),4),'ci':[round(float(lo),4),round(float(hi),4)],'p':round(float(pv),4)},
                  'median_vs_best':{'delta':round(float(obs2),4),'ci':[round(float(lo2),4),round(float(hi2),4)],'p':round(float(pv2),4)},
                  'prevalence':round(float(prev),3),'calibration':cal}
json.dump(results,open(os.path.join(D,'ensemble_result.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print("\nWROTE ensemble_result.json")
