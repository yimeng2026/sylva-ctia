"""CTIA 后端：零依赖标准库 HTTP 服务（REST API + 静态前端）。

运行：python server.py [端口，默认 8770]
浏览器打开 http://localhost:8770
"""
import json, os, sys, io
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = json.load(open(os.path.join(ROOT, 'data/audit_dataset.json'), encoding='utf-8'))
TRIALS = DATA['trials']
IDX = {t['pmid']: t for t in TRIALS}
POS = [t['signals']['ria_score'] for t in TRIALS if t['signals']['ria_score'] is not None and t['label'] == 'problematic']
NEG = [t['signals']['ria_score'] for t in TRIALS if t['signals']['ria_score'] is not None and t['label'] == 'clean']

def quantile_desc(sorted_desc, q):  # simple percentile on pos scores
    return sorted_desc

def triage(pi, recall):
    pos = sorted(POS, reverse=True)
    if not pos: return {}
    idx = max(0, min(len(pos)-1, int(round((1-recall)*len(pos)))))
    thr = pos[idx]
    tpr = sum(1 for x in POS if x >= thr)/len(POS)
    fpr = sum(1 for x in NEG if x >= thr)/len(NEG) if NEG else 0
    flag = pi*tpr + (1-pi)*fpr
    ppv = (pi*tpr/flag) if flag > 0 else 0
    return {'pi': pi, 'recall': round(tpr, 3), 'threshold': thr, 'ppv': round(ppv, 3),
            'flagrate': round(flag, 4), 'NRR': round(1/ppv, 1) if ppv > 0 else None,
            'per_1000_reviewed': round(flag*1000)}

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
        self.send_header('Content-Type', ctype+'; charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        u = urlparse(self.path); path = u.path; q = parse_qs(u.query)
        if path in ('/', '/index.html'):
            return self._file(os.path.join(ROOT, 'web/index.html'), 'text/html')
        if path.endswith('.js'): return self._file(os.path.join(ROOT, 'web/'+os.path.basename(path)), 'application/javascript')
        if path.endswith('.css'): return self._file(os.path.join(ROOT, 'web/'+os.path.basename(path)), 'text/css')
        if path == '/api/summary':
            return self._send(200, {'meta': DATA['meta'], 'summary': DATA['summary'],
                                    'evaluation': DATA['evaluation'], 'journals': jset()})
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
                      'label': t['label']} for t in rows[off:off+lim]]
            return self._send(200, {'total': len(rows), 'items': brief})
        if path.startswith('/api/trial/'):
            pmid = path.split('/')[-1]
            return self._send(200, IDX.get(pmid, {'error': 'not found'}))
        if path == '/api/triage':
            pi = float(q.get('pi', ['0.05'])[0]); rec = float(q.get('recall', ['0.8'])[0])
            return self._send(200, triage(pi, rec))
        return self._send(404, {'error': 'not found'})
    def _file(self, fp, ct):
        if not os.path.exists(fp): return self._send(404, {'error': 'missing ' + fp})
        with open(fp, 'rb') as f: return self._send(200, f.read(), ct)

if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8770
    print(f'CTIA serving {DATA["meta"]["n_trials"]} trials on http://localhost:{port}')
    ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
