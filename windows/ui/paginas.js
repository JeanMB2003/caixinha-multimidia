// As outras páginas da janela (Arquivos, Assistente de voz e Extensão têm arquivo próprio)
const cab = (t, ...r) => el('div', { class: 'linha quebra' }, el('h2', { class: 'cresce' }, t), r);
const semDado = '—', duas = (a, b) => el('div', { class: 'duas' }, el('div', {}, a), el('div', {}, b));

// ---- Início
function quadroPequeno(c) {
  const marca = el('span', { class: 'etiqueta espera' }, 'Abrindo'), v = vivo(c.id, marca), q = el('div', { class: 'quadro grande' }, v, el('div', { class: 'canto tl' }, marca, el('span', { class: 'canto1', 'data-detec': c.id })), el('div', { class: 'canto bl' }, el('span', { class: 'etiqueta nome' }, c.nome)),
    el('div', { class: 'canto br' }, botao('pip', 'Soltar em PIP', () => app.pip(c.id)), botao('full', 'Tela cheia', () => telaCheia(q))));
  v.classList.add('clica'); v.onclick = () => { if (document.fullscreenElement) return; atual = c.id; vai('cameras'); }; return q;
}
let editaIni = false;
const listaLinks = () => { const lk = est.config.links.slice(0, 4); return cartao(cab('Links', bt('Ver todos', () => vai('links'))), lk.length ? el('div', { class: 'meia' }, lk.map((x) => el('button', { type: 'button', class: 'serv', onclick: () => app.link(x.url, 'pc').catch(falha) }, letra(x), el('strong', {}, x.nome)))) : nota('Os links que você salvar aparecem aqui.')); };
function casaResumo() {
  const f = inicioCasa(), cenas = [...Casa.itens.values()].filter((i) => i.id.startsWith('scene.')).slice(0, 4), sem = est.config.semCaixinha;
  return cartao(cab('Casa', sem ? bt('Soltar na tela', () => app.flut('solta'), 'pip') : null, temCasa() ? bt('Ver tudo', () => vai('casa')) : bt('Conectar', () => vai('casa'), null, true)),
    editaIni ? escolheAparelhos(desenha) : f.length ? el('div', { class: 'gq dupla' }, f.map((id) => quadro(id))) : nota(temCasa() ? 'Toque em Editar para escolher os aparelhos que ficam aqui.' : 'Conecte o Home Assistant para controlar a casa.'), !editaIni && cenas.length ? el('div', { class: 'linha quebra junta' }, cenas.map((i) => pilula(i.nome, false, () => tocar(i, () => recado(i.nome + ' ativada'))))) : null);
}
// blocos do Início: chave -> [nome, desenho]. "a" e "b" são as duas colunas
function blocosIni() {
  const sem = est.config.semCaixinha, l = {};
  for (const c of est.cameras) l['cam:' + c.id] = ['Câmera ' + c.nome, () => quadroPequeno(c)];
  if (!est.cameras.length) l['cam:'] = ['Câmeras', () => cartao(item('cam', 'Câmeras', est.config.frigate ? est.frigate.detalhe || 'Conectando ao Frigate' : 'Nenhum Frigate conectado', bt('Conectar', () => vai('cameras'), null, true)))];
  l.casa = ['Casa', casaResumo]; l.alertas = ['Alertas de hoje', () => cartao(el('h2', {}, 'Alertas de hoje'), el('div', { class: 'pilha', id: 'hoje' }, nota('Buscando…')))]; l.links = ['Links', listaLinks];
  if (!sem) { l.musica = ['Música', () => cxOk() ? el('div', { class: 'pilha vao' }, cartao(musica()), cartao(el('h2', {}, 'Som'), volume())) : cartao(item('nota', 'Música', est.config.caixinha ? est.cx.detalhe || 'Conectando à caixinha' : 'Conecte a caixinha', est.config.caixinha ? null : bt('Conectar', () => vai('caixinha'))))]; l.caixinha = ['Caixinha', caixinhaResumo]; }
  return l;
}
function colunasIni(l) {
  const g = est.config.inicio, [c1, c2] = est.cameras, k1 = 'cam:' + (c1 ? c1.id : ''), k2 = c2 ? 'cam:' + c2.id : '', sem = est.config.semCaixinha;
  const r = g ? [g.a, g.b] : sem ? [[k1, 'casa'], [k2, 'alertas', 'links']] : [[k1, 'casa'], ['musica', 'caixinha', 'alertas', k2]]; return r.map((x) => x.filter((k) => l[k]));
}
function inicio(m) {
  const l = blocosIni(), cols = colunasIni(l), d = new Date().toLocaleDateString('pt-BR', { weekday: 'long', day: 'numeric', month: 'long' }).replace('-feira', ''), guarda = (a, b) => mudaEDesenha({ inicio: { a, b } });
  m.append(titulo('Início', editaIni ? 'Escolha o que aparece e em que ordem' : d[0].toUpperCase() + d.slice(1), editaIni && est.config.inicio ? bt('Voltar ao padrão', () => mudaEDesenha({ inicio: null, inicioCasa: null }), 'restart') : null, bt(editaIni ? 'Pronto' : 'Editar', () => { editaIni = !editaIni; desenha(); }, editaIni ? 'check' : 'edita', editaIni)),
    ...(cols.flat().length || editaIni ? blocos(l, cols, editaIni, guarda, ['casa']) : [cartao(nota('O Início está vazio. Toque em Editar para escolher o que aparece.'))]));
  alertasDeHoje(); pintaCx(); pintaDetec();
}
const caixinhaResumo = () => { const x = est.cx.dados || {}; return cartao(cab('Caixinha', bt('Ver tudo', () => vai('caixinha'))), itemVai('conexoes', 'bt', 'Bluetooth', !cxOk() ? 'Sem conexão' : !x.bt_ligado ? 'Desligado' : x.conectado ? 'Conectado a ' + x.conectado.nome : 'Ligado', seletor(cxOk() && x.bt_ligado, 'Bluetooth da caixinha', () => (cxOk() ? cmd('bt_ligado', x.bt_ligado ? 'OFF' : 'ON') : recado('A caixinha não está conectada.')))), brilho(), naoPerturbe()); };
async function alertasDeHoje() {
  const d = $('hoje'); if (!d) return; if (!est.cameras.length) return d.replaceChildren(nota('Conecte o Frigate para ver os alertas.'));
  try {
    const l = await alertasRecentes(3, true), nome = (id) => (est.cameras.find((c) => c.id === id) || { nome: id }).nome; if (!d.isConnected) return;
    d.replaceChildren(...(l.length ? l.map((e) => item(ICONE_OBJETO[e.label] || 'cam', `${nomeObjeto(e.label)} · ${nome(e.camera)}`, quando(e), e.has_clip ? bt('Ver', () => verEvento(e), 'play') : null)) : [nota('Nenhum alerta hoje.')]));
  } catch { if (d.isConnected) d.replaceChildren(nota('Não deu para buscar os alertas.')); }
}

// ---- Bluetooth e rede (o Wi-Fi só aparece se a caixinha tiver a placa)
function conexoes(m) {
  const d = est.cx.dados || {}, ok = cxOk(), ip = est.config.caixinha ? est.config.caixinha.host : '';
  m.append(titulo('Bluetooth e rede', 'As conexões da caixinha, não as deste PC'), duas([
    ok ? el('section', { class: 'cartao' }, bluetooth()) : cartao(item('bt', 'Bluetooth', est.config.caixinha ? est.cx.detalhe || 'Conectando à caixinha' : 'Conecte a caixinha para usar', est.config.caixinha ? null : bt('Conectar', () => vai('caixinha'), null, true))),
    cartao(el('h2', {}, 'Parear pelo celular'), visivel())], [
    cartao(item('cabo', 'Cabo de rede', ok ? 'Em uso · ' + ip : ip || 'Sem conexão')),
    wifiCartao(),
    cartao(el('h2', {}, 'Teste de conexão'), item('no', quedas().map((x) => x[0]).join(', ').replace(/, ([^,]*)$/, ' e $1') || 'Serviços da casa', resumoRede(), bt('Testar', () => testaTudo())))]));
}
const quedas = () => [[casaDe(), est.ha.estado === 'conectado', temCasa()], ['Frigate', est.frigate.estado === 'conectado', est.config.frigate], ['Caixinha', cxOk(), est.config.caixinha && !est.config.semCaixinha]].filter((x) => x[2]);
const resumoRede = () => { const l = quedas(), r = l.filter((x) => !x[1]).map((x) => x[0]); return !l.length ? 'Nada conectado ainda' : r.length ? 'Sem resposta: ' + r.join(', ') : 'Todos no ar'; };
async function testaTudo() { try { est = await app.estado(); if (est.cameras.length) await app.eventos({ limite: 1 }); recado(resumoRede()); } catch { recado('O Frigate não respondeu agora.'); } desenha(); }

// ---- Links: a lista da caixinha, ou só deste PC em quem não tem uma
const subLinks = () => (est.config.semCaixinha ? 'Seus atalhos, em um lugar só' : !casaCx() || !est.config.linksCx ? 'Seus atalhos, para abrir aqui ou na caixinha' : est.cx.estado === 'conectada' ? 'A mesma lista da caixinha' : 'Sem contato com a caixinha: o que mudar aqui vai quando ela voltar');
let filtroLink = '';
function links(m) {
  const sem = est.config.semCaixinha, l = est.config.links, fixos = [est.config.ha && !casaCx() && { nome: 'Home Assistant', url: est.config.ha, grupo: 'Casa', fixo: true }, !casaCx() && est.config.frigate && { nome: 'Frigate', url: est.config.frigate, grupo: 'Casa', fixo: true }].filter(Boolean), todos = [...l, ...fixos], grupos = [...new Set(todos.map((x) => x.grupo).filter(Boolean))]; if (filtroLink && !grupos.includes(filtroLink)) filtroLink = '';
  const campo = el('input', { type: 'text', class: 'cresce', 'aria-label': 'Endereço do site', placeholder: 'Cole um endereço para abrir ou salvar' }), abre = (onde) => () => { const u = arrumaLink(campo.value); if (!u) return recado('Endereço inválido'); app.link(u.href, onde).then(() => recado(onde === 'pc' ? 'Aberto no navegador' : 'Enviado para a caixinha')).catch(falha); };
  const form = el('div', { hidden: true }), salva = () => {
    const u = arrumaLink(campo.value); if (!u) { campo.focus(); return recado(campo.value.trim() ? 'Endereço inválido' : 'Cole o endereço primeiro.'); }
    const n = el('input', { type: 'text', 'aria-label': 'Nome', maxlength: 40, value: u.hostname.replace(/^www\./, '').split('.')[0].replace(/^./, (x) => x.toUpperCase()), class: 'cresce' }), g = el('input', { type: 'text', 'aria-label': 'Grupo', maxlength: 24, placeholder: 'Grupo (opcional)', value: filtroLink });
    const ok = () => { const nome = n.value.trim() || u.hostname; mudaEDesenha({ links: [...est.config.links.filter((x) => x.url !== u.href), { nome, url: u.href, grupo: g.value.trim() }] }); }; n.onkeydown = g.onkeydown = (e) => { if (e.key === 'Enter') { e.target.blur(); ok(); } };
    form.hidden = false; form.replaceChildren(el('div', { class: 'linha quebra' }, n, g, bt('Guardar', ok, 'check', true), bt('Cancelar', () => { form.hidden = true; }))); n.select();
  };
  campo.onkeydown = (e) => { if (e.key === 'Enter') abre('pc')(); };
  m.append(titulo('Links', subLinks(), bt('Novo link', () => { campo.focus(); if (campo.value.trim()) salva(); }, 'plus', true)), cartao(el('div', { class: 'linha quebra' }, bola('link', 'forte'), campo, bt('Abrir neste PC', abre('pc'), 'tela'), sem ? null : bt('Abrir na caixinha', abre('caixinha'), 'spk', true), bt('Salvar', salva)), form),
    grupos.length ? el('div', { class: 'linha quebra junta' }, [['', 'Todos'], ...grupos.map((g) => [g, g])].map(([k, t]) => pilula(t, filtroLink === k, () => { filtroLink = k; desenha(); }))) : null,
    todos.length ? el('div', { class: 'tres' }, todos.filter((x) => !filtroLink || x.grupo === filtroLink).map((x) => cartao(el('div', { class: 'linha' }, letra(x), el('strong', { class: 'cresce', title: x.url }, x.nome), x.fixo ? null : botao('x', 'Apagar ' + x.nome, () => mudaEDesenha({ links: est.config.links.filter((y) => (x.id ? y.id !== x.id : y.url !== x.url)) }), 'redondo mini')), el('div', { class: sem ? 'pilha' : 'meia' }, bt('Neste PC', () => app.link(x.url, 'pc').catch(falha), 'tela'), sem ? null : bt('Na caixinha', () => app.link(x.url, 'caixinha').catch(falha), 'spk'))))) : cartao(nota('Nenhum link salvo ainda.')),
    sem ? null : cartao(item('ext', 'Mandar a página aberta no navegador', 'Com a extensão instalada, use o botão direito na página ou Alt+Shift+L', bt('Ver extensão', () => vai('extensao')))));
}

// ---- Serviços: a lista, os testes e os endereços vêm da caixinha; o que se salva aqui vai para ela
const GRUPO_SRV = [['casa', 'Casa e câmeras'], ['som', 'Som'], ['tela', 'Tela e controle'], ['servidor', 'Servidor'], ['ia', 'Assistente de voz']];
const ICONE_SRV = { frigate: 'cam', mqtt: 'srv', proxmox: 'srv', musica: 'nota', ytm: 'yt', sunshine: 'cast', ponte: 'ext', ia_whisper: 'mic', ia_filtro: 'escudo', ia_cadastro: 'user', ia_palavra: 'onda', ia_ollama: 'chip', ia_ponte: 'escudo', ia_busca: 'search', ia_voz: 'spk', ia: 'chip' };
const Srv = { lista: null, res: {}, erro: '', testando: new Set(), rascunho: {} };
let servico = '';
const naTela = () => tela === 'servicos';
async function carregaSrv() {
  if (Srv.indo) return; Srv.indo = true;
  try { Srv.lista = (await app.cxServicos()).servicos; Srv.erro = ''; } catch (e) { Srv.erro = erroLimpo(e); }
  Srv.indo = false; if (naTela() && !document.activeElement?.matches('input')) desenha(); if (Srv.lista && !Srv.erro) testaSrv();
}
// cada serviço é testado sozinho: um que demora não segura os outros
async function testaSrv(ids = Srv.lista.map((x) => x.id)) {
  await Promise.all(ids.filter((id) => !Srv.testando.has(id)).map(async (id) => { Srv.testando.add(id); pintaSrv(id); try { const r = (await app.cxServicos({ testar: [id] })).resultados[id]; Srv.res[id] = r || { ok: false, texto: 'Não respondeu a tempo' }; } catch (e) { Srv.res[id] = { ok: false, texto: erroLimpo(e) }; } Srv.testando.delete(id); pintaSrv(id); }));
}
const tagSrv = (id) => { const r = Srv.res[id]; return Srv.testando.has(id) ? tag('Testando') : !r ? tag('—') : r.ok ? tag('Ligado', 'certo', 'check') : tag('Fora', 'erro', 'x'); };
const tagSrvs = (ids) => (ids.some((id) => Srv.testando.has(id)) ? tag('Testando') : ids.some((id) => Srv.res[id] && !Srv.res[id].ok) ? tag('Fora', 'erro', 'x') : ids.every((id) => Srv.res[id]) ? tag('Pronto', 'certo', 'check') : tag('—')); // vários serviços numa etiqueta só: um fora, tudo fora
function pintaSrv(id) { for (const t of document.querySelectorAll('[data-srvs]')) { const l = t.dataset.srvs.split(' '); if (l.includes(id)) t.replaceChildren(tagSrvs(l)); } for (const t of document.querySelectorAll(`[data-srv="${id}"]`)) t.replaceChildren(tagSrv(id)); const d = document.querySelector(`[data-srvtxt="${id}"]`), r = Srv.res[id]; if (d) { d.className = Srv.testando.has(id) || !r ? 'sub' : r.ok ? 'certo' : 'erro'; d.textContent = Srv.testando.has(id) || !r ? 'Testando a partir da caixinha…' : r.texto || (r.ok ? 'Respondeu' : 'Não respondeu'); } }
function servicos(m) {
  const sem = est.config.semCaixinha, c = est.config, linhaS = (k, ic, a, b, st) => el('button', { type: 'button', class: 'serv', 'aria-current': servico === k ? 'true' : null, onclick: () => { servico = k; desenha(); } }, bola(ic), dois(a, b), st, icone('chev', 18));
  const stApp = (e, tem) => (e === 'conectado' ? tag('Ligado', 'certo', 'check') : !tem ? tag('Não configurado') : e === 'conectando' ? tag('Conectando') : tag('Fora', 'erro', 'x'));
  const esteApp = cartao(el('h2', {}, 'Este app'), linhaS('app:ha', 'home', casaDe(), casaCx() ? 'As luzes, pela caixinha' : 'Acesso próprio deste PC', stApp(est.ha.estado, temCasa())), linhaS('app:frigate', 'cam', 'Frigate', c.daCaixinha.frigate === true ? 'Usa o endereço da caixinha' : 'Endereço próprio deste PC', stApp(est.frigate.estado, c.frigate)));
  if (sem || !cxOk()) {
    if (!servico.startsWith('app:')) servico = 'app:ha';
    return m.append(titulo('Serviços', 'O que este app usa na rede', bt('Testar', () => testaTudo(), 'restart', true)), el('div', { class: 'colunas' }, el('div', { class: 'larga' }, esteApp, sem ? null : cartao(item('spk', 'Serviços da caixinha', est.config.caixinha ? est.cx.detalhe || 'Conectando à caixinha' : 'Conecte a caixinha para ver e editar', est.config.caixinha ? null : bt('Conectar', () => vai('caixinha'))))), el('div', { class: 'fixo400' }, servico === 'app:ha' ? detalheHA() : detalheFrigate(), avisoQueda())));
  }
  if (telaSrv !== desenha.vez) { telaSrv = desenha.vez; carregaSrv(); }
  const l = Srv.lista || []; if (!servico || (!servico.startsWith('app:') && l.length && !l.some((x) => x.id === servico))) servico = l.length ? l[0].id : '';
  const s = l.find((x) => x.id === servico);
  m.append(titulo('Serviços', 'Endereços, chaves e testes direto da caixinha', bt('Testar todos', () => (l.length ? testaSrv() : carregaSrv()), 'restart', true)), el('div', { class: 'colunas' }, el('div', { class: 'larga' },
    !l.length ? cartao(item('srv', Srv.erro ? 'A caixinha não mandou a lista' : 'Buscando na caixinha…', Srv.erro || 'Um instante', Srv.erro ? bt('Tentar de novo', () => carregaSrv(), 'restart') : null)) : GRUPO_SRV.map(([g, t]) => { const x = l.filter((y) => y.grupo === g); return x.length ? cartao(el('h2', {}, t), x.map((y) => linhaS(y.id, ICONE_SRV[y.id] || 'srv', y.nome, y.campos.filter((k) => !k.segredo && k.valor).map((k) => k.valor)[0] || (y.campos.some((k) => k.tem) ? 'Chave guardada' : 'Não configurado'), el('span', { 'data-srv': y.id }, tagSrv(y.id))))) : null; }), esteApp),
    el('div', { class: 'fixo400' }, servico === 'app:ha' ? detalheHA() : servico === 'app:frigate' ? detalheFrigate() : s ? detalheSrv(s) : null, avisoQueda(), cartao(el('h2', {}, 'Mais'), el('button', { type: 'button', class: 'serv', onclick: () => vai('controle') }, bola('mouse'), dois('Teclado e mouse', 'Passam para a caixinha por este app'), icone('chev', 18)), el('button', { type: 'button', class: 'serv', onclick: () => vai('ftp') }, bola('pasta'), dois('Servidor FTP', 'Pastas da caixinha na rede'), icone('chev', 18))))));
  if (s) pintaSrv(s.id);
}
let telaSrv = -1;
function detalheSrv(s) {
  const r = (Srv.rascunho[s.id] = Srv.rascunho[s.id] || {}), aviso = el('div', { class: 'pilha', role: 'status' });
  const campos = s.campos.map((k) => { const i = el('input', { type: k.segredo ? 'password' : 'text', 'aria-label': k.rotulo, autocomplete: 'off', spellcheck: false, maxlength: 2000, value: k.k in r ? r[k.k] : k.valor, placeholder: k.segredo ? (k.tem ? 'Já guardado. Deixe em branco para manter' : 'Cole aqui') : 'Não configurado' }); i.oninput = () => { r[k.k] = i.value; aviso.replaceChildren(); }; i.onkeydown = (e) => { if (e.key === 'Enter') salva(); }; return el('label', { class: 'pilha junta' }, nota(k.rotulo), i); });
  const salva = async (forcar) => {
    const v = Object.fromEntries(Object.entries(r).filter(([k, x]) => { const c = s.campos.find((y) => y.k === k); return c && (c.segredo ? x : x !== c.valor); })); if (!Object.keys(v).length) return recado('Nada foi mudado.');
    bs.disabled = true; bs.lastChild.textContent = 'Testando…'; aviso.replaceChildren();
    try { const t = await app.cxServicos({ id: s.id, valores: forcar === true ? { ...v, _forcar: true } : v }); delete Srv.rascunho[s.id]; recado('Salvo na caixinha'); document.activeElement?.blur(); if (t.texto) Srv.res[s.id] = { ok: forcar !== true, texto: t.texto }; setTimeout(carregaSrv, s.id === 'mqtt' || s.id === 'musica' ? 6000 : 300); } // quem usa o MQTT e o som é o próprio conector: ele reinicia
    catch (e) { const x = erroLimpo(e); aviso.replaceChildren(el('span', { class: 'erro' }, x), ...(/^Não salvei/.test(x) ? [bt('Salvar mesmo assim', () => salva(true))] : [])); }
    bs.disabled = false; bs.lastChild.textContent = 'Salvar na caixinha';
  };
  const bs = bt('Salvar na caixinha', salva, null, true);
  return cartao(el('div', { class: 'linha' }, bola(ICONE_SRV[s.id] || 'srv', 'forte'), dois(s.nome, 'Fica guardado na caixinha'), el('span', { 'data-srv': s.id }, tagSrv(s.id))), campos, el('span', { class: 'sub', 'data-srvtxt': s.id }), aviso, el('div', { class: 'meia' }, bt('Testar', () => testaSrv([s.id]), 'restart'), bs), s.dica ? nota(s.dica) : null);
}
function detalheHA() {
  if (casaCx()) return cartao(el('div', { class: 'linha' }, bola('home', 'forte'), dois('Casa', 'Os aparelhos vêm da caixinha, direto pela rede'), est.ha.estado === 'conectado' ? tag('Conectado', 'certo', 'check') : tag('Fora', 'erro', 'x')), est.ha.detalhe ? el('span', { class: 'erro' }, est.ha.detalhe) : null, nota('Para adicionar, dar nome ou trocar um aparelho, use a página Casa, aqui ou na caixinha. A mudança aparece aqui sozinhos.'));
  const c = est.config, ok = est.ha.estado === 'conectado', campo = el('input', { type: 'text', 'aria-label': 'Endereço do Home Assistant', placeholder: 'Exemplo: 192.168.0.10:8123', value: c.ha });
  const entra = bt(c.ha ? 'Entrar de novo' : 'Entrar', async () => { entra.disabled = true; try { await app.haEntrar(campo.value); recado('Home Assistant conectado'); } catch (e) { falha(e); } entra.disabled = false; }, null, true);
  return cartao(el('div', { class: 'linha' }, bola('home', 'forte'), dois('Home Assistant', c.ha ? 'Você entrou neste PC' : 'Ainda não conectado'), ok ? tag('Conectado', 'certo', 'check') : null), nota('Endereço'), campo, ok ? el('span', { class: 'certo linha junta' }, icone('check', 18), 'Conectado. O acesso foi aceito.') : est.ha.detalhe ? el('span', { class: 'erro' }, est.ha.detalhe) : null, el('div', { class: 'meia' }, c.ha ? bt('Sair', async () => { await app.haSair().catch(falha); est = await app.estado(); desenha(); }) : bt('Abrir a página', () => app.link('http://homeassistant.local:8123', 'pc').catch(falha)), entra),
    nota('Você entra na página do próprio Home Assistant. A chave fica guardada e cifrada pelo Windows.'));
}
function detalheFrigate() {
  const f = est.frigate, campo = el('input', { type: 'text', 'aria-label': 'Endereço do Frigate', placeholder: 'Exemplo: 192.168.0.10:5000', value: est.config.frigate }), salva = () => { campo.blur(); mudaEDesenha({ frigate: campo.value }); }; campo.onkeydown = (e) => { if (e.key === 'Enter') salva(); };
  return cartao(el('div', { class: 'linha' }, bola('cam', 'forte'), dois('Frigate', est.config.daCaixinha.frigate === true ? 'Endereço que veio da caixinha' : 'Usado por este app'), f.estado === 'conectado' ? tag('Conectado', 'certo', 'check') : null), nota('Endereço'), campo,
    f.estado === 'conectado' ? el('span', { class: 'certo linha junta' }, icone('check', 18), `Conectado · ${est.cameras.length} câmera${est.cameras.length === 1 ? '' : 's'}`) : el('span', { class: f.estado === 'caiu' ? 'erro' : 'sub' }, f.detalhe || SIT[f.estado]), el('div', { class: 'meia' }, bt('Testar', () => testaTudo(), 'restart'), bt('Salvar', salva, null, true)));
}

// ---- Alertas
// a prévia é o monitor em miniatura: segue o PIP enquanto ele é arrastado
function previaPip() { const d = el('div', { class: 'previa', 'aria-hidden': 'true' }, el('i')); poePrevia(d); return d; }
function poePrevia(d) { const [x, y, w, h] = est.pipOnde, i = d.firstChild.style; i.left = x * 100 + '%'; i.top = y * 100 + '%'; i.width = w * 100 + '%'; i.height = h * 100 + '%'; }
const pintaPrevia = () => { const d = document.querySelector('.previa'); if (d) poePrevia(d); };
const lugarPip = async (volta) => { try { est = await app.pipLugar(volta); desenha(); } catch (e) { falha(e); } };
function itensPip() {
  const p = est.config.pip;
  const TEMPOS = [10, 20, 40, 60], TAMANHOS = [[340, 'Pequeno'], [440, 'Médio'], [580, 'Grande']], tam = TAMANHOS.find(([l]) => Math.abs(l - p.largura) < 6);
  return [previaPip(), item('tela', 'Monitor', p.tela ? 'Monitor ' + (p.tela + 1) : 'Principal', bt('Trocar', () => (est.telas > 1 ? mudaEDesenha({ pip: { tela: ((p.tela || 0) + 1) % est.telas, x: null, y: null } }) : recado('Só há um monitor ligado.')))),
        item('full', 'Tamanho', tam ? tam[1] : 'Do tamanho que você deixou'), el('div', { class: 'linha quebra junta recuo' }, TAMANHOS.map(([l, n]) => pilula(n, !!tam && tam[0] === l, () => mudaEDesenha({ pip: { largura: l } })))),
        item('snooze', 'Fecha depois de', p.segundos + ' segundos', bt('Trocar', () => mudaEDesenha({ pip: { segundos: TEMPOS[(TEMPOS.indexOf(p.segundos) + 1) % TEMPOS.length] } }))), item('user', 'Enquanto houver movimento', 'Continua aberto', seletor(p.segue, 'Continuar aberto com movimento', () => mudaEDesenha({ pip: { segue: !p.segue } }))),
        item('pip', 'Posição', p.x === null ? 'Embaixo, à direita' : 'Onde você deixou', p.x === null ? (p.antes ? bt('Voltar para onde estava', () => lugarPip(true)) : null) : bt('Voltar para o canto', () => lugarPip(false)))];
}
const abertaRegra = new Set();
function alertas(m) {
  const pausado = est.pausadoAte > Date.now(), r = est.config.regras, troca1 = (i, x) => mudaEDesenha({ regras: r.map((k, j) => (j === i ? { ...k, ...x } : k)) });
  const tagBt = (n, t, on, f, dicaT) => el('button', { type: 'button', class: 'tag', 'aria-pressed': String(!!on), title: dicaT, onclick: f }, icone(n, 16), t);
  const linha = (k, i, c) => {
    const nome = nomeObjeto(k.objeto), ch = k.camera + k.objeto, h = (campo, l) => el('input', { type: 'time', 'aria-label': `${nome}: ${l}`, value: k[campo], onchange: (e) => { e.target.blur(); troca1(i, { [campo]: e.target.value }); } }), resumo = !k.ligada ? 'Só no histórico' : k.de && k.ate && k.de !== k.ate ? `Das ${k.de} às ${k.ate}` : 'Sempre';
    return [el('div', { class: 'linha quebra' }, bola(ICONE_OBJETO[k.objeto] || 'cam'), dois(`${nome} · ${c.nome}`, resumo), k.ligada ? [tagBt('snooze', 'Horário', abertaRegra.has(ch), () => { abertaRegra.has(ch) ? abertaRegra.delete(ch) : abertaRegra.add(ch); desenha(); }, 'Escolher o horário'), tagBt('pip', 'PIP', k.pip !== false, () => troca1(i, { pip: k.pip === false }), 'Abrir a câmera por cima. Desligado: só um aviso do Windows'), tagBt('vol', 'Som', k.som, () => troca1(i, { som: !k.som }), 'Tocar um som')] : null, seletor(k.ligada, `Alerta de ${nome} em ${c.nome}`, () => troca1(i, { ligada: !k.ligada }))),
      k.ligada && abertaRegra.has(ch) ? el('div', { class: 'linha quebra recuo' }, nota('Das'), h('de', 'A partir de'), nota('às'), h('ate', 'Até'), k.de || k.ate ? bt('Sempre', () => troca1(i, { de: '', ate: '' })) : null) : null];
  };
  m.append(titulo('Alertas', pausado ? 'Pausados até ' + hora(new Date(est.pausadoAte)) : 'O que aparece neste PC e de que jeito', bt(pausado ? 'Voltar agora' : 'Pausar por 1 h', () => app.pausar(pausado ? 0 : 60), 'snooze'), bt('Testar alerta', async () => { if (!(await app.testarAlerta())) recado('Conecte uma câmera primeiro.'); }, 'play', true)),
    el('div', { class: 'colunas' }, el('div', { class: 'larga' }, cartao(cab('Câmeras', est.ha.estado === 'conectado' ? bt('Nova regra', () => { const b = m.querySelector('.busca input'); if (b) { b.scrollIntoView({ block: 'center' }); b.focus(); } }, 'plus') : null), est.cameras.length ? est.cameras.map((c) => r.map((k, i) => (k.camera === c.id ? linha(k, i, c) : null))) : nota('Conecte o Frigate para escolher os alertas.')), alertasHA()),
      el('div', { class: 'fixo380' }, cartao(el('h2', {}, 'Como o PIP aparece'), itensPip()),
      cartao(el('h2', {}, 'Quando ficar quieto'), item('full', 'Jogo ou vídeo em tela cheia', 'Só aviso pequeno, sem som', seletor(est.config.quieto.cheia, 'Jogo ou vídeo em tela cheia', () => mudaEDesenha({ quieto: { cheia: !est.config.quieto.cheia } }))), item('lua', 'Não perturbe do Windows', 'Alerta vai só para a central de avisos', seletor(est.config.quieto.dnd, 'Não perturbe do Windows', () => mudaEDesenha({ quieto: { dnd: !est.config.quieto.dnd } })))))));
}

const avisoQueda = () => cartao(el('h2', {}, 'Avisar se algo cair'), item('bell', 'Aviso neste PC', 'Depois de 2 min sem resposta', seletor(est.config.avisaQueda, 'Avisar se algo cair', () => mudaEDesenha({ avisaQueda: !est.config.avisaQueda }))));
