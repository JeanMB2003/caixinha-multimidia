import QtQuick
import ".."
import "../pecas"
// moldura de toda tela do app: titulo, voltar, conteudo que rola e botoes embaixo. As telas so trazem o conteudo
Item { id: t
    property string titulo; property string sub; property color ponto: "transparent"
    property bool temVolta: true; property string icTopo; property string botaoTopo; property string icBotaoTopo
    property string botao; property string icBotao; property bool vale: true; property string botao2
    property bool mostraErro: true
    default property alias dentro: ro.dentro; property alias rolo: ro
    signal topo(); signal confirmou(); signal segundo()
    readonly property real mg: dv.mg
    readonly property real fundo: Math.min(height, dv.limite)      // com o teclado aberto, a tela acaba em cima dele
    // o teclado subiu: rola ate o campo que esta sendo escrito
    onFundoChanged: if (raiz.teclado) Qt.callLater(mostraCampo)
    function mostraCampo() { const c = t.Window.activeFocusItem; if (!raiz.teclado || !c) return; const y = c.mapToItem(ro.coluna, 0, 0).y; if (y >= 0 && y < ro.coluna.height && y + c.height + 20 > ro.contentY + ro.height) ro.contentY = y + c.height + 20 - ro.height }
    Redondo { id: vo; visible: t.temVolta && !dv.dentro; x: t.mg; y: 21; tam: 44; icone: "arrow_back"; onTocou: dv.volta() }
    Column { visible: !dv.dentro; x: t.temVolta ? vo.x + 58 : t.mg + 2; width: ac.x - x - 12; anchors.verticalCenter: vo.verticalCenter
        Txt { width: parent.width; text: t.titulo; tam: 21; font.weight: Font.DemiBold }
        Row { visible: !!t.sub; width: parent.width; spacing: 7
            Rectangle { id: pt; visible: t.ponto.a > 0; width: 10; height: 10; radius: 5; color: t.ponto; anchors.verticalCenter: parent.verticalCenter }
            Txt { width: parent.width - (pt.visible ? 17 : 0); text: t.sub; tam: 13; opacity: .8 } } }
    Row { id: ac; visible: !dv.dentro; anchors.right: parent.right; anchors.rightMargin: t.mg; anchors.verticalCenter: vo.verticalCenter; spacing: 8
        Pequeno { visible: !!t.botaoTopo; destaque: true; icone: t.icBotaoTopo; texto: t.botaoTopo; onTocou: t.topo() }
        Redondo { visible: !!t.icTopo; tam: 44; icone: t.icTopo; onTocou: t.topo() } }
    Rola { id: ro; x: t.mg; y: dv.dentro ? 0 : 84; width: t.width - 2 * t.mg; height: Math.max(80, t.fundo - y - (t.botao ? 92 : 14))
        Recado { visible: t.mostraErro && !!dv.v.erro; tom: "#E5534B"; icone: "error_outline"; titulo: dv.v.erro || "" } }
    Row { visible: !!t.botao; x: t.mg; y: t.fundo - 68; spacing: 10; readonly property real um: t.botao2 ? (t.width - 2 * t.mg - 10) / 2 : t.width - 2 * t.mg
        BotaoTexto { visible: !!t.botao2; width: parent.um; texto: t.botao2; onTocou: t.segundo() }
        BotaoTexto { width: parent.um; destaque: t.vale; enabled: t.vale; opacity: t.vale ? 1 : .6; icone: t.icBotao; texto: t.botao; onTocou: t.confirmou() } }
}
