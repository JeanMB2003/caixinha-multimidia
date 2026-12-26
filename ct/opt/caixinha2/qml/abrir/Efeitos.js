.pragma library
// Os efeitos de abrir app (aprovados no mockup "Como o app abre"). So contas: dado o instante t, diz onde tudo esta.
// Medidas numa tela de W x H. c = { de, r: icone, br: barra, gr: gaveta } em {x, y, w, h}
var LISTA = {
    ini: [["cresce", "Cresce do ícone"], ["mergulho", "Mergulho"], ["cartao", "Cartão"], ["onda", "Onda"]],
    bar: [["vira", "A barra vira o app"], ["cresce", "Cresce do ícone"], ["pulo", "Pulo"], ["folha", "Folha"]],
    gav: [["vira", "A gaveta vira o app"], ["cresce", "Cresce do ícone"], ["cortina", "Cortina"], ["abre", "Abrem caminho"]] }
var PADRAO = { ini: "cresce", bar: "vira", gav: "vira" }
var DUR = { ini: { cresce: 460, mergulho: 600, cartao: 680, onda: 560 }, bar: { vira: 480, cresce: 500, pulo: 780, folha: 480 }, gav: { vira: 480, cresce: 550, cortina: 520, abre: 690 } }
function certo(de, ef) { return DUR[de][ef] ? ef : PADRAO[de] }

function curva(x1, y1, x2, y2) {      // cubic-bezier
    var f = (a, b, s) => 3 * a * s * (1 - s) * (1 - s) + 3 * b * s * s * (1 - s) + s * s * s
    return x => { if (x <= 0) return 0; if (x >= 1) return 1; var a = 0, b = 1, s = x
        for (var i = 0; i < 18; i++) { if (f(x1, x2, s) < x) a = s; else b = s; s = (a + b) / 2 } return f(y1, y2, s) } }
var S = curva(.2, 0, 0, 1), M = curva(.5, 0, .2, 1), C = curva(.6, 0, .2, 1), O = curva(.45, 0, .3, 1), SAI = curva(.4, 0, 1, 1), MOLA = curva(.3, 1.45, .5, 1), O2 = curva(.5, 0, .3, 1), PULA = curva(.2, .7, .3, 1), SUAVE = curva(.42, 0, .58, 1)
function lim(v) { return Math.max(0, Math.min(1, v)) }
function mix(a, b, p) { return a + (b - a) * p }
function entre(a, b, p) { return { x: mix(a.x, b.x, p), y: mix(a.y, b.y, p), w: mix(a.w, b.w, p), h: mix(a.h, b.h, p) } }
function canto(q, p, fim) { if (fim === undefined) fim = 18; var k = [[0, q], [.12, Math.max(q, 128)], [.3, Math.max(q, 128)], [.6, Math.max(q, 104)], [1, fim]]; for (var i = 1; i < 5; i++) if (p <= k[i][0]) return mix(k[i - 1][1], k[i][1], (p - k[i - 1][0]) / (k[i][0] - k[i - 1][0])); return fim }
// medidas que valem em qualquer monitor: nada aqui pergunta qual e ele, so o tamanho
function tamIco(w, h, max) { return Math.max(40, Math.min(max || 176, .4 * Math.min(w, h))) }      // o icone no meio da folha
function pedacoBarra(W, H, cx) { var w = Math.min(W, H) - 16; return { x: Math.max(8, Math.min(W - 8 - w, cx - w / 2)), y: H - 74, w: w, h: 66 } }      // a barra vira o app: em tela larga so o pedaco em volta do icone
function recuo(W, H, d) { return 1 - d / Math.max(W, H) }      // a tela inicial recua em pontos, nao em porcentagem: em 9:16 da os .92 aprovados
function viaja(a, b, p) { var r = entre(a, b, p), k = 1 - .3 * Math.sin(Math.PI * p); return { x: r.x + r.w * (1 - k) / 2, y: r.y + r.h * (1 - k) / 2, w: r.w * k, h: r.h * k } }      // de um monitor para o outro
var PARADO = { f: { x: 0, y: 0, w: 0, h: 0 }, q: 0, i: { x: 0, y: 0, w: 1, h: 1 }, op: 0, cm: 1, hs: 1, ho: 1, hy: 0, hx: 0, hyo: 0, gy: 0, go: 0 }

// f, q: folha do app e o canto dela; i: icone; op: folha visivel; cm: 0 cor do painel, 1 cor do app; h*: tela inicial; g*: gaveta
function quadro(ef, t, c, W, H) {
    var cheia = { x: 0, y: 0, w: W, h: H }, ti = tamIco(W, H), meio = { x: (W - ti) / 2, y: (H - ti) / 2, w: ti, h: ti }, r = c.r, cx = r.x + r.w / 2, cy = r.y + r.h / 2
    var o = Object.assign({}, PARADO, { hx: W / 2, hyo: H / 2, op: 1 }), p
    var home = (p, s, op, y) => { o.hs = mix(1, s, p); o.ho = mix(1, op, p); o.hy = (y || 0) * p }
    var incha = (de, q, p) => { o.f = entre(de, cheia, p); o.q = canto(q, p) }
    var onda = (x, y, raio) => { o.f = { x: x - raio, y: y - raio, w: raio * 2, h: raio * 2 }; o.q = raio }
    var k = c.de + "." + ef
    if (k === "ini.cresce") { p = S(t / 460); incha(r, r.w / 2, p); o.i = entre(r, meio, p); home(p, recuo(W, H, 102), .35) }
    else if (k === "ini.mergulho") { p = M(t / 520); incha(r, r.w / 2, p); home(p, 4.2, 0); o.hx = cx; o.hyo = cy
        var lado = mix(r.w, ti, S(t / 520)); o.i = { x: o.f.x + (o.f.w - lado) / 2, y: o.f.y + (o.f.h - lado) / 2, w: lado, h: lado } }   // o icone vai no meio da folha
    else if (k === "ini.cartao") { var ka = Math.min(560, H * .76), kl = Math.min(472, W * .8), kt = { x: (W - kl) / 2, y: (H - ka) / 2, w: kl, h: ka }; p = t / 680
        if (p < .48) { p = S(p / .48); o.f = entre(r, kt, p); o.q = mix(r.w / 2, 60, p) } else { p = C((p - .48) / .52); o.f = entre(kt, cheia, p); o.q = mix(60, 18, p) }
        o.i = entre(r, meio, S(t / 330)); home(S(t / 340), recuo(W, H, 64), .45) }
    else if (k === "ini.onda") { onda(cx, cy, mix(r.w / 2, Math.hypot(W, H) * 1.02, O(t / 560))); o.i = entre(r, meio, S((t - 90) / 460)) }
    else if (k === "bar.vira") { p = S(t / 480); incha(c.br, 24, p); o.i = entre(r, meio, p); o.cm = lim(t / 230); home(p, recuo(W, H, 77), .4, -52) }
    else if (k === "bar.cresce") { p = S(t / 500); var kb = { x: W / 9, y: H * .328, w: W * 7 / 9, h: H * .672 }
        if (p < .42) { o.f = entre(r, kb, p / .42); o.q = mix(r.w / 2, 80, p / .42) } else { o.f = entre(kb, cheia, (p - .42) / .58); o.q = mix(80, 18, (p - .42) / .58) }
        o.i = entre(r, meio, S(t / 460)); home(S(t / 460), recuo(W, H, 102), .4) }
    else if (k === "bar.pulo") { var ta = ti * 208 / 176, a = { x: (W - ta) / 2, y: (H - ta) / 2 - ti * 68 / 176, w: ta, h: ta }; p = lim(t / 560); o.i = p < .6 ? entre(r, a, PULA(p / .6)) : entre(a, meio, SUAVE((p - .6) / .4))
        incha(meio, ti / 2, S((t - 400) / 380)); o.op = lim((t - 400) / 60); home(S(t / 500), 1, .4) }
    else if (k === "bar.folha") { p = S(t / 480); o.f = { x: 0, y: H * (1 - p), w: W, h: H }; o.q = mix(68, 18, p); o.i = entre(r, meio, p); home(p, recuo(W, H, 154), .4) }
    else if (k === "gav.vira") { p = S(t / 480); incha(c.gr, 26, p); o.i = entre(r, meio, p); o.cm = lim(t / 230); o.go = 1 - lim(t / 200); home(p, recuo(W, H, 77), .4) }
    else if (k === "gav.cresce") { p = S((t - 70) / 480); incha(r, r.w / 2, p); o.i = entre(r, meio, p); o.gy = (c.gr.h + 110) * SAI(t / 280); o.go = t < 280 ? 1 : 0; home(S(t / 480), recuo(W, H, 77), .4) }
    else if (k === "gav.cortina") { p = S(t / 520); incha({ x: c.gr.x, y: cy - 2, w: c.gr.w, h: 4 }, 2, p); o.i = entre(r, meio, p); o.go = 1 - lim((t - 120) / 260) }
    else if (k === "gav.abre") { p = O2((t - 170) / 520); o.i = entre(r, meio, MOLA((t - 120) / 440)); onda(o.i.x + o.i.w / 2, o.i.y + o.i.w / 2, mix(r.w / 2, Math.hypot(W, H) * 1.02, p)); o.op = t > 170 ? 1 : 0; o.go = 1 - lim((t - 260) / 220) }
    return o }

// os outros apps da gaveta saindo da frente (dx, dy = distancia ate o escolhido)
function fuga(ef, t, dx, dy) {
    var p
    if (ef === "cortina") { p = S(t / 300); return { x: 0, y: (Math.abs(dy) < 48 ? 0 : dy < 0 ? -300 : 300) * p, s: 1, o: 1 - p } }
    if (ef === "abre") { var n = Math.hypot(dx, dy) || 1; p = lim((t - n * .175) / 260); p = p * p * (3 - 2 * p) * .5 + p * p * .5; return { x: dx / n * 180 * p, y: dy / n * 180 * p, s: 1 - p / 2, o: 1 - p } }
    return { x: 0, y: 0, s: 1, o: 1 } }
