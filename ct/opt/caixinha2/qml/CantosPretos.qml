import QtQuick
// os quatro cantos pretos de uma metade da tela, por cima dela. So desenho
Repeater { id: r; property int raio: 22; property bool liga: true; model: liga && raiz.canto ? 4 : 0
    Canvas { required property int index; z: 50; width: r.raio; height: r.raio; x: index % 2 ? parent.width - width : 0; y: index > 1 ? parent.height - height : 0; rotation: [0, 90, 270, 180][index]
        onPaint: { var c = getContext("2d"), n = r.raio; c.reset(); c.fillStyle = "#000"; c.moveTo(0, 0); c.lineTo(n, 0); c.arc(n, n, n, -Math.PI / 2, Math.PI, true); c.closePath(); c.fill() } } }
