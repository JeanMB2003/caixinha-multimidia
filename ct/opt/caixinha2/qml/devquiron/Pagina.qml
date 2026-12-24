import QtQuick
import ".."
import "../pecas"
import "Textos.js" as T
// app Quíron: qual tela aparece e o que elas dividem. Cada tela e um arquivo Tela*.qml; quem ouve, pensa e age e o servico (dq)
Item { id: pq; readonly property real mg: width < 560 ? 14 : 22; readonly property real limite: raiz.teclado ? Math.max(240, pq.mapFromItem(raiz, 0, raiz.pe).y - 8) : height      // com o teclado aberto, a tela acaba em cima dele
    readonly property var v: dq.v; readonly property var pecas: v.pecas || ({}); readonly property var pedidos: v.pedidos || []; readonly property var ultimo: pedidos.length ? pedidos[pedidos.length - 1] : null
    readonly property var quem: v.quem || ({}); readonly property var tropecos: v.tropecos || []
    property string pagina: "conversa"; property bool ensaio: true; property bool fala: false; property string rascunho; property int detalhe: -1
    readonly property bool ocupado: !!ultimo && ultimo.fase !== "pronto"
    // a primeira parte que parou, "" se nenhuma, "?" enquanto ele ainda nao olhou
    readonly property string parada: ["ouvir", "entender", "pensar", "tela", "falar", "luzes"].find(k => pecas[k] === false) || (T.PARTES.some(p => pecas[p[0]] === undefined || pecas[p[0]] === null) ? "?" : "")
    readonly property bool escuta: som.temKronos && som.kronos      // "Hey Quiron" ligado
    function envia(t) { t = (t || "").trim(); if (!t || ocupado) return false; if (dq.pede(t, ensaio, fala)) return true; raiz.avisa("O Quíron não está rodando"); return false }

    readonly property bool ligado: dq.ligado
    onLigadoChanged: if (!ligado && esc.esperando) { esc.esperando = false; raiz.avisa("Não consegui salvar") }
    readonly property int guardou: (v.guardou || [0])[0]
    onGuardouChanged: if (esc.esperando) { esc.esperando = false; if (v.guardou && v.guardou[1]) { esc.aberta = false; raiz.avisa("Salvo") } else raiz.avisa("Não consegui salvar") }
    Component.onCompleted: dq.abre(true)
    Component.onDestruction: dq.abre(false)

    Column { x: pq.mg + 2; y: 21; width: parent.width - 2 * x
        Txt { width: parent.width; tam: 21; font.weight: Font.DemiBold; text: pq.quem.nome || "Quíron" }
        Row { spacing: 7; Rectangle { width: 10; height: 10; radius: 5; anchors.verticalCenter: parent.verticalCenter; color: !dq.ligado && pq.v.caiu || dq.ligado && pq.parada.length > 1 ? "#E5534B" : !dq.ligado || pq.parada ? Qt.rgba(1, 1, 1, .4) : pq.ocupado ? "#E0A21A" : "#37C978" }
            Txt { tam: 13; opacity: .8; text: !dq.ligado ? (pq.v.caiu ? "Fora do ar" : "Abrindo…") : pq.ocupado ? "Pensando…" : pq.parada === "?" ? "Olhando…" : pq.parada ? "Uma parte parou" : pq.escuta ? "Pronto para ouvir" : "Pronto, só por escrito" } } }
    Segmento { visible: dq.ligado; x: pq.mg; y: 84; width: parent.width - 2 * pq.mg; opcoes: [["conversa", "Conversa"], ["quem", "Quem é"], ["estado", "Como está"]]; valor: pq.pagina; onMudou: n => { raiz.teclado = false; pq.pagina = n } }
    Loader { y: dq.ligado ? 142 : 84; width: parent.width; height: Math.max(80, pq.limite - y); source: !dq.ligado ? (pq.v.caiu ? "TelaFora.qml" : "") : ({ conversa: "TelaConversa.qml", quem: "TelaQuem.qml", estado: "TelaEstado.qml" })[pq.pagina] }
    Escreve { id: esc; onSalvou: (c, t) => { if (!dq.escreve(c, t)) { esperando = false; raiz.avisa("O Quíron não está rodando") } } }
    function escreve(q) { esc.abre(q[0], q[3], q[4], q[5], q[6], quem[q[0]] || "") }
}
