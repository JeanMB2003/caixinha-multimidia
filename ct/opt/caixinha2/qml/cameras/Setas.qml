import QtQuick
import ".."
// mover a camera: anda enquanto o dedo estiver em cima
Rectangle { id: s
    property string cam
    property real tam: 118
    width: tam; height: tam; radius: tam / 2; color: "#CC0B1024"
    MouseArea { anchors.fill: parent }
    Repeater { model: [["keyboard_arrow_up", "cima", 1, 0], ["keyboard_arrow_down", "baixo", 1, 2], ["keyboard_arrow_left", "esquerda", 0, 1], ["keyboard_arrow_right", "direita", 2, 1]]
        Rectangle { id: b; required property var modelData; readonly property real t: s.tam / 3
            x: modelData[2] * t; y: modelData[3] * t; width: t; height: t; radius: t / 2; color: ma.pressed ? Qt.rgba(1, 1, 1, .3) : "transparent"
            Icone { anchors.centerIn: parent; text: b.modelData[0]; tam: b.t * .7 }
            MouseArea { id: ma; anchors.fill: parent; preventStealing: true; property bool anda: false
                function para() { if (anda) { anda = false; gr.mexe(s.cam, "para") } }
                onPressed: { anda = true; gr.mexe(s.cam, b.modelData[1]) } onReleased: para(); onCanceled: para(); onVisibleChanged: if (!visible) para() } } }
}
