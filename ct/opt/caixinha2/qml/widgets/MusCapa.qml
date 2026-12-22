import QtQuick
Item { id: p; Cartaz {}
    readonly property real pe: 128 + ba.height
    Capa { x: 12; y: 12; width: p.width - 24; height: Math.max(20, p.height - p.pe - 12); raio: Math.max(6, w.cfg.canto - 10) }
    MusNomes { x: 16; width: p.width - 32; y: p.height - p.pe + 10; al: Text.AlignHCenter }
    MusBarras { id: ba; x: 18; width: p.width - 36; y: p.height - 72 - height }
    MusBotoes { tam: p.width < 260 ? 38 : 48; anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 16 } }
