// O YouTube desta aba e o controle remoto da caixinha: tocar, pausar, barra de tempo e velocidade daqui valem la, e o que mudar la aparece aqui.
(() => {
  const Y = window.caixinhaYT;
  if (!Y) return;
  const S = Y.S;
  let toca = true;                 // a caixinha esta tocando? (o que ela disse, ou o que acabamos de mandar)
  let base = null;                 // ponto da caixinha: base + relogio * velocidade
  let nosso = -1, mexeu = 0, vez = 0, corrigiu = 0, fim = false, preso = false, tIr = null, tVel = null;
  let durLa = 0, gesto = 0, pusemos = 0; // duracao que a caixinha disse; ultimo toque da pessoa; ultima vez que nos tocamos/pausamos aqui

  const relogio = () => (Date.now() / 1000) * (S.vel || 1);
  const serve = (v) => v && Y.la && v.duration > 0 && isFinite(v.duration) && !Y.anuncio();
  const quieto = () => !preso && Date.now() - mexeu > 2500;

  const pontoLa = () => base === null ? null : base + (toca ? relogio() : 0);
  function poe(v, tocando) { pusemos = Date.now(); if (tocando) v.play().catch(() => {}); else v.pause(); }

  async function comando(acao, valor) {
    mexeu = Date.now(); vez++;
    const r = await Y.envia({ tipo: "pede", rota: "/controle", dados: { acao, valor } });
    if (!r || !r.ok) { Y.toast((r && r.erro) || "Não consegui falar com a caixinha.", true); mexeu = 0; }
    return !!(r && r.ok);
  }

  // ---------------------------------------------------------------- daqui para la
  function pulsa(v) { // tocar ou pausar; confere um instante depois, porque o YouTube tambem para ao trocar de video
    setTimeout(() => {
      if (v !== Y.video() || Y.anuncio() || !Y.ligada || v.ended) return;
      if (S.solto) { if (!v.paused && Y.idAtual() === S.enviado) { toca = true; base = null; Y.manda(S.enviado, v.currentTime); } return; }
      if (!Y.la || toca === !v.paused || (v.paused && v.duration - v.currentTime < 1.5)) return;
      // carregando, o YouTube volta sozinho ao estado de antes: sem a pessoa mexer, vale o da caixinha
      if (Date.now() - pusemos < 5000 && Date.now() - gesto > 1500) return toca ? v.play().catch(() => {}) : v.pause();
      toca = !v.paused; base = null; fim = false;
      comando(toca ? "toca" : "pausa");
    }, 120);
  }
  function pulou(v) {
    if (Math.abs(v.currentTime - nosso) < 0.3) return; // fomos nos
    if (!serve(v) || Date.now() - S.em < 1500) return; // o proprio YouTube, abrindo o video
    mexeu = Date.now(); vez++;
    clearTimeout(tIr);
    tIr = setTimeout(async () => { // arrastando: so o ponto onde soltou
      if (!serve(v)) return;
      const t = Math.floor(v.currentTime), volta = fim;
      fim = false; base = null;
      if (await comando("ir", t) && volta && !v.paused) { toca = true; comando("toca"); }
    }, 300);
  }
  function velocidade(v) {
    clearTimeout(tVel);
    tVel = setTimeout(async () => {
      if (!serve(v) || v.playbackRate === S.vel) return;
      S.vel = v.playbackRate; base = null;
      if (await comando("velocidade", S.vel)) Y.toast(`Caixinha em ${String(S.vel).replace(".", ",")}x`);
    }, 250);
  }
  const doPlayer = (f) => (e) => { if (e.target === Y.video()) f(e.target); };
  document.addEventListener("play", doPlayer(pulsa), true);
  document.addEventListener("pause", doPlayer(pulsa), true);
  document.addEventListener("seeking", doPlayer(pulou), true);
  document.addEventListener("ratechange", doPlayer(velocidade), true);
  // com o botao apertado nada anda sozinho, senao o arrasto da pessoa seria cancelado
  const solta = () => { if (preso) { preso = false; mexeu = Date.now(); } };
  addEventListener("pointerdown", () => { preso = true; gesto = Date.now(); }, true);
  ["pointerup", "keydown", "click"].forEach((e) => addEventListener(e, () => { gesto = Date.now(); }, true));
  ["pointerup", "pointercancel"].forEach((e) => addEventListener(e, solta, true));
  addEventListener("blur", (e) => e.target === window && solta());

  // ---------------------------------------------------------------- de la para ca
  async function le() {
    if (!Y.la) { base = null; toca = true; return; }
    const minha = ++vez, t0 = Date.now(), d = await Y.envia({ tipo: "pede", rota: "/estado" }), v = Y.video();
    if (d && d.ok && Y.leu) Y.leu(d); // volume.js
    if (minha !== vez || !Y.la || !v || !d || !d.ok || !d.video) return;
    // no YT Music a mesma musica pode ter outro codigo la: a duracao igual confirma
    if (d.video !== S.enviado && !(serve(v) && Math.abs(d.dur - v.duration) <= 2)) {
      if (Date.now() - S.em < 12000 || fim) return; // ainda abrindo la, ou trocando aqui
      S.solto = true; base = null; poe(v, false);
      Y.toast("A caixinha foi para outra música. Dê play para mandar esta de novo.");
      return Y.avisa();
    }
    if (!quieto() || fim) return;
    if (d.dur > 0) durLa = d.dur;
    // ela so diz o segundo inteiro: guardando o maior de cada leitura chega-se perto do ponto certo
    if (d.tocando) {
      const b = d.pos - ((t0 + Date.now()) / 2000) * (S.vel || 1);
      base = !toca || base === null || Math.abs(b - base) > 1.6 ? b : Math.max(base, b);
    } else base = d.pos;
    if (d.tocando || Date.now() - S.em > 3000) toca = d.tocando;
    if (serve(v)) acerta(v);
  }
  function acerta(v) {
    if (toca === v.paused && !v.ended) poe(v, toca);
    if (v.seeking || v.readyState < 3) return; // carregando: pular de novo so faria comecar do zero
    const certo = Math.max(0, Math.min(pontoLa(), v.duration - 1)), dif = Math.abs(v.currentTime - certo);
    if (dif > (toca ? 1.1 : 1.6) && (dif > 4 || Date.now() - corrigiu > 6000)) { corrigiu = Date.now(); nosso = certo; v.currentTime = certo; }
  }
  // no fim a caixinha espera: quem escolhe a proxima e a fila daqui. Conta pelo tempo dela, porque aqui pode haver anuncio ou internet lenta
  function acaba() {
    if (!Y.la || fim || !toca || !quieto() || base === null || !durLa || durLa - pontoLa() > 1.2 * (S.vel || 1)) return;
    fim = true;
    comando("pausa");
    const id = S.enviado;
    setTimeout(() => { if (fim && S.enviado === id && Y.idAtual() === id) proxima(); }, 3500); // o YouTube nao passou sozinho
  }
  function proxima() {
    const auto = document.querySelector(".ytp-autonav-toggle-button");
    if (!Y.MUSIC && !new URL(location.href).searchParams.get("list") && auto && auto.getAttribute("aria-checked") === "false") return; // reproducao automatica desligada
    const b = document.querySelector(Y.MUSIC ? "ytmusic-player-bar .next-button" : ".ytp-next-button");
    if (b) b.click();
  }
  document.addEventListener("timeupdate", doPlayer(acaba), true); // com a aba escondida os relogios atrasam; isto nao
  setInterval(acaba, 400);

  Y.ouve(() => { base = null; fim = false; toca = true; durLa = 0; });
  setInterval(le, 2000);
})();
