const test = require('node:test'), assert = require('node:assert'), { Nome, foiMesmo } = require('../src/nome'), ia = require('./ia_falsa');
const espera = (ms) => new Promise((r) => { setTimeout(r, ms); }), bloco = (a) => { const b = Buffer.alloc(2048); for (let i = 0; i < 1024; i++) b.writeInt16LE(Math.round(Math.sin(i / 3) * a), i * 2); return b; };
test('só o nome de verdade confere', () => { for (const t of ['Hey, Quíron!', 'Ei, Kiron', ' Hey, kiddo!']) assert(foiMesmo('hey_quiron', t), t); for (const t of ['quero um café', 'ei, carro', '']) assert(!foiMesmo('hey_quiron', t), t); assert(foiMesmo('kronos', 'Cronos, que horas são')); });
test('silêncio não sai do PC; voz sai; depois de acordar entrega o resto da fala; desligado fecha tudo', async () => {
  const s = await ia.sobe(), v = ia.v; let janela = 0, acordou = null;
  const n = new Nome({ porta: s.address().port, onde: () => '127.0.0.1', abre: () => { janela++; }, fecha: () => { janela--; }, acordou: (d) => { acordou = d; }, ocupado: () => false, mudou() {} });
  await n.ajusta(true, 'hey_quiron'); assert.equal(janela, 1); for (let i = 0; i < 40; i++) n.audio(bloco(20)); await espera(50); assert.equal(v.total, 0);
  for (let i = 0; i < 5; i++) n.audio(bloco(6000)); await espera(80); assert.equal(v.total, 1); assert(!acordou); for (let i = 0; i < 25; i++) n.audio(bloco(20)); await espera(50); assert.equal(v.abertas, 0);
  v.texto = 'que calor hoje'; v.detecta = true; for (let i = 0; i < 5; i++) n.audio(bloco(6000)); await espera(600); assert(!acordou, 'o Whisper não confirmou');
  v.texto = 'Hey Quíron'; for (let i = 0; i < 5; i++) n.audio(bloco(6000)); await espera(600); assert(acordou);
  await n.ajusta(false); assert.equal(janela, 0); n.audio(bloco(6000)); await espera(50); assert.equal(v.abertas, 0); s.close();
});
