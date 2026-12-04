import json, os, csv, numpy as np
np.random.seed(11)
D=r'D:\SYLVA-ACCOUNT\pilot\data'
gold=list(csv.DictReader(open(os.path.join(D,'gold_withinjournal.csv'),encoding='utf-8')))
PM={r['pmid']:(1 if str(r['label']).lower()=='problematic' else 0, r['journal']) for r in gold}
def load_plain(fn):
    j=json.load(open(os.path.join(D,fn),encoding='utf-8'))
    return {str(k):v['problematic_score'] for k,v in j.items() if isinstance(v,dict) and isinstance(v.get('problematic_score'),(int,float))}
def load_gpt():
    j=json.load(open(os.path.join(D,'ria_cache.json'),encoding='utf-8')); out={}
    for k,v in j.items():
        b=k.split('#')[0]
        if b in PM and isinstance(v,dict) and isinstance(v.get('problematic_score'),(int,float)): out.setdefault(b,[]).append(v['problematic_score'])
    return {k:float(np.mean(v)) for k,v in out.items()}
S={'gpt':load_gpt(),'claude':load_plain('wj_claude-sonnet-4-6_ria.json'),'gemini':load_plain('wj_gemini-3-pro-preview_ria.json')}
need=['gpt','claude','gemini']; pms=[p for p in PM if all(p in S[m] for m in need)]
y=np.array([PM[p][0] for p in pms]); jr=np.array([PM[p][1] for p in pms])
X=np.column_stack([[S[m][p] for p in pms] for m in need])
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
def wauc(y,jr,s):
    num=den=0.0
    for j in set(jr):
        m=jr==j
        if 0<y[m].sum()<m.sum(): num+=auc(y[m],s[m])*m.sum(); den+=m.sum()
    return num/den if den else float('nan')
def fit_logit(Xa,ya,lam=1.0,iters=200):
    Xb=np.column_stack([np.ones(len(Xa)),Xa]); w=np.zeros(Xb.shape[1])
    R=np.eye(Xb.shape[1])*lam; R[0,0]=0
    for _ in range(iters):
        p=1/(1+np.exp(-Xb@w)); g=Xb.T@(ya-p)+R@w; H=Xb.T@(Xb*(p*(1-p))[:,None])+R
        try: step=np.linalg.solve(H,g)
        except np.linalg.LinAlgError: break
        w=w+step
        if np.max(np.abs(step))<1e-8: break
    return w
def predict_logit(Xa,w):
    Xb=np.column_stack([np.ones(len(Xa)),Xa]); return 1/(1+np.exp(-Xb@w))
base=wauc(y,jr,X[:,0])
print('n=%d pos=%d gpt single=%.3f'%(len(pms),y.sum(),base))
# stratified 5-fold CV stacking (by journal to keep strata)
folds=np.zeros(len(y),dtype=int)
for j in set(jr):
    ix=np.where(jr==j)[0]; np.random.shuffle(ix)
    folds[ix]=np.arange(len(ix))%5
proba=np.zeros(len(y))
mu=X.mean(0); sd=X.std(0)+1e-9
Xs=(X-mu)/sd
for f in range(5):
    tr=folds!=f; te=folds==f
    w=fit_logit(Xs[tr],y[tr])
    proba[te]=predict_logit(Xs[te],w)
stack=wauc(y,jr,proba)
# bootstrap diff vs gpt
idx_by_j={j:np.where(jr==j)[0] for j in set(jr)}; diffs=[]
for _ in range(1000):
    pick=[]
    for j,ix in idx_by_j.items(): pick+=list(ix[np.random.randint(0,len(ix),len(ix))])
    pick=np.array(pick)
    a=wauc(y[pick],jr[pick],proba[pick]); b=wauc(y[pick],jr[pick],X[pick,0])
    if not np.isnan(a) and not np.isnan(b): diffs.append(a-b)
diffs=np.array(diffs); obs=stack-base
p=2*min((diffs<=0).mean(),(diffs>=0).mean())
print(' STACKING (numpy LR, 5-fold CV) within-journal AUC=%.3f  Δ vs gpt=%+.3f CI[%.3f,%.3f] p=%.4f'%(
      stack,obs,np.percentile(diffs,2.5),np.percentile(diffs,97.5),p))
wfull=fit_logit(Xs,y)
print('   learned coefs (intercept,gpt,claude,gemini):', np.round(wfull,3))
print('   => gpt dominates' if abs(wfull[1])>=max(abs(wfull[2]),abs(wfull[3])) else '   => mixed')
json.dump({'n':len(pms),'gpt':round(float(base),4),'stacking_cv':round(float(stack),4),
           'delta':round(float(obs),4),'ci':[round(float(np.percentile(diffs,2.5)),4),round(float(np.percentile(diffs,97.5)),4)],
           'p':round(float(p),4),'coefs':np.round(wfull,3).tolist()},open(os.path.join(D,'stacking_result.json'),'w'),indent=1)
print('WROTE stacking_result.json')
