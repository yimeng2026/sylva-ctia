import sys, os, json, concurrent.futures as cf
sys.path.insert(0, r'D:\CTIA')
from modules.fulltext import analyze

DS = json.load(open(r'D:\CTIA\data\audit_dataset.json', encoding='utf-8'))
trials = DS['trials']
prob = [t for t in trials if t.get('label') == 'problematic'][:30]

cache_path = r'D:\CTIA\data\fulltext_cache.json'
cache = json.load(open(cache_path, encoding='utf-8')) if os.path.exists(cache_path) else {}

def work(t):
    pm = str(t.get('pmid') or ''); doi = t.get('doi') or ''
    if pm in cache: return t, cache[pm]
    r = analyze(pmid=pm or None, doi=doi or None)
    cache[pm or doi] = r
    return t, r

results = []
with cf.ThreadPoolExecutor(max_workers=6) as ex:
    for t, r in ex.map(work, prob):
        results.append((t, r))
        json.dump(cache, open(cache_path, 'w', encoding='utf-8'))  # resumable

n = len(results)
has_pmcid = sum(1 for _, r in results if r.get('has_pmcid'))
fetched = sum(1 for _, r in results if r.get('carma'))
with_pairs = sum(1 for _, r in results if r.get('n_pairs', 0) > 0)
flagged = sum(1 for _, r in results if r.get('carma', {}) and r['carma'].get('flags'))
tot_pairs = sum(r.get('n_pairs', 0) for _, r in results)
print(f"sample={n} retracted RCTs (Hindawi/Wiley-heavy)")
print(f"  found in EuropePMC w/ PMCID : {has_pmcid}/{n}  ({100*has_pmcid//max(n,1)}%)")
print(f"  full-text XML fetched       : {fetched}/{n}")
print(f"  >=1 mean±SD pair extracted  : {with_pairs}/{n}   (total pairs={tot_pairs})")
print(f"  CARMA FLAGGED (any signal)  : {flagged}/{n}")
print("\nper-record CARMA:")
for t, r in results[:12]:
    c = r.get('carma') or {}
    print(f"  PMID {str(t.get('pmid'))[:9]:9s} pairs={c.get('n_pairs','-'):>3} {c.get('status','-'):13s} flags={c.get('flags', [])} reason={r.get('reason','')}")
