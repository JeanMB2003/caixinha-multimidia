import QtQuick
import ".."
// botao baixo, de 40, para o topo e para o lado dos titulos
Rectangle { id: b; property string texto; property string icone; property bool destaque: false; readonly property color tinta: destaque ? raiz.sobreRealce : "white"; signal tocou()
    width: l.width + 32; height: 40; radius: 20; color: destaque ? (m.pressed ? Qt.darker(raiz.realce, 1.15) : raiz.realce) : Qt.rgba(1, 1, 1, m.pressed ? .24 : .12)
    Row { id: l; anchors.centerIn: parent; spacing: 7
        Icone { visible: !!b.icone; text: b.icone; tam: 20; color: b.tinta; anchors.verticalCenter: parent.verticalCenter }
        Txt { text: b.texto; tam: 15; font.weight: Font.DemiBold; color: b.tinta; anchors.verticalCenter: parent.verticalCenter } }
    MouseArea { id: m; anchors.fill: parent; anchors.margins: -4; onClicked: b.tocou() } }
