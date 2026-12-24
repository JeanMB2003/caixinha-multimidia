// Desenha um código QR (modo de bytes, correção média) sem mandar o texto para lugar nenhum. qrCode(texto) devolve o desenho pronto
const QR_COR = [0, 10, 16, 26, 18, 24, 16, 18, 22, 22, 26, 30, 22, 22, 24, 24, 28, 28, 26, 26, 26, 26, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28]; // bytes de correção por bloco, por versão
const QR_BLO = [0, 1, 1, 1, 2, 2, 4, 4, 4, 5, 5, 5, 8, 9, 9, 10, 10, 11, 13, 14, 16, 17, 17, 18, 20, 21, 23, 25, 26, 28, 29, 31, 33, 35, 37, 38, 40, 43, 45, 47, 49]; // blocos por versão
const qrMul = (a, b) => { let r = 0; for (let i = 7; i >= 0; i--) { r = (r << 1) ^ ((r >>> 7) * 0x11d); if ((b >>> i) & 1) r ^= a; } return r; };
const qrAlinha = (v) => { if (v === 1) return []; const n = Math.floor(v / 7) + 2, p = v === 32 ? 26 : Math.ceil((v * 4 + 4) / (n * 2 - 2)) * 2, r = [6]; for (let x = v * 4 + 10; r.length < n; x -= p) r.splice(1, 0, x); return r; };
const qrCabe = (v) => { let r = (16 * v + 128) * v + 64; if (v > 1) { const n = Math.floor(v / 7) + 2; r -= (25 * n - 10) * n - 55; if (v > 6) r -= 36; } return r; }; // módulos livres para dados
function qrBytes(texto) {
  const b = [...new TextEncoder().encode(texto)]; let v = 1, cabe; const tam = () => (v < 10 ? 8 : 16);
  for (; v <= 40; v++) { cabe = Math.floor(qrCabe(v) / 8) - QR_COR[v] * QR_BLO[v]; if (4 + tam() + b.length * 8 <= cabe * 8) break; } if (v > 40) throw new Error('Texto grande demais para um QR');
  const bits = [], poe = (x, n) => { for (let i = n - 1; i >= 0; i--) bits.push((x >>> i) & 1); }; poe(4, 4); poe(b.length, tam()); b.forEach((x) => poe(x, 8)); poe(0, Math.min(4, cabe * 8 - bits.length)); poe(0, (8 - (bits.length % 8)) % 8);
  const d = []; for (let i = 0; i < bits.length; i += 8) d.push(parseInt(bits.slice(i, i + 8).join(''), 2)); for (let x = 0xec; d.length < cabe; x ^= 0xec ^ 0x11) d.push(x);
  // correção de erros de cada bloco, e tudo intercalado
  const g = QR_COR[v], div = new Array(g - 1).fill(0).concat(1); let r = 1; for (let i = 0; i < g; i++) { for (let j = 0; j < g; j++) { div[j] = qrMul(div[j], r); if (j + 1 < g) div[j] ^= div[j + 1]; } r = qrMul(r, 2); }
  const n = QR_BLO[v], todos = Math.floor(qrCabe(v) / 8), curtos = n - (todos % n), lado = Math.floor(todos / n), blocos = [];
  for (let i = 0, k = 0; i < n; i++) { const x = d.slice(k, k + lado - g + (i < curtos ? 0 : 1)); k += x.length; const e = new Array(g).fill(0); for (const y of x) { const f = y ^ e.shift(); e.push(0); div.forEach((c, j) => { e[j] ^= qrMul(c, f); }); } blocos.push([x, e]); }
  const s = []; for (let i = 0; i <= lado - g; i++) for (const [x] of blocos) if (i < x.length) s.push(x[i]); for (let i = 0; i < g; i++) for (const [, e] of blocos) s.push(e[i]); return { v, s };
}
// a grade: true é preto
function qrGrade(texto) {
  const { v, s } = qrBytes(texto), n = v * 4 + 17, m = Array.from({ length: n }, () => new Array(n).fill(false)), fixo = Array.from({ length: n }, () => new Array(n).fill(false)), poe = (x, y, k) => { if (x >= 0 && y >= 0 && x < n && y < n) { m[y][x] = !!k; fixo[y][x] = true; } };
  for (let i = 0; i < n; i++) { poe(6, i, i % 2 === 0); poe(i, 6, i % 2 === 0); }
  for (const [x, y] of [[3, 3], [n - 4, 3], [3, n - 4]]) for (let a = -4; a <= 4; a++) for (let b = -4; b <= 4; b++) { const d = Math.max(Math.abs(a), Math.abs(b)); poe(x + a, y + b, d !== 2 && d !== 4); }
  const al = qrAlinha(v), u = al.length - 1; al.forEach((x, i) => al.forEach((y, j) => { if ((!i && !j) || (!i && j === u) || (i === u && !j)) return; for (let a = -2; a <= 2; a++) for (let b = -2; b <= 2; b++) poe(x + a, y + b, Math.max(Math.abs(a), Math.abs(b)) !== 1); }));
  const formato = (k) => { let r = k; for (let i = 0; i < 10; i++) r = (r << 1) ^ ((r >>> 9) * 0x537); const b = ((k << 10) | r) ^ 0x5412, t = (i) => (b >>> i) & 1; // correção média = 00
    for (let i = 0; i <= 5; i++) poe(8, i, t(i)); poe(8, 7, t(6)); poe(8, 8, t(7)); poe(7, 8, t(8)); for (let i = 9; i < 15; i++) poe(14 - i, 8, t(i)); for (let i = 0; i < 8; i++) poe(n - 1 - i, 8, t(i)); for (let i = 8; i < 15; i++) poe(8, n - 15 + i, t(i)); poe(8, n - 8, 1); };
  formato(0); if (v > 6) { let r = v; for (let i = 0; i < 12; i++) r = (r << 1) ^ ((r >>> 11) * 0x1f25); const b = (v << 12) | r; for (let i = 0; i < 18; i++) { const x = n - 11 + (i % 3), y = Math.floor(i / 3); poe(x, y, (b >>> i) & 1); poe(y, x, (b >>> i) & 1); } }
  let k = 0; for (let c = n - 1; c >= 1; c -= 2) { if (c === 6) c = 5; for (let i = 0; i < n; i++) for (let j = 0; j < 2; j++) { const x = c - j, y = ((c + 1) & 2) === 0 ? n - 1 - i : i; if (!fixo[y][x] && k < s.length * 8) { m[y][x] = !!((s[k >>> 3] >>> (7 - (k & 7))) & 1); k++; } } }
  // das oito máscaras, a que deixa o desenho mais fácil de ler
  const MASC = [(x, y) => (x + y) % 2, (x, y) => y % 2, (x) => x % 3, (x, y) => (x + y) % 3, (x, y) => (Math.floor(x / 3) + Math.floor(y / 2)) % 2, (x, y) => ((x * y) % 2) + ((x * y) % 3), (x, y) => (((x * y) % 2) + ((x * y) % 3)) % 2, (x, y) => (((x + y) % 2) + ((x * y) % 3)) % 2];
  const vira = (f) => { for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (!fixo[y][x] && f(x, y) === 0) m[y][x] = !m[y][x]; };
  const nota1 = () => { let p = 0, pretos = 0; const linha = (f) => { for (let a = 0; a < n; a++) { let t = 0, cor = null, h = ''; for (let b = 0; b < n; b++) { const c = f(a, b); h += c ? 1 : 0; if (c === cor) { t++; if (t === 5) p += 3; else if (t > 5) p++; } else { cor = c; t = 1; } } for (let i = h.indexOf('1011101'); i >= 0; i = h.indexOf('1011101', i + 1)) if (h.slice(Math.max(0, i - 4), i) === '0000' || h.slice(i + 7, i + 11) === '0000') p += 40; } }; linha((a, b) => m[a][b]); linha((a, b) => m[b][a]);
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { if (m[y][x]) pretos++; if (x < n - 1 && y < n - 1 && m[y][x] === m[y][x + 1] && m[y][x] === m[y + 1][x] && m[y][x] === m[y + 1][x + 1]) p += 3; } return p + Math.floor(Math.abs(pretos * 20 - n * n * 10) / (n * n)) * 10; };
  let melhor = 0, menor = Infinity; MASC.forEach((f, i) => { vira(f); formato(i); const p = nota1(); if (p < menor) { menor = p; melhor = i; } vira(f); }); vira(MASC[melhor]); formato(melhor); return m;
}
function qrCode(texto) { // sempre preto no branco, com a margem que o leitor pede
  const g = qrGrade(texto), n = g.length + 8, k = 8, c = document.createElement('canvas'); c.width = c.height = n * k; const p = c.getContext('2d'); p.fillStyle = '#fff'; p.fillRect(0, 0, n * k, n * k); p.fillStyle = '#000';
  g.forEach((l, y) => l.forEach((x, i) => { if (x) p.fillRect((i + 4) * k, (y + 4) * k, k, k); })); c.className = 'qrc'; c.setAttribute('role', 'img'); c.setAttribute('aria-label', 'Código QR para escanear com o celular'); return c;
}
if (typeof module !== 'undefined') module.exports = { qrGrade };
