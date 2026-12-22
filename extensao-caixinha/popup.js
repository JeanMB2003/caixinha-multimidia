// Painel do icone: o que toca na caixinha, busca e o interruptor
const $ = (id) => document.getElementById(id);
const P = {
  tela: "M3 5h18v11H3zM8 20h8M12 16v4", nota: "M10 18V6l10-2v11M10 18a3 3 0 1 1-6 0 3 3 0 0 1 6 0M20 15a3 3 0 1 1-6 0 3 3 0 0 1 6 0", antes: "M18 6l-8 6 8 6zM6 6v12", depois: "M6 6l8 6-8 6zM18 6v12",
  pausa: "M9 6v12M15 6v12", toca: "M8 5l11 7-11 7z", som: "M4 10v4h3l5 4V6L7 10zM16 9a4 4 0 0 1 0 6M18.500 6.500a8 8 0 0 1 0 11", lupa: "M10.500 17a6.500 6.500 0 1 0 0-13 6.500 6.500 0 0 0 0 13M15.500 15.500L21 21", volta: "M15 5l-7 7 7 7",
  ajuste: "M4 7h9M17 7h3M4 17h3M11 17h9M15 9.500a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5M9 19.500a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5", mais: "M12 5v14M5 12h14",
};
function svg(n) { const s = document.createElementNS("http://www.w3.org/2000/svg", "svg"), p = document.createElementNS("http://www.w3.org/2000/svg", "path"); s.setAttribute("viewBox", "0 0 24 24"); p.setAttribute("d", P[n]); s.append(p); return s; }
for (const e of document.querySelectorAll("[data-i]")) e.prepend(svg(e.dataset.i));
const envia = async (m) => { const r = await chrome.runtime.sendMessage(m).catch(() => null); if (!r || !r.ok) throw new Error((r && r.erro) || "Não consegui falar com a caixinha."); return r; };
const pede = (rota, dados) => envia({ tipo: "pede", rota, dados });
const erro = (e) => { $("erro").className = "erro"; $("erro").textContent = e ? e.message || e : ""; $("erro").style.marginTop = e ? "10px" : 0; };
const mmss = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const enche = (r) => r.style.setProperty("--v", (r.max > 0 ? (100 * r.value) / r.max : 0) + "%");
let d = null, mexeu = 0, em = 0;

function pinta() {
  const tem = !!(d && d.titulo);
  $("player").hidden = !tem; $("traz").disabled = !(d && d.video);
  $("cab").textContent = !d ? "Caixinha" : tem ? (d.tocando ? "Tocando na caixinha" : "Pausada na caixinha") : "Nada tocando"; $("cab2").textContent = d ? "YouTube Music" : "Sem conexão";
  if (!tem) return;
  $("titulo").textContent = d.titulo; $("artista").textContent = d.artista; $("saida").textContent = "Saída: " + d.saida; $("saida").hidden = !d.saida;
  const c = d.capa ? `url("${d.capa}")` : ""; if ($("capa").dataset.c !== c) { $("capa").dataset.c = c; $("capa").style.backgroundImage = c; }
  $("pp").querySelector("path").setAttribute("d", P[d.tocando ? "pausa" : "toca"]);
  $("lvol").hidden = typeof d.volume !== "number";
  if (Date.now() - mexeu > 1500) { $("tempo").max = Math.max(1, Math.floor(d.dur)); $("vol").value = d.volume || 0; anda(); }
  $("dur").textContent = mmss(d.dur); $("volt").textContent = $("vol").value + "%"; enche($("vol"));
}
function anda() { if (!d || Date.now() - mexeu < 1500) return; const p = Math.min(d.dur, d.pos + (d.tocando ? (Date.now() - em) / 1000 : 0)); $("tempo").value = p; $("pos").textContent = mmss(p); enche($("tempo")); }
async function le() { try { const r = await pede("/estado"); em = Date.now(); d = r; erro(); } catch (e) { d = null; erro(e); } pinta(); }
const controla = async (acao, valor) => { try { await pede("/controle", { acao, valor }); } catch (e) { erro(e); } setTimeout(le, 400); };
$("antes").onclick = () => controla("previous"); $("depois").onclick = () => controla("next"); $("pp").onclick = () => { d.pos = Number($("tempo").value); em = Date.now(); d.tocando = !d.tocando; pinta(); controla("play"); };
$("tempo").oninput = () => { mexeu = Date.now(); $("pos").textContent = mmss($("tempo").value); enche($("tempo")); };
$("tempo").onchange = () => { d.pos = Number($("tempo").value); em = Date.now(); controla("ir", d.pos); };
let ev; $("vol").oninput = () => { mexeu = Date.now(); $("volt").textContent = $("vol").value + "%"; enche($("vol")); clearTimeout(ev); ev = setTimeout(() => pede("/controle", { acao: "volume", valor: Number($("vol").value) }).catch(erro), 120); };
$("traz").onclick = () => envia({ tipo: "traz" }).then(() => window.close()).catch(erro);
$("opcoes").onclick = () => chrome.runtime.openOptionsPage();
$("pagina").onclick = async () => { const [a] = await chrome.tabs.query({ active: true, currentWindow: true }); chrome.runtime.sendMessage({ tipo: "link", url: a && a.url }).catch(() => {}); window.close(); };

const poeAtivo = (v) => $("ativo").setAttribute("aria-checked", String(!!v));
chrome.storage.sync.get("ativo").then((c) => poeAtivo(c.ativo));
$("ativo").onclick = () => { const v = $("ativo").getAttribute("aria-checked") !== "true"; poeAtivo(v); chrome.storage.sync.set({ ativo: v }); };

const mostra = (b) => { $("busca").hidden = !b; $("tocando").hidden = b; erro(); if (b) $("q").focus(); };
$("buscar").onclick = () => mostra(true); $("volta").onclick = () => mostra(false);
let n = 0, eb;
$("q").oninput = () => { clearTimeout(eb); eb = setTimeout(procura, 350); };
$("q").onkeydown = (e) => { if (e.key === "Enter") { clearTimeout(eb); procura(); } };
async function procura() {
  const eu = ++n, q = $("q").value.trim(); erro(); if (!q) return $("achados").replaceChildren();
  try {
    const r = await pede("/busca", { q }); if (eu !== n) return;
    $("achados").replaceChildren(...(r.itens.length ? r.itens.map((i) => {
      const l = document.createElement("div"), t = document.createElement("div"), a = document.createElement("strong"), b = document.createElement("span"); l.className = "linha achado"; t.className = "cresce corta"; a.textContent = i.t; b.className = "sub"; b.textContent = i.a; t.append(a, b);
      const bt = (ic, dica, f) => { const x = document.createElement("button"); x.className = "r"; x.title = x.ariaLabel = dica; x.append(svg(ic)); x.onclick = async () => { x.disabled = true; try { await f(); } catch (e) { erro(e); } x.disabled = false; }; return x; };
      l.append(t, bt("mais", "Pôr na fila", () => pede("/fila", { video: i.id, titulo: i.t }).then(() => { erro("Entrou na fila"); $("erro").className = "ok"; })), bt("toca", "Tocar agora", async () => { await envia({ tipo: "tocar", video: i.id, t: 0, titulo: i.t }); mostra(false); setTimeout(le, 600); })); return l;
    }) : ["Nada encontrado"]));
  } catch (e) { erro(e); }
}
le(); setInterval(le, 3000); setInterval(anda, 500);
