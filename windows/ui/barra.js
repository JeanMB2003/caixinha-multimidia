// Faixa no topo enquanto o teclado (e o mouse) estão na caixinha
const MODS = [[1, 'Ctrl'], [2, 'Shift'], [4, 'Alt'], [8, 'Win']];
const nomeTecla = (vk) => (vk >= 112 && vk <= 135 ? 'F' + (vk - 111) : vk >= 48 && vk <= 90 ? String.fromCharCode(vk) : 'Tecla ' + vk);
function toque(foi) {
  const a = new AudioContext(), o = a.createOscillator(), g = a.createGain(), i = a.currentTime; o.frequency.setValueAtTime(foi ? 520 : 780, i); o.frequency.linearRampToValueAtTime(foi ? 780 : 520, i + 0.11); o.connect(g).connect(a.destination);
  g.gain.setValueAtTime(0.09, i); g.gain.linearRampToValueAtTime(0, i + 0.13); o.start(i); o.stop(i + 0.14); setTimeout(() => a.close(), 400);
}
app.ouve((n) => {
  if (n.tipo !== 'barra') return; if (n.som) toque(n.modo !== 'pc');
  if (n.nota) { const on = n.nota === 'sim', [m, k] = n.controle.borda; document.body.classList.remove('alerta'); return document.body.replaceChildren(el('span', { class: 'bola' + (on ? ' forte' : '') }, icone('mouse')), el('div', { class: 'cresce' }, el('strong', {}, on ? 'Passar pela borda: ligado' : 'Passar pela borda: desligado'), el('div', { class: 'sub' }, on ? 'Encoste o mouse na borda para ir à caixinha' : 'O mouse só passa pelo atalho')), el('span', { class: 'teclas' }, [...MODS.filter(([b]) => m & b).map(([, l]) => l), nomeTecla(k)].map((l) => el('kbd', {}, l)))); }
  if (n.modo === 'pc' && !n.erro) return;
  const at = n.controle[n.modo === 'tudo' ? 'mouse' : 'teclado'], fora = n.modo === 'pc';
  document.body.classList.toggle('alerta', fora);
  document.body.replaceChildren(el('span', { class: 'bola' + (fora ? ' aviso' : ' forte') }, icone(n.modo === 'tudo' ? 'mouse' : 'tecl')),
    el('div', { class: 'cresce' }, el('strong', {}, fora ? 'Teclado e mouse voltaram' : n.modo === 'tudo' ? 'Mouse e teclado na caixinha' : 'Escrevendo na caixinha'), el('div', { class: 'sub' }, fora ? n.erro : n.modo === 'tudo' ? (n.controle.ligada ? 'Volte pela borda ou pelo atalho' : 'Volte pelo atalho') : 'O mouse continua no PC')),
    ...(fora ? [] : [el('span', { class: 'teclas' }, [...MODS.filter(([m]) => at[0] & m).map(([, l]) => l), nomeTecla(at[1])].map((l) => el('kbd', {}, l))), el('button', { type: 'button', class: 'bt forte', onclick: () => app.ctlVai('pc') }, 'Voltar ao PC')]));
});
