import QtQuick
Rectangle {
    id: r
    property alias icone: i.text
    property real tam: 48
    property bool destaque: false
    signal tocou()
    signal segurou()
    width: tam; height: tam; radius: tam / 2
    color: destaque ? raiz.realce : Qt.rgba(1, 1, 1, m.pressed ? .26 : .12)
    scale: m.pressed ? .9 : 1
    Behavior on scale { NumberAnimation { duration: 110; easing.type: Easing.OutCubic } }
    Behavior on color { ColorAnimation { duration: 140 } }
    Icone { id: i; anchors.centerIn: parent; tam: r.tam * .5; color: r.destaque ? raiz.sobreRealce : "white" }
    // com o dedo, segurar vale na hora. Com o mouse so vale ao soltar: se o PC perder o "soltar" do clique, o botao parece
    // apertado para sempre, e a gaveta abria sozinha com o ponteiro parado em cima
    property bool direito: false     // botao direito do mouse = segurar
    MouseArea { id: m; pressAndHoldInterval: 450; anchors.fill: parent; anchors.margins: -4; acceptedButtons: r.direito ? Qt.LeftButton | Qt.RightButton : Qt.LeftButton
        property bool dedo: false; property bool longo: false; property real t0: 0
        onPressed: e => { dedo = e.source !== Qt.MouseEventNotSynthesized; longo = false; t0 = Date.now() }
        onClicked: e => { if (e.button === Qt.RightButton) r.segurou(); else r.tocou() }
        onPressAndHold: if (dedo) r.segurou(); else longo = true
        onReleased: { if (longo && containsMouse && Date.now() - t0 < 4000) r.segurou(); longo = false }
        onCanceled: longo = false }
}
