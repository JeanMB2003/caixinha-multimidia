import QtQuick
// pergunta antes de algo que nao da para desfazer na hora
Item { id: c; anchors.fill: parent; property bool aberta: false; property string titulo; property string texto; property string botao; property var faz: null
    function abre(t, x, b, f) { titulo = t; texto = x; botao = b; faz = f; aberta = true }
    visible: opacity > 0; opacity: aberta ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 150 } }
    Rectangle { anchors.fill: parent; color: "#90000000" } MouseArea { anchors.fill: parent; enabled: c.aberta; onClicked: c.aberta = false }
    Rectangle { width: Math.min(500, c.width - 60); height: co.height + 48; radius: 30; anchors.centerIn: parent; color: raiz.painel; border.width: 1; border.color: Qt.rgba(1, 1, 1, .12)
        MouseArea { anchors.fill: parent }
        Column { id: co; x: 26; y: 24; width: parent.width - 52; spacing: 12
            Txt { text: c.titulo; tam: 22; font.weight: Font.DemiBold; width: parent.width; wrapMode: Text.Wrap; elide: Text.ElideNone }
            Txt { text: c.texto; tam: 16; opacity: .8; width: parent.width; wrapMode: Text.Wrap; elide: Text.ElideNone }
            Row { anchors.right: parent.right; spacing: 10; BotaoTexto { texto: "Cancelar"; onTocou: c.aberta = false } BotaoTexto { texto: c.botao; destaque: true; onTocou: { c.aberta = false; if (c.faz) c.faz() } } } } } }
