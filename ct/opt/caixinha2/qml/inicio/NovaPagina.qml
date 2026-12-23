import QtQuick
import ".."
import "../pecas"
// que pagina por: em branco (para widgets) ou um app inteiro
Dialogo { id: n; titulo: "Adicionar página"; larg: 600
    Txt { width: parent.width; wrapMode: Text.Wrap; opacity: .8; tam: 15; text: "Uma página em branco para widgets, ou um app inteiro" }
    Grid { id: gd; width: parent.width; columns: 2; spacing: 10
        Repeater { model: [""].concat(ini.appsPagina); Rectangle { id: q; required property string modelData; readonly property bool tem: !!modelData && ini.paginaDoApp(modelData) >= 0; width: (gd.width - 10) / 2; height: 70; radius: 20; color: Qt.rgba(1, 1, 1, mq.pressed ? .2 : .09); opacity: tem ? .5 : 1
            Rectangle { visible: !q.modelData; x: 14; width: 44; height: 44; radius: 22; color: raiz.realce; anchors.verticalCenter: parent.verticalCenter; Icone { anchors.centerIn: parent; text: "add"; tam: 26; color: raiz.sobreRealce } }
            Bolinha { visible: !!q.modelData; ident: q.modelData; tam: 44; x: 14; anchors.verticalCenter: parent.verticalCenter }
            Column { x: 70; width: parent.width - 78; anchors.verticalCenter: parent.verticalCenter; Txt { width: parent.width; text: q.modelData ? raiz.nomeApp(q.modelData) : "Em branco"; font.weight: Font.DemiBold; elide: Text.ElideRight } Txt { visible: q.tem; tam: 13; opacity: .8; text: "Já é uma página" } }
            MouseArea { id: mq; anchors.fill: parent; enabled: !q.tem; onClicked: { n.aberto = false; ini.novaPagina(q.modelData) } } } } }
}
