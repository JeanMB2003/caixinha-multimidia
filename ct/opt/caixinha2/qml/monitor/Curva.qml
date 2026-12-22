import QtQuick
import QtQuick.Shapes
// duas linhas de 0 a 100: [cpu, ram] de cada instante
Item { id: g; property var pontos: []
    function linha(k) { return pontos.map((p, i) => Qt.point(i * width / Math.max(1, pontos.length - 1), height * (1 - Math.min(100, p[k]) / 100))) }
    Repeater { model: 3; Rectangle { required property int index; y: index * (g.height - 1) / 2; width: g.width; height: 1; color: Qt.rgba(1, 1, 1, .1) } }
    component Risco: Shape { id: r; property int k; property color cor; anchors.fill: parent; preferredRendererType: Shape.CurveRenderer
        ShapePath { strokeWidth: 2.5; strokeColor: r.cor; fillColor: "transparent"; joinStyle: ShapePath.RoundJoin; capStyle: ShapePath.RoundCap; PathPolyline { path: g.linha(r.k) } } }
    Risco { k: 1; cor: "#E8961E" } Risco { k: 0; cor: "#4FA3E8" } }
