import json, urllib.request, sys
B='http://127.0.0.1:8770'
def call(method, path, body=None, tok=None, want=None):
    data=json.dumps(body).encode() if body is not None else None
    req=urllib.request.Request(B+path, data=data, method=method)
    req.add_header('Content-Type','application/json')
    if tok: req.add_header('X-Auth-Token', tok)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            code=r.getcode(); j=json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        code=e.code
        try: j=json.loads(e.read().decode())
        except: j={}
    ok = (want is None or code==want)
    print(('PASS' if ok else 'FAIL'), f"{method} {path} -> {code}", (str(j)[:120]))
    return j, code

ok=True
# 1) login admin
a,_=call('POST','/api/login',{'username':'admin','password':'ctia-demo'})
tok_admin=a.get('token')
ok=ok and bool(tok_admin)
# 2) login viewer
v,_=call('POST','/api/login',{'username':'viewer','password':'ctia-demo'})
tok_viewer=v.get('token')
ok=ok and bool(tok_viewer)
# 3) admin audit verify (chain intact)
j,c=call('GET','/api/audit/verify',tok=tok_admin,want=200)
ok=ok and j.get('intact')==True
# 4) viewer adjudicate -> 403 forbidden
_,c=call('POST','/api/adjudicate',{'pmid':'36225985','decision':'keep'},tok=tok_viewer,want=403)
ok=ok and c==403
# 5) reviewer adjudicate -> 200
rv,_=call('POST','/api/login',{'username':'reviewer','password':'ctia-demo'})
j,c=call('POST','/api/adjudicate',{'pmid':'36225985','decision':'escalate','note':'smoke'},tok=rv.get('token'),want=200)
ok=ok and j.get('ok')==True
# 6) unauthenticated adjudicate -> 401
_,c=call('POST','/api/adjudicate',{'pmid':'x'},want=401)
ok=ok and c==401
# 7) audit list shows events incl the adjudicate + deny
j,c=call('GET','/api/audit/list?n=10',tok=tok_admin,want=200)
acts=[e['action'] for e in j.get('entries',[])]
ok=ok and ('trial.adjudicate' in acts or 'authz.deny' in acts)
# 8) fulltext cached
j,c=call('GET','/api/fulltext/36225985',tok=tok_admin,want=200)
ok=ok and (j.get('has_pmcid')==True)
# 9) verify chain STILL intact after writes (append-only, monotonic)
j,_=call('GET','/api/audit/verify',tok=tok_admin)
ok=ok and j.get('intact')==True
print('\nSMOKE', 'ALL PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)
