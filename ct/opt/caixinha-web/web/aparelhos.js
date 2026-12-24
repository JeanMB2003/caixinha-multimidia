'use strict';
// Os aparelhos da Casa: avisos, ajustes, adicionar, substituir, tirar e as posicoes da camera. As regras ficam no servidor (caixinha-bt/aparelhos_pc.py).
// Uma janela com uma pagina por vez, na mesma ordem e com as mesmas palavras do app do Windows. PAG[nome] = { chave(dados), faz(dados) }: so redesenha quando a chave muda.
const Ap = (() => {
  const TIPOS = { int: ['Interruptor', 'lightbulb', '#3b86dc', 'É um interruptor'], lam: ['Lâmpada', 'lightbulb', '#c98a0c', 'É uma lâmpada'], tom: ['Tomada', 'power', '#149a72', 'É uma tomada'], cor: ['Cortina', 'blinds', '#6a5ae0', 'É uma cortina'], cam: ['Câmera', 'videocam', '#534AB7', 'É uma câmera'], out: ['Outro', 'speed', '#5F6B8A', 'É outro tipo de aparelho'] };
  const COMODOS = ['Sala', 'Cozinha', 'Quarto', 'Banheiro', 'Garagem', 'Quintal', 'Lavanderia'], CINZA = '#5F6B8A', ROXO = '#6a5ae0', VERDE = '#2FA866';
  let dados = null, indo = false, pilha = [], pg = null, chaveAgora = '', cadastrando = false, vezJan = 0, sai = null;
  const novos = new Set();

  // ---- pecas
  const el = (t, a = {}, ...f) => { const e = document.createElement(t); for (const [k, v] of Object.entries(a)) { if (v === null || v === undefined || v === false) continue; if (k.startsWith('on')) e[k] = v; else if (k === 'class') e.className = v; else if (k === 'style') e.style.cssText = v; else e.setAttribute(k, v === true ? '' : v); } e.append(...f.flat(9).filter((x) => x !== null && x !== undefined && x !== false)); return e; };
  const ico = (n) => el('i', { 'aria-hidden': 'true' }, n), duas = (a, b) => el('span', {}, el('b', {}, a), b ? el('small', {}, b) : null), bola = (g, cor) => el('span', { class: 'bola', style: `background:${cor}` }, ico(g));
  const bt = (t, f, forte, g) => el('button', { type: 'button', class: 'largo' + (forte ? ' forte' : ''), onclick: f }, g ? ico(g) : null, t);
  // so vale de novo depois da resposta
  const acao = (t, f, forte = true) => { const b = bt(t, async () => { b.disabled = true; try { await f(); } finally { if (b.isConnected) b.disabled = false; } }, forte); return b; };
  const lin = (g, cor, a, b, f, ...r) => el(f ? 'button' : 'div', { ...(f ? { type: 'button', onclick: f } : {}), class: 'it' }, bola(g, cor), duas(a, b), r, f && !r.length ? ico('chevron_right') : null);
  const liga = (g, cor, a, b, on, f) => { const x = lin(g, cor, a, b, f, el('span', { class: 'chave' + (on ? ' on' : '') })); x.setAttribute('role', 'switch'); x.setAttribute('aria-checked', String(!!on)); return x; };
  const marca = (l, on, f, um) => { const x = lin(l[0], l[1], l[2], l[3], f, el('span', { class: 'marcap' + (um ? ' um' : '') + (on ? ' on' : '') }, ico('check'))); x.setAttribute('aria-pressed', String(!!on)); return x; };
  const grupo = (t, ...l) => { const x = l.flat(9).filter(Boolean); return x.length ? [t ? el('h3', {}, t) : null, el('div', { class: 'gcam' }, x)] : null; };
  const passos = (n, de) => el('div', { class: 'passosap', 'aria-hidden': 'true' }, Array.from({ length: de }, (_, i) => el('u', { class: i < n ? 'on' : '' }))), nota = (t) => el('p', { class: 'notap' }, t);
  const vazio = (g, cor, a, b) => el('div', { class: 'vaziop' }, bola(g, cor), el('b', {}, a), b ? el('p', {}, b) : null), recado = (g, a, b, k = '') => el('div', { class: 'avisop ' + k, role: 'status' }, ico(g), duas(a, b));
  const campo = (rot, o, k, dica = '', { max = 40, foco, enter } = {}) => { const i = el('input', { type: 'text', 'aria-label': rot, placeholder: dica, maxlength: max, autocomplete: 'off', autocapitalize: k === 'cod' ? 'off' : null, spellcheck: 'false', 'data-foco': foco }); i.value = o[k] || ''; i.oninput = () => { o[k] = i.value; if (o.mudou) o.mudou(); }; i.onkeydown = (e) => { if (e.key === 'Enter' && enter) { e.preventDefault(); enter(); } }; return el('label', { class: 'campop' }, el('span', {}, rot), i); };
  const ficha = (t, on, f, n) => el('button', { type: 'button', class: 'ficha' + (on ? ' on' : ''), 'aria-pressed': String(!!on), 'aria-label': n, onclick: f }, t), trio = (l) => el('div', { class: 'triop' }, l.map(([v, n]) => el('div', {}, el('b', {}, v), el('small', {}, n))));

  // ---- o que se sabe de cada aparelho
  const lista = () => (dados && dados.aparelhos) || [], doRef = (r) => lista().find((a) => a.ref === r), cad = () => (dados && dados.cadastro) || {}, vivo = () => !!dados && dados.ok;
  const tipo = (t) => TIPOS[t] || TIPOS.out, teclas = (a) => a.teclas || [], varias = (a) => ['int', 'tom', 'out'].includes(a.tipo) && teclas(a).length > 1, semNome = (a) => teclas(a).filter((t) => t.sem_nome && t.uso !== 'nao');
  const nomeDe = (a) => (varias(a) ? a.nome : (teclas(a)[0] || {}).nome || a.nome) || 'Aparelho', noLugar = (r) => 'No lugar de: ' + (doRef(r) ? nomeDe(doRef(r)) : 'aparelho');
  const comodos = () => [...new Set([...((dados && dados.comodos) || []), ...COMODOS])].sort((a, b) => a.localeCompare(b, 'pt-BR'));
  // o codigo de cada quadro da Casa: luz:<id>, cam:<ref> e ap:<ref> (cortina e medidor), os mesmos do Meu deck
  const quadros = (a) => (a.tipo === 'cam' ? ['cam:' + a.ref] : a.tipo === 'cor' ? ['ap:' + a.ref] : teclas(a).some((t) => t.id) ? teclas(a).filter((t) => t.id && t.uso !== 'nao').map((t) => 'luz:' + t.id) : ['ap:' + a.ref]);
  const deQuadro = (id) => { const [k, x] = [id.slice(0, id.indexOf(':')), id.slice(id.indexOf(':') + 1)]; for (const a of lista()) { if (k !== 'luz') { if (a.ref === x) return { a, t: null }; } else { const t = teclas(a).find((y) => y.id === x); if (t) return { a, t }; } } return null; };
  const noDeck = (id) => !!E.d && listaDeck().includes(id), poeDeck = (ids, por) => { const l = listaDeck().filter((x) => !ids.includes(x)), t = por ? [...l, ...ids] : l; E.d.deck = t; casa(); return manda('deck', { itens: t }); };
  const deckLin = (ids, a = 'No Meu deck', b = '') => { const on = ids.every(noDeck); return liga('push_pin', '#c98a0c', a, b, on, () => { poeDeck(ids, !on); pinta(); }); };

  // ---- conversa: espera o servidor contar que mudou, so com a Casa a vista ou a janela aberta. No cadastro continua mesmo com a pagina atras de outra: sem noticia ele e cancelado
  const olhando = () => E.dentro && (cadastrando || !document.hidden && (PAGS[pagina] === 'casa' || !!pilha.length));
  async function ouve() {
    if (indo) return; indo = true;
    try { while (olhando()) { const t = Date.now(); try { recebe(await api(`aparelhos?espera=${dados ? 18 : 0}&v=${dados ? dados.v : ''}`)); } catch { await new Promise((r) => setTimeout(r, 4000)); } const falta = 500 - (Date.now() - t); if (falta > 0) await new Promise((r) => setTimeout(r, falta)); } } finally { indo = false; }
  }
  setInterval(() => { if (olhando()) ouve(); }, 700);
  const le1 = () => api('aparelhos').then(recebe, () => {});
  function recebe(d) { dados = d; faixa(); if (K.dedo) { K.depois = true; return; } novidade(); if ($('#dmais')) mais(); }
  async function pede(d) { try { const r = await api2(d); if (d.faz !== 'olha') busca(300); return r; } catch { return { ok: false }; } }
  async function api2(d) { // como api(), mas o motivo vem com campos a mais (ocupado, confirma, acabou)
    let r, x; try { r = await fetch('/api/aparelhos', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Caixinha': '1' }, body: JSON.stringify(d) }); x = await r.json(); } catch { avisa('Sem conexão com a caixinha'); return { ok: false }; }
    if (r.status === 401) mostraEntrada(); if (!r.ok) { if (!x.ocupado && !x.acabou && !['olha', 'comeca'].includes(d.faz)) avisa(x.erro || 'A caixinha não aceitou'); return { ...x, ok: false }; } return { ...x, ok: true };
  }
  const larga = () => { cadastrando = false; return pede({ faz: 'cancela' }); };

  // ---- a janela
  const PAG = {};
  function abre(n, a = {}, volta) { calaAviso();
    if (!pilha.length) { cobre('<div class="cartao dialogo" role="dialog" id="dap"></div>'); aoFechar = fechou; naFrente = () => cadastrando; }
    pilha = [[n, a]]; sai = volta || null; pinta(true); le1(); ouve();
  }
  function fechou() { termina(); pilha = []; pg = null; vezJan++; if (cadastrando) larga(); faixa(); }
  const termina = () => { if (pg && pg.fim) pg.fim(); pg = null; };
  const vaiA = (n, a = {}) => { pilha.push([n, a]); pinta(true); }, troca = (n, a = {}) => { if (!pilha.length) return; pilha[pilha.length - 1] = [n, a]; pinta(true); }, topo = () => pilha[pilha.length - 1];
  const daPara = (d) => pilha.length && topo()[1] === d;
  function volta() { if (pg && pg.volta) return pg.volta(); if (pilha.length > 1) { pilha.pop(); return pinta(true); } const s = sai; fecha(); if (s) s(); }
  const chaveDe = () => { const [n, a] = topo(); return JSON.stringify(PAG[n].chave ? PAG[n].chave(a) : ''); };
  function novidade() { if (pilha.length && chaveDe() !== chaveAgora) pinta(); }
  function pinta(nova) {
    const d = $('#dap'); if (!d || !pilha.length) return; const foco = !nova && d.contains(document.activeElement) ? document.activeElement : null, rot = foco && (foco.getAttribute('aria-label') || foco.textContent), sel = foco && foco.tagName === 'INPUT' ? foco.selectionStart : null, rola = nova ? 0 : ($('.corpop', d) || {}).scrollTop || 0;
    termina(); chaveAgora = chaveDe(); const [n, a] = topo(), x = PAG[n].faz(a); if (!x || !pilha.length || topo()[1] !== a) return; pg = x; d.setAttribute('aria-label', x.t);
    const atras = !x.fim1 && (pilha.length > 1 || x.volta || sai), pe = (x.pe || []).filter(Boolean);
    d.replaceChildren(el('h2', { class: 'comlapis' }, atras ? el('button', { type: 'button', class: 'red', 'aria-label': 'Voltar', onclick: volta }, ico('arrow_back')) : '', el('span', { class: 'titp' }, x.t, x.s ? el('small', {}, x.s) : null), x.dir || '', el('button', { type: 'button', class: 'red', 'aria-label': 'Fechar', onclick: fecha }, ico('close'))), el('div', { class: 'corpop' }, x.corpo), ...(pe.length ? [el('div', { class: 'dois' }, pe)] : []));
    $('.corpop', d).scrollTop = rola;
    if (rot) { const e = $$('input,button', d).find((y) => (y.getAttribute('aria-label') || y.textContent) === rot); if (e) { e.focus({ preventScroll: true }); if (sel !== null && e.setSelectionRange) e.setSelectionRange(sel, sel); } }
    else if (nova) { const e = $('[data-foco]', d); (e && matchMedia('(pointer:fine)').matches ? e : $('h2 .red', d)).focus({ preventScroll: true }); }
  }
  // a pergunta fica dentro da janela; o servidor tambem so aceita com "certeza"
  PAG.certeza = { faz: (d) => ({ t: d.t, corpo: el('p', {}, d.p), pe: [bt('Cancelar', volta), acao(d.sim, async () => { pilha.pop(); await d.f(); if (pilha.length && topo()[1] !== d) pinta(true); })] }) };
  const confirma = (t, p, sim, f) => calaAviso() || vaiA('certeza', { t, p, sim, f }), sumiu = () => ({ t: 'Aparelho', corpo: vazio('info', CINZA, 'Este aparelho saiu da casa', 'Ele não está mais na lista da caixinha.') });
  // o aparelho so fica acordado enquanto alguem olha
  const mantem = (ref) => { const um = () => { if (!document.hidden) pede({ faz: 'olha', ref }); }; um(); const r = setInterval(um, 20000); return () => clearInterval(r); };
  const engrenagem = (ref, dp) => el('button', { type: 'button', class: 'red', 'aria-label': 'Ajustes do aparelho', onclick: () => vaiA('ajustes', { ref, dp }) }, ico('settings'));

  // ---- avisos: do mais urgente ao menos
  function avisos() {
    const l = lista(), fora = l.filter((a) => a.fora);
    return [...fora.filter((a) => a.sugere).map((a) => ['swap_horiz', nomeDe(a) + ' sumiu e apareceu um parecido', 'É do mesmo modelo. Quer colocar no lugar?', 'codigo', { lugar: a.ref }]),
      ...fora.filter((a) => !a.sugere).map((a) => ['wifi_off', nomeDe(a) + ' não está respondendo', 'Toque para ver o que fazer', 'ap', { ref: a.ref }]),
      ...l.filter((a) => a.tipo !== 'cam' && !a.fora && (!a.pronto || semNome(a).length)).map((a) => { const n = semNome(a).length; return ['edit', 'Falta dar nome: ' + a.nome, varias(a) && n ? `${n} de ${teclas(a).length} teclas ainda sem nome` : 'Toque para dar nome', 'nomear', { fila: [a.ref], ix: 0, solto: true }]; }),
      ...l.filter((a) => (a.esperando || []).length).map((a) => ['lightbulb', a.esperando.length === 1 ? a.esperando[0].nome + ' ficou sem tecla' : a.esperando.length + ' luzes ficaram sem tecla', 'Depois da troca do aparelho', 'ajustes', { ref: a.ref }])];
  }
  // uma linha no comeco de Tudo: um aviso aparece inteiro, varios viram um resumo
  function faixa() {
    const f = $('#cavisos'); if (!f) return; const pode = vivo(), mai = $('#cmais'); mai.hidden = !dados || E.nomes; mai.disabled = !pode; const l = pode ? avisos() : [];
    const x = !dados ? null : !pode ? ['sync_problem', 'A caixinha perdeu contato com os aparelhos', 'Os interruptores da parede continuam funcionando. Ela tenta de novo sozinha.'] : l.length === 1 ? l[0] : l.length ? ['error_outline', l.length + ' avisos da casa', l.map((y) => y[1].replace(' não está respondendo', ' fora do ar').replace(' e apareceu um parecido', '').replace(/^Falta dar nome: (.*)$/, '$1 sem nome')).join(' · ')] : null;
    miolo(f, x ? `<${pode ? 'button' : 'div'} class="avisop${pode ? '' : ' ruimp'}">${ic(x[0])}<span><b>${esc(x[1])}</b><small>${esc(x[2])}</small></span>${pode ? ic('chevron_right') : ''}</${pode ? 'button' : 'div'}>` : '');
  }
  PAG.avisos = { chave: () => [avisos(), vivo()], faz: () => { const l = avisos(); return { t: 'Avisos da casa', s: l.length ? l.length + ' para ver' : 'Tudo certo', corpo: l.length ? grupo('', l.map(([g, a, b, p, x]) => lin(g, g === 'edit' ? '#3b86dc' : '#b87512', a, b, () => vaiA(p, { ...x })))) : vazio('check', VERDE, 'Tudo certo', 'Nenhum aparelho precisa de você agora.') }; } };

  // ---- um aparelho de perto: cortina, medidor e quem esta fora do ar. Luz e tomada que respondem abrem a janela da luz (app.js), camera a dela (casa.js)
  const daCasa = (ref) => ((E.d && E.d.casa && E.d.casa.outros) || []).find((x) => x.id === ref);
  function cortina(id, faz, sim) { return manda('cortina', { id, faz, ...(sim ? { sim: true } : {}) }).then((foi) => foi && avisa({ abre: 'Abrindo', para: 'Parada', fecha: 'Fechando' }[faz])); }
  PAG.ap = {
    chave: (d) => { const a = doRef(d.ref), o = daCasa(d.ref); return [!!a, a && [a.nome, a.area, a.fora, a.ligado, a.estado, a.medidas, teclas(a).map((t) => [t.nome, t.id])], o && [o.fora, o.ligado], quadros(a || { ref: d.ref, tipo: 'cor' }).map(noDeck)]; },
    faz: (d) => {
      const a = doRef(d.ref); if (!a) return dados ? sumiu() : { t: 'Aparelho', corpo: nota('Um instante…') }; const t = d.dp && teclas(a).find((x) => x.dp === d.dp), area = (t && t.area) || a.area || (teclas(a)[0] || {}).area, q = quadros(a), base = { t: (t && t.nome) || nomeDe(a), dir: engrenagem(a.ref, d.dp || ''), fim: mantem(a.ref), s: a.estado + (area ? ' · ' + area : '') };
      if (!a.ligado) return { ...base, corpo: [a.fora ? recado('wifi_off', a.estado, a.tipo === 'int' ? 'A tecla da parede continua funcionando' : 'Ele não responde agora') : recado('hourglass_top', 'Esperando o aparelho responder', 'Leva alguns segundos.'),
        grupo('O que fazer', lin('power', CINZA, 'Veja se ele está com energia', 'Quando voltar, ele volta sozinho aqui'), lin('wifi', CINZA, 'Veja se o Wi-Fi da casa mudou', 'Se mudou, pareie de novo no app da Tuya'), lin('swap_horiz', ROXO, 'Pareou de novo ou trocou o aparelho?', 'Coloque o novo no lugar deste', () => vaiA('codigo', { lugar: a.ref })))] };
      const o = daCasa(a.ref) || {}, manda1 = (faz) => (o.pergunta && faz !== 'para' ? confirma(`${faz === 'abre' ? 'Abrir' : 'Fechar'} ${a.nome}?`, 'Veja antes se não há ninguém no caminho.', faz === 'abre' ? 'Abrir' : 'Fechar', () => cortina(a.ref, faz, true)) : cortina(a.ref, faz));
      const quadro = (g, n, f) => el('button', { type: 'button', class: 'luz altap', onclick: f }, ico(g), el('b', {}, n));
      return { ...base, corpo: [a.tipo === 'cor' ? el('div', { class: 'tresap' }, quadro('keyboard_arrow_up', 'Abrir', () => manda1('abre')), quadro('pause', 'Parar', () => manda1('para')), quadro('keyboard_arrow_down', 'Fechar', () => manda1('fecha'))) : null,
        a.medidas.length ? [el('h3', {}, a.tipo === 'out' ? 'O que ele mostra' : 'Consumo agora'), trio(medidas(a.medidas))] : a.tipo === 'out' ? nota('Este aparelho ainda não mostrou nenhum número.') : null, q.length ? bt(q.every(noDeck) ? 'Tirar do Meu deck' : 'Pôr no Meu deck', () => { poeDeck(q, !q.every(noDeck)); pinta(); }, false, 'push_pin') : null] };
    },
  };

  // ---- ajustes
  const chaveAp = (a) => a && [a.nome, a.area, a.tipo, a.pronto, a.inverte, a.trocado, a.fora, a.esperando, a.fundo, teclas(a).map((t) => [t.dp, t.id, t.nome, t.area, t.uso, t.apelidos, t.sem_nome])];
  PAG.ajustes = {
    chave: (d) => { const a = doRef(d.ref); return [chaveAp(a), a && quadros(a).map(noDeck)]; },
    faz: (d) => {
      const a = doRef(d.ref); if (!a) return dados ? sumiu() : { t: 'Ajustes', corpo: nota('Um instante…') }; const v = varias(a), ts = teclas(a), t = v ? ts.find((x) => x.dp === d.dp) : ts[0], dp = v ? t && t.dp : '', q = v ? t || {} : { ...a, nome: nomeDe(a), area: a.area || (ts[0] || {}).area, apelidos: (ts[0] || {}).apelidos }, id = t && t.id && t.uso !== 'nao' ? 'luz:' + t.id : v ? '' : quadros(a)[0];
      const muda = () => vaiA('tecla', { ref: a.ref, dp }), faz = (x) => pede({ faz: 'configura', ref: a.ref, ...x });
      return { t: 'Ajustes', s: (v && t && t.nome) || nomeDe(a), corpo: [
        !v || t ? grupo(v ? 'Esta tecla' : 'Este aparelho', lin('edit', '#2f7fd6', 'Nome', v && t.sem_nome ? 'Toque para dar nome' : q.nome || 'Toque para dar nome', muda), lin('door_front', '#13a37a', 'Cômodo', q.area || 'Escolher', muda), ts.length ? lin('mic', ROXO, 'Outros jeitos de falar', (q.apelidos || []).join(', ') || 'Nenhum', muda) : null, id ? deckLin([id]) : null) : null,
        v || a.fundo ? grupo(a.nome, v ? ts.filter((x) => x !== t).map((x) => lin('lightbulb', x.sem_nome ? CINZA : '#c98a0c', x.sem_nome ? 'Tecla ' + x.dp : x.nome, `Tecla ${x.dp} · ${x.uso === 'nao' ? 'não liga nada' : x.sem_nome ? 'toque para dar nome' : x.area || 'Sem cômodo'}`, () => vaiA('tecla', { ref: a.ref, dp: x.dp }))) : null, v ? lin('label', CINZA, a.tipo === 'int' ? 'Nome do interruptor' : 'Nome do aparelho', a.nome, () => vaiA('nomeap', { ref: a.ref })) : null,
          a.fundo ? liga('wb_iridescent', CINZA, 'Luz de fundo das teclas', 'Para achar no escuro', a.fundo.v, () => pede({ faz: 'testa', ref: a.ref, dp: a.fundo.dp, v: !a.fundo.v })) : null) : null,
        (a.esperando || []).length ? grupo('Sem tecla, esperando', a.esperando.map((x) => lin('lightbulb', CINZA, x.nome, 'Dê este nome a uma tecla, ou toque para tirar da lista', () => confirma(`Tirar “${x.nome}” da lista?`, 'A luz some da casa e da voz.', 'Tirar', () => pede({ faz: 'esquece', ref: a.ref, num: x.num, certeza: true }))))) : null,
        grupo('Problemas', a.trocado ? lin('undo', CINZA, 'Desfazer a troca', 'Volta a usar o aparelho antigo', () => confirma('Desfazer a troca?', 'A casa volta a usar o aparelho antigo.', 'Desfazer', async () => { if ((await pede({ faz: 'desfaz', ref: a.ref, certeza: true })).ok) avisa('Troca desfeita'); })) : null,
          lin('swap_horiz', ROXO, 'Substituir por outro', 'Pareou de novo ou comprou um novo? O nome fica', () => vaiA('codigo', { lugar: a.ref })), lin('tune', CINZA, 'Está com o tipo errado', 'Hoje: ' + tipo(a.tipo)[0], () => vaiA('tipo', { ref: a.ref })), a.tipo === 'cor' ? liga('swap_vert', CINZA, 'Inverter o sentido', 'Se abre quando você manda fechar', a.inverte, () => faz({ inverte: !a.inverte })) : null),
        grupo('', lin('delete', '#B5443C', 'Tirar da casa', 'No app da Tuya ele continua', () => confirma(`Tirar “${nomeDe(a)}” da casa?`, (v ? `O interruptor inteiro sai, com as ${ts.length} teclas. ` : '') + 'Sai desta página, da tela da caixinha, do Meu deck e da voz. No app da Tuya ele continua.', 'Tirar', async () => {
          const ids = quadros(a); if (!(await pede({ faz: 'tira', ref: a.ref, certeza: true })).ok) return; if (E.d.deck && ids.some(noDeck)) await poeDeck(ids, false); fecha(); avisa('Aparelho tirado da casa'); busca(); })))] };
    },
  };
  // nome, comodo e jeitos de falar, de uma tecla ou do aparelho inteiro
  function donoDoNome(ref, dp, nomes) { const n = nomes.map((s) => plano(s).trim()).filter(Boolean); for (const a of lista()) for (const t of teclas(a)) if (t.uso !== 'nao' && !(a.ref === ref && (!dp || t.dp === dp)) && [t.nome, ...(t.apelidos || [])].some((x) => n.includes(plano(x).trim()))) return t.nome; return ''; }
  const rascunho = (a, dp) => { const t = (dp ? teclas(a).find((x) => x.dp === dp) : teclas(a)[0]) || {}; return { nome: dp ? (t.sem_nome ? '' : t.nome || '') : t.nome && !t.sem_nome ? t.nome : a.pronto || !teclas(a).length ? a.nome || '' : '', area: (dp ? t.area : a.area || t.area) || '', fala: (t.apelidos || []).join(', '), uso: t.uso || '' }; };
  function pedido(a, dp, f) { const nome = f.nome.trim(), t = { nome, area: f.area, apelidos: f.fala, ...(f.uso ? { uso: f.uso } : {}) }; if (dp) return { faz: 'configura', ref: a.ref, teclas: { [dp]: t } }; const so = teclas(a)[0]; return { faz: 'configura', ref: a.ref, nome, area: f.area, ...(so ? { teclas: { [so.dp]: { ...t, nome: '', area: '' } } } : {}) }; }
  function campos(a, dp, f, enter) {
    const dono = el('p', { class: 'avk', role: 'status' }), confere = () => { const x = teclas(a).length && f.uso !== 'nao' && donoDoNome(a.ref, dp, [f.nome, ...f.fala.split(',')]); dono.textContent = x ? `“${x}” já é outra luz. Por voz, ele vai perguntar qual das duas.` : ''; dono.hidden = !x; }; f.mudou = confere;
    const fs = el('div', { class: 'fichas' }), outro = campo('Outro cômodo', f, 'area', 'Ex.: Varanda'), ve = () => { const l = comodos(), fora = !!f.area && !l.includes(f.area); fs.replaceChildren(...l.map((c) => ficha(c, f.area === c, () => { f.area = f.area === c ? '' : c; f.outro = false; ve(); })), ficha('Outro', f.outro || fora, () => { f.outro = !f.outro; if (f.outro) f.area = ''; ve(); if (f.outro) $('input', outro).focus(); })); outro.hidden = !(f.outro || fora); $('input', outro).value = f.area; }; ve(); confere();
    return [campo('Nome', f, 'nome', a.tipo === 'tom' || f.uso === 'tomada' ? 'Ex.: Cafeteira' : a.tipo === 'cor' ? 'Ex.: Cortina da sala' : a.tipo === 'cam' ? 'Ex.: Câmera da garagem' : 'Ex.: Varanda', { foco: true, enter }), dono, el('div', { class: 'campop' }, el('span', {}, 'Cômodo'), fs), outro, teclas(a).length ? campo('Outros jeitos de falar, separados por vírgula', f, 'fala', 'Ex.: balcão, bancada', { max: 120, enter }) : null];
  }
  const testa = (a, t, sub) => liga('touch_app', ROXO, 'Testar', sub, t.v === true, () => (a.ligado ? pede({ faz: 'testa', ref: a.ref, dp: t.dp, v: !((teclas(doRef(a.ref) || a).find((x) => x.dp === t.dp) || t).v) }) : avisa('O aparelho não está respondendo')));
  PAG.tecla = {
    chave: (d) => { const a = doRef(d.ref), t = a && (teclas(a).find((x) => x.dp === d.dp) || teclas(a)[0]); return [!!a, t && t.v, a && a.ligado]; },
    faz: (d) => {
      const a = doRef(d.ref); if (!a) return sumiu(); const t = d.dp ? teclas(a).find((x) => x.dp === d.dp) : teclas(a)[0], f = (d.f = d.f || rascunho(a, d.dp)), uso = !!t && ['int', 'tom', 'out'].includes(a.tipo);
      const guarda = async () => { if (!f.nome.trim() && f.uso !== 'nao') return avisa('Escreva um nome'); if ((await pede(pedido(a, d.dp, f))).ok) { avisa('Guardado'); if (daPara(d)) volta(); } };
      return { t: d.dp ? 'Tecla ' + d.dp : tipo(a.tipo)[0], s: a.nome, corpo: [campos(a, d.dp, f, guarda), uso ? el('div', { class: 'campop' }, el('span', {}, 'O que ' + (d.dp ? 'esta tecla' : 'ele') + ' liga'), el('div', { class: 'fichas' }, [['luz', 'Luz'], ['tomada', 'Tomada'], ['nao', 'Nada']].map(([k, n]) => ficha(n, f.uso === k, () => { f.uso = k; pinta(); })))) : null, t && a.tipo !== 'cor' ? grupo('', testa(a, t, 'Ligou a certa?')) : null], pe: [acao('Guardar', guarda)] };
    },
  };
  PAG.nomeap = { chave: (d) => !!doRef(d.ref), faz: (d) => { const a = doRef(d.ref); if (!a) return sumiu(); if (d.nome === undefined) d.nome = a.nome; const g = async () => { if (!d.nome.trim()) return avisa('Escreva um nome'); if ((await pede({ faz: 'configura', ref: a.ref, nome: d.nome.trim() })).ok && daPara(d)) volta(); }; return { t: a.tipo === 'int' ? 'Nome do interruptor' : 'Nome do aparelho', s: 'As luzes dele não mudam de nome', corpo: campo('Nome', d, 'nome', '', { foco: true, enter: g }), pe: [acao('Guardar', g)] }; } };
  PAG.tipo = { chave: (d) => (doRef(d.ref) || {}).tipo, faz: (d) => { const a = doRef(d.ref); if (!a) return sumiu(); return { t: 'O que é este aparelho?', s: nomeDe(a), corpo: [el('div', { class: 'ircam' }, Object.entries(TIPOS).map(([k, [n, g]]) => el('button', { type: 'button', class: 'luz' + (k === a.tipo ? ' on' : ''), 'aria-pressed': String(k === a.tipo), onclick: async () => { if ((k === a.tipo || (await pede({ faz: 'configura', ref: a.ref, tipo: k })).ok) && daPara(d)) volta(); } }, ico(g), el('b', {}, n)))), nota('Ao mudar o tipo, os nomes das teclas são refeitos.')] }; } };

  // ---- adicionar e substituir
  const naoCod = (c) => ({ t: c.lugar ? 'Substituir aparelho' : 'Adicionar aparelho', s: c.lugar ? noLugar(c.lugar) : 'Passo 1 de 4' });
  async function comeca(d, mesmo) {
    const cod = (d.cod || '').trim(), vez = vezJan; if (!cod) return avisa('Digite o código de usuário'); const v0 = dados && dados.v, r = await pede({ faz: 'comeca', codigo: cod, ...(d.lugar ? { lugar: d.lugar } : {}), ...(mesmo ? { mesmo_assim: true } : {}) });
    if (vez !== vezJan) { if (r.ok) larga(); return; } // fechou enquanto esperava
    if (r.ocupado) return troca('ocupado', { ...d, onde: r.ocupado }); if (!r.ok) return r.erro && troca('codigo', { ...d, cod, erro: r.erro, erroT: '' }); cadastrando = true; troca('cadastro', { cod, lugar: d.lugar, v0 });
  }
  PAG.codigo = {
    chave: (d) => { const c = cad(); return [vivo(), !d.mesmo && c.ativo && !c.meu ? c.onde : '']; },
    faz: (d) => {
      const c = cad(); if (c.ativo && !c.meu && !d.mesmo) setTimeout(() => daPara(d) && troca('ocupado', { ...d, onde: c.onde }), 0); const vai1 = () => comeca(d, d.mesmo), ps = d.lugar ? ['Pareie o novo no app Tuya ou Smart Life, na mesma conta', 'Copie o Código de usuário, em Eu, Conta e segurança'] : ['Abra o app Tuya ou Smart Life', 'Toque em Eu e depois na engrenagem', 'Entre em Conta e segurança', 'Copie o Código de usuário'];
      return { ...naoCod(d), corpo: [passos(1, d.lugar ? 3 : 4), d.erro ? recado('error_outline', d.erroT || 'Esse código não funcionou', d.erro, 'ruimp') : null, el('b', {}, 'No celular, pegue o seu código'), el('ol', { class: 'passosn' }, ps.map((p) => el('li', {}, p))), campo('Código de usuário', d, 'cod', 'Digite ou cole aqui', { max: 60, foco: true, enter: vai1 }),
        grupo('', d.lugar ? lin('favorite', VERDE, 'Nada se perde', 'Nome, cômodo, Meu deck e pedidos por voz continuam iguais') : lin('lock', VERDE, 'Fica tudo dentro de casa', 'A internet só entra agora, para achar os aparelhos'))], pe: [acao(d.erro ? 'Tentar de novo' : 'Continuar', vai1)] };
    },
  };
  PAG.ocupado = { chave: () => cad().ativo, faz: (d) => {
    let certo = false; const b = bt('Começar aqui', () => { if (!certo) { certo = true; b.textContent = 'Toque de novo'; setTimeout(() => { certo = false; if (b.isConnected) b.textContent = 'Começar aqui'; }, 4000); return; } if (d.cod) { b.disabled = true; comeca(d, true).finally(() => { b.disabled = false; }); } else troca('codigo', { ...d, mesmo: true }); }, true);
    return { t: naoCod(d).t, corpo: vazio('hourglass_top', ROXO, 'Já estão adicionando em outro ' + (d.onde === 'computador' ? 'aparelho' : 'lugar'), (d.onde === 'computador' ? 'É em outra Caixinha Web. ' : 'É na tela da caixinha ou no app do Windows. ') + 'Só dá para fazer um cadastro por vez. Espere terminar, ou comece por aqui e o de lá é cancelado.'), pe: [bt('Voltar', fecha), b] };
  } };
  // do QR ao fim: a caixinha diz em que passo esta
  PAG.cadastro = {
    chave: (d) => { const c = cad(); return [d.v0 && dados.v === d.v0 ? 0 : [c.ativo, c.meu, c.fase, c.qr, c.achados, c.troca, c.erro], vivo()]; },
    faz: (d) => {
      const c = cad(), espera = !!d.v0 && dados.v === d.v0; cadastrando = true; const cancela = async () => { await larga(); if (daPara(d)) troca('codigo', { cod: d.cod, lugar: d.lugar }); };
      if (!espera && c.ativo && c.meu) d.visto = true; const antes = d.fase; if (!espera && c.fase) d.fase = c.fase;
      if (!espera && (!c.ativo || !c.meu) && (vivo() || c.erro)) { // acabou: por erro, por tempo ou porque comecaram em outro lugar
        if (c.erro) { cadastrando = false; const venceu = /venceu|tempo/i.test(c.erro); setTimeout(() => daPara(d) && troca('codigo', { cod: d.cod, lugar: d.lugar, erro: venceu ? 'Ele vale por dez minutos. Toque em Tentar de novo para pedir outro.' : c.erro, erroT: venceu ? 'O QR venceu' : ['qr', 'busca', 'achados', 'confere'].includes(antes) ? 'Não deu certo' : '' }), 0); return { t: 'Escaneie com o celular', corpo: nota('Um instante…') }; }
        if (d.visto) { cadastrando = false; return { t: 'Cadastro cancelado', corpo: vazio('info', CINZA, 'O cadastro parou', c.ativo ? 'Começaram outro em outro lugar.' : 'Nada foi mudado. Dá para começar de novo.'), pe: [bt('Começar de novo', () => troca('codigo', { cod: d.cod, lugar: d.lugar }), true)] }; }
      }
      const fase = espera || !c.ativo ? 'pede' : c.fase, lugar = d.lugar || c.lugar; if (lugar) d.lugar = lugar;
      if (fase === 'achados') return lugar ? escolhe(d, c, cancela) : achados(d, c, cancela); if (fase === 'confere') return confere(d, c); if (fase === 'trocado') return trocado(d, c);
      const qr = fase === 'qr' && c.qr; return { t: 'Escaneie com o celular', s: lugar ? noLugar(lugar) : 'Passo 2 de 4', volta: cancela, corpo: [lugar ? passos(1, 3) : passos(2, 4), el('div', { class: 'qrp' }, qr ? qrCode(c.qr) : el('div', { class: 'qrc qrespera' }, ico('hourglass_top')), el('b', {}, qr ? 'Esperando o celular…' : fase === 'busca' ? 'Buscando seus aparelhos…' : 'Preparando o QR…'), el('p', {}, qr ? 'No app da Tuya, toque no + e em Escanear. Aponte para este QR e confirme no celular.' : fase === 'busca' ? 'Pode soltar o celular.' : 'Leva alguns segundos.')),
        qr && matchMedia('(pointer:coarse)').matches ? recado('devices', 'O app da Tuya está neste mesmo celular?', 'Então abra a Caixinha Web em outra tela, como o computador, e adicione por lá: a câmera precisa ver o QR.') : null] };
    },
  };
  const achado = (x, sub) => [tipo(x.tipo)[1], tipo(x.tipo)[2], x.nome, sub], porque = (x) => x.motivo || (x.central ? 'Fica atrás de uma central: ainda não dá' : 'Não aceita falar direto com a caixinha');
  function achados(d, c, cancela) {
    const l = c.achados || [], bons = l.filter((x) => x.pode && !x.guardado), velhos = l.filter((x) => x.guardado).length, nao = l.filter((x) => !x.pode && !x.guardado), base = { t: 'Escolha os aparelhos', s: 'Passo 3 de 4', volta: cancela }, naoDa = nao.length ? grupo('Não dá para usar', nao.map((x) => lin(...achado(x, porque(x))))) : null;
    if (!bons.length) return { ...base, corpo: [passos(3, 4), vazio('search_off', CINZA, 'Nenhum aparelho novo', (velhos ? 'Os que você tem na conta já estão na Casa. ' : '') + 'Se falta um, veja no app da Tuya se ele está pareado nesta conta.'), naoDa], pe: [bt('Voltar para a Casa', fecha, true)] };
    if (!d.marcados) d.marcados = new Set(); if (!d.mexeu) for (const x of bons) if (x.rede) d.marcados.add(x.ref); const sel = bons.filter((x) => d.marcados.has(x.ref)), n = sel.length; // quem esta na rede ja vem marcado
    const guarda = async () => { const vez = vezJan; if (!E.d.deck && !E.d.fixos.length) await manda('deck', { itens: listaDeck() }); const r = await pede({ faz: 'guarda', refs: sel.map((x) => x.ref) }); if (!r.ok) { if (r.acabou) avisa(r.erro); return; } cadastrando = false; if (vez === vezJan) troca('nomear', { fila: r.novos && r.novos.length ? r.novos : sel.map((x) => x.ref), ix: 0 }); }, b = acao(n ? 'Adicionar ' + n : 'Marque um aparelho', guarda); b.disabled = !n;
    return { ...base, corpo: [passos(3, 4), grupo('Prontos para usar', bons.map((x) => marca(achado(x, tipo(x.tipo)[0] + (x.rede ? '' : ' · desligado ou longe do Wi-Fi')), d.marcados.has(x.ref), () => { d.mexeu = true; d.marcados.has(x.ref) ? d.marcados.delete(x.ref) : d.marcados.add(x.ref); pinta(); }))), velhos ? grupo('Já estão na Casa', lin('check', VERDE, velhos + (velhos === 1 ? ' aparelho' : ' aparelhos'), 'Nada muda neles')) : null, naoDa], pe: [b] };
  }
  // dar nome, um por um
  PAG.nomear = {
    chave: (d) => { const a = doRef(d.fila[d.ix]); return [!!a, a && [a.tipo, a.conhecido, a.ligado, a.estado, a.inverte, a.apertou, a.nome, teclas(a).map((t) => [t.dp, t.nome, t.area, t.sem_nome, t.uso, t.v])]]; },
    faz: (d) => {
      const ref = d.fila[d.ix], a = doRef(ref), de = d.fila.length, ult = d.ix >= de - 1, s = d.solto ? 'Falta dar nome' : `Passo 4 de 4${de > 1 ? ` · aparelho ${d.ix + 1} de ${de}` : ''}`, ps = d.solto ? null : passos(4, 4), proximo = (n) => troca('nomear', { ...d, ix: d.ix + n });
      if (!a) return { t: 'Aparelho novo', s, corpo: [ps, recado('hourglass_top', 'Esperando o aparelho aparecer', 'Leva alguns segundos.')], pe: [bt(ult ? 'Fechar' : 'Ir ao próximo', () => (ult ? fecha() : proximo(1)))] };
      const v = varias(a) || a.tipo === 'out', fs = (d.fs = d.fs || {}), f = (fs[ref] = fs[ref] || rascunho(a, '')), ap = a.apertou || {}, vz = (d.vz = d.vz || {}); if (!(ref in vz)) vz[ref] = ap.vez; if (!v && !f.uso && teclas(a)[0]) f.uso = teclas(a)[0].uso;
      const segue = async () => { if (!v && !f.nome.trim()) return avisa('Escreva um nome'); const r = await pede(v ? { faz: 'configura', ref, pronto: true } : { ...pedido(a, '', f), pronto: true }); if (!r.ok || !daPara(d)) return; if (!ult) proximo(1); else if (d.solto) { avisa('Guardado'); volta(); } else troca('pronto', { refs: d.fila }); };
      const n = teclas(a).length, t = tipo(a.tipo), tr = lin(t[1], t[2], a.tipo === 'int' && n > 1 ? `É um interruptor de ${n} teclas` : t[3], a.conhecido ? 'A caixinha descobriu sozinha. Toque para trocar' : 'Confira se está certo. Toque para trocar', () => vaiA('tipo', { ref }));
      return { t: a.nome, s, fim: a.tipo === 'cam' ? null : mantem(ref), ...(d.ix ? { volta: () => proximo(-1) } : {}), corpo: [ps, grupo('', tr), !a.ligado && a.tipo !== 'cam' ? recado('hourglass_top', 'Esperando o aparelho responder', a.fora ? a.estado + '. Veja se ele está ligado e no Wi-Fi da casa.' : 'Leva alguns segundos.') : null,
        v ? [n ? el('h3', {}, 'Dê nome a cada tecla') : null, n ? nota('Aperte a tecla na parede: ela acende aqui embaixo.') : null, n ? grupo('', teclas(a).map((k) => { const apertou = ap.dp === k.dp && ap.vez !== vz[ref], l = lin('lightbulb', k.v === true ? '#e0a100' : k.sem_nome ? CINZA : '#8a6a1c', k.sem_nome ? 'Tecla ' + k.dp : k.nome, apertou ? 'Você apertou esta' : k.sem_nome ? 'Toque para dar nome' : `Tecla ${k.dp} · ${k.uso === 'nao' ? 'não liga nada' : k.area || 'Sem cômodo'}`, () => vaiA('tecla', { ref, dp: k.dp })); if (apertou) l.classList.add('apertou'); return l; })) : null, grupo('', lin('label', CINZA, a.tipo === 'int' ? 'Nome do interruptor' : 'Nome do aparelho', a.nome, () => vaiA('nomeap', { ref })))]
          : [campos(a, '', f, segue), n === 1 ? grupo('', testa(a, teclas(a)[0], 'É este mesmo?')) : null]], pe: [acao(ult ? 'Guardar' : 'Guardar e ir ao próximo', segue)] };
    },
  };
  const peca = (id) => { const x = deQuadro(id); if (!x) return null; const n = (x.t && x.t.nome) || nomeDe(x.a), g = tipo(x.a.tipo)[1]; return el('div', { class: 'luz' }, ico(g), duas(n, (x.t && x.t.area) || x.a.area || 'Sem cômodo')); };
  PAG.pronto = {
    chave: (d) => d.refs.map(doRef).filter(Boolean).map((a) => [a.nome, quadros(a), semNome(a).length, quadros(a).map(noDeck)]),
    faz: (d) => {
      const l = d.refs.map(doRef).filter(Boolean), ids = l.flatMap(quadros), falta = l.filter((a) => semNome(a).length), todos = ids.length && ids.every(noDeck);
      return { t: 'Pronto', s: 'Já estão na Casa', fim1: true, corpo: [recado('check_circle', d.refs.length > 1 ? d.refs.length + ' aparelhos novos na Casa' : 'Aparelho novo na Casa', 'Também já aparecem na tela da caixinha e já atendem por voz.', 'certop'), ids.length ? el('div', { class: 'ircam' }, ids.map(peca)) : null,
        ids.length ? grupo('', deckLin(ids, todos ? 'Estão no Meu deck' : 'Pôr também no Meu deck', todos ? 'Dá para tirar quando quiser' : 'Ficam à mão, na primeira aba da Casa')) : null, falta.length ? grupo('', lin('edit', '#3b86dc', 'Falta dar nome a algumas teclas', 'Pode ser depois: fica um aviso na Casa', () => vaiA('nomear', { fila: [falta[0].ref], ix: 0, solto: true }))) : null],
        pe: [bt('Adicionar outro', () => troca('codigo', {})), bt('Ver na Casa', () => { novos.clear(); ids.forEach((x) => novos.add(x)); fecha(); K.aba = 'tudo'; K.f = 'tudo'; K.q = K.area = $('#cbusca').value = ''; localStorage.setItem('casa.aba', 'tudo'); vai(PAGS.indexOf('casa')); casa(); const q = $('#luzes .novop'); if (q) q.scrollIntoView({ block: 'center' }); }, true)] };
    },
  };
  // substituir
  function escolhe(d, c, cancela) {
    const l = c.achados || [], peso = (x) => ({ modelo: 0, tipo: 1 })[x.igual] ?? 2, servem = l.filter((x) => !x.motivo).sort((x, y) => peso(x) - peso(y)), nao = l.filter((x) => x.motivo); if (!servem.some((x) => x.ref === d.novo)) d.novo = servem.length === 1 ? servem[0].ref : '';
    const b = acao('Continuar', async () => { const r = await pede({ faz: 'escolhe', novo: d.novo }); if (r.acabou) avisa(r.erro); }); b.disabled = !d.novo;
    return { t: 'Qual entra no lugar?', s: noLugar(d.lugar), volta: cancela, corpo: [passos(2, 3), servem.length ? grupo('Servem', servem.map((x) => marca(achado(x, x.igual === 'modelo' ? 'Do mesmo modelo' : x.igual ? 'Do mesmo tipo' : tipo(x.tipo)[0]), d.novo === x.ref, () => { d.novo = x.ref; pinta(); }, true))) : vazio('search_off', CINZA, 'Nenhum aparelho novo serve', 'Confira no app da Tuya se ele já está pareado, ligado e no Wi-Fi da casa. Depois volte e peça outro QR.'), nao.length ? grupo('Não servem', nao.map((x) => lin(...achado(x, x.motivo)))) : null], pe: servem.length ? [b] : [] };
  }
  function confere(d, c) {
    const t = c.troca || {}, a = doRef(t.ref || d.lugar) || { nome: 'Aparelho', tipo: t.tipo }, luzes = t.luzes || [], ns = t.teclas || []; if (d.doMotor !== JSON.stringify(t.mapa)) { d.doMotor = JSON.stringify(t.mapa); d.mapa = { ...(t.mapa || {}) }; }
    const muitas = luzes.length > 1 || ns.length > 1, us = luzes.map((l) => d.mapa[l.num]).filter(Boolean), repete = new Set(us).size !== us.length, uma = luzes.length ? d.mapa[luzes[0].num] || '' : ns[0] || '', falta = t.falta || [], acesa = (dp) => (t.acesas || []).includes(dp);
    const lado = (k, nome, sit, ok) => el('div', {}, bola(tipo(k)[1], ok ? tipo(k)[2] : CINZA), el('b', {}, nome), el('small', {}, sit)), prova = (dp, sub) => liga('touch_app', ROXO, muitas ? 'Testar a tecla ' + dp : 'Teste antes de trocar', sub, acesa(dp), () => (t.ligado ? pede({ faz: 'prova', dp, v: !acesa(dp) }) : avisa('O aparelho novo não está respondendo')));
    const b = acao('Trocar', async () => { const r = await pede({ faz: 'troca', mapa: d.mapa, certeza: true }); if (r.acabou) avisa(r.erro); }); b.disabled = !t.ligado || repete;
    return { t: 'Confira a troca', s: 'Nada mudou ainda', volta: () => pede({ faz: 'escolhe', novo: '' }), corpo: [passos(3, 3), el('div', { class: 'trocap' }, lado(a.tipo, nomeDe(a), a.estado || 'Fora do ar', a.ligado), ico('arrow_forward'), lado(t.tipo, t.nome || 'Aparelho novo', t.estado || 'Procurando…', t.ligado)),
      t.ligado && falta.length ? recado('error_outline', 'O novo não tem ' + falta.join(' nem '), 'O resto continua funcionando.') : null, t.ligado && ns.length < luzes.length ? recado('error_outline', `O novo tem ${ns.length} ${ns.length === 1 ? 'tecla' : 'teclas'}, e aqui são ${luzes.length} luzes`, 'Escolha qual luz fica sem tecla. Ela não some: espera uma tecla.') : null,
      t.ligado && muitas && luzes.length ? [el('h3', {}, 'Qual tecla nova acende cada luz?'), luzes.map((l) => el('div', { class: 'campop' }, el('span', {}, l.nome), el('div', { class: 'fichas' }, [...ns.map((n) => [n, 'Tecla ' + n]), ['', 'Sem tecla']].map(([n, r]) => ficha(r, (d.mapa[l.num] || '') === n, () => { d.mapa[l.num] = n; pinta(); }, l.nome + ': ' + r)))))] : null,
      repete ? recado('error_outline', 'Duas luzes na mesma tecla', 'Escolha uma tecla diferente para cada luz.', 'ruimp') : null,
      grupo('', muitas ? ns.map((n) => prova(n, 'Veja qual luz acende')) : uma ? prova(uma, 'Ligou o aparelho certo?') : null, lin('check', VERDE, 'Continua igual', luzes.length > 1 ? 'Os nomes, os cômodos e a voz de todas as luzes' : `Nome “${nomeDe(a)}”, cômodo, Meu deck e voz`), (t.tem || []).length ? lin('light_mode', '#c98a0c', 'O novo faz', t.tem.join(', ')) : null)], pe: [b] };
  }
  function trocado(d, c) {
    const t = c.troca || {}, a = doRef(t.ref || d.lugar), sem = a && (a.esperando || []).length, fim = async () => { await larga(); if (daPara(d)) fecha(); };
    return { t: 'Pronto', fim1: true, corpo: [recado('check_circle', t.mesma ? 'Era o mesmo aparelho' : 'Troca feita', t.mesma ? 'Já está tudo funcionando de novo. Não precisou escolher nada.' : `O aparelho novo agora é “${a ? nomeDe(a) : t.nome}”.`, 'certop'), a ? el('div', { class: 'ircam' }, quadros(a).map(peca)) : null,
      grupo('', lin('mic', ROXO, sem ? 'Por voz' : 'Por voz, nada muda', sem ? 'As que têm tecla continuam iguais. As outras não acendem por enquanto' : 'Os nomes são os mesmos, então os pedidos continuam valendo'), t.mesma ? null : lin('undo', CINZA, 'Mudou de ideia?', 'Dá para desfazer depois, na engrenagem do aparelho'))],
      pe: [t.mesma || !a ? null : bt('Desfazer', () => confirma('Desfazer a troca?', 'A casa volta a usar o aparelho antigo.', 'Desfazer', async () => { if ((await pede({ faz: 'desfaz', ref: a.ref, certeza: true })).ok) { avisa('Troca desfeita'); await fim(); } })), acao('Concluir', fim)] };
  }

  // ---- posicoes da camera: so aqui a imagem aparece, para ver aonde ela aponta. Vem de Cameras (Frigate), pelo nome
  function fotoDe(a) { const t = ` ${plano(a.nome + ' ' + (a.area || ''))} `, cs = (E.d && E.d.cameras) || [], l = cs.filter((c) => plano(c.nome) && t.includes(` ${plano(c.nome)} `)); return l.length === 1 ? l[0] : cs.length === 1 ? cs[0] : null; }
  PAG.posicao = {
    chave: (d) => { const a = doRef(d.ref); return [!!a, a && [a.ligado, !!a.salvando, d.pos && (a.posicoes || []).find((p) => p.id === d.pos)]]; },
    faz: (d) => {
      const a = doRef(d.ref); if (!a) return dados ? sumiu() : { t: 'Posição', corpo: nota('Um instante…') }; const p = d.pos && (a.posicoes || []).find((x) => x.id === d.pos), f = (d.f = d.f || { nome: p ? p.nome : '', fala: p ? (p.apelidos || []).join(', ') : '', n: p ? p.n || '' : '' });
      if (a.salvando) d.viu = true; else if (d.viu || (d.pediu && Date.now() - d.pediu > 25000)) { d.viu = false; d.pediu = 0; const diz = d.diz; setTimeout(() => { if (a.aviso) avisa(a.aviso); else { avisa(diz || 'Guardado'); if (daPara(d)) volta(); } }, 0); } // demora ate uns 20 s; o motivo de nao ter dado vem no aviso
      if (d.pos && !p) return { t: 'Posição', corpo: vazio('info', CINZA, 'Esta posição não existe mais') };
      const ocupada = !!a.salvando || !!d.pediu, lento = async (x, diz) => { d.diz = diz; if (!(await pede({ faz: 'posicao', ref: a.ref, ...x })).ok) return; d.pediu = Date.now(); setTimeout(() => { if (daPara(d)) pinta(); }, 26000); if (daPara(d)) pinta(); }, ja = async (x, diz) => { if ((await pede({ faz: 'posicao', ref: a.ref, ...x })).ok) { avisa(diz); if (daPara(d)) volta(); } };
      const guarda = () => { if (!f.nome.trim()) return avisa('Escreva um nome'); const x = { nome: f.nome.trim(), apelidos: f.fala }; return p ? ja({ quer: 'guarda', id: p.id, v: f.n, ...x }, 'Guardado') : f.deLa ? ja({ quer: 'guarda', v: f.n, ...x }, 'Posição guardada') : lento({ quer: 'salva', ...x }, 'Posição guardada'); }, so = (g) => () => (ocupada ? avisa('Um instante: a câmera ainda está guardando') : !a.ligado ? avisa('A câmera não está respondendo') : g());
      const cam = fotoDe(a), img = cam ? el('img', { alt: 'O que a câmera está vendo' }) : null; let relogio = 0, morto = false; const pega = () => { if (!morto) img.src = `/api/camera/${encodeURIComponent(cam.id)}.jpg?h=480&t=${Date.now()}`; }; if (img) { img.onload = () => { img.parentElement && img.parentElement.classList.add('veio'); relogio = setTimeout(pega, 700); }; img.onerror = () => { relogio = setTimeout(pega, 3000); }; pega(); }
      const seta = (x, g, n) => el('button', { type: 'button', class: 's' + x, 'data-gira': x, 'aria-label': n, disabled: !a.ligado }, ico(g)), b = acao(ocupada ? 'Um instante…' : p ? 'Guardar' : 'Guardar posição', guarda); b.disabled = ocupada || !a.ligado; const acorda = mantem(a.ref);
      return { t: p ? p.nome : 'Nova posição', s: p ? 'Posição da câmera' : a.nome, fim: () => { morto = true; clearTimeout(relogio); acorda(); }, corpo: [cam ? el('div', { class: 'fotop' }, el('span', {}, 'Abrindo a imagem…'), img) : nota('A imagem desta câmera não está em Câmeras. Dá para girar mesmo assim.'),
        el('div', { class: 'girop' }, el('div', { class: 'joy', 'data-de': a.ref }, seta('cima', 'keyboard_arrow_up', 'Virar para cima'), seta('baixo', 'keyboard_arrow_down', 'Virar para baixo'), seta('esquerda', 'keyboard_arrow_left', 'Virar para a esquerda'), seta('direita', 'keyboard_arrow_right', 'Virar para a direita'), ico('videocam')), nota((!a.ligado ? 'Acordando a câmera…' : p ? 'Gire só se quiser mudar o lugar.' : 'Gire até o lugar certo.') + ' Segure uma seta; ao soltar, ela para.')),
        p && p.confere && !ocupada ? [recado('place', 'É o lugar certo?', 'Gire para outro lado, abra “Usar uma que já está na câmera” e toque no número ' + p.n + '. Se ela não voltar para cá, escolha outro número.'), acao('É o lugar certo', () => ja({ quer: 'certo', id: p.id }, 'Combinado'), false)] : null, p && !p.n ? recado('error_outline', 'Esta posição está sem lugar', 'Gire a câmera até onde quer e salve. Ou escolha uma que já está na câmera.', 'ruimp') : null,
        campo('Nome', f, 'nome', 'Ex.: Portão', { foco: !p }), campo('Outros jeitos de falar, separados por vírgula', f, 'fala', 'Ex.: entrada, frente', { max: 120 }),
        grupo('', p ? lin('my_location', '#3b86dc', p.n ? 'Trocar pelo lugar de agora' : 'Salvar o lugar de agora', 'Gire antes. O nome continua o mesmo', so(() => confirma('Trocar pelo lugar de agora?', `“${p.nome}” passa a ser para onde a câmera aponta agora.`, 'Trocar', () => lento({ quer: 'troca', id: p.id, certeza: true }, 'Lugar trocado')))) : null,
          lin('playlist_add', CINZA, 'Usar uma que já está na câmera', f.n && (p || f.deLa) ? 'Escolhida: número ' + f.n : 'Se você já salvou posições nela', () => vaiA('numeros', { ref: a.ref, f })), !p && f.deLa ? lin('undo', CINZA, 'Usar o lugar de agora', 'Voltar a guardar o que ela está vendo', () => { f.deLa = false; f.n = ''; pinta(); }) : null,
          p && p.n ? lin('delete', '#B5443C', 'Apagar esta posição', 'Sai da lista e da câmera', so(() => confirma(`Apagar “${p.nome}”?`, 'Sai da lista e da câmera. Não dá para desfazer.', 'Apagar', () => lento({ quer: 'apaga', id: p.id, certeza: true }, 'Posição apagada')))) : null,
          p ? lin('remove', CINZA, 'Tirar só da lista', p.n ? 'Na câmera ela continua salva' : '', () => confirma(`Tirar “${p.nome}” da lista?`, 'O nome some daqui e da voz.', 'Tirar', () => ja({ quer: 'esquece', id: p.id, certeza: true }, 'Tirada da lista'))) : null)], pe: [b] };
    },
  };
  PAG.numeros = { chave: (d) => (doRef(d.ref) || {}).ligado, faz: (d) => { const a = doRef(d.ref); if (!a) return sumiu(); return { t: 'Já salvas na câmera', s: 'Toque num número: a câmera vai até ele', corpo: el('div', { class: 'fichas numerosp' }, Array.from({ length: Math.max(12, Number(d.f.n) || 0) }, (_, i) => String(i + 1)).map((n) => ficha(n, d.f.n === n, () => { d.f.n = n; d.f.deLa = true; pede({ faz: 'posicao', ref: a.ref, quer: 'vai', v: n }); pinta(); }))), pe: [bt('Usar esta', volta, true)] }; } };

  // ---- na janela da luz (app.js): consumo, o mesmo interruptor, Meu deck e a engrenagem
  function mais() {
    const d = $('#dluz'), e = $('#dmais'); if (!d || !e || !E.d) return; const id = 'luz:' + d.luz, x = deQuadro(id), l = achaLuz(d.luz); $('#dajusta').hidden = !x; if ($('#dlapis')) $('#dlapis').hidden = !!x; if (!x || !l) return; const mesmos = varias(x.a) ? teclas(x.a).filter((t) => t.id && t.id !== d.luz && achaLuz(t.id)) : [], ms = x.a.medidas.length ? x.a.medidas : [], ch = JSON.stringify([ms, mesmos.map((t) => { const y = achaLuz(t.id); return [y.id, y.nome, y.on, y.fora]; })]);
    if (e.feito === ch) return; e.feito = ch; $('#dconsumo').replaceChildren(...(ms.length ? [el('h3', {}, 'Consumo agora'), trio(ms)] : [])); e.replaceChildren(...[mesmos.length ? [el('h3', {}, 'Mesmo interruptor'), el('div', { class: 'ircam' }, mesmos.map((t) => { const s = document.createElement('div'); s.innerHTML = luz(achaLuz(t.id)); return s.firstChild; }))] : null].flat(9).filter(Boolean));
  }
  $('#cavisos').onclick = (e) => { if (!e.target.closest('button')) return; const l = avisos(); if (l.length === 1) abre(l[0][3], l[0][4]); else if (l.length) abre('avisos'); };
  $('#cmais').onclick = () => { const c = cad(); if (c.ativo && c.meu) { cadastrando = true; abre('cadastro', { lugar: c.lugar || '', visto: true }); } else abre('codigo', {}); };
  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-apar],#dajusta'); if (!b) return; if (b.id === 'dajusta') { const id = $('#dluz').luz, x = deQuadro('luz:' + id); if (x) abre('ajustes', { ref: x.a.ref, dp: x.t.dp }, () => abreLuz(id)); return; }
    const x = deQuadro(b.dataset.apar); if (x) abre('ap', { ref: x.a.ref, dp: x.t ? x.t.dp : '' }); else if (b.dataset.apar.startsWith('ap:')) abre('ap', { ref: b.dataset.apar.slice(3) });
  });
  document.addEventListener('pointerdown', (e) => { if (novos.size && !e.target.closest('#cobre')) { novos.clear(); for (const q of $$('.novop')) q.classList.remove('novop'); } });
  return { abre, faixa, mais, novidade, ouve, novo: (id) => novos.has(id), dados: () => dados };
})();
Ap.ouve();
