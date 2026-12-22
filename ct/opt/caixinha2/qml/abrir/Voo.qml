import QtQuick
import ".."
// App que nao abre em tela cheia. Em janela ou metade: uma folha cresce do icone ate o lugar dele e some quando o app desenha.
// Minimizado: so o icone voa ate a barra (la ele fica girando, ver Barra.qml). Tela cheia e com a Abertura.qml
Item {
    id: v
    property string fase: ""           // voa -> espera -> some
    property string ident
    property var de: ({ x: 0, y: 0, w: 46, h: 46 })
    property var ate: null             // lugar do app; null = barra
    property var pend: null
    property var jan: null             // app que ja estava aberto: a folha e a imagem dele
    property real t: 0
    property real cobre: 1
    property color cor
    readonly property bool ativo: fase !== ""
    readonly property bool indo: fase === "voa" || fase === "espera"
    readonly property bool naBarra: ativo && !ate
    readonly property real k: 1 - Math.pow(1 - t, 3)
    function meio(a, b) { return a + (b - a) * k }
    visible: ativo

    // f = o que fazer quando chegar; null = o app ainda vai abrir (depois)
    function abre(id, lugar, f) {
        larga()
        var a = raiz.app(id)
        de = abertura.deOnde(id).r; ident = id; ate = lugar; pend = f; cobre = 1; jan = f && lugar ? raiz.janelaDe(id) : null
        cor = aj.v.ef_fundo === "tema" || !a || !a.cor ? raiz.painel : a.cor
        t = 0; fase = "voa"; anima.restart(); if (lugar && !f) limite.restart() }
    function depois(f) { pend = f; if (fase === "espera") solta() }
    function solta() { if (!pend) return; var f = pend; pend = null; limite.stop(); socorro.restart(); f() }
    function mostrou(id) { if (indo && ate && id === ident) { fase = "some"; opa.restart() } }
    function larga() { if (!ativo) return; anima.stop(); opa.stop(); var f = pend; limpa(); if (f) f() }
    function limpa() { jan = null; fase = ""; pend = null; limite.stop(); socorro.stop() }
    NumberAnimation { id: anima; target: v; property: "t"; from: 0; to: 1; duration: v.ate ? 340 : 420; onFinished: if (!v.ate) v.larga(); else { v.fase = "espera"; v.solta() } }
    NumberAnimation { id: opa; target: v; property: "cobre"; from: 1; to: 0; duration: 190; onFinished: v.limpa() }
    Timer { id: limite; interval: 25000; onTriggered: { raiz.avisa("O app demorou para abrir"); v.limpa() } }
    Timer { id: socorro; interval: 6000; onTriggered: v.mostrou(v.ident) }

    // folha
    Rectangle { visible: !!v.ate; opacity: v.cobre; color: v.cor; radius: v.ate ? v.meio(v.de.w / 2, v.ate.r) : 0
        x: v.ate ? v.meio(v.de.x, v.ate.x) : 0; y: v.ate ? v.meio(v.de.y, v.ate.y) : 0; width: v.ate ? v.meio(v.de.w, v.ate.w) : 0; height: v.ate ? v.meio(v.de.h, v.ate.h) : 0
        ImagemApp { visible: !!v.jan; anchors.fill: parent; anchors.topMargin: v.ate && v.ate.r === 18 ? 46 * parent.width / v.ate.w : 0      // lugar da barra de titulo da janela
            janela: v.jan; acorda: v.indo && !!v.jan; viva: acorda && !!v.jan && v.jan.interno; raio: parent.radius; opacity: Math.min(1, v.t * 3) }
        Bolinha { visible: !v.jan; ident: v.ident; tam: 120; anchors.centerIn: parent; scale: v.meio(v.de.w, 120) / 120 }
        Gira { anchors.centerIn: parent; width: 156; height: 156; vale: v.fase === "espera" } }
    // icone sozinho, em arco ate a barra
    Bolinha { visible: v.naBarra; ident: v.ident; tam: 92; transformOrigin: Item.TopLeft; scale: v.meio(v.de.w, 46) / 92
        readonly property var alvo: v.naBarra ? raiz.barraItem.centro(v.ident) : Qt.point(0, 0)
        x: v.meio(v.de.x, alvo.x - 23); y: v.meio(v.de.y, alvo.y - 25) - Math.sin(Math.PI * v.k) * 46 }
}
