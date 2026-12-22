import QtQuick
import ".."
Rectangle { id: l; property var m; property bool acoes: true; height: 62; radius: 16; color: w.leve; opacity: m.on ? 1 : .6
    readonly property var cara: { var n = m.nome.toLowerCase(), t = [[/home|assist/, "home", "#1F9D63"], [/frig|cam/, "videocam", "#5B4BC4"], [/ia|ollama|llm/, "memory", "#C2417C"], [/npm|proxy|dns|rede/, "hub", "#1F9D63"], [/caixinha|media|multim/, "speaker", "#7A4FC0"], [/nas|disco|file|nuvem|cloud/, "folder", "#2F6FE4"]]; for (var x of t) if (x[0].test(n)) return x; return [0, "dns", "#5D6B7A"] }
    Rectangle { id: b; x: 11; width: 38; height: 38; radius: 19; color: l.cara[2]; anchors.verticalCenter: parent.verticalCenter; Icone { text: l.cara[1]; tam: 20; anchors.centerIn: parent } }
    Row { x: 60; y: 9; spacing: 7; WTxt { width: Math.min(implicitWidth, l.width - 60 - 40 - (l.acoes ? 110 : 10)); text: l.m.nome; t: 15; font.weight: Font.DemiBold }
        Rectangle { width: 28; height: 18; radius: 6; color: w.leve; y: 2; Txt { anchors.centerIn: parent; text: l.m.selo; tam: 11; color: w.tx } } }
    WTxt { x: 60; y: 33; text: l.m.on ? "CPU " + l.m.cpu + "%" : "Desligado"; t: 12; opacity: .8 }
    Rectangle { visible: l.m.on; x: 134; y: 39; height: 7; radius: 4; color: Qt.alpha(w.tx, .18); width: l.width - x - (l.acoes ? 214 : 14); Rectangle { height: 7; radius: 4; color: "#E8961E"; width: Math.max(4, parent.width * Math.min(100, l.m.v) / 100) } }
    WTxt { visible: l.m.on && l.acoes; text: l.m.mem; t: 12; anchors.right: parent.right; anchors.rightMargin: 114; y: 33 }
    Row { visible: l.acoes && !l.m.eu; anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter; spacing: 6
        WBotao { visible: l.m.on; icone: "refresh"; tam: 44; onTocou: raiz.pergunta("Reiniciar " + l.m.nome + "?", "O que depende dele para até ele voltar.", "Reiniciar", () => wd.maquina(l.m.tipo, l.m.id, "reboot")) }
        WBotao { icone: "power_settings_new"; tam: 44; tinta: l.m.on ? "#FFA79C" : w.tx; onTocou: l.m.on ? raiz.pergunta("Desligar " + l.m.nome + "?", "O que depende dele para até você ligar de novo.", "Desligar", () => wd.maquina(l.m.tipo, l.m.id, "shutdown")) : wd.maquina(l.m.tipo, l.m.id, "start") } } }
