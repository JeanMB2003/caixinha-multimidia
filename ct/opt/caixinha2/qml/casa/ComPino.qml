import QtQuick
import ".."
// aparelho com o pino do lado: fixa ou tira dos fixados
Item { id: c; property string ident; property var fixos: []; readonly property bool on: fixos.indexOf(ident) >= 0; signal pino(); signal ajusta(); height: 62
    Quadro { width: parent.width; height: parent.height; ident: c.ident; toca: true; sobra: 30; onSegurou: c.ajusta() }
    readonly property color tinta: (raiz.aparelhos[ident] || {}).on ? raiz.sobreRealce : "white"
    Icone { text: "push_pin"; tam: 20; color: c.tinta; opacity: c.on ? 1 : .4; anchors.right: parent.right; anchors.rightMargin: 13; anchors.verticalCenter: parent.verticalCenter; rotation: c.on ? 0 : 40 }
    MouseArea { width: 46; height: parent.height; anchors.right: parent.right; onClicked: c.pino() } }
