import QtQuick
import ".."
import "../pecas"
Rola { id: r
    Column { width: parent.width; topPadding: 20; bottomPadding: 14
        Txt { anchors.horizontalCenter: parent.horizontalCenter; text: raiz.hora; tam: 150; font.weight: Font.ExtraLight } Txt { anchors.horizontalCenter: parent.horizontalCenter; text: raiz.dia; tam: 20; font.weight: Font.Light }
        Item { width: 1; height: 16 } BotaoTexto { visible: !!tp.proximo.hora; anchors.horizontalCenter: parent.horizontalCenter; icone: "alarm"; texto: "Próximo alarme: " + tp.proximo.dia + ", " + tp.proximo.hora; onTocou: p.aba = 0 } }
    Rotulo { text: "No mundo"; BotaoTexto { height: 44; icone: "add"; texto: "Cidades"; onTocou: p.folha = "cidades" } }
    Caixa { visible: tp.mundo.length > 0; Repeater { model: tp.mundo; Item { id: c; required property var modelData; width: parent.width; height: 76; Rectangle { visible: c.y > 1; width: parent.width; height: 1; color: Qt.rgba(1, 1, 1, .1) }
        Icone { x: 4; text: c.modelData.dia ? "light_mode" : "dark_mode"; tam: 26; color: raiz.realce; anchors.verticalCenter: parent.verticalCenter } Column { x: 48; anchors.verticalCenter: parent.verticalCenter; Txt { text: c.modelData.nome; tam: 18; font.weight: Font.DemiBold } Txt { text: c.modelData.dif; tam: 14; opacity: .75 } }
        Txt { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; text: c.modelData.hora; tam: 34; font.weight: Font.Light } } } } }
