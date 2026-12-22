const test = require('node:test'), assert = require('node:assert/strict'), { Vigia } = require('../src/vigia'), { RegrasCasa } = require('../src/regrasCasa');
test('avisa uma vez depois de 2 min, e quando volta', () => {
  const l = [], v = new Vigia((a) => l.push(a)); let t = 1e6; const anda = (s, ok) => { for (let i = 0; i < s; i += 30) v.olha([['Frigate', ok], ['Caixinha', true]], (t += 30000)); };
  anda(120, false); assert.equal(l.length, 0); anda(300, false); assert.deepEqual(l, ['Frigate não responde']); anda(60, true); assert.deepEqual(l, ['Frigate não responde', 'Frigate voltou']);
  anda(60, false); anda(30, true); anda(90, false); assert.equal(l.length, 2); t += 3600000; anda(90, false); assert.equal(l.length, 2); // o PC dormiu
  const j = [], w = new Vigia((a) => j.push(a)); for (let i = 0; i < 6; i++) w.olha([['Frigate', false], ['Caixinha', false]], 1e6 + i * 30000); assert.deepEqual(j, ['Nada da casa responde']);
});
test('regras da casa: na hora, por mais de X min e parou de responder', () => {
  const l = []; let f = null, ms = 0; const r = new RegrasCasa((s) => s === 'on', (x, y) => l.push(x.id + JSON.stringify(y)), { poe: (g, m) => { f = g; ms = m; return 1; }, tira: () => { f = null; } });
  const P = [{ id: 'a' }, { id: 'b', min: 10 }, { id: 'c', quando: 'sumiu', min: 5 }, { id: 'd', ligada: false }];
  r.trocou(P, 'a', 'off', 'on'); r.trocou(P, 'a', 'unavailable', 'on'); r.trocou(P, 'd', 'off', 'on'); assert.deepEqual(l, ['a{}']);
  r.trocou(P, 'b', 'off', 'on'); assert.equal(ms, 600000); r.trocou(P, 'b', 'on', 'unavailable'); r.trocou(P, 'b', 'unavailable', 'on'); assert.ok(f); r.trocou(P, 'b', 'on', 'off'); assert.equal(f, null);
  r.trocou(P, 'b', 'off', 'on'); f(); assert.equal(l[1], 'b{"tempo":true}');
  r.trocou(P, 'c', 'on', 'unavailable'); assert.equal(ms, 300000); r.trocou(P, 'c', 'unavailable', 'on'); assert.equal(f, null); r.trocou(P, 'c', 'on', 'unavailable'); f(); assert.equal(l.length, 3);
});
