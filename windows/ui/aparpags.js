// Páginas da janela da Casa: avisos, um aparelho de perto e os ajustes dele
PAG.avisos = {
  chave: () => [avisosAp(), aparOk()],
  faz: () => { const l = avisosAp(); return { t: 'Avisos da casa', s: l.length ? l.length + ' para ver' : 'Tudo certo', corpo: l.length ? grupoJ('', l.map(([ic, a, b, p, x]) => lin(ic, ic === 'edita' ? '#3b86dc' : '#b87512', a, b, () => Jan.vai(p, { ...x })))) : [vazioJ('check', '#2FA866', 'Tudo certo', 'Nenhum aparelho precisa de você agora.')] }; },
};
const pinoDeck = (id) => { const on = noMeuDeck(id); return bt(on ? 'Tirar do Meu deck' : 'Pôr no Meu deck', async () => { await poeMeuDeck([id], !on); Jan.pinta(false); }, 'pin'); };
const trioJ = (l) => el('div', { class: 'medidas' }, l.map(([v, n]) => el('div', {}, el('strong', {}, v), el('span', { class: 'sub' }, n))));
// abre pelo quadro da Casa (id) ou pelo aviso (ref), que serve também para quem nem aparece na Casa
PAG.ap = {
  chave: (a) => { const x = a.id && aparDe(a.id), ap = x ? x.a : aparRef(a.ref), i = Casa.itens.get(a.id); return [!!i, !!ap, i && [i.nome, i.area, i.fora], ap && [ap.fora, ap.estado, ap.medidas, teclasAp(ap).map((t) => t.id), (ap.posicoes || []).length]]; },
  faz: (a) => {
    const id = a.id, i = Casa.itens.get(id), x = id && aparDe(id), ap = x ? x.a : aparRef(a.ref); if (!i && !ap) return { t: 'Aparelho', corpo: [vazioJ('info', '#5F6B8A', 'Este aparelho saiu da casa', 'Ele não está mais na lista da caixinha.')] };
    const nome = i ? i.nome : nomeAp(ap), dir = ap ? botao('gear', 'Ajustes do aparelho', () => Jan.vai('ajustes', { ref: ap.ref, dp: x && x.t ? x.t.dp : '' })) : null, area = i ? i.area : ap.area, foraDoAr = i ? i.fora : ap.fora, fim = ap && ap.tipo !== 'cam' ? mantemAp(ap.ref) : null;
    const base = { t: nome, dir, fim }, mesmos = ap && variasAp(ap) ? teclasAp(ap).filter((t) => t.id && t.id !== id && Casa.itens.has(t.id)) : [];
    if (i && i.cam && !(ap && ap.fora)) { let sit; const c = corpoCamera(id, (k) => { if (sit) { sit.t.textContent = k.titulo; sit.s.textContent = k.sub; sit.v.hidden = !k.dentro && Jan.p.length < 2; } }, ap && ap.tipo === 'cam' ? { editar: (p) => Jan.vai('posicao', { ref: ap.ref, pos: p }) } : null); return { ...base, corpo: [c], sobe: c.sobe, pronta: (k) => { sit = k; k.t.textContent = c.titulo; k.s.textContent = c.sub; } }; }
    if (foraDoAr || !i) return { ...base, s: ((ap && ap.estado) || 'Fora do ar') + (area ? ' · ' + area : ''), corpo: [ap && !ap.fora ? recadoJ('ampulheta', 'Esperando o aparelho responder', ap.estado || 'Leva alguns segundos.') : recadoJ('semfio', (ap && ap.estado) || 'Sem resposta', ap && ap.tipo === 'int' ? 'A tecla da parede continua funcionando' : 'Ele não responde agora'),
      grupoJ('O que fazer', lin('plug', '#5F6B8A', 'Veja se ele está com energia', 'Quando voltar, ele volta sozinho aqui'), lin('wifi', '#5F6B8A', 'Veja se o Wi-Fi da casa mudou', 'Se mudou, pareie de novo no app da Tuya'), ap ? lin('trocaap', '#6a5ae0', 'Pareou de novo ou trocou o aparelho?', 'Coloque o novo no lugar deste', () => Jan.vai('codigo', { lugar: ap.ref })) : null)] };
    const g = el('button', { type: 'button', class: 'grandej', onclick: () => tocar(Casa.itens.get(id)) }), medidas = ap && ap.medidas && ap.medidas.length ? ap.medidas : i.consumo ? [[i.consumo, 'Consumo agora']] : [], liga = i.toca && !i.regula && /^(light|switch)\./.test(id);
    return { ...base, s: i.texto + (area ? ' · ' + area : ''), pronta: (k) => { segueCasa(k.s, id, (j) => { if (!j) return; k.s.textContent = j.texto + (j.area ? ' · ' + j.area : ''); g.classList.toggle('on', !!j.on); g.setAttribute('aria-pressed', String(!!j.on)); g.replaceChildren(icone(iconeDe(j), 30), dois(j.texto.replace(/ · .*/, ''), id.startsWith('light.') ? (j.on ? 'Toque para apagar' : 'Toque para acender') : j.on ? 'Toque para desligar' : 'Toque para ligar')); }); },
      corpo: [liga ? g : corpoAparelho(id, () => {}, null, true), medidas.length && !i.outro ? [el('h3', {}, 'Consumo agora'), trioJ(medidas)] : null, pinoDeck(id), mesmos.length ? [el('h3', {}, 'Mesmo interruptor'), el('div', { class: 'gq dupla' }, mesmos.map((t) => quadro(t.id)))] : null] };
  },
};
// ---- ajustes
const chaveAp = (a) => a && [a.nome, a.area, a.tipo, a.pronto, a.inverte, a.trocado, a.fora, a.esperando, a.fundo, teclasAp(a).map((t) => [t.dp, t.id, t.nome, t.area, t.uso, t.apelidos, t.sem_nome])];
const sumiuAp = () => ({ t: 'Ajustes', corpo: [vazioJ('info', '#5F6B8A', 'Este aparelho saiu da casa', 'Ele não está mais na lista da caixinha.')] });
async function tiraAp(a) {
  const t = teclasAp(a).length; if (!await pergunta(`Tirar “${nomeAp(a)}” da casa?`, (variasAp(a) ? `O interruptor inteiro sai, com as ${t} teclas. ` : '') + 'Sai do computador, da tela da caixinha, do Meu deck e da voz. No app da Tuya ele continua.', [['sim', 'Tirar', true]])) return;
  const ids = [...teclasAp(a).map((x) => x.id).filter(Boolean), ...['camera.', 'cover.', 'sensor.'].map((p) => p + a.ref)], r = await pedeApar({ faz: 'tira', ref: a.ref, certeza: true }); if (!r.ok) return;
  await esqueceIds(ids); Jan.fecha(); recado('Aparelho tirado da casa');
}
PAG.ajustes = {
  chave: (a) => [chaveAp(aparRef(a.ref)), a.dp && noMeuDeck(((aparRef(a.ref) && teclasAp(aparRef(a.ref)).find((t) => t.dp === a.dp)) || {}).id)],
  faz: (d) => {
    const a = aparRef(d.ref); if (!a) return sumiuAp(); const v = variasAp(a), ts = teclasAp(a), t = v ? ts.find((x) => x.dp === d.dp) : ts[0], id = t ? t.id : idsAp(a)[0], abre = (dp) => Jan.vai('tecla', { ref: a.ref, dp }), dp = v ? t && t.dp : '', q = v ? t || {} : { ...a, nome: nomeAp(a), area: a.area || (ts[0] || {}).area, apelidos: (ts[0] || {}).apelidos };
    const faz = (x) => pedeApar({ faz: 'configura', ref: a.ref, ...x });
    return { t: 'Ajustes', s: (v && t && t.nome) || nomeAp(a), corpo: [
      !v || t ? grupoJ(v ? 'Esta tecla' : 'Este aparelho', lin('edita', '#2f7fd6', 'Nome', v && t.sem_nome ? 'Toque para dar nome' : q.nome || 'Toque para dar nome', () => abre(dp)), lin('door', '#13a37a', 'Cômodo', q.area || 'Escolher', () => abre(dp)), ts.length ? lin('mic', '#6a5ae0', 'Outros jeitos de falar', (q.apelidos || []).join(', ') || 'Nenhum', () => abre(dp)) : null,
        id && Casa.itens.has(id) ? lin('pin', '#c98a0c', 'No Meu deck', '', null, seletor(noMeuDeck(id), 'No Meu deck', async () => { await poeMeuDeck([id], !noMeuDeck(id)); Jan.pinta(false); })) : null,
        id && Casa.itens.has(id) ? lin('olhofora', '#5F6B8A', 'Ocultar neste PC', 'Sai das listas da Casa daqui', null, seletor(id in est.config.ocultos, 'Ocultar neste PC', async () => { await ocultar(id, !(id in est.config.ocultos)); Jan.pinta(false); })) : null) : null,
      v || a.fundo ? grupoJ(a.nome, v ? ts.filter((x) => x !== t).map((x) => lin('bulb', x.sem_nome ? '#5F6B8A' : '#c98a0c', x.sem_nome ? 'Tecla ' + x.dp : x.nome, `Tecla ${x.dp} · ${x.uso === 'nao' ? 'não liga nada' : x.sem_nome ? 'toque para dar nome' : x.area || 'Sem cômodo'}`, () => abre(x.dp))) : null, v ? lin('etiqueta', '#5F6B8A', a.tipo === 'int' ? 'Nome do interruptor' : 'Nome do aparelho', a.nome, () => Jan.vai('nomeap', { ref: a.ref })) : null,
        a.fundo ? lin('sun', '#5F6B8A', 'Luz de fundo das teclas', 'Para achar no escuro', null, seletor(a.fundo.v, 'Luz de fundo das teclas', () => pedeApar({ faz: 'testa', ref: a.ref, dp: a.fundo.dp, v: !a.fundo.v }))) : null) : null,
      (a.esperando || []).length ? grupoJ('Sem tecla, esperando', a.esperando.map((x) => lin('bulb', '#5F6B8A', x.nome, 'Dê este nome a uma tecla, ou tire da lista', null, bt('Tirar', async () => { if (await pergunta(`Tirar “${x.nome}” da lista?`, 'A luz some da casa e da voz.', [['sim', 'Tirar', true]])) pedeApar({ faz: 'esquece', ref: a.ref, num: x.num, certeza: true }); })))) : null,
      grupoJ('Problemas', a.trocado ? lin('desfaz', '#5F6B8A', 'Desfazer a troca', 'Volta a usar o aparelho antigo', async () => { if (await pergunta('Desfazer a troca?', 'A casa volta a usar o aparelho antigo.', [['sim', 'Desfazer', true]]) && (await pedeApar({ faz: 'desfaz', ref: a.ref, certeza: true })).ok) recado('Troca desfeita'); }) : null,
        lin('trocaap', '#6a5ae0', 'Substituir por outro', 'Pareou de novo ou comprou um novo? O nome fica', () => Jan.vai('codigo', { lugar: a.ref })), lin('ajusta', '#5F6B8A', 'Está com o tipo errado', 'Hoje: ' + tipoAp(a.tipo)[0], () => Jan.vai('tipo', { ref: a.ref })),
        a.tipo === 'cor' ? lin('troca', '#5F6B8A', 'Inverter o sentido', 'Se abre quando você manda fechar', null, seletor(a.inverte, 'Inverter o sentido', () => faz({ inverte: !a.inverte }))) : null),
      grupoJ('', lin('lixo', '#B5443C', 'Tirar da casa', 'No app da Tuya ele continua', () => tiraAp(a)))] };
  },
};
// ---- nome, cômodo e jeitos de falar, de uma tecla ou do aparelho inteiro
const usosAp = [['luz', 'Luz'], ['tomada', 'Tomada'], ['nao', 'Nada']];
// nome ou apelido que já é de outra luz: a voz teria de perguntar qual
function donoAp(ref, dp, nomes) { const n = nomes.map((s) => chao(s).trim()).filter(Boolean); for (const a of Apar.d.aparelhos || []) for (const t of teclasAp(a)) if (t.uso !== 'nao' && !(a.ref === ref && (!dp || t.dp === dp)) && [t.nome, ...(t.apelidos || [])].some((x) => n.includes(chao(x).trim()))) return t.nome; return ''; }
const rascunhoAp = (a, dp) => { const t = (dp ? teclasAp(a).find((x) => x.dp === dp) : teclasAp(a)[0]) || {}; return { nome: dp ? (t.sem_nome ? '' : t.nome || '') : t.nome && !t.sem_nome ? t.nome : a.pronto || !teclasAp(a).length ? a.nome || '' : '', area: (dp ? t.area : a.area || t.area) || '', fala: (t.apelidos || []).join(', '), uso: t.uso || '' }; };
// o pedido certo para a caixinha: por tecla, ou do aparelho quando ele tem uma só
function pedidoNome(a, dp, f) {
  const nome = f.nome.trim(), t = { nome, area: f.area, apelidos: f.fala, ...(f.uso ? { uso: f.uso } : {}) }; if (dp) return { faz: 'configura', ref: a.ref, teclas: { [dp]: t } };
  const so = teclasAp(a)[0]; return { faz: 'configura', ref: a.ref, nome, area: f.area, ...(so ? { teclas: { [so.dp]: { ...t, nome: '', area: '' } } } : {}) };
}
function camposNome(a, dp, f, aoEnter) {
  const dono = el('span', { class: 'sub alertaj', role: 'status' }), confere = () => { const x = teclasAp(a).length && f.uso !== 'nao' && donoAp(a.ref, dp, [f.nome, ...f.fala.split(',')]); dono.textContent = x ? `“${x}” já é outra luz. Por voz, ele vai perguntar qual das duas.` : ''; dono.hidden = !x; }; f.mudou = confere;
  const chips = el('div', { class: 'linha quebra junta' }), outro = campoJ('Outro cômodo', f, 'area', 'Ex.: Varanda'), pinta = () => { const l = comodosAp(); chips.replaceChildren(...l.map((c) => pilula(c, f.area === c, () => { f.area = f.area === c ? '' : c; f.outro = false; pinta(); })), pilula('Outro', f.outro || (!!f.area && !l.includes(f.area)), () => { f.outro = !f.outro; if (f.outro) f.area = ''; pinta(); if (f.outro) outro.querySelector('input').focus(); })); outro.hidden = !(f.outro || (!!f.area && !l.includes(f.area))); outro.querySelector('input').value = f.area; }; pinta(); confere();
  return [campoJ('Nome', f, 'nome', a.tipo === 'tom' || f.uso === 'tomada' ? 'Ex.: Cafeteira' : a.tipo === 'cor' ? 'Ex.: Cortina da sala' : a.tipo === 'cam' ? 'Ex.: Câmera da garagem' : 'Ex.: Varanda', { foco: true, aoEnter }), dono, el('span', { class: 'sub' }, 'Cômodo'), chips, outro, teclasAp(a).length ? campoJ('Outros jeitos de falar, separados por vírgula', f, 'fala', 'Ex.: balcão, bancada', { max: 120, aoEnter }) : null];
}
const testaAp = (a, t, sub) => lin('dedo', '#6a5ae0', 'Testar', sub, null, seletor(t.v === true, 'Testar', () => (a.ligado ? testaCerto({ faz: 'testa', ref: a.ref, dp: t.dp, v: !(((aparRef(a.ref) || a).teclas || []).find((x) => x.dp === t.dp) || t).v }) : recado('O aparelho não está respondendo.'))));
PAG.tecla = {
  chave: (d) => { const a = aparRef(d.ref), t = a && (teclasAp(a).find((x) => x.dp === d.dp) || teclasAp(a)[0]); return [!!a, t && t.v, a && a.ligado]; },
  faz: (d) => {
    const a = aparRef(d.ref); if (!a) return sumiuAp(); const t = d.dp ? teclasAp(a).find((x) => x.dp === d.dp) : teclasAp(a)[0], f = (d.f = d.f || rascunhoAp(a, d.dp)), comUso = !!t && ['int', 'tom', 'out'].includes(a.tipo);
    const guarda = async () => { if (!f.nome.trim() && f.uso !== 'nao') return recado('Escreva um nome.'); if ((await pedeApar(pedidoNome(a, d.dp, f))).ok) { recado('Guardado'); Jan.volta(); } };
    return { t: d.dp ? 'Tecla ' + d.dp : tipoAp(a.tipo)[0], s: a.nome, corpo: [el('div', { class: 'cartao' }, camposNome(a, d.dp, f, guarda), comUso ? [el('span', { class: 'sub' }, 'O que ' + (d.dp ? 'esta tecla' : 'ele') + ' liga'), segm(usosAp.map(([k, l]) => [k, null, l]), f.uso, (k) => { f.uso = k; Jan.pinta(false); })] : null), t ? grupoJ('', testaAp(a, t, 'Ligou a certa?')) : null], pe: [acaoJ('Guardar', guarda, true)] };
  },
};
PAG.nomeap = { chave: (d) => !!aparRef(d.ref), faz: (d) => { const a = aparRef(d.ref); if (!a) return sumiuAp(); d.nome = d.nome === undefined ? a.nome : d.nome; const g = async () => { if (!d.nome.trim()) return recado('Escreva um nome.'); if ((await pedeApar({ faz: 'configura', ref: a.ref, nome: d.nome.trim() })).ok) Jan.volta(); }; return { t: a.tipo === 'int' ? 'Nome do interruptor' : 'Nome do aparelho', s: 'As luzes dele não mudam de nome', corpo: [el('div', { class: 'cartao' }, campoJ('Nome', d, 'nome', '', { foco: true, aoEnter: g }))], pe: [acaoJ('Guardar', g, true)] }; } };
PAG.tipo = { chave: (d) => (aparRef(d.ref) || {}).tipo, faz: (d) => { const a = aparRef(d.ref); if (!a) return sumiuAp(); return { t: 'O que é este aparelho?', s: nomeAp(a), corpo: [el('div', { class: 'gq dupla' }, Object.entries(TIPOSAP).map(([k, [n, ic]]) => el('button', { type: 'button', class: 'grandej' + (k === a.tipo ? ' on' : ''), 'aria-pressed': String(k === a.tipo), onclick: async () => { if (k === a.tipo || (await pedeApar({ faz: 'configura', ref: a.ref, tipo: k })).ok) Jan.volta(); } }, icone(ic, 26), dois(n, '')))), nota('Ao mudar o tipo, os nomes das teclas são refeitos.')] }; } };
