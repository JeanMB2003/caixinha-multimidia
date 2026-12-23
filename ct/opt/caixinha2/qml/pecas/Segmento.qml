import QtQuick
import ".."
// tres ou quatro opcoes lado a lado, uma sempre escolhida. opcoes: [[valor, nome], ...]
Rectangle { id: sg; property var opcoes: []; property var valor; signal mudou(var v)
    width: parent ? parent.width : 300; height: 46; radius: 23; color: Qt.rgba(1, 1, 1, .08)
    readonly property int qual: opcoes.findIndex(o => o[0] === valor)
    Rectangle { visible: sg.qual >= 0; x: 4 + Math.max(0, sg.qual) * width; y: 4; width: (sg.width - 8) / Math.max(1, sg.opcoes.length); height: 38; radius: 19; color: raiz.realce; Behavior on x { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } } }
    Row { x: 4; y: 4; Repeater { model: sg.opcoes; Rectangle { id: op; required property var modelData; readonly property bool sim: modelData[0] === sg.valor
        width: (sg.width - 8) / Math.max(1, sg.opcoes.length); height: 38; radius: 19; color: Qt.rgba(1, 1, 1, ms.pressed && !sim ? .14 : 0)
        Txt { anchors.centerIn: parent; text: op.modelData[1]; tam: 15; font.weight: Font.DemiBold; color: op.sim ? raiz.sobreRealce : "white"; Behavior on color { ColorAnimation { duration: 160 } } }
        MouseArea { id: ms; anchors.fill: parent; onClicked: if (!op.sim) sg.mudou(op.modelData[0]) } } } } }
