import QtQuick
import ".."
// a Casa como pagina da tela inicial: o mesmo deck da central (mudar num lugar muda no outro)
Item { id: p; readonly property bool larga: width > height; readonly property real mg: larga ? 20 : 16
    Item { id: cab; x: p.mg; y: p.larga ? 12 : 18; width: p.width - 2 * p.mg; height: 50
        Rectangle { visible: !pn.temVolta; width: 48; height: 48; radius: 24; color: raiz.realce; anchors.verticalCenter: parent.verticalCenter; Icone { anchors.centerIn: parent; text: "home"; tam: 27; color: raiz.sobreRealce } } Redondo { visible: pn.temVolta; icone: "arrow_back"; tam: 48; anchors.verticalCenter: parent.verticalCenter; onTocou: pn.volta() }
        Column { x: 62; width: lp.x - 74; anchors.verticalCenter: parent.verticalCenter; Txt { width: parent.width; text: pn.titulo; tam: 23; font.weight: Font.DemiBold; elide: Text.ElideRight } Txt { width: parent.width; tam: 14; opacity: .78; text: pn.sub } }
        Redondo { id: lp; visible: pn.deck; icone: pn.editando ? "check" : "edit"; destaque: pn.editando; tam: 48; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; onTocou: pn.edita() } }
    Painel { id: pn; x: p.mg; y: cab.y + cab.height + 14; width: p.width - 2 * p.mg; height: p.height - y - 12; largo: true }
    onVisibleChanged: if (!visible && pn.editando) pn.edita()
}
