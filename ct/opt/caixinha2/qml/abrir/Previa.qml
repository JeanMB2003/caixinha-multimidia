import QtQuick
import ".."
import "Efeitos.js" as E
// miniatura que mostra um efeito de verdade (as mesmas contas da tela)
Item {
    id: v
    property string de: "ini"
    property string efeito
    property real t: 0
    readonly property real pw: raiz.paisagem ? Math.round(720 * raiz.width / raiz.height) : 720; readonly property real ph: raiz.paisagem ? 720 : Math.round(720 * raiz.height / raiz.width)      // na proporcao do monitor onde se esta escolhendo
    readonly property real bx: (pw - 60) / 2 - 160
    readonly property var c: ({ de: de, r: de === "ini" ? { x: pw / 2 + 42, y: ph * .625, w: 88, h: 88 } : de === "bar" ? { x: bx + 160, y: ph - 90, w: 60, h: 60 } : { x: 298, y: ph - 420, w: 78, h: 78 }, br: E.pedacoBarra(pw, ph, pw / 2), gr: { x: 14, y: ph - 720 + 20, w: 520, h: 600 } })
    readonly property var q: t > 0 ? E.quadro(efeito, t, c, pw, ph) : Object.assign({}, E.PARADO, { go: 1 })
    readonly property var cores: ["#3949AB", "#16A37A", "#4285F4", "#0E8F7E", "#F26B1D", "#E62117", "#7C3AED", "#5F6B8A"]
    function toca() { passo.restart() }
    onDeChanged: { passo.stop(); t = 0 }
    clip: true
    SequentialAnimation { id: passo; NumberAnimation { target: v; property: "t"; from: 0; to: E.DUR[v.de][E.certo(v.de, v.efeito)]; duration: to * 1.5 } PauseAnimation { duration: 650 } NumberAnimation { target: v; property: "t"; to: 0; duration: 480 } }
    Item { width: v.pw; height: v.ph; scale: v.width / v.pw; transformOrigin: Item.TopLeft
        Fundo { anchors.fill: parent }
        Item { anchors.fill: parent; opacity: v.q.ho; transform: [Scale { origin.x: v.q.hx; origin.y: v.q.hyo; xScale: v.q.hs; yScale: v.q.hs }, Translate { y: v.q.hy }]
            Rectangle { x: 32; y: 60; width: 316; height: raiz.paisagem ? 200 : 330; radius: 40; color: Qt.alpha(raiz.painel, .9) } Rectangle { x: 372; y: 60; width: 316; height: raiz.paisagem ? 200 : 330; radius: 40; color: Qt.alpha(raiz.painel, .9) }
            Repeater { model: 8; Rectangle { required property int index; width: 88; height: 88; radius: 44; color: v.cores[index]; x: v.pw / 2 - 304 + index % 4 * 173; y: v.ph * .625 - 140 + Math.floor(index / 4) * 140 } } }
        Rectangle { visible: v.de === "gav"; x: 14; y: v.ph - 700 + v.q.gy; width: 520; height: 600; radius: 40; color: raiz.painel; opacity: v.q.go; border.width: 2; border.color: Qt.rgba(1, 1, 1, .2)
            Repeater { model: 16; Rectangle { required property int index; readonly property real px: 24 + index % 4 * 130; readonly property real py: 30 + Math.floor(index / 4) * 135; readonly property var g: v.t > 0 ? E.fuga(v.efeito, v.t, px + 14 - v.c.r.x, py + v.ph - 700 - v.c.r.y) : { x: 0, y: 0, s: 1, o: 1 }
                width: 78; height: 78; radius: 39; color: v.cores[(index + 5) % 8]; x: px + g.x; y: py + g.y; scale: g.s; opacity: g.o } } }
        Rectangle { x: 8; y: v.ph - 100 + (v.t > 0 ? Math.min(110, v.t * .4) : 0); width: v.pw - 16; height: 80; radius: 30; color: raiz.barraCor; Repeater { model: 5; Rectangle { required property int index; width: 60; height: 60; radius: 30; y: 10; x: v.bx - 8 + index * 80; color: v.cores[index + 3] } } }
        Rectangle { visible: v.t > 0; x: v.q.f.x; y: v.q.f.y; width: v.q.f.w; height: v.q.f.h; radius: v.q.q; opacity: v.q.op; color: v.q.cm < .5 || aj.v.ef_fundo === "tema" ? raiz.painel : "#E62117" }
        Rectangle { visible: v.t > 0; x: v.q.i.x; y: v.q.i.y; width: v.q.i.w; height: width; radius: width / 2; color: "#E62117"; Icone { anchors.centerIn: parent; text: "play_arrow"; tam: parent.width * .6 } }
    }
}
