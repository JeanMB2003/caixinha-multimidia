import QtQuick
import ".."
// embaixo, enquanto edita; e o "remover" em cima, enquanto arrasta
Item { id: b; anchors.fill: parent; visible: ini.editando || ini.levado !== ""
    Rectangle { visible: ini.levado !== ""; anchors.horizontalCenter: parent.horizontalCenter; y: 12; width: rr.width + 48; height: 48; radius: 24; color: mao.fora ? "#D6453D" : Qt.alpha(raiz.barraCor, .96); border.width: 1; border.color: Qt.rgba(1, 1, 1, .15); scale: mao.fora ? 1.08 : 1; Behavior on scale { NumberAnimation { duration: 120 } }
        Row { id: rr; spacing: 8; anchors.centerIn: parent; Icone { text: "delete"; tam: 20 } Txt { text: "Solte aqui para remover"; tam: 15; font.weight: Font.DemiBold } } }
    Rectangle { visible: ini.editando; width: 560; height: 82; radius: 28; anchors.horizontalCenter: parent.horizontalCenter; y: parent.height - 94; color: raiz.barraCor; border.width: 1; border.color: Qt.rgba(1, 1, 1, .12)
        MouseArea { anchors.fill: parent }
        Row { anchors.centerIn: parent
            Repeater { model: [["widgets", "Widgets", ""], ["apps", "Apps", "Apps"], ["add_link", "Atalhos", "Atalhos"], ["extension", "Linux", "Linux"], ["check", "Concluir", "*"]]
                Item { id: q; required property var modelData; width: 108; height: 70; Rectangle { anchors.fill: parent; radius: 20; color: "white"; opacity: qm.pressed ? .14 : 0 }
                    Icone { text: q.modelData[0]; anchors.horizontalCenter: parent.horizontalCenter; y: 10; tam: 26; color: q.modelData[2] === "*" ? raiz.realce : "white" }
                    Txt { text: q.modelData[1]; anchors.horizontalCenter: parent.horizontalCenter; y: 42; tam: 13; font.weight: Font.Medium; color: q.modelData[2] === "*" ? raiz.realce : "white" }
                    MouseArea { id: qm; anchors.fill: parent; onClicked: if (q.modelData[2] === "*") ini.editando = false; else ini.abreGaleria(q.modelData[2]) } } } } } }
