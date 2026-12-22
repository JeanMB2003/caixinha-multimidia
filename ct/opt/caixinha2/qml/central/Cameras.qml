import QtQuick
import ".."
import "../pecas"
import "../casa" as Ca
// na central: a camera ao vivo, as outras e os ultimos alertas
Rola { id: r; property string cam: (cx.cameras[Math.min(raiz.camera, cx.cameras.length - 1)] || {}).id || ""
    Component.onCompleted: wd.le("alertas")
    Ca.CamVivo { onSaiu: raiz.central = false; width: r.width; height: width * 9 / 16; cam: r.cam }
    Repeater { model: cx.cameras.filter(c => c.id !== r.cam); Item { id: o; required property var modelData; width: r.width; height: 78; Foto { width: 128; height: 72; url: o.modelData.url || ""; cada: 4000; alt: 200 } Txt { x: 142; text: o.modelData.nome; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter } MouseArea { anchors.fill: parent; onClicked: r.cam = o.modelData.id }
        Redondo { icone: "picture_in_picture_alt"; tam: 42; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; onTocou: { raiz.central = false; pip.abre(o.modelData.id) } } } }
    Rotulo { text: "Últimos alertas" }
    Alertas { width: r.width; max: 6 } }
