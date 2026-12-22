import QtQuick
import QtQuick.Effects
// arredonda o que estiver dentro (video, foto, capa, janela de widget do Linux)
Item {
    id: r
    property real raio: 20
    default property alias dentro: c.data
    Item { id: c; anchors.fill: parent; layer.enabled: true; layer.smooth: true; layer.effect: MultiEffect { maskEnabled: true; maskThresholdMin: .5; maskSpreadAtMin: 1; maskSource: mk } }
    Rectangle { id: mk; anchors.fill: parent; radius: Math.min(r.raio, height / 2); visible: false; layer.enabled: true; layer.smooth: true }
}
