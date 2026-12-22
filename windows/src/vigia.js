// Avisa quando Home Assistant, Frigate ou caixinha ficam sem responder. Sem Electron, dá para testar.
class Vigia {
  constructor(avisa, espera = 120000) { this.avisa = avisa; this.espera = espera; this.desde = new Map(); this.dito = new Set(); this.ult = 0; }
  // lista = [[nome, no ar?]] só do que está configurado
  olha(lista, t = Date.now()) {
    if (this.ult && t - this.ult > 90000) this.desde.clear(); // o PC dormiu: começa a contar de novo
    this.ult = t; const novos = [], voltou = [];
    for (const n of [...this.desde.keys(), ...this.dito]) if (!lista.some((x) => x[0] === n)) { this.desde.delete(n); this.dito.delete(n); }
    for (const [n, ok] of lista) {
      if (ok) { this.desde.delete(n); if (this.dito.delete(n)) voltou.push(n); continue; }
      if (!this.desde.has(n)) this.desde.set(n, t); else if (!this.dito.has(n) && t - this.desde.get(n) >= this.espera) { this.dito.add(n); novos.push(n); }
    }
    const junta = (l) => l.join(', ').replace(/, ([^,]*)$/, ' e $1');
    if (novos.length) this.avisa(novos.length > 1 && lista.every((x) => !x[1]) ? 'Nada da casa responde' : junta(novos) + (novos.length > 1 ? ' não respondem' : ' não responde'), novos.length > 1 && lista.every((x) => !x[1]) ? 'Confira a rede deste PC' : 'Há mais de 2 minutos');
    if (voltou.length) this.avisa(junta(voltou) + (voltou.length > 1 ? ' voltaram' : ' voltou'), 'Tudo certo de novo');
  }
}
module.exports = { Vigia };
