import QtQuick
import "vivo"
Item { id: fu
    property bool liso: false
    property bool letras: false        // tem letra solta por cima
    property bool para: false          // coberto por um app: o papel vivo espera parado
    Image { visible: !fu.liso && !(pv.item && pv.item.pronto); anchors.fill: parent; fillMode: Image.PreserveAspectCrop; source: !fu.liso && cx.cores.papel ? "file://" + cx.cores.papel : ""; asynchronous: true }
    Loader { id: pv; anchors.fill: parent; active: !fu.liso && !!raiz.vivo; sourceComponent: PapelVivo { para: fu.para; visible: pronto } }
    Loader { active: fu.letras; anchors.fill: parent; sourceComponent: Veu {} }
    Rectangle { visible: fu.liso && !raiz.vivo; anchors.fill: parent; gradient: Gradient { orientation: Gradient.Vertical
        GradientStop { position: 0; color: Qt.darker(raiz.painel, 1.05) } GradientStop { position: 1; color: Qt.darker(raiz.barraCor, 1.25) } } }
    Loader { active: fu.liso && !!raiz.vivo && fu.visible; anchors.fill: parent; sourceComponent: Vidro { raio: 0; cor: Qt.darker(raiz.painel, 1.25); escuro: .8 } }
}
