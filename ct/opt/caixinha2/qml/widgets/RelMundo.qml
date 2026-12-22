import QtQuick
import "Hora.js" as H
Item { id: p; Cartaz {}
    readonly property var lug: [["Aqui", null], ["Lisboa", "Europe/Lisbon"], ["Tóquio", "Asia/Tokyo"]]
    readonly property string minuto: raiz.hora
    // hora de verao inclusa: quem sabe os fusos e o sistema
    readonly property var horas: { minuto; return wd.fusos(["", "Europe/Lisbon", "Asia/Tokyo"]) }
    Row { anchors.fill: parent; anchors.leftMargin: p.width * .05
        Repeater { model: 3; Column { required property int index; width: p.width * .315; anchors.verticalCenter: parent.verticalCenter
            WTxt { text: p.lug[index][0]; t: 14; opacity: .8 }
            WTxt { text: (p.horas[index] || [""])[0]; t: Math.min(p.width * .078, p.height * .27); font.weight: Font.DemiBold }
            WTxt { text: (p.horas[index] || ["", ""])[1]; t: 12; color: w.ac } } } } }
