// Encaixe do desenho dos monitores (Pg_monitores.qml), por cima das contas de ../monitores/monitores.js. O Python e o teste no node leem este mesmo arquivo.
var MINIMO = 160, GRUDA = 70      // pontos encostados no minimo; e a que distancia o alinhamento gruda sozinho

function aoLongo(v, tam, ini, fim) {      // o lado livre: nunca escapa do vizinho, e gruda no comeco, no fim ou no meio dele
    var m = Math.min(MINIMO, tam, fim - ini), p = Math.max(ini - tam + m, Math.min(fim - m, v)), melhor = p, d = GRUDA
    for (var t of [ini, fim - tam, (ini + fim - tam) / 2]) if (Math.abs(t - p) < d) { d = Math.abs(t - p); melhor = t }
    return Math.round(melhor) }

// o monitor "id" foi solto em x, y: encosta no lado livre mais perto. A distancia conta em proporcao ao tamanho dos dois: senao um monitor bem largo iria sempre para cima. vale = mesaValida. Sem lugar: a mesa de antes
function gruda(mons, id, x, y, vale) {
    var m = mons.find(n => n.id === id), l = []
    for (var f of mons) { if (f.id === id) continue
        var ax = aoLongo(x, m.w, f.x, f.x + f.w), ay = aoLongo(y, m.h, f.y, f.y + f.h)
        for (var c of [[f.x + f.w, ay], [f.x - m.w, ay], [ax, f.y + f.h], [ax, f.y - m.h]]) l.push(c.concat(Math.hypot((c[0] - x) / (m.w + f.w), (c[1] - y) / (m.h + f.h)))) }
    l.sort((a, b) => a[2] - b[2])
    for (var p of l) { var r = mons.map(n => n.id === id ? Object.assign({}, n, { x: p[0], y: p[1] }) : n); if (vale(r)) return r }
    return mons }

// de que lado de "a" esta "b"
function ladoDe(a, b) { return b.x >= a.x + a.w - 2 ? "direita" : b.x + b.w <= a.x + 2 ? "esquerda" : b.y >= a.y + a.h - 2 ? "baixo" : "cima" }

// guardado com outros tamanhos (a Caixinha virou, mudou a escala): cada um continua do mesmo lado do vizinho. null = nao ha o que refazer
function refaz(antes, agora) {
    if (!Array.isArray(antes) || antes.length !== agora.length) return null
    var v = agora.map(m => antes.find(a => a && a.id === m.id && [a.x, a.y, a.w, a.h].every(n => typeof n === "number" && isFinite(n))))
    if (v.some(a => !a) || v.every((a, i) => a.w === agora[i].w && a.h === agora[i].h)) return null
    var r = [{ id: agora[0].id, x: v[0].x, y: v[0].y, w: agora[0].w, h: agora[0].h }], de = [v[0]]
    for (var k = 0; k < r.length; k++) for (var i = 0; i < agora.length; i++) {
        var a = de[k], b = v[i], p = r[k], m = agora[i]
        if (de.indexOf(b) >= 0) continue
        var l = ladoDe(a, b), hor = l === "direita" || l === "esquerda"
        // alinhado pelo comeco, pelo fim ou pelo meio continua assim; fora disso, a mesma distancia do comeco
        function livre(a0, at, b0, bt, p0, pt, mt) { var d = b0 - a0; if (Math.abs(d) > 1) { if (Math.abs(d + bt - at) <= 1) d = pt - mt; else if (Math.abs(d + (bt - at) / 2) <= 1) d = (pt - mt) / 2 }
            var min = Math.min(MINIMO, pt, mt); return Math.round(p0 + Math.max(min - mt, Math.min(pt - min, d))) }
        r.push({ id: m.id, w: m.w, h: m.h, x: hor ? (l === "direita" ? p.x + p.w : p.x - m.w) : livre(a.x, a.w, b.x, b.w, p.x, p.w, m.w), y: hor ? livre(a.y, a.h, b.y, b.h, p.y, p.h, m.h) : l === "baixo" ? p.y + p.h : p.y - m.h })
        de.push(b) }
    return r }
