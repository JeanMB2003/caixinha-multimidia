// Alertas do Home Assistant: na hora, "por mais de X min" ou quando o aparelho para de responder. Sem Electron, dá para testar.
const SUMIU = new Set(['unavailable']), VAZIO = new Set(['unavailable', 'unknown']);
class RegrasCasa {
  // liga(estado) -> bool; avisa(regra, { tempo, sumiu }) mostra o alerta
  constructor(liga, avisa, relogio = { poe: setTimeout, tira: clearTimeout }) { this.liga = liga; this.avisa = avisa; this.r = relogio; this.espera = new Map(); }
  para(k) { if (!this.espera.has(k)) return; this.r.tira(this.espera.get(k)); this.espera.delete(k); }
  daqui(k, min, f) { this.para(k); this.espera.set(k, this.r.poe(() => { this.espera.delete(k); f(); }, min * 60000)); }
  trocou(regras, id, antes, agora) {
    const s = 'sumiu:' + id, m = 'min:' + id, r = regras.find((x) => x.id === id); if (!r || r.ligada === false) { this.para(s); this.para(m); return; }
    if (r.quando === 'sumiu') { this.para(m); if (!SUMIU.has(agora)) this.para(s); else if (!SUMIU.has(antes)) this.daqui(s, r.min || 5, () => this.avisa(r, { tempo: true, sumiu: true })); return; }
    this.para(s); const on = this.liga(agora), era = this.liga(antes);
    if (!on) { if (!VAZIO.has(agora)) this.para(m); return; } // sem resposta por um instante não zera a contagem
    if (era || VAZIO.has(antes)) return;
    if (r.min) this.daqui(m, r.min, () => this.avisa(r, { tempo: true })); else this.avisa(r, {});
  }
  // a regra mudou ou o Home Assistant desligou: nada de aviso atrasado
  limpa() { for (const k of [...this.espera.keys()]) this.para(k); }
}
module.exports = { RegrasCasa };
