const ICONES = {
 "copia": "<rect x=\"8.5\" y=\"8.5\" width=\"12\" height=\"12\" rx=\"2.5\"/><path d=\"M15.5 8.5V6A2.500 2.500 0 0 0 13 3.500H6A2.500 2.500 0 0 0 3.500 6v7A2.500 2.500 0 0 0 6 15.500h2.500\"/>",
 "mouse": "<rect x=\"6.5\" y=\"2.5\" width=\"11\" height=\"19\" rx=\"5.5\"/><path d=\"M12 7v3\"/>",
 "tecl": "<rect x=\"2\" y=\"6\" width=\"20\" height=\"13\" rx=\"2.5\"/><path d=\"M6 10v.01M10 10v.01M14 10v.01M18 10v.01M6 13v.01M18 13v.01M9 16h6\"/>",
 "plug": "<path d=\"M9 2.5V8M15 2.5V8M6 8h12v3a6 6 0 0 1-12 0zM12 17v4.5\"/>",
 "bt": "<path d=\"M6.5 7l11 10L12 22V2l5.5 5-11 10\"/>",
 "bulb": "<path d=\"M9 18h6M10 21.5h4M12 2.5a6.5 6.5 0 0 0-4 11.6c.8.7 1 1.4 1 2h6c0-.6.2-1.3 1-2a6.5 6.5 0 0 0-4-11.6z\"/>",
 "pause": "<path d=\"M8 5v14M16 5v14\" stroke-width=\"3.5\"/>",
 "prev": "<path d=\"M19 5L9 12l10 7zM5.5 5v14\"/>",
 "next": "<path d=\"M5 5l10 7-10 7zM18.5 5v14\"/>",
 "pin": "<path d=\"M9 3h6l-1 6 3.5 4h-11L10 9zM12 13v8\"/>",
 "box": "<rect x=\"5\" y=\"5\" width=\"14\" height=\"14\" rx=\"2\"/>",
 "search": "<circle cx=\"10.5\" cy=\"10.5\" r=\"6.5\"/><path d=\"M15.5 15.5L21 21\"/>",
 "link": "<path d=\"M10 14a4 4 0 0 0 6 .4l3-3a4 4 0 0 0-5.7-5.7L12 7M14 10a4 4 0 0 0-6-.4l-3 3a4 4 0 0 0 5.7 5.7L12 17\"/>",
 "lock": "<rect x=\"5\" y=\"11\" width=\"14\" height=\"10\" rx=\"2\"/><path d=\"M8 11V7.5a4 4 0 0 1 8 0V11\"/>",
 "door": "<path d=\"M5 21V4a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v17M2.5 21h19M15 12v.01\"/>",
 "sun": "<circle cx=\"12\" cy=\"12\" r=\"4\"/><path d=\"M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M5 5l1.8 1.8M17.2 17.2L19 19M5 19l1.8-1.8M17.2 6.8L19 5\"/>",
 "mic": "<rect x=\"9\" y=\"2.5\" width=\"6\" height=\"11\" rx=\"3\"/><path d=\"M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5v4\"/>",
 "chip": "<rect x=\"6\" y=\"6\" width=\"12\" height=\"12\" rx=\"2\"/><path d=\"M10 2.5V6M14 2.5V6M10 18v3.5M14 18v3.5M2.5 10H6M2.5 14H6M18 10h3.5M18 14h3.5\"/>",
 "nota": "<circle cx=\"7\" cy=\"18\" r=\"3\"/><circle cx=\"18\" cy=\"16\" r=\"3\"/><path d=\"M10 18V5.5L21 3.5V16\"/>",
 "yt": "<rect x=\"2.5\" y=\"5\" width=\"19\" height=\"14\" rx=\"4\"/><path d=\"M10 9l5 3-5 3z\" fill=\"currentColor\"/>",
 "deck": "<rect x=\"3\" y=\"3\" width=\"7.5\" height=\"7.5\" rx=\"2\"/><rect x=\"13.500\" y=\"3\" width=\"7.500\" height=\"7.500\" rx=\"2\"/><rect x=\"3\" y=\"13.500\" width=\"7.500\" height=\"7.500\" rx=\"2\"/><rect x=\"13.500\" y=\"13.500\" width=\"7.500\" height=\"7.500\" rx=\"2\"/>",
 "resumo": "<rect x=\"5\" y=\"2.5\" width=\"14\" height=\"19\" rx=\"2.5\"/><path d=\"M8.5 7h7M8.5 11h7M8.5 15h4\"/>",
 "star": "<path d=\"M12 3.5l2.6 5.4 5.9.8-4.3 4.1 1 5.9-5.2-2.8-5.2 2.8 1-5.9L3.500 9.700l5.900-.8z\"/>",
 "snow": "<path d=\"M12 2.500v19M3.800 7.250l16.400 9.500M20.200 7.250L3.800 16.750M9.500 4.500L12 7l2.500-2.500M9.500 19.500L12 17l2.500 2.500\"/>",
 "fan": "<circle cx=\"12\" cy=\"12\" r=\"1.800\"/><path d=\"M12 10.200c-2.500-2-2.500-7 .5-7s4 4 1 7.300M13.600 13c3-.9 7.200 1.600 5.700 4.200s-5.500 1.400-6.700-2.700M10.400 13c-.6 3.200-4.900 5.500-6.400 2.900s1.600-5.200 5.900-4.200\"/>",
 "term": "<path d=\"M9.500 14V5a2.500 2.500 0 0 1 5 0v9a4.500 4.500 0 1 1-5 0z\"/><path d=\"M12 9v8\"/>",
 "gara": "<path d=\"M3 20V9l9-5 9 5v11M7 20v-8h10v8M7 15h10\"/>",
 "gota": "<path d=\"M12 3.500s6 6.200 6 10.700a6 6 0 0 1-12 0c0-4.500 6-10.700 6-10.700z\"/>",
 "down": "<path d=\"M5 9l7 7 7-7\"/>",
 "home": "<path d=\"M3 11l9-8 9 8v9a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1z\"/>",
 "cam": "<rect x=\"2\" y=\"6\" width=\"14\" height=\"12\" rx=\"2.5\"/><path d=\"M16 10.5l6-3.5v10l-6-3.5z\"/>",
 "bell": "<path d=\"M6 9a6 6 0 0 1 12 0c0 6 2.5 7.5 2.5 7.5h-17S6 15 6 9M10 20.5a2.2 2.2 0 0 0 4 0\"/>",
 "gear": "<circle cx=\"12\" cy=\"12\" r=\"6\"/><circle cx=\"12\" cy=\"12\" r=\"2\"/><path d=\"M12 2.5V6M12 18v3.5M2.5 12H6M18 12h3.5M5.3 5.3l2.5 2.5M16.2 16.2l2.5 2.5M5.3 18.7l2.5-2.5M16.2 7.800l2.5-2.500\"/>",
 "vol": "<path d=\"M4 9.5v5h3.5L13 19V5L7.5 9.5zM16.5 9a4.5 4.5 0 0 1 0 6M19 6.5a8 8 0 0 1 0 11\"/>",
 "mute": "<path d=\"M4 9.5v5h3.5L13 19V5L7.5 9.5zM17 9.5l5 5M22 9.5l-5 5\"/>",
 "play": "<path d=\"M7 4.5l12.5 7.5L7 19.5z\" fill=\"currentColor\"/>",
 "pip": "<rect x=\"2\" y=\"4\" width=\"20\" height=\"16\" rx=\"2.5\"/><rect x=\"12\" y=\"11.5\" width=\"7.5\" height=\"5.5\" rx=\"1\" fill=\"currentColor\"/>",
 "full": "<path d=\"M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5\"/>",
 "win": "<path d=\"M14 4h6v6M20 4l-8 8M10 4H5a1 1 0 0 0-1 1v14a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-5\"/>",
 "x": "<path d=\"M5.5 5.5l13 13M18.5 5.5l-13 13\"/>",
 "left": "<path d=\"M15 5l-7 7 7 7\"/>",
 "up": "<path d=\"M5 15l7-7 7 7\"/>",
 "chev": "<path d=\"M9 5l7 7-7 7\"/>",
 "photo": "<rect x=\"3\" y=\"4\" width=\"18\" height=\"16\" rx=\"2.5\"/><circle cx=\"8.5\" cy=\"9.5\" r=\"1.6\"/><path d=\"M4 18l5.5-5 3.5 3 3-2.5 4.5 4\"/>",
 "snooze": "<circle cx=\"12\" cy=\"13\" r=\"8\"/><path d=\"M12 8.5V13l3 2M4 5l3-2.5M20 5l-3-2.5\"/>",
 "restart": "<path d=\"M20 12a8 8 0 1 1-2.5-5.8M20 3v4.5h-4.5\"/>",
 "user": "<circle cx=\"12\" cy=\"7.5\" r=\"4\"/><path d=\"M4 21c0-4.5 3.5-7 8-7s8 2.5 8 7\"/>",
 "car": "<path d=\"M4 16v-4l2-5.5h12l2 5.5v4zM4 12h16M7 16v2.5M17 16v2.5\"/>",
 "moto": "<circle cx=\"5.5\" cy=\"16\" r=\"3.5\"/><circle cx=\"18.5\" cy=\"16\" r=\"3.5\"/><path d=\"M5.5 16l4-6h5l4 6M9 16h6M14.5 10L13 6h3\"/>",
 "pata": "<ellipse cx=\"12\" cy=\"16\" rx=\"4.5\" ry=\"3.8\"/><path d=\"M5 11v.01M9.5 6.5v.01M14.5 6.5v.01M19 11v.01\" stroke-width=\"3.6\"/>",
 "check": "<path d=\"M4.5 12.5l5 5 10-11\"/>",
 "srv": "<rect x=\"3\" y=\"3.5\" width=\"18\" height=\"7\" rx=\"1.5\"/><rect x=\"3\" y=\"13.5\" width=\"18\" height=\"7\" rx=\"1.5\"/><path d=\"M7 7v.01M7 17v.01\"/>",
 "plus": "<path d=\"M12 5v14M5 12h14\"/>",
 "tela": "<rect x=\"2\" y=\"6\" width=\"20\" height=\"12\" rx=\"2\"/>",
 "spk": "<rect x=\"5\" y=\"2\" width=\"14\" height=\"20\" rx=\"3\"/><circle cx=\"12\" cy=\"15\" r=\"3.6\"/><path d=\"M12 6.5v.01\"/>"
};
const ICONE_OBJETO = { person: 'user', car: 'car', motorcycle: 'moto', bicycle: 'moto', dog: 'pata', cat: 'pata' };
const NOMES = { person: 'Pessoa', car: 'Carro', motorcycle: 'Moto', bicycle: 'Bicicleta', dog: 'Cachorro', cat: 'Gato' };
const nomeObjeto = (l) => NOMES[l] || (l ? l[0].toUpperCase() + l.slice(1).replace(/_/g, ' ') : 'Movimento');
const segundos = (s) => s.toFixed(1).replace('.', ',') + ' s';
// Os mesmos ícones da caixinha (Material Icons). O nome vai em data-i para não virar texto do botão; sem equivalente, fica o desenho antigo.
const MI = { lugar: 'place', som: 'volume_up', holofote: 'flashlight_on', sirene: 'campaign', olhofora: 'visibility_off', menos: 'remove', volta: 'arrow_back', cor: 'palette', letra: 'text_fields', colar: 'content_paste', lixo: 'delete', monitor: 'monitor_heart', energia: 'power_settings_new', cam: 'videocam', home: 'home', spk: 'speaker', bulb: 'lightbulb', plug: 'power', bt: 'bluetooth', pause: 'pause', prev: 'skip_previous', next: 'skip_next', pin: 'push_pin', search: 'search', link: 'link', lock: 'lock', door: 'meeting_room', sun: 'light_mode', mic: 'mic', chip: 'memory', nota: 'music_note', yt: 'smart_display', deck: 'view_module', resumo: 'smartphone', star: 'star', snow: 'ac_unit', term: 'thermostat', gara: 'garage', gota: 'water_drop', down: 'expand_more', bell: 'notifications', gear: 'settings', vol: 'volume_up', mute: 'volume_off', play: 'play_arrow', pip: 'picture_in_picture_alt', encaixa: 'input', full: 'fullscreen', win: 'open_in_new', x: 'close', left: 'chevron_left', up: 'expand_less', chev: 'chevron_right', photo: 'photo_camera', snooze: 'alarm', restart: 'refresh', user: 'person', car: 'directions_car', moto: 'two_wheeler', pata: 'pets', check: 'check', srv: 'dns', plus: 'add', menos: 'remove', tela: 'crop_landscape', copia: 'content_copy', mouse: 'mouse', tecl: 'keyboard',
  painel: 'dashboard', pasta: 'folder', ext: 'extension', onda: 'graphic_eq', pc: 'computer', voz: 'record_voice_over', pensa: 'psychology', balao: 'chat_bubble', ouvido: 'hearing', tecla: 'toggle_on', cortina: 'blinds', medidor: 'speed', acha: 'find_replace', semfio: 'wifi_off', semcontato: 'sync_problem', alerta: 'error_outline', ampulheta: 'hourglass_empty', trocaap: 'swap_horiz', ajusta: 'tune', etiqueta: 'label', desfaz: 'undo', dedo: 'touch_app', seta: 'arrow_forward', nada: 'search_off', mira: 'my_location', listamais: 'playlist_add', escudo: 'shield', wifi: 'wifi', cast: 'cast', papel: 'wallpaper', lua: 'dark_mode', baixa: 'download', olho: 'visibility', rec: 'fiber_manual_record', para: 'stop', cabo: 'settings_ethernet', nao: 'do_not_disturb_on', info: 'info', arq: 'insert_drive_file', edita: 'edit', dia: 'event', apps: 'apps', no: 'hub', imagem: 'image', filme: 'movie', doc: 'description', zipado: 'folder_zip', disco: 'storage', troca: 'swap_vert', terminal: 'terminal', relog: 'timer', chaves: 'vpn_key', pastarede: 'folder_shared', grade: 'grid_view', linhas: 'view_list', novapasta: 'create_new_folder' };
const COR = { medidor: '#5F6B8A', cortina: '#6a5ae0', disco: '#5a4bc0', troca: '#2f88d8', terminal: '#5f6b8a', relog: '#0f7f8c', chaves: '#13966a', cor: '#D4537E', letra: '#378ADD', monitor: '#0f7f8c', painel: '#2f6fe4', home: '#13a37a', cam: '#534AB7', spk: '#7F77DD', bulb: '#BA7517', bt: '#2f6fe4', link: '#378ADD', pasta: '#BA7517', chip: '#D4537E', bell: '#D85A30', srv: '#5F5E5A', ext: '#D4537E', gear: '#5b6b8c', pip: '#2f6fe4', user: '#534AB7', onda: '#D4537E', voz: '#D4537E', pensa: '#7F77DD', balao: '#534AB7', ouvido: '#1e88e5', mic: '#1d9e75', lock: '#0F6E56', escudo: '#0F6E56', wifi: '#1d9e75', tecl: '#7F77DD', mouse: '#185FA5', cast: '#BA7517', papel: '#D4537E', lua: '#534AB7', sun: '#639922', info: '#185FA5', nota: '#7F77DD', car: '#534AB7', moto: '#534AB7', pata: '#534AB7', snooze: '#3949ab', restart: '#378ADD', baixa: '#1e88e5', apps: '#378ADD', yt: '#e62117', search: '#BA7517', nao: '#534AB7', door: '#993C1D', snow: '#1e88e5', fan: '#1d9e75', plug: '#639922', gara: '#993C1D', vol: '#7F77DD', term: '#D85A30', gota: '#1e88e5', star: '#BA7517', photo: '#534AB7', no: '#1d9e75' };
function icone(n, t = 20) {
  if (MI[n]) { const i = document.createElement('i'); i.className = 'mi'; i.dataset.i = MI[n]; i.setAttribute('aria-hidden', 'true'); i.style.fontSize = Math.round(t * 1.15) + 'px'; return i; }
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  for (const [k, v] of Object.entries({ width: t, height: t, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', 'stroke-width': 1.8, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'aria-hidden': 'true' })) s.setAttribute(k, v);
  s.innerHTML = ICONES[n] || ''; return s;
}
// ícone dentro da bola colorida, como nos Ajustes da caixinha
function bola(n, classe = '', cor = COR[n]) { const b = el('span', { class: 'bola ' + classe }, icone(n)); if (cor && !/forte|cinza/.test(classe)) { b.style.background = cor; b.style.color = '#fff'; } return b; }
// el('div', { class: 'x', onclick: f }, filho, 'texto'): texto entra como texto, nunca como HTML
function el(tag, at = {}, ...filhos) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(at)) { if (v === undefined || v === null) continue; if (k.startsWith('on') || typeof v === 'boolean') e[k] = v; else e.setAttribute(k, v); }
  e.append(...filhos.flat(Infinity).filter((x) => x !== null && x !== undefined && x !== false)); return e;
}
const botao = (n, rotulo, f, classe = 'redondo') => el('button', { type: 'button', class: classe, 'aria-label': rotulo, title: rotulo, onclick: f }, icone(n));
const seletor = (ligado, rotulo, f) => el('button', { type: 'button', class: 'chave', role: 'switch', 'aria-checked': String(!!ligado), 'aria-label': rotulo, onclick: f }, el('span'));
