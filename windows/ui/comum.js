// Peças usadas pela janela e pela flutuante: aparelhos da casa, música da caixinha e avisos.
const cartao = (...f) => el('section', { class: 'cartao' }, f);
const dois = (a, b) => el('div', { class: 'cresce' }, el('strong', {}, a), el('div', { class: 'sub' }, b));
const item = (n, a, b, ...r) => el('div', { class: 'linha' }, bola(n), dois(a, b), r);
// linha que abre uma página: clicar no ícone ou no nome leva para lá; a chave ao lado continua só ligando e desligando
const vaiCx = (parte) => { listaSel.cx = parte; vai('cxajustes'); }; // Ajustes da caixinha, já no assunto
const itemVai = (k, n, a, b, ...r) => el('div', { class: 'linha' }, el('button', { type: 'button', class: 'irpara', title: 'Abrir ' + a, onclick: () => (typeof k === 'function' ? k() : vai(k)) }, bola(n), dois(a, b)), r);
const bt = (txt, f, n, forte) => el('button', { type: 'button', class: 'bt' + (forte ? ' forte' : ''), onclick: f }, n ? icone(n, 18) : null, txt);
const segm = (ops, v, f) => el('div', { class: 'segmentos', role: 'group' }, ops.map(([k, n, l]) => el('button', { type: 'button', 'aria-pressed': String(v === k), onclick: () => f(k) }, n ? icone(n, 18) : null, l)));
// barra cheia, a mesma da caixinha: ícone à esquerda, valor à direita, e pega em qualquer ponto. poe(valor, texto) pinta sem avisar
function barraCheia(n, rotulo, f, { min = 0, max = 100, valor = null, un = '%' } = {}) {
  const r = el('input', { type: 'range', min, max, 'aria-label': rotulo }), t = el('b'), e = el('div', { class: 'bz' }, n ? icone(n, 19) : null, el('u', { 'aria-hidden': 'true' }, n ? icone(n, 19) : null), t, r); // perto do fim, o número entra inteiro na parte cheia: nunca fica cortado no meio
  const pinta = (x) => { const p = (Number(r.value) - min) / (max - min) * 100; e.style.setProperty('--v', p + '%'); e.classList.toggle('alta', p > 82); t.textContent = x === undefined ? r.value + un : x; };
  e.poe = (v, x) => { r.value = v === null || v === undefined ? min : v; r.disabled = v === null || v === undefined; pinta(r.disabled ? x || '—' : x); };
  r.oninput = () => { pinta(); f(Number(r.value)); }; e.poe(valor); return e;
}
const pilula = (txt, on, f) => el('button', { type: 'button', class: 'pilula', 'aria-pressed': String(!!on), onclick: f }, txt);
function recado(t) { document.querySelector('.recado')?.remove(); const r = el('div', { class: 'recado', role: 'status' }, t); (document.querySelector('dialog[open]') || document.body).append(r); setTimeout(() => r.remove(), 4000); }
const falha = (e) => recado(String(e.message || e).replace(/^Error invoking.*?': (Error: )?/, ''));

const ICONE_DOM = { light: 'bulb', switch: 'plug', fan: 'fan', climate: 'snow', media_player: 'spk', cover: 'gara', lock: 'lock', scene: 'star', script: 'play', button: 'play', input_button: 'play', camera: 'cam', input_boolean: 'check', automation: 'restart', alarm_control_panel: 'bell', humidifier: 'gota' };
const ICONE_CLASSE = { temperature: 'term', humidity: 'gota', moisture: 'gota', door: 'door', window: 'door', opening: 'door', motion: 'user', occupancy: 'user', presence: 'user', battery: 'plug', power: 'plug', energy: 'plug', illuminance: 'sun' };
const iconeDe = (i) => (i.outro && (i.outro.tipo === 'cor' ? 'cortina' : 'medidor')) || (['sensor', 'binary_sensor'].includes(i.id.split('.')[0]) && ICONE_CLASSE[i.classe]) || ICONE_DOM[i.id.split('.')[0]] || 'chip';

// espelho dos aparelhos; cada quadro na tela se atualiza sozinho, sem redesenhar a página
const Casa = {
  itens: new Map(), quadros: new Map(),
  async carrega() { const l = await app.casa(); this.itens = new Map(l.map((i) => [i.id, i])); for (const id of this.quadros.keys()) this.pinta(id); },
  recebe(l) { for (const i of l) { if (i.saiu) this.itens.delete(i.id); else this.itens.set(i.id, i); this.pinta(i.id); } },
  lista() { return [...this.itens.values()].filter((i) => !i.oculto); }, // sem os que a pessoa ocultou neste PC
  liga(id, f) { if (!this.quadros.has(id)) this.quadros.set(id, new Set()); this.quadros.get(id).add(f); f(this.itens.get(id)); },
  pinta(id) { for (const f of this.quadros.get(id) || []) f(this.itens.get(id)); },
  limpa() { this.quadros.clear(); },
};
// "2 aparelhos · 1 ligado", refeito a cada mudança dos aparelhos do cômodo
function resumoCasa(l) {
  const ids = l.map((i) => i.id), s = el('span');
  const f = () => { const n = ids.filter((id) => { const i = Casa.itens.get(id); return i && i.on && i.toca; }).length; s.textContent = `${ids.length} ${ids.length === 1 ? 'aparelho' : 'aparelhos'} · ${n ? n + (n === 1 ? ' ligado' : ' ligados') : 'tudo desligado'}`; };
  for (const id of ids) Casa.liga(id, f);
  return s;
}
const luzesAcesas = () => { const n = Casa.lista().filter((i) => i.on && i.id.startsWith('light.')).length; return n ? n + (n === 1 ? ' luz acesa' : ' luzes acesas') : 'Tudo apagado'; };
// o que vale a pena mostrar na casa inteira (cenas e sensores soltos ficam de fora)
const ehDaCasa = (i) => { const d = i.id.split('.')[0]; return (i.toca || i.cam || i.outro || ABRE.has(i.classe) || ['light', 'switch', 'climate', 'fan', 'cover', 'lock', 'media_player'].includes(d)) && !['scene', 'script', 'button', 'input_button', 'automation'].includes(d); };
const dobrados = new Set(JSON.parse(localStorage.getItem('dobrados') || '[]')); // cômodos que a pessoa dobrou; vale também no flutuante
// cômodos lado a lado, e tocar no nome dobra: quem tem um aparelho só ocupa um lugar; com mais, ocupa mais
function comodos(l, extra, lado = 236, maximo = 4) {
  const m = new Map(), SEM = 'Sem cômodo'; for (const i of l) { const a = i.area || SEM; if (!m.has(a)) m.set(a, []); m.get(a).push(i); }
  let vezes = 0;
  const partes = [...m].sort((a, b) => (a[0] === SEM) - (b[0] === SEM) || b[1].length - a[1].length || a[0].localeCompare(b[0])).map(([a, its]) => {
    its.sort((x, y) => x.nome.localeCompare(y.nome)); const g = el('div', { class: 'gq' }, its.map((i) => quadro(i.id, extra(i.id)))), r = el('button', { type: 'button', class: 'quadrinho dobrado', 'aria-label': 'Abrir ' + a, onclick: () => dobra() }, resumoCasa(its)), t = el('button', { type: 'button', class: 'nomec1', onclick: () => dobra() }), s = el('section', {}, el('h3', {}, t), g, r);
    const pinta = () => { const f = dobrados.has(a); g.hidden = f; r.hidden = !f; t.replaceChildren(a, icone(f ? 'chev' : 'down', 14)); t.setAttribute('aria-expanded', String(!f)); t.title = f ? 'Abrir' : 'Dobrar'; };
    const dobra = () => { dobrados.has(a) ? dobrados.delete(a) : dobrados.add(a); localStorage.setItem('dobrados', JSON.stringify([...dobrados])); pinta(); arruma(); }; pinta(); return { s, g, n: () => (dobrados.has(a) ? 1 : its.length) };
  }), cx = el('div', { class: 'com' }, partes.map((p) => p.s));
  const arruma = () => { if (!vezes) return; cx.style.setProperty('--c', vezes); for (const p of partes) { const k = Math.min(vezes, p.n()); p.s.style.gridColumn = 'span ' + k; p.g.style.setProperty('--c', k); } };
  new ResizeObserver(() => { const c = Math.max(1, Math.min(maximo, Math.floor((cx.clientWidth + 10) / (lado + 10)))); if (c === vezes || !cx.clientWidth) return; vezes = c; arruma(); }).observe(cx); return cx;
}
// ---- pergunta antes de fazer: devolve a escolha, ou nada se a pessoa desistir. O foco começa em Cancelar
function pergunta(t, texto, opcoes) {
  return new Promise((ok) => {
    const d = el('dialog', { class: 'pergunta', 'aria-label': t }), fim = (v) => { d.close(); d.remove(); ok(v); };
    d.append(el('h2', {}, t), el('span', { class: 'sub' }, texto), el('div', { class: 'linha quebra dir1' }, bt('Cancelar', () => fim()), opcoes.map(([v, l, perigo]) => { const b = bt(l, () => fim(v), null, !perigo); if (perigo) b.classList.add('perigo'); return b; })));
    d.oncancel = (e) => { e.preventDefault(); fim(); }; document.body.append(d); d.showModal(); d.querySelector('button').focus();
  });
}
let confirmar = null; // porta e portão: só no segundo toque
async function tocar(i, depois) {
  if (!i || !i.toca) return;
  if (i.sensivel && confirmar !== i.id) { confirmar = i.id; Casa.pinta(i.id); setTimeout(() => { if (confirmar === i.id) { confirmar = null; Casa.pinta(i.id); } }, 4000); return; }
  confirmar = null; Casa.pinta(i.id);
  try { await app.casaToca(i.id); if (depois) depois(); } catch (e) { falha(e); }
}
// "Aberta há 12 min", só em porta, janela e portão abertos
const ABRE = new Set(['door', 'window', 'garage_door', 'opening', 'garage', 'gate']);
function faz(i) { if (!i.on || !i.desde || !ABRE.has(i.classe)) return ''; const m = Math.floor((Date.now() / 1000 - i.desde) / 60); return m < 1 ? '' : ' há ' + (m < 60 ? m + ' min' : m < 1440 ? Math.floor(m / 60) + ' h' : Math.floor(m / 1440) + (m < 2880 ? ' dia' : ' dias')); }
setInterval(() => { for (const id of Casa.quadros.keys()) { const i = Casa.itens.get(id); if (i && i.on && ABRE.has(i.classe)) Casa.pinta(id); } }, 30000);
function quadro(id, extra) {
  const ic = el('span', { class: 'ic' }), n = el('strong', {}), s = el('span', { class: 'est' });
  const b = el('button', { type: 'button', class: 'aparelho', onclick: () => { const i = Casa.itens.get(id); if (i && (i.cam || i.outro)) abreAparelho(id); else tocar(i); } }, ic, el('span', { class: 'nm' }, n, s)), aj = !extra || extra.classList.contains('pino') ? el('button', { type: 'button', class: 'redondo pino aj', 'aria-label': 'Brilho e cor', title: 'Brilho e cor', onclick: () => abreAparelho(id) }, icone('cor', 18)) : null, nv = el('u'), nivel = el('span', { class: 'nv' }, nv), abre = extra ? null : el('span', { class: 'abre' }, icone('chev', 18)), cx = el('div', { class: 'quadrinho', 'data-id': id }, b, aj, extra || abre, nivel);
  let icAtual = '';
  Casa.liga(id, (i) => {
    const novo = i ? iconeDe(i) : 'chip'; if (novo !== icAtual) { icAtual = novo; ic.replaceChildren(icone(novo)); }
    n.textContent = i ? i.nome : id; s.textContent = !i ? 'Não encontrado' : confirmar === id ? 'Toque de novo para confirmar' : i.texto + faz(i);
    const camOn = !!i && !!i.cam && !i.fora && i.cam.opcoes.some((o) => ['138', '159'].includes(o.dp) && o.v === true); if (abre) abre.hidden = !i || !(i.cam || i.outro);
    cx.classList.toggle('ligado', camOn || (!!i && i.on && i.toca)); cx.classList.toggle('atento', !!i && i.on && !i.toca && ABRE.has(i.classe)); cx.classList.toggle('fora', !i || i.fora); b.disabled = !i || !(i.toca || i.cam || i.outro); if (aj) { aj.hidden = !i || !i.regula; const r = !i ? '' : i.colorida ? 'Brilho e cor' : 'Brilho'; aj.title = r; aj.setAttribute('aria-label', r); } nivel.hidden = !i || !i.regula || !i.on; nv.style.width = (i && i.alt || 0) + '%';
    if (i && i.toca && !['scene', 'script', 'button', 'input_button'].includes(id.split('.')[0])) b.setAttribute('aria-pressed', String(i.on));
  });
  return cx;
}
const botaoPin = (id, f) => { const on = est.config.fixados.includes(id); return el('button', { type: 'button', class: 'redondo pino' + (on ? ' on' : ''), 'aria-pressed': String(on), 'aria-label': 'Fixar no flutuante', title: on ? 'Tirar do flutuante' : 'Fixar no flutuante', onclick: () => f(on ? est.config.fixados.filter((x) => x !== id) : [...est.config.fixados, id]) }, icone('pin', 18)); };
// caixa de busca; f(texto) roda depois que a pessoa para de digitar
function busca(rotulo, valor, f) {
  let t; const c = el('input', { type: 'text', placeholder: rotulo, 'aria-label': rotulo, value: valor });
  c.oninput = () => { clearTimeout(t); t = setTimeout(() => f(c.value), 120); }; return el('label', { class: 'busca' }, icone('search', 18), c);
}

// ---- música e volume da caixinha
let mexendoVol = 0;
const cmd = (c, v) => app.cxComando(c, v).catch(falha);
function musica() { return el('div', { class: 'musica', 'data-cx': 'musica' }); }
// arrastando, a caixinha acompanha: um pedido por vez, no máximo a cada 80 ms, e o último valor sempre chega
function aoVivo(f, ms = 80) {
  let v, tem = false, indo = false;
  const roda = async () => { indo = true; while (tem) { tem = false; await Promise.all([f(v), new Promise((ok) => setTimeout(ok, ms))]); } indo = false; };
  return (x) => { v = x; tem = true; if (!indo) roda(); };
}
function volume() {
  const leva = aoVivo((v) => { mexendoVol = Date.now(); return cmd('volume', v); }), b = barraCheia('vol', 'Volume da caixinha', (v) => { mexendoVol = Date.now(); leva(v); });
  b.dataset.cx = 'volume'; return b;
}
function pintaCx() {
  const d = est.cx.dados || {}, t = d.tocando || {}, tocando = /playing/i.test(t.estado || '');
  for (const m of document.querySelectorAll('[data-cx=musica]')) {
    const k = [t.titulo, t.artista, t.estado, est.cx.capa.length].join('|'); if (m.dataset.k === k) continue; m.dataset.k = k;
    m.replaceChildren(est.cx.capa ? el('img', { src: est.cx.capa, alt: '' }) : el('span', { class: 'capa' }, icone('nota', 26)), dois(t.titulo || 'Nada tocando', t.artista || (t.titulo ? t.player : 'Na caixinha')),
      botao('prev', 'Música anterior', () => cmd('midia', 'Previous')), botao(tocando ? 'pause' : 'play', tocando ? 'Pausar' : 'Tocar', () => cmd('midia', 'PlayPause'), 'redondo forte'), botao('next', 'Próxima música', () => cmd('midia', 'Next')));
  }
  if (Date.now() - mexendoVol > 2000) for (const v of document.querySelectorAll('[data-cx=volume]')) v.poe(d.volume);
}
function bluetooth() {
  const d = est.cx.dados || {}, con = d.conectado, linhaBt = (x, sub, ...r) => item('bt', x.nome || x.mac, sub, r);
  return [(typeof tela !== 'undefined' && tela === 'caixinha' ? (...x) => itemVai('conexoes', ...x) : item)('bt', 'Bluetooth', !d.bt_ligado ? 'Desligado' : con ? 'Ligado · ' + con.nome : 'Ligado', seletor(d.bt_ligado, 'Bluetooth da caixinha', () => cmd('bt_ligado', d.bt_ligado ? 'OFF' : 'ON'))),
    ...(!d.bt_ligado ? [] : [...(d.pareados || []).map((x) => { const on = con && con.mac === x.mac; return linhaBt(x, on ? 'Conectado' : 'Pareado', bt(on ? 'Desconectar' : 'Conectar', () => cmd(on ? 'desconectar' : 'conectar', x.mac))); }),
      ...(d.proximos || []).map((x) => linhaBt(x, 'Por perto', bt('Parear', () => cmd('parear', x.mac)))), bt(d.procurando ? 'Procurando…' : 'Procurar aparelhos', () => cmd('procurar'), 'search')])];
}
const saidas = () => { const d = est.cx.dados || {}; return (d.saidas || []).map((s) => pilula(s.nome, s.id === d.saida_atual, () => cmd('saida', s.id))); };

// ---- peças que a janela, o flutuante e o PIP dividem
const tag = (t, c = '', n) => el('span', { class: 'tag ' + c }, n ? icone(n, 15) : null, t);
const nota = (t) => el('span', { class: 'sub' }, t);
const cxOk = () => est.cx.estado === 'conectada' && !!est.cx.dados;
// o selo do link: o mesmo ícone e a mesma cor da caixinha (caixinha2/qml/links/Cores.js); sem ícone, a inicial
const LICONES = { smart_display: '#E62117', dns: '#13A0D0', home: '#0E9BC4', videocam: '#00897B', storage: '#D96A00', router: '#5B6B8C', dashboard: '#7B3FE4', forum: '#F4511E', group: '#3B5998', code: '#455A64', cloud: '#0288D1', shopping_cart: '#388E3C', mail: '#C62828', settings: '#546E7A', star: '#E08E0B' };
const LCORES = ['#E62117', '#F4511E', '#D96A00', '#388E3C', '#00897B', '#0288D1', '#1E88E5', '#3B5998', '#7B3FE4', '#B2387E', '#455A64'];
const corLink = (x) => { if (x.cor || LICONES[x.glifo]) return x.cor || LICONES[x.glifo]; const t = x.url || x.nome || ''; let n = 0; for (let i = 0; i < t.length; i++) n = (n * 31 + t.charCodeAt(i)) % 997; return LCORES[n % LCORES.length]; };
const letra = (x) => { const i = LICONES[x.glifo] && el('i', { class: 'mi', 'aria-hidden': 'true' }), l = el('span', { class: 'letra' }, i || (x.nome || '?')[0].toUpperCase()); if (i) { i.dataset.i = x.glifo; i.style.fontSize = '24px'; } l.style.background = corLink(x); return l; };
function arrumaLink(t) { t = t.trim(); if (!t) return null; if (!/^https?:\/\//i.test(t)) t = 'https://' + t; try { const u = new URL(t); return /^https?:$/.test(u.protocol) && u.hostname.includes('.') ? u : null; } catch { return null; } }
const erroLimpo = (e) => String((e && e.message) || e).replace(/^.*Error: /, '');
const agoraS = () => Date.now() / 1000, zera = (d) => { const x = new Date(d); x.setHours(0, 0, 0, 0); return x; };
const ehHoje = (d) => zera(d).getTime() === zera(Date.now()).getTime(), somaDias = (d, n) => { const x = new Date(d); x.setDate(x.getDate() + n); return x; };
const nomeDia = (d) => (ehHoje(d) ? 'Hoje' : ehHoje(somaDias(d, 1)) ? 'Ontem' : zera(d).toLocaleDateString('pt-BR', { weekday: 'short', day: '2-digit', month: '2-digit' }));
let gravacao = null;
function controlePtz(c) {
  const mexe = (n, l, acao) => { // anda enquanto o botão estiver apertado
    const b = botao(n, l, null); let ativo = false;
    const ini = () => { if (!ativo) { ativo = true; app.ptz(c.id, acao); } }, fim = () => { if (ativo) { ativo = false; app.ptz(c.id, 'STOP'); } };
    b.onpointerdown = (e) => { b.setPointerCapture(e.pointerId); ini(); };
    b.onpointerup = b.onpointercancel = b.onblur = b.onkeyup = fim;
    b.onkeydown = (e) => { if (e.key === 'Enter' || e.key === ' ') ini(); };
    return b;
  };
  return el('div', { class: 'ptz some' }, mexe('up', 'Câmera para cima', 'MOVE_UP'), mexe('down', 'Câmera para baixo', 'MOVE_DOWN'), mexe('left', 'Câmera para a esquerda', 'MOVE_LEFT'), mexe('chev', 'Câmera para a direita', 'MOVE_RIGHT'));
}
async function fotografa(c, v) {
  try {
    if (!v.videoWidth) return recado('A imagem ainda não abriu.');
    const k = el('canvas'); k.width = v.videoWidth; k.height = v.videoHeight; k.getContext('2d').drawImage(v, 0, 0);
    const b = await new Promise((r) => { k.toBlob(r, 'image/jpeg', 0.92); });
    recado('Foto salva em ' + await app.foto(c.id, new Uint8Array(await b.arrayBuffer())));
  } catch (e) { falha(e); }
}
// ---- o que está na frente da câmera agora
const detectados = new Map();
function detectou(n) { if (n.fim) detectados.delete(n.id); else detectados.set(n.id, { camera: n.camera, objeto: n.objeto, t: Date.now() }); pintaDetec(); }
function pintaDetec() {
  for (const [id, x] of detectados) if (Date.now() - x.t > 120000) detectados.delete(id);
  for (const d of document.querySelectorAll('[data-detec]')) {
    const l = [...new Set([...detectados.values()].filter((x) => x.camera === d.dataset.detec).map((x) => nomeObjeto(x.objeto)))], k = l.join();
    if (d.dataset.k !== k) { d.dataset.k = k; d.replaceChildren(...l.map((x) => el('span', { class: 'etiqueta detec' }, x))); }
  }
}
setInterval(pintaDetec, 10000);
// ---- gravar: marca o começo e o fim, e tira o trecho da gravação do Frigate na qualidade original
function botaoGravar(c) {
  const b = botao('rec', 'Gravar trecho', () => {
    if (gravacao && gravacao.camera === c.id) paraGravacao(); else if (gravacao) recado('Já existe uma gravação em andamento em outra câmera.'); else gravacao = { camera: c.id, de: agoraS() - 1 };
    pinta();
  });
  let ja = false, r;
  function pinta() {
    if (ja && !b.isConnected) return clearInterval(r); ja = b.isConnected;
    const g = gravacao && gravacao.camera === c.id ? gravacao : null, s = g ? Math.floor((g.ate || agoraS()) - g.de) : 0;
    b.classList.toggle('gravando', !!g); b.disabled = !!(g && g.salvando); b.title = b.ariaLabel = g ? (g.salvando ? 'Salvando' : 'Parar e salvar') : 'Gravar trecho';
    b.replaceChildren(...(g ? [icone(g.salvando ? 'baixa' : 'para'), g.salvando ? 'Salvando' : `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`] : [icone('rec', 24)]));
  }
  r = setInterval(pinta, 500); pinta(); return b;
}
setInterval(() => { if (gravacao && !gravacao.salvando && agoraS() - gravacao.de > 3590) paraGravacao(); }, 1000); // no máximo 1 hora
async function paraGravacao() {
  const g = gravacao; if (!g || g.salvando) return; g.ate = agoraS(); g.salvando = true;
  try { // o Frigate fecha o pedaço atual em alguns segundos; espera ele existir
    for (let i = 0; i < 20; i++) { const l = await app.gravacoes(g.camera, g.ate - 30, g.ate + 60).catch(() => []); if (l.length && l[l.length - 1][1] >= g.ate - 0.5) break; await new Promise((r) => { setTimeout(r, 2000); }); }
    recado('Trecho salvo em ' + await app.exporta(g.camera, g.de, g.ate));
  } catch (e) { falha(e); }
  gravacao = null;
}

// ---- Wi-Fi: o cartão muda sozinho quando a caixinha passa a ter a placa
function wifiCartao() {
  const tem = est.cx.tem || {}, seco = (t, ...r) => cartao(el('div', { class: 'linha' }, bola('wifi', 'cinza'), dois('Wi-Fi', t)), r);
  if (!cxOk()) return seco('Conecte a caixinha para verificar');
  if (tem.wifi === undefined) return seco('Não verificado', nota('Esta versão da caixinha ainda não informa se há Wi-Fi.'));
  if (!tem.wifi) return cartao(el('div', { class: 'linha' }, bola('wifi', 'cinza'), dois('Wi-Fi', 'Nenhum adaptador detectado'), tag('Indisponível')), nota('Se um adaptador for adicionado à caixinha, ele aparece aqui automaticamente.'));
  const c = el('section', { class: 'cartao', 'data-wifi': '' }); let ocupado = false;
  const faz = async (dados, dizer) => { if (ocupado) return; ocupado = true; c.inert = true; try { pinta(await app.cxWifi(dados)); if (dizer) recado(dizer); } catch (e) { recado(erroLimpo(e)); } ocupado = false; c.inert = false; };
  const pinta = (w) => {
    if (!w.tem) return c.replaceChildren(el('div', { class: 'linha' }, bola('wifi', 'cinza'), dois('Wi-Fi', 'Nenhum adaptador detectado'), tag('Indisponível')));
    if (!w.pronto) return c.replaceChildren(el('div', { class: 'linha' }, bola('wifi'), dois('Wi-Fi', 'Adaptador detectado'), tag('Falta configurar', 'aviso')), nota(w.falta || ''), bt('Verificar de novo', () => faz(null), 'restart'));
    const lin = (r) => {
      const l = el('div', { class: 'linha' }, bola('wifi', r.em_uso ? 'forte' : 'cinza'), dois(r.nome, [r.em_uso ? 'Conectada' : r.salva ? 'Salva' : r.senha ? 'Com senha' : 'Aberta', r.sinal + '% de sinal'].join(' · ')));
      const pede = () => { const s = el('input', { type: 'password', class: 'cresce', 'aria-label': 'Senha de ' + r.nome, placeholder: 'Senha de ' + r.nome, maxlength: 63, autocomplete: 'off' }), ok = () => { if (s.value.length < 8) return recado('A senha tem pelo menos 8 caracteres.'); faz({ op: 'conectar', nome: r.nome, senha: s.value }, 'Conectada a ' + r.nome); }; s.onkeydown = (e) => { if (e.key === 'Enter') ok(); if (e.key === 'Escape') f.replaceWith(l); }; const f = el('div', { class: 'linha' }, s, bt('Conectar', ok, null, true), botao('x', 'Cancelar', () => f.replaceWith(l), 'redondo mini')); l.replaceWith(f); s.focus(); };
      l.append(r.em_uso ? bt('Desconectar', () => faz({ op: 'desconectar' }, 'Wi-Fi desconectado')) : bt('Conectar', () => (r.senha && !r.salva ? pede() : faz({ op: 'conectar', nome: r.nome }, 'Conectada a ' + r.nome)))); return l;
    };
    c.replaceChildren(item('wifi', 'Wi-Fi', !w.ligado ? 'Desligado' : w.rede ? 'Conectado a ' + w.rede : 'Ligado', seletor(w.ligado, 'Wi-Fi da caixinha', () => faz({ op: 'ligar', valor: !w.ligado }))), ...(w.ligado ? [...(w.redes.length ? w.redes.map(lin) : [nota('Nenhuma rede por perto.')]), bt('Procurar redes', () => faz({ procura: true }), 'search')] : []));
  };
  c.append(item('wifi', 'Wi-Fi', 'Consultando…')); app.cxWifi().then(pinta).catch((e) => c.replaceChildren(item('wifi', 'Wi-Fi', erroLimpo(e), bt('Tentar de novo', () => faz(null))))); return c;
}
const hora = (d) => d.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
function quando(e) {
  const d = new Date(e.start_time * 1000), hoje = d.toDateString() === new Date().toDateString();
  return (hoje ? '' : d.toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit' }) + ' ') + hora(d) + (e.end_time ? ' · ' + Math.max(1, Math.round(e.end_time - e.start_time)) + ' s' : ' · agora');
}

// cartão recolhido; o pino deixa ele sempre aberto neste PC
const abertos = new Set(JSON.parse(localStorage.getItem('abertos') || '[]')), agoraAbertos = new Set(abertos);
function grupo(chave, nome, resumo, dentro, inicial, extra) {
  if (inicial && !grupo.vistos.has(chave)) { grupo.vistos.add(chave); agoraAbertos.add(chave); }
  const c = el('section', { class: 'cartao' });
  const pinta = () => {
    const ab = agoraAbertos.has(chave), fx = abertos.has(chave);
    c.replaceChildren(el('div', { class: 'linha' }, el('button', { type: 'button', class: 'dobra cresce', 'aria-expanded': String(ab), onclick: () => { ab ? agoraAbertos.delete(chave) : agoraAbertos.add(chave); pinta(); } }, icone(ab ? 'down' : 'chev', 18), ab ? el('h2', { class: 'cresce' }, nome) : el('div', { class: 'cresce' }, el('h2', {}, nome), el('div', { class: 'sub' }, resumo))), extra || null,
      el('button', { type: 'button', class: 'redondo pino' + (fx ? ' on' : ''), 'aria-pressed': String(fx), 'aria-label': 'Manter aberto: ' + nome, title: 'Manter aberto', onclick: () => { fx ? abertos.delete(chave) : (abertos.add(chave), agoraAbertos.add(chave)); localStorage.setItem('abertos', JSON.stringify([...abertos])); pinta(); } }, icone('pin', 18))), ab ? dentro() : '');
  };
  pinta(); return c;
}
grupo.vistos = new Set();
// ---- ajustes da caixinha (brilho, não perturbe, noturno, giro): um só lugar guarda, todas as telas pintam
const Aj = { v: null, em: 0, indo: false, mexeu: 0 };
const pintaAj = () => { for (const e of document.querySelectorAll('[data-aj]')) e.aj(Aj.v); };
async function leAj() { if (Aj.indo || !est || !cxOk() || Date.now() - Aj.mexeu < 1200) return; Aj.indo = true; try { const v = await app.cxAjustes(); if (Date.now() - Aj.mexeu > 1200) Aj.v = v; Aj.em = Date.now(); pintaAj(); } catch { /* tenta de novo sozinho */ } Aj.indo = false; }
const ajPeca = (e, f) => { e.dataset.aj = ''; e.aj = f; f(cxOk() ? Aj.v : null); if (Date.now() - Aj.em > 3000) setTimeout(leAj, 0); return e; };
async function poeAj(chave, valor, junto) { if (!cxOk()) return recado('A caixinha não está conectada.'); Aj.mexeu = Date.now(); if (Aj.v && junto) { Object.assign(Aj.v, junto); pintaAj(); } try { await app.cxAjustes({ chave, valor }); } catch (e) { falha(e); Aj.mexeu = 0; } clearTimeout(Aj.rele); Aj.rele = setTimeout(leAj, 1300); }
setInterval(() => { if (!document.hidden && document.querySelector('[data-aj]')) leAj(); }, 10000);
function brilho() {
  const leva = aoVivo((v) => poeAj('brilho', v, { brilho: v })), b = barraCheia('sun', 'Brilho da tela da caixinha', (v) => { Aj.mexeu = Date.now(); leva(v); });
  return ajPeca(b, (v) => b.poe(v ? v.brilho : null));
}
function naoPerturbe() { const d = el('div'); return ajPeca(d, (v) => d.replaceChildren(itemVai(() => vaiCx('dnd'), 'nao', 'Não perturbe', !v ? 'Sem conexão' : v.nao_perturbe ? 'Ligado, sem avisos na tela' : 'Desligado', seletor(v && v.nao_perturbe, 'Não perturbe na caixinha', () => poeAj('nao_perturbe', !(v && v.nao_perturbe), { nao_perturbe: !(v && v.nao_perturbe) }))))); }
const NOTURNO = [['colorido', 'Desligado'], ['noturno', 'Ligado'], ['auto', 'Automático']], GIRO = [['paisagem', 'Horizontal'], ['retrato', 'Vertical'], ['paisagem-inversa', 'Horizontal (virado)'], ['retrato-inverso', 'Vertical (virado)']];
// lista que abre, na ponta da linha (como nas Configurações do Windows). Valor fora da lista fica em branco
function escolhe(rotulo, ops, valor, f) { const s = el('select', { 'aria-label': rotulo, onchange: () => f(ops[Number(s.value)][0]) }, ops.map(([, l], i) => el('option', { value: i }, l))); s.value = String(ops.findIndex((o) => o[0] === valor)); return s; }
function escolhasAj(n, titulo1, sub, ops, qual, poe1) { const d = el('div'); return ajPeca(d, (v) => { const s = escolhe(titulo1, ops, v && qual(v), poe1); s.disabled = !v; d.replaceChildren(item(n, titulo1, v ? sub : 'Sem conexão', s)); }); }
const noturno = () => escolhasAj('lua', 'Modo noturno', 'Cores escuras na caixinha', NOTURNO, (v) => v.noturno, (k) => poeAj('noturno', k, { noturno: k }));
const orientacao = () => escolhasAj('tela', 'Orientação', 'Vire o monitor também', GIRO, (v) => v.orientacao, (k) => poeAj('orientacao', k, { orientacao: k }));
const visivel = () => { const on = !!(est.cx.dados && est.cx.dados.visivel); return item('resumo', 'Deixar a caixinha visível', on ? 'Procure por ela no celular. Dura 3 min' : 'Para parear pelo celular, por 3 min', seletor(on, 'Deixar a caixinha visível', () => (cxOk() ? cmd('visivel', on ? 'OFF' : 'ON') : recado('A caixinha não está conectada.')))); };

// ícone do app da caixinha, igual ao da lista de lá
const fotosApp = new Map();
function appIcone(a) {
  const s = el('span', { class: 'appic' }); s.style.background = a.icone ? '#ffffffeb' : a.cor || 'var(--s3)';
  if (a.icone) { const poe1 = (u) => s.replaceChildren(el('img', { src: u, alt: '' })); if (fotosApp.has(a.id)) poe1(fotosApp.get(a.id)); else app.cxIcone(a.id).then((u) => { fotosApp.set(a.id, u); poe1(u); }).catch(() => { s.style.background = a.cor || 'var(--s3)'; s.textContent = a.nome[0].toUpperCase(); }); }
  else if (a.glifo) { const i = el('i', { class: 'mi', 'aria-hidden': 'true', 'data-i': a.glifo }); i.style.fontSize = '27px'; s.append(i); } else s.textContent = a.nome[0].toUpperCase();
  return s;
}

// ---- Início: a pessoa escolhe o que aparece (na janela e no flutuante)
const inicioCasa = () => (est.config.inicioCasa || est.config.fixados.slice(0, est.config.semCaixinha ? 6 : 4));
const barraBloco = (nome, ...bts) => el('div', { class: 'linha barrab' }, el('strong', { class: 'cresce' }, nome), bts);
// aparelhos do Início: tirar, mudar a ordem e buscar outros
function escolheAparelhos(mudou) {
  const l = inicioCasa(), poe1 = async (x) => { if (await muda({ inicioCasa: x })) mudou(); }, res = el('div', { class: 'pilha' });
  return el('div', { class: 'pilha' }, el('div', { class: 'grade' }, l.map((id, i) => { const q = quadro(id, el('span', { class: 'ordem' }, i ? botao('left', 'Mover para antes', () => { const x = [...l]; [x[i - 1], x[i]] = [x[i], x[i - 1]]; poe1(x); }) : null, botao('x', 'Tirar do Início', () => poe1(l.filter((y) => y !== id))))); q.querySelector('.aparelho').inert = true; return q; })),
    est.ha.estado === 'conectado' ? busca('Buscar aparelho para pôr no Início', '', async (q) => { const a = q.trim() ? (await app.casaBusca(q).catch(() => [])).filter((x) => !l.includes(x.id)) : []; res.replaceChildren(...a.slice(0, 6).map((x) => item(iconeDe(x), x.nome, x.area || x.texto, botao('plus', 'Pôr ' + x.nome + ' no Início', () => poe1([...l, x.id]))))); }) : nota(`Conecte ${oDaCasa()} para escolher aparelhos.`), res);
}
// alertas que a pessoa pediu, os mais novos primeiro
async function alertasRecentes(n, soHoje) { const l = await app.eventos({ de: (soHoje ? zera(Date.now()) : somaDias(zera(Date.now()), -1)).getTime() / 1000, limite: 60 }); return l.filter((e) => est.config.regras.some((r) => r.ligada && r.camera === e.camera && r.objeto === e.label)).slice(0, n); }
const avisosCasa = () => Casa.lista().filter((i) => i.on && (ABRE.has(i.classe) || ['moisture', 'smoke', 'gas', 'problem', 'carbon_monoxide'].includes(i.classe)) && !i.toca);
// de onde vem a casa: da caixinha deste PC ou, em quem não controla uma, do link da Casa
const casaCx = () => !!est.config.caixinha && !est.config.semCaixinha, casaLink = () => !!est.config.semCaixinha && !!est.config.casaLink, temCasa = () => casaCx() || casaLink() || !!est.config.ha, casaDe = () => 'Casa', oDaCasa = () => (casaCx() ? 'a caixinha' : 'a Casa');
// os filtros de Tudo: a caixinha tem cortina, e não tem clima
const filtrosCasa = () => [['tudo', 'Tudo'], ['light', 'Luzes'], ['switch', 'Tomadas'], ['camera', 'Câmeras'], casaCx() || casaLink() ? ['cover', 'Cortinas'] : ['climate', 'Clima'], ['ligados', 'Ligados']];
