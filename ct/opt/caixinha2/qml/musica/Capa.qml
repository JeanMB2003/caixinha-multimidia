import QtQuick
import QtQuick.Effects
import ".."
// capa com canto redondo; sem capa, a nota. Capa minuscula (radio manda o icone do site) nao estica: fica pequena sobre um fundo liso
Item { id: c; property string url; property real raio: 14; readonly property bool miuda: grande && real.status === Image.Ready && real.implicitWidth < 120; readonly property bool grande: Math.max(width, height) > 200
    Image { id: real; visible: false; asynchronous: true; source: c.grande ? c.url : "" }      // o tamanho de verdade da imagem: a de baixo ja vem aumentada
    Rectangle { anchors.fill: parent; radius: c.raio; color: c.miuda ? Qt.lighter(raiz.painel, 1.7) : "#E8622C"; visible: im.status !== Image.Ready || c.miuda; Icone { visible: !c.miuda; anchors.centerIn: parent; text: "music_note"; tam: c.width * .5 } }
    Rectangle { id: mo; anchors.fill: parent; radius: c.raio; visible: false; layer.enabled: true }
    Image { id: im; width: c.miuda ? 64 : c.width; height: c.miuda ? 64 : c.height; x: (c.width - width) / 2; y: c.miuda ? c.height * .2 : 0; source: c.url; asynchronous: true; fillMode: Image.PreserveAspectCrop; sourceSize.width: c.grande ? 640 : 200; visible: status === Image.Ready; layer.enabled: visible && !c.miuda; layer.effect: MultiEffect { maskEnabled: true; maskSource: mo; maskThresholdMin: .5; maskSpreadAtMin: 1; autoPaddingEnabled: false } } }
