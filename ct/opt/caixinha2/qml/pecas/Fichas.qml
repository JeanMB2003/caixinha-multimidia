import QtQuick
import ".."
// escolher um entre poucos: [[valor, texto], ...]
Flow { id: f; property var opcoes: []; property var valor; signal mudou(var v)
    spacing: 8; width: parent ? parent.width : 400
    Repeater { model: f.opcoes; Rectangle { id: q; required property var modelData; readonly property bool on: modelData[0] === f.valor
        width: tq.implicitWidth + 30; height: 40; radius: 20; color: on ? raiz.realce : Qt.rgba(1, 1, 1, mq.pressed ? .24 : .12); Behavior on color { ColorAnimation { duration: 160 } }
        Txt { id: tq; anchors.centerIn: parent; text: q.modelData[1]; tam: 14; font.weight: Font.DemiBold; color: q.on ? raiz.sobreRealce : "white"; Behavior on color { ColorAnimation { duration: 160 } } } MouseArea { id: mq; anchors.fill: parent; onClicked: f.mudou(q.modelData[0]) } } } }
