// Liga o Chromium à caixinha (programa /usr/local/bin/caixinha-navegador): downloads na barra e a janela de busca.
// Nada sai da caixinha: a conversa é por um soquete local.
let porta = null, anda = null;
const fala = (o) => { try { if (porta) porta.postMessage(o); } catch { porta = null; } };

function liga() {
  if (porta) return;
  try {
    porta = chrome.runtime.connectNative('br.caixinha.navegador');
    porta.onMessage.addListener((m) => { const f = faz[m.f]; if (f) Promise.resolve(f(m)).catch(() => fala({ t: 'falha', f: m.f, id: m.id, u: m.u })); });
    porta.onDisconnect.addListener(() => { void chrome.runtime.lastError; porta = null; });
    conta(); ondeBusca();
  } catch { porta = null; }
}

// ---- downloads
const estado = (d) => (d.state === 'complete' ? 'ok' : d.state === 'interrupted' ? (d.error === 'USER_CANCELED' ? 'c' : 'e') : d.paused ? 'p' : 'b');
async function conta() {
  const l = (await chrome.downloads.search({ orderBy: ['-startTime'], limit: 20 })).filter((d) => d.state === 'in_progress' || (d.state === 'interrupted' && Date.now() - Date.parse(d.startTime) < 864e5));
  fala({ t: 'baixa', l: l.map((d) => ({ id: d.id, p: d.filename, st: estado(d), f: d.bytesReceived, t: Math.max(d.totalBytes, d.fileSize, 0), pode: d.canResume })) });
  clearTimeout(anda); anda = l.some((d) => estado(d) === 'b') ? setTimeout(conta, 500) : null;
}
chrome.downloads.onCreated.addListener(() => { liga(); conta(); });
chrome.downloads.onChanged.addListener(conta);
chrome.downloads.onErased.addListener(conta);

// ---- busca: uma janela só, aberta pela caixinha com "cxb=1" no endereço
const guardada = async () => (await chrome.storage.session.get('busca')).busca || null;      // { janela, aba }
const ehBusca = (u) => { try { const x = new URL(u); return /(^|\.)google\.[a-z.]+$/.test(x.hostname) && /^\/(search|sorry|webhp)?\/?/.test(x.pathname) && (x.pathname === '/' || /^\/(search|sorry|webhp)/.test(x.pathname)); } catch { return true; } };
async function ondeBusca(aba) {
  const g = await guardada(); if (!g) return;
  const t = aba || await chrome.tabs.get(g.aba).catch(() => null); if (!t) return fala({ t: 'busca', u: '' });
  if (t.url && t.url !== 'about:blank') fala({ t: 'busca', u: t.url, nome: t.title || '', site: !ehBusca(t.url), carrega: t.status === 'loading' });
}
chrome.tabs.onUpdated.addListener(async (id, _m, t) => {
  let g = await guardada();
  if (/[?&]cxb=1/.test(t.url || t.pendingUrl || '') && (!g || g.aba !== id)) { g = { janela: t.windowId, aba: id }; await chrome.storage.session.set({ busca: g }); liga(); }
  if (g && g.aba === id) ondeBusca(t);
});
// resultado que pediu aba nova: abre na mesma janela, para ela crescer em vez de sumir para outro lugar
chrome.tabs.onCreated.addListener(async (t) => {
  const g = await guardada(); if (!g || t.openerTabId !== g.aba || t.id === g.aba) return;
  const vai = async (u) => { await chrome.tabs.update(g.aba, { url: u }); await chrome.tabs.remove(t.id); };
  if (/^https?:/.test(t.pendingUrl || t.url || '')) return vai(t.pendingUrl || t.url);
  const f = (id, m) => { if (id !== t.id || !/^https?:/.test(m.url || '')) return; chrome.tabs.onUpdated.removeListener(f); vai(m.url); }; chrome.tabs.onUpdated.addListener(f);
});
chrome.tabs.onRemoved.addListener(async (id) => { const g = await guardada(); if (g && g.aba === id) { await chrome.storage.session.remove('busca'); fala({ t: 'busca', u: '' }); } });

// ---- o que a caixinha pede
const faz = {
  pausa: (m) => chrome.downloads.pause(m.id),
  continua: async (m) => { const [d] = await chrome.downloads.search({ id: m.id }); if (d.state === 'in_progress' || d.canResume) return chrome.downloads.resume(m.id); return faz.denovo(m); },
  cancela: async (m) => { await chrome.downloads.cancel(m.id); const [d] = await chrome.downloads.search({ id: m.id }); if (d && d.error !== 'USER_CANCELED') await chrome.downloads.erase({ id: m.id }); },
  denovo: async (m) => { const [d] = await chrome.downloads.search({ id: m.id }); if (!d) throw 0; await chrome.downloads.download({ url: d.finalUrl || d.url }); await chrome.downloads.erase({ id: m.id }); },
  esquece: (m) => chrome.downloads.erase({ id: m.id }),
  conta: () => conta(),
  vai: async (m) => { const g = await guardada(); if (!g) throw 0; await chrome.tabs.update(g.aba, { url: m.u }); },
  // de volta aos resultados: pelo histórico, que é na hora; só pesquisa de novo se não achar por ali
  resultados: async (m) => {
    const g = await guardada(); if (!g) throw 0;
    for (let i = 0; i < 6; i++) {
      const de = (await chrome.tabs.get(g.aba)).url;
      try { await chrome.tabs.goBack(g.aba); } catch { break; }
      let u = de; for (let k = 0; k < 16 && u === de; k++) { await new Promise((r) => setTimeout(r, 60)); u = (await chrome.tabs.get(g.aba)).url; }
      if (u === de) break;
      if (ehBusca(u)) return ondeBusca();
    }
    await chrome.tabs.update(g.aba, { url: m.u });
  },
  // link pedido pela caixinha: aba nova na janela de sempre (nunca na da busca, que não tem abas)
  abre: async (m) => {
    const l = await chrome.windows.getAll({ windowTypes: ['normal'] }), w = l.find((x) => x.focused) || l[l.length - 1];
    if (!w) return chrome.windows.create({ url: m.u });
    await chrome.tabs.create({ windowId: w.id, url: m.u, active: true }); await chrome.windows.update(w.id, { focused: true });
  },
  volta: async () => { const g = await guardada(); if (g) await chrome.tabs.goBack(g.aba); },
};
chrome.alarms.create('liga', { periodInMinutes: 0.5 }); chrome.alarms.onAlarm.addListener(liga);
chrome.runtime.onStartup.addListener(liga); chrome.runtime.onInstalled.addListener(liga); liga();
