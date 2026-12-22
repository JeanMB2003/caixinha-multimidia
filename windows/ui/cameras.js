// Câmeras: ao vivo, histórico (gravação contínua do Frigate) e explorar (todos os eventos)
let modoCam = 'vivo', dia = null, momento = 0, eventoAberto = null, painelTempo = '';
const DIA = 86400;
const diaAtual = () => dia || zera(Date.now());
const horaS = (s) => new Date(s * 1000).toLocaleTimeString('pt-BR');
const PLURAL = { person: 'Pessoas', car: 'Carros', motorcycle: 'Motos', bicycle: 'Bicicletas', dog: 'Cachorros', cat: 'Gatos', bus: 'Ônibus', truck: 'Caminhões', bird: 'Pássaros', package: 'Pacotes' };
const plural = (o) => PLURAL[o] || nomeObjeto(o);
const urlEvento = (e, f) => `${est.frigate.base}/api/events/${encodeURIComponent(e.id)}/${f}`;
const cameraAtual = () => est.cameras.find((x) => x.id === (atual || est.config.camera)) || est.cameras[0];

function conectar(m) {
  const f = est.frigate, campo = el('input', { type: 'text', 'aria-label': 'Endereço do Frigate', placeholder: 'Exemplo: 192.168.0.10:5000', value: est.config.frigate, class: 'cresce' });
  const liga = () => muda({ frigate: campo.value }).then((ok) => { if (ok) { campo.blur(); if (tela === 'cameras') desenha(); } });
  campo.onkeydown = (e) => { if (e.key === 'Enter') liga(); };
  m.append(titulo('Câmeras', 'Direto do Frigate'), el('section', { class: 'cartao vazio' }, bola('cam', 'forte'),
    el('h2', {}, f.estado === 'caiu' ? f.detalhe : f.estado === 'conectando' ? 'Procurando o Frigate…' : 'Conectar com o Frigate'),
    el('span', { class: 'sub' }, 'O endereço que você abre no navegador para ver as câmeras.'), el('div', { class: 'linha' }, campo, bt('Conectar', liga, null, true))));
}
// ---- página
function trocaModo(k) {
  modoCam = k; eventoAberto = null; painelTempo = '';
  if (k === 'historico') { if (!momento) { momento = agoraS() - 600; dia = zera(momento * 1000); } } else { momento = 0; dia = null; }
  pulaPara();
}
// troca só a imagem grande, o título e o que mudou de verdade. A última imagem fica na frente até a nova abrir: nada pisca
let camPag = null;
function capaDe(v) { if (!v || !v.videoWidth) return null; const k = el('canvas', { class: 'capa1' }); k.width = v.videoWidth; k.height = v.videoHeight; try { k.getContext('2d').drawImage(v, 0, 0); } catch { return null; } return k; }
function pulaPara() {
  const p = camPag, c = cameraAtual(); if (tela !== 'cameras' || modoCam === 'explorar' || !p || !p.raiz.isConnected || p.cam !== c.id) return desenha();
  const capa = capaDe(p.quadro.querySelector('video')), n = tocadores.length, novo = modoCam === 'vivo' ? quadroVivo(c) : quadroGravado(c), tocs = tocadores.slice(n), v = novo.querySelector('video');
  if (capa) { v.after(capa); v.requestVideoFrameCallback(() => capa.remove()); const a = novo.querySelector('.aviso'); if (a) new MutationObserver(() => { if (!a.hidden) capa.remove(); }).observe(a, { attributes: true }); }
  p.quadro.replaceWith(novo); for (const t of p.tocs) t.fecha(); tocadores = tocadores.filter((t) => !p.tocs.includes(t)); p.quadro = novo; p.tocs = tocs;
  const tit = tituloCam(c); p.titulo.replaceWith(tit); p.titulo = tit;
  const d = diaAtual().getTime(); if (d === p.dia) { if (modoCam === 'vivo') fita.cursor = 0; fita.painel(); fita.marca(); } else { const f = fita(c); p.fita.replaceWith(f); p.fita = f; p.dia = d; pintaFaixa(); }
  eventos(); pintaDetec();
}
function verEvento(e) { atual = e.camera; eventoAberto = e; momento = e.start_time; dia = zera(e.start_time * 1000); modoCam = 'historico'; tela = 'cameras'; menu(); pulaPara(); $('main').scrollTop = 0; }
function verMomento(s) {
  const lim = agoraS() - 20; if (s > lim + 40) return recado('Esse horário ainda não chegou.');
  eventoAberto = null; momento = Math.min(s, lim); dia = zera(momento * 1000); modoCam = 'historico'; pulaPara();
}
function tituloCam(c) {
  const sub = modoCam === 'vivo' ? c.nome + ' · imagem direto do Frigate' : modoCam === 'explorar' ? 'Tudo o que as câmeras viram' : c.nome + ' · ' + (eventoAberto ? `${nomeObjeto(eventoAberto.label)} · ${quando(eventoAberto)}` : 'gravação');
  return titulo('Câmeras', sub, el('div', { class: 'linha' }, [['vivo', 'Ao vivo'], ['historico', 'Histórico'], ['explorar', 'Explorar']].map(([k, l]) => pilula(l, modoCam === k, () => trocaModo(k)))));
}
function cameras(m) {
  if (!est.cameras.length) return conectar(m);
  const c = cameraAtual(); atual = c.id; const tit = tituloCam(c); m.append(tit);
  if (modoCam === 'explorar') return explorar(m);
  const outras = est.cameras.filter((x) => x !== c).map((o) => el('button', { type: 'button', class: 'troca', 'aria-label': 'Ver ' + o.nome, onclick: () => { atual = o.id; eventoAberto = null; quantosEv = 40; mudaEDesenha({ camera: o.id }); } },
    el('div', { class: 'quadro' }, vivo(o.id), el('div', { class: 'canto bl' }, el('span', { class: 'etiqueta nome' }, o.nome)))));
  const n = tocadores.length, quadro1 = modoCam === 'vivo' ? quadroVivo(c) : quadroGravado(c), tocs = tocadores.slice(n), fita1 = fita(c), raiz = el('div', { class: 'colunas' });
  camPag = { cam: c.id, raiz, quadro: quadro1, tocs, fita: fita1, titulo: tit, dia: diaAtual().getTime() }; m.append(raiz);
  raiz.append(...[el('div', { class: 'larga' }, quadro1, el('section', { class: 'faixaev', hidden: true, 'aria-label': 'Evento aberto' }), fita1),
    el('div', { class: 'estreita' }, outras.length ? cartao(el('h2', {}, 'Trocar câmera'), outras) : null, cartao(el('div', { class: 'linha base' }, el('h2', {}, 'Eventos'), el('span', { class: 'sub', id: 'eventosTit' })), el('div', { class: 'pilha lista', id: 'eventos' })))]);
  eventos(); pintaFaixa(); pintaDetec();
}
const telaCheia = (q) => (document.fullscreenElement ? document.exitFullscreen() : q.requestFullscreen()).catch(() => {});
const botaoSom = (v) => { const b = botao(v.muted ? 'mute' : 'vol', 'Ligar ou desligar o som', () => { comSom = v.muted; v.muted = !v.muted; b.replaceChildren(icone(v.muted ? 'mute' : 'vol')); }); return b; };
function quadroVivo(c) {
  const marca = el('span', { class: 'etiqueta espera' }, 'Abrindo'), v = vivo(c.id, marca); v.muted = !comSom;
  const q = el('div', { class: 'quadro grande' }, v, el('div', { class: 'canto tl' }, marca, el('span', { class: 'canto1', 'data-detec': c.id })),
    el('div', { class: 'canto bl some' }, botaoSom(v), botao('photo', 'Tirar foto', () => fotografa(c, v)), c.grava ? botaoGravar(c) : null),
    el('div', { class: 'canto br some' }, botao('pip', 'Soltar em PIP', () => app.pip(c.id)), est.config.semCaixinha ? null : botao('spk', 'Mostrar na tela da caixinha', () => app.cxAjustes({ chave: 'camera', valor: c.id }).then(() => recado(c.nome + ' na tela da caixinha')).catch(falha)), botao('full', 'Tela cheia', () => telaCheia(q))), c.ptz ? controlePtz(c) : null);
  return q;
}
// gravação: um evento (clipe) ou a hora a partir do momento escolhido
function quadroGravado(c) {
  const v = el('video', { autoplay: true }), aviso = el('div', { class: 'aviso', hidden: true }), marca = el('span', { class: 'etiqueta espera' }, 'Abrindo'), ev = eventoAberto, vez = (quadroGravado.vez = {}); v.muted = !comSom; if (ev && ev.has_snapshot) v.poster = urlEvento(ev, 'snapshot.jpg');
  let pedacos = [], fim = 0;
  const diz = (t) => { aviso.hidden = false; aviso.replaceChildren(el('strong', {}, t), bt('Ver ao vivo', () => trocaModo('vivo'), null, true)); marca.textContent = 'Sem gravação'; };
  // a gravação pula os buracos: converte o tempo do vídeo na hora de verdade
  const relogio = () => {
    let s = v.currentTime;
    for (const [a, b] of pedacos) { const i = Math.max(a, momento), d = b - i; if (d <= 0) continue; if (s <= d) return i + s; s -= d; }
    return momento + v.currentTime;
  };
  const anda = (d) => { v.currentTime = Math.max(0, Math.min((v.duration || 1e9) - 0.5, v.currentTime + d)); };
  const redondo = (txt, rotulo, f) => el('button', { type: 'button', class: 'redondo', 'aria-label': rotulo, title: rotulo, onclick: f }, txt);
  const toca = botao('pause', 'Pausar', () => (v.paused ? v.play().catch(() => {}) : v.pause()));
  const VEL = [1, 2, 4, 8], vel = redondo('1×', 'Velocidade', () => { v.playbackRate = VEL[(VEL.indexOf(v.playbackRate) + 1) % VEL.length]; vel.textContent = v.playbackRate + '×'; });
  v.onplay = v.onpause = () => { toca.replaceChildren(icone(v.paused ? 'play' : 'pause')); toca.title = toca.ariaLabel = v.paused ? 'Tocar' : 'Pausar'; };
  v.ontimeupdate = () => { if (vez !== quadroGravado.vez || !v.isConnected) return; fita.cursor = relogio(); marca.classList.remove('espera'); marca.textContent = horaS(fita.cursor); };
  v.onplaying = () => { aviso.hidden = true; };
  v.onerror = () => { if (v.isConnected && v.getAttribute('src')) diz('Essa gravação não abriu'); };
  v.onended = () => { if (!ev && v.isConnected && fim < agoraS() - 60) verMomento(fim); };
  const q = el('div', { class: 'quadro grande' }, v, el('div', { class: 'canto tl' }, marca), aviso,
    el('div', { class: 'canto bl some' }, toca, redondo('−10', 'Voltar 10 segundos', () => anda(-10)), redondo('+10', 'Avançar 10 segundos', () => anda(10)), vel),
    el('div', { class: 'canto br some' }, botaoSom(v), botao('photo', 'Tirar foto', () => app.fotoGravada(c.id, relogio()).then((x) => recado('Foto salva em ' + x)).catch(falha)), botao('full', 'Tela cheia', () => telaCheia(q))));
  tocadores.push({ fecha: () => { v.onerror = null; v.pause(); v.removeAttribute('src'); v.load(); } }); fita.cursor = momento;
  // evento: 3 s antes até 3 s depois; senão, a hora a partir do momento
  const de = (momento = Math.floor(momento) - (ev ? 3 : 0)); fim = Math.floor(Math.min(ev ? (ev.end_time || agoraS()) + 4 : de + 3600, agoraS() - 5));
  app.gravacoes(c.id, de, fim).then((l) => {
    if (vez !== quadroGravado.vez || !v.isConnected) return; pedacos = l; if (!l.length) return diz(ev ? 'Esse evento não tem gravação' : 'Não há gravação nesse horário');
    v.src = `${est.frigate.base}/vod/${encodeURIComponent(c.id)}/start/${de}/end/${fim}/master.m3u8`;
  }).catch(() => diz('O Frigate não respondeu'));
  return q;
}
const paraData = (s) => { const d = new Date(s * 1000), n = (x) => String(x).padStart(2, '0'); return [`${d.getFullYear()}-${n(d.getMonth() + 1)}-${n(d.getDate())}`, `${n(d.getHours())}:${n(d.getMinutes())}:${n(d.getSeconds())}`]; };
const daData = (dt, h) => new Date(`${dt}T${h.length === 5 ? h + ':00' : h}`).getTime() / 1000;
const campoData = (v, f) => el('input', { type: 'date', 'aria-label': 'Dia', value: v, max: paraData(agoraS())[0], onchange: f || null });
function irPara() {
  const [dt, h] = paraData(fita.cursor || agoraS() - 600), a = campoData(dt), b = el('input', { type: 'time', 'aria-label': 'Hora', value: h.slice(0, 5) });
  const ir = () => { const s = daData(a.value, b.value); if (!s) return recado('Escolha o dia e a hora.'); if (s <= agoraS()) painelTempo = ''; verMomento(s); }; a.onkeydown = b.onkeydown = (e) => { if (e.key === 'Enter') ir(); };
  return el('div', { class: 'linha quebra' }, a, b, bt('Ir', ir, null, true));
}
function exportar(c) {
  const k = eventoAberto ? [eventoAberto.start_time - 5, (eventoAberto.end_time || agoraS() - 20) + 5] : fita.cursor ? [fita.cursor - 15, fita.cursor + 45] : [agoraS() - 90, agoraS() - 30], [dt, h1] = paraData(k[0]), h2 = paraData(Math.min(k[1], agoraS() - 5))[1];
  const a = campoData(dt), tempo = (l, v) => el('input', { type: 'time', step: 1, 'aria-label': l, value: v }), de = tempo('Começo', h1), ate = tempo('Fim', h2);
  const b = bt('Salvar em Vídeos', async () => {
    const i = daData(a.value, de.value); let f = daData(a.value, ate.value); if (!i || !f) return recado('Escolha o começo e o fim.'); if (f < i) f += DIA; if (f > agoraS()) return recado('O fim ainda não chegou.');
    b.disabled = true; b.lastChild.textContent = 'Salvando…'; try { recado('Trecho salvo em ' + await app.exporta(c.id, i, f)); } catch (e) { falha(e); } b.disabled = false; b.lastChild.textContent = 'Salvar em Vídeos';
  }, 'baixa', true);
  return el('div', { class: 'linha quebra' }, a, el('span', { class: 'sub' }, 'das'), de, el('span', { class: 'sub' }, 'às'), ate, b, bt('Abrir a pasta', () => app.abrePasta('videos').catch(falha), 'pasta'));
}
// ---- eventos
const miniatura = (e) => el('img', { src: urlEvento(e, 'thumbnail.jpg'), alt: '', loading: 'lazy' });
const linhaEvento = (e) => el('button', { type: 'button', class: 'evento', 'data-ev': e.id, disabled: !e.has_clip, 'aria-current': eventoAberto && eventoAberto.id === e.id ? 'true' : null, 'aria-label': `Ver gravação: ${nomeObjeto(e.label)}, ${quando(e)}`, onclick: () => verEvento(e) }, miniatura(e), pinga(el('span', { class: 'cor' }, icone(iconeEv(e.label), 19)), e), dois(nomeObjeto(e.label), hora(new Date(e.start_time * 1000)) + ' · ' + durou1(e)), e.has_clip ? icone('play', 20) : null);
let quantosEv = 40;
function eventos() { // desenha a lista com o que a linha do tempo já buscou
  const d = $('eventos'); if (!d) return; const c = cameraAtual(), d0 = diaAtual().getTime() / 1000, tit = $('eventosTit'), l = visiveis(), chave = [c.id, d0, l.length, quantosEv, soTipo, fita.erro, l.map((e) => e.id + (e.end_time || '')).join()].join('|');
  tit.textContent = c.detecta && fita.lista && l.length ? l.length + (dia && !ehHoje(dia) ? ' nesse dia' : ' hoje') : '';
  if (!c.detecta) return d.replaceChildren(nota('A detecção está desligada nesta câmera, no Frigate. As gravações continuam na linha do tempo.'));
  if (!fita.lista) return fita.erro ? d.replaceChildren(el('span', { class: 'sub erro' }, 'Não deu para buscar os eventos.')) : null;
  if (d.dataset.k !== chave) {
    d.dataset.k = chave; d.replaceChildren(...l.slice(0, quantosEv).map(linhaEvento), ...(l.length > quantosEv ? [bt('Mostrar mais', () => { quantosEv += 40; eventos(); })] : []));
    if (!l.length) d.append(nota(fita.lista.length ? `Nada em ${TIPOS[soTipo][1]} nesse dia. Clique de novo em ${TIPOS[soTipo][1]} para ver tudo.` : 'Nada por aqui ' + (ehHoje(diaAtual()) ? 'ainda.' : 'nesse dia.')), bt('Ver outros dias', () => { Object.assign(explora, { camera: c.id, objeto: 'tudo', dia: '' }); trocaModo('explorar'); }));
  }
  for (const b of d.querySelectorAll('[data-ev]')) { const on = !!eventoAberto && b.dataset.ev === eventoAberto.id; if (on && !b.hasAttribute('aria-current')) { b.setAttribute('aria-current', 'true'); const y = b.offsetTop - d.offsetTop; if (y < d.scrollTop || y + b.offsetHeight > d.scrollTop + d.clientHeight) d.scrollTop = y - d.clientHeight / 2; } else if (!on) b.removeAttribute('aria-current'); }
}
// ---- explorar
const explora = { camera: '', objeto: 'tudo', dia: '' };
function explorar(m) {
  const objs = [...new Set(est.cameras.filter((c) => c.detecta && (!explora.camera || c.id === explora.camera)).flatMap((c) => c.objetos))]; if (!objs.includes(explora.objeto)) explora.objeto = 'tudo';
  const g = el('div', { class: 'galeria' }), pe = el('div', { class: 'linha' }), poe = (x) => () => { Object.assign(explora, x); desenha(); }, nome = (id) => (est.cameras.find((c) => c.id === id) || { nome: id }).nome; let ultimo = 0;
  m.append(cartao(el('div', { class: 'linha quebra' }, el('div', { class: 'linha quebra junta cresce' }, pilula('Todas as câmeras', !explora.camera, poe({ camera: '' })), est.cameras.map((c) => pilula(c.nome, explora.camera === c.id, poe({ camera: c.id })))), campoData(explora.dia, (e) => poe({ dia: e.target.value })()), explora.dia ? bt('Qualquer dia', poe({ dia: '' })) : null),
    el('div', { class: 'linha quebra junta' }, [['tudo', 'Tudo'], ...objs.map((o) => [o, plural(o)])].map(([k, l]) => pilula(l, explora.objeto === k, poe({ objeto: k }))))), g, pe);
  const mais = async () => {
    const d0 = explora.dia ? daData(explora.dia, '00:00') : 0; pe.replaceChildren(el('span', { class: 'sub' }, 'Buscando…'));
    try {
      const l = await app.eventos({ camera: explora.camera, objetos: explora.objeto === 'tudo' ? null : [explora.objeto], de: d0 || null, ate: ultimo || (d0 ? d0 + DIA : null), limite: 40 }); if (!g.isConnected) return;
      if (l.length) ultimo = l[l.length - 1].start_time;
      g.append(...l.map((e) => el('button', { type: 'button', class: 'achadinho', disabled: !e.has_clip || !est.cameras.some((c) => c.id === e.camera), 'aria-label': `Ver gravação: ${nomeObjeto(e.label)}, ${quando(e)}`, onclick: () => verEvento(e) }, miniatura(e), el('div', { class: 'linha junta' }, pinga(el('span', { class: 'cor' }, icone(iconeEv(e.label), 19)), e), dois(nomeObjeto(e.label), `${nome(e.camera)} · ${quando(e)}`)))));
      pe.replaceChildren(l.length === 40 ? bt('Mostrar mais', mais) : el('span', { class: 'sub' }, g.children.length ? 'Isso é tudo.' : 'Nada encontrado com esse filtro.'));
    } catch { if (g.isConnected) pe.replaceChildren(el('span', { class: 'sub erro' }, 'Não deu para buscar os eventos.'), bt('Tentar de novo', mais)); }
  };
  mais();
}
