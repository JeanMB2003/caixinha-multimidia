const test = require('node:test'), assert = require('node:assert'), C = require('../ui/cor');
test('tons iguais aos da caixinha (mistura.py)', () => { const t = C.tons({ b: 261, a: 240, bs: 42, as: 90, al: 79 }); assert.equal(t.realce, '#9999fa'); assert.equal(t.painel, '#201535'); });
test('duas cores viram combinações com nome', () => { const p = []; for (let i = 0; i < 60; i++) p.push(...(i % 3 ? [40, 60, 220, 255] : [230, 90, 40, 255])); const t = C.coresDe(p), l = C.combina(t, C.deMatiz(229)); assert.equal(t.length, 2); assert.equal(l[0].auto, true); assert.ok(l.some((x) => / com /.test(x.n))); assert.ok(l.length <= 12); });
test('imagem sem cor dá cinzas', () => assert.equal(C.combina(C.coresDe([128, 128, 128, 255]))[0].n, 'Cinza claro'));
