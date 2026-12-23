// IA local: serviços da casa, voz da caixinha, conversa por texto e o assistente com o microfone deste PC
const IA_SRV = { ia_palavra: ['onda', 'Palavra de ativação', 'Acorda pelo nome'], ia_filtro: ['escudo', 'Filtro de voz', 'Tira o som de fundo'], ia_whisper: ['mic', 'Whisper', 'Transforma fala em texto'], ia_voz: ['spk', 'Piper', 'Fala a resposta'], ia_cadastro: ['user', 'Cadastro de pessoas', 'Quem pode falar'], ia_ollama: ['chip', 'Ollama', 'Pensa a resposta'], ia_ponte: ['escudo', 'Filtro do Ollama', 'Usado pelo Home Assistant'], ia_busca: ['search', 'Busca na web', 'SearXNG']};
const naIA = () => tela === 'ia', conversas = [];
function deslize(rotulo, v, min, max, f, un = '%') { const r = el('input', { type: 'range', min, max, value: v, 'aria-label': rotulo }), t = el('span', { class: 'sub pct' }, Math.round(v) + un); let e; r.oninput = () => { t.textContent = r.value + un; clearTimeout(e); e = setTimeout(() => f(Number(r.value)), 250); }; return el('div', { class: 'linha deslize' }, r, t); }
function modeloIA() { // quem responde; e baixar outro
  const d = el('div', { class: 'pilha' }, nota(cxOk() ? 'Consultando…' : 'Conecte a caixinha para escolher o modelo.')), lista = el('div', { class: 'pilha' }), baixa = el('div', { class: 'pilha', role: 'status' }); if (!cxOk()) return d;
  const mostra = (r) => { modelos = r; lista.replaceChildren(el('div', { class: 'linha quebra junta' }, r.modelos.map((x) => pilula(x, x === r.atual, async () => { if (x === r.atual) return; lista.replaceChildren(nota('Trocando…')); try { r = await app.cxModelo(x); recado('Agora quem responde é o ' + x); } catch (e) { falha(e); } mostra(r); })))); };
  const le = () => app.cxModelo().then(mostra).catch((e) => lista.replaceChildren(nota(erroLimpo(e)))); let vez;
  const olha = async () => { clearTimeout(vez); if (!baixa.isConnected) return; const b = await app.cxBaixa().catch(() => null); if (!b || !baixa.isConnected) return; if (b.rodando) { const t = el('div', { class: 'barrote c-cpu' }, el('i')); t.firstChild.style.width = b.pct + '%'; baixa.replaceChildren(nota(`Baixando ${b.modelo} · ${b.pct}%`), t); vez = setTimeout(olha, 1500); olha.ia = true; } else { baixa.replaceChildren(b.erro && olha.ia ? el('span', { class: 'erro' }, b.erro) : ''); if (olha.ia && !b.erro) { recado(b.modelo + ' baixado'); le(); } olha.ia = false; } };
  d.replaceChildren(modelos ? '' : nota('Consultando…'), lista, baixa, el('div', { class: 'linha' }, bt('Baixar outro', async () => { const n = await pedeTexto('Baixar outro modelo', 'O nome como aparece em ollama.com. São alguns gigabytes, guardados no servidor da casa.', { dica: 'Exemplo: qwen3:4b', ok: 'Baixar' }); if (!n) return; try { await app.cxBaixa(n); olha.ia = true; olha(); } catch (e) { falha(e); } }, 'baixa')));
  if (modelos) mostra(modelos); le().finally(() => { if (d.firstChild.className === 'sub') d.firstChild.remove(); }); setTimeout(olha, 0); return d;
}
function vozCaixinha() {
  const d = el('div', { class: 'pilha' }, nota('Consultando…'));
  const pinta = async () => {
    const v = await app.voz().catch(() => ({})); if (!d.isConnected) return; if (!v.palavra && !v.volume) return d.replaceChildren(nota(est.ha.estado === 'conectado' ? 'A voz da caixinha não aparece no Home Assistant agora.' : 'Conecte o Home Assistant para mudar a voz.'));
    const poe = (k, x) => app.vozPoe(k, x).then(() => setTimeout(pinta, 700)).catch(falha), NADA = 'no_wake_word', acorda = v.palavra && v.palavra.v !== NADA; if (acorda) localStorage.setItem('palavra', v.palavra.v);
    const esc = (k, rot, ops) => { const s = el('select', { 'aria-label': rot, onchange: () => poe(k, s.value) }, ops.map(([o, l]) => el('option', { value: o }, l))); s.value = v[k].v; return s; };
    d.replaceChildren(...[
      v.palavra && item('onda', 'Chamar pelo nome', acorda ? 'Atende por ' + v.palavra.v : 'Desligado', seletor(acorda, 'Chamar pelo nome', () => { const g = localStorage.getItem('palavra'), o = v.palavra.ops || []; poe('palavra', acorda ? NADA : o.includes(g) ? g : o.find((x) => /kronos/i.test(x)) || o.find((x) => x !== NADA)); })),
      acorda && el('div', { class: 'linha recuo' }, el('span', { class: 'sub cresce' }, 'Palavra'), esc('palavra', 'Palavra de ativação', (v.palavra.ops || []).filter((x) => x !== NADA).map((x) => [x, x]))),
      acorda && v.sens && [nota('Exigência: mais alta só acorda com o nome bem falado'), deslize('Exigência', Number(v.sens.v) * 100, 10, 99, (x) => poe('sens', x / 100))],
      v.mudo && item('mic', 'Microfone da caixinha', v.mudo.v === 'on' ? 'Desligado, nada escuta' : 'Ligado', seletor(v.mudo.v !== 'on', 'Microfone da caixinha', () => poe('mudo', v.mudo.v !== 'on'))),
      v.volume && [nota('Volume do microfone'), deslize('Volume do microfone', Number(v.volume.v), 10, 100, (x) => poe('volume', x))],
      v.ruido && item('vol', 'Redução de ruído', 'Ventilador e chiado', esc('ruido', 'Redução de ruído', [['Off', 'Desligada'], ['Low', 'Leve'], ['Medium', 'Média'], ['High', 'Alta'], ['Max', 'Máxima']])),
      v.fim && item('snooze', 'Quando parar de ouvir', 'Depois que você termina de falar', esc('fim', 'Quando parar de ouvir', [['aggressive', 'Rápido'], ['default', 'Normal'], ['relaxed', 'Com calma']])),
      v.pensa && item('nota', 'Som enquanto pensa', 'Na caixinha', seletor(v.pensa.v === 'on', 'Som enquanto pensa', () => poe('pensa', v.pensa.v !== 'on'))),
    ].flat().filter(Boolean));
  }; pinta(); return d;
}
function pessoasIA() {
  const d = el('div', { class: 'pilha' }, nota(cxOk() ? 'Consultando…' : 'Conecte a caixinha.')); if (!cxOk()) return d;
  const pinta = (r) => { const e = r.estado; if (!e) return d.replaceChildren(nota('O cadastro de vozes não respondeu.')); const ch = (k, n, a, b) => item(n, a, b, seletor(e[k], a, () => faz({ [k]: !e[k] })));
    d.replaceChildren(ch('separar', 'escudo', 'Separar a voz do fundo', 'Deixa a TV de fora'), ch('bloquear', 'lock', 'Bloquear desconhecidos', e.bloquear ? 'Só quem está cadastrado' : 'Todo mundo pode falar'), ...(e.pessoas || []).map((p) => item('user', p.nome, p.provisorio ? 'Cadastro incompleto' : 'Voz cadastrada', bt('Remover', async () => { if (await pergunta(`Descadastrar ${p.nome}?`, 'As gravações dessa pessoa serão apagadas e não dá para desfazer.', [['sim', 'Descadastrar', true]])) faz({ tirar: p.id }); }))), nota('Para cadastrar alguém, use a caixinha: Ajustes › Voz › Pessoas. A pessoa precisa falar no microfone dela.')); };
  const faz = async (x) => { d.inert = true; try { pinta(await app.cxPessoas(x)); } catch (e) { falha(e); } d.inert = false; }; app.cxPessoas().then(pinta).catch((e) => d.replaceChildren(nota(erroLimpo(e)))); return d;
}
function conversaIA() {
  const l = el('div', { class: 'conversa', 'aria-live': 'polite' }), c = el('input', { type: 'text', class: 'cresce', 'aria-label': 'Pedido para o assistente', placeholder: 'Exemplo: acende a luz da garagem', maxlength: 500 });
  const pinta = () => { l.replaceChildren(...conversas.map(([q, t]) => el('div', { class: 'fala ' + q }, t))); l.scrollTop = 1e6; }, vai1 = async () => { const t = c.value.trim(); if (!t || conversaIA.indo) return; if (est.ha.estado !== 'conectado') return recado('Conecte o Home Assistant primeiro.'); conversaIA.indo = true; c.value = ''; conversas.push(['minha', t], ['', 'Pensando…']); pinta(); try { conversas[conversas.length - 1][1] = (await app.conversa(t)).texto; } catch (e) { conversas[conversas.length - 1][1] = erroLimpo(e); } conversaIA.indo = false; if (conversas.length > 40) conversas.splice(0, 2); if (l.isConnected) { pinta(); c.focus(); } };
  c.onkeydown = (e) => { if (e.key === 'Enter') vai1(); }; pinta();
  return cartao(cab('Conversar com o assistente', bt('Falar', () => app.vozChama().catch(falha), 'mic')), nota('Os pedidos valem de verdade: ele acende luzes e mexe na casa.'), l, el('div', { class: 'linha' }, c, bt('Enviar', vai1, null, true)));
}
function ia(m) {
  const ids = Object.keys(IA_SRV), serv = (id) => { const [n, a, b] = IA_SRV[id]; return el('button', { type: 'button', class: 'serv', onclick: () => { servico = id; vai('servicos'); } }, bola(n), dois(a, b), el('span', { 'data-srv': id }, tagSrv(id)), icone('chev', 18)); }, passo = (n, a, b, id) => el('div', { class: 'passo' }, icone(n, 22), el('strong', {}, a), nota(b), id ? el('span', { 'data-srv': id }, tagSrv(id)) : null);
  const testa = () => (cxOk() ? testaSrv(ids) : recado('A caixinha não está conectada.'));
  m.append(titulo('IA local', 'O assistente e os serviços que respondem por ele', bt('Reiniciar a voz', async () => { if (await pergunta('Reiniciar a voz da caixinha?', 'O assistente fica uns 10 segundos sem ouvir.', [['sim', 'Reiniciar']])) app.cxAjustes({ chave: 'reiniciar_voz' }).then(() => recado('Voz reiniciando')).catch(falha); }, 'restart'), bt('Testar todos', testa, 'check', true)),
    cartao(el('h2', {}, 'Caminho de um pedido'), el('div', { class: 'passos' }, passo('onda', 'Escuta o nome', 'Palavra de ativação', 'ia_palavra'), passo('escudo', 'Separa a voz', 'Tira o som de fundo', 'ia_filtro'), passo('mic', 'Entende a fala', 'Whisper', 'ia_whisper'), passo('chip', 'Pensa', 'Ollama', 'ia_ollama'), passo('vol', 'Responde', 'Fala na caixinha'))),
    duas([conversaIA(), grupo('ia:voz', 'Voz', '4 serviços', () => el('div', { class: 'pilha' }, ids.slice(0, 4).map(serv)), true), grupo('ia:busca', 'Raciocínio e busca', 'Ollama, filtro e busca na web', () => el('div', { class: 'pilha' }, ids.slice(4).map(serv)))],
      [grupo('ia:modelo', 'Modelo do assistente', 'Quem responde no assistente de voz', modeloIA, true), grupo('ia:assist', 'Voz da caixinha', 'Nome, microfone e ruído', vozCaixinha, true), grupo('ia:pessoas', 'Pessoas', 'Quem pode falar', pessoasIA), cartao(item('tela', 'Assistente neste PC', 'Com o microfone do Windows', bt('Abrir', () => vai('kronos'))))]));
  if (cxOk() && Date.now() - (ia.testou || 0) > 60000) { ia.testou = Date.now(); testaSrv(ids); }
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
  return [item('onda', 'Pelo nome', k.nome ? 'Diga "' + (NOMES_PC.find(([x]) => x === k.palavra) || NOMES_PC[0])[1] + '"' : 'Desligado: o microfone fica fechado', seletor(k.nome, 'Chamar pelo nome', () => mudaEDesenha({ kronos: { nome: !k.nome } }))),
    k.nome ? el('div', { class: 'linha recuo' }, sit, el('span', { class: 'cresce' }), escolhe('Nome', NOMES_PC, k.palavra, (v) => mudaEDesenha({ kronos: { palavra: v } }))) : null, k.nome ? medidor() : null, k.nome ? nota('Se a caixinha estiver no mesmo cômodo, os dois podem responder.') : null];
}
function kronos(m) {
  const k = est.config.kronos, ha1 = est.ha.estado === 'conectado', mic = el('select', { 'aria-label': 'Microfone', onchange: () => muda({ kronos: { mic: mic.value } }) }), saida = el('select', { 'aria-label': 'Saída de som', onchange: () => muda({ kronos: { saida: saida.value } }) });
  navigator.mediaDevices.enumerateDevices().then((l) => { for (const [s, tipo, v] of [[mic, 'audioinput', k.mic], [saida, 'audiooutput', k.saida]]) { s.replaceChildren(el('option', { value: '' }, 'Padrão do Windows'), ...l.filter((x) => x.kind === tipo && !['default', 'communications'].includes(x.deviceId)).map((x) => el('option', { value: x.deviceId }, x.label || 'Sem nome'))); s.value = v; if (s.selectedIndex < 0) s.value = ''; } }).catch(() => {});
  m.append(titulo('Assistente neste PC', 'O mesmo da caixinha, com o microfone e o som do Windows', bt('Voltar à IA local', () => vai('ia'), 'left'), bt('Chamar agora', () => app.vozChama().catch(falha), 'mic', true)), duas([
    cartao(item('onda', ha1 ? 'Pronto para chamar' : 'Falta o Home Assistant', ha1 ? (k.nome ? 'Pelo nome, por botão ou por atalho' : 'Por botão ou por atalho') : est.ha.detalhe || 'Conecte na página Casa'), nota(k.nome ? 'O microfone fica aberto esperando o nome. O som só sai deste PC quando alguém fala, vai para o servidor da sua casa e não é gravado.' : 'O microfone só abre quando você chama e fecha quando você termina a frase. O áudio vai para o Home Assistant da casa.')),
    cartao(el('h2', {}, 'Microfone e som'), item('mic', 'Microfone', 'O que ele escuta', mic), item('vol', 'Saída', 'Por onde ele responde', saida))], [
    cartao(el('h2', {}, 'Como chamar'), item('win', 'Por atalho', nomeAtalho(k.atalho), bt('Trocar', () => trocaAtalho('kronos', 'Atalho para chamar o assistente'))), ...peloNome(k))]));
}
