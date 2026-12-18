"""Servidor local que imita o Cloudflare Pages: /x/ -> /x/index.html, /x -> 308 /x/, inexistente -> 404.html com status 404."""
import http.server, os, sys
RAIZ = os.path.abspath(sys.argv[1]); PORTA = int(sys.argv[2])
TIPOS = {'.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.json': 'application/json',
         '.xml': 'application/xml', '.txt': 'text/plain', '.webp': 'image/webp', '.png': 'image/png', '.svg': 'image/svg+xml'}
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def envia(self, cod, caminho):
        b = open(caminho, 'rb').read()
        self.send_response(cod); self.send_header('Content-Type', TIPOS.get(os.path.splitext(caminho)[1], 'application/octet-stream'))
        self.send_header('Content-Length', str(len(b))); self.end_headers()
        if self.command != 'HEAD': self.wfile.write(b)
    def do_GET(self):
        p = self.path.split('?')[0].split('#')[0]
        f = os.path.normpath(os.path.join(RAIZ, p.lstrip('/')))
        if not f.startswith(RAIZ): return self.envia(404, f'{RAIZ}/404.html')
        if p.endswith('/') and os.path.isfile(os.path.join(f, 'index.html')): return self.envia(200, os.path.join(f, 'index.html'))
        if not p.endswith('/') and os.path.isdir(f) and os.path.isfile(os.path.join(f, 'index.html')):
            self.send_response(308); self.send_header('Location', p + '/'); self.end_headers(); return
        if os.path.isfile(f) and not p.endswith('/'): return self.envia(200, f)
        return self.envia(404, f'{RAIZ}/404.html')
    do_HEAD = do_GET
http.server.ThreadingHTTPServer(('127.0.0.1', PORTA), H).serve_forever()
