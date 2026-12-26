import QtQuick
import ".."
// embaixo, enquanto edita; e o "remover" em cima, enquanto arrasta
Item { id: b; anchors.fill: parent; visible: ini.editando || rm.opacity > 0
    Rectangle { id: rm; readonly property bool vista: ini.levado !== "" && !mao.la && !mao.chegando; property bool foi: false; Timer { id: voltaCor; interval: 130; onTriggered: if (rm.vista && !mao.fora) rm.foi = false } onVistaChanged: if (vista) foi = false; Connections { target: mao; function onForaChanged() { if (mao.fora) rm.foi = true; else voltaCor.restart() } }
        visible: opacity > 0; opacity: vista ? 1 : 0; Behavior on opacity { SequentialAnimation { PauseAnimation { duration: rm.vista ? 0 : 160 } NumberAnimation { duration: 170 } } }
        anchors.horizontalCenter: parent.horizontalCenter; y: vista || opacity === 1 ? 12 : -20; Behavior on y { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } } width: rr.width + 48; height: 48; radius: 24; color: mao.fora || foi ? "#D6453D" : Qt.alpha(raiz.barraCor, .96); border.width: 1; border.color: Qt.rgba(1, 1, 1, .15); scale: mao.fora ? 1.08 : 1; Behavior on scale { NumberAnimation { duration: 120 } }
        Row { id: rr; spacing: 8; anchors.centerIn: parent; Icone { text: "delete"; tam: 20 } Txt { text: "Solte aqui para remover"; tam: 15; font.weight: Font.DemiBold } } }
    Rectangle { visible: ini.editando; width: 672; height: 82; radius: 28; anchors.horizontalCenter: parent.horizontalCenter; y: parent.height - 94; color: raiz.barraCor; border.width: 1; border.color: Qt.rgba(1, 1, 1, .12)
        MouseArea { anchors.fill: parent }
        Row { anchors.centerIn: parent
            Repeater { model: [["widgets", "Widgets", ""], ["apps", "Apps", "Apps"], ["add_link", "Atalhos", "Atalhos"], ["extension", "Linux", "Linux"], ["view_carousel", "Páginas", "paginas"], ["wallpaper", "Papel", "papel"], ["check", "Concluir", "*"]]
                Item { id: q; required property var modelData; width: 92; height: 70; Rectangle { anchors.fill: parent; radius: 20; color: "white"; opacity: qm.pressed ? .14 : 0 }
                    Icone { text: q.modelData[0]; anchors.horizontalCenter: parent.horizontalCenter; y: 10; tam: 26; color: q.modelData[2] === "*" ? raiz.realce : "white" }
                    Txt { text: q.modelData[1]; anchors.horizontalCenter: parent.horizontalCenter; y: 42; tam: 12; font.weight: Font.Medium; color: q.modelData[2] === "*" ? raiz.realce : "white" }
                    MouseArea { id: qm; anchors.fill: parent; onClicked: { var k = q.modelData[2]; if (k === "*") ini.editando = false; else if (k === "paginas") ini.organiza(true); else if (k === "papel") { ini.editando = false; if (raiz.segundo) raiz.abreAjustes("papel"); else ajustesSolto.abre("papel") } else ini.abreGaleria(k) } } } } } } }
