import QtQuick
// o alto de um app solto: a faixa na cor do painel, que arrasta. A pilula vem por cima da janela (PilulaJanela.qml)
Rectangle { id: t; property int uid; property Item chao: null; height: 28; topLeftRadius: (chao || raiz).canto; topRightRadius: topLeftRadius; color: raiz.painel
    PegaJanela { anchors.fill: parent; uid: t.uid; chao: t.chao } }
