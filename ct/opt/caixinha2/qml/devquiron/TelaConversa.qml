import QtQuick
import ".."
import "../pecas"
import "Textos.js" as T
// a conversa, da mais antiga para a mais nova, e onde se escreve
Item { id: tc
    readonly property string marco: pq.ultimo ? pq.ultimo.id + pq.ultimo.fase : ""      // pedido novo ou resposta pronta: mostra o fim
    function fim() { ro.contentY = Math.max(0, ro.coluna.height + ro.folga - ro.height) }
    onMarcoChanged: Qt.callLater(fim)
    onHeightChanged: Qt.callLater(fim)
    Component.onCompleted: Qt.callLater(fim)
    Rola { id: ro; x: pq.mg; width: parent.width - 2 * pq.mg; height: Math.max(40, en.y - 12)
        // pela quantidade, e nao pela lista: assim o que ja esta na tela nao e refeito a cada noticia
        Repeater { model: pq.pedidos.length; Fala { required property int index; p: pq.pedidos[index] || ({}); ultima: index === pq.pedidos.length - 1; onRepete: t => { pq.largaDitado(); pq.rascunho = t; cp.foca() } } }
        Column { visible: !pq.pedidos.length; width: parent.width; topPadding: Math.max(0, Math.min(90, ro.height - 290)); spacing: 8
            Rectangle { width: 84; height: 84; radius: 42; color: "#5b4bc4"; anchors.horizontalCenter: parent.horizontalCenter; Icone { anchors.centerIn: parent; text: "record_voice_over"; tam: 44 } }
            Txt { width: parent.width; topPadding: 6; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; tam: 21; font.weight: Font.DemiBold; text: pq.escuta && pq.palavra ? "Fale “" + pq.palavra + "” ou escreva" : "Escreva um pedido" }
            Txt { width: parent.width; bottomPadding: 14; horizontalAlignment: Text.AlignHCenter; opacity: .8; text: "Alguns jeitos de começar:" }
            Repeater { model: T.IDEIAS; Ficha { required property string modelData; texto: modelData; anchors.horizontalCenter: parent.horizontalCenter; onTocou: pq.envia(modelData) } } } }
    Column { id: en; x: pq.mg; width: parent.width - 2 * pq.mg; y: parent.height - height - 14; spacing: 12
        Row { spacing: 8
            Ficha { icone: "volume_up"; texto: "Falar a resposta"; on: pq.fala; onTocou: pq.fala = !pq.fala }
            Ficha { icone: "science"; texto: "Só ensaiar"; on: pq.ensaio; onTocou: pq.ensaio = !pq.ensaio } }
        Item { width: parent.width; height: 50
            Campo { id: cp; width: parent.width - 120; height: 50; dica: pq.ouve ? "Pode falar…" : pq.mudo ? "Não ouvi nada. Toque no microfone" : "Escreva ou fale um pedido"; icone: pq.ouve ? " " : "chat"; border.width: ativo || pq.ouve ? 2 : 0; maximo: 300; onEscreveu: s => { pq.largaDitado(); pq.rascunho = s } onPronto: tc.manda()
                Binding { target: cp; property: "texto"; value: pq.rascunho }
                Onda { visible: pq.ouve; x: 13; anchors.verticalCenter: parent.verticalCenter } }
            Redondo { x: parent.width - 110; tam: 50; icone: pq.ouve ? "stop" : "mic"; onTocou: { if (cp.ativo) cp.larga(); pq.dita() }
                Rectangle { visible: pq.ouve; anchors.fill: parent; radius: 25; color: "white"; Icone { anchors.centerIn: parent; text: "stop"; tam: 25; color: "#1b1030" } } }
            Redondo { anchors.right: parent.right; tam: 50; destaque: true; icone: "send"; opacity: cp.texto.trim() && !pq.ocupado ? 1 : .5; onTocou: tc.manda() } } }
    function manda() { if (!cp.texto.trim() || pq.ocupado) return; cp.larga(); var t = cp.texto; if (pq.envia(t)) { pq.largaDitado(); pq.rascunho = "" } }
}
