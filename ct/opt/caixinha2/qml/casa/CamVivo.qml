import QtQuick
import ".."
import "../widgets" as W
import "../cameras" as Cm
// camera ao vivo com nome, som, PIP e tela cheia
Item { id: c; property string cam; property bool botoes: true; signal saiu(); readonly property string nome: (cx.cameras.find(x => x.id === cam) || {}).nome || ""
    W.Recorte { anchors.fill: parent; raio: 20; Rectangle { anchors.fill: parent; color: "#14171F" } Video { anchors.fill: parent; cam: c.cam } }
    Rectangle { x: 10; y: 10; height: 28; radius: 14; width: rv.width + 20; color: "#D90B1024"; Row { id: rv; anchors.centerIn: parent; spacing: 6; Rectangle { width: 8; height: 8; radius: 4; color: "#FF5A52"; anchors.verticalCenter: parent.verticalCenter } Txt { text: c.nome; tam: 13; font.weight: Font.DemiBold } } }
    MouseArea { anchors.fill: parent; onClicked: { c.saiu(); raiz.abreCamera(c.cam) } }
    Row { visible: c.botoes; anchors.right: parent.right; anchors.rightMargin: 10; anchors.bottom: parent.bottom; anchors.bottomMargin: 10; spacing: 8
        Cm.Bot { tam: 40; icone: gr.ouvindo === c.cam ? "volume_up" : "volume_off"; destaque: gr.ouvindo === c.cam; onTocou: gr.ouve(gr.ouvindo === c.cam ? "" : c.cam) } Cm.Bot { tam: 40; icone: "picture_in_picture_alt"; onTocou: { c.saiu(); pip.abre(c.cam) } } Cm.Bot { tam: 40; icone: "open_in_full"; onTocou: { c.saiu(); raiz.abreCamera(c.cam) } } } }
