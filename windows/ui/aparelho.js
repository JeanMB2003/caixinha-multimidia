// Um aparelho de perto (botão direito nele, ou tocar nele editando o deck): outro nome e, se for luz, brilho e cor
const ORIGINAIS = ['#ffd9a8', '#ffffff', '#cfe3ff', '#ff5a4f', '#ff9f2e', '#ffe14d', '#48d06a', '#35c9d6', '#3f7bff', '#9a5bff', '#ff5fb3'];
const matizDe = (c) => { const [r, g, b] = [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16) / 255), M = Math.max(r, g, b), d = M - Math.min(r, g, b); return !d || d / M <= 0.4 ? -1 : ((M === r ? (g - b) / d + 6 : M === g ? (b - r) / d + 2 : (r - g) / d + 4) * 60) % 360; }; // -1: clara demais, é luz branca
// os controles de um aparelho, para a janelinha e para a página do flutuante. fim(): terminou; mudou(): trocou o nome
// semNome: na janela da caixinha o nome fica nos ajustes do aparelho
function corpoAparelho(id, fim, mudou, semNome) {
  const i = Casa.itens.get(id), d = el('div', { class: 'pilha corpoap' }); if (i.outro) return semNome ? corpoOutro(id, d) : el('div', { class: 'pilha' }, corpoOutro(id, d), botaoOcultar(id, fim));
  const campo = el('input', { type: 'text', class: 'cresce', 'aria-label': 'Nome', value: i.nome, maxlength: 40 });
  const poe = async (nome) => { try { est = await app.haNome(id, nome, false); await Casa.carrega(); fim(); if (mudou) mudou(); } catch (e) { falha(e); } }, salva = () => { const n = campo.value.trim(); if (n === i.nome) return fim(); poe(n === i.doHa ? '' : n); };
  let mexeu = 0; const segue = []; // os controles acompanham a luz, menos enquanto a pessoa mexe
  campo.onkeydown = (e) => { if (e.key === 'Enter') salva(); }; let espera;
  const luz = (x) => { mexeu = Date.now(); clearTimeout(espera); espera = setTimeout(() => app.casaLuz(id, x).catch(falha), 120); };
  const brilho1 = () => { const b = barraCheia('sun', 'Brilho', (v) => luz({ pct: v }), { min: 1 }), s = (j) => b.poe(j.on ? j.alt || 1 : 1, j.on ? undefined : 'Apagada'); segue.push(s); s(i); return b; };
  const faixa = (classe, rot, max, le, f) => { const r = el('input', { type: 'range', class: 'faixal ' + classe, min: 0, max, 'aria-label': rot }), poe1 = (v) => { r.classList.toggle('sem', v === null); if (v !== null) { r.value = Math.round(v); if (classe === 'matiz') r.style.setProperty('--c', hexa(v, 100, 50)); } };
    r.oninput = () => { const v = Number(r.value); poe1(v); f(v); }; const s = (j) => poe1(le(j)); segue.push(s); s(i); return r; };
  const matizCor = (j) => { const h = j.cor ? matizDe(j.cor) : -1; return h < 0 ? null : h; };
  const bolas = () => { const l = ORIGINAIS.map((c) => { const b = el('button', { type: 'button', class: 'corluz', 'aria-label': 'Cor ' + c, onclick: () => { luz({ cor: c }); mexeu = 0; } }); b.style.background = c; return b; }), s = (j) => { const h = j.cor ? matizDe(j.cor) : -1; l.forEach((b, n) => { const x = matizDe(ORIGINAIS[n]), q = Math.abs(x - h); b.classList.toggle('on', h >= 0 && x >= 0 && Math.min(q, 360 - q) < 12); }); }; segue.push(s); s(i); return el('div', { class: 'cores' }, l); };
  const liga = () => { const b = bt('', () => tocar(Casa.itens.get(id))), s = (j) => { b.lastChild.textContent = confirmar === id ? 'Toque de novo' : id.startsWith('light.') ? (j.on ? 'Apagar' : 'Acender') : j.on ? 'Desligar' : 'Ligar'; }; b.append(''); s(i); b.pinta = s; return b; };
  const botaoLiga = i.toca && /^(light|switch|fan|input_boolean)\./.test(id) ? liga() : null;
  d.append(...[i.regula && brilho1(), i.quente && el('h3', {}, 'Temperatura'), i.quente && faixa('tom', 'Temperatura da luz, de quente a fria', 100, (j) => (j.tom === null || j.tom === undefined ? null : j.tom * 100), (v) => luz({ tom: v / 100 })),
    i.colorida && el('h3', {}, 'Cor'), i.colorida && faixa('matiz', 'Cor', 359, matizCor, (h) => luz({ cor: hexa(h, 100, 50) })), i.colorida && bolas(), botaoLiga,
    ...(semNome ? [] : [el('h3', {}, 'Nome'), el('div', { class: 'linha junta' }, campo, bt('Salvar', salva, null, true)), nota(casaCx() ? 'Muda em todo lugar: aqui, na caixinha, na página web e na voz.' : 'Muda só neste PC.' + (i.nome !== i.doHa ? ' Na casa: ' + i.doHa + '.' : '')), i.nome !== i.doHa ? bt('Voltar ao nome original', () => poe('')) : null, botaoOcultar(id, fim)])].filter(Boolean));
  Casa.liga(id, (j) => { if (!d.isConnected || !j) return; if (botaoLiga) botaoLiga.pinta(j); if (Date.now() - mexeu > 2500) for (const f of segue) f(j); });
  return d;
}
// ocultar vale só neste PC: o aparelho sai das listas, das contas e da busca, e continua na casa. Volta em Tudo, no fim
async function ocultar(id, sim) {
  const i = Casa.itens.get(id), nome = (i && i.nome) || est.config.ocultos[id] || 'Aparelho', o = { ...est.config.ocultos }, x = {}, c = est.config, sem = (l) => l && l.filter((y) => y !== id); if (sim) o[id] = nome; else delete o[id];
  if (sim && ([...c.fixados, ...(c.inicioCasa || [])].includes(id) || c.deck.some((p) => p.some((t) => t.id === id && t.t === 'ha')))) {
    const r = await pergunta(`Ocultar “${nome}”?`, 'Ele também está no Meu deck ou no Início.', [['fica', 'Deixar lá'], ['tira', 'Tirar de lá também']]); if (!r) return false;
    if (r === 'tira') Object.assign(x, { fixados: sem(c.fixados), inicioCasa: sem(c.inicioCasa), deck: c.deck.map((p) => p.filter((t) => !(t.t === 'ha' && t.id === id))) });
  }
  if (!await muda({ ocultos: o, ...x })) return false; await Casa.carrega().catch(() => {}); recado(sim ? nome + ' ficou oculto. Para ver de novo: Tudo, Ocultos' : nome + ' voltou'); return true;
}
const botaoOcultar = (id, fim) => { const ja = id in est.config.ocultos; return el('div', { class: 'linha' }, bt(ja ? 'Mostrar na Casa' : 'Ocultar neste PC', async () => { if (await ocultar(id, !ja)) fim(); }, ja ? 'check' : 'olhofora')); };
// portão dá passagem para a rua: abrir e fechar só no segundo toque; parar vai direto. Quem sabe é a caixinha; numa que ainda não diz, vale o nome
const ehPortao = (i) => (typeof i.outro.pergunta === 'boolean' ? i.outro.pergunta : /\b(portao|portoes|porta|garagem|cancela)\b/.test(chao(i.nome)));
function botaoCortina(id, i, [ic, n, f]) {
  const t = el('strong', {}, n); let certo = false, tempo; const larga = () => { clearTimeout(tempo); certo = false; t.textContent = n; }, espera = () => { certo = true; t.textContent = 'Toque de novo'; clearTimeout(tempo); tempo = setTimeout(larga, 4000); };
  const b = el('button', { type: 'button', class: 'grandej', 'data-faz': f, onclick: async () => { if (f !== 'para' && !certo && ehPortao(Casa.itens.get(id) || i)) return espera(); const sim = certo; larga(); try { if ((await app.casaCortina(id, f, sim)).confirma) espera(); } catch (e) { falha(e); } } }, icone(ic, 28), t); b.disabled = i.fora; return b;
}
// cortina: ela não diz quanto está aberta, então são três botões. Os outros só mostram as medidas
function corpoOutro(id, d) {
  let k = ''; const pinta = (i) => { if (!i || !i.outro) return; const novo = JSON.stringify([i.outro, i.fora]); if (novo === k) return; k = novo;
    if (i.outro.tipo === 'cor') return d.replaceChildren(el('div', { class: 'cortinaj' }, [['up', 'Abrir', 'abre'], ['pause', 'Parar', 'para'], ['down', 'Fechar', 'fecha']].map((x) => botaoCortina(id, i, x))));
    d.replaceChildren(el('h3', {}, 'O que ele mostra'), i.outro.medidas.length ? el('div', { class: 'medidas' }, i.outro.medidas.map(([v, n]) => el('div', {}, el('strong', {}, v), el('span', { class: 'sub' }, n)))) : nota('Nenhuma medida agora.')); }; Casa.liga(id, pinta); return d;
}
async function abreAparelho(id, mudou) {
  const i = Casa.itens.get(id); if (!i || (typeof paginaLuz === 'function' && paginaLuz(id))) return;
  if (typeof Jan !== 'undefined' && est.ha.via === 'caixinha' && !est.ha.so) { if (!Apar.d) await leApar(); if (temApar()) return Jan.d ? Jan.vai('ap', { id }) : Jan.abre('ap', { id }); } // caixinha antiga: a janelinha de antes
  const d = el('dialog', { class: 'pergunta aparelhod', 'aria-label': i.nome }), fim = () => { d.close(); d.remove(); };
  if (i.cam) { d.classList.add('camd'); const v = botao('volta', 'Voltar', () => c.sobe()), n = el('h2', { class: 'titd' }), s = el('span', { class: 'sub' }), c = corpoCamera(id, (x) => { v.hidden = !x.dentro; n.textContent = x.titulo; s.textContent = x.sub; }); d.sobe = c.sobe; d.append(el('div', { class: 'linha' }, v, el('div', { class: 'cresce' }, n, s), botao('x', 'Fechar', fim)), c, botaoOcultar(id, fim)); } else
  d.append(el('div', { class: 'linha' }, el('h2', { class: 'cresce titd' }, i.nome), botao('x', 'Fechar', fim)), corpoAparelho(id, fim, mudou));
  d.oncancel = (e) => { e.preventDefault(); if (!d.sobe || !d.sobe()) fim(); }; d.onclick = (e) => { if (e.target === d) fim(); };
  document.body.append(d); d.showModal(); d.querySelector('[aria-label=Fechar]').blur();
}
// botão direito num aparelho, em qualquer tela
document.addEventListener('contextmenu', (e) => { const q = e.target.closest && e.target.closest('.quadrinho[data-id]'); if (q && Casa.itens.has(q.dataset.id)) { e.preventDefault(); abreAparelho(q.dataset.id); } });
