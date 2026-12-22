// Lista à esquerda e o assunto à direita, como nos Ajustes da caixinha. grupos = [[{ k, n (ícone), a, b, f (desenha) ou vai (abre outra tela) }]]
const listaSel = {};
function listaPainel(chave, grupos) {
  const todos = grupos.flat().filter(Boolean), aberto = chave in listaSel; let sel = todos.find((x) => x.k === listaSel[chave] && x.f) || todos.find((x) => x.f);
  const cx = el('div', { class: 'lp' + (aberto ? ' aberto' : '') }), lista = el('div', { class: 'lplista' }), painel = el('div', { class: 'lppainel' });
  const pinta = () => {
    lista.replaceChildren(...grupos.map((g) => el('section', { class: 'cartao' }, g.filter(Boolean).map((x) => el('button', { type: 'button', class: 'serv', 'data-k': x.k, 'aria-current': x === sel ? 'true' : null, onclick: () => { if (x.vai) return x.vai(); listaSel[chave] = x.k; sel = x; cx.classList.add('aberto'); pinta(); $('main').scrollTop = 0; } }, bola(x.n), dois(x.a, x.b), icone('chev', 18))))));
    painel.replaceChildren(el('div', { class: 'linha' }, botao('left', 'Voltar à lista', () => { cx.classList.remove('aberto'); delete listaSel[chave]; }, 'redondo volta'), el('h1', {}, sel.a)), ...[sel.f()].flat(Infinity).filter(Boolean));
  };
  cx.append(lista, painel); pinta(); cx.pinta = pinta; return cx;
}
