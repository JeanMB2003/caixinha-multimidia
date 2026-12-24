// Regras do painel Casa: texto do estado, ligar/desligar e busca (as mesmas da caixinha). Sem Electron, dá para testar.
const FORA = new Set(['zone', 'sun', 'conversation', 'tts', 'stt', 'update', 'event', 'todo', 'tag', 'image', 'persistent_notification', 'wake_word', 'assist_satellite', 'ai_task', 'device_tracker', 'person', 'weather', 'calendar', 'notify']);
const ACOES = { scene: 'turn_on', script: 'turn_on', button: 'press', input_button: 'press' };
const LIGAVEIS = new Set(['light', 'switch', 'fan', 'input_boolean', 'automation', 'siren', 'humidifier', 'climate', 'media_player', 'cover', 'lock', 'group', 'valve']);
const ON = new Set(['on', 'playing', 'open', 'unlocked', 'home', 'heat', 'cool', 'auto', 'heat_cool', 'dry', 'fan_only', 'opening']);
const TXT = { on: 'Ligado', off: 'Desligado', playing: 'Tocando', paused: 'Pausado', idle: 'Ocioso', standby: 'Em espera', unavailable: 'Fora do ar', unknown: '—', open: 'Aberto', closed: 'Fechado', opening: 'Abrindo', closing: 'Fechando', locked: 'Trancado', unlocked: 'Destrancado', home: 'Em casa', not_home: 'Fora', buffering: 'Carregando' };
const CLASSE = { door: ['Aberta', 'Fechada'], window: ['Aberta', 'Fechada'], garage_door: ['Aberto', 'Fechado'], opening: ['Aberto', 'Fechado'], motion: ['Movimento', 'Parado'], occupancy: ['Ocupado', 'Livre'], presence: ['Presente', 'Ausente'], smoke: ['Fumaça', 'Normal'], moisture: ['Molhado', 'Seco'], connectivity: ['Conectado', 'Desconectado'], battery: ['Fraca', 'Normal'], problem: ['Problema', 'Normal'] };
const semAcento = (s) => String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
const dom = (id) => id.split('.')[0];
// "Lâmpada" fica Acesa e Ligada; "Spot" fica Aceso e Ligado
const feminino = (nome) => { const p = semAcento(nome).trim().split(/\s+/)[0] || ''; return /^(luz|luzes|tv|iluminacao)$/.test(p) || (/as?$/.test(p) && !/^(sistema|clima|programa|sofa)$/.test(p)); };
const flexiona = (t, nome) => (feminino(nome) ? t.replace(/^(Ligad|Desligad|Aces|Apagad|Abert|Fechad|Trancad|Destrancad|Pausad)o/, '$1a') : t);
// luz é sempre Acesa ou Apagada, e tomada Ligada ou Desligada, como na caixinha
const texto = (id, v, nome = '') => flexiona(cru(id, v), ['light', 'switch'].includes(dom(id)) ? 'luz' : nome);
function cru(id, v) {
  if (!v) return 'Não encontrado';
  const d = dom(id), { s, a } = v;
  if (a.cam && s !== 'unavailable') { const lig = (dp) => a.cam.opcoes.some((o) => o.dp === dp && o.v === true); return lig('159') ? 'Sirene ligada' : lig('105') ? 'Modo privado' : lig('138') ? 'Holofote ligado' : 'Pronta'; }
  if (a.outro && s !== 'unavailable') return a.outro.tipo === 'cor' ? 'Abrir ou fechar' : (a.outro.medidas[0] || ['Sem medida'])[0];
  if (s !== 'unavailable') {
    if (ACOES[d]) return { scene: 'Cena', script: s === 'on' ? 'Rodando' : 'Script', button: 'Botão', input_button: 'Botão' }[d];
    if (d === 'light' && s === 'on') { const p = Math.round((a.brightness || 255) / 2.55); return p < 100 ? `Aceso · ${p}%` : 'Aceso'; }
    if (d === 'light' && s === 'off') return 'Apagado';
    if (s === 'on' && a.consumo) return 'Ligado · ' + a.consumo;
    if (d === 'climate' && a.current_temperature != null) return (s === 'off' ? 'Desligado' : a.temperature != null ? a.temperature + '°' : 'Ligado') + ' · ' + a.current_temperature + '°';
    if (d === 'media_player' && s === 'playing' && a.media_title) return a.media_title;
    if (d === 'binary_sensor' && CLASSE[a.device_class] && (s === 'on' || s === 'off')) return CLASSE[a.device_class][s === 'on' ? 0 : 1];
  }
  if (TXT[s]) return TXT[s];
  if (a.device_class === 'timestamp' || /^\d{4}-\d\d-\d\dT\d\d:\d\d/.test(s)) { const t = new Date(s); if (!isNaN(t)) return t.toDateString() === new Date().toDateString() ? t.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' }) : t.toLocaleString('pt-BR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }); }
  if (a.unit_of_measurement && !isNaN(s)) return Number(s).toLocaleString('pt-BR', { maximumFractionDigits: 1 }) + ' ' + a.unit_of_measurement;
  return s;
}
const ligado = (v) => !!v && ON.has(v.s);
// o que o toque faz: [domínio, serviço] ou null (só mostra)
function toque(id, v) {
  const d = dom(id); if (!v || v.s === 'unavailable' || v.a.outro) return null;
  if (ACOES[d]) return [d, ACOES[d]];
  if (d === 'lock') return ['lock', v.s === 'locked' ? 'unlock' : 'lock'];
  if (d === 'media_player') return ['media_player', v.s === 'off' ? 'turn_on' : 'media_play_pause'];
  if (d === 'cover' || d === 'valve') return [d, 'toggle'];
  if (d === 'climate') return ['climate', v.s === 'off' ? 'turn_on' : 'turn_off'];
  return LIGAVEIS.has(d) ? ['homeassistant', 'toggle'] : null;
}
// o que a luz sabe fazer, e o pedido de brilho, tom (0 quente, 1 frio) ou cor
function luz(id, v) { if (dom(id) !== 'light' || !v || v.s === 'unavailable') return {}; const m = v.a.supported_color_modes || [], a = v.a.min_color_temp_kelvin || 2000, b = v.a.max_color_temp_kelvin || 6500, k = v.a.color_temp_kelvin, c = v.a.rgb_color; return { tom: k ? Math.max(0, Math.min(1, (k - a) / (b - a || 1))) : null, cor: c && ['hs', 'xy', 'rgb', 'rgbw', 'rgbww'].includes(v.a.color_mode) ? '#' + c.slice(0, 3).map((x) => Math.round(x).toString(16).padStart(2, '0')).join('') : '', regula: m.some((x) => !['onoff', 'unknown'].includes(x)), quente: m.includes('color_temp'), colorida: m.some((x) => ['hs', 'rgb', 'xy', 'rgbw', 'rgbww'].includes(x)) }; }
function mudaLuz(v, x) {
  if (x && /^#[0-9a-f]{6}$/i.test(x.cor || '')) return { rgb_color: [1, 3, 5].map((i) => parseInt(x.cor.slice(i, i + 2), 16)) };
  if (x && Number.isFinite(x.tom)) { const a = v.a.min_color_temp_kelvin || 2000, b = v.a.max_color_temp_kelvin || 6500; return { color_temp_kelvin: Math.round(a + (b - a) * Math.max(0, Math.min(1, x.tom))) }; }
  return { brightness_pct: Math.max(1, Math.min(100, Math.round((x && x.pct) || 100))) };
}
const sensivel = (id, v) => dom(id) === 'lock' || (dom(id) === 'cover' && /garage|gate|door/.test((v && v.a.device_class) || '')); // porta e portão pedem confirmação
function pontua(q, nome, id) {
  q = semAcento(q).trim(); if (!q) return 1;
  const n = semAcento(nome), p = n.split(/[\s_-]+/).filter(Boolean), ini = p.map((x) => x[0]).join('');
  if (n.startsWith(q)) return 100;
  if (p.some((x) => x.startsWith(q))) return 80;
  if (ini.startsWith(q.replace(/ /g, ''))) return 70;
  if (q.split(/\s+/).every((t) => p.some((x) => x.startsWith(t)))) return 60;
  return n.includes(q) ? 50 : semAcento(id).includes(q) ? 30 : 0;
}
module.exports = { FORA, semAcento, texto, ligado, toque, sensivel, pontua, dom, ACOES, LIGAVEIS, luz, mudaLuz };
