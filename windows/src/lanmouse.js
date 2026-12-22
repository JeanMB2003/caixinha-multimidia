// Lan Mouse já instalado neste PC: acha, traz o lado configurado e fecha (só quando a pessoa manda importar)
const { execFile } = require('node:child_process'), fs = require('node:fs'), path = require('node:path');
const roda = (exe, a) => new Promise((ok) => execFile(exe, a, { windowsHide: true, encoding: 'utf8' }, (_e, t) => ok(t || '')));
const LADO = { right: 'direita', left: 'esquerda', top: 'cima', bottom: 'baixo' };
async function abertos() { const t = await roda('tasklist.exe', ['/fo', 'csv', '/nh']); return ['LanMouseTray.exe', 'lan-mouse.exe'].filter((n) => t.toLowerCase().includes(`"${n.toLowerCase()}"`)); }
async function acha() {
  const l = await abertos(); if (!l.length) return null; let lado = '';
  try { const m = /^\s*position\s*=\s*"(\w+)"/m.exec(fs.readFileSync(path.join(process.env.LOCALAPPDATA || '', 'lan-mouse', 'config.toml'), 'utf8')); lado = LADO[m && m[1]] || ''; } catch { /* sem configuração */ }
  return { lado, programas: l };
}
async function fecha() { for (const n of await abertos()) await roda('taskkill.exe', ['/f', '/im', n]); } // a bandeja primeiro: ela reabre o outro
module.exports = { acha, fecha };
