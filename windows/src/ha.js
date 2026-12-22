// Home Assistant por WebSocket: estados ao vivo, nomes curtos e serviços. O login é na página do próprio HA (OAuth).
const { EventEmitter } = require('node:events');
const VOLTA = 'http://localhost:47823/', CLIENTE = VOLTA; // página de retorno: o app captura antes de abrir
const pagina = (base, sinal) => `${base}/auth/authorize?response_type=code&client_id=${encodeURIComponent(CLIENTE)}&redirect_uri=${encodeURIComponent(VOLTA)}&state=${sinal}`;
function limpaHA(s) { s = String(s || '').trim(); if (!s) return ''; if (!/^https?:\/\//i.test(s)) s = 'http://' + s; const u = new URL(s); if (u.protocol === 'http:' && !u.port) u.port = '8123'; return u.origin; }

async function ficha(base, campos) {
  const r = await fetch(base + '/auth/token', { method: 'POST', body: new URLSearchParams({ client_id: CLIENTE, ...campos }), signal: AbortSignal.timeout(10000) });
  if (!r.ok) throw Object.assign(new Error('O Home Assistant recusou o acesso'), { recusado: r.status === 400 || r.status === 403 });
  return r.json();
}
class HA extends EventEmitter {
  constructor() { super(); this.estado = 'sem-login'; this.st = new Map(); this.nomes = new Map(); this.area = new Map(); this.escondidos = new Set(); this.espera = new Map(); this.ouvintes = new Map(); this.n = 0; this.demora = 1000; this.regras = { curto: true, meus: {} }; this.repetidos = new Set(); }
  muda(e, d = '') { if (this.estado !== e || this.detalhe !== d) { this.estado = e; this.detalhe = d; this.emit('situacao'); } }
  liga(acesso) { // { url, refresh } do login, ou { url, token } que veio da caixinha
    this.desliga(); this.acesso = acesso; if (!acesso) return this.muda('sem-login');
    this.vivo = true; this.demora = 1000; this.tenta();
  }
  async acessoAtual() { // o acesso dura 30 min; renova um pouco antes
    if (this.acesso.token) return this.acesso.token;
    if (this.tok && Date.now() < this.tokAte) return this.tok;
    const r = await ficha(this.acesso.url, { grant_type: 'refresh_token', refresh_token: this.acesso.refresh });
    this.tok = r.access_token; this.tokAte = Date.now() + (r.expires_in - 60) * 1000; return this.tok;
  }
  async tenta() {
    const vez = (this.vez = (this.vez || 0) + 1); this.muda('conectando');
    let tok; try { tok = await this.acessoAtual(); } catch (e) { if (vez !== this.vez) return; if (e.recusado) { this.vivo = false; return this.muda('recusado', 'Entre de novo no Home Assistant'); } return this.denovo('Sem resposta do Home Assistant'); }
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
    else if (m.type === 'result') { const e = this.espera.get(m.id); if (e) { this.espera.delete(m.id); clearTimeout(e.t); m.success ? e.ok(m.result) : e.erro(new Error((m.error && m.error.message) || 'O Home Assistant recusou')); } }
    else if (m.type === 'event' && m.id === this.idEnt) this.aplica(m.event);
    else if (m.type === 'event' && this.ouvintes.has(m.id)) this.ouvintes.get(m.id)(m.event);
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
      if (!this.ws || this.ws.readyState !== 1) return erro(new Error('Sem conexão com o Home Assistant'));
      const id = ++this.n; if (msg.type === 'subscribe_entities') this.idEnt = id;
      this.espera.set(id, { ok, erro, t: setTimeout(() => { this.espera.delete(id); erro(new Error('O Home Assistant demorou para responder')); }, ms) });
      this.ws.send(JSON.stringify({ id, ...msg }));
    });
  }
  // pedido que responde aos poucos: ouve(evento) a cada parte; devolve o número dele
  async assina(msg, ouve) { const id = this.n + 1; this.ouvintes.set(id, ouve); try { await this.manda(msg, 20000); } catch (e) { this.ouvintes.delete(id); throw e; } return id; }
  bytes(b) { if (this.ws && this.ws.readyState === 1) this.ws.send(b); }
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
  nome(id) { return this.regras.meus[id] || (this.regras.curto && this.nomes.get(id)) || this.longo(id); }
  async renomeia(id, nome) { await this.manda({ type: 'config/entity_registry/update', entity_id: id, name: nome || null }); this.poeNomes(await this.manda({ type: 'config/entity_registry/list_for_display' })); this.emit('entidades', null); }
  servico(dominio, servico, id, dados = {}) { return this.manda({ type: 'call_service', domain: dominio, service: servico, service_data: dados, target: { entity_id: id } }); }
  denovo(motivo) {
    this.solta(motivo); if (!this.vivo) return; this.muda('caiu', motivo);
    this.relogio = setTimeout(() => this.tenta(), this.demora); this.demora = Math.min(this.demora * 2, 30000);
  }
  solta(motivo) { clearTimeout(this.relogio); clearInterval(this.ronda); for (const e of this.espera.values()) { clearTimeout(e.t); e.erro(new Error(motivo || 'Desligado')); } this.espera.clear(); for (const f of this.ouvintes.values()) f({ type: 'error', data: { message: motivo || 'A conexão caiu' } }); this.ouvintes.clear(); if (this.ws) { this.ws.onclose = null; this.ws.close(); this.ws = null; } }
  desliga() { this.vivo = false; this.vez = (this.vez || 0) + 1; this.solta(); this.tok = null; this.acesso = null; this.st.clear(); }
}
module.exports = { HA, ficha, pagina, limpaHA, VOLTA };
