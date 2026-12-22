import QtQuick
import ".."
import "Efeitos.js" as E
// miniatura que mostra um efeito de verdade (as mesmas contas da tela)
Item {
    id: v
    property string de: "ini"
    property string efeito
    property real t: 0
    readonly property var c: ({ de: de, r: de === "ini" ? { x: 402, y: 800, w: 88, h: 88 } : de === "bar" ? { x: 337, y: 1190, w: 60, h: 60 } : { x: 298, y: 860, w: 78, h: 78 }, br: { x: 8, y: 1180, w: 704, h: 80 }, gr: { x: 14, y: 560, w: 520, h: 600 } })
    readonly property var q: t > 0 ? E.quadro(efeito, t, c, 720, 1280) : Object.assign({}, E.PARADO, { go: 1 })
    readonly property var cores: ["#3949AB", "#16A37A", "#4285F4", "#0E8F7E", "#F26B1D", "#E62117", "#7C3AED", "#5F6B8A"]
    function toca() { passo.restart() }
    onDeChanged: { passo.stop(); t = 0 }
    clip: true
    SequentialAnimation { id: passo; NumberAnimation { target: v; property: "t"; from: 0; to: E.DUR[v.de][E.certo(v.de, v.efeito)]; duration: to * 1.5 } PauseAnimation { duration: 650 } NumberAnimation { target: v; property: "t"; to: 0; duration: 480 } }
    Item { width: 720; height: 1280; scale: v.width / 720; transformOrigin: Item.TopLeft
        Fundo { anchors.fill: parent }
        Item { anchors.fill: parent; opacity: v.q.ho; transform: [Scale { origin.x: v.q.hx; origin.y: v.q.hyo; xScale: v.q.hs; yScale: v.q.hs }, Translate { y: v.q.hy }]
            Rectangle { x: 60; y: 130; width: 600; height: 130; radius: 65; color: Qt.alpha(raiz.painel, .9) } Rectangle { x: 32; y: 300; width: 656; height: 330; radius: 40; color: Qt.alpha(raiz.painel, .9) }
            Repeater { model: 8; Rectangle { required property int index; width: 88; height: 88; radius: 44; color: v.cores[index]; x: 56 + index % 4 * 173; y: 660 + Math.floor(index / 4) * 140 } } }
        Rectangle { visible: v.de === "gav"; x: 14; y: 560 + v.q.gy; width: 520; height: 600; radius: 40; color: raiz.painel; opacity: v.q.go; border.width: 2; border.color: Qt.rgba(1, 1, 1, .2)
            Repeater { model: 16; Rectangle { required property int index; readonly property real px: 24 + index % 4 * 130; readonly property real py: 30 + Math.floor(index / 4) * 135; readonly property var g: v.t > 0 ? E.fuga(v.efeito, v.t, px + 14 - v.c.r.x, py + 560 - v.c.r.y) : { x: 0, y: 0, s: 1, o: 1 }
                width: 78; height: 78; radius: 39; color: v.cores[(index + 5) % 8]; x: px + g.x; y: py + g.y; scale: g.s; opacity: g.o } } }
        Rectangle { x: 8; y: 1180 + (v.t > 0 ? Math.min(110, v.t * .4) : 0); width: 704; height: 80; radius: 30; color: raiz.barraCor; Repeater { model: 5; Rectangle { required property int index; width: 60; height: 60; radius: 30; y: 10; x: 169 + index * 80; color: v.cores[index + 3] } } }
        Rectangle { visible: v.t > 0; x: v.q.f.x; y: v.q.f.y; width: v.q.f.w; height: v.q.f.h; radius: v.q.q; opacity: v.q.op; color: v.q.cm < .5 || aj.v.ef_fundo === "tema" ? raiz.painel : "#E62117" }
        Rectangle { visible: v.t > 0; x: v.q.i.x; y: v.q.i.y; width: v.q.i.w; height: width; radius: width / 2; color: "#E62117"; Icone { anchors.centerIn: parent; text: "play_arrow"; tam: parent.width * .6 } }
    }
}
