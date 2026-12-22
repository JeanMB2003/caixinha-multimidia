// Servidor FTP da caixinha: liga, protege, escolhe as pastas e mostra quem está conectado. A senha só aparece na hora em que é criada.
let ftpD = null, ftpSenha = '', ftpRelogio = null; const FTP_MODO = { rw: 'Ler e gravar', r: 'Só ler', '': 'Não mostrar' };
const FTP_PASTA = { 'Músicas': ['nota', 'Tocam na caixinha'], 'Papéis de parede': ['papel', 'Aparecem na lista de papéis'], 'Vídeos': ['yt', 'Vídeos guardados na caixinha'], Documentos: ['arq', 'Qualquer outro arquivo'], Imagens: ['photo', 'Fotos e capturas de tela'], Downloads: ['baixa', 'O que foi baixado na caixinha'] };
const campoSo = (rotulo, valor, ...r) => el('div', { class: 'pilha junta' }, el('span', { class: 'sub' }, rotulo), el('div', { class: 'linha caixa' }, el('span', { class: 'cresce' }, valor), r));
async function mudaFtp(d, dizer) { try { const r = await app.cxFtp(d); if (r.senha) ftpSenha = r.senha; delete r.senha; ftpD = r; recado(r.erro || dizer || 'Pronto'); } catch (e) { recado(erroLimpo(e)); } if (tela === 'ftp') desenha(); }
function leFtp() {
  clearTimeout(ftpRelogio); if (tela !== 'ftp') { ftpSenha = ''; return; }
  app.cxFtp().then((r) => { const mudou = JSON.stringify(r) !== JSON.stringify(ftpD); ftpD = r; if (mudou && tela === 'ftp' && !document.querySelector('dialog[open]')) desenha(); }).catch((e) => { if (tela === 'ftp' && !ftpD) { const n = document.querySelector('#ftpespera'); if (n) n.textContent = erroLimpo(e); } }).finally(() => { clearTimeout(ftpRelogio); ftpRelogio = setTimeout(leFtp, 4000); });
}
// um campo num quadro; devolve o texto ou null
function pedeTexto(t, texto, { valor = '', dica = '', ok = 'Salvar' } = {}) {
  return new Promise((r) => {
    const i = el('input', { type: 'text', value: valor, placeholder: dica, 'aria-label': t, maxlength: 60, autocomplete: 'off' }), d = el('dialog', { class: 'pergunta', 'aria-label': t }), fim = (v) => { d.close(); d.remove(); r(v); };
    i.onkeydown = (e) => { if (e.key === 'Enter') fim(i.value.trim()); }; d.oncancel = () => fim(null);
    d.append(el('h2', {}, t), nota(texto), i, el('div', { class: 'linha quebra dir1' }, bt('Cancelar', () => fim(null)), bt(ok, () => fim(i.value.trim()), null, true))); document.body.append(d); d.showModal(); i.focus(); i.select();
  });
}
async function trocaSenhaFtp() {
  const q = await pergunta('Trocar a senha do FTP?', 'Quem usa a senha atual vai precisar da nova.', [['minha', 'Escolher a minha'], ['cria', 'Criar uma forte']]); if (!q) return;
  if (q === 'cria') return mudaFtp({ nova_senha: true }, 'Senha criada. Copie agora.');
  const s = await pedeTexto('Sua senha para o FTP', 'Pelo menos 8 caracteres. Não use a senha de outro lugar.', { dica: 'Senha nova' }); if (s === null) return; if (s.length < 8) return recado('Use pelo menos 8 caracteres.');
  await mudaFtp({ nova_senha: true, senha: s }, 'Senha trocada'); ftpSenha = '';
}
function ftp(m) {
  const cab = (...r) => m.append(titulo('Servidor FTP', 'Acessa as pastas da caixinha de qualquer aparelho da casa', bt('Voltar aos arquivos', () => vai('arquivos'), 'left'), ...r));
  if (!cxOk()) { ftpD = null; cab(); m.append(cartao(nota('Conecte a caixinha para usar o servidor FTP.'))); return; }
  if (!ftpD) { cab(); m.append(cartao(el('span', { class: 'sub', id: 'ftpespera' }, 'Consultando a caixinha…'))); leFtp(); return; }
  clearTimeout(ftpRelogio); ftpRelogio = setTimeout(leFtp, 4000);
  const d = ftpD, host = est.config.caixinha.host, fim = `ftp://${host}:${d.porta}`, copia = (x, o) => botao('copia', 'Copiar ' + o, () => { app.copia(x); recado('Copiado'); }, 'redondo mini');
  const p = (i, k, a, b) => item(i, a, b, seletor(d[k], a, async () => { if (d[k] && k !== 'dorme' && !(await pergunta(k === 'seguro' ? 'Desligar a conexão segura?' : 'Aceitar fora da rede de casa?', k === 'seguro' ? 'A senha e os arquivos passam a viajar abertos pela rede. Só faça isso se o aparelho não aceitar FTPS.' : 'A caixinha passa a aceitar endereços de fora. Só tem efeito se o roteador também abrir a porta.', [['sim', 'Mudar assim mesmo', true]]))) return; mudaFtp({ [k]: !d[k] }); }));
  cab(d.ligado ? bt('Reiniciar servidor', () => mudaFtp({ ligado: true }, 'Servidor reiniciado'), 'restart') : null);
  m.append(duas([
    cartao(item('pasta', 'Servidor FTP', d.erro || (!d.instalado ? 'Falta o componente de FTP na caixinha' : d.ligado ? 'Ligado' : 'Desligado'), seletor(d.ligado, 'Servidor FTP', () => (d.instalado ? mudaFtp({ ligado: !d.ligado }, d.ligado ? 'FTP desligado' : 'FTP ligado') : recado('Falta o componente de FTP na caixinha')))),
      campoSo('Endereço', fim, copia(fim, 'endereço')), el('div', { class: 'meia' }, campoSo('Usuário', d.usuario, copia(d.usuario, 'usuário'), botao('edita', 'Trocar usuário', async () => { const u = await pedeTexto('Usuário do FTP', 'Letras e números, sem espaço.', { valor: d.usuario }); if (u && u !== d.usuario) mudaFtp({ usuario: u }, 'Usuário trocado'); }, 'redondo mini')), campoSo('Senha', ftpSenha || (d.tem_senha ? '••••••••' : 'Criada ao ligar'), ftpSenha ? copia(ftpSenha, 'senha') : null)),
      ftpSenha ? el('span', { class: 'sub', role: 'status' }, 'Copie a senha agora: depois de sair desta página ela não aparece mais.') : null,
      el('div', { class: 'linha quebra' }, bt('Trocar a senha', trocaSenhaFtp, 'lock'), bt('Abrir no celular ou outro PC', () => pergunta('Como conectar', `No aplicativo de arquivos (FileZilla, Solid Explorer, CX), crie uma conexão ${d.seguro ? 'FTPS explícita, chamada também de "FTP sobre TLS"' : 'FTP'}. Servidor ${host}, porta ${d.porta}, usuário ${d.usuario} e a senha daqui.${d.seguro ? ' Na primeira vez ele mostra o certificado da caixinha: é só aceitar. O Explorador do Windows não abre conexão segura.' : ''}`, [['ok', 'Entendi']]), 'resumo'))),
    cartao(el('h2', {}, 'Proteção'), p('escudo', 'seguro', 'Exigir conexão segura (FTPS)', 'A senha não viaja aberta pela rede'), p('home', 'so_casa', 'Só na rede de casa', 'Recusa endereços de fora'), p('snooze', 'dorme', 'Desligar sozinho', 'Depois de 1 h sem uso'))], [
    cartao(el('h2', {}, 'Pastas compartilhadas'), Object.keys(d.pastas).map((n) => { const [i, s] = FTP_PASTA[n] || ['pasta', ''], v = d.pastas[n]; return item(i, n, s, bt(FTP_MODO[v] || FTP_MODO[''], () => mudaFtp({ pastas: { ...d.pastas, [n]: { rw: 'r', r: '', '': 'rw' }[v] } }, `${n}: ${FTP_MODO[{ rw: 'r', r: '', '': 'rw' }[v]].toLowerCase()}`), 'restart')); }), nota('O sistema e as senhas da caixinha nunca aparecem aqui.')),
    cartao(el('h2', {}, 'Conectados agora'), d.quem.length ? d.quem.map((q) => item('tela', q.ip, q.fazendo)) : nota('Ninguém conectado.'))]));
}
