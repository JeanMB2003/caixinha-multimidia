// Funções das páginas Arquivos, IA local, Extensão e Ajustes. main.js liga cada uma no lugar.
const ext = require('./extensao');
const { app, dialog, shell, globalShortcut, BrowserWindow } = require('electron'), fs = require('node:fs'), path = require('node:path'), { execFile } = require('node:child_process');
const REPO = 'JeanMB2003/caixinha-multimidia', RAMOS = ['main', 'caixinha-2.0-beta'], CRU = (r) => `https://raw.githubusercontent.com/${REPO}/${r}/`; // vale a versão mais nova entre a estável e a beta
const VOZ = { volume: 'number.caixinha_voz_mic_volume', agc: 'number.caixinha_voz_mic_auto_gain', ruido: 'select.caixinha_voz_mic_noise_suppression', mudo: 'switch.caixinha_voz_mute', palavra: 'select.caixinha_voz_wake_word', sens: 'number.caixinha_voz_wake_word_1_sensitivity', fim: 'select.caixinha_voz_deteccao_de_fim_de_fala', pensa: 'switch.caixinha_voz_thinking_sound' };

module.exports = ({ trata, cx, ha, cfg, conta, guarda, ligaHA, avisa, estado, abreFlut, simples, screen, mudou }) => {
  // ---- ícones dos apps da caixinha (o caminho fica lá; aqui chega só a imagem)
  const icones = new Map();
  trata('cxIcone', async (_e, id) => {
    id = String(id); if (icones.has(id)) return icones.get(id);
    const b = await cx.pede('GET', '/pc/app-icone?p=' + encodeURIComponent(id), { bruto: true }), url = `data:image/${b[0] === 0x89 ? 'png' : 'svg+xml'};base64,` + b.toString('base64'); icones.set(id, url); return url;
  });
  trata('cxPessoas', (_e, d) => cx.pede(d ? 'POST' : 'GET', '/pc/pessoas', { dados: d, ms: 20000 }));
  trata('cxBaixa', (_e, m) => cx.pede(m ? 'POST' : 'GET', '/pc/modelo/baixar', { dados: m ? { modelo: m } : undefined }));

  // ---- voz da caixinha: as entidades dela no Home Assistant
  trata('voz', () => Object.fromEntries(Object.entries(VOZ).map(([k, id]) => { const v = ha.st.get(id); return [k, v && !['unavailable', 'unknown'].includes(v.s) ? { v: v.s, ops: v.a.options } : null]; })));
  trata('vozPoe', async (_e, k, v) => {
    const id = VOZ[k]; if (!id || !ha.st.has(id)) throw new Error('A voz da caixinha não está no Home Assistant'); const d = id.split('.')[0];
    if (d === 'number') await ha.servico('number', 'set_value', id, { value: Number(v) }); else if (d === 'select') await ha.servico('select', 'select_option', id, { option: String(v) }); else await ha.servico('switch', v ? 'turn_on' : 'turn_off', id);
  });
  let conv = null, convEm = 0;
  trata('conversa', async (_e, texto) => {
    texto = String(texto || '').trim().slice(0, 500); if (!texto) throw new Error('Escreva um pedido');
    const p = await ha.manda({ type: 'assist_pipeline/pipeline/list' }), a = p.pipelines.find((x) => x.id === p.preferred_pipeline) || p.pipelines[0]; if (!a) throw new Error('O Home Assistant não tem assistente de voz');
    if (Date.now() - convEm > 300000) conv = null;
    const r = await ha.manda({ type: 'conversation/process', text: texto, language: a.conversation_language || a.language, agent_id: a.conversation_engine, ...(conv ? { conversation_id: conv } : {}) }, 90000); conv = r.conversation_id; convEm = Date.now();
    return { texto: (((r.response || {}).speech || {}).plain || {}).speech || 'Feito', erro: (r.response || {}).response_type === 'error' };
  });

  // ---- assistente com o microfone deste PC. O áudio só sai daqui entre "chamar" e o fim da frase
  let vozW = null, sessao = null;
  const diz = (x) => { if (vozW && !vozW.isDestroyed()) vozW.webContents.send('novidade', { tipo: 'voz', ...x }); };
  const paraVoz = () => { const s = sessao; sessao = null; if (s) { s.fim(); ha.ouvintes.delete(s.id); } };
  async function chama(antes) { // antes: o que a pessoa já falou logo depois do nome
    if (sessao) { paraVoz(); if (vozW && !vozW.isDestroyed()) vozW.hide(); return false; }
    if (ha.estado !== 'conectado') throw new Error('Conecte o Home Assistant primeiro');
    const a = screen.getDisplayNearestPoint(screen.getCursorScreenPoint()).workArea, l = Math.min(760, a.width - 40);
    const w = vozW && !vozW.isDestroyed() ? vozW : (vozW = simples({ width: l, height: 236, resizable: false, focusable: true, fullscreenable: false, transparent: true, backgroundColor: '#00000000', roundedCorners: false }, 'voz.html'));
    await w.pronta; if (w.isDestroyed()) return false; w.setBounds({ x: Math.round(a.x + (a.width - l) / 2), y: a.y + a.height - 236 - 12, width: l, height: 236 });
    const s = (sessao = { id: 0, tubo: null, espera: antes ? [...antes] : [], doNome: !!antes, acabou: false, fim() { if (this.acabou) return; this.acabou = true; if (this.tubo !== null) ha.bytes(Buffer.from([this.tubo])); } }); w.showInactive();
    diz({ fase: 'ouvindo', mic: cfg().d.kronos.mic, saida: cfg().d.kronos.saida });
    const erro = (t) => { if (sessao !== s) return; diz({ fase: 'erro', texto: t }); paraVoz(); };
    try {
      if (Date.now() - convEm > 300000) conv = null;
      s.id = await ha.assina({ type: 'assist_pipeline/run', start_stage: 'stt', end_stage: 'tts', input: { sample_rate: 16000 }, timeout: 90, ...(conv ? { conversation_id: conv } : {}) }, (ev) => {
        if (sessao !== s) return; const d = ev.data || {};
        if (ev.type === 'run-start') { s.tubo = (d.runner_data || {}).stt_binary_handler_id ?? null; for (const b of s.espera) ha.bytes(Buffer.concat([Buffer.from([s.tubo]), b])); s.espera = []; }
        if (ev.type === 'stt-vad-end' || ev.type === 'stt-end') { s.fim(); diz({ fase: 'pensando', texto: ((d.stt_output || {}).text || '').trim() }); }
        if (ev.type === 'intent-end') { const o = d.intent_output || {}; conv = o.conversation_id || conv; convEm = Date.now(); s.resposta = (((o.response || {}).speech || {}).plain || {}).speech || 'Feito'; }
        if (ev.type === 'tts-end') { const u = (d.tts_output || {}).url || ''; diz({ fase: 'falando', texto: s.resposta || '', url: /^https?:/.test(u) ? u : cfg().d.ha + u }); }
        if (ev.type === 'error') erro({ 'stt-no-text-recognized': 'Chame de novo e fale mais perto.', 'stt-stream-failed': 'A voz não chegou ao assistente.' }[d.code] || d.message || 'O assistente não respondeu.');
        if (ev.type === 'run-end') { ha.ouvintes.delete(s.id); s.acabou = true; }
      });
    } catch (e) { erro(e.message); }
    return true;
  }
  trata('vozChama', () => chama());
  const audio = (x) => { const s = sessao; if (!s || s.acabou || x.length > 65536) return false; if (s.tubo === null) { if (s.espera.length < 200) s.espera.push(x); } else ha.bytes(Buffer.concat([Buffer.from([s.tubo]), x])); return true; };
  trata('vozAudio', (_e, b) => { if (sessao) sessao.doNome = false; return audio(Buffer.from(b)); });
  // ---- chamar pelo nome (nome.js). Só vale com a caixinha em uso: é dela que vem o endereço do servidor de IA
  let nomeW = null;
  const nome = new (require('./nome').Nome)({
    async onde() { if (cx.estado !== 'conectada') return ''; const c = ((await cx.servicos()).servicos || []).flatMap((x) => x.campos || []).find((x) => x.k === 'IA_LOCAL'); return c && c.valor ? c.valor.replace(/^\w+:\/\//, '').replace(/[:/].*$/, '') : ''; },
    abre() { nomeW = simples({ width: 200, height: 100, focusable: false }, 'nome.html'); nomeW.webContents.setBackgroundThrottling(false); }, fecha() { if (nomeW && !nomeW.isDestroyed()) nomeW.destroy(); nomeW = null; },
    acordou: (d) => chama(d).catch(() => {}), ocupado: () => !!sessao || !!(vozW && !vozW.isDestroyed() && vozW.isVisible()), mudou: () => conta({ tipo: 'nome', sit: nome.sit }), ...(process.env.CAIXINHA_IA_PORTA && !app.isPackaged ? { porta: Number(process.env.CAIXINHA_IA_PORTA) } : {}),
  });
  let nomeK = ''; const ajustaNome = () => { const c = cfg().d, quer = !!c.kronos.nome && !c.semCaixinha && !!c.caixinha && ha.estado === 'conectado' && cx.estado === 'conectada', k = JSON.stringify([quer, c.kronos.palavra, c.kronos.mic]); if (k === nomeK) return; const mic = nomeK && JSON.parse(nomeK)[2] !== c.kronos.mic; nomeK = k; if (mic) nome.ajusta(false); nome.ajusta(quer, c.kronos.palavra); };
  setInterval(ajustaNome, 2000); app.on('before-quit', () => nome.ajusta(false));
  trata('nomeAudio', (e, b) => { if (!nomeW || nomeW.isDestroyed() || e.sender !== nomeW.webContents) return; if (b === null) { nome.ajusta(false); nome.poe('sem microfone'); setTimeout(() => { if (nome.sit === 'sem microfone') nomeK = ''; }, 30000).unref(); return; } const x = Buffer.from(b); if (x.length > 65536) return; nome.audio(x); if (sessao && sessao.doNome) audio(x); });
  trata('nomeSit', () => nome.sit);
  trata('nomeNivel', () => ({ v: Math.min(1, Math.sqrt((nome.nivel || 0) / 6000)), mudo: (nome.topo || 0) < 25, ult: nome.ult || '' }));
  trata('vozFecha', () => { paraVoz(); if (vozW && !vozW.isDestroyed()) vozW.hide(); });

  require('./miniaturas')({ trata, cx }); require('./ssh')({ trata, cx });
  // ---- arquivos: este PC de um lado, as pastas compartilhadas da caixinha do outro
  const lugares = () => { const l = [['Downloads', 'downloads'], ['Documentos', 'documents'], ['Imagens', 'pictures'], ['Músicas', 'music'], ['Vídeos', 'videos'], ['Área de trabalho', 'desktop']].map(([nome, k]) => ({ nome, caminho: app.getPath(k), pasta: true })); for (const d of 'CDEFGHIJKLMNOPQRSTUVWXYZ') if (fs.existsSync(d + ':\\')) l.push({ nome: `Disco ${d}:`, caminho: d + ':\\', pasta: true, disco: true }); return l.filter((x) => fs.existsSync(x.caminho)); };
  trata('arqPC', async (_e, p) => {
    if (!p) return { p: '', pai: null, itens: lugares() };
    p = path.resolve(String(p)); let l; try { l = await fs.promises.readdir(p, { withFileTypes: true }); } catch (e) { throw new Error(e.code === 'EPERM' || e.code === 'EACCES' ? 'O Windows não deixou abrir essa pasta' : 'Essa pasta não existe mais'); }
    const itens = (await Promise.all(l.filter((x) => !/^[.$]|^desktop\.ini$|^Thumbs\.db$|\.parte$/i.test(x.name) && (x.isFile() || x.isDirectory())).slice(0, 3000).map(async (x) => { const c = path.join(p, x.name), s = await fs.promises.stat(c).catch(() => null); return s && { nome: x.name, caminho: c, pasta: x.isDirectory(), tam: x.isDirectory() ? 0 : s.size, quando: s.mtimeMs / 1000 }; }))).filter(Boolean);
    itens.sort((a, b) => b.pasta - a.pasta || a.nome.localeCompare(b.nome)); const pai = path.dirname(p); return { p, pai: pai === p || lugares().some((x) => x.caminho === p) ? '' : pai, itens };
  });
  const nomeBom = (n) => { n = String(n || '').trim(); if (!n || /[\\/:*?"<>|]|^\.|\.$/.test(n) || n.length > 120) throw new Error('Esse nome não serve'); return n; };
  trata('arqPasta', async (_e, p, nome) => { try { await fs.promises.mkdir(path.join(path.resolve(String(p)), nomeBom(nome))); } catch (e) { throw e.code === 'EEXIST' ? new Error('Já existe uma com esse nome') : e; } });
  trata('arqAbre', async (_e, p) => { p = p ? path.resolve(String(p)) : app.getPath('home'); if (!fs.statSync(p).isDirectory()) throw new Error('Isso não é uma pasta'); const m = await shell.openPath(p); if (m) throw new Error(m); });
  trata('arqCx', (_e, d) => (d && d.op ? cx.pede('POST', '/pc/arquivos', { dados: d }) : cx.pede('GET', '/pc/arquivos?p=' + encodeURIComponent((d && d.p) || ''))));
  let copia = null; const fila = []; let ultima = 0;
  const contaCopia = (forca) => { if (!forca && Date.now() - ultima < 200) return; ultima = Date.now(); conta({ tipo: 'copia', copia: copia && { nome: copia.nome, feito: copia.feito, total: copia.total, n: copia.n, de: copia.de, traz: copia.traz, fila: fila.length } }); };
  // junta tudo que está dentro das pastas antes de começar, para saber o tamanho
  async function listaPC(itens, para) { const r = []; for (const c of itens) { const s = await fs.promises.stat(c), n = path.basename(c); if (s.isDirectory()) { r.push({ pasta: true, para: para + '/' + n }); r.push(...await listaPC((await fs.promises.readdir(c)).filter((x) => !x.startsWith('.')).map((x) => path.join(c, x)), para + '/' + n)); } else if (s.isFile()) r.push({ de: c, para: para + '/' + n, tam: s.size }); } return r; }
  async function listaCx(itens, para) { const r = []; for (const x of itens) { const n = path.join(para, nomeBom(path.posix.basename(x.p))); if (x.pasta) { r.push({ pasta: true, para: n }); r.push(...await listaCx((await cx.pede('GET', '/pc/arquivos?p=' + encodeURIComponent(x.p))).itens.map((y) => ({ p: x.p + '/' + y.nome, pasta: y.pasta, tam: y.tam })), n)); } else r.push({ de: x.p, para: n, tam: x.tam }); } return r; }
  async function anda() {
    if (copia) return; const t = fila.shift(); if (!t) return contaCopia(true); copia = { nome: 'Preparando', feito: 0, total: 0, n: 0, de: 0, traz: t.traz, sinal: new AbortController() }; contaCopia(true); let erro = '';
    try {
      const l = t.traz ? await listaCx(t.itens, t.para) : await listaPC(t.itens, t.para); copia.total = l.reduce((a, x) => a + (x.tam || 0), 0); copia.de = l.filter((x) => !x.pasta).length;
      for (const x of l) {
        if (copia.sinal.signal.aborted) throw new Error('Cópia cancelada');
        if (x.pasta) { if (t.traz) fs.mkdirSync(x.para, { recursive: true }); else await cx.pede('POST', '/pc/arquivos', { dados: { op: 'pasta', p: x.para } }).catch((e) => { if (!/Já existe/.test(e.message)) throw e; }); continue; }
        copia.nome = path.basename(x.para); copia.n++; const antes = copia.feito, passo = (n) => { copia.feito = antes + n; contaCopia(); };
        await (t.traz ? cx.traz(x.de, x.para, passo, copia.sinal.signal) : cx.leva(x.de, x.para, passo, copia.sinal.signal)); copia.feito = antes + x.tam; contaCopia(true);
      }
    } catch (e) { erro = e.message; }
    const n = copia.n; copia = null; conta({ tipo: 'copiou', traz: t.traz, erro, n }); anda();
  }
  trata('arqCopia', (_e, t) => { if (!t || !Array.isArray(t.itens) || !t.itens.length) throw new Error('Escolha o que copiar'); if (cx.estado !== 'conectada') throw new Error('A caixinha não está conectada'); if (!t.para) throw new Error('Escolha a pasta de destino'); fila.push({ traz: !!t.traz, itens: t.itens, para: t.traz ? path.resolve(String(t.para)) : String(t.para) }); anda(); });
  trata('arqPara', () => { fila.length = 0; if (copia) copia.sinal.abort(); });

  // ---- extensão do navegador: pasta pronta, já com o endereço e a chave da caixinha
  const DE = [path.join(__dirname, '..', 'extensao'), path.join(__dirname, '..', '..', 'caixinha-multimidia', 'repo-sync', 'extensao-caixinha')].find((p) => fs.existsSync(p)), PARA = () => path.join(app.getPath('userData'), 'extensao');
  const versao = (p) => { try { return JSON.parse(fs.readFileSync(path.join(p, 'manifest.json'), 'utf8')).version; } catch { return ''; } }, maior = (a, b) => { const x = a.split('.').map(Number), y = b.split('.').map(Number); for (let i = 0; i < 4; i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) > (y[i] || 0); return false; };
  async function preparaExt() {
    const p = PARA(); fs.mkdirSync(p, { recursive: true });
    if (DE && (!versao(p) || maior(versao(DE), versao(p)) || (!ext.inteira(p) && !maior(versao(p), versao(DE))))) for (const f of ext.arquivos(ext.le(DE))) fs.copyFileSync(path.join(DE, f), path.join(p, f));
    const k = await cx.pede('GET', '/pc/ponte').catch(() => null); if (k && k.chave) fs.writeFileSync(path.join(p, 'config.json'), JSON.stringify({ ip: cfg().d.caixinha.host, chave: k.chave }));
    return { pasta: p, versao: versao(p), chave: !!(k && k.chave) || fs.existsSync(path.join(p, 'config.json')), vistos: (k && k.vistos) || [] };
  }
  trata('extensao', () => preparaExt());
  trata('extAbre', (_e, qual) => new Promise((ok, erro) => { const exe = { edge: 'msedge', chrome: 'chrome' }[qual]; if (!exe) return erro(new Error('?')); execFile('cmd.exe', ['/c', 'start', '', exe, qual === 'edge' ? 'edge://extensions' : 'chrome://extensions'], { windowsHide: true }, (e) => (e ? erro(new Error('Não encontrei esse navegador')) : ok())); }));
  async function procuraExt() {
    const l = (await Promise.all(RAMOS.map(async (r) => { try { const x = await fetch(CRU(r) + 'extensao-caixinha/manifest.json', { signal: AbortSignal.timeout(10000) }); return x.ok ? { r, v: (await x.json()).version } : null; } catch { return null; } }))).filter((x) => x && /^[\d.]+$/.test(x.v)).sort((a, b) => (maior(a.v, b.v) ? -1 : 1)); if (!l.length) throw new Error('O GitHub não respondeu'); const nova = l[0].v, p = PARA(), tem = versao(p) || '0';
    if (!/^[\d.]+$/.test(nova) || (!maior(nova, tem) && (ext.inteira(p) || maior(tem, nova)))) return { versao: tem, mudou: false };
    const pega = async (f) => { const x = await fetch(CRU(l[0].r) + 'extensao-caixinha/' + f, { signal: AbortSignal.timeout(20000) }); if (!x.ok) throw new Error('O GitHub não mandou a extensão inteira'); return Buffer.from(await x.arrayBuffer()); };
    const arqs = ext.arquivos(JSON.parse((await pega('manifest.json')).toString('utf8'))), b = await Promise.all(arqs.map(pega)); // só troca quando veio tudo
    fs.mkdirSync(p, { recursive: true }); arqs.forEach((f, i) => fs.writeFileSync(path.join(p, f), b[i])); return { versao: nova, mudou: true };
  }
  const marcaExt = async () => { const r = await procuraExt(); cfg().muda({ ext: { vista: Date.now() } }); avisa(); return r; };
  trata('extProcura', marcaExt);
  // ao abrir e uma vez por dia; só para quem já usa a extensão
  const cuidaExt = () => { const f = async () => { if (cfg().d.semCaixinha || !cfg().d.ext.auto || !versao(PARA())) return; await preparaExt().catch(() => {}); if (Date.now() - cfg().d.ext.vista > 86400000 || !ext.inteira(PARA())) await marcaExt().catch(() => {}); }; setTimeout(f, 20000); setInterval(f, 3600000); };

  // ---- ajustes: cópia das configurações, app Casa, atualização e atalhos
  const dono = (e) => BrowserWindow.fromWebContents(e.sender), GUARDA = ['regras', 'pip', 'quieto', 'atraso', 'bandeja', 'camera', 'haRegras', 'fixados', 'controle', 'tema', 'nomes', 'links', 'deck', 'flut', 'kronos', 'semCaixinha', 'inicio', 'inicioCasa', 'flutInicio', 'cxBlocos', 'avisaQueda', 'ext', 'frigate', 'ha'];
  trata('cfgSalva', async (e) => {
    const d = new Date(), n = (x) => String(x).padStart(2, '0'), r = await dialog.showSaveDialog(dono(e), { title: 'Salvar cópia das configurações', defaultPath: path.join(app.getPath('documents'), `Caixinha ${d.getFullYear()}-${n(d.getMonth() + 1)}-${n(d.getDate())}.json`), filters: [{ name: 'Configurações da Caixinha', extensions: ['json'] }] });
    if (r.canceled) return ''; fs.writeFileSync(r.filePath, JSON.stringify({ app: 'caixinha-windows', versao: app.getVersion(), config: Object.fromEntries(GUARDA.map((k) => [k, cfg().d[k]])) }, null, 2)); return path.basename(r.filePath);
  });
  const abreJson = async (e, titulo, pasta) => { const r = await dialog.showOpenDialog(dono(e), { title: titulo, defaultPath: pasta, properties: ['openFile'], filters: [{ name: 'Configurações', extensions: ['json'] }] }); if (r.canceled) return null; try { return JSON.parse(fs.readFileSync(r.filePaths[0], 'utf8')); } catch { throw new Error('Esse arquivo não é uma cópia de configurações'); } };
  trata('cfgVolta', async (e) => {
    const d = await abreJson(e, 'Restaurar configurações', app.getPath('documents')); if (!d) return null; const c = d.config; if (d.app !== 'caixinha-windows' || !c || typeof c !== 'object') throw new Error('Esse arquivo não é uma cópia deste app');
    const novo = {}; for (const k of GUARDA) if (k !== 'ha' && k in c && c[k] !== null && typeof c[k] === typeof cfg().d[k] && (cfg().d[k] === null || Array.isArray(c[k]) === Array.isArray(cfg().d[k]))) novo[k] = c[k];
    if (Array.isArray(novo.links)) novo.links = novo.links.filter((x) => x && /^https?:\/\//i.test(x.url) && x.nome); await mudou(novo); return estado();
  });
  trata('casaImporta', async (e) => {
    const onde = await new Promise((ok) => { execFile('powershell.exe', ['-NoProfile', '-Command', '(Get-Process Casa -ErrorAction SilentlyContinue | Select-Object -First 1).Path'], { windowsHide: true, timeout: 6000 }, (_x, t) => ok(String(t || '').trim())); });
    const d = await abreJson(e, 'Escolha o casa-config.json do app Casa', onde ? path.join(path.dirname(onde), 'casa-config.json') : app.getPath('home')); if (!d) return null; const c = d.config, s = d.segredos || {}, veio = []; if (!c || !('ha_url' in c || 'frigate_url' in c)) throw new Error('Esse arquivo não é do app Casa');
    const x = {}, atual = cfg().d; if (c.frigate_url && !atual.frigate) { x.frigate = c.frigate_url; veio.push('Frigate'); }
    const fav = String(c.ha_favoritos || '').split(',').map((y) => y.trim()).filter((y) => /^\w+\.\w+$/.test(y) && !atual.fixados.includes(y)); if (fav.length) { x.fixados = [...atual.fixados, ...fav]; veio.push(fav.length + (fav.length === 1 ? ' aparelho fixado' : ' aparelhos fixados')); }
    await mudou(x); if (c.ha_url && !atual.ha && /^eyJ/.test(s.ha_token || '')) { guarda('ha', { token: s.ha_token }); cfg().muda({ ha: new URL(c.ha_url).origin, daCaixinha: { ...cfg().d.daCaixinha, ha: 'nao' } }); ligaHA(); veio.push('Home Assistant'); }
    avisa(); return veio;
  });
  trata('appProcura', async () => { const r = await fetch(`https://api.github.com/repos/${REPO}/releases?per_page=20`, { headers: { 'User-Agent': 'caixinha' }, signal: AbortSignal.timeout(10000) }).catch(() => null); if (!r || !r.ok) throw new Error('O GitHub não respondeu'); const v = (await r.json()).filter((x) => /^windows-v[\d.]+$/.test(x.tag_name)).map((x) => ({ v: x.tag_name.slice(9), url: x.html_url })).sort((a, b) => (maior(a.v, b.v) ? -1 : 1))[0]; return { atual: app.getVersion(), nova: v && maior(v.v, app.getVersion()) ? v : null, publicado: !!v }; });
  const liga = () => { globalShortcut.unregisterAll(); const ruim = []; for (const [a, f] of [[cfg().d.flut.atalho, () => abreFlut('alterna')], [cfg().d.kronos.atalho, () => chama().catch(() => {})]]) if (a) { let ok = false; try { ok = globalShortcut.register(a, f); } catch { /* tecla inválida */ } if (!ok) ruim.push(a); } return ruim; };
  trata('atalho', (_e, qual, t) => { const antes = qual === 'flut' ? cfg().d.flut.atalho : cfg().d.kronos.atalho, poe = (x) => cfg().muda(qual === 'flut' ? { flut: { atalho: x } } : { kronos: { atalho: x } }); t = String(t || ''); if (t && !/^((Control|Alt|Shift|Super)\+)+[A-Z0-9][a-z0-9]*$/.test(t)) throw new Error('Use Ctrl, Alt ou Shift junto com uma tecla'); if (t && t === (qual === 'flut' ? cfg().d.kronos.atalho : cfg().d.flut.atalho)) throw new Error('Esse atalho já é usado aqui no app'); poe(t); if (liga().includes(t) && t) { poe(antes); liga(); throw new Error('Outro programa já usa esse atalho'); } avisa(); return estado(); });
  app.on('will-quit', () => globalShortcut.unregisterAll());
  return { liga, preparaExt, cuidaExt };
};
