import QtQuick
import ".."
import "Tipos.js" as T
// tocou no aviso da camera: vai para a hora em que ela viu. A gravacao so existe uns 15 s depois, ate la fica ao vivo e conta
Rectangle { id: m
    required property var pag
    required property var qd
    property var pedido: null        // { cam, t, id }
    property int voltas: 0
    property int tentou: 0
    property int falta: 0
    readonly property bool conta: !!pedido && falta > 0
    function pega() { var q = raiz.momentoCam; if (!q || pag.noInicio) return; raiz.momentoCam = null; if (pag.modo !== "vivo") pag.vivo(); pedido = q; voltas = 0; tentou = 0; passo() }
    Connections { target: raiz; function onMomentoCamChanged() { m.pega() } }
    Component.onCompleted: Qt.callLater(pega)
    Connections { target: m.pag; function onAbertoChanged() { if (m.pag.aberto && m.pedido && !m.tentou) m.pedido = null } }     // a pessoa escolheu outro evento
    Timer { interval: 500; repeat: true; running: !!m.pedido && m.pag.visible; onTriggered: m.passo() }
    function passo() {
        if (!pedido) return
        if (pag.cam !== pedido.cam) { if (tentou || ++voltas > 6) pedido = null; return }
        falta = Math.ceil(pedido.t + 15 - T.agora()); if (falta > 0) return
        if (tentou) {      // ja pediu: ainda sem gravacao, tenta de novo; abriu, acabou
            if (qd.estado === "abrindo") return
            if (!qd.estado) { pedido = null; return }
            if (++voltas < 6) return }
        else if (pedido.id && pag.lendo && ++voltas < 12) return
        if (tentou >= 4) { pedido = null; return }
        var e = pedido.id ? pag.tudo.find(x => x.id === pedido.id) : null
        if (!e && pedido.id && !tentou && voltas < 12) { if (voltas++ % 5 === 0) pag.le(); return }
        voltas = 0; tentou++
        if (e && e.clipe) pag.pula(e); else pag.vaiCerto(pedido.t - 3) }
    visible: conta; x: 14; y: 14; height: 40; width: fr.width + 28; radius: 20; color: "#D0101218"
    Row { id: fr; x: 14; anchors.verticalCenter: parent.verticalCenter; spacing: 9; Icone { text: "history"; tam: 21; anchors.verticalCenter: parent.verticalCenter }
        Txt { text: "Abrindo a hora do aviso em " + m.falta + " s"; tam: 14; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
        Icone { text: "close"; tam: 21; anchors.verticalCenter: parent.verticalCenter } }
    MouseArea { anchors.fill: parent; onClicked: m.pedido = null }
}
