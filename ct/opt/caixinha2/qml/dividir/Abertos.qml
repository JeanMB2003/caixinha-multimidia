import QtQuick
import ".."
// os apps ja abertos, com a imagem de cada um; anda de lado
Item { id: l
    property var itens: []
    property var aoPegar
    Txt { text: "Abertos agora"; tam: 14; opacity: .75 }
    ListView { y: 26; x: -24; width: l.width + 48; height: 180; leftMargin: 24; rightMargin: 24; orientation: ListView.Horizontal; spacing: 14; model: l.itens; boundsBehavior: Flickable.StopAtBounds
        delegate: Cartao1 { required property var modelData; ident: modelData.id; uid: modelData.uid; onTocou: l.aoPegar(ident) } }
}
