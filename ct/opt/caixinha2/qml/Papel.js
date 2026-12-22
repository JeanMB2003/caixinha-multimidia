.pragma library
// Letras em cima do papel de parede: UMA cor para a tela inicial inteira (relogio, nomes dos apps, bolinhas).
// Nada de contorno nem brilho na letra: onde o papel atrapalha, e o papel que escurece (ou clareia) de leve, numa passagem suave.
// cheio: papel muito desenhado (foto, quadrinho); ai o nome do app ganha uma plaquinha atras.
// "luzes" vem do papel/luz.py (0 preto, 1 branco); a tela mostra o papel cortado para encher (tw x th)
var PARTES = 9
function linhas(luzes, tw, th) {        // media e variacao de cada faixa da tela, de cima para baixo
    var L = luzes.length, C = luzes[0].length, e = Math.max(tw / 9, th / 16), pw = 9 * e, ph = 16 * e, ox = (pw - tw) / 2, oy = (ph - th) / 2, r = []
    var c0 = Math.max(0, Math.floor(ox / pw * C)), c1 = Math.min(C, Math.ceil((tw + ox) / pw * C))
    for (var i = 0; i < PARTES; i++) {
        var y = th * (i - .5) / (PARTES - 1), l0 = Math.max(0, Math.floor((y + oy) / ph * L)), l1 = Math.min(L, Math.ceil((y + th / (PARTES - 1) + oy) / ph * L)), s = 0, q = 0, n = 0
        for (var l = l0; l < l1; l++) for (var c = c0; c < c1; c++) { var v = luzes[l][c]; s += v; q += v * v; n++ }
        r.push(n ? [s / n, Math.sqrt(Math.max(0, q / n - s * s / n / n))] : [0, 0]) }
    return r }
function forca(m, preta) {              // quanto o papel precisa mudar ali para a letra ficar facil de ler
    var v = preta ? Math.max(0, m[0] - m[1]) : Math.min(1, m[0] + m[1])
    return Math.min(.5, Math.max(0, preta ? (.54 - v) / (1 - v) : 1 - .52 / Math.max(.01, v))) }
// quer: "auto", "branca" ou "preta"
function decide(luzes, tw, th, quer) {
    var nada = []; for (var i = 0; i < PARTES; i++) nada.push(0)
    if (!luzes || !luzes.length) return { preta: quer === "preta", veu: nada, cheio: false }
    var l = linhas(luzes, tw, th), b = l.map(m => forca(m, false)), p = l.map(m => forca(m, true)), soma = a => a.reduce((x, y) => x + y, 0)
    var preta = quer === "auto" ? soma(p) < soma(b) - .15 : quer === "preta", f = preta ? p : b
    return { preta: preta, cheio: soma(l.map(m => m[1])) / PARTES > .14, veu: f.map((x, i) => Math.round((x * 2 + f[Math.max(0, i - 1)] + f[Math.min(PARTES - 1, i + 1)]) / 4 * 100) / 100) } }
