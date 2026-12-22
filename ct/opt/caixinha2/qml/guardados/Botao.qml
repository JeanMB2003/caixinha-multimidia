import QtQuick
import ".."
// o botao da barra, ao lado da setinha. Com algo baixando, um anel gira em volta
Redondo { tam: 46; icone: "move_to_inbox"; destaque: raiz.guardados; onTocou: raiz.guardados = !raiz.guardados
    Loader { anchors.fill: parent; active: gd.v.baixando.length > 0 && raiz.docaVista; sourceComponent: Item { RotationAnimator on rotation { from: 0; to: 360; duration: 1400; loops: Animation.Infinite; running: true } Rectangle { x: 20; y: 0; width: 7; height: 7; radius: 4; color: raiz.guardados ? "white" : raiz.realce } } } }
