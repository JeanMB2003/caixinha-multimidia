import QtQuick
import "monitores/monitores.js" as Mon
// app solto: puxar qualquer borda ou canto muda o tamanho; o lado oposto fica parado
Item { id: b
    property var j                          // a janela (Janela.qml)
    property Item chao: null                // no segundo monitor: o desenho dele
    readonly property int minW: j ? j.minW : 330
    readonly property int minH: j ? j.minH : 300
    readonly property int fora: 14          // a pega fica quase toda do lado de fora, para nao roubar toques do app
    readonly property int dentro: 6
    anchors.fill: parent; visible: !(j && (j.tela || (j.g && j.g.max)))      // aumentada nao tem borda: o alto da tela puxa o titulo, e solta a janela do cheio
    // canto de baixo: o risquinho que mostra que da para puxar
    Canvas { readonly property int canto: (b.chao || raiz).canto; onCantoChanged: requestPaint(); width: 16; height: 16; x: b.width - 20; y: b.height - 20; onPaint: { var c = getContext("2d"); c.reset(); c.lineWidth = 3; c.lineCap = "round"; c.strokeStyle = "rgba(255,255,255,.85)"; c.moveTo(14, 3); if (canto) { c.lineTo(14, 8); c.arc(8, 8, 6, 0, Math.PI / 2) } else c.lineTo(14, 14); c.lineTo(3, 14); c.stroke() } }
    Repeater { model: [[0, -1], [0, 1], [-1, 0], [1, 0], [-1, -1], [1, -1], [-1, 1], [1, 1]]      // [lado, altura]: -1 esquerda/cima, 1 direita/baixo. Os cantos por ultimo: ganham das bordas
        MouseArea { id: m; required property var modelData; readonly property int h: modelData[0]; readonly property int v: modelData[1]; readonly property bool canto: h !== 0 && v !== 0
            readonly property int esp: b.fora + (canto ? (v > 0 ? 24 : 10) : b.dentro)
            property point a; property var g0: ({}); property var onde: []; property var falta: null      // a conta so uma vez por quadro: o mouse avisa bem mais vezes que isso
            function aplica() { if (!falta) return; var f = falta; falta = null; raiz.mexeSolta(b.j.uid, Object.assign({ max: null }, Mon.puxa(onde, g0, h, v, f.x, f.y, b.minW, b.minH))) }
            FrameAnimation { running: m.pressed; onTriggered: m.aplica() }
            width: h ? esp : b.width; height: v ? esp : b.height
            x: h < 0 ? -b.fora : h > 0 ? b.width + b.fora - width : 0; y: v < 0 ? -b.fora : v > 0 ? b.height + b.fora - height : 0
            visible: true; preventStealing: true; hoverEnabled: true      // no alto do monitor nao ha o que puxar, e o app vai ate la
            onPressed: e => { raiz.traz(b.j.uid); a = raiz.ponto(m, e.x, e.y, b.chao); var g = b.j.g; g0 = { x: g.x, y: g.y, w: g.w, h: g.h }; b.j.mexeTam = true; onde = raiz.monsDe(b.j.uid) }
            onPositionChanged: e => { if (!pressed) return; if (raiz.flutU === b.j.uid) raiz.flutU = 0; var q = raiz.ponto(m, e.x, e.y, b.chao), p = Qt.point(q.x - a.x, q.y - a.y); falta = p }
            onReleased: { aplica(); b.j.mexeTam = false; raiz.inteira(b.j.uid) } onCanceled: b.j.mexeTam = false
            Rectangle { visible: !m.canto; opacity: m.pressed ? 1 : m.containsMouse ? .5 : 0; Behavior on opacity { NumberAnimation { duration: 120 } } color: raiz.realce; radius: 2
                width: m.h ? 4 : Math.min(90, m.width / 3); height: m.v ? 4 : Math.min(90, m.height / 3); x: m.h < 0 ? b.fora - 2 : m.h > 0 ? b.dentro - 2 : (m.width - width) / 2; y: m.v < 0 ? b.fora - 2 : m.v > 0 ? b.dentro - 2 : (m.height - height) / 2 } } }
}
