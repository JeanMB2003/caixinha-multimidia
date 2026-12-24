// Assistente de voz: conversa por texto, voz da caixinha, pessoas e o assistente com o microfone deste PC. O teste de cada serviço fica em Serviços
const IA_OUVE = ['ia_palavra', 'ia_filtro', 'ia_whisper', 'ia_voz', 'ia_cadastro'], IA_PENSA = ['ia_ollama', 'ia_ponte', 'ia_busca'];
const SEM_PALAVRA = 'no_wake_word', GRAUS = [[0.5, 'Fácil'], [0.7, 'Normal'], [0.85, 'Exigente']];
// o nome bonito de uma palavra de ativação, igual ao da caixinha (qml/ajustes/Palavras.js)
const nomePalavra = (o) => { if (!o || o === SEM_PALAVRA) return 'Nenhuma'; const s = o.replace(/^.* - /, '').replace(' (OWW)', '').replace(/_/g, ' ').replace(/\bquiron\b/i, 'Quíron').replace(/(^|\s)\S/g, (c) => c.toUpperCase()); return s; };
const naIA = () => tela === 'ia', conversas = [];
const deslize = (rotulo, v, min, max, f, un = '%') => { let e; return barraCheia(null, rotulo, (x) => { clearTimeout(e); e = setTimeout(() => f(x), 250); }, { min, max, valor: Math.round(v), un }); };
// sit(v): avisa a página de como ela está; v nulo quer dizer que a voz não respondeu
function vozCaixinha(sit) {
  const d = el('div', { class: 'pilha' }, nota('Consultando…'));
  const pinta = async () => {
    const v = await app.voz().catch(() => ({})); if (!d.isConnected) return; const veio = !!(v.palavra || v.volume); sit(veio ? v : null); if (!veio) return d.replaceChildren(nota(cxOk() ? 'A voz da caixinha não respondeu agora.' : 'Conecte a caixinha para mudar a voz.'));
    const poe = (k, x) => app.vozPoe(k, x).then(() => setTimeout(pinta, 700)).catch(falha), pal = v.palavra && v.palavra.v, acorda = !!pal && pal !== SEM_PALAVRA; if (acorda) localStorage.setItem('palavra', pal);
    const esc = (k, rot, ops) => { const s = el('select', { 'aria-label': rot, onchange: () => poe(k, s.value) }, ops.map(([o, l]) => el('option', { value: o }, l))); s.value = v[k].v; return s; };
    const volta = () => { const g = localStorage.getItem('palavra'), o = v.palavra.ops || []; poe('palavra', acorda ? SEM_PALAVRA : o.includes(g) ? g : o.find((x) => /quiron|kronos/i.test(x)) || o.find((x) => x !== SEM_PALAVRA)); };
    const grau = v.sens && GRAUS.reduce((m, g) => (Math.abs(g[0] - v.sens.v) < Math.abs(m - v.sens.v) ? g[0] : m), 0.7);
    d.replaceChildren(...[
      v.palavra && item('onda', 'Chamar pelo nome', acorda ? `Diga “${nomePalavra(pal)}”` : 'Desligado', seletor(acorda, 'Chamar pelo nome', volta)),
      v.palavra && item('balao', 'Palavra', '', esc('palavra', 'Palavra de ativação', [...(v.palavra.ops || []).filter((x) => x !== SEM_PALAVRA), SEM_PALAVRA].map((x) => [x, nomePalavra(x)]))),
      acorda && v.sens && item('ouvido', 'Atende com que facilidade', '', escolhe('Atende com que facilidade', GRAUS, grau, (x) => poe('sens', x))),
      v.fim && item('relog', 'Espera você terminar', '', esc('fim', 'Espera você terminar', [['aggressive', 'Rápido'], ['default', 'Normal'], ['relaxed', 'Com calma']])),
      v.ruido && item('vol', 'Redução de ruído', 'Ventilador e chiado', esc('ruido', 'Redução de ruído', [['Off', 'Desligada'], ['Low', 'Leve'], ['Medium', 'Média'], ['High', 'Alta'], ['Max', 'Máxima']])),
      v.pensa && item('nota', 'Som enquanto pensa', '', seletor(v.pensa.v === 'on', 'Som enquanto pensa', () => poe('pensa', v.pensa.v !== 'on'))),
      v.mudo && item('mic', 'Microfone da caixinha', v.mudo.v === 'on' ? 'Desligado, nada escuta' : 'Ligado', seletor(v.mudo.v !== 'on', 'Microfone da caixinha', () => poe('mudo', v.mudo.v !== 'on'))),
      v.volume && [nota('Volume do microfone'), deslize('Volume do microfone', Number(v.volume.v), 10, 100, (x) => poe('volume', x))],
    ].flat().filter(Boolean));
  }; pinta(); return d;
}
function pessoasIA() {
  const d = el('div', { class: 'pilha' }, nota(cxOk() ? 'Consultando…' : 'Conecte a caixinha.')); if (!cxOk()) return d;
  const pinta = (r) => { const e = r.estado; if (!e) return d.replaceChildren(nota('O cadastro de vozes não respondeu.')); const ch = (k, n, a, b) => item(n, a, b, seletor(e[k], a, () => faz({ [k]: !e[k] })));
    d.replaceChildren(ch('separar', 'escudo', 'Separar a voz do fundo', 'Deixa a TV de fora'), ch('bloquear', 'nao', 'Bloquear desconhecidos', e.bloquear ? 'Só quem está cadastrado' : 'Todo mundo pode falar'), ...(e.pessoas || []).map((p) => item('user', p.nome, p.provisorio ? 'Cadastro incompleto' : 'Voz cadastrada', bt('Remover', async () => { if (await pergunta(`Descadastrar ${p.nome}?`, 'As gravações dessa pessoa serão apagadas e não dá para desfazer.', [['sim', 'Descadastrar', true]])) faz({ tirar: p.id }); }))), nota('Para cadastrar alguém, use a caixinha: Assistente de voz › Ajustes › Pessoas. A pessoa precisa falar no microfone dela.')); };
  const faz = async (x) => { d.inert = true; try { pinta(await app.cxPessoas(x)); } catch (e) { falha(e); } d.inert = false; }; app.cxPessoas().then(pinta).catch((e) => d.replaceChildren(nota(erroLimpo(e)))); return d;
}
function conversaIA() {
  const l = el('div', { class: 'conversa', 'aria-live': 'polite' }), c = el('input', { type: 'text', class: 'cresce', 'aria-label': 'Pedido para o assistente', placeholder: 'Exemplo: acende a luz da garagem', maxlength: 500 });
  const pinta = () => { l.replaceChildren(...conversas.map(([q, t]) => el('div', { class: 'fala ' + q }, t))); l.scrollTop = 1e6; }, vai1 = async () => { const t = c.value.trim(); if (!t || conversaIA.indo) return; if (!cxOk()) return recado('Conecte a caixinha primeiro.'); conversaIA.indo = true; c.value = ''; conversas.push(['minha', t], ['', 'Pensando…']); pinta(); try { conversas[conversas.length - 1][1] = (await app.conversa(t)).texto; } catch (e) { conversas[conversas.length - 1][1] = erroLimpo(e); } conversaIA.indo = false; if (conversas.length > 40) conversas.splice(0, 2); if (l.isConnected) { pinta(); c.focus(); } };
  c.onkeydown = (e) => { if (e.key === 'Enter') vai1(); }; pinta();
  return cartao(el('h2', {}, 'Conversar'), nota('Os pedidos valem de verdade: ele acende luzes e mexe na casa.'), l, el('div', { class: 'linha' }, c, bt('Enviar', vai1, null, true)));
}
function ia(m) {
  const liga = cxOk(), sub = el('span', {}, liga ? 'Consultando…' : 'Conecte a caixinha'), fora = el('div', { hidden: true }, cartao(item('info', 'O assistente está fora do ar', 'A caixinha está tentando de novo sozinha. Os ajustes continuam abertos.')));
  const sit = (v) => { if (!liga) return; fora.hidden = !!v; sub.textContent = !v ? 'Fora do ar' : v.palavra && v.palavra.v !== SEM_PALAVRA && !(v.mudo && v.mudo.v === 'on') ? 'Pronto para ouvir' : 'Só por escrito'; };
  const usa = (n, a, ids) => item(n, a, conta(ids.length, 'serviço'), el('span', { 'data-srvs': ids.join(' ') }, tagSrvs(ids)));
  const reinicia = async () => { if (await pergunta('Reiniciar a voz da caixinha?', 'O assistente fica uns 10 segundos sem ouvir.', [['sim', 'Reiniciar']])) app.cxAjustes({ chave: 'reiniciar_voz' }).then(() => recado('Voz reiniciando')).catch(falha); };
  m.append(titulo('Assistente de voz', sub, bt('Reiniciar a voz', reinicia, 'restart'), bt('Neste PC', () => vai('kronos'), 'pc'), bt('Falar', () => app.vozChama().catch(falha), 'mic', true)), duas(
    [fora, conversaIA(), cartao(cab('O que ele usa', bt('Abrir Serviços', () => { servico = IA_OUVE[0]; vai('servicos'); })), usa('mic', 'Ouvir e entender', IA_OUVE), usa('pensa', 'Pensar e pesquisar', IA_PENSA))],
    [cartao(el('h2', {}, 'Voz da caixinha'), vozCaixinha(sit)), cartao(el('h2', {}, 'Pessoas'), pessoasIA())]));
  if (liga && Date.now() - (ia.testou || 0) > 60000) { ia.testou = Date.now(); testaSrv([...IA_OUVE, ...IA_PENSA]); }
}
// ---- assistente neste PC: por enquanto chamado por botão ou atalho; o microfone só abre nessa hora
function nomeAtalho(t) { return t ? t.replace('Control', 'Ctrl').replace('Super', 'Win').split('+').join(' + ') : 'Nenhum por enquanto'; }
// quadro que espera a pessoa apertar a combinação
function pedeAtalho(titulo1) {
  return new Promise((r) => {
    const t = el('div', { class: 'codigo atalho1' }, 'Aperte as teclas'), d = el('dialog', { class: 'pergunta', 'aria-label': titulo1 }), fim = (v) => { d.close(); d.remove(); r(v); };
    d.onkeydown = (e) => { if (e.key === 'Escape' || e.key === 'Tab' || (e.target.tagName === 'BUTTON' && ['Enter', ' '].includes(e.key))) return; e.preventDefault(); const m = [e.ctrlKey && 'Control', e.altKey && 'Alt', e.shiftKey && 'Shift', e.metaKey && 'Super'].filter(Boolean), k = /^Key([A-Z])$/.exec(e.code)?.[1] || /^Digit(\d)$/.exec(e.code)?.[1] || (/^F\d+$/.test(e.code) && e.code) || (e.code === 'Space' && 'Space'); t.textContent = nomeAtalho([...m, k || ''].filter(Boolean).join('+')); if (k && m.length && !(m.length === 1 && m[0] === 'Shift')) fim([...m, k].join('+')); };
    d.oncancel = () => fim(null); d.append(el('h2', {}, titulo1), nota('Junte Ctrl ou Alt com uma tecla. Vale em qualquer programa.'), t, el('div', { class: 'linha quebra dir1' }, bt('Tirar o atalho', () => fim('')), bt('Cancelar', () => fim(null)))); document.body.append(d); d.showModal(); d.querySelector('button:last-child').focus();
  });
}
const trocaAtalho = async (qual, t) => { const a = await pedeAtalho(t); if (a === null) return; try { est = await app.atalho(qual, a); recado(a ? 'Atalho: ' + nomeAtalho(a) : 'Atalho retirado'); desenha(); } catch (e) { falha(e); } };
// chamar pelo nome: ligar, qual nome, e como está agora
const NOMES_PC = [['hey_quiron', 'Hey Quíron'], ['kronos', 'Kronos']], SIT_NOME = { ouvindo: 'Esperando você chamar', 'sem servidor': 'O servidor de IA não respondeu. Tentando de novo', 'sem microfone': 'O Windows não liberou o microfone', parado: 'Abrindo o microfone' };
// mostra se o microfone está mesmo ouvindo: sem isto, um microfone mudo ficava "esperando você chamar" para sempre
const ULT_NOME = { voz: 'Ouvi você, mas não pareceu o nome. Tente mais perto', confere: 'Conferindo…', quase: 'Quase: não tive certeza do nome. Tente de novo', caiu: 'O servidor demorou para conferir. Tente de novo', acordou: 'Reconheci o nome' };
function medidor() {
  const b = el('i'), t = el('span', { class: 'sub' }), m = el('div', { class: 'medidor' }, el('div', { class: 'trilho' }, b), t); let desde = 0;
  const r = setInterval(async () => {
    if (!m.isConnected) { if (desde) clearInterval(r); return; } desde = desde || Date.now(); if (document.hidden) return;
    const n = await app.nomeNivel().catch(() => null); if (!n) return; b.style.transform = `scaleX(${n.v.toFixed(3)})`; const mudo = n.mudo && Date.now() - desde > 4000; m.classList.toggle('mudo', mudo);
    const x = mudo ? 'Não chega som deste microfone. Veja se ele está mudo ou escolha outro ao lado' : ULT_NOME[n.ult] || 'Fale alguma coisa: a barra tem que mexer'; if (t.textContent !== x) t.textContent = x;
  }, 120); return m;
}
function peloNome(k) {
  if (est.config.semCaixinha || !est.config.caixinha) return [item('onda', 'Pelo nome', 'Precisa de uma caixinha: é o servidor dela que reconhece o nome', tag('Parado'))];
  const sit = el('span', { class: 'sub', 'data-nome': '' }), pinta = async () => { const s = k.nome ? await app.nomeSit().catch(() => '') : ''; sit.textContent = !k.nome ? '' : cxOk() ? SIT_NOME[s] || '' : 'Parado até a caixinha conectar'; }; pinta(); peloNome.pinta = pinta;
  return [item('onda', 'Pelo nome', k.nome ? `Diga “${(NOMES_PC.find(([x]) => x === k.palavra) || NOMES_PC[0])[1]}”` : 'Desligado: o microfone fica fechado', seletor(k.nome, 'Chamar pelo nome', () => mudaEDesenha({ kronos: { nome: !k.nome } }))),
    k.nome ? el('div', { class: 'linha recuo' }, sit, el('span', { class: 'cresce' }), escolhe('Palavra deste PC', NOMES_PC, k.palavra, (v) => mudaEDesenha({ kronos: { palavra: v } }))) : null, k.nome ? medidor() : null, k.nome ? nota('Se a caixinha estiver no mesmo cômodo, os dois podem responder.') : null];
}
// a palavra do PC é só dele: quando a da caixinha é outra, a tela conta
function outraPalavra(k) {
  const d = el('div', { hidden: true }); if (k.nome && cxOk()) app.voz().then((v) => { const p = v.palavra && v.palavra.v, minha = (NOMES_PC.find(([x]) => x === k.palavra) || NOMES_PC[0])[1]; if (!p || p === SEM_PALAVRA || chao(nomePalavra(p)) === chao(minha)) return; d.replaceChildren(cartao(item('info', 'A palavra daqui é outra', `Na caixinha, diga “${nomePalavra(p)}”. Este PC só conhece “Hey Quíron” e “Kronos”.`))); d.hidden = false; }).catch(() => {});
  return d;
}
function kronos(m) {
  const k = est.config.kronos, ha1 = cxOk(), mic = el('select', { 'aria-label': 'Microfone', onchange: () => muda({ kronos: { mic: mic.value } }) }), saida = el('select', { 'aria-label': 'Saída de som', onchange: () => muda({ kronos: { saida: saida.value } }) });
  navigator.mediaDevices.enumerateDevices().then((l) => { for (const [s, tipo, v] of [[mic, 'audioinput', k.mic], [saida, 'audiooutput', k.saida]]) { s.replaceChildren(el('option', { value: '' }, 'Padrão do Windows'), ...l.filter((x) => x.kind === tipo && !['default', 'communications'].includes(x.deviceId)).map((x) => el('option', { value: x.deviceId }, x.label || 'Sem nome'))); s.value = v; if (s.selectedIndex < 0) s.value = ''; } }).catch(() => {});
  m.append(titulo('Assistente neste PC', 'O mesmo da caixinha, com o microfone e o som do Windows', bt('Voltar', () => vai('ia'), 'left'), bt('Chamar agora', () => app.vozChama().catch(falha), 'mic', true)), duas([
    cartao(item('onda', ha1 ? 'Pronto para chamar' : 'Falta a caixinha', ha1 ? (k.nome ? 'Pelo nome, por botão ou por atalho' : 'Por botão ou por atalho') : est.cx.detalhe || 'Conecte na página Caixinha'), nota(k.nome ? 'O microfone fica aberto esperando o nome. O som só sai deste PC quando alguém fala, vai para o servidor da sua casa e não é gravado.' : 'O microfone só abre quando você chama e fecha quando você termina a frase. O áudio vai para a caixinha.')),
    cartao(el('h2', {}, 'Microfone e som'), item('mic', 'Microfone', 'O que ele escuta', mic), item('vol', 'Saída', 'Por onde ele responde', saida))], [
    cartao(el('h2', {}, 'Como chamar'), item('tecl', 'Por atalho', nomeAtalho(k.atalho), bt('Trocar', () => trocaAtalho('kronos', 'Atalho para chamar o assistente'))), ...peloNome(k)), outraPalavra(k)]));
}
