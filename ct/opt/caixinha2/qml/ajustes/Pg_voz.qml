import QtQuick
import ".."
import "../pecas"
import "../paginas"
import "../barras"
Column { spacing: 12; Component.onCompleted: { hv.leModelo(); pes.le() }
    Kronos1 {}
    Caixa {
        Lin { icone: "record_voice_over"; cor: "#C2571A"; nome: "Palavra e voz"; sub: a.sub("palavra"); seta: true; onTocou: a.vai("palavra") }
        Lin { icone: "group"; cor: "#1F9D63"; nome: "Pessoas"; sub: a.sub("pessoas"); seta: true; onTocou: a.vai("pessoas") }
        Lin { icone: "mic"; cor: "#5A4BC0"; nome: "Microfone"; sub: a.sub("mic"); seta: true; onTocou: a.vai("mic") } }
    Rotulo { text: "Modelo da IA" }
    Caixa { Lin { visible: !(hv.modelo.modelos || []).length; nome: "Perguntando ao Home Assistant…" } Repeater { id: fm1; readonly property var de: hv.modelo.modelos || []; model: de.length; Lin { required property int index; readonly property string modelData: fm1.de[index] || fm1.de[fm1.de.length - 1] || ""; marca: true; marcada: hv.modelo.atual === modelData; nome: modelData; onTocou: if (!marcada) hv.poeModelo(modelData) } } } }
