import QtQuick
import ".."
import "../pecas"
// tudo o que a foto conta de si. So aparece a linha que existe
Rectangle { id: i; property var f: ({ quando: "", linhas: [] }); signal fechou(); signal nome(); signal pasta(); signal copia()
    readonly property real alt: co.height + 100; radius: 28; color: Qt.alpha(raiz.painel, .97); border.width: 1; border.color: Qt.rgba(1, 1, 1, .14)
    MouseArea { anchors.fill: parent; onWheel: {} }
    Txt { x: 20; y: 16; height: 42; width: parent.width - 90; verticalAlignment: Text.AlignVCenter; text: i.f.quando; tam: 18; font.weight: Font.DemiBold; wrapMode: Text.Wrap; maximumLineCount: 2 } Redondo { icone: "close"; tam: 42; anchors.right: parent.right; anchors.rightMargin: 14; y: 16; onTocou: i.fechou() }
    Rola { x: 20; y: 68; width: parent.width - 40; height: parent.height - 68 - 12; folga: 8; clip: true
        Column { id: co; width: parent.width; spacing: 14
            Column { width: parent.width; Repeater { model: i.f.linhas; Lin { id: l; required property var modelData; icone: modelData[0]; cor: modelData[1]; nome: modelData[2]; sub: modelData[3]; toca: !!modelData[4]; seta: modelData[4] === "pasta"; onTocou: modelData[4] === "nome" ? i.nome() : i.pasta()
                Icone { visible: l.modelData[4] === "nome"; text: "edit"; tam: 22; opacity: .8 } } } }
            Row { spacing: 10; BotaoTexto { height: 44; icone: "folder_open"; texto: "Abrir a pasta"; destaque: true; onTocou: i.pasta() } BotaoTexto { height: 44; icone: "content_copy"; texto: "Copiar"; onTocou: i.copia() } } } } }
