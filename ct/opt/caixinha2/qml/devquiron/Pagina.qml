import QtQuick
import ".."
import "../pecas"
import "Textos.js" as T
import "../ajustes/Palavras.js" as W
// app Assistente de voz (por dentro, devquiron): qual tela aparece e o que elas dividem. Cada tela e um arquivo Tela*.qml; quem ouve, pensa e age e o servico (dq)
Item { id: pq; readonly property real mg: width < 560 ? 14 : 22; readonly property real limite: raiz.teclado ? Math.max(240, pq.mapFromItem(raiz, 0, raiz.pe).y - 8) : height      // com o teclado aberto, a tela acaba em cima dele
    readonly property var v: dq.v; readonly property var pecas: v.pecas || ({}); readonly property var pedidos: v.pedidos || []; readonly property var ultimo: pedidos.length ? pedidos[pedidos.length - 1] : null
    readonly property var quem: v.quem || ({}); readonly property var tropecos: v.tropecos || []
    property string pagina: "conversa"; property string sub; property bool deCentral: false; property string deAjustes;      // sub: a parte aberta dentro de Ajustes
    property bool ensaio: true; property bool fala: false; property string rascunho; property int detalhe: -1
    readonly property bool ocupado: !!ultimo && ultimo.fase !== "pronto"
    // a primeira parte que parou, "" se nenhuma, "?" enquanto ele ainda nao olhou
    readonly property string parada: ["ouvir", "entender", "pensar", "tela", "falar", "luzes"].find(k => pecas[k] === false) || (T.PARTES.some(p => pecas[p[0]] === undefined || pecas[p[0]] === null) ? "?" : "")
    readonly property bool escuta: som.temKronos && som.kronos      // "Hey Quiron" ligado
    readonly property string palavra: W.usa(hv.v)      // a que chama agora; "" = nao acorda pelo nome
    readonly property string nome: quem.nome || W.chamado(palavra)      // escrito pela pessoa, ou o da palavra: troca junto com ela
    function envia(t) { t = (t || "").trim(); if (!t || ocupado) return false; mudo = false; if (dq.pede(t, ensaio, fala)) return true; raiz.avisa("O assistente não está rodando"); return false }

    // falar para o campo: o que ele ouve cai no rascunho, depois do que ja estava escrito. Nao abre a faixa da voz, e quem envia e a pessoa
    readonly property var ditado: v.ditado || ({ vez: 0 }); property int minha: -1; property string base; property bool mudo: false
    readonly property bool ouve: minha > 0 && ditado.vez >= minha && (ditado.fase === "ouvindo" || ditado.fase === "entendendo") || espera.running
    Timer { id: espera; interval: 2500 }      // tocou, e o servico ainda nao respondeu
    function dita() { if (ouve) return dq.paraDita(false); mudo = false; base = rascunho.trim(); minha = (ditado.vez || 0) + 1; if (dq.dita()) espera.restart(); else raiz.avisa("O assistente não está rodando") }
    function largaDitado() { if (minha < 0) return; minha = -1; espera.stop(); dq.paraDita(true) }
    onDitadoChanged: { if (minha < 0 || ditado.vez !== minha) return; espera.stop()
        if (ditado.texto) rascunho = (base ? base + " " : "") + ditado.texto
        if (ditado.fase === "fim") { minha = -1; var q = ditado.porque
            if (q === "ia") raiz.avisa("A transcrição está fora do ar"); else if (q === "mic") raiz.avisa("O microfone não respondeu"); else if (q === "nada" || q === "confuso") { if (rascunho) raiz.avisa(q === "nada" ? "Não ouvi nada" : "Não entendi"); else mudo = true } } }
    onRascunhoChanged: if (rascunho) mudo = false
    onPaginaChanged: largaDitado()

    // Ajustes: as paginas sao as de ../ajustes, e "a" e a moldura que elas esperam (a mesma conversa que tem com Ajustes.qml)
    readonly property var partes: ({ palavra: "Palavra e voz", pessoas: "Pessoas", cadastro: "Cadastrar pessoa", mic: "Microfone" })
    function abreParte(p) { raiz.teclado = false; pagina = "ajustes"; sub = partes[p] ? p : "" }
    function volta() { if (sub) abreParte(sub === "cadastro" ? "pessoas" : ""); else if (deCentral) { deCentral = false; raiz.central = true } else if (deAjustes) { var j = deAjustes; deAjustes = ""; if (j === "solto") ajustesSolto.abre(""); else raiz.mostra("ajustes", "cheia") } }
    function pediram() { var p = raiz.assistentePede; if (!p) return; raiz.assistentePede = null; deCentral = p.central; deAjustes = p.ajustes || ""; abreParte(p.parte === "cadastro" ? "pessoas" : p.parte) }      // cadastro sem nome nao existe
    Connections { target: raiz; function onAssistentePedeChanged() { pq.pediram() } }
    onVisibleChanged: if (!visible && sub === "cadastro") sub = "pessoas"      // saiu no meio: o cadastro para (Pg_cadastro.qml)
    Item { id: a; z: 6; width: parent.width; height: pq.limite; readonly property bool solto: pq.width < 560
        function vai(p) { pq.abreParte(p) } }

    readonly property bool ligado: dq.ligado
    onLigadoChanged: { if (!ligado) { minha = -1; espera.stop() } var f = salvando(); if (!ligado && f) { f.esperando = false; raiz.avisa("Não consegui salvar") } }
    readonly property int guardou: (v.guardou || [0])[0]
    function salvando() { return esc.esperando ? esc : nom.esperando ? nom : null }      // a folha que espera o servico guardar
    onGuardouChanged: { var f = salvando(); if (!f) return; f.esperando = false; if (v.guardou && v.guardou[1]) { f.aberta = false; raiz.avisa("Salvo") } else raiz.avisa("Não consegui salvar") }
    Component.onCompleted: { dq.abre(true); pediram() }
    Component.onDestruction: dq.abre(false)

    readonly property bool temVolta: !!sub || pagina === "ajustes" && (deCentral || !!deAjustes)
    Redondo { visible: pq.temVolta; x: pq.mg; y: 22; tam: 48; icone: "arrow_back"; onTocou: pq.volta() }
    Column { x: pq.mg + (pq.temVolta ? 62 : 2); y: 21; width: parent.width - x - pq.mg - (li.visible ? 58 : 0)
        Txt { width: parent.width; tam: 21; font.weight: Font.DemiBold; elide: Text.ElideRight; text: pq.sub ? pq.partes[pq.sub] : "Assistente de voz" }
        Txt { visible: !!pq.sub; tam: 13; opacity: .8; text: "Assistente de voz" }
        Row { visible: !pq.sub; spacing: 7; Rectangle { width: 10; height: 10; radius: 5; anchors.verticalCenter: parent.verticalCenter; color: !dq.ligado && pq.v.caiu || dq.ligado && pq.parada.length > 1 ? "#E5534B" : !dq.ligado || pq.parada ? Qt.rgba(1, 1, 1, .4) : pq.ocupado ? "#E0A21A" : "#37C978" }
            Txt { tam: 13; opacity: .8; text: !dq.ligado ? (pq.v.caiu ? "Fora do ar" : "Abrindo…") : pq.nome + " · " + (pq.ouve ? "Ouvindo…" : pq.ocupado ? "Pensando…" : pq.parada === "?" ? "Olhando…" : pq.parada ? "Uma parte parou" : pq.escuta && pq.palavra ? "Pronto para ouvir" : "Pronto, só por escrito") } } }
    Redondo { id: li; visible: dq.ligado && pq.pagina === "conversa" && pq.pedidos.length > 0; anchors.right: parent.right; anchors.rightMargin: pq.mg; y: 22; tam: 48; icone: "delete_sweep"; onTocou: { pq.detalhe = -1; dq.limpa() } }
    Segmento { visible: !pq.sub; x: pq.mg; y: 84; width: parent.width - 2 * pq.mg; opcoes: [["conversa", "Conversa"], ["quem", "Quem é"], ["estado", "Como está"], ["ajustes", "Ajustes"]]; valor: pq.pagina; onMudou: n => { raiz.teclado = false; pq.deCentral = false; pq.deAjustes = ""; pq.pagina = n } }
    // Ajustes abre mesmo com o servico parado: e onde se desliga a escuta
    Loader { y: pq.sub ? 84 : 142; width: parent.width; height: Math.max(80, pq.limite - y); source: pq.pagina === "ajustes" ? "TelaAjustes.qml" : !dq.ligado ? (pq.v.caiu ? "TelaFora.qml" : "") : ({ conversa: "TelaConversa.qml", quem: "TelaQuem.qml", estado: "TelaEstado.qml" })[pq.pagina] }
    function guarda(f, c, t) { if (!dq.escreve(c, t)) { f.esperando = false; raiz.avisa("O assistente não está rodando") } }
    Escreve { id: esc; onSalvou: (c, t) => pq.guarda(esc, c, t) }
    EscolheNome { id: nom; onSalvou: (c, t) => pq.guarda(nom, c, t) }
    function escreve(q) { if (q[0] === "nome") nom.abre(); else esc.abre(q[0], q[3], q[4], q[5], q[6], quem[q[0]] || "") }
}
