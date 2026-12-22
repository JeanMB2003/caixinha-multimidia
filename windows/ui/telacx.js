// Cartão "Tela" da página Caixinha: brilho e quatro botões grandes
function telaCartao() {
  const b = (n, a, f) => { const s = el('span', { class: 'sub' }), i = el('span', { class: 'ic' }, icone(n, 24)), e = el('button', { type: 'button', class: 'azulejo', onclick: f }, i, el('span', { class: 'cresce' }, el('strong', {}, a), s)); e.diz = (t, on) => { s.textContent = t; if (on === undefined) e.removeAttribute('aria-pressed'); else e.setAttribute('aria-pressed', String(!!on)); }; return e; };
  const dnd = b('nao', 'Não perturbe', () => poeAj('nao_perturbe', !(Aj.v && Aj.v.nao_perturbe), { nao_perturbe: !(Aj.v && Aj.v.nao_perturbe) }));
  // desligado, ligado, automático: um toque passa para o próximo
  const noite = b('lua', 'Modo noturno', () => { const l = NOTURNO.map((x) => x[0]), k = l[(l.indexOf(Aj.v && Aj.v.noturno) + 1) % l.length]; poeAj('noturno', k, { noturno: k }); });
  const desc = b('snooze', 'Descanso', () => poeAj('descansar', true).then(() => recado('A caixinha está descansando'))), papel = b('papel', 'Papel de parede', abrePapelCx);
  desc.diz('Mostrar agora'); papel.diz('Papéis e cores');
  const gira = el('div', {}), g = ajPeca(el('div', { class: 'azulejos' }, dnd, noite, desc, papel), (v) => { dnd.diz(!v ? 'Sem conexão' : v.nao_perturbe ? 'Ligado' : 'Desligado', v && v.nao_perturbe); noite.diz(!v ? 'Sem conexão' : (NOTURNO.find((x) => x[0] === v.noturno) || ['', semDado])[1], v && v.noturno !== 'colorido'); if (v && v.gira !== false && !gira.firstChild) gira.append(orientacao()); });
  return cartao(cab('Tela', bt('Todos os ajustes', () => vai('cxajustes'), 'gear')), brilho(), g, gira);
}
