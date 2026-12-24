'use strict';
// Links: os da caixinha e os criados aqui, com grupos, ordem, cor e icone. As regras de cor sao as de caixinha2/qml/links/Cores.js
const LICONES = [['', '#1E88E5'], ['public', '#1E88E5'], ['smart_display', '#E62117'], ['dns', '#13A0D0'], ['home', '#0E9BC4'], ['videocam', '#00897B'], ['storage', '#D96A00'], ['router', '#5B6B8C'], ['dashboard', '#7B3FE4'], ['forum', '#F4511E'], ['group', '#3B5998'], ['code', '#455A64'], ['cloud', '#0288D1'], ['shopping_cart', '#388E3C'], ['mail', '#C62828'], ['settings', '#546E7A'], ['star', '#E08E0B']];
const LCORES = ['#E62117', '#F4511E', '#D96A00', '#388E3C', '#00897B', '#0288D1', '#1E88E5', '#3B5998', '#7B3FE4', '#B2387E', '#455A64'], L = { grupo: '', org: false };
const site = (u) => String(u || '').replace(/^https?:\/\/(www\.)?/i, '').split('/')[0];
function corLink(l) { if (l.cor) return l.cor; const i = l.glifo && l.glifo !== 'public' && LICONES.find((x) => x[0] === l.glifo); if (i) return i[1]; let n = 0; for (const c of l.url || l.nome || '') n = (n * 31 + c.charCodeAt(0)) % 997; return LCORES[n % LCORES.length]; }
const seloLink = (l) => `<span class="bola" style="background:${corLink(l)}">${l.glifo && l.glifo !== 'public' ? ic(l.glifo) : `<b>${esc((l.nome || site(l.url) || '?')[0].toUpperCase())}</b>`}</span>`;
// "youtube.com", "192.168.0.1:8006" e "http://nas" sao enderecos; "youtube" e pesquisa
function enderecoDe(t) { t = t.trim(); if (!t || /\s/.test(t)) return ''; const tem = /^https?:\/\//i.test(t); if (!tem && !/^(localhost|[\w-]+(\.[\w-]+)+)(:\d+)?([/?#]|$)/.test(t)) return ''; try { const u = new URL(tem ? t : 'https://' + t); return u.hostname ? u.href : ''; } catch { return ''; } }
const abreFora = (u) => window.open(u, '_blank', 'noopener,noreferrer');

function desenhaLinks() {
  const todos = (E.d && E.d.links) || [], gs = [...new Set(todos.map((l) => l.grupo).filter(Boolean))].sort((a, b) => a.localeCompare(b, 'pt-BR')), q = plano($('#lbusca').value.trim()); if (L.grupo && !gs.includes(L.grupo)) L.grupo = '';
  const l = todos.filter((x) => (!L.grupo || x.grupo === L.grupo) && (!q || plano(`${x.nome} ${x.url} ${x.grupo}`).includes(q)));
  $('#ldiz').textContent = L.org ? 'arraste, ou toque para editar' : todos.length ? `${todos.length} guardados` : ''; $('#lorg i').textContent = L.org ? 'check' : 'edit'; $('#lorg').classList.toggle('forte', L.org); $('#lorg').setAttribute('aria-pressed', L.org);
  $('#lgrupos').innerHTML = gs.length ? ['', ...gs].map((g) => `<button class="ficha${g === L.grupo ? ' on' : ''}" data-lgrupo="${esc(g)}">${esc(g || 'Todos')}</button>`).join('') : '';
  const um = (x) => { const m = `${seloLink(x)}<span><b>${esc(x.nome)}</b><small>${esc(site(x.url))}</small></span>`; return L.org ? `<button class="lk" data-link="${esc(x.id)}">${m}${ic('drag_indicator')}</button>` : `<a class="lk" draggable="false" data-link="${esc(x.id)}" href="${esc(x.url)}" target="_blank" rel="noopener noreferrer">${m}</a>`; };
  // sem filtro, cada grupo com o seu titulo; os sem grupo vem primeiro
  const partes = L.grupo || q || !gs.length ? [['', l]] : ['', ...gs].map((g) => [g, l.filter((x) => (x.grupo || '') === g)]).filter((p) => p[1].length);
  $('#links').innerHTML = partes.map((p) => `${p[0] ? `<h3>${esc(p[0])}</h3>` : ''}<div class="lks">${p[1].map(um).join('')}</div>`).join('') + (l.length ? '' : `<p class="nada">${q ? 'Nenhum link com esse nome. Enter abre o endereço ou pesquisa no Google.' : 'Nenhum link ainda. Toque em + para guardar o primeiro.'}</p>`) + (L.org && E.d.escondidos ? `<button class="largo" id="lvolta">${ic('restore')}Mostrar de novo os ${E.d.escondidos} da caixinha que foram tirados</button>` : '');
  if ($('#lvolta')) $('#lvolta').onclick = () => manda('link', { op: 'volta' }); for (const x of $$('.wlinks')) x.innerHTML = todos.map((y) => `<a class="it" href="${esc(y.url)}" target="_blank" rel="noopener noreferrer">${seloLink(y)}<span><b>${esc(y.nome)}</b><small>${esc(site(y.url))}</small></span></a>`).join('') || '<p class="nada">Nenhum link ainda.</p>';
}
$('#lorg').onclick = () => { L.org = !L.org; desenhaLinks(); }; $('#lnovo').onclick = () => fichaLink({ url: enderecoDe($('#lbusca').value), grupo: L.grupo }); $('#lgrupos').onclick = (e) => { const b = e.target.closest('[data-lgrupo]'); if (b) { L.grupo = b.dataset.lgrupo; desenhaLinks(); } };
$('#lbusca').oninput = desenhaLinks;
$('#lform').onsubmit = (e) => { e.preventDefault(); const c = $('#lbusca'), t = c.value.trim(), u = enderecoDe(t), um = $$('#links a.lk'); if (!t) return; abreFora(u || (um.length === 1 ? um[0].href : 'https://www.google.com/search?q=' + encodeURIComponent(t))); c.value = ''; desenhaLinks(); };

// ---- novo ou editar
function fichaLink(d) {
  const l = { nome: '', url: '', glifo: '', cor: '', grupo: '', ...d }, gs = [...new Set(E.d.links.map((x) => x.grupo).filter(Boolean))];
  cobre(`<form class="cartao dialogo campos" id="dlink" role="dialog" aria-label="${l.id ? 'Editar link' : 'Novo link'}"><h2>${l.id ? 'Editar link' : 'Novo link'}</h2><input name="url" inputmode="url" autocapitalize="off" autocomplete="off" placeholder="Endereço, exemplo youtube.com" aria-label="Endereço" value="${esc(l.url)}"><input name="nome" maxlength="40" autocomplete="off" placeholder="Nome (opcional)" aria-label="Nome" value="${esc(l.nome)}"><input name="grupo" maxlength="24" autocomplete="off" list="lgs" placeholder="Grupo (opcional)" aria-label="Grupo" value="${esc(l.grupo)}"><datalist id="lgs">${gs.map((g) => `<option value="${esc(g)}">`).join('')}</datalist><h3>Ícone</h3><div class="escolhe" id="lic"></div><h3>Cor</h3><div class="escolhe" id="lco"></div>${l.la ? '<p class="nada">Este veio da caixinha. O que mudar aqui vale só na Caixinha Web.</p>' : ''}<div class="dois"><button type="button" class="largo fecha">Cancelar</button><button class="largo forte">Salvar</button></div>${l.id ? `<button type="button" class="largo ruim" id="ltira">${ic('delete')}${l.la ? 'Tirar desta página' : 'Apagar'}</button>` : ''}</form>`);
  const f = $('#dlink'), ve = () => { const x = { ...l, nome: f.nome.value.trim() || site(f.url.value), url: f.url.value }; $('#lic').innerHTML = LICONES.map((i) => `<button type="button" class="${i[0] === (l.glifo || '') ? 'on' : ''}" data-g="${i[0]}" aria-label="Ícone ${i[0] || 'letra'}">${seloLink({ ...x, glifo: i[0], cor: i[0] === (l.glifo || '') ? l.cor : i[0] ? i[1] : '' })}</button>`).join(''); $('#lco').innerHTML = LCORES.map((c) => `<button type="button" class="${c === l.cor ? 'on' : ''}" data-c="${c}" aria-label="Cor ${c}"><span class="bola" style="background:${c}"></span></button>`).join(''); };
  ve(); f.oninput = ve; f.onclick = (e) => { const b = e.target.closest('[data-g],[data-c]'); if (!b) return; if ('g' in b.dataset) l.glifo = b.dataset.g; else l.cor = l.cor === b.dataset.c ? '' : b.dataset.c; ve(); }; (l.url ? f.nome : f.url).focus();
  f.onsubmit = async (e) => { e.preventDefault(); if (!f.url.value.trim()) return avisa('Falta o endereço'); const b = $('.forte', f); b.disabled = true; const foi = await manda('link', { op: 'salvar', ...(l.id ? { id: l.id } : {}), nome: f.nome.value, url: f.url.value, grupo: f.grupo.value, glifo: l.glifo || '', cor: l.cor || '' }); b.disabled = false; if (foi) { if (f.isConnected) fecha(); busca(); } };
  if ($('#ltira')) $('#ltira').onclick = () => pergunta(`Tirar ${l.nome}?`, l.la ? 'Some desta página, mas continua na caixinha. Dá para trazer de volta em Organizar.' : 'Ele sai da lista de links.', 'Tirar', () => manda('link', { op: 'tirar', id: l.id }).then((foi) => foi && busca()));
}

// ---- por em ordem: mouse arrasta na hora; com o dedo, segurar um instante
let lar = null; const cl = $('#links');
cl.addEventListener('dragstart', (e) => e.preventDefault()); cl.addEventListener('contextmenu', (e) => { const b = e.target.closest('[data-link]'); if (b && !lar) { e.preventDefault(); if (!L.org) fichaLink(E.d.links.find((x) => x.id === b.dataset.link)); } });
cl.addEventListener('pointerdown', (e) => { const b = e.target.closest('[data-link]'); if (!b || !L.org || e.button) return; lar = { b, x: e.clientX, y: e.clientY, p: e.pointerId, pego: false }; if (e.pointerType !== 'mouse' && !e.target.closest('.lk>i')) lar.espera = setTimeout(() => { lar.pego = true; b.classList.add('levado'); }, 300); });
addEventListener('pointermove', (e) => {
  if (!lar || e.pointerId !== lar.p) return; if (!lar.pego) { if (Math.hypot(e.clientX - lar.x, e.clientY - lar.y) < 7) return; if (lar.espera) { clearTimeout(lar.espera); lar = null; return; } lar.pego = true; lar.b.classList.add('levado'); }
  const s = document.elementFromPoint(e.clientX, e.clientY), a = s && s.closest('#links [data-link]'); if (!a || a === lar.b || a.parentNode !== lar.b.parentNode) return; const l = [...a.parentNode.children]; if (l.indexOf(a) > l.indexOf(lar.b)) a.after(lar.b); else a.before(lar.b);
});
addEventListener('touchmove', (e) => { if (lar && lar.pego) e.preventDefault(); }, { passive: false });
function soltaLink(e) {
  if (!lar || e.pointerId !== lar.p) return; const a = lar; lar = null; clearTimeout(a.espera); if (!a.pego) { if (e.type === 'pointerup' && a.b.contains(document.elementFromPoint(e.clientX, e.clientY))) fichaLink(E.d.links.find((x) => x.id === a.b.dataset.link)); return; } a.b.classList.remove('levado');
  // a lista a vista pode ser so um pedaco (grupo ou busca): os outros ficam onde estavam
  const vista = $$('#links [data-link]').map((x) => x.dataset.link), tem = new Set(vista), ids = E.d.links.map((x) => (tem.has(x.id) ? vista.shift() : x.id)); E.d.links.sort((x, y) => ids.indexOf(x.id) - ids.indexOf(y.id)); E.visto.links = ''; mostra(); manda('link', { op: 'ordem', ids });
}
addEventListener('pointerup', soltaLink); addEventListener('pointercancel', soltaLink); cl.addEventListener('keydown', (e) => { const b = e.target.closest('[data-link]'); if (L.org && b && e.key === 'Enter') { e.preventDefault(); fichaLink(E.d.links.find((x) => x.id === b.dataset.link)); } });
