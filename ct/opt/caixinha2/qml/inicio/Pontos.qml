import QtQuick
import ".."
// bolinhas das paginas; a casinha marca a tela inicial. Tocar vai para a pagina
Row { id: pt; opacity: destinos.vista ? 0 : 1; Behavior on opacity { SequentialAnimation { PauseAnimation { duration: destinos.vista ? 0 : 150 } NumberAnimation { duration: destinos.vista ? 100 : 160 } } } readonly property int casa: ini.casaIndice
    Repeater { model: ini.listaPg.count; Item { id: q; required property int index; readonly property bool on: ini.pagina === index; readonly property bool lar: pt.casa === index
        width: on && !lar ? 32 : lar ? 24 : 16; height: 28; Behavior on width { NumberAnimation { duration: 180 } }
        Rectangle { visible: !q.lar; anchors.centerIn: parent; width: q.on ? 24 : 8; height: 8; radius: 4; color: raiz.letra; opacity: q.on ? 1 : .45; Behavior on width { NumberAnimation { duration: 180 } } }
        Icone { visible: q.lar; anchors.centerIn: parent; text: "home"; tam: q.on ? 21 : 17; color: raiz.letra; opacity: q.on ? 1 : .55; Behavior on opacity { NumberAnimation { duration: 180 } } }
        MouseArea { anchors.fill: parent; onClicked: ini.vaiPagina(q.index) } } } }
