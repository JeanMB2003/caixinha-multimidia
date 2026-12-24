'use strict';
// Cameras: ao vivo, historico (gravacao do Frigate) e explorar, como em caixinha2/qml/cameras. O video vem em pedacos; o proximo entra quando este acaba.
const TIPOS = [['pessoa', 'person', 'Pessoas', '#FFC067'], ['carro', 'directions_car', 'Carros', '#8FB4FF'], ['bicho', 'pets', 'Animais', '#7BE0A6'], ['outro', 'category', 'Outros', '#D9A3F5']];
const C = { aba: 'vivo', cam: '', dia: '', d: null, tipo: '', zoom: 1, t: 0, ev: null, mostra: 40, vez: 0, exp: [], ate: 0, grava: {} };
const PEDACO = 60, agoraS = () => Date.now() / 1000, corTipo = (k) => (TIPOS.find((t) => t[0] === k) || TIPOS[3])[3];
const diaDe = (s) => { const d = new Date(s * 1000); return `${d.getFullYear()}-${dois(d.getMonth() + 1)}-${dois(d.getDate())}`; }, somaDia = (dia, n) => { const d = new Date(dia + 'T12:00'); d.setDate(d.getDate() + n); return diaDe(d / 1000); };
const hms = (s, seg) => { const d = new Date(s * 1000); return `${dois(d.getHours())}:${dois(d.getMinutes())}${seg ? ':' + dois(d.getSeconds()) : ''}`; };
const nomeDia = (dia) => (dia === diaDe(agoraS()) ? 'Hoje' : dia === somaDia(diaDe(agoraS()), -1) ? 'Ontem' : new Date(dia + 'T12:00').toLocaleDateString('pt-BR', { weekday: 'short', day: '2-digit', month: '2-digit' }));
const duraEv = (e) => { const s = Math.max(1, Math.round((e.f || agoraS()) - e.t)); return !e.f && agoraS() - e.t < 900 ? 'agora' : s < 60 ? s + ' s' : `${Math.floor(s / 60)} min${s % 60 ? ` ${s % 60} s` : ''}`; };
const camsJa = () => (E.d && E.d.cameras) || [], achaCam = (id) => camsJa().find((c) => c.id === id), camHist = () => achaCam(C.cam) || camsJa()[0];
const ficha = (on, dado, h) => `<button class="ficha${on ? ' on' : ''}" ${dado}>${h}</button>`;
function baixa(u, nome) { const a = document.createElement('a'); a.href = u; a.download = nome || ''; document.body.append(a); a.click(); a.remove(); }
const quando = (s) => `${diaDe(s)}_${hms(s, true).replace(/:/g, '-')}`;

// ---------------------------------------------------------------- a pagina
function paginaCameras() {
  const l = camsJa(); if (!achaCam(C.cam)) C.cam = l.length === 1 ? l[0].id : '';
  $('#cabas').innerHTML = [['vivo', 'Ao vivo'], ['hist', 'Histórico'], ['exp', 'Explorar']].map((a) => ficha(C.aba === a[0], `data-aba="${a[0]}" role="tab" aria-selected="${C.aba === a[0]}"`, a[1])).join('');
  const atual = C.aba === 'hist' ? (camHist() || {}).id : C.cam;
  $('#ccams').innerHTML = C.aba === 'exp' || l.length < 2 ? '' : (C.aba === 'vivo' ? ficha(!C.cam, 'data-cam1=""', 'Todas') : '') + l.map((c) => ficha(c.id === atual, `data-cam1="${esc(c.id)}"`, esc(c.nome))).join('');
  for (const a of ['vivo', 'hist', 'exp']) $('#c' + a).hidden = C.aba !== a;
  $('#cdiz').textContent = C.aba === 'exp' ? 'tudo o que as câmeras viram' : C.aba === 'hist' ? 'gravações' : C.cam ? 'ao vivo' : '';
  for (const v of [...vistas.values()]) if (v.quadro.closest('#cams')) v.fecha();
  const so = C.cam ? l.filter((c) => c.id === C.cam) : l;
  $('#cams').innerHTML = C.aba !== 'vivo' ? '' : so.map(quadro).join('') || `<div class="quadro"><p>${E.d && E.d.cameras ? 'Nenhuma câmera' : falta('cameras', 'O Frigate')}</p></div>`;
  if (C.aba === 'vivo' && l.length) ligaQuadros($('#cams'), C.cam ? 720 : 540);
  const c = achaCam(C.cam); $('#cferra').innerHTML = c && C.aba === 'vivo' ? ferramentas(c) : l.length ? '<p class="nada">Toque numa câmera para ver os controles dela.</p>' : ''; viu();
}
function escolheCam(id) { if (C.cam === id && C.aba === 'vivo') return abreCamera(id); C.cam = id; C.ev = null; paginaCameras(); if (C.aba === 'hist') abreDia(C.dia); }
function aba(a) { if (C.aba === a) return; C.aba = a; if (a !== 'hist') paraVideo(); paginaCameras(); if (a === 'hist') abreDia(C.dia || diaDe(agoraS())); if (a === 'exp' && !C.exp.length) explora(true); }
document.addEventListener('click', (e) => {
  const q = (s) => e.target.closest(s), a = q('[data-aba]'), c = q('[data-cam1]'), t = q('[data-tipo]'); if (a) return aba(a.dataset.aba); if (c) return escolheCam(c.dataset.cam1);
  if (t) { C.tipo = C.tipo === t.dataset.tipo ? '' : t.dataset.tipo; C.mostra = 40; return C.aba === 'exp' ? explora(true) : desenhaDia(); }
  const f = q('[data-ferra]'); if (f) return ferra(f.dataset.ferra, f.closest('[data-de]').dataset.de);
  const v = q('[data-ev]'); if (v) { const x = [...((C.d && C.d.ev) || []), ...C.exp].find((y) => y.id === v.dataset.ev); if (x) abreEvento(x); }
});

// ---- o que da para fazer com uma camera ao vivo. As setas so aparecem na que gira
function ferramentas(c) {
  const b = (f, g, n, on) => `<button class="ficha${on ? ' on' : ''}" data-ferra="${f}">${ic(g)}${n}</button>`, g = C.grava[c.id], s = (p, i, n) => `<button class="red" data-gira="${p}" aria-label="${n}">${ic(i)}</button>`;
  return `<div class="fichas" data-de="${esc(c.id)}">${b('foto', 'photo_camera', 'Foto')}${c.grava ? b('grava', g ? 'stop' : 'fiber_manual_record', g ? 'Parar e baixar' : 'Gravar', g) : ''}${b('mini', 'picture_in_picture_alt', 'Flutuar')}${b('cheia', 'fullscreen', 'Tela cheia')}${c.grava ? b('hist', 'history', 'Histórico') : ''}</div>`
    + (c.gira || c.zoom ? `<div class="setas" data-de="${esc(c.id)}">${c.gira ? s('esquerda', 'keyboard_arrow_left', 'Virar para a esquerda') + s('cima', 'keyboard_arrow_up', 'Virar para cima') + s('baixo', 'keyboard_arrow_down', 'Virar para baixo') + s('direita', 'keyboard_arrow_right', 'Virar para a direita') : ''}${c.zoom ? s('longe', 'zoom_out', 'Afastar') + s('perto', 'zoom_in', 'Aproximar') : ''}</div>` : '');
}
function ferra(f, id) {
  const c = achaCam(id); if (!c) return;
  if (f === 'foto') { baixa(url(`/api/camera/${id}.jpg?h=1080&t=${Date.now()}`), `${id}-${quando(agoraS())}.jpg`); avisa('Foto baixada neste aparelho'); }
  if (f === 'grava') gravar(c); if (f === 'mini') { fecha(); soltaMini(id); } if (f === 'hist') { fecha(); C.cam = id; C.ev = null; C.aba = 'hist'; vai('cameras'); paginaCameras(); abreDia(diaDe(agoraS())); }
  if (f === 'cheia') { const q = $('#cobre .grande') || $(`#cams [data-cam="${CSS.escape(id)}"]`); if (document.fullscreenElement) document.exitFullscreen(); else if (q && q.requestFullscreen) q.requestFullscreen().catch(() => abreCamera(id)); else abreCamera(id); }
}
// o Frigate ja grava sem parar: aqui so se marca o comeco e, no fim, se baixa o pedaco
function gravar(c) {
  const g = C.grava[c.id], ve = () => { const x = achaCam(c.id); for (const f of $$(`.ferramentas:has([data-de="${CSS.escape(c.id)}"])`)) f.innerHTML = ferramentas(x || c); };
  if (!g) { C.grava[c.id] = { de: agoraS(), fim: setTimeout(() => gravar(c), 29 * 60000) }; avisa(`Gravando ${c.nome}. Toque em parar para baixar`); return ve(); }
  clearTimeout(g.fim); delete C.grava[c.id]; ve(); const ate = Math.max(agoraS(), g.de + 2); avisa('Guardando o vídeo. O download começa em instantes');
  setTimeout(() => baixa(url(`/api/gravacao/${c.id}.mp4?de=${g.de.toFixed(0)}&ate=${ate.toFixed(0)}&baixa=1`)), 14000);
}

// ---- setas: anda enquanto esta apertada. O servidor para sozinho se este navegador sumir
let giro = null, filaGiro = Promise.resolve();
const mandaGiro = (cam, para) => (filaGiro = filaGiro.then(() => api('gira', { cam, para })).then(() => true, (e) => { paraGiro(true); avisa(e instanceof TypeError ? 'Sem conexão com a caixinha' : e.message); return false; }));
function paraGiro(calado) { if (!giro) return; const g = giro; giro = null; clearInterval(g.rel); if (!calado) setTimeout(() => mandaGiro(g.cam, 'para'), Math.max(0, 350 - (Date.now() - g.em))); }
function comecaGiro(b) { paraGiro(); const cam = b.closest('[data-de]').dataset.de, para = b.dataset.gira; giro = { cam, em: Date.now(), rel: setInterval(() => mandaGiro(cam, para), 700) }; mandaGiro(cam, para); }
document.addEventListener('pointerdown', (e) => { const b = e.target.closest('[data-gira]'); if (b && !e.button) { e.preventDefault(); comecaGiro(b); } });
for (const n of ['pointerup', 'pointercancel', 'blur']) addEventListener(n, () => paraGiro());
document.addEventListener('visibilitychange', () => { if (document.hidden) paraGiro(); });
document.addEventListener('contextmenu', (e) => { if (e.target.closest('[data-gira]')) e.preventDefault(); });
document.addEventListener('click', (e) => { const b = e.target.closest('[data-gira]'); if (b && !e.detail) { comecaGiro(b); paraGiro(); } });      // pelo teclado: um toque curto

// ---- camera flutuante: fica por cima ao trocar de pagina; arrasta, toca para abrir
function soltaMini(id) {
  const m = $('#mini'); for (const v of [...vistas.values()]) if (m.contains(v.quadro)) v.fecha(); m.innerHTML = ''; m.hidden = !id; const c = achaCam(id); if (!c) { m.hidden = true; return; }
  m.innerHTML = quadro(c) + `<button class="red" aria-label="Fechar a câmera flutuante">${ic('close')}</button>`; new AoVivo($('.quadro', m), id, 360); $('.red', m).onclick = () => soltaMini(''); let p = null;
  m.onpointerdown = (e) => { if (e.target.closest('.red')) return; const r = m.getBoundingClientRect(); p = { x: e.clientX, y: e.clientY, l: r.left, t: r.top, foi: false }; m.setPointerCapture(e.pointerId); };
  m.onpointermove = (e) => { if (!p) return; const x = e.clientX - p.x, y = e.clientY - p.y; if (!p.foi && Math.hypot(x, y) < 6) return; p.foi = true; m.style.inset = 'auto'; m.style.left = Math.max(4, Math.min(innerWidth - m.offsetWidth - 4, p.l + x)) + 'px'; m.style.top = Math.max(4, Math.min(innerHeight - m.offsetHeight - 4, p.t + y)) + 'px'; };
  m.onpointerup = () => { if (p && !p.foi) abreCamera(id); p = null; }; m.onpointercancel = () => (p = null);
}
addEventListener('resize', () => ($('#mini').style = ''));

// ---------------------------------------------------------------- historico
const fichasTipo = (l) => `<div class="fichas">${TIPOS.map((t) => { const n = l ? l.filter((e) => e.k === t[0]).length : -1; return `<button class="ficha tipo${C.tipo === t[0] ? ' so' : ''}" data-tipo="${t[0]}" aria-pressed="${C.tipo === t[0]}">${ic(t[1]).replace('<i', `<i style="color:${t[3]}"`)}${t[2]}${n >= 0 ? ' ' + n : ''}</button>`; }).join('')}</div>`;
function paraVideo() { const v = $('#chist video'); if (v) { v.onerror = v.onended = null; v.removeAttribute('src'); v.load(); } C.ev = null; C.t = 0; }
async function abreDia(dia, depois) {
  const c = camHist(); if (!c) { $('#chist').innerHTML = '<p class="nada">Nenhuma câmera</p>'; return; } const vez = ++C.vez, outro = dia !== C.dia || !C.d || C.d.cam !== c.id; C.dia = dia;
  if (outro) { C.d = null; C.mostra = 40; if (!depois) paraVideo(); } if (!$('#ctoca')) montaHist(); desenhaDia();
  try { const d = await api(`dia?cam=${encodeURIComponent(c.id)}&dia=${dia}`); if (vez !== C.vez) return; C.d = { ...d, cam: c.id }; C.ruim = ''; } catch (e) { if (vez !== C.vez) return; C.ruim = e instanceof TypeError ? 'Sem conexão com a caixinha' : e.message; }
  desenhaDia(); if (depois && C.d) depois();
}
function montaHist() {
  $('#chist').innerHTML = `<div class="filme" id="ctoca"><video controls playsinline hidden></video><img alt="" hidden><p class="nada">Toque na linha do tempo ou num evento para assistir.</p></div><div id="cev"></div>
    <div class="cartao pilha"><div class="linha"><button class="red" data-dia="-1" aria-label="Dia anterior">${ic('chevron_left')}</button><input type="date" id="cdia" aria-label="Dia"><b id="cqual"></b><button class="red" data-dia="1" aria-label="Dia seguinte">${ic('chevron_right')}</button><span class="fichas" id="czoom"></span></div>
    <div class="fita" id="cfita" tabindex="0" role="slider" aria-label="Linha do tempo: setas andam 10 segundos"></div><div id="ctipos"></div>
    <form class="linha" id="chora"><input type="time" step="1" aria-label="Horário" required><button class="ficha">${ic('schedule')}Ir para o horário</button></form>
    <details id="cexporta"><summary>Baixar um trecho</summary><form class="linha"><label>De <input type="time" step="1" name="de" required></label><label>até <input type="time" step="1" name="ate" required></label><button class="ficha">${ic('file_download')}Baixar</button></form></details></div>
    <div class="cartao"><h3><span>Eventos</span><em id="cnev"></em></h3><div class="lista fotos" id="clista"></div></div>`;
  const naHora = (t) => { const [h, m, s] = t.split(':').map(Number); return new Date(C.dia + 'T00:00').getTime() / 1000 + h * 3600 + m * 60 + (s || 0); };
  $('#chora').onsubmit = (e) => { e.preventDefault(); vaiHora(naHora($('#chora input').value)); };
  $('#cexporta form').onsubmit = (e) => { e.preventDefault(); const de = naHora(e.target.de.value), ate = naHora(e.target.ate.value); if (ate <= de) return avisa('O fim tem de ser depois do começo'); if (ate - de > 1800) return avisa('No máximo 30 minutos por vez'); if (ate > agoraS()) return avisa('Esse horário ainda não chegou'); baixa(url(`/api/gravacao/${camHist().id}.mp4?de=${de}&ate=${ate}&baixa=1`)); avisa('Pedindo o vídeo. O download começa em instantes'); };
  $('#cdia').onchange = (e) => { if (e.target.value && e.target.value <= diaDe(agoraS())) abreDia(e.target.value); else desenhaDia(); };
  for (const b of $$('[data-dia]', $('#chist'))) b.onclick = () => abreDia(somaDia(C.dia, +b.dataset.dia));
  const f = $('#cfita'); f.onclick = (e) => { if (!C.d) return; const r = $('.dentro', f).getBoundingClientRect(); vaiHora(C.d.de + (e.clientX - r.left) / r.width * (C.d.ate - C.d.de)); };
  f.onkeydown = (e) => { const n = { ArrowLeft: -10, ArrowRight: 10 }[e.key]; if (n && C.t) { e.preventDefault(); vaiHora(C.t + n); } };
}
function desenhaDia() {
  if (!$('#ctoca')) return; const d = C.d, hoje = diaDe(agoraS()), l = d ? d.ev.filter((e) => !C.tipo || e.k === C.tipo) : [];
  $('#cdia').value = C.dia; $('#cdia').max = hoje; $('#cqual').textContent = nomeDia(C.dia); $('[data-dia="1"]').disabled = C.dia >= hoje; $('#ctipos').innerHTML = fichasTipo(d ? d.ev : null); $('#cnev').textContent = d ? l.length || '' : '';
  $('#czoom').innerHTML = [[1, '24 h'], [4, '6 h'], [24, '1 h']].map((z) => ficha(C.zoom === z[0], `data-zoom="${z[0]}"`, z[1])).join(''); for (const b of $$('[data-zoom]')) b.onclick = () => { C.zoom = +b.dataset.zoom; desenhaDia(); mostraT(true); };
  const f = $('#cfita'), x = f.scrollLeft, tam = d ? d.ate - d.de : 86400, por = (t) => (100 * (t - d.de) / tam).toFixed(3), passo = C.zoom === 24 ? 0.25 : C.zoom === 4 ? 1 : innerWidth < 700 ? 6 : 3;
  f.innerHTML = `<div class="dentro" style="width:${C.zoom * 100}%">${d ? d.horas.map((h) => `<span class="gravou" style="left:${100 * h[0] / 24}%;width:${100 / 24}%;opacity:${Math.max(0.25, Math.min(1, h[1] / 3600))}"></span>`).join('') + l.map((e) => `<span class="viu" style="left:${por(e.t)}%;width:${(100 * ((e.f || e.t + 5) - e.t) / tam).toFixed(3)}%;background:${corTipo(e.k)}"></span>`).join('') : ''}${Array.from({ length: Math.ceil(24 / passo) }, (_, i) => `<small style="left:${100 * i * passo / 24}%">${dois(Math.floor(i * passo))}:${dois((i * passo % 1) * 60)}</small>`).join('')}<span class="onde" hidden></span></div>`; f.scrollLeft = x; mostraT();
  $('#clista').innerHTML = l.slice(0, C.mostra).map((e) => `<button class="it${C.ev && C.ev.id === e.id ? ' on' : ''}" data-ev="${esc(e.id)}"><img loading="lazy" alt="" src="${url(`/api/alerta/${esc(e.id)}.jpg`)}"><span><b>${esc(e.nome)}</b><small>${hms(e.t, true)} · ${duraEv(e)}${e.zona ? ' · ' + esc(e.zona) : ''}</small></span>${ic('play_arrow')}</button>`).join('') + (l.length > C.mostra ? `<button class="largo" id="cmais">Mostrar mais ${l.length - C.mostra}</button>` : '')
    || `<p class="nada">${C.ruim ? esc(C.ruim) : !d ? 'Buscando…' : C.tipo ? 'Nada desse tipo nesse dia.' : (camHist() || {}).detecta === false ? 'Esta câmera não detecta nada, só mostra a imagem.' : 'Nada visto nesse dia.'}</p>`;
  if ($('#cmais')) $('#cmais').onclick = () => { C.mostra += 60; desenhaDia(); }; veEvento(l);
}
function mostraT(centra) { const o = $('#cfita .onde'); if (!o) return; o.hidden = !C.t || !C.d || C.t < C.d.de || C.t > C.d.ate; if (o.hidden) return; const p = (C.t - C.d.de) / (C.d.ate - C.d.de), f = $('#cfita'); o.style.left = 100 * p + '%'; if (centra) f.scrollLeft = p * $('.dentro', f).offsetWidth - f.clientWidth / 2; }
function veEvento(l) {
  const e = C.ev, k = e ? l.findIndex((x) => x.id === e.id) : -1, c = camHist(); $('#cev').innerHTML = C.t ? `<div class="cartao linha evento"${e ? ` style="border-left:6px solid ${corTipo(e.k)}"` : ''}><span><b>${e ? `${esc(e.nome)}, ` : ''}${hms(e ? e.t : C.t, true)}</b><small>${e ? `${duraEv(e)}${e.zona ? ' · ' + esc(e.zona) : ''} · ${e.certeza}% de certeza` : 'gravação de ' + esc(c.nome)}</small></span>
    ${e ? `<button class="red" id="eant" aria-label="Evento anterior"${k < 0 || k >= l.length - 1 ? ' disabled' : ''}>${ic('skip_previous')}</button><button class="red" id="epro" aria-label="Próximo evento"${k <= 0 ? ' disabled' : ''}>${ic('skip_next')}</button>` : ''}<button class="ficha" id="efoto">${ic('photo_camera')}Foto</button>${e && e.f ? `<button class="ficha" id="ebaixa">${ic('file_download')}Baixar</button>` : ''}<button class="ficha" id="evivo">Ao vivo</button></div>` : '';
  if (!C.t) return; if (e) { $('#eant').onclick = () => abreEvento(l[k + 1]); $('#epro').onclick = () => abreEvento(l[k - 1]); } $('#evivo').onclick = () => { C.cam = c.id; aba('vivo'); };
  $('#efoto').onclick = () => { baixa(url(`/api/momento/${c.id}.png?t=${C.t.toFixed(1)}`), `${c.id}-${quando(C.t)}.png`); avisa('Pedindo a foto desse instante'); }; if ($('#ebaixa')) $('#ebaixa').onclick = () => { baixa(url(`/api/gravacao/${c.id}.mp4?de=${(e.t - 5).toFixed(0)}&ate=${Math.min(e.f + 5, e.t + 1790).toFixed(0)}&baixa=1`)); avisa('Pedindo o vídeo. O download começa em instantes'); };
}
function abreEvento(e) {
  if (!e.clipe) return avisa('Esse evento não tem gravação'); fecha(); if (PAGS[pagina] !== 'cameras') vai('cameras'); C.cam = e.cam; const toca = () => { C.ev = e; assiste(e.t - 5, Math.min((e.f || agoraS() - 20) + 5, e.t + 115)); };
  const dia = diaDe(e.t); if (C.aba !== 'hist') { C.aba = 'hist'; paginaCameras(); } if (C.dia !== dia || !C.d || C.d.cam !== e.cam) { paginaCameras(); abreDia(dia, toca); } else toca();
}
function vaiHora(t) { if (t > agoraS()) return avisa('Esse horário ainda não chegou'); C.ev = null; t = Math.min(t, agoraS() - 20); assiste(t, t + PEDACO); }
// toca de..ate e emenda no pedaco seguinte. Se o navegador nao abre o video (H.265), mostra a foto do instante e anda por passos
function assiste(de, ate) {
  const c = camHist(), v = $('#ctoca video'), g = $('#ctoca img'), p = $('#ctoca p'); ate = Math.min(ate, agoraS() - 5); if (!c || ate - de < 2) return avisa('Essa gravação ainda está sendo guardada'); de = Math.floor(de); ate = Math.ceil(ate); C.t = de; const src = url(`/api/gravacao/${c.id}.mp4?de=${de}&ate=${ate}`);
  g.hidden = true; $$('.passos', $('#ctoca')).forEach((x) => x.remove()); p.hidden = false; p.textContent = 'Buscando a gravação…'; v.hidden = true; C.fonte = src; desenhaDia(); mostraT(true); if (innerWidth < 1000) $('#ctoca').scrollIntoView({ block: 'nearest', behavior: suave() });
  v.onloadeddata = () => { p.hidden = true; v.hidden = false; }; v.ontimeupdate = () => { if (v.currentTime) { C.t = Math.min(ate, de + v.currentTime); mostraT(); } };
  v.onended = () => { const l = agoraS() - 25; if (ate >= l) { avisa('Chegou no agora'); return; } C.ev = null; assiste(ate, ate + PEDACO); };
  v.onerror = async () => {
    if (C.fonte !== src) return; const r = await fetch(src, { method: 'HEAD' }).catch(() => null); if (C.fonte !== src) return; v.hidden = true; p.hidden = false;
    if (!r || !r.ok) { p.textContent = r && r.status === 404 ? 'Não há gravação nesse horário.' : 'O vídeo não chegou. Tente de novo.'; return; }
    foto(de);
  };
  v.src = src; v.play().catch(() => {});
}
function foto(t) {
  const c = camHist(), g = $('#ctoca img'), p = $('#ctoca p'); C.t = Math.min(t, agoraS() - 20); g.hidden = false; g.src = url(`/api/momento/${c.id}.png?t=${C.t.toFixed(1)}`); g.onerror = () => { g.hidden = true; }; p.hidden = false; p.textContent = 'Este navegador não toca o vídeo desta câmera. Veja foto a foto, ou baixe o trecho.';
  $$('.passos', $('#ctoca')).forEach((x) => x.remove()); $('#ctoca').insertAdjacentHTML('beforeend', `<div class="fichas passos">${[-10, -1, 1, 10].map((n) => ficha(false, `data-passo="${n}"`, `${n > 0 ? '+' : '−'}${Math.abs(n)} s`)).join('')}</div>`); for (const b of $$('[data-passo]')) b.onclick = () => foto(C.t + +b.dataset.passo); mostraT();
}
let espAlerta; function novoAlerta() { if (C.aba !== 'hist' || C.dia !== diaDe(agoraS()) || PAGS[pagina] !== 'cameras') return; clearTimeout(espAlerta); espAlerta = setTimeout(() => C.aba === 'hist' && C.dia === diaDe(agoraS()) && abreDia(C.dia), 1500); }

// ---------------------------------------------------------------- explorar: todas as cameras, do mais novo ao mais velho
async function explora(zero) {
  if (zero) { C.exp = []; C.ate = agoraS(); C.vez2 = (C.vez2 || 0) + 1; } const vez = C.vez2; if (C.buscando === vez) return; C.buscando = vez; C.ruim2 = ''; desenhaExp();
  try { const r = await api(`eventos?antes=${C.ate}&tipo=${C.tipo}`); if (vez !== C.vez2) return; const tem = new Set(C.exp.map((e) => e.id)); C.exp.push(...r.ev.filter((e) => !tem.has(e.id))); C.ate = r.ate; } catch (e) { if (vez !== C.vez2) return; C.ruim2 = e instanceof TypeError ? 'Sem conexão com a caixinha' : e.message; }
  C.buscando = 0; desenhaExp();
}
function desenhaExp() {
  $('#cexp').innerHTML = fichasTipo() + `<div class="grexp">${C.exp.map((e) => `<button class="exp" data-ev="${esc(e.id)}"><img loading="lazy" alt="" src="${url(`/api/alerta/${esc(e.id)}.jpg`)}"><b>${ic(e.icone).replace('<i', `<i style="color:${corTipo(e.k)}"`)}${esc(e.nome)}</b><small>${esc(e.local)} · ${diaDe(e.t) === diaDe(agoraS()) ? '' : nomeDia(diaDe(e.t)) + ' '}${hms(e.t)} · ${duraEv(e)}</small></button>`).join('')}</div>` + (C.buscando ? '<p class="nada">Buscando…</p>' : C.ruim2 ? `<p class="nada">${esc(C.ruim2)}</p><button class="largo forte" id="xmais">Tentar de novo</button>` : C.ate ? '<button class="largo forte" id="xmais">Mostrar mais antigos</button>' : `<p class="nada">${C.exp.length ? 'Não há mais antigos.' : 'Nada encontrado.'}</p>`);
  if ($('#xmais')) $('#xmais').onclick = () => explora(false);
}

// ---- o que a camera acabou de ver: recado com a foto, so com a pagina aberta. Ligar e o som sao de cada aparelho
const O = { nao: !!localStorage.getItem('semAviso'), som: !!localStorage.getItem('somAviso'), visto: new Set((sessionStorage.getItem('avisos') || '').split(',')), sai: 0, voz: null };
function fechaOlha() { clearTimeout(O.sai); $('#olha').hidden = true; $('#olha').innerHTML = ''; }
function olhaAviso(l) {
  const a = l.filter((x) => !O.visto.has(x.id)).pop(); if (!a) return; for (const x of l) O.visto.add(x.id); sessionStorage.setItem('avisos', l.map((x) => x.id).join()); if (O.nao) return;
  const o = $('#olha'); o.innerHTML = `<button class="corpo"><img alt="" src="${url(`/api/alerta/${esc(a.id)}.jpg`)}"><span><b>${ic(a.icone)}${esc(a.nome)} · ${esc(a.local)}</b><small>${esc(a.hora)} · ver ao vivo</small></span></button><button class="red" aria-label="Fechar o aviso">${ic('close')}</button>`;
  o.hidden = false; $('img', o).onerror = (e) => { e.target.onerror = () => e.target.remove(); e.target.src = url(`/api/camera/${encodeURIComponent(a.cam)}.jpg?h=180`); };      // a foto do evento as vezes demora: a da camera serve
  $('.corpo', o).onclick = () => { fechaOlha(); abreCamera(a.cam); }; $('.red', o).onclick = fechaOlha; clearTimeout(O.sai); O.sai = setTimeout(fechaOlha, a.segundos * 1000); if (O.som) toque();
}
// dois toques curtos. O navegador so deixa tocar depois do primeiro toque na pagina
function toque() {
  try {
    const c = O.voz || (O.voz = new AudioContext()); c.resume(); if (c.state === 'suspended' && !(navigator.userActivation || {}).hasBeenActive) return;
    [880, 1175].forEach((f, i) => { const o = c.createOscillator(), g = c.createGain(), t = c.currentTime + i * .16; o.frequency.value = f; g.gain.setValueAtTime(.0001, t); g.gain.exponentialRampToValueAtTime(.18, t + .02); g.gain.exponentialRampToValueAtTime(.0001, t + .3); o.connect(g).connect(c.destination); o.start(t); o.stop(t + .32); });
  } catch { /* sem som neste aparelho */ }
}
document.addEventListener('pointerdown', () => { if (O.som && !O.voz) try { O.voz = new AudioContext(); } catch { /* sem som */ } });
