// Os controles de uma câmera da casa: girar, posições, holofote, sirene e o resto. Sem imagem: ela fica em Câmeras.
// Os nomes são os da tela da caixinha. Opção nova do motor aparece sozinha em "Mais opções"
const CAM_BOTOES = { 138: ['holofote', 'Holofote'], 159: ['sirene', 'Sirene'], 105: ['olhofora', 'Modo privado'] };
const CAM_GRUPOS = [['Imagem', 'imagem', '#3b86dc', ['124', '103', '104', '188']], ['Alertas', 'bell', '#c98a0c', ['134', '106', '139', '161']], ['Volume da sirene', 'som', '#149a72', ['160']]];
const CAM_NOMES = { 124: ['De noite', '', { auto: 'Automático', ir_mode: 'Preto e branco', color_mode: 'Em cores' }], 103: ['Virar a imagem', 'Para câmera de cabeça para baixo'], 104: ['Data e hora na imagem'], 188: ['Se a imagem piscar com a luz acesa', '', { 0: 'Não mexer', 1: 'Ajuste 1', 2: 'Ajuste 2' }], 134: ['Perceber movimento'], 106: ['Sensibilidade'], 139: ['Perceber som'], 161: ['Seguir quem passa', 'A câmera gira sozinha'], 160: ['Volume da sirene'] };
// o que cada grupo mostra na linha, sem abrir
const CAM_RESUMO = { 124: (v) => 'Noite: ' + v.toLowerCase(), 103: (v) => v && 'Virada', 134: (v) => v && 'Movimento', 139: (v) => v && 'Som', 161: (v) => v && 'Seguir quem passa', 160: (v) => v + '%' };
// o que faz barulho, some com a imagem ou deixa a casa sem vigia só vale no segundo toque
const camPergunta = (dp, v) => (v ? { 159: 'Vai fazer barulho alto', 105: 'A imagem some, nas gravações também' }[dp] : { 134: 'Ela para de perceber movimento', 139: 'Ela para de perceber som' }[dp]) || '';
const SEGURA = 700, VOLTA = 4000; // ms: de quanto em quanto renova o giro; quanto esperar a câmera confirmar

// segurar gira; soltar para. O pedido é renovado, e sem ele a caixinha para a câmera sozinha
function giroCam(pede) {
  let solta1 = null; const seta = (lado, ic, nome) => {
  const b = botao(ic, 'Girar para ' + nome, null), para = () => { if (!solta1) return; clearInterval(solta1); solta1 = null; b.classList.remove('on'); pede({ gira: '' }).catch(() => {}); };
  const vai = () => { if (solta1) return; const um = () => pede({ gira: lado }).catch((e) => { para(); falha(e); }); b.classList.add('on'); solta1 = setInterval(() => (b.isConnected && !document.hidden ? um() : para()), SEGURA); um(); };
  b.onpointerdown = (e) => { if (e.button) return; b.setPointerCapture(e.pointerId); vai(); }; b.onpointerup = b.onpointercancel = b.onlostpointercapture = b.onblur = para;
  b.onkeydown = (e) => { if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); if (!e.repeat) vai(); } }; b.onkeyup = para; return b;
};
  return el('div', { class: 'giro', role: 'group', 'aria-label': 'Girar: segure uma seta' }, seta('1', 'up', 'cima'), seta('7', 'left', 'a esquerda'), seta('3', 'chev', 'a direita'), seta('5', 'down', 'baixo'), icone('cam', 22));
}
// aoMudar(): o título, o texto embaixo dele ou a página mudou. d.sobe() volta uma página e diz se havia de onde voltar
// ops.editar(posição): na janela, com a caixinha que sabe arrumar posições
function corpoCamera(id, aoMudar, ops) {
  const d = el('div', { class: 'pilha corpoap corpocam' }), meus = new Map(); let certo = '', relogio, desenho = '', segue = [], mexeu = 0, editando1 = false, pagina = '';
  const cam = () => (Casa.itens.get(id) || {}).cam, pede = (x) => app.casaCamera(id, x), valor = (o) => (meus.has(o.dp) ? meus.get(o.dp) : o.v);
  const manda = (dp, v) => {
    if (camPergunta(dp, v) && certo !== dp) { certo = dp; clearTimeout(relogio); relogio = setTimeout(() => { certo = ''; pinta(); }, 4000); return pinta(); }
    certo = ''; meus.set(dp, v); pinta(); const volta = (e) => { if (meus.get(dp) !== v) return; meus.delete(dp); pinta(); if (e) falha(e); };
    pede({ dp, v }).then(() => setTimeout(() => { const c = cam(), o = c && c.opcoes.find((x) => x.dp === dp); volta(o && o.v !== v && meus.get(dp) === v ? new Error('A câmera não confirmou') : null); }, VOLTA), volta);
  };
  const quadroC = (o) => { const [ic, nome] = CAM_BOTOES[o.dp], s = el('span', { class: 'est' }), b = el('button', { type: 'button', class: 'bolac', 'data-dp': o.dp, onclick: () => manda(o.dp, !valor(atual(o.dp))) }, el('span', { class: 'disco' }, icone(ic, 27)), el('strong', {}, nome), s);
    segue.push(() => { const v = !!valor(atual(o.dp)); b.classList.toggle('espera', certo === o.dp); b.setAttribute('aria-pressed', String(v)); s.textContent = certo === o.dp ? 'Toque de novo' : (v ? 'Ligad' : 'Desligad') + (o.dp === '159' ? 'a' : 'o'); }); return b; };
  const atual = (dp) => ((cam() || {}).opcoes || []).find((o) => o.dp === dp) || { dp };
  const linha = (o) => {
    const [nome, sub, ops] = CAM_NOMES[o.dp] || [o.nome, o.aviso || ''];
    if (o.k === 'nivel') { const b = barraCheia('spk', nome, (v) => { mexeu = Date.now(); clearTimeout(b.t); b.t = setTimeout(() => manda(o.dp, v), 250); }, { min: 1 }); segue.push(() => { if (Date.now() - mexeu > 2500) b.poe(valor(atual(o.dp))); }); return b; }
    if (o.k === 'escolhe') { const cx = el('div', { class: 'pilha junta', 'data-dp': o.dp }); segue.push(() => cx.replaceChildren(el('span', {}, nome), segm(o.opcoes.map(([k, t]) => [k, null, (ops && ops[k]) || t]), valor(atual(o.dp)), (k) => manda(o.dp, k)))); return cx; }
    const t = el('span', { class: 'sub' }), ch = seletor(false, nome, () => manda(o.dp, !valor(atual(o.dp))));
    segue.push(() => { const v = !!valor(atual(o.dp)); ch.setAttribute('aria-checked', String(v)); t.textContent = certo === o.dp ? camPergunta(o.dp, !v) + '. Toque de novo' : sub || (v ? 'Ligado' : 'Desligado'); }); return el('div', { class: 'linha', 'data-dp': o.dp }, el('div', { class: 'cresce' }, el('strong', {}, nome), t), ch);
  };
  const lugar = (p) => el('div', { class: 'quadrinho' }, el('button', { type: 'button', class: 'aparelho', onclick: () => (editando1 ? ops.editar(p.id) : pede({ posicao: p.id }).then(() => recado('Indo para ' + p.nome), falha)) }, el('span', { class: 'ic' }, icone('lugar')), el('span', { class: 'nm' }, el('strong', {}, p.nome)), editando1 ? icone('edita', 18) : null));
  const grupo = ([nome, ic, cor, l]) => { const s = el('span', { class: 'sub' }), b = el('button', { type: 'button', class: 'serv', onclick: () => abre(nome) }, bola(ic, '', cor), el('span', { class: 'cresce' }, el('strong', {}, nome), s), icone('chev'));
    segue.push(() => { const r = l.map((o) => { const x = atual(o.dp), v = valor(x), ops = (CAM_NOMES[o.dp] || [])[2], t = x.k === 'escolhe' ? (ops && ops[v]) || ((x.opcoes || []).find((y) => y[0] === v) || [])[1] || '' : v; return CAM_RESUMO[o.dp] ? CAM_RESUMO[o.dp](t) : ''; }).filter(Boolean); s.textContent = r.join(', ') || (l.some((o) => o.k === 'liga') ? 'Tudo desligado' : 'Toque para ver'); }); return b; };
  const abre = (p) => { pagina = p; certo = ''; desenho = ''; pinta(); const m = d.closest('.meio,dialog'); if (m) m.scrollTop = 0; };
  const monta = (c) => {
    segue = []; const o = (dp) => c.opcoes.find((x) => x.dp === dp), botoes = ['138', '159', '105'].map(o).filter(Boolean), postas = new Set([...Object.keys(CAM_BOTOES), ...CAM_GRUPOS.flatMap((g) => g[3])]);
    const grupos = [...CAM_GRUPOS.map(([n, ic, cor, l]) => [n, ic, cor, l.map(o).filter(Boolean)]), ['Mais opções', 'gear', '#5F6B8A', c.opcoes.filter((x) => !postas.has(x.dp))]].filter((g) => g[3].length), aberto = grupos.find((g) => g[0] === pagina);
    if (!c.ligado) return [nota(c.fora ? 'A câmera está fora do ar.' : 'Acordando a câmera…')];
    if (aberto) return [el('div', { class: 'cartao' }, aberto[3].map(linha))];
    const aviso = el('div', { class: 'avisoc', role: 'status' }); segue.push(() => { aviso.hidden = !CAM_BOTOES[certo]; aviso.textContent = certo ? camPergunta(certo, true) + '. Toque de novo para ligar' : ''; });
    return [c.gira || botoes.length ? el('div', { class: 'camtopo' }, c.gira ? giroCam(pede) : null, el('div', { class: 'trio' }, botoes.map(quadroC))) : null, aviso,
      ops && c.gira ? el('div', { class: 'linha irp' }, el('h3', { class: 'cresce' }, 'Ir para'), c.posicoes.length ? bt(editando1 ? 'Pronto' : 'Editar', () => { editando1 = !editando1; desenho = ''; pinta(); }, null, editando1) : null, bt('Nova', () => ops.editar(''), 'plus')) : c.posicoes.length ? el('h3', {}, 'Ir para') : null, c.posicoes.length ? el('div', { class: 'gq dupla' }, c.posicoes.map(lugar)) : null, grupos.length ? el('div', { class: 'cartao grupos' }, grupos.map(grupo)) : null].filter(Boolean);
  };
  const pinta = () => {
    const i = Casa.itens.get(id), c = i && i.cam; if (!c) return d.replaceChildren(nota('Esta câmera saiu da casa.')); if (!c.ligado) pagina = '';
    const novo = JSON.stringify([pagina, c.ligado, c.fora, c.gira, c.posicoes, c.opcoes.map((o) => o.dp)]); if (novo !== desenho) { desenho = novo; d.replaceChildren(...monta(c)); } for (const f of segue) f();
    d.titulo = pagina || i.nome; d.sub = pagina ? i.nome : i.texto + (i.area ? ' · ' + i.area : ''); d.dentro = !!pagina; if (aoMudar) aoMudar(d);
  };
  d.sobe = () => { if (!pagina) return false; abre(''); return true; };
  let olhou = 0; const olha = () => { if (document.hidden || Date.now() - olhou < 25000) return; olhou = Date.now(); pede({ olha: true }).catch(() => {}); }; // ela só fica acordada enquanto alguém olha
  const vivo = setInterval(() => { if (!d.isConnected) return clearInterval(vivo); if (!(Casa.quadros.get(id) || new Set()).has(pinta)) Casa.liga(id, pinta); olha(); }, 1000);
  Casa.liga(id, pinta); olha(); return d;
}
