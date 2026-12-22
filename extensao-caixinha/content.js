// Tocar na Caixinha - interruptor.
// ATIVADO: todo video aberto no YouTube / YouTube Music vai direto para a caixinha e NADA toca no PC (o player daqui
// fica mudo e pausado; se tentar tocar, e pausado na hora). DESATIVADO: a extensao nao faz nada.
// Os botoes, o aviso no player e o player pequeno ficam em pagina.js.
(() => {
  const MUSIC = location.hostname === "music.youtube.com";
  let ativo = false;
  let enviado = null; // ultimo video mandado (nao manda de novo o mesmo)

  function idAtual() {
    const url = new URL(location.href);
    let id = url.searchParams.get("v");
    if (!id) {
      const m = location.pathname.match(/\/(shorts|live)\/([A-Za-z0-9_-]{11})/);
      id = m && m[2];
    }
    if (!id && MUSIC) {
      const a = document.querySelector("ytmusic-player-bar a[href*='watch?v=']");
      if (a) id = new URL(a.href, location.href).searchParams.get("v");
    }
    return id;
  }

  function titulo() {
    if (MUSIC) {
      const t = document.querySelector("ytmusic-player-bar .title");
      return t ? t.textContent.trim() : "";
    }
    return (document.title || "").replace(/^\(\d+\)\s*/, "").replace(/ - YouTube$/, "");
  }

  // ---------------------------------------------------------------- PC calado enquanto ativado
  function calaVideo(v) {
    if (!v) return;
    if (!v._caixinha) {
      v._caixinha = true;
      v.addEventListener("play", () => ativo && segura(v), true);
      v.addEventListener("playing", () => ativo && segura(v), true);
      v.addEventListener("ratechange", () => velocidade(v));
      v.addEventListener("volumechange", () => ativo && !v.muted && (v.muted = true), true);
    }
    if (ativo) segura(v);
  }
  function segura(v) {
    v.muted = true;
    if (!v.paused) v.pause();
  }
  function soltaVideo() {
    document.querySelectorAll("video").forEach((v) => (v.muted = false));
  }

  // ---------------------------------------------------------------- mandar para a caixinha
  function toast(texto, erro) {
    let el = document.getElementById("caixinha-toast");
    if (!el) {
      el = document.createElement("div");
      el.id = "caixinha-toast";
      document.documentElement.appendChild(el);
    }
    el.textContent = texto;
    el.className = erro ? "erro mostra" : "mostra";
    clearTimeout(el._t);
    el._t = setTimeout(() => (el.className = erro ? "erro" : ""), 2600);
  }

  async function manda(id) {
    const v = document.querySelector("video");
    enviado = id;
    const r = await chrome.runtime.sendMessage({ tipo: "tocar", video: id, t: v ? v.currentTime : 0, titulo: titulo(), vel: v ? v.playbackRate : 1 });
    if (!r || !r.ok) {
      enviado = null; // tenta de novo no proximo ciclo
      toast((r && r.erro) || "Não consegui falar com a caixinha.", true);
      return;
    }
    aqui = id;
    ultVel = v ? v.playbackRate : 1;
    if (v) segura1(v);
    avisa();
  }
  // mudou a velocidade aqui com o video la: muda la tambem
  let tVel = null, ultVel = 1;
  function velocidade(v) {
    clearTimeout(tVel);
    tVel = setTimeout(async () => {
      if (!window.caixinhaYT.la || v !== document.querySelector("video") || v.playbackRate === ultVel) return;
      ultVel = v.playbackRate;
      const r = await chrome.runtime.sendMessage({ tipo: "pede", rota: "/controle", dados: { acao: "velocidade", valor: ultVel } });
      toast(r && r.ok ? `Caixinha em ${String(ultVel).replace(".", ",")}x` : (r && r.erro) || "Não consegui falar com a caixinha.", !(r && r.ok));
    }, 250);
  }
  // tocar so este: o video daqui para no ponto em que esta. Dar play aqui de novo desfaz
  let aqui = null;
  function segura1(v) {
    v.pause();
    if (v._umavez) return;
    v._umavez = true;
    v.addEventListener("play", () => { if (!ativo && aqui) { aqui = null; avisa(); } });
  }
  async function fila() {
    const id = idAtual();
    const r = await chrome.runtime.sendMessage({ tipo: "pede", rota: "/fila", dados: { video: id, titulo: titulo() } });
    toast(r && r.ok ? "Entrou na fila da caixinha" : (r && r.erro) || "Não consegui falar com a caixinha.", !(r && r.ok));
  }
  // pagina.js le daqui
  const ouvintes = [];
  function avisa() { ouvintes.forEach((f) => f()); }
  window.caixinhaYT = {
    MUSIC, manda, fila, toast, idAtual,
    get ativo() { return ativo; },
    get la() { const id = idAtual(); return !!id && (aqui === id || (ativo && enviado === id)); },
    volta() { aqui = null; if (ativo) chrome.storage.sync.set({ ativo: false }); const v = document.querySelector("video"); if (v) { v.muted = false; v.play().catch(() => {}); } avisa(); },
    ouve(f) { ouvintes.push(f); },
  };

  // ---------------------------------------------------------------- ciclo (YouTube troca de pagina sem recarregar)
  function ciclo() {
    const id = idAtual();
    document.querySelectorAll("video").forEach(calaVideo);
    if (ativo && id && id !== enviado) manda(id);
  }

  function aplica(novo) {
    const era = ativo;
    ativo = !!novo;
    avisa();
    if (ativo && !era) {
      enviado = null; // ao ligar, manda o que estiver aberto agora
      ciclo();
    } else if (!ativo && era) {
      soltaVideo();
      toast("Caixinha desativada: o PC volta a tocar.");
    }
  }

  chrome.storage.sync.get("ativo").then((c) => aplica(c.ativo));
  chrome.storage.onChanged.addListener((m) => m.ativo && aplica(m.ativo.newValue));
  // video novo na pagina (o YouTube recria o player): calado na hora - no maximo uma vez por quadro
  let marcado = false;
  new MutationObserver(() => {
    if (!ativo || marcado) return;
    marcado = true;
    requestAnimationFrame(() => {
      marcado = false;
      document.querySelectorAll("video").forEach(calaVideo);
    });
  }).observe(document.documentElement, { childList: true, subtree: true });
  setInterval(ciclo, 700);
})();
