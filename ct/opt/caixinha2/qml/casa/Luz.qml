import QtQuick
import ".."
import "../pecas"
// uma luz: brilho, temperatura e cor
Column { id: l; property string ident; readonly property var a: raiz.aparelhos[ident] || ({}); spacing: 14
    property real alvo: -1; Timer { id: esp; interval: 160; onTriggered: wd.brilhoLuz(l.ident, Math.round(l.alvo * 100)) } Timer { id: solta; interval: 2500; onTriggered: l.alvo = -1 }
    Barrona { visible: !!l.a.regula; width: l.width; height: 48; icone: "light_mode"; minimo: .01; valor: l.alvo >= 0 ? l.alvo : (l.a.on ? l.a.brilho || 0 : 0) / 100; onMudou: v => { l.alvo = v; esp.start(); solta.restart() } }
    Rotulo { visible: !!l.a.quente; text: "Temperatura" }
    Rectangle { id: tp; visible: !!l.a.quente; width: l.width; height: 44; radius: 22; gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: "#FFB055" } GradientStop { position: .5; color: "#FFF3DF" } GradientStop { position: 1; color: "#BCD6FF" } }
        property real v: l.a.tom === undefined ? .5 : l.a.tom; Rectangle { x: 4 + (tp.width - 44) * tp.v; y: 4; width: 36; height: 36; radius: 18; color: "transparent"; border.width: 4; border.color: raiz.sobreRealce }
        MouseArea { anchors.fill: parent; preventStealing: true; function p(x) { tp.v = Math.max(0, Math.min(1, (x - 22) / (tp.width - 44))) } onPressed: e => p(e.x); onPositionChanged: e => p(e.x); onReleased: wd.tomLuz(l.ident, tp.v) } }
    Rotulo { visible: !!l.a.colorida; text: "Cor" }
    Row { visible: !!l.a.colorida; spacing: (l.width - 8 * 46) / 7; Repeater { model: ["#FF5252", "#FF9800", "#FFEB3B", "#4CAF50", "#26C6DA", "#448AFF", "#9C5CFF", "#FFFFFF"]; Rectangle { required property string modelData; width: 46; height: 46; radius: 23; color: modelData; scale: mc.pressed ? .9 : 1; MouseArea { id: mc; anchors.fill: parent; onClicked: wd.corLuz(l.ident, parent.modelData) } } } }
    Row { spacing: 10; BotaoTexto { width: (l.width - 10) / 2; texto: l.a.on ? "Apagar" : "Acender"; destaque: !l.a.on; onTocou: wd.toca(l.ident) } BotaoTexto { width: (l.width - 10) / 2; texto: "Atalho no início"; onTocou: { inicioItem.adiciona("aparelho", { aparelho: l.ident }); cx.aviso("Atalho no início") } } } }
