// A Casa no deck: "Meu deck" (quadros do tamanho que quiser) e "Tudo" (a casa por cômodo), igual ao flutuante da caixinha.
// Fica na aba Casa do flutuante; o botão de soltar abre a mesma coisa em janela própria.
// Editando: puxar o canto muda o tamanho, arrastar troca de lugar e tocar dá outro nome. Nada é recriado no caminho.
const COLS = 4, VAO = 8, ALTL = 104; let deckTela = localStorage.getItem('deckTela') || 'deck', buscaD = '', filtroD = 'tudo';
const paginas = () => (est.config.deck.some((p) => p.length) || est.config.deck.length > 1 ? est.config.deck : [sugerido()]); // sem nada montado: o sugerido, como na caixinha
const guardaDeck = async (d) => { est.config.deck = d; desenhou = chave(); const ok = await muda({ deck: d }); desenhou = chave(); return ok; }; // já anota: o aviso do estado chega antes da resposta e não pode redesenhar
const poe = async (lista) => { if (await guardaDeck(paginas().map((p, i) => (i === pag ? lista : p)))) desenha(); };
const noDeck = (id) => paginas().some((p) => p.some((t) => t.t === 'ha' && t.id === id));
function sugerido() { const c = est.cameras.find((x) => x.id === est.config.camera) || est.cameras[0]; return [...(est.config.semCaixinha || !est.config.caixinha ? [] : [{ t: 'player', w: 4, h: 1 }]), ...(c ? [{ t: 'cam', id: c.id, w: 4, h: 2 }] : []), ...est.config.fixados.slice(0, 8).map((id) => ({ t: 'ha', id, w: 1, h: 1 }))]; }
const icones1 = new Map();
function icProg(t) { const s = el('span', { class: 'appic' }), poe1 = (u) => s.replaceChildren(u ? el('img', { src: u, alt: '' }) : icone('win')); if (icones1.has(t.p)) poe1(icones1.get(t.p)); else app.progIcone(t.p).then((u) => { icones1.set(t.p, u); poe1(u); }).catch(() => poe1('')); return s; }
function miolo(t) {
  const q = (ic, a, b, f) => el('div', { class: 'quadrinho' }, el('button', { type: 'button', class: 'aparelho', onclick: f }, ic, el('span', { class: 'nm' }, el('strong', {}, a), el('span', { class: 'est' }, b)))), nada = (x) => el('div', { class: 'quadrinho fora' }, el('span', { class: 'sub' }, x));
  if (t.t === 'ha') return quadro(t.id); if (t.t === 'player') return est.cx.dados ? musica() : nada('Caixinha desconectada');
  if (t.t === 'cam') { const k = est.cameras.find((x) => x.id === t.id); return k ? cam(k) : nada('Câmera não encontrada'); }
  if (t.t === 'prog') return q(icProg(t), t.nome, 'Neste PC', () => app.progAbre(t.p).catch(falha));
  return q(t.t === 'app' && t.nome && (t.glifo || t.icone) ? appIcone(t) : el('span', { class: 'ic' }, icone(t.t === 'app' ? 'win' : 'link')), t.nome, t.t === 'app' || t.onde === 'caixinha' ? 'Na caixinha' : 'Neste PC', () => (t.t === 'app' ? cmd('abrir', t.id) : app.link(t.url, t.onde).catch(falha)));
}
const nomeDe = (t) => t.nome || (t.t === 'ha' ? (Casa.itens.get(t.id) || {}).nome : t.t === 'cam' ? (est.cameras.find((c) => c.id === t.id) || {}).nome : 'Música') || 'Quadro';

let grade = null; // { g, l: [{ t, e }] } da página à vista
const veste = (p) => { p.e.style.gridColumn = 'span ' + Math.min(COLS, p.t.w); p.e.style.gridRow = 'span ' + p.t.h; p.e.classList.toggle('pe', p.t.w === 1); p.e.classList.toggle('largo1', p.t.w > 1 && p.t.h === 1); };
// quem mudou de lugar desliza até o lugar novo
function desliza(muda1) {
  const calmo = matchMedia('(prefers-reduced-motion: reduce)').matches, l = grade.l.map((p) => p.e), a = l.map((e) => [e.offsetLeft, e.offsetTop]); muda1();
  if (!calmo) l.forEach((e, i) => { const x = a[i][0] - e.offsetLeft, y = a[i][1] - e.offsetTop; if ((x || y) && !e.classList.contains('levado')) e.animate([{ transform: `translate(${x}px,${y}px)` }, { transform: 'none' }], { duration: 190, easing: 'cubic-bezier(.2,.7,.3,1)' }); });
}
const ordena = () => grade.l.forEach((p, i) => { p.e.style.order = i; });
const guardaOrdem = () => guardaDeck(paginas().map((p, i) => (i === pag ? grade.l.map((x) => x.t) : p)));
// o gesto vale na janela inteira: puxar para fora da lista não solta o quadro
function segue1(move, fim) {
  const f = (v) => { removeEventListener('pointermove', move); removeEventListener('pointerup', f); removeEventListener('pointercancel', f); fim(v.type === 'pointerup'); };
  addEventListener('pointermove', move); addEventListener('pointerup', f); addEventListener('pointercancel', f);
}
function peca(t) {
  const p = { t }, m = el('div', { class: 'miolo' }, miolo(t)), nome = nomeDe(t);
  const pega = el('button', { type: 'button', class: 'pega', 'aria-label': nome + ': tocar muda o nome, setas trocam de lugar, Shift e setas mudam o tamanho' }), canto = el('span', { class: 'cantor', title: 'Puxe para mudar o tamanho' }, el('i')), tira = botao('x', 'Tirar do deck: ' + nome, () => { const l = grade.l.filter((x) => x !== p); desliza(() => { p.e.remove(); grade.l = l; ordena(); }); guardaOrdem(); }, 'redondo tira');
  p.e = el('div', { class: 'peca' }, m, pega, canto, tira); veste(p);
  const cada = () => (grade.g.clientWidth + VAO) / COLS;
  pega.onkeydown = (e) => {
    const s = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key]; if (!s) return; e.preventDefault();
    if (e.shiftKey) desliza(() => { t.w = Math.max(1, Math.min(COLS, t.w + s[0])); t.h = Math.max(1, Math.min(3, t.h + s[1])); veste(p); }); else { const i = grade.l.indexOf(p), n = i + s[0] + s[1]; if (n < 0 || n >= grade.l.length) return; desliza(() => { grade.l.splice(i, 1); grade.l.splice(n, 0, p); ordena(); }); } guardaOrdem();
  };
  // arrastar: o quadro segue o mouse e os outros abrem caminho
  pega.onpointerdown = (e) => {
    if (e.button) return; const r = p.e.getBoundingClientRect(), ox = e.clientX - r.left, oy = e.clientY - r.top, x0 = e.clientX, y0 = e.clientY; let anda = false, alvo = null, rola = 0, ux = x0, uy = y0; pega.setPointerCapture(e.pointerId);
    const segue = () => { const g = grade.g.getBoundingClientRect(); p.e.style.transform = `translate(${ux - ox - g.left - p.e.offsetLeft}px,${uy - oy - g.top - p.e.offsetTop}px) scale(1.04)`; };
    const move = () => {
      const g = grade.g.getBoundingClientRect(), cx = ux - ox - g.left + p.e.offsetWidth / 2, cy = uy - oy - g.top + p.e.offsetHeight / 2;
      const em = grade.l.find((o) => o !== p && cx >= o.e.offsetLeft && cx < o.e.offsetLeft + o.e.offsetWidth && cy >= o.e.offsetTop && cy < o.e.offsetTop + o.e.offsetHeight); if (em === alvo) return segue(); alvo = em; if (em) desliza(() => { const de = grade.l.indexOf(p), n = grade.l.indexOf(em); grade.l.splice(de, 1); grade.l.splice(n, 0, p); ordena(); }); segue();
    };
    const naPag = () => document.elementsFromPoint(ux, uy).find((x) => x.dataset && x.dataset.pag !== undefined);
    const mexe = (v) => {
      ux = v.clientX; uy = v.clientY; if (!anda && Math.hypot(ux - x0, uy - y0) < 6) return;
      if (!anda) { anda = true; p.e.classList.add('levado'); rola = setInterval(() => { const m1 = meio.getBoundingClientRect(), d = uy < m1.top + 40 ? -9 : uy > m1.bottom - 40 && !naPag() ? 9 : 0; if (d) { meio.scrollTop += d; segue(); } }, 16); }
      const n = naPag(); for (const b of document.querySelectorAll('[data-pag]')) b.classList.toggle('alvo', b === n); move();
    };
    const solta1 = async (ok) => {
      clearInterval(rola); if (!anda) return ok && toca1(); const n = ok && naPag(), para = n ? Number(n.dataset.pag) : pag; p.e.classList.remove('levado');
      if (para !== pag) { const d = paginas().map((x) => [...x]); d[pag] = grade.l.filter((x) => x !== p).map((x) => x.t); d[para].push(t); if (await guardaDeck(d)) { pag = para; desenha(); } return; }
      const de = p.e.style.transform; p.e.style.transform = ''; p.e.animate([{ transform: de }, { transform: 'none' }], { duration: 170, easing: 'ease-out' }); guardaOrdem();
    };
    segue1(mexe, solta1);
  };
  const toca1 = () => { if (t.t === 'ha') abreAparelho(t.id); };
  pega.onclick = (e) => { if (!e.detail) toca1(); }; // pelo teclado
  // canto: o quadro segue o mouse; o contorno mostra onde ele vai encaixar
  canto.onpointerdown = (e) => {
    if (e.button) return; e.preventDefault(); canto.setPointerCapture(e.pointerId); const w0 = p.e.offsetWidth, h0 = p.e.offsetHeight, x0 = e.clientX, y0 = e.clientY; p.e.classList.add('cresce1');
    const mexe = (v) => {
      const w = Math.max(60, Math.min(grade.g.clientWidth, w0 + v.clientX - x0)), h = Math.max(50, h0 + v.clientY - y0); m.style.width = w + 'px'; m.style.height = h + 'px'; canto.style.left = w - 36 + 'px'; canto.style.top = h - 36 + 'px';
      const nw = Math.max(1, Math.min(COLS, Math.round((w + VAO) / cada()))), nh = Math.max(1, Math.min(3, Math.round((h + VAO) / (ALTL + VAO)))); if (nw !== t.w || nh !== t.h) desliza(() => { t.w = nw; t.h = nh; veste(p); });
    };
    segue1(mexe, () => { p.e.classList.remove('cresce1'); m.style.width = m.style.height = canto.style.left = canto.style.top = ''; guardaOrdem(); });
  };
  return p;
}
function pinta() { // liga e desliga a edição sem mexer nos quadros
  tudo.querySelector('header').replaceWith(topo()); if (grade) { grade.g.classList.toggle('editando', editando); for (const p of grade.l) p.e.querySelector('.miolo').inert = editando; } const v = tudo.querySelector('footer'); if (v) v.replaceWith(pe());
  const n = grade && grade.g.querySelector('.novo'); if (n) n.hidden = !editando;
}
function editaDeck(sim) { editando = sim; if (!sim) escolhendo = false; if (!grade || escolhendo) desenha(); else pinta(); }
function pe() {
  const ps = paginas(), l = ps[pag] || [];
  return el('footer', { hidden: ps.length < 2 && !editando ? true : null }, ps.length > 1 || editando ? ps.map((_, i) => { const b = pilula(String(i + 1), i === pag, () => { pag = i; desenha(); }); b.dataset.pag = i; b.setAttribute('aria-label', 'Página ' + (i + 1)); return b; }) : null, editando && ps.length < 6 ? botao('plus', 'Nova página', async () => { if (await guardaDeck([...ps, []])) { pag = ps.length; desenha(); } }) : null,
    editando && ps.length > 1 && !l.length ? bt('Tirar esta página', async () => { if (await guardaDeck(ps.filter((_, i) => i !== pag))) { pag = 0; desenha(); } }) : null, el('span', { class: 'sub cresce dir' }, editando ? 'Puxe o canto, arraste ou toque' : ''));
}
const abasDeck = () => segm([['deck', 'deck', 'Meu deck'], ['lista', 'home', 'Tudo']], deckTela, (k) => { deckTela = k; localStorage.setItem('deckTela', k); editando = escolhendo = false; desenha(); });
function deck() {
  grade = null; if (deckTela === 'lista') return listaTudo(); const ps = paginas(); pag = Math.min(pag, ps.length - 1); const l = ps[pag].map((t) => ({ ...t }));
  if (!l.length && ps.length === 1 && !editando) meio = el('div', { class: 'meio' }, el('div', { class: 'cartao vazio' }, el('h2', {}, 'Monte o seu deck'), el('span', { class: 'sub' }, 'Aparelhos, câmeras, música, links e programas, do tamanho que quiser.'), el('div', { class: 'linha quebra' }, bt('Escolher', () => { editando = escolhendo = true; desenha(); }, 'plus', true))));
  else {
    const g = el('div', { class: 'deck' }), novo = el('button', { type: 'button', class: 'novo', 'aria-label': 'Adicionar ao deck', onclick: () => { escolhendo = true; desenha(); } }, icone('plus', 26)); novo.style.order = 999;
    grade = { g, l: l.map(peca) }; g.append(...grade.l.map((p) => p.e), novo); ordena(); meio = el('div', { class: 'meio' }, g);
  }
  tudo.replaceChildren(topo(), abasDeck(), meio, pe(), SOLTO ? '' : nav(), escolhendo ? escolher() : ''); pinta(); pintaCx(); pintaDetec();
}
// ---- Tudo: a casa inteira por cômodo; o pino põe e tira do deck
const FILTROSD = [['tudo', 'Tudo'], ['light', 'Luzes'], ['switch', 'Tomadas'], ['climate', 'Clima'], ['ligados', 'Ligados']];
function listaTudo() {
  const corpo = el('div', { class: 'pilha' }); meio = el('div', { class: 'meio' }, corpo);
  const pino = (id) => { const on = noDeck(id); return el('button', { type: 'button', class: 'redondo pino' + (on ? ' on' : ''), 'aria-pressed': String(on), 'aria-label': 'No meu deck', title: on ? 'Tirar do meu deck' : 'Pôr no meu deck', onclick: async (e) => { const b = e.currentTarget, d = paginas(); if (await guardaDeck(on ? d.map((p) => p.filter((t) => t.t !== 'ha' || t.id !== id)) : d.map((p, i) => (i === Math.min(pag, d.length - 1) ? [...p, { t: 'ha', id, w: 1, h: 1 }] : p)))) b.replaceWith(pino(id)); } }, icone('pin', 18)); };
  const blocos = (ids) => el('div', { class: 'grade' }, ids.map((id) => quadro(id, pino(id)))), SEM = ['scene', 'script', 'button', 'input_button', 'automation'], dom1 = (i) => i.id.split('.')[0], sit = (l) => { const n = l.filter((i) => i.on && i.toca).length; return `${l.length} ${l.length === 1 ? 'aparelho' : 'aparelhos'} · ${n ? n + (n === 1 ? ' ligado' : ' ligados') : 'tudo desligado'}`; };
  const pintaL = async () => {
    if (est.ha.estado !== 'conectado' && !Casa.itens.size) return corpo.replaceChildren(semHA()); const q1 = buscaD.trim(); let l = q1 ? await app.casaBusca(q1).catch(() => []) : [...Casa.itens.values()]; if (!corpo.isConnected) return; Casa.limpa();
    if (filtroD === 'ligados') l = l.filter((i) => i.on && i.toca); else if (filtroD !== 'tudo') l = l.filter((i) => dom1(i) === filtroD);
    if (q1 || filtroD !== 'tudo') return corpo.replaceChildren(el('span', { class: 'sub' }, l.length ? l.length + (l.length === 1 ? ' aparelho' : ' aparelhos') : 'Nada encontrado'), blocos(l.slice(0, 60).map((i) => i.id)));
    const m = new Map(); for (const i of l) { if (SEM.includes(dom1(i)) || !(i.toca || ABRE.has(i.classe) || ['light', 'switch', 'climate', 'fan', 'cover', 'lock', 'media_player'].includes(dom1(i)))) continue; const a = i.area || 'Sem cômodo'; if (!m.has(a)) m.set(a, []); m.get(a).push(i); }
    const cenas = l.filter((i) => dom1(i) === 'scene').slice(0, 12);
    corpo.replaceChildren(...avisosGrupo(), cenas.length ? el('div', { class: 'linha quebra junta' }, cenas.map((i) => pilula(i.nome, false, () => tocar(i, () => recado(i.nome + ' ativada'))))) : '', ...[...m].sort((a, b) => (a[0] === 'Sem cômodo') - (b[0] === 'Sem cômodo') || a[0].localeCompare(b[0])).map(([a, its]) => grupo('dk:' + a, a, sit(its), () => blocos(its.sort((x, y) => x.nome.localeCompare(y.nome)).map((i) => i.id)), true)));
  };
  const chips = el('div', { class: 'linha quebra junta' }, FILTROSD.map(([k, t]) => { const p = pilula(t, filtroD === k, () => { filtroD = k; for (const x of chips.children) x.setAttribute('aria-pressed', String(x === p)); pintaL(); }); return p; }));
  tudo.replaceChildren(topo(), abasDeck(), busca('Buscar por nome ou cômodo', buscaD, (x) => { buscaD = x; pintaL(); }), chips, meio, SOLTO ? '' : nav()); pintaL();
}
