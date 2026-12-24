// Monta a cópia que a pessoa usa (Caixinha.exe), separada desta pasta de trabalho: mexer aqui não mexe no app aberto.
// node monta.js [destino]
const fs = require('node:fs'), path = require('node:path'), { execFileSync } = require('node:child_process');
const aqui = __dirname, destino = path.resolve(process.argv[2] || path.join(aqui, '..', 'Caixinha')), dist = path.join(aqui, 'node_modules', 'electron', 'dist');
for (const f of [...fs.readdirSync(path.join(aqui, 'src')).filter((x) => x.endsWith('.js')).map((x) => 'src/' + x), ...fs.readdirSync(path.join(aqui, 'ui')).filter((x) => x.endsWith('.js')).map((x) => 'ui/' + x)]) execFileSync(process.execPath, ['--check', path.join(aqui, f)]);
// com o app aberto não se troca nada: foi isso que congelou a câmera nos avisos
if (fs.existsSync(path.join(destino, 'Caixinha.exe')) && execFileSync('tasklist.exe', ['/fi', 'imagename eq Caixinha.exe', '/fo', 'csv', '/nh'], { encoding: 'utf8' }).includes('Caixinha.exe')) { console.error('O Caixinha está aberto. Feche pela bandeja (Sair) e rode de novo.'); process.exit(2); }
// teclado e mouse: compilado aqui mesmo, com o compilador que já vem no Windows
const ENT = path.join(aqui, 'nativo', 'entrada.exe'); if (!fs.existsSync(ENT)) execFileSync(path.join(process.env.WINDIR, 'Microsoft.NET', 'Framework64', 'v4.0.30319', 'csc.exe'), ['/nologo', '/optimize+', '/target:exe', '/out:' + ENT, path.join(aqui, 'nativo', 'entrada.cs')], { stdio: 'inherit' });
// ícone e nome da Caixinha dentro do programa (senão a barra de tarefas mostra o átomo do Electron)
const MARCA = path.join(aqui, 'nativo', 'marca.exe'); if (!fs.existsSync(MARCA)) execFileSync(path.join(process.env.WINDIR, 'Microsoft.NET', 'Framework64', 'v4.0.30319', 'csc.exe'), ['/nologo', '/optimize+', '/target:exe', '/out:' + MARCA, path.join(aqui, 'nativo', 'marca.cs')], { stdio: 'inherit' });
const versao = fs.readFileSync(path.join(dist, 'version'), 'utf8').trim(), marca = path.join(destino, 'version');
if (!fs.existsSync(marca) || fs.readFileSync(marca, 'utf8').trim() !== versao || !fs.existsSync(path.join(destino, 'Caixinha.exe'))) {
  fs.mkdirSync(destino, { recursive: true });
  for (const f of fs.readdirSync(dist)) if (f !== 'electron.exe') fs.cpSync(path.join(dist, f), path.join(destino, f), { recursive: true });
  fs.copyFileSync(path.join(dist, 'electron.exe'), path.join(destino, 'Caixinha.exe')); fs.rmSync(path.join(destino, 'resources', 'default_app.asar'), { force: true });
}
execFileSync(MARCA, [path.join(destino, 'Caixinha.exe'), path.join(aqui, 'ui', 'icone.ico'), 'Caixinha', JSON.parse(fs.readFileSync(path.join(aqui, 'package.json'), 'utf8')).version], { stdio: 'inherit' });
const novo = path.join(destino, 'resources', 'app-novo'), app = path.join(destino, 'resources', 'app');
fs.rmSync(novo, { recursive: true, force: true }); fs.mkdirSync(novo, { recursive: true });
for (const p of ['src', 'ui', 'nativo', 'modelos']) if (fs.existsSync(path.join(aqui, p))) fs.cpSync(path.join(aqui, p), path.join(novo, p), { recursive: true, filter: (f) => !/(entrada-antes|marca)\.exe$/.test(f) && !(process.env.SEM_PAPEIS && /[\\/]papeis[\\/]/.test(f)) });
const ext = [path.join(aqui, '..', 'extensao-caixinha'), path.join(aqui, '..', 'caixinha-multimidia', 'repo-sync', 'extensao-caixinha')].find((x) => fs.existsSync(x)) || ''; if (fs.existsSync(ext)) fs.cpSync(ext, path.join(novo, 'extensao'), { recursive: true, filter: (f) => !/config\.json$/.test(f) }); // sem a chave de ninguém
const pk = JSON.parse(fs.readFileSync(path.join(aqui, 'package.json'), 'utf8')); delete pk.devDependencies; delete pk.scripts;
for (const d of Object.keys(pk.dependencies || {})) fs.cpSync(path.join(aqui, 'node_modules', d), path.join(novo, 'node_modules', d), { recursive: true });
fs.writeFileSync(path.join(novo, 'package.json'), JSON.stringify(pk, null, 2));
fs.rmSync(app, { recursive: true, force: true }); fs.renameSync(novo, app);
console.log('pronto', destino, pk.version);
