import QtQuick
import "../devquiron"
import "Palavras.js" as W
// o que as paginas do assistente esperam do app dele (devquiron/Pagina.qml), para abrirem tambem dentro dos Ajustes
Item { id: pq; property bool usa: false
    readonly property var v: dq.v; readonly property var quem: v.quem || ({}); readonly property string sub: ""
    readonly property real limite: raiz.teclado ? Math.max(240, pq.mapFromItem(raiz, 0, raiz.pe).y - 8) : height
    readonly property string palavra: W.usa(hv.v); readonly property string nome: quem.nome || W.chamado(palavra)
    property bool abriu: false      // o servico so olha as pecas enquanto alguem olha
    function acerta(sim) { if (sim === abriu) return; abriu = sim; dq.abre(sim) }
    onUsaChanged: acerta(usa); Component.onCompleted: acerta(usa); Component.onDestruction: acerta(false)
    readonly property int guardou: (v.guardou || [0])[0]
    onGuardouChanged: { var f = nm.item; if (!f || !f.esperando) return; f.esperando = false; if (v.guardou && v.guardou[1]) { f.aberta = false; raiz.avisa("Salvo") } else raiz.avisa("Não consegui salvar") }
    readonly property bool ligado: dq.ligado
    onLigadoChanged: if (!ligado && nm.item && nm.item.esperando) { nm.item.esperando = false; raiz.avisa("Não consegui salvar") }
    function escreve() { nm.active = true; nm.item.abre() }
    Loader { id: nm; anchors.fill: parent; active: false; sourceComponent: EscolheNome { onSalvou: (c, t) => { if (!dq.escreve(c, t)) { esperando = false; raiz.avisa("O assistente não está rodando") } } } } }
