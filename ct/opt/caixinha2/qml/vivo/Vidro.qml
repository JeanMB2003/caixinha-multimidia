import QtQuick
// fundo de painel: vidro fosco com o papel vivo passando por tras; sem papel vivo, a cor lisa de sempre
Item { id: f; property real raio: 28; property color cor: raiz.painel; property real cheio: .99; property real escuro: .8
    readonly property bool vivo: !!raiz.vivo
    Rectangle { anchors.fill: parent; radius: f.raio; color: Qt.alpha(f.cor, f.cheio); visible: !l.item || !l.item.pronto }
    Loader { id: l; anchors.fill: parent; active: f.vivo && f.visible; sourceComponent: PapelVivo { fosco: true; raio: f.raio; tinta: Qt.alpha(f.cor, f.escuro); visible: pronto } } }
