import QtQuick
// a resolucao ou a taxa acabou de mudar: sem resposta em 15 segundos, volta para a de antes (a pessoa pode nao estar vendo nada)
Item { id: m; anchors.fill: parent; property int falta: 15
    visible: sis.modoTeste; onVisibleChanged: falta = 15
    Timer { interval: 1000; repeat: true; running: m.visible; onTriggered: if (--m.falta <= 0) sis.modoResponde(false) }
    Rectangle { anchors.fill: parent; color: "#B0000000" } MouseArea { anchors.fill: parent; onWheel: {} }
    Rectangle { width: Math.min(500, m.width - 60); height: co.height + 48; radius: 30; anchors.centerIn: parent; color: raiz.painel; border.width: 1; border.color: Qt.rgba(1, 1, 1, .12)
        Column { id: co; x: 26; y: 24; width: parent.width - 52; spacing: 12
            Txt { text: "Ficou bom assim?"; tam: 22; font.weight: Font.DemiBold; width: parent.width }
            Txt { text: "A tela volta sozinha como era em " + m.falta + (m.falta === 1 ? " segundo." : " segundos."); tam: 16; opacity: .8; width: parent.width; wrapMode: Text.Wrap; elide: Text.ElideNone }
            Row { anchors.right: parent.right; spacing: 10; BotaoTexto { texto: "Voltar"; onTocou: sis.modoResponde(false) } BotaoTexto { texto: "Manter"; destaque: true; onTocou: sis.modoResponde(true) } } } } }
