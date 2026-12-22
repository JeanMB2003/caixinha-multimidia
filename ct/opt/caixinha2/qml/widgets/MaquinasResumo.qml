import QtQuick
Item { id: p; Cartaz {} Le { de: "maquinas"; cada: 6000 }
    readonly property var lig: wd.maquinas.filter(m => m.on)
    WTxt { x: 18; y: 16; text: "Contêineres"; t: 16; font.weight: Font.DemiBold }
    WTxt { anchors.right: parent.right; anchors.rightMargin: 18; y: 18; text: p.lig.length + " de " + wd.maquinas.length + " ligados"; t: 13; color: w.ac; font.weight: Font.DemiBold }
    ListView { x: 14; y: 50; width: p.width - 28; height: p.height - 64; clip: true; spacing: 8; boundsBehavior: Flickable.StopAtBounds; id: fm1; readonly property var de: p.lig; model: de.length; delegate: MaqLinha { required property int index; readonly property var modelData: fm1.de[index] || fm1.de[fm1.de.length - 1] || ({}); m: modelData; width: ListView.view.width; acoes: false } } }
