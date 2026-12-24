import QtQuick
import ".."
import "../pecas"
import "../paginas"
import "../ajustes/Palavras.js" as W
// os ajustes do assistente. As partes (palavra, pessoas, cadastro, microfone) sao as paginas de ../ajustes, sem copia
Item { id: ta; Component.onCompleted: { pes.le(); hv.leVozes() }
    readonly property var gente: pes.estado.pessoas || []; readonly property var voz: hv.vozes.lista.find(x => x.id === hv.vozes.atual); readonly property var p2: hv.v.palavra2
    Rola { id: ro; x: pq.mg; width: parent.width - 2 * pq.mg; height: parent.height - 14
        Rectangle { visible: !pq.sub && !!pq.v.caiu; width: parent.width; height: cf.height + 32; radius: 22; color: Qt.rgba(.88, .64, .1, .22)
            Icone { x: 16; y: 16; text: "error_outline"; tam: 24 }
            Column { id: cf; x: 54; y: 16; width: parent.width - 70; spacing: 3
                Txt { width: parent.width; wrapMode: Text.Wrap; font.weight: Font.DemiBold; text: "O assistente está fora do ar" }
                Txt { width: parent.width; wrapMode: Text.Wrap; tam: 14; opacity: .85; text: "Os ajustes continuam abertos. Dá para desligar a escuta aqui." } } }
        Kronos1 { visible: !pq.sub }
        Caixa { visible: !pq.sub
            Lin { icone: "record_voice_over"; cor: "#C2571A"; nome: "Palavra e voz"; seta: true; onTocou: pq.abreParte("palavra")
                sub: (pq.palavra || "Não acorda pelo nome") + (pq.palavra && ta.p2 && ta.p2.v !== "no_wake_word" ? " e " + W.nome(ta.p2.v) : "") + (ta.voz ? " · Voz " + ta.voz.nome : "") }
            Lin { icone: "group"; cor: "#1F9D63"; nome: "Pessoas"; seta: true; onTocou: pq.abreParte("pessoas")
                sub: (ta.gente.length ? ta.gente.length + (ta.gente.length > 1 ? " cadastradas" : " cadastrada") : "Ninguém cadastrado") + (pes.estado.bloquear ? " · Só elas podem falar" : "") }
            Lin { icone: "mic"; cor: "#1F9D63"; nome: "Microfone"; sub: hv.mic.fonte === "frontal" ? "Microfone da frente" : "Microfone principal"; seta: true; onTocou: pq.abreParte("mic") } }
        Loader { width: parent.width; active: !!pq.sub; visible: active; source: pq.sub ? "../ajustes/Pg_" + pq.sub + ".qml" : ""; onLoaded: ro.contentY = 0 } }
    Connections { target: pq; function onSubChanged() { ro.contentY = 0 } } }
