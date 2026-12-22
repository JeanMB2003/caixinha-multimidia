import QtQuick
import "Hora.js" as H
Item { id: p; readonly property real d: Math.min(width, height)
    Rectangle { width: p.d; height: p.d; radius: p.d / 2; anchors.centerIn: parent; color: w.corFundo
        Anel { anchors.fill: parent; anchors.margins: 4; esp: p.d * .05; v: raiz.agora.getSeconds() / .6 }
        Column { anchors.centerIn: parent
            WTxt { anchors.horizontalCenter: parent.horizontalCenter; text: H.hm(raiz.agora, w.cfg.h24); t: p.d * .26; font.weight: Font.DemiBold }
            WTxt { visible: w.cfg.data || w.cfg.segundos; anchors.horizontalCenter: parent.horizontalCenter; text: w.cfg.segundos ? raiz.agora.getSeconds() + " s" : H.DIAS[raiz.agora.getDay()] + " " + raiz.agora.getDate(); t: p.d * .09; color: w.ac } } } }
