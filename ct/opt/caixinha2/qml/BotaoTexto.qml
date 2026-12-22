import QtQuick
Rectangle { id: b; property string texto; property string icone; property bool destaque: false; property color tinta: destaque ? raiz.sobreRealce : "white"; signal tocou()
    implicitWidth: l.width + 40; width: implicitWidth; height: 48; radius: 18; color: destaque ? (m.pressed ? Qt.darker(raiz.realce, 1.15) : raiz.realce) : Qt.rgba(1, 1, 1, m.pressed ? .24 : .12)
    Row { id: l; anchors.centerIn: parent; spacing: 8; Icone { visible: !!b.icone; text: b.icone; tam: 20; color: b.tinta; anchors.verticalCenter: parent.verticalCenter } Txt { text: b.texto; tam: 16; font.weight: Font.DemiBold; color: b.tinta; anchors.verticalCenter: parent.verticalCenter } }
    MouseArea { id: m; anchors.fill: parent; onClicked: b.tocou() } }
