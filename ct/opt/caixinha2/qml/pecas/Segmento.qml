import QtQuick
import ".."
// tres ou quatro opcoes lado a lado, uma sempre escolhida. opcoes: [[valor, nome], ...]
Rectangle { id: sg; property var opcoes: []; property var valor; signal mudou(var v)
    width: parent ? parent.width : 300; height: 46; radius: 23; color: Qt.rgba(1, 1, 1, .08)
    Row { x: 4; y: 4; Repeater { model: sg.opcoes; Rectangle { id: op; required property var modelData; readonly property bool sim: modelData[0] === sg.valor
        width: (sg.width - 8) / Math.max(1, sg.opcoes.length); height: 38; radius: 19; color: sim ? raiz.realce : Qt.rgba(1, 1, 1, ms.pressed ? .14 : 0)
        Txt { anchors.centerIn: parent; text: op.modelData[1]; tam: 15; font.weight: Font.DemiBold; color: op.sim ? raiz.sobreRealce : "white" }
        MouseArea { id: ms; anchors.fill: parent; onClicked: if (!op.sim) sg.mudou(op.modelData[0]) } } } } }
