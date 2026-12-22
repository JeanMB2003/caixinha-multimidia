import QtQuick
Item { id: p; Cartaz {} Le { de: "maquinas"; cada: 6000 }
    property int f: 0
    readonly property var lig: wd.maquinas.filter(m => m.on)
    WTxt { x: 18; y: 22; text: "Contêineres"; t: 16; font.weight: Font.DemiBold; visible: p.width > 520 }
    Row { anchors.right: parent.right; anchors.rightMargin: 14; y: 13; spacing: 6
        Repeater { id: fm1; readonly property var de: ["Todas (" + wd.maquinas.length + ")", "Ligadas (" + p.lig.length + ")", "Desligadas (" + (wd.maquinas.length - p.lig.length) + ")"]; model: de.length; WPilula { readonly property string modelData: fm1.de[index] || fm1.de[fm1.de.length - 1] || ""; required property int index; texto: modelData; aceso: p.f === index; onTocou: p.f = index } } }
    ListView { x: 14; y: 62; width: p.width - 28; height: p.height - 76; clip: true; spacing: 8; boundsBehavior: Flickable.StopAtBounds; id: fm2; readonly property var de: p.f === 0 ? wd.maquinas : p.f === 1 ? p.lig : wd.maquinas.filter(m => !m.on); model: de.length; delegate: MaqLinha { required property int index; readonly property var modelData: fm2.de[index] || fm2.de[fm2.de.length - 1] || ({}); m: modelData; width: ListView.view.width; acoes: p.width > 440 } } }
