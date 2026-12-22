import QtQuick
// em linha: capa, nome com o tempo embaixo dele, e os botoes do lado
Item { id: p
    readonly property bool junto: w.nu
    Rectangle { anchors.fill: parent; radius: Math.min(w.cfg.canto + 2, height / 2); color: w.corFundo; border.width: w.semFundo ? 0 : 1; border.color: w.risco }
    Capa { id: cp; x: 12; width: Math.min(88, p.height - 22); height: width; raio: Math.max(8, Math.min(w.cfg.canto - 8, 18)); anchors.verticalCenter: parent.verticalCenter }
    Column { id: meio; x: cp.x + cp.width + 16; width: bt.x - x - 18; anchors.verticalCenter: parent.verticalCenter; spacing: 2
        MusNomes { width: parent.width; t: 17 }
        MusBarras { width: parent.width; visible: p.height >= 84 } }
    MusBotoes { id: bt; lupa: p.width >= 440; tam: p.width < 440 ? 38 : 42; anchors.right: parent.right; anchors.rightMargin: 16; anchors.verticalCenter: parent.verticalCenter } }
