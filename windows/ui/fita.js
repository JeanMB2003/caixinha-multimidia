// Linha do tempo das câmeras: zoom, cada marca com a cor e o ícone do que foi visto, e a faixa do evento aberto
const TIPOS = { pessoa: ['user', 'Pessoas'], carro: ['car', 'Carros'], bicho: ['pata', 'Animais'], outro: ['moto', 'Outros'] };
const TIPO_DE = { person: 'pessoa', car: 'carro', truck: 'carro', bus: 'carro', dog: 'bicho', cat: 'bicho', bird: 'bicho', horse: 'bicho', cow: 'bicho', sheep: 'bicho' };
const tipoDe = (o) => TIPO_DE[o] || 'outro', iconeEv = (o) => ICONE_OBJETO[o] || (tipoDe(o) === 'outro' ? 'olho' : TIPOS[tipoDe(o)][0]);
const ZOOMS = [[86400, '24 h'], [21600, '6 h'], [3600, '1 h'], [600, '10 min']];
let soTipo = ''; // tipo escolhido embaixo da linha: só ele aparece; vazio = todos
const vista = { a: 0, n: 86400 }; // pedaço do dia que aparece, em segundos desde a meia-noite
const horaDe = (s) => { const n = (x) => String(Math.floor(x)).padStart(2, '0'); return n(s / 3600) + ':' + n((s / 60) % 60); };
const durou1 = (e) => { if (!e.end_time) return 'acontecendo agora'; const d = Math.max(1, Math.round(e.end_time - e.start_time)); return d < 60 ? d + ' s' : Math.floor(d / 60) + ' min' + (d % 60 ? ' ' + (d % 60) + ' s' : ''); };
const certeza = (e) => { const v = e.top_score || (e.data && (e.data.top_score || e.data.score)); return v ? Math.round(v * 100) + '% de certeza' : ''; };
const zonasDe = (e) => (e.zones || []).map((z) => String(z).replace(/_/g, ' ')).join(', ');
const contaEv = (e) => [durou1(e), zonasDe(e), certeza(e)].filter(Boolean).join(' · ');
const pinga = (n, e) => { n.dataset.tipo = tipoDe(e.label); return n; };
const visiveis = () => (fita.lista || []).filter((e) => !soTipo || tipoDe(e.label) === soTipo);

// ---- faixa do evento aberto, logo abaixo da imagem
function pintaFaixa() {
  const f = document.querySelector('.faixaev'); if (!f) return; const e = eventoAberto; f.hidden = !e; if (!e) return f.replaceChildren();
  const l = visiveis().filter((x) => x.has_clip).sort((a, b) => a.start_time - b.start_time), n = l.findIndex((x) => x.id === e.id);
  const pula = (nome, txt, d) => { const x = n < 0 ? null : l[n + d], b = botao(nome, txt, () => verEvento(x)); b.disabled = !x; return b; };
  pinga(f, e).replaceChildren(icone(iconeEv(e.label), 26), dois(`${nomeObjeto(e.label)}, ${horaS(e.start_time)}`, contaEv(e)), pula('prev', 'Evento anterior', -1), pula('next', 'Próximo evento', 1), bt('Ao vivo', () => trocaModo('vivo')));
}

function fita(c) {
  const d0 = diaAtual().getTime() / 1000, hoje = ehHoje(diaAtual()), risco = (k) => el('i', { class: k });
  const t = el('div', { class: 'fita', role: 'slider', tabindex: 0, 'aria-label': 'Linha do tempo', 'aria-valuemin': 0, 'aria-valuemax': DIA, 'aria-valuenow': 0 }), marcas = el('div', { class: 'marcas' }), agora = risco('agora'), cursor = risco('cursor'), mira = risco('mira'), dica = el('span', { class: 'dica' }), janelinha = el('b'), geralEv = el('div'), geral = el('div', { class: 'geral', 'aria-hidden': 'true' }, geralEv, janelinha), escala = el('div', { class: 'escala', 'aria-hidden': 'true' }), zooms = el('div', { class: 'linha junta zooms', role: 'group', 'aria-label': 'Zoom da linha do tempo' }), legenda = el('div', { class: 'linha quebra junta legenda' }), cartaoEv = el('div', { class: 'dicaev', hidden: true });
  const menos = botao('menos', 'Diminuir o zoom', () => passoZoom(2), 'redondo maiszoom'), mais = botao('plus', 'Aumentar o zoom', () => passoZoom(0.5), 'redondo maiszoom');
  mira.hidden = dica.hidden = true; t.append(marcas, agora, cursor, mira, dica); if (modoCam === 'vivo') fita.cursor = 0; fita.lista = null;
  let horas = [], sobre = null, mostrado = null, tecla = 0, arrasta = null, andou = false; const dedos = new Map();
  const ini = () => d0 + vista.a, pc = (s) => ((s - ini()) / vista.n) * 100 + '%', em = (x) => { const r = t.getBoundingClientRect(); return ini() + Math.max(0, Math.min(1, (x - r.left) / r.width)) * (vista.n - 1); };
  const poeVista = (a, n) => { vista.n = Math.max(300, Math.min(DIA, n)); vista.a = Math.max(0, Math.min(DIA - vista.n, a)); };
  const zoom = (n, centro) => { const f = Math.max(0, Math.min(1, (centro - ini()) / vista.n)), n1 = Math.max(300, Math.min(DIA, n)); poeVista(centro - d0 - f * n1, n1); pinta(); };
  const passoZoom = (k) => { const s = foco(); some(); zoom(vista.n * k, s >= ini() && s <= ini() + vista.n ? s : ini() + vista.n / 2); }; // botões − e +: em volta do evento ou da hora aberta, se estiver à vista
  const foco = () => (eventoAberto ? eventoAberto.start_time : fita.cursor || (visiveis()[0] || {}).start_time || (hoje ? agoraS() : d0 + DIA / 2));
  // ---- desenho
  function marcaEv(e) {
    const fim = e.end_time || agoraS(), larg = ((fim - e.start_time) / vista.n) * (t.clientWidth || 600), b = pinga(el('i', { class: 'ev' + (eventoAberto && eventoAberto.id === e.id ? ' on' : '') }, larg > 24 ? icone(iconeEv(e.label), 16) : null), e);
    b.dataset.id = e.id; b.style.left = pc(e.start_time); b.style.width = Math.max(5, larg) + 'px'; return b;
  }
  function pinta() {
    if (!t.isConnected && t.clientWidth) return; const a = ini(), z = a + vista.n, passo = vista.n >= DIA ? 21600 : vista.n > 10800 ? 3600 : vista.n > 3000 ? 900 : vista.n > 900 ? 300 : 60, g = [], evs = visiveis();
    for (let s = Math.ceil(vista.a / passo) * passo; s <= vista.a + vista.n; s += passo) g.push(s);
    marcas.replaceChildren(...g.map((s) => { const i = risco('grade'); i.style.left = pc(d0 + s); return i; }), ...horas.filter((h) => d0 + h[1] > a && d0 + h[0] < z).map((h) => { const i = risco('hora'); i.style.left = pc(d0 + h[0]); i.style.width = ((h[1] - h[0]) / vista.n) * 100 + '%'; return i; }),
      ...evs.filter((e) => (e.end_time || agoraS()) > a && e.start_time < z).map(marcaEv));
    escala.replaceChildren(...g.map((s) => { const x = el('span', {}, horaDe(s)), p = (s - vista.a) / vista.n; x.style.left = p * 100 + '%'; x.style.transform = `translateX(${p < 0.03 ? 0 : p > 0.97 ? -100 : -50}%)`; return x; }));
    geral.classList.toggle('vazio1', vista.n >= DIA); janelinha.style.left = (vista.a / DIA) * 100 + '%'; janelinha.style.width = (vista.n / DIA) * 100 + '%';
    for (const b of zooms.querySelectorAll('[data-n]')) b.setAttribute('aria-pressed', String(Math.abs(vista.n - Number(b.dataset.n)) < 2)); menos.disabled = vista.n >= DIA; mais.disabled = vista.n <= 300;
    anda();
  }
  function pintaTudo() {
    geralEv.replaceChildren(...visiveis().map((e) => { const i = pinga(el('u'), e); i.style.left = ((e.start_time - d0) / DIA) * 100 + '%'; return i; }));
    const l = fita.lista || []; legenda.hidden = !c.detecta;
    legenda.replaceChildren(...Object.entries(TIPOS).filter(([k]) => k === soTipo || c.objetos.some((o) => tipoDe(o) === k) || l.some((e) => tipoDe(e.label) === k)).map(([k, [ic, nome]]) => { const b = el('button', { type: 'button', class: 'pilula tipo' + (soTipo && soTipo !== k ? ' apagada' : ''), 'aria-pressed': String(soTipo === k), title: soTipo === k ? 'Mostrar todos de novo' : 'Mostrar só ' + nome.toLowerCase(), onclick: () => { soTipo = soTipo === k ? '' : k; pintaTudo(); eventos(); } }, icone(ic, 18), nome + ' ' + l.filter((e) => tipoDe(e.label) === k).length); b.dataset.tipo = k; return b; }));
    pinta(); pintaFaixa();
  }
  function anda() {
    const a = ini(), z = a + vista.n, n = agoraS(), k = fita.cursor; agora.hidden = !hoje || n < a || n > z; agora.style.left = pc(n);
    if (k && mostrado && !arrasta && mostrado <= z && mostrado >= a && k > z && k < z + 30) { mostrado = k; poeVista(k - d0 - vista.n * 0.1, vista.n); return pinta(); } // tocando com zoom: a fita acompanha
    mostrado = k; cursor.hidden = !(k >= a && k <= z); if (!cursor.hidden) cursor.style.left = pc(k);
  }
  // ---- o que está debaixo do mouse
  const mostra = (s) => { mira.hidden = dica.hidden = false; mira.style.left = pc(s); dica.textContent = vista.n > 3600 ? hora(new Date(s * 1000)) : horaS(s); dica.style.left = Math.max(4, Math.min(t.clientWidth - 74, ((s - ini()) / vista.n) * t.clientWidth + 6)) + 'px'; };
  const conta1 = (e) => {
    if (sobre === (e && e.id)) return; sobre = e && e.id; cartaoEv.hidden = !e; if (!e) return;
    pinga(cartaoEv, e).replaceChildren(miniatura(e), dois(nomeObjeto(e.label), horaS(e.start_time) + ' · ' + durou1(e)), el('span', { class: 'sub' }, [zonasDe(e), certeza(e)].filter(Boolean).join(' · ')));
    const w = t.clientWidth, x = ((e.start_time - ini()) / vista.n) * w; cartaoEv.style.left = Math.max(0, Math.min(w - cartaoEv.offsetWidth, x - cartaoEv.offsetWidth / 2)) + 'px';
  };
  const some = () => { mira.hidden = dica.hidden = true; conta1(null); };
  const daMarca = (e) => { const b = e.target.closest && e.target.closest('.ev'); return b ? (fita.lista || []).find((x) => x.id === b.dataset.id) : null; };
  // ---- mouse, dedo e teclado
  t.addEventListener('wheel', (e) => { e.preventDefault(); some(); if (e.shiftKey || Math.abs(e.deltaX) > Math.abs(e.deltaY)) { poeVista(vista.a + ((e.deltaX || e.deltaY) / 600) * vista.n, vista.n); return pinta(); } zoom(vista.n * (e.deltaY > 0 ? 1.3 : 1 / 1.3), em(e.clientX)); }, { passive: false });
  t.onpointerdown = (e) => { dedos.set(e.pointerId, e.clientX); andou = false; const v = [...dedos.values()]; arrasta = { x: e.clientX, a: vista.a, n: vista.n, dist: v.length === 2 ? Math.abs(v[0] - v[1]) || 1 : 0, meio: v.length === 2 ? em((v[0] + v[1]) / 2) : 0 }; };
  t.onpointermove = (e) => {
    if (!arrasta || !dedos.has(e.pointerId)) { const x = daMarca(e); conta1(x); return mostra(em(e.clientX)); }
    dedos.set(e.pointerId, e.clientX); const v = [...dedos.values()];
    if (v.length === 2 && arrasta.dist) { andou = true; return zoom(arrasta.n * arrasta.dist / Math.max(8, Math.abs(v[0] - v[1])), arrasta.meio); }
    const x = e.clientX - arrasta.x; if (!andou && Math.abs(x) < 6) return; if (!andou) t.setPointerCapture(e.pointerId); andou = true; some(); poeVista(arrasta.a - (x / t.clientWidth) * arrasta.n, vista.n); pinta();
  };
  const solta1 = (e) => { dedos.delete(e.pointerId); if (!dedos.size) arrasta = null; }; t.onpointerup = t.onpointercancel = solta1;
  t.onpointerleave = (e) => { some(); if (!t.hasPointerCapture(e.pointerId)) solta1(e); };
  t.onclick = (e) => { if (andou) { andou = false; return; } const x = daMarca(e); if (x && x.has_clip) verEvento(x); else verMomento(em(e.clientX)); }; t.onblur = () => { tecla = 0; some(); };
  t.onkeydown = (e) => {
    const p = { ArrowLeft: -vista.n / 288, ArrowRight: vista.n / 288, PageDown: -vista.n / 24, PageUp: vista.n / 24 }[e.key];
    if (p) { e.preventDefault(); tecla = Math.max(d0, Math.min(d0 + DIA - 1, (tecla || fita.cursor || agoraS()) + p)); if (tecla < ini() || tecla > ini() + vista.n) { poeVista(tecla - d0 - vista.n / 2, vista.n); pinta(); } mostra(tecla); t.setAttribute('aria-valuenow', Math.round(tecla - d0)); t.setAttribute('aria-valuetext', hora(new Date(tecla * 1000))); } else if (e.key === 'Enter' && tecla) verMomento(tecla); else if (e.key === '+' || e.key === '-') zoom(vista.n * (e.key === '-' ? 1.5 : 1 / 1.5), foco());
  };
  geral.onclick = (e) => { const r = geral.getBoundingClientRect(); poeVista(((e.clientX - r.left) / r.width) * DIA - vista.n / 2, vista.n); pinta(); };
  zooms.append(...ZOOMS.map(([n, l]) => { const b = pilula(l, false, () => { poeVista(foco() - d0 - n / 2, n); pinta(); }); b.dataset.n = n; return b; }), menos, mais);
  const r = setInterval(() => { if (!t.isConnected) return clearInterval(r); anda(); }, 500), ro = new ResizeObserver(() => { if (t.isConnected) pinta(); else ro.disconnect(); }); ro.observe(t);
  // ---- dados do dia: uma busca só para a fita, a lista e a faixa
  const carrega = async () => {
    const [ev, hs] = await Promise.all([c.detecta ? app.eventos({ camera: c.id, de: d0, ate: d0 + DIA, limite: 1000 }).catch(() => null) : [], app.horasGravadas(c.id).catch(() => [])]); if (!t.isConnected) return;
    const hd = (hs.find((x) => x.day === paraData(d0)[0]) || { hours: [] }).hours, teto = agoraS() - d0;
    horas = hd.filter((h) => h.duration > 0).map((h) => [Number(h.hour) * 3600, Math.min(Number(h.hour) * 3600 + 3600, teto)]).filter(([a, b]) => b > a);
    fita.erro = !ev; if (ev) fita.lista = ev; pintaTudo(); eventos();
  };
  fita.atualiza = () => { clearTimeout(fita.espera); fita.espera = setTimeout(() => { if (t.isConnected) carrega(); }, 1500); }; carrega();
  // evento trocado: a marca dele aparece no pedaço visível
  fita.marca = () => { const e = eventoAberto; if (e && e.start_time >= d0 && e.start_time < d0 + DIA && (e.start_time < ini() || e.start_time > ini() + vista.n)) poeVista(e.start_time - d0 - vista.n / 2, vista.n); pinta(); pintaFaixa(); };
  const vaiDia = (n) => { const x = somaDias(diaAtual(), n); if (x.getTime() > Date.now()) return; verMomento(Math.min(x.getTime() / 1000 + (momento ? momento - d0 : 43200), agoraS() - 30)); };
  const caixa = el('div'), painel = () => { caixa.hidden = !painelTempo; caixa.replaceChildren(painelTempo ? (painelTempo === 'ir' ? irPara() : exportar(c)) : ''); }, abre = (k) => () => { painelTempo = painelTempo === k ? '' : k; painel(); caixa.querySelector('input')?.focus(); }; fita.painel = painel;
  const depois = botao('chev', 'Dia seguinte', () => vaiDia(1), 'redondo mini'); depois.disabled = hoje; painel();
  if (eventoAberto && (eventoAberto.start_time < ini() || eventoAberto.start_time > ini() + vista.n)) poeVista(eventoAberto.start_time - d0 - vista.n / 2, vista.n); pinta();
  return cartao(el('div', { class: 'linha quebra' }, el('div', { class: 'linha cresce junta' }, botao('left', 'Dia anterior', () => vaiDia(-1), 'redondo mini'), el('h2', {}, nomeDia(diaAtual())), depois), zooms),
    el('div', { class: 'fitacx' }, cartaoEv, t, escala, geral), legenda, el('div', { class: 'linha quebra' }, bt('Ir para um horário', abre('ir'), 'snooze'), c.grava ? bt('Exportar trecho', abre('exporta'), 'baixa') : null), caixa);
}
