.pragma library
// Onde um menu de app aparece. O app diz de que lado do botao ele quer abrir; se nao couber na tela, vira para o outro lado, e so entao desliza.
// Sem virar, o submenu ficava em cima do proprio menu e cobria os itens de baixo.
// Positioner do xdg-shell: bordas 1 cima, 2 esquerda, 4 direita, 8 baixo; direcoes 1 horizontal, 2 vertical
function eixo(ini, tam, off, ancora, lado, meu, de, ate, vira) {      // ancora e lado: -1 comeco, 0 meio, 1 fim
    function em(a, l) { return ini + (a < 0 ? 0 : a > 0 ? tam : tam / 2) + off + (l < 0 ? -meu : l > 0 ? 0 : -meu / 2) }
    function sobra(p) { return Math.max(0, de - p) + Math.max(0, p + meu - ate) }
    var p = em(ancora, lado)
    if (vira && sobra(p) > 0) { var q = em(-ancora, -lado); if (sobra(q) < sobra(p)) p = q }
    return Math.round(Math.max(de, Math.min(p, ate - meu)))
}
function lugar(p, g, pai, lim) {       // p: popup; g: tamanho dele; pai: canto de quem abriu; lim: a tela, visto da janela
    var r = p.anchorRect, a = +p.anchorEdges, l = +p.gravityEdges, f = +p.flipConstraints, o = p.offset
    function s(v, menos, mais) { return v & menos ? -1 : v & mais ? 1 : 0 }
    return { x: eixo(pai.x + r.x, r.width, o.x, s(a, 2, 4), s(l, 2, 4), g.width, lim.x, lim.x + lim.width, f & 1),
             y: eixo(pai.y + r.y, r.height, o.y, s(a, 1, 8), s(l, 1, 8), g.height, lim.y, lim.y + lim.height, f & 2) }
}
