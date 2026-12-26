// Telas Casa e Caixinha da janela (usa as peças de comum.js e o estado de app.js)
let buscaCasa = '', filtro = 'tudo', casaVer = localStorage.getItem('casaVer') || 'tudo', pagCasa = 0;
const conta = (n, p) => `${n} ${p}${n === 1 ? '' : 's'}`;
function entrarHA(m) {
  if (casaCx()) return m.append(el('section', { class: 'cartao vazio' }, bola('spk', 'forte'), el('h2', {}, 'A caixinha não reconhece mais este PC'), el('span', { class: 'sub' }, 'Conecte de novo para as luzes voltarem.'), bt('Conectar', () => vai('caixinha'), null, true)));
  const fora = est.config.casaLink && est.casa.estado === 'recusada';
  m.append(el('section', { class: 'cartao vazio' }, bola('home', 'forte'), el('h2', {}, fora ? 'A caixinha não reconhece mais este PC' : 'Cole o link da Casa'), formCasa(), est.config.semCaixinha ? null : bt('Tenho uma caixinha', () => vai('caixinha'), 'spk')));
}
// cola o link, ou digita só o endereço e depois o código que aparece na tela da caixinha
let esperaCodigo = false;
function formCasa() {
  const cx = el('div', { class: 'pilha' }), pronto = () => { esperaCodigo = false; recado('Casa conectada'); app.estado().then((e) => { est = e; desenha(); }); };
  const link = () => {
    const campo = el('input', { type: 'text', 'aria-label': 'Link da Casa', placeholder: 'Exemplo: 192.168.0.10:8098/casa/123456', class: 'cresce', spellcheck: false }), b = bt('Entrar', async () => { if (!campo.value.trim()) return campo.focus(); b.disabled = true; try { if ((await app.casaEntra(campo.value)).falta) { esperaCodigo = true; codigo(); } else pronto(); } catch (e) { falha(e); } b.disabled = false; }, null, true);
    campo.onkeydown = (e) => { if (e.key === 'Enter') b.click(); };
    cx.replaceChildren(el('div', { class: 'linha' }, campo, b), el('span', { class: 'sub' }, 'Na caixinha: Ajustes, Telinha e PC, Link da Casa. Ou digite só o endereço dela.'));
  };
  const codigo = () => {
    const c = el('input', { type: 'text', inputmode: 'numeric', maxlength: 7, class: 'codigo', 'aria-label': 'Código de 6 números', placeholder: '000000' }); c.oninput = async () => { if (c.value.replace(/\D/g, '').length !== 6) return; try { await app.casaCodigo(c.value); pronto(); } catch (e) { falha(e); } };
    cx.replaceChildren(el('span', {}, 'Digite o código que apareceu na tela da caixinha'), c, el('div', { class: 'linha' }, bt('Voltar', () => { esperaCodigo = false; link(); }))); if (cx.isConnected) c.focus();
  };
  esperaCodigo ? codigo() : link(); return cx;
}
async function casaTela(m) {
  const ok = est.ha.estado === 'conectado', sub = () => (ok ? luzesAcesas() : temCasa() ? est.ha.detalhe || 'Conectando' : 'Ainda não conectada'), entra = !temCasa() || est.ha.estado === 'recusado' || (casaLink() && est.casa.estado === 'recusada') || (casaCx() && est.cx.estado === 'recusada');
  const top = titulo('Casa', sub(), temCasa() ? [entra ? null : el('div', { class: 'segt' }, segm([['deck', null, 'Meu deck'], ['tudo', null, 'Tudo']], casaVer, (k) => { casaVer = k; ordenando = false; localStorage.setItem('casaVer', k); desenha(); })), casaCx() ? adicionar(() => abreCadastro()) : null, bt('Soltar na tela', () => app.flut('solta'), 'pip'), botao('gear', 'Nomes dos aparelhos', abreNomes)] : null);
  m.append(top); if (entra) return entrarHA(m); casaTela.sub = () => { top.querySelector('.sub').textContent = sub(); };
  if (casaCx()) leApar(); if (casaVer === 'tudo') m.append(faixaAp((p, x) => Jan.abre(p, x)));
  const corpo = el('div', { class: 'pilha' }), fixa = async (l) => { if (await muda({ fixados: l })) { desenhada = chaveTela(); lista(); } };
  if (casaVer === 'tudo') m.append(el('div', { class: 'linha quebra' }, busca('Buscar por nome ou cômodo', buscaCasa, (q) => { buscaCasa = q; lista(); }), el('div', { class: 'linha quebra filtros' }, filtrosCasa().map(([k, l]) => { const p = pilula(l, filtro === k, () => { filtro = k; for (const x of p.parentNode.children) x.setAttribute('aria-pressed', String(x === p)); lista(); }); return p; }))));
  m.append(corpo);
  // ordem dos fixados: setas em cada quadro ou arrastar
  const emOrdem = (f) => el('div', { class: 'grade' }, f.map((id, i) => {
    const troca = (n) => { const l = [...f]; l.splice(n, 0, ...l.splice(i, 1)); fixa(l); }, q = quadro(id, el('span', { class: 'ordem' }, i ? botao('left', 'Mover para antes', () => troca(i - 1)) : null, i < f.length - 1 ? botao('chev', 'Mover para depois', () => troca(i + 1)) : null, botao('x', 'Tirar do flutuante', () => fixa(f.filter((x) => x !== id)))));
    q.querySelector('.aparelho').inert = true; q.draggable = true; q.classList.add('edita'); q.ondragstart = (e) => { emOrdem.de = i; e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', ''); }; q.ondragover = (e) => { if (emOrdem.de >= 0) e.preventDefault(); };
    q.ondrop = (e) => { e.preventDefault(); const d = emOrdem.de; emOrdem.de = -1; if (d < 0 || d === i) return; const l = [...f]; l.splice(i, 0, ...l.splice(d, 1)); fixa(l); }; return q;
  }));
  // o mesmo deck do flutuante, com a música em cima. Arrumar é na janela solta
  function meuDeck() {
    solta(); const ps = paginas(); pagCasa = Math.min(pagCasa, ps.length - 1); const l = ps[pagCasa] || [], som = l.filter((t) => t.t === 'player'), resto = l.filter((t) => t.t !== 'player'), f = est.config.fixados, proprio = est.config.deck.some((p) => p.length);
    const lado = el('div', { class: 'pilha' }, som.map(() => cartao(est.cx.dados ? musica() : item('nota', 'Música', est.cx.detalhe || 'Caixinha desconectada'))), el('div', { class: 'gq dupla' }, resto.map((t) => miolo(t))));
    corpo.replaceChildren(...[ps.length > 1 ? el('div', { class: 'linha junta' }, ps.map((_, n) => { const b = pilula(String(n + 1), n === pagCasa, () => { pagCasa = n; lista(); }); b.setAttribute('aria-label', 'Página ' + (n + 1)); return b; })) : null,
      !l.length ? cartao(nota('O deck está vazio. Toque em Soltar na tela para montar.')) : lado, l.length ? el('div', { class: 'linha' }, el('span', { class: 'sub cresce' }, 'Para arrumar os quadros, toque em Soltar na tela.'), !proprio && !ordenando && f.length > 1 ? bt('Mudar a ordem', () => { ordenando = true; lista(); }) : null) : null,
      f.length && (proprio || ordenando) ? cartao(el('div', { class: 'linha' }, el('h2', { class: 'cresce' }, 'Fixados'), nota(conta(f.length, 'aparelho')), f.length > 1 ? bt(ordenando ? 'Pronto' : 'Mudar a ordem', () => { ordenando = !ordenando; lista(); }) : null), ordenando ? emOrdem(f) : proprio ? el('div', { class: 'grade' }, f.map((id) => quadro(id, botaoPin(id, fixa)))) : null) : null].filter(Boolean)); pintaCx(); pintaDetec();
  }
  async function lista() {
    if (casaVer === 'deck') { Casa.limpa(); return meuDeck(); } let l; const q = buscaCasa.trim();
    try { l = q ? await app.casaBusca(q) : Casa.lista(); } catch (e) { return falha(e); }
    if (!corpo.isConnected) return; Casa.limpa(); const pino = (id) => botaoPin(id, fixa);
    if (filtro === 'ligados') l = l.filter((i) => i.on && i.toca); else if (filtro !== 'tudo') l = l.filter((i) => i.id.startsWith(filtro + '.'));
    if (q || filtro !== 'tudo') return corpo.replaceChildren(l.length ? comodos(l.slice(0, 60), pino) : el('div', { class: 'nada' }, 'Nada encontrado'));
    const util = l.filter(ehDaCasa), cenas = l.filter((i) => i.id.startsWith('scene.'));
    corpo.replaceChildren(cenas.length ? cartao(el('h2', {}, 'Cenas'), el('div', { class: 'linha quebra junta' }, cenas.map((i) => pilula(i.nome, false, () => tocar(i, () => recado(i.nome + ' ativada')))))) : '',
      util.length ? comodos(util, pino) : cartao(nota(!ok ? 'Esperando ' + oDaCasa() + '…' : 'Nenhum aparelho ainda.')), ocultosCasa()); marcaNovos();
  }
  casaTela.lista = lista; if (!Casa.itens.size && ok) await Casa.carrega().catch(falha); if (corpo.isConnected) { casaTela.sub(); lista(); }
}
// no fim de Tudo: os que a pessoa ocultou. Guarda o nome, para quem saiu da casa enquanto estava oculto
function ocultosCasa() {
  const l = Object.entries(est.config.ocultos).map(([id, nome]) => ({ id, i: Casa.itens.get(id), nome })).sort((a, b) => a.nome.localeCompare(b.nome)); if (!l.length) return '';
  return grupo('casa:ocultos', `Ocultos (${l.length})`, 'Só neste PC', () => el('div', { class: 'pilha' }, l.map(({ id, i, nome }) => item(i ? iconeDe(i) : 'info', i ? i.nome : nome, i ? i.area || i.texto : 'Não está mais na casa', bt(i ? 'Mostrar' : 'Tirar da lista', async () => { if (await ocultar(id, false)) { desenhada = chaveTela(); casaTela.sub(); casaTela.lista(); } })))));
}
let ordenando = false, renomeando = null;
// nomes: a casa de versões antigas repete o nome do interruptor quando ele é mostrado como lâmpada
function abreNomes() {
  let l = Casa.lista(); renomeando = null;
  const denovo = async () => { await Casa.carrega(); l = Casa.lista(); desenhada = chaveTela(); if (casaTela.lista) casaTela.lista(); }, nomes = (x) => muda({ nomes: x }).then(denovo).catch(falha), cx = el('div', { class: 'pilha' });
  const pinta = () => { const n = est.config.nomes, ex = l.filter((i) => i.longo !== i.nome && i.toca).slice(0, 2); cx.replaceChildren(...(casaCx() || casaLink() ? [] : [el('span', { class: 'sub' }, ex.length ? 'Interruptor mostrado como lâmpada vinha com o nome repetido.' : n.curto ? 'Nenhum aparelho com nome repetido agora.' : 'Mostrando o nome completo.'), ...ex.map((i) => el('div', { class: 'exemplo' }, el('span', { class: 'risco' }, i.longo), el('strong', {}, i.nome))),
      item('check', 'Usar o nome curto', 'Aqui, na busca e nos alertas', seletor(n.curto, 'Usar o nome curto', () => nomes({ curto: !n.curto }))), item('bulb', 'Esconder o interruptor repetido', 'Fica só a lâmpada', seletor(n.repetido, 'Esconder o interruptor repetido', () => nomes({ repetido: !n.repetido })))]),
      renomeando ? renomear() : item('edita', 'Renomear um aparelho', casaCx() ? 'Muda em todo lugar' : 'Só neste PC', bt('Escolher', () => { renomeando = {}; pinta(); cx.querySelector('input').focus(); }))); };
    const renomear = () => {
      const fim = () => { renomeando = null; pinta(); }, i = renomeando.id && Casa.itens.get(renomeando.id), res = el('div', { class: 'pilha' });
      if (!i) return el('div', { class: 'pilha' }, el('div', { class: 'linha' }, busca('Qual aparelho?', '', async (q) => { const a = q.trim() ? await app.casaBusca(q).catch(() => []) : []; res.replaceChildren(...a.slice(0, 5).map((x) => item(iconeDe(x), x.nome, x.area || x.texto, bt('Renomear', () => { renomeando = { id: x.id }; pinta(); cx.querySelector('input').select(); })))); }), botao('x', 'Cancelar', fim)), res);
      const campo = el('input', { type: 'text', 'aria-label': 'Nome novo', value: i.nome, maxlength: 80 }), poe = async (nome) => { try { est = await app.haNome(i.id, nome); renomeando = null; recado(nome ? 'Agora se chama ' + nome : 'Voltou ao nome original'); await denovo(); } catch (e) { falha(e); } };
      campo.onkeydown = (e) => { if (e.key === 'Enter' && campo.value.trim()) poe(campo.value.trim()); if (e.key === 'Escape') fim(); };
      return el('div', { class: 'exemplo' }, el('span', { class: 'sub' }, i.longo), campo, el('div', { class: 'linha quebra junta' }, bt('Salvar', () => campo.value.trim() && poe(campo.value.trim()), null, true), !casaCx() && est.config.nomes.meus[i.id] ? bt('Desfazer', () => poe('')) : null, bt('Cancelar', fim)));
    };
  pinta(); const d = el('dialog', { class: 'pergunta grande', 'aria-label': 'Nomes dos aparelhos' }), fim = () => { d.close(); d.remove(); };
  d.append(el('div', { class: 'linha' }, el('h2', { class: 'cresce' }, 'Nomes dos aparelhos'), botao('x', 'Fechar', fim)), cx); d.oncancel = (e) => { e.preventDefault(); fim(); }; d.onclick = (e) => { if (e.target === d) fim(); }; document.body.append(d); d.showModal();
}
function parear(m) {
  const campo = el('input', { type: 'text', 'aria-label': 'Endereço da caixinha', placeholder: 'Exemplo: 192.168.0.10', class: 'cresce' }), res = el('div', { class: 'pilha' });
  const passo2 = (nome) => {
    const cod = el('input', { type: 'text', inputmode: 'numeric', maxlength: 7, class: 'codigo', 'aria-label': 'Código de 6 números', placeholder: '000000' });
    const vai1 = async () => { try { await app.cxPareia(cod.value); recado('Caixinha conectada'); } catch (e) { falha(e); } }; cod.oninput = () => { if (cod.value.replace(/\D/g, '').length === 6) vai1(); };
    res.replaceChildren(el('h2', {}, 'Digite o código que apareceu na tela' + (nome ? ' da ' + nome : '')), cod); cod.focus();
  };
  const pede = async (h, n) => { try { await app.cxCodigo(h); passo2(n); } catch (e) { falha(e); } };
  const proc = bt('Procurar na rede', async () => { proc.disabled = true; proc.lastChild.textContent = 'Procurando…'; try { const l = await app.cxProcura(); res.replaceChildren(...(l.length ? l.map((x) => item('spk', x.nome, x.host + ' · versão ' + x.versao, bt('Conectar', () => pede(x.host, x.nome), null, true))) : [el('span', { class: 'sub' }, 'Não achei nenhuma. Digite o endereço dela.')])); } catch (e) { falha(e); } proc.disabled = false; proc.lastChild.textContent = 'Procurar na rede'; }, 'search', true);
  m.append(titulo('Caixinha', est.cx.estado === 'recusada' ? est.cx.detalhe : 'Nenhuma conectada'), el('section', { class: 'cartao vazio' }, bola('spk', 'forte'), el('h2', {}, 'Conectar com a caixinha'), el('span', { class: 'sub' }, 'Um código aparece na tela dela para confirmar. As luzes e as câmeras dela vêm junto.'), proc, el('div', { class: 'linha' }, campo, bt('Usar este endereço', () => pede(campo.value))), res));
}
// manutenção: cada botão pergunta antes e conta o que aconteceu
async function procuraVersao(b) {
  b.disabled = true; try { const r = await app.cxAjustes({ chave: 'procurar_versao' }); if (!r.nova) recado('A caixinha já está na versão mais nova' + (r.atual ? ' (' + r.atual + ')' : '')); else if (await pergunta('Atualizar para a ' + r.nova + '?', (Array.isArray(r.novidades) ? r.novidades.join('. ') : r.novidades || 'Há uma versão nova.') + ' A tela da caixinha reinicia no fim.', [['sim', 'Atualizar', true]])) { await app.cxAjustes({ chave: 'instalar_versao' }); recado('Atualizando a caixinha'); } } catch (e) { falha(e); } b.disabled = false;
}
async function fazCopia(b) { b.disabled = true; b.lastChild.textContent = 'Copiando…'; try { await app.cxAjustes({ chave: 'backup' }); recado('Cópia da caixinha feita'); } catch (e) { falha(e); } b.disabled = false; b.lastChild.textContent = 'Fazer cópia'; }
const reiniciaCx = async () => { if (await pergunta('Reiniciar a tela da caixinha?', 'O que estiver aberto nela fecha. Volta em alguns segundos.', [['sim', 'Reiniciar', true]])) app.cxAjustes({ chave: 'reiniciar' }).then(() => recado('Reiniciando a tela')).catch(falha); };
const manutencao = () => el('div', { class: 'linha quebra' }, bt('Procurar versão', (e) => procuraVersao(e.currentTarget), 'restart'), bt('Fazer cópia', (e) => fazCopia(e.currentTarget), 'baixa'), bt('Reiniciar a tela', reiniciaCx, 'energia'));
// blocos da página Caixinha: a pessoa escolhe a ordem, o lado e o que fica escondido
let editaCx = false;
const blocosCx = (apps) => ({ tela: ['Tela ao vivo', telaViva], musica: ['Música e som', () => cartao(musica(), volume(), el('span', { class: 'sub' }, 'Saída do som'), el('div', { class: 'linha quebra junta', 'data-cx': 'saidas' }, saidas()))], apps: ['Abrir na caixinha', () => cartao(el('h2', {}, 'Abrir na caixinha'), apps)],
  segunda: ['Teclado e mouse', segunda], bt: ['Bluetooth', () => el('section', { class: 'cartao', 'data-cx': 'bt' }, bluetooth())], ajustes: ['Tela e modos', telaCartao], ssh: ['Terminal (SSH)', terminalCx], manut: ['Manutenção', () => grupo('cx:manut', 'Manutenção', 'Versão, cópia e reinício', manutencao)],
  sair: ['Desconectar', () => cartao(item('link', 'Desconectar este PC', 'A caixinha esquece este computador e as luzes saem daqui', bt('Desconectar', () => app.cxSair().catch(falha))))] });
function caixinhaTela(m) {
  const c = est.config.caixinha; if (!c || est.cx.estado === 'recusada') return parear(m);
  const ok = est.cx.estado === 'conectada';
  m.append(titulo((est.cx.dados && est.cx.dados.nome) || c.nome, editaCx ? 'Arraste ou use as setas para deixar do seu jeito' : c.host + ' · ' + (ok ? 'tudo certo' : est.cx.detalhe || 'conectando'), editaCx && est.config.cxBlocos ? bt('Voltar ao padrão', () => mudaEDesenha({ cxBlocos: null }), 'restart') : null, est.cx.dados ? bt(editaCx ? 'Pronto' : 'Organizar', () => { editaCx = !editaCx; desenha(); }, editaCx ? 'check' : 'edita', editaCx) : null));
  if (!est.cx.dados) return; if (est.config.cxBlocos && !localStorage.getItem('cxSsh') && ![...est.config.cxBlocos.a, ...est.config.cxBlocos.b].includes('ssh')) est.config.cxBlocos.b.push('ssh'); // bloco novo aparece para quem já tinha arrumado a página
  const apps = el('div', { class: 'appsg' }), l = blocosCx(apps), g = est.config.cxBlocos, cols = (g ? [g.a, g.b] : [['tela', 'musica', 'apps'], ['segunda', 'bt', 'ajustes', 'ssh', 'manut', 'sair']]).map((x) => x.filter((k) => l[k]));
  m.append(...blocos(l, cols, editaCx, (a, b) => { localStorage.setItem('cxSsh', '1'); return mudaEDesenha({ cxBlocos: { a, b } }); }));
  app.cxApps().then((l) => apps.replaceChildren(...l.map((a) => el('button', { type: 'button', class: 'appcx', title: 'Abrir ' + a.nome + ' na caixinha', onclick: () => cmd('abrir', a.id) }, appIcone(a), el('span', {}, a.nome))))).catch(() => apps.replaceChildren(nota('Sem resposta da caixinha.')));
  caixinhaTela.k = chaveCx(); pintaCx();
}
const chaveCx = () => { const d = est.cx.dados || {}; return JSON.stringify([est.cx.estado, !!est.cx.dados, d.saidas, d.saida_atual, d.pareados, d.proximos, d.conectado, d.bt_ligado, d.procurando]); };
function atualizaCx() { // troca só os pedaços que mudaram
  pintaCx(); const k = chaveCx(); if (k === caixinhaTela.k) return; const antes = caixinhaTela.k; caixinhaTela.k = k;
  const b = document.querySelector('section[data-cx=bt]'), s = document.querySelector('[data-cx=saidas]');
  if (JSON.parse(antes || '[]')[0] !== est.cx.estado) return desenha();
  if (b) b.replaceChildren(...bluetooth()); if (s) s.replaceChildren(...saidas());
}
