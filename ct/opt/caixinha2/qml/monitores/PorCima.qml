import QtQuick
// o que aparece por cima de tudo em cada monitor: o numero do Identificar, que nao pega toque nem mouse, e, na Caixinha, as perguntas
Item { id: p; property string monitor
    onMonitorChanged: if (monitor) mon.poeCima(monitor)
    readonly property bool caixinha: !!eu && eu.num === 1
    readonly property var eu: mon.mesa.mons.find(m => m.id === monitor) || null
    readonly property real lado: Math.min(width, height)
    Loader { anchors.fill: parent; active: p.caixinha && !!mon.novo.nome && !descansa.aberto; source: "Novo.qml" }
    Loader { anchors.fill: parent; active: p.caixinha && mon.falta > 0; source: "Manter.qml" }
    Loader { id: tq; anchors.fill: parent; active: !!mon.toque.fase && !!p.eu; source: "Toque.qml"; Binding { target: tq.item; property: "tela"; value: p.eu ? p.eu.num - 1 : 0 } Binding { target: tq.item; property: "nome"; value: p.eu ? p.eu.nome : "" } }
    Loader { anchors.centerIn: parent; active: mon.identificando && !!p.eu
        sourceComponent: Rectangle { width: Math.max(p.lado * .56, nm.implicitWidth + p.lado * .12); height: p.lado * .62; radius: p.lado * .06; color: "#E6101318"; border.width: 2; border.color: "#40FFFFFF"
            Text { anchors.horizontalCenter: parent.horizontalCenter; y: p.lado * .02; text: p.eu.num; color: "white"; font.family: "Noto Sans"; font.pixelSize: p.lado * .36; font.weight: Font.DemiBold }
            Text { id: nm; anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: p.lado * .055; text: p.eu.nome; color: "white"; font.family: "Noto Sans"; font.pixelSize: p.lado * .06; textFormat: Text.PlainText } } } }
