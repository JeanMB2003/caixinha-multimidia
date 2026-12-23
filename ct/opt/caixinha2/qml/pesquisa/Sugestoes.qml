import QtQuick
import ".."
import "../pecas"
import "../links" as Li
// o que aparece enquanto escreve. As linhas ja existem e so trocam de texto: nada pisca a cada letra
Rola { id: r; property bool links: false; property bool espera: false; signal busca(string q); signal abriu(); signal guarda(string u); signal completa(string q)
    readonly property var l: pq.sug
    readonly property var meus: links ? lk.itens.slice(0, width > 900 ? 9 : 5) : []
    function toca(d) { if (d.k === "busca") return busca(d.v); if (d.k === "conta") return completa(d.v); if (d.k === "guarda") return guarda(d.v)
        abriu(); if (d.k === "app") raiz.mostra(d.v, "cheia"); else wd.abreLink(d.v) }
    Rectangle { visible: r.links && !pq.escrevendo && r.meus.length > 0; width: parent.width; height: 118; radius: 26; color: Qt.alpha(raiz.painel, .96)
        Row { x: 12; anchors.verticalCenter: parent.verticalCenter; Repeater { model: r.meus; Item { id: q; required property var modelData; width: (r.width - 24) / Math.max(5, r.meus.length); height: 92
            Li.Selo { dado: q.modelData; tam: 54; anchors.horizontalCenter: parent.horizontalCenter; y: 6 }
            Txt { y: 66; width: parent.width - 6; x: 3; horizontalAlignment: Text.AlignHCenter; text: q.modelData.nome; tam: 13 } MouseArea { anchors.fill: parent; onClicked: { r.abriu(); wd.abreLink(q.modelData.url) } } } } } }
    Column { width: parent.width; Repeater { model: 14; Item { id: li; required property int index; readonly property var d: r.l[index] || null; readonly property bool cima: !!d && (index === 0 || r.l[index - 1].g !== d.g); readonly property bool baixo: !!d && (index === r.l.length - 1 || r.l[index + 1].g !== d.g)
        visible: !!d; width: parent.width; height: d ? 58 + (cima && index ? 12 : 0) : 0
        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 58; color: Qt.alpha(raiz.painel, .96); topLeftRadius: li.cima ? 26 : 0; topRightRadius: topLeftRadius; bottomLeftRadius: li.baixo ? 26 : 0; bottomRightRadius: bottomLeftRadius
            Rectangle { anchors.fill: parent; anchors.margins: 4; radius: 22; color: Qt.rgba(1, 1, 1, .12); visible: m.pressed }
            MouseArea { id: m; anchors.fill: parent; onClicked: r.toca(li.d) }
            Rectangle { x: 14; width: 38; height: 38; radius: 19; anchors.verticalCenter: parent.verticalCenter; readonly property bool conta: !!li.d && li.d.k === "conta"; color: conta ? raiz.realce : li.d && li.d.cor ? li.d.cor : Qt.rgba(1, 1, 1, .1)
                Icone { anchors.centerIn: parent; text: li.d ? li.d.i : ""; tam: 21; color: parent.conta ? raiz.sobreRealce : "white" } }
            Column { x: 66; width: parent.width - 66 - (cp.visible ? 56 : 20); anchors.verticalCenter: parent.verticalCenter
                Txt { width: parent.width; text: li.d ? li.d.t : ""; tam: 17; font.weight: li.d && li.d.s ? Font.DemiBold : Font.Normal } Txt { visible: !!text; width: parent.width; text: li.d ? li.d.s : ""; tam: 13; opacity: .75 } }
            Redondo { id: cp; visible: !!li.d && li.d.k === "busca"; tam: 40; color: "transparent"; icone: "north_west"; opacity: .7; anchors.right: parent.right; anchors.rightMargin: 8; anchors.verticalCenter: parent.verticalCenter; onTocou: r.completa(li.d.v) } } } } } }
