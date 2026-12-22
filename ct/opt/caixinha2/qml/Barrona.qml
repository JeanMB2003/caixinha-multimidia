import QtQuick
// barra grossa de volume, brilho e luz: toque em qualquer ponto ou arraste
Item {
    id: d
    property real valor: 0           // 0 a 1
    property string icone
    property string texto: Math.round(valor * 100) + "%"
    property real raio: height / 2
    property real minimo: 0
    readonly property bool mexendo: m.pressed
    signal mudou(real v)
    signal tocouIcone()
    height: 38
    Rectangle { anchors.fill: parent; radius: d.raio; color: Qt.rgba(1, 1, 1, .12); clip: true
        Rectangle { height: parent.height; radius: d.raio; color: raiz.realce; width: Math.max(d.height, parent.width * d.valor); Behavior on width { enabled: !m.pressed; NumberAnimation { duration: 140; easing.type: Easing.OutCubic } } } }
    Icone { x: d.height * .3; anchors.verticalCenter: parent.verticalCenter; text: d.icone; tam: 20; color: raiz.sobreRealce }
    Txt { anchors.right: parent.right; anchors.rightMargin: 16; anchors.verticalCenter: parent.verticalCenter; tam: 14; font.weight: Font.DemiBold; text: d.texto; color: d.valor > .9 ? raiz.sobreRealce : "white" }
    MouseArea { id: m; anchors.fill: parent; preventStealing: true; property real x0; property bool andou
        function p(x) { d.mudou(Math.max(d.minimo, Math.min(1, x / width))) }
        onPressed: e => { x0 = e.x; andou = false; if (e.x > d.height) p(e.x) }
        onPositionChanged: e => { if (Math.abs(e.x - x0) > 5) andou = true; if (andou) p(e.x) }
        onReleased: if (!andou && x0 <= d.height) d.tocouIcone()
        onWheel: e => d.mudou(Math.max(d.minimo, Math.min(1, d.valor + (e.angleDelta.y > 0 ? .05 : -.05)))) }
}
