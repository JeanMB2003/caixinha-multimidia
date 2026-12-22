// ---- texto deste PC para a caixinha (fica copiado lá)
let rascunho = '';
function enviaTexto() {
  const t = el('textarea', { rows: 3, maxlength: 5000, placeholder: 'Escreva ou cole aqui', 'aria-label': 'Texto para a caixinha' }); t.value = rascunho; t.oninput = () => { rascunho = t.value; };
  const manda = async () => { if (!t.value.trim()) return recado('Escreva ou cole um texto primeiro.'); try { await app.cxTexto(t.value); t.value = rascunho = ''; recado('Copiado na caixinha. É só colar lá.'); } catch (e) { recado(erroLimpo(e)); } };
  t.onkeydown = (e) => { if (e.key === 'Enter' && e.ctrlKey) manda(); };
  return cartao(el('h2', {}, 'Enviar texto para a caixinha'), el('span', { class: 'sub' }, 'Fica copiado lá, pronto para colar.'), t, el('div', { class: 'linha quebra' }, bt('Colar deste PC', async () => { const x = await app.areaTexto(); if (!x) return recado('Não há texto copiado neste PC.'); t.value = rascunho = x.slice(0, 5000); t.focus(); }, 'colar'), bt('Copiar na caixinha', manda, null, true)));
}
