import QtQuick
// um quarto de volta girando em torno de um icone: o app esta abrindo. So aparece se demorar
Item { id: g; property bool vale: false; property bool vista: false; property real traco: 5
    opacity: vista && vale ? .9 : 0; visible: opacity > 0; Behavior on opacity { NumberAnimation { duration: 180 } }
    onValeChanged: if (!vale) vista = false
    Canvas { anchors.fill: parent; onPaint: { var x = getContext("2d"), r = width / 2; x.reset(); x.lineWidth = g.traco; x.lineCap = "round"; x.strokeStyle = "white"; x.arc(r, r, r - g.traco, -Math.PI / 2, 0); x.stroke() } }
    RotationAnimation on rotation { running: g.visible; from: 0; to: 360; duration: 900; loops: Animation.Infinite }
    Timer { interval: 300; running: g.vale; onTriggered: g.vista = true } }
