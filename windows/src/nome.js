// Chamar o assistente pelo nome neste PC. O microfone fica aberto numa janela escondida, mas o som só sai daqui quando há voz:
// 1 s antes dela e até ela parar vão para o servidor de IA da casa, que reconhece a palavra; o Whisper de lá confere antes de acordar.
// Parado (desligado, sem caixinha ou sem servidor) não existe janela, microfone nem conexão.
const net = require('node:net');
const FORMATO = { rate: 16000, width: 2, channels: 1 }, SEG = 32000, PORTA = 10700;
const limpa = (t) => String(t).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
const CONFERE = { // as regras da caixinha (confirma.py), mais o que o Whisper escreve quando a frase vem cortada
  kronos: /\b[ck]r[ao]n(os?|us|oz)\b/,
  hey_quiron: /\b(h?e[iy]|rei|e ai)[\s,.!]*(k[iey]+[rdtl]|qui+r[ou])|\b(he|re)[iy]?k[iy]+r[ou]|\be a?i?[\s,.!]*que ?ir|\brequeir/,
};
const foiMesmo = (palavra, texto) => CONFERE[palavra].test(limpa(texto));
const evento = (type, data = {}, carga) => { const b = Buffer.from(JSON.stringify({ type, data, ...(carga ? { payload_length: carga.length } : {}) }) + '\n'); return carga ? Buffer.concat([b, carga]) : b; };
// uma conversa com o servidor: ouve(tipo, dados) para cada resposta; caiu() uma vez
function fala(host, porta, ouve, caiu) {
  const s = net.connect(porta, host); let b = Buffer.alloc(0), fim = false; const acaba = () => { if (!fim) { fim = true; s.destroy(); caiu(); } };
  s.setTimeout(20000, acaba); s.on('error', acaba); s.on('close', acaba);
  s.on('data', (d) => {
    b = Buffer.concat([b, d]); if (b.length > 1 << 20) return acaba();
    for (;;) { const i = b.indexOf(10); if (i < 0) return; let m; try { m = JSON.parse(b.slice(0, i)); } catch { return acaba(); } const n = m.data_length || 0, t = i + 1 + n + (m.payload_length || 0); if (b.length < t) return;
      let x = m.data || {}; if (n) try { x = JSON.parse(b.slice(i + 1, i + 1 + n)); } catch { return acaba(); } b = b.slice(t); if (!fim) ouve(m.type, x); }
  });
  return { diz: (x) => { if (!fim) s.write(x); }, fecha: () => { fim = true; s.destroy(); } };
}
function transcreve(host, porta, pcm) {
  return new Promise((ok) => {
    const t = setTimeout(() => { c.fecha(); ok(null); }, 4000), c = fala(host, porta, (tipo, d) => { if (tipo === 'transcript') { clearTimeout(t); c.fecha(); ok(d.text || ''); } }, () => { clearTimeout(t); ok(null); });
    c.diz(evento('transcribe', { language: 'pt', name: 'direto' })); c.diz(evento('audio-start', FORMATO)); for (let i = 0; i < pcm.length; i += 8192) c.diz(evento('audio-chunk', FORMATO, pcm.slice(i, i + 8192))); c.diz(evento('audio-stop'));
  });
}
class Nome {
  // onde(): endereço do servidor de IA; abre()/fecha(): janela do microfone; acordou(depois): a pessoa chamou, com o que ela já falou; ocupado(): o assistente já está ouvindo
  constructor(x) { Object.assign(this, x); this.porta = x.porta || PORTA; this.vivo = false; this.sit = 'parado'; this.zera(); }
  zera() { this.som = []; this.tam = 0; this.piso = 200; this.calado = 0; this.nivel = 0; this.topo = 0; this.ult = ''; this.confere = false; this.depois = []; if (this.con) this.con.fecha(); this.con = null; }
  poe(s) { if (s !== this.sit) { this.sit = s; this.mudou(); } }
  async ajusta(quer, palavra) {
    this.palavra = CONFERE[palavra] ? palavra : 'hey_quiron'; const vez = (this.vez = (this.vez || 0) + 1); clearTimeout(this.volta);
    if (!quer) { if (this.vivo) { this.vivo = false; this.fecha(); } this.zera(); return this.poe('parado'); }
    if (this.vivo) { if (this.con) { this.con.fecha(); this.con = null; } return; }
    const h = await Promise.resolve(this.onde()).catch(() => ''); if (vez !== this.vez) return;
    if (!h) { this.poe('sem servidor'); this.volta = setTimeout(() => this.ajusta(true, palavra), 30000); return; }
    this.host = h; this.vivo = true; this.zera(); this.poe('ouvindo'); this.abre();
  }
  // bloco de 64 ms do microfone
  audio(x) {
    if (!this.vivo) return; if (this.confere) { this.depois.push(x); if (this.depois.length > 120) this.depois.shift(); }
    this.som.push(x); this.tam += x.length; while (this.tam - this.som[0].length >= 2.5 * SEG) this.tam -= this.som.shift().length;
    if (this.confere || this.ocupado()) return;
    let e = 0; for (let i = 0; i + 1 < x.length; i += 8) e += x.readInt16LE(i) ** 2; e = Math.sqrt(e / (x.length / 8));
    this.nivel = e; this.topo = Math.max(e, this.topo * 0.992); // para o medidor da tela; topo: o mais alto dos últimos segundos
    this.piso = Math.max(30, e < this.piso ? this.piso * 0.9 + e * 0.1 : this.piso * 1.002); // o barulho de fundo do lugar
    const voz = e > this.piso * 2.2 + 60; this.calado = voz ? 0 : this.calado + 1;
    if (!this.con && voz) { this.liga(); return; }
    if (!this.con) return; this.con.diz(evento('audio-chunk', FORMATO, x)); if (this.calado > 20 || Date.now() - this.desde > 30000) { this.desliga(); this.ult = 'voz'; } // 1,3 s de silêncio
  }
  liga() {
    const palavra = this.palavra; this.desde = Date.now(); const con = fala(this.host, this.porta, (t) => { if (t === 'detection' && this.con === con) this.achou(palavra); }, () => { if (this.con !== con) return; this.con = null; if (Date.now() - this.desde < 3000) this.falhou(); });
    this.con = con; con.diz(evento('detect', { names: [palavra] })); con.diz(evento('audio-start', FORMATO)); con.diz(evento('audio-chunk', FORMATO, Buffer.alloc(SEG))); // o modelo precisa de um começo
    con.diz(evento('audio-chunk', FORMATO, Buffer.concat(this.som).slice(-SEG)));
  }
  desliga() { const c = this.con; this.con = null; if (c) c.fecha(); }
  falhou() { this.vivo = false; this.fecha(); this.zera(); this.poe('sem servidor'); this.volta = setTimeout(() => this.ajusta(true, this.palavra), 15000); }
  async achou(palavra) {
    this.desliga(); this.confere = true; this.ult = 'confere'; this.depois = []; await new Promise((r) => { setTimeout(r, 400); }); // o aviso chega antes do fim da palavra
    let t = await transcreve(this.host, this.porta, Buffer.concat(this.som)); if (t !== null && !foiMesmo(palavra, t) && this.vivo) t = await transcreve(this.host, this.porta, Buffer.concat(this.som)); // em dúvida: de novo, agora com o fim da palavra
    const d = this.depois; this.confere = false; this.depois = []; this.som = []; this.tam = 0; this.calado = 99;
    const sim = t !== null && foiMesmo(palavra, t); this.ult = t === null ? 'caiu' : sim ? 'acordou' : 'quase';
    if (sim && this.vivo && !this.ocupado()) this.acordou(d);
  }
}
module.exports = { Nome, foiMesmo, CONFERE };
