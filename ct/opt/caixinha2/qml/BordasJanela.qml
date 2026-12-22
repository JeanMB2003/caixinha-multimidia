import QtQuick
// app solto: puxar qualquer borda ou canto muda o tamanho; o lado oposto fica parado
Item { id: b
    property var j                          // a janela (Janela.qml)
    readonly property int minW: 340
    readonly property int minH: 300
    readonly property int fora: 14          // a pega fica quase toda do lado de fora, para nao roubar toques do app
    readonly property int dentro: 6
    anchors.fill: parent
    // canto de baixo: o risquinho que mostra que da para puxar
    Canvas { width: 16; height: 16; x: b.width - 20; y: b.height - 20; onPaint: { var c = getContext("2d"); c.reset(); c.lineWidth = 3; c.lineCap = "round"; c.strokeStyle = "rgba(255,255,255,.85)"; c.moveTo(14, 3); c.lineTo(14, 8); c.arc(8, 8, 6, 0, Math.PI / 2); c.lineTo(3, 14); c.stroke() } }
    Repeater { model: [[0, -1], [0, 1], [-1, 0], [1, 0], [-1, -1], [1, -1], [-1, 1], [1, 1]]      // [lado, altura]: -1 esquerda/cima, 1 direita/baixo. Os cantos por ultimo: ganham das bordas
        MouseArea { id: m; required property var modelData; readonly property int h: modelData[0]; readonly property int v: modelData[1]; readonly property bool canto: h !== 0 && v !== 0
            readonly property int esp: b.fora + (canto ? (v > 0 ? 24 : 10) : b.dentro)
            property point a; property var g0: ({})
            width: h ? esp : b.width; height: v ? esp : b.height
            x: h < 0 ? -b.fora : h > 0 ? b.width + b.fora - width : 0; y: v < 0 ? -b.fora : v > 0 ? b.height + b.fora - height : 0
            preventStealing: true; hoverEnabled: true
            onPressed: e => { raiz.traz(b.j.uid); a = mapToItem(raiz, e.x, e.y); var g = b.j.g; g0 = { x: g.x, y: g.y, w: g.w, h: g.h }; b.j.mexeTam = true }
            onPositionChanged: e => { if (!pressed) return; if (raiz.flutU === b.j.uid) raiz.flutU = 0; var q = mapToItem(raiz, e.x, e.y), dx = q.x - a.x, dy = q.y - a.y, n = { max: null }, par = z => Math.round(z / 2) * 2
                if (h > 0) n.w = Math.max(b.minW, Math.min(raiz.width - Math.max(0, g0.x), g0.w + dx))
                if (v > 0) n.h = Math.max(b.minH, Math.min(raiz.height - 84 - g0.y, g0.h + dy))
                if (h < 0) { n.x = par(Math.max(Math.min(0, g0.x), Math.min(g0.x + g0.w - b.minW, g0.x + dx))); n.w = g0.x + g0.w - n.x }
                if (v < 0) { n.y = par(Math.max(0, Math.min(g0.y + g0.h - b.minH, g0.y + dy))); n.h = g0.y + g0.h - n.y }
                raiz.mexeSolta(b.j.uid, n) }
            onReleased: b.j.mexeTam = false; onCanceled: b.j.mexeTam = false
            Rectangle { visible: !m.canto; opacity: m.pressed ? 1 : m.containsMouse ? .5 : 0; Behavior on opacity { NumberAnimation { duration: 120 } } color: raiz.realce; radius: 2
                width: m.h ? 4 : Math.min(90, m.width / 3); height: m.v ? 4 : Math.min(90, m.height / 3); x: m.h < 0 ? b.fora - 2 : m.h > 0 ? b.dentro - 2 : (m.width - width) / 2; y: m.v < 0 ? b.fora - 2 : m.v > 0 ? b.dentro - 2 : (m.height - height) / 2 } } }
}
