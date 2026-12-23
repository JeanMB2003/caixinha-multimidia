import QtQuick
import ".."
import "../widgets" as W
import "Tipos.js" as T
// janelinha da camera, por cima de qualquer app. Arrasta para onde quiser, puxar a borda muda o tamanho; tocar mostra ou esconde os controles
Item { id: s; property string cam; property string nota; property string icone; property bool mudo: true; property bool controles: true
    readonly property var dela: cx.cameras.find(c => c.id === viva) || ({})
    readonly property bool ptz: !!(gr.cap[viva] || {}).ptz
    readonly property bool aberta: !!cam
    property string viva                    // a camera a vista: continua passando enquanto a janelinha se fecha
    onCamChanged: if (cam) viva = cam
    readonly property var lugar: aj.v.pip_lugar
    property real px: 0; property real py: 0
    readonly property real teto: raiz.pe - height - 8
    // largura escolhida puxando a borda; a altura acompanha o formato da camera
    readonly property real maior: Math.min(raiz.width - 16, (raiz.height - 100) * 16 / 9)
    readonly property real guardada: aj.v.pip_larg || ({ p: 340, m: 440, g: 580 })[aj.v.pip_tam] || 440
    property real larg: guardada; property bool estica: false
    onGuardadaChanged: if (!estica) larg = guardada
    width: Math.max(240, Math.min(maior, larg)); height: width * 9 / 16
    x: Math.max(8, Math.min(raiz.width - width - 8, px)); y: Math.max(8, Math.min(teto, py))
    Behavior on y { enabled: !mv.andou && !s.estica && s.k === 1; NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
    readonly property bool mostra: aberta && !(raiz.visivel("cameras") && raiz.camera === cx.cameras.findIndex(c => c.id === cam))
    property real k: mostra ? 1 : 0; Behavior on k { NumberAnimation { duration: s.mostra ? 280 : 210; easing.type: s.mostra ? Easing.OutCubic : Easing.InCubic } }
    onKChanged: if (k === 0 && !cam) viva = ""
    visible: k > 0 && !descansa.aberto; opacity: Math.min(1, k * 1.6); scale: .72 + .28 * k
    function abre(c) { if (!c) return; if (lugar && lugar.length === 2) { px = lugar[0]; py = lugar[1] } else { px = 9999; py = 9999 } nota = ""; cam = c; controles = true; some.restart() }
    function fecha() { if (gr.ouvindo === cam) gr.ouve(""); mudo = true; cam = "" }
    function diz(t, ic) { nota = t; icone = ic || "visibility"; limpa.restart() }
    Timer { id: limpa; interval: 20000; onTriggered: s.nota = "" }
    Timer { id: some; interval: 5000; onTriggered: s.controles = false }
    Connections { target: gr; function onSomMudou() { if (gr.ouvindo !== s.cam) s.mudo = true } }
    W.Recorte { anchors.fill: parent; raio: 20; Rectangle { anchors.fill: parent; color: "#14171F" } Video { anchors.fill: parent; cam: s.viva; visible: s.k > 0 } }
    Rectangle { anchors.fill: parent; radius: 20; color: "transparent"; border.width: s.nota ? 3 : 1; border.color: s.nota ? raiz.realce : Qt.rgba(1, 1, 1, .28) }
    MouseArea { id: mv; anchors.fill: parent; preventStealing: true; property point a; property real x0; property real y0; property bool andou: false; onWheel: {}
        onPressed: e => { a = mapToItem(raiz, e.x, e.y); x0 = s.x; y0 = s.y; andou = false }
        onPositionChanged: e => { var q = mapToItem(raiz, e.x, e.y); if (!andou && Math.abs(q.x - a.x) + Math.abs(q.y - a.y) < 10) return; andou = true; s.px = x0 + q.x - a.x; s.py = y0 + q.y - a.y }
        onReleased: if (andou) { s.px = s.x; s.py = s.y; andou = false; aj.muda("pip_lugar", [Math.round(s.x), Math.round(s.y)]) } else { s.controles = !s.controles; if (s.controles) some.restart() } }
    Rectangle { visible: s.controles || !!s.nota; x: 12; y: 12; height: 30; radius: 15; color: "#D90B1024"; width: rn.width + 22
        Row { id: rn; anchors.centerIn: parent; spacing: 7; Icone { visible: !!s.nota; text: s.icone; tam: 18; color: raiz.realce; anchors.verticalCenter: parent.verticalCenter } Rectangle { visible: !s.nota; width: 8; height: 8; radius: 4; color: "#FF5A52"; anchors.verticalCenter: parent.verticalCenter } Txt { tam: 13; font.weight: Font.DemiBold; text: s.nota || s.dela.nome || "" } } }
    Item { anchors.fill: parent; opacity: s.controles ? 1 : 0; visible: opacity > 0; Behavior on opacity { NumberAnimation { duration: 150 } }
        HoverHandler { onHoveredChanged: if (hovered) some.stop(); else some.restart() }
        Bot { icone: "close"; tam: 42; anchors.right: parent.right; anchors.rightMargin: 12; y: 12; onTocou: s.fecha() }
        Row { x: 12; anchors.bottom: parent.bottom; anchors.bottomMargin: 12; spacing: 8; Bot { tam: 42; icone: s.mudo ? "volume_off" : "volume_up"; destaque: !s.mudo; onTocou: { some.restart(); s.mudo = !s.mudo; gr.ouve(s.mudo ? "" : s.cam) } } Bot { tam: 42; icone: "photo_camera"; onTocou: { some.restart(); gr.foto(s.cam, 0) } } }
        Bot { icone: "open_in_full"; tam: 42; anchors.right: parent.right; anchors.rightMargin: 12; anchors.bottom: parent.bottom; anchors.bottomMargin: 12; onTocou: { var c = s.cam; s.fecha(); raiz.abreCamera(c) } }
        Setas { visible: s.ptz; cam: s.viva; tam: Math.min(106, s.height - 116 + 10); anchors.right: parent.right; anchors.rightMargin: 12; anchors.bottom: parent.bottom; anchors.bottomMargin: 60 } }
    // bordas e cantos: puxar estica, sempre no formato da camera; o lado oposto fica parado
    Repeater { model: [[0, -1], [0, 1], [-1, 0], [1, 0], [-1, -1], [1, -1], [-1, 1], [1, 1]]
        MouseArea { id: m; required property var modelData; readonly property int h: modelData[0]; readonly property int v: modelData[1]; readonly property int esp: h && v ? 34 : 20; property point a; property var g0: ({})
            width: h ? esp : s.width; height: v ? esp : s.height; x: h < 0 ? -12 : h > 0 ? s.width + 12 - width : 0; y: v < 0 ? -12 : v > 0 ? s.height + 12 - height : 0
            preventStealing: true; hoverEnabled: true; cursorShape: Qt.ArrowCursor
            onPressed: e => { a = mapToItem(raiz, e.x, e.y); g0 = { x: s.x, y: s.y, w: s.width, h: s.height }; s.estica = true }
            onPositionChanged: e => { if (!pressed) return; var q = mapToItem(raiz, e.x, e.y), dx = (q.x - a.x) * h, dy = (q.y - a.y) * v * 16 / 9
                var w = Math.max(240, Math.min(s.maior, g0.w + (h && v ? (Math.abs(dx) > Math.abs(dy) ? dx : dy) : h ? dx : dy)))
                if (h < 0) w = Math.min(w, g0.x + g0.w - 8); else if (h > 0) w = Math.min(w, raiz.width - 8 - g0.x)
                if (v < 0) w = Math.min(w, (g0.y + g0.h - 8) * 16 / 9); else if (v > 0) w = Math.min(w, (raiz.pe - 8 - g0.y) * 16 / 9)
                w = Math.round(w / 2) * 2; s.larg = w; s.px = h < 0 ? g0.x + g0.w - w : g0.x; s.py = v < 0 ? g0.y + g0.h - w * 9 / 16 : g0.y }
            function fim() { s.estica = false; s.px = s.x; s.py = s.y; aj.muda("pip_larg", Math.round(s.width)); aj.muda("pip_lugar", [Math.round(s.x), Math.round(s.y)]) }
            onReleased: fim(); onCanceled: fim()
            Rectangle { visible: !(m.h && m.v); opacity: m.pressed ? 1 : m.containsMouse ? .6 : 0; Behavior on opacity { NumberAnimation { duration: 120 } } color: raiz.realce; radius: 2
                width: m.h ? 4 : 70; height: m.v ? 4 : 70; x: m.h < 0 ? 12 : m.h > 0 ? m.width - 16 : (m.width - width) / 2; y: m.v < 0 ? 12 : m.v > 0 ? m.height - 16 : (m.height - height) / 2 } } }
    Connections { target: gr; function onPede(n, v) {
        if (n === "pip") { if (v === "-") s.fecha(); else s.abre(v || (cx.cameras[raiz.camera] || {}).id) }
        else if (n === "camera") { if (v) raiz.abreCamera(v); else raiz.mostra("cameras", "cheia") }
        else if (n === "foto") gr.foto(v || s.cam || (cx.cameras[raiz.camera] || {}).id, 0)
        else if (n === "grava") { var c = v || s.cam || (cx.cameras[raiz.camera] || {}).id; if ((gr.cap[c] || {}).grava) gr.grava(c); else cx.aviso("Essa câmera não grava") }
        else if (!raiz.uidDe("cameras")) { raiz.mostra("cameras", "cheia"); de.n = n; de.v = v; de.start() } } }
    Timer { id: de; property string n; property string v; interval: 1200; onTriggered: gr.pede(n, v) }      // a pagina ainda nao existia: espera ela nascer
}
