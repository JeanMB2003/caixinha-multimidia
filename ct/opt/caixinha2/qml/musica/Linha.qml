import QtQuick
import ".."
import "../arquivos/Tipos.js" as T
// uma musica na lista
Item { id: l; property var f: ({}); readonly property bool on: ms.faixa.p === f.p; signal tocou()
    height: 66; Rectangle { anchors.fill: parent; anchors.margins: 2; radius: 18; color: l.on ? Qt.alpha(raiz.realce, .3) : Qt.rgba(1, 1, 1, m.pressed ? .1 : 0) }
    Capa { x: 10; y: 9; width: 48; height: 48; raio: 12; url: l.f.capa || "" }
    Txt { x: 72; y: 11; width: parent.width - 150; text: l.f.t || ""; font.weight: Font.DemiBold } Txt { x: 72; y: 34; width: parent.width - 150; tam: 13; opacity: .7; text: (l.f.a || "Artista desconhecido") + (l.f.al ? " · " + l.f.al : "") }
    Icone { visible: l.on; text: ms.toca ? "graphic_eq" : "pause"; tam: 24; color: raiz.realce; anchors.right: parent.right; anchors.rightMargin: 18; anchors.verticalCenter: parent.verticalCenter } Txt { visible: !l.on && l.f.d > 0; text: T.tempo(l.f.d); tam: 14; opacity: .7; anchors.right: parent.right; anchors.rightMargin: 18; anchors.verticalCenter: parent.verticalCenter }
    MouseArea { id: m; anchors.fill: parent; onClicked: l.tocou() } }
