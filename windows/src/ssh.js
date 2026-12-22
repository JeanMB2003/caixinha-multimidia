// Terminal da caixinha (SSH): a chave nasce neste PC e nunca sai dele; a caixinha recebe só a parte pública e por quanto tempo vale.
const { app } = require('electron'), fs = require('node:fs'), path = require('node:path'), { execFile, spawn } = require('node:child_process');
module.exports = ({ trata, cx }) => {
  const pasta = path.join(app.getPath('userData'), 'ssh'), chave = path.join(pasta, 'chave'), conf = path.join(pasta, 'config'), sys = path.join(process.env.SystemRoot || 'C:\\Windows', 'System32');
  const roda = (a) => new Promise((r, n) => execFile(path.join(sys, 'OpenSSH', 'ssh-keygen.exe'), a, { windowsHide: true }, (e) => (e ? n(new Error(e.code === 'ENOENT' ? 'Falta o Cliente OpenSSH do Windows (Configurações, Recursos opcionais)' : 'Não consegui criar a chave deste PC')) : r())));
  const barra = (p) => p.replace(/\\/g, '/'), comando = () => `ssh -F "${conf}" caixinha`;
  async function prepara(d) { // só fala com esta caixinha: a identidade dela veio pela conexão já pareada
    fs.mkdirSync(pasta, { recursive: true }); if (!/^ssh-ed25519 [\w+/=]+$/.test(d.host) || !/^[a-z][\w-]*$/.test(d.usuario)) throw new Error('A caixinha não disse quem é');
    fs.writeFileSync(path.join(pasta, 'conhecidos'), `caixinha ${d.host}\n`);
    fs.writeFileSync(conf, `Host caixinha\n  HostName ${cx.par.host}\n  User ${d.usuario}\n  HostKeyAlias caixinha\n  IdentityFile "${barra(chave)}"\n  IdentitiesOnly yes\n  UserKnownHostsFile "${barra(path.join(pasta, 'conhecidos'))}"\n  StrictHostKeyChecking yes\n  PasswordAuthentication no\n`);
  }
  const le = () => cx.pede('GET', '/pc/ssh'), mostra = (d) => ({ pode: d.pode, quem: d.quem, comando: fs.existsSync(conf) ? comando() : '' });
  trata('ssh', async (_e, d) => {
    if (!d) return mostra(await le());
    if (d.tira) return mostra(await cx.pede('POST', '/pc/ssh', { dados: { tira: String(d.tira) } }));
    if (![0, 1, 8].includes(d.horas)) throw new Error('Pedido inválido');
    fs.mkdirSync(pasta, { recursive: true }); if (!fs.existsSync(chave) || !fs.existsSync(chave + '.pub')) { fs.rmSync(chave, { force: true }); await roda(['-q', '-t', 'ed25519', '-N', '', '-C', 'caixinha', '-f', chave]); }
    const r = await cx.pede('POST', '/pc/ssh', { dados: { chave: fs.readFileSync(chave + '.pub', 'utf8').split(' ').slice(0, 2).join(' ').trim(), horas: d.horas } }); await prepara(r); return mostra(r);
  });
  trata('sshAbre', async () => {
    const d = await le(); if (!d.quem.some((q) => q.eu)) throw new Error('Ligue o terminal primeiro'); await prepara(d);
    // o terminal novo do Windows, se houver; senão, a janela de sempre
    const args = ['-F', conf, 'caixinha'], ssh = path.join(sys, 'OpenSSH', 'ssh.exe'), wt = path.join(process.env.LOCALAPPDATA || '', 'Microsoft', 'WindowsApps', 'wt.exe'); let temWt = false; try { fs.lstatSync(wt); temWt = true; } catch { /* sem ele */ }
    const p = temWt ? spawn(wt, ['new-tab', '--title', 'Caixinha', ssh, ...args], { detached: true, stdio: 'ignore' }) : spawn(path.join(sys, 'conhost.exe'), [ssh, ...args], { detached: true, stdio: 'ignore' });
    await new Promise((r, n) => { p.once('spawn', r); p.once('error', () => n(new Error('O terminal do Windows não abriu'))); }); p.unref();
  });
};
