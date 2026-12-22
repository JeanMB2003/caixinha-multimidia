// Tocar na Caixinha - fala com a ponte da central (http://<ip>:8097). IP e chave ficam nas opcoes.
const PADRAO = { ip: "", chave: "" };

const VERSAO = chrome.runtime.getManifest().version, NAV = /Edg\//.test(navigator.userAgent) ? "Edge" : "Chrome";

// config.json: endereco e chave que o app do Windows deixa pronto na pasta. O que a pessoa salvou nas opcoes vale mais.
async function doApp() {
  try { return await (await fetch(chrome.runtime.getURL("config.json"), { cache: "no-store" })).json(); } catch (e) { return {}; }
}
async function config() {
  const s = await chrome.storage.sync.get(["ip", "chave"]), a = await doApp();
  if (!s.chave && a.chave) return Object.assign({}, PADRAO, s, { ip: a.ip || PADRAO.ip, chave: a.chave });
  return Object.assign({}, PADRAO, s);
}
// o app trocou os arquivos por uma versao nova: a extensao se recarrega sozinha
async function confere() {
  try {
    const m = await (await fetch(chrome.runtime.getURL("manifest.json"), { cache: "no-store" })).json();
    if (m.version !== VERSAO) return chrome.runtime.reload();
  } catch (e) { /* pasta sendo trocada agora */ }
  manda("/oi", {}).catch(() => {});
}
chrome.alarms.create("confere", { periodInMinutes: 30 });
chrome.alarms.onAlarm.addListener(confere);
chrome.runtime.onStartup.addListener(confere);

async function manda(caminho, dados) {
  const c = await config();
  if (!c.chave) throw new Error("Falta a chave: abra as opções da extensão.");
  let r;
  try { r = await fetch(`http://${c.ip}:8097${caminho}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(Object.assign({ chave: c.chave, nav: NAV, versao: VERSAO }, dados)),
  }); } catch (e) { throw new Error("A caixinha não respondeu. Ela está ligada?"); }
  const d = await r.json().catch(() => ({}));
  if (!r.ok || !d.ok) throw new Error(d.erro || `Caixinha respondeu ${r.status}`);
  return d;
}

function idDoLink(u) {
  try {
    const url = new URL(u);
    if (!/(^|\.)(youtube\.com|youtu\.be)$/.test(url.hostname)) return null;
    if (url.hostname === "youtu.be") return url.pathname.slice(1, 12);
    if (url.searchParams.get("v")) return url.searchParams.get("v");
    const m = url.pathname.match(/\/(shorts|embed|live)\/([A-Za-z0-9_-]{11})/);
    return m ? m[2] : null;
  } catch (e) {
    return null;
  }
}

function avisa(texto) {
  chrome.notifications.create({ type: "basic", iconUrl: "icone128.png", title: "Caixinha", message: texto });
}

const ROTAS = ["/estado", "/controle", "/busca", "/fila"];
// a musica da caixinha volta para este PC, no mesmo ponto
async function traz() {
  const d = await manda("/estado", {});
  if (!d.video) throw new Error("Nada tocando na caixinha.");
  await chrome.storage.sync.set({ ativo: false }); // ligado, o video voltaria para la na hora
  if (d.tocando) await manda("/controle", { acao: "pausa" });
  await chrome.tabs.create({ url: `https://www.youtube.com/watch?v=${d.video}&t=${Math.floor(d.pos)}s` });
}

// mensagens da pagina e do painel do icone
chrome.runtime.onMessage.addListener((msg, _rem, responde) => {
  if (msg.tipo === "tocar") {
    manda("/tocar", { video: msg.video, t: msg.t, titulo: msg.titulo, vel: msg.vel })
      .then(() => responde({ ok: true }))
      .catch((e) => responde({ ok: false, erro: e.message }));
    return true;
  }
  if (msg.tipo === "pede" && ROTAS.includes(msg.rota)) {
    manda(msg.rota, msg.dados || {})
      .then((d) => responde(d))
      .catch((e) => responde({ ok: false, erro: e.message }));
    return true;
  }
  if (msg.tipo === "traz") {
    traz().then(() => responde({ ok: true })).catch((e) => responde({ ok: false, erro: e.message }));
    return true;
  }
  if (msg.tipo === "som") { // cala ou solta a aba inteira; so solta a que nos calamos
    const id = _rem.tab && _rem.tab.id;
    (async () => {
      const a = await chrome.tabs.get(id), nossa = a.mutedInfo && a.mutedInfo.muted && a.mutedInfo.extensionId === chrome.runtime.id;
      if (msg.liga ? nossa : !a.mutedInfo.muted) await chrome.tabs.update(id, { muted: !msg.liga });
    })().catch(() => {}).then(() => responde({ ok: true }));
    return true;
  }
  if (msg.tipo === "config") {
    config().then(responde);
    return true;
  }
  if (msg.tipo === "link") mandaLink(msg.url);
});

// ---- interruptor: ativado = todo video do YouTube / YT Music vai para a caixinha (o PC nao toca)
async function alternar() {
  const { ativo } = await chrome.storage.sync.get("ativo");
  await chrome.storage.sync.set({ ativo: !ativo });
}
function selo(ativo) {
  chrome.action.setBadgeText({ text: ativo ? "ON" : "" });
  chrome.action.setBadgeBackgroundColor({ color: "#6CCBFF" });
  chrome.action.setTitle({ title: ativo ? "Caixinha: tudo do YouTube vai para ela" : "Tocar na Caixinha" });
}
chrome.storage.sync.get("ativo").then((c) => selo(c.ativo));
chrome.storage.onChanged.addListener((m) => m.ativo && selo(m.ativo.newValue));
chrome.commands.onCommand.addListener(async (c, aba) => {
  if (c === "tocar") return alternar();
  if (c === "pagina") mandaLink((aba && aba.url) || (await chrome.tabs.query({ active: true, currentWindow: true }))[0]?.url);
});

// ---- links: video do YouTube toca no app de musica; qualquer outra pagina abre no navegador da caixinha
function mandaLink(url) {
  const id = idDoLink(url || "");
  if (id) return manda("/tocar", { video: id, t: 0, titulo: "" }).then(() => avisa("Tocando na caixinha.")).catch((e) => avisa(e.message));
  if (!/^https?:/i.test(url || "")) return avisa("Essa página não pode ser aberta na caixinha.");
  return manda("/link", { url }).then(() => avisa("Aberto na caixinha.")).catch((e) => avisa(e.message));
}

// botao direito: num link ou em qualquer lugar da pagina
chrome.runtime.onInstalled.addListener(async () => {
  await chrome.contextMenus.removeAll();
  chrome.contextMenus.create({ id: "link", title: "Abrir este link na caixinha", contexts: ["link"], targetUrlPatterns: ["http://*/*", "https://*/*"] });
  chrome.contextMenus.create({ id: "pagina", title: "Abrir esta página na caixinha", contexts: ["page", "selection", "video"], documentUrlPatterns: ["http://*/*", "https://*/*"] });
  confere();
  config().then((c) => { if (!c.chave) chrome.runtime.openOptionsPage(); });
});
chrome.contextMenus.onClicked.addListener((info) => mandaLink(info.menuItemId === "link" ? info.linkUrl : info.pageUrl));
