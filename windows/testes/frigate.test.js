// Avisos das câmeras direto do Frigate, sem Home Assistant nem MQTT: um Frigate de mentira manda os eventos pelo canal ao vivo.
const { test } = require('node:test'), assert = require('node:assert'), http = require('node:http'), { createHash } = require('node:crypto');
const { Frigate } = require('../src/frigate'), { Alertas, regrasPadrao } = require('../src/regras');

async function sobe() {
  const canais = new Set(), pedidos = [], srv = http.createServer((q, r) => { pedidos.push(q.url); r.end(JSON.stringify({ cameras: { frente: { friendly_name: 'Frente', objects: { track: ['person', 'car'] } } } })); });
  srv.on('upgrade', (q, s) => {
    pedidos.push(q.url); s.on('error', () => {}); s.on('close', () => canais.delete(s)); canais.add(s);
    s.write('HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: ' + createHash('sha1').update(q.headers['sec-websocket-key'] + '258EAFA5-E914-47DA-95CA-C5AB0DC85B11').digest('base64') + '\r\n\r\n');
  });
  await new Promise((ok) => srv.listen(0, '127.0.0.1', ok));
  const manda = (x) => { const d = Buffer.from(JSON.stringify(x)), c = Buffer.alloc(4); c[0] = 0x81; c[1] = 126; c.writeUInt16BE(d.length, 2); for (const s of canais) s.write(Buffer.concat([c, d])); };
  // o Frigate manda o conteúdo como texto dentro do texto
  return { url: 'http://127.0.0.1:' + srv.address().port, pedidos, evento: (type, x) => manda({ topic: 'events', payload: JSON.stringify({ type, after: { stationary: false, false_positive: false, camera: 'frente', start_time: Date.now() / 1000, ...x } }).padEnd(130) }), derruba: () => { for (const s of canais) s.destroy(); }, fecha: () => { for (const s of canais) s.destroy(); srv.close(); } };
}
const espera = async (f) => { for (let i = 0; i < 100 && !f(); i++) await new Promise((r) => setTimeout(r, 30)); return f(); };

test('o evento do Frigate vira alerta sem Home Assistant, e o canal volta sozinho', async () => {
  const f = await sobe(), fr = new Frigate(), al = new Alertas(), saiu = []; let regras = [], chegou = 0;
  fr.on('cameras', (c) => { regras = regrasPadrao(c, regras); });
  fr.on('evento', (m) => { chegou++; const a = al.avalia(m, regras); if (a) saiu.push(a.tipo + ' ' + a.objeto + ' ' + a.id); });
  try {
    await fr.liga(f.url); assert.ok(await espera(() => fr.estado === 'conectado'));
    f.evento('new', { id: 'a', label: 'person' }); assert.ok(await espera(() => chegou === 1)); assert.deepEqual(saiu, ['abrir person a']);
    f.evento('new', { id: 'b', label: 'car' }); f.evento('new', { id: 'c', label: 'person', start_time: Date.now() / 1000 - 7200 });
    assert.ok(await espera(() => chegou === 3)); assert.equal(saiu.length, 1); // regra desligada e evento velho não avisam
    f.derruba(); assert.ok(await espera(() => fr.estado !== 'conectado')); assert.ok(await espera(() => fr.estado === 'conectado'));
    f.evento('end', { id: 'a', label: 'person', end_time: Date.now() / 1000 }); assert.ok(await espera(() => saiu.length === 2)); assert.equal(saiu[1], 'fim person a');
    assert.deepEqual([...new Set(f.pedidos)].sort(), ['/api/config', '/ws']); // só fala com o Frigate
  } finally { fr.desliga(); f.fecha(); }
});
