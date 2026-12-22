// Tocar na Caixinha - sessao desta aba.
// LIGADA (botao da pagina, ou o interruptor geral no icone): o som sai na caixinha e o YouTube daqui vira o controle remoto dela.
// O video continua andando aqui com a aba muda; cada video novo desta aba (proximo, lista, clique) vai para la.
// controle.js liga os comandos dos dois lados; pagina.js cuida dos botoes e avisos.
(() => {
  const MUSIC = location.hostname === "music.youtube.com";
  const S = { ativo: false, aqui: false, enviado: null, solto: false, em: 0, vel: 1 }; // solto: a caixinha foi para outra musica
  const ligada = () => S.ativo || S.aqui;
  const video = () => document.querySelector("#movie_player video") || document.querySelector("video");
  const anuncio = () => !!document.querySelector("#movie_player.ad-showing");
  const envia = (m) => chrome.runtime.sendMessage(m).catch(() => null);

  function idDaPagina() {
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
  // com o player pequeno do YouTube aberto em outra pagina, o video ainda e o mesmo
  function idAtual() {
    const v = video();
    return idDaPagina() || (ligada() && v && v.duration > 0 && document.querySelector("ytd-miniplayer[active], ytd-app[miniplayer-is-active]") ? S.enviado : null);
  }
  function titulo() {
    if (MUSIC) {
      const t = document.querySelector("ytmusic-player-bar .title");
      return t ? t.textContent.trim() : "";
    }
    return (document.title || "").replace(/^\(\d+\)\s*/, "").replace(/ - YouTube$/, "");
  }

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

  // ---------------------------------------------------------------- som: a aba inteira muda, sem mexer no volume do YouTube
  let muda = false;
  async function som(liga) {
    if (muda === !liga) return;
    muda = !liga;
    const v = video();
    if (!liga && v) v.muted = true; // ja, enquanto o navegador cala a aba
    await envia({ tipo: "som", liga });
    if (v) v.muted = false;
  }

  // ---------------------------------------------------------------- mandar o video desta aba
  async function manda(id, t) {
    if (!id) return;
    const v = video();
    S.enviado = id; S.solto = false; S.em = Date.now();
    if (!S.ativo) S.aqui = true;
    som(false);
    S.vel = v ? v.playbackRate : 1;
    avisa();
    const r = await envia({ tipo: "tocar", video: id, t: t ?? (v && !anuncio() ? v.currentTime : 0), titulo: titulo(), vel: S.vel });
    if (r && r.ok) { S.em = Date.now(); return; }
    toast((r && r.erro) || "Não consegui falar com a caixinha.", true);
    if (S.ativo) { S.solto = true; if (v) v.pause(); } else fecha();
    avisa();
  }
  function fecha() { S.aqui = false; S.enviado = null; S.solto = false; som(true); }
  async function volta() {
    const la = Y.la;
    if (S.ativo) { S.ativo = false; chrome.storage.sync.set({ ativo: false }); }
    if (la) await envia({ tipo: "pede", rota: "/controle", dados: { acao: "pausa" } }); // senao tocaria nos dois
    fecha();
    const v = video();
    if (v) v.play().catch(() => {});
    avisa();
  }
  async function fila() {
    const r = await envia({ tipo: "pede", rota: "/fila", dados: { video: idAtual(), titulo: titulo() } });
    toast(r && r.ok ? "Entrou na fila da caixinha" : (r && r.erro) || "Não consegui falar com a caixinha.", !(r && r.ok));
  }

  const ouvintes = [];
  function avisa() { ouvintes.forEach((f) => f()); }
  const Y = window.caixinhaYT = {
    MUSIC, S, manda, volta, fila, toast, idAtual, video, anuncio, envia, avisa,
    get ativo() { return S.ativo; },
    get ligada() { return ligada(); },
    get la() { return ligada() && !S.solto && !!S.enviado && idAtual() === S.enviado; },
    ouve(f) { ouvintes.push(f); },
  };

  // ---------------------------------------------------------------- video novo na aba (o YouTube troca de pagina sem recarregar)
  let visto = null, desde = 0;
  function ciclo() {
    if (!ligada()) return;
    som(false);
    const id = idAtual(), v = video();
    if (id !== visto) { visto = id; desde = Date.now(); }
    if (!id || id === S.enviado || !v) return;
    // logo na troca o player ainda mostra o tempo do video anterior
    const pedido = parseInt(new URL(location.href).searchParams.get("t"), 10) || 0, novo = v.readyState > 0 && v.currentTime < 5;
    if (anuncio()) return manda(id, pedido);
    if (novo || Date.now() - desde > 2500) manda(id, novo ? Math.max(pedido, v.currentTime) : v.currentTime);
  }
  function aplica(novo) {
    const era = S.ativo;
    S.ativo = !!novo;
    if (S.ativo && !era) { visto = null; ciclo(); }
    else if (!S.ativo && era && !S.aqui) {
      const v = video(); // desligou pelo icone: a caixinha segue tocando e o PC fica parado, para nao tocar nos dois
      if (v) v.pause();
      fecha();
    }
    avisa();
  }

  envia({ tipo: "som", liga: true }); // recarregou a pagina: a aba nao fica muda a toa
  chrome.storage.sync.get("ativo").then((c) => aplica(c.ativo));
  chrome.storage.onChanged.addListener((m) => m.ativo && m.ativo.newValue !== S.ativo && aplica(m.ativo.newValue));
  addEventListener("pagehide", () => muda && envia({ tipo: "som", liga: true }));
  // eventos do player chegam na hora, mesmo com a aba escondida (os relogios do navegador atrasam)
  ["loadedmetadata", "playing"].forEach((e) => document.addEventListener(e, () => ciclo(), true));
  setInterval(ciclo, 700);
})();
