const { app, clipboard, BrowserWindow, Tray, Menu, Notification, ipcMain, nativeImage, nativeTheme, screen, safeStorage, shell, systemPreferences } = require('electron');
const path = require('node:path'), fs = require('node:fs'), { execFile } = require('node:child_process');
const { Config } = require('./config'), { Frigate, limpaEndereco } = require('./frigate'), { Alertas, regrasPadrao, nomeObjeto } = require('./regras');
const { HA } = require('./ha'), { Caixinha } = require('./caixinha'), { Aparelhos } = require('./aparelhos'), casa = require('./casa'), { Controle } = require('./controle'), lan = require('./lanmouse'), { Tema, PAPEIS } = require('./tema'), { junta, iguais, curto } = require('./nomes'), { sair } = require('./entrar'), { Links, arruma: arrumaLinks } = require('./links');
const { RegrasCasa } = require('./regrasCasa'), { Vigia } = require('./vigia');

if (process.env.CAIXINHA_DADOS) app.setPath('userData', process.env.CAIXINHA_DADOS); // testes não mexem nos seus dados
if (!app.requestSingleInstanceLock()) app.quit();
app.setAppUserModelId('caixinha.windows');
app.commandLine.appendSwitch('autoplay-policy', 'no-user-gesture-required');
app.commandLine.appendSwitch('allow-file-access-from-files'); // as telas do app conversam entre si para dividir o mesmo vídeo; só abrem arquivos nossos

let cfg, tema, janela, bandeja, saindo = false, pausadoAte = 0;
const fr = new Frigate(), alertas = new Alertas(), pips = new Map(), ha = new HA(), cx = new Caixinha(), casaP = new Caixinha(); casaP.soCasa = true; // casaP: a caixinha de quem só colou o link da Casa
// a área de transferência responde com promessa neste Electron: sem o await tudo parecia senha e nada era copiado
const textoCopiado = async () => { for (const f of ['ExcludeClipboardContentFromMonitorProcessing', 'Clipboard Viewer Ignore']) if (await clipboard.has(f)) return ''; return String((await clipboard.readText()) || ''); }; // senha copiada de um cofre não sai daqui
const ctl = new Controle({ cx, exe: path.join(__dirname, '..', 'nativo', 'entrada.exe'), area: { le: textoCopiado, poe: (t) => Promise.resolve(clipboard.writeText(t)).catch(() => {}) } });
const UI = (f) => path.join(__dirname, '..', 'ui', f);
const web = { preload: path.join(__dirname, 'preload.js'), contextIsolation: true, sandbox: true, nodeIntegration: false };
const semSegredo = () => { const { segredos, ...d } = cfg.d; return d; };
const estado = () => ({ config: semSegredo(), ha: { estado: ha.estado, detalhe: ha.detalhe || '', via: ha.via, so: ha.so }, casa: { estado: casaP.estado, detalhe: casaP.detalhe || '' }, cx: { estado: cx.estado, detalhe: cx.detalhe || '', dados: cx.dados, capa: cx.capa || '', tem: cx.tem }, ctl: ctl.estado, frigate: { estado: fr.estado, detalhe: fr.detalhe || '', base: fr.base, ip: fr.ip || '' }, cameras: fr.cameras, pausadoAte, telas: screen.getAllDisplays().length, pipOnde: ondePip(), versao: require('../package.json').version, iniciar: app.isPackaged ? app.getLoginItemSettings().executableWillLaunchAtLogin : null });
const avisa = () => { for (const w of BrowserWindow.getAllWindows()) if (!w.isDestroyed()) w.webContents.send('novidade', { tipo: 'estado', estado: estado() }); };
// trocou o tema: as janelas repintam (menos as de vidro: pintar o fundo delas deixava um quadro escuro atrás da barra do assistente) e a barra do Windows acompanha
function temaMudou() { const c = tema.cores(); for (const w of BrowserWindow.getAllWindows()) if (!w.isDestroyed() && w !== fonte) { w.setBackgroundColor(w.vidro ? '#00000000' : c.fundo); w.webContents.send('novidade', { tipo: 'tema' }); } if (janela && !janela.isDestroyed()) janela.setTitleBarOverlay({ color: '#00000000', symbolColor: c.simbolo, height: 40 }); }
function tranca(w) { w.webContents.setWindowOpenHandler(() => ({ action: 'deny' })); w.webContents.on('will-navigate', (e) => e.preventDefault()); }

// A janela "fonte" recebe as câmeras uma vez só; as outras nascem dela para mostrar o mesmo vídeo
let fonte, pedido = null, fila1 = Promise.resolve();
function abreFonte() {
  fonte = new BrowserWindow({ show: false, skipTaskbar: true, title: 'Caixinha', webPreferences: { ...web, backgroundThrottling: false } });
  fonte.webContents.on('will-navigate', (e) => e.preventDefault());
  fonte.webContents.setWindowOpenHandler(() => { if (!pedido) return { action: 'deny' }; const p = pedido; pedido = null; return { action: 'allow', createWindow: (o) => { p.w = new BrowserWindow({ ...o, ...p.opcoes, webPreferences: { ...o.webPreferences, ...p.opcoes.webPreferences } }); const w = p.w; w.pronto = new Promise((r) => { w.once('ready-to-show', r); }); w.carregou = new Promise((r) => { w.webContents.once('did-finish-load', r); }); return w.webContents; } }; }); // pronto/carregou: escuta já, a tela pode ficar pronta antes de quem pediu
  fonte.webContents.on('render-process-gone', () => { if (!saindo) { saindo = true; app.relaunch(); app.exit(0); } }); // as telas dividem o processo dela
  fonte.pronta = fonte.loadFile(UI('fonte.html'));
}
function nova(opcoes, arquivo) {
  const x = fila1.then(async () => { await fonte.pronta; const p = (pedido = { opcoes }); await fonte.webContents.executeJavaScript(`void window.open(${JSON.stringify(arquivo)}, '', 'popup')`, true); if (!p.w) { pedido = null; throw new Error('A janela não abriu'); } return p.w; });
  fila1 = x.catch(() => {}); return x;
}
let abrindoJanela;
async function abreJanela(camera, evento, onde) {
  if (abrindoJanela) await abrindoJanela;
  if (!janela) {
    let fim; abrindoJanela = new Promise((r) => { fim = r; });
    try { janela = await nova({ width: 1280, height: 860, minWidth: 760, minHeight: 560, show: false, backgroundColor: tema.cores().fundo, title: 'Caixinha', icon: UI('icone.png'), minimizable: true, resizable: true, skipTaskbar: false,
      titleBarStyle: 'hidden', titleBarOverlay: { color: '#00000000', symbolColor: tema.cores().simbolo, height: 40 }, webPreferences: web }, 'index.html'); } finally { abrindoJanela = null; fim(); }
    tranca(janela); janela.pronto.then(() => janela && janela.show());
    for (const e of ['show', 'hide', 'minimize', 'restore', 'closed']) janela.on(e, () => setImmediate(olhar));
    janela.on('close', (e) => { if (!saindo && cfg.d.bandeja) { e.preventDefault(); janela.hide(); } });
    janela.on('closed', () => { janela = null; if (!cfg.d.bandeja) { saindo = true; app.quit(); } });
  } else { if (janela.isMinimized()) janela.restore(); janela.show(); janela.focus(); }
  if (camera) { const manda = () => janela.webContents.send('novidade', { tipo: 'camera', camera, evento }); janela.carregou.then(manda); }
  if (onde) janela.carregou.then(() => janela && janela.webContents.send('novidade', { tipo: 'vai', ...onde }));
}

// a imagem é 16:9 e tem 2 px de borda; o rodapé só existe no alerta
const altPip = (l, comAlerta) => Math.round(((l - 4) * 9) / 16) + 4 + (comAlerta ? 56 : 0);
function ajustaPip(p) { if (p.w.isDestroyed() || p.w.isFullScreen()) return; const b = p.w.getBounds(), h = altPip(b.width, !!p.alerta), a = screen.getDisplayMatching(b).workArea; if (h !== b.height) p.w.setBounds({ ...b, y: Math.max(a.y, Math.min(b.y, a.y + a.height - h)), height: h }); }
// trocou de monitor ou voltou para o canto: quem está aberto acompanha na hora
function levaPips() { const l = [...pips.values()]; let i = 0; for (const p of l) if (!p.w.isDestroyed() && !p.w.isFullScreen()) { const b = p.w.getBounds(); p.w.setBounds({ ...lugarPip(b.height, i++), width: b.width, height: b.height }); } }
// tamanho escolhido em Alertas: o canto de baixo à direita da janela fica parado
function tamanhoPips() {
  for (const p of pips.values()) if (!p.w.isDestroyed() && !p.w.isFullScreen()) { const b = p.w.getBounds(), l = Math.max(280, Math.min(900, Math.round(cfg.d.pip.largura) || 440)), h = altPip(l, !!p.alerta), a = screen.getDisplayMatching(b).workArea; p.w.setBounds({ x: Math.max(a.x, b.x + b.width - l), y: Math.max(a.y, b.y + b.height - h), width: l, height: h }); }
}
function lugarPip(altura, n = pips.size) {
  const { largura, x, y, tela } = cfg.d.pip, todas = screen.getAllDisplays(), outras = todas.filter((d) => d.id !== screen.getPrimaryDisplay().id), area = ((tela && outras[(tela - 1) % Math.max(1, outras.length)]) || screen.getPrimaryDisplay()).workArea, empilha = n * (altura + 12);
  const dentro = x !== null && screen.getAllDisplays().some(({ workArea: a }) => x >= a.x - 20 && y >= a.y - 20 && x + 80 < a.x + a.width && y + 80 < a.y + a.height);
  const p = dentro ? { x, y: y - empilha } : { x: area.x + area.width - largura - 16, y: area.y + area.height - altura - 16 - empilha };
  const chao = screen.getDisplayNearestPoint({ x: Math.round(p.x) + 40, y: Math.round(p.y) + 40 }).workArea;
  return { x: Math.round(p.x), y: Math.round(Math.max(chao.y, Math.min(p.y, chao.y + chao.height - altura))) };
}
// onde o PIP fica no monitor, em frações: a prévia da página Alertas desenha isto
function ondePip(b) {
  const { x, y, largura } = cfg.d.pip, w = b ? b.width : largura, h = b ? b.height : altPip(largura, true), p = b || (x === null ? null : { x, y });
  const todas = screen.getAllDisplays(), dono = p && todas.find(({ workArea: a }) => p.x >= a.x - 20 && p.y >= a.y - 20 && p.x + 80 < a.x + a.width && p.y + 80 < a.y + a.height), a = (dono || screen.getPrimaryDisplay()).workArea, q = dono ? p : { x: a.x + a.width - w - 16, y: a.y + a.height - h - 16 };
  return [(q.x - a.x) / a.width, (q.y - a.y) / a.height, w / a.width, h / a.height].map((v) => Math.round(v * 1000) / 1000);
}
// alerta: { id, objeto, som, inicio } ou nada, quando a pessoa soltou a câmera
const nascendo = new Map(), dispensou = new Set(); // dispensou: câmeras cujo alerta foi fechado à mão nesta visita
async function abrePip(camera, alerta, soCheia) {
  const c = fr.cameras.find((k) => k.id === camera); if (!c) return false;
  if (nascendo.has(camera)) await nascendo.get(camera);
  let p = pips.get(camera);
  // alerta em outra câmera com um já aberto: a nova fica grande e a anterior vira miniatura no mesmo lugar
  if (!p && alerta) { const o = [...pips.values()].find((q) => q.alerta && !q.segura && !q.cheia && !q.w.isDestroyed()); if (o) { if (o.outra === camera && alerta.continua) { conta(o); mandaPip(o); return true; } trocaPip(o, camera); p = o; } }
  if (!p) {
    let fim, w; nascendo.set(camera, new Promise((r) => { fim = r; }));
    const largura = cfg.d.pip.largura, altura = altPip(largura, !!alerta);
    try { w = await nova({ width: largura, height: altura, ...lugarPip(altura), minWidth: 280, minHeight: 158, frame: false, show: false, skipTaskbar: true, alwaysOnTop: true, maximizable: false, fullscreenable: true, focusable: true,
      backgroundColor: tema.cores().fundo, title: 'Câmera ' + c.nome, roundedCorners: true, webPreferences: { ...web, backgroundThrottling: false } }, 'pip.html?camera=' + encodeURIComponent(camera)); } finally { nascendo.delete(camera); fim(); }
    p = { w, camera, outra: '', alerta: null, ids: new Set(), replay: null, bipe: 0, segura: false, soCheia: !!soCheia }; pips.set(camera, p);
    tranca(w); w.setAlwaysOnTop(true, 'screen-saver');
    w.pronto.then(() => { if (!w.isDestroyed()) w.showInactive(); }); // não rouba o teclado de quem está digitando
    const guarda = () => { if (w.isDestroyed() || w.isFullScreen() || p.mudando) return; const b = w.getBounds(); cfg.muda({ pip: { x: b.x, y: b.y, largura: b.width, antes: null } }); avisa(); };
    // a imagem inteira serve para arrastar, e por isso o Windows não conta à página que o mouse está em cima: quem olha é o app
    p.olho = setInterval(() => { if (w.isDestroyed() || !w.isVisible()) return; const m = screen.getCursorScreenPoint(), b = w.getBounds(), dentro = m.x >= b.x && m.y >= b.y && m.x < b.x + b.width && m.y < b.y + b.height; if (!p.onde || m.x !== p.onde.x || m.y !== p.onde.y) { p.onde = m; p.mexeu = Date.now(); } const em = dentro && (!p.cheia || Date.now() - p.mexeu < 2500); /* tela cheia: mouse parado esconde os comandos */ if (em !== p.mouse) { p.mouse = em; mandaPip(p); } }, 120);
    let vez = 0; const anda = () => { if (Date.now() - vez < 80 || p.mudando || w.isFullScreen() || !janela || janela.isDestroyed()) return; vez = Date.now(); janela.webContents.send('novidade', { tipo: 'pipOnde', onde: ondePip(w.getBounds()) }); };
    w.on('move', anda); w.on('resize', anda);
    const cheia = (sim) => () => { p.cheia = sim; conta(p); mandaPip(p); }; w.on('enter-full-screen', cheia(true)); for (const ev of ['blur', 'focus']) w.on(ev, () => { if (p.cheia) for (const t of [50, 400]) setTimeout(() => porCima(p), t); }); w.on('leave-full-screen', () => { if (p.soCheia) return w.close(); if (p.antesCheia) w.setBounds(p.antesCheia); setTimeout(() => { p.mudando = false; }, 300); w.setAlwaysOnTop(true, 'screen-saver'); cheia(false)(); ajustaPip(p); });
    w.on('moved', guarda); w.on('resized', () => { ajustaPip(p); guarda(); });
    w.on('closed', () => { clearTimeout(p.relogio); clearInterval(p.olho); pips.delete(p.camera); });
    w.carregou.then(() => mandaPip(p));
  }
  if (alerta) {
    // já aberto = já avisado: só um alerta novo, com a janela sem alerta, toca o som
    if (alerta.som && (!p.alerta || p.alerta.camera !== camera || alerta.teste)) p.bipe = Date.now();
    p.ids.add(alerta.id); p.replay = null; dispensou.delete(camera);
    p.alerta = { camera, ...alerta, nome: alerta.titulo || `${nomeObjeto(alerta.objeto)} · ${c.nome}` }; conta(p);
  } else if (p.alerta) { p.alerta = null; p.replay = null; clearTimeout(p.relogio); p.fecha = 0; }
  ajustaPip(p); mandaPip(p); return true;
}
function mandaPip(p) { if (!p.w.isDestroyed()) p.w.webContents.send('novidade', { tipo: 'pip', camera: p.camera, outra: p.outra, alerta: p.alerta, replay: p.replay, bipe: p.bipe, fecha: p.fecha || 0, segura: p.segura, cheia: !!p.cheia, mouse: !!p.mouse }); }
function trocaPip(p, camera) { pips.delete(p.camera); p.outra = p.camera; p.camera = camera; p.replay = null; p.ids.clear(); pips.set(camera, p); }
function conta(p, seg = cfg.d.pip.segundos) {
  clearTimeout(p.relogio); if (!p.alerta) return;
  p.fecha = Date.now() + seg * 1000;
  if (!p.segura && !p.cheia) p.relogio = setTimeout(() => { if (!p.w.isDestroyed()) p.w.close(); }, seg * 1000);
}

fr.on('estado', avisa);
fr.on('cameras', (cams) => { cfg.muda({ regras: [...regrasPadrao(cams, cfg.d.regras), ...cfg.d.regras.filter((r) => !cams.some((c) => c.id === r.camera && c.objetos.includes(r.objeto)))] }); avisa(); });
// o que está na frente da câmera agora: vira etiqueta em cima da imagem
fr.on('evento', (m) => { const e = m && m.after; if (e && e.id) for (const w of [janela, flut, solto, ...[...pips.values()].map((p) => p.w)]) if (w && !w.isDestroyed()) w.webContents.send('novidade', { tipo: 'detecta', id: e.id, camera: e.camera, objeto: e.label, fim: m.type === 'end' || !!e.false_positive || !!e.stationary }); });
fr.on('evento', (m) => {
  const a = alertas.avalia(m, cfg.d.regras, new Date(), pausadoAte); if (!a) return;
  if (a.tipo === 'abrir') {
    if (!a.continua) dispensou.delete(a.camera); else if (dispensou.has(a.camera)) return; // fechou à mão: a mesma visita não abre de novo
    const r = cfg.d.regras.find((x) => x.camera === a.camera && x.objeto === a.objeto); alerta(a.camera, a, r && r.pip === false);
  } else {
    const p = pips.get(a.camera); if (p && p.alerta && p.ids.has(a.id)) {
      if (a.tipo === 'fim') { p.ids.delete(a.id); if (!p.ids.size && a.fim) p.replay = { de: p.alerta.inicio, ate: a.fim }; } // foi embora: a janela mostra o replay
      if (a.tipo === 'fim' || cfg.d.pip.segue) { conta(p); mandaPip(p); }
    } else { const o = [...pips.values()].find((q) => q.outra === a.camera && q.alerta); if (o && a.tipo === 'segue' && cfg.d.pip.segue) { conta(o); mandaPip(o); } }
  }
  if (a.tipo !== 'segue') for (const w of [janela, flut, solto]) if (w && !w.isDestroyed()) w.webContents.send('novidade', { tipo: 'evento' });
});

// Quando ficar quieto: Não perturbe = só a central do Windows, sem som; tela cheia = faixa pequena, sem som
const EXE = path.join(__dirname, '..', 'nativo', 'entrada.exe');
const quieto = () => new Promise((ok) => { const q = cfg.d.quieto; if (!q.cheia && !q.dnd) return ok(''); execFile(EXE, ['quieto'], { timeout: 2500, windowsHide: true }, (_e, t = '') => ok(q.dnd && /dnd [12]\b/.test(t) ? 'dnd' : q.cheia && /cheia 1/.test(t) ? 'cheia' : '')); });
async function alerta(camera, a, semPip) {
  const aberto = pips.get(camera); if (a.continua && aberto && aberto.alerta) return abrePip(camera, a); // já está na tela: só renova
  const q = await quieto(); if (q === 'dnd') return avisoWindows({ ...a, camera, som: false }); if (q === 'cheia') return a.continua ? null : avisoPequeno(camera, a);
  return semPip ? avisoWindows({ ...a, camera }) : abrePip(camera, a);
}
let faixa, naFaixa;
async function avisoPequeno(camera, a) {
  const c = fr.cameras.find((k) => k.id === camera); if (!c) return; naFaixa = { camera, a };
  const t = screen.getDisplayNearestPoint(screen.getCursorScreenPoint()).bounds, l = 330, w = faixa && !faixa.isDestroyed() ? faixa : (faixa = simples({ width: l, height: 62, resizable: false, focusable: false, fullscreenable: false }, 'aviso.html'));
  await w.pronta; if (w.isDestroyed()) return; w.setBounds({ x: t.x + t.width - l - 16, y: t.y + 16, width: l, height: 62 });
  w.webContents.send('novidade', { tipo: 'aviso', nome: a.titulo || `${nomeObjeto(a.objeto)} · ${c.nome}`, objeto: a.objeto || '', inicio: a.inicio }); w.showInactive(); clearTimeout(w.some); w.some = setTimeout(() => { if (!w.isDestroyed()) w.hide(); }, 6000);
}
function avisoWindows(a) { if (a.continua) return; const c = fr.cameras.find((k) => k.id === a.camera); if (!Notification.isSupported()) return; const n = new Notification({ title: a.titulo || `${nomeObjeto(a.objeto)} · ${c ? c.nome : a.camera}`, body: 'Clique para ver a câmera', icon: UI('icone.png'), silent: !a.som }); n.on('click', () => abreJanela(a.camera)); n.show(); }
function avisoSimples(title, body, tela, silent = true) { if (!Notification.isSupported()) return; const n = new Notification({ title, body, icon: UI('icone.png'), silent }); n.on('click', () => abreJanela('', null, tela && { tela })); n.show(); }
const vigia = new Vigia((a, b) => { if (cfg.d.avisaQueda) avisoSimples(a, b, 'servicos'); });
const olhaServicos = () => { const c = cfg.d; vigia.olha([(c.ha || ha.via === 'caixinha') && ['Casa', ha.estado === 'conectado'], c.frigate && ['Frigate', fr.estado === 'conectado'], c.caixinha && !c.semCaixinha && ['Caixinha', cx.estado === 'conectada']].filter(Boolean)); };
const doPip = (e) => [...pips.values()].find((p) => p.w.webContents === e.sender);
const trata = (c, f) => ipcMain.handle(c, (e, ...a) => { if (!e.senderFrame || !e.senderFrame.url.startsWith('file:')) throw new Error('origem recusada'); return f(e, ...a); });
trata('estado', () => estado());
async function mudou(x) {
  const novo = {}; for (const k of ['regras', 'pip', 'quieto', 'atraso', 'bandeja', 'camera', 'haRegras', 'fixados', 'deck', 'flut', 'kronos', 'inicio', 'inicioCasa', 'flutInicio', 'cxBlocos', 'controle', 'tema', 'nomes', 'ocultos', 'links', 'avisaQueda', 'ext']) if (k in x) novo[k] = x[k];
  if ('iniciar' in x && app.isPackaged) app.setLoginItemSettings({ openAtLogin: !!x.iniciar, args: ['--bandeja'] });
  if ('frigate' in x) { try { novo.frigate = limpaEndereco(x.frigate); } catch { throw new Error('Endereço inválido'); } }
  if ('semCaixinha' in x) { novo.semCaixinha = !!x.semCaixinha; if (novo.semCaixinha) { cx.desliga(); if (telaCx && !telaCx.isDestroyed()) telaCx.close(); } }
  if ('frigate' in novo && novo.frigate !== cfg.d.frigate) novo.daCaixinha = { ...cfg.d.daCaixinha, frigate: 'nao' };
  if (Array.isArray(novo.links)) novo.links = arrumaLinks(novo.links);
  cfg.muda(novo); links.para(); if (novo.links) links.acerta();
  if (novo.pip) { if ('largura' in novo.pip) tamanhoPips(); if ('tela' in novo.pip || 'x' in novo.pip) levaPips(); if ('segundos' in novo.pip) for (const p of pips.values()) if (p.alerta) { conta(p); mandaPip(p); } }
  if ('semCaixinha' in x) { ligaCaixinha(); ligaHA(); }
  if ('tema' in novo || 'semCaixinha' in x) temaMudou();
  if ('nomes' in novo || 'ocultos' in novo) { ha.regras = cfg.d.nomes; manda({ tipo: 'casa', tudo: true }); }
  if ('haRegras' in novo) regrasCasa.limpa();
  if ('controle' in novo) ajustaCtl();
  if ('frigate' in novo) { for (const p of pips.values()) p.w.close(); await fr.liga(novo.frigate); }
  avisa(); return estado();
}
trata('config', (_e, x) => mudou(x));
trata('eventos', (_e, f) => {
  const o = typeof f === 'string' ? { camera: f } : f || {}, p = new URLSearchParams({ include_thumbnails: '0', limit: String(Math.min(1000, Math.max(1, Number(o.limite) || 12))) });
  if (o.camera) p.set('cameras', o.camera); if (o.objetos && o.objetos.length) p.set('labels', o.objetos.join()); if (o.de) p.set('after', String(Number(o.de))); if (o.ate) p.set('before', String(Number(o.ate)));
  return fr.pede('/api/events?' + p);
});
const daqui = (camera) => { if (!fr.cameras.some((c) => c.id === camera)) throw new Error('Câmera não encontrada'); return encodeURIComponent(camera); };
trata('gravacoes', async (_e, camera, de, ate) => (await fr.pede(`/api/${daqui(camera)}/recordings?after=${Number(de)}&before=${Number(ate)}`)).map((x) => [x.start_time, x.end_time]).sort((a, b) => a[0] - b[0]));
trata('horasGravadas', (_e, camera) => fr.pede(`/api/${daqui(camera)}/recordings/summary?timezone=${encodeURIComponent(Intl.DateTimeFormat().resolvedOptions().timeZone)}`));
// guarda um trecho da gravação do Frigate em Vídeos\Caixinha
const carimbo = (camera, s) => { const d = new Date(s * 1000), n = (x) => String(x).padStart(2, '0'); return `${String(camera).replace(/[^\w-]/g, '')} ${d.getFullYear()}-${n(d.getMonth() + 1)}-${n(d.getDate())} ${n(d.getHours())}h${n(d.getMinutes())}m${n(d.getSeconds())}`; };
trata('exporta', async (_e, camera, de, ate) => {
  const c = daqui(camera); de = Math.floor(Number(de)); ate = Math.ceil(Number(ate)); if (!(ate > de)) throw new Error('O fim precisa vir depois do começo'); if (ate - de > 3600) throw new Error('Escolha até 1 hora por vez');
  const r = await fetch(`${fr.base}/api/${c}/start/${de}/end/${ate}/clip.mp4`, { signal: AbortSignal.timeout(300000) }); if (!r.ok || !/video/.test(r.headers.get('content-type') || '')) throw new Error('Não há gravação nesse horário');
  const pasta = path.join(app.getPath('videos'), 'Caixinha'), nome = `${carimbo(camera, de)} (${ate - de} s).mp4`, arq = path.join(pasta, nome); fs.mkdirSync(pasta, { recursive: true });
  try { await require('node:stream/promises').pipeline(require('node:stream').Readable.fromWeb(r.body), fs.createWriteStream(arq + '.parte')); if (fs.statSync(arq + '.parte').size < 1000) throw new Error('Não há gravação nesse horário'); fs.renameSync(arq + '.parte', arq); } catch (e) { fs.rmSync(arq + '.parte', { force: true }); throw e; }
  return `Vídeos\\Caixinha\\${nome}`;
});
trata('fotoGravada', async (_e, camera, s) => {
  const r = await fetch(`${fr.base}/api/${daqui(camera)}/recordings/${Number(s)}/snapshot.jpg`, { signal: AbortSignal.timeout(15000) }); if (!r.ok) throw new Error('Não há imagem nesse horário');
  const pasta = path.join(app.getPath('pictures'), 'Caixinha'), nome = carimbo(camera, s) + '.jpg'; fs.mkdirSync(pasta, { recursive: true }); fs.writeFileSync(path.join(pasta, nome), Buffer.from(await r.arrayBuffer())); return `Imagens\\Caixinha\\${nome}`;
});
trata('abrePasta', async (_e, qual) => { const p = path.join(app.getPath(qual === 'fotos' ? 'pictures' : 'videos'), 'Caixinha'); fs.mkdirSync(p, { recursive: true }); const m = await shell.openPath(p); if (m) throw new Error(m); });
trata('copia', (_e, t) => clipboard.writeText(String(t).slice(0, 5000)));
trata('tema', () => tema.atual());
trata('temaFoto', (_e, url, matiz) => { cfg.muda({ tema: tema.guardaFoto(url, matiz) }); temaMudou(); avisa(); return estado(); });
trata('ptz', (_e, camera, acao) => ['MOVE_UP', 'MOVE_DOWN', 'MOVE_LEFT', 'MOVE_RIGHT', 'STOP', 'ZOOM_IN', 'ZOOM_OUT'].includes(acao) && fr.cameras.some((c) => c.id === camera && c.ptz) && fr.envia(`${camera}/ptz`, acao));
trata('foto', (_e, camera, dados) => {
  const pasta = path.join(app.getPath('pictures'), 'Caixinha'); fs.mkdirSync(pasta, { recursive: true });
  const d = new Date(), n = (x) => String(x).padStart(2, '0'), nome = `${String(camera).replace(/[^\w-]/g, '')} ${d.getFullYear()}-${n(d.getMonth() + 1)}-${n(d.getDate())} ${n(d.getHours())}h${n(d.getMinutes())}m${n(d.getSeconds())}.jpg`;
  fs.writeFileSync(path.join(pasta, nome), Buffer.from(dados)); return `Imagens\\Caixinha\\${nome}`;
});
trata('pip', async (_e, camera, cheia) => { const ok = await abrePip(camera, null, cheia && !pips.has(camera)), p = pips.get(camera); if (ok && cheia && p) p.w.pronto.then(() => { if (!p.w.isDestroyed()) { encheTela(p); } }); return ok; });
trata('abreEvento', (_e, ev) => { if (ev && fr.cameras.some((c) => c.id === ev.camera) && Number(ev.start_time)) abreJanela(ev.camera, ev); });
trata('avisoVer', () => { if (faixa && !faixa.isDestroyed()) faixa.hide(); if (naFaixa) abrePip(naFaixa.camera, { ...naFaixa.a, som: false }); });
trata('pipLugar', (_e, volta) => { const { x, y, antes } = cfg.d.pip; cfg.muda({ pip: volta && antes ? { ...antes, antes: null } : { x: null, y: null, antes: x === null ? antes : { x, y } } }); levaPips(); avisa(); return estado(); });
trata('abrir', (e) => { const p = doPip(e); abreJanela(p && p.camera); if (p) p.w.close(); });
trata('fecharPip', (e) => { const p = doPip(e); if (!p) return; if (p.alerta) for (const c of [p.camera, p.outra]) if (c) dispensou.add(c); p.w.close(); });
trata('pipTroca', (e) => { const p = doPip(e); if (!p || !p.outra || pips.has(p.outra)) return; trocaPip(p, p.outra); const c = fr.cameras.find((k) => k.id === p.camera); if (p.alerta) p.alerta = { ...p.alerta, camera: p.camera, nome: c ? c.nome : p.camera }; if (p.alerta) conta(p); mandaPip(p); });
trata('pipReplay', (e, s) => { const p = doPip(e); if (p && p.alerta) { conta(p, Math.min(90, Math.max(cfg.d.pip.segundos, Number(s) || 0))); mandaPip(p); } }); // o replay toca inteiro antes de fechar
trata('monitores', (e) => { const w = BrowserWindow.fromWebContents(e.sender), aqui = screen.getDisplayMatching(w.getBounds()).id, um = screen.getPrimaryDisplay().id; return screen.getAllDisplays().sort((a, b) => (b.id === um) - (a.id === um) || a.bounds.x - b.bounds.x).map((d, i) => ({ id: d.id, nome: 'Monitor ' + (i + 1), principal: d.id === um, aqui: d.id === aqui, largura: Math.round(d.bounds.width * d.scaleFactor), altura: Math.round(d.bounds.height * d.scaleFactor) })); });
// a câmera cobre o monitor escolhido inteiro, por cima da barra de tarefas; ao sair volta para o mesmo lugar
// o Windows põe a barra de tarefas de volta por cima sempre que muda a janela em uso
function porCima(p) { if (p.w.isDestroyed() || !p.w.isFullScreen()) return; p.w.setAlwaysOnTop(false); p.w.setAlwaysOnTop(true, 'screen-saver'); p.w.moveTop(); }
function encheTela(p, id) {
  const w = p.w; if (w.isDestroyed()) return; if (w.isFullScreen()) return w.setFullScreen(false);
  p.antesCheia = w.getBounds(); const d = screen.getAllDisplays().find((x) => x.id === id) || screen.getDisplayMatching(p.antesCheia), b = p.antesCheia;
  p.mudando = true; if (screen.getDisplayMatching(b).id !== d.id) w.setBounds({ ...b, x: Math.round(d.bounds.x + (d.bounds.width - b.width) / 2), y: Math.round(d.bounds.y + (d.bounds.height - b.height) / 2) });
  w.setFullScreen(true); w.focus(); for (const t of [0, 150, 500, 1200]) setTimeout(() => porCima(p), t);
}
trata('telaCheia', (e, id) => { const p = doPip(e); if (p) return encheTela(p, id); const w = BrowserWindow.fromWebContents(e.sender); w.setFullScreen(!w.isFullScreen()); });
trata('segurar', (e, sim) => { const p = doPip(e); if (p && p.segura !== !!sim) { p.segura = !!sim; conta(p); mandaPip(p); } });
trata('pausar', (e, min) => { pausadoAte = min ? Date.now() + min * 60000 : 0; const p = doPip(e); if (p && min) p.w.close(); menu(); avisa(); return pausadoAte; });
trata('testarAlerta', () => { const r = cfg.d.regras.find((x) => x.ligada) || { camera: fr.cameras[0]?.id, objeto: 'person' }; return abrePip(r.camera, { id: 'teste', objeto: r.objeto, som: r.som, inicio: Date.now() / 1000, teste: true }); });

// ---- cofre: chaves cifradas pelo Windows para este usuário (DPAPI)
const guarda = (k, v) => { const s = { ...cfg.d.segredos }; if (v) s[k] = safeStorage.encryptString(JSON.stringify(v)).toString('base64'); else delete s[k]; cfg.muda({ segredos: s }); };
const pega = (k) => { try { return JSON.parse(safeStorage.decryptString(Buffer.from(cfg.d.segredos[k], 'base64'))); } catch { return null; } };
function ligaCaixinha() { const p = !cfg.d.semCaixinha && cfg.d.caixinha && pega('caixinha'); cx.liga(p ? { ...p, host: cfg.d.caixinha.host } : null); marca = ''; const c = cfg.d.semCaixinha && cfg.d.casaLink && pega('casa'); casaP.liga(c ? { ...c, host: cfg.d.casaLink.host } : null); olhar(); }
// com caixinha, a casa vem dela. Sem, vem pelo link da Casa; quem já usava o Home Assistant continua até colar o link
function ligaHA() { if (cfg.d.caixinha && !cfg.d.semCaixinha) return ha.liga({ cx }); if (cfg.d.semCaixinha && cfg.d.casaLink) return ha.liga(casaP.par ? { cx: casaP, so: true } : null); const p = cfg.d.ha && pega('ha'); ha.liga(p ? { url: cfg.d.ha, ...(typeof p === 'string' ? { refresh: p } : { token: p.token }) } : null); }
// Conexões que a caixinha já tem. daCaixinha.frigate: true = veio dela e acompanha; 'nao' = a pessoa escolheu a própria aqui
let marca = '';
async function puxaConexoes(q = cx) {
  const vale = () => q.estado === 'conectada' && !!cfg.d.semCaixinha === (q === casaP), m = q.dados && q.dados.conexoes; if (!m || m === marca || !vale()) return; marca = m;
  let c; try { c = await q.conexoes(); } catch { marca = ''; return; }
  if (!vale()) { marca = ''; return; }
  const de = { ...cfg.d.daCaixinha }, local = (u) => /^https?:\/\/(localhost|127\.|\[::1\])/i.test(u);
  if (q === cx && (de.ha === true || de.casa)) { if (de.ha === true) { guarda('ha', null); cfg.muda({ ha: '' }); } de.ha = de.casa = undefined; } // acesso ao Home Assistant que versões antigas da caixinha emprestavam: sai deste PC
  if (c.frigate && !local(c.frigate) && (de.frigate === true || (!cfg.d.frigate && de.frigate !== 'nao'))) {
    de.frigate = true; const url = limpaEndereco(c.frigate); if (url !== cfg.d.frigate) { cfg.muda({ frigate: url, daCaixinha: de }); fr.liga(url); }
  }
  cfg.muda({ daCaixinha: de }); avisa();
}
// a caixinha não reconhece mais este PC: as luzes dela saem daqui
function devolveHA() { marca = ''; if (ha.via === 'caixinha') ha.liga(null); }
cx.on('mudou', () => { ajustaCtl(); if (cx.estado === 'conectada') { if (ha.via !== 'caixinha') ligaHA(); puxaConexoes(); } else if (cx.estado === 'recusada') devolveHA(); avisa(); }); ha.on('situacao', avisa);
casaP.on('mudou', () => { if (casaP.estado === 'conectada') { if (cfg.d.semCaixinha && !ha.so) ligaHA(); puxaConexoes(casaP); } else if (casaP.estado === 'recusada' && ha.so) ha.liga(null); avisa(); });
// os links são os da caixinha: o que muda lá aparece aqui, e o que muda aqui vai para lá (sem conexão, quando ela voltar)
const links = new Links(cx, () => cfg, avisa); cx.on('mudou', () => { if (cx.estado !== 'conectada') links.em = 0; else links.olha(); }); setInterval(() => links.olha(), 2000); // com a opção da caixinha desligada, nada passa
// o menu Sistema fica lembrado: a caixinha fora do ar por um momento não tira ele do lugar
cx.on('tem', async () => {
  acertaNomes(); cfg.muda({ temSistema: !!cx.tem.proxmox }); avisa(); const p = cx.tem.papel; if (!p || JSON.stringify(p) === JSON.stringify(cfg.d.papelCx)) return;
  if (!PAPEIS.includes(p.id) && (!cfg.d.papelCx || cfg.d.papelCx.id !== p.id || !fs.existsSync(tema.arqCx))) { try { fs.writeFileSync(tema.arqCx, await cx.papelImagem(p.id)); } catch { return; } }
  cfg.muda({ papelCx: p }); temaMudou();
});
// alguém olhando? só então pergunta à caixinha a toda hora
const olhar = () => cx.olha([janela, flut, solto].some((w) => w && !w.isDestroyed() && w.isVisible() && !w.isMinimized()));

// ---- Casa
const item = (id) => { const v = ha.st.get(id); return v && { id, nome: ha.nome(id), longo: ha.longo(id), desde: v.lc || 0, texto: casa.texto(id, v, ha.nome(id)), on: casa.ligado(v), classe: v.a.device_class || '', area: ha.area.get(id) || '', fora: v.s === 'unavailable', toca: !!casa.toque(id, v), sensivel: casa.sensivel(id, v), ...casa.luz(id, v), doHa: ha.nomeHa(id), cam: v.a.cam, outro: v.a.outro, oculto: id in cfg.d.ocultos, consumo: v.a.consumo || '', alt: id.startsWith('light.') && v.s === 'on' ? Math.round((v.a.brightness || 0) / 2.55) : null }; };
const usavel = (id) => !casa.FORA.has(casa.dom(id)) && (!ha.escondidos.has(id) || cfg.d.fixados.includes(id) || (!cfg.d.nomes.repetido && ha.repetidos.has(id)));
let fila = null; // junta as mudanças: sensores falam dezenas de vezes por segundo
ha.on('entidades', (ids) => {
  if (!ids) { clearTimeout(fila && fila.t); fila = null; manda({ tipo: 'casa', tudo: true }); return; }
  if (!fila) fila = { ids: new Set(), t: setTimeout(() => { const l = [...fila.ids]; fila = null; manda({ tipo: 'casa', itens: l.filter(usavel).map((id) => item(id) || { id, saiu: true }) }); }, 60) };
  ids.forEach((i) => fila.ids.add(i));
});
const manda = (x) => { for (const w of [janela, flut, solto]) if (w && !w.isDestroyed() && w.isVisible()) w.webContents.send('novidade', x); };
const haAvisou = new Map();
const regrasCasa = new RegrasCasa((s) => casa.ligado({ s }), (r, { tempo, sumiu }) => {
  const id = r.id, ja = haAvisou.get(id) || 0, v = ha.st.get(id); haAvisou.set(id, Date.now()); if (Date.now() < pausadoAte || !v || (sumiu ? v.s !== 'unavailable' : !casa.ligado(v))) return; // sensor que fica ligando e desligando avisa uma vez
  const t = sumiu ? `parou de responder há ${r.min || 5} min` : casa.texto(id, v, ha.nome(id)) + (tempo ? ` há ${r.min} min` : ''), a = { id: 'ha:' + id + Date.now(), titulo: `${ha.nome(id)} · ${t}`, som: r.som && Date.now() - ja > 60000, continua: Date.now() - ja < 60000, inicio: Date.now() / 1000 };
  const cam = fr.cameras.find((c) => c.id === r.camera) || fr.cameras[0]; if (cam && r.pip !== false) alerta(cam.id, a); else if (!a.continua) avisoSimples(ha.nome(id), t[0].toUpperCase() + t.slice(1), 'casa', !a.som);
});
ha.on('trocou', (id, antes, agora) => {
  regrasCasa.trocou(cfg.d.haRegras, id, antes, agora);
});
trata('casa', () => [...ha.st.keys()].filter(usavel).map(item));
trata('casaBusca', (_e, q = '') => [...ha.st.keys()].filter((id) => usavel(id) && !(id in cfg.d.ocultos)).map((id) => ({ i: item(id), p: casa.pontua(q, ha.nome(id), id) + (casa.pontua(q, ha.area.get(id) || '-', '') >= 80 ? 40 : 0) + (casa.LIGAVEIS.has(casa.dom(id)) ? 5 : 0) })).filter((x) => !q.trim() || x.p > 5).sort((a, b) => b.p - a.p || a.i.nome.localeCompare(b.i.nome)).slice(0, q.trim() ? 40 : 200).map((x) => x.i));
trata('casaToca', async (_e, id) => { const t = casa.toque(id, ha.st.get(id)); if (!t) return false; await ha.servico(t[0], t[1], id); return true; });
trata('casaLuz', (_e, id, x) => { const v = ha.st.get(id); return /^light\./.test(id) && v && ha.servico('light', 'turn_on', id, casa.mudaLuz(v, x)); });
trata('casaCamera', async (_e, id, x) => { await ha.camera(id, x); return true; });
trata('casaCortina', async (_e, id, x, certeza) => { try { await ha.cortina(id, x, certeza); return {}; } catch (e) { if (e.dados && e.dados.confirma) return { confirma: true }; throw e; } }); // portão: a caixinha só aceita com o sim da pessoa
const apar = new Aparelhos(cx); apar.on('mudou', (d) => manda({ tipo: 'aparelhos', d })); // cadastro e ajustes dos aparelhos, só com a casa vindo da caixinha
trata('aparelhos', () => (ha.via === 'caixinha' && !ha.so ? apar.olha() : null)); trata('aparelhosFaz', (_e, d) => apar.faz(d));
trata('haNome', async (_e, id, nome) => { nome = curto(nome); if (!ha.st.has(id)) throw new Error('Aparelho não encontrado');
  if (ha.via === 'caixinha' && !ha.so) { if (!nome) throw new Error('Escreva um nome'); await ha.renomeia(id, nome); return estado(); } // muda lá, e de lá vai para todos
  const meus = { ...cfg.d.nomes.meus }; if (nome) meus[id] = nome; else delete meus[id]; cfg.muda({ nomes: { meus }, ...(cfg.d.semCaixinha ? {} : { nomesFalta: { ...(cfg.d.nomesFalta || {}), [id]: meus[id] || '' } }) }); ha.regras = cfg.d.nomes; manda({ tipo: 'casa', tudo: true }); mandaNomes(); avisa(); return estado(); });
// com a casa no Home Assistant, os nomes daqui são os mesmos na caixinha (nomes.js)
let mandando = false;
async function mandaNomes() {
  if (mandando || ha.via === 'caixinha' || cx.estado !== 'conectada' || !cx.tem.nomes) return; mandando = true;
  try { for (const [id, nome] of Object.entries(cfg.d.nomesFalta || {})) { await cx.nome(id, nome); if ((cfg.d.nomesFalta || {})[id] === nome) { const f = { ...cfg.d.nomesFalta }; delete f[id]; cfg.muda({ nomesFalta: f }); cx.anotaNome(id, nome); } } } catch { /* vai na próxima */ } mandando = false;
}
function acertaNomes() {
  if (ha.via === 'caixinha' || !cx.tem.nomes) return; const { meus, manda: falta } = junta(cfg.d, cx.tem.nomes), mudou1 = !iguais(meus, cfg.d.nomes.meus);
  if (mudou1 || !cfg.d.nomesCx || falta.length) cfg.muda({ nomes: { meus }, nomesCx: true, nomesFalta: Object.fromEntries(falta) });
  if (mudou1) { ha.regras = cfg.d.nomes; manda({ tipo: 'casa', tudo: true }); } mandaNomes();
}
// link da Casa: quem não controla uma caixinha usa só as luzes e as câmeras dela
async function entraCasa(p) {
  guarda('casa', { cert: p.cert, chave: p.chave }); const de = cfg.d.daCaixinha; cx.desliga(); if (telaCx && !telaCx.isDestroyed()) telaCx.close();
  cfg.muda({ semCaixinha: true, casaLink: { host: p.host, id: p.id, nome: p.nome }, daCaixinha: { ...de, frigate: de.frigate === true ? true : cfg.d.frigate ? 'nao' : undefined } }); links.para(); ligaCaixinha(); ligaHA(); temaMudou(); avisa(); return {};
}
trata('casaEntra', async (_e, texto) => { const r = await casaP.entraCasa(texto); return r.falta ? r : entraCasa(r); });
trata('casaCodigo', async (_e, codigo) => entraCasa(await casaP.pareiaCasa(codigo)));
trata('casaSai', async () => { await casaP.pede('POST', '/pc/sair', { dados: {}, ms: 3000 }).catch(() => {}); guarda('casa', null); cfg.muda({ casaLink: null }); ligaCaixinha(); ligaHA(); avisa(); });
trata('haSair', async () => { const p = pega('ha'), url = cfg.d.ha; ha.liga(null); guarda('ha', null); cfg.muda({ ha: '', daCaixinha: { ...cfg.d.daCaixinha, ha: 'nao' } }); avisa(); if (typeof p === 'string') await sair(url, p).catch(() => {}); });


// ---- Caixinha
trata('cxProcura', () => cx.procura());
trata('cxCodigo', (_e, host) => cx.pedeCodigo(host));
trata('cxPareia', async (_e, codigo) => { const p = await cx.pareia(codigo); guarda('caixinha', { cert: p.cert, chave: p.chave }); const de = cfg.d.daCaixinha; marca = ''; cfg.muda({ caixinha: { host: p.host, id: p.id, nome: p.nome }, daCaixinha: { ha: cfg.d.ha && de.ha !== true ? 'nao' : undefined, frigate: de.frigate === true ? true : cfg.d.frigate ? 'nao' : undefined } }); ligaCaixinha(); temaMudou(); avisa(); return true; });
trata('cxSair', async () => { await cx.pede('POST', '/pc/sair', { dados: {}, ms: 3000 }).catch(() => {}); cx.liga(null); guarda('caixinha', null); marca = ''; cfg.muda({ caixinha: null, temSistema: false, papelCx: null, nomesCx: false, nomesFalta: {} }); ligaHA(); temaMudou(); avisa(); });
trata('cxComando', (_e, c, v) => cx.comando(c, v));
trata('cxApps', () => cx.apps());
trata('cxSistema', (_e, d) => cx.sistema(d));
trata('cxWifi', (_e, d) => cx.wifi(d));
trata('cxPapel', (_e, d) => cx.papel(d));
trata('cxPapelMini', async (_e, id) => { const i = nativeImage.createFromBuffer(await cx.papelImagem(String(id))); return i.isEmpty() ? '' : i.resize({ width: 320 }).toDataURL(); });
trata('cxPapelFoto', (_e, url) => { const m = /^data:image\/jpeg;base64,([\w+/=]+)$/.exec(url); if (!m || m[1].length > 11e6) throw new Error('Essa imagem não serve'); return cx.papelFoto(Buffer.from(m[1], 'base64')); });
trata('cxFtp', (_e, d) => cx.ftp(d));
trata('cxServicos', (_e, d) => cx.servicos(d));
trata('cxAjustes', (_e, d) => cx.ajustes(d));
trata('cxPrefs', (_e, d) => cx.prefs(d));
trata('cxTexto', (_e, t) => cx.texto(t));
trata('areaTexto', textoCopiado);
trata('link', async (_e, url, onde) => { if (!/^https?:\/\//i.test(url)) throw new Error('Link inválido'); if (onde === 'caixinha' && !cfg.d.semCaixinha) await cx.comando('link', url); else await shell.openExternal(url); });

// ---- Segunda tela: teclado e mouse deste PC na caixinha, e a tela dela ao vivo
function ajustaCtl() { ctl.ajusta(cfg.d.controle, !cfg.d.semCaixinha && !!cfg.d.caixinha && !['sem-par', 'recusada'].includes(cx.estado)); }
let barra, telaCx; const vendo = new Map(); // quem está vendo a tela: webContents -> como parar
const simples = (opcoes, arquivo) => { const w = new BrowserWindow({ show: false, frame: false, skipTaskbar: true, alwaysOnTop: true, maximizable: false, backgroundColor: tema.cores().fundo, title: 'Caixinha', roundedCorners: true, ...opcoes, webPreferences: web }); w.vidro = !!opcoes.transparent; tranca(w); w.setAlwaysOnTop(true, 'screen-saver'); w.pronta = w.loadFile(UI(arquivo)); return w; };
async function mostraBarra(som, nota) {
  const a = screen.getDisplayNearestPoint(screen.getCursorScreenPoint()).workArea, l = 560, w = barra && !barra.isDestroyed() ? barra : (barra = simples({ width: l, height: 64, resizable: false, focusable: false, fullscreenable: false }, 'barra.html'));
  await w.pronta; if (w.isDestroyed()) return; w.setBounds({ x: Math.round(a.x + (a.width - l) / 2), y: a.y + 10, width: l, height: 64 });
  w.webContents.send('novidade', { tipo: 'barra', modo: ctl.modo, erro: ctl.erro, som: som && cfg.d.controle.som, controle: cfg.d.controle, nota });
  clearTimeout(w.some); if (nota) { w.showInactive(); w.some = setTimeout(() => { if (!w.isDestroyed()) ctl.modo === 'pc' ? w.hide() : mostraBarra(); }, 2200); return; }
  if (ctl.modo !== 'pc' || ctl.erro) w.showInactive(); else w.hide();
  if (ctl.modo === 'pc' && ctl.erro) w.some = setTimeout(() => { ctl.erro = ''; if (!w.isDestroyed()) w.hide(); avisa(); }, 5000);
}
// atalho da borda: liga e desliga a passagem sem abrir o app
ctl.on('borda', () => { const ligada = !cfg.d.controle.ligada; cfg.muda({ controle: { ligada } }); ajustaCtl(); avisa(); mostraBarra('', ligada ? 'sim' : 'nao'); });
ctl.on('mudou', (que) => { if (que || ctl.erro) mostraBarra(que); avisa(); });
trata('ctlVai', (_e, modo) => { if (modo === 'pc') ctl.volta(); else ctl.vai(modo === 'tudo' ? 'tudo' : 'teclado'); });
trata('ctlToque', (_e, linhas) => ctl.toque([].concat(linhas).map(String)));
trata('ctlEscreve', (_e, t) => ctl.escreve(t));
trata('telaAbre', (e) => {
  const w = e.sender, fecha = () => { const f = vendo.get(w); vendo.delete(w); if (f) f(); }; fecha();
  const diz = (x) => { if (!w.isDestroyed()) w.send('tela', x); }, minha = cx.tela((t) => diz({ tela: t }), (b) => diz({ dado: b }), (m) => { if (vendo.get(w) === minha) vendo.delete(w); diz({ fim: m }); });
  vendo.set(w, minha); if (!w.vigiado) { w.vigiado = true; w.on('destroyed', () => { const f = vendo.get(w); vendo.delete(w); if (f) f(); }); }
});
trata('telaFecha', (e) => { const f = vendo.get(e.sender); vendo.delete(e.sender); if (f) f(); });
trata('telaJanela', async (_e, abre) => {
  if (!abre) return telaCx && !telaCx.isDestroyed() && telaCx.close();
  if (telaCx && !telaCx.isDestroyed()) return telaCx.show();
  const a = screen.getPrimaryDisplay().workArea, h = Math.min(720, a.height - 40), w = (telaCx = simples({ width: Math.round((h - 44) * 9 / 16), height: h, x: a.x + a.width - Math.round((h - 44) * 9 / 16) - 16, y: a.y + a.height - h - 16, minWidth: 220, minHeight: 260, title: 'Tela da caixinha' }, 'tela.html')); await w.pronta; w.show();
});
trata('telaTamanho', (e, prop) => { const w = BrowserWindow.fromWebContents(e.sender); if (w !== telaCx || !(prop > 0.2 && prop < 5)) return; const b = w.getBounds(), cab = 44, larg = Math.round((b.height - cab) * prop); w.setBounds({ ...b, x: b.x + b.width - larg, width: larg }); });
trata('lanMouse', () => lan.acha());
trata('lanMouseImporta', async () => { const l = await lan.acha(); if (!l) throw new Error('O Lan Mouse não está aberto'); await lan.fecha(); cfg.muda({ controle: { ligada: true, lado: l.lado || cfg.d.controle.lado } }); ajustaCtl(); avisa(); return l; });

// ---- Programas deste PC para o deck: só o que está no menu Iniciar
const MENUS = () => [path.join(process.env.ProgramData || 'C:\\ProgramData', 'Microsoft\\Windows\\Start Menu\\Programs'), path.join(app.getPath('appData'), 'Microsoft\\Windows\\Start Menu\\Programs')];
const doMenu = (p) => { p = path.resolve(String(p)); if (!/\.lnk$/i.test(p) || !MENUS().some((m) => p.toLowerCase().startsWith(m.toLowerCase() + '\\'))) throw new Error('Programa não encontrado'); return p; };
trata('programas', async () => { const v = new Map(); for (const m of MENUS()) for (const x of await fs.promises.readdir(m, { recursive: true }).catch(() => [])) { const n = path.basename(x).replace(/\.lnk$/i, ''); if (/\.lnk$/i.test(x) && !/uninstall|desinstal|readme|leia-me|\bhelp\b/i.test(n) && !v.has(n)) v.set(n, { nome: n, p: path.join(m, x) }); } return [...v.values()].sort((a, b) => a.nome.localeCompare(b.nome)); });
trata('progIcone', async (_e, p) => { p = doMenu(p); let alvo = p; try { const l = shell.readShortcutLink(p); alvo = l.target && fs.existsSync(l.target) ? l.target : p; } catch { /* atalho especial */ } const i = await app.getFileIcon(alvo, { size: 'large' }); return i.isEmpty() ? '' : i.toDataURL(); });
trata('progAbre', async (_e, p) => { const m = await shell.openPath(doMenu(p)); if (m) throw new Error('Esse programa não abriu'); });

// ---- Flutuante, pela bandeja. O deck fica na Casa, como na caixinha; soltar em janela própria é opcional
// encolhida, sobra só o cabeçalho, no mesmo lugar; o tamanho guardado continua o inteiro
function encolhe(j, sim) {
  if (!j || j.isDestroyed() || !!j.inteira === sim) return !!(j && !j.isDestroyed() && j.inteira); const b = j.getBounds();
  if (sim) { j.inteira = { b, min: j.getMinimumSize() }; j.setMinimumSize(380, 60); j.setBounds({ ...b, height: 74 }); j.setResizable(false); }
  else { const { b: a, min } = j.inteira; j.inteira = null; j.setResizable(true); j.setBounds({ ...b, height: a.height }); j.setMinimumSize(...min); j.webContents.send('novidade', { tipo: 'inteiro' }); }
  return sim;
}
let flut, solto, sumiu = 0, abrindoFlut = false, abrindoSolto = false;
function lugarFlut(w, h) {
  const f = cfg.d.flut, a = screen.getPrimaryDisplay().workArea;
  if (f.fixo && f.x !== null && screen.getAllDisplays().some(({ workArea: b }) => f.x >= b.x - 20 && f.y >= b.y - 20 && f.x + 80 < b.x + b.width && f.y + 80 < b.y + b.height)) return { x: f.x, y: f.y, width: w, height: h };
  h = Math.min(h, a.height - 24); w = Math.min(w, a.width - 24); return { x: a.x + a.width - w - 12, y: a.y + a.height - h - 12, width: w, height: h };
}
const tamFlut = () => [cfg.d.flut.larguraR, cfg.d.flut.alturaR]; // um tamanho só, em qualquer aba
// o deck fora do flutuante: fica por cima, no lugar e no tamanho em que foi deixado
async function soltaDeck() {
  if (abrindoSolto) return; if (solto && !solto.isDestroyed()) { solto.show(); return solto.focus(); }
  const f = cfg.d.flut, a = screen.getPrimaryDisplay().workArea, w = Math.min(f.largura, a.width - 24), h = Math.min(f.altura, a.height - 24), cabe = f.sx !== null && screen.getAllDisplays().some(({ workArea: b }) => f.sx >= b.x - 20 && f.sy >= b.y - 20 && f.sx + 80 < b.x + b.width && f.sy + 80 < b.y + b.height);
  abrindoSolto = true; let j; try { j = solto = await nova({ x: cabe ? f.sx : a.x + Math.round((a.width - w) / 2), y: cabe ? f.sy : a.y + Math.round((a.height - h) / 2), width: w, height: h, minWidth: 380, minHeight: 320, frame: false, show: false, skipTaskbar: true, alwaysOnTop: true, maximizable: false, fullscreenable: false, backgroundColor: tema.cores().fundo, title: 'Deck', roundedCorners: true, webPreferences: web }, 'flut.html#solto'); } finally { abrindoSolto = false; }
  tranca(j); j.pronto.then(() => { if (j.isDestroyed()) return; j.show(); j.focus(); }); const g = () => { const b = j.getBounds(); cfg.muda({ flut: { sx: b.x, sy: b.y, largura: b.width, altura: j.inteira ? j.inteira.b.height : b.height } }); };
  j.on('resized', g); j.on('moved', g); j.on('show', olhar); j.on('closed', () => { if (solto === j) solto = null; olhar(); });
  if (flut && !cfg.d.flut.fixo) flut.hide();
}
async function abreFlut(modo) { // 'deck': já na Casa, em Meu deck; sem nada: na última aba
  if (abrindoFlut) return; if (modo === 'alterna') { if (flut && flut.isVisible()) return flut.hide(); modo = ''; } // atalho: abre e fecha
  if (!flut) {
    abrindoFlut = true; try { flut = await nova({ ...lugarFlut(...tamFlut()), minWidth: 380, minHeight: 420, frame: false, show: false, skipTaskbar: true, alwaysOnTop: true, maximizable: false, fullscreenable: false, backgroundColor: tema.cores().fundo, title: 'Caixinha', roundedCorners: true, webPreferences: web }, modo === 'deck' ? 'flut.html#deck' : 'flut.html'); } finally { abrindoFlut = false; }
    tranca(flut); flut.pronto.then(() => { flut.show(); flut.focus(); });
    flut.on('blur', () => { if (!cfg.d.flut.fixo && !flut.inteira && !flut.webContents.isDevToolsOpened()) { sumiu = Date.now(); flut.hide(); } });
    flut.on('close', (e) => { if (!saindo) { e.preventDefault(); flut.hide(); } });
    flut.on('resized', () => { if (flut.inteira) return; const b = flut.getBounds(); cfg.muda({ flut: { larguraR: b.width, alturaR: b.height } }); });
    flut.on('moved', () => { const b = flut.getBounds(); cfg.muda({ flut: { x: b.x, y: b.y } }); });
    flut.on('show', olhar); flut.on('hide', olhar);
  } else { encolhe(flut, false); flut.setBounds(lugarFlut(...tamFlut())); flut.show(); flut.focus(); if (modo === 'deck') flut.webContents.send('novidade', { tipo: 'deck' }); }
  avisa();
}
function clicouBandeja() {
  const q = cfg.d.flut.abre; if (q === 'janela') return abreJanela();
  if (flut && flut.isVisible()) return flut.hide();
  if (Date.now() - sumiu < 400) return; // o próprio clique na bandeja tirou o foco e já escondeu
  abreFlut(q);
}
trata('flut', (e, x, tela, parte) => { const s = solto && !solto.isDestroyed() && e.sender === solto.webContents; if (x === 'solta') return soltaDeck(); if (s && (x === 'fechar' || x === 'encaixa')) { solto.close(); return x === 'encaixa' ? abreFlut('deck') : undefined; } if (x === 'encolhe') { const j = s ? solto : flut; return encolhe(j, !(j && j.inteira)); } if (x === 'fechar') return flut && flut.hide(); if (x === 'janela') { if (!s && flut && !cfg.d.flut.fixo && !flut.inteira) flut.hide(); return abreJanela('', null, tela && { tela, parte }); } if (x === 'resumido' || x === 'deck') abreFlut(x); });

const extras = require('./extras')({ trata, cx, ha, cfg: () => cfg, conta: (x) => { if (janela && !janela.isDestroyed()) janela.webContents.send('novidade', x); }, guarda, ligaHA, avisa, estado, abreFlut, simples, screen, mudou });

function menu() {
  if (!bandeja) return;
  const parado = Date.now() < pausadoAte;
  bandeja.setContextMenu(Menu.buildFromTemplate([
    { label: 'Abrir', click: () => abreJanela() }, { label: 'Flutuante', click: () => abreFlut('resumido') }, { label: 'Flutuante na Casa', click: () => abreFlut('deck') }, { label: 'Soltar o deck', click: () => soltaDeck() }, { type: 'separator' },
    ...fr.cameras.map((c) => ({ label: 'Soltar ' + c.nome + ' em PIP', click: () => abrePip(c.id) })), { type: 'separator' },
    { label: parado ? 'Voltar com os alertas' : 'Pausar alertas por 1 h', click: () => { pausadoAte = parado ? 0 : Date.now() + 3600000; menu(); avisa(); } },
    { type: 'separator' }, { label: 'Sair', click: () => { saindo = true; app.quit(); } }]));
}
app.on('second-instance', () => abreJanela());
app.on('window-all-closed', () => {});
app.on('before-quit', () => { saindo = true; ctl.fecha(); });
app.whenReady().then(async () => {
  cfg = new Config(app.getPath('userData')); tema = new Tema(cfg, app.getPath('userData')); ha.regras = cfg.d.nomes; await tema.le().catch(() => {});
  const releTema = () => tema.le().catch(() => {}).then(temaMudou); nativeTheme.on('updated', releTema); systemPreferences.on('accent-color-changed', releTema);
  Menu.setApplicationMenu(null);
  bandeja = new Tray(nativeImage.createFromPath(UI('icone.png')).resize({ width: 16, height: 16 })); bandeja.setToolTip('Caixinha'); bandeja.on('click', () => clicouBandeja());
  require('./papeis').completa(temaMudou).catch(() => {}); abreFonte(); menu(); fr.on('cameras', menu); setInterval(() => { if (pausadoAte && Date.now() > pausadoAte) { pausadoAte = 0; menu(); avisa(); } }, 30000);
  if (!process.argv.includes('--bandeja')) abreJanela();
  fr.liga(cfg.d.frigate); ligaCaixinha(); ligaHA(); extras.liga(); extras.cuidaExt(); setInterval(olhaServicos, 30000);
});
