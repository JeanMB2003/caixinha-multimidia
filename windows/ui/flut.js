// Janela flutuante da bandeja, em abas. A Casa é o deck, como na caixinha (deck.js); a mesma página aberta com #solto é só a Casa, em janela própria
const SOLTO = location.hash === '#solto';
let est, aba = SOLTO || location.hash === '#deck' ? 'casa' : localStorage.getItem('aba') || 'casa', tocadores = [], editando = false, pag = 0, escolhendo = false, desenhou = '';
const tudo = document.getElementById('tudo');
const ABAS = [['inicio', 'home', 'Início'], ['cameras', 'cam', 'Câmeras'], ['casa', 'bulb', 'Casa'], ['links', 'link', 'Links'], ['caixinha', 'bt', 'Conexões']];
const muda = async (x) => { try { est = await app.config(x); return true; } catch (e) { falha(e); return false; } };
const deckAtivo = () => SOLTO || aba === 'casa';
const solta = () => { tocadores.forEach((t) => t.fecha()); tocadores = []; };

function cam(c) {
  const v = el('video'), marca = el('span', { class: 'etiqueta espera' }, 'Abrindo');
  tocadores.push(new AoVivo(v, { base: est.frigate.base, camera: c.id, aoMudar: (e, t) => { marca.classList.toggle('espera', e !== 'ao-vivo'); marca.textContent = t.texto(); } })); v.muted = true;
  const som = botao('mute', 'Ligar ou desligar o som', () => { v.muted = !v.muted; som.replaceChildren(icone(v.muted ? 'mute' : 'vol')); });
  return el('div', { class: 'quadro cam' }, v, el('div', { class: 'canto tl' }, marca, el('span', { class: 'canto1', 'data-detec': c.id })), el('div', { class: 'canto bl' }, el('span', { class: 'etiqueta nome' }, c.nome)),
    el('div', { class: 'canto br some' }, som, botao('pip', 'Soltar ' + c.nome + ' em PIP', () => app.pip(c.id)), botao('full', 'Tela cheia', () => app.pip(c.id, true))));
}
function camPequena(c) {
  const v = el('video'), sub = el('div', { class: 'sub' }, 'Abrindo'); tocadores.push(new AoVivo(v, { base: est.frigate.base, camera: c.id, aoMudar: (e, t) => { sub.textContent = t.texto(); } }));
  return el('div', { class: 'fcam' }, el('button', { type: 'button', class: 'quadro', 'aria-label': 'Ver ' + c.nome + ' grande', onclick: () => { camGrande = c.id; desenha(); } }, v), el('div', { class: 'cresce' }, el('strong', {}, c.nome), sub), botao('pip', 'Soltar ' + c.nome + ' em PIP', () => app.pip(c.id)));
}
let camGrande = '';
let luzAberta = '', encolhido = false;
const tres = () => { // sempre nesta ordem, em qualquer página: fixar, encolher e fechar
  const fixo = est.config.flut.fixo;
  return [SOLTO ? botao('encaixa', 'Voltar para o flutuante', () => app.flut('encaixa')) : el('button', { type: 'button', class: 'redondo' + (fixo ? ' forte' : ''), 'aria-pressed': String(fixo), 'aria-label': 'Manter na tela', title: fixo ? 'Volta a fechar ao clicar fora' : 'Manter na tela', onclick: async () => { await muda({ flut: { fixo: !fixo } }); desenha(); } }, icone('pin')),
    botao(encolhido ? 'down' : 'menos', encolhido ? 'Abrir de novo' : 'Encolher', async () => { encolhido = await app.flut('encolhe').catch(falha); desenha(); }), botao('x', 'Fechar', () => app.flut('fechar'))];
};
function topo() {
  const d = deckAtivo(), sub = d && est.ha.estado === 'conectado' ? luzesAcesas() : d || est.config.semCaixinha || !est.config.caixinha ? (est.ha.estado === 'conectado' ? casaDe() + ' conectado' : temCasa() ? est.ha.detalhe || 'Conectando' : 'Home Assistant não conectado')
    : est.cx.estado === 'conectada' ? 'Conectada' + (est.cx.dados.conectado ? ' · ' + est.cx.dados.conectado.nome : '') : est.cx.detalhe || 'Conectando';
  return el('header', {}, el('div', { class: 'cresce arrasta' }, el('strong', {}, d ? 'Casa' : 'Caixinha'), el('div', { class: 'sub', id: 'sub' }, sub)), !encolhido && podeEditar() ? botao(editaIni ? 'check' : 'edita', editaIni ? 'Pronto' : 'Editar o Início', () => { editaIni = !editaIni; desenha(); }, editaIni ? 'redondo forte' : undefined) : null, d && !encolhido && !editando ? adicionar(() => app.flut('janela', 'casa', { p: 'codigo', x: {} }), true) : null, encolhido || editando ? null : botao('win', 'Abrir a janela completa', () => app.flut('janela')), tres());
}
// uma luz de perto ocupa a janela toda; o voltar fica no canto, como nas outras páginas da caixinha
function paginaLuz(id) { if (editando || escolhendo || editaIni) return false; luzAberta = id; desenha(); return true; }
const fechaLuz = () => { luzAberta = ''; subiu = null; desenha(); }, volta1 = () => { if (!subiu || !subiu()) fechaLuz(); };
let subiu = null; // a câmera tem páginas dentro: o voltar sobe uma antes de sair
// os ajustes do aparelho abrem na janela do app: aqui não cabem
const ajustaAp = () => { const b = botao('gear', 'Ajustes do aparelho', () => { const x = aparDe(luzAberta); if (x) app.flut('janela', 'casa', { p: 'ajustes', x: { ref: x.a.ref, dp: x.t ? x.t.dp : '' } }); }); return aparPeca(b, () => { b.hidden = !aparDe(luzAberta); }); };
function luzPagina() {
  if (casaCx()) leApar();
  if (Casa.itens.get(luzAberta).cam) { const s = el('div', { class: 'sub' }), n = el('strong'), c = corpoCamera(luzAberta, (x) => { n.textContent = x.titulo; s.textContent = x.sub; }); subiu = c.sobe; meio = el('div', { class: 'meio' }, c); return tudo.replaceChildren(el('header', {}, botao('volta', 'Voltar', volta1), el('div', { class: 'cresce arrasta' }, n, s), ajustaAp(), tres()), meio); }
  subiu = null; const s = el('div', { class: 'sub' }), n = el('strong'); meio = el('div', { class: 'meio' }, corpoAparelho(luzAberta, fechaLuz));
  tudo.replaceChildren(el('header', {}, botao('volta', 'Voltar', fechaLuz), el('div', { class: 'cresce arrasta' }, n, s), ajustaAp(), tres()), meio); Casa.liga(luzAberta, (i) => { n.textContent = i ? i.nome : 'Aparelho'; s.textContent = i ? i.texto : 'Não encontrado'; });
}
const semHA = () => el('div', { class: 'cartao vazio' }, el('h2', {}, temCasa() ? est.ha.detalhe || 'Conectando…' : 'Conecte o Home Assistant'), temCasa() && est.ha.estado !== 'recusado' ? null : bt('Abrir a janela', () => app.flut('janela'), null, true));

// ---- abas
let meio;
// portas abertas, vazamento, fumaça: o que a casa quer dizer agora
function avisosGrupo() { const l = avisosCasa(); return l.length ? [grupo('fl:avisos', 'Avisos da casa', l[0].nome + ' · ' + l[0].texto + faz(l[0]) + (l.length > 1 ? ` e mais ${l.length - 1}` : ''), () => el('div', { class: 'pilha' }, l.slice(0, 8).map((i) => item(iconeDe(i), i.nome, i.texto + faz(i)))))] : []; }
const abre1 = (k) => { aba = k; luzAberta = ''; editando = editaIni = novoLink = escolhendo = false; localStorage.setItem('aba', k); desenha(); };
function nav() {
  const abas = ABAS.filter(([k]) => k !== 'caixinha' || !est.config.semCaixinha);
  return el('nav', { class: 'abas', 'aria-label': 'Seções' }, abas.map(([k, n, l]) => el('button', { type: 'button', 'aria-current': k === aba ? 'page' : null, onclick: () => abre1(k) }, icone(n), l)));
}
function resumido() {
  meio = el('div', { class: 'meio' }); tudo.replaceChildren(topo(), meio, nav());
  if (aba === 'cameras') camerasAba();
  if (aba === 'caixinha') caixinhaAba(); if (aba === 'inicio') inicioAba(); if (aba === 'links') linksAba();
}
function camerasAba() {
  if (!est.cameras.length) return meio.append(el('div', { class: 'cartao vazio' }, el('h2', {}, 'Conecte o Frigate'), bt('Abrir a janela', () => app.flut('janela'), null, true)));
  const g = est.cameras.find((c) => c.id === camGrande) || est.cameras[0], parado = est.pausadoAte > Date.now();
  meio.append(cam(g), ...est.cameras.filter((c) => c !== g).map(camPequena), el('div', { class: 'linha' }, el('h2', { class: 'cresce' }, 'Últimos alertas'), bt(parado ? 'Voltar com os alertas' : 'Pausar 1 h', async () => { await app.pausar(parado ? 0 : 60).catch(falha); est = await app.estado(); desenha(); }, 'snooze')), el('div', { class: 'pilha', id: 'ultimos' }, nota('Buscando…'))); ultimos(); pintaDetec();
}
async function ultimos() {
  const d = document.getElementById('ultimos'); if (!d) return; const nome = (id) => (est.cameras.find((c) => c.id === id) || { nome: id }).nome;
  try { const l = await alertasRecentes(d.dataset.n || 4); if (d.isConnected) d.replaceChildren(...(l.length ? l.map((e) => item(ICONE_OBJETO[e.label] || 'cam', `${nomeObjeto(e.label)} · ${nome(e.camera)}`, quando(e), e.has_clip ? botao('play', 'Ver gravação', () => app.abreEvento(e)) : null)) : [nota('Nenhum alerta desde ontem.')])); } catch { if (d.isConnected) d.replaceChildren(nota('Não deu para buscar os alertas.')); }
}
// Início: blocos que a pessoa escolhe. A ordem fica guardada neste PC
let editaIni = false;
const podeEditar = () => aba === 'inicio' && !SOLTO; // o lápis fica no alto, e vira um certo no mesmo lugar
function blocosFlut() {
  const sem = est.config.semCaixinha, d = est.cx.dados, l = {};
  for (const c of est.cameras) l['cam:' + c.id] = ['Câmera ' + c.nome, () => cam(c)];
  if (!est.cameras.length) l['cam:'] = ['Câmera', () => cartao(nota('Conecte o Frigate na janela para ver a câmera aqui.'))];
  if (!sem) {
    l.musica = ['Música', () => (d ? cartao(musica()) : cartao(item('spk', 'Caixinha', est.config.caixinha ? est.cx.detalhe || 'Conectando' : 'Não conectada')))];
    if (d) { l.som = ['Volume e brilho', () => el('div', { class: 'pilha junta' }, volume(), brilho())]; l.atalhos = ['Atalhos da caixinha', atalhosCx]; }
  }
  l.aparelhos = ['Aparelhos', () => (editaIni ? escolheAparelhos(desenha) : inicioCasa().length ? el('div', { class: 'grade larg' }, inicioCasa().map((id) => quadro(id))) : nota('Toque no lápis para escolher os aparelhos.'))];
  l.cenas = ['Cenas', () => { const c = [...Casa.itens.values()].filter((i) => i.id.startsWith('scene.')).slice(0, 8); return c.length ? el('div', { class: 'linha quebra junta' }, c.map((i) => pilula(i.nome, false, () => tocar(i, () => recado(i.nome + ' ativada'))))) : nota('Nenhuma cena.'); }];
  l.alertas = ['Últimos alertas', () => el('div', { class: 'pilha', id: 'ultimos', 'data-n': 3 }, nota('Buscando…'))]; return l;
}
function atalhosCx() {
  const d = est.cx.dados, g = el('div', { class: 'grade larg' });
  return ajPeca(g, (v) => { const n = v && v.noturno !== 'colorido', p = v && v.nao_perturbe; g.replaceChildren(atalho('bt', 'Bluetooth', !d.bt_ligado ? 'Desligado' : d.conectado ? d.conectado.nome : 'Ligado', d.bt_ligado, () => cmd('bt_ligado', d.bt_ligado ? 'OFF' : 'ON'), 'conexoes'),
    atalho('lua', 'Modo noturno', !v ? '—' : v.noturno === 'auto' ? 'Automático' : n ? 'Ligado' : 'Desligado', n, () => poeAj('noturno', n ? 'colorido' : 'noturno', { noturno: n ? 'colorido' : 'noturno' }), 'cxajustes', 'tela'), atalho('nao', 'Não perturbe', !v ? '—' : p ? 'Ligado' : 'Desligado', p, () => poeAj('nao_perturbe', !p, { nao_perturbe: !p }), 'cxajustes', 'dnd'), atalho('resumo', 'Descanso', 'Ver relógio', false, () => poeAj('descansar', true), 'cxajustes', 'desc')); });
}
function inicioAba() {
  const l = blocosFlut(), c1 = est.cameras.find((x) => x.id === est.config.camera) || est.cameras[0], ordem = (est.config.flutInicio || ['cam:' + (c1 ? c1.id : ''), 'musica', 'som', 'atalhos', 'aparelhos']).filter((k) => l[k]), guarda = async (x) => { if (await muda({ flutInicio: x })) desenha(); };
  if (editaIni) meio.append(el('div', { class: 'linha' }, el('h2', { class: 'cresce' }, 'O que aparece no Início'), est.config.flutInicio ? bt('Padrão', async () => { if (await muda({ flutInicio: null, inicioCasa: null })) desenha(); }) : null));
  ordem.forEach((k, i) => {
    if (!editaIni) return meio.append(l[k][1]()); const move = (n) => { const x = [...ordem]; [x[i], x[n]] = [x[n], x[i]]; guarda(x); }, dentro = k === 'aparelhos' ? l[k][1]() : null;
    meio.append(el('div', { class: 'blocoe' }, barraBloco(l[k][0], i ? botao('up', 'Subir ' + l[k][0], () => move(i - 1)) : null, i < ordem.length - 1 ? botao('down', 'Descer ' + l[k][0], () => move(i + 1)) : null, botao('x', 'Tirar do Início: ' + l[k][0], () => guarda(ordem.filter((y) => y !== k)))), dentro));
  });
  const fora = Object.keys(l).filter((k) => !ordem.includes(k));
  if (editaIni) { if (fora.length) meio.append(el('div', { class: 'linha quebra junta' }, fora.map((k) => bt(l[k][0], () => guarda([...ordem, k]), 'plus')))); }
  pintaCx(); pintaDetec(); ultimos();
}
// toque: liga e desliga na hora. Seta: a página dele na janela
const atalho = (n, a, b, on, f, tela, parte) => el('div', { class: 'quadrinho' + (on ? ' ligado' : '') }, el('button', { type: 'button', class: 'aparelho', 'aria-pressed': String(!!on), onclick: f }, el('span', { class: 'ic' }, icone(n)), el('span', { class: 'nm' }, el('strong', {}, a), el('span', { class: 'est' }, b))), el('button', { type: 'button', class: 'redondo pino seta', 'aria-label': 'Abrir ' + a + ' na janela', title: 'Abrir ' + a, onclick: () => app.flut('janela', tela, parte).catch(falha) }, icone('chev', 20)));
let ondeLink = localStorage.getItem('ondeLink') || 'pc', verRede = 'bt', novoLink = false;
function linksAba() {
  const sem = est.config.semCaixinha, onde = sem ? 'pc' : ondeLink, l = [...est.config.links, ...(est.config.ha && !casaCx() ? [{ nome: 'Home Assistant', url: est.config.ha }] : []), ...(est.config.frigate && !casaCx() ? [{ nome: 'Frigate', url: est.config.frigate }] : [])];
  const abre = (x) => app.link(x.url, onde).then(() => recado(onde === 'pc' ? 'Aberto no navegador' : x.nome + ' na caixinha')).catch(falha);
  meio.append(...[sem ? null : el('div', { class: 'linha' }, nota('Abrir em'), el('div', { class: 'cresce' }, segm([['pc', 'tela', 'Este PC'], ['caixinha', 'spk', 'Caixinha']], onde, (k) => { ondeLink = k; localStorage.setItem('ondeLink', k); desenha(); }))),
    el('div', { class: 'grade' }, l.map((x) => el('button', { type: 'button', class: 'linkf', title: x.url, onclick: () => abre(x) }, letra(x), el('strong', {}, x.nome)))), novoLink ? null : bt('Novo link', () => { novoLink = true; desenha(); }, 'plus')].filter(Boolean));
  if (novoLink) {
    const u = el('input', { type: 'text', 'aria-label': 'Endereço do site', placeholder: 'Cole o endereço' }), n = el('input', { type: 'text', 'aria-label': 'Nome', placeholder: 'Nome (opcional)', maxlength: 40 }), fim = () => { novoLink = false; desenha(); };
    const ok = async () => { const x = arrumaLink(u.value); if (!x) return recado('Endereço inválido'); if (await muda({ links: [...est.config.links.filter((y) => y.url !== x.href), { nome: n.value.trim() || x.hostname.replace(/^www\./, '').split('.')[0].replace(/^./, (y) => y.toUpperCase()), url: x.href }] })) fim(); };
    u.onkeydown = n.onkeydown = (e) => { if (e.key === 'Enter') ok(); if (e.key === 'Escape') { e.stopPropagation(); fim(); } }; meio.append(cartao(u, n, el('div', { class: 'linha dir1' }, bt('Cancelar', fim), bt('Guardar', ok, 'check', true)))); u.focus();
  }
  if (!sem) meio.append(cartao(el('div', { class: 'linha' }, icone('ext', 22), el('span', { class: 'sub cresce' }, 'Para enviar a página aberta no navegador, clique nela com o botão direito. Precisa da extensão.'))));
}
function caixinhaAba() {
  if (!est.cx.dados) return meio.append(el('div', { class: 'cartao vazio' }, el('h2', {}, est.config.caixinha ? est.cx.detalhe || 'Conectando à caixinha…' : 'Conecte a caixinha'), est.config.caixinha && est.cx.estado !== 'recusada' ? null : bt('Abrir a janela', () => app.flut('janela'), null, true)));
  meio.append(segm([['bt', 'bt', 'Bluetooth'], ['wifi', 'wifi', 'Rede']], verRede, (k) => { verRede = k; desenha(); }));
  if (verRede === 'bt') meio.append(cartao(bluetooth()), cartao(el('h2', {}, 'Saída do som'), el('div', { class: 'linha quebra junta' }, saidas()), volume()), cartao(visivel()));
  else meio.append(cartao(item('cabo', 'Cabo de rede', 'Em uso · ' + est.config.caixinha.host)), wifiCartao());
  pintaCx();
}

let tipo = 'ha';
function escolher() {
  const res = el('div', { class: 'pilha rola' }), fecha = () => { escolhendo = false; desenha(); };
  const poeNovo = (t) => { escolhendo = false; poe([...paginas()[pag], t]); }, linhaN = (n, a, b, t) => item(n, a, b, botao('plus', 'Adicionar ' + a, () => poeNovo(t)));
  const TIPOS = [['ha', 'Aparelhos'], ['cena', 'Cenas'], ['cam', 'Câmeras'], ['link', 'Links'], ['prog', 'Programas'], ...(est.config.semCaixinha ? [] : [['app', 'Apps da caixinha'], ['player', 'Música']])];
  let progs = []; const mostraProg = (x) => res.replaceChildren(...progs.filter((p) => p.nome.toLowerCase().includes(x.trim().toLowerCase())).slice(0, 60).map((p) => linhaN('win', p.nome, 'Programa deste PC', { t: 'prog', p: p.p, nome: p.nome, w: 1, h: 1 })));
  const campo = busca('Buscar pelo nome', '', async (x) => { if (tipo === 'prog') return mostraProg(x); const l = await app.casaBusca(x || ' ').catch(() => []); res.replaceChildren(...l.map((i) => linhaN(iconeDe(i), i.nome, i.area || i.texto, { t: 'ha', id: i.id, w: 1, h: 1 }))); });
  const mostra = async () => {
    campo.hidden = !['ha', 'prog'].includes(tipo); campo.querySelector('input').value = ''; res.replaceChildren();
    if (tipo === 'ha') { if (est.ha.estado !== 'conectado') return res.replaceChildren(el('span', { class: 'sub' }, `Conecte ${oDaCasa()} na janela.`)); const l = await app.casaBusca('').catch(() => []); res.replaceChildren(...l.map((i) => linhaN(iconeDe(i), i.nome, i.area || i.texto, { t: 'ha', id: i.id, w: 1, h: 1 }))); }
    if (tipo === 'cena') { const l = [...Casa.itens.values()].filter((i) => /^(scene|script)\./.test(i.id)); res.replaceChildren(...(l.length ? l.map((i) => linhaN(iconeDe(i), i.nome, 'Cena', { t: 'ha', id: i.id, w: 1, h: 1 })) : [nota('Nenhuma cena.')])); }
    if (tipo === 'prog') { res.replaceChildren(nota('Buscando…')); progs = await app.programas().catch(() => []); if (tipo === 'prog') mostraProg(''); }
    if (tipo === 'cam') { const l = camsCasa(); res.replaceChildren(...(l.length ? l.map((c) => linhaN('cam', c.nome, 'Só os controles', { t: 'ha', id: c.id, w: 2, h: 1 })) : [nota('Nenhuma câmera com controles na caixinha.')])); }
    if (tipo === 'player') res.replaceChildren(linhaN('nota', 'Música da caixinha', 'Capa e botões', { t: 'player', w: 4, h: 1 }));
    if (tipo === 'app') { const l = await app.cxApps().catch(() => []); res.replaceChildren(...(l.length ? l.map((a) => linhaN('win', a.nome, 'Abre na tela da caixinha', { t: 'app', id: a.id, nome: a.nome, glifo: a.glifo, cor: a.cor, icone: a.icone, w: 1, h: 1 })) : [el('span', { class: 'sub' }, 'Conecte a caixinha na janela.')])); }
    if (tipo === 'link') {
      const u = el('input', { type: 'text', 'aria-label': 'Endereço do site', placeholder: 'youtube.com' }), n = el('input', { type: 'text', 'aria-label': 'Nome', placeholder: 'Nome (opcional)', maxlength: 40 });
      const vai = (onde) => { let x = u.value.trim(); if (!x) return u.focus(); if (!/^https?:\/\//i.test(x)) x = 'https://' + x; let h; try { h = new URL(x); if (!/^https?:$/.test(h.protocol)) throw 0; } catch { return recado('Endereço inválido'); } poeNovo({ t: 'link', url: h.href, nome: n.value.trim() || h.hostname.replace(/^www\./, ''), onde, w: 1, h: 1 }); };
      res.replaceChildren(u, n, el('span', { class: 'sub' }, 'Onde ele abre'), el('div', { class: 'linha' }, bt('Neste PC', () => vai('pc'), 'tela', true), est.config.semCaixinha ? null : bt('Na caixinha', () => vai('caixinha'), 'spk')));
    }
  };
  const chips = el('div', { class: 'linha quebra junta' }, TIPOS.map(([k, l]) => { const p = pilula(l, tipo === k, () => { tipo = k; for (const x of chips.children) x.setAttribute('aria-pressed', String(x === p)); mostra(); }); return p; }));
  mostra();
  return el('div', { class: 'folha', role: 'dialog', 'aria-label': 'Adicionar ao deck' }, el('div', { class: 'linha' }, el('h2', { class: 'cresce' }, 'Adicionar ao deck'), botao('x', 'Fechar', fecha)), chips, campo, res);
}

const chave = () => JSON.stringify([est.config.flut.fixo, est.config.fixados, est.config.links, est.config.flutInicio, est.config.inicioCasa, est.pausadoAte, est.cx.dados && est.cx.dados.visivel, deckAtivo() ? 0 : est.config.nomes, est.config.deck, est.config.semCaixinha, est.config.ha, est.ha.via, est.config.caixinha, est.ha.estado, !!est.cx.dados, est.cx.estado, est.cameras, est.frigate.base, est.cx.dados && [est.cx.dados.saidas, est.cx.dados.saida_atual, est.cx.dados.pareados, est.cx.dados.proximos, est.cx.dados.conectado, est.cx.dados.bt_ligado, est.cx.dados.procurando]]);
function desenha() { solta(); Casa.limpa(); desenhou = chave(); if (document.hidden) return; if (!ABAS.some(([k]) => k === aba) || (aba === 'caixinha' && est.config.semCaixinha)) aba = 'casa'; if (encolhido) return tudo.replaceChildren(topo()); if (luzAberta && Casa.itens.has(luzAberta)) return luzPagina(); deckAtivo() ? deck() : resumido(); }
app.ouve((n) => {
  if (!est) return;
  if (n.tipo === 'inteiro') { encolhido = false; return desenha(); }
  if (n.tipo === 'deck' && !SOLTO) { luzAberta = ''; deckTela = 'deck'; if (aba !== 'casa') abre1('casa'); else desenha(); }
  if (n.tipo === 'detecta') detectou(n); if (n.tipo === 'evento') ultimos();
  if (n.tipo === 'aparelhos') recebeApar(n.d);
  if (n.tipo === 'casa') { if (n.tudo) Casa.carrega().catch(() => {}); else Casa.recebe(n.itens); const s = document.getElementById('sub'); if (s && deckAtivo() && !luzAberta) s.textContent = luzesAcesas(); }
  if (n.tipo === 'estado') { est = n.estado; if (chave() !== desenhou && !escolhendo && !document.querySelector('.levado,.cresce1') && !document.activeElement?.matches('input[type=text]')) desenha(); else pintaCx(); }
});
document.addEventListener('visibilitychange', async () => { if (!est) return; if (document.hidden) { solta(); luzAberta = ''; return; } if (est.ha.estado === 'conectado') await Casa.carrega().catch(() => {}); desenha(); });
document.addEventListener('keydown', (e) => { if (e.key !== 'Escape' || document.querySelector('dialog[open]')) return; if (luzAberta) volta1(); else if (escolhendo) { escolhendo = false; desenha(); } else if (editaIni) { editaIni = false; desenha(); } else if (editando) { if (deckAtivo()) editaDeck(false); else { editando = false; desenha(); } } else app.flut('fechar'); });
app.estado().then(async (e) => { est = e; if (e.ha.estado === 'conectado') await Casa.carrega().catch(() => {}); desenha(); });
