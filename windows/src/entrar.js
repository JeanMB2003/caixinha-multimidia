// Login no Home Assistant na página dele mesmo (OAuth). O app nunca vê a senha, só recebe a permissão.
const { BrowserWindow } = require('electron'), crypto = require('node:crypto');
const { ficha, pagina, limpaHA, VOLTA } = require('./ha');
let aberta = null;
async function entrar(endereco, pai) {
  let url; try { url = limpaHA(endereco); } catch { throw new Error('Endereço inválido'); }
  if (!url) throw new Error('Digite o endereço do Home Assistant');
  await fetch(url + '/auth/providers', { signal: AbortSignal.timeout(6000) }).catch(() => { throw new Error('O Home Assistant não respondeu nesse endereço'); });
  if (aberta) aberta.destroy();
  const sinal = crypto.randomBytes(16).toString('hex');
  const codigo = await new Promise((ok, erro) => {
    // sessão só na memória: ao fechar, nada do login fica guardado aqui
    const w = (aberta = new BrowserWindow({ width: 480, height: 700, parent: pai || undefined, autoHideMenuBar: true, backgroundColor: '#0E1424', title: 'Entrar no Home Assistant', webPreferences: { partition: 'entrar-' + sinal, sandbox: true, contextIsolation: true, nodeIntegration: false } }));
    const olha = (e, u) => {
      if (!u.startsWith(VOLTA)) return; e.preventDefault();
      const q = new URL(u).searchParams; if (q.get('state') !== sinal) erro(new Error('A resposta do login não confere')); else if (q.get('code')) ok(q.get('code')); else erro(new Error('O login foi cancelado'));
      setImmediate(() => { if (!w.isDestroyed()) w.destroy(); });
    };
    w.webContents.on('will-redirect', olha); w.webContents.on('will-navigate', olha);
    w.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
    w.on('closed', () => { if (aberta === w) aberta = null; erro(new Error('O login foi cancelado')); });
    w.loadURL(pagina(url, sinal)).catch(() => {});
  });
  const f = await ficha(url, { grant_type: 'authorization_code', code: codigo });
  return { url, refresh: f.refresh_token };
}
const sair = (url, refresh) => fetch(url + '/auth/revoke', { method: 'POST', body: new URLSearchParams({ token: refresh }), signal: AbortSignal.timeout(5000) });
module.exports = { entrar, sair };
