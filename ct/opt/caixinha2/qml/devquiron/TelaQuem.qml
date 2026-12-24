import QtQuick
import ".."
import "../pecas"
import "Textos.js" as T
// quem a IA e: nome, jeito, o que faz e instrucoes, cada um numa folha
Item { id: tq
    Rola { x: pq.mg; width: parent.width - 2 * pq.mg; height: parent.height - 14
        Rectangle { width: parent.width; height: ca.height + 52; radius: 22; color: Qt.rgba(1, 1, 1, .08)
            Column { id: ca; x: 24; y: 26; width: parent.width - 48; spacing: 6
                Rectangle { width: 84; height: 84; radius: 42; color: "#5b4bc4"; anchors.horizontalCenter: parent.horizontalCenter; Icone { anchors.centerIn: parent; text: "record_voice_over"; tam: 44 } }
                Txt { width: parent.width; topPadding: 6; horizontalAlignment: Text.AlignHCenter; tam: 21; font.weight: Font.DemiBold; text: pq.nome }
                Txt { visible: !!text; width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; maximumLineCount: 4; opacity: .85; text: (pq.quem.jeito || "").replace(/\n/g, " ") } } }
        Caixa { Repeater { model: T.QUEM
            Lin { required property var modelData; required property int index; risco: index > 0; icone: modelData[1]; cor: modelData[2]; nome: modelData[3]; seta: true; sub: index ? (pq.quem[modelData[0]] || "Nada escrito").replace(/\n/g, " ") : pq.nome + (pq.quem.nome ? " · Personalizado" : " · Igual à ativação"); onTocou: pq.escreve(modelData) } } }
        Txt { x: 4; width: parent.width - 8; wrapMode: Text.Wrap; tam: 13; opacity: .8; text: "Vale na próxima conversa, por voz ou por escrito." } } }
