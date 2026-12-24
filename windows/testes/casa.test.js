// A casa vinda da caixinha: lista, avisos de mudança, comandos, queda e volta; e o fim da frase no microfone
const test = require('node:test'), assert = require('node:assert'), { HA } = require('../src/ha'), { Fala } = require('../src/fala'), casa = require('../src/casa');
const luz = (nome, s, a = {}) => ({ nome, area: 'Sala', s, a, lc: 0 }), espera = async (f) => { for (let i = 0; i < 200 && !f(); i++) await new Promise((ok) => setTimeout(ok, 5)); assert.ok(f()); };
function falsa() { // segura a resposta como a caixinha
  const c = { pedidos: [], v: 1, itens: { 'light.spot': luz('Spot', 'off') }, fora: false, solta: null, fonte: 'tuya',
    pede(m, r, o) { if (m === 'POST') { c.pedidos.push(o.dados); return Promise.resolve({ ok: true }); } const v = new URL('http://x' + r).searchParams.get('v');
      return new Promise((ok, erro) => { const vai = () => { c.solta = null; c.fora ? erro(new Error('Sem conexão com a caixinha')) : ok(JSON.parse(JSON.stringify(c.fonte === 'tuya' ? { fonte: 'tuya', ok: true, erro: '', v: c.v, itens: c.itens } : { fonte: 'ha', v: 0 }))); }; if (String(c.v) !== v || c.fora) setImmediate(vai); else c.solta = vai; }); },
    muda(f) { f(); c.v++; if (c.solta) c.solta(); } };
  return c;
}
test('lista, muda, comanda, cai e volta', async () => {
  const c = falsa(), ha = new HA(), trocas = [], cheias = []; ha.on('trocou', (...t) => trocas.push(t)); ha.on('entidades', (i) => cheias.push(i)); ha.liga({ cx: c });
  await espera(() => ha.estado === 'conectado'); assert.equal(ha.via, 'caixinha'); assert.equal(ha.nome('light.spot'), 'Spot'); assert.equal(ha.area.get('light.spot'), 'Sala');
  await espera(() => c.solta); c.muda(() => { c.itens['light.spot'].s = 'on'; }); await espera(() => trocas.length === 1); assert.deepEqual(trocas[0], ['light.spot', 'off', 'on']);
  await espera(() => c.solta); c.muda(() => { c.itens['light.spot'].nome = 'Balcão'; }); await espera(() => ha.nome('light.spot') === 'Balcão'); assert.equal(cheias.at(-1), null);
  const t = casa.toque('light.spot', ha.st.get('light.spot')); await ha.servico(t[0], t[1], 'light.spot'); const v = { a: { supported_color_modes: ['color_temp', 'hs'], min_color_temp_kelvin: 2700, max_color_temp_kelvin: 6500 } };
  for (const x of [{ pct: 40 }, { tom: 0.25 }, { cor: '#448aff' }]) await ha.servico('light', 'turn_on', 'light.spot', casa.mudaLuz(v, x));
  assert.deepEqual(c.pedidos.map(({ id, ...x }) => x), [{ faz: 'toca' }, { brilho: 40 }, { tom: 0.25 }, { cor: '#448aff' }]);
  await espera(() => c.solta); c.muda(() => { c.fora = true; }); await espera(() => ha.estado === 'caiu'); assert.equal(ha.st.get('light.spot').s, 'unavailable'); c.fora = false; await espera(() => ha.estado === 'conectado').catch(() => {});
  await new Promise((ok) => setTimeout(ok, 1100)); assert.equal(ha.estado, 'conectado'); assert.equal(ha.st.get('light.spot').s, 'on');
  await espera(() => c.solta); c.muda(() => { c.fonte = 'ha'; }); await espera(() => ha.estado === 'caiu'); ha.desliga(); assert.equal(ha.st.size, 0);
});
test('na caixinha o nome muda lá, e o que era só daqui não vale', async () => {
  const c = falsa(), ha = new HA(); ha.regras = { curto: true, meus: { 'light.spot': 'Apelido velho' } }; ha.liga({ cx: c }); await espera(() => ha.estado === 'conectado');
  assert.equal(ha.nome('light.spot'), 'Spot'); await ha.renomeia('light.spot', 'Balcão'); assert.deepEqual(c.pedidos.at(-1), { id: 'light.spot', nome: 'Balcão' }); assert.equal(ha.nome('light.spot'), 'Balcão'); assert.equal(ha.longo('light.spot'), 'Balcão');
  c.pede = () => Promise.reject(new Error('Sem conexão com a caixinha')); await assert.rejects(ha.renomeia('light.spot', 'Outro'), /Sem conexão/); assert.equal(ha.nome('light.spot'), 'Balcão'); ha.desliga();
  ha.st.set('light.x', { s: 'on', a: { friendly_name: 'Do HA' } }); ha.regras.meus['light.x'] = 'Só daqui'; assert.equal(ha.nome('light.x'), 'Só daqui');
});
test('fim da frase', () => {
  const som = (f) => { const b = Buffer.alloc(2048); for (let i = 0; i < 1024; i++) b.writeInt16LE(Math.round(f * Math.sin(i / 3)), i * 2); return b; };
  const roda = (l) => { let r; const f = new Fala((p) => { r = p; }); for (const [n, x] of l) for (let i = 0; i < n && r === undefined; i++) f.poe(som(x)); return r; };
  assert.ok(roda([[8, 60], [20, 5000], [20, 60]]).length > 28 * 2048); assert.equal(roda([[120, 60]]), null); assert.equal(roda([[8, 60], [20, 5000], [5, 60]]), undefined); // pausa curta não corta
  assert.equal(roda([[120, 900]]), null); // ventilador alto e constante não é fala
  assert.ok(roda([[8, 60], [400, 5000]]).length <= 15100 * 32); // ninguém fala para sempre
});
test('cor e tom de agora', () => {
  const a = { supported_color_modes: ['color_temp', 'hs'], min_color_temp_kelvin: 2700, max_color_temp_kelvin: 6500 }, l = (s, x) => casa.luz('light.q', { s, a: { ...a, ...x } });
  assert.equal(l('on', { color_mode: 'hs', rgb_color: [255, 0, 8] }).cor, '#ff0008'); assert.equal(l('on', { color_mode: 'hs', rgb_color: [255, 0, 8] }).tom, null);
  assert.equal(l('on', { color_mode: 'color_temp', color_temp_kelvin: 4600, rgb_color: [255, 210, 160] }).cor, ''); assert.equal(l('on', { color_mode: 'color_temp', color_temp_kelvin: 4600 }).tom, 0.5); assert.equal(l('off', {}).cor, '');
});
test('as mesmas palavras em todo lugar', () => {
  const t = (id, s, a = {}) => casa.texto(id, { s, a }, 'Spot'); assert.deepEqual([t('light.a', 'on', { brightness: 179 }), t('light.a', 'on'), t('light.a', 'off'), t('switch.a', 'on'), t('switch.a', 'off'), t('light.a', 'unavailable')], ['Acesa · 70%', 'Acesa', 'Apagada', 'Ligada', 'Desligada', 'Fora do ar']);
});
test('câmera do Tuya Local: só controles, e o texto diz o que está ligado', () => {
  const t = (dp, s = 'idle') => casa.texto('camera.r2', { s, a: { cam: { opcoes: [{ dp: '138', v: dp === '138' }, { dp: '159', v: dp === '159' }, { dp: '105', v: dp === '105' }] } } }, 'Câmera');
  assert.deepEqual([t(''), t('138'), t('159'), t('105'), t('', 'unavailable')], ['Pronta', 'Holofote ligado', 'Sirene ligada', 'Modo privado', 'Fora do ar']); assert.equal(casa.toque('camera.r2', { s: 'idle', a: {} }), null);
});
