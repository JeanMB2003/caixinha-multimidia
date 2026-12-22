import QtQuick
import "Hora.js" as H
Item { id: p; Cartaz {}
    readonly property string hoje: raiz.dia
    readonly property var dias: { hoje; var d = new Date(), a = d.getFullYear(), m = d.getMonth(), v = (new Date(a, m, 1).getDay() + 6) % 7, n = new Date(a, m + 1, 0).getDate(), r = []; for (var i = 0; i < v; i++) r.push(0); for (i = 1; i <= n; i++) r.push(i); return r }
    readonly property int num: { hoje; return new Date().getDate() }
    readonly property real cw: (width - 28) / 7
    readonly property real ch: (height - 58) / (1 + Math.ceil(dias.length / 7))
    WTxt { x: 18; y: 14; text: { p.hoje; var m = H.MESES[new Date().getMonth()]; return m[0].toUpperCase() + m.slice(1) } t: 16; font.weight: Font.DemiBold }
    WTxt { anchors.right: parent.right; anchors.rightMargin: 18; y: 14; text: H.hm(raiz.agora, w.cfg.h24); t: 16; color: w.ac; font.weight: Font.DemiBold }
    Grid { x: 14; y: 46; columns: 7
        Repeater { model: ["S", "T", "Q", "Q", "S", "S", "D"].concat(p.dias)
            Item { required property var modelData; width: p.cw; height: p.ch; readonly property bool h: modelData === p.num
                Rectangle { visible: parent.h; anchors.centerIn: parent; width: Math.min(p.cw, p.ch) - 1; height: width; radius: width / 2; color: w.ac }
                WTxt { anchors.centerIn: parent; text: parent.modelData || ""; t: Math.min(15, p.ch * .5); color: parent.h ? w.sobreAc : typeof parent.modelData === "string" ? w.ac : w.tx; font.weight: parent.h ? Font.Bold : Font.Normal } } } } }
