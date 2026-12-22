import QtQuick
import ".."
// botao de um aparelho da casa (Home Assistant)
Rectangle {
    id: b
    property string eid
    property real raio: 16
    property color apagado: w.leve
    property color aceso: w.ac
    readonly property bool quadro: height >= 88 && width < height * 1.9      // quadradinho: icone em cima, nome embaixo
    readonly property var a: raiz.aparelhos[eid] || null
    readonly property bool on: !!a && a.on
    readonly property color tinta: on && aceso.a > .55 ? w.sobreAc : w.tx
    radius: Math.min(raio, height / 2); color: on ? aceso : apagado; opacity: a && !a.fora ? 1 : .55
    scale: m.pressed ? .96 : 1; Behavior on scale { NumberAnimation { duration: 110 } } Behavior on color { ColorAnimation { duration: 160 } }
    Text { id: ic; x: b.quadro ? 14 : b.width < 120 ? (b.width - width) / 2 : 14; y: b.quadro ? 12 : (b.height - height) / 2; text: b.a ? b.a.ic : "?"; font.family: "Material Design Icons"; font.pixelSize: b.quadro ? Math.min(44, b.height * (b.height < 112 ? .27 : .3)) : Math.min(28, b.height * .5); color: b.tinta }
    Column { visible: b.quadro ? b.width >= 76 : b.width >= 120; x: b.quadro ? 14 : ic.x + ic.width + 10; width: b.width - x - 10; y: b.quadro ? b.height - height - 10 : (b.height - height) / 2
        Txt { width: parent.width; text: b.a ? b.a.nome : b.eid ? "Procurando…" : "Escolha um aparelho"; tam: (b.quadro && b.width < 150 ? 14 : 15) * w.et; lineHeight: b.quadro ? .9 : 1; wrapMode: b.quadro ? Text.Wrap : Text.NoWrap; maximumLineCount: b.quadro ? 2 : 1; font.weight: Font.DemiBold; color: b.tinta }
        Txt { visible: b.height > (b.quadro ? 112 : 40); width: parent.width; text: b.a ? b.a.estado : ""; tam: 13 * w.et; color: b.tinta; opacity: .8 } }
    MouseArea { id: m; anchors.fill: parent; enabled: !!b.a; onClicked: raiz.tocaAparelho(b.eid) }
}
