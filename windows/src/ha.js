// A casa: aparelhos ao vivo, nomes e comandos. Vem da caixinha (motor Tuya, sem token nenhum aqui) ou do Home Assistant por WebSocket.
// Com o Home Assistant, o login é na página dele (OAuth).
const { EventEmitter } = require('node:events');
const VOLTA = 'http://localhost:47823/', CLIENTE = VOLTA; // página de retorno: o app captura antes de abrir
const pagina = (base, sinal) => `${base}/auth/authorize?response_type=code&client_id=${encodeURIComponent(CLIENTE)}&redirect_uri=${encodeURIComponent(VOLTA)}&state=${sinal}`;
function limpaHA(s) { s = String(s || '').trim(); if (!s) return ''; if (!/^https?:\/\//i.test(s)) s = 'http://' + s; const u = new URL(s); if (u.protocol === 'http:' && !u.port) u.port = '8123'; return u.origin; }

async function ficha(base, campos) {
  const r = await fetch(base + '/auth/token', { method: 'POST', body: new URLSearchParams({ client_id: CLIENTE, ...campos }), signal: AbortSignal.timeout(10000) });
  if (!r.ok) throw Object.assign(new Error('O Home Assistant recusou o acesso'), { recusado: r.status === 400 || r.status === 403 });
  return r.json();
}
// a câmera da caixinha entra como mais um aparelho, só com os controles; a imagem é com o Frigate
const cameras = (l) => Object.fromEntries(Object.entries(l || {}).map(([id, c]) => [id, { nome: c.nome, area: c.area, s: c.fora ? 'unavailable' : 'idle', a: { cam: c } }]));
// cortina e aparelho que só mostra números: aparecem na Casa e abrem de perto
const outros = (l) => Object.fromEntries(Object.entries(l || {}).map(([id, c]) => [id, { nome: c.nome, area: c.area, s: c.fora ? 'unavailable' : 'idle', a: { outro: { tipo: c.tipo, medidas: c.medidas || [], pergunta: c.pergunta } } }]));
class HA extends EventEmitter {
  constructor() { super(); this.estado = 'sem-login'; this.st = new Map(); this.nomes = new Map(); this.area = new Map(); this.escondidos = new Set(); this.espera = new Map(); this.n = 0; this.demora = 1000; this.regras = { curto: true, meus: {} }; this.repetidos = new Set(); }
  muda(e, d = '') { if (this.estado !== e || this.detalhe !== d) { this.estado = e; this.detalhe = d; this.emit('situacao'); } }
  get so() { return !!(this.acesso && this.acesso.so); } // a casa por link: ver e comandar, sem mudar nada na caixinha
  get via() { return this.acesso && this.acesso.cx ? 'caixinha' : 'ha'; }
  liga(acesso) { // { cx } = a casa da caixinha; { url, refresh } do login, ou { url, token } que veio da caixinha
    this.desliga(); this.acesso = acesso; if (!acesso) return this.muda('sem-login');
    this.vivo = true; this.demora = 1000; if (acesso.cx) this.segue(acesso.cx); else this.tenta();
  }
  // a caixinha segura a resposta até algo mudar: chega na hora e sem perguntar à toa
  async segue(cx) {
    const vez = (this.vez = (this.vez || 0) + 1), dorme = (ms) => new Promise((ok) => { this.relogio = setTimeout(ok, ms); }); let v = '', novo = true; this.muda('conectando');
    while (vez === this.vez) {
      let r; try { r = await cx.pede('GET', `/pc/casa?v=${v}&espera=25`, { ms: 33000 }); } catch (e) { if (vez !== this.vez) return; v = ''; this.foraDoAr(); this.muda('caiu', e.message); await dorme(this.demora); this.demora = Math.min(this.demora * 2, 15000); continue; }
      if (vez !== this.vez) return; this.demora = 1000;
      if (r.fonte !== 'tuya') { this.muda('caiu', 'A caixinha ainda não usa os aparelhos locais'); await dorme(3000); continue; } // puxaConexoes troca o caminho
      v = r.v; this.chegou({ ...r.itens, ...cameras(r.cameras), ...outros(r.outros) }, novo); novo = false; this.muda(r.ok ? 'conectado' : 'caiu', r.erro || '');
    }
  }
  foraDoAr() { const ids = []; for (const [id, x] of this.st) if (x.s !== 'unavailable') { this.st.set(id, { ...x, s: 'unavailable' }); ids.push(id); } if (ids.length) this.emit('entidades', ids); }
  chegou(itens, tudo) {
    const ids = [], trocas = []; let nomes = tudo;
    for (const [id, i] of Object.entries(itens)) {
      const a = this.st.get(id), n = { s: i.s, a: i.consumo ? { ...i.a, consumo: i.consumo } : i.a || {}, lc: i.lc || 0 };
      if (this.nomes.get(id) !== i.nome || this.area.get(id) !== i.area) nomes = true; this.nomes.set(id, i.nome); this.area.set(id, i.area || '');
      if (!a || JSON.stringify(a) !== JSON.stringify(n)) { this.st.set(id, n); ids.push(id); if (a && a.s !== n.s) trocas.push([id, a.s, n.s]); }
    }
    for (const id of [...this.st.keys()]) if (!itens[id]) { this.st.delete(id); this.nomes.delete(id); this.area.delete(id); ids.push(id); }
    if (nomes) this.emit('entidades', null); else if (ids.length) this.emit('entidades', ids); for (const t of trocas) this.emit('trocou', ...t);
  }
  pedeCx(dominio, servico, id, d) {
    const p = d.rgb_color ? { cor: '#' + d.rgb_color.map((x) => x.toString(16).padStart(2, '0')).join('') } : d.color_temp_kelvin ? { tom: Math.max(0, Math.min(1, (d.color_temp_kelvin - 2700) / 3800)) } : d.brightness_pct ? { brilho: d.brightness_pct } : servico === 'toggle' ? { faz: 'toca' } : { on: servico === 'turn_on' };
    return this.acesso.cx.pede('POST', '/pc/casa', { dados: { id, ...p } });
  }
  camera(id, x) { // um pedido só, dos que a caixinha entende
    const v = this.st.get(id); if (this.via !== 'caixinha' || !v || !v.a.cam) throw new Error('Câmera não encontrada');
    const p = x && x.olha ? { olha: true } : x && typeof x.gira === 'string' ? { gira: x.gira } : x && x.posicao ? { posicao: String(x.posicao) } : { dp: String(x && x.dp), v: x && x.v };
    return this.acesso.cx.pede('POST', '/pc/casa', { dados: { id, ...p } });
  }
  cortina(id, faz, certeza) {
    const v = this.st.get(id); if (this.via !== 'caixinha' || !v || !v.a.outro || v.a.outro.tipo !== 'cor' || !['abre', 'para', 'fecha'].includes(faz)) throw new Error('Cortina não encontrada');
    return this.acesso.cx.pede('POST', '/pc/casa', { dados: { id, faz, ...(certeza === true ? { certeza } : {}) } });
  }
  async acessoAtual() { // o acesso dura 30 min; renova um pouco antes
    if (this.acesso.token) return this.acesso.token;
    if (this.tok && Date.now() < this.tokAte) return this.tok;
    const r = await ficha(this.acesso.url, { grant_type: 'refresh_token', refresh_token: this.acesso.refresh });
    this.tok = r.access_token; this.tokAte = Date.now() + (r.expires_in - 60) * 1000; return this.tok;
  }
  async tenta() {
    const vez = (this.vez = (this.vez || 0) + 1); this.muda('conectando');
    let tok; try { tok = await this.acessoAtual(); } catch (e) { if (vez !== this.vez) return; if (e.recusado) { this.vivo = false; return this.muda('recusado', 'O acesso à Casa não vale mais'); } return this.denovo('A Casa não respondeu'); }
    if (vez !== this.vez) return;
    const ws = (this.ws = new WebSocket(this.acesso.url.replace(/^http/, 'ws') + '/api/websocket')); this.n = 0;
    ws.onmessage = (m) => { if (vez !== this.vez) return; for (const x of [].concat(JSON.parse(m.data))) this.recebe(x, ws, tok); };
    ws.onclose = () => { if (vez === this.vez) this.denovo('A conexão caiu'); };
  }
  recebe(m, ws, tok) {
    if (m.type === 'auth_required') ws.send(JSON.stringify({ type: 'auth', access_token: tok }));
    else if (m.type === 'auth_invalid') {
      this.tok = null; if (!this.acesso.token) return ws.close();
      this.vivo = false; this.solta(); this.muda('recusado', 'O acesso que veio da caixinha não vale mais'); // insistir só bloquearia este PC no HA
    }
    else if (m.type === 'auth_ok') this.comeca().catch(() => ws.close());
    else if (m.type === 'result') { const e = this.espera.get(m.id); if (e) { this.espera.delete(m.id); clearTimeout(e.t); m.success ? e.ok(m.result) : e.erro(new Error((m.error && m.error.message) || 'A Casa recusou')); } }
    else if (m.type === 'event' && m.id === this.idEnt) this.aplica(m.event);
  }
  aplica(ev) { // subscribe_entities: a = novo, c = mudou, r = saiu
    const ids = [];
    for (const [id, e] of Object.entries(ev.a || {})) { this.st.set(id, { s: e.s, a: e.a || {}, lc: e.lc || 0 }); ids.push(id); }
    for (const [id, c] of Object.entries(ev.c || {})) {
      const v = this.st.get(id); if (!v) continue; const a = { ...v.a, ...((c['+'] && c['+'].a) || {}) }; for (const k of (c['-'] && c['-'].a) || []) delete a[k];
      const s = c['+'] && c['+'].s !== undefined ? c['+'].s : v.s; this.st.set(id, { s, a, lc: (c['+'] && c['+'].lc) || (s !== v.s ? Date.now() / 1000 : v.lc) }); ids.push(id);
      if (s !== v.s) this.emit('trocou', id, v.s, s);
    }
    for (const id of ev.r || []) { this.st.delete(id); ids.push(id); }
    if (ids.length) this.emit('entidades', ids);
  }
  manda(msg, ms = 10000) {
    return new Promise((ok, erro) => {
      if (!this.ws || this.ws.readyState !== 1) return erro(new Error('Sem conexão com a Casa'));
      const id = ++this.n; if (msg.type === 'subscribe_entities') this.idEnt = id;
      this.espera.set(id, { ok, erro, t: setTimeout(() => { this.espera.delete(id); erro(new Error('A Casa demorou para responder')); }, ms) });
      this.ws.send(JSON.stringify({ id, ...msg }));
    });
  }
  async comeca() {
    this.st.clear();
    const nulo = () => null;
    const [, reg, ar, dev] = await Promise.all([this.manda({ type: 'subscribe_entities' }), this.manda({ type: 'config/entity_registry/list_for_display' }).catch(nulo),
      this.manda({ type: 'config/area_registry/list' }).catch(nulo), this.manda({ type: 'config/device_registry/list' }).catch(nulo)]);
    this.poeNomes(reg);
    const nomeArea = new Map((ar || []).map((x) => [x.area_id, x.name])), areaDev = new Map((dev || []).map((x) => [x.id, x.area_id]));
    this.area = new Map(((reg && reg.entities) || []).map((e) => [e.ei, nomeArea.get(e.ai || areaDev.get(e.di)) || '']));
    this.demora = 1000; this.muda('conectado'); this.emit('entidades', null);
    clearInterval(this.ronda); this.ronda = setInterval(async () => { try { this.poeNomes(await this.manda({ type: 'config/entity_registry/list_for_display' })); this.emit('entidades', null); } catch { /* fica com os de antes */ } }, 600000);
  }
  poeNomes(r) { if (!r) return; this.nomes = new Map(r.entities.filter((e) => e.en).map((e) => [e.ei, e.en])); this.escondidos = new Set(r.entities.filter((e) => e.hb || e.ec !== undefined).map((e) => e.ei));
    const luzes = new Set(r.entities.filter((e) => e.di && !e.hb && e.ei.startsWith('light.')).map((e) => e.di)); this.repetidos = new Set(r.entities.filter((e) => e.hb && e.ec === undefined && e.ei.startsWith('switch.') && luzes.has(e.di)).map((e) => e.ei)); } // o interruptor que virou lâmpada
  // nome curto do registro: um interruptor mostrado como lâmpada vem com o nome repetido no friendly_name
  longo(id) { const v = this.st.get(id); return (v && v.a.friendly_name) || this.nomes.get(id) || id; }
  nomeHa(id) { return (this.regras.curto && this.nomes.get(id)) || this.longo(id); } // sem o nome dado aqui
  // na caixinha o nome é um só, para a casa toda. Por link, o nome dado aqui vale só neste PC
  nome(id) { return ((this.via !== 'caixinha' || this.so) && this.regras.meus[id]) || (this.regras.curto && this.nomes.get(id)) || this.longo(id); }
  async renomeia(id, nome) { if (this.via === 'caixinha') { await this.acesso.cx.pede('POST', '/pc/casa', { dados: { id, nome } }); this.nomes.set(id, nome); const v = this.st.get(id); if (v) v.a = { ...v.a, friendly_name: nome }; return this.emit('entidades', null); } await this.manda({ type: 'config/entity_registry/update', entity_id: id, name: nome || null }); this.poeNomes(await this.manda({ type: 'config/entity_registry/list_for_display' })); this.emit('entidades', null); }
  servico(dominio, servico, id, dados = {}) { if (this.via === 'caixinha') return this.pedeCx(dominio, servico, id, dados); return this.manda({ type: 'call_service', domain: dominio, service: servico, service_data: dados, target: { entity_id: id } }); }
  denovo(motivo) {
    this.solta(motivo); if (!this.vivo) return; this.muda('caiu', motivo);
    this.relogio = setTimeout(() => this.tenta(), this.demora); this.demora = Math.min(this.demora * 2, 30000);
  }
  solta(motivo) { clearTimeout(this.relogio); clearInterval(this.ronda); for (const e of this.espera.values()) { clearTimeout(e.t); e.erro(new Error(motivo || 'Desligado')); } this.espera.clear(); if (this.ws) { this.ws.onclose = null; this.ws.close(); this.ws = null; } }
  desliga() { this.vivo = false; this.vez = (this.vez || 0) + 1; this.solta(); this.tok = null; this.acesso = null; this.st.clear(); this.nomes = new Map(); this.area = new Map(); this.escondidos = new Set(); this.repetidos = new Set(); }
}
module.exports = { HA, ficha, pagina, limpaHA, VOLTA };
