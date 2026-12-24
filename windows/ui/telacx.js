// Cartão "Tela" da página Caixinha: brilho e quatro quadros. Tocar no quadro abre a página dele; a chave (ou o botão) ao lado faz na hora
function telaCartao() {
  const b = (n, a, abre, faz) => { const s = el('span', { class: 'sub' }), e = el('div', { class: 'azulejo' }, el('button', { type: 'button', class: 'irpara', title: 'Abrir ' + a, onclick: abre }, el('span', { class: 'ic' }, icone(n, 24)), el('span', { class: 'cresce' }, el('strong', {}, a), s)), faz || null); e.diz = (t, on) => { s.textContent = t; if (on !== undefined) { e.classList.toggle('on', !!on); faz.setAttribute('aria-checked', String(!!on)); } }; return e; };
  const dnd = b('nao', 'Não perturbe', () => vaiCx('dnd'), seletor(false, 'Não perturbe na caixinha', () => { const x = !(Aj.v && Aj.v.nao_perturbe); poeAj('nao_perturbe', x, { nao_perturbe: x }); }));
  const noite = b('lua', 'Modo noturno', () => vaiCx('tela'), seletor(false, 'Modo noturno na caixinha', () => { const k = Aj.v && Aj.v.noturno !== 'colorido' ? 'colorido' : 'noturno'; poeAj('noturno', k, { noturno: k }); })); // o automático fica na página
  const desc = b('snooze', 'Descanso', () => vaiCx('desc'), botao('play', 'Mostrar o relógio agora', () => poeAj('descansar', true).then(() => cxOk() && recado('A caixinha está descansando')), 'redondo mini')), papel = b('papel', 'Papel de parede', abrePapelCx);
  desc.diz('Relógio na tela'); papel.diz('Papéis e cores');
  const gira = el('div', {}), g = ajPeca(el('div', { class: 'azulejos' }, dnd, noite, desc, papel), (v) => { dnd.diz(!v ? 'Sem conexão' : v.nao_perturbe ? 'Ligado' : 'Desligado', v && v.nao_perturbe); noite.diz(!v ? 'Sem conexão' : (NOTURNO.find((x) => x[0] === v.noturno) || ['', semDado])[1], v && v.noturno !== 'colorido'); if (v && v.gira !== false && !gira.firstChild) gira.append(orientacao()); });
  return cartao(cab('Tela', bt('Todos os ajustes', () => vai('cxajustes'), 'gear')), brilho(), g, gira);
}
