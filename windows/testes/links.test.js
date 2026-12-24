const test = require('node:test'), assert = require('node:assert/strict'), { Links, mesmo } = require('../src/links');
// caixinha de mentira com o contrato de /pc/links
function monta({ la = [], aqui = [], v = 2, linksCx = null } = {}) {
  let n = 0; const t = { la: la.map((x) => ({ glifo: 'public', cor: '', grupo: '', ...x })), pedidos: [], rede: true, avisos: 0, v };
  const acha = (d) => t.la.find((x) => x.id === d.id) || (d.url && t.la.find((x) => mesmo(x.url) === mesmo(d.url))), novo = (d) => t.la.push({ glifo: 'public', cor: '', grupo: '', ...d, id: 'n' + ++n });
  const cx = { estado: 'conectada', olhando: true, pede: async (m, _r, { dados: d }) => {
    if (t.antes) { const f = t.antes; t.antes = null; f(); } await null; if (!t.rede) throw Object.assign(new Error('Sem conexão'), { rede: true }); if (t.v === 404) throw Object.assign(new Error('?'), { codigo: 404 });
    if (d) t.pedidos.push(d); if (d && /proibido/.test(d.url)) throw Object.assign(new Error('Endereço inválido'), { codigo: 409 });
    if (d && d.op === 'salvar') { const x = acha(d); const { op, id, ...r } = d; if (x) { if (!id) delete r.url; Object.assign(x, r); } else novo(r); } if (d && d.op === 'tirar') t.la = t.la.filter((x) => x.id !== d.id);
    if (d && d.op === 'juntar') for (const x of d.links) if (!/proibido/.test(x.url) && !acha({ url: x.url })) novo(x);
    return JSON.parse(JSON.stringify({ links: t.la, ...(t.v === 2 ? { v: 2 } : {}) })); } };
  const cfg = { d: { links: aqui, linksCx, semCaixinha: false, caixinha: { id: 'c1' } }, muda(x) { this.d = JSON.parse(JSON.stringify({ ...this.d, ...x })); } };
  t.cfg = cfg; t.cx = cx; t.l = new Links(cx, () => cfg, () => { t.avisos++; }); t.nomes = () => cfg.d.links.map((x) => x.nome); t.deLa = () => t.la.map((x) => x.nome); return t;
}
const L = (nome, url = `https://${nome.toLowerCase()}.com/`, x = {}) => ({ nome, url, grupo: '', ...x });

test('primeira vez junta sem repetir, e só uma vez', async () => {
  const t = monta({ la: [{ id: 'a', nome: 'Um', url: 'https://um.com' }], aqui: [L('Meu um', 'https://um.com/'), L('Dois', undefined, { grupo: 'Casa' })] }); await t.l.acerta();
  assert.deepEqual(t.nomes(), ['Um', 'Dois']); assert.equal(t.cfg.d.links[1].grupo, 'Casa'); assert.ok(t.cfg.d.links.every((x) => x.id));
  t.la = t.la.filter((x) => x.nome !== 'Dois'); await t.l.acerta(); assert.deepEqual(t.nomes(), ['Um']); await t.l.acerta(); assert.deepEqual(t.deLa(), ['Um']); assert.equal(t.pedidos.length, 1); // apagado lá não volta
});
test('muda, cria e apaga daqui; o que não mexeu não vai', async () => {
  const t = monta({ la: [{ id: 'a', nome: 'Um', url: 'https://um.com', glifo: 'forum', cor: '#E62117' }, { id: 'b', nome: 'Dois', url: 'https://dois.com' }] }); await t.l.acerta(); assert.equal(t.pedidos.length, 0);
  t.cfg.muda({ links: [{ nome: 'Um novo', url: 'https://um.com/' }, L('Três', 'https://tres.com/')] }); await t.l.acerta(); // a tela não sabe ids
  assert.deepEqual(t.pedidos.map((p) => p.op), ['tirar', 'salvar', 'salvar']); assert.deepEqual(t.pedidos[1], { op: 'salvar', id: 'a', nome: 'Um novo' }); assert.equal(t.la[0].glifo, 'forum'); assert.deepEqual(t.deLa(), ['Um novo', 'Três']); assert.deepEqual(t.cfg.d.links, t.la);
});
test('sem conexão guarda e manda depois, sem apagar o que chegou lá', async () => {
  const t = monta({ la: [{ id: 'a', nome: 'Um', url: 'https://um.com' }, { id: 'b', nome: 'Dois', url: 'https://dois.com' }] }); await t.l.acerta(); t.rede = false;
  t.cfg.muda({ links: [t.cfg.d.links[1], L('Offline')] }); await t.l.acerta(); assert.deepEqual(t.nomes(), ['Dois', 'Offline']);
  t.la.push({ id: 'z', nome: 'Da web', url: 'https://web.com', glifo: '', cor: '', grupo: '' }); t.rede = true; await t.l.acerta(); assert.deepEqual(t.nomes(), ['Dois', 'Da web', 'Offline']); assert.deepEqual(t.deLa(), t.nomes());
});
test('a rede cai no meio dos pedidos: repete sem duplicar', async () => {
  const t = monta(); await t.l.acerta(); t.cfg.muda({ links: [L('A'), L('B')] }); const p = t.cx.pede; let k = 0; t.cx.pede = (...a) => (++k === 3 ? Promise.reject(Object.assign(new Error('x'), { rede: true })) : p(...a));
  await t.l.acerta(); assert.deepEqual(t.nomes(), ['A', 'B']); await t.l.acerta(); assert.deepEqual(t.deLa(), ['A', 'B']); assert.deepEqual(t.nomes(), ['A', 'B']);
});
test('mexer enquanto a caixinha responde não se perde', async () => {
  const t = monta({ la: [{ id: 'a', nome: 'Um', url: 'https://um.com' }], aqui: [L('Dois'), L('Três', 'https://tres.com/')] }); t.antes = () => {}; const p = t.cx.pede; let k = 0;
  t.cx.pede = async (...a) => { const r = await p(...a); if (++k === 2) t.cfg.muda({ links: [L('Dois'), L('Quatro')] }); return r; }; // no meio do juntar: apagou o Três e criou o Quatro
  await t.l.acerta(); assert.deepEqual(t.nomes(), ['Um', 'Dois', 'Quatro']); assert.deepEqual(t.deLa(), ['Um', 'Dois', 'Quatro']);
});
test('caixinha antiga, sem caixinha e endereço que ela recusa', async () => {
  for (const v of [1, 404]) { const t = monta({ v, la: [{ id: 'a', nome: 'Lá', url: 'https://la.com' }], aqui: [L('Meu')] }); await t.l.acerta(); assert.deepEqual(t.nomes(), ['Meu']); assert.equal(t.cfg.d.linksCx, null); assert.equal(t.pedidos.length, 0); t.v = 2; await t.l.acerta(); assert.deepEqual(t.nomes(), ['Lá', 'Meu']); }
  const s = monta({ aqui: [L('Meu')] }); s.cfg.d.semCaixinha = true; await s.l.acerta(); assert.equal(s.pedidos.length, 0);
  const r = monta({ aqui: [L('Ruim', 'https://proibido.com/'), L('Bom')] }); await r.l.acerta(); assert.deepEqual(r.nomes(), ['Bom', 'Ruim']); const n = r.pedidos.length; await r.l.acerta(); assert.equal(r.pedidos.length, n); assert.deepEqual(r.nomes(), ['Bom', 'Ruim']);
  r.cfg.muda({ links: [...r.cfg.d.links, L('Outro ruim', 'https://proibido.com/2')] }); await r.l.acerta(); assert.deepEqual(r.nomes(), ['Bom', 'Ruim', 'Outro ruim']);
});
test('nada mudou: não grava nem redesenha', async () => { const t = monta({ la: [{ id: 'a', nome: 'Um', url: 'https://um.com' }] }); await t.l.acerta(); const n = t.avisos; await t.l.acerta(); assert.equal(t.avisos, n); });
test('opção da caixinha desligada: nada passa, nada fica guardado, e religar só junta', async () => {
  const t = monta({ la: ['Um', 'Dois', 'Três', 'Quatro'].map((n, i) => ({ id: 'i' + i, nome: n, url: `https://x${i}.com` })) }); await t.l.acerta(); const troca = (sem) => { t.cfg.muda({ semCaixinha: sem }); t.l.para(); };
  t.la = t.la.filter((x) => x.nome !== 'Quatro'); troca(true); assert.deepEqual(t.nomes(), ['Um', 'Dois', 'Três', 'Quatro']); // apagado lá antes de este PC ficar sabendo
  t.cfg.muda({ links: [...t.cfg.d.links.filter((x) => x.nome !== 'Dois').map((x) => (x.nome === 'Um' ? { ...x, nome: 'Um só aqui' } : x)), L('Novo daqui')] }); await t.l.olha(true); await t.l.acerta();
  assert.equal(t.pedidos.length, 0); assert.deepEqual(t.deLa(), ['Um', 'Dois', 'Três']); assert.deepEqual(t.nomes(), ['Um só aqui', 'Três', 'Quatro', 'Novo daqui']);
  troca(false); await t.l.acerta(); assert.deepEqual(t.pedidos.map((p) => p.op), ['juntar']); assert.deepEqual(t.pedidos[0].links.map((x) => x.nome), ['Novo daqui']); assert.deepEqual(t.deLa(), ['Um', 'Dois', 'Três', 'Novo daqui']); assert.deepEqual(t.nomes(), t.deLa());
  t.la = t.la.filter((x) => x.nome !== 'Novo daqui'); await t.l.acerta(); await t.l.acerta(); assert.equal(t.pedidos.length, 1); assert.deepEqual(t.nomes(), ['Um', 'Dois', 'Três']); // juntou uma vez só
});
test('desligar no meio dos pedidos para na hora, e mudança que esperava conexão não vai depois', async () => {
  const t = monta({ la: [{ id: 'a', nome: 'Um', url: 'https://um.com' }, { id: 'b', nome: 'Dois', url: 'https://dois.com' }] }); await t.l.acerta(); t.cfg.muda({ links: [] }); const p = t.cx.pede; let k = 0;
  t.cx.pede = async (...a) => { const r = await p(...a); if (++k === 2) { t.cfg.muda({ semCaixinha: true }); t.l.para(); } return r; }; await t.l.acerta(); assert.deepEqual(t.deLa(), ['Dois']); assert.deepEqual(t.nomes(), []);
  t.cfg.muda({ semCaixinha: false }); await t.l.acerta(); assert.deepEqual(t.deLa(), ['Dois']); assert.deepEqual(t.nomes(), ['Dois']);
});
