import QtQuick
import ".."
import "../arquivos" as Ar
// os ultimos arquivos que chegaram
Item { id: r0; Cartaz {}
    readonly property var l: gd.w.recentes
    WTxt { x: 18; y: 14; text: "Arquivos recentes"; t: 16; font.weight: Font.DemiBold; MouseArea { anchors.fill: parent; anchors.margins: -8; enabled: !w.amostra; onClicked: { arq.vai("inicio"); raiz.mostra("arquivos", "cheia") } } }
    WTxt { visible: !r0.l.length; x: 18; y: 50; t: 14; opacity: .75; text: "Nada por aqui ainda" }
    ListView { x: 14; y: 46; width: r0.width - 28; height: r0.height - 58; clip: true; boundsBehavior: Flickable.StopAtBounds; model: r0.l
        delegate: Item { id: li; required property var modelData; width: ListView.view.width; height: 58; Ar.Miniatura { width: 58; height: 46; y: 6; raio: 10; t: li.modelData.t; p: li.modelData.p }
            Column { x: 70; width: parent.width - 74; anchors.verticalCenter: parent.verticalCenter; WTxt { width: parent.width; t: 14; font.weight: Font.DemiBold; elide: Text.ElideMiddle; text: li.modelData.n } WTxt { t: 12; opacity: .75; text: li.modelData.g + " · " + li.modelData.q } } MouseArea { anchors.fill: parent; enabled: !w.amostra; onClicked: raiz.abreArq(li.modelData.p) } } } }
