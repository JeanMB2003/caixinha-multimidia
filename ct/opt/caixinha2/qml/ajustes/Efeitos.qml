import QtQuick
import ".."
import "../pecas"
import "../abrir"
import "../abrir/Efeitos.js" as E
// escolher como os apps abrem: um efeito para cada lugar de onde eles saem
Column { id: p; spacing: 12; property string de: "ini"
    function mostra() { for (var i = 0; i < rp.count; i++) rp.itemAt(i).toca() }
    onDeChanged: Qt.callLater(mostra)
    Rotulo { text: "Como os apps abrem"; BotaoTexto { height: 40; icone: "play_arrow"; texto: "Ver"; onTocou: p.mostra() } }
    Fichas { opcoes: [["ini", "Tela inicial"], ["bar", "Barra"], ["gav", "Gaveta"]]; valor: p.de; onMudou: v => p.de = v }
    readonly property int cols: raiz.paisagem ? 2 : 4; readonly property real prop: raiz.height / raiz.width
    Grid { columns: p.cols; spacing: 10; width: parent.width
        Repeater { id: rp; model: E.LISTA[p.de]
            Item { id: q; required property var modelData; readonly property bool on: E.certo(p.de, aj.v["ef_" + p.de]) === modelData[0]; function toca() { pr.toca() } width: (p.width - 10 * (p.cols - 1)) / p.cols; height: width * p.prop + 42
                Rectangle { width: parent.width; height: width * p.prop; radius: 16; color: "transparent"; clip: true; Previa { id: pr; anchors.fill: parent; anchors.margins: 4; de: p.de; efeito: q.modelData[0] }
                    Rectangle { anchors.fill: parent; radius: 16; color: "transparent"; border.width: q.on ? 4 : 1; border.color: q.on ? raiz.realce : Qt.rgba(1, 1, 1, .3) } }
                Txt { y: parent.width * p.prop + 5; width: parent.width; height: 36; tam: 12.5; wrapMode: Text.Wrap; maximumLineCount: 2; horizontalAlignment: Text.AlignHCenter; text: q.modelData[1]; color: q.on ? raiz.realce : "white"; font.weight: q.on ? Font.DemiBold : Font.Normal }
                MouseArea { anchors.fill: parent; onClicked: { aj.muda("ef_" + p.de, q.modelData[0]); pr.toca() } } } } }
}
