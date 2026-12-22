import QtQuick
import ".."
import "../pecas"
import "Tempo.js" as T
Rola { id: r
    Repeater { model: tp.tempos.length
        Rectangle { id: q; required property int index; readonly property var t: tp.tempos[index] || ({ total: 1, resta: 0, nome: "" }); readonly property real s: Math.max(0, T.resta(t, p.agora)); width: r.width; height: 172; radius: 28; color: Qt.rgba(1, 1, 1, .1); border.width: 1; border.color: Qt.rgba(1, 1, 1, .12)
            Anel { x: 22; y: 22; width: 128; height: 128; esp: 6; v: q.s / q.t.total; opacity: q.t.fim ? 1 : .55; Icone { anchors.centerIn: parent; text: "hourglass_top"; tam: 36; color: raiz.realce } }
            Column { x: 174; anchors.verticalCenter: parent.verticalCenter; Txt { width: q.width - 174 - 130; text: q.t.nome || "Temporizador"; tam: 16; font.weight: Font.DemiBold } Txt { text: T.conta(q.s); tam: 48; font.weight: Font.Light } Txt { tam: 14; opacity: .8; text: q.t.fim ? "de " + T.dura(q.t.total) + " · acaba às " + Qt.formatTime(new Date(q.t.fim * 1000), "HH:mm") : "pausado" } }
            Column { anchors.right: parent.right; anchors.rightMargin: 20; anchors.verticalCenter: parent.verticalCenter; spacing: 10
                Row { spacing: 8; Redondo { icone: "close"; tam: 46; onTocou: tp.tempo(q.t.id, "tira") } Redondo { icone: q.t.fim ? "pause" : "play_arrow"; destaque: !!q.t.fim; tam: 46; onTocou: tp.tempo(q.t.id, "pausa") } }
                BotaoTexto { width: 100; height: 46; texto: "+1 min"; onTocou: tp.tempo(q.t.id, "soma") } } } }
    Rotulo { text: "Começar rápido" }
    Row { spacing: 10; Repeater { model: [[60, "1 min"], [300, "5 min"], [600, "10 min"], [1800, "30 min"], [3600, "1 h"]]; BotaoTexto { required property var modelData; width: (r.width - 40) / 5; height: 56; texto: modelData[1]; onTocou: tp.novoTempo(modelData[0]) } } } }
