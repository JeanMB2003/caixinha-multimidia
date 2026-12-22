import QtQuick
import QtQuick.Effects
import ".."
// capa com canto redondo; sem capa, a nota
Item { id: c; property string url; property real raio: 14
    Rectangle { anchors.fill: parent; radius: c.raio; color: "#E8622C"; visible: im.status !== Image.Ready; Icone { anchors.centerIn: parent; text: "music_note"; tam: c.width * .5 } }
    Rectangle { id: mo; anchors.fill: parent; radius: c.raio; visible: false; layer.enabled: true }
    Image { id: im; anchors.fill: parent; source: c.url; asynchronous: true; fillMode: Image.PreserveAspectCrop; sourceSize.width: c.width > 200 ? 640 : 200; visible: status === Image.Ready; layer.enabled: visible; layer.effect: MultiEffect { maskEnabled: true; maskSource: mo; maskThresholdMin: .5; maskSpreadAtMin: 1; autoPaddingEnabled: false } } }
