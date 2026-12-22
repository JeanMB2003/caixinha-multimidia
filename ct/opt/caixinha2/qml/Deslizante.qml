import QtQuick
Item {
    id: d
    property real valor: 0
    property bool mexendo: m.pressed
    signal mudou(real v)
    height: 44
    Rectangle { id: t; anchors.verticalCenter: parent.verticalCenter; width: parent.width; height: 8; radius: 4; color: Qt.rgba(1, 1, 1, .2)
        Rectangle { width: parent.width * d.valor; height: 8; radius: 4; color: raiz.realce } }
    Rectangle { width: m.pressed ? 26 : 20; height: width; radius: width / 2; color: raiz.realce; x: (d.width) * d.valor - width / 2; anchors.verticalCenter: parent.verticalCenter
        Behavior on width { NumberAnimation { duration: 100 } } }
    MouseArea { id: m; anchors.fill: parent; preventStealing: true
        function p(x) { d.mudou(Math.max(0, Math.min(1, x / width))) }
        onPressed: e => p(e.x); onPositionChanged: e => p(e.x) }
}
