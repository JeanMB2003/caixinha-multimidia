import QtQuick
import ".."
import "../pecas"
import "../paginas"
import "Palavras.js" as W
// o comeco dos ajustes do assistente: aparece aqui e no app dele (devquiron/TelaAjustes.qml)
Column { id: ta; spacing: 12; Component.onCompleted: { pes.le(); hv.leVozes() }
    readonly property var gente: pes.estado.pessoas || []; readonly property var voz: hv.vozes.lista.find(x => x.id === hv.vozes.atual); readonly property var p2: hv.v.palavra2
    Rectangle { visible: !!pq.v.caiu; width: parent.width; height: cf.height + 32; radius: 22; color: Qt.rgba(.88, .64, .1, .22)
        Icone { x: 16; y: 16; text: "error_outline"; tam: 24 }
        Column { id: cf; x: 54; y: 16; width: parent.width - 70; spacing: 3
            Txt { width: parent.width; wrapMode: Text.Wrap; font.weight: Font.DemiBold; text: "O assistente está fora do ar" }
            Txt { width: parent.width; wrapMode: Text.Wrap; tam: 14; opacity: .85; text: "Os ajustes continuam abertos. Dá para desligar a escuta aqui." } } }
    Kronos1 {}
    Caixa {
        Lin { icone: "record_voice_over"; cor: "#C2571A"; nome: "Palavra e voz"; seta: true; onTocou: a.vai("palavra")
            sub: (pq.palavra || "Não acorda pelo nome") + (pq.palavra && ta.p2 && ta.p2.v !== "no_wake_word" ? " e " + W.nome(ta.p2.v) : "") + (ta.voz ? " · Voz " + ta.voz.nome : "") }
        Lin { icone: "group"; cor: "#1F9D63"; nome: "Pessoas"; seta: true; onTocou: a.vai("pessoas")
            sub: (ta.gente.length ? ta.gente.length + (ta.gente.length > 1 ? " cadastradas" : " cadastrada") : "Ninguém cadastrado") + (pes.estado.bloquear ? " · Só elas podem falar" : "") }
        Lin { icone: "mic"; cor: "#1F9D63"; nome: "Microfone"; sub: hv.mic.fonte === "frontal" ? "Microfone da frente" : "Microfone principal"; seta: true; onTocou: a.vai("mic") } } }
