// Uma transmissão por câmera para o app inteiro. A janela "fonte" (escondida) recebe e decodifica; tela, flutuante e PIP mostram a mesma imagem.
// Regra da casa: imagem velha é jogada fora. Se atrasar, pula para o agora.
// go2rtc marca som e imagem como um par (mesmo msid); sem a marca, a imagem não espera pelo som
const separa = (sdp) => sdp.split(/(?=^m=)/m).map((p) => (p.startsWith('m=audio') ? p.replace(/^a=msid:\S+/gm, 'a=msid:som').replace(/^(a=ssrc:\d+ )(msid|mslabel|cname):\S+/gm, '$1$2:som') : p)).join('');
// endereço que não existe (o exemplo 192.168.0.X esquecido na configuração do Frigate) só gera busca perdida
const serve = (linha) => { const h = linha.split(' ')[4] || ''; return /^[\d.]+$/.test(h) || h.includes(':') || /\.[a-z][a-z\d-]+$/i.test(h); };
const semFalso = (sdp) => sdp.split(/(?<=\n)/).filter((l) => !l.startsWith('a=candidate:') || serve(l.trim())).join('');
// ---- quem recebe (só existe na janela fonte)
class Fonte {
  constructor({ base, ip, camera, nomes }) {
    Object.assign(this, { base, ip, camera, nomes, qual: 0, vez: 0, espera: 500, vistas: new Set(), n: 0 });
    this.tela = document.createElement('video'); this.tela.muted = true; this.tela.autoplay = true; // mantém a imagem correndo mesmo sem ninguém olhando
    this.vigia = setInterval(() => this.confere().catch(() => {}), 500); this.comeca();
  }
  get nome() { return this.nomes[this.qual % this.nomes.length]; }
  comeca() {
    this.solta(); const vez = ++this.vez; Object.assign(this, { estado: 'conectando', desde: performance.now(), respondeu: 0, n: 0, quando: 0, antes: null, atraso: null, lento: 0 });
    const ws = (this.ws = new WebSocket(`${this.base.replace(/^http/, 'ws')}/live/webrtc/api/ws?src=${encodeURIComponent(this.nome)}`)), pc = (this.pc = new RTCPeerConnection({ bundlePolicy: 'max-bundle' }));
    ws.onclose = () => { if (vez === this.vez && pc.connectionState !== 'connected') this.denovo(); };
    const faixa = {}; for (const k of ['video', 'audio']) { const r = pc.addTransceiver(k, { direction: 'recvonly' }).receiver; try { r.jitterBufferTarget = 0; } catch { /* versão antiga */ } faixa[k] = new MediaStream([r.track]); }
    this.fluxo = faixa.video; this.som = faixa.audio; this.tela.srcObject = this.fluxo;
    for (const v of this.vistas) v.poe();
    pc.onicecandidate = (e) => { if (e.candidate && ws.readyState === 1) ws.send(JSON.stringify({ type: 'webrtc/candidate', value: e.candidate.candidate })); };
    pc.onconnectionstatechange = () => { if (vez === this.vez && ['failed', 'disconnected', 'closed'].includes(pc.connectionState)) this.denovo(); };
    ws.onopen = async () => { const o = await pc.createOffer(); await pc.setLocalDescription(o); ws.send(JSON.stringify({ type: 'webrtc/offer', value: pc.localDescription.sdp })); };
    ws.onmessage = async (m) => {
      if (vez !== this.vez || typeof m.data !== 'string') return;
      const d = JSON.parse(m.data);
      try {
        if (d.type === 'webrtc/answer') {
          this.respondeu = performance.now(); await pc.setRemoteDescription({ type: 'answer', sdp: separa(semFalso(d.value)) });
          // o Frigate dentro do Docker costuma anunciar um endereço que ninguém alcança: informa o verdadeiro
          if (this.ip) for (const c of [`candidate:9001 1 udp 2130706431 ${this.ip} 8555 typ host`, `candidate:9002 1 tcp 1671430143 ${this.ip} 8555 typ host tcptype passive`]) await pc.addIceCandidate({ candidate: c, sdpMid: '0' });
        } else if (d.type === 'webrtc/candidate') { if (serve(d.value)) await pc.addIceCandidate({ candidate: d.value, sdpMid: '0' }); }
        else if (d.type === 'error') this.recusou(d.value);
      } catch (e) { if (vez === this.vez) this.recusou(String(e)); }
    };
  }
  recusou(m) { this.erro = m; this.qual++; this.denovo(); } // este PC pode não abrir o vídeo principal: tenta o leve
  denovo() { const vez = ++this.vez; this.estado = 'caiu'; this.solta(); this.relogio = setTimeout(() => { if (vez === this.vez) this.comeca(); }, this.espera); this.espera = Math.min(this.espera * 2, 8000); }
  async confere() {
    for (const v of this.vistas) if (v.janela.closed) this.vistas.delete(v);
    if (this.reserva || this.estado === 'caiu' || !this.pc) return;
    const vez = this.vez, agora = performance.now(); let v, par;
    (await this.pc.getStats()).forEach((s) => { if (s.type === 'inbound-rtp' && s.kind === 'video') v = s; if (s.type === 'candidate-pair' && s.nominated) par = s; });
    if (vez !== this.vez) return;
    const n = (v && v.framesDecoded) || 0;
    if (n > this.n) { this.n = n; this.quando = agora; this.estado = 'ao-vivo'; this.espera = 500; this.pegou = true; }
    else if (this.quando ? agora - this.quando > 5000 : agora - this.desde > 12000) return this.denovo();
    else if (this.respondeu && !this.pegou && this.pc.connectionState !== 'connected' && agora - this.respondeu > 4000) { // a rede não deixa: cada janela usa o caminho reserva
      this.reserva = true; this.vez++; this.solta(); for (const x of this.vistas) x.poe(); return;
    }
    if (!v) return;
    const a = this.antes; if (a && v.timestamp - a.timestamp < 450) return; this.antes = v;
    this.info = { decodificador: v.decoderImplementation, placa: v.powerEfficientDecoder, perdidos: v.framesDropped, quadros: v.framesDecoded, largura: v.frameWidth };
    if (a && v.framesDecoded > a.framesDecoded && v.jitterBufferEmittedCount > a.jitterBufferEmittedCount) {
      this.atraso = (v.jitterBufferDelay - a.jitterBufferDelay) / (v.jitterBufferEmittedCount - a.jitterBufferEmittedCount) + (v.totalDecodeTime - a.totalDecodeTime) / (v.framesDecoded - a.framesDecoded) + ((par && par.currentRoundTripTime) || 0) / 2;
      // a fila cresceu e não esvazia sozinha: recomeça no agora
      this.lento = this.atraso > 1.2 ? this.lento + 1 : 0; if (this.lento > 6) this.denovo();
    }
  }
  solta() { clearTimeout(this.relogio); if (this.ws) { this.ws.onclose = null; this.ws.close(); this.ws = null; } if (this.pc) { this.pc.onconnectionstatechange = null; this.pc.close(); this.pc = null; } }
  fecha() { this.vez++; clearInterval(this.vigia); this.solta(); this.tela.srcObject = null; }
}

// ---- quem mostra (em qualquer janela)
class AoVivo {
  constructor(video, { base, camera, aoMudar }) {
    Object.assign(this, { video, base, camera, aoMudar: aoMudar || (() => {}), janela: window, vez: 0, estado: 'conectando', perdeu: performance.now(), ultimo: 0 });
    video.muted = true; video.playsInline = true; video.autoplay = true; video.poster = `${base}/api/${encodeURIComponent(camera)}/latest.jpg?h=720&t=${Date.now()}`;
    this.conta = () => { this.ultimo = performance.now(); if (this.estado !== 'ao-vivo') { this.estado = 'ao-vivo'; this.aoMudar(this.estado, this); } this.cb = video.requestVideoFrameCallback(this.conta); };
    this.cb = video.requestVideoFrameCallback(this.conta);
    this.som = new Audio(); this.som.autoplay = true; this.som.muted = true;
    this.aoSom = () => { this.som.muted = video.muted || !!(this.fonte && this.fonte.reserva); this.som.volume = video.volume; }; video.addEventListener('volumechange', this.aoSom);
    this.vigia = setInterval(() => this.confere(), 500); this.aoMudar(this.estado, this); this.acha();
  }
  acha() { // a fonte pode ainda não existir (app abrindo) ou ter sido trocada (Frigate mudou de endereço)
    const f = window.opener && window.opener.fontes && window.opener.fontes.get(this.camera); if (f === this.fonte) return;
    if (this.fonte) this.fonte.vistas.delete(this); this.fonte = f; if (f) { f.vistas.add(this); this.poe(); }
  }
  poe() {
    this.vez++; if (this.ws) { this.ws.onclose = null; this.ws.close(); this.ws = null; } if (this.url) { URL.revokeObjectURL(this.url); this.url = null; this.video.removeAttribute('src'); }
    if (this.fonte.reserva) return this.mse();
    this.video.srcObject = this.fonte.fluxo; this.som.srcObject = this.fonte.som; this.posto = performance.now();
  }
  mse() {
    const vez = ++this.vez, ws = (this.ws = new WebSocket(`${this.base.replace(/^http/, 'ws')}/live/mse/api/ws?src=${encodeURIComponent(this.fonte.nome)}`)); ws.binaryType = 'arraybuffer';
    ws.onclose = () => { if (vez === this.vez) this.religaMse(); };
    const ms = new MediaSource(), fila = []; let sb;
    this.video.srcObject = null; this.url = URL.createObjectURL(ms); this.video.src = this.url;
    const CODECS = ['avc1.640029', 'avc1.64002A', 'avc1.640033', 'hvc1.1.6.L153.B0', 'mp4a.40.2', 'mp4a.40.5', 'flac', 'opus'].filter((c) => MediaSource.isTypeSupported(`video/mp4; codecs="${c}"`)).join();
    const pede = () => { if (ws.readyState === 1 && ms.readyState === 'open') ws.send(JSON.stringify({ type: 'mse', value: CODECS })); };
    ws.onopen = pede; ms.addEventListener('sourceopen', pede, { once: true });
    const poe = () => {
      if (!sb || sb.updating || vez !== this.vez) return;
      const v = this.video, b = sb.buffered;
      if (b.length) {
        const fim = b.end(b.length - 1), ini = b.start(0);
        if (fim - v.currentTime > 0.8 || v.currentTime < ini) v.currentTime = Math.max(ini, fim - 0.08);
        if (fim - ini > 30) { try { sb.remove(ini, fim - 10); return; } catch { /* ocupado */ } }
      }
      if (fila.length) { try { sb.appendBuffer(fila.shift()); } catch (e) { this.erro = String(e); this.religaMse(); } }
    };
    ws.onmessage = (m) => {
      if (vez !== this.vez) return;
      if (typeof m.data === 'string') {
        const d = JSON.parse(m.data);
        if (d.type === 'mse') { sb = ms.addSourceBuffer(d.value); sb.mode = 'segments'; sb.addEventListener('updateend', poe); this.video.play().catch(() => {}); }
        else if (d.type === 'error') { this.erro = d.value; }
      } else { fila.push(m.data); poe(); }
    };
  }
  religaMse() { const vez = ++this.vez; setTimeout(() => { if (vez === this.vez && !this.fim) this.poe(); }, 2000); }
  get atraso() { if (!this.fonte) return null; if (!this.fonte.reserva) return this.fonte.atraso; const b = this.video.buffered; return b.length ? Math.max(0, b.end(b.length - 1) - this.video.currentTime) : null; }
  // na foto ou na última imagem por muito tempo, diz que não é ao vivo
  texto(comAtraso) { return this.estado === 'ao-vivo' ? 'Ao vivo' + (comAtraso && this.atraso !== null ? ' · ' + segundos(this.atraso) : '') : performance.now() - this.perdeu > 6000 ? 'Câmera sem vídeo · tentando' : 'Abrindo'; }
  confere() {
    this.acha(); const agora = performance.now(); if (document.hidden) { this.ultimo = this.perdeu = agora; return; }
    if (this.estado === 'ao-vivo' && agora - this.ultimo > 3000) { this.estado = 'conectando'; this.perdeu = this.ultimo; }
    if (this.estado !== 'ao-vivo' && this.fonte && !this.fonte.reserva && this.fonte.estado === 'ao-vivo' && agora - this.posto > 2500) this.poe();
    this.aoMudar(this.estado, this);
  }
  fecha() { this.fim = true; this.vez++; clearInterval(this.vigia); if (this.fonte) this.fonte.vistas.delete(this); this.video.removeEventListener('volumechange', this.aoSom); this.video.cancelVideoFrameCallback(this.cb); if (this.ws) { this.ws.onclose = null; this.ws.close(); } if (this.url) URL.revokeObjectURL(this.url); this.video.srcObject = this.som.srcObject = null; }
}
