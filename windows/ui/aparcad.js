// Cadastro pela janela da Casa: adicionar e substituir. O PC pede e mostra; quem fala com a Tuya e guarda as chaves é a caixinha
const cadAp = () => (Apar.d && Apar.d.cadastro) || {}, passoCod = (lugar) => (lugar ? passosJ(1, 3) : passosJ(1, 4)), noLugar = (ref) => 'No lugar de: ' + (aparRef(ref) ? nomeAp(aparRef(ref)) : 'aparelho');
function abreCadastro(lugar) { const c = cadAp(); if (c.ativo && c.meu) Jan.abre('cadastro', { lugar: c.lugar || '', visto: true }); else Jan.abre('codigo', { lugar: lugar || '' }); }
async function comecaCad(d, mesmo) {
  const cod = (d.cod || '').trim(); if (!cod) return recado('Digite o código de usuário.'); const v0 = Apar.d.v, r = await pedeApar({ faz: 'comeca', codigo: cod, ...(d.lugar ? { lugar: d.lugar } : {}), ...(mesmo ? { mesmo_assim: true } : {}) });
  if (!Jan.d) { if (r.ok) app.aparelhosFaz({ faz: 'cancela' }).catch(() => {}); return; } // fechou a janela enquanto esperava
  if (r.ocupado) return Jan.troca('ocupado', { ...d, onde: r.ocupado }); if (!r.ok) return; Jan.cadastro = true; Jan.troca('cadastro', { cod, lugar: d.lugar, v0, desde: Date.now() });
}
PAG.codigo = {
  chave: (d) => { const c = cadAp(); return [aparOk(), !d.mesmo && c.ativo && !c.meu ? c.onde : '']; },
  faz: (d) => {
    const c = cadAp(); if (c.ativo && !c.meu && !d.mesmo) { setTimeout(() => Jan.d && Jan.troca('ocupado', { ...d, onde: c.onde }), 0); }
    const vai1 = () => comecaCad(d, d.mesmo), passos = d.lugar ? ['Pareie o novo no app Tuya ou Smart Life, na mesma conta', 'Copie o Código de usuário, em Eu, Conta e segurança'] : ['Abra o app Tuya ou Smart Life', 'Toque em Eu e depois na engrenagem', 'Entre em Conta e segurança', 'Copie o Código de usuário'];
    return { t: d.lugar ? 'Substituir aparelho' : 'Adicionar aparelho', s: d.lugar ? noLugar(d.lugar) : 'Passo 1 de 4', corpo: [passoCod(d.lugar), d.erro ? recadoJ('alerta', d.erroT || 'Esse código não funcionou', d.erro, 'erro1') : null,
      el('div', { class: 'cartao' }, el('strong', {}, 'No celular, pegue o seu código'), el('ol', { class: 'passosn' }, passos.map((p) => el('li', {}, p))), campoJ('Código de usuário', d, 'cod', 'Digite ou cole aqui', { max: 60, foco: true, aoEnter: vai1 })),
      grupoJ('', d.lugar ? lin('star', '#2FA866', 'Nada se perde', 'Nome, cômodo, Meu deck e pedidos por voz continuam iguais') : lin('lock', '#2FA866', 'Fica tudo dentro de casa', 'A internet só entra agora, para achar os aparelhos'))], pe: [acaoJ(d.erro ? 'Tentar de novo' : 'Continuar', vai1, true)] };
  },
};
PAG.ocupado = {
  chave: () => cadAp().ativo, faz: (d) => {
    let certo = false; const b = bt('Começar aqui', () => { if (!certo) { certo = true; b.lastChild.textContent = 'Toque de novo'; setTimeout(() => { certo = false; if (b.isConnected) b.lastChild.textContent = 'Começar aqui'; }, 4000); return; } if (d.cod) { b.disabled = true; comecaCad(d, true); } else Jan.troca('codigo', { ...d, mesmo: true }); }, null, true);
    return { t: d.lugar ? 'Substituir aparelho' : 'Adicionar aparelho', corpo: [vazioJ('ampulheta', '#6a5ae0', d.onde === 'computador' ? 'Já estão adicionando em outro computador' : 'Já estão adicionando na caixinha', 'Só dá para fazer um cadastro por vez. Espere terminar, ou comece por aqui e o de lá é cancelado.')], pe: [bt('Voltar para a Casa', () => Jan.fecha()), b] };
  },
};
// ---- do QR ao fim: a caixinha diz em que passo está
PAG.cadastro = {
  chave: (d) => { const c = cadAp(); return [d.v0 && Apar.d && Apar.d.v === d.v0 ? 0 : [c.ativo, c.meu, c.fase, c.qr, c.achados, c.troca, c.erro], aparOk()]; },
  faz: (d) => {
    const c = cadAp(), espera = !!d.v0 && Apar.d && Apar.d.v === d.v0; Jan.cadastro = true; const cancela = async () => { Jan.cadastro = false; await app.aparelhosFaz({ faz: 'cancela' }).catch(() => {}); if (Jan.d) Jan.troca('codigo', { cod: d.cod, lugar: d.lugar }); };
    if (!espera && c.ativo && c.meu) d.visto = true; if (!espera && c.fase) d.fase = c.fase;
    if (!espera && (!c.ativo || !c.meu) && Apar.d && Apar.d.ok) { // acabou: por erro, por tempo ou porque alguém começou em outro lugar
      if (c.erro) { Jan.cadastro = false; const venceu = /venceu|tempo/i.test(c.erro); setTimeout(() => Jan.d && Jan.troca('codigo', { cod: d.cod, lugar: d.lugar, erro: venceu ? 'Ele vale por dez minutos. Toque em Tentar de novo para pedir outro.' : c.erro, erroT: venceu ? 'O QR venceu' : d.fase === 'busca' || d.fase === 'achados' ? 'Não deu certo' : '' }), 0); return { t: 'Escaneie com o celular', corpo: [] }; }
      if (d.visto) { Jan.cadastro = false; return { t: 'Cadastro cancelado', corpo: [vazioJ('info', '#5F6B8A', 'O cadastro parou', c.ativo ? 'Alguém começou outro na ' + (c.onde === 'computador' ? 'tela de outro computador.' : 'caixinha.') : 'Nada foi mudado. Dá para começar de novo.')], pe: [bt('Começar de novo', () => Jan.troca('codigo', { cod: d.cod, lugar: d.lugar }), null, true)] }; }
    }
    const fase = espera || !c.ativo ? 'pede' : c.fase, lugar = d.lugar || c.lugar; if (lugar) d.lugar = lugar;
    if (fase === 'achados') return lugar ? escolheAp(d, c, cancela) : achadosAp(d, c, cancela); if (fase === 'confere') return confereAp(d, c); if (fase === 'trocado') return trocadoAp(d, c);
    const qr = fase === 'qr' && c.qr; return { t: 'Escaneie com o celular', s: lugar ? noLugar(lugar) : 'Passo 2 de 4', volta: cancela, corpo: [lugar ? passosJ(1, 3) : passosJ(2, 4), el('div', { class: 'cartao qrcx' }, qr ? qrCode(c.qr) : el('div', { class: 'qrc qrespera' }, icone('ampulheta', 40)), el('strong', {}, qr ? 'Esperando o celular…' : fase === 'busca' ? 'Buscando seus aparelhos…' : 'Preparando o QR…'),
      el('span', { class: 'sub' }, qr ? 'No app da Tuya, toque no + e em Escanear. Aponte para este QR, na tela do computador, e confirme no celular.' : fase === 'busca' ? 'Pode soltar o celular.' : 'Leva alguns segundos.'))] };
  },
};
const linhaAch = (x, sub, ...r) => [tipoAp(x.tipo)[1], tipoAp(x.tipo)[2], x.nome, sub, ...r];
const escolhida = (l, on, f, um) => { const b = lin(l[0], l[1], l[2], l[3], f); b.lastChild.replaceWith(marcaJ(on, um)); b.setAttribute('aria-pressed', String(on)); return b; };
function achadosAp(d, c, cancela) {
  const l = c.achados || [], novos = l.filter((x) => x.pode && !x.guardado), velhos = l.filter((x) => x.guardado).length, nao = l.filter((x) => !x.pode && !x.guardado), base = { t: 'Escolha os aparelhos', s: 'Passo 3 de 4', volta: cancela };
  if (!novos.length) return { ...base, corpo: [passosJ(3, 4), vazioJ('nada', '#5F6B8A', 'Nenhum aparelho novo', (velhos ? 'Os que você tem na conta já estão na Casa. ' : '') + 'Se falta um, veja no app da Tuya se ele está pareado nesta conta.'), nao.length ? grupoJ('Não dá para usar', nao.map((x) => lin(...linhaAch(x, x.motivo || (x.central ? 'Fica atrás de uma central: ainda não dá' : 'Não aceita falar direto com a caixinha'))))) : null], pe: [bt('Voltar para a Casa', () => Jan.fecha(), null, true)] };
  if (!d.marcados) d.marcados = new Set(); if (!d.mexeu) for (const x of novos) if (x.rede) d.marcados.add(x.ref); const sel = novos.filter((x) => d.marcados.has(x.ref)), n = sel.length; // quem está na rede já vem marcado
  const guarda = async () => { const r = await pedeApar({ faz: 'guarda', refs: sel.map((x) => x.ref) }); if (!r.ok) { if (r.acabou) recado(r.erro); return; } Jan.cadastro = false; const fila = r.novos && r.novos.length ? r.novos : sel.map((x) => x.ref); if (Jan.d) Jan.troca('nomear', { fila, ix: 0 }); }, b = acaoJ(n ? 'Adicionar ' + n : 'Marque um aparelho', guarda, true); b.disabled = !n;
  return { ...base, corpo: [passosJ(3, 4), grupoJ('Prontos para usar', novos.map((x) => escolhida(linhaAch(x, tipoAp(x.tipo)[0] + (x.rede ? '' : ' · desligado ou longe do Wi-Fi')), d.marcados.has(x.ref), () => { d.mexeu = true; d.marcados.has(x.ref) ? d.marcados.delete(x.ref) : d.marcados.add(x.ref); Jan.pinta(false); }))),
    velhos ? grupoJ('Já estão na Casa', lin('check', '#2FA866', velhos + (velhos === 1 ? ' aparelho' : ' aparelhos'), 'Nada muda neles')) : null, nao.length ? grupoJ('Não dá para usar', nao.map((x) => lin(...linhaAch(x, x.motivo || (x.central ? 'Fica atrás de uma central: ainda não dá' : 'Não aceita falar direto com a caixinha'))))) : null], pe: [b] };
}
// ---- dar nome, um por um
PAG.nomear = {
  chave: (d) => { const a = aparRef(d.fila[d.ix]); return [!!a, a && [a.tipo, a.conhecido, a.ligado, a.estado, a.inverte, a.apertou, a.nome, teclasAp(a).map((t) => [t.dp, t.nome, t.area, t.sem_nome, t.uso, t.v])]]; },
  faz: (d) => {
    const ref = d.fila[d.ix], a = aparRef(ref), de = d.fila.length, ult = d.ix >= de - 1, s = d.solto ? 'Falta dar nome' : `Passo 4 de 4${de > 1 ? ` · aparelho ${d.ix + 1} de ${de}` : ''}`, passos = d.solto ? null : passosJ(4, 4);
    if (!a) return { t: 'Aparelho novo', s, corpo: [passos, recadoJ('ampulheta', 'Esperando o aparelho aparecer', 'Leva alguns segundos.')], pe: [bt(ult ? 'Fechar' : 'Ir ao próximo', () => (ult ? Jan.fecha() : Jan.troca('nomear', { ...d, ix: d.ix + 1 })))] };
    const v = variasAp(a) || a.tipo === 'out', fs = (d.fs = d.fs || {}), f = (fs[ref] = fs[ref] || rascunhoAp(a, '')), ap = a.apertou || {}, vz = (d.vz = d.vz || {}); if (!(ref in vz)) vz[ref] = ap.vez; if (!v && !f.uso && teclasAp(a)[0]) f.uso = teclasAp(a)[0].uso;
    const segue = async () => { if (!v && !f.nome.trim()) return recado('Escreva um nome.'); const r = await pedeApar(v ? { faz: 'configura', ref, pronto: true } : { ...pedidoNome(a, '', f), pronto: true }); if (!r.ok || !Jan.d) return; if (!ult) Jan.troca('nomear', { ...d, ix: d.ix + 1 }); else if (d.solto) { recado('Guardado'); Jan.volta(); } else Jan.troca('pronto', { refs: d.fila }); };
    const n = teclasAp(a).length, t = tipoAp(a.tipo);
    return { t: a.nome, s, fim: a.tipo === 'cam' ? null : mantemAp(ref), ...(d.ix ? { volta: () => Jan.troca('nomear', { ...d, ix: d.ix - 1 }) } : {}), corpo: [passos, grupoJ('', lin(t[1], t[2], a.tipo === 'int' && n > 1 ? `É um interruptor de ${n} teclas` : t[3], a.conhecido ? 'A caixinha descobriu sozinha' : 'Confira se está certo', null, bt('Trocar', () => Jan.vai('tipo', { ref })))),
      !a.ligado && a.tipo !== 'cam' ? recadoJ('ampulheta', 'Esperando o aparelho responder', a.fora ? a.estado + '. Veja se ele está ligado e no Wi-Fi da casa.' : 'Leva alguns segundos.') : null,
      v ? [n ? el('h3', {}, 'Dê nome a cada tecla') : null, n ? nota('Aperte a tecla na parede: ela acende aqui embaixo.') : null, n ? grupoJ('', teclasAp(a).map((k) => { const l = lin('bulb', k.sem_nome ? '#5F6B8A' : '#c98a0c', k.sem_nome ? 'Tecla ' + k.dp : k.nome, k.sem_nome ? 'Toque para dar nome' : `Tecla ${k.dp} · ${k.uso === 'nao' ? 'não liga nada' : k.area || 'Sem cômodo'}`, () => Jan.vai('tecla', { ref, dp: k.dp }), ap.dp === k.dp && ap.vez !== vz[ref] ? tag('você apertou', 'certo') : null); if (k.v === true) l.classList.add('acesa'); return l; })) : null,
        grupoJ('', lin('etiqueta', '#5F6B8A', a.tipo === 'int' ? 'Nome do interruptor' : 'Nome do aparelho', a.nome, () => Jan.vai('nomeap', { ref })))]
        : [el('h3', {}, 'Nome e cômodo'), el('div', { class: 'cartao' }, camposNome(a, '', f, segue)), n === 1 ? grupoJ('', testaAp(a, teclasAp(a)[0], 'É este mesmo?')) : null]], pe: [acaoJ(ult ? 'Guardar' : 'Guardar e ir ao próximo', segue, true)] };
  },
};
const novosCasa = new Set(); // contorno em quem acabou de entrar, até o primeiro toque
document.addEventListener('pointerdown', () => { if (!novosCasa.size || Jan.d) return; novosCasa.clear(); for (const q of document.querySelectorAll('.quadrinho.novo0')) q.classList.remove('novo0'); });
const marcaNovos = () => { for (const id of novosCasa) for (const q of document.querySelectorAll(`main .quadrinho[data-id="${id}"]`)) { q.classList.add('novo0'); if (!marcaNovos.foi) { marcaNovos.foi = true; q.scrollIntoView({ block: 'center' }); } } };
PAG.pronto = {
  chave: (d) => d.refs.map((r) => aparRef(r)).filter(Boolean).map((a) => [a.nome, idsAp(a), semNomeAp(a).length]),
  faz: (d) => {
    const l = d.refs.map(aparRef).filter(Boolean), ids = l.flatMap((a) => idsAp(a)).filter((id, i, t) => t.indexOf(id) === i && !(id.startsWith('sensor.') && t.length > 1)), falta = l.filter((a) => semNomeAp(a).length), todos = ids.length > 0 && ids.every(noMeuDeck);
    return { t: 'Pronto', s: 'Já estão na Casa', volta: () => Jan.fecha(), corpo: [recadoJ('check', d.refs.length > 1 ? d.refs.length + ' aparelhos novos na Casa' : 'Aparelho novo na Casa', 'Também já aparecem na tela da caixinha e já atendem por voz.', 'certo1'), ids.length ? el('div', { class: 'gq dupla' }, ids.map((id) => quadro(id))) : nota('Eles aparecem na Casa em alguns segundos.'),
      ids.length ? grupoJ('', lin('pin', '#c98a0c', todos ? 'Estão no Meu deck' : 'Pôr também no Meu deck', todos ? 'Dá para tirar quando quiser' : 'Ficam à mão, na primeira aba da Casa', null, seletor(todos, 'Pôr no Meu deck', async () => { await poeMeuDeck(ids, !todos); Jan.pinta(false); }))) : null,
      falta.length ? grupoJ('', lin('edita', '#3b86dc', 'Falta dar nome a algumas teclas', 'Pode ser depois: fica um aviso na Casa', () => Jan.vai('nomear', { fila: [falta[0].ref], ix: 0, solto: true }))) : null],
      pe: [bt('Adicionar outro', () => Jan.troca('codigo', {})), bt('Ver na Casa', () => { ids.forEach((x) => novosCasa.add(x)); marcaNovos.foi = false; Jan.fecha(); casaVer = 'tudo'; localStorage.setItem('casaVer', 'tudo'); filtro = 'tudo'; buscaCasa = ''; vai('casa'); }, null, true)] };
  },
};
// ---- substituir
function escolheAp(d, c, cancela) {
  const l = c.achados || [], peso = (x) => ({ modelo: 0, tipo: 1 })[x.igual] ?? 2, servem = l.filter((x) => !x.motivo).sort((x, y) => peso(x) - peso(y)), nao = l.filter((x) => x.motivo); if (!servem.some((x) => x.ref === d.novo)) d.novo = servem.length === 1 ? servem[0].ref : '';
  const b = acaoJ('Continuar', async () => { const r = await pedeApar({ faz: 'escolhe', novo: d.novo }); if (!r.ok && r.acabou) recado(r.erro); }, true); b.disabled = !d.novo;
  return { t: 'Qual entra no lugar?', s: noLugar(d.lugar), volta: cancela, corpo: [passosJ(2, 3), servem.length ? grupoJ('Servem', servem.map((x) => escolhida(linhaAch(x, x.igual === 'modelo' ? 'Do mesmo modelo' : x.igual ? 'Do mesmo tipo' : tipoAp(x.tipo)[0]), d.novo === x.ref, () => { d.novo = x.ref; Jan.pinta(false); }, true))) : vazioJ('nada', '#5F6B8A', 'Nenhum aparelho novo serve', 'Confira no app da Tuya se ele já está pareado, ligado e no Wi-Fi da casa. Depois volte e peça outro QR.'),
    nao.length ? grupoJ('Não servem', nao.map((x) => lin(...linhaAch(x, x.motivo)))) : null], pe: servem.length ? [b] : [] };
}
const FALTA = { brilho: 'brilho', tom: 'tom de branco', cor: 'cor', consumo: 'medidor de consumo' };
function confereAp(d, c) {
  const t = c.troca || {}, a = aparRef(t.ref || d.lugar) || { nome: 'Aparelho', tipo: t.tipo }, luzes = t.luzes || [], novas = t.teclas || []; if (d.doMotor !== JSON.stringify(t.mapa)) { d.doMotor = JSON.stringify(t.mapa); d.mapa = { ...(t.mapa || {}) }; }
  const varias = luzes.length > 1 || novas.length > 1, us = luzes.map((l) => d.mapa[l.num]).filter(Boolean), repete = new Set(us).size !== us.length, uma = luzes.length ? d.mapa[luzes[0].num] || '' : novas[0] || '', falta = (t.falta || []).map((k) => FALTA[k] || k), acesa = (dp) => (t.acesas || []).includes(dp);
  const lado = (tipo, nome, sit, ok) => el('div', {}, bola(tipoAp(tipo)[1], '', ok ? tipoAp(tipo)[2] : '#5F6B8A'), el('strong', {}, nome), el('span', { class: 'sub ' + (ok ? 'certo' : 'erro') }, sit)), prova = (dp, sub) => lin('dedo', '#6a5ae0', varias ? 'Testar a tecla ' + dp : 'Teste antes de trocar', sub, null, seletor(acesa(dp), 'Testar a tecla ' + dp, () => (t.ligado ? testaCerto({ faz: 'prova', dp, v: !acesa(dp) }) : recado('O aparelho novo não está respondendo.'))));
  const b = acaoJ('Trocar', async () => { const r = await pedeApar({ faz: 'troca', mapa: d.mapa, certeza: true }); if (!r.ok && r.acabou) recado(r.erro); }, true); b.disabled = !t.ligado || repete;
  return { t: 'Confira a troca', s: 'Nada mudou ainda', volta: () => pedeApar({ faz: 'escolhe', novo: '' }), corpo: [passosJ(3, 3), el('div', { class: 'cartao trocaj' }, lado(a.tipo, nomeAp(a), a.estado || 'Fora do ar', a.ligado), icone('seta', 28), lado(t.tipo, t.nome || 'Aparelho novo', t.estado || (t.ligado ? 'Respondendo' : 'Procurando…'), t.ligado)),
    t.ligado && falta.length ? recadoJ('alerta', 'O novo não tem ' + falta.join(' nem '), 'O resto continua funcionando.') : null, t.ligado && novas.length < luzes.length ? recadoJ('alerta', `O novo tem ${novas.length} ${novas.length === 1 ? 'tecla' : 'teclas'}, e aqui são ${luzes.length} luzes`, 'Escolha qual luz fica sem tecla. Ela não some: espera uma tecla.') : null,
    t.ligado && varias && luzes.length ? [el('h3', {}, 'Qual tecla nova acende cada luz?'), el('div', { class: 'cartao' }, luzes.map((l) => el('div', { class: 'pilha junta' }, el('strong', {}, l.nome), el('div', { class: 'linha quebra junta' }, [...novas.map((n) => [n, 'Tecla ' + n]), ['', 'Sem tecla']].map(([n, r]) => { const p = pilula(r, (d.mapa[l.num] || '') === n, () => { d.mapa[l.num] = n; Jan.pinta(false); }); p.setAttribute('aria-label', l.nome + ': ' + r); return p; })))))] : null,
    repete ? recadoJ('alerta', 'Duas luzes na mesma tecla', 'Escolha uma tecla diferente para cada luz.', 'erro1') : null,
    grupoJ('', varias ? novas.map((n) => prova(n, 'Veja qual luz acende')) : uma ? prova(uma, 'Ligou o aparelho certo?') : null, lin('check', '#2FA866', 'Continua igual', luzes.length > 1 ? 'Os nomes, os cômodos e a voz de todas as luzes' : `Nome “${nomeAp(a)}”, cômodo, Meu deck e voz`), (t.tem || []).length ? lin('sun', '#c98a0c', 'O novo faz', t.tem.join(', ')) : null)], pe: [b] };
}
function trocadoAp(d, c) {
  const t = c.troca || {}, a = aparRef(t.ref || d.lugar), ids = a ? idsAp(a).filter((id, i, l) => !(id.startsWith('sensor.') && l.length > 1)) : [], fim = async () => { Jan.cadastro = false; await app.aparelhosFaz({ faz: 'cancela' }).catch(() => {}); Jan.fecha(); };
  return { t: 'Pronto', volta: fim, corpo: [recadoJ('check', t.mesma ? 'Era o mesmo aparelho' : 'Troca feita', t.mesma ? 'Já está tudo funcionando de novo. Não precisou escolher nada.' : `O aparelho novo agora é “${a ? nomeAp(a) : t.nome}”.`, 'certo1'), ids.length ? el('div', { class: 'gq dupla' }, ids.map((id) => quadro(id))) : null,
    grupoJ('', lin('mic', '#6a5ae0', a && (a.esperando || []).length ? 'Por voz' : 'Por voz, nada muda', a && (a.esperando || []).length ? 'As que têm tecla continuam iguais. As outras não acendem por enquanto' : 'Os nomes são os mesmos, então os pedidos continuam valendo'), t.mesma ? null : lin('desfaz', '#5F6B8A', 'Mudou de ideia?', 'Dá para desfazer depois, na engrenagem do aparelho'))],
    pe: [t.mesma || !a ? null : acaoJ('Desfazer', async () => { if (!(await pergunta('Desfazer a troca?', 'A casa volta a usar o aparelho antigo.', [['sim', 'Desfazer', true]]))) return; if ((await pedeApar({ faz: 'desfaz', ref: a.ref, certeza: true })).ok) { recado('Troca desfeita'); await fim(); } }), acaoJ('Concluir', fim, true)] };
}
