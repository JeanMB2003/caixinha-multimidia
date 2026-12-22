// As cores da caixinha 2.0 (papel/mistura.py): uma mistura tem o fundo de uma cor e o destaque de outra. Usado pelas telas e pelo processo principal.
// b, bs = matiz e força do fundo; a, as, al = matiz, força e luz do destaque; n = nome
const MATIZ = { Mystery: 261, Berry: 344, Bubbly: 21, Dreamy: 175, Fizzy: 210, Hazy: 229, Misty: 196, Peachy: 18, Shimmery: 162, Spacey: 217, Stormy: 227, Swirly: 356 };
const NOMES_COR = ['vermelho', 'laranja', 'amarelo', 'verde-limão', 'verde', 'verde-água', 'ciano', 'azul', 'azul-escuro', 'roxo', 'magenta', 'rosa'], nomeCor = (h) => NOMES_COR[Math.round(h / 30) % 12];
// a mistura de quem só diz um matiz
const deMatiz = (h) => (h === 'cinza' ? { b: 0, a: 0, bs: 0, as: 0, al: 82, n: 'Cinza' } : h === 222 ? { b: 222, a: 201, bs: 60, as: 90, al: 71, n: 'Azul' } : { b: h, a: (h + 339) % 360, bs: 42, as: 90, al: 79, n: 'A do papel' });
function hexa(h, s, l) { s = Math.min(100, s) / 100; l /= 100; const a = s * Math.min(l, 1 - l), f = (n) => { const k = (n + h / 30) % 12; return Math.round(255 * (l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1)))).toString(16).padStart(2, '0'); }; return '#' + f(0) + f(8) + f(4); }
const tons = ({ b, a, bs, as, al }) => ({ realce: hexa(a, as, al), sobre: hexa(a, Math.min(as, 60), 13), painel: hexa(b, bs, 14.5), barra: hexa(b, bs + (bs ? 5 : 0), 11), cartao: hexa(b, bs, 18), forte: hexa(a, Math.min(as, 62), 50) });
// as cores que mais aparecem, misturadas entre si. topo = matizes, do que mais aparece para o que menos (até 4)
function combina(topo, primeira) {
  const out = primeira ? [{ ...primeira, auto: true }] : [], poe = (b, a, bs, as, al, n) => { n = n[0].toUpperCase() + n.slice(1); if (out.length < 12 && !out.some((q) => q.n === n)) out.push({ b: Math.round(b), a: Math.round(a), bs, as, al, n }); };
  if (!topo.length) { for (const [l, n] of [[82, 'cinza claro'], [68, 'cinza'], [92, 'quase branco']]) poe(0, 0, 0, 0, l, n); return out; }
  poe(topo[0], topo[0], 42, 90, 79, nomeCor(topo[0]));
  for (let s = 1; s < topo.length * 2 - 1; s++) for (let i = 0; i <= s; i++) { const j = s - i; if (i !== j && i < topo.length && j < topo.length) poe(topo[i], topo[j], 40, 88, 77, nomeCor(topo[i]) + ' com ' + nomeCor(topo[j])); }
  for (const t of topo.slice(1)) poe(t, t, 42, 90, 78, nomeCor(t));
  for (const [bs, as, al, fim] of [[14, 42, 82, ' suave'], [60, 96, 70, ' forte'], [7, 88, 78, ' em fundo neutro'], [48, 55, 90, ' bem claro'], [30, 68, 66, ' fechado']]) for (const t of topo) poe(t, t, bs, as, al, nomeCor(t) + fim);
  return out;
}
// p = pontos da imagem (RGBA), pequena
function coresDe(p) {
  const h = Array.from({ length: 36 }, () => [0, 0, 0]);
  for (let k = 0; k < p.length; k += 4) { const r = p[k] / 255, g = p[k + 1] / 255, b = p[k + 2] / 255, M = Math.max(r, g, b), d = M - Math.min(r, g, b); if (d < 0.06) continue; const m = (M === r ? ((g - b) / d + 6) % 6 : M === g ? (b - r) / d + 2 : (r - g) / d + 4) * 60, q = h[Math.floor(m / 10) % 36], x = m * Math.PI / 180; q[0] += d; q[1] += d * Math.sin(x); q[2] += d * Math.cos(x); }
  const viz = (i, j) => h[(i + 35) % 36][j] + h[i][j] + h[(i + 1) % 36][j], peso = h.map((_, i) => viz(i, 0)), max = Math.max(...peso), topo = [];
  for (const i of [...peso.keys()].sort((a, b) => peso[b] - peso[a])) { if (peso[i] <= 0 || peso[i] < max * 0.05 || topo.length > 3) break; const m = (Math.atan2(viz(i, 1), viz(i, 2)) * 180 / Math.PI + 360) % 360; if (topo.every((t) => Math.min(Math.abs(t - m), 360 - Math.abs(t - m)) > 18)) topo.push(m); }
  return topo;
}
if (typeof module !== 'undefined') module.exports = { MATIZ, deMatiz, tons, combina, coresDe };
