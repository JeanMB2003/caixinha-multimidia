import QtQuick
// um medidor so. Quadrado: tudo dentro do anel. Largo: anel de um lado e os numeros grandes do outro
Item { id: p; Cartaz {} Le { de: "uso"; cada: 4000 }
    readonly property var q: wd.uso.itens.find(i => i.n === w.cfg.qual) || ({ n: w.cfg.qual, v: 0, cor: w.ac, a: "", b: "" })
    readonly property bool largo: width > height * 1.55
    readonly property real folga: w.nu ? 8 : 28
    readonly property real d: Math.min(height - folga, largo ? width * .42 : width - folga)
    readonly property real x0: largo ? Math.max(folga / 2, (width - d - 14 - Math.min(width - d - 14 - folga, tx.implicitWidth)) / 2) : (width - d) / 2
    Anel { width: p.d; height: p.d; x: p.x0; anchors.verticalCenter: parent.verticalCenter; cor: p.q.cor; v: p.q.v; Behavior on v { NumberAnimation { duration: 500 } } }
    Column { x: p.x0 + (p.d - width) / 2; anchors.verticalCenter: parent.verticalCenter
        WTxt { anchors.horizontalCenter: parent.horizontalCenter; text: p.q.v + "%"; t: p.d * .25; font.weight: Font.Bold }
        WTxt { visible: !p.largo; anchors.horizontalCenter: parent.horizontalCenter; text: p.q.n; t: Math.max(11, p.d * .13) } }
    Column { id: tx; visible: p.largo; x: p.x0 + p.d + 14; width: p.width - x - p.folga / 2; anchors.verticalCenter: parent.verticalCenter
        WTxt { width: Math.min(implicitWidth, parent.width); text: p.q.n; t: Math.max(14, p.d * .2); font.weight: Font.Bold }
        WTxt { width: Math.min(implicitWidth, parent.width); text: p.q.a || ""; t: Math.max(12, p.d * .13); font.weight: Font.DemiBold; visible: text !== "" }
        WTxt { width: Math.min(implicitWidth, parent.width); text: p.q.b || ""; t: Math.max(11, p.d * .12); opacity: .75; visible: text !== "" } } }
