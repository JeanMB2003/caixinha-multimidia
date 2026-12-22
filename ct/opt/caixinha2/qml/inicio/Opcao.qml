import QtQuick
import ".."
import "../widgets/Catalogo.js" as Cat
// uma opcao do personalizar: q = [chave, jeito, nome, ...] (ver Catalogo.js)
Item { id: o; property var q: ["", "", ""]; readonly property string k: q[0]; readonly property var v: p.cheio[k]; height: ld.height
    Loader { id: ld; width: parent.width; sourceComponent: ({ seg: cSeg, desl: cDesl, liga: cLiga, cor: cCor, camera: cSeg, aparelho: cAp, aparelhos: cAp, membros: cMem })[o.q[1]] || null }
    Component { id: cSeg; Column { spacing: 8; Txt { text: o.q[2]; tam: 14; opacity: .8 }
        Rectangle { id: fx; width: parent.width; height: 52; radius: 18; color: Qt.rgba(1, 1, 1, .08); readonly property var l: o.q[1] === "camera" ? cx.cameras.map(c => [c.id, c.nome]).concat(p.tipo === "camera" && o.k === "camera" ? [["*", "Alternar"]] : []) : o.q[3]
            readonly property bool achou: l.some(x => x[0] === o.v)
            Row { x: 4; y: 4; Repeater { model: fx.l; Rectangle { id: sg; required property var modelData; required property int index; readonly property bool on: fx.achou ? o.v === modelData[0] : index === (o.k === "cam2" ? 1 : 0); width: (fx.width - 8) / fx.l.length; height: 44; radius: 15; color: on ? raiz.realce : "transparent"
                Txt { anchors.centerIn: parent; width: Math.min(implicitWidth, parent.width - 8); text: sg.modelData[1]; tam: 14; font.weight: Font.DemiBold; color: sg.on ? raiz.sobreRealce : "white" } MouseArea { anchors.fill: parent; onClicked: p.poe(o.k, sg.modelData[0]) } } } } } } }
    Component { id: cDesl; Item { id: ds; height: 62; property int pedido: Math.round(o.v); readonly property int agora: dl.mexendo || junta.running ? pedido : Math.round(o.v)
        Txt { text: o.q[2]; tam: 14; opacity: .8 } Txt { anchors.right: parent.right; text: ds.agora + o.q[5]; tam: 14; font.weight: Font.DemiBold }
        // o numero anda com o dedo; a previa recebe no maximo 25 mudancas por segundo
        Timer { id: junta; interval: 40; onTriggered: p.poe(o.k, ds.pedido) }
        Deslizante { id: dl; x: 12; width: parent.width - 24; y: 20; valor: (ds.agora - o.q[3]) / (o.q[4] - o.q[3]); onMudou: v => { ds.pedido = Math.round(o.q[3] + v * (o.q[4] - o.q[3])); if (!junta.running && ds.pedido !== Math.round(o.v)) junta.start() } } } }
    Component { id: cLiga; Rectangle { height: 60; radius: 18; color: Qt.rgba(1, 1, 1, .07); Column { x: 18; width: parent.width - 110; anchors.verticalCenter: parent.verticalCenter; Txt { text: o.q[2]; font.weight: Font.DemiBold; width: parent.width } Txt { visible: !!text; text: typeof o.q[3] === "string" ? o.q[3] : ""; tam: 13; opacity: .7; width: parent.width } }
        Chave { anchors.right: parent.right; anchors.rightMargin: 18; anchors.verticalCenter: parent.verticalCenter; v: !!o.v; onMudou: v => p.poe(o.k, v) } } }
    Component { id: cCor; Column { spacing: 8; readonly property bool rel: p.tipo === "relogio"
        Txt { text: o.q[2] + (o.v === "auto" ? " · preto ou branco, conforme o papel" : o.v === "tema" || o.v === "destaque" ? " · do tema" : ""); tam: 14; opacity: .8 } Row { spacing: parent.rel ? 7 : 14
        Repeater { model: (parent.parent.rel ? ["auto", "destaque"] : ["tema"]).concat(["#FFFFFF", "#79C0FF", "#7BE7A8", "#FFD166", "#FF9F6B", "#FF6B6B", "#111114"]); Rectangle { required property string modelData; readonly property bool on: o.v === modelData; width: 46; height: 46; radius: 23; color: "transparent"; border.width: on ? 3 : 0; border.color: "white"
            Rectangle { anchors.centerIn: parent; width: 34; height: 34; radius: 17; color: parent.modelData === "tema" || parent.modelData === "destaque" ? raiz.realce : parent.modelData === "auto" ? "white" : parent.modelData; border.width: 1; border.color: Qt.rgba(1, 1, 1, .25)
                Item { visible: parent.parent.modelData === "auto"; x: 17; width: 17; height: 34; clip: true; Rectangle { x: -17; width: 34; height: 34; radius: 17; color: "#111114" } } } MouseArea { anchors.fill: parent; onClicked: p.poe(o.k, parent.modelData) } } } } } }
    Component { id: cAp; EscolheAparelhos { varios: o.q[1] === "aparelhos"; titulo: o.q[2]; chave: o.k } }
    Component { id: cMem; Membros { titulo: o.q[2] } }
}
