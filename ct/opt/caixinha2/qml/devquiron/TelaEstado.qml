import QtQuick
import ".."
import "../pecas"
import "Textos.js" as T
// cada parte dele, se esta pronta, e as frases que ele nao entendeu
Item { id: te; property bool todas: false; property bool apagar: false; Timer { id: desiste; interval: 5000; onTriggered: te.apagar = false }
    readonly property bool ruim: pq.parada.length > 1
    Rola { x: pq.mg; width: parent.width - 2 * pq.mg; height: parent.height - 14
        Rectangle { width: parent.width; height: Math.max(56, cr.height + 32); radius: 22; color: te.ruim ? Qt.rgba(.88, .64, .1, .22) : pq.parada ? Qt.rgba(1, 1, 1, .08) : Qt.rgba(.18, .66, .4, .25)
            Icone { x: 16; y: 16; text: te.ruim ? "error_outline" : pq.parada ? "hourglass_empty" : "check_circle"; tam: 24 }
            Column { id: cr; x: 54; y: 16; width: parent.width - 70; spacing: 3
                Txt { width: parent.width; wrapMode: Text.Wrap; font.weight: Font.DemiBold; text: te.ruim ? T.PAROU[pq.parada][0] : pq.parada ? "Olhando…" : "Tudo funcionando" }
                Txt { visible: !!text; width: parent.width; wrapMode: Text.Wrap; tam: 14; opacity: .85; text: te.ruim ? T.PAROU[pq.parada][1] : pq.parada ? "" : "O assistente ouve, entende, faz e fala." } } }
        Caixa { Repeater { model: T.PARTES
            Lin { id: pe; required property var modelData; required property int index; readonly property var ok: pecas(modelData[0]); risco: index > 0; icone: modelData[1]; cor: ok === false ? "#5F6B8A" : modelData[2]; nome: modelData[3]
                sub: modelData[0] === "ouvir" ? (!pq.escuta ? "Chamar pelo nome está desligado" : pq.palavra ? "Escuta “" + pq.palavra + "”" : "Só quando você toca no microfone") : T.SOBRE[modelData[0]]
                function pecas(k) { return k === "tela" && pq.pecas.luzes === false ? false : pq.pecas[k] }
                Rectangle { width: 10; height: 10; radius: 5; anchors.verticalCenter: parent.verticalCenter; color: pe.ok === true ? "#37C978" : pe.ok === false ? "#E5534B" : Qt.rgba(1, 1, 1, .4) }
                Txt { anchors.verticalCenter: parent.verticalCenter; tam: 13; opacity: .8; text: pe.ok === true ? "Pronto" : pe.ok === false ? (pe.modelData[0] === "tela" && pq.pecas.tela ? "Luzes fora do ar" : "Fora do ar") : "Olhando…" } } } }
        // tocar repete a frase no campo da conversa; ficam 7 dias, so na caixinha
        Rotulo { visible: pq.tropecos.length > 0; text: "Frases que não entendi" }
        Caixa { visible: pq.tropecos.length > 0
            Repeater { model: pq.tropecos.slice(0, te.todas ? 30 : 5)
                Lin { required property var modelData; required property int index; risco: index > 0; nome: modelData.frase; sub: modelData.motivo + " · " + modelData.origem + " · " + Qt.formatDateTime(new Date(modelData.hora * 1000), "dd/MM HH:mm"); toca: true; onTocou: { pq.rascunho = modelData.frase; pq.pagina = "conversa" } } }
            Lin { visible: pq.tropecos.length > 5; icone: te.todas ? "expand_less" : "expand_more"; nome: te.todas ? "Mostrar menos" : "Mostrar todas"; toca: true; onTocou: te.todas = !te.todas }
            Lin { icone: "delete"; nome: te.apagar ? "Toque de novo para apagar" : "Apagar tudo"; sub: "Elas somem sozinhas depois de 7 dias"; toca: true
                onTocou: { if (!te.apagar) { te.apagar = true; desiste.restart(); return } te.apagar = false; if (!dq.apagaTropecos()) raiz.avisa("O assistente não está rodando") } } } } }
