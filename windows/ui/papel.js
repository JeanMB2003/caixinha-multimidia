// Papel de parede e estilo, igual ao da caixinha 2.0: misturas de cores tiradas do próprio papel, letra da tela inicial, efeitos de abrir e os papéis.
let papelDe = 'pc', papelCx = null; const minis = new Map(), topos = new Map();
const podeCx = () => cxOk() && !!(est.cx.tem || {}).papel;

// cada mistura mostra o fundo e, em cima, o destaque
function gradeMisturas(l, qual, f) { return el('div', { class: 'misturas' }, l.map((m, i) => { const c = tons(m), b = el('button', { type: 'button', class: 'mistura', 'aria-pressed': String(i === qual), onclick: () => f(i) }, el('i'), el('span', {}, m.n)); b.style.background = c.painel; b.firstChild.style.background = c.realce; return b; })); }
async function misturasDe(src, primeira) {
  if (!topos.has(src)) { const i = await abreImagem(src), c = el('canvas'), x = c.getContext('2d'); c.width = 54; c.height = 96; const e = Math.max(54 / i.width, 96 / i.height); x.drawImage(i, (54 - i.width * e) / 2, (96 - i.height * e) / 2, i.width * e, i.height * e); topos.set(src, coresDe(x.getImageData(0, 0, 54, 96).data)); }
  return combina(topos.get(src), primeira);
}
function quadroPapel(nome, fundo, ativo, f, apaga) {
  const b = el('button', { type: 'button', class: 'papelg', 'aria-pressed': String(ativo), onclick: f }, el('span', {}, nome)); if (fundo) b.style.backgroundImage = `url(${fundo})`;
  return el('div', { class: 'papelcx' }, b, apaga ? botao('lixo', 'Apagar ' + nome, apaga, 'redondo mini') : null);
}
function escolheArquivo(f) { const a = el('input', { type: 'file', accept: 'image/*', hidden: true }); a.onchange = async () => { const q = a.files[0]; a.remove(); if (q) { try { await f(q); } catch (e) { recado(/preparar|decode|source image/i.test(String(e)) ? 'Essa imagem não abriu.' : erroLimpo(e)); } } }; document.body.append(a); a.click(); }
const maisFoto = (t, f) => el('div', { class: 'papelcx' }, el('button', { type: 'button', class: 'papelg novo', onclick: () => escolheArquivo(f) }, icone('photo', 26), el('span', {}, t)));

const cartaoVivo = (liga, vel, f) => cartao(item('onda', 'Papel animado', 'As cores e os desenhos do papel se mexem devagar', seletor(liga, 'Papel animado', () => f({ vivo: !liga }))), liga ? el('div', { class: 'linha quebra junta recuo surge' }, ['Calmo', 'Normal', 'Vivo'].map((n, i) => pilula(n, vel === i, () => f({ vel: i })))) : null);

// ---- este PC
function papelPC() {
  const t = est.config.tema, poe1 = (x) => mudaEDesenha({ tema: x }), a = window.temaAtual || {}, temCx = est.config.caixinha && !est.config.semCaixinha, segueCx = t.qual === 'auto' && temCx, win = !!a.windows, cores = el('div', { class: 'pilha' }, nota('Lendo as cores do papel…'));
  const pinta1 = async () => {
    if (segueCx) return cores.replaceChildren(item('spk', 'Acompanha a caixinha', 'Mudou o papel ou as cores lá, muda aqui'), gradeMisturas([a.mix], 0, () => {}));
    if (win) return cores.replaceChildren(nota('Neste estilo, a cor é a do Windows. Escolha um papel para mudar aqui.'));
    const primeira = deMatiz(t.qual === 'foto' ? t.matiz : MATIZ[a.papel]), l = await misturasDe(a.imagem || `papeis/${a.papel}.jpg`, { ...primeira, n: 'A do papel' }), antiga = t.destaque !== null && t.destaque !== undefined, qual = t.mix ? l.findIndex((m) => m.n === t.mix.n) : antiga ? -1 : 0;
    if (cores.isConnected) cores.replaceChildren(gradeMisturas(l, qual, (i) => poe1({ mix: i ? l[i] : null, destaque: null })));
  };
  setTimeout(() => pinta1().catch((e) => cores.replaceChildren(nota(erroLimpo(e)))), 0); const papel = (qual) => poe1({ qual, mix: null, destaque: null });
  return [[
    cartao(el('h2', {}, 'Estilo'), el('div', { class: 'linha quebra junta' }, [['auto', temCx ? 'Igual ao da caixinha' : 'Automático'], ['windows', 'Igual ao Windows'], ['claro', 'Claro'], ['escuro', 'Escuro']].map(([k, l]) => pilula(l, t.qual === k, () => papel(k))))),
    cartao(el('h2', {}, 'Cores tiradas do papel'), cores),
    cartao(el('h2', {}, 'Fundo das janelas'), el('div', { class: 'linha quebra junta' }, [['desfocado', 'Papel desfocado'], ['liso', 'Cor lisa']].map(([k, l]) => pilula(l, t.fundo === k, () => poe1({ fundo: k })))))],
  [segueCx || win ? null : cartaoVivo(t.vivo !== false, t.vel ?? 1, (x) => poe1(x)), cartao(el('h2', {}, 'Papel de parede'), el('div', { class: 'papeisg' }, a.temFoto ? quadroPapel('Minha foto', t.qual === 'foto' ? a.imagem : '', t.qual === 'foto', () => papel('foto')) : null, Object.keys(MATIZ).map((n) => quadroPapel(n, `papeis/${n}.jpg`, t.qual === n, () => papel(n))),
    maisFoto(a.temFoto ? 'Trocar a foto' : 'Sua foto', async (q) => { const x = await preparaFoto(q); est = await app.temaFoto(x.imagem, x.matiz); await muda({ tema: { mix: null, destaque: null } }); await aplicaTema(); desenha(); })))]];
}

// ---- a caixinha
async function mudaPapelCx(d, dizer) { try { papelCx = await app.cxPapel(d); if (dizer) recado(dizer); if (d.papel) setTimeout(relePapelCx, 1500); } catch (e) { recado(erroLimpo(e)); } if (tela === 'papel') desenha(); }
// as misturas de um papel novo ficam prontas lá um instante depois
async function relePapelCx() { if (tela !== 'papel' || papelDe !== 'cx') return; try { const r = await app.cxPapel(); if (JSON.stringify(r) !== JSON.stringify(papelCx)) { papelCx = r; if (tela === 'papel') desenha(); } } catch { /* fica o que já estava */ } }
const miniCx = (p) => (MATIZ[p.id] !== undefined ? `papeis/${p.id}.jpg` : minis.get(p.id) || '');
function papelCaixinha() {
  if (!papelCx) { app.cxPapel().then(async (r) => { papelCx = r; if (tela === 'papel' && papelDe === 'cx') desenha(); for (const p of r.papeis) if (MATIZ[p.id] === undefined && !minis.has(p.id)) minis.set(p.id, await app.cxPapelMini(p.id).catch(() => '')); if (tela === 'papel' && papelDe === 'cx') desenha(); }).catch((e) => { if (tela === 'papel') recado(erroLimpo(e)); }); return [[cartao(nota('Consultando a caixinha…'))], []]; }
  const c = papelCx, atual = c.papeis.find((p) => p.id === c.papel) || c.papeis[0], nova = Array.isArray(c.misturas), agora = tons((nova && c.misturas[c.escolhida]) || c.mix || deMatiz(c.auto || c.matiz === null ? atual.matiz : c.matiz)), prev = el('div', { class: 'previacx', 'aria-hidden': 'true' }, el('b', {}, hora(new Date())), el('i'), el('i'), el('em', {}, el('u'))), f = miniCx(atual);
  if (f) prev.style.backgroundImage = `url(${f})`; for (const x of prev.querySelectorAll('i')) x.style.background = agora.painel + 'e0'; prev.querySelector('em').style.background = agora.barra; prev.querySelector('u').style.background = agora.realce; if (c.letra === 'preta') prev.style.color = '#111';
  return [[
    cartao(el('div', { class: 'linha alto' }, prev, el('div', { class: 'pilha cresce' }, el('h2', {}, 'Cores tiradas do papel'), !nova ? nota('Atualize a caixinha para escolher as cores daqui.') : c.misturas.length ? gradeMisturas(c.misturas, c.escolhida, (i) => mudaPapelCx({ mix: i })) : nota('Lendo as cores do papel…')))),
    cartao(item('letra', 'Letra da tela inicial', 'Vale para o relógio e o nome dos apps'), el('div', { class: 'linha quebra junta recuo' }, [['auto', 'Muda com o papel'], ['branca', 'Branca'], ['preta', 'Preta']].map(([v, l]) => pilula(l, (c.letra || (c.fonte_auto ? 'auto' : '')) === v, () => mudaPapelCx({ letra: v })))))].filter(Boolean),
  [typeof c.vivo === 'boolean' ? cartaoVivo(c.vivo, c.vivo_vel, (x) => mudaPapelCx('vel' in x ? { vivo_vel: x.vel } : x)) : null, cartao(el('h2', {}, 'Papel de parede'), el('div', { class: 'papeisg' }, c.papeis.map((p) => quadroPapel(p.nome, miniCx(p), p.id === c.papel, () => mudaPapelCx({ papel: p.id }), p.id.startsWith('meu:') ? async () => { if (await pergunta('Apagar esta foto?', 'Ela sai da caixinha. A original no PC continua.', [['sim', 'Apagar', true]])) mudaPapelCx({ apaga: p.id }, 'Foto apagada'); } : null)),
    maisFoto('Enviar foto', async (q) => { recado('Enviando a foto…'); papelCx = await app.cxPapelFoto(await fotoCx(q)); const n = papelCx.papel; minis.set(n, await app.cxPapelMini(n).catch(() => '')); recado('Papel de parede trocado'); desenha(); setTimeout(relePapelCx, 1500); })))]];
}
// a foto vai no tamanho que a tela da caixinha usa, em JPEG
async function fotoCx(arquivo) { const i = await abreImagem(await leFoto(arquivo)), z = Math.min(1, 2160 / Math.max(i.width, i.height)), c = document.createElement('canvas'); c.width = Math.round(i.width * z); c.height = Math.round(i.height * z); c.getContext('2d').drawImage(i, 0, 0, c.width, c.height); return c.toDataURL('image/jpeg', 0.9); }

function papelTela(m) {
  if (papelDe === 'cx' && !podeCx()) papelDe = 'pc'; const troca = (d) => () => { papelDe = d; if (d === 'cx') papelCx = null; desenha(); };
  m.append(titulo('Papel de parede e estilo', papelDe === 'cx' ? 'Muda na tela da caixinha' : 'Muda só neste PC', bt('Voltar', () => vai('ajustes'), 'left')),
    est.config.caixinha && !est.config.semCaixinha ? el('div', { class: 'segmentos', role: 'group', 'aria-label': 'Onde mudar' }, [['pc', 'tela', 'Este PC'], ['cx', 'spk', 'Caixinha']].map(([d, i, l]) => el('button', { type: 'button', 'aria-pressed': String(papelDe === d), disabled: d === 'cx' && !podeCx() ? true : null, title: d === 'cx' && !podeCx() ? 'Precisa da caixinha conectada e atualizada' : null, onclick: troca(d) }, icone(i, 18), l))) : null,
    duas(...(papelDe === 'cx' ? papelCaixinha() : papelPC())));
}
