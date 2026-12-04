import sys, json, concurrent.futures as cf
sys.path.insert(0, r'D:\CTIA')
from modules.xref import reconcile, crossref_retraction

DS = json.load(open(r'D:\CTIA\data\audit_dataset.json', encoding='utf-8'))
trials = DS['trials']
prob = [{'doi': t.get('doi'), 'label': t.get('label'), 'title': t.get('title')}
        for t in trials if t.get('label') == 'problematic' and t.get('doi')][:25]
clean = [{'doi': t.get('doi'), 'label': t.get('label'), 'title': t.get('title')}
         for t in trials if t.get('label') == 'clean' and t.get('doi')][:15]

print("reconcile retracted group (n=%d)" % len(prob))
r1 = reconcile(prob)
print("  CrossRef found %d/%d ; agree=%d disagree=%d ; agreement_rate=%.2f"
      % (r1['xref_found'], r1['n'], r1['agree'], r1['disagree'], r1['agreement_rate']))
dis = [x for x in r1['rows'] if x['status'] == 'DISAGREE']
print("  DISAGREE (ours=retracted, CrossRef says not / no claim):", len(dis))
for x in dis[:5]:
    print("    ", x['doi'], 'ours=', x['ours'], 'theirs=', x['theirs'])

print("\nreconcile clean group (n=%d)" % len(clean))
r2 = reconcile(clean)
print("  CrossRef found %d/%d ; agree=%d disagree=%d ; agreement_rate=%.2f"
      % (r2['xref_found'], r2['n'], r2['agree'], r2['disagree'], r2['agreement_rate']))
# how many clean are ACTUALLY flagged retracted by CrossRef (would be new discoveries)
disc = [x for x in r2['rows'] if x['status'] == 'DISAGREE' and x['theirs']]
print("  clean-but-CrossRef-retracted (potential missed):", len(disc))
