// Peças do deck que a janela e o flutuante dividem: as páginas guardadas e o desenho de cada quadro
const paginas = () => (est.config.deck.some((p) => p.length) || est.config.deck.length > 1 ? est.config.deck : [sugerido()]); // sem nada montado: o sugerido, como na caixinha
// no deck a câmera é só controle, sem imagem. A de um deck antigo (do Frigate) vira a da caixinha com o mesmo nome
const camsCasa = () => [...Casa.itens.values()].filter((i) => i.cam), chao = (s) => String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
const camDoDeck = (t) => { const c = est.cameras.find((x) => x.id === t.id), n = c && chao(c.nome); return n ? camsCasa().find((i) => chao(i.nome).includes(n) || chao(i.area) === n) : null; };
function sugerido() { return [...(est.config.semCaixinha || !est.config.caixinha ? [] : [{ t: 'player', w: 4, h: 1 }]), ...camsCasa().filter((i) => !est.config.fixados.includes(i.id)).map((i) => ({ t: 'ha', id: i.id, w: 2, h: 1 })), ...est.config.fixados.slice(0, 8).map((id) => ({ t: 'ha', id, w: 2, h: 1 }))]; }
// o Meu deck, para quem mexe nele de fora: pôr, tirar e esquecer um aparelho que saiu da casa
const noMeuDeck = (id) => paginas().some((p) => p.some((t) => t.t === 'ha' && t.id === id));
const poeMeuDeck = (ids, sim) => { const d = paginas().map((p) => p.filter((t) => t.t !== 'ha' || !ids.includes(t.id))); if (sim) d[0] = [...d[0], ...ids.map((id) => ({ t: 'ha', id, w: 1, h: 1 }))]; return muda({ deck: d }); };
const esqueceIds = (ids) => { const fora = (l) => l.filter((id) => !ids.includes(id)), c = est.config; return muda({ fixados: fora(c.fixados), ...(c.inicioCasa ? { inicioCasa: fora(c.inicioCasa) } : {}), ...(c.deck.some((p) => p.length) ? { deck: c.deck.map((p) => p.filter((t) => t.t !== 'ha' || !ids.includes(t.id))) } : {}) }); };
const icones1 = new Map();
function icProg(t) { const s = el('span', { class: 'appic' }), poe1 = (u) => s.replaceChildren(u ? el('img', { src: u, alt: '' }) : icone('win')); if (icones1.has(t.p)) poe1(icones1.get(t.p)); else app.progIcone(t.p).then((u) => { icones1.set(t.p, u); poe1(u); }).catch(() => poe1('')); return s; }
function miolo(t) {
  const q = (ic, a, b, f) => el('div', { class: 'quadrinho' }, el('button', { type: 'button', class: 'aparelho', onclick: f }, ic, el('span', { class: 'nm' }, el('strong', {}, a), el('span', { class: 'est' }, b)))), nada = (x) => el('div', { class: 'quadrinho fora' }, el('span', { class: 'sub' }, x));
  if (t.t === 'ha') return quadro(t.id); if (t.t === 'player') return est.cx.dados ? musica() : nada('Caixinha desconectada');
  if (t.t === 'cam') { const i = camDoDeck(t), k = est.cameras.find((x) => x.id === t.id); if (i) return quadro(i.id); return k ? q(el('span', { class: 'ic' }, icone('cam')), k.nome, 'Sem controles', () => { const j = camDoDeck(t); if (j) abreAparelho(j.id); else recado('Esta câmera não tem controles na caixinha. A imagem fica em Câmeras.'); }) : nada('Câmera não encontrada'); }
  if (t.t === 'prog') return q(icProg(t), t.nome, 'Neste PC', () => app.progAbre(t.p).catch(falha));
  return q(t.t === 'app' && t.nome && (t.glifo || t.icone) ? appIcone(t) : el('span', { class: 'ic' }, icone(t.t === 'app' ? 'win' : 'link')), t.nome, t.t === 'app' || t.onde === 'caixinha' ? 'Na caixinha' : 'Neste PC', () => (t.t === 'app' ? cmd('abrir', t.id) : app.link(t.url, t.onde).catch(falha)));
}
const nomeDe = (t) => t.nome || (t.t === 'ha' ? (Casa.itens.get(t.id) || {}).nome : t.t === 'cam' ? (est.cameras.find((c) => c.id === t.id) || {}).nome : 'Música') || 'Quadro';
