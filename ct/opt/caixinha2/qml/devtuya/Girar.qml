import QtQuick
import ".."
// controle redondo da camera: gira enquanto segura. Quem garante que ela para e o motor
Rectangle { id: rd; property var a: ({}); property string lado; property string girando; property real tam: 178; readonly property real um: tam / 3
    width: tam; height: tam; radius: tam / 2; color: Qt.rgba(1, 1, 1, .10); border.width: 1; border.color: Qt.rgba(1, 1, 1, .12); opacity: a.ligado ? 1 : .45
    function vira(l) { if (l) girando = a.ref; if (!girando) return; lado = l; dt.faz("gira", { ref: girando, lado: l }) }
    onVisibleChanged: if (!visible && lado) vira("")
    Component.onDestruction: if (lado) dt.faz("gira", { ref: girando, lado: "" })
    Timer { interval: 700; repeat: true; running: !!rd.lado; onTriggered: dt.faz("gira", { ref: rd.girando, lado: rd.lado }) }
    Icone { anchors.centerIn: parent; text: "videocam"; tam: 27; opacity: .6 }
    Repeater { model: [["1", "keyboard_arrow_up", 1, 0], ["5", "keyboard_arrow_down", 1, 2], ["7", "keyboard_arrow_left", 0, 1], ["3", "keyboard_arrow_right", 2, 1]]
        Rectangle { id: s; required property var modelData; readonly property bool on: rd.lado === modelData[0]; x: modelData[2] * rd.um; y: modelData[3] * rd.um; width: rd.um; height: rd.um; radius: rd.um / 2; color: on ? raiz.realce : "transparent"; Behavior on color { ColorAnimation { duration: 120 } }
            Icone { anchors.centerIn: parent; text: s.modelData[1]; tam: 38; color: s.on ? raiz.sobreRealce : "white" }
            MouseArea { anchors.fill: parent; enabled: !!rd.a.ligado; preventStealing: true; onPressed: rd.vira(s.modelData[0]); onReleased: rd.vira(""); onCanceled: rd.vira("") } } } }
