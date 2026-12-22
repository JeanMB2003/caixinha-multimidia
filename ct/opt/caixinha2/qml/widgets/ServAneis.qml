import QtQuick
Item { id: p; Cartaz {} Le { de: "uso"; cada: 4000 }
    readonly property var l: wd.uso.itens
    readonly property real d: Math.min((width - 40) / 3.4, height * (det ? .58 : .8))
    readonly property bool det: height > 150 && !w.nu
    WTxt { visible: !p.l.length; anchors.centerIn: parent; text: "Conectando ao servidor…"; t: 15; opacity: .7 }
    Row { anchors.centerIn: parent; spacing: (p.width - p.d * p.l.length) / (p.l.length + 1)
        Repeater { model: p.l.length; Column { id: c; required property int index; readonly property var q: p.l[index]; spacing: 2; width: p.d
            Item { width: p.d; height: p.d; Anel { anchors.fill: parent; cor: c.q.cor; v: c.q.v; Behavior on v { NumberAnimation { duration: 500; easing.type: Easing.OutCubic } } }
                Column { anchors.centerIn: parent; WTxt { anchors.horizontalCenter: parent.horizontalCenter; text: c.q.v + "%"; t: p.d * .21; font.weight: Font.Bold } WTxt { anchors.horizontalCenter: parent.horizontalCenter; text: c.q.n; t: p.d * .12 } } }
            Item { width: 1; height: 4; visible: p.det }
            WTxt { visible: p.det; width: p.d + 24; x: -12; horizontalAlignment: Text.AlignHCenter; text: c.q.a; t: 13; font.weight: Font.DemiBold }
            WTxt { visible: p.det; width: p.d + 24; x: -12; horizontalAlignment: Text.AlignHCenter; text: c.q.b; t: 12; opacity: .75 } } } } }
