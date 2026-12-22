// Miniaturas dos dois lados (caixinha e este PC) e abrir um arquivo da caixinha no programa do Windows.
const { app, shell, nativeImage } = require('electron'), fs = require('node:fs'), path = require('node:path');
const ABRE = /\.(jpe?g|png|webp|gif|bmp|mp4|mkv|webm|avi|mov|m4v|mp3|flac|ogg|opus|m4a|wav|pdf|txt|srt|csv)$/i, MAX = 500 * 1024 * 1024;
module.exports = ({ trata, cx }) => {
  const guardadas = new Map(), fila = []; let indo = 0;
  const guarda = (k, v) => { guardadas.set(k, v); if (guardadas.size > 400) guardadas.delete(guardadas.keys().next().value); return v; };
  const solta = () => { while (indo < 4 && fila.length) { indo++; const f = fila.shift(); f().finally(() => { indo--; solta(); }); } };
  const naFila = (f) => new Promise((r) => { fila.push(() => f().then(r, () => r(''))); solta(); });
  trata('arqMini', (_e, l, p, quando) => {
    const k = `${l}|${p}|${quando}`; if (guardadas.has(k)) return guardadas.get(k);
    return naFila(async () => guarda(k, l === 'cx' ? 'data:image/jpeg;base64,' + (await cx.pede('GET', '/pc/arquivo/mini?p=' + encodeURIComponent(String(p)), { bruto: true, ms: 25000 })).toString('base64')
      : (await nativeImage.createThumbnailFromPath(path.resolve(String(p)), { width: 256, height: 256 })).toDataURL()));
  });
  const pasta = path.join(app.getPath('temp'), 'caixinha-abertos');
  try { fs.rmSync(pasta, { recursive: true, force: true }); } catch { /* algum ainda aberto */ }
  trata('arqVe', async (_e, l, p, tam) => {
    p = String(p); if (!ABRE.test(p)) throw new Error('Traga para o PC para abrir este tipo de arquivo'); let c = path.resolve(p);
    if (l === 'cx') { if (tam > MAX) throw new Error('Este é grande: traga para o PC primeiro'); const d = path.join(pasta, String(Date.now())); fs.mkdirSync(d, { recursive: true }); c = path.join(d, path.posix.basename(p).replace(/[\\/:*?"<>|]/g, '_')); await cx.traz(p, c, () => {}); }
    const m = await shell.openPath(c); if (m) throw new Error(m);
  });
};
