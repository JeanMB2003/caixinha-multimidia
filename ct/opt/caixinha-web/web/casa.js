'use strict';
// A pagina Casa: "Meu deck" (o que se usa mais, com camera e musica) e "Tudo" (busca, filtros e comodos lado a lado).
// O toque, a fila de pedidos e a janela da luz ficam em app.js: o inicio usa os mesmos.
const K = { aba: localStorage.getItem('casa.aba') === 'deck' ? 'deck' : 'tudo', f: 'tudo', q: '', area: '', dob: (() => { try { const l = JSON.parse(localStorage.getItem('casa.dobra')); return Array.isArray(l) ? l : []; } catch { return []; } })() };
const guardaDobra = () => localStorage.setItem('casa.dobra', JSON.stringify(K.dob));
const FILTROS = [['tudo', 'Tudo', () => true], ['luzes', 'Luzes', (l) => !l.tm], ['tomadas', 'Tomadas', (l) => l.tm], ['cam', 'Câmeras', () => false], ['cor', 'Cortinas', () => false], ['ligados', 'Ligados', (l) => l.on]];
const DOFILTRO = { tudo: () => true, cam: (x) => !!x.sit, cor: (x) => x.tipo === 'cor' };
// cameras, cortinas e medidores: entram em Tudo e abrem os controles deles
const outrosCasa = () => [...camsTuya(), ...(E.d && E.d.casa && E.d.casa.outros || [])];
const filtraOutros = () => { const q = plano(K.q.trim()); return E.nomes || !DOFILTRO[K.f] ? [] : outrosCasa().filter((x) => DOFILTRO[K.f](x) && (!K.area || x.area === K.area) && (!q || plano(`${x.nome} ${x.area}`).includes(q))); };
// medidor de energia: o motor so da o numero da funcao. 18, 19 e 20 juntos, com tensao de tomada, sao corrente, potencia e tensao em todo medidor da Tuya; fora disso o nome nao se inventa
function medidas(l) {
  const v = (n) => { const x = l.find((m) => m[1] === 'Função ' + n); return x && /^\d+$/.test(x[0]) ? +x[0] : NaN; }, c = v(18), w = v(19), t = v(20); if (!(c >= 0 && w >= 0 && t >= 800 && t <= 2600)) return l;
  const n = (x, d) => x.toLocaleString('pt-BR', { maximumFractionDigits: d }); return [[n(w / 10, 0) + ' W', 'Potência'], [n(c / 1000, 1) + ' A', 'Corrente'], [n(t / 10, 0) + ' V', 'Tensão'], ...l.filter((m) => !/^Função (18|19|20)$/.test(m[1]))];
}
const estadoOutro = (o) => (o.fora ? 'Fora do ar' : !o.ligado ? 'Procurando…' : o.tipo === 'cor' ? 'Abrir ou fechar' : o.medidas.length ? medidas(o.medidas)[0][0] : 'Toque para ver');
const pecaOutro = (o) => `<div class="com"><button class="luz${o.fora ? ' sem' : ''}${Ap.novo('ap:' + o.id) ? ' novop' : ''}" data-apar="ap:${esc(o.id)}">${ic(o.tipo === 'cor' ? 'blinds' : 'speed')}<span><b>${esc(o.nome)}</b><small>${esc(estadoOutro(o))}</small></span>${ic('chevron_right')}</button></div>`;
const pecaDe = (x) => (x.sit ? pecaCam(x) : x.tipo ? pecaOutro(x) : aparelho(x, x.puro));
const temAjuste = (l) => !l.fora && (l.regula || temCor(l)), porNome = (a, b) => a.localeCompare(b, 'pt-BR');
const filtra = (area = K.area) => { const q = plano(K.q.trim()), f = FILTROS.find((x) => x[0] === K.f)[2]; return aparelhos().filter((l) => f(l) && !(E.nomes && l.tm) && (!area || l.area === area) && (!q || plano(`${l.nome} ${l.area}`).includes(q))); };
const acesasAqui = () => (K.aba === 'tudo' && !E.nomes ? filtra().filter((l) => l.on && !l.tm && !l.fora) : []);
function aparelho(l, nome) {
  const aj = !E.nomes && temAjuste(l), n = esc(l.nome);
  // fora do ar o toque nao acende: abre o que fazer
  const b = luz({ ...l, nome: nome || l.nome, fora: l.fora && E.nomes }, E.nomes).replace('class="luz', `class="luz${Ap.novo('luz:' + l.id) ? ' novop' : ''}${l.fora && !E.nomes ? ' sem' : ''}`), q = l.fora && !E.nomes ? b.replace(' aria-pressed="false"', ` data-apar="luz:${esc(l.id)}"`).replace(/<small>[^<]*/, '<small>Fora do ar') : l.consumo ? b.replace(/<small>[^<]*/, (s) => s + ' · ' + esc(l.consumo)) : b;
  return `<div class="com${aj ? ' tem' : ''}">${q}${aj && l.on && l.regula ? `<span class="nivel"><u style="width:${l.brilho}%"></u></span>` : ''}${aj ? `<button class="mexer${l.on ? ' on' : ''}" data-cor="${esc(l.id)}" aria-label="${temCor(l) ? 'Brilho, tom e cor de' : 'Brilho de'} ${n}">${ic(temCor(l) ? 'palette' : 'light_mode')}</button>` : ''}</div>`;
}
// troca o miolo so quando muda, sem tirar o foco de quem usa o teclado
function miolo(e, h) { if (e.feito === h) return; e.feito = h; const a = e.contains(document.activeElement) && document.activeElement, s = a && ['luz', 'cor', 'nome', 'area', 'filtro', 'apar', 'camera', 'dobra'].filter((k) => k in a.dataset).map((k) => `[data-${k}="${CSS.escape(a.dataset[k])}"]`)[0]; e.innerHTML = h; const f = s && $(s, e); if (f) f.focus({ preventScroll: true }); }
function casa() {
  if (!E.d) return; if (K.dedo) { K.depois = true; return; } const l = E.d.luzes, deck = K.aba === 'deck', n = (l || []).filter((x) => x.on).length;
  $('#nluzes').textContent = E.nomes ? 'Toque para trocar o nome' : !l || E.d.erros.includes('luzes') ? falta('luzes', 'O controle dos aparelhos') : n ? `${n} ${n > 1 ? 'luzes acesas' : 'luz acesa'}` : 'Tudo apagado';
  for (const b of $$('[data-aba]')) { const on = b.dataset.aba === K.aba; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); }
  $('#lapis').setAttribute('aria-label', deck ? 'Escolher o que fica no deck' : 'Trocar nomes das luzes'); $('#ctudo').hidden = deck; $('#cdeck').hidden = !deck; Ap.faixa(); if (deck) return veDeck();
  const fora = outrosCasa(), todos = [...aparelhos(), ...fora], areas = new Set(todos.map((x) => x.area)); if (['cam', 'cor'].includes(K.f) && (E.nomes || !fora.some(DOFILTRO[K.f]))) K.f = 'tudo'; if (K.area && !areas.has(K.area)) K.area = ''; if (K.f === 'tomadas' && !todos.some((x) => x.tm)) K.f = 'tudo';
  const la = [...filtra(), ...filtraOutros()], acesas = acesasAqui().length, nada = !l ? falta('luzes', 'A casa') : !todos.length ? 'Nenhum aparelho' : K.f === 'ligados' && !K.q ? 'Nada ligado agora' : 'Nada encontrado';
  miolo($('#areas'), FILTROS.filter((f) => (f[0] !== 'tomadas' || todos.some((x) => x.tm)) && (!['cam', 'cor'].includes(f[0]) || !E.nomes && fora.some(DOFILTRO[f[0]]))).map((f) => `<button class="ficha${K.f === f[0] ? ' on' : ''}" data-filtro="${f[0]}" aria-pressed="${K.f === f[0]}">${f[1]}</button>`).join('') + (K.area ? `<button class="ficha on" data-area="" aria-label="Mostrar todos os cômodos">${esc(K.area)}${ic('close')}</button>` : '') + (acesas > 1 ? `<button class="ficha apaga" data-apaga>${ic('power_settings_new')}Apagar as ${acesas}</button>` : ''));
  // comodos lado a lado: cada um ocupa os lugares de que precisa; o maior primeiro e os pequenos preenchem os vaos
  const por = {}; for (const x of la) (por[x.area] ||= []).push(x);
  // dobrar vale so na lista inteira: quem busca ou filtra quer ver o que achou. Aparelho novo abre o comodo dele
  const dobra = K.f === 'tudo' && !K.q.trim() && !K.area && !E.nomes; for (const a of K.dob) if (por[a] && por[a].some((x) => Ap.novo((x.tipo ? 'ap:' : 'luz:') + x.id))) { K.dob = K.dob.filter((x) => x !== a); guardaDobra(); }
  const comodo = ([a, x]) => {
    const f = dobra && K.dob.includes(a), on = x.filter((y) => y.on && !y.fora).length, nome = a || 'Sem cômodo';
    return `<section class="n${f ? 1 : Math.min(4, x.length)}"><h4>${a ? `<button data-area="${esc(K.area ? '' : a)}" title="${K.area ? 'Mostrar todos' : 'Ver só este cômodo'}">${esc(a)}</button>` : nome}${dobra ? `<button class="dobra" data-dobra="${esc(a)}" aria-expanded="${!f}" aria-label="${f ? 'Abrir' : 'Dobrar'} ${esc(nome)}">${ic(f ? 'chevron_right' : 'expand_more')}</button>` : ''}</h4><div>${f ? `<div class="com"><button class="luz" data-dobra="${esc(a)}"><span><small>${x.length} aparelho${x.length > 1 ? 's' : ''} · ${on ? on + (on > 1 ? ' ligados' : ' ligado') : 'tudo desligado'}</small></span></button></div>` : x.map(pecaDe).join('')}</div></section>`;
  };
  miolo($('#luzes'), Object.entries(por).sort((a, b) => b[1].length - a[1].length || porNome(a[0], b[0])).map(comodo).join('') || `<p class="nada">${nada}</p>`);
}

// ---- meu deck. Enquanto a pessoa nao mexe, e o da caixinha, com a musica e a primeira camera. A camera aqui e so controle: a imagem fica na pagina Cameras
const camsTuya = () => E.d && E.d.casa && E.d.casa.cameras || [], achaTuya = (id) => camsTuya().find((c) => c.id === id) || camsTuya().find((c) => plano(c.nome).includes(plano(id)));      // o deck guardado antes disto tem o nome da camera do Frigate
const listaDeck = () => E.d.deck ? [...new Set(E.d.deck.map((i) => { const c = i.startsWith('cam:') && achaTuya(i.slice(4)); return c ? 'cam:' + c.id : i; }))] : ['musica', ...camsTuya().slice(0, 1).map((c) => 'cam:' + c.id), ...(E.d.fixos.length ? E.d.fixos : (E.d.luzes || []).slice(0, 4).map((l) => 'luz:' + l.id))];
function veDeck() {
  const l = listaDeck(), som = l.includes('musica'), h = l.map((i) => { const [t, x] = [i.slice(0, 3), i.slice(4)], a = i.startsWith('ap:') ? outrosCasa().find((o) => o.tipo && o.id === i.slice(3)) : t === 'cam' ? achaTuya(x) : t === 'luz' && achaLuz(x); return a ? (a.tipo ? pecaOutro(a) : t === 'cam' ? pecaCam(a) : aparelho(a)) : ''; }).join('');
  $('#dmusica').hidden = !som; musicaDeck(); miolo($('#dluzes'), h); $('#dvazio').hidden = som || !!h;
}
function musicaDeck() {
  const m = E.d && E.d.musica, tem = m && m.titulo, s = m && m.capa ? url('/api/capa?v=' + m.capa) : '', c = $('#dcapa');
  $('#dtitulo').textContent = tem ? m.titulo : m ? 'Nada tocando' : falta('musica', 'O player'); $('#dartista').textContent = tem ? (m.tocando ? m.artista : 'Pausada') : 'Na caixinha';
  if (c.dataset.s !== s) { c.dataset.s = s; c.hidden = !s; if (s) c.src = s; else c.removeAttribute('src'); }
}
function escolheDeck() {
  const o = [['musica', 'music_note', 'Música', 'O que está tocando'], ...camsTuya().map((c) => ['cam:' + c.id, 'videocam', c.nome, 'Controles da câmera']), ...aparelhos().map((x) => ['luz:' + x.id, x.tm ? 'power' : 'lightbulb', x.nome, x.tm ? 'Tomada' : 'Luz']), ...outrosCasa().filter((x) => x.tipo).map((x) => ['ap:' + x.id, x.tipo === 'cor' ? 'blinds' : 'speed', x.nome, x.tipo === 'cor' ? 'Cortina' : 'Medidor'])];
  cobre(`<div class="cartao dialogo" role="dialog" aria-label="Meu deck" id="ddeck"><h2>Meu deck</h2><p>Só nesta página. O deck da tela da caixinha não muda.</p><div class="lista"></div><div class="dois"><button class="largo" id="dvolta">Voltar ao padrão</button><button class="largo forte fecha">Pronto</button></div></div>`);
  const ve = () => { const t = listaDeck(); miolo($('#ddeck .lista'), o.map(([i, g, n, s]) => `<button class="it" data-nome="${esc(i)}" aria-pressed="${t.includes(i)}"><span class="bola">${ic(g)}</span><span><b>${esc(n)}</b><small>${s}</small></span>${ic(t.includes(i) ? 'check_circle' : 'radio_button_unchecked')}</button>`).join('')); };
  const guarda = (l) => { E.d.deck = l; ve(); casa(); manda('deck', { itens: l }); };
  $('#ddeck .lista').onclick = (e) => { const b = e.target.closest('.it'); if (!b) return; e.stopPropagation(); const i = b.dataset.nome, t = listaDeck(); guarda(t.includes(i) ? t.filter((x) => x !== i) : [...t, i]); };
  $('#dvolta').onclick = () => guarda(null); ve();
}

// ---- tocar, buscar e segurar
$('#p-casa').addEventListener('click', (e) => {
  const b = e.target.closest('[data-aba],[data-filtro],[data-area],[data-apaga],[data-dobra]'); if (!b) return; const d = b.dataset;
  if ('dobra' in d) { K.dob = K.dob.includes(d.dobra) ? K.dob.filter((x) => x !== d.dobra) : [...K.dob, d.dobra]; guardaDobra(); return casa(); }
  if ('apaga' in d) return acesasAqui().forEach((l) => tocaLuz(l.id));
  if (d.aba) { K.aba = d.aba; localStorage.setItem('casa.aba', d.aba); if (E.nomes) return modoNomes(false); } else if (d.filtro) K.f = d.filtro; else K.area = d.area;
  casa(); if ('area' in d) $('#p-casa').scrollTop = 0;
});
$('#cbusca').oninput = (e) => { K.q = e.target.value; casa(); };
$('#cbusca').onkeydown = (e) => { if (e.key === 'Enter') e.target.blur(); };
$('#lapis').onclick = () => { if (K.aba === 'deck') return E.d && escolheDeck(); modoNomes(!E.nomes); };
// com o dedo apertado a pagina nao se redesenha: trocar o quadro no meio do toque perdia o toque
document.addEventListener('pointerdown', (e) => { if (e.target.closest('#p-casa,#dcam,#dap')) K.dedo = true; }, true);
for (const t of ['pointerup', 'pointercancel']) addEventListener(t, () => { if (K.dedo) setTimeout(() => { K.dedo = false; if (K.depois) { K.depois = false; casa(); veCam(); Ap.novidade(); Ap.mais(); } }, 60); });
// o iPhone nao avisa quando se segura: a pagina conta meio segundo. O toque que sobra ao soltar nao vale
let segura = 0, segurou = false;
const soltou = () => { clearTimeout(segura); if (segurou) setTimeout(() => { segurou = false; }, 400); };
$('#p-casa').addEventListener('pointerdown', (e) => {
  clearTimeout(segura); segurou = false; const b = e.target.closest('.luz[data-luz]'); if (!b || e.pointerType === 'mouse') return; const { clientX: x, clientY: y } = e, id = b.dataset.luz;
  const anda = (m) => { if (Math.hypot(m.clientX - x, m.clientY - y) > 10) clearTimeout(segura); }; addEventListener('pointermove', anda);
  const fim = (s) => {
    for (const t of ['pointerup', 'pointercancel']) removeEventListener(t, fim); removeEventListener('pointermove', anda);
    if (segurou && s.type === 'pointerup' && s.timeStamp - e.timeStamp < 400) { fecha(); tocaLuz(id); }      // o aparelho estava ocupado e o aviso de soltar chegou tarde: foi um toque curto
    soltou();
  }; for (const t of ['pointerup', 'pointercancel']) addEventListener(t, fim);
  segura = setTimeout(() => { segurou = true; abreLuz(id); }, 500);
});
document.addEventListener('click', (e) => { if (segurou) { segurou = false; e.preventDefault(); e.stopPropagation(); } }, true);
document.addEventListener('contextmenu', (e) => { if (segurou) { e.preventDefault(); e.stopPropagation(); } clearTimeout(segura); }, true);

// ---------------------------------------------------------------- os controles da camera, como a pagina dela na caixinha (qml/devtuya/TelaCamera.qml), sem a imagem
const CAMQ = [['138', 'flashlight_on', 'Holofote'], ['159', 'campaign', 'Sirene'], ['105', 'visibility_off', 'Modo privado']];
const CAMG = [['Imagem', 'image', '#3b86dc', ['124', '103', '104', '188']], ['Alertas', 'notifications', '#c98a0c', ['134', '106', '139', '161']], ['Volume da sirene', 'volume_up', '#149a72', ['160']], ['Mais opções', 'tune', '#5F6B8A', null]];
const CAMT = { 124: ['De noite', '', { auto: 'Automático', ir_mode: 'Preto e branco', color_mode: 'Em cores' }], 103: ['Virar a imagem', 'Para câmera de cabeça para baixo'], 104: ['Data e hora na imagem'], 188: ['Se a imagem piscar com a luz acesa', '', { 0: 'Não mexer', 1: 'Ajuste 1', 2: 'Ajuste 2' }],
  134: ['Perceber movimento'], 106: ['Sensibilidade'], 139: ['Perceber som'], 161: ['Seguir quem passa', 'A câmera gira sozinha'], 160: ['Volume da sirene'] };
const opCam = (c, dp) => c.opcoes.find((o) => o.dp === dp), ligadaCam = (c, dp) => (opCam(c, dp) || {}).v === true;
const estadoCam = (c) => (c.sit === 'fora' ? 'Fora do ar' : ligadaCam(c, '159') ? 'Sirene ligada' : c.sit === 'dorme' ? 'Controles' : ligadaCam(c, '105') ? 'Modo privado' : ligadaCam(c, '138') ? 'Holofote ligado' : 'Pronta');
const pecaCam = (c) => `<div class="com"><button class="luz${c.sit !== 'fora' && (ligadaCam(c, '159') || c.sit === 'ligada' && ligadaCam(c, '138')) ? ' on' : ''}${c.sit === 'fora' ? ' sem' : ''}" data-camera="${esc(c.id)}">${ic('videocam')}<span><b>${esc(c.nome)}</b><small>${estadoCam(c).replace('Pronta', 'Controles')}</small></span>${ic('chevron_right')}</button></div>`;
const gruposCam = (c) => { const postas = [...CAMQ.map((q) => q[0]), ...CAMG.flatMap((g) => g[3] || [])]; return CAMG.map(([n, g, cor, dps]) => ({ n, g, cor, l: dps ? dps.map((d) => opCam(c, d)).filter(Boolean) : c.opcoes.filter((o) => !postas.includes(o.dp)) })).filter((g) => g.l.length); };
const resumoCam = (g, c) => (g.n === 'Imagem' ? [opCam(c, '124') && ({ auto: 'Noite automática', ir_mode: 'Noite em preto e branco', color_mode: 'Noite em cores' })[opCam(c, '124').v], ligadaCam(c, '103') && 'Virada'].filter(Boolean).join(' · ') : g.n === 'Alertas' ? [['134', 'Movimento'], ['139', 'Som'], ['161', 'Seguir quem passa']].filter((x) => ligadaCam(c, x[0])).map((x) => x[1]).join(', ') || 'Desligados' : g.n === 'Volume da sirene' ? g.l[0].v + '%' : `${g.l.length} ${g.l.length > 1 ? 'opções' : 'opção'}`);
let D = null;      // a janela aberta: {id, pag, pede, em, rel}
function acordaCam() { if (!D || !$('#dcam')) { if (D) clearInterval(D.rel); D = null; return; } if (document.hidden) return; api('camera', { id: D.id, faz: 'olha' }).then(() => busca(500), () => {}); }
function abreCam(id) {
  if (!achaTuya(id)) return; if (D) clearInterval(D.rel);
  cobre('<div class="cartao dialogo" role="dialog" aria-label="Controles da câmera" id="dcam"><h2 class="comlapis"><button class="red" id="camvolta" aria-label="Voltar">' + ic('arrow_back') + '</button><span id="camnome"></span><button class="red" id="camajusta" aria-label="Ajustes do aparelho">' + ic('settings') + '</button><button class="red fecha" aria-label="Fechar">' + ic('close') + '</button></h2><div id="camtudo" class="pilha"></div></div>');
  D = { id, pag: '', pede: null, em: Date.now(), rel: setInterval(acordaCam, 20000) }; $('#camvolta').onclick = () => { D.pag = ''; D.pede = null; veCam(); $('#cobre .fecha').focus({ preventScroll: true }); }; acordaCam(); veCam(); setTimeout(veCam, 12500);
}
function veCam() {
  const e = $('#dcam'); if (!e || !D) return; if (K.dedo) { K.depois = true; return; } const c = achaTuya(D.id); if (!c) return fecha();
  const lig = c.sit === 'ligada', cedo = c.sit === 'dorme' && Date.now() - D.em < 12000, sir = ligadaCam(c, '159'), grupos = gruposCam(c), perg = D.pede && !D.pede.bola, g = grupos.find((x) => x.n === D.pag);
  $('#camvolta').hidden = !D.pag && !perg; miolo($('#camnome'), `${esc(g && !perg ? g.n : c.nome)}<small>${g && !perg ? esc(c.nome) : cedo ? 'Acordando a câmera…' : (lig ? estadoCam(c) : 'Fora do ar') + (c.area ? ' · ' + esc(c.area) : '')}</small>`);
  const barra = sir && (D.pag || perg) || sir && !lig ? `<button class="largo forte" data-cm="159" data-v="false">${ic('campaign')}Desligar a sirene</button>` : '', no = lig ? '' : ' disabled';
  const chave = (o) => { const t = CAMT[o.dp] || [o.nome]; return `<button class="opcao" role="switch" aria-checked="${o.v === true}" data-cm="${esc(o.dp)}" data-v="${!o.v}"${no}><span><b>${esc(t[0])}</b>${t[1] ? `<small>${esc(t[1])}</small>` : ''}</span><span class="chave${o.v ? ' on' : ''}"></span></button>`; };
  const opcao = (o) => { const t = CAMT[o.dp] || [o.nome]; return o.k === 'liga' ? chave(o) : o.k === 'escolhe' ? `<div class="opcao escolha"><b>${esc(t[0])}</b><div class="fichas">${o.opcoes.map(([v, n]) => `<button class="ficha${v === o.v ? ' on' : ''}" aria-pressed="${v === o.v}" data-cm="${esc(o.dp)}" data-v="${esc(JSON.stringify(v))}"${no}>${esc((t[2] || {})[v] || n)}</button>`).join('')}</div></div>` : `<div class="barrona" style="--v:${o.v}%"><input type="range" class="fbrilho" min="1" max="100" value="${o.v}" data-cn="${esc(o.dp)}" aria-label="${esc(t[0])}"${no}>${ic('volume_up')}<b>${o.v}%</b></div>`; };
  const seta = (p, i, n) => `<button data-gira="${p}" class="s${p}" aria-label="${n}"${no}>${ic(i)}</button>`;
  let h = barra;
  if (perg) h += `<p>${esc(D.pede.t)}</p><div class="dois"><button class="largo" id="camnao">Cancelar</button><button class="largo forte" id="camsim">Desligar mesmo assim</button></div>`;
  else if (!lig && !cedo) h += `<p>A câmera não respondeu. Veja se ela está na tomada e no Wi-Fi.</p><button class="largo" id="camde">${ic('refresh')}Tentar de novo</button>`;
  else if (g) h += g.l.map(opcao).join('');
  else {
    const q = CAMQ.map(([dp, i, n]) => [opCam(c, dp), i, n]).filter((x) => x[0]);
    h += (c.gira || q.length ? `<div class="camtopo">${c.gira ? `<div class="joy" data-de="${esc(c.id)}">${seta('cima', 'keyboard_arrow_up', 'Virar para cima')}${seta('baixo', 'keyboard_arrow_down', 'Virar para baixo')}${seta('esquerda', 'keyboard_arrow_left', 'Virar para a esquerda')}${seta('direita', 'keyboard_arrow_right', 'Virar para a direita')}${ic('videocam')}</div>` : ''}<div class="redondas">${q.map(([o, i, n]) => { const pg = D.pede && D.pede.dp === o.dp, f = n === 'Sirene' ? 'a' : 'o'; return `<button class="${o.v ? 'on' : ''}${pg ? ' pg' : ''}" aria-pressed="${o.v}" data-cm="${o.dp}" data-v="${!o.v}"${no}><u>${ic(i)}</u><b>${n}</b><small>${pg ? 'Toque de novo' : (o.v ? 'Ligad' : 'Desligad') + f}</small></button>`; }).join('')}</div></div>${D.pede ? `<p class="avk" role="status">${D.pede.dp === '159' ? 'Vai fazer barulho alto' : 'A imagem some, nas gravações também'}. Toque de novo para ligar</p>` : ''}` : '')
      + (c.gira || c.posicoes.length ? `<div class="irtopo"><h3>Ir para</h3>${c.posicoes.length ? `<button class="ficha${D.edita ? ' on' : ''}" id="camedita" aria-pressed="${!!D.edita}">${D.edita ? 'Pronto' : 'Editar'}</button>` : ''}<button class="ficha" id="camnova">${ic('add')}Nova</button></div><div class="ircam">${c.posicoes.map((p) => `<button class="luz" data-ponto="${esc(p.id)}"${D.edita ? '' : no}>${ic('place')}<b>${esc(p.nome)}</b>${D.edita ? ic('edit') : ''}</button>`).join('')}</div>` : '')
      + (grupos.length ? `<div class="gcam">${grupos.map((x) => `<button class="it" data-gcam="${esc(x.n)}"><span class="bola" style="background:${x.cor}">${ic(x.g)}</span><span><b>${esc(x.n)}</b><small>${esc(resumoCam(x, c))}</small></span>${ic('chevron_right')}</button>`).join('')}</div>` : '') || (cedo ? '<p class="nada">Um instante…</p>' : '<p class="nada">Esta câmera não tem controles.</p>');
  }
  miolo($('#camtudo'), h); $('#camtudo').classList.toggle('sono', !lig);
}
function mudaCam(dp, v, sim) {
  const c = D && achaTuya(D.id), o = c && opCam(c, dp); if (!o) return; const t = o.k === 'liga' && o.antes[+v];
  if (t && !sim) {      // sirene e modo privado: o segundo toque liga (toque duplo sem querer nao vale, e o pedido some em 6 s). As deteccoes perguntam
    const bola = CAMQ.some((q) => q[0] === dp), ja = D.pede; if (bola && ja && ja.dp === dp) { if (Date.now() - ja.em > 500) mudaCam(dp, v, true); return; }
    const p = D.pede = { dp, v, t, bola, em: Date.now() }; veCam(); if (bola) setTimeout(() => { if (D && D.pede === p) { D.pede = null; veCam(); } }, 6000); else $('#camnao').focus({ preventScroll: true }); return;
  }
  D.pede = null; o.v = v; veCam(); casa(); manda('camera', { id: c.id, faz: 'muda', dp, v, ...(sim ? { sim: true } : {}) });
}
document.addEventListener('click', (e) => {
  const q = (s) => e.target.closest(s); let b = q('[data-camera]'); if (b) return abreCam(b.dataset.camera); if (!D || !q('#dcam')) return;
  if ((b = q('[data-cm]'))) return mudaCam(b.dataset.cm, JSON.parse(b.dataset.v)); if (q('#camsim')) return mudaCam(D.pede.dp, D.pede.v, true); if (q('#camnao')) { D.pede = null; return veCam(); }
  if ((b = q('[data-gcam]'))) { D.pag = b.dataset.gcam; D.pede = null; veCam(); return $('#camvolta').focus({ preventScroll: true }); } if (q('#camde')) { D.em = Date.now(); acordaCam(); setTimeout(veCam, 12500); return veCam(); }
  const volta = () => { const i = D0; abreCam(i); }, D0 = D.id; if (q('#camajusta')) return Ap.abre('ajustes', { ref: D0 }, volta); if (q('#camnova')) return Ap.abre('posicao', { ref: D0 }, volta); if (q('#camedita')) { D.edita = !D.edita; return veCam(); }
  if ((b = q('[data-ponto]'))) { const p = b.dataset.ponto; if (D.edita) return Ap.abre('posicao', { ref: D0, pos: p }, volta); manda('camera', { id: D.id, faz: 'vai', posicao: p }).then((foi) => foi && avisa('Indo para ' + b.textContent.replace(/^place/, ''))); }
});
document.addEventListener('input', (e) => { if (e.target.dataset.cn) { const p = e.target.parentElement; p.style.setProperty('--v', e.target.value + '%'); $('b', p).textContent = e.target.value + '%'; } });
document.addEventListener('change', (e) => { if (e.target.dataset.cn) mudaCam(e.target.dataset.cn, +e.target.value); });
E.visto.luzes = '';
