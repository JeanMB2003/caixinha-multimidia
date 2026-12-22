import QtQuick
import ".."
import "Cores.js" as C
// um link no deck. Estreito: selo em cima e nome embaixo. Largo: tudo em linha
Rectangle { id: p; property var dado: ({}); property bool apertado: false
    readonly property bool linha: width > height * 1.55
    readonly property real s: linha ? Math.min(54, height - 24) : Math.min(height - 52, width * .5, 96)
    radius: 20; color: Qt.rgba(1, 1, 1, apertado ? .2 : .10); scale: apertado ? .97 : 1; Behavior on scale { NumberAnimation { duration: 110 } }
    Selo { id: sl; dado: p.dado; tam: Math.max(26, p.s); x: p.linha ? 14 : (p.width - width) / 2; y: p.linha ? (p.height - height) / 2 : (p.height - height - 28) / 2 }
    Column { x: p.linha ? sl.x + sl.width + 14 : 8; width: p.width - x - (p.linha ? 12 : 8); y: p.linha ? (p.height - height) / 2 : sl.y + sl.height + 7
        Txt { width: parent.width; text: p.dado.nome || ""; tam: p.linha ? 16 : 14; font.weight: Font.DemiBold; horizontalAlignment: p.linha ? Text.AlignLeft : Text.AlignHCenter }
        Txt { visible: p.linha && p.height > 58; width: parent.width; text: C.site(p.dado.url); tam: 13; opacity: .7 } } }
