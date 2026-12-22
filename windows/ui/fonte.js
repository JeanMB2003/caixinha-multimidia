// Janela escondida que recebe as câmeras. As outras janelas nascem dela (window.open) para poder mostrar o mesmo vídeo.
window.fontes = new Map();
function ajusta(e) {
  const quer = new Map(e.frigate.base ? e.cameras.map((c) => [c.id, { base: e.frigate.base, ip: e.frigate.ip, camera: c.id, nomes: [...new Set([c.principal, c.leve])] }]) : []);
  for (const [id, f] of fontes) { const q = quer.get(id); if (!q || q.base !== f.base || q.ip !== f.ip || q.nomes.join() !== f.nomes.join()) { fontes.delete(id); f.fecha(); } }
  for (const [id, q] of quer) if (!fontes.has(id)) fontes.set(id, new Fonte(q));
}
app.ouve((n) => { if (n.tipo === 'estado') ajusta(n.estado); });
app.estado().then(ajusta);
