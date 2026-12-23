import QtQuick
import "../pesquisa" as Pq
import ".."
// barra de pesquisa: Google, YouTube ou uma so para os dois. Tocar faz a barra voar ate o topo (pesquisa/Solta.qml)
Item { id: p; readonly property bool dois: w.estilo === "dois"; readonly property string qual: w.estilo === "youtube" ? "y" : "g"; readonly property real h1: height
    function vai(q, fala) { if (!w.amostra) pesqSolta.abre(p, q, "", fala) }
    component Bola: Rectangle { id: b; property string icone; property string marca; signal tocou(); width: Math.min(52, p.h1 - 16); height: width; radius: width / 2; color: Qt.alpha(w.tx, mb.pressed ? .24 : .11)
        WIcone { visible: !!b.icone; anchors.centerIn: parent; text: b.icone; tam: b.width * .5 } Pq.Logo { visible: !!b.marca; anchors.centerIn: parent; qual: b.marca || "g"; tam: b.width * (b.marca === "y" ? .6 : .56) } MouseArea { id: mb; anchors.fill: parent; onClicked: b.tocou() } }
    Rectangle { anchors.fill: parent; radius: Math.min(w.cfg.canto + 18, height / 2); color: w.corFundo; border.width: w.comContorno; border.color: w.contorno; Rectangle { anchors.fill: parent; radius: parent.radius; color: Qt.alpha(w.tx, .08); visible: m.pressed } }
    MouseArea { id: m; anchors.fill: parent; onClicked: p.vai(p.qual) }
    WIcone { visible: p.dois; x: 22; text: "search"; tam: 27 * w.et; anchors.verticalCenter: parent.verticalCenter; opacity: .85 }
    Pq.Logo { visible: !p.dois; x: 18; qual: p.qual; tam: 38 * Math.min(1.2, w.et); anchors.verticalCenter: parent.verticalCenter }
    WTxt { x: 70; width: bs.x - x - 10; anchors.verticalCenter: parent.verticalCenter; opacity: .8; t: 18; text: p.dois || width < 190 ? "Pesquisar" : p.qual === "y" ? "Pesquisar no YouTube" : "Pesquisar no Google" }
    Row { id: bs; anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter; spacing: 8
        Bola { visible: p.dois; marca: "g"; onTocou: p.vai("g") } Bola { visible: p.dois; marca: "y"; onTocou: p.vai("y") } Bola { visible: p.width >= 330; icone: "mic"; onTocou: p.vai(p.qual, true) } } }
