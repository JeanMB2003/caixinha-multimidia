import QtQuick
import "../pesquisa" as Pq
// quadradinho: a marca em cima e a lupa embaixo
Item { id: p; readonly property bool yt: w.estilo === "ypeq"
    Cartaz { } Rectangle { anchors.fill: parent; radius: w.cfg.canto; color: Qt.alpha(w.tx, .08); visible: m.pressed }
    Pq.Logo { x: 18; y: 18; qual: p.yt ? "y" : "g"; tam: Math.min(46, p.height * .32) }
    WTxt { x: 18; width: parent.width - 58; t: 16; anchors.bottom: parent.bottom; anchors.bottomMargin: 17; text: p.yt ? "Vídeo ou música" : "Pesquisar"; wrapMode: Text.Wrap; maximumLineCount: 2; lineHeight: .95 }
    WIcone { text: "search"; tam: 24; anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 15; opacity: .85 }
    MouseArea { id: m; anchors.fill: parent; onClicked: if (!w.amostra) pesqSolta.abre(p, p.yt ? "y" : "g") } }
