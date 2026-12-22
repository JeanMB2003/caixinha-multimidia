// Nomes dados aos aparelhos: os mesmos aqui e na caixinha. O que muda aqui vai para lá; o que muda lá vem para cá.
// config.nomes.meus = os nomes; nomesFalta = o que ainda não chegou na caixinha (ela estava fora do ar); nomesCx = já juntou uma vez
const curto = (n) => String(n || '').trim().replace(/\s+/g, ' ').slice(0, 40);
// dela: o que a caixinha tem agora. Devolve { meus, manda: [[id, nome]] }
function junta(cfg, dela) {
  const meus = { ...cfg.nomes.meus }, falta = { ...(cfg.nomesFalta || {}) };
  if (!cfg.nomesCx) for (const k in meus) if (!(k in dela) && !(k in falta)) falta[k] = curto(meus[k]);
  const r = { ...dela }; for (const k in falta) if (falta[k]) r[k] = falta[k]; else delete r[k];
  return { meus: r, manda: Object.entries(falta) };
}
const iguais = (a, b) => { const k = Object.keys(a); return k.length === Object.keys(b).length && k.every((x) => a[x] === b[x]); };
module.exports = { junta, iguais, curto };
