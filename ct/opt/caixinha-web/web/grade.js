'use strict';
// O inicio em grade, como em caixinha2/widgets/arrumacao.py: 8 colunas em pe, 24 na tela larga, cada uma com a sua arrumacao. c coluna, l linha, w e h em casas.
const larga = matchMedia('(min-width:1000px)'), modoGrade = () => (larga.matches ? 'deitada' : 'pe'), COLS = { pe: 8, deitada: 24 };
const FABRICA = {
  deitada: [['relogio', 0, 0, 4, 4], ['musica', 4, 0, 7, 4], ['camera', 0, 4, 7, 5], ['grupo', 7, 4, 4, 5], ['discos', 0, 9, 11, 3], ['busca', 11, 0, 13, 1], ['icones', 11, 1, 13, 5], ['maquinas', 11, 6, 13, 6]],
  pe: [['relogio', 0, 0, 3, 3], ['musica', 3, 0, 5, 3], ['camera', 0, 3, 5, 3], ['grupo', 5, 3, 3, 3], ['busca', 0, 6, 8, 1], ['icones', 0, 7, 8, 4], ['discos', 0, 11, 8, 3]],
};
// nome, icone, tamanho ao adicionar e o menor que ainda se le: [larga, em pe]
const WS = {
  relogio: ['Relógio', 'schedule', [[4, 4], [3, 3]], [[4, 3], [3, 2]]], musica: ['Música', 'music_note', [[7, 4], [5, 3]], [[6, 4], [5, 3]]], busca: ['Pesquisa', 'search', [[13, 1], [8, 1]], [[6, 1], [4, 1]]], camera: ['Câmeras', 'videocam', [[7, 5], [5, 3]], [[4, 3], [3, 2]]],
  grupo: ['Luzes, alertas e uso', 'view_carousel', [[4, 5], [3, 3]], [[4, 4], [3, 3]]], icones: ['Apps', 'apps', [[13, 5], [8, 4]], [[4, 2], [4, 2]]], discos: ['Armazenamento', 'storage', [[11, 3], [8, 3]], [[8, 3], [6, 3]]], maquinas: ['Contêineres', 'dns', [[8, 6], [8, 5]], [[6, 3], [5, 3]]],
  luzes: ['Luzes', 'lightbulb', [[5, 6], [4, 5]], [[4, 3], [3, 3]]], alertas: ['Alertas', 'notifications', [[6, 6], [5, 4]], [[5, 3], [4, 3]]], uso: ['Uso do servidor', 'monitor_heart', [[9, 4], [8, 3]], [[8, 4], [7, 3]]], links: ['Links', 'link', [[6, 5], [4, 5]], [[5, 3], [4, 3]]],
};
const G = $('#grade'), peca = (t) => $(`.w[data-w="${t}"]`, G), menor = (t) => WS[t][3][larga.matches ? 0 : 1]; let leva_ = null, posta = [];
for (const w of $$('.w', G)) w.insertAdjacentHTML('beforeend', `<div class="puxa" tabindex="0" role="button" aria-label="${WS[w.dataset.w][0]}: setas movem, Shift e setas mudam o tamanho, Delete tira">${ic('drag_indicator')}<span>${WS[w.dataset.w][0]}</span></div><button class="wtira" aria-label="Tirar ${WS[w.dataset.w][0]} do início">${ic('close')}</button><span class="walca" aria-hidden="true">${ic('south_east')}</span>`);

const arranjo = () => { const g = E.d && E.d.grade && E.d.grade[modoGrade()]; return g ? g.filter((i) => WS[i.t]).map((i) => ({ ...i })) : FABRICA[modoGrade()].map(([t, c, l, w, h]) => ({ t, c, l, w, h })); };
const bate = (a, b) => a.c < b.c + b.w && b.c < a.c + a.w && a.l < b.l + b.h && b.l < a.l + a.h;
// quem esta na mao fica onde a pessoa pos; os que ficaram embaixo descem
function encaixa(l, dono) { const p = []; for (const i of [...l].sort((a, b) => (b.t === dono) - (a.t === dono) || a.l - b.l || a.c - b.c)) { const x = { ...i }; let b; while ((b = p.find((y) => bate(x, y)))) x.l = b.l + b.h; p.push(x); } return p; }
// os icones nunca ficam cortados: a peca cresce ate caber todos
function cresce(l) { const i = l.find((x) => x.t === 'icones'), k = $('#icones'); if (!i || !k.children.length) return l; const s = getComputedStyle(G), passo = parseFloat(s.gridAutoRows) + parseFloat(s.rowGap), cabe = Math.ceil(([...k.children].reduce((m, x) => Math.max(m, x.offsetTop + x.offsetHeight), 0) + 8 + parseFloat(s.rowGap)) / passo); return cabe > i.h ? l.map((x) => (x === i ? { ...x, h: cabe } : x)) : l; }
function poeNaTela(l) { posta = l; const tem = new Map(l.map((i) => [i.t, i])); for (const w of $$('.w', G)) { const i = tem.get(w.dataset.w); w.hidden = !i; if (i) w.style.gridArea = `${i.l + 1}/${i.c + 1}/span ${i.h}/span ${i.w}`; } }
function poeGrade(l) { if (leva_) return; l = l || arranjo(); poeNaTela(encaixa(l)); const m = cresce(l); if (m !== l) poeNaTela(encaixa(m)); for (const g of $$('.passa', G)) { passa(g, vezDe(g), 'instant'); bolinhas(g); } }
// guarda a altura escolhida, nao a que os icones forcaram
function guardaGrade(l) { const h = (arranjo().find((i) => i.t === 'icones') || {}).h, real = l.map(({ t, c, l: y, w, h: a, meu }) => ({ t, c, l: y, w, h: t === 'icones' && !meu && h ? h : a })); const cima = Math.min(...real.map((i) => i.l), 200); for (const i of real) i.l -= cima; E.d.grade = { ...E.d.grade, [modoGrade()]: real }; E.visto.grade = ''; mostra(); manda('grade', { modo: modoGrade(), itens: real }); }
larga.addEventListener('change', () => poeGrade()); addEventListener('resize', () => poeGrade()); new MutationObserver(() => poeGrade()).observe($('#icones'), { childList: true });
if (document.fonts) document.fonts.ready.then(() => poeGrade());

// ---------------------------------------------------------------- arrumar
function veArruma() { document.body.classList.toggle('arruma', E.editando); $('#maisw').hidden = !E.editando; }
$('#maisw').onclick = () => {
  const m = modoGrade(), falta_ = Object.keys(WS).filter((t) => !posta.some((i) => i.t === t)), n = larga.matches ? 0 : 1;
  cobre(`<div class="cartao dialogo"><h2>Widgets</h2><div>${falta_.map((t) => `<button class="it" data-w1="${t}"><span class="bola">${ic(WS[t][1])}</span><span><b>${WS[t][0]}</b><small>Pôr no início</small></span></button>`).join('') || '<p class="nada">Todos já estão no início.</p>'}</div>${E.d.grade[m] ? `<button class="largo" id="wfab">${ic('restore')}Voltar ao arranjo de fábrica</button>` : ''}<button class="largo forte fecha">Pronto</button></div>`);
  for (const b of $$('[data-w1]')) b.onclick = () => { const t = b.dataset.w1, [w, h] = WS[t][2][n]; let v; for (let l = 0; !v; l++) for (let c = 0; c + w <= COLS[m] && !v; c++) if (!posta.some((i) => bate(i, { c, l, w, h }))) v = { t, c, l, w, h }; b.remove(); fecha(); guardaGrade([...posta, v]); peca(t).scrollIntoView({ block: 'center', behavior: suave() }); };
  if ($('#wfab')) $('#wfab').onclick = () => { fecha(); E.d.grade = { ...E.d.grade }; delete E.d.grade[m]; E.visto.grade = ''; mostra(); manda('grade', { modo: m, itens: null }); };
};
const medida = () => { const r = G.getBoundingClientRect(), s = getComputedStyle(G); return { r, x: (r.width + parseFloat(s.columnGap)) / COLS[modoGrade()], y: parseFloat(s.gridAutoRows) + parseFloat(s.rowGap) }; };
function muda(t, f) { const m = menor(t), cols = COLS[modoGrade()], l = leva_ ? leva_.base : posta, i = { ...l.find((x) => x.t === t) }; f(i); i.w = Math.max(m[0], Math.min(cols, i.w)); i.h = Math.max(m[1], Math.min(40, i.h)); i.c = Math.max(0, Math.min(cols - i.w, i.c)); i.l = Math.max(0, Math.min(200, i.l)); return encaixa(l.map((x) => (x.t === t ? i : x)), t); }
G.addEventListener('pointerdown', (e) => {
  if (!E.editando || e.button || leva_) return; const alca = e.target.closest('.walca'), p = alca || e.target.closest('.puxa'); if (!p) return; const w = p.closest('.w'), t = w.dataset.w, i = posta.find((x) => x.t === t), r = w.getBoundingClientRect();
  const l = { t, w, alca: !!alca, p: e.pointerId, x: e.clientX, y: e.clientY, dx: e.clientX - r.left, dy: e.clientY - r.top, i, base: posta, pego: false }; if (e.pointerType === 'mouse') e.preventDefault();
  if (e.pointerType === 'mouse' || alca || t === 'icones') leva_ = l; else { leva_ = l; l.espera = setTimeout(() => { l.espera = 0; pegaW(); if (navigator.vibrate) navigator.vibrate(15); }, 220); }
});
function pegaW() { leva_.pego = true; leva_.w.classList.add('levado'); rolaW(); }
function moveW() {
  const a = leva_, m = medida(), l = a.alca ? muda(a.t, (i) => { i.w = Math.round((a.x - m.r.left + (a.i.w * m.x - a.dx)) / m.x) - i.c; i.h = Math.round((a.y - m.r.top + (a.i.h * m.y - a.dy)) / m.y) - i.l; i.meu = 1; i.w = Math.min(i.w, COLS[modoGrade()] - i.c); }) : muda(a.t, (i) => { i.c = Math.round((a.x - a.dx - m.r.left) / m.x); i.l = Math.round((a.y - a.dy - m.r.top) / m.y); });
  if (JSON.stringify(l) !== JSON.stringify(posta)) poeNaTela(l);
}
// perto da borda de cima ou de baixo a pagina anda junto
function rolaW() { if (!leva_ || !leva_.pego) return; const p = $('#p-inicio'), n = leva_.y < 70 ? -9 : leva_.y > innerHeight - 130 ? 9 : 0; if (n) { const y = p.scrollTop; p.scrollTop += n; if (p.scrollTop !== y) moveW(); } requestAnimationFrame(rolaW); }
addEventListener('pointermove', (e) => { const a = leva_; if (!a || e.pointerId !== a.p) return; const longe = Math.hypot(e.clientX - a.x, e.clientY - a.y); if (!a.pego) { if (longe < 6) return; if (a.espera) { clearTimeout(a.espera); leva_ = null; return; } pegaW(); } a.x = e.clientX; a.y = e.clientY; moveW(); });
addEventListener('touchmove', (e) => { if (leva_ && leva_.pego) e.preventDefault(); }, { passive: false });
function soltaW(e) { const a = leva_; if (!a || e.pointerId !== a.p) return; clearTimeout(a.espera); leva_ = null; a.w.classList.remove('levado'); if (!a.pego) return; if (e.type === 'pointercancel') return poeNaTela(a.base); if (JSON.stringify(posta) !== JSON.stringify(a.base)) guardaGrade(posta); }
addEventListener('pointerup', soltaW); addEventListener('pointercancel', soltaW);
G.addEventListener('click', (e) => { const b = e.target.closest('.wtira'); if (b) { const t = b.closest('.w').dataset.w; guardaGrade(posta.filter((i) => i.t !== t)); avisa(`${WS[t][0]} saiu do início. Está em Widgets`); } });
G.addEventListener('keydown', (e) => { const p = e.target.closest('.puxa'), d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key]; if (!p || !E.editando) return; const t = p.closest('.w').dataset.w; if (e.key === 'Delete') { e.preventDefault(); return guardaGrade(posta.filter((i) => i.t !== t)); } if (!d) return; e.preventDefault(); guardaGrade(muda(t, (i) => { if (e.shiftKey) { i.w = Math.min(i.w + d[0], COLS[modoGrade()] - i.c); i.h += d[1]; i.meu = 1; } else { i.c += d[0]; i.l += d[1]; } })); });
// segurar (ou botao direito) no fundo, no relogio ou num cartao parado entra na arrumacao
$('#p-inicio').addEventListener('contextmenu', (e) => { if (E.editando) return e.preventDefault(); if (e.defaultPrevented || e.target.closest('a,button,input,.quadro,[data-maq]')) return; e.preventDefault(); edita(true); });
