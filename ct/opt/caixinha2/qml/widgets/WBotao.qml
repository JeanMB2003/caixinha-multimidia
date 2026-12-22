import QtQuick
import ".."
// botao redondo nas cores do widget
Rectangle {
    id: r
    property alias icone: i.text
    property real tam: 44
    property bool destaque: false
    property color tinta: w.tx
    signal tocou()
    width: tam; height: tam; radius: tam / 2
    color: destaque ? w.ac : Qt.alpha(w.tx, m.pressed ? .26 : .12)
    scale: m.pressed ? .9 : 1; Behavior on scale { NumberAnimation { duration: 110 } }
    Icone { id: i; anchors.centerIn: parent; tam: r.tam * .5; color: r.destaque ? w.sobreAc : r.tinta }
    MouseArea { id: m; anchors.fill: parent; anchors.margins: -3; onClicked: r.tocou() }
}
