import QtQuick
// a setinha do mouse que vem do PC: uma em cada monitor, so aparece a do lugar onde ele esta (nativo.cpp)
Canvas { id: p; width: 22; height: 30; visible: false
    function mexeu(v) { visible = v; if (v) dorme.restart() }
    Timer { id: dorme; interval: 5000; onTriggered: p.visible = false }
    onPaint: { var c = getContext("2d"); c.reset(); c.moveTo(1, 1); c.lineTo(1, 22); c.lineTo(6, 17.5); c.lineTo(9.5, 26); c.lineTo(13, 24.5); c.lineTo(9.6, 16.4); c.lineTo(16, 16); c.closePath(); c.fillStyle = "#fff"; c.fill(); c.lineWidth = 1.6; c.lineJoin = "round"; c.strokeStyle = "#111"; c.stroke() } }
