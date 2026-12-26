// Acesso ao Home Assistant de versões antigas do app: não se entra mais por aqui, só dá para sair.
const sair = (url, refresh) => fetch(url + '/auth/revoke', { method: 'POST', body: new URLSearchParams({ token: refresh }), signal: AbortSignal.timeout(5000) });
module.exports = { sair };
