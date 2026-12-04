import sys, os, json, concurrent.futures as cf
sys.path.insert(0, r'D:\CTIA')
from modules.fulltext import analyze

DS = json.load(open(r'D:\CTIA\data\audit_dataset.json', encoding='utf-8'))
trials = DS['trials']
cache_path = r'D:\CTIA\data\fulltext_cache.json'
cache = json.load(open(cache_path, encoding='utf-8')) if os.path.exists(cache_path) else {}

def run(group, k):
    def work(t):
        pm = str(t.get('pmid') or ''); doi = t.get('doi') or ''
        key = pm or doi
        r = cache.get(key)
        if r is None:
            r = analyze(pmid=pm or None, doi=doi or None); cache[key] = r
            json.dump(cache, open(cache_path, 'w', encoding='utf-8'))
        return r
    sub = [t for t in trials if t.get('label') == group][:k]
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        rs = list(ex.map(work, sub))
    n = len(rs)
    fetched = sum(1 for r in rs if r.get('carma'))
    flagged = sum(1 for r in rs if (r.get('carma') or {}).get('flags'))
    pairs = sum(r.get('n_pairs', 0) for r in rs)
    print(f"{group:12s} n={n} fetched={fetched} extracted_pairs>0={sum(1 for r in rs if r.get('n_pairs',0)>0)} "
          f"CARMA_flagged={flagged}/{n} ({100*flagged//max(n,1)}%) total_pairs={pairs}")
    return flagged, n

run('problematic', 30)
cl_f, cl_n = run('clean', 15)
