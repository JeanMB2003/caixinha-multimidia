import QtQuick
import "Hora.js" as H
Item { id: p; Cartaz {}
    readonly property real t: Math.min(height * (w.cfg.data ? .40 : .46), width * .62)
    Column { anchors.centerIn: parent; spacing: -p.t * .38
        WTxt { anchors.horizontalCenter: parent.horizontalCenter; text: H.dois(+H.hora(raiz.agora, w.cfg.h24)); t: p.t; font.weight: Font.Bold }
        WTxt { anchors.horizontalCenter: parent.horizontalCenter; text: H.dois(raiz.agora.getMinutes()); t: p.t; font.weight: Font.Bold; color: w.ac }
        Item { width: 1; height: p.t * .62 }
        WTxt { visible: w.cfg.data; anchors.horizontalCenter: parent.horizontalCenter; text: H.curta(raiz.agora); t: Math.min(17, p.height * .06) } } }
