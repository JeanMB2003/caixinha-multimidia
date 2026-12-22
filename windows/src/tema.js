// Qual tema vale agora e as cores do Windows deste PC.
const { nativeTheme, nativeImage, systemPreferences } = require('electron'), { execFile } = require('node:child_process'), fs = require('node:fs'), path = require('node:path');
const { MATIZ, deMatiz, tons } = require('../ui/cor');
const PALETA = ['#99ebff', '#4cc2ff', '#0091f8', '#0078d4', '#0067c0', '#003e92', '#001a68'];
const jpeg = (a) => 'data:image/jpeg;base64,' + fs.readFileSync(a).toString('base64');
class Tema {
  constructor(cfg, pasta) { this.cfg = cfg; this.arq = path.join(pasta, 'papel.jpg'); this.arqCx = path.join(pasta, 'papel-caixinha.jpg'); this.paleta = PALETA; }
  // tons claros e escuros da cor de destaque: só o registro tem
  async le() {
    const r = await new Promise((ok) => { execFile('reg.exe', ['query', 'HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Accent', '/v', 'AccentPalette'], { windowsHide: true, timeout: 4000 }, (_e, s) => ok(String(s || ''))); });
    const h = (r.match(/REG_BINARY\s+([0-9A-F]{56,})/i) || [])[1]; if (h) this.paleta = PALETA.map((_, i) => '#' + h.slice(i * 8, i * 8 + 6).toLowerCase()); else { const c = systemPreferences.getAccentColor(); if (c) this.paleta = PALETA.map((x, i) => (i === 3 ? '#' + c.slice(0, 6) : x)); }
    try { const i = nativeImage.createFromPath(path.join(process.env.APPDATA, 'Microsoft', 'Windows', 'Themes', 'TranscodedWallpaper')); this.mica = i.isEmpty() ? '' : i.resize({ width: 24, height: 15, quality: 'best' }).toDataURL(); } catch { this.mica = ''; }
  }
  atual() {
    const t = this.cfg.d.tema, temFoto = fs.existsSync(this.arq); let q = t.qual; if (q === 'foto' && !temFoto) q = 'auto';
    if (q === 'auto') q = this.cfg.d.caixinha && !this.cfg.d.semCaixinha ? 'caixinha' : 'windows';
    const win = { escuro: q === 'escuro' || (q !== 'claro' && nativeTheme.shouldUseDarkColors), paleta: this.paleta, mica: this.mica || '' };
    if (['windows', 'claro', 'escuro'].includes(q)) return { qual: t.qual, fundo: t.fundo, windows: true, win, temFoto };
    const minha = t.mix || (t.destaque === null || t.destaque === undefined ? null : deMatiz(t.destaque)); // a combinação escolhida aqui
    if (q === 'caixinha') { // o mesmo papel e a mesma cor que estão na tela dela
      const p = this.cfg.d.papelCx || { id: 'Mystery', matiz: 261 }, foto = MATIZ[p.id] === undefined && fs.existsSync(this.arqCx);
      return { vivo: { id: p.id, liga: t.vivo !== false && p.vivo !== false, vel: p.vel }, qual: t.qual, fundo: t.fundo, windows: false, win, temFoto, papel: MATIZ[p.id] === undefined ? 'Mystery' : p.id, mix: p.mix || deMatiz(p.matiz), imagem: foto ? jpeg(this.arqCx) : '' };
    }
    return { vivo: { id: q, liga: t.vivo !== false, vel: t.vel }, qual: t.qual, fundo: t.fundo, windows: false, win, temFoto, papel: q, mix: minha || deMatiz(q === 'foto' ? t.matiz : MATIZ[q] ?? 222), imagem: q === 'foto' ? jpeg(this.arq) : '' };
  }
  cores() { const a = this.atual(); return a.windows ? { fundo: a.win.escuro ? '#202020' : '#f3f3f3', simbolo: a.win.escuro ? '#ffffff' : '#1a1a1a' } : { fundo: tons(a.mix).barra, simbolo: '#ffffff' }; }
  guardaFoto(url, matiz) { const m = /^data:image\/jpeg;base64,([\w+/=]+)$/.exec(url); if (!m || m[1].length > 3e6) throw new Error('Essa imagem não serve'); fs.writeFileSync(this.arq, Buffer.from(m[1], 'base64')); return { qual: 'foto', matiz: ((Math.round(matiz) % 360) + 360) % 360 }; }
}
module.exports = { Tema, PAPEIS: Object.keys(MATIZ) };
