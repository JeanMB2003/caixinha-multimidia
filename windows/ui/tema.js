// Tema de todas as janelas: papel de parede desfocado e escuro com a cor dele, ou o visual do Windows.
// (endereço blob: é barrado pela regra da janela: a foto entra como data:)
const leFoto = (arquivo) => new Promise((r, n) => { const l = new FileReader(); l.onload = () => r(l.result); l.onerror = n; l.readAsDataURL(arquivo); });
const abreImagem = async (src) => { const i = new Image(); i.src = src; await i.decode(); return i; };
async function borrada(src) {
  const i = await abreImagem(src), c = document.createElement('canvas'), x = c.getContext('2d'); c.width = 640; c.height = 400;
  const e = Math.max(640 / i.width, 400 / i.height) * 1.15; x.filter = 'blur(22px)'; x.drawImage(i, (640 - i.width * e) / 2, (400 - i.height * e) / 2, i.width * e, i.height * e); return c.toDataURL('image/jpeg', 0.88);
}
// foto da pessoa: reduz e acha a cor dominante (média dos pixels mais vivos, igual à caixinha)
async function preparaFoto(arquivo) {
  const u = await leFoto(arquivo);
  try {
    const i = await abreImagem(u), c = document.createElement('canvas'), x = c.getContext('2d'); c.width = c.height = 64; x.drawImage(i, 0, 0, 64, 64); const p = x.getImageData(0, 0, 64, 64).data; let sx = 0, sy = 0;
    for (let k = 0; k < p.length; k += 4) { const [r, g, b] = [p[k] / 255, p[k + 1] / 255, p[k + 2] / 255], M = Math.max(r, g, b), d = M - Math.min(r, g, b); if (!d) continue; const a = (M === r ? ((g - b) / d + 6) % 6 : M === g ? (b - r) / d + 2 : (r - g) / d + 4) * Math.PI / 3; sx += Math.cos(a) * d * d; sy += Math.sin(a) * d * d; }
    const matiz = Math.abs(sx) + Math.abs(sy) < 1e-6 ? 222 : Math.round((Math.atan2(sy, sx) * 180 / Math.PI + 360) % 360), z = Math.min(1, 640 / i.width); c.width = Math.round(i.width * z); c.height = Math.round(i.height * z); x.drawImage(i, 0, 0, c.width, c.height);
    return { matiz, imagem: c.toDataURL('image/jpeg', 0.85) };
  } finally { /* nada a soltar */ }
}
function varsWindows(w) {
  const c = !w.escuro, v = c ? 'rgba(246,246,248,.94)' : 'rgba(32,32,32,.88)', p = w.paleta;
  return { esquema: c ? 'light' : 'dark', jan: w.mica ? `linear-gradient(${v},${v}),url(${w.mica}) center/cover` : c ? '#f3f3f3' : '#202020', bg: c ? '#f3f3f3' : '#202020', lateral: 'transparent', s1: c ? 'rgba(255,255,255,.7)' : 'rgba(255,255,255,.055)', menu: c ? '#fafafa' : '#2c2c2c',
    s2: c ? 'rgba(0,0,0,.06)' : 'rgba(255,255,255,.08)', s3: c ? 'rgba(0,0,0,.1)' : 'rgba(255,255,255,.13)', sel: c ? 'rgba(0,0,0,.07)' : 'rgba(255,255,255,.1)', ln: c ? 'rgba(0,0,0,.09)' : 'rgba(255,255,255,.08)', tx: c ? '#1a1a1a' : '#fff', mu: c ? '#5a5a5a' : '#c5c5c5', des: '#8a8a8a',
    ac: c ? p[4] : p[1], ink: c ? '#fff' : '#00131f', ok: c ? '#0f7b0f' : '#6ccb5f', wr: c ? '#9d5d00' : '#ffc46b', er: c ? '#c42b1c' : '#ff99a4', capa: p[3] };
}
function varsPapel(mix, fundo) {
  const t = tons(mix), q = (x, a) => x + Math.round(a * 255).toString(16).padStart(2, '0');
  return { esquema: 'dark', jan: fundo ? `linear-gradient(${q(t.painel, 0.84)},${q(t.barra, 0.92)}),url(${fundo}) center/cover` : t.painel, bg: t.painel, lateral: 'rgba(0,0,0,.16)', s1: 'rgba(255,255,255,.08)', menu: t.cartao, s2: 'rgba(255,255,255,.09)', s3: 'rgba(255,255,255,.15)', sel: q(t.realce, 0.2), ln: 'rgba(255,255,255,.1)',
    tx: '#fff', mu: 'rgba(255,255,255,.76)', des: 'rgba(255,255,255,.45)', ac: t.realce, ink: t.sobre, ok: '#7fe0b0', wr: '#ffc46b', er: '#ff9b92', capa: t.forte };
}
let vezTema = 0;
async function aplicaTema() {
  const vez = ++vezTema, t = await app.tema(); let v;
  if (t.windows) v = varsWindows(t.win); else { let f = ''; if (t.fundo !== 'liso') f = await borrada(t.imagem || `papeis/${t.papel}.jpg`).catch(() => ''); v = varsPapel(t.mix, f); }
  if (vez !== vezTema) return; const s = document.documentElement.style; for (const k in v) s.setProperty('--' + k, v[k]); s.colorScheme = v.esquema; window.temaAtual = t; if (window.poeVivo) poeVivo(t, t.windows ? null : tons(t.mix));
}
app.ouve((n) => { if (n.tipo === 'tema') aplicaTema(); });
aplicaTema().catch((e) => console.error('tema', e));
