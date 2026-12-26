import QtQuick
import ".."
// o segundo monitor acabou de mudar de tamanho ou de orientacao: sem resposta em 15 segundos volta sozinho
Item { id: m
    Rectangle { anchors.fill: parent; color: "#70000000" } MouseArea { anchors.fill: parent; onWheel: {} }
    Rectangle { width: Math.min(500, m.width - 60); height: co.height + 48; radius: 30; anchors.centerIn: parent; color: raiz.painel; border.width: 1; border.color: Qt.rgba(1, 1, 1, .12)
        Column { id: co; x: 26; y: 24; width: parent.width - 52; spacing: 12
            Txt { text: "Ficou bom no " + mon.testando + "?"; tam: 22; font.weight: Font.DemiBold; width: parent.width; wrapMode: Text.Wrap; elide: Text.ElideNone }
            Txt { text: "Ele volta sozinho como era em " + mon.falta + (mon.falta === 1 ? " segundo." : " segundos."); tam: 16; opacity: .8; width: parent.width; wrapMode: Text.Wrap; elide: Text.ElideNone }
            Row { anchors.right: parent.right; spacing: 10; BotaoTexto { texto: "Voltar"; onTocou: mon.mantem(false) } BotaoTexto { texto: "Manter"; destaque: true; onTocou: mon.mantem(true) } } } } }
