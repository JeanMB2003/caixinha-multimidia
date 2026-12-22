import QtQuick
import ".."
import "Tipos.js" as T
// a linha do tempo de um dia. Tocar numa marca abre; num vazio vai para a hora; arrastar anda; rodinha ou dois dedos dao zoom
Item { id: f
    property real d0: 0              // comeco do dia
    property var evs: []             // so os tipos ligados
    property var horas: []
    property var aberto: null
    property real hora: 0
    property real ini: 0             // segundos do dia
    property real n: T.DIA
    property var visto: null         // marca embaixo do dedo ou do mouse
    signal abre(var e)
    signal vai(real t)
    readonly property real larg: width
    readonly property real pps: larg / n
    height: 78 + 24 + (n < T.DIA ? 24 : 0)
    function poe(a, m) { n = Math.max(300, Math.min(T.DIA, m)); ini = Math.max(0, Math.min(T.DIA - n, a)) }
    function zoom(m, px) { var c = ini + px / pps; m = Math.max(300, Math.min(T.DIA, m)); poe(c - px / larg * m, m) }
    function centro() { return aberto ? aberto.t - d0 : hora ? hora - d0 : d0 === T.zera(T.agora()) ? Math.min(T.DIA, T.agora() - d0) : evs.length ? evs[0].t - d0 : T.DIA / 2 }
    function passoZoom(k) { visto = null; var c = centro(); zoom(n * k, (c >= ini && c <= ini + n ? c - ini : n / 2) * pps) }      // botoes - e +
    function amplia(m) { poe(centro() - m / 2, m) }
    function mostra(t) { var s = t - d0; if (s < ini || s > ini + n) poe(s - n / 2, n) }
    function acha(px) { var m = null, md = 14; for (var e of evs) { var a = (e.t - d0 - ini) * pps, b = a + Math.max(6, ((e.f || e.t + 5) - e.t) * pps), d = px < a ? a - px : px > b ? px - b : 0; if (d < md || (d === 0 && md === 0 && m && e.t > m.t)) { md = d; m = e } } return m }
    readonly property real passo: T.passo(n, larg)
    Rectangle { id: base; width: parent.width; height: 78; radius: 14; color: Qt.rgba(1, 1, 1, .06); clip: true
        Repeater { model: f.horas; Rectangle { required property var modelData; x: (modelData[0] * 3600 - f.ini) * f.pps; width: Math.max(0, Math.min(3600, modelData[1]) * f.pps); height: 78; color: Qt.rgba(1, 1, 1, .055) } }
        Repeater { model: Math.ceil(f.n / f.passo) + 1; Rectangle { required property int index; x: ((Math.ceil(f.ini / f.passo) + index) * f.passo - f.ini) * f.pps; width: 1; height: 78; color: Qt.rgba(1, 1, 1, .11) } }
        Repeater { model: f.evs; Rectangle { required property var modelData; x: (modelData.t - f.d0 - f.ini) * f.pps; width: Math.max(f.n > 40000 ? 3 : 6, ((modelData.f || modelData.t + 5) - modelData.t) * f.pps); visible: x < f.larg && x + width > 0; y: 16; height: 46; radius: Math.min(7, width / 2); color: T.COR[modelData.k]; opacity: f.n > 40000 ? .85 : 1 } }
        // o icone aparece quando a marca fica larga
        Repeater { model: f.n <= 21600 ? f.evs.filter(e => ((e.f || e.t + 5) - e.t) * f.pps > 24 && e.t - f.d0 < f.ini + f.n && (e.f || e.t) - f.d0 > f.ini) : []; Icone { required property var modelData; x: (modelData.t - f.d0 - f.ini + ((modelData.f || modelData.t + 5) - modelData.t) / 2) * f.pps - 10; y: 29; text: modelData.icone; tam: 20; color: "#10162C" } }
        Rectangle { visible: !!f.aberto; readonly property real ex: f.aberto ? (f.aberto.t - f.d0 - f.ini) * f.pps : 0; x: ex - 4; y: 8; height: 62; radius: 9; width: f.aberto ? Math.max(6, ((f.aberto.f || f.aberto.t + 5) - f.aberto.t) * f.pps) + 8 : 0; color: "transparent"; border.width: 3; border.color: "white" }
        Rectangle { visible: f.hora > 0; x: (f.hora - f.d0 - f.ini) * f.pps - 1; width: 3; height: 78; color: "white" }
        Rectangle { visible: !f.hora && f.d0 === T.zera(T.agora()); x: (raiz.agora.getTime() / 1000 - f.d0 - f.ini) * f.pps - 1; width: 2; height: 78; color: "#FF5A52" } }
    Repeater { model: Math.ceil(f.n / f.passo) + 1; Txt { required property int index; readonly property real s: (Math.ceil(f.ini / f.passo) + index) * f.passo; readonly property real px: (s - f.ini) * f.pps; visible: px > 18 && px < f.larg - 18; x: px - width / 2; y: 82; tam: 13; opacity: .75; text: T.dois(s / 3600) + ":" + T.dois(s / 60 % 60) } }
    // o dia inteiro, com a parte que esta a vista
    Rectangle { visible: f.n < T.DIA; y: 108; width: parent.width; height: 16; radius: 8; color: Qt.rgba(1, 1, 1, .07); clip: true
        Repeater { model: f.n < T.DIA ? f.evs : []; Rectangle { required property var modelData; x: (modelData.t - f.d0) / T.DIA * f.larg; y: 4; width: 2; height: 8; color: T.COR[modelData.k]; opacity: .8 } }
        Rectangle { x: f.ini / T.DIA * f.larg; width: Math.max(12, f.n / T.DIA * f.larg); height: 16; radius: 8; color: "transparent"; border.width: 2; border.color: "white" }
        MouseArea { anchors.fill: parent; anchors.margins: -6; preventStealing: true; onPressed: e => f.poe(e.x / f.larg * T.DIA - f.n / 2, f.n); onPositionChanged: e => { if (pressed) f.poe(e.x / f.larg * T.DIA - f.n / 2, f.n) } } }
    PinchHandler { target: null; grabPermissions: PointerHandler.CanTakeOverFromAnything; property real n0; property real c0; onActiveChanged: if (active) { n0 = f.n; c0 = f.ini + centroid.position.x / f.pps; f.visto = null }
        onActiveScaleChanged: if (active) { var m = Math.max(300, Math.min(T.DIA, n0 / activeScale)); f.poe(c0 - centroid.position.x / f.larg * m, m) } }
    MouseArea { width: parent.width; height: 78; hoverEnabled: true; preventStealing: true; property real x0; property real i0; property bool andou
        onPressed: e => { x0 = e.x; i0 = f.ini; andou = false; f.visto = f.acha(e.x) }
        onPositionChanged: e => { if (!pressed) { f.visto = f.acha(e.x); return } if (!andou && Math.abs(e.x - x0) < 8) return; andou = true; f.visto = null; f.poe(i0 - (e.x - x0) / f.pps, f.n) }
        onReleased: e => { if (andou) return; var m = f.acha(e.x); f.visto = null; if (m) f.abre(m); else f.vai(f.d0 + f.ini + e.x / f.pps) }
        onExited: f.visto = null; onCanceled: f.visto = null
        onWheel: e => { f.visto = null; f.zoom(f.n * (e.angleDelta.y < 0 ? 1.3 : 1 / 1.3), e.x) } }
    // diz o que foi a marca
    Rectangle { visible: !!f.visto; z: 5; readonly property var e: f.visto || ({}); width: 112 + dt.width + 22; height: 76; radius: 16; color: "#F20B1024"; border.width: 1; border.color: Qt.rgba(1, 1, 1, .2); y: -height - 8
        x: Math.max(0, Math.min(f.larg - width, ((e.t || 0) - f.d0 - f.ini) * f.pps - width / 2))
        Mini { x: 8; y: 9; width: 104; height: 58; e: parent.e }
        Column { id: dt; x: 122; anchors.verticalCenter: parent.verticalCenter; Txt { text: parent.parent.e.nome || ""; tam: 15; font.weight: Font.DemiBold; color: T.COR[parent.parent.e.k] || "white" }
            Txt { tam: 13; opacity: .85; text: f.visto ? T.hm(f.visto.t, true) + " · " + T.dura(f.visto) : "" } Txt { tam: 13; opacity: .85; text: f.visto ? (f.visto.zona ? f.visto.zona + " · " : "") + f.visto.certeza + "% de certeza" : "" } } }
}
