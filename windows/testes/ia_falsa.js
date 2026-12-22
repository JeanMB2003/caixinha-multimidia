// Servidor de IA de mentira (protocolo Wyoming): v.detecta diz se reconhece a palavra; o texto conferido é v.texto
const net = require('node:net'), v = (exports.v = { nomes: [], detecta: false, texto: 'Hey, Quíron!', abertas: 0, total: 0, bytes: 0 });
exports.sobe = (porta = 0) => new Promise((ok) => { const s = net.createServer((c) => {
  v.abertas++; v.total++; c.on('close', () => { v.abertas--; }); c.on('error', () => {}); let b = Buffer.alloc(0), tipo = '', foi = false;
  c.on('data', (d) => { b = Buffer.concat([b, d]); for (;;) { const i = b.indexOf(10); if (i < 0) return; const m = JSON.parse(b.slice(0, i)), n = m.payload_length || 0; if (b.length < i + 1 + n) return; b = b.slice(i + 1 + n); v.bytes += n;
    if (m.type === 'detect') { tipo = 'nome'; if (v.nomes.length < 50) v.nomes.push(...m.data.names); } if (m.type === 'transcribe') tipo = 'texto';
    if (m.type === 'audio-chunk' && tipo === 'nome' && v.detecta && !foi) { foi = true; const x = JSON.stringify({ name: v.nomes.at(-1) }); c.write(JSON.stringify({ type: 'detection', data_length: x.length }) + '\n' + x); }
    if (m.type === 'audio-stop' && tipo === 'texto') c.write(JSON.stringify({ type: 'transcript', data: { text: v.texto } }) + '\n'); } });
}); s.listen(porta, '127.0.0.1', () => ok(s)); });
