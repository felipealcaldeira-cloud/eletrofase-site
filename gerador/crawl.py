"""Robô de conferência: rastreia o site a partir da home seguindo só links <a href> e confere o que o Google olha."""
import re, sys, json, collections, urllib.request, urllib.error, time
from html.parser import HTMLParser
BASE = sys.argv[1].rstrip('/'); DOM = sys.argv[2].rstrip('/')

class Noredir(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None
op = urllib.request.build_opener(Noredir)
def get(u):
    t = time.time()
    try: r = op.open(BASE + u, timeout=10); return r.status, r.read().decode('utf-8', 'replace'), r.headers, time.time() - t
    except urllib.error.HTTPError as e: return e.code, e.read().decode('utf-8', 'replace'), e.headers, time.time() - t

class P(HTMLParser):
    def __init__(s): super().__init__(); s.links, s.imgs, s.meta, s.canon, s.title, s.h1, s.ld, s._t, s._ld = [], [], {}, None, '', 0, [], False, False
    def handle_starttag(s, tag, a):
        a = dict(a)
        if tag == 'a' and 'href' in a: s.links.append(a['href'])
        elif tag == 'img': s.imgs.append(a)
        elif tag == 'meta' and 'name' in a: s.meta[a['name']] = a.get('content', '')
        elif tag == 'link' and a.get('rel') == 'canonical': s.canon = a.get('href')
        elif tag == 'title': s._t = True
        elif tag == 'h1': s.h1 += 1
        elif tag == 'script' and a.get('type') == 'application/ld+json': s._ld = True; s.ld.append('')
    def handle_endtag(s, tag):
        if tag == 'title': s._t = False
        if tag == 'script': s._ld = False
    def handle_data(s, d):
        if s._t: s.title += d
        if s._ld: s.ld[-1] += d

fila, visto, prob = ['/'], set(['/']), collections.defaultdict(list)
titulos, descs, tempos, entrou = collections.defaultdict(list), collections.defaultdict(list), [], collections.Counter()
while fila:
    u = fila.pop()
    st, body, hd, dt = get(u); tempos.append(dt)
    if st != 200: prob[f'status {st}'].append(u); continue
    if 'text/html' not in hd.get('Content-Type', ''): continue
    p = P(); p.feed(body)
    rob = p.meta.get('robots', '')
    if 'noindex' in rob and u not in ('/carrinho/', '/busca/'): prob['noindex inesperado'].append(u)
    if 'noindex' not in rob:
        if p.canon != DOM + u: prob['canônica errada'].append(f'{u} -> {p.canon}')
        titulos[p.title].append(u); descs[p.meta.get('description', '')].append(u)
        if not p.meta.get('description'): prob['sem description'].append(u)
        if len(p.title) > 70: prob['título > 70 caracteres'].append(f'{len(p.title)} {u}')
    if p.h1 != 1: prob['h1 != 1'].append(u)
    for im in p.imgs:
        if not im.get('alt'): prob['imagem sem alt'].append(f"{u} {im.get('src')}")
        if not (im.get('width') and im.get('height')): prob['imagem sem width/height'].append(f"{u} {im.get('src')}")
    for j in p.ld:
        try: json.loads(j)
        except Exception as e: prob['JSON-LD inválido'].append(u)
    for h in p.links:
        if h.startswith(('http', 'mailto:', 'tel:')) or h.startswith('#'): continue
        if '#' in h: prob['link com #'].append(f'{u} -> {h}')
        h = h.split('#')[0]
        entrou[h] += 1
        if h not in visto: visto.add(h); fila.append(h)

# imagens e assets referenciados (amostra completa por HEAD)
sm = re.findall(r'<loc>([^<]+)</loc>', get('/sitemap-paginas.xml')[1] + get('/sitemap-produtos.xml')[1])
sm_paths = {x.replace(DOM, '') for x in sm}
for x in sorted(sm_paths - visto): prob['no sitemap mas sem link apontando (órfã)'].append(x)
for x in sorted(v for v in visto if v not in sm_paths and v not in ('/carrinho/', '/busca/')): prob['rastreável mas fora do sitemap'].append(x)
for t, us in titulos.items():
    if len(us) > 1: prob['título duplicado'].append(f'{t!r} em {len(us)} páginas: {us[:3]}')
for t, us in descs.items():
    if len(us) > 1: prob['description duplicada'].append(f'{len(us)} páginas: {us[:3]}')
# testes pontuais
for u, esperado in [('/nao-existe/', 404), ('/produtos/xyz-1/', 404), ('/departamentos/lampadas', 308), ('/robots.txt', 200), ('/sitemap.xml', 200)]:
    st = get(u)[0]
    if st != esperado: prob['teste de status'].append(f'{u}: {st} (esperado {esperado})')
print(f'páginas rastreadas: {len(visto)} | no sitemap: {len(sm_paths)} | tempo médio local: {sum(tempos)/len(tempos)*1000:.1f} ms')
for k, v in prob.items(): print(f'\n[{k}] {len(v)}'); [print('  ', x) for x in v[:6]]
print('\nPROBLEMAS:', sum(len(v) for v in prob.values()))
