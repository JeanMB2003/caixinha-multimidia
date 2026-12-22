import QtQuick
import "Hora.js" as H
Item { id: p; Cartaz {} readonly property real d: Math.min(width, height)
    Column { anchors.centerIn: parent; spacing: -p.d * .05
        WTxt { anchors.horizontalCenter: parent.horizontalCenter; text: H.DIAS[raiz.agora.getDay()].toUpperCase(); t: p.d * .12; color: w.ac; font.weight: Font.DemiBold }
        WTxt { anchors.horizontalCenter: parent.horizontalCenter; text: raiz.agora.getDate(); t: p.d * .42; font.weight: Font.DemiBold } } }
