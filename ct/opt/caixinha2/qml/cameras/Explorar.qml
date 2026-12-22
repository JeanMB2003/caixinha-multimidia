import QtQuick
import ".."
import "Tipos.js" as T
// todos os eventos, de todas as cameras; busca mais quando chega perto do fim
Item { id: x; property var pag
    property var l: []
    property bool mais: true
    property real pedi: 0
    function busca(antes) { if (pedi) return; pedi = antes; gr.lista(antes) }
    Component.onCompleted: busca(T.agora())
    Connections { target: gr; function onListaChegou(antes, j) { if (antes !== x.pedi) return; x.pedi = 0; if (!j) return; var n = JSON.parse(j), y = g.contentY, tem = {}; for (var e of x.l) tem[e.id] = 1; x.mais = n.length >= 80; x.l = x.l.concat(n.filter(e => !tem[e.id])); g.contentY = y } }
    readonly property var vis: pag ? l.filter(e => !pag.fora[e.k]) : []
    onVisChanged: if (vis.length < 20 && mais && l.length && l.length < 900) Qt.callLater(() => busca(l[l.length - 1].t))
    Flow { id: fl; width: parent.width; spacing: 8; Repeater { model: T.T; Rectangle { id: tp; required property var modelData; width: rt.width + 28; height: 42; radius: 21; color: Qt.rgba(1, 1, 1, .14); opacity: x.pag && x.pag.fora[modelData[0]] ? .42 : 1; border.width: x.pag && x.pag.so === modelData[0] ? 2 : 0; border.color: modelData[3]
        Row { id: rt; anchors.centerIn: parent; spacing: 7; Icone { text: tp.modelData[1]; tam: 21; color: tp.modelData[3] } Txt { tam: 14; font.weight: Font.DemiBold; text: tp.modelData[2]; anchors.verticalCenter: parent.verticalCenter } } MouseArea { anchors.fill: parent; onClicked: x.pag.liga(tp.modelData[0]) } } } }
    GridView { id: g; y: fl.height + 14; width: parent.width + 12; height: parent.height - y; clip: true; bottomMargin: 24; boundsBehavior: Flickable.StopAtBounds; readonly property int cols: Math.max(2, Math.round(x.width / 226)); cellWidth: Math.floor(width / cols); cellHeight: (cellWidth - 12) * 9 / 16 + 58; model: x.vis
        onContentYChanged: if (x.mais && x.l.length && contentY > contentHeight - height * 2) x.busca(x.l[x.l.length - 1].t)
        delegate: Item { id: c; required property var modelData; width: g.cellWidth - 12; height: g.cellHeight - 10; opacity: mc.pressed ? .7 : 1
            Mini { width: parent.width; height: width * 9 / 16; cantos: 14; e: c.modelData }
            Row { y: c.width * 9 / 16 + 6; spacing: 6; Icone { text: c.modelData.icone; tam: 18; color: T.COR[c.modelData.k] } Txt { text: c.modelData.nome; tam: 15; font.weight: Font.DemiBold } }
            Txt { y: c.width * 9 / 16 + 27; width: parent.width; tam: 13; opacity: .8; text: (T.zera(c.modelData.t) === T.zera(T.agora()) ? "" : T.dia(T.zera(c.modelData.t)) + " ") + T.hm(c.modelData.t) + " · " + T.dura(c.modelData) }
            MouseArea { id: mc; anchors.fill: parent; onClicked: x.pag.pula(c.modelData) } } }
    Txt { visible: !x.vis.length; y: 80; width: parent.width; horizontalAlignment: Text.AlignHCenter; opacity: .75; text: x.pedi ? "Buscando…" : "Nada encontrado" }
}
