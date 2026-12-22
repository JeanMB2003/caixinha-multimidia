const test = require('node:test'), assert = require('node:assert'), { junta, iguais } = require('../src/nomes');
test('na primeira vez junta os dois lados', () => { const r = junta({ nomes: { meus: { 'light.a': 'Um' } } }, { 'light.b': 'Dois' }); assert.deepEqual(r.meus, { 'light.b': 'Dois', 'light.a': 'Um' }); assert.deepEqual(r.manda, [['light.a', 'Um']]); });
test('nome tirado lá some daqui', () => { const r = junta({ nomesCx: true, nomes: { meus: { 'light.a': 'Um' } } }, {}); assert.deepEqual(r, { meus: {}, manda: [] }); });
test('mudança feita sem conexão ganha', () => { const r = junta({ nomesCx: true, nomes: { meus: { 'light.a': 'Novo' } }, nomesFalta: { 'light.a': 'Novo', 'light.b': '' } }, { 'light.a': 'Velho', 'light.b': 'Sai' }); assert.deepEqual(r.meus, { 'light.a': 'Novo' }); assert.equal(r.manda.length, 2); });
test('iguais', () => { assert.ok(iguais({ a: '1' }, { a: '1' })); assert.ok(!iguais({ a: '1' }, {})); });
