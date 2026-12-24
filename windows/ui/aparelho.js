// Um aparelho de perto (botão direito nele, ou tocar nele editando o deck): outro nome e, se for luz, brilho e cor
const ORIGINAIS = ['#ffd9a8', '#ffffff', '#cfe3ff', '#ff5a4f', '#ff9f2e', '#ffe14d', '#48d06a', '#35c9d6', '#3f7bff', '#9a5bff', '#ff5fb3'];
const matizDe = (c) => { const [r, g, b] = [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16) / 255), M = Math.max(r, g, b), d = M - Math.min(r, g, b); return !d || d / M <= 0.4 ? -1 : ((M === r ? (g - b) / d + 6 : M === g ? (b - r) / d + 2 : (r - g) / d + 4) * 60) % 360; }; // -1: clara demais, é luz branca
function abreAparelho(id, mudou) {
  const i = Casa.itens.get(id); if (!i) return;
  const d = el('dialog', { class: 'pergunta aparelhod', 'aria-label': i.nome }), fim = () => { d.close(); d.remove(); };
  const campo = el('input', { type: 'text', 'aria-label': 'Nome', value: i.nome, maxlength: 40 });
  const poe = async (nome) => { try { est = await app.haNome(id, nome, false); await Casa.carrega(); fim(); if (mudou) mudou(); } catch (e) { falha(e); } }, salva = () => { const n = campo.value.trim(); if (n === i.nome) return fim(); poe(n === i.doHa ? '' : n); };
  let mexeu = 0; const segue = []; // os controles acompanham a luz, menos enquanto a pessoa mexe
  campo.onkeydown = (e) => { if (e.key === 'Enter') salva(); }; let espera;
  const luz = (x) => { mexeu = Date.now(); clearTimeout(espera); espera = setTimeout(() => app.casaLuz(id, x).catch(falha), 120); };
  const regua = (n, rot, le, f) => { const v = le(i) ?? 50; const r = el('input', { type: 'range', min: 1, max: 100, value: v, 'aria-label': rot }), t = el('span', { class: 'sub pct' }, le(i) === null ? '' : v + '%'); r.oninput = () => { t.textContent = r.value + '%'; f(Number(r.value)); }; segue.push((j) => { const x = le(j); if (x === null) { t.textContent = ''; return; } r.value = x; t.textContent = r.value + '%'; }); return el('div', { class: 'linha' }, icone(n, 22), r, t); };
  const matiz = () => { const r = el('input', { type: 'range', class: 'matiz', min: 0, max: 359, 'aria-label': 'Cor' }), poe = (h) => { r.classList.toggle('sem', h < 0); if (h >= 0) { r.value = Math.round(h); r.style.setProperty('--c', hexa(h, 100, 50)); } };
    r.oninput = () => { poe(Number(r.value)); luz({ cor: hexa(Number(r.value), 100, 50) }); }; const s = (j) => poe(j.cor ? matizDe(j.cor) : -1); segue.push(s); s(i); return el('div', { class: 'linha' }, icone('cor', 22), r); };
  const bolas = () => { const l = ORIGINAIS.map((c) => { const b = el('button', { type: 'button', class: 'corluz', 'aria-label': 'Cor ' + c, onclick: () => { luz({ cor: c }); mexeu = 0; } }); b.style.background = c; return b; }), s = (j) => { const h = j.cor ? matizDe(j.cor) : -1; l.forEach((b, n) => { const x = matizDe(ORIGINAIS[n]), q = Math.abs(x - h); b.classList.toggle('on', h >= 0 && x >= 0 && Math.min(q, 360 - q) < 12); }); }; segue.push(s); s(i); return el('div', { class: 'linha quebra junta' }, l); };
  d.append(el('h2', {}, i.nome),
    i.regula ? regua('sun', 'Brilho', (j) => (j.on ? j.alt || 1 : 100), (v) => luz({ pct: v })) : '', i.quente ? regua('term', 'Tom, de quente a frio', (j) => (j.tom === null || j.tom === undefined ? null : Math.max(1, Math.round(j.tom * 100))), (v) => luz({ tom: v / 100 })) : '',
    i.colorida ? matiz() : '', i.colorida ? bolas() : '',
    el('label', { class: 'pilha junta' }, el('span', { class: 'sub' }, 'Nome'), campo), el('span', { class: 'sub' }, casaCx() ? 'Muda em todo lugar: aqui, na caixinha, no Tuya Local, na página web e na voz.' : 'No Home Assistant: ' + i.doHa + '. Muda só neste PC.'),
    el('div', { class: 'linha quebra dir1' }, i.nome !== i.doHa ? bt('Nome original', () => poe('')) : null, bt('Cancelar', fim), bt('Salvar', salva, null, true)));
  d.oncancel = (e) => { e.preventDefault(); fim(); }; d.onclick = (e) => { if (e.target === d) fim(); };
  Casa.liga(id, (j) => { if (d.isConnected && j && Date.now() - mexeu > 2500) for (const f of segue) f(j); });
  document.body.append(d); d.showModal(); campo.focus(); campo.select();
}
// botão direito num aparelho, em qualquer tela
document.addEventListener('contextmenu', (e) => { const q = e.target.closest && e.target.closest('.quadrinho[data-id]'); if (q && Casa.itens.has(q.dataset.id)) { e.preventDefault(); abreAparelho(q.dataset.id); } });
