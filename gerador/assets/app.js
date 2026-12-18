(() => {
  const CH = 'eletrofase-carrinho2', WPP = document.documentElement.dataset.wpp;
  const brl = v => (v / 100).toLocaleString('pt-BR', {style: 'currency', currency: 'BRL'});
  const esc = s => String(s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  let car = {};
  try { car = JSON.parse(localStorage.getItem(CH) || '{}') || {}; } catch (e) {}
  const salva = () => { try { localStorage.setItem(CH, JSON.stringify(car)); } catch (e) {} conta(); };
  const conta = () => { const n = Object.keys(car).length; document.querySelectorAll('.btn-car .n').forEach(el => el.textContent = n || ''); };
  const toast = t => { let el = document.querySelector('.toast'); if (!el) { el = document.createElement('div'); el.className = 'toast'; el.setAttribute('role', 'status'); document.body.append(el); }
    el.textContent = t; el.classList.add('on'); clearTimeout(toast.t); toast.t = setTimeout(() => el.classList.remove('on'), 1800); };
  document.addEventListener('click', e => {
    const b = e.target.closest('[data-add]'); if (!b) return;
    const d = b.dataset, c = d.add;
    car[c] = car[c] || {n: d.n, p: +d.p, u: d.u, url: d.url || '', q: 0};
    car[c].q += 1; salva(); toast('Colocado no carrinho');
  });
  conta();

  /* página do carrinho */
  const lista = document.getElementById('carLista');
  if (lista) {
    const tot = document.getElementById('carTotal'), envia = document.getElementById('carEnviar');
    const desenha = () => {
      const ks = Object.keys(car);
      if (!ks.length) { lista.innerHTML = '<p>Seu carrinho está vazio. <a href="/">Ver produtos</a></p>'; tot.textContent = ''; envia.hidden = true; return; }
      lista.innerHTML = ks.map(c => { const i = car[c]; return `<div class="linha"><div>${i.url ? `<a href="${esc(i.url)}">${esc(i.n)}</a>` : esc(i.n)}<br><small>Cód. ${esc(c)} · ${brl(i.p)}/${esc(i.u)}</small></div>
        <label><span class="pular">Quantidade</span><input type="number" min="0" step="1" value="${i.q}" data-q="${esc(c)}"></label><b>${brl(i.p * i.q)}</b></div>`; }).join('');
      tot.textContent = 'Total estimado: ' + brl(ks.reduce((s, c) => s + car[c].p * car[c].q, 0)); envia.hidden = false;
    };
    lista.addEventListener('change', e => { const c = e.target.dataset.q; if (!c) return; const q = Math.max(0, Math.floor(+e.target.value || 0));
      if (q) car[c].q = q; else delete car[c]; salva(); desenha(); });
    document.getElementById('carForm').addEventListener('submit', e => {
      e.preventDefault(); const f = new FormData(e.target), ks = Object.keys(car); if (!ks.length) return;
      const linhas = ks.map(c => `• ${car[c].q} ${car[c].u} — ${car[c].n} (cód. ${c}) — ${brl(car[c].p * car[c].q)}`);
      const txt = [`Olá! Quero fazer este pedido pelo site:`, ...linhas, `Total estimado: ${brl(ks.reduce((s, c) => s + car[c].p * car[c].q, 0))}`,
        `Nome: ${f.get('nome')}`, `Receber: ${f.get('receber')}`, f.get('end') ? `Endereço: ${f.get('end')}` : '', `Pagamento: ${f.get('pag')}`, f.get('obs') ? `Obs.: ${f.get('obs')}` : ''].filter(Boolean).join('\n');
      location.href = `https://wa.me/${WPP}?text=${encodeURIComponent(txt)}`;
    });
    desenha();
  }

  /* página de busca */
  const res = document.getElementById('buscaRes');
  if (res) {
    const q = new URLSearchParams(location.search).get('q') || '', campo = document.querySelector('.busca input');
    if (campo) campo.value = q;
    const norm = s => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
    const tit = document.getElementById('buscaTit');
    if (!q.trim()) { tit.textContent = 'Busque pelo nome, marca ou código'; } else {
      fetch('/assets/busca.json').then(r => r.json()).then(L => {
        const ts = norm(q).split(/\s+/).filter(Boolean);
        const r = L.filter(p => ts.every(t => p[6].includes(t))).slice(0, 120);
        tit.textContent = r.length ? `${r.length === 120 ? 'Mais de 120' : r.length} resultado${r.length > 1 ? 's' : ''} para “${q}”` : `Nada encontrado para “${q}”`;
        res.innerHTML = r.map(p => `<li><article class="card">${p[4] ? `<a class="ft" href="${p[4]}" tabindex="-1" aria-hidden="true"><img src="/img/p/${p[0]}.webp" alt="" width="240" height="240" loading="lazy"></a>` : '<div class="sem">Foto em breve</div>'}
          <div class="tx">${p[2] ? `<div class="mc">${esc(p[2])}</div>` : ''}<h3>${p[4] ? `<a href="${p[4]}">${esc(p[1])}</a>` : esc(p[1])}</h3><div class="cod">Cód. ${p[0]}</div></div>
          <div class="pe"><p class="preco">${brl(p[3])}<small>/${esc(p[5])}</small></p><button class="btn" type="button" data-add="${p[0]}" data-n="${esc(p[1])}" data-p="${p[3]}" data-u="${esc(p[5])}" data-url="${p[4]}">Comprar</button></div></article></li>`).join('');
      }).catch(() => { tit.textContent = 'Não foi possível buscar agora. Recarregue a página.'; });
    }
  }
})();
