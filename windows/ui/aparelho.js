// Um aparelho de perto (botão direito nele, ou tocar nele editando o deck): outro nome e, se for luz, brilho e cor
const ORIGINAIS = ['#ffd9a8', '#ffffff', '#cfe3ff', '#ff5a4f', '#ff9f2e', '#ffe14d', '#48d06a', '#35c9d6', '#3f7bff', '#9a5bff', '#ff5fb3'];
function abreAparelho(id, mudou) {
  const i = Casa.itens.get(id); if (!i) return;
  const d = el('dialog', { class: 'pergunta aparelhod', 'aria-label': i.nome }), fim = () => { d.close(); d.remove(); };
  const campo = el('input', { type: 'text', 'aria-label': 'Nome', value: i.nome, maxlength: 40 });
  const poe = async (nome) => { try { est = await app.haNome(id, nome, false); await Casa.carrega(); fim(); if (mudou) mudou(); } catch (e) { falha(e); } }, salva = () => { const n = campo.value.trim(); if (n === i.nome) return fim(); poe(n === i.doHa ? '' : n); };
  campo.onkeydown = (e) => { if (e.key === 'Enter') salva(); }; let espera;
  const luz = (x) => { clearTimeout(espera); espera = setTimeout(() => app.casaLuz(id, x).catch(falha), 120); };
  const regua = (n, rot, v, f) => { const r = el('input', { type: 'range', min: 1, max: 100, value: v, 'aria-label': rot }), t = el('span', { class: 'sub pct' }, v + '%'); r.oninput = () => { t.textContent = r.value + '%'; f(Number(r.value)); }; return el('div', { class: 'linha' }, icone(n, 22), r, t); };
  d.append(el('h2', {}, i.nome),
    i.regula ? regua('sun', 'Brilho', i.alt || 100, (v) => luz({ pct: v })) : '', i.quente ? regua('term', 'Tom, de quente a frio', 50, (v) => luz({ tom: v / 100 })) : '',
    i.colorida ? el('div', { class: 'linha quebra junta' }, ORIGINAIS.map((c) => { const b = el('button', { type: 'button', class: 'corluz', 'aria-label': 'Cor ' + c, onclick: () => luz({ cor: c }) }); b.style.background = c; return b; })) : '',
    el('label', { class: 'pilha junta' }, el('span', { class: 'sub' }, 'Nome'), campo), el('span', { class: 'sub' }, 'No Home Assistant: ' + i.doHa + '. Muda em todo o app Casa. Lá não muda.'),
    el('div', { class: 'linha quebra dir1' }, i.nome !== i.doHa ? bt('Nome original', () => poe('')) : null, bt('Cancelar', fim), bt('Salvar', salva, null, true)));
  d.oncancel = (e) => { e.preventDefault(); fim(); }; d.onclick = (e) => { if (e.target === d) fim(); };
  document.body.append(d); d.showModal(); campo.focus(); campo.select();
}
// botão direito num aparelho, em qualquer tela
document.addEventListener('contextmenu', (e) => { const q = e.target.closest && e.target.closest('.quadrinho[data-id]'); if (q && Casa.itens.has(q.dataset.id)) { e.preventDefault(); abreAparelho(q.dataset.id); } });
