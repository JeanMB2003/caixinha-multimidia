// Janela principal: menu, troca de telas e o estado que vem do processo principal
let est, tela = 'inicio', atual = '', tocadores = [], comSom = false;
const $ = (i) => document.getElementById(i);
const TELAS = [['inicio', 'painel', 'Início'], ['cameras', 'cam', 'Câmeras'], ['casa', 'home', 'Casa'], ['caixinha', 'spk', 'Caixinha', 1], ['conexoes', 'bt', 'Bluetooth e rede', 1], ['links', 'link', 'Links'], ['arquivos', 'pasta', 'Arquivos', 1], ['ia', 'voz', 'Assistente de voz', 1], ['sistema', 'monitor', 'Sistema', 1], ['alertas', 'bell', 'Alertas'], ['servicos', 'srv', 'Serviços'], ['extensao', 'ext', 'Extensão', 1], ['ajustes', 'gear', 'Ajustes']];
const MAE = { cxajustes: 'caixinha', controle: 'caixinha', ftp: 'arquivos', kronos: 'ia', papel: 'ajustes' }; // páginas que abrem de dentro de outra
const SIT = { conectado: 'Conectado', conectando: 'Conectando', caiu: 'Sem conexão', 'sem-endereco': 'Falta o endereço', parado: 'Parado' };
const titulo = (a, b, ...r) => el('div', { class: 'linha quebra' }, el('div', { class: 'cresce' }, el('h1', {}, a), el('span', { class: 'sub' }, b)), r);
async function muda(x) { try { est = await app.config(x); return true; } catch (e) { falha(e); return false; } }
const mudaEDesenha = async (x) => { if (await muda(x)) desenha(); };

function solta() { tocadores.forEach((t) => t.fecha()); tocadores = []; }
function vivo(camera, marca) {
  const v = el('video');
  tocadores.push(new AoVivo(v, { base: est.frigate.base, camera, aoMudar: (e, t) => { if (marca) { marca.classList.toggle('espera', e !== 'ao-vivo'); marca.textContent = t.texto(est.config.atraso); } } }));
  return v;
}
// cartões do pé do menu: o que toca na caixinha e se está tudo no ar
function rodape() {
  const mini = (f, a, b, erro, k = 'caixinha') => el('button', { type: 'button', class: 'cartao', 'aria-label': a + ' · ' + b, title: a + ' · ' + b, onclick: () => vai(k) }, f, el('div', { class: 'cresce' }, el('strong', {}, a), el('span', { class: 'sub' + (erro ? ' erro' : '') }, b)));
  if (est.config.semCaixinha) {
    const falta = [est.ha.estado !== 'conectado' && 'Casa', est.frigate.estado !== 'conectado' && 'Câmeras'].filter(Boolean);
    return [mini(bola('home', 'forte'), falta.length ? 'Sem conexão' : 'Tudo certo', falta.length ? falta.join(' e ') : 'Casa e câmeras no ar', falta.length, 'servicos')];
  }
  const t = (est.cx.dados && est.cx.dados.tocando) || {}, sit = { conectada: 'Conectada', recusada: 'Precisa parear' }[est.cx.estado] || (est.config.caixinha ? est.cx.detalhe || 'Conectando' : 'Não conectada');
  return [t.titulo ? mini(el('span', { class: 'capa anda' + (/playing/i.test(t.estado || '') ? '' : ' parada'), 'aria-hidden': 'true' }, el('i'), el('i'), el('i')), t.titulo, t.artista || 'Na caixinha') : null, mini(bola('spk', 'forte'), 'Caixinha', sit)].filter(Boolean);
}
// Sistema só existe para quem tem caixinha com o Proxmox configurado
const cabe = (x) => (!x[3] || !est.config.semCaixinha) && (x[0] !== 'sistema' || (!!est.config.caixinha && est.config.temSistema));
function menu() {
  const t = (est.cx.dados && est.cx.dados.tocando) || {}, k = JSON.stringify([tela, est.config.temSistema, est.config.semCaixinha, !!est.config.caixinha, est.cx.estado, est.cx.detalhe, est.ha.estado, est.frigate.estado, t.titulo, t.artista, t.estado]); if (menu.k === k) return; menu.k = k;
  const foco = document.activeElement?.closest('#nav button')?.getAttribute('aria-label');
  $('nav').replaceChildren(el('div', { class: 'marca' }, el('img', { src: 'icone.png', alt: '', draggable: 'false' }), el('span', {}, 'Caixinha')), ...TELAS.filter(cabe).map(([q, n, l]) => el('button', { type: 'button', 'aria-current': q === (MAE[tela] || tela) ? 'page' : null, 'aria-label': l, title: l, onclick: () => vai(q) }, bola(n), el('span', {}, l))), el('div', { class: 'rodape' }, rodape()));
  if (foco) $('nav').querySelector(`[aria-label="${foco}"]`)?.focus();
}
function vai(k) { desenha.vez++; if (k === 'cameras' && tela !== 'cameras' && modoCam !== 'vivo') { modoCam = 'vivo'; dia = null; momento = 0; eventoAberto = null; painelTempo = ''; } tela = k; editaIni = false; desenha(); const m = $('main'); m.classList.remove('entra'); void m.offsetWidth; m.classList.add('entra'); }
// de que pedaço do estado cada tela depende: só redesenha quando ele muda
const DEPENDE = {
  inicio: () => [est.config.casaLink, est.config.ocultos, est.config.inicio, est.config.inicioCasa, est.cameras, est.frigate.base, est.ha.estado, est.config.fixados, est.config.links, est.config.semCaixinha, est.config.nomes, est.config.caixinha, est.cx.estado, est.cx.dados && [est.cx.dados.bt_ligado, est.cx.dados.conectado]],
  cameras: () => [est.cameras, est.frigate.base, est.cameras.length ? 0 : [est.frigate.estado, est.frigate.detalhe], est.config.semCaixinha],
  casa: () => [est.casa.estado, est.config.casaLink, est.config.ocultos, est.config.semCaixinha, est.config.caixinha, est.ha.estado, est.ha.detalhe, est.ha.via, est.config.ha, est.config.fixados, est.config.nomes, est.cx.estado, casaVer === 'deck' && [est.config.deck, est.cameras, est.frigate.base, !!est.cx.dados]],
  alertas: () => [est.cameras, est.pausadoAte, est.ha.estado, est.config.regras, est.config.haRegras, { ...est.config.pip, x: est.config.pip.x === null, y: 0, largura: 0 }, est.config.quieto, est.telas],
  ajustes: () => [est.config, est.iniciar, est.casa.estado, est.ha.estado, est.frigate.estado, est.cx.estado, est.cameras.length], cxajustes: () => [chaveCx(), est.cx.dados && est.cx.dados.visivel], extensao: () => [est.config.ext], servicos: () => [!!est.cx.dados, est.frigate.estado, est.frigate.detalhe, est.ha, est.casa.estado, est.config.casaLink, est.config.semCaixinha, est.config.ha, est.config.frigate, est.config.daCaixinha, est.config.avisaQueda, est.cx.estado, est.cameras.length],
  conexoes: () => [chaveCx(), est.cx.tem, est.cx.dados && est.cx.dados.visivel], ftp: () => [est.cx.estado], papel: () => [est.config.tema, est.config.caixinha, est.config.semCaixinha, est.cx.estado, (est.cx.tem || {}).papel], sistema: () => [est.config.temSistema, est.config.semCaixinha], ia: () => [est.cx.estado, est.ha.estado], kronos: () => [est.ha.estado, est.config.kronos], arquivos: () => [est.cx.estado, est.config.caixinha], links: () => [est.config.links, subLinks(), est.config.ha, est.config.frigate, est.config.semCaixinha], controle: () => [est.ctl, est.config.controle, est.cx.estado],
};
const chaveTela = () => (DEPENDE[tela] ? JSON.stringify(DEPENDE[tela]()) : '');
let desenhada = '', telaAntes = ''; desenha.vez = 0;
function desenha() {
  if (!cabe(TELAS.find(([k]) => k === (MAE[tela] || tela)))) tela = 'inicio';
  solta(); menu(); Casa.limpa(); casaTela.lista = casaTela.sub = null; desenhada = chaveTela();
  const m = $('main'), rola = telaAntes === tela ? m.scrollTop : 0; telaAntes = tela; m.replaceChildren();
  ({ inicio, cameras, casa: casaTela, caixinha: caixinhaTela, controle: controleTela, conexoes, links, arquivos, ftp, ia, kronos, sistema, papel: papelTela, alertas, servicos, extensao, ajustes, cxajustes })[tela](m);
  m.scrollTop = rola;
}

let antesDaHora = null; // pedido de abrir uma página que chegou com a janela ainda carregando
const chegou = (n) => {
  if (!est) { if (n.tipo === 'vai' || n.tipo === 'camera') antesDaHora = n; return; }
  if (n.tipo === 'camera' && n.evento) verEvento(n.evento); else if (n.tipo === 'camera') { atual = n.camera; modoCam = 'vivo'; dia = null; momento = 0; eventoAberto = null; vai('cameras'); }
  if (n.tipo === 'evento') { if (tela === 'cameras') { eventos(); if (fita.atualiza) fita.atualiza(); } }
  if (n.tipo === 'evento' && tela === 'inicio') alertasDeHoje();
  if (n.tipo === 'vai' && DEPENDE[n.tela]) { const p = n.tela === 'casa' && n.parte; if (n.parte && !p) listaSel.cx = n.parte; vai(n.tela); if (p && PAG[p.p]) leApar().then(() => { if (!temApar()) return; if (p.p === 'codigo') abreCadastro(p.x.lugar); else Jan.abre(p.p, p.x || {}); }); }
  if (n.tipo === 'pipOnde') { est.pipOnde = n.onde; pintaPrevia(); }
  if (n.tipo === 'detecta') detectou(n);
  if (n.tipo === 'nome' && tela === 'kronos' && peloNome.pinta) peloNome.pinta();
  if (n.tipo === 'aparelhos') recebeApar(n.d);
  if (n.tipo === 'casa') { if (n.tudo) Casa.carrega().then(() => { if (casaTela.lista) casaTela.lista(); else if (tela === 'inicio') desenha(); }).catch(() => {}); else Casa.recebe(n.itens); if (casaTela.sub) casaTela.sub(); }
  if (n.tipo === 'estado') {
    const a = est, foco = document.activeElement?.matches('input:not([type=range]),select'); est = n.estado; menu(); pintaCx(); pintaPrevia();
    if (tela === 'caixinha') { if (a.ctl.modo !== est.ctl.modo) pintaCtl(); if (JSON.stringify(a.config.caixinha) !== JSON.stringify(est.config.caixinha) || !a.cx.dados !== !est.cx.dados) desenha(); else if (est.cx.dados) atualizaCx(); }
    else if (chaveTela() !== desenhada && !foco && !gravando) desenha();
  }
};
app.ouve(chegou);
document.addEventListener('visibilitychange', () => { if (!est) return; if (tela === 'caixinha') { if (document.hidden) solta(); else desenha(); } if (!document.hidden && est.ha.estado === 'conectado') Casa.carrega().catch(() => {}); });
app.estado().then(async (e) => { est = e; if (e.ha.estado === 'conectado') await Casa.carrega().catch(() => {}); desenha(); if (antesDaHora) chegou(antesDaHora); });
