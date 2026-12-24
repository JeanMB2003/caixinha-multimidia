import QtQuick
import ".."
// botao de 42: uma opcao que liga e desliga, ou uma frase pronta
Rectangle { id: b; property string texto; property string icone; property bool on: false; signal tocou(); readonly property color tinta: on ? raiz.sobreRealce : "white"
    width: l.width + 32; height: 42; radius: 21; color: on ? (m.pressed ? Qt.darker(raiz.realce, 1.15) : raiz.realce) : Qt.rgba(1, 1, 1, m.pressed ? .24 : .12); Behavior on color { ColorAnimation { duration: 140 } }
    Row { id: l; anchors.centerIn: parent; spacing: 7
        Icone { visible: !!b.icone; text: b.icone; tam: 19; color: b.tinta; anchors.verticalCenter: parent.verticalCenter }
        Txt { text: b.texto; tam: 15; font.weight: Font.DemiBold; color: b.tinta; anchors.verticalCenter: parent.verticalCenter } }
    MouseArea { id: m; anchors.fill: parent; onClicked: b.tocou() } }
