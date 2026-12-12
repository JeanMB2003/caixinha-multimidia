// Tocar na Caixinha - interruptor.
// ATIVADO: todo video aberto no YouTube / YouTube Music vai direto para a caixinha e NADA toca no PC (o player daqui
// fica mudo e pausado; se tentar tocar, e pausado na hora). DESATIVADO: a extensao nao faz nada.
// Botao flutuante dentro do player mostra o estado e liga/desliga.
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
    const r = await chrome.runtime.sendMessage({ tipo: "tocar", video: id, t: v ? v.currentTime : 0, titulo: titulo() });
    if (!r || !r.ok) {
      enviado = null; // tenta de novo no proximo ciclo
      toast((r && r.erro) || "Não consegui falar com a caixinha.", true);
      return;
    }
    toast("Tocando na caixinha ▶");
  }

  // ---------------------------------------------------------------- botao flutuante dentro do player
  const botao = document.createElement("button");
  botao.id = "caixinha-botao";
  botao.innerHTML =
    '<svg viewBox="0 0 24 24" width="20" height="20"><path fill="currentColor" d="M17 2H7a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V4a2 2 0 0 0-2-2zm-5 2a2 2 0 1 1 0 4 2 2 0 0 1 0-4zm0 16a4.5 4.5 0 1 1 0-9 4.5 4.5 0 0 1 0 9zm0-7a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z"/></svg><span class="rot"></span><i class="led"></i>';
  ["click", "mousedown", "mouseup", "dblclick"].forEach((ev) =>
    botao.addEventListener(ev, (e) => {
      e.stopPropagation(); // nao deixa o player pausar/tocar com o clique
      if (ev === "click") chrome.runtime.sendMessage({ tipo: "alternar" });
    })
  );

  function player() {
    return MUSIC
      ? document.querySelector("#player.ytmusic-player, ytmusic-player #player, ytmusic-player")
      : document.querySelector("#movie_player");
  }

  function pinta() {
    botao.classList.toggle("ativo", ativo);
    botao.querySelector(".rot").textContent = ativo ? "Na caixinha" : "Caixinha";
    botao.title = ativo
      ? "Ativado: tudo vai para a caixinha e o PC fica calado. Clique para desativar (Alt+Shift+C)"
      : "Desativado. Clique para mandar tudo para a caixinha (Alt+Shift+C)";
  }

  // ---------------------------------------------------------------- ciclo (YouTube troca de pagina sem recarregar)
  function ciclo() {
    const p = player();
    if (p && botao.parentElement !== p) p.appendChild(botao);
    const id = idAtual();
    botao.style.display = p && id ? "" : "none";
    document.querySelectorAll("video").forEach(calaVideo);
    if (ativo && id && id !== enviado) manda(id);
  }

  function aplica(novo) {
    const era = ativo;
    ativo = !!novo;
    pinta();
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
  pinta();
})();
