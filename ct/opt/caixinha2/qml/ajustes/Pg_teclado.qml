import QtQuick
import ".."
import "../pecas"
import "../paginas"
import "../barras"
Column { spacing: 12
    Caixa { Lin { icone: "keyboard"; cor: "#5A4BC0"; nome: "Abrir o teclado da tela sozinho"; sub: "Quando tocar em um campo da caixinha"; Chave { valor: !!aj.v.teclado_virtual; onMudou: v => aj.muda("teclado_virtual", v) } } }
    Rotulo { text: "Atalhos, no teclado da caixinha ou do PC" }
    Caixa { Repeater { model: [["Windows", "Gaveta de apps"], ["Alt + Tab", "Trocar de app"], ["Alt + F4", "Fechar o app"], ["Win + D", "Tela inicial"], ["Win + ↑", "Tela cheia"], ["Win + ↓", "Minimizar"], ["Win + ← ou →", "Metade de cima ou de baixo"], ["Win + V", "Soltar em janela"], ["Win + A", "Central"], ["Win + N", "Avisos"], ["Win + I", "Ajustes"], ["Win + S", "Buscar música"], ["Win + K", "Falar com o assistente"], ["Win + L", "Modo descanso"], ["Print", "Foto da tela"], ["Volume, brilho e play", "Mostram a barra na tela"], ["Esc", "Fecha o que estiver por cima"]]
        Item { id: q; required property var modelData; width: parent.width; height: 46; Rectangle { visible: q.y > 1; width: parent.width; height: 1; color: Qt.rgba(1, 1, 1, .1) } Txt { text: q.modelData[1]; tam: 15; anchors.verticalCenter: parent.verticalCenter } Rectangle { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; width: tq.implicitWidth + 22; height: 30; radius: 10; color: Qt.rgba(1, 1, 1, .14); Txt { id: tq; anchors.centerIn: parent; text: q.modelData[0]; tam: 13; font.weight: Font.DemiBold } } } } } }
