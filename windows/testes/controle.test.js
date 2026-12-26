// Teclado e mouse na caixinha: com a borda desligada o mouse só volta pelo atalho ou botão, e nunca fica preso
const { test } = require('node:test'), ok = require('node:assert/strict'), { Controle } = require('../src/controle');
// a caixinha de mentira segue as mesmas linhas do nativo.cpp: "e lado" arma a borda, "e fica" desarma, e sair por ela devolve "v"
function monta(ligada, lado = 'direita') {
  const foi = [], pc = []; let ouvir, acabou, borda = '';
  const cx = { entrada(o, f) { ouvir = o; acabou = f; return { manda(l) { foi.push(l); const v = l.split(' '); if (v[0] === 'e') borda = v[1] === 'fica' ? '' : v[1]; if (v[0] === 's') borda = ''; }, fecha() {} }; } };
  const k = new Controle({ cx, exe: '', area: { le: async () => '', poe() {} } }); k.nasce = function () { this.p = this.p || { stdin: { write: (l) => pc.push(l.trim()), end() {} } }; };
  const c = { ligada, lado, espera: 0, colar: false, velocidade: 1, mouse: [3, 121], teclado: [3, 120], borda: [3, 122] }; k.ajusta(c, true);
  return { k, c, foi, pc, encosta: () => { if (borda) { borda = ''; ouvir('v 0.5'); } }, forca: () => ouvir('v 0.5'), cai: () => acabou('Sem conexão com a caixinha'), fim: () => k.fecha() };
}
for (const lado of ['direita', 'esquerda', 'cima', 'baixo']) test('borda desligada não devolve o mouse: ' + lado, () => {
  const t = monta(false, lado); t.k.ouve('atalho mouse'); ok.equal(t.k.modo, 'tudo'); t.encosta(); ok.equal(t.k.modo, 'tudo'); t.forca(); ok.equal(t.k.modo, 'tudo'); ok.equal(t.foi.at(-1), 'e fica 0');
  t.k.ouve('atalho mouse'); ok.equal(t.k.modo, 'pc'); ok.equal(t.pc.at(-1), 'modo pc'); t.fim();
});
test('borda desligada: o PC também não passa por ela', () => { const t = monta(false); t.k.ouve('borda 0.5'); ok.equal(t.k.modo, 'pc'); ok.ok(t.pc.includes('borda nada')); t.fim(); });
test('borda ligada: passa e volta como sempre', () => { const t = monta(true); t.k.ouve('borda 0.5'); ok.equal(t.k.modo, 'tudo'); t.encosta(); ok.equal(t.k.modo, 'pc'); ok.equal(t.pc.at(-1), 'volta 0.5'); t.fim(); });
test('desligar com o mouse lá vale na hora, sem reposicionar', () => { const t = monta(true); t.k.ouve('borda 0.5'); t.k.ajusta({ ...t.c, ligada: false }, true); ok.equal(t.foi.at(-1), 'e fica 0'); t.encosta(); ok.equal(t.k.modo, 'tudo'); t.k.volta(); ok.equal(t.k.modo, 'pc'); t.fim(); });
test('borda desligada: ligação caiu, caixinha calada ou removida devolvem o mouse', async () => {
  let t = monta(false); t.k.ouve('atalho mouse'); t.cai(); ok.equal(t.k.modo, 'pc'); ok.equal(t.pc.at(-1), 'modo pc'); t.fim();
  t = monta(false); t.k.ouve('atalho mouse'); t.k.ajusta(t.c, false); ok.equal(t.k.modo, 'pc'); t.fim();
  t = monta(false); t.k.ouve('atalho mouse'); t.k.ouve('solto app'); ok.equal(t.k.modo, 'pc'); t.fim();
});
test('trocar para só teclado e voltar ao mouse continua sem borda', () => { const t = monta(false); t.k.ouve('atalho mouse'); t.k.ouve('atalho teclado'); ok.equal(t.k.modo, 'teclado'); t.k.ouve('atalho mouse'); t.encosta(); ok.equal(t.k.modo, 'tudo'); t.fim(); });
