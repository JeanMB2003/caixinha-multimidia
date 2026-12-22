import QtQuick
// o cartao: a linha do player em cima e o volume embaixo
Item { id: p; Cartaz {}
    readonly property bool vol: w.cfg.barras === "vol" || w.cfg.barras === "dois"
    Capa { id: cp; x: 14; y: 14; width: Math.min(84, p.height - 28 - (p.vol ? 34 : 0)); height: width; raio: Math.max(8, Math.min(w.cfg.canto - 8, 18)) }
    Column { x: cp.x + cp.width + 16; width: bt.x - x - 18; y: cp.y + (cp.height - height) / 2; spacing: 2
        MusNomes { width: parent.width } MusBarras { width: parent.width; som: false } }
    MusBotoes { id: bt; tam: 44; anchors.right: parent.right; anchors.rightMargin: 16; y: cp.y + (cp.height - height) / 2 }
    MusSom { visible: p.vol; x: 18; width: p.width - 36; anchors.bottom: parent.bottom; anchors.bottomMargin: 10 } }
