"""CTIA 后端：零依赖标准库 HTTP 服务（REST API + 静态前端 + RBAC + 审计 + 在线编排 + 全文/交叉核对）。

运行：python server.py [端口，默认 8770]
浏览器打开 http://localhost:8770

演示账号（仅本机演示用；users.json 不入库，生产请对接机构 IdP/SSO）：
  admin / ctia-demo   （全权限）
  reviewer / ctia-demo（可复核 adjudicate）
  auditor / ctia-demo （只读 + 审计导出/校验）
  viewer / ctia-demo  （只读 + 分诊）
"""
import json, os, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from modules.access import AccessControl, ROLES
from modules import orchestrator as orch
from modules import fulltext as ft
from modules import xref as xr

DATA = json.load(open(os.path.join(ROOT, 'data/audit_dataset.json'), encoding='utf-8'))
TRIALS = DATA['trials']
IDX = {t['pmid']: t for t in TRIALS}
POS = [t['signals']['ria_score'] for t in TRIALS if t['signals']['ria_score'] is not None and t['label'] == 'problematic']
NEG = [t['signals']['ria_score'] for t in TRIALS if t['signals']['ria_score'] is not None and t['label'] == 'clean']

# fulltext CARMA sample results (precomputed, honest coverage)
FT_SAMPLE = {}
_fcp = os.path.join(ROOT, 'data/fulltext_cache.json')
if os.path.exists(_fcp):
    FT_SAMPLE = json.load(open(_fcp, encoding='utf-8'))

AC = AccessControl(os.path.join(ROOT, 'data/users.json'),
                   os.path.join(ROOT, 'data/audit.jsonl'))
if not AC._load():
    DEMO_PW = os.environ.get('CTIA_DEMO_PASSWORD', 'ctia-demo')
    for u, r in [('admin', 'admin'), ('reviewer', 'reviewer'), ('auditor', 'auditor'), ('viewer', 'viewer')]:
        AC.create_user('SYSTEM', u, DEMO_PW, r)


def triage(pi, recall):
    pos = sorted(POS, reverse=True)
    if not pos: return {}
    idx = max(0, min(len(pos) - 1, int(round((1 - recall) * len(pos)))))
    thr = pos[idx]
    tpr = sum(1 for x in POS if x >= thr) / len(POS)
    fpr = sum(1 for x in NEG if x >= thr) / len(NEG) if NEG else 0
    flag = pi * tpr + (1 - pi) * fpr
    ppv = (pi * tpr / flag) if flag > 0 else 0
    return {'pi': pi, 'recall': round(tpr, 3), 'threshold': thr, 'ppv': round(ppv, 3),
            'flagrate': round(flag, 4), 'NRR': round(1 / ppv, 1) if ppv > 0 else None,
            'per_1000_reviewed': round(flag * 1000)}


def jset():
    out = {}
    for t in TRIALS:
        out.setdefault(t['journal'], {'n': 0, 'susp': 0})
        out[t['journal']]['n'] += 1
        if (t['signals']['ria_score'] or 0) >= 78: out[t['journal']]['susp'] += 1
    return out


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _send(self, code, body, ctype='application/json'):
        b = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', ctype + '; charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers(); self.wfile.write(b)

    def _file(self, fp, ct):
        if not os.path.exists(fp): return self._send(404, {'error': 'missing ' + fp})
        with open(fp, 'rb') as f: return self._send(200, f.read(), ct)

    def _body(self):
        n = int(self.headers.get('Content-Length', 0) or 0)
        raw = self.rfile.read(n) if n else b'{}'
        try: return json.loads(raw.decode('utf-8'))
        except Exception: return {}

    def _tok(self):
        return self.headers.get('X-Auth-Token') or (self.headers.get('Authorization', '').replace('Bearer ', ''))

    def _require(self, action):
        ok, s, why = AC.authorize(self._tok(), action)
        if not ok:
            self._send(401 if why == 'unauthenticated' else 403, {'error': why})
        return ok, s

    def do_GET(self):
        u = urlparse(self.path); path = u.path; q = parse_qs(u.query)
        if path in ('/', '/index.html'):
            return self._file(os.path.join(ROOT, 'web/index.html'), 'text/html')
        if path.endswith('.html'): return self._file(os.path.join(ROOT, 'web/' + os.path.basename(path)), 'text/html')
        if path.endswith('.js'): return self._file(os.path.join(ROOT, 'web/' + os.path.basename(path)), 'application/javascript')
        if path.endswith('.css'): return self._file(os.path.join(ROOT, 'web/' + os.path.basename(path)), 'text/css')
        if path == '/api/summary':
            return self._send(200, {'meta': DATA['meta'], 'summary': DATA['summary'],
                                    'evaluation': DATA['evaluation'], 'journals': jset(),
                                    'roles': list(ROLES),
                                    'fulltext_coverage': {'sampled': len(FT_SAMPLE), 'with_pmcid': sum(1 for v in FT_SAMPLE.values() if v.get('has_pmcid'))}})
        if path == '/api/trials':
            tier = q.get('tier', [None])[0]; jr = q.get('journal', [None])[0]
            kw = (q.get('q', [''])[0]).lower(); srt = q.get('sort', ['risk'])[0]
            lim = int(q.get('limit', [50])[0]); off = int(q.get('offset', [0])[0])
            rows = TRIALS
            if tier: rows = [t for t in rows if t['tier'] == tier]
            if jr: rows = [t for t in rows if t['journal'] == jr]
            if kw: rows = [t for t in rows if kw in (t['title'] or '').lower() or kw in (t['journal'] or '').lower() or kw in t['pmid']]
            key = (lambda t: -(t['final_risk'] or -1)) if srt == 'risk' else (lambda t: -(t['signals']['carma']['carma'] if t['signals']['carma']['carma'] is not None else -1))
            rows = sorted(rows, key=key)
            brief = [{'pmid': t['pmid'], 'title': (t['title'] or '')[:150], 'journal': t['journal'],
                      'year': t['year'], 'tier': t['tier'], 'final_risk': t['final_risk'],
                      'ria': t['signals']['ria_score'], 'bare': t['signals']['bare_score'],
                      'wjp': t['within_journal_percentile'], 'decision': t['signals']['decision'],
                      'carma': t['signals']['carma']['carma'], 'carma_flag': t['signals']['carma']['flag'],
                      'label': t['label']} for t in rows[off:off + lim]]
            return self._send(200, {'total': len(rows), 'items': brief})
        if path.startswith('/api/trial/'):
            return self._send(200, IDX.get(path.split('/')[-1], {'error': 'not found'}))
        if path == '/api/triage':
            return self._send(200, triage(float(q.get('pi', ['0.05'])[0]), float(q.get('recall', ['0.8'])[0])))
        # RBAC-gated reads
        if path == '/api/audit/verify':
            if not self._require('audit.verify')[0]: return
            good, seq, why = AC.audit.verify()
            return self._send(200, {'intact': good, 'first_bad_seq': seq, 'reason': why, 'entries': AC.audit._count()})
        if path == '/api/audit/list':
            if not self._require('audit.verify')[0]: return
            n = int(q.get('n', ['20'])[0])
            p = os.path.join(ROOT, 'data/audit.jsonl')
            lines = open(p, encoding='utf-8').read().splitlines() if os.path.exists(p) else []
            return self._send(200, {'entries': [json.loads(l) for l in lines[-n:]][::-1]})
        if path.startswith('/api/fulltext/'):
            if not self._require('trials.read')[0]: return
            pmid = path.split('/')[-1]
            if pmid in FT_SAMPLE: return self._send(200, FT_SAMPLE[pmid])
            return self._send(200, ft.analyze(pmid=pmid))
        if path == '/api/xref':
            if not self._require('trials.read')[0]: return
            doi = q.get('doi', [None])[0]
            return self._send(200, xr.crossref_retraction(doi) if doi else {'error': 'need doi'})
        return self._send(404, {'error': 'not found'})

    def do_POST(self):
        path = urlparse(self.path).path
        b = self._body()
        if path == '/api/login':
            tok = AC.login(b.get('username', ''), b.get('password', ''))
            if not tok: return self._send(401, {'error': 'bad_credentials'})
            who = AC.whoami(tok)
            return self._send(200, {'token': tok, 'user': who['user'], 'role': who['role'],
                                    'permissions': sorted(ROLES[who['role']])})
        if path == '/api/orchestrate':
            if not self._require('trials.read')[0]: return
            t = IDX.get(str(b.get('pmid')))
            if not t: return self._send(404, {'error': 'unknown pmid'})
            keys = orch.load_keys()
            if not keys: return self._send(200, {'status': 'NO_KEYS', 'hint': 'set RELAY_API_KEYS'})
            return self._send(200, orch.adjudicate(t, keys, timeout=int(b.get('timeout', 45))))
        if path == '/api/adjudicate':
            if not self._require('trials.adjudicate')[0]: return
            s = self._require('trials.adjudicate')[1]
            AC.audit.append(s['user'], 'trial.adjudicate',
                           {'pmid': b.get('pmid'), 'decision': b.get('decision'), 'note': b.get('note', '')[:200]})
            return self._send(200, {'ok': True, 'actor': s['user']})
        return self._send(404, {'error': 'not found'})


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8770
    print(f'CTIA serving {DATA["meta"]["n_trials"]} trials on http://localhost:{port}')
    print('demo users: admin/reviewer/auditor/viewer ; password from CTIA_DEMO_PASSWORD or "ctia-demo"')
    ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
