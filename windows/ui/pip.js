// Câmera solta: parada é só a imagem; com o mouse em cima aparecem os comandos; no alerta ganha o rodapé
let camera = new URLSearchParams(location.search).get('camera');
let est, tocador, alerta = null, fecha = 0, segura = false, cheia = false, mouse = false, video, marca, nomeCam, ptz, outra = '', mini = null, replay = null, bipou = 0, re = null;
const minha = () => est.cameras.find((x) => x.id === camera);
function toca() {
  if (!minha() || (tocador && tocador.base === est.frigate.base)) return;
  if (tocador) tocador.fecha();
  tocador = new AoVivo(video, { base: est.frigate.base, camera, aoMudar: (e, t) => { if (re) return; marca.classList.toggle('espera', e !== 'ao-vivo'); marca.textContent = t.texto(est.config.atraso); } });
}
// a outra câmera do alerta, pequena no canto: clique troca as duas
function pintaMini() {
  if (mini && mini.camera === outra) return; if (mini) { mini.t.fecha(); mini.b.remove(); mini = null; }
  const c = outra && est.cameras.find((x) => x.id === outra); if (!c) return;
  const v = el('video'), b = el('button', { type: 'button', class: 'minicam', 'aria-label': 'Trocar para ' + c.nome, title: 'Trocar para ' + c.nome, onclick: () => app.pipTroca() }, v);
  document.getElementById('quadro').append(b); mini = { camera: outra, b, t: new AoVivo(v, { base: est.frigate.base, camera: outra }) };
}
// ---- replay do alerta que acabou
const durou = () => Math.max(1, Math.round(replay.ate - replay.de));
function semReplay() { if (!re) return; re.v.pause(); re.v.removeAttribute('src'); re.v.load(); re.v.remove(); re = null; pinta(); }
async function abreReplay() {
  const r = replay, c = camera, vale = () => replay === r && camera === c && !gravacao, de = Math.floor(r.de) - 3, ate = Math.ceil(r.ate) + 2;
  for (let i = 0; i < 15 && vale(); i++) { // o Frigate leva alguns segundos para fechar a gravação
    const l = await app.gravacoes(c, de, ate).catch(() => []); if (l.length && l[l.length - 1][1] >= r.ate - 0.5) break; if (i === 14) return; await new Promise((x) => { setTimeout(x, 1500); });
  }
  if (!vale()) return;
  const v = el('video', { class: 'replay', autoplay: true, loop: true }); v.muted = true; v.src = `${est.frigate.base}/vod/${encodeURIComponent(c)}/start/${de}/end/${ate}/master.m3u8`;
  v.onloadeddata = () => { if (!vale()) return v.remove(); re = { v }; v.classList.add('pronto'); app.pipReplay(ate - de + 1); pinta(); }; v.onerror = () => { if (re && re.v === v) re = null; v.remove(); pinta(); };
  video.after(v);
}
async function salvaReplay(b) { b.disabled = true; try { recado('Trecho salvo em ' + await app.exporta(camera, replay.de - 3, replay.ate + 3)); } catch (e) { falha(e); } b.disabled = false; }
function bipe() { // dois toques curtos, sem arquivo de som
  const a = new AudioContext();
  [[660, 0], [880, 0.2]].forEach(([f, t]) => {
    const o = a.createOscillator(), g = a.createGain(), i = a.currentTime + t; o.frequency.value = f; o.connect(g).connect(a.destination);
    g.gain.setValueAtTime(0.16, i); g.gain.linearRampToValueAtTime(0, i + 0.16); o.start(i); o.stop(i + 0.17);
  });
  setTimeout(() => a.close(), 900);
}
const botaoMudo = () => botao(video.muted ? 'mute' : 'vol', video.muted ? 'Ligar o som' : 'Desligar o som', () => { video.muted = !video.muted; pinta(); });
function pinta() {
  const b = document.body.classList, c = minha(), pe = document.getElementById('pe'), chave = [alerta && alerta.nome, video.muted, !!re, outra].join();
  b.toggle('alerta', !!alerta); b.toggle('cheia', cheia); b.toggle('mouse', mouse); b.toggle('emreplay', !!re);
  if (c && nomeCam.textContent !== c.nome) nomeCam.textContent = c.nome;
  if (c && !!c.ptz !== !!ptz) { if (ptz) { ptz.remove(); ptz = null; } else document.getElementById('quadro').append((ptz = controlePtz(c))); }
  pe.hidden = !alerta || cheia;
  if (pe.dataset.k !== chave) {
    pe.dataset.k = chave; const m = document.getElementById('mudo'); m.replaceChildren(botaoMudo());
    pe.replaceChildren(...(alerta ? [el('div', { class: 'cresce' }, el('strong', {}, alerta.nome), el('span', { class: 'sub', id: 'txt' })), re ? [bt('Ao vivo', semReplay), bt('Salvar', (e) => salvaReplay(e.currentTarget), 'baixa')] : botaoMudo(), re ? null : botao('snooze', 'Pausar os alertas por 1 h', () => app.pausar(60))].filter(Boolean).flat() : []));
  }
  if (re) marca.textContent = 'Replay ' + hora(new Date(replay.de * 1000)); marca.classList.toggle('azul', !!re);
  if (!alerta) return;
  const h = re ? `Durou ${durou()} s` : alerta.teste ? 'Teste' : hora(new Date(alerta.inicio * 1000));
  document.getElementById('txt').textContent = segura || gravacao ? h + ' · fica aberto com o mouse em cima' : `${h} · fecha em ${Math.max(0, Math.ceil((fecha - Date.now()) / 1000))} s`;
}
function mudaCamera() { semReplay(); if (tocador) { tocador.fecha(); tocador = null; } if (ptz) { ptz.remove(); ptz = null; } document.querySelector('[data-detec]').dataset.detec = camera; poeBotoes(); toca(); pintaDetec(); }
function poeBotoes() { document.getElementById('daCamera').replaceChildren(botao('photo', 'Tirar foto', () => fotografa({ id: camera }, re ? re.v : video)), botaoGravar({ id: camera })); }
// tela cheia: com mais de um monitor, pergunta em qual
async function pipCheia() {
  document.querySelector('.monitores')?.remove(); if (cheia) return app.telaCheia(); const l = await app.monitores(); if (l.length < 2) return app.telaCheia(); pipPergunta(l);
}
function pipPergunta(l) {
  const d = el('div', { class: 'monitores', role: 'dialog', 'aria-label': 'Escolher o monitor' }, el('strong', {}, 'Tela cheia em qual monitor?'), el('div', { class: 'linha quebra junta' }, l.map((x, i) => el('button', { type: 'button', class: 'moni' + (x.aqui ? ' aqui' : ''), 'aria-label': x.nome, title: `${x.largura} × ${x.altura}`, onclick: () => { d.remove(); app.telaCheia(x.id); } }, el('b', {}, String(i + 1)), el('span', {}, x.principal ? 'Principal' : x.aqui ? 'Este aqui' : 'Outro')))), bt('Cancelar', () => d.remove()));
  document.getElementById('quadro').append(d); d.querySelector('button').focus();
}
const fechar = () => (gravacao ? recado('Pare a gravação antes de fechar.') : app.fecharPip());
// com o mouse em cima, ou gravando, o alerta não fecha sozinho
let seguro = false;
function confere() { const s = mouse || !!gravacao; if (s !== seguro) { seguro = s; app.segurar(s); } }
app.ouve((n) => {
  if (n.tipo === 'estado') { est = n.estado; if (video) { toca(); pinta(); } }
  if (n.tipo === 'detecta') detectou(n);
  if (n.tipo === 'pip') { if (n.bipe && n.bipe !== bipou) { bipou = n.bipe; bipe(); }
    ({ alerta, fecha, segura, cheia, mouse, outra } = n); if (n.camera !== camera) { camera = n.camera; if (video) mudaCamera(); }
    if (JSON.stringify(n.replay) !== JSON.stringify(replay)) { replay = n.replay; if (video) { semReplay(); if (replay) abreReplay(); } }
    confere(); if (video) { pintaMini(); pinta(); }
  }
});
app.estado().then((e) => {
  est = e; video = el('video'); marca = el('span', { class: 'etiqueta espera' }, 'Abrindo'); nomeCam = el('span', { class: 'etiqueta nome' });
  document.getElementById('quadro').append(video, el('div', { class: 'canto tl' }, marca, el('span', { class: 'canto1', 'data-detec': camera })), el('div', { class: 'canto bl nomec' }, nomeCam),
    el('div', { class: 'canto tr some' }, botao('win', 'Abrir na janela', () => (gravacao ? recado('Pare a gravação primeiro.') : app.abrir())), botao('x', 'Fechar', fechar)),
    el('div', { class: 'canto bl some' }, el('span', { id: 'mudo' }), el('span', { class: 'largo', id: 'daCamera' })),
    el('div', { class: 'canto br some' }, botao('full', 'Tela cheia', pipCheia)));
  poeBotoes(); toca(); pintaMini(); if (replay) abreReplay(); pinta(); setInterval(() => { confere(); pinta(); }, 500);
  document.addEventListener('keydown', (k) => { if (k.key === 'Escape') { const q = document.querySelector('.monitores'); if (q) return q.remove(); if (cheia) app.telaCheia(); else fechar(); } });
});
