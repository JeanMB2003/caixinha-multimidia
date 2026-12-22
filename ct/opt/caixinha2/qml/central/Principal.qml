import QtQuick
import ".."
import "../pecas"
import "../barras"
import "../widgets" as W
Rola { id: p; readonly property string so: vol.mexendo ? "vol" : bri.mexendo ? "bri" : ""; folga: 0
    readonly property var cf: aj.v.central
    Puxa { running: raiz.central; cada: 10000; f: () => { wd.le("bt"); wd.le("wifi"); red.le(); som.le() } }
    component Some: Item { width: p.width; opacity: p.so ? 0 : 1; Behavior on opacity { NumberAnimation { duration: 140 } } }
    Some { height: 46
        Rectangle { width: 46; height: 46; radius: 23; color: raiz.realce; Icone { anchors.centerIn: parent; text: "speaker"; tam: 24; color: raiz.sobreRealce } }
        Column { x: 58; anchors.verticalCenter: parent.verticalCenter; Txt { text: "Caixinha"; tam: 18; font.weight: Font.DemiBold } Txt { text: raiz.dia.replace("-feira", "") + "  ›"; tam: 13; opacity: .85 } }
        MouseArea { width: 270; height: parent.height; onClicked: centralItem.vai("calendario") }
        Row { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 8
            Redondo { icone: "edit"; tam: 42; onTocou: centralItem.vai("editar") } Redondo { icone: "settings"; tam: 42; onTocou: acoes.faz("ajustes") } Redondo { icone: "power_settings_new"; tam: 42; onTocou: centralItem.energia = true } } }
    Some { visible: !!p.cf.camera && cx.cameras.length > 0; height: visible ? 172 : 0
        Loader { anchors.fill: parent; active: parent.visible && centralItem.posta; sourceComponent: Item { W.Recorte { anchors.fill: parent; raio: 22; Video { anchors.fill: parent; cam: (cx.cameras[raiz.camera] || cx.cameras[0]).id } }
            Rectangle { x: 12; y: 12; height: 26; radius: 13; width: 84; color: "#B0101010"; Rectangle { x: 11; width: 8; height: 8; radius: 4; color: "#FF5A52"; anchors.verticalCenter: parent.verticalCenter } Txt { x: 25; text: "Ao vivo"; tam: 13; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter } }
            MouseArea { anchors.fill: parent; onClicked: { raiz.central = false; raiz.abreCamera((cx.cameras[raiz.camera] || cx.cameras[0]).id) } } } } }
    Some { height: 100; Tocador { width: parent.width } }
    Some { height: g.height; Grid { id: g; columns: 2; spacing: 10; Repeater { id: fm1; readonly property var de: p.cf.largos; model: de.length; Comprido { required property int index; readonly property string modelData: fm1.de[index] || fm1.de[fm1.de.length - 1] || ""; tipo: modelData; width: (p.width - 10) / 2
        onTocou: centralItem.vai(modelData); onSegurou: acoes.faz("ajustes", ({ wifi: "rede", bt: "bluetooth", som: "som", casa: "conexoes" })[modelData] || "") } } } }
    Some { height: r.height; Grid { id: r; columns: 4; rowSpacing: 8; Repeater { id: fm2; readonly property var de: p.cf.redondos; model: de.length; Bola1 { required property int index; readonly property string modelData: fm2.de[index] || fm2.de[fm2.de.length - 1] || ""; tipo: modelData; width: p.width / 4 } } } }
    Item { width: p.width; height: 42; opacity: p.so === "bri" ? 0 : 1; Behavior on opacity { NumberAnimation { duration: 140 } } Rectangle { visible: p.so === "vol"; anchors.fill: parent; anchors.margins: -8; radius: 29; color: Qt.alpha(raiz.painel, .97) } Volume { id: vol; width: parent.width; height: 42 } }
    Item { visible: wd.brilho >= 0; width: p.width; height: 42; opacity: p.so === "vol" ? 0 : 1; Behavior on opacity { NumberAnimation { duration: 140 } } Rectangle { visible: p.so === "bri"; anchors.fill: parent; anchors.margins: -8; radius: 29; color: Qt.alpha(raiz.painel, .97) } Brilho { id: bri; width: parent.width; height: 42 } }
}
