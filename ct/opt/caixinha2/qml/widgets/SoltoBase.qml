import QtQuick
import ".."
Item { id: s; readonly property color letra: w.area ? raiz.letra : "white"; property string nome; property string sub; property real bola: Math.min(88, height - (sub ? 48 : 32)); default property alias dentro: c.data; signal tocou()
    readonly property Item bolaLuz: c
    Item { id: c; width: s.bola; height: s.bola; anchors.horizontalCenter: parent.horizontalCenter; scale: m.pressed ? .9 : 1; Behavior on scale { NumberAnimation { duration: 140; easing.type: Easing.OutBack } } }
    readonly property bool placa: !!w.area && raiz.letraDe.cheio
    Rectangle { visible: s.placa; anchors.horizontalCenter: parent.horizontalCenter; y: s.bola + 5; width: Math.min(s.width, nm.implicitWidth + 16); height: s.sub ? 42 : 24; radius: 12; color: raiz.letraDe.preta ? "#B8FFFFFF" : Qt.alpha(raiz.barraCor, .72) }
    Txt { id: nm; y: s.bola + 7; width: parent.width; horizontalAlignment: Text.AlignHCenter; text: s.nome; tam: 15; font.weight: Font.DemiBold; color: s.letra }
    Txt { visible: !!s.sub; y: s.bola + 27; width: parent.width; horizontalAlignment: Text.AlignHCenter; text: s.sub; tam: 12; opacity: .85; font.weight: Font.DemiBold; color: s.letra }
    MouseArea { id: m; anchors.fill: parent; onClicked: s.tocou() } }
