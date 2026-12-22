import QtQuick
import ".."
import "../monitor" as Mo
// download e upload de agora, dentro da linha da rede por onde a internet passa (cabo ou Wi-Fi). Altura cheia = "topo"
Item { id: t; property string de; visible: taxa.e.uso === de && aj.v.rede_grafico !== false; width: parent ? parent.width : 400; height: visible ? 126 : 0
    Row { width: parent.width; height: 46
        Repeater { model: [["arrow_downward", "Download", "#4FA3E8", "baixa"], ["arrow_upward", "Upload", "#E8961E", "sobe"]]
            Row { id: v; required property var modelData; width: parent.width / 2; spacing: 8
                Icone { text: v.modelData[0]; tam: 22; color: v.modelData[2]; anchors.verticalCenter: vt.verticalCenter }
                Column { id: vt; Txt { text: v.modelData[1]; tam: 13; opacity: .75 } Txt { text: taxa.e[v.modelData[3]] || ""; tam: 19; font.weight: Font.DemiBold } } } } }
    Mo.Curva { y: 52; width: parent.width; height: 62; pontos: t.visible ? taxa.e.pontos || [] : [] } }
