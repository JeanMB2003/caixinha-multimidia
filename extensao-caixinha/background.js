// Tocar na Caixinha - fala com a ponte da central (http://<ip>:8097). IP e chave ficam nas opcoes.
const PADRAO = { ip: "192.168.3.104", chave: "", pausarAqui: true };

async function config() {
  return Object.assign({}, PADRAO, await chrome.storage.sync.get(["ip", "chave", "pausarAqui"]));
}

async function manda(caminho, dados) {
  const c = await config();
  if (!c.chave) throw new Error("Falta a chave: abra as opções da extensão.");
  const r = await fetch(`http://${c.ip}:8097${caminho}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(Object.assign({ chave: c.chave }, dados)),
  });
  const d = await r.json().catch(() => ({}));
  if (!r.ok || !d.ok) throw new Error(d.erro || `Caixinha respondeu ${r.status}`);
  return d;
}

function idDoLink(u) {
  try {
    const url = new URL(u);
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

// mensagens do botao na pagina
chrome.runtime.onMessage.addListener((msg, _rem, responde) => {
  if (msg.tipo === "tocar") {
    manda("/tocar", { video: msg.video, t: msg.t, titulo: msg.titulo })
      .then(() => responde({ ok: true }))
      .catch((e) => responde({ ok: false, erro: e.message }));
    return true;
  }
  if (msg.tipo === "controle") {
    manda("/controle", { acao: msg.acao })
      .then(() => responde({ ok: true }))
      .catch((e) => responde({ ok: false, erro: e.message }));
    return true;
  }
  if (msg.tipo === "config") {
    config().then(responde);
    return true;
  }
  if (msg.tipo === "alternar") {
    alternar();
  }
});

// ---- interruptor: ativado = todo video do YouTube / YT Music vai para a caixinha (o PC nao toca)
async function alternar() {
  const { ativo } = await chrome.storage.sync.get("ativo");
  await chrome.storage.sync.set({ ativo: !ativo });
}
function selo(ativo) {
  chrome.action.setBadgeText({ text: ativo ? "ON" : "" });
  chrome.action.setBadgeBackgroundColor({ color: "#2f6fe4" });
  chrome.action.setTitle({ title: ativo ? "Caixinha: ATIVADA (clique para desativar)" : "Caixinha: desativada (clique para ativar)" });
}
chrome.storage.sync.get("ativo").then((c) => selo(c.ativo));
chrome.storage.onChanged.addListener((m) => m.ativo && selo(m.ativo.newValue));
chrome.action.onClicked.addListener(alternar);
chrome.commands.onCommand.addListener((c) => c === "tocar" && alternar());

// botao direito num link de video: "Tocar na Caixinha"
chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({
    id: "tocar-link",
    title: "Tocar na Caixinha",
    contexts: ["link"],
    targetUrlPatterns: ["*://*.youtube.com/*", "*://youtu.be/*", "*://music.youtube.com/*"],
  });
  chrome.storage.sync.get("chave").then((c) => { if (!c.chave) chrome.runtime.openOptionsPage(); });
});
chrome.contextMenus.onClicked.addListener((info) => {
  const id = idDoLink(info.linkUrl);
  if (!id) return avisa("Esse link não é de um vídeo.");
  manda("/tocar", { video: id, t: 0, titulo: "" })
    .then(() => avisa("Tocando na caixinha."))
    .catch((e) => avisa(e.message));
});
