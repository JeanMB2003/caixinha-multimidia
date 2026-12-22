// O que aparece na pagina do YouTube: "Tocar na caixinha" e "Pôr na fila", o aviso por cima do video e o player pequeno no canto.
(() => {
  const Y = window.caixinhaYT;
  if (!Y) return;
  const P = {
    tela: "M3 5h18v11H3zM8 20h8M12 16v4", fila: "M4 6h12M4 11h12M4 16h7M17 13v7M13.500 16.500h7", nota: "M10 18V6l10-2v11M10 18a3 3 0 1 1-6 0 3 3 0 0 1 6 0M20 15a3 3 0 1 1-6 0 3 3 0 0 1 6 0",
    antes: "M18 6l-8 6 8 6zM6 6v12", depois: "M6 6l8 6-8 6zM18 6v12", pausa: "M9 6v12M15 6v12", toca: "M8 5l11 7-11 7z", fecha: "M6 6l12 12M18 6L6 18",
  };
  function svg(n, t = 20) {
    const s = document.createElementNS("http://www.w3.org/2000/svg", "svg"), p = document.createElementNS("http://www.w3.org/2000/svg", "path");
    s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("width", t); s.setAttribute("height", t); p.setAttribute("d", P[n]); s.append(p);
    return s;
  }
  function el(tag, classe, ...f) { const e = document.createElement(tag); e.className = classe || ""; e.append(...f.filter(Boolean)); return e; }
  function botao(classe, ic, texto, dica, f) {
    const b = el("button", classe, svg(ic), texto ? el("span", "", texto) : null);
    b.type = "button"; b.title = dica || texto; b.setAttribute("aria-label", dica || texto);
    ["click", "mousedown", "mouseup", "dblclick"].forEach((ev) => b.addEventListener(ev, (e) => { e.stopPropagation(); if (ev === "click") f(); }));
    return b;
  }

  // ---- os dois botoes
  const toca = botao("cx-bt forte", "tela", "Tocar na caixinha", "", () => (Y.la ? Y.volta() : Y.manda(Y.idAtual())));
  const barra = el("div", "", toca, botao("cx-bt", "fila", "Pôr na fila", "Pôr na fila da caixinha", () => Y.fila()));
  barra.id = "caixinha-botoes";
  // ---- por cima do video
  const aviso = el("div", "", svg("tela", 18), el("span", "", "Som na caixinha"), botao("cx-volta", "toca", "Tocar aqui", "Voltar a tocar neste PC", () => Y.volta()));
  aviso.id = "caixinha-aviso";
  // ---- player pequeno: so quando a caixinha toca outra coisa (senao os botoes do proprio YouTube ja mandam nela)
  const pede = (rota, dados) => chrome.runtime.sendMessage({ tipo: "pede", rota, dados }).catch(() => null);
  const capa = el("i", "cx-capa", svg("nota")), nome = el("strong"), quem = el("span"), pp = botao("cx-r forte", "pausa", "", "Tocar ou pausar", () => faz("play"));
  const mini = el("div", "", capa, el("div", "cx-nome", nome, quem), botao("cx-r", "antes", "", "Música anterior", () => faz("previous")), pp, botao("cx-r", "depois", "", "Próxima música", () => faz("next")), botao("cx-r", "fecha", "", "Esconder", () => { some = true; mini.classList.remove("mostra"); }));
  mini.id = "caixinha-mini";
  let some = false, querMini = true, arte = "";
  async function faz(acao) { await pede("/controle", { acao }); setTimeout(le, 350); }
  async function le() {
    if (document.hidden || some || !querMini || Y.la || !Y.ligada) return mini.classList.remove("mostra");
    const d = await pede("/estado");
    if (!d || !d.ok || !d.titulo) return mini.classList.remove("mostra");
    nome.textContent = d.titulo; quem.textContent = (d.artista ? d.artista + " · " : "") + "na caixinha";
    if (arte !== d.capa) { arte = d.capa; capa.style.backgroundImage = arte ? `url("${arte}")` : ""; }
    pp.querySelector("path").setAttribute("d", P[d.tocando ? "pausa" : "toca"]);
    if (!mini.isConnected) document.documentElement.append(mini);
    mini.classList.add("mostra");
  }
  setInterval(le, 3000);
  chrome.storage.sync.get("mini").then((c) => { querMini = c.mini !== false; });
  chrome.storage.onChanged.addListener((m) => { if (m.mini) { querMini = m.mini.newValue !== false; some = false; le(); } });

  // ---- o YouTube troca a pagina sem recarregar: confere se tudo ainda esta no lugar
  function pinta() {
    const id = Y.idAtual(), lugar = Y.MUSIC ? document.querySelector("ytmusic-player-bar .middle-controls") : document.querySelector("ytd-watch-metadata #title"), player = document.querySelector(Y.MUSIC ? "ytmusic-player #player, #player.ytmusic-player" : "#movie_player");
    if (id && lugar) { if (Y.MUSIC ? barra.parentElement !== lugar : lugar.nextElementSibling !== barra) Y.MUSIC ? lugar.append(barra) : lugar.after(barra); } else barra.remove();
    barra.classList.toggle("pequena", Y.MUSIC); toca.classList.toggle("la", Y.la);
    const t = toca.querySelector("span"), novo = Y.la ? "Tocando na caixinha" : "Tocar na caixinha"; if (t.textContent !== novo) { t.textContent = novo; toca.title = Y.la ? "Voltar a tocar aqui" : novo; }
    if (Y.la && player) { if (aviso.parentElement !== player) player.append(aviso); } else aviso.remove();
  }
  Y.ouve(() => { some = false; pinta(); setTimeout(le, 900); });
  setInterval(pinta, 700);
  pinta();
})();
