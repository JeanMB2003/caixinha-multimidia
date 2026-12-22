import QtQuick
import ".."
// embaixo: o que esta na mao para colar, ou a copia andando
Rectangle { id: c; readonly property bool anda: arq.tarefa.parte !== undefined; readonly property int n: (arq.mao.l || []).length; readonly property bool aqui: arq.lugar.startsWith("/")
    visible: anda || n > 0; width: parent.width; height: 72; radius: 26; color: Qt.lighter(raiz.painel, 1.35); border.width: 1; border.color: Qt.rgba(1, 1, 1, .18); MouseArea { anchors.fill: parent }
    Txt { x: 20; y: c.anda ? 12 : 14; width: bt.x - 30; font.weight: Font.DemiBold; elide: Text.ElideMiddle; text: c.anda ? (arq.tarefa.mover ? "Movendo " : "Copiando ") + arq.tarefa.nome : c.n + (c.n === 1 ? " item para " : " itens para ") + (arq.mao.mover ? "mover" : "copiar") }
    Txt { visible: !c.anda; x: 20; y: 38; width: bt.x - 30; tam: 13; opacity: .72; text: c.aqui ? "Vai para " + arq.nome : "Entre na pasta de destino" }
    Rectangle { visible: c.anda; x: 20; y: 44; width: bt.x - 40; height: 8; radius: 4; color: Qt.rgba(1, 1, 1, .15); Rectangle { height: 8; radius: 4; color: raiz.realce; width: parent.width * Math.min(1, arq.tarefa.parte || 0) } }
    Row { id: bt; anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter; spacing: 8; BotaoTexto { height: 46; texto: "Cancelar"; onTocou: c.anda ? arq.para() : arq.larga() } BotaoTexto { visible: !c.anda && c.aqui; height: 46; destaque: true; icone: "content_paste"; texto: "Colar aqui"; onTocou: arq.cola("") } } }
