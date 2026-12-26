// Contas de varios monitores: sem tela, sem Qt. O QML importa; o teste roda no PC com node (testes/monitores.js).
//
// mon    { id, w, h, x, y }   w/h em pontos, ja girado; x/y = lugar dele na "mesa" (os monitores lado a lado, em pontos)
// estado { mons, principal, telas: { idMon: { a, b, dividida, corte } }, soltas: { uid: { mon, x, y, w, h, on, z, max } }, casa: { uid: {...} } }
//        a/b/dividida/corte/soltas sao os mesmos do Main.qml de hoje, so que a, b e corte passam a ser de cada monitor.
//        x/y de uma janela solta sao sempre do monitor dela, nunca da mesa. casa = de onde a janela saiu quando o monitor sumiu.
// Toda funcao devolve um estado novo; o recebido nunca muda.

var BARRA = 84, MIN_W = 330, MIN_H = 300      // os mesmos numeros de hoje (Main.qml, TituloJanela.qml, BordasJanela.qml)
var BEIRA = 28, ESPERA = 250                  // dedo encostado na borda: a quantos pontos dela, e por quanto tempo (a sentir na tela)

function par(n) { return Math.round(n / 2) * 2 }
function entre(a, v, b) { return Math.max(a, Math.min(b, v)) }
function copia(o) { return JSON.parse(JSON.stringify(o)) }
function mon(mons, id) { for (var m of mons) if (m.id === id) return m; return null }

// ---- tamanho em pontos de um monitor. Em 16:9 da igual ao giro.py e ao Main.qml; nos outros formatos o lado curto continua o mesmo e o comprido acompanha
function pontos(pxW, pxH, giro, escala) {
    var virada = giro % 180 !== 0, w = virada ? pxH : pxW, h = virada ? pxW : pxH
    var longo = Math.round(1280 * 100 / entre(60, escala || 100, 130) / 32) * 32, curto = Math.floor(longo * 9 / 16)
    var r = Math.max(w, h) / Math.min(w, h)
    if (Math.abs(r - 16 / 9) > .01) longo = par(curto * r)
    return w > h ? { w: longo, h: curto } : { w: curto, h: longo } }

// ---- a mesa
function ladoALado(mons) { var x = 0; return mons.map(m => { var n = Object.assign({}, m, { x: x, y: 0 }); x += m.w; return n }) }
function cruza(a, b) { return Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)) * Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y)) }
function encostam(a, b) { return ["esquerda", "direita", "cima", "baixo"].some(l => encosta(a, b, l)) }
function encosta(a, b, lado) {      // b esta encostado neste lado de a?
    var dx = lado === "direita" ? b.x - a.x - a.w : a.x - b.x - b.w, dy = lado === "baixo" ? b.y - a.y - a.h : a.y - b.y - b.h
    if (lado === "direita" || lado === "esquerda") return Math.abs(dx) <= 2 && Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y) > 0
    return Math.abs(dy) <= 2 && Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x) > 0 }
// ninguem em cima de ninguem, e todos ligados entre si: senao haveria um monitor onde nao se chega
function mesaValida(mons) {
    if (!mons.length) return false
    for (var i = 0; i < mons.length; i++) for (var j = i + 1; j < mons.length; j++) if (mons[i].id === mons[j].id || cruza(mons[i], mons[j]) > 0) return false
    var vistos = [mons[0]]
    for (var k = 0; k < vistos.length; k++) for (var m of mons) if (vistos.indexOf(m) < 0 && encostam(vistos[k], m)) vistos.push(m)
    return vistos.length === mons.length }
function mesa(mons) { return mesaValida(mons) ? mons : ladoALado(mons) }

// em qual monitor cai um ponto da mesa (null = no vazio)
function monitorEm(mons, x, y) { for (var m of mons) if (x >= m.x && x < m.x + m.w && y >= m.y && y < m.y + m.h) return m; return null }
// de quem e um retangulo da mesa: onde esta a maior parte. Empate: fica em quem ja estava. Fora de todos: o mais perto
function monitorDe(mons, r, atual) {
    var melhor = null, area = 0
    for (var m of mons) { var c = cruza(m, r); if (c > area || (c === area && c > 0 && m.id === atual)) { melhor = m; area = c } }
    if (melhor) return melhor
    var cx = r.x + r.w / 2, cy = r.y + r.h / 2, d = Infinity
    for (var n of mons) { var e = Math.pow(cx - entre(n.x, cx, n.x + n.w), 2) + Math.pow(cy - entre(n.y, cy, n.y + n.h), 2); if (e < d) { d = e; melhor = n } }
    return melhor }
// quem esta depois desta borda, na altura (ou largura) do ponto. Mesma altura primeiro; senao o vizinho mais perto daquela altura
function vizinho(mons, id, lado, x, y) {
    var a = mon(mons, id), horiz = lado === "direita" || lado === "esquerda", p = horiz ? a.y + y : a.x + x, melhor = null, d = Infinity
    for (var b of mons) { if (b.id === id || !encosta(a, b, lado)) continue
        var ini = horiz ? b.y : b.x, fim = ini + (horiz ? b.h : b.w), e = Math.abs(p - entre(ini, p, fim)); if (e < d) { d = e; melhor = b } }
    return melhor }

// ---- ponteiro do mouse: atravessa a borda se houver vizinho; senao para nela. Entra e sai em pontos do monitor
function ponteiro(mons, id, x, y) {
    var a = mon(mons, id), m = monitorEm(mons, a.x + x, a.y + y)
    if (!m) { var l = x < 0 ? "esquerda" : x >= a.w ? "direita" : y < 0 ? "cima" : "baixo", v = vizinho(mons, id, l, x, y); if (v) m = v }
    m = m || a
    return { mon: m.id, x: entre(0, a.x + x - m.x, m.w - 1), y: entre(0, a.y + y - m.y, m.h - 1) } }

// ---- janela solta
// onde o titulo pode parar: as mesmas contas do TituloJanela.qml. Sempre sobra um pedaco para pegar
function prende(g, m) { return Object.assign({}, g, { x: par(entre(80 - g.w, g.x, m.w - 80)), y: par(entre(0, g.y, m.h - 150)) }) }
// a mesma janela em outro monitor: guarda o tamanho em pontos, encolhe so se nao couber e fica na mesma posicao relativa
function cabeEm(g, de, para) {
    if (g.max) { var r = cabeEm(Object.assign({}, g, g.max, { max: null }), de, para); return Object.assign({}, r, { max: { x: r.x, y: r.y, w: r.w, h: r.h }, x: 0, y: 0, w: para.w, h: para.h - BARRA }) }
    var w = par(entre(Math.min(MIN_W, para.w - 20), g.w, para.w - 20)), h = par(entre(Math.min(MIN_H, para.h - 90), g.h, para.h - 90))
    function lugar(p, livre, novo) { return livre > 0 ? entre(0, p / livre, 1) * novo : novo / 2 }
    return Object.assign({}, g, { mon: para.id, w: w, h: h, x: par(lugar(g.x, de.w - g.w, para.w - w)), y: par(lugar(g.y, de.h - BARRA - g.h, para.h - BARRA - h)) }) }

// ---- a mesma janela em duas telas (parte 1). Aqui x/y sao da mesa contada a partir da caixinha: mons[0] e ela, em 0,0
function toca(m, g) { return cruza(m, g) > 0 }
// ate onde o titulo vai com varios monitores: basta sobrar um pedaco para pegar em algum deles. Com um so, igual ao prende
function prendeMesa(mons, g) {
    var x = g.x, y = g.y, d = Infinity
    for (var m of mons) { var a = entre(m.x + 80 - g.w, g.x, m.x + m.w - 80), b = entre(m.y, g.y, m.y + m.h - 150), e = Math.pow(a - g.x, 2) + Math.pow(b - g.y, 2); if (e < d) { d = e; x = a; y = b } }
    return Object.assign({}, g, { x: x, y: y }) }
// puxar a borda: h e v dizem o lado (-1 esquerda/cima, 1 direita/baixo). O limite sai dos monitores onde a janela esta, que podem ficar a esquerda ou acima da caixinha
function puxa(mons, g, h, v, dx, dy, minW, minH) {
    var l = mons.filter(m => toca(m, g)), n = {}; if (!l.length) l = [mons[0]]
    var x0 = Math.min(...l.map(m => m.x)), y0 = Math.min(...l.map(m => m.y)), x1 = Math.max(...l.map(m => m.x + m.w)), y1 = Math.max(...l.map(m => m.y + m.h))
    if (h > 0) n.w = Math.max(minW, Math.min(x1 - Math.max(x0, g.x), g.w + dx))
    if (v > 0) n.h = Math.max(minH, Math.min(y1 - BARRA - g.y, g.h + dy))
    if (h < 0) { n.x = par(Math.max(Math.min(x0, g.x), Math.min(g.x + g.w - minW, g.x + dx))); n.w = g.x + g.w - n.x }
    if (v < 0) { n.y = par(Math.max(Math.min(y0, g.y), Math.min(g.y + g.h - minH, g.y + dy))); n.h = g.y + g.h - n.y }
    return n }
// encaixar a janela numa proporcao (medidas aprovadas em 26/12/2026: DIVISAO-E-PROPORCAO.md). Vale para o miolo do app; a faixa da pilula (28) fica por fora.
// base: a janela como a pessoa deixou. null = nao cabe neste monitor sem torcer a proporcao nem apertar o app
var PROPS = [["21:9", 21 / 9], ["16:9", 16 / 9], ["4:3", 4 / 3], ["1:1", 1], ["9:16", 9 / 16]]
function proporcao(m, base, r, minW, minH) {
    var bh = base.h - 28, W = m.w - 24, H = m.h - 74 - 16 - 28, w = .75 * Math.sqrt(base.w * bh * r), h = w / r, k = Math.min(1, .8 * W / w, .8 * H / h); w *= k; h *= k
    k = Math.max(1, minW / w, (minH - 28) / h); w *= k; h *= k; if (w > W + 2 || h > H + 2) return null
    w = par(w); h = par(h) + 28; return { x: par(entre(m.x + 12, base.x + base.w / 2 - w / 2, m.x + m.w - 12 - w)), y: par(entre(m.y + 8, base.y + base.h / 2 - h / 2, m.y + m.h - 82 - h)), w: w, h: h } }
function desloca(g, dx, dy) { return Object.assign({}, g, { x: g.x + dx, y: g.y + dy, max: g.max ? Object.assign({}, g.max, { x: g.max.x + dx, y: g.max.y + dy }) : null }) }
// soltou inteira em um monitor onde ela nao cabe: encolhe. No meio de dois ela fica como esta
function assenta(mons, g) {
    var l = mons.filter(m => toca(m, g)); if (l.length !== 1 || g.max) return g
    var m = l[0], w = par(Math.min(g.w, Math.max(MIN_W, m.w - 20))), h = par(Math.min(g.h, Math.max(MIN_H, m.h - 90)))
    return Object.assign({}, g, { w: w, h: h, y: par(entre(m.y, g.y, m.y + m.h - 150)) }) }
// pagina da propria caixinha: soltou no meio de dois, vai inteira para onde esta a maior parte
function inteira(mons, g) {
    if (g.max || mons.filter(m => toca(m, g)).length < 2) return g
    var m = monitorDe(mons, g), w = par(Math.min(g.w, Math.max(MIN_W, m.w - 20))), h = par(Math.min(g.h, Math.max(MIN_H, m.h - 90)))
    return Object.assign({}, g, { w: w, h: h, x: par(entre(m.x, g.x, m.x + m.w - w)), y: par(entre(m.y, g.y, m.y + m.h - 150)) }) }
// a mesa mudou: cada janela acompanha o monitor dela; se ele sumiu, volta inteira para a caixinha
function remonta(antes, agora, g) {
    if (antes.length < 2) return g
    var de = monitorDe(antes, g), para = mon(agora, de.id), casa = agora[0]
    if (para && de.id !== casa.id) return para.w === de.w && para.h === de.h ? desloca(g, para.x - de.x, para.y - de.y) : semMon(desloca(cabeEm(desloca(g, -de.x, -de.y), de, para), para.x, para.y))
    if (!para) return semMon(cabeEm(desloca(g, -de.x, -de.y), de, casa))
    if (!antes.some(m => !mon(agora, m.id) && toca(m, g))) return g
    var w = Math.min(g.w, casa.w - 20); return Object.assign({}, g, { w: w, x: par(entre(0, g.x, casa.w - w)) }) }
// o monitor m saiu: guarda onde estava cada janela dele. Voltou o mesmo: volta quem nao foi mexida enquanto isso, como no Windows
function lembra(antes, m, soltas, depois) {
    var js = {}; for (var k in soltas) if (depois[k] && monitorDe(antes, soltas[k]).id === m.id) js[k] = { era: soltas[k], ficou: depois[k] }
    return { chave: m.chave, m: m, js: js } }
function devolve(memoria, mons, soltas) {
    var s = Object.assign({}, soltas), m = memoria && mons.find(x => x.chave === memoria.chave); if (!m) return s
    for (var k in memoria.js) { var g = s[k], f = memoria.js[k].ficou, e = memoria.js[k].era; if (!g || g.x !== f.x || g.y !== f.y || g.w !== f.w || g.h !== f.h) continue
        s[k] = remonta([mons[0], Object.assign({}, memoria.m, { id: m.id })], [mons[0], m], Object.assign({}, e, { on: g.on, z: g.z })) }
    return s }
// arrastar uma janela que enche o monitor: ela volta ao tamanho de antes, com o ponteiro no mesmo lugar do titulo. px: onde o ponteiro pegou
function desenche(g, px) { var w = g.max.w, f = entre(0, (px - g.x) / g.w, 1); return { w: w, h: g.max.h, dx: Math.round(px - g.x - f * w) } }
// app novo aberto direto neste monitor. n: quantas soltas ja ha, para uma nao cobrir a outra por inteiro. Monitor na vertical: janela em pe, sempre dentro da largura
function abreEm(m, n) {
    var w = par(Math.min(960, m.w - 60)), h = par(Math.min(m.h > m.w ? Math.round(w * 1.25) : 600, m.h - 100)), x = Math.round((m.w - w) / 4) * 2 + n * 34, y = 10 + n * 4
    return { x: m.x + par(entre(0, x, m.w - w)), y: m.y + par(entre(0, y, m.h - BARRA - h)), w: w, h: h } }
// tela cheia no segundo monitor guarda em "tela" o lugar de antes: aqui a janela volta a ele
function semTela(g) { return g && g.tela ? Object.assign({}, g, g.tela, { tela: null }) : g }
// a tela cheia da caixinha no segundo monitor: sem titulo e com a barra escondida (casa). A outra e a que o proprio app pede (video, F11)
function comTela(g, m, casa) { var v = casa && g.max ? g.max : g
    return Object.assign({}, g, { tela: { x: v.x, y: v.y, w: v.w, h: v.h, max: casa ? null : g.max || null }, x: m.x, y: m.y, w: m.w, h: m.h, max: null }) }
// ---- janela solta levada ate a beirada, igual em todos os monitores. Na vertical: em cima e embaixo as metades, nos lados tela cheia. Na horizontal: nos lados as metades, em cima tela cheia
// onde os monitores se encostam tambem vale, mas so com o ponteiro parado ali um instante (emenda): passando direto, a janela atravessa
function beira(mons, x, y) {
    var m = monitorEm(mons, x, y); if (!m) return null
    var d = { esquerda: x - m.x, direita: m.x + m.w - 1 - x, cima: y - m.y, baixo: m.y + m.h - 1 - y }
    var l = m.w > m.h ? [["esquerda", "cima"], ["direita", "baixo"], ["cima", "cheia"]] : [["cima", "cima"], ["baixo", "baixo"], ["esquerda", "cheia"], ["direita", "cheia"]]
    for (var k of l) { var p = k[0] === "cima" || k[0] === "baixo", e = mons.some(o => o !== m && encosta(m, o, k[0]) && (p ? x >= o.x && x < o.x + o.w : y >= o.y && y < o.y + o.h))
        if (d[k[0]] < (e ? 28 : 12)) return { m: m, lado: k[1], emenda: e } }
    return null }
var MEIO = 8
// estas janelas, juntas, escondem o retangulo todo? A folga e o arredondamento das metades
function cobre(janelas, r) {
    var l = janelas.map(g => ({ x: g.x - MEIO - 1, y: g.y - 4, X: g.x + g.w + MEIO + 1, Y: g.y + g.h + 4 })), X = r.x + r.w, Y = r.y + r.h
    var xs = [r.x, X], ys = [r.y, Y]; for (var g of l) { xs.push(g.x, g.X); ys.push(g.y, g.Y) }
    xs = xs.filter(a => a >= r.x && a <= X).sort((a, b) => a - b); ys = ys.filter(a => a >= r.y && a <= Y).sort((a, b) => a - b)
    for (var i = 1; i < xs.length; i++) for (var k = 1; k < ys.length; k++) { var x = (xs[i - 1] + xs[i]) / 2, y = (ys[k - 1] + ys[k]) / 2
        if (xs[i] > xs[i - 1] && ys[k] > ys[k - 1] && !l.some(g => x > g.x && x < g.X && y > g.y && y < g.Y)) return false }
    return l.length > 0 }
// de um monitor para o outro, inteira: o mesmo tamanho se couber, no mesmo lugar relativo
function muda(g, de, para) { return semMon(desloca(cabeEm(desloca(g, -de.x, -de.y), de, para), para.x, para.y)) }
function semMon(g) { var r = Object.assign({}, g); delete r.mon; return r }

// ---- arrastar pelo titulo
// Dedo e mouse sao diferentes: o mouse atravessa de verdade; o dedo nao sai do vidro. Com o dedo, encostar na borda e esperar um
// instante escolhe o vizinho, e so ao soltar a janela vai. Voltar da borda desiste.
function pega(estado, uid, x, y, dedo) { var g = estado.soltas[uid]; return { uid: uid, dedo: !!dedo, de: g.mon, g0: copia(g), px: x, py: y, borda: "", desde: 0, alvo: "", previa: null } }
// x, y: do monitor "onde" (o de pega, no dedo). t em milissegundos. Devolve { arrasto, g }: g e onde a janela aparece agora
function leva(estado, arr, onde, x, y, t) {
    var a = Object.assign({}, arr), mons = estado.mons, de = mon(mons, a.de)
    if (!a.dedo && onde !== a.de) {
        var para = mon(mons, onde), n = cabeEm(Object.assign({}, a.g0, a.g0.max || {}, { max: null }), de, para), fx = entre(0, (a.px - a.g0.x) / a.g0.w, 1)
        return { arrasto: Object.assign(a, { alvo: onde }), g: prende(Object.assign(n, { x: x - fx * n.w, y: y - Math.min(a.py - a.g0.y, 24) }), para) } }
    var g = prende(Object.assign({}, a.g0, { x: a.g0.x + x - a.px, y: a.g0.y + y - a.py, max: null }), de)
    a.alvo = ""; a.previa = null
    if (a.dedo) {
        var b = x <= BEIRA ? "esquerda" : x >= de.w - BEIRA ? "direita" : y <= BEIRA ? "cima" : y >= de.h - BEIRA ? "baixo" : ""
        // pegou a janela ja na beirada: so vale depois de sair dela uma vez, ou de andar em direcao a borda
        if (b && Math.abs(x - a.px) + Math.abs(y - a.py) < 12) b = ""
        if (b !== a.borda) { a.borda = b; a.desde = t }
        var v = b && vizinho(mons, a.de, b, x, y)
        if (v && t - a.desde >= ESPERA) { a.alvo = v.id; a.previa = entra(a.g0, de, v, b, x, y) } }
    return { arrasto: a, g: g } }
// onde a janela nasce no vizinho: encostada no lado por onde entrou, na altura do dedo
function entra(g0, de, para, lado, x, y) {
    var n = cabeEm(Object.assign({}, g0, g0.max || {}, { max: null }), de, para), gx = de.x + x - para.x, gy = de.y + y - para.y
    if (lado === "direita") { n.x = 0; n.y = gy - 23 } else if (lado === "esquerda") { n.x = para.w - n.w; n.y = gy - 23 }
    else if (lado === "baixo") { n.y = 0; n.x = gx - n.w / 2 } else { n.y = para.h - BARRA - n.h; n.x = gx - n.w / 2 }
    n.x = par(entre(0, n.x, para.w - n.w)); n.y = par(entre(0, n.y, para.h - BARRA - n.h)); return n }
function solta(estado, arr, g) { var e = copia(estado); e.soltas[arr.uid] = arr.dedo && arr.alvo ? copia(arr.previa) : copia(g); delete e.casa[arr.uid]; return e }

// ---- quem esta onde
function vazia(m) { return { a: 0, b: 0, dividida: false, corte: Math.max(m.w, m.h) / 2 } }
function novo(mons, principal) { var e = { mons: mesa(mons), principal: mon(mons, principal) ? principal : mons[0].id, telas: {}, soltas: {}, casa: {} }; for (var m of e.mons) e.telas[m.id] = vazia(m); return e }
function lugarDe(estado, uid) {
    for (var id in estado.telas) { var t = estado.telas[id]; if (t.a === uid) return { mon: id, onde: t.dividida ? "cima" : "cheia" }; if (t.dividida && t.b === uid) return { mon: id, onde: "baixo" } }
    var g = estado.soltas[uid]; return g && g.on ? { mon: g.mon, onde: "janela" } : { mon: "", onde: "min" } }
function tira(e, uid) { for (var id in e.telas) { var t = e.telas[id]; if (t.a === uid) { t.a = t.dividida ? t.b : 0; t.b = 0; t.dividida = false } else if (t.dividida && t.b === uid) { t.b = 0; t.dividida = false } } }
// cheia | cima | baixo | janela | min, em qualquer monitor. E o "Mandar para a outra tela" do menu e da voz
function poe(estado, uid, id, onde, g) {
    var e = copia(estado); tira(e, uid); delete e.casa[uid]; var t = e.telas[id], m = mon(e.mons, id)
    if (onde === "janela") { var v = e.soltas[uid] || g, de = mon(e.mons, v.mon) || m; e.soltas[uid] = Object.assign(v.mon === id || !v.mon ? prende(copia(v), m) : cabeEm(v, de, m), { mon: id, on: true }); return e }
    if (onde === "min") { if (e.soltas[uid]) e.soltas[uid].on = false; return e }
    delete e.soltas[uid]
    if (onde === "cheia") Object.assign(t, { a: uid, b: 0, dividida: false })
    else { var outro = t.dividida ? (onde === "cima" ? t.b : t.a) : t.a; if (!t.dividida) t.corte = Math.max(m.w, m.h) / 2; t.dividida = true; t.a = onde === "cima" ? uid : outro; t.b = onde === "cima" ? outro : uid }
    return e }

// ---- monitor que some e volta
// Soltas vao para quem ficou, do mesmo jeito. Tela cheia e metades: se a tela que ficou estava livre, ela assume tudo; senao vao para a barra (nada tapa o que se via).
function sumiu(estado, id) {
    if (!mon(estado.mons, id) || estado.mons.length < 2) return estado      // o ultimo nunca some: a sessao espera ele voltar
    var e = copia(estado), velho = mon(e.mons, id), t = e.telas[id]
    var resto = e.mons.filter(m => m.id !== id), dono = mon(resto, e.principal) || resto[0], td = e.telas[dono.id]
    e.casa = e.casa || {}
    function lembra(uid, d) { if (uid && !(e.casa[uid] && e.casa[uid].mon !== id)) e.casa[uid] = Object.assign({ mon: id, corte: t.corte, mw: velho.w, mh: velho.h }, d) }
    lembra(t.a, { onde: t.dividida ? "cima" : "cheia" }); if (t.dividida) lembra(t.b, { onde: "baixo" })
    if ((t.a || t.dividida) && !td.a && !td.dividida) e.telas[dono.id] = { a: t.a, b: t.b, dividida: t.dividida, corte: par(t.corte / Math.max(velho.w, velho.h) * Math.max(dono.w, dono.h)) }
    for (var u in e.soltas) { var g = e.soltas[u]; if (g.mon !== id) continue; lembra(+u, { onde: "janela", g: copia(g) }); e.soltas[u] = cabeEm(g, velho, dono) }
    delete e.telas[id]; e.mons = mesa(resto)
    if (e.principal === id) { e.eraPrincipal = id; e.principal = dono.id }
    return e }
// Volta tudo o que a pessoa nao mexeu enquanto isso (mexer = poe/solta/fechou, que apagam a "casa")
function voltou(estado, m) {
    if (mon(estado.mons, m.id)) return estado
    var e = copia(estado); e.mons = mesa(e.mons.concat([copia(m)])); e.telas[m.id] = vazia(m)
    if (e.eraPrincipal === m.id) { e.principal = m.id; delete e.eraPrincipal }
    var t = e.telas[m.id], novoM = mon(e.mons, m.id)
    for (var u in e.casa) { var c = e.casa[u], n = +u; if (c.mon !== m.id) continue
        var igual = c.mw === m.w && c.mh === m.h      // voltou com o mesmo tamanho: exatamente como estava
        if (c.onde === "janela") { if (e.soltas[u]) e.soltas[u] = Object.assign(igual ? c.g : cabeEm(c.g, { w: c.mw, h: c.mh }, novoM), { on: e.soltas[u].on, z: e.soltas[u].z }) }
        else { tira(e, n); if (c.onde === "baixo") t.b = n; else t.a = n; if (c.onde !== "cheia") { t.dividida = true; t.corte = igual ? c.corte : par(c.corte / Math.max(c.mw, c.mh) * Math.max(m.w, m.h)) } }
        delete e.casa[u] }
    if (t.dividida && !(t.a && t.b)) { t.a = t.a || t.b; t.b = 0; t.dividida = false }
    return e }
function fechou(estado, uid) { var e = copia(estado); tira(e, uid); delete e.soltas[uid]; delete e.casa[uid]; return e }

// ---- arrumacao guardada: uma para cada conjunto de monitores (so o da sala; sala + mesa...)
function chave(mons) { return mons.map(m => m.id).sort().join("+") }
function guarda(todas, estado) {
    var r = copia(todas || {}); r[chave(estado.mons)] = { principal: estado.principal, mons: estado.mons.map(m => ({ id: m.id, x: m.x, y: m.y })) }; return r }
// monitores achados agora + o que estava guardado. Arquivo velho, quebrado ou que nao serve mais: lado a lado, como se fosse a primeira vez
function carrega(todas, mons) {
    var v = todas && todas[chave(mons)], l = mons.map(m => { var g = v && Array.isArray(v.mons) && v.mons.find(x => x && x.id === m.id); return Object.assign({}, m, { x: g && isFinite(g.x) ? +g.x : NaN, y: g && isFinite(g.y) ? +g.y : NaN }) })
    if (!l.every(m => isFinite(m.x) && isFinite(m.y)) || !mesaValida(l)) l = ladoALado(mons)
    return novo(l, v && v.principal) }
