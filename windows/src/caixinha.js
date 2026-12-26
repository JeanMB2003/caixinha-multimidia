// Fala com o conector da caixinha (HTTPS, porta 8098). Ao parear guarda o certificado dela; depois só aceita aquele.
const { EventEmitter } = require('node:events');
const https = require('node:https'), tls = require('node:tls'), net = require('node:net'), os = require('node:os'), fs = require('node:fs');
const PORTA = 8098;

function certificado(host) {
  return new Promise((ok, erro) => {
    const s = tls.connect({ host, port: PORTA, rejectUnauthorized: false, timeout: 5000 }, () => {
      const c = s.getPeerCertificate(); s.end();
      ok('-----BEGIN CERTIFICATE-----\n' + c.raw.toString('base64').match(/.{1,64}/g).join('\n') + '\n-----END CERTIFICATE-----\n');
    });
    s.on('timeout', () => s.destroy(new Error('tempo'))); s.on('error', () => erro(new Error('A caixinha não respondeu nesse endereço')));
  });
}
function pede(agente, host, metodo, caminho, { chave, dados, foto, ms = 8000, bruto } = {}) {
  return new Promise((ok, erro) => {
    const corpo = foto || (dados ? Buffer.from(JSON.stringify(dados)) : null);
    const r = https.request({ agent: agente, host, port: PORTA, method: metodo, path: caminho, timeout: ms,
      headers: { ...(chave ? { Authorization: 'Bearer ' + chave } : {}), ...(corpo ? { 'Content-Type': foto ? 'image/jpeg' : 'application/json', 'Content-Length': corpo.length } : {}) } }, (res) => {
      const p = []; res.on('data', (x) => p.push(x)); res.on('error', erro);
      res.on('end', () => {
        const b = Buffer.concat(p); if (bruto && res.statusCode === 200) return ok(b);
        let d = {}; try { d = JSON.parse(b.toString('utf8')); } catch { /* sem corpo */ }
        if (res.statusCode === 200) return ok(d);
        erro(Object.assign(new Error(d.erro || 'A caixinha respondeu com erro ' + res.statusCode), { codigo: res.statusCode, dados: d }));
      });
    });
    r.on('timeout', () => r.destroy(new Error('A caixinha demorou para responder')));
    r.on('error', (e) => erro(e.code ? Object.assign(new Error(/CERT|SELF_SIGNED|SIGNATURE/.test(e.code) ? 'O certificado da caixinha mudou. Conecte de novo.' : 'Sem conexão com a caixinha'), { rede: true }) : e));
    if (corpo) r.write(corpo); r.end();
  });
}
const agenteDe = (cert) => new https.Agent({ keepAlive: true, maxSockets: 6, ca: cert, checkServerIdentity: () => undefined });

class Caixinha extends EventEmitter {
  constructor() { super(); this.estado = 'sem-par'; this.dados = null; this.olhando = false; this.tem = {}; this.temEm = 0; }
  muda(e, detalhe = '') { if (this.estado !== e || this.detalhe !== detalhe) { this.estado = e; this.detalhe = detalhe; this.emit('mudou'); } }
  // procura nos endereços vizinhos deste PC (só quando a pessoa pede)
  async procura() {
    const redes = Object.values(os.networkInterfaces()).flat().filter((i) => i.family === 'IPv4' && !i.internal && /^(10|192\.168|172\.(1[6-9]|2\d|3[01]))\./.test(i.address));
    const ips = [...new Set(redes.map((i) => i.address.replace(/\d+$/, '')))].slice(0, 3).flatMap((b) => Array.from({ length: 254 }, (_, n) => b + (n + 1)));
    const vivos = (await Promise.all(ips.map((ip) => new Promise((ok) => { const s = net.connect({ host: ip, port: PORTA, timeout: 1500 }); const fim = (v) => { s.destroy(); ok(v && ip); }; s.on('connect', () => fim(true)); s.on('error', () => fim(false)); s.on('timeout', () => fim(false)); })))).filter(Boolean);
    const achou = await Promise.all(vivos.map(async (ip) => { try { const i = await pede(agenteDe(await certificado(ip)), ip, 'GET', '/pc/info', { ms: 3000 }); return i.id ? { ...i, host: ip } : null; } catch { return null; } }));
    return achou.filter(Boolean);
  }
  // o que a pessoa colou ou digitou: IP:8098/casa/CÓDIGO, ou só o endereço (aí o código aparece na tela da caixinha)
  static lugarCasa(t) { const m = /^([a-z0-9](?:[\w.-]*[a-z0-9])?)(?::(\d+))?(?:\/(?:casa\/(\d{6}))?\/?)?$/i.exec(String(t || '').trim().replace(/^https?:\/\//i, '')); if (!m || (m[2] && Number(m[2]) !== PORTA)) throw new Error('Cole o link inteiro, ou digite só o endereço da caixinha'); return { host: m[1], codigo: m[3] || '' }; }
  async pedeCodigo(host, modo) {
    host = String(host || '').trim().replace(/^https?:\/\//, '').replace(/[:/].*$/, ''); if (!host) throw new Error('Digite o endereço da caixinha');
    const cert = await certificado(host); this.novo = { host, cert };
    await pede(agenteDe(cert), host, 'POST', '/pc/codigo', { dados: { nome: os.hostname(), ...(modo ? { modo } : {}) } });
  }
  async pareia(codigo) {
    if (!this.novo) throw new Error('Peça um código primeiro');
    const { host, cert } = this.novo, r = await pede(agenteDe(cert), host, 'POST', '/pc/parear', { dados: { codigo: String(codigo).replace(/\D/g, ''), nome: os.hostname() } });
    this.novo = null; return { host, cert, chave: r.chave, id: r.id, nome: r.nome };
  }
  // chave só para a Casa e as câmeras. Caixinha antiga não conhece o modo e daria acesso inteiro: devolve a chave e avisa
  async pareiaCasa(codigo) {
    if (!this.novo) throw new Error('Cole o link de novo');
    const { host, cert } = this.novo, ag = agenteDe(cert), r = await pede(ag, host, 'POST', '/pc/parear', { dados: { codigo: String(codigo).replace(/\D/g, ''), nome: os.hostname(), modo: 'casa' } });
    if (r.modo !== 'casa') { await pede(ag, host, 'POST', '/pc/sair', { chave: r.chave, dados: {} }).catch(() => {}); throw new Error('Atualize a caixinha para usar o link da Casa'); }
    this.novo = null; return { host, cert, chave: r.chave, id: r.id, nome: r.nome };
  }
  async entraCasa(texto) { // { falta: true }: ainda precisa do código que apareceu na tela dela
    const { host, codigo } = Caixinha.lugarCasa(texto); if (!codigo) { await this.pedeCodigo(host, 'casa'); return { falta: true }; }
    this.novo = { host, cert: await certificado(host) }; return this.pareiaCasa(codigo);
  }
  liga(par) {
    this.desliga(); this.par = par; if (!par) return this.muda('sem-par');
    this.agente = agenteDe(par.cert); this.vivo = true; this.muda('conectando'); this.laco();
  }
  pede(m, c, o = {}) { if (!this.par) return Promise.reject(new Error('Conecte a caixinha primeiro')); return pede(this.agente, this.par.host, m, c, { chave: this.par.chave, ...o }).catch((e) => { if (e.codigo === 401 && this.vivo && c !== '/pc/estado') this.laco(); throw e; }); } // removido lá: confere na hora
  async laco() {
    clearTimeout(this.relogio); const vez = (this.vez = (this.vez || 0) + 1);
    try {
      const d = await this.pede('GET', '/pc/estado', { ms: 6000 }); if (vez !== this.vez) return;
      this.dif = Date.now() / 1000 - d.agora; const nova = JSON.stringify({ ...d, agora: 0 });
      if (d.capa !== this.capaId) { this.capaId = d.capa; const b = d.capa ? await this.pede('GET', '/pc/capa', { bruto: true }).catch(() => null) : null; if (vez !== this.vez) return; this.capa = b && b.length ? 'data:image/jpeg;base64,' + b.toString('base64') : ''; this.antes = ''; }
      this.dados = d; const mudou = nova !== this.antes; this.antes = nova; this.muda('conectada'); if (mudou) this.emit('mudou'); if (!this.soCasa && Date.now() - this.temEm > 20000) this.oQueTem(vez);
    } catch (e) { if (vez !== this.vez) return; if (e.codigo === 401) { this.vivo = false; this.muda('recusada', 'A caixinha não reconhece mais este PC'); return; } this.muda('caiu', e.message); }
    if (this.vivo) this.relogio = setTimeout(() => this.laco(), this.estado !== 'conectada' ? 5000 : this.olhando ? 1500 : 15000);
  }
  // o que esta caixinha tem agora: placa de Wi-Fi e acesso ao Proxmox. Versão antiga (404) não sabe dizer
  async oQueTem(vez) {
    this.temEm = Date.now(); let t; try { t = await this.pede('GET', '/pc/tem'); } catch (e) { if (e.codigo !== 404) return; t = {}; }
    if (vez !== undefined && !this.par) return; const n = { wifi: t.wifi === undefined ? undefined : !!t.wifi, proxmox: t.proxmox === undefined ? undefined : !!t.proxmox, papel: t.papel, nomes: t.nomes, arquivos2: !!t.arquivos2, ssh: !!t.ssh };
    if (JSON.stringify(n) !== JSON.stringify(this.tem)) { this.tem = n; this.emit('tem'); }
  }
  async papel(d) { const r = await this.pede(d ? 'POST' : 'GET', '/pc/papel', { dados: d, ms: 12000 }); if (d) this.oQueTem(); return r; }
  async papelFoto(b) { const r = await this.pede('PUT', '/pc/papel', { foto: b, ms: 30000 }); this.oQueTem(); return r; }
  nome(id, nome) { return this.pede('POST', '/pc/nome', { dados: { id, nome } }); }
  anotaNome(id, nome) { if (!this.tem.nomes) return; const n = { ...this.tem.nomes }; if (nome) n[id] = nome; else delete n[id]; this.tem = { ...this.tem, nomes: n }; }
  papelImagem(id) { return this.pede('GET', '/pc/papel/imagem?p=' + encodeURIComponent(id), { bruto: true, ms: 15000 }); }
  async texto(t) { try { return await this.pede('POST', '/pc/texto', { dados: { texto: String(t).slice(0, 5000) } }); } catch (e) { throw e.codigo === 404 ? new Error('Atualize a caixinha para receber textos') : e; } }
  ftp(d) { return this.pede(d ? 'POST' : 'GET', '/pc/ftp', { dados: d, ms: 15000 }); }
  // serviços da caixinha: sem nada = lista; { testar: [ids] }; { id, valores } grava. Senha nunca vem, só se existe
  servicos(d) { return !d ? this.pede('GET', '/pc/servicos') : d.testar ? this.pede('POST', '/pc/servicos/testar', { dados: { ids: d.testar }, ms: 25000 }) : this.pede('POST', '/pc/servicos', { dados: { id: d.id, valores: d.valores }, ms: 25000 }); }
  prefs(d) { return this.pede(d ? 'POST' : 'GET', '/pc/preferencias', { dados: d }); }
  ajustes(d) { return this.pede(d ? 'POST' : 'GET', '/pc/ajustes', { dados: d, ms: d && ['procurar_versao', 'backup'].includes(d.chave) ? 45000 : 12000 }); }
  sistema(d) { return d ? this.pede('POST', '/pc/sistema', { dados: d, ms: 15000 }) : this.pede('GET', '/pc/sistema', { ms: 15000 }); }
  wifi(d) { return d && d.op ? this.pede('POST', '/pc/wifi', { dados: d, ms: 75000 }) : this.pede('GET', '/pc/wifi' + (d && d.procura ? '?p=procura' : ''), { ms: 35000 }); }
  olha(sim) { if (this.olhando === sim) return; this.olhando = sim; if (sim && this.vivo) this.laco(); }
  async comando(comando, valor = '') { const r = await this.pede('POST', '/pc/comando', { dados: { comando, valor } }); clearTimeout(this.relogio); this.relogio = setTimeout(() => this.laco(), 350); return r; }
  // teclado e mouse: conexão aberta, uma linha por gesto (tela_pc.py). aoOuvir(linha), aoFim(motivo)
  entrada(aoOuvir, aoFim) {
    if (!this.par) throw new Error('Conecte a caixinha primeiro');
    let cab = '', pronto = false, fim = false, fila = []; const acaba = (m) => { if (!fim) { fim = true; s.destroy(); aoFim(m); } };
    const s = tls.connect({ host: this.par.host, port: PORTA, ca: this.par.cert, checkServerIdentity: () => undefined, timeout: 6000 }, () => s.write(`POST /pc/entrada HTTP/1.1\r\nHost: caixinha\r\nAuthorization: Bearer ${this.par.chave}\r\nContent-Length: 0\r\n\r\n`));
    s.setNoDelay(true); s.setEncoding('utf8'); s.on('timeout', () => acaba('A caixinha parou de responder')); s.on('error', () => acaba('Sem conexão com a caixinha')); s.on('close', () => acaba('A caixinha fechou a conexão'));
    s.on('data', (t) => {
      cab += t;
      if (!pronto) { const i = cab.indexOf('\r\n\r\n'); if (i < 0) return; if (!/^HTTP\/1\.1 101/.test(cab)) { let m = ''; try { m = JSON.parse(cab.slice(i + 4)).erro; } catch { /* sem corpo */ } return acaba(m || 'A caixinha não aceitou o teclado e o mouse'); } pronto = true; cab = cab.slice(i + 4); if (fila.length) s.write(fila.join('\n') + '\n'); fila = null; }
      const l = cab.split('\n'); cab = l.pop(); l.forEach((x) => x && aoOuvir(x));
    });
    return { manda: (l) => { if (fim) return; if (pronto) s.write(l + '\n'); else if (fila.length < 2000) fila.push(l); }, fecha: () => { fim = true; s.end(); } };
  }
  // tela ao vivo em H.264; devolve como parar. aoDado(Buffer), aoFim(motivo)
  tela(aoComeco, aoDado, aoFim) {
    if (!this.par) throw new Error('Conecte a caixinha primeiro');
    let fim = false; const acaba = (m) => { if (!fim) { fim = true; r.destroy(); aoFim(m); } };
    const r = https.request({ host: this.par.host, port: PORTA, path: '/pc/tela', ca: this.par.cert, checkServerIdentity: () => undefined, agent: false, headers: { Authorization: 'Bearer ' + this.par.chave } }, (res) => {
      if (res.statusCode !== 200) { let t = ''; res.on('data', (x) => { t += x; }); res.on('end', () => { let m; try { m = JSON.parse(t).erro; } catch { /* sem corpo */ } acaba(m || 'A tela não abriu'); }); return; }
      aoComeco((res.headers['x-tela'] || '0 0 0').split(' ').map(Number)); res.on('data', (b) => { if (!fim) aoDado(b); }); res.on('close', () => acaba('A tela da caixinha fechou'));
    });
    r.setTimeout(0); const demora = setTimeout(() => acaba('A caixinha demorou para mostrar a tela'), 12000); r.on('response', () => clearTimeout(demora)); r.on('close', () => clearTimeout(demora));
    r.on('error', () => acaba('Sem conexão com a caixinha')); r.end(); return () => { fim = true; r.destroy(); };
  }
  // arquivos: vão e vêm em pedaços, sem carregar tudo na memória. aoAndar(bytes já copiados)
  leva(de, para, aoAndar, sinal) {
    return new Promise((ok, erro) => {
      const tam = fs.statSync(de).size, r = https.request({ agent: this.agente, host: this.par.host, port: PORTA, method: 'PUT', path: '/pc/arquivo?p=' + encodeURIComponent(para), signal: sinal, headers: { Authorization: 'Bearer ' + this.par.chave, 'Content-Type': 'application/octet-stream', 'Content-Length': tam } }, (res) => { let t = ''; res.on('data', (x) => { t += x; }); res.on('end', () => { let d = {}; try { d = JSON.parse(t); } catch { /* sem corpo */ } res.statusCode === 200 ? ok() : erro(new Error(d.erro || 'A caixinha não aceitou o arquivo')); }); });
      const f = fs.createReadStream(de, { end: Math.max(0, tam - 1) }); let n = 0; f.on('data', (b) => { n += b.length; aoAndar(n); }); f.on('error', (e) => { r.destroy(); erro(new Error('Não deu para ler ' + de + ': ' + e.code)); });
      r.setTimeout(60000, () => r.destroy(new Error('tempo'))); r.on('error', (e) => { f.destroy(); erro(new Error(e.name === 'AbortError' ? 'Cópia cancelada' : 'A conexão caiu no meio da cópia')); }); if (tam) f.pipe(r); else { f.destroy(); r.end(); }
    });
  }
  traz(de, para, aoAndar, sinal) {
    return new Promise((ok, erro) => {
      const tmp = para + '.parte', limpa = (m) => { fs.rm(tmp, { force: true }, () => erro(new Error(m))); };
      const r = https.request({ agent: this.agente, host: this.par.host, port: PORTA, path: '/pc/arquivo?p=' + encodeURIComponent(de), signal: sinal, headers: { Authorization: 'Bearer ' + this.par.chave } }, (res) => {
        if (res.statusCode !== 200) { res.resume(); return erro(new Error('A caixinha não mandou o arquivo')); }
        const tam = Number(res.headers['content-length']), s = fs.createWriteStream(tmp); let n = 0; res.on('data', (b) => { n += b.length; aoAndar(n); });
        res.pipe(s); s.on('error', (e) => { r.destroy(); limpa('Não deu para gravar aqui: ' + e.code); }); s.on('finish', () => { if (n !== tam) return limpa('O arquivo não chegou inteiro'); fs.rename(tmp, para, (e) => (e ? limpa('Não deu para gravar aqui: ' + e.code) : ok())); });
      });
      r.setTimeout(60000, () => r.destroy(new Error('tempo'))); r.on('error', (e) => limpa(e.name === 'AbortError' ? 'Cópia cancelada' : 'A conexão caiu no meio da cópia')); r.end();
    });
  }
  conexoes() { return this.pede('GET', '/pc/conexoes'); }
  async apps() { return (await this.pede('GET', '/pc/apps')).apps; }
  desliga() { this.vivo = false; this.vez = (this.vez || 0) + 1; clearTimeout(this.relogio); if (this.agente) this.agente.destroy(); this.agente = null; this.par = null; this.tem = {}; this.temEm = 0; this.dados = null; this.capa = ''; this.capaId = undefined; this.antes = ''; }
}
module.exports = { Caixinha };
