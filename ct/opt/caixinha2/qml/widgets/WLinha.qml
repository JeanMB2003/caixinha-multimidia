import QtQuick
import ".."
// barra de arrastar nas cores do widget
Item {
    id: d
    property real valor: 0
    property bool mexendo: m.pressed
    property real meu: 0
    readonly property real v: mexendo || segura.running ? meu : valor
    property bool fina: false
    property bool aoVivo: true        // false: so avisa quando solta
    signal mudou(real v)
    height: 40
    Rectangle { anchors.verticalCenter: parent.verticalCenter; width: parent.width; height: d.fina ? 5 : 7; radius: 4; color: Qt.alpha(w.tx, .24)
        Rectangle { width: parent.width * d.v; height: parent.height; radius: 4; color: w.ac } }
    Rectangle { width: (m.pressed ? 24 : 18) - (d.fina ? 6 : 0); height: width; radius: width / 2; color: w.ac; x: (d.width - (d.fina ? width : 0)) * d.v - (d.fina ? 0 : width / 2); anchors.verticalCenter: parent.verticalCenter; Behavior on width { NumberAnimation { duration: 100 } } }
    Timer { id: segura; interval: 1500 }
    MouseArea { id: m; anchors.fill: parent; anchors.topMargin: d.fina ? -5 : 0; anchors.bottomMargin: d.fina ? -5 : 0; preventStealing: true
        function p(x) { d.meu = Math.max(0, Math.min(1, x / width)); if (d.aoVivo) d.mudou(d.meu) }
        onPressed: e => p(e.x); onPositionChanged: e => p(e.x); onReleased: { segura.restart(); if (!d.aoVivo) d.mudou(d.meu) } }
}
