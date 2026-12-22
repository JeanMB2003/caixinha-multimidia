// Monitor do servidor (Proxmox) e Wi-Fi da caixinha. Os dois só aparecem quando a caixinha diz que tem.
const svg = (tag, at = {}, ...f) => { const e = document.createElementNS('http://www.w3.org/2000/svg', tag); for (const k in at) e.setAttribute(k, at[k]); e.append(...f); return e; };
const gbs = (b) => (b / 1073741824).toFixed(1).replace('.', ','), pct = (x) => (x === null || x === undefined ? '—' : Math.round(x) + '%');
const duracao = (s) => { const d = Math.floor(s / 86400), h = Math.floor((s % 86400) / 3600), m = Math.floor((s % 3600) / 60); return d ? `${d} d ${h} h` : h ? `${h} h ${m} min` : `${m} min`; };

// ---- pergunta antes de fazer: devolve a escolha, ou nada se a pessoa desistir. O foco começa em Cancelar
function pergunta(t, texto, opcoes) {
  return new Promise((ok) => {
    const d = el('dialog', { class: 'pergunta', 'aria-label': t }), fim = (v) => { d.close(); d.remove(); ok(v); };
    d.append(el('h2', {}, t), el('span', { class: 'sub' }, texto), el('div', { class: 'linha quebra dir1' }, bt('Cancelar', () => fim()), opcoes.map(([v, l, perigo]) => { const b = bt(l, () => fim(v), null, !perigo); if (perigo) b.classList.add('perigo'); return b; })));
    d.oncancel = (e) => { e.preventDefault(); fim(); }; document.body.append(d); d.showModal(); d.querySelector('button').focus();
  });
}

// ---- Sistema
const ROSTO = { homeassistant: ['home', 'A automação da casa, os comandos de voz e o MQTT param até você ligar de novo.'], frigate: ['cam', 'As câmeras param de gravar e somem daqui.'], 'caixinha-multimidia': ['spk', ''], 'ia-local': ['chip', 'A IA e a busca do assistente de voz param até você ligar de novo.'], 'android-tv': ['tela', 'O Android TV desliga.'], npm: ['no', 'Os endereços externos param de funcionar.'], docker: ['box', 'Os contêineres Docker param.'], searxng: ['search', 'A busca da IA fica sem internet.'] };
let filtroMaq = 'todas', ultimoSis = null;
const FAZENDO = { start: 'Ligando', shutdown: 'Desligando', stop: 'Parando', reboot: 'Reiniciando' };
async function mandaSistema(alvo, acao, nome) { try { await app.cxSistema({ alvo, acao }); recado(FAZENDO[acao] + ' ' + nome); setTimeout(() => sistema.le && sistema.le(), 2500); } catch (e) { recado(erroLimpo(e)); } }
async function agirMaquina(q, acao) {
  const esta = q.esta ? 'É a própria caixinha: ela some daqui ' + (acao === 'reboot' ? 'e volta sozinha em alguns segundos.' : 'e, para ligar de novo, só pelo Proxmox.') : '', d = (ROSTO[q.nome] || [])[1] || 'Os serviços dele param até você ligar de novo.', n = `${q.nome} (${q.id})`;
  const r = acao === 'start' ? await pergunta(`Ligar ${n}?`, 'Volta a funcionar em alguns segundos.', [['start', 'Ligar']]) : acao === 'reboot' ? await pergunta(`Reiniciar ${n}?`, 'Desliga com calma e liga de novo. ' + esta, [['reboot', 'Reiniciar']]) : await pergunta(`Desligar ${n}?`, (esta || d) + ' "Parar na hora" corta a energia sem esperar e pode perder dados.', [['stop', 'Parar na hora', true], ['shutdown', 'Desligar', true]]);
  if (r) mandaSistema(q.id, r, q.nome);
}
async function agirServidor(acao) {
  const r = await pergunta(acao === 'reboot' ? 'Reiniciar o servidor?' : 'Desligar o servidor?', acao === 'reboot' ? 'Tudo desliga e volta em alguns minutos: casa, câmeras, IA e a caixinha.' : 'Tudo desliga: casa, câmeras, IA e a caixinha. Para ligar de novo, só no botão do computador.', [[acao, acao === 'reboot' ? 'Reiniciar tudo' : 'Desligar tudo', true]]);
  if (r) mandaSistema('servidor', r, 'o servidor');
}
function anel(nome, classe) {
  const C = 2 * Math.PI * 50, arco = svg('circle', { cx: 60, cy: 60, r: 50, class: 'arco ' + classe, 'stroke-dasharray': `0 ${C}`, transform: 'rotate(-90 60 60)' }), v = el('strong', {}, '—'), a = el('span', { class: 'sub' }), b = el('span', { class: 'sub' });
  const e = el('div', { class: 'anel' }, el('div', { class: 'roda' }, svg('svg', { viewBox: '0 0 120 120', 'aria-hidden': 'true' }, svg('circle', { cx: 60, cy: 60, r: 50, class: 'trilho' }), arco), el('div', {}, v, el('span', { class: 'sub' }, nome))), a, b);
  e.poe = (x, t1, t2) => { arco.setAttribute('stroke-dasharray', `${(Math.max(0, Math.min(100, x || 0)) / 100) * C} ${C}`); arco.style.visibility = x > 0.5 ? '' : 'hidden'; v.textContent = pct(x); a.textContent = t1; b.textContent = t2; }; return e;
}
function medida(nome, classe) { const b = el('i', { class: classe }), v = el('span', { class: 'sub' }), n = el('span', {}, nome), e = el('div', { class: 'medida' }, n, el('div', { class: 'barrote' }, b), v); e.poe = (p, t, nome2) => { b.style.width = Math.max(0, Math.min(100, p || 0)) + '%'; v.textContent = t; if (nome2) n.textContent = nome2; }; return e; }
// linhas dos últimos 10 minutos, com o nome na ponta e o valor de cada hora ao passar o mouse
const SERIES = [['CPU', 'c-cpu', 1], ['RAM', 'c-ram', 2], ['GPU', 'c-gpu', 3]];
function grafico() {
  const A = 150, D = 46, g = svg('svg', { class: 'grafico', role: 'img', 'aria-label': 'Uso de CPU, RAM e GPU nos últimos 10 minutos' }), dica = el('div', { class: 'dica', hidden: true }), e = el('div', { class: 'grafcx' }, g, dica); let h = [], x = () => 0, y = (v) => 6 + (1 - v / 100) * (A - 12), risca = null;
  const pinta = () => {
    const L = e.clientWidth; if (!L) return; g.setAttribute('viewBox', `0 0 ${L} ${A}`); const t1 = h.length ? h[h.length - 1][0] : 0; x = (t) => 34 + ((t - t1 + 600) / 600) * (L - 34 - D);
    const n = [0, 50, 100].flatMap((v) => { const t = svg('text', { x: 0, y: y(v) + 4 }); t.textContent = v + '%'; return [svg('line', { x1: 34, x2: L - D, y1: y(v), y2: y(v), class: 'grade1' }), t]; }), pontas = [];
    for (const [nome, c, k] of SERIES) {
      const p = h.filter((q) => q[k] !== null && q[k] !== undefined); if (!p.length) continue; const u = p[p.length - 1]; n.push(svg('polyline', { points: p.map((q) => `${x(q[0]).toFixed(1)},${y(q[k]).toFixed(1)}`).join(' '), class: 'traco ' + c }), svg('circle', { cx: x(u[0]), cy: y(u[k]), r: 4, class: 'ponta ' + c })); pontas.push([nome, y(u[k])]);
    }
    pontas.sort((a, b) => a[1] - b[1]); for (let i = 1; i < pontas.length; i++) pontas[i][1] = Math.max(pontas[i][1], pontas[i - 1][1] + 14); const sobra = Math.max(0, (pontas.length ? pontas[pontas.length - 1][1] : 0) - (A - 6)); for (const [nome, py] of pontas) { const t = svg('text', { x: L - D + 9, y: py + 4 - sobra }); t.textContent = nome; n.push(t); }
    risca = svg('line', { y1: 0, y2: A, class: 'risca1', visibility: 'hidden' }); g.replaceChildren(...n, risca);
  };
  const some = () => { dica.hidden = true; if (risca) risca.setAttribute('visibility', 'hidden'); };
  e.onpointermove = (ev) => {
    if (!h.length) return; const px = ev.clientX - e.getBoundingClientRect().left, q = h.reduce((a, b) => (Math.abs(x(b[0]) - px) < Math.abs(x(a[0]) - px) ? b : a)); risca.setAttribute('x1', x(q[0])); risca.setAttribute('x2', x(q[0])); risca.setAttribute('visibility', 'visible');
    dica.hidden = false; dica.replaceChildren(el('strong', {}, hora(new Date(q[0] * 1000))), ...SERIES.filter(([, , k]) => q[k] !== null && q[k] !== undefined).map(([nome, c, k]) => el('span', {}, el('i', { class: 'pinta ' + c }), `${nome} ${pct(q[k])}`))); dica.style.left = Math.max(0, Math.min(e.clientWidth - dica.offsetWidth, x(q[0]) + (x(q[0]) > e.clientWidth / 2 ? -dica.offsetWidth - 10 : 10))) + 'px';
  };
  e.onpointerleave = some; new ResizeObserver(pinta).observe(e); e.poe = (l) => { h = l; const v = !dica.hidden; pinta(); if (v) some(); }; return e;
}
function linhaMaquina(q) {
  const c = el('span', { class: 'sub' }), b = el('i', { class: 'c-ram' }), m = el('span', { class: 'sub' }), acao = (n, l, a, classe = '') => botao(n, `${l} ${q.nome}`, () => agirMaquina(q, a), 'redondo ' + classe);
  const e = el('div', { class: 'maquina' + (q.ligada ? '' : ' parada') }, bola((ROSTO[q.nome] || ['srv'])[0]), el('div', { class: 'cresce' }, el('div', { class: 'linha junta nomem' }, el('strong', {}, q.nome), el('span', { class: 'sub' }, q.id), el('span', { class: 'tag mini' }, q.tipo === 'qemu' ? 'VM' : 'CT'), q.esta ? el('span', { class: 'tag mini aviso' }, 'Caixinha') : null), el('div', { class: 'linha junta usom' }, c, q.ligada ? el('div', { class: 'barrote' }, b) : null, m)),
    q.ligada ? [acao('restart', 'Reiniciar', 'reboot'), acao('energia', 'Desligar', 'shutdown', 'perigo')] : acao('play', 'Ligar', 'start'));
  e.poe = (k) => { c.textContent = k.ligada ? 'CPU ' + pct(k.cpu) : 'Desligada'; b.style.width = (k.max ? (100 * k.mem) / k.max : 0) + '%'; m.textContent = k.ligada ? `${gbs(k.mem)} de ${gbs(k.max)} GB` : gbs(k.max) + ' GB reservados'; }; e.poe(q); return e;
}
function sistema(m) {
  const sub = el('span', { class: 'sub' }, 'Consultando o servidor…'), aviso = el('div', { hidden: true }), cpu = anel('CPU', 'c-cpu'), ram = anel('RAM', 'c-ram'), gpu = anel('GPU', 'c-gpu'), graf = grafico(), vram = medida('Vídeo', 'c-gpu'), vega = medida('Vídeo integrado', 'c-vega'), disco = medida('Disco do sistema', 'c-cpu'), mais = el('div', { class: 'pilha' }), filtros = el('div', { class: 'linha quebra junta' }), lista = el('div', { class: 'pilha maquinas' }), corpo = el('div', { class: 'colunas', hidden: true });
  let linhas = new Map(), chave = '', relogio, topo = [];
  corpo.append(el('div', { class: 'larga' }, cartao(el('div', { class: 'aneis' }, cpu, ram, gpu)), cartao(el('h2', {}, 'Últimos 10 minutos'), graf, el('div', { class: 'linha legenda', 'aria-hidden': 'true' }, SERIES.map(([n, c]) => el('span', { class: 'sub' }, el('i', { class: 'pinta ' + c }), n)))), cartao(el('h2', {}, 'Placas de vídeo e disco'), vram, vega, disco), cartao(el('h2', {}, 'Quem mais usa memória'), mais)),
    el('div', { class: 'larga' }, cartao(el('h2', {}, 'Contêineres e máquinas'), filtros, lista), cartao(el('h2', {}, 'Servidor'), nota('Desligar ou reiniciar para tudo: casa, câmeras, IA e a caixinha.'), el('div', { class: 'meia' }, bt('Reiniciar', () => agirServidor('reboot'), 'restart'), (() => { const b = bt('Desligar', () => agirServidor('shutdown'), 'energia'); b.classList.add('perigo'); return b; })()))));
  m.append(el('div', { class: 'linha quebra' }, el('div', { class: 'cresce' }, el('h1', {}, 'Sistema'), sub)), aviso, corpo);
  const pinta = (d) => {
    corpo.hidden = false; aviso.hidden = true; sub.textContent = `${d.no}${d.versao ? ' · Proxmox ' + d.versao : ''} · ligado há ${duracao(d.ligado)}`;
    cpu.poe(d.cpu, [d.modelo, d.threads && d.threads + ' threads'].filter(Boolean).join(' · '), [d.temp !== null && d.temp !== undefined && d.temp + ' °C', d.carga && 'carga ' + String(d.carga).replace('.', ',')].filter(Boolean).join(' · ')); ram.poe(d.ram.total ? (100 * d.ram.usado) / d.ram.total : 0, `${gbs(d.ram.usado)} de ${gbs(d.ram.total)} GB`, `${gbs(d.ram.total - d.ram.usado)} GB livres`);
    const g = d.gpu; gpu.hidden = !g; if (g) gpu.poe(g.uso, g.nome, [g.temp !== null && Math.round(g.temp) + ' °C', g.watts !== null && Math.round(g.watts) + ' W'].filter(Boolean).join(' · ')); vram.hidden = !(g && g.vram_total); if (!vram.hidden) vram.poe((100 * g.vram) / g.vram_total, `${(g.vram / 1024).toFixed(1).replace('.', ',')} de ${(g.vram_total / 1024).toFixed(1).replace('.', ',')} GB`, 'Memória da ' + g.nome);
    vega.hidden = !d.vega; if (d.vega) vega.poe(d.vega.uso, `${d.vega.uso}% · ${d.vega.vram} MB`); disco.poe(d.disco.total ? (100 * d.disco.usado) / d.disco.total : 0, `${gbs(d.disco.usado)} de ${gbs(d.disco.total)} GB`); graf.poe(d.hist);
    const on = d.maquinas.filter((q) => q.ligada), off = d.maquinas.filter((q) => !q.ligada), l = { todas: [...on, ...off], ligadas: on, desligadas: off }[filtroMaq], k = JSON.stringify([filtroMaq, on.length, off.length, l.map((q) => [q.id, q.nome, q.ligada])]);
    if (k !== chave) { chave = k; filtros.replaceChildren(...[['todas', 'Todas', on.length + off.length], ['ligadas', 'Ligadas', on.length], ['desligadas', 'Desligadas', off.length]].map(([f, t, n]) => pilula(`${t} (${n})`, filtroMaq === f, () => { filtroMaq = f; pinta(d); }))); linhas = new Map(l.map((q) => [q.id, linhaMaquina(q)])); lista.replaceChildren(...(l.length ? linhas.values() : [nota('Nenhuma.')])); } else l.forEach((q) => linhas.get(q.id).poe(q));
    const u = [...on].sort((a, b) => b.mem - a.mem).slice(0, 3); while (topo.length < u.length) topo.push(medida('', 'c-ram')); topo.length = u.length; mais.replaceChildren(...topo); u.forEach((q, i) => topo[i].poe((100 * q.mem) / (d.ram.total || 1), `${gbs(q.mem)} GB · CPU ${pct(q.cpu)}`, q.nome));
  };
  const falhou = (t) => { sub.textContent = corpo.hidden ? 'Sem conexão' : 'Sem resposta · mostrando os últimos números'; aviso.hidden = false; aviso.replaceChildren(cartao(item('srv', t, 'O app tenta de novo sozinho.', bt('Tentar agora', () => le(), 'restart'), bt('Ver Serviços', () => { servico = 'prox'; vai('servicos'); })))); };
  const le = async () => { clearTimeout(relogio); if (!sub.isConnected) return; if (!document.hidden) { try { const d = await app.cxSistema(); if (!sub.isConnected) return; if (d.configurado === false) falhou('A caixinha não tem o Proxmox configurado'); else { ultimoSis = d; pinta(d); } } catch (e) { if (!sub.isConnected) return; falhou(erroLimpo(e)); } } clearTimeout(relogio); relogio = setTimeout(le, 3000); };
  sistema.le = le; if (ultimoSis) pinta(ultimoSis); le();
}

