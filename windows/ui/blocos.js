// Duas colunas de blocos que a pessoa arruma: qual aparece, em que ordem e em que lado. Usado no Início e na Caixinha.
// l = { chave: [nome, () => elemento] }; cols = [[chaves], [chaves]]; guarda(a, b) grava; soltos = chaves que seguem vivas editando
function blocos(l, cols, editando, guarda, soltos = []) {
  const bloco = (k, c, i) => {
    if (!editando) return l[k][1](); const cp = () => cols.map((x) => [...x]), move = (de) => { const x = cp(); x[c].splice(i, 1); x[c].splice(de, 0, k); guarda(...x); };
    const dentro = soltos.includes(k) ? l[k][1]() : el('div', { class: 'quieto' }, l[k][1]()); if (!soltos.includes(k)) dentro.inert = true;
    const e = el('div', { class: 'blocoe', draggable: true }, barraBloco(l[k][0], i ? botao('up', 'Subir ' + l[k][0], () => move(i - 1)) : null, i < cols[c].length - 1 ? botao('down', 'Descer ' + l[k][0], () => move(i + 1)) : null, botao(c ? 'left' : 'chev', 'Passar para a outra coluna', () => { const x = cp(); x[c].splice(i, 1); x[1 - c].push(k); guarda(...x); }), botao('x', 'Esconder: ' + l[k][0], () => { const x = cp(); x[c].splice(i, 1); guarda(...x); })), dentro);
    e.ondragstart = (v) => { blocos.leva = k; v.dataTransfer.effectAllowed = 'move'; v.dataTransfer.setData('text/plain', ''); e.classList.add('indo'); }; e.ondragend = () => { blocos.leva = ''; e.classList.remove('indo'); };
    e.ondragover = (v) => { if (blocos.leva && blocos.leva !== k) { v.preventDefault(); v.stopPropagation(); } }; e.ondrop = (v) => { if (!blocos.leva || blocos.leva === k) return; v.preventDefault(); v.stopPropagation(); poeEm(c, k); };
    return e;
  };
  // solta antes de "antes"; sem ele, no fim da coluna
  const poeEm = (c, antes) => { const de = blocos.leva, x = cols.map((y) => y.filter((z) => z !== de)), n = antes ? x[c].indexOf(antes) : x[c].length, desce = antes && cols[c].indexOf(de) >= 0 && cols[c].indexOf(de) < cols[c].indexOf(antes); x[c].splice(n + (desce ? 1 : 0), 0, de); blocos.leva = ''; guarda(...x); };
  const coluna = (c, cl) => { const d = el('div', { class: cl }, cols[c].map((k, i) => bloco(k, c, i))); if (editando) { d.ondragover = (v) => { if (blocos.leva) v.preventDefault(); }; d.ondrop = (v) => { if (blocos.leva) { v.preventDefault(); poeEm(c, ''); } }; } return d; };
  const fora = Object.keys(l).filter((k) => !cols.flat().includes(k));
  return [editando && fora.length ? cartao(el('h2', {}, 'Escondidos'), el('div', { class: 'linha quebra junta' }, fora.map((k) => bt(l[k][0], () => { const x = cols.map((y) => [...y]); x[x[0].length > x[1].length ? 1 : 0].push(k); guarda(...x); }, 'plus')))) : null,
    el('div', { class: 'colunas' }, coluna(0, 'larga'), coluna(1, 'larga dois5'))].filter(Boolean);
}
