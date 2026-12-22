// Aviso pequeno e sem som, para quando há um jogo ou vídeo em tela cheia
app.ouve((n) => {
  if (n.tipo !== 'aviso') return;
  document.body.replaceChildren(bola(ICONE_OBJETO[n.objeto] || 'cam', 'forte'), el('div', { class: 'cresce' }, el('strong', {}, n.nome), el('div', { class: 'sub' }, new Date((n.inicio || Date.now() / 1000) * 1000).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' }))), el('button', { type: 'button', class: 'bt', onclick: () => app.avisoVer() }, 'Ver'));
});
