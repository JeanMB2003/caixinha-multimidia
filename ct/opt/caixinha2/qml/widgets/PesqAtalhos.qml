import QtQuick
import "../pesquisa" as Pq
import "../avisos"
import ".."
// barra com o que voce ja procurou embaixo (Google) ou os ultimos videos que abriu (YouTube)
Item { id: p; readonly property bool yt: w.estilo === "yatalhos"
    readonly property var l: yt ? (w.amostra && !pq.vistos.length ? [] : pq.vistos.slice(0, width > 560 ? 3 : 2)) : pq.recentes.slice(0, 6)
    function vai(q, t, fala) { if (!w.amostra) pesqSolta.abre(p, q, t, fala) }
    Cartaz { }
    Item { id: tp1; width: parent.width; height: Math.min(76, p.height * .56)
        Rectangle { anchors.fill: parent; radius: w.cfg.canto; color: Qt.alpha(w.tx, .08); visible: m.pressed } MouseArea { id: m; anchors.fill: parent; onClicked: p.vai(p.yt ? "y" : "g", "") }
        Pq.Logo { x: 18; qual: p.yt ? "y" : "g"; tam: 38; anchors.verticalCenter: parent.verticalCenter }
        WTxt { x: 70; width: bm.x - x - 10; t: 18; opacity: .8; text: p.yt ? "Pesquisar no YouTube" : "Pesquisar no Google"; anchors.verticalCenter: parent.verticalCenter }
        Rectangle { id: bm; anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter; width: 50; height: 50; radius: 25; color: Qt.alpha(w.tx, mb.pressed ? .24 : .11); WIcone { anchors.centerIn: parent; text: "mic"; tam: 25 } MouseArea { id: mb; anchors.fill: parent; onClicked: p.vai(p.yt ? "y" : "g", "", true) } } }
    WTxt { visible: !p.l.length; x: 20; width: parent.width - 40; y: tp1.height + (parent.height - tp1.height - height) / 2 - 4; t: 14; opacity: .7; wrapMode: Text.Wrap; maximumLineCount: 2; text: p.yt ? "Os vídeos que você abrir por aqui aparecem embaixo da barra" : "O que você pesquisar aparece aqui" }
    // buscas: as que couberem, inteiras
    Flow { id: fl; visible: !p.yt; x: 16; y: tp1.height; width: parent.width - 32; height: parent.height - y - 10; spacing: 8; clip: true
        Repeater { model: p.yt ? [] : p.l; Rectangle { id: q; required property string modelData; visible: y + height <= fl.height + 1; width: Math.min(fl.width, tq.implicitWidth + 58); height: 42; radius: 21; color: Qt.alpha(w.tx, mq.pressed ? .22 : .1)
            WIcone { x: 14; text: "history"; tam: 19; opacity: .75; anchors.verticalCenter: parent.verticalCenter } WTxt { id: tq; x: 40; width: parent.width - 56; t: 15; text: q.modelData; anchors.verticalCenter: parent.verticalCenter } MouseArea { id: mq; anchors.fill: parent; onClicked: p.vai("g", q.modelData) } } } }
    Row { id: rv; visible: p.yt; x: 16; y: tp1.height; spacing: 12; readonly property real lw: (p.width - 32 - spacing * (Math.max(2, p.l.length) - 1)) / Math.max(2, p.l.length); readonly property real hv: p.height - y - 12
        Repeater { model: p.yt ? p.l : []; Item { id: v; required property var modelData; width: rv.lw; height: rv.hv
            Capao { id: cp; width: parent.width; height: Math.max(40, Math.min(width * .5625, parent.height - 42)); cantos: 14; url: v.modelData.capa || ""; Rectangle { anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 6; width: td.width + 12; height: 20; radius: 6; color: "#C0000000"; Txt { id: td; anchors.centerIn: parent; tam: 12; font.weight: Font.DemiBold; text: v.modelData.dur || "" } } }
            WTxt { y: cp.height + 4; width: parent.width; t: 13.5; lineHeight: .95; wrapMode: Text.Wrap; maximumLineCount: 2; text: v.modelData.t || "" }
            MouseArea { anchors.fill: parent; onClicked: if (!w.amostra) pq.abreVideo(v.modelData) } } } } }
