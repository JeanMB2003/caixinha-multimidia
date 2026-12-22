// Papéis de parede do ChromeOS (Google): não vêm com o app. Na primeira vez ele baixa cada um e guarda em tamanho pequeno.
const fs = require('node:fs'), path = require('node:path'), { nativeImage } = require('electron');
const NOMES = Object.keys(require('../ui/cor').MATIZ), PASTA = path.join(__dirname, '..', 'ui', 'papeis'), DE = 'https://raw.githubusercontent.com/pacman2108/wallpapers-chromeos/master/Colors/', L = 360;
async function traz(n) {
  const r = await fetch(DE + n + '.jpg', { signal: AbortSignal.timeout(40000) }); if (!r.ok) throw new Error('não veio'); const i = nativeImage.createFromBuffer(Buffer.from(await r.arrayBuffer())), t = i.getSize(); if (!t.width) throw new Error('não abriu');
  const z = L / Math.min(t.width, t.height), p = i.resize({ width: Math.round(t.width * z), height: Math.round(t.height * z), quality: 'best' }), q = p.getSize();
  fs.writeFileSync(path.join(PASTA, n + '.jpg'), p.crop({ x: Math.floor((q.width - L) / 2), y: Math.floor((q.height - L) / 2), width: L, height: L }).toJPEG(86));
}
// chegou: chamada quando algum papel novo ficou pronto
async function completa(chegou) {
  const falta = NOMES.filter((n) => !fs.existsSync(path.join(PASTA, n + '.jpg'))); if (!falta.length) return 0; let veio = 0;
  try { fs.mkdirSync(PASTA, { recursive: true }); } catch { return 0; } // pasta protegida: fica a cor lisa
  for (const n of falta) try { await traz(n); veio++; } catch { /* tenta de novo na próxima vez que abrir */ }
  if (veio) chegou(); return veio;
}
module.exports = { completa };
