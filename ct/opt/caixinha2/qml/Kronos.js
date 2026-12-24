.pragma library
// a fala do Quiron, frase por frase, e o dia que ela cita
function frases(pal) { var r = [], ini = 0; for (var i = 0; i < pal.length; i++) if (/[.!?…]["')]*$/.test(pal[i]) || i === pal.length - 1) { r.push([ini, i + 1]); ini = i + 1 } return r }
function frase(fs, i) { for (var k = 0; k < fs.length; k++) if (i < fs[k][1]) return k; return fs.length }
var DIAS = { domingo: "Domingo", segunda: "Segunda", "terça": "Terça", quarta: "Quarta", quinta: "Quinta", sexta: "Sexta", "sábado": "Sábado" }
function qual(p, dias) {
    p = p.toLowerCase().replace(/-feira/, "").replace(/[^a-zà-ú]/g, "")
    if (p === "hoje" || p === "agora") return 0
    if (p === "amanhã") return 1
    return DIAS[p] ? dias.findIndex(d => d.nome === DIAS[p]) : -1 }
// o ultimo dia dito ate a palavra i, dentro da frase de agora; antes de ele dizer, o primeiro que a frase vai citar
function dia(pal, i, f, dias) {
    if (!f) return -1
    for (var k = Math.min(i, f[1] - 1); k >= f[0]; k--) { var d = qual(pal[k], dias); if (d >= 0) return d }
    for (k = f[0]; k < f[1]; k++) { d = qual(pal[k], dias); if (d >= 0) return d }
    return -1 }
