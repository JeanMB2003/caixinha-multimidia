// Lista única de links. Quem manda é a caixinha; aqui fica a última cópia (config.links) e o que ela tinha quando a cópia foi feita (config.linksCx).
// A diferença entre as duas é o que a pessoa mudou neste PC, com ou sem conexão, e é só isso que vai para lá.
const mesmo = (u) => { try { const x = new URL(u); return x.protocol + '//' + x.host + (x.pathname === '/' ? '' : x.pathname) + x.search + x.hash; } catch { return String(u); } };
const CAMPOS = ['nome', 'url', 'grupo', 'glifo', 'cor'], igual = (a, b) => (a || '') === (b || '');
// quem guarda pela tela não sabe o id: o mesmo endereço é o mesmo link
function arruma(l) {
  const r = []; for (const x of l) { const i = x.id ? -1 : r.findIndex((y) => mesmo(y.url) === mesmo(x.url)); if (i < 0) r.push(x); else r[i] = { ...r[i], ...x, url: r[i].url }; } return r;
}
// o que mudou de "antes" para "agora", em pedidos para a caixinha. Link que só existe aqui não tem id: vale o endereço
function diferenca(antes, agora) {
  const falta = [...antes], ops = [], novos = [], limpa = (x, k) => Object.fromEntries(k.map((c) => [c, x[c] || ''])), par = (x, f) => { const i = falta.findIndex(f); return i < 0 ? null : falta.splice(i, 1)[0]; };
  const compara = (x, b, campos) => { const m = campos.filter((k) => k in x && !igual(x[k], b[k])); if (m.length) ops.push({ op: 'salvar', ...(b.id ? { id: b.id } : { url: b.url }), ...limpa(x, m) }); };
  for (const x of agora) { const b = x.id && par(x, (y) => y.id === x.id); if (b) compara(x, b, CAMPOS); else novos.push(x); }
  for (const x of novos) { const b = par(x, (y) => mesmo(y.url) === mesmo(x.url)); if (b) compara(x, b, CAMPOS.filter((k) => k !== 'url')); else if (!x.recusado) ops.push({ op: 'salvar', ...limpa(x, CAMPOS.filter((k) => x[k])) }); }
  return [...falta.map((x) => ({ op: 'tirar', ...(x.id ? { id: x.id } : { url: x.url }) })), ...ops];
}
function aplica(l, ops) {
  for (const { op, ...d } of ops) {
    if (op === 'tirar') l = l.filter((x) => (d.id ? x.id !== d.id : mesmo(x.url) !== mesmo(d.url))); else if (d.id) l = l.map((x) => (x.id === d.id ? { ...x, ...d } : x)); else l = arruma([...l, d]);
  }
  return l;
}
class Links {
  constructor(cx, cfg, aoMudar) { this.cx = cx; this.cfg = cfg; this.aoMudar = aoMudar; this.em = 0; }
  aqui() { return this.cfg().d.links; }
  par() { const c = this.cfg().d; return !c.semCaixinha && c.caixinha && this.cx.estado === 'conectada' ? String(c.caixinha.id || c.caixinha.host) : ''; }
  // "Este PC tem uma caixinha" desligado: nada passa e nada fica guardado para depois. Ao religar, só junta de novo
  para() { const c = this.cfg().d; if ((c.semCaixinha || !c.caixinha) && c.linksCx && !c.linksCx.parado) this.cfg().muda({ linksCx: { ...c.linksCx, parado: true } }); }
  // de tempos em tempos, com o app à vista mais vezes
  olha(agora) { this.para(); if (agora || Date.now() - this.em > (this.cx.olhando ? 4000 : 60000)) return this.acerta(); }
  async acerta() {
    if (this.indo) { this.deNovo = true; return; } if (!this.par()) return; this.indo = true; this.em = Date.now();
    let n = 0; try { do { this.deNovo = false; await this.umaVez(this.par()); } while (this.deNovo && this.par() && ++n < 5); } catch { /* sem conexão: fica para a próxima */ } finally { this.indo = false; }
  }
  async umaVez(id) {
    let r; const pede = (d) => this.cx.pede(d ? 'POST' : 'GET', '/pc/links', { dados: d, ms: 12000 });
    try { r = await pede(); } catch (e) { if (e.codigo === 404) return; throw e; } if (r.v !== 2 || !Array.isArray(r.links)) return; // caixinha antiga: cada um com a sua lista, como antes
    const vi = this.aqui(), s = this.cfg().d.linksCx, recusados = vi.filter((x) => x.recusado);
    if (!s || s.id !== id || s.parado) { // primeira vez com esta caixinha, ou religou: junta os daqui, uma vez só. O que ela já teve e não tem mais foi apagado lá: não volta
      const teve = new Map(s && s.id === id ? s.base.map((x) => [x.id, x.url]) : []), vao = vi.filter((x) => !x.id || teve.get(x.id) !== x.url), meus = vao.map(({ nome, url, grupo }) => ({ nome, url, ...(grupo ? { grupo } : {}) })); if (meus.length) r = await pede({ op: 'juntar', links: meus });
      const la = new Set(r.links.map((x) => mesmo(x.url))); recusados.length = 0; recusados.push(...vao.filter((x) => !la.has(mesmo(x.url))));
    } else for (const o of diferenca(s.base, vi)) {
      if (this.par() !== id) return;
      try { r = await pede(o); } catch (e) { if (!e.codigo || e.codigo >= 500 || e.codigo === 401 || /não conseguiu/.test(e.message)) throw e; const x = o.url && vi.find((y) => y.url === o.url); if (x && !o.id) recusados.push(x); } // ela não aceita esse: continua só neste PC
    }
    if (this.par() !== id) return; if (!!(this.cfg().d.linksCx || {}).parado !== !!(s && s.parado)) { this.deNovo = true; return; } const base = r.links, depois = diferenca(vi, this.aqui()); // o que a pessoa mexeu enquanto a caixinha respondia
    const la = new Set(base.map((x) => mesmo(x.url))), so = recusados.filter((x) => !la.has(mesmo(x.url))).map((x) => ({ nome: x.nome, url: x.url, grupo: x.grupo || '', recusado: true }));
    const links = aplica([...base, ...so], depois), novo = JSON.stringify([links, { id, base }]) !== JSON.stringify([this.aqui(), s]); if (depois.length) this.deNovo = true;
    if (novo) { this.cfg().muda({ links, linksCx: { id, base } }); this.aoMudar(); }
  }
}
module.exports = { Links, arruma, diferenca, aplica, mesmo };
