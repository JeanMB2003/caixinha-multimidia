import QtQuick
import "Efeitos.js" as E
// Um app (ou os dois da divisao, juntos) indo para outro monitor: uma viagem so, encolhendo no meio do caminho. Aqui ficam o tempo e o lugar, em pontos da mesa; cada tela desenha o
// pedaco que passa nela (Viagem.qml). cobre (a folha fecha por cima do app) -> viaja -> espera (ele se acerta la, embaixo) -> some
Item { id: r
    property string fase: ""
    property int uid: 0
    property string ident
    property var de: ({ x: 0, y: 0, w: 1, h: 1 }); property var ate: de
    property real q0: 18; property real q1: 18
    property real t: 0; property real cobre: 0
    property var pend: null; property var jans: []
    // as folhas: uma, ou uma por metade. r0 e r1: onde cada uma esta dentro do conjunto, na saida e na chegada (0 a 1)
    property var folhas: []; readonly property var uids: folhas.map(x => x.uid); readonly property bool dupla: folhas.length > 1
    property var chega: null; property Item alvo: null      // da divisao: o que fazer quando ela encosta la, e em qual tela
    property int eixo: 0      // mudou de em pe para deitado: anda um lado de cada vez, para uma metade nunca cobrir a outra. 1 = primeiro x e largura, 2 = primeiro y e altura
    function lugar(k) { var o = folhas[k], g = f; if (!o) return g; var a = o.r0, b = o.r1, v = z => { z = E.lim(z); return z * z * (3 - 2 * z) }, X = eixo ? v(p * 2 - eixo + 1) : p, Y = eixo ? v(p * 2 - 2 + eixo) : p
        return { x: g.x + E.mix(a.x, b.x, X) * g.w, y: g.y + E.mix(a.y, b.y, Y) * g.h, w: E.mix(a.w, b.w, X) * g.w, h: E.mix(a.h, b.h, Y) * g.h } }
    readonly property var todo: ({ x: 0, y: 0, w: 1, h: 1 })
    readonly property bool ativa: fase !== ""
    readonly property bool leva: fase === "viaja" || fase === "espera"
    readonly property real p: E.M(t)
    readonly property var f: E.viaja(de, ate, p)
    readonly property real raio: E.mix(q0, q1, p)
    // f = troca o app de monitor. Quem chama ja sabe que ele esta na tela em outro lugar
    function vai(u, muda) {
        larga()
        var j = null; for (var w of raiz.janelasDe(raiz.identDe(u))) if (w.uid === u) j = w
        if (!j || !j.pronto || j.f < 1) return muda()
        jans = [j]; folhas = [{ uid: u, ident: j.ident, r0: todo, r1: todo }]; eixo = 0; chega = null; alvo = null; uid = u; ident = j.ident; de = { x: j.x, y: j.y, w: j.width, h: j.height }; ate = de; q0 = j.solto ? 22 : 18; pend = muda; t = 0; fase = "cobre"; fecha.restart() }
    // a divisao inteira, da tela t0 para a t1. sai: tira os dois de la, ja guardados na outra; entra: divide a outra, quando as folhas ja a cobrem inteira
    function vaiPar(t0, t1, us, c, sai, entra) {
        larga()
        var js = us.map(u => raiz.janelasDe(raiz.identDe(u)).find(w => w.uid === u)); if (js.some(j => !j || !j.pronto || j.f < 1)) { sai(); return entra() }
        var rel = (t, onde, k) => { var m = t.metade(onde, k); return { x: m.x / t.width, y: m.y / t.areaH, w: m.w / t.width, h: m.h / t.areaH } }, l = ["cima", "baixo"], ate1 = { x: t1.dx, y: t1.dy, w: t1.width, h: t1.areaH }
        jans = js; folhas = us.map((u, i) => ({ uid: u, ident: js[i].ident, r0: rel(t0, l[i], t0.corte), r1: rel(t1, l[i], c) })); eixo = t0.paisagem === t1.paisagem ? 0 : t1.paisagem ? 1 : 2
        uid = us[0]; ident = js[0].ident; de = { x: t0.dx, y: t0.dy, w: t0.width, h: t0.areaH }; ate = ate1; q0 = q1 = 18; pend = sai; chega = entra; alvo = t1; t = 0; fase = "cobre"; fecha.restart() }
    function parte() {
        fase = "viaja"; var g = pend; pend = null; if (g) g(); if (dupla) return anda.restart()
        var d = raiz.donoDe(uid), s = raiz.soltas[uid], m = s && s.on ? null : d.dividida ? d.metade(d.b === uid ? "baixo" : "cima", d.corte) : { x: 0, y: 0, w: d.width, h: d.areaH }
        ate = m ? { x: m.x + d.dx, y: m.y + d.dy, w: m.w, h: m.h } : { x: s.x, y: s.y, w: s.w, h: s.h }; q1 = m ? 18 : 22; anda.restart() }
    function olha() { if (fase === "espera" && firme && !pousando) { fase = "some"; abre.restart() } }
    function larga() { if (!ativa) return; fecha.stop(); anda.stop(); abre.stop(); var g = pend, h = chega; limpa(); if (g) g(); if (h) h() }
    function limpa() { fase = ""; pend = null; chega = null; alvo = null; pousando = false; pousa.stop(); jans = []; folhas = []; uid = 0; cobre = 0; t = 0; socorro.stop() }
    // a divisao so se descobre depois que os dois ja estao no lugar de la e quem estava antes ja se recolheu
    property bool pousando: false; Timer { id: pousa; interval: 380; onTriggered: { r.pousando = false; r.olha() } }
    readonly property bool firme: jans.every(j => !j || j.firme)      // fechou no meio do caminho: nao ha quem esperar
    onFirmeChanged: Qt.callLater(olha)
    NumberAnimation { id: fecha; target: r; property: "cobre"; from: 0; to: 1; duration: 80; onFinished: r.parte() }
    NumberAnimation { id: anda; target: r; property: "t"; from: 0; to: 1; duration: 600; onFinished: { r.fase = "espera"; var h = r.chega; r.chega = null; if (h) { r.pousando = true; pousa.interval = r.alvo && r.alvo.livre ? 60 : 380; h(); r.jans.forEach(j => { if (j) j.arruma() }); pousa.restart() } socorro.restart(); r.olha() } }
    NumberAnimation { id: abre; target: r; property: "cobre"; from: 1; to: 0; duration: 180; onFinished: r.limpa() }
    Timer { id: socorro; interval: 1500; onTriggered: if (r.fase === "espera") { r.fase = "some"; abre.restart() } }      // app que nao obedece ao tamanho
}
