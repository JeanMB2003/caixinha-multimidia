// Roda dentro da pagina do YouTube: so ali da para ler e mudar o volume do player (a barrinha dele acompanha). Quem decide e o volume.js.
(() => {
  // a barra do YT Music nao e reta: 50 nela vira 20 no player. Vale o numero que a pessoa ve
  const MUSIC = location.hostname === "music.youtube.com";
  const daBarra = (n) => MUSIC ? 100 * (16 ** (n / 100) - 1) / 15 : n;
  const naBarra = (v) => MUSIC ? 100 * Math.log(15 * v / 100 + 1) / Math.log(16) : v;
  const barra = () => MUSIC ? document.querySelector("ytmusic-player-bar #volume-slider") : null;
  const player = () => document.querySelector("#movie_player");
  function conta() {
    const p = player();
    if (!p || !p.getVolume) return;
    const v = p.getVolume(), b = barra(), n = b && Math.abs(daBarra(b.value) - v) < 1.5 ? b.value : naBarra(v);
    document.dispatchEvent(new CustomEvent("caixinha-volume", { detail: Math.round(n) + "," + (p.isMuted() ? 1 : 0) }));
  }
  document.addEventListener("volumechange", () => setTimeout(conta, 0), true);
  document.addEventListener("caixinha-volume-diz", conta);
  document.addEventListener("caixinha-volume-poe", (e) => {
    const p = player(), [v, mudo] = String(e.detail).split(",").map(Number);
    if (!p || !p.setVolume || !(v >= 0 && v <= 100)) return;
    p.setVolume(daBarra(v));
    if (mudo) p.mute(); else p.unMute();
    const b = barra(); // o YT Music nao mexe a barra dele sozinho
    if (b) b.value = mudo ? 0 : v;
  });
})();
