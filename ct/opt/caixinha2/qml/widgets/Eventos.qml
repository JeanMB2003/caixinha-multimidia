import QtQuick
import ".."
Item { id: p; Cartaz {}
    Le { de: "alertas"; cada: 8000 }
    property string quais: "tudo"
    WTxt { x: 18; y: 14; text: "Eventos"; t: 16; font.weight: Font.DemiBold }
    Flickable { x: 14; y: 46; width: p.width - 28; height: 40; contentWidth: fl.width; clip: true; interactive: contentWidth > width
        Row { id: fl; spacing: 6; Repeater { model: [["tudo", "Tudo"], ["pessoa", "Pessoas"], ["carro", "Carros"], ["outro", "Outros"]]; WPilula { required property var modelData; implicitWidth: (p.width - 28 - 18) / 4 > 66 ? (p.width - 46) / 4 : 74; texto: modelData[1]; aceso: p.quais === modelData[0]; onTocou: p.quais = modelData[0] } } } }
    WTxt { visible: !lv.count; x: 18; y: 104; text: "Nada por aqui"; t: 15; opacity: .7 }
    ListView { id: lv; x: 14; y: 96; width: p.width - 28; height: p.height - 108; clip: true; boundsBehavior: Flickable.StopAtBounds; readonly property var de: wd.alertas.filter(a => p.quais === "tudo" || a.tipo === p.quais); model: de.length
        delegate: Item { id: li; required property int index; readonly property var modelData: lv.de[index] || lv.de[lv.de.length - 1] || ({}); width: ListView.view.width; height: 66
            Recorte { width: 84; height: 54; raio: 12; y: 6; Rectangle { anchors.fill: parent; color: w.leve } Image { anchors.fill: parent; source: li.modelData.foto; fillMode: Image.PreserveAspectCrop; asynchronous: true; retainWhileLoading: true; sourceSize.height: 120 } }
            Column { x: 96; width: parent.width - 96 - 34; anchors.verticalCenter: parent.verticalCenter
                WTxt { width: parent.width; text: li.modelData.nome; t: 15; font.weight: Font.DemiBold }
                WTxt { width: parent.width; text: li.modelData.hora + " · " + li.modelData.dura; t: 13; opacity: .75 } }
            WIcone { visible: !!li.modelData.clipe; text: "play_arrow"; tam: 22; anchors.right: parent.right; anchors.rightMargin: 6; anchors.verticalCenter: parent.verticalCenter }
            MouseArea { anchors.fill: parent; onClicked: if (li.modelData.clipe) raiz.tocaClipe(li.modelData) } } } }
