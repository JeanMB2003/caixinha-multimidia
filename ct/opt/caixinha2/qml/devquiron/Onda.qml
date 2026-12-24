import QtQuick
// quatro barrinhas que sobem e descem: esta ouvindo
Row { id: o; width: 23; height: 24; spacing: 2.3
    Repeater { model: [0, 300, 600, 150]
        Rectangle { id: b; required property int modelData; width: 4; height: 22; radius: 2; anchors.verticalCenter: parent.verticalCenter; color: raiz.realce; property real k: .3; transform: Scale { origin.y: 11; yScale: b.k }
            SequentialAnimation { running: o.visible; PauseAnimation { duration: b.modelData } SequentialAnimation { loops: Animation.Infinite; NumberAnimation { target: b; property: "k"; to: 1; duration: 400; easing.type: Easing.InOutQuad } NumberAnimation { target: b; property: "k"; to: .3; duration: 400; easing.type: Easing.InOutQuad } } } } } }
