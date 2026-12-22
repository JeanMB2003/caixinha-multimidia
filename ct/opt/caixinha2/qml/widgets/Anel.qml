import QtQuick
import QtQuick.Shapes
Item { id: a
    property real v: 0; property color cor: w.ac; property real esp: width * .085
    Shape { anchors.fill: parent; preferredRendererType: Shape.CurveRenderer
        ShapePath { strokeWidth: a.esp; strokeColor: Qt.alpha(w.tx, .18); fillColor: "transparent"; PathAngleArc { centerX: a.width / 2; centerY: a.height / 2; radiusX: (a.width - a.esp) / 2; radiusY: radiusX; startAngle: 0; sweepAngle: 360 } }
        ShapePath { strokeWidth: a.esp; strokeColor: a.cor; fillColor: "transparent"; capStyle: ShapePath.RoundCap; PathAngleArc { centerX: a.width / 2; centerY: a.height / 2; radiusX: (a.width - a.esp) / 2; radiusY: radiusX; startAngle: -90; sweepAngle: Math.max(1, a.v * 3.6) } } } }
