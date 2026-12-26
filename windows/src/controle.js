// Segunda tela: leva teclado e mouse deste PC para a caixinha. nativo/entrada.exe captura; caixinha.entrada() entrega.
const { EventEmitter } = require('node:events'), { spawn } = require('node:child_process');
const NOME = { direita: 'direita', esquerda: 'esquerda', cima: 'cima', baixo: 'baixo' };
class Controle extends EventEmitter {
  // area: { le(): promessa de texto ou '', poe(texto) }
  constructor({ cx, exe, area, env }) { super(); Object.assign(this, { cx, exe, area, env, modo: 'pc', erro: '', c: {}, ouvido: 0 }); }
  ajusta(c, pode) {
    this.c = c; this.pode = pode; const tinha = this.quer; this.quer = pode && c.ligada;
    if (tinha && !this.quer && this.modo === 'tudo' && this.rede) this.manda('e fica 0'); // desligou com o mouse lá: a borda de lá deixa de devolver, sem mexer no ponteiro
    if (!pode && this.modo !== 'pc') this.volta('');
    if (pode) { this.nasce(); this.regras(); } else this.morre(); // atalhos valem sempre; c.ligada é só a passagem pela borda
  }
  regras() { // o que o programa de captura precisa saber
    const c = this.c; this.diz('borda ' + (this.quer ? NOME[c.lado] || 'direita' : 'nada')); this.diz('espera ' + (Number(c.espera) || 0)); this.diz('jogos ' + (c.jogos ? 1 : 0)); this.diz('atalhos');
    if (this.pode) for (const k of ['teclado', 'mouse', 'borda']) if (c[k]) this.diz(`atalho ${k} ${c[k][0]} ${c[k][1]}`);
  }
  nasce() {
    if (this.p) return; const p = (this.p = spawn(this.exe, [], { stdio: ['pipe', 'pipe', 'ignore'], windowsHide: true, env: this.env || process.env })); let r = '';
    p.stdout.setEncoding('utf8'); p.stdout.on('data', (t) => { r += t; const l = r.split('\n'); r = l.pop(); l.forEach((x) => this.ouve(x.trim())); }); p.stdin.on('error', () => {});
    const caiu = () => { if (this.p !== p) return; this.p = null; clearInterval(this.pulso); if (this.modo !== 'pc') this.volta('A captura do teclado parou'); if (this.pode) setTimeout(() => { if (this.pode) { this.nasce(); this.regras(); } }, 3000); };
    p.on('exit', caiu); p.on('error', caiu);
    this.pulso = setInterval(() => { this.diz('p'); if (this.modo !== 'pc' && this.rede && Date.now() - this.ouvido > 4000) this.volta('A caixinha parou de responder'); }, 800);
  }
  morre() { clearInterval(this.pulso); if (this.p) { const p = this.p; this.p = null; p.stdin.end(); } }
  diz(l) { if (this.p) this.p.stdin.write(l + '\n'); }
  ouve(l) {
    const [op, a, b] = l.split(' ');
    if (op === 'm') { if (this.modo === 'tudo') { const v = this.c.velocidade || 1; this.manda(`m ${(a * v).toFixed(2)} ${(b * v).toFixed(2)}`); } }
    else if (op === 'k' || op === 'b' || op === 'r') { if (this.modo !== 'pc') this.manda(l); }
    else if (op === 'l') { this.luzes = l; if (this.modo !== 'pc') this.manda(l); } // pela borda chega um instante antes da passagem
    else if (op === 'borda') { if (this.quer) this.vai('tudo', Number(a), true); else this.diz('modo pc'); }
    else if (op === 'atalho' && a === 'borda') this.emit('borda');
    else if (op === 'atalho') { const m = a === 'mouse' ? 'tudo' : 'teclado'; if (this.modo === m) this.volta(); else try { this.vai(m); } catch { /* o motivo já foi para o aviso */ } }
    else if (op === 'solto') this.volta(a === 'bloqueio' ? '' : 'O app demorou para responder', undefined);
    else if (op === 'erro') { this.erro = l.slice(5); this.emit('mudou'); }
  }
  manda(l) {
    if (!this.rede) {
      this.ouvido = Date.now(); const minha = {}; this.dono = minha;
      this.rede = this.cx.entrada((x) => this.respondeu(x), (motivo) => { if (this.dono !== minha) return; this.larga(); if (this.modo !== 'pc') this.volta(motivo); else { this.erro = motivo; this.emit('mudou'); } });
      this.vivo = setInterval(() => { if (!this.rede) return; this.rede.manda('p'); if (this.modo === 'pc' && Date.now() - this.usado > 45000) this.larga(); }, 1000);
    }
    this.usado = Date.now(); this.rede.manda(l);
  }
  larga() { clearInterval(this.vivo); const r = this.rede; this.rede = this.dono = null; if (r) r.fecha(); }
  respondeu(l) {
    this.ouvido = Date.now();
    if (l[0] === 'v') { if (this.modo === 'tudo') { if (this.quer) this.volta('', Number(l.slice(2))); else this.manda('e fica 0'); } }
    else if (l[0] === 'c') { let t; try { t = JSON.parse(l.slice(2)); } catch { return; /* linha pela metade */ } const sonda = this.sonda; this.sonda = false; if (t && t !== this.colado) { this.colado = t; if (!sonda) this.area.poe(t); } }
  }
  vai(modo, frac = 0.5, pelaBorda) {
    if (!this.pode) { this.diz('modo pc'); throw new Error('Conecte a caixinha primeiro'); }
    this.erro = ''; const antes = this.modo; this.modo = modo;
    try {
      this.nasce(); if (antes === 'pc') this.regras(); if (antes !== 'pc') this.manda('s');
      if (modo === 'tudo') this.manda(`e ${this.c.lado} ${frac.toFixed(4)}`); if (modo !== 'tudo' || !this.quer) this.manda('e fica 0'); // borda desligada vale nos dois sentidos: entra no lugar de sempre, mas só sai pelo atalho ou botão
      if (!pelaBorda) this.diz('modo ' + modo); else if (this.luzes) this.manda(this.luzes);
      this.leva();
    } catch (e) { this.volta(e.message); throw e; }
    this.emit('mudou', 'foi');
  }
  volta(erro = '', frac) {
    const estava = this.modo; this.modo = 'pc'; this.erro = erro; if (frac !== undefined) this.diz('volta ' + frac); else this.diz('modo pc');
    if (this.rede) { this.rede.manda('s'); if (this.c.colar && estava !== 'pc' && !erro) { this.sonda = false; this.rede.manda('q'); } }
    if (!this.pode) this.morre(); this.emit('mudou', estava !== 'pc' ? 'voltou' : '');
  }
  // sem texto novo aqui, pergunta o que já estava copiado lá: na volta, só o que for diferente disso vem para o PC
  async leva() {
    if (!this.c.colar) return; let t = ''; try { t = await this.area.le(); } catch { /* área ocupada por outro programa */ } if (!this.rede) return;
    if (t && t !== this.colado) { this.colado = t; this.manda('c ' + JSON.stringify(t.slice(0, 200000))); } else if (!t) { this.sonda = true; this.manda('q'); }
  } // o que foi copiado no PC pode ser colado lá
  // toque direto na imagem da tela e teclas digitadas nela (a, b, r, k, l); area e q cuidam do copiar e colar
  toque(linhas) { if (!this.pode) throw new Error('Conecte a caixinha primeiro'); for (const l of linhas.slice(0, 200)) if (l === 'area') { this.manda('p'); this.leva(); } else if (l === 'q') { if (this.c.colar) { this.sonda = false; this.manda('q'); } } else if (/^(k \d{1,3} [01]|l [01] [01]|a [\d.]+ [\d.]+|b 27[23] [01]|r -?\d+ -?\d+|s)$/.test(l)) this.manda(l); }
  escreve(texto) { if (!this.pode) throw new Error('Conecte a caixinha primeiro'); this.manda('t ' + JSON.stringify(String(texto).slice(0, 5000))); }
  fecha() { this.quer = this.pode = false; this.larga(); this.morre(); this.modo = 'pc'; }
  get estado() { return { modo: this.modo, erro: this.erro, pronto: !!this.p }; }
}
module.exports = { Controle };
