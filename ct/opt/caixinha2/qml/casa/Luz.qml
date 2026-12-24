import QtQuick
import ".."
import "../pecas"
// uma luz: brilho, temperatura e cor
Column { id: l; property string ident; readonly property var a: raiz.aparelhos[ident] || ({}); spacing: 14
    readonly property real matiz: a.cor ? Math.max(0, Qt.color(a.cor).hsvHue) : -1      // a cor de agora; -1 com a luz branca ou apagada
    function perto(c) { var d = Math.abs(Qt.color(c).hsvHue - matiz); return matiz >= 0 && Qt.color(c).hsvSaturation > .4 && Math.min(d, 1 - d) < .035 }
    function segue() { mz.mexe = false; mz.v = Qt.binding(() => l.matiz < 0 ? 0 : l.matiz) }
    property real alvo: -1; Timer { id: esp; interval: 160; onTriggered: wd.brilhoLuz(l.ident, Math.round(l.alvo * 100)) } Timer { id: solta; interval: 2500; onTriggered: l.alvo = -1 }
    Barrona { visible: !!l.a.regula; width: l.width; height: 48; icone: "light_mode"; minimo: .01; valor: l.alvo >= 0 ? l.alvo : (l.a.on ? l.a.brilho || 0 : 0) / 100; onMudou: v => { l.alvo = v; esp.start(); solta.restart() } }
    Rotulo { visible: !!l.a.quente; text: "Temperatura" }
    Rectangle { id: tp; visible: !!l.a.quente; width: l.width; height: 44; radius: 22; gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: "#FFB055" } GradientStop { position: .5; color: "#FFF3DF" } GradientStop { position: 1; color: "#BCD6FF" } }
        property real v: l.a.tom === undefined ? .5 : l.a.tom; Rectangle { x: 4 + (tp.width - 44) * tp.v; y: 4; width: 36; height: 36; radius: 18; color: "transparent"; border.width: 4; border.color: raiz.sobreRealce; visible: !l.a.cor }
        MouseArea { anchors.fill: parent; preventStealing: true; function p(x) { tp.v = Math.max(0, Math.min(1, (x - 22) / (tp.width - 44))) } onPressed: e => p(e.x); onPositionChanged: e => p(e.x); onReleased: wd.tomLuz(l.ident, tp.v) } }
    Rotulo { visible: !!l.a.colorida; text: "Cor" }
    Rectangle { id: mz; visible: !!l.a.colorida; width: l.width; height: 44; radius: 22; gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: "#FF0000" } GradientStop { position: .167; color: "#FFFF00" } GradientStop { position: .333; color: "#00FF00" } GradientStop { position: .5; color: "#00FFFF" } GradientStop { position: .667; color: "#0000FF" } GradientStop { position: .833; color: "#FF00FF" } GradientStop { position: 1; color: "#FF0000" } }
        property bool mexe: false; property real v: l.matiz < 0 ? 0 : l.matiz; Rectangle { visible: mz.mexe || l.matiz >= 0; x: 4 + (mz.width - 44) * mz.v; y: 4; width: 36; height: 36; radius: 18; color: Qt.hsva(mz.v, 1, 1, 1); border.width: 4; border.color: "white" }
        MouseArea { anchors.fill: parent; preventStealing: true; function p(x) { mz.v = Math.max(0, Math.min(.99, (x - 22) / (mz.width - 44))) } onPressed: e => { mz.mexe = true; p(e.x) } onPositionChanged: e => p(e.x); onCanceled: l.segue(); onReleased: { wd.corLuz(l.ident, String(Qt.hsva(mz.v, 1, 1, 1))); volta.restart() } }
        Timer { id: volta; interval: 3500; onTriggered: l.segue() } }
    Row { visible: !!l.a.colorida; spacing: (l.width - 8 * 46) / 7; Repeater { model: ["#FF5252", "#FF9800", "#FFEB3B", "#4CAF50", "#26C6DA", "#448AFF", "#9C5CFF", "#FFFFFF"]; Rectangle { required property string modelData; width: 46; height: 46; radius: 23; color: modelData; border.width: l.perto(modelData) ? 4 : 0; border.color: "white"; scale: mc.pressed ? .9 : 1; MouseArea { id: mc; anchors.fill: parent; onClicked: wd.corLuz(l.ident, parent.modelData) } } } }
    Row { spacing: 10; BotaoTexto { width: (l.width - 10) / 2; texto: l.a.on ? "Apagar" : "Acender"; destaque: !l.a.on; onTocou: wd.toca(l.ident) } BotaoTexto { width: (l.width - 10) / 2; texto: "Atalho no início"; onTocou: { inicioItem.adiciona("aparelho", { aparelho: l.ident }); cx.aviso("Atalho no início") } } } }
