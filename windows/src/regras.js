// Decide se um evento do Frigate vira alerta neste PC. Sem Electron aqui, para dar para testar.
const NOMES = { person: 'Pessoa', car: 'Carro', motorcycle: 'Moto', bicycle: 'Bicicleta', dog: 'Cachorro', cat: 'Gato', bus: 'Ônibus', truck: 'Caminhão', bird: 'Pássaro', package: 'Pacote' };
const nomeObjeto = (l) => NOMES[l] || (l ? l[0].toUpperCase() + l.slice(1).replace(/_/g, ' ') : 'Movimento');
const nomeCamera = (id, cfg) => (cfg && cfg.friendly_name) || id.split('_').map((p) => (p ? p[0].toUpperCase() + p.slice(1) : p)).join(' ');

const minutos = (h) => { const [a, b] = String(h).split(':').map(Number); return a * 60 + (b || 0); };
function noHorario(regra, agora) {
  if (!regra.de || !regra.ate || regra.de === regra.ate) return true;
  const m = agora.getHours() * 60 + agora.getMinutes(), de = minutos(regra.de), ate = minutos(regra.ate);
  return de < ate ? m >= de && m < ate : m >= de || m < ate; // 22:00 às 06:00 atravessa a meia-noite
}

const RECENTE = 60; // evento que começou antes disso (carro parado há horas) não abre alerta
const MESMA = 60, ABERTO = 180; // o Frigate perde a pessoa e acha de novo com outro número: dentro desses segundos ainda é a mesma visita
class Alertas {
  constructor() { this.vistos = new Map(); this.presenca = new Map(); } // presenca: câmera|objeto -> { t, abertos: Set }
  // anota que o objeto continua ali; devolve se já estava antes desta mensagem
  presente(e, t, acabou) {
    const k = e.camera + '|' + e.label, p = this.presenca.get(k) || { t: 0, abertos: new Set() }, antes = t - p.t < (p.abertos.size ? ABERTO : MESMA) * 1000;
    if (acabou) p.abertos.delete(e.id); else p.abertos.add(e.id);
    p.t = t; this.presenca.set(k, p); return antes;
  }
  // devolve null, { tipo: 'abrir' | 'segue' | 'fim', id, camera, objeto }
  avalia(msg, regras, agora = new Date(), pausadoAte = 0) {
    const e = msg && msg.after;
    if (!e || !e.id) return null;
    const saida = (tipo) => ({ tipo, id: e.id, camera: e.camera, objeto: e.label, inicio: e.start_time, fim: e.end_time || null });
    if (this.vistos.has(e.id)) {
      this.presente(e, agora.getTime(), msg.type === 'end');
      if (msg.type === 'end') { this.vistos.delete(e.id); return saida('fim'); }
      return e.stationary ? null : saida('segue');
    }
    if (msg.type === 'end' || e.false_positive || e.stationary) return null;
    if (agora.getTime() < pausadoAte || agora.getTime() / 1000 - e.start_time > RECENTE) return null;
    const r = regras.find((x) => x.camera === e.camera && x.objeto === e.label);
    if (!r || !r.ligada || !noHorario(r, agora)) return null;
    this.vistos.set(e.id, agora.getTime());
    if (this.vistos.size > 200) this.vistos.delete(this.vistos.keys().next().value);
    const continua = this.presente(e, agora.getTime()); // continua = a mesma visita: não avisa de novo
    return { ...saida('abrir'), som: !!r.som && !continua, continua };
  }
}
// uma regra por objeto que cada câmera acompanha; só pessoa começa ligada
function regrasPadrao(cameras, atuais = []) {
  return cameras.flatMap((c) => c.objetos.map((o) => atuais.find((r) => r.camera === c.id && r.objeto === o)
    || { camera: c.id, objeto: o, ligada: o === 'person', som: false, de: '', ate: '' }));
}
module.exports = { Alertas, noHorario, nomeObjeto, nomeCamera, regrasPadrao };
