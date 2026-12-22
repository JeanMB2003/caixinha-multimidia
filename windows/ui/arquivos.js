// Arquivos, com a mesma cara do app da caixinha: começo com recentes, pastas, espaço e FTP; dentro de uma pasta, este PC fica do lado para arrastar.
const tamanho = (n) => (n >= 1073741824 ? (n / 1073741824).toFixed(1).replace('.', ',') + ' GB' : n >= 1048576 ? (n / 1048576).toFixed(n < 10485760 ? 1 : 0).replace('.', ',') + ' MB' : n >= 1024 ? Math.round(n / 1024) + ' KB' : n + ' B');
const Arq = { pc: { p: '', pai: null, itens: [], sel: new Set() }, cx: { p: '', itens: [], sel: new Set() }, copia: null, aviso: '', comeco: null, grade: localStorage.getItem('arqGrade') !== 'nao' };
const ARQ_PASTAS = [['Imagens', 'imagem', '#d4477a'], ['Vídeos', 'filme', '#7c3fe0'], ['Músicas', 'nota', '#e8622c'], ['Downloads', 'baixa', '#13966a'], ['Documentos', 'doc', '#2f88d8'], ['Papéis de parede', 'papel', '#c98a12']];
const ARQ_TIPO = { pasta: ['pasta', '#c98a12'], img: ['imagem', '#d4477a'], vid: ['filme', '#7c3fe0'], mus: ['nota', '#e8622c'], doc: ['doc', '#2f88d8'], zip: ['zipado', '#6b6485'], app: ['apps', '#0f7f8c'], arq: ['arq', '#6b6485'] };
const EXT = { img: /\.(jpe?g|png|webp|gif|bmp|avif|heic|tiff?)$/i, vid: /\.(mp4|mkv|webm|avi|mov|m4v|mpe?g|wmv|3gp)$/i, mus: /\.(mp3|flac|ogg|opus|m4a|aac|wav|wma)$/i, doc: /\.(pdf|txt|md|od[tsp]|docx?|xlsx?|pptx?|csv|rtf|html?|json|srt|log)$/i, zip: /\.(zip|rar|7z|tar|t?gz|xz|iso)$/i, app: /\.(exe|msi|deb|apk|appimage|rpm)$/i };
const tipoArq = (i) => (i.pasta ? 'pasta' : i.t || Object.keys(EXT).find((t) => EXT[t].test(i.nome)) || 'arq');
const naArq = () => tela === 'arquivos', especial = (p) => p.startsWith(':'), noLixo = () => Arq.cx.p === ':lixeira', chaveArq = (l, i) => (l === 'pc' ? i.caminho : i.id || i.p || Arq.cx.p + '/' + i.nome);
const nItens = (n) => (n === 1 ? '1 item' : n + ' itens');

// ---- miniaturas: só as que aparecem na tela são pedidas
const olhoArq = new IntersectionObserver((l) => { for (const x of l) if (x.isIntersecting) { olhoArq.unobserve(x.target); x.target.pede(); } }, { rootMargin: '200px' });
function mini(l, i, classe = '') {
  const t = tipoArq(i), [n, cor] = ARQ_TIPO[t], d = el('span', { class: 'mini ' + classe }, icone(n, 26)); d.style.setProperty('--cor', cor);
  if ((t === 'img' || t === 'vid') && !(l === 'cx' && noLixo())) { d.pede = () => app.arqMini(l, chaveArq(l, i), i.quando).then((u) => { if (!u || !d.isConnected) return; const f = el('img', { alt: '', draggable: false }); f.onload = () => d.classList.add('tem'); f.src = u; d.append(f); if (t === 'vid') d.append(icone('play', 22)); }).catch(() => {}); olhoArq.observe(d); }
  return d;
}

// ---- ler e andar
async function leArq(l, p, mantem) {
  const x = Arq[l]; x.vez = (x.vez || 0) + 1; const vez = x.vez;
  try {
    const r = l === 'pc' ? await app.arqPC(p) : await app.arqCx({ p }); if (vez !== x.vez) return;
    const nova = !x.lido || x.p !== (l === 'pc' ? r.p : p); Object.assign(x, r, { p: l === 'pc' ? r.p : p, erro: '', lido: true, nova }); if (!mantem) x.sel.clear(); else x.sel = new Set([...x.sel].filter((k) => x.itens.some((i) => chaveArq(l, i) === k)));
  } catch (e) { if (vez !== x.vez) return; x.erro = erroLimpo(e); if (!mantem) x.itens = []; if (x.lido) recado(x.erro); }
  pintaArq(l);
}
function abreCx(p) { const x = Arq.cx; x.p = p; x.itens = []; x.lido = false; x.erro = ''; x.sel.clear(); desenha(); $('main').scrollTop = 0; }
const voltaCx = () => abreCx(especial(Arq.cx.p) ? '' : Arq.cx.p.split('/').slice(0, -1).join('/'));
function leComeco() { return app.arqCx({ p: ':inicio' }).then((r) => { Arq.comeco = r; }).catch(() => { Arq.comeco = { recentes: [], tipos: {}, lixo: 0, velha: true }; }).then(() => { if (naArq() && !Arq.cx.p) pintaComeco(); }); }

// ---- o que está escolhido
function escolhe1(l, i, e) {
  const x = Arq[l], k = chaveArq(l, i), o = Arq[l === 'pc' ? 'cx' : 'pc'];
  if (e.shiftKey && x.ultimo) { const c = x.itens.map((y) => chaveArq(l, y)), a = c.indexOf(x.ultimo), b = c.indexOf(k); if (a >= 0) for (const y of c.slice(Math.min(a, b), Math.max(a, b) + 1)) x.sel.add(y); }
  else { if (!e.ctrlKey && !e.target.closest('.escolhida') && !(x.sel.size === 1 && x.sel.has(k))) x.sel.clear(); x.sel.has(k) ? x.sel.delete(k) : x.sel.add(k); x.ultimo = k; }
  if (o.sel.size) { o.sel.clear(); pintaSel(l === 'pc' ? 'cx' : 'pc'); } pintaSel(l);
}
function pintaSel(l) { for (const b of document.querySelectorAll(`#arq-${l} [data-k]`)) b.setAttribute('aria-pressed', String(Arq[l].sel.has(b.dataset.k))); pintaAcoes(); }
const abreItem = (l, i) => { if (i.pasta) { if (l === 'pc') leArq('pc', i.caminho); else if (!noLixo()) abreCx(chaveArq('cx', i)); } else if (!(l === 'cx' && noLixo())) { if (l === 'cx') recado('Abrindo ' + i.nome); app.arqVe(l, chaveArq(l, i), i.tam).catch(falha); } };
function pintaArq(l) {
  const d = $('arq-' + l); if (!d) return; const x = Arq[l], grade = l === 'cx' && Arq.grade, solto = l === 'pc' && !x.p; d.classList.toggle('gradea', grade && x.itens.length > 0);
  if (l === 'pc') { const r = $('onde-pc'); r.textContent = x.p ? x.p.split('\\').filter(Boolean).pop() : 'Este PC'; r.title = x.p; $('sobe-pc').hidden = !x.p; $('nova-pc').disabled = !x.p; } else { const s = $('onde-cx'); if (s) s.textContent = subCx(); }
  const rola = d.scrollTop;
  d.replaceChildren(...(x.erro && !x.itens.length ? [nota(x.erro)] : !x.lido ? [nota('Abrindo…')] : x.itens.length ? x.itens.map((i, n) => {
    const sub = i.pasta ? (solto ? '' : 'Pasta') : tamanho(i.tam), b = el('button', { type: 'button', class: grade ? 'fotoa' : 'arq', title: i.nome, onclick: (e) => (solto ? abreItem(l, i) : escolhe1(l, i, e)), ondblclick: () => !solto && abreItem(l, i) },
      mini(l, i), el('span', { class: 'cresce nomea' }, el('strong', {}, i.nome), sub ? el('span', { class: 'sub' }, noLixo() && l === 'cx' ? `${sub} · some em ${i.dias} dias` : sub) : null), solto ? icone('chev', 18) : el('span', { class: 'escolhida' }, icone('check', 15)));
    b.dataset.k = chaveArq(l, i); b.setAttribute('aria-pressed', String(x.sel.has(b.dataset.k))); if (x.nova && n < 24) { b.classList.add('chega'); b.style.animationDelay = n * 14 + 'ms'; }
    if (!solto && !(l === 'cx' && noLixo())) { b.draggable = true; b.ondragstart = (e) => { if (!x.sel.has(b.dataset.k)) { x.sel.clear(); x.sel.add(b.dataset.k); pintaSel(l); } Arq.arrasta = l; e.dataTransfer.setData('text/plain', i.nome); e.dataTransfer.effectAllowed = 'copy'; const g = el('div', { class: 'levaa' }, icone(ARQ_TIPO[tipoArq(i)][0], 20), x.sel.size > 1 ? nItens(x.sel.size) : i.nome); document.body.append(g); e.dataTransfer.setDragImage(g, -12, -8); setTimeout(() => g.remove(), 0); }; b.ondragend = () => { Arq.arrasta = ''; }; }
    return b;
  }) : [el('div', { class: 'vazioa' }, icone(noLixo() && l === 'cx' ? 'lixo' : 'pasta', 44), nota(noLixo() && l === 'cx' ? 'A lixeira está vazia' : l === 'cx' && !especial(x.p) ? 'Vazia. Solte arquivos aqui' : 'Nada por aqui'))])); x.nova = false; d.scrollTop = rola; pintaAcoes();
}
const subCx = () => { const x = Arq.cx; return `Caixinha · ${x.lido ? nItens(x.itens.length) : 'abrindo'}${x.p.includes('/') ? ' · ' + x.p.split('/').slice(0, -1).join(' / ') : ''}`; };

// ---- copiar, renomear, apagar
async function copiaSel(l, arquivos) {
  const o = l === 'pc' ? 'cx' : 'pc'; let para = Arq[o].p; if (o === 'cx' && especial(para)) para = ''; if (o === 'pc' && !para) para = (await app.arqPC('')).itens.find((i) => i.nome === 'Downloads').caminho;
  if (!para) return recado('Abra primeiro uma pasta da caixinha.'); const x = Arq[l], sel = x.itens.filter((i) => x.sel.has(chaveArq(l, i))), nomes = arquivos ? arquivos.map((c) => c.split(/[\\/]/).pop()) : sel.map((i) => i.nome), la = o === 'pc' && !Arq.pc.p ? (await app.arqPC(para)).itens : Arq[o].itens, ja = nomes.filter((n) => la.some((i) => i.nome.toLowerCase() === n.toLowerCase()));
  if (!nomes.length) return; if (ja.length && !(await pergunta(ja.length === 1 ? `Substituir ${ja[0]}?` : `Substituir ${ja.length} itens?`, 'Já existe com esse nome no destino. O que está lá será trocado.', [['sim', 'Substituir', true]]))) return;
  try { await app.arqCopia({ traz: l === 'cx', para, itens: arquivos || (l === 'pc' ? sel.map((i) => i.caminho) : sel.map((i) => ({ p: chaveArq('cx', i), pasta: i.pasta, tam: i.tam }))) }); if (l === 'cx' && !Arq.pc.p) recado('Vai para os Downloads deste PC'); x.sel.clear(); pintaSel(l); } catch (e) { falha(e); }
}
const daCx = () => Arq.cx.itens.filter((i) => Arq.cx.sel.has(chaveArq('cx', i)));
async function renomeiaCx() { const i = daCx()[0], p = i && chaveArq('cx', i), n = i && await pedeTexto('Renomear', i.nome, { valor: i.nome, ok: 'Renomear' }); if (!n || n === i.nome) return; if (/[\\/]/.test(n)) return recado('Esse nome não serve.'); try { await app.arqCx({ op: 'renomear', p, para: p.split('/').slice(0, -1).join('/') + '/' + n }); } catch (e) { falha(e); } leArq('cx', Arq.cx.p); }
async function apagaCx() {
  const l = daCx(), lixo = !!(est.cx.tem || {}).arquivos2 && !Arq.cx.p.startsWith('Papéis'); if (!l.length || !(await pergunta(l.length === 1 ? `Apagar ${l[0].nome}?` : `Apagar ${l.length} itens?`, lixo ? 'Vai para a lixeira da caixinha e fica lá por 30 dias.' : 'Sai da caixinha e não dá para desfazer.', [['sim', 'Apagar', true]]))) return;
  for (const i of l) try { await app.arqCx({ op: 'apagar', p: chaveArq('cx', i) }); } catch (e) { recado(`${i.nome}: ${erroLimpo(e)}`); break; } leArq('cx', Arq.cx.p);
}
async function lixoCx(op) {
  const l = daCx(), n = l.length || Arq.cx.itens.length; if (op === 'esvaziar' && !(await pergunta(l.length ? `Apagar ${nItens(n)} de vez?` : 'Esvaziar a lixeira?', 'Não dá para desfazer.', [['sim', l.length ? 'Apagar' : 'Esvaziar', true]]))) return;
  try { await app.arqCx({ op, ids: l.map((i) => i.id) }); recado(op === 'voltar' ? 'Voltou para o lugar de antes' : 'Pronto'); } catch (e) { falha(e); } leArq('cx', Arq.cx.p);
}
// a barra de baixo aparece com o que dá para fazer com os escolhidos
function pintaAcoes() {
  const d = $('acoesa'); if (!d) return; const l = Arq.pc.sel.size ? 'pc' : 'cx', n = Arq[l].sel.size, c = Arq.copia; d.classList.toggle('fora', !n && !c);
  if (n) d.replaceChildren(el('strong', { class: 'cresce' }, n === 1 ? '1 escolhido' : n + ' escolhidos'), ...(l === 'pc' ? [bt('Mandar para a caixinha', () => copiaSel('pc'), 'up', true)] : noLixo() ? [bt('Recuperar', () => lixoCx('voltar'), 'restart', true), bt('Apagar de vez', () => lixoCx('esvaziar'), 'lixo')] : [bt('Trazer para o PC', () => copiaSel('cx'), 'baixa', true), n === 1 ? bt('Renomear', renomeiaCx, 'edita') : null, bt('Apagar', apagaCx, 'lixo')]).filter(Boolean), botao('x', 'Limpar a escolha', () => { Arq[l].sel.clear(); pintaSel(l); }));
  else if (c) { const pct = c.total ? Math.min(100, Math.round((c.feito / c.total) * 100)) : 0; let b = d.querySelector('.anda1'); if (!b) { d.replaceChildren(el('div', { class: 'cresce anda1' }, el('div', { class: 'linha' }, el('span', { class: 'cresce corta' }), el('strong')), el('div', { class: 'barrote c-cpu' }, el('i'))), bt('Cancelar', () => app.arqPara())); b = d.querySelector('.anda1'); } b.querySelector('span').textContent = `${c.traz ? 'Trazendo' : 'Mandando'} ${c.nome} · ${c.n || 1} de ${c.de || 1}` + (c.fila ? ` · mais ${c.fila} na fila` : ''); b.querySelector('strong').textContent = pct + '%'; b.querySelector('i').style.width = pct + '%'; }
}
app.ouve((n) => {
  if (n.tipo === 'copia') { Arq.copia = n.copia; if (est && naArq()) pintaAcoes(); }
  if (n.tipo === 'copiou') { Arq.copia = null; recado(n.erro || `${n.n} ${n.n === 1 ? 'arquivo copiado' : 'arquivos copiados'}`); if (est && naArq()) { pintaAcoes(); if (Arq.cx.p) leArq(n.traz ? 'pc' : 'cx', Arq[n.traz ? 'pc' : 'cx'].p, true); else leComeco(); } }
});
// soltar arquivos em cima: do outro lado ou do Explorador do Windows
function recebe(d, l, pode = () => true) {
  let dentro = 0; const serve = (e) => pode() && ((Arq.arrasta && Arq.arrasta !== l) || (!Arq.arrasta && l === 'cx' && e.dataTransfer.types.includes('Files')));
  d.ondragenter = (e) => { if (serve(e)) { dentro++; d.classList.add('alvo'); } }; d.ondragover = (e) => { if (serve(e)) e.preventDefault(); }; d.ondragleave = () => { if (--dentro <= 0) { dentro = 0; d.classList.remove('alvo'); } };
  d.ondrop = (e) => { e.preventDefault(); dentro = 0; d.classList.remove('alvo'); const f = [...e.dataTransfer.files].map((x) => app.caminhoDe(x)).filter(Boolean); if (f.length && l === 'cx') copiaSel('pc', f); else if (Arq.arrasta && Arq.arrasta !== l) copiaSel(Arq.arrasta); Arq.arrasta = ''; }; return d;
}

// ---- as duas páginas
function arquivos(m) {
  if (!cxOk()) { m.append(titulo('Arquivos', 'Deste PC para a caixinha e de volta'), cartao(item('spk', 'Caixinha', est.config.caixinha ? est.cx.detalhe || 'Conectando' : 'Conecte a caixinha para ver os arquivos dela', est.config.caixinha ? null : bt('Conectar', () => vai('caixinha'), null, true)))); return; }
  if (Arq.cx.p) return dentroArq(m);
  const q = el('input', { type: 'text', placeholder: 'Buscar na caixinha', 'aria-label': 'Buscar na caixinha' }); q.onkeydown = (e) => { if (e.key === 'Enter' && q.value.trim()) { const t = q.value.trim(); q.blur(); abreCx(':busca:' + t); } };
  m.append(el('div', { class: 'linha quebra' }, el('h1', { class: 'cresce' }, 'Arquivos'), el('label', { class: 'busca buscaa' }, icone('search', 18), q)), el('div', { id: 'comeco', class: 'pilha comecoa' }), el('div', { id: 'acoesa', class: 'acoesa fora' })); pintaComeco(); pintaAcoes(); leComeco(); app.arqCx({ p: '' }).then((r) => { Arq.cx.livre = r.livre; Arq.cx.total = r.total; pintaEspaco(); }).catch(() => {}); if (!ftpD) app.cxFtp().then((r) => { ftpD = r; pintaFtpCartao(); }).catch(() => {});
}
function pintaEspaco() { const e = $('espaco'); if (!e || !Arq.cx.total) return; const u = 1 - Arq.cx.livre / Arq.cx.total; e.replaceChildren(item('disco', 'Caixinha', `${tamanho(Arq.cx.total - Arq.cx.livre)} de ${tamanho(Arq.cx.total)}`), el('div', { class: 'barrote c-cpu' }, el('i'))); e.querySelector('.barrote i').style.width = Math.round(u * 100) + '%'; }
function pintaComeco() {
  const d = $('comeco'); if (!d) return; const c = Arq.comeco, novo = JSON.stringify(c); if (d.feito === novo) return; const antes = d.feito !== undefined; d.feito = novo;
  const rec = c && c.recentes.length ? el('section', { class: 'cartao' }, el('h2', {}, 'Recentes'), el('div', { class: 'recentes' }, c.recentes.map((i) => { const [n] = i.p.split('/'); return el('button', { type: 'button', title: `${i.nome}\nEm ${n}`, onclick: () => abreItem('cx', i) }, mini('cx', i), el('span', { class: 'sub' }, i.nome)); }))) : c && !c.velha ? null : c ? null : el('section', { class: 'cartao' }, el('h2', {}, 'Recentes'), el('div', { class: 'recentes' }, nota('Procurando…')));
  d.replaceChildren(...[rec, el('section', { class: 'cartao tiposa' }, ARQ_PASTAS.map(([n, i, cor]) => { const b = el('button', { type: 'button', onclick: () => abreCx(n) }, el('span', { class: 'bola' }, icone(i, 24)), el('strong', {}, n === 'Papéis de parede' ? 'Papéis' : n)); b.firstChild.style.background = cor; return recebePasta(b, n); })),
    el('div', { class: 'duasa' }, el('section', { class: 'cartao' }, el('h2', {}, 'Armazenamento'), el('div', { class: 'pilha', id: 'espaco' }), c && !c.velha ? el('button', { type: 'button', class: 'irpara largo', onclick: () => abreCx(':lixeira') }, bola('lixo', '', '#6b6485'), dois('Lixeira', c.lixo ? nItens(c.lixo) : 'Vazia'), icone('chev', 18)) : null), el('section', { class: 'cartao', id: 'ftpcartao' }))].filter(Boolean));
  if (antes) d.classList.add('quietoa'); pintaEspaco(); pintaFtpCartao();
}
// soltar em cima do ícone de uma pasta já manda para ela
function recebePasta(b, p) { b.ondragover = (e) => { if (e.dataTransfer.types.includes('Files')) { e.preventDefault(); b.classList.add('alvo'); } }; b.ondragleave = () => b.classList.remove('alvo'); b.ondrop = async (e) => { e.preventDefault(); const f = [...e.dataTransfer.files].map((x) => app.caminhoDe(x)).filter(Boolean); b.classList.remove('alvo'); if (!f.length) return; abreCx(p); await leArq('cx', p); copiaSel('pc', f); }; return b; }
function pintaFtpCartao() {
  const d = $('ftpcartao'); if (!d) return; const f = ftpD, n = f ? Object.values(f.pastas).filter(Boolean).length : 0, fim = f && `ftp://${est.config.caixinha.host}:${f.porta}`;
  const muda1 = async () => { if (!f.instalado) return recado('Falta o componente de FTP na caixinha'); const nova = !f.tem_senha && !f.ligado; try { const r = await app.cxFtp({ ligado: !f.ligado }); if (r.senha) ftpSenha = r.senha; delete r.senha; ftpD = r; recado(r.erro || (r.ligado ? 'FTP ligado' : 'FTP desligado')); if (nova && ftpSenha) return vai('ftp'); } catch (e) { recado(erroLimpo(e)); } pintaFtpCartao(); };
  d.replaceChildren(item('troca', 'Acesso pela rede (FTP)', !f ? 'Consultando…' : f.erro || (f.ligado ? `Ligado · ${n} ${n === 1 ? 'pasta' : 'pastas'}${f.quem.length ? ` · ${f.quem.length} conectado${f.quem.length > 1 ? 's' : ''}` : ''}` : 'Desligado'), f ? seletor(f.ligado, 'Acesso pela rede (FTP)', muda1) : null),
    ...(f && f.ligado ? [el('div', { class: 'linha quebra junta' }, bt('Copiar endereço', () => { app.copia(fim); recado('Endereço copiado'); }, 'copia'), bt(f.usuario, () => { app.copia(f.usuario); recado('Usuário copiado'); }, 'user'))] : []), el('button', { type: 'button', class: 'irpara largo', onclick: () => vai('ftp') }, bola('pastarede', '', '#c98a12'), dois('Quem vê o quê', 'Pastas, senha e permissão'), icone('chev', 18)));
}
function dentroArq(m) {
  const x = Arq.cx, nome = x.p === ':lixeira' ? 'Lixeira' : x.p.startsWith(':busca:') ? 'Busca: ' + x.p.slice(7) : x.p.split('/').pop(), real = !especial(x.p);
  const nova = (l) => async () => { const n = await pedeTexto('Nova pasta', 'Dentro de ' + (l === 'pc' ? Arq.pc.p : x.p), { ok: 'Criar', dica: 'Nome' }); if (!n) return; try { if (l === 'pc') await app.arqPasta(Arq.pc.p, n); else await app.arqCx({ op: 'pasta', p: x.p + '/' + n }); leArq(l, Arq[l].p, true); } catch (e) { falha(e); } };
  const jeito = (v) => { Arq.grade = v; localStorage.setItem('arqGrade', v ? 'sim' : 'nao'); for (const b of document.querySelectorAll('[data-jeito]')) b.classList.toggle('forte', (b.dataset.jeito === '1') === v); pintaArq('cx'); }, bj = (v, n, t) => { const b = botao(n, t, () => jeito(v), 'redondo' + (Arq.grade === v ? ' forte' : '')); b.dataset.jeito = v ? '1' : '0'; return b; };
  const cxd = recebe(el('div', { class: 'arqs', id: 'arq-cx', role: 'group', 'aria-label': 'Arquivos da caixinha' }), 'cx', () => real), pcd = recebe(el('div', { class: 'arqs', id: 'arq-pc', role: 'group', 'aria-label': 'Arquivos deste PC' }), 'pc'), sobe = botao('left', 'Subir uma pasta', () => leArq('pc', Arq.pc.pai || ''), 'redondo mini'), npc = botao('novapasta', 'Nova pasta neste PC', nova('pc'), 'redondo mini'); sobe.id = 'sobe-pc'; npc.id = 'nova-pc';
  m.append(el('div', { class: 'linha' }, botao('left', 'Voltar', voltaCx), el('div', { class: 'cresce' }, el('h1', { class: 'corta' }, nome), el('span', { class: 'sub', id: 'onde-cx' }, subCx())), bj(true, 'grade', 'Ver em grade'), bj(false, 'linhas', 'Ver em lista'), real ? botao('novapasta', 'Nova pasta', nova('cx')) : noLixo() ? bt('Esvaziar', () => { x.sel.clear(); lixoCx('esvaziar'); }, 'lixo') : null),
    el('div', { class: 'ladosa' + (noLixo() ? ' so' : '') }, el('section', { class: 'cartao' }, cxd), noLixo() ? null : el('section', { class: 'cartao' }, el('div', { class: 'linha' }, sobe, el('h2', { class: 'cresce corta', id: 'onde-pc' }, 'Este PC'), npc, botao('win', 'Abrir no Explorador', () => app.arqAbre(Arq.pc.p).catch(falha), 'redondo mini')), pcd)), el('div', { id: 'acoesa', class: 'acoesa fora' }));
  pintaArq('cx'); leArq('cx', x.p, true); if (!noLixo()) { pintaArq('pc'); leArq('pc', Arq.pc.p, true); }
}
