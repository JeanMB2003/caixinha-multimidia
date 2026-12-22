import QtQuick
import ".."
import "../widgets" as W
import "Tipos.js" as T
// janelinha da camera, por cima de qualquer app. Arrasta para onde quiser; tocar mostra ou esconde os controles
Item { id: s; property string cam; property string nota; property string icone; property bool mudo: true; property bool controles: true
    readonly property var dela: cx.cameras.find(c => c.id === cam) || ({})
    readonly property bool ptz: !!(gr.cap[cam] || {}).ptz
    readonly property bool aberta: !!cam
    readonly property var lugar: aj.v.pip_lugar
    property real px: 0; property real py: 0
    readonly property real teto: raiz.pe - height - 8
    width: ({ p: 340, m: 440, g: 580 })[aj.v.pip_tam] || 440; height: width * 9 / 16
    x: Math.max(8, Math.min(raiz.width - width - 8, px)); y: Math.max(8, Math.min(teto, py))
    Behavior on y { enabled: !mv.andou; NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
    visible: opacity > 0 && !descansa.aberto; opacity: aberta && !(raiz.visivel("cameras") && raiz.camera === cx.cameras.findIndex(c => c.id === cam)) ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 160 } }
    function abre(c) { if (!c) return; if (lugar && lugar.length === 2) { px = lugar[0]; py = lugar[1] } else { px = 9999; py = 9999 } nota = ""; cam = c; controles = true; some.restart() }
    function fecha() { if (gr.ouvindo === cam) gr.ouve(""); mudo = true; cam = "" }
    function diz(t, ic) { nota = t; icone = ic || "visibility"; limpa.restart() }
    Timer { id: limpa; interval: 20000; onTriggered: s.nota = "" }
    Timer { id: some; interval: 5000; onTriggered: s.controles = false }
    Connections { target: gr; function onSomMudou() { if (gr.ouvindo !== s.cam) s.mudo = true } }
    W.Recorte { anchors.fill: parent; raio: 20; Rectangle { anchors.fill: parent; color: "#14171F" } Video { anchors.fill: parent; cam: s.cam; visible: s.aberta } }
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
        Setas { visible: s.ptz; cam: s.cam; tam: Math.min(106, s.height - 116 + 10); anchors.right: parent.right; anchors.rightMargin: 12; anchors.bottom: parent.bottom; anchors.bottomMargin: 60 } }
    Connections { target: gr; function onPede(n, v) {
        if (n === "pip") { if (v === "-") s.fecha(); else s.abre(v || (cx.cameras[raiz.camera] || {}).id) }
        else if (n === "camera") { if (v) raiz.abreCamera(v); else raiz.mostra("cameras", "cheia") }
        else if (n === "foto") gr.foto(v || s.cam || (cx.cameras[raiz.camera] || {}).id, 0)
        else if (n === "grava") { var c = v || s.cam || (cx.cameras[raiz.camera] || {}).id; if ((gr.cap[c] || {}).grava) gr.grava(c); else cx.aviso("Essa câmera não grava") }
        else if (!raiz.uidDe("cameras")) { raiz.mostra("cameras", "cheia"); de.n = n; de.v = v; de.start() } } }
    Timer { id: de; property string n; property string v; interval: 1200; onTriggered: gr.pede(n, v) }      // a pagina ainda nao existia: espera ela nascer
}
