import QtQuick
import "Hora.js" as H
Item { id: p
    readonly property real d: Math.min(width, height)
    Rectangle { width: p.d; height: p.d; radius: p.d / 2; anchors.centerIn: parent; color: w.corFundo; border.width: w.comContorno; border.color: w.contorno
        Repeater { model: 12; Item { required property int index; anchors.fill: parent; rotation: index * 30
            Rectangle { width: index % 3 ? p.d * .012 : p.d * .02; height: index % 3 ? p.d * .05 : p.d * .085; radius: width / 2; color: w.tx; opacity: index % 3 ? .55 : 1; anchors.horizontalCenter: parent.horizontalCenter; y: p.d * .045 } } }
        WTxt { visible: w.cfg.data; text: H.DIAS[raiz.agora.getDay()] + " " + raiz.agora.getDate(); t: p.d * .06; color: w.ac; font.weight: Font.DemiBold; anchors.horizontalCenter: parent.horizontalCenter; y: p.d * .66 }
        component Ponteiro: Item { id: q; property real ang; property real comp; property real larg; property color cor; anchors.fill: parent; rotation: ang
            Rectangle { width: q.larg; height: q.comp; radius: width / 2; color: q.cor; anchors.horizontalCenter: parent.horizontalCenter; y: q.height / 2 - q.comp + q.larg / 2 } }
        Ponteiro { ang: (raiz.agora.getHours() % 12 + raiz.agora.getMinutes() / 60) * 30; comp: p.d * .25; larg: p.d * .034; cor: w.tx }
        Ponteiro { ang: raiz.agora.getMinutes() * 6; comp: p.d * .36; larg: p.d * .024; cor: w.tx }
        Ponteiro { visible: w.cfg.segundos; ang: raiz.agora.getSeconds() * 6; comp: p.d * .4; larg: p.d * .01; cor: w.ac }
        Rectangle { width: p.d * .055; height: width; radius: width / 2; color: w.ac; anchors.centerIn: parent } } }
