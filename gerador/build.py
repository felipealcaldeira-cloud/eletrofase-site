"""Gera o site estático da Eletro Fase a partir de produtos.json, meta.json e das fotos extraídas.
Uso: python3 build.py <pasta-dados> <pasta-saida>"""
import json, os, re, sys, shutil, unicodedata, html, datetime
from PIL import Image
import config as C

SRC, OUT = sys.argv[1], sys.argv[2]
AQUI = os.path.dirname(os.path.abspath(__file__))
HOJE = datetime.date.today().isoformat()
D = C.DOMINIO.rstrip('/')
esc = lambda s: html.escape(str(s), quote=True)
CORES = ['Preto', 'Azul', 'Vermelho', 'Verde', 'Amarelo', 'Branco', 'Cinza', 'Marrom', 'Laranja', 'Rosa', 'Violeta']

def norm(s): return unicodedata.normalize('NFD', str(s)).encode('ascii', 'ignore').decode().lower()
def slug(s): return re.sub(r'[^a-z0-9]+', '-', norm(s)).strip('-')
def cores_de(n):
    for w in n.split(' '):
        if '/' in w and all(c in CORES for c in w.split('/')): return w.split('/')
def sem_cores(n):
    c = cores_de(n)
    return re.sub(r'\s{2,}', ' ', n.replace('/'.join(c), '')).strip() if c else n
def brl(c): return 'R$ ' + f'{c/100:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
UN = {'m': 'metro', 'un': 'unidade', 'cx': 'caixa', 'pct': 'pacote', 'par': 'par', 'conj.': 'conjunto'}

meta = json.load(open(f'{SRC}/meta.json'))
CATS = {c['id']: c for c in meta['categorias']}
ATUAL = meta['atualizado'][:10]
ATUAL_BR = '/'.join(reversed(ATUAL.split('-')))
P = []
for rk, a in enumerate(json.load(open(f'{SRC}/produtos.json'))):
    p = dict(c=a[0], n=a[1], b=a[2], k=a[3], p=a[5], u=a[6], m=a[7], r=a[8], o=a[9], f=bool(a[10]), rk=rk)
    p['nome'] = sem_cores(p['n'])
    p['cores'] = cores_de(p['n'])
    p['url'] = f"/produtos/{slug(p['nome'])}-{p['c']}/" if p['f'] else ''
    P.append(p)
COM_FOTO = [p for p in P if p['f']]
POR_CAT = {k: [p for p in P if p['k'] == k] for k in CATS}
CAT_ORD = sorted(CATS.values(), key=lambda c: -len(POR_CAT[c['id']]))

# ---------- fotos ----------
os.makedirs(f'{OUT}/img/p', exist_ok=True); os.makedirs(f'{OUT}/img/g', exist_ok=True)
DIM = {}
for p in COM_FOTO:
    src = f"{SRC}/img/{p['c']}.webp"
    im = Image.open(src); DIM[p['c']] = im.size
    shutil.copyfile(src, f"{OUT}/img/g/{p['c']}.webp")
    t = im.convert('RGBA'); t.thumbnail((240, 240), Image.LANCZOS)
    fundo = Image.new('RGB', (240, 240), 'white'); fundo.paste(t, ((240 - t.width) // 2, (240 - t.height) // 2), t)
    fundo.save(f"{OUT}/img/p/{p['c']}.webp", 'WEBP', quality=72, method=4)

# ---------- peças comuns ----------
LOGO = '<svg viewBox="0 0 40 40" aria-hidden="true"><rect width="40" height="40" rx="9" fill="#fff"/><path d="M7 21c3.2-8.5 6.6-8.5 9.8 0s6.6 8.5 9.8 0 4.8-6.3 6.4-4.8" fill="none" stroke="#1446d9" stroke-width="3.2" stroke-linecap="round"/><circle cx="33" cy="16.2" r="2.4" fill="#f2bf00"/></svg>'
END_VER = f"{C.RUA} · {C.BAIRRO} · {C.CIDADE}/{C.UF}" + (f" · CEP {C.CEP}" if C.CEP else '')
MAPA = C.PERFIL_GOOGLE or 'https://www.google.com/maps/search/?api=1&query=' + re.sub(r'\s+', '+', f'{C.NOME} {C.RUA} {C.BAIRRO} {C.CIDADE} {C.UF}')
WPP_OI = f"https://wa.me/{C.WHATSAPP}?text=" + 'Ol%C3%A1!%20Vim%20pelo%20site%20da%20Eletro%20Fase.'

LOJA = {
    '@type': 'HardwareStore', '@id': D + '/#loja', 'name': C.NOME, 'url': D + '/',
    'logo': D + '/logo.png', 'image': D + '/logo.png', 'telephone': C.TEL_E164,
    'description': 'Loja de material elétrico, iluminação e ventilação em ' + C.CIDADE + '/' + C.UF + '.',
    'address': {k: v for k, v in {'@type': 'PostalAddress', 'streetAddress': C.RUA, 'addressLocality': C.CIDADE,
                'addressRegion': C.UF, 'postalCode': C.CEP, 'addressCountry': 'BR'}.items() if v},
    'openingHoursSpecification': [{'@type': 'OpeningHoursSpecification', 'dayOfWeek': d, 'opens': a, 'closes': f} for d, a, f in C.HORARIOS],
    'foundingDate': C.FUNDACAO, 'founder': {'@type': 'Person', 'name': C.FUNDADOR, 'jobTitle': 'Engenheiro eletricista'},
    'areaServed': [C.CIDADE, C.REGIAO],
    'paymentAccepted': ', '.join(C.PAGAMENTOS), 'currenciesAccepted': 'BRL', 'priceRange': '$$',
    'sameAs': [u for u in [C.INSTAGRAM, C.PERFIL_GOOGLE] if u],
    'hasMap': C.PERFIL_GOOGLE or MAPA,
}

def ld(*objs):
    return ''.join(f'<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", **o}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")}</script>' for o in objs)

def migalhas(itens):
    """itens: [(nome, url_ou_None)]"""
    lis = ''.join(f'<li><a href="{u}">{esc(n)}</a></li>' if u else f'<li aria-current="page">{esc(n)}</li>' for n, u in itens)
    obj = {'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, **({'item': D + u} if u else {})} for i, (n, u) in enumerate(itens)]}
    return f'<ol class="mig">{lis}</ol>', obj

def pagina(caminho, titulo, desc, corpo, extra_ld=(), cat_atual=None, robots='index,follow', og_img=None, social=True):
    can = D + caminho
    deps = ''.join(f'<li><a href="/departamentos/{c["id"]}/"{" aria-current=page" if c["id"] == cat_atual else ""}>{esc(c["nome"])}</a></li>' for c in CAT_ORD)
    rod_deps = ''.join(f'<li><a href="/departamentos/{c["id"]}/">{esc(c["nome"])}</a></li>' for c in CAT_ORD)
    og = f'<meta property="og:image" content="{D}{og_img}">' if og_img else f'<meta property="og:image" content="{D}/logo.png">'
    h = f'''<!DOCTYPE html>
<html lang="pt-BR" data-wpp="{C.WHATSAPP}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(titulo)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{can}">
<meta property="og:type" content="website"><meta property="og:site_name" content="{C.NOME}">
<meta property="og:title" content="{esc(titulo)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{can}">
{og}<meta property="og:locale" content="pt_BR">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/site.css">
<script src="/assets/app.js" defer></script>
{ld(*extra_ld)}
</head>
<body>
<a class="pular" href="#conteudo">Pular para o conteúdo</a>
<div class="util"><div class="wrap"><span>{esc(C.CIDADE)} · {C.UF} · {esc(C.HORARIO_VER)}</span><span>WhatsApp <a href="{WPP_OI}">{C.TEL_VER}</a></span></div></div>
<header class="top"><div class="wrap">
<a class="logo" href="/">{LOGO}<div><b>{C.NOME}</b><span>Material elétrico e iluminação</span></div></a>
<form class="busca" role="search" action="/busca/" method="get"><label class="pular" for="q">Buscar produtos</label><input id="q" name="q" type="search" placeholder="Busque por nome, marca ou código" autocomplete="off"><button type="submit">Buscar</button></form>
<a class="btn-car" href="/carrinho/">Carrinho <span class="n"></span></a>
</div></header>
<nav class="deps" aria-label="Departamentos"><div class="wrap"><ul>{deps}</ul></div></nav>
<main id="conteudo"><div class="wrap">
{corpo}
</div></main>
<footer class="rod"><div class="wrap"><div class="cols">
<div><h2>{C.NOME}</h2><address>{esc(END_VER)}<br>{esc(C.HORARIO_VER)}<br>Telefone e WhatsApp: <a href="{WPP_OI}">{C.TEL_VER}</a><br><a href="{C.INSTAGRAM}" rel="me">Instagram @eletrofasemg</a>{f'<br><a href="{C.PERFIL_GOOGLE}">Avaliações no Google</a>' if C.PERFIL_GOOGLE else ''}<br><a href="{esc(MAPA)}">Como chegar</a></address></div>
<div><h2>Departamentos</h2><ul>{rod_deps}</ul></div>
<div><h2>A loja</h2><ul style="columns:1"><li><a href="/sobre/">Quem somos</a></li><li><a href="/como-comprar/">Como comprar pelo site</a></li><li><a href="/carrinho/">Carrinho</a></li></ul></div>
</div><p class="fim">Preços e estoque do sistema da loja em {ATUAL_BR}. Pagamento no Pix, cartão ou dinheiro. © {datetime.date.today().year} {C.NOME}.</p></div></footer>
</body>
</html>'''
    alvo = OUT + caminho + ('index.html' if caminho.endswith('/') else '')
    os.makedirs(os.path.dirname(alvo), exist_ok=True)
    open(alvo, 'w', encoding='utf-8').write(h)
    return caminho

def card(p, lazy=True):
    att = f'loading="lazy" decoding="async"' if lazy else 'fetchpriority="high"'
    alt = esc(p['nome'] + (f" {p['b']}" if p['b'] else ''))
    if p['url']:
        img = f'<a class="ft" href="{p["url"]}" tabindex="-1" aria-hidden="true"><img src="/img/p/{p["c"]}.webp" alt="{alt}" width="240" height="240" {att}></a>'
        nome = f'<a href="{p["url"]}">{esc(p["nome"])}</a>'
    else:
        img = '<div class="sem">Foto em breve</div>'; nome = esc(p['nome'])
    cs = f'<div class="cod">Cores: {esc(", ".join(p["cores"]))}</div>' if p['cores'] else ''
    return (f'<li><article class="card">{img}<div class="tx">{f"<div class=mc>{esc(p[chr(98)])}</div>" if p["b"] else ""}<h3>{nome}</h3>{cs}<div class="cod">Cód. {p["c"]}</div></div>'
            f'<div class="pe"><p class="preco">{brl(p["p"])}<small>/{esc(p["u"])}</small></p>'
            f'<button class="btn" type="button" data-add="{p["c"]}" data-n="{esc(p["nome"])}" data-p="{p["p"]}" data-u="{esc(p["u"])}" data-url="{p["url"]}">Comprar</button></div></article></li>')

URLS = []  # (caminho, lastmod)

# ---------- início ----------
NT = f'{len(P):,}'.replace(',', '.')
top = sorted(COM_FOTO, key=lambda p: p['rk'])[:12]
tiles = ''.join(f'<li><a href="/departamentos/{c["id"]}/">{esc(c["nome"])}<small>{len(POR_CAT[c["id"]])} produtos</small></a></li>' for c in CAT_ORD)
corpo = f'''<section class="hero"><h1>Material elétrico e iluminação em {esc(C.CIDADE)} e no {C.REGIAO}</h1>
<p>{NT} produtos com preço no site, do fio ao lustre. Monte o carrinho e feche o pedido pelo WhatsApp: retire na loja ou receba com frete combinado.</p>
<a class="btn" href="#mais-vendidos">Ver os mais vendidos</a></section>
<ul class="benef"><li><b>Retire na loja</b><small>{esc(C.BAIRRO)}, {esc(C.CIDADE)}</small></li><li><b>Entrega com frete combinado</b><small>Na região, a combinar pelo WhatsApp</small></li><li><b>Pix, cartão ou dinheiro</b><small>Crédito e débito</small></li><li><b>Atendimento de quem entende</b><small>{esc(C.HORARIO_VER)}</small></li></ul>
<h2>Departamentos</h2><ul class="tiles">{tiles}</ul>
<h2 id="mais-vendidos">Mais vendidos</h2><ul class="grade">{"".join(card(p, i > 3) for i, p in enumerate(top))}</ul>
<section class="caixa" style="margin-top:30px"><h2>Loja de material elétrico em {esc(C.CIDADE)} desde {C.FUNDACAO}</h2>
<p class="lead" style="margin:0">Fundada em {C.FUNDACAO} pelo engenheiro eletricista {C.FUNDADOR}, a {C.NOME} vende material elétrico, iluminação e ventilação em {esc(C.CIDADE)}/{C.UF}: lâmpadas e luminárias LED, fios e cabos, disjuntores, quadros, padrão Cemig, tomadas, chuveiros, ventiladores, eletrodutos e ferramentas. Fica na {esc(C.RUA)}, {esc(C.BAIRRO)}. <a href="/sobre/">Conheça a loja</a> ou veja <a href="/como-comprar/">como comprar pelo site</a>.</p></section>'''
URLS.append((pagina('/', f'{C.NOME} | Material elétrico e iluminação no {C.REGIAO}',
    f'Loja de material elétrico, padrão Cemig e iluminação em {C.CIDADE}, no {C.REGIAO}, desde {C.FUNDACAO}. {NT} produtos com preço, pedido pelo WhatsApp, retirada na loja ou entrega.',
    corpo, [LOJA, {'@type': 'WebSite', '@id': D + '/#site', 'url': D + '/', 'name': C.NOME, 'inLanguage': 'pt-BR', 'publisher': {'@id': D + '/#loja'}}]), HOJE))

# ---------- departamentos ----------
for c in CAT_ORD:
    itens = POR_CAT[c['id']]; npag = max(1, -(-len(itens) // C.POR_PAGINA))
    marcas = sorted({p['b'] for p in itens if p['b']})
    for pg in range(1, npag + 1):
        base = f"/departamentos/{c['id']}/"
        cam = base if pg == 1 else f'{base}pagina/{pg}/'
        fatia = itens[(pg - 1) * C.POR_PAGINA: pg * C.POR_PAGINA]
        mig, mig_ld = migalhas([('Início', '/'), (c['nome'], None if pg == 1 else base)] + ([(f'Página {pg}', None)] if pg > 1 else []))
        navp = ''
        if npag > 1:
            ls = [f'<li><a href="{base if pg - 1 == 1 else f"{base}pagina/{pg - 1}/"}" rel="prev">‹ Anterior</a></li>'] if pg > 1 else []
            for i in range(1, npag + 1):
                u = base if i == 1 else f'{base}pagina/{i}/'
                ls.append(f'<li><span aria-current="page">{i}</span></li>' if i == pg else f'<li><a href="{u}">{i}</a></li>')
            if pg < npag: ls.append(f'<li><a href="{base}pagina/{pg + 1}/" rel="next">Próxima ›</a></li>')
            navp = f'<nav aria-label="Páginas"><ul class="pag">{"".join(ls)}</ul></nav>'
        suf = f' – página {pg}' if pg > 1 else ''
        intro = (f'<p class="lead">{len(itens)} produtos de {esc(c["nome"].lower())} com preço e estoque na {C.NOME}, em {esc(C.CIDADE)}/{C.UF}.'
                 + (f' Marcas: {esc(", ".join(marcas[:12]))}{" e outras" if len(marcas) > 12 else ""}.' if marcas else '')
                 + ' Peça pelo WhatsApp e retire na loja ou receba com frete combinado.</p>') if pg == 1 else f'<p class="lead">Página {pg} de {npag}.</p>'
        corpo = f'{mig}<h1>{esc(c["nome"])}{suf}</h1>{intro}<ul class="grade">{"".join(card(p, i > 3) for i, p in enumerate(fatia))}</ul>{navp}'
        URLS.append((pagina(cam, f'{c["nome"]}{suf} em {C.CIDADE} | {C.NOME}',
            (f'{c["nome"]} na {C.NOME}, {C.CIDADE}/{C.UF}: {len(itens)} produtos com preço e estoque. Pedido pelo WhatsApp, retirada ou entrega.' if pg == 1
             else f'{c["nome"]} na {C.NOME}, {C.CIDADE}/{C.UF} – página {pg} de {npag}: produtos {(pg - 1) * C.POR_PAGINA + 1} a {(pg - 1) * C.POR_PAGINA + len(fatia)}.'),
            corpo, [mig_ld], cat_atual=c['id']), ATUAL))

# ---------- produtos ----------
titulos = {}
for p in COM_FOTO:
    t = p['nome'] + (f" {p['b']}" if p['b'] and p['b'].lower() not in p['nome'].lower() else '')
    titulos.setdefault(t, []).append(p)
for t, ps in titulos.items():
    for p in ps: p['tit'] = t if len(ps) == 1 else f"{t} (cód. {p['c']})"
for p in COM_FOTO:
    c = CATS[p['k']]
    mig, mig_ld = migalhas([('Início', '/'), (c['nome'], f"/departamentos/{c['id']}/"), (p['nome'], None)])
    w, h = DIM[p['c']]
    un = UN.get(p['u'], p['u'])
    pouco = p['m'] <= (10 if p['u'] == 'm' else 3)
    disp = 'Últimas unidades no estoque' if pouco else 'Em estoque na loja'
    ficha = [('Código', p['c']), ('Departamento', f'<a href="/departamentos/{c["id"]}/">{esc(c["nome"])}</a>')]
    if p['b']: ficha.append(('Marca', esc(p['b'])))
    if p['r']: ficha.append(('Referência do fabricante', esc(p['r'])))
    if p['cores']: ficha.append(('Cores disponíveis', esc(', '.join(p['cores']))))
    ficha.append(('Vendido por', esc(un)))
    msg = f"Olá! Quero comprar: {p['nome']}{' (' + p['b'] + ')' if p['b'] else ''}, cód. {p['c']}, {brl(p['p'])}/{p['u']}. Tem disponível?"
    from urllib.parse import quote
    mesma = [x for x in POR_CAT[p['k']] if x['c'] != p['c'] and x['url']]
    rel = ([x for x in mesma if p['b'] and x['b'] == p['b']][:4] + [x for x in mesma if abs(x['rk'] - p['rk']) < 300])
    vistos, rel2 = set(), []
    for x in rel:
        if x['c'] not in vistos: vistos.add(x['c']); rel2.append(x)
    rel2 = rel2[:8]
    corpo = f'''{mig}<div class="prod">
<div class="foto"><img src="/img/g/{p['c']}.webp" alt="{esc(p['tit'])}" width="{w}" height="{h}" fetchpriority="high"></div>
<div>{f'<p class="marca">{esc(p["b"])}</p>' if p['b'] else ''}<h1>{esc(p['nome'])}</h1>
<p class="preco">{brl(p['p'])} <small>/{esc(p['u'])}</small></p><p class="disp">{disp}</p>
<div class="acoes"><button class="btn" type="button" data-add="{p['c']}" data-n="{esc(p['nome'])}" data-p="{p['p']}" data-u="{esc(p['u'])}" data-url="{p['url']}">Colocar no carrinho</button>
<a class="btn verde" href="https://wa.me/{C.WHATSAPP}?text={quote(msg)}">Pedir pelo WhatsApp</a></div>
<dl class="ficha">{''.join(f'<dt>{a}</dt><dd>{b}</dd>' for a, b in ficha)}</dl>
<p class="aviso-preco">Preço e estoque do sistema da loja em {ATUAL_BR}. Confirmamos a disponibilidade e o total pelo WhatsApp antes de fechar. Retire na loja em {esc(C.CIDADE)} ou receba com frete combinado; pagamento no Pix, cartão ou dinheiro.</p>
</div></div>
{f'<h2 style="margin-top:34px">Veja também em {esc(c["nome"])}</h2><ul class="grade">{"".join(card(x) for x in rel2)}</ul>' if rel2 else ''}'''
    prod_ld = {'@type': 'Product', 'name': p['tit'], 'sku': str(p['c']), 'image': D + f"/img/g/{p['c']}.webp", 'category': c['nome'],
               'offers': {'@type': 'Offer', 'url': D + p['url'], 'priceCurrency': 'BRL', 'price': f"{p['p']/100:.2f}",
                          'availability': 'https://schema.org/InStock', 'itemCondition': 'https://schema.org/NewCondition', 'seller': {'@id': D + '/#loja'}}}
    if p['b']: prod_ld['brand'] = {'@type': 'Brand', 'name': p['b']}
    if p['r']: prod_ld['mpn'] = p['r']
    desc = f"{p['tit']} por {brl(p['p'])}/{p['u']} na {C.NOME}, {C.CIDADE}/{C.UF}. {disp}. Peça pelo WhatsApp e retire na loja ou receba em casa."
    tt = f"{p['tit']} | {C.NOME}"
    if len(tt) > 70: tt = p['tit'] if len(p['tit']) <= 70 else p['tit'][:67].rsplit(' ', 1)[0] + '…'
    URLS.append((pagina(p['url'], tt, desc, corpo, [prod_ld, mig_ld], cat_atual=p['k'], og_img=f"/img/g/{p['c']}.webp"), ATUAL))

# ---------- páginas da loja ----------
mig, mig_ld = migalhas([('Início', '/'), ('Quem somos', None)])
corpo = f'''{mig}<div class="texto"><h1>Quem somos</h1>
<p>A {C.NOME} foi fundada em {C.FUNDACAO} pelo engenheiro eletricista {C.FUNDADOR}, em {esc(C.CIDADE)}/{C.UF}. Desde então, atuamos no ramo de materiais elétricos, padrão Cemig e iluminação decorativa, atendendo eletricistas, construtoras e famílias de todo o {C.REGIAO}.</p>
<p>Buscamos sempre ser referência em atendimento na nossa região. No balcão e no WhatsApp, a equipe ajuda a escolher o cabo certo para o chuveiro, o disjuntor para o quadro, a luminária para cada ambiente e o material do padrão Cemig. Os preços e o estoque deste site saem do mesmo sistema usado no caixa da loja.</p>
<h2>Onde estamos</h2>
<p>{esc(END_VER)}<br>{esc(C.HORARIO_VER)}<br>Telefone e WhatsApp: <a href="{WPP_OI}">{C.TEL_VER}</a><br>Instagram: <a href="{C.INSTAGRAM}" rel="me">@eletrofasemg</a></p>
<p><a class="btn" href="{esc(MAPA)}">Ver no mapa</a></p>
<h2>O que você encontra</h2>
<ul>{''.join(f'<li><a href="/departamentos/{c["id"]}/">{esc(c["nome"])}</a></li>' for c in CAT_ORD)}</ul></div>'''
URLS.append((pagina('/sobre/', f'Quem somos | {C.NOME}, desde {C.FUNDACAO} em {C.CIDADE}',
    f'Fundada em {C.FUNDACAO} pelo engenheiro eletricista {C.FUNDADOR}, a {C.NOME} vende material elétrico, padrão Cemig e iluminação decorativa em {C.CIDADE}/{C.UF}.', corpo,
    [{**LOJA}, mig_ld, {'@type': 'AboutPage', 'url': D + '/sobre/', 'about': {'@id': D + '/#loja'}}]), HOJE))

mig, mig_ld = migalhas([('Início', '/'), ('Como comprar pelo site', None)])
corpo = f'''{mig}<div class="texto"><h1>Como comprar pelo site</h1>
<ol class="passos"><li><b>Escolha os produtos</b>Busque pelo nome, pela marca ou pelo código e coloque no carrinho a quantidade que precisa.</li>
<li><b>Envie pelo WhatsApp</b>O pedido chega pronto para a equipe no {C.TEL_VER}, com códigos, quantidades e preços do site.</li>
<li><b>Confirme e receba</b>Respondemos com a disponibilidade e o total. Você retira na loja ou recebe com frete combinado.</li></ol>
<h2>Pagamento</h2><p>Aceitamos {', '.join(C.PAGAMENTOS[:-1])} e {C.PAGAMENTOS[-1]}.</p>
<h2>Retirada e entrega</h2><p>Retire na loja, {esc(END_VER)}. Horário: {esc(C.HORARIO_VER.lower())}. Para entrega na região, o frete é combinado pelo WhatsApp junto com o pedido.</p>
<h2>Preços</h2><p>Os preços e o estoque vêm do sistema da loja e foram atualizados em {ATUAL_BR}. Antes de fechar, confirmamos tudo com você pelo WhatsApp.</p>
<p><a class="btn verde" href="{WPP_OI}">Falar no WhatsApp</a></p></div>'''
URLS.append((pagina('/como-comprar/', f'Como comprar pelo site | {C.NOME}',
    f'Monte o carrinho no site da {C.NOME}, envie pelo WhatsApp e retire na loja em {C.CIDADE} ou receba com frete combinado. Pix, cartão ou dinheiro.', corpo, [mig_ld]), HOJE))

# páginas de uso (fora do Google, mas seguindo links)
pagina('/carrinho/', f'Carrinho | {C.NOME}', 'Seu carrinho de compras na Eletro Fase.', f'''<h1>Carrinho</h1><div class="caixa"><div id="carLista"><noscript>O carrinho precisa de JavaScript. Você também pode pedir direto pelo <a href="{WPP_OI}">WhatsApp</a>.</noscript></div>
<p><b id="carTotal"></b></p><form id="carForm" class="form"><div id="carEnviar" hidden>
<label>Seu nome<input name="nome" required autocomplete="name"></label>
<label>Como quer receber<select name="receber"><option>Retirar na loja</option><option>Entrega com frete combinado</option></select></label>
<label>Endereço (se for entrega)<input name="end" autocomplete="street-address"></label>
<label>Pagamento<select name="pag">{''.join(f'<option>{x.capitalize()}</option>' for x in C.PAGAMENTOS)}</select></label>
<label>Observações<textarea name="obs" rows="2"></textarea></label>
<button class="btn verde" type="submit">Enviar pedido pelo WhatsApp</button></div></form></div>''', robots='noindex,follow')
pagina('/busca/', f'Busca | {C.NOME}', 'Busque produtos da Eletro Fase por nome, marca ou código.',
       '<h1 id="buscaTit">Buscando…</h1><ul class="grade" id="buscaRes"></ul>', robots='noindex,follow')

# 404
pagina('/404.html', f'Página não encontrada | {C.NOME}', 'Esta página não existe mais.',
       f'<div class="texto"><h1>Página não encontrada</h1><p>Este endereço não existe ou o produto saiu do site. Tente buscar pelo nome ou pelo código no campo acima, ou veja os <a href="/">mais vendidos</a>.</p><ul>{"".join(f"<li><a href=/departamentos/{c[chr(105)+chr(100)]}/>{esc(c[chr(110)+chr(111)+chr(109)+chr(101)])}</a></li>" for c in CAT_ORD)}</ul></div>',
       robots='noindex')

# ---------- busca.json, sitemap, robots, extras ----------
os.makedirs(f'{OUT}/assets', exist_ok=True)
for f in ('site.css', 'app.js'): shutil.copyfile(f'{AQUI}/assets/{f}', f'{OUT}/assets/{f}')
json.dump([[p['c'], p['nome'], p['b'], p['p'], p['url'], p['u'], norm(f"{p['n']} {p['b']} {p['r']} {p['o']} {p['c']} {CATS[p['k']]['nome']}")] for p in P],
          open(f'{OUT}/assets/busca.json', 'w'), ensure_ascii=False, separators=(',', ':'))

def smap(nome, us):
    xs = ''.join(f'<url><loc>{D}{u}</loc><lastmod>{m}</lastmod></url>' for u, m in us)
    open(f'{OUT}/{nome}', 'w').write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{xs}</urlset>\n')
prods = [x for x in URLS if x[0].startswith('/produtos/')]
outras = [x for x in URLS if not x[0].startswith('/produtos/')]
smap('sitemap-paginas.xml', outras); smap('sitemap-produtos.xml', prods)
open(f'{OUT}/sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
    + ''.join(f'<sitemap><loc>{D}/{n}</loc><lastmod>{HOJE}</lastmod></sitemap>' for n in ('sitemap-paginas.xml', 'sitemap-produtos.xml')) + '</sitemapindex>\n')
open(f'{OUT}/robots.txt', 'w').write(f'User-agent: *\nAllow: /\nDisallow: /carrinho/\n\nSitemap: {D}/sitemap.xml\n')
open(f'{OUT}/_headers', 'w').write('/img/*\n  Cache-Control: public, max-age=2592000\n/assets/*\n  Cache-Control: public, max-age=86400\n/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n')
open(f'{OUT}/favicon.svg', 'w').write(LOGO.replace('aria-hidden="true"', 'xmlns="http://www.w3.org/2000/svg"').replace('fill="#fff"', 'fill="#1446d9"', 1).replace('stroke="#1446d9"', 'stroke="#fff"'))
# logo.png para dados estruturados e redes
from PIL import ImageDraw
lg = Image.new('RGB', (512, 512), '#1446d9'); d = ImageDraw.Draw(lg)
pts = []
import math
for i in range(0, 101):
    x = 90 + i * 3.3; pts.append((x, 268 - 95 * math.sin((i / 100) * 2.2 * math.pi)))
d.line(pts, fill='white', width=40, joint='curve'); d.ellipse((400, 170, 460, 230), fill='#ffd02e')
lg.save(f'{OUT}/logo.png')
print('páginas no sitemap:', len(URLS), '| produtos:', len(prods), '| sem foto (sem página):', len(P) - len(COM_FOTO))
