import QtQuick
import ".."
import "../devtuya" as Dt
// a Casa em pagina inteira, no inicio e no app: o mesmo deck da central (mudar num lugar muda no outro)
Item { id: p; property alias painel: pn; property bool solta: false      // solta: mostra o botao que poe a Casa por cima dos apps
    readonly property real mg: width < 560 ? 14 : 22
    Redondo { id: vo; visible: pn.temVolta; x: p.mg; y: 21; tam: 44; icone: "arrow_back"; onTocou: pn.volta() }
    Column { x: pn.temVolta ? vo.x + 58 : p.mg + 2; width: ac.x - x - 12; anchors.verticalCenter: vo.verticalCenter
        Txt { width: parent.width; text: pn.titulo; tam: 21; font.weight: Font.DemiBold; elide: Text.ElideRight } Row { visible: !!pn.sub; width: parent.width; spacing: 7; Rectangle { id: pt; visible: pn.ponto.a > 0; width: 10; height: 10; radius: 5; color: pn.ponto; anchors.verticalCenter: parent.verticalCenter } Txt { width: parent.width - (pt.visible ? 17 : 0); tam: 13; opacity: .8; text: pn.sub } } }
    Row { id: ac; anchors.right: parent.right; anchors.rightMargin: p.mg; anchors.verticalCenter: vo.verticalCenter; spacing: 8
        Dt.Pequeno { visible: !pn.dentro && !pn.editando; height: 44; radius: 22; enabled: dt.ligado; opacity: enabled ? 1 : .5; icone: "add"; texto: "Adicionar"; onTocou: pn.adiciona() }
        Redondo { visible: p.solta && !pn.editando && (!pn.dentro || !!pn.onde); icone: "picture_in_picture_alt"; tam: 44; onTocou: { const v = pn.onde || pn.tela; raiz.guarda("casa"); acoes.faz("casa_solta", v) } }
        Redondo { visible: !!pn.topo; icone: pn.topo; tam: 44; onTocou: pn.tocaTopo() }
        Redondo { visible: pn.arruma; icone: pn.editando ? "check" : "edit"; destaque: pn.editando; tam: 44; onTocou: pn.edita() } }
    Painel { id: pn; x: p.mg; y: 84; width: p.width - 2 * p.mg; height: p.height - y - 14; largo: true; palco: p }
    onVisibleChanged: if (!visible && pn.editando) pn.edita()
}
