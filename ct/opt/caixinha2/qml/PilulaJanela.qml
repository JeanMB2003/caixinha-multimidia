import QtQuick
// a pilula da janela solta, igual a da divisao. A area do dedo passa para cima, fora da janela, e nunca entra no app
Item { id: p; property int uid; property Item chao: null; width: Math.min(220, parent.width - 60); height: 44; y: -16; anchors.horizontalCenter: parent.horizontalCenter
    Risco { anchors.horizontalCenter: parent.horizontalCenter; y: 28 }
    PegaJanela { id: pm; anchors.fill: parent; uid: p.uid; chao: p.chao; pilula: true } }
