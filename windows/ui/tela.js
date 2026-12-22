// Tela da caixinha ao vivo: H.264 direto do conector, decodificado aqui e desenhado já na posição certa. Tocar na imagem toca nela.
// tecla física (event.code) -> número que o Linux usa; o desenho das letras (ABNT2) é o da caixinha
const LINUX = { Escape: 1, Minus: 12, Equal: 13, Backspace: 14, Tab: 15, BracketLeft: 26, BracketRight: 27, Enter: 28, ControlLeft: 29, Semicolon: 39, Quote: 40, Backquote: 41, ShiftLeft: 42, Backslash: 43, Comma: 51, Period: 52, Slash: 53, ShiftRight: 54, NumpadMultiply: 55, AltLeft: 56, Space: 57, CapsLock: 58, NumLock: 69, ScrollLock: 70, Numpad7: 71, Numpad8: 72, Numpad9: 73, NumpadSubtract: 74, Numpad4: 75, Numpad5: 76, Numpad6: 77, NumpadAdd: 78, Numpad1: 79, Numpad2: 80, Numpad3: 81, Numpad0: 82, NumpadDecimal: 83, IntlBackslash: 86, F11: 87, F12: 88, IntlRo: 89, NumpadEnter: 96, ControlRight: 97, NumpadDivide: 98, AltRight: 100, Home: 102, ArrowUp: 103, PageUp: 104, ArrowLeft: 105, ArrowRight: 106, End: 107, ArrowDown: 108, PageDown: 109, Insert: 110, Delete: 111, NumpadComma: 121, ContextMenu: 127 };
[...'1234567890'].forEach((x, i) => { LINUX['Digit' + x] = 2 + i; }); [['QWERTYUIOP', 16], ['ASDFGHJKL', 30], ['ZXCVBNM', 44]].forEach(([l, n]) => [...l].forEach((x, i) => { LINUX['Key' + x] = n + i; })); for (let i = 1; i < 11; i++) LINUX['F' + i] = 58 + i;

class TelaCx {
  constructor(aoMudar) {
    this.aoMudar = aoMudar || (() => {}); this.c = el('canvas', { class: 'telacx', tabindex: 0, 'aria-label': 'Tela da caixinha. Clique para tocar e digitar nela.' }); this.c.width = 9; this.c.height = 16; this.g = this.c.getContext('2d'); this.gestos(); this.teclado(); this.abre();
  }
  diz(e, t = '') { if (this.estado !== e || this.texto !== t) { this.estado = e; this.texto = t; this.aoMudar(e, t); } }
  abre() { clearTimeout(this.relogio); this.resto = new Uint8Array(0); this.quadro = []; this.temFatia = false; this.sps = this.pps = null; this.fechaDec(); this.giro = 0; this.diz('abrindo'); TelaCx.atual = this; app.telaAbre().catch((e) => this.caiu(String(e.message).replace(/^.*Error: /, ''))); }
  caiu(m) { if (this.fim) return; clearTimeout(this.relogio); clearTimeout(this.espera); this.fechaDec(); this.para(); this.diz('caiu', m); this.relogio = setTimeout(() => this.abre(), 3000); }
  recebe(x) { if (this.fim) return; if (x.tela) { clearTimeout(this.relogio); this.relogio = setTimeout(() => { if (this.estado === 'abrindo') this.caiu('A tela demorou para aparecer'); }, 6000); this.giro = (360 - x.tela[2]) % 360; } else if (x.fim) this.caiu(x.fim); else this.dado(x.dado); }
  // separa os pedaços do vídeo (00 00 01) e monta um quadro de cada vez
  dado(d) {
    let b = d; if (this.resto.length) { b = new Uint8Array(this.resto.length + d.length); b.set(this.resto); b.set(d, this.resto.length); }
    const ini = []; for (let i = 0; i + 3 < b.length; i++) if (b[i] === 0 && b[i + 1] === 0 && b[i + 2] === 1) { ini.push(i); i += 3; }
    if (!ini.length) { this.resto = b.slice(); return; }
    for (let k = 0; k < ini.length - 1; k++) this.nal(b.subarray(ini[k], ini[k + 1]));
    this.resto = b.slice(ini[ini.length - 1]); clearTimeout(this.espera); this.espera = setTimeout(() => { if (this.resto.length > 4) { this.nal(this.resto); this.resto = new Uint8Array(0); } this.solta(); }, this.resto.length > 30000 ? 60 : 8); // parou de chegar: o quadro está inteiro (o primeiro, grande, vem em pedaços)
  }
  nal(n) {
    let f = n.length; while (f > 4 && n[f - 1] === 0) f--; n = n.slice(0, f); const t = n[3] & 31;
    if (t === 7) { this.solta(); this.sps = n; } else if (t === 8) this.pps = n; else if (t === 1 || t === 5) { if (this.temFatia && n[4] & 0x80) this.solta(); this.temFatia = true; this.chave = t === 5; this.quadro.push(n); }
  }
  solta() {
    if (!this.temFatia) return; const q = this.quadro, chave = this.chave; this.quadro = []; this.temFatia = false;
    if (!this.dec) { if (!chave || !this.sps || !this.pps) return; const h = (x) => x.toString(16).padStart(2, '0'); this.dec = new VideoDecoder({ output: (f) => this.desenha(f), error: (e) => this.caiu('O vídeo parou: ' + e.message) }); this.dec.configure({ codec: 'avc1.' + h(this.sps[4]) + h(this.sps[5]) + h(this.sps[6]), optimizeForLatency: true }); }
    if (chave) q.unshift(this.sps, this.pps);
    const z = q.reduce((a, x) => a + x.length + 1, 0), d = new Uint8Array(z); let p = 0; for (const x of q) { d[p] = 0; d.set(x, p + 1); p += x.length + 1; }
    try { this.dec.decode(new EncodedVideoChunk({ type: chave ? 'key' : 'delta', timestamp: performance.now() * 1000, data: d })); } catch (e) { this.caiu('O vídeo parou: ' + e.message); }
  }
  desenha(f) {
    const L = f.displayWidth, A = f.displayHeight, deitado = this.giro % 180 !== 0, w = deitado ? A : L, h = deitado ? L : A, g = this.g;
    if (this.c.width !== w || this.c.height !== h) { this.c.width = w; this.c.height = h; this.aoMudar(this.estado, this.texto); }
    g.setTransform(1, 0, 0, 1, 0, 0); g.translate(w / 2, h / 2); g.rotate((this.giro * Math.PI) / 180); g.drawImage(f, -L / 2, -A / 2); f.close(); this.quadros = (this.quadros || 0) + 1; this.diz('ao-vivo');
  }
  gestos() {
    const c = this.c, ponto = (e) => { const r = c.getBoundingClientRect(), x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height; return `a ${Math.max(0, Math.min(1, x)).toFixed(4)} ${Math.max(0, Math.min(1, y)).toFixed(4)}`; };
    let ativo = 0, fila = null; const manda = (l) => app.ctlToque(l).catch(falha);
    c.onpointerdown = (e) => { if (this.estado !== 'ao-vivo' || e.button === 1) return; c.setPointerCapture(e.pointerId); c.focus({ preventScroll: true }); this.digita(e); ativo = e.button === 2 ? 273 : 272; fila = null; manda([ponto(e), `b ${ativo} 1`]); };
    c.onpointermove = (e) => { if (!ativo) return; const novo = !fila; fila = ponto(e); if (novo) requestAnimationFrame(() => { if (fila && ativo) manda([fila]); fila = null; }); };
    c.onpointerup = c.onpointercancel = (e) => { if (!ativo) return; const b = ativo; ativo = 0; fila = null; manda([ponto(e), `b ${b} 0`]); };
    c.oncontextmenu = (e) => e.preventDefault(); c.onwheel = (e) => { e.preventDefault(); if (this.estado === 'ao-vivo') manda([ponto(e), `r ${Math.round(e.deltaY)} ${Math.round(e.deltaX)}`]); };
  }
  // Depois do clique o teclado do PC escreve lá. Sair da imagem (clicar fora, trocar de janela) solta tudo e devolve.
  teclado() {
    const c = this.c, manda = (l) => { this.ultima = Date.now(); app.ctlToque(l).catch((e) => { if (this.digitando) { this.para(); falha(e); } }); };
    this.aperta = manda; this.presas = new Set();
    c.onblur = () => this.para();
    c.onkeydown = (e) => {
      if (!this.digitando) { if (e.key === 'Enter' && this.estado === 'ao-vivo') { e.preventDefault(); this.digita(e); } return; } // chegou aqui pelo Tab
      if (e.metaKey || e.key === 'Meta' || (e.altKey && e.code === 'F4')) return; // continuam sendo do Windows
      const n = LINUX[e.code]; e.preventDefault(); e.stopPropagation(); if (!n || e.repeat || this.presas.has(n)) return; const l = [];
      if (Date.now() - this.ultima > 20000 && !this.presas.size) l.push(this.luzes(e)); // a ligação pode ter sido refeita
      if (e.key === 'AltGraph' && this.presas.delete(29)) l.push('k 29 0'); // Ctrl de mentira que o Windows põe junto do AltGr
      if (e.ctrlKey && (e.code === 'KeyC' || e.code === 'KeyX')) this.copiou = true;
      this.presas.add(n); l.push(`k ${n} 1`); manda(l);
    };
    c.onkeyup = (e) => { const n = LINUX[e.code]; if (!this.digitando || !n) return; e.preventDefault(); e.stopPropagation(); if (this.presas.delete(n)) manda([`k ${n} 0`]); };
  }
  luzes(e) { const x = (k) => (e.getModifierState(k) ? 1 : 0), caps = x('CapsLock'), num = x('NumLock'); return `l ${e.code === 'CapsLock' ? 1 - caps : caps} ${e.code === 'NumLock' ? 1 - num : num}`; }
  digita(e) { if (this.digitando) return; this.digitando = true; this.copiou = false; this.aperta(['area', this.luzes(e)]); this.c.classList.add('digita'); this.aoMudar(this.estado, this.texto); }
  para() {
    if (!this.digitando) return; this.digitando = false; const l = [...this.presas].map((n) => `k ${n} 0`); this.presas.clear(); if (this.copiou) l.push('q');
    if (l.length) app.ctlToque(l).catch(() => {}); this.c.classList.remove('digita'); this.aoMudar(this.estado, this.texto);
  }
  fechaDec() { if (this.dec && this.dec.state !== 'closed') this.dec.close(); this.dec = null; }
  fecha() { this.para(); this.fim = true; clearTimeout(this.relogio); clearTimeout(this.espera); this.fechaDec(); if (TelaCx.atual === this) { TelaCx.atual = null; app.telaFecha().catch(() => {}); } }
}
app.ouveTela((x) => { if (TelaCx.atual) TelaCx.atual.recebe(x); });
