import QtQuick
import "../cameras"
// repete a gravacao sem parar. Sao dois tocadores: o que acabou segura o ultimo quadro ate o outro ter imagem
Item { id: r
    property var pedido: null
    property Item frente: null
    readonly property bool pronto: !!frente
    signal falhou()
    function abre(url, de, ps) { larga(); pedido = [url, de, ps, 0]; ra.abre(...pedido) }
    function larga() { pedido = null; frente = null; ra.larga(); rb.larga() }
    function chegou(t) { if (!pedido) return; var velho = frente; frente = t; if (velho && velho !== t) velho.larga() }
    function denovo(t) { if (pedido && frente === t) (t === ra ? rb : ra).abre(...pedido) }
    function erro(t) { if (pedido && (!frente || frente === t)) falhou() }
    Toca { id: ra; anchors.fill: parent; segura: true; visible: r.frente === ra; onChegou: r.chegou(ra); onAcabou: r.denovo(ra); onFalhou: r.erro(ra) }
    Toca { id: rb; anchors.fill: parent; segura: true; visible: r.frente === rb; onChegou: r.chegou(rb); onAcabou: r.denovo(rb); onFalhou: r.erro(rb) }
}
