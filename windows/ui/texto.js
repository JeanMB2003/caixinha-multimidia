// ---- texto deste PC para a caixinha: escreve no campo aberto lá, ou só deixa copiado
let rascunho = '';
function enviaTexto() {
  const conta = el('span', { class: 'sub cresce' }), t = el('textarea', { rows: 4, maxlength: 5000, placeholder: 'Escreva ou cole aqui', 'aria-label': 'Texto para a caixinha' }); t.value = rascunho;
  const pinta = () => { rascunho = t.value; const n = t.value.length; conta.textContent = n > 4500 ? `Faltam ${5000 - n} letras` : 'Ctrl + Enter escreve lá'; limpar.hidden = !n; for (const b of [copia, escreve]) b.disabled = !t.value.trim(); };
  const manda = (f, ok) => async () => { if (!t.value.trim()) return; try { await f(t.value); t.value = ''; recado(ok); } catch (e) { falha(e); } pinta(); };
  const vai1 = manda((x) => app.ctlEscreve(x), 'Escrito na caixinha'), copia = bt('Só copiar lá', manda((x) => app.cxTexto(x), 'Copiado na caixinha. É só colar lá.')), escreve = bt('Escrever lá', vai1, null, true), limpar = bt('Limpar', () => { t.value = ''; pinta(); t.focus(); });
  t.oninput = pinta; t.onkeydown = (e) => { if (e.key === 'Enter' && e.ctrlKey) { e.preventDefault(); vai1(); } };
  const r = cartao(el('h2', {}, 'Mandar um texto'), nota('Para escrever, toque antes no campo da caixinha onde o texto deve entrar.'), t, el('div', { class: 'linha quebra' }, conta, limpar, bt('Colar deste PC', async () => { const x = await app.areaTexto(); if (!x) return recado('Não há texto copiado neste PC.'); t.setRangeText(x.slice(0, 5000 - t.value.length + (t.selectionEnd - t.selectionStart)), t.selectionStart, t.selectionEnd, 'end'); pinta(); t.focus(); }, 'colar')), el('div', { class: 'linha quebra dir1' }, copia, escreve)); pinta(); return r;
}
