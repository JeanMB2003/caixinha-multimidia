'use strict';
// A tela inicial da caixinha no navegador. Tudo vem de /api/estado (2 em 2 segundos, so com a pagina a vista).
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)], url = (p) => p;
const esc = (t) => String(t ?? '').replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`), ic = (n) => `<i aria-hidden="true">${esc(n)}</i>`;
const E = { d: null, visto: {}, editando: false, falhas: 0, dentro: false, vez: 0, voo: 0 };
const APPS = {
  ytmusic: { n: 'YT Music', g: 'smart_display', c: '#e62117', la: 1 }, radio: { n: 'Rádio', g: 'radio', c: '#f26b1d', la: 1 }, chromium: { n: 'Chromium', g: 'public', c: '#4285f4', la: 1 },
  casa: { n: 'Casa', g: 'home', c: '#13a37a', p: 'casa' }, links: { n: 'Links', g: 'link', c: '#1e88e5', p: 'links' }, cameras: { n: 'Câmeras', g: 'videocam', c: '#00897b', p: 'cameras' },
  monitor: { n: 'Monitor', g: 'monitor_heart', c: '#0f7f8c', p: 'servidor' }, ajustes: { n: 'Ajustes', g: 'settings', c: '#5b6b8c' },
};
const PAGS = ['inicio', 'servidor', 'casa', 'cameras', 'links'];

// ---------------------------------------------------------------- conversa com o servidor
async function api(rota, corpo) {
  const r = await fetch('/api/' + rota, corpo === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Caixinha': '1' }, body: JSON.stringify(corpo) });
  const d = await r.json().catch(() => ({}));
  if (r.status === 401) mostraEntrada();
  if (!r.ok) throw new Error(d.erro || 'Não deu certo, tente de novo');
  return d;
}
// depois de um comando a tela ja mudou por conta propria: leitura comecada antes dele nao vale, e a proxima redesenha tudo o que ele mexe
const manda = (rota, corpo) => { E.vez++; E.voo++; const fim = () => { E.vez++; E.voo--; for (const k of ['musica', 'som', 'luzes', 'icones', 'servidor', 'grade', 'links']) E.visto[k] = ''; }; return api(rota, corpo).then(() => { fim(); busca(500); return true; }, (e) => { fim(); avisa(e instanceof TypeError ? 'Sem conexão com a caixinha' : e.message); busca(); return false; }); };
let relogioBusca, relogioAviso;
function avisa(t) { const a = $('#aviso'); a.textContent = t; a.hidden = false; clearTimeout(relogioAviso); relogioAviso = setTimeout(() => (a.hidden = true), 3500); }
function busca(em = 0) { clearTimeout(relogioBusca); relogioBusca = setTimeout(le, em); }
async function le() {
  if (!E.dentro || document.hidden) return;
  const vez = E.vez;
  try { const d = await api('estado'); if (vez !== E.vez || E.voo) return busca(300); E.d = d; E.em = performance.now(); if (E.falhas > 1) avisa('Conectado de novo'); E.falhas = 0; }
  catch { if (!E.dentro) return; if (++E.falhas === 2) avisa('Sem conexão com a caixinha'); return busca(Math.min(15000, 2000 * E.falhas)); }
  try { mostra(); } catch (e) { console.error(e); }
  busca(['som', 'servidor', 'luzes', 'cameras', 'tema'].some((k) => E.d[k] === null && !E.d.erros.includes(k)) ? 600 : 2000);
}
document.addEventListener('visibilitychange', () => { if (!document.hidden) { busca(); hora(); } });

// ---------------------------------------------------------------- desenhar: cada parte so quando o dado dela muda
function mudou(nome, ...v) { const t = JSON.stringify(v); if (E.visto[nome] === t) return false; E.visto[nome] = t; return true; }
const falta = (nome, o) => (E.d.erros.includes(nome) ? `${o} não respondeu` : 'Conectando…');
function mostra() {
  const d = E.d;
  if (d.tema && mudou('tema', d.tema, E.semVivo)) tema(d.tema);
  if (mudou('musica', d.musica && { ...d.musica, pos: 0 }, d.erros.includes('musica'))) musica(d.musica);
  if (mudou('servidor', d.servidor, d.erros.includes('servidor'))) servidor(d.servidor);
  if (mudou('discos', d.discos)) for (const x of $$('.wdiscos')) x.innerHTML = d.discos.map((b) => `<div class="bar"><b>${esc(b.n)}</b><div class="tri"><span style="width:${b.v}%;background:${b.cor}"></span></div><span>${esc(b.t)}</span></div>`).join('') || '<p class="nada">Conectando…</p>';
  if (mudou('cameras', d.cameras, d.erros.includes('cameras'))) cameras(d.cameras);
  if (mudou('alertas', d.alertas, d.erros.includes('alertas'))) alertas(d.alertas);
  if (mudou('luzes', d.luzes, d.casa, d.erros.includes('luzes'))) { luzes(d.luzes); veLuz(); }
  if (!arrasto && mudou('icones', d.icones, d.mexida, d.links, d.cameras, d.barra, d.luzes, E.editando)) icones();
  if (mudou('links', d.links, d.escondidos)) desenhaLinks();
  if (mudou('grade', d.grade, larga.matches)) poeGrade();
  if (!$('#painel').hidden && mudou('som', d.som)) painel();
  olhaAviso(d.avisos || []);
}

const dois = (n) => String(n).padStart(2, '0'), mmss = (s) => `${Math.floor(s / 60)}:${dois(Math.floor(s % 60))}`;
function hora() {
  const a = new Date(), h = `${dois(a.getHours())}:${dois(a.getMinutes())}`, dia = a.toLocaleDateString('pt-BR', { weekday: 'long', day: 'numeric', month: 'long' });
  for (const x of ['#hora', '#relogio', '#entrar .hora']) $(x).textContent = h; for (const x of ['#dia', '#entrar .dia']) $(x).textContent = dia;
}
setInterval(() => { hora(); tempo(); }, 1000);

// ---- letras em cima do papel: a conta de caixinha2/qml/Papel.js (branca ou preta, e quanto o papel escurece atras delas)
const PARTES = 9, forca = (m, preta) => { const v = preta ? Math.max(0, m[0] - m[1]) : Math.min(1, m[0] + m[1]); return Math.min(.5, Math.max(0, preta ? (.54 - v) / (1 - v) : 1 - .52 / Math.max(.01, v))); };
function letra(luzes, quer, tw, th) {
  if (!luzes || !luzes.length) return { preta: quer === 'preta', veu: [] };
  const L = luzes.length, C = luzes[0].length, e = Math.max(tw / 9, th / 16), pw = 9 * e, ph = 16 * e, ox = (pw - tw) / 2, oy = (ph - th) / 2, l = [], c0 = Math.max(0, Math.floor(ox / pw * C)), c1 = Math.min(C, Math.ceil((tw + ox) / pw * C));
  for (let i = 0; i < PARTES; i++) {
    const y = th * (i - .5) / (PARTES - 1), l0 = Math.max(0, Math.floor((y + oy) / ph * L)), l1 = Math.min(L, Math.ceil((y + th / (PARTES - 1) + oy) / ph * L)); let s = 0, q = 0, n = 0;
    for (let a = l0; a < l1; a++) for (let c = c0; c < c1; c++) { const v = luzes[a][c]; s += v; q += v * v; n++; }
    l.push(n ? [s / n, Math.sqrt(Math.max(0, q / n - s * s / n / n))] : [0, 0]);
  }
  const b = l.map((m) => forca(m, false)), p = l.map((m) => forca(m, true)), soma = (a) => a.reduce((x, y) => x + y, 0), preta = quer === 'auto' ? soma(p) < soma(b) - .15 : quer === 'preta', f = preta ? p : b;
  return { preta, veu: f.map((x, i) => (x * 2 + f[Math.max(0, i - 1)] + f[Math.min(PARTES - 1, i + 1)]) / 4) };
}
function tema(t) {
  const r = document.documentElement.style, foto = t.foto ? url('/api/papel?v=' + encodeURIComponent(t.papel + t.foto)) : '';
  for (const k of ['realce', 'sobreRealce', 'painel', 'barra', 'cartao']) r.setProperty('--' + k, t[k]);
  $('meta[name=theme-color]').content = t.barra; $('#papel').style.backgroundImage = foto ? `url("${foto}")` : '';
  if (mudou('vivo', foto, t.vivo, t.vel, E.semVivo)) { if (t.vivo && !E.semVivo) poeVivo(t.papel, foto, t.vel); else paraVivo(); }
  veu();
}
function veu() {
  const t = E.d && E.d.tema; if (!t) return; const l = letra(t.foto ? t.luzes : null, t.letra, innerWidth, innerHeight), k = l.preta ? '255,255,255' : '0,0,0';
  document.documentElement.style.setProperty('--letra', l.preta ? '#121214' : '#fff'); $('#veu').style.background = l.veu.length ? `linear-gradient(${l.veu.map((v, i) => `rgba(${k},${v.toFixed(2)}) ${i * 12.5}%`)})` : '';
}
addEventListener('resize', veu);

// ---- musica
function musica(m) {
  const tem = m && m.titulo; $('#titulo').textContent = tem ? m.titulo : m ? 'Nada tocando' : E.d.erros.includes('musica') ? 'Sem contato com o player' : 'Conectando…'; $('#artista').textContent = tem ? m.artista : 'Na caixinha';
  for (const t of $$('.toca')) t.textContent = m && m.tocando ? 'pause' : 'play_arrow'; veTocando(); for (const b of $$('[data-mus]')) b.disabled = !m;
  const c = $('#capa'), s = m && m.capa ? url('/api/capa?v=' + m.capa) : ''; if (c.dataset.s !== s) { c.dataset.s = s; c.hidden = !s; if (s) c.src = s; else c.removeAttribute('src'); } tempo();
}
function tempo() {
  const m = E.d && E.d.musica, t = $('.tempo'); t.style.opacity = m && m.dur ? 1 : .45; if (!m || !m.dur) { $('#andou').style.width = 0; $('#pos').textContent = $('#dur').textContent = ''; return; }
  const p = Math.min(m.dur, m.pos + (m.tocando ? (performance.now() - E.em) / 1000 : 0)); $('#andou').style.width = 100 * p / m.dur + '%'; $('#pos').textContent = mmss(p); $('#dur').textContent = mmss(m.dur);
}
document.addEventListener('click', (e) => { const b = e.target.closest('[data-mus]'), m = E.d && E.d.musica; if (!b || !m) return; if (b.dataset.mus === 'PlayPause') { m.pos += m.tocando ? (performance.now() - E.em) / 1000 : 0; E.em = performance.now(); m.tocando = !m.tocando; musica(m); } manda('musica', { acao: b.dataset.mus }); });

// ---- servidor
const anel = (q) => `<div class="roda"><svg viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="50" r="45.7" stroke="#ffffff2e"/><circle cx="50" cy="50" r="45.7" stroke="${q.cor}" pathLength="100" stroke-dasharray="${Math.max(.3, q.v)} 200"/></svg><b>${q.v}%</b><span>${esc(q.n)}</span></div>`;
const CARAS = [[/home|assist/, 'home', '#1F9D63'], [/frig|cam/, 'videocam', '#5B4BC4'], [/ia|ollama|llm/, 'memory', '#C2417C'], [/npm|proxy|dns|rede/, 'hub', '#1F9D63'], [/caixinha|media|multim/, 'speaker', '#7A4FC0'], [/nas|disco|file|nuvem|cloud/, 'folder', '#2F6FE4']];
function servidor(s) {
  const nada = (t) => `<p class="nada">${t}</p>`;
  if (!s || s.falta) { const t = s ? 'O Proxmox não está ligado à caixinha' : falta('servidor', 'O servidor'); for (const m of [$('#waneis>.corre'), ...$$('.aneis3'), ...$$('.wmaqs')]) m.innerHTML = nada(t); return; }
  // na caixinha o primeiro e o video; a pagina que a pessoa deixou aberta continua aberta
  const o = $('#waneis>.corre'), y = o.scrollTop, l = [...s.itens].reverse(); if (o.children.length !== l.length || !$('.anel', o)) o.innerHTML = l.map(() => '<div class="anel"></div>').join('');
  $$('.anel', o).forEach((a, i) => (a.innerHTML = `<div>${anel(l[i])}</div>`)); o.scrollTop = y; bolinhas($('#waneis'));
  for (const x of $$('.aneis3')) x.innerHTML = s.itens.map((q) => `<div>${anel(q)}<b>${esc(q.a)}</b><small>${esc(q.b)}</small></div>`).join('');
  $('#ligado').textContent = `${s.modelo ? s.modelo + ' · ' : ''}ligado há ${s.ligado}`; const lig = s.maquinas.filter((m) => m.on).length; for (const x of $$('.nmaqs')) x.textContent = `${lig} de ${s.maquinas.length} ligados`;
  const h = (com) => s.maquinas.map((m) => { const c = cara(m), b = (a, g, n) => `<button class="red" data-faz="${a}" data-id="${m.id}" aria-label="${n} ${esc(m.nome)}" title="${n}"${m.fazendo ? ' disabled' : ''}>${ic(g)}</button>`;
    return `<div class="maq${m.on ? '' : ' off'}" data-maq="${m.id}" role="button" tabindex="0" aria-label="${esc(m.nome)}: ver e comandar"><div class="bola" style="background:${c[2]}">${ic(c[1])}</div><div><p><b>${esc(m.nome)}</b><em>${m.selo}</em>${m.on ? `<small>${esc(m.mem)}</small>` : ''}</p>${m.fazendo ? `<small class="indo">${esc(m.fazendo)}…</small>` : m.recado ? `<small class="ruim">${esc(m.recado)}</small>` : m.on ? `<div class="uso"><span>CPU ${m.cpu}%</span><div class="tri"><span style="width:${m.v}%;background:#E8961E"></span></div></div>` : '<small>Desligado</small>'}</div>${com ? `<div class="acoes">${m.on ? b('reiniciar', 'refresh', 'Reiniciar') + (m.eu ? '' : b('desligar', 'power_settings_new', 'Desligar')) : b('ligar', 'play_arrow', 'Iniciar')}</div>` : ''}</div>`; }).join('');
  for (const m of $$('.wmaqs')) { const t = m.scrollTop, com = m.classList.contains('comandos'), foco = m.contains(document.activeElement) && document.activeElement.dataset; m.innerHTML = h(com); m.scrollTop = t; if (foco) { const f = $(foco.faz ? `[data-id="${foco.id}"]` : `[data-maq="${foco.maq}"]`, m); if (f) f.focus({ preventScroll: true }); } }
  veMaq();
}
const cara = (m) => CARAS.find((x) => x[0].test(m.nome.toLowerCase())) || [0, 'dns', '#5D6B7A'], achaMaq = (id) => (E.d && E.d.servidor && E.d.servidor.maquinas || []).find((m) => m.id === id);
// ligar vai direto; o que derruba alguma coisa pergunta antes. Quem acompanha ate terminar e o servidor
const FAZ = { ligar: ['Iniciar', 'Ligando'], reiniciar: ['Reiniciar', 'Reiniciando'], desligar: ['Desligar', 'Desligando'], forcar: ['Forçar parada', 'Forçando a parada'] };
function fazMaq(id, acao) {
  const m = achaMaq(id); if (!m) return; const vai = () => { const x = achaMaq(id); if (x) { x.fazendo = FAZ[acao][1]; x.recado = ''; mostra(); } manda('maquina', { id, acao }); };
  if (acao === 'ligar') return vai();
  const n = m.nome.toLowerCase(), o = m.eu ? 'A tela da caixinha, a música e esta página param por uns instantes e voltam sozinhas.' : acao === 'forcar' ? 'É como tirar da tomada: o que não foi salvo se perde. Use só se o desligar normal travou.' : (/frig/.test(n) ? 'As câmeras e as gravações param' : 'O que roda nele para') + (acao === 'reiniciar' ? ' por uns instantes.' : ' até você iniciar de novo.');
  pergunta(`${FAZ[acao][0]} ${m.nome}?`, o, FAZ[acao][0], vai);
}
function abreMaq(id) {
  const m = achaMaq(id); if (!m) return; cobre(`<div class="cartao dialogo" role="dialog" aria-label="${esc(m.nome)}" id="dmaq"><h2>${esc(m.nome)}</h2><p id="mdiz"></p><div id="mbar" class="barras"></div><div id="mbot" class="pilha"></div><button class="largo fecha">Fechar</button></div>`); $('#dmaq').maq = id; E.visto.dmaq = ''; veMaq();
}
function veMaq() {
  const d = $('#dmaq'), m = d && achaMaq(d.maq); if (!d) return; if (!m) return fecha(); if (!mudou('dmaq', m)) return;
  $('#mdiz').textContent = `${m.selo === 'VM' ? 'Máquina' : 'Contêiner'} ${m.id} · ${m.fazendo ? m.fazendo + '…' : m.recado || (m.on ? 'Ligado' : 'Desligado')}`;
  $('#mbar').innerHTML = m.on ? [['CPU', m.cpu, m.cpu + '%', '#4FA3E8'], ['Memória', m.v, m.mem, '#E8961E']].map((b) => `<div class="bar"><b>${b[0]}</b><div class="tri"><span style="width:${b[1]}%;background:${b[3]}"></span></div><span>${esc(b[2])}</span></div>`).join('') : '';
  const b = (a, g) => `<button class="largo" data-faz="${a}" data-id="${m.id}"${m.fazendo && a !== 'forcar' ? ' disabled' : ''}>${ic(g)}${FAZ[a][0]}</button>`;
  $('#mbot').innerHTML = (m.on ? b('reiniciar', 'refresh') + (m.eu ? '<p class="nada">A Caixinha Web roda aqui dentro. Para desligar, use a tela da caixinha.</p>' : b('desligar', 'power_settings_new') + b('forcar', 'dangerous')) : b('ligar', 'play_arrow')) ;
}
document.addEventListener('click', (e) => { const f = e.target.closest('[data-faz]'); if (f) return fazMaq(+f.dataset.id, f.dataset.faz); const m = e.target.closest('[data-maq]'); if (m && !E.editando) abreMaq(+m.dataset.maq); });
document.addEventListener('keydown', (e) => { if (e.key === 'Enter' && e.target.dataset && e.target.dataset.maq) abreMaq(+e.target.dataset.maq); });

// ---- cameras: uma foto atras da outra, so das que estao a vista
const vistas = new Map(), olho = new IntersectionObserver((l) => { for (const e of l) { const v = vistas.get(e.target); if (v) { v.vista = e.intersectionRatio > .2; if (v.vista) v.vai(); } } }, { threshold: [0, .2, .6] });
class AoVivo {
  constructor(quadro, cam, alt) { Object.assign(this, { quadro, cam, alt, tela: $('canvas', quadro), selo: $('.selo.vivo', quadro), img: new Image(), corre: false, vista: false }); this.img.onload = () => this.chegou(); this.img.onerror = () => this.errou(); vistas.set(quadro, this); olho.observe(quadro); }
  vai() { if (this.corre || !this.vista || document.hidden || !E.dentro || !this.quadro.isConnected) return; this.corre = true; this.em = performance.now(); this.img.src = url(`/api/camera/${this.cam}.jpg?h=${this.alt}&t=${Date.now()}`); }
  chegou() { this.corre = false; const { tela: t, img: i } = this; if (t.width !== i.naturalWidth) { t.width = i.naturalWidth; t.height = i.naturalHeight; } t.getContext('2d').drawImage(i, 0, 0); this.diz(true); setTimeout(() => this.vai(), Math.max(60, 250 - (performance.now() - this.em))); }
  errou() { this.corre = false; this.diz(false); setTimeout(() => this.vai(), 4000); }
  diz(on) { if (this.selo) { this.selo.classList.toggle('on', on); this.selo.textContent = on ? 'Ao vivo' : 'Sem imagem'; } }
  fecha() { this.vista = false; olho.unobserve(this.quadro); vistas.delete(this.quadro); }
}
document.addEventListener('visibilitychange', () => { if (!document.hidden) for (const v of vistas.values()) v.vai(); });
const quadro = (c) => `<div class="quadro" data-cam="${esc(c.id)}" role="button" tabindex="0" aria-label="Abrir a câmera ${esc(c.nome)}">${ic('videocam')}<canvas></canvas><div class="selo vivo">Conectando</div><div class="selo viu" hidden></div><div class="selo nome">${esc(c.nome)}</div></div>`;
function ligaQuadros(r, alt) { for (const q of $$('.quadro', r)) { new AoVivo(q, q.dataset.cam, alt); q.onclick = () => (q.closest('#cams') ? escolheCam(q.dataset.cam) : abreCamera(q.dataset.cam)); q.onkeydown = (e) => { if (e.key === 'Enter') q.click(); }; } }
function cameras(l) {
  for (const v of [...vistas.values()]) if (v.quadro.closest('#wcam')) v.fecha();
  $('#wcam>.corre').innerHTML = l && l.length ? l.map(quadro).join('') : `<div class="quadro"><p>${l ? 'Nenhuma câmera' : falta('cameras', 'O Frigate')}</p></div>`;
  if (l && l.length) ligaQuadros($('#wcam'), 360); bolinhas($('#wcam')); paginaCameras(); viu();
}
function viu() { for (const q of $$('.quadro[data-cam]')) { const a = (E.d.alertas || []).find((x) => x.agora && x.cam === q.dataset.cam), s = $('.selo.viu', q); if (s) { s.hidden = !a; if (a) s.innerHTML = `${ic(a.icone)}<span>${esc(a.nome)} agora</span>`; } } }
function abreCamera(id) {
  const l = E.d.cameras || [], k = l.findIndex((c) => c.id === id); if (k < 0) return; const vizinha = (d) => abreCamera(l[(k + d + l.length) % l.length].id);
  cobre(`<div class="grande camera"><div class="tela"><canvas width="1280" height="720"></canvas><div class="selo vivo">Conectando</div><div class="selo nome">${esc(l[k].nome)}</div><button class="red fecha" aria-label="Fechar">${ic('close')}</button>${l.length > 1 ? `<button class="red ant" aria-label="Câmera anterior">${ic('chevron_left')}</button><button class="red prox" aria-label="Próxima câmera">${ic('chevron_right')}</button>` : ''}</div><div class="ferramentas">${ferramentas(l[k])}</div></div>`);
  const g = $('.grande'); new AoVivo(g, id, 720); if (l.length > 1) { $('.ant', g).onclick = () => vizinha(-1); $('.prox', g).onclick = () => vizinha(1); }
}

// ---- alertas
function alertas(l) {
  const hoje = (l || []).filter((a) => a.hoje), nada = `<p class="nada">${l ? 'Nada por enquanto' : falta('alertas', 'O Frigate')}</p>`; for (const x of $$('.nalertas')) x.textContent = hoje.length > 49 ? '50+' : hoje.length || ''; viu(); novoAlerta();
  const linha = (a, foto) => `<div class="it">${foto ? `<img loading="lazy" alt="" src="${url(`/api/alerta/${esc(a.id)}.jpg`)}">` : `<div class="bola">${ic(a.icone)}</div>`}<span><b>${esc(a.nome)} · ${esc(a.local)}</b><small>${esc(a.hora)} · ${esc(a.dura)}</small></span>${a.clipe ? `<button class="red" data-clipe="${esc(a.id)}" aria-label="Ver o vídeo de ${esc(a.nome)} às ${esc(a.hora)}">${ic('play_arrow')}</button>` : ''}</div>`;
  for (const x of $$('.walertas')) x.innerHTML = hoje.map((a) => linha(a, false)).join('') || nada; $('#alertas').innerHTML = hoje.map((a) => linha(a, true)).join('') || nada;
}
document.addEventListener('click', (e) => { const b = e.target.closest('[data-clipe]'); if (!b) return;
  cobre(`<div class="grande"><video controls autoplay playsinline src="${url(`/api/alerta/${b.dataset.clipe}.mp4`)}"></video><button class="red fecha" aria-label="Fechar">${ic('close')}</button></div>`); $('.grande video').onerror = () => { const a = (E.d.alertas || []).find((x) => x.id === b.dataset.clipe); if (!$('.grande video')) return; fecha(); if (a) abreEvento(a); else avisa('Esse vídeo não abriu'); }; });

// ---- luzes
const estadoLuz = (l) => (l.fora ? 'Sem resposta' : l.on ? (l.regula && l.brilho ? `Acesa · ${l.brilho}%` : 'Acesa') : 'Apagada');
const luz = (l, nomes) => `<button class="luz${l.on ? ' on' : ''}" ${nomes ? 'data-nome' : 'data-luz'}="${esc(l.id)}"${nomes ? ` aria-label="Trocar o nome de ${esc(l.nome)}"` : ` aria-pressed="${l.on}"${l.fora ? ' disabled' : ''}`}>${ic(nomes ? 'edit' : 'lightbulb')}<span><b>${esc(l.nome)}</b><small>${estadoLuz(l)}</small></span></button>`;
function luzes(l) {
  if (document.activeElement && document.activeElement.type === 'range' && document.activeElement.closest('#luzes')) { E.visto.luzes = ''; return; } // dedo no brilho: espera
  const nada = `<p class="nada">${l ? 'Nenhuma luz' : falta('luzes', 'A casa')}</p>`, fixas = (l || []).filter((x) => x.fixa);
  for (const x of $$('.wluzes')) x.innerHTML = (fixas.length ? fixas : l || []).slice(0, 4).map((y) => luz(y)).join('') || nada; for (const x of $$('.wtodas')) { const y = x.scrollTop; x.innerHTML = (l || []).map((z) => luz(z)).join('') || nada; x.scrollTop = y; } $('#nluzes').textContent = E.nomes ? 'Toque para trocar o nome' : l ? (l.some((x) => x.on) ? `${l.filter((x) => x.on).length} de ${l.length} acesas` : 'tudo apagado') : '';
  // comodos: so quando ha mais de um. "Apagar" vale para o que esta a vista
  const areas = [...new Set((l || []).map((x) => x.area).filter(Boolean))].sort((a, b) => a.localeCompare(b, 'pt-BR')); if (E.area && !areas.includes(E.area)) E.area = ''; const la = (l || []).filter((x) => !E.area || x.area === E.area), acesas = la.filter((x) => x.on && !x.fora).length;
  $('#areas').innerHTML = (areas.length > 1 ? ['', ...areas].map((a) => `<button class="ficha${a === (E.area || '') ? ' on' : ''}" data-area="${esc(a)}">${esc(a || 'Tudo')}</button>`).join('') : '') + (acesas > 1 && !E.nomes ? `<button class="ficha apaga" data-apaga>${ic('power_settings_new')}Apagar as ${acesas}</button>` : '');
  $('#luzes').innerHTML = la.map((x) => E.nomes ? `<div class="com">${luz(x, true)}</div>` : `<div class="com${temCor(x) ? ' tem' : ''}">${luz(x)}${temCor(x) ? `<button class="mexer${x.on ? ' on' : ''}" data-cor="${esc(x.id)}" aria-label="Brilho, tom e cor de ${esc(x.nome)}">${ic('palette')}</button>` : ''}${x.regula && x.on ? `<input type="range" min="1" max="100" value="${x.brilho || 100}" data-brilho="${esc(x.id)}" aria-label="Brilho de ${esc(x.nome)}">` : ''}</div>`).join('') || nada;
  // tomadas so para ver. O que o motor ainda nao tem (E.d.casa.falta) nao aparece: entra sozinho quando existir
  const k = E.d.casa, parado = (g, n, t, on, apagado) => `<div class="com"><div class="luz parada${on ? ' on' : ''}${apagado ? ' sem' : ''}">${ic(g)}<span><b>${esc(n)}</b><small>${t}</small></span></div></div>`;
  $('#resto').innerHTML = k && k.tomadas.length && !E.area ? `<h3>Tomadas</h3><div class="quadros">${k.tomadas.map((x) => parado('power', x.nome, x.fora ? 'Sem resposta' : x.on ? 'Ligada · só para ver' : 'Desligada · só para ver', x.on, x.fora)).join('')}</div>` : '';
}
const achaLuz = (id) => (E.d && E.d.luzes || []).find((x) => x.id === id), temCor = (l) => !l.fora && (l.quente || l.colorida);
// uma ordem por vez para cada luz: enquanto ela nao confirma, so o ultimo valor de cada controle espera. Arrastar nao inunda o motor
const filas = {};
function pede(id, x) {
  const f = filas[id]; if (f) { f.prox = 'on' in x ? [x] : [...f.prox.filter((p) => 'on' in p || Object.keys(p)[0] !== Object.keys(x)[0]), x]; return; } filas[id] = { prox: [] };
  manda('luz', { id, ...x }).then((foi) => setTimeout(() => { const [p, ...r] = foi ? filas[id].prox : []; delete filas[id]; if (p) { pede(id, p); filas[id].prox = r; } }, foi ? 160 : 0));
}
function tocaLuz(id) { const l = achaLuz(id); if (!l || l.fora) return; l.on = !l.on; mostra(); pede(id, { on: l.on }); }
document.addEventListener('click', (e) => { const a = e.target.closest('[data-area]'); if (a) { E.area = a.dataset.area; E.visto.luzes = ''; return mostra(); } if (e.target.closest('[data-apaga]')) return E.d.luzes.filter((l) => l.on && !l.fora && (!E.area || l.area === E.area)).forEach((l) => tocaLuz(l.id)); const b = e.target.closest('[data-luz]'); if (b) tocaLuz(b.dataset.luz); const c = e.target.closest('[data-cor]'); if (c) abreLuz(c.dataset.cor); const n = e.target.closest('[data-nome]'); if (n) abreNome(n.dataset.nome); });
$('#luzes').addEventListener('change', (e) => { const id = e.target.dataset.brilho; if (id) { e.target.blur(); pede(id, { brilho: +e.target.value }); } });
document.addEventListener('contextmenu', (e) => { const b = e.target.closest('.luz[data-luz]'), l = b && achaLuz(b.dataset.luz); if (l) { e.preventDefault(); temCor(l) ? abreLuz(l.id) : abreNome(l.id); } });

// ---- trocar o nome: grava no motor, entao vale tambem na tela da caixinha, no app do Windows e na voz
function modoNomes(v) { E.nomes = v; const b = $('#lapis'); b.setAttribute('aria-pressed', v); b.classList.toggle('forte', v); $('i', b).textContent = v ? 'check' : 'edit'; E.visto.luzes = ''; if (E.d) mostra(); }
$('#lapis').onclick = () => modoNomes(!E.nomes);
function abreNome(id) {
  const l = achaLuz(id); if (!l) return;
  cobre(`<form class="cartao dialogo" role="dialog" aria-label="Trocar o nome" id="dnome"><h2>Nome da luz</h2><input type="text" maxlength="40" value="${esc(l.puro)}" aria-label="Nome da luz" autocomplete="off" enterkeyhint="done"><p>Muda em toda a casa: na tela da caixinha, no app do Windows e na voz.</p><div class="dois"><button type="button" class="largo fecha">Cancelar</button><button class="largo forte">Salvar</button></div></form>`);
  const f = $('#dnome'), c = $('input', f), b = $('.forte', f); c.focus(); c.select();
  f.onsubmit = async (e) => {
    e.preventDefault(); const nome = c.value.trim().replace(/\s+/g, ' '); if (nome === l.puro) return fecha(); if (!nome) return avisa('Escreva um nome');
    b.disabled = true; b.textContent = 'Salvando…'; const foi = await manda('nome', { id, nome }); if (!f.isConnected) return;
    if (foi) { const x = achaLuz(id); if (x) x.nome = x.puro = nome; fecha(); if (E.nomes) modoNomes(false); else mostra(); avisa('Nome trocado'); } else { b.disabled = false; b.textContent = 'Salvar'; }
  };
}

// ---- uma lampada de perto: brilho, temperatura e cor, como em qml/casa/Luz.qml
const CORLUZ = ['#FF5252', '#FF9800', '#FFEB3B', '#4CAF50', '#26C6DA', '#448AFF', '#9C5CFF', '#FFFFFF'];
const hsv = (c) => { const [r, g, b] = [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16) / 255), M = Math.max(r, g, b), d = M - Math.min(r, g, b); return [d ? (((M === r ? (g - b) / d + 6 : M === g ? (b - r) / d + 2 : (r - g) / d + 4) * 60) % 360) / 360 : 0, M ? d / M : 0]; };
const hexa = (h) => '#' + [5, 3, 1].map((n) => { const k = (n + h * 6) % 6; return Math.round(255 * (1 - Math.max(0, Math.min(k, 4 - k, 1)))).toString(16).padStart(2, '0'); }).join('');
const perto = (c, h) => { const [x, s] = hsv(c), d = Math.abs(x - h); return h >= 0 && s > 0.4 && Math.min(d, 1 - d) < 0.035; };
function abreLuz(id) {
  const l = achaLuz(id); if (!l) return;
  const faixa = (k, n, max, min = 0) => `<input type="range" class="${k}" min="${min}" max="${max}" aria-label="${n}">`;
  cobre(`<div class="cartao dialogo" role="dialog" aria-label="${esc(l.nome)}" id="dluz"><h2 class="comlapis"><span>${esc(l.nome)}</span><button class="red" id="dlapis" aria-label="Trocar o nome">${ic('edit')}</button></h2>${l.regula ? `<div class="barrona">${faixa('fbrilho', 'Brilho', 100, 1)}${ic('light_mode')}<b></b></div>` : ''}${l.quente ? `<h3>Temperatura</h3>${faixa('ftom', 'Temperatura, de quente a fria', 100)}` : ''}${l.colorida ? `<h3>Cor</h3>${faixa('fcor', 'Cor', 99)}<div class="cores">${CORLUZ.map((c, i) => `<button style="background:${c}" data-c="${c}" aria-label="${['Vermelho', 'Laranja', 'Amarelo', 'Verde', 'Ciano', 'Azul', 'Roxo', 'Branco'][i]}"></button>`).join('')}</div>` : ''}<div class="dois"><button class="largo" id="dliga"></button><button class="largo fecha">Pronto</button></div></div>`);
  const d = $('#dluz'), r = (k) => $('.f' + k, d); d.luz = id; $('#dliga').onclick = () => tocaLuz(id); $('#dlapis').onclick = () => abreNome(id);
  const mexe = (k, vai, ja) => { const x = r(k); if (!x) return; x.oninput = () => { x.mexe = true; pinta(d); if (ja) vai(+x.value); }; x.onchange = () => { x.mexe = false; vai(+x.value); mostra(); veLuz(); }; };
  const muda = (x) => { const a = achaLuz(id); if (a && !a.fora) { Object.assign(a, { on: true }, x); E.visto.luzes = ''; } };
  mexe('brilho', (v) => { muda({ brilho: v }); pede(id, { brilho: v }); }, true); mexe('tom', (v) => { muda({ tom: v / 100, cor: '' }); pede(id, { tom: v / 100 }); }); mexe('cor', (v) => { const c = hexa(v / 100); muda({ cor: c }); pede(id, { cor: c }); });
  for (const b of $$('[data-c]', d)) b.onclick = () => { const c = b.dataset.c; if (hsv(c)[1] > 0.4) muda({ cor: c }); pede(id, { cor: c }); mostra(); veLuz(); };
  veLuz();
}
// os controles acompanham a luz de verdade, menos o que esta debaixo do dedo
function veLuz() {
  const d = $('#dluz'), l = d && achaLuz(d.luz); if (!d) return; if (!l) return fecha();
  const r = (k) => $('.f' + k, d), poe = (k, v) => { const x = r(k); if (x && !x.mexe) x.value = v; }, h = l.cor ? hsv(l.cor)[0] : -1;
  poe('brilho', l.on ? l.brilho : 1); poe('tom', Math.round((l.tom ?? 0.5) * 100)); poe('cor', h < 0 ? 0 : Math.min(99, Math.round(h * 100)));
  d.apagada = !l.on; d.colorida = h >= 0; for (const x of $$('input,.cores button,#dliga', d)) x.disabled = l.fora; for (const b of $$('[data-c]', d)) b.classList.toggle('on', perto(b.dataset.c, h));
  const b = $('#dliga'); b.textContent = l.fora ? 'Sem resposta' : l.on ? 'Apagar' : 'Acender'; b.classList.toggle('forte', !l.on && !l.fora); pinta(d);
}
function pinta(d) {
  const b = $('.fbrilho', d), t = $('.ftom', d), c = $('.fcor', d);
  if (b) { const v = d.apagada && !b.mexe ? 0 : +b.value; b.parentElement.style.setProperty('--v', v + '%'); $('.barrona b', d).textContent = v + '%'; }
  if (t) t.classList.toggle('sem', d.colorida && !t.mexe); if (c) { c.classList.toggle('sem', !d.colorida && !c.mexe); c.style.setProperty('--c', hexa(c.value / 100)); }
}

// ---------------------------------------------------------------- icones: apps, links, luzes e cameras
const CORES = ['#7b3fe4', '#1e88e5', '#d4477a', '#e8622c', '#0f7f8c', '#13a37a', '#e0a526'];
function item(id) {
  const [t, ...r] = id.split(':'), x = r.join(':'), d = E.d || {}; if (Object.hasOwn(APPS, id)) return APPS[id];
  if (t === 'link') { const l = (d.links || []).find((a) => a.id === x); return l && { n: l.nome, g: l.glifo || 'public', c: corLink(l), url: l.url }; }
  if (t === 'luz') { const l = (d.luzes || []).find((a) => a.id === x); return l && { n: l.nome, g: 'lightbulb', c: l.on ? '#f9a825' : '#6b6485', luz: x }; }
  if (t === 'cam') { const c = (d.cameras || []).find((a) => a.id === x); return c && { n: c.nome, g: 'videocam', c: '#5b4bc4', cam: x }; }
}
function app(id, tira) {
  const a = item(id); if (!a) return ''; const m = `<span class="disco" style="background:${a.c}">${ic(a.g)}</span><span>${esc(a.n)}</span>${tira ? `<span class="tira" data-tira="${esc(id)}" role="button" aria-label="Tirar ${esc(a.n)} do início">${ic('remove')}</span>` : ''}`;
  return a.url ? `<a class="app" draggable="false" data-app="${esc(id)}" href="${esc(a.url)}" target="_blank" rel="noopener noreferrer">${m}</a>` : `<button class="app" data-app="${esc(id)}">${m}</button>`;
}
// sem ordem propria: os da caixinha que fazem algo aqui, mais o Monitor e os Ajustes
const listaIcones = () => { const l = (E.d.icones || []).filter(item); return E.d.mexida ? l : [...new Set([...l, 'monitor', 'ajustes'])]; };
function icones() {
  $('#icones').innerHTML = listaIcones().map((i) => app(i, E.editando)).join('') + (E.editando ? `<button class="app mais" id="mais"><span class="disco">${ic('add')}</span><span>Adicionar</span></button>` : ''); $('#pronto').hidden = !E.editando;
  $('#fixos').innerHTML = E.d.barra.filter((i) => APPS[i]).slice(0, 5).map((i) => app(i)).join(''); marca();
}
function abre(id) {
  const a = item(id); if (!a) return; if (a.p) return vai(a.p); if (a.luz) return tocaLuz(a.luz); if (a.cam) return abreCamera(a.cam); if (id === 'ajustes') return abrePainel(true);
  if (id === 'ytmusic') return abreMusica();
  if (a.la) abreLa(id);
}
function abreLa(id) {
  const a = item(id); pergunta(`Abrir ${a.n}?`, 'Ele abre na tela da caixinha, não aqui.', 'Abrir lá', () => manda('abrir', { app: id }).then((foi) => foi && avisa('Pedido enviado para a caixinha')));
}
function guardaIcones(l) { E.d.icones = l; E.d.mexida = true; E.visto.icones = ''; mostra(); manda('arrumacao', { icones: l }); }
document.addEventListener('click', (e) => {
  if (pulou) { pulou = false; e.preventDefault(); return; } const t = e.target.closest('[data-tira]'); if (t) { e.preventDefault(); return guardaIcones(listaIcones().filter((i) => i !== t.dataset.tira)); }
  if (e.target.closest('#mais')) return adiciona(); const b = e.target.closest('[data-app]'); if (!b) return; if (E.editando && b.closest('#icones')) return e.preventDefault(); if (b.tagName !== 'A') { abre(b.dataset.app); }
});
function adiciona() {
  const tem = listaIcones(), d = E.d, l = [...Object.keys(APPS), ...(d.links || []).map((x) => 'link:' + x.id), ...(d.luzes || []).map((x) => 'luz:' + x.id), ...(d.cameras || []).map((x) => 'cam:' + x.id)].filter((i) => !tem.includes(i));
  cobre(`<div class="cartao dialogo"><h2>Pôr no início</h2><div>${l.map((i) => { const a = item(i); return `<button class="it" data-poe="${esc(i)}"><span class="bola" style="background:${a.c}">${ic(a.g)}</span><span><b>${esc(a.n)}</b><small>${a.url ? 'Link' : a.luz ? 'Luz' : a.cam ? 'Câmera' : 'App'}</small></span></button>`; }).join('') || '<p class="nada">Já está tudo no início.</p>'}</div><button class="largo forte fecha">Pronto</button></div>`);
  for (const b of $$('[data-poe]')) b.onclick = () => { b.remove(); guardaIcones([...listaIcones(), b.dataset.poe]); };
}
function edita(v) { E.editando = v; icones(); veArruma(); }
$('#pronto').onclick = () => edita(false);

// ---- arrastar: com o mouse sai na hora; com o dedo, segurar meio segundo (sem mexer) entra na arrumacao
let arrasto = null, pulou = false;
const casa0 = $('#icones');
casa0.addEventListener('contextmenu', (e) => { if (e.target.closest('.app')) { e.preventDefault(); if (!E.editando) edita(true); } });
casa0.addEventListener('dragstart', (e) => e.preventDefault());
casa0.addEventListener('pointerdown', (e) => {
  const a = e.target.closest('.app[data-app]'); pulou = false; if (!a || e.button || arrasto || e.target.closest('[data-tira]')) return; const rato = e.pointerType === 'mouse';
  arrasto = { id: a.dataset.app, x: e.clientX, y: e.clientY, rato, p: e.pointerId, pego: false }; if (!rato) arrasto.espera = setTimeout(() => { if (arrasto) { pega(arrasto.x, arrasto.y); E.editando = true; $('#pronto').hidden = false; veArruma(); } }, 450);
});
function pega(x, y) {
  const a = casa0.querySelector(`[data-app="${CSS.escape(arrasto.id)}"]`); if (!a) return; arrasto.pego = true; arrasto.el = a; const f = $('.disco', a).cloneNode(true); f.id = 'fantasma'; f.style.cssText += `;width:${$('.disco', a).offsetWidth}px;height:${$('.disco', a).offsetWidth}px;border-radius:50%;display:grid;place-items:center`; $('i', f).style.fontSize = getComputedStyle($('.disco i', a)).fontSize;
  document.body.append(f); arrasto.f = f; a.classList.add('levado'); leva(x, y); if (navigator.vibrate && !arrasto.rato) navigator.vibrate(15);
}
function leva(x, y) {
  arrasto.f.style.left = x + 'px'; arrasto.f.style.top = y + 'px'; const s = document.elementFromPoint(x, y), b = s && s.closest('#icones .app[data-app]'); if (!b || b === arrasto.el) return;
  const l = [...casa0.children]; if (l.indexOf(b) > l.indexOf(arrasto.el)) b.after(arrasto.el); else b.before(arrasto.el);
}
addEventListener('pointermove', (e) => { if (!arrasto || e.pointerId !== arrasto.p) return; if (arrasto.pego) return leva(e.clientX, e.clientY); if (Math.hypot(e.clientX - arrasto.x, e.clientY - arrasto.y) < 7) return; if (arrasto.rato) pega(e.clientX, e.clientY); else { clearTimeout(arrasto.espera); arrasto = null; } });
addEventListener('touchmove', (e) => { if (arrasto && arrasto.pego) e.preventDefault(); }, { passive: false });
function solta(e) {
  if (!arrasto || e.pointerId !== arrasto.p) return; const a = arrasto; clearTimeout(a.espera); arrasto = null; if (!a.pego) return; a.f.remove(); a.el.classList.remove('levado'); pulou = e.type === 'pointerup'; setTimeout(() => (pulou = false), 60);
  const l = $$('.app[data-app]', casa0).map((x) => x.dataset.app); if (String(l) !== String(listaIcones())) guardaIcones(l); else icones();
}
addEventListener('pointerup', solta); addEventListener('pointercancel', solta);

// ---------------------------------------------------------------- paginas e grupos que passam
const pgs = $('#paginas'), suave = () => (matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'); let pagina = 0;
function vai(p) { const i = typeof p === 'number' ? p : PAGS.indexOf(p); fecha(); $('#painel').hidden = true; marcaPainel(); pgs.scrollTo({ left: Math.max(0, Math.min(PAGS.length - 1, i)) * pgs.clientWidth, behavior: suave() }); }
$('#pontos').insertAdjacentHTML('afterbegin', PAGS.map((p, i) => `<button class="${i ? 'pt' : 'lar'}" data-pag="${i}" aria-label="${$('#p-' + p).getAttribute('aria-label')}">${i ? '' : ic('home')}</button>`).join(''));
function marca() { $$('#pontos [data-pag]').forEach((b, i) => { b.classList.toggle('on', i === pagina); }); for (const a of $$('#fixos .app')) a.classList.toggle('on', pagina > 0 && APPS[a.dataset.app].p === PAGS[pagina]); }
pgs.addEventListener('scroll', () => { const i = Math.round(pgs.scrollLeft / pgs.clientWidth); if (i !== pagina) { pagina = i; marca(); } }, { passive: true });
addEventListener('resize', () => pgs.scrollTo({ left: pagina * pgs.clientWidth, behavior: 'instant' }));
$('#pontos').onclick = (e) => { const b = e.target.closest('[data-pag]'); if (b) vai(+b.dataset.pag); }; $('#inicio').onclick = () => { if (E.editando) edita(false); vai(0); };

const eixoY = (g) => g.dataset.eixo === 'y', vezDe = (g) => { const c = $(':scope>.corre', g); return Math.round(eixoY(g) ? c.scrollTop / (c.clientHeight || 1) : c.scrollLeft / (c.clientWidth || 1)); };
function passa(g, i, b = suave()) { const c = $(':scope>.corre', g); i = Math.max(0, Math.min(c.children.length - 1, i)); c.scrollTo({ [eixoY(g) ? 'top' : 'left']: i * (eixoY(g) ? c.clientHeight : c.clientWidth), behavior: b }); }
function bolinhas(g) { const n = $(':scope>.corre', g).children.length, b = $(':scope>.bolas', g); if (b.children.length !== n) b.innerHTML = Array.from({ length: n }, (_, i) => `<button aria-label="${i + 1} de ${n}"></button>`).join(''); [...b.children].forEach((x, i) => x.classList.toggle('on', i === vezDe(g))); }
for (const g of $$('.passa')) {
  let ate = 0; $(':scope>.corre', g).addEventListener('scroll', () => bolinhas(g), { passive: true }); $(':scope>.bolas', g).onclick = (e) => { e.stopPropagation(); const i = [...e.currentTarget.children].indexOf(e.target.closest('button')); if (i >= 0) passa(g, i); };
  // rodinha: no que passa para cima, passa; no grupo de lado, so com a rodinha deitada (ou Shift). Lista que rola fica com ela
  g.addEventListener('wheel', (e) => { if (e.target.closest('.lista')) return; const d = eixoY(g) ? e.deltaY : e.deltaX || (e.shiftKey ? e.deltaY : 0); if (!d) return; e.preventDefault(); e.stopPropagation(); if (Date.now() < ate) return; ate = Date.now() + 320; passa(g, vezDe(g) + Math.sign(d)); }, { passive: false }); bolinhas(g);
}
addEventListener('keydown', (e) => {
  if (e.key === 'Escape') { if (!$('#cobre').hidden) fecha(); else if (!$('#painel').hidden) abrePainel(false); else if (E.editando) edita(false); return; } if (!E.dentro || e.ctrlKey || e.altKey || e.metaKey || e.target.matches('input') || e.defaultPrevented) return;
  if (!$('#cobre').hidden) { const b = $(e.key === 'ArrowLeft' ? '.grande .ant' : e.key === 'ArrowRight' ? '.grande .prox' : '.nada-aqui'); if (b) b.click(); return; }
  if (E.editando || PAGS[pagina] === 'cameras' && e.target.closest('video')) return; if (e.key === 'ArrowRight') vai(pagina + 1); else if (e.key === 'ArrowLeft') vai(pagina - 1); else if (e.key === '/') { e.preventDefault(); vai(0); $('#busca').focus(); }
});

// ---------------------------------------------------------------- por cima: dialogo, camera grande e painel
let voltaFoco;
function cobre(h) { fecha(); voltaFoco = document.activeElement; const c = $('#cobre'); c.innerHTML = h; c.hidden = false; for (const b of $$('.fecha', c)) b.onclick = fecha; const f = $('.fecha', c) || $('button', c); if (f) f.focus({ preventScroll: true }); }
function fecha() { const c = $('#cobre'); if (c.hidden) return; for (const v of [...vistas.values()]) if (c.contains(v.quadro)) v.fecha(); c.hidden = true; c.innerHTML = ''; if (voltaFoco && voltaFoco.isConnected) voltaFoco.focus({ preventScroll: true }); }
$('#cobre').addEventListener('click', (e) => { if (e.target.id === 'cobre' || e.target.classList.contains('grande')) fecha(); });
function pergunta(t, p, sim, f) { cobre(`<div class="cartao dialogo" role="dialog"><h2>${esc(t)}</h2><p>${esc(p)}</p><div class="dois"><button class="largo fecha">Cancelar</button><button class="largo forte" id="sim">${esc(sim)}</button></div></div>`); $('#sim').onclick = () => { fecha(); f(); }; }

const marcaPainel = () => $('#relogio').classList.toggle('on', !$('#painel').hidden);
function abrePainel(v) { $('#painel').hidden = !v; marcaPainel(); if (v) painel(); }
function painel() {
  if (document.activeElement && document.activeElement.id === 'vol') { E.visto.som = ''; return; } const s = E.d && E.d.som;
  $('#painel').innerHTML = `<h3>Som da caixinha</h3>${s ? `<div class="som">${ic('volume_up')}<input type="range" id="vol" min="0" max="${s.maximo}" value="${s.volume ?? 0}" aria-label="Volume"><b>${s.volume ?? '?'}%</b></div><div class="fichas">${s.saidas.map((x) => `<button class="ficha${x.id === s.saida ? ' on' : ''}" data-saida="${esc(x.id)}">${esc(x.nome)}</button>`).join('')}</div>` : `<p class="nada">${falta('som', 'O som')}</p>`}
    <button class="largo" id="polha" aria-pressed="${!O.nao}">${ic(O.nao ? 'notifications_off' : 'notifications')}Avisos da câmera aqui: ${O.nao ? 'não' : 'sim'}</button>${O.nao ? '' : `<button class="largo" id="psom" aria-pressed="${O.som}">${ic(O.som ? 'volume_up' : 'volume_off')}Som no aviso: ${O.som ? 'sim' : 'não'}</button>`}
    <button class="largo" id="parrumar">${ic('dashboard_customize')}Arrumar o início</button>${E.d && E.d.mexida ? `<button class="largo" id="pvolta">${ic('restore')}Voltar à ordem da caixinha</button>` : ''}
    <button class="largo" id="pvivo">${ic('gradient')}Papel em movimento aqui: ${E.semVivo ? 'não' : 'sim'}</button><button class="largo" id="psair">${ic('logout')}Sair neste aparelho</button><button class="largo" id="ptodos">${ic('devices')}Sair em todos os aparelhos</button>`;
  const v = $('#vol'); if (v) { v.oninput = () => (v.nextElementSibling.textContent = v.value + '%'); v.onchange = () => { v.blur(); if (E.d.som) E.d.som.volume = +v.value; manda('volume', { v: +v.value }); }; }
  for (const b of $$('[data-saida]')) b.onclick = () => { E.d.som.saida = b.dataset.saida; painel(); manda('saida', { id: b.dataset.saida }); };
  $('#parrumar').onclick = () => { vai(0); edita(true); }; if ($('#pvolta')) $('#pvolta').onclick = () => { abrePainel(false); manda('arrumacao', { icones: null }); };
  $('#polha').onclick = () => { O.nao = !O.nao; localStorage.setItem('semAviso', O.nao ? '1' : ''); if (O.nao) fechaOlha(); painel(); }; if ($('#psom')) $('#psom').onclick = () => { O.som = !O.som; localStorage.setItem('somAviso', O.som ? '1' : ''); if (O.som) toque(); painel(); };
  $('#pvivo').onclick = () => { E.semVivo = !E.semVivo; localStorage.setItem('semVivo', E.semVivo ? '1' : ''); mostra(); painel(); };
  const sai = (todos) => api('sair', { todos }).then(mostraEntrada, (e) => avisa(e.message)); $('#psair').onclick = () => sai(false); $('#ptodos').onclick = () => pergunta('Sair em todos?', 'Todos os aparelhos vão precisar do PIN de novo.', 'Sair', () => sai(true));
}
E.semVivo = !!localStorage.getItem('semVivo');
$('#relogio').onclick = (e) => { e.stopPropagation(); abrePainel($('#painel').hidden); }; $('#bvol').onclick = (e) => { e.stopPropagation(); abrePainel(true); };
document.addEventListener('pointerdown', (e) => { if (!$('#painel').hidden && !e.target.closest('#painel,#relogio,#cobre,#bvol')) abrePainel(false); if (!e.target.closest('.busca')) $('#achados').hidden = true; });

// ---------------------------------------------------------------- busca
const cb = $('#busca'), plano = (t) => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(); let escolhido = 0;
function acha() {
  const q = plano(cb.value.trim()), a = $('#achados'); a.hidden = !q; if (!q || !E.d) return []; const d = E.d;
  const l = [...Object.keys(APPS), ...(d.links || []).map((x) => 'link:' + x.id), ...(d.luzes || []).map((x) => 'luz:' + x.id), ...(d.cameras || []).map((x) => 'cam:' + x.id)].filter((i) => plano(item(i).n).split(/\s+/).some((p) => p.startsWith(q)) || plano(item(i).n).startsWith(q)).slice(0, 6);
  escolhido = Math.min(escolhido, l.length + 1); a.innerHTML = [...l.map((i) => { const x = item(i); return [x.c, x.g, x.n, x.luz ? `Luz · ${x.c === '#f9a825' ? 'acesa' : 'apagada'}` : x.url ? 'Link' : x.cam ? 'Câmera' : x.la ? 'Abre na tela da caixinha' : 'Abrir']; }), ['#e62117', 'music_note', cb.value.trim(), 'Buscar música'], ['#4285f4', 'search', cb.value.trim(), 'Pesquisar no Google']].map((x, i) => `<button class="it${i === escolhido ? ' on' : ''}" data-n="${i}"><span class="bola" style="background:${x[0]}">${ic(x[1])}</span><span><b>${esc(x[2])}</b><small>${x[3]}</small></span></button>`).join(''); return l;
}
function escolhe(n) { const l = acha(), q = cb.value.trim(); if (!q) return; if (n === l.length) { cb.value = ''; cb.blur(); $('#achados').hidden = true; return abreMusica(q); } const x = l[n] && item(l[n]), u = x ? x.url : 'https://www.google.com/search?q=' + encodeURIComponent(q); cb.value = ''; cb.blur(); $('#achados').hidden = true; if (u) window.open(u, '_blank', 'noopener,noreferrer'); else abre(l[n]); }
cb.oninput = () => { escolhido = 0; acha(); }; cb.onfocus = acha; $('#achados').onclick = (e) => { const b = e.target.closest('[data-n]'); if (b) escolhe(+b.dataset.n); };
cb.onkeydown = (e) => { const n = $$('#achados .it').length; if (e.key === 'Enter') { e.preventDefault(); escolhe(escolhido); } else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); escolhido = (escolhido + (e.key === 'ArrowDown' ? 1 : n - 1)) % (n || 1); acha(); } else if (e.key === 'Escape') { cb.value = ''; cb.blur(); acha(); } };

// ---------------------------------------------------------------- entrar
let comCodigo = false;
function mostraEntrada() { E.dentro = false; E.d = null; E.visto = {}; clearTimeout(relogioBusca); fecha(); for (const v of [...vistas.values()]) v.fecha(); soltaMini(''); $('#painel').hidden = pgs.hidden = $('#pe').hidden = true; $('#entrar').hidden = false; paraVivo(); $('#papel').style.backgroundImage = ''; $('#pin').value = ''; if (matchMedia('(hover: hover)').matches) $('#pin').focus(); }
function comeca() { E.dentro = true; $('#entrar').hidden = true; pgs.hidden = $('#pe').hidden = false; poeGrade(); passa($('#wgrupo'), 2, 'instant'); veu(); busca(); }
$('#entrar').onsubmit = async (e) => { e.preventDefault(); const v = $('#pin').value.trim(); $('#erro').textContent = ''; if (!v) return; try { await api('entrar', comCodigo ? { codigo: v } : { pin: v }); $('#pin').value = ''; comeca(); } catch (x) { $('#erro').textContent = x instanceof TypeError ? 'Sem conexão com a caixinha' : x.message; $('#pin').select(); } };
$('#codigo').onclick = async () => {
  $('#erro').textContent = ''; const modo = (c) => { comCodigo = c; $('#pin').value = ''; $('#pin').type = c ? 'text' : 'password'; $('#pin').setAttribute('aria-label', c ? 'Código' : 'PIN'); $('#conta').textContent = c ? 'Digite os 6 números que apareceram na tela da caixinha.' : 'Digite o PIN da Caixinha Web.'; $('#codigo span').textContent = c ? 'Usar o PIN' : 'Mostrar um código na tela da caixinha'; $('#pin').focus(); };
  if (comCodigo) return modo(false); try { await api('codigo', {}); modo(true); } catch (x) { $('#erro').textContent = x instanceof TypeError ? 'Sem conexão com a caixinha' : x.message; }
};
addEventListener('DOMContentLoaded', () => { hora(); fetch('/api/eu').then((r) => r.json()).then((d) => (d.dentro ? comeca() : mostraEntrada())).catch(mostraEntrada); });
