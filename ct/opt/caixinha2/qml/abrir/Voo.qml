import QtQuick
import ".."
import "Efeitos.js" as E
// App que nao abre em tela cheia. Em janela ou metade: uma folha cresce do icone ate o lugar dele e some quando o app desenha.
// Minimizado: so o icone voa ate a barra (la ele fica girando, ver Barra.qml). Tela cheia e com a Abertura.qml
Item {
    id: v
    property string fase: ""           // voa -> espera -> some
    property string ident
    property var de: ({ x: 0, y: 0, w: 46, h: 46 })      // com "q" (canto), e a previa da Zonas.qml: ja tem a forma do lugar, so se enche
    property var ate: null             // lugar do app; null = barra
    property var pend: null
    property var jan: null             // app que ja estava aberto: a folha e a imagem dele
    property real t: 0
    property real cobre: 1
    property color cor
    readonly property bool ativo: fase !== ""
    readonly property bool indo: fase === "voa" || fase === "espera"
    readonly property bool naBarra: ativo && !ate
    readonly property real k: E.S(t)
    function meio(a, b) { return a + (b - a) * k }
    visible: ativo
    property bool chegouJa: false      // o app ja esta no lugar, embaixo; falta a folha terminar de crescer
    property bool reserva: false       // a metade ja foi aberta para um app que ainda vai nascer (Dividir.qml nao entra nela)

    // f = o que fazer quando chegar; null = o app ainda vai abrir (depois)
    function abre(id, lugar, f) {
        larga()
        var a = raiz.app(id)
        de = abertura.deOnde(id).r; ident = id; ate = lugar; pend = f; cobre = 1; jan = f && lugar ? raiz.janelaDe(id) : null; chegouJa = false
        cor = aj.v.ef_fundo === "tema" || !a || !a.cor ? raiz.painel : a.cor
        t = 0; fase = "voa"; anima.restart(); if (lugar && !f) limite.restart(); if (lugar && f) solta() }      // os outros apps abrem espaco enquanto este voa
    function depois(f) { pend = f; if (ate || fase === "espera") solta() }
    function solta() { if (!pend) return; var f = pend; pend = null; limite.stop(); socorro.restart(); f() }
    function mostrou(id) { if (!indo || !ate || id !== ident) return; if (fase === "voa") { chegouJa = true; return } fase = "some"; opa.restart() }
    function larga() { if (!ativo) return; anima.stop(); opa.stop(); var f = pend; limpa(); if (f) f() }
    function limpa() { jan = null; fase = ""; pend = null; reserva = false; chegouJa = false; limite.stop(); socorro.stop() }
    NumberAnimation { id: anima; target: v; property: "t"; from: 0; to: 1; duration: v.ate ? 460 : 420; onFinished: if (!v.ate) v.larga(); else { v.fase = "espera"; v.solta(); if (v.chegouJa) v.mostrou(v.ident) } }
    NumberAnimation { id: opa; target: v; property: "cobre"; from: 1; to: 0; duration: 190; onFinished: v.limpa() }
    Timer { id: limite; interval: 25000; onTriggered: { raiz.avisa("O app demorou para abrir"); v.limpa() } }
    Timer { id: socorro; interval: 6000; onTriggered: v.mostrou(v.ident) }

    // folha
    Rectangle { visible: !!v.ate; opacity: v.cobre; color: !v.jan ? v.cor : v.fase === "some" ? "transparent" : Qt.rgba(raiz.painel.r, raiz.painel.g, raiz.painel.b, 1);      // solto numa metade: fechada desde o comeco, senao o texto do app que abre espaco aparecia misturado. app que ja estava aberto: so a imagem dele, nunca a cor
         radius: !v.ate ? 0 : Math.min(width / 2, height / 2, v.de.q ? v.meio(v.de.q, raiz.canto ? v.ate.r : 0) : E.canto(v.de.w / 2, v.k, raiz.canto ? v.ate.r : 0))
       
        x: v.ate ? v.meio(v.de.x, v.ate.x) : 0; y: v.ate ? v.meio(v.de.y, v.ate.y) : 0; width: v.ate ? v.meio(v.de.w, v.ate.w) : 0; height: v.ate ? v.meio(v.de.h, v.ate.h) : 0
        ImagemApp { enche: true; visible: !!v.jan; anchors.fill: parent; anchors.topMargin: v.ate && v.ate.r === 18 ? 28 * parent.width / v.ate.w : 0      // lugar da faixa da pilula
            janela: v.jan; acorda: v.indo && !!v.jan; viva: !!v.jan; raio: parent.radius; opacity: Math.min(1, v.t * 5) }
        Bolinha { opacity: v.jan ? Math.max(0, 1 - v.t * 5) : 1; visible: opacity > 0; ident: v.ident; tam: 120; anchors.centerIn: parent; scale: v.meio(v.de.q ? 76 : v.de.w, v.ate ? E.tamIco(v.ate.w, v.ate.h, 120) : 120) / 120 }
        Gira { anchors.centerIn: parent; width: 156; height: 156; vale: v.fase === "espera" } }
    // icone sozinho, em arco ate a barra
    Bolinha { visible: v.naBarra; ident: v.ident; tam: 92; transformOrigin: Item.TopLeft; scale: v.meio(v.de.w, 46) / 92
        readonly property var alvo: v.naBarra ? raiz.barraItem.centro(v.ident) : Qt.point(0, 0)
        x: v.meio(v.de.x, alvo.x - 23); y: v.meio(v.de.y, alvo.y - 25) - Math.sin(Math.PI * v.k) * 46 }
}
