.pragma library
// os gestos do touchpad do Windows. So contas, sem tela: entra o que os dedos fizeram, sai uma lista do que o mouse faz.
// ["m", dx, dy] anda, ["b", botao, 1 ou 0] aperta e solta, ["r", dx, dy] rola, ["i", vx, vy] continua rolando depois de soltar
var ESQ = 272, DIR = 273, FOLGA = 6, TOQUE = 260, DUPLO = 300, SEGURA = 180
function novo() { return { p: {}, n: 0, max: 0, t0: 0, ult: 0, tx: 0, ty: 0, moveu: false, segue: false, arrasta: false, tap: -1e9, eixo: 0, vx: 0, vy: 0 } }
// devagar e preciso, rapido atravessa a tela. vel: 0 a 1; v: pontos por milissegundo
function ganho(vel, v) { return 1.5 * Math.pow(2, (vel - .5) * 2.4) * (.75 + Math.min(1.75, v * 1.1)) }
function toca(g, l, t) {
    if (!g.n) { g.p = {}; g.max = 0; g.t0 = t; g.tx = g.ty = 0; g.moveu = false; g.eixo = 0; g.vx = g.vy = 0; g.segue = t - g.tap < DUPLO }
    for (var i = 0; i < l.length; i++) { if (!g.p[l[i].id]) g.n++; g.p[l[i].id] = { x: l[i].x, y: l[i].y } }
    g.max = Math.max(g.max, g.n); if (g.max > 1) g.segue = false; g.ult = t; return [] }
function anda(g, l, t, vel) {
    var sx = 0, sy = 0, s = []
    for (var i = 0; i < l.length; i++) { var p = g.p[l[i].id]; if (!p) continue; sx += l[i].x - p.x; sy += l[i].y - p.y; p.x = l[i].x; p.y = l[i].y }
    if (!g.n || (!sx && !sy)) return s
    sx /= g.n; sy /= g.n; g.tx += sx; g.ty += sy; var dt = Math.max(4, t - g.ult); g.ult = t
    if (!g.moveu) { if (Math.hypot(g.tx, g.ty) < FOLGA) return s; g.moveu = true; if (g.segue && !g.arrasta) { g.arrasta = true; s.push(["b", ESQ, 1]) } }
    if (g.max === 1 || g.arrasta) { var k = ganho(vel, Math.hypot(sx, sy) / dt); s.push(["m", sx * k, sy * k]) }
    else if (g.n === 2 && g.max === 2) {
        if (!g.eixo) g.eixo = Math.abs(g.ty) >= Math.abs(g.tx) ? 1 : 2      // so um sentido por vez: a pagina nao foge de lado
        if (g.eixo === 1) sx = 0; else sy = 0
        g.vx = g.vx * .6 + sx / dt * .4; g.vy = g.vy * .6 + sy / dt * .4; s.push(["r", sx, sy]) }
    return s }
function segura(g) { if (!g.segue || g.arrasta || g.n !== 1 || g.max !== 1) return []; g.arrasta = g.moveu = true; return [["b", ESQ, 1]] }
function solta(g, l, t) {
    var antes = g.n
    for (var i = 0; i < l.length; i++) if (g.p[l[i].id]) { delete g.p[l[i].id]; g.n-- }
    if (antes === 2 && g.n < 2 && g.max === 2 && g.moveu && !g.arrasta && t - g.ult < 50 && Math.hypot(g.vx, g.vy) > .15) return [["i", g.vx, g.vy]]
    if (g.n > 0) return []
    if (g.arrasta) { g.arrasta = false; g.tap = -1e9; return [["b", ESQ, 0]] }
    if (g.moveu || t - g.t0 > TOQUE || g.max > 2) { g.tap = -1e9; return [] }
    if (g.max === 2) return [["b", DIR, 1], ["b", DIR, 0]]
    g.tap = t; return [["b", ESQ, 1], ["b", ESQ, 0]] }
function larga(g) { var a = g.arrasta; Object.assign(g, novo()); return a ? [["b", ESQ, 0]] : [] }
