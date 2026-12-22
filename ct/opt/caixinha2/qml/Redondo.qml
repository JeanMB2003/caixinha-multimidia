import QtQuick
Rectangle {
    id: r
    property alias icone: i.text
    property real tam: 48
    property bool destaque: false
    signal tocou()
    signal segurou()
    width: tam; height: tam; radius: tam / 2
    color: destaque ? raiz.realce : Qt.rgba(1, 1, 1, m.pressed ? .26 : .12)
    scale: m.pressed ? .9 : 1
    Behavior on scale { NumberAnimation { duration: 110; easing.type: Easing.OutCubic } }
    Behavior on color { ColorAnimation { duration: 140 } }
    Icone { id: i; anchors.centerIn: parent; tam: r.tam * .5; color: r.destaque ? raiz.sobreRealce : "white" }
    MouseArea { pressAndHoldInterval: 450; id: m; anchors.fill: parent; anchors.margins: -4; onClicked: r.tocou(); onPressAndHold: r.segurou() }
}
