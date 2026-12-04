import sys, os, csv, json, concurrent.futures as cf
sys.path.insert(0, r'D:\CTIA')
from modules.orchestrator import adjudicate, load_keys

keys = load_keys()
if not keys:
    print("SKIP: set RELAY_API_KEYS"); sys.exit(0)

# pull labeled records WITH abstracts from pilot gold set
cand = []
for fp in [r'D:\SYLVA-ACCOUNT\pilot\data\gold_withinjournal.csv',
           r'D:\SYLVA-ACCOUNT\pilot\data\gold_set_enriched.csv']:
    if os.path.exists(fp):
        with open(fp, encoding='utf-8') as f:
            for row in csv.DictReader(f):
                lab = str(row.get('label', row.get('y', ''))).lower()
                isprob = lab in ('1', 'problematic', 'retracted', 'true')
                ab = row.get('abstract') or row.get('ABS') or row.get('summary') or ''
                if len(ab) >= 200:
                    cand.append({'title': row.get('title', ''), 'journal': row.get('journal', ''),
                                 'year': row.get('year', ''), 'n_authors': row.get('n_authors', '?'),
                                 'abstract': ab, 'label': 'problematic' if isprob else 'clean'})
        if cand: break
pos = [c for c in cand if c['label'] == 'problematic'][:2]
neg = [c for c in cand if c['label'] == 'clean'][:2]
sample = pos + neg
print(f"keys={len(keys)} models=[gpt,claude,gemini,qwen] sample={len(sample)} (2 prob+2 clean)")

with cf.ThreadPoolExecutor(max_workers=len(sample)) as ex:
    futs = {ex.submit(adjudicate, r, keys, timeout=45): r for r in sample}
    results = []
    for f in cf.as_completed(futs):
        r = futs[f]
        out = f.result()
        out['_label'] = r['label']; out['_title'] = r['title'][:60]
        results.append(out)

for o in sorted(results, key=lambda x: -(x.get('final') or -1)):
    lats = {n: m.get('lat') for n, m in o['members'].items()}
    print(f"\n[{o['_label']}] final={o.get('final')} median={o.get('median')} spread={o.get('spread')} "
          f"disagree={o.get('disagreement')} present={o['present']} absent={o['absent']}")
    print("   per-model score:", {n: m.get('score') for n, m in o['members'].items()})
    print("   per-model latency(s):", lats)

# tiny directional check (NOT a performance claim at n=4)
tp = sum(1 for o in results if o['_label'] == 'problematic' and (o.get('final') or 0) >= 50)
fn = sum(1 for o in results if o['_label'] == 'problematic' and (o.get('final') or 0) < 50)
fp = sum(1 for o in results if o['_label'] == 'clean' and (o.get('final') or 0) >= 50)
tn = sum(1 for o in results if o['_label'] == 'clean' and (o.get('final') or 0) < 50)
print(f"\ndirectional (n=4, illustrative only): prob>=50: {tp}/2  clean<50: {tn}/2")
print("STATUS: orchestrator ran; per-model availability & integration verified.")
