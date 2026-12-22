// Janela solta com a tela da caixinha
let est; const marca = el('span', { class: 'etiqueta espera' }, 'Abrindo'); let prop = 0, tela;
tela = new TelaCx((e, t) => { marca.classList.toggle('espera', e !== 'ao-vivo'); const d = e === 'ao-vivo' && tela.digitando; marca.classList.toggle('digita', !!d); marca.textContent = d ? 'Digitando na caixinha' : e === 'ao-vivo' ? 'Ao vivo' : e === 'caiu' ? t : 'Abrindo'; const p = tela && tela.c.width / tela.c.height; if (e === 'ao-vivo' && p && Math.abs(p - prop) > 0.01) { prop = p; app.telaTamanho(p); } });
document.body.append(el('header', { class: 'arrasta linha' }, el('strong', { class: 'cresce' }, 'Tela da caixinha'), marca, botao('x', 'Fechar', () => app.telaJanela(false))), el('div', { class: 'moldura' }, tela.c));
