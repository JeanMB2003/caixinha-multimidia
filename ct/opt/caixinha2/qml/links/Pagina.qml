import QtQuick
import ".."
import "../pecas"
// Links: cole um endereco para abrir ou guardar; embaixo, o deck
Item { id: p; readonly property bool estreita: width < 560; readonly property bool baixa: height < 760; readonly property real mg: estreita ? 14 : 24
    Item { id: cab; x: p.mg; y: 18; width: p.width - 2 * p.mg; height: 54
        Column { Txt { text: "Links"; tam: 27; font.weight: Font.DemiBold } Txt { tam: 13; opacity: .75; text: g.editando ? "Segure e arraste. Toque para editar" : "Seus atalhos, em um lugar só" } }
        Row { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 8
            BotaoTexto { height: 44; icone: g.editando ? "check" : "dashboard_customize"; texto: g.editando ? "Pronto" : p.estreita ? "" : "Organizar"; onTocou: g.editando = !g.editando } BotaoTexto { height: 44; icone: "add"; texto: p.estreita ? "" : "Novo link"; destaque: true; onTocou: fi.abre({ url: cp.texto, grupo: g.grupo }) } } }
    Rectangle { id: cola; x: p.mg; y: cab.y + cab.height + 14; width: p.width - 2 * p.mg; height: 72; radius: 24; color: Qt.rgba(1, 1, 1, .08)
        Rectangle { id: bl; visible: !p.estreita; x: 14; width: 44; height: 44; radius: 22; color: raiz.realce; anchors.verticalCenter: parent.verticalCenter; Icone { anchors.centerIn: parent; text: "link"; tam: 24; color: raiz.sobreRealce } }
        Campo { id: cp; x: p.estreita ? 12 : 70; width: bb.x - x - 10; anchors.verticalCenter: parent.verticalCenter; dica: p.estreita ? "Endereço" : "Cole um endereço para abrir ou salvar"; onPronto: p.abre() }
        Row { id: bb; anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter; spacing: 8; BotaoTexto { texto: "Abrir"; destaque: true; onTocou: p.abre() } BotaoTexto { visible: !p.estreita; texto: "Salvar"; onTocou: { if (!lk.arruma(cp.texto)) return cx.aviso("Cole o endereço primeiro"); fi.abre({ url: cp.texto, nome: lk.nomeDe(cp.texto), grupo: g.grupo }); cp.texto = "" } } } }
    function abre() { var u = lk.arruma(cp.texto); if (!u) return cx.aviso(cp.texto.trim() ? "Esse endereço não serve" : "Cole o endereço primeiro"); cp.larga(); cp.texto = ""; wd.abreLink(u) }
    Grade { id: g; x: p.mg; y: cola.y + cola.height + 14; width: p.width - 2 * p.mg; height: ext.y - y - 12; onEdita: d => fi.abre(d) }
    Rectangle { id: ext; x: p.mg; y: p.height - (visible ? height + 26 : 14); visible: !p.baixa; width: p.width - 2 * p.mg; height: 70; radius: 24; color: Qt.rgba(1, 1, 1, .08); Icone { x: 20; text: "extension"; tam: 26; anchors.verticalCenter: parent.verticalCenter; color: raiz.realce }
        Column { x: 60; width: parent.width - 76; anchors.verticalCenter: parent.verticalCenter; Txt { width: parent.width; text: "Mandar um site do computador para cá"; font.weight: Font.DemiBold } Txt { width: parent.width; tam: 13; opacity: .75; text: "Com a extensão instalada no navegador dele: Alt+Shift+L" } } }
    onVisibleChanged: if (!visible) g.editando = false
    Ficha { id: fi } }
