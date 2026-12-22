import QtQuick
// o ajuste suave do papel de parede para a letra da tela inicial ficar facil de ler (contas em Papel.js)
Rectangle { id: v; property var f: raiz.letraDe.veu; property color cor: raiz.letraDe.preta ? "white" : "black"
    function c(i) { return Qt.alpha(cor, f[i] || 0) }
    visible: f.some(x => x > .01)
    gradient: Gradient { GradientStop { position: 0; color: v.c(0) } GradientStop { position: .125; color: v.c(1) } GradientStop { position: .25; color: v.c(2) } GradientStop { position: .375; color: v.c(3) } GradientStop { position: .5; color: v.c(4) }
        GradientStop { position: .625; color: v.c(5) } GradientStop { position: .75; color: v.c(6) } GradientStop { position: .875; color: v.c(7) } GradientStop { position: 1; color: v.c(8) } } }
