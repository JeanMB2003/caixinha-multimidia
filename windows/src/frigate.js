// Conexão com o Frigate: lista de câmeras, eventos ao vivo (WebSocket) e consultas.
const { EventEmitter } = require('node:events');
const dns = require('node:dns/promises');
const { nomeCamera } = require('./regras');

function limpaEndereco(s) {
  s = String(s || '').trim();
  if (!s) return '';
  if (!/^https?:\/\//i.test(s)) s = 'http://' + s;
  const u = new URL(s);
  if (u.protocol === 'http:' && !u.port) u.port = '5000';
  return u.origin;
}
function lerCameras(cfg) {
  return Object.entries(cfg.cameras || {}).filter(([, c]) => c.enabled !== false).map(([id, c]) => {
    const s = Object.entries((c.live && c.live.streams) || {}).map(([rotulo, nome]) => ({ rotulo, nome }));
    if (!s.length) s.push({ rotulo: 'Principal', nome: id });
    const leve = s.find((x) => /sub|leve|low/i.test(x.rotulo + x.nome)) || s[s.length - 1];
    return { id, nome: nomeCamera(id, c), principal: s.find((x) => x !== leve)?.nome || s[0].nome, leve: leve.nome,
      objetos: (c.objects && c.objects.track) || [], grava: !!(c.record && c.record.enabled), detecta: !!(c.detect && c.detect.enabled), ptz: !!(c.onvif && c.onvif.host) };
  });
}

class Frigate extends EventEmitter {
  constructor() { super(); this.base = ''; this.estado = 'parado'; this.cameras = []; this.espera = 1000; }
  muda(estado, detalhe = '') { if (this.estado === estado && this.detalhe === detalhe) return; this.estado = estado; this.detalhe = detalhe; this.emit('estado', { estado, detalhe }); }
  async pede(caminho, ms = 8000) {
    const r = await fetch(this.base + caminho, { signal: AbortSignal.timeout(ms) });
    if (!r.ok) throw new Error('O Frigate respondeu com erro ' + r.status);
    return r.json();
  }
  async liga(endereco) {
    this.desliga();
    this.base = limpaEndereco(endereco);
    if (!this.base) return this.muda('sem-endereco');
    this.vivo = true; this.espera = 1000;
    await this.tenta();
  }
  async tenta() {
    const vez = (this.vez = (this.vez || 0) + 1);
    this.muda('conectando');
    try {
      const cfg = await this.pede('/api/config');
      if (vez !== this.vez) return;
      this.ip = await dns.lookup(new URL(this.base).hostname, { family: 4 }).then((r) => r.address, () => '');
      if (vez !== this.vez) return;
      this.cameras = lerCameras(cfg);
      this.emit('cameras', this.cameras);
      this.abre(vez);
    } catch (e) { if (vez === this.vez) this.denovo(e.name === 'TimeoutError' || /fetch failed/.test(e.message) ? 'Sem resposta nesse endereço' : e.message); }
  }
  abre(vez) {
    const ws = (this.ws = new WebSocket(this.base.replace(/^http/, 'ws') + '/ws'));
    ws.onopen = () => { this.espera = 1000; this.muda('conectado'); };
    ws.onmessage = (m) => {
      try {
        const { topic, payload } = JSON.parse(m.data);
        if (topic === 'events') this.emit('evento', typeof payload === 'string' ? JSON.parse(payload) : payload);
      } catch { /* mensagem que não é JSON: não interessa */ }
    };
    ws.onclose = () => { if (vez === this.vez) this.denovo('A conexão caiu'); };
  }
  denovo(motivo) {
    this.ws = null;
    if (!this.vivo) return;
    this.muda('caiu', motivo);
    clearTimeout(this.relogio);
    this.relogio = setTimeout(() => this.tenta(), this.espera);
    this.espera = Math.min(this.espera * 2, 30000);
  }
  envia(topic, payload) {
    if (!this.ws || this.ws.readyState !== 1) return false;
    this.ws.send(JSON.stringify({ topic, payload, retain: false }));
    return true;
  }
  desliga() { this.vivo = false; this.vez = (this.vez || 0) + 1; clearTimeout(this.relogio); if (this.ws) { this.ws.onclose = null; this.ws.close(); this.ws = null; } }
}
module.exports = { Frigate, limpaEndereco, lerCameras };
