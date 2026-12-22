import QtQuick
import QtQuick.Shapes
Item { id: a; property real v: 0; property real esp: 6; property color cor: raiz.realce; readonly property real d: Math.min(width, height)
    Shape { anchors.fill: parent; preferredRendererType: Shape.CurveRenderer
        ShapePath { strokeWidth: a.esp; strokeColor: Qt.rgba(1, 1, 1, .18); fillColor: "transparent"; PathAngleArc { centerX: a.width / 2; centerY: a.height / 2; radiusX: (a.d - a.esp) / 2; radiusY: radiusX; startAngle: 0; sweepAngle: 360 } }
        ShapePath { strokeWidth: a.esp; strokeColor: a.cor; fillColor: "transparent"; capStyle: ShapePath.RoundCap; PathAngleArc { centerX: a.width / 2; centerY: a.height / 2; radiusX: (a.d - a.esp) / 2; radiusY: radiusX; startAngle: -90; sweepAngle: Math.max(.5, Math.min(1, a.v) * 360) } } } }
