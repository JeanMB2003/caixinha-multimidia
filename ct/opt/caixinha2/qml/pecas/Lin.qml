import QtQuick
import ".."
// linha: bola com icone, nome, explicacao e o que vier na ponta (chave, botao, seta)
Item { id: l
    property string icone
    property string ident            // em vez do icone: um app
    property string cor: "#5F6B8A"
    property string nome
    property string sub
    property bool seta: false
    property bool marca: false       // bolinha de escolha no comeco
    property bool marcada: false
    property bool risco: y > 1
    property bool toca: seta || marca
    property int linhasSub: 2
    readonly property int folgaPassa: 10
    default property alias ponta: r.data
    signal tocou()
    signal segurou()
    width: parent ? parent.width : 400; height: Math.max(56, t.height + 18)
    Rectangle { visible: l.risco; width: parent.width; height: 1; color: Qt.rgba(1, 1, 1, .10) }
    Rectangle { visible: m.pressed; x: -10; width: parent.width + 20; height: parent.height; radius: 14; color: Qt.rgba(1, 1, 1, .08) }
    MouseArea { id: m; anchors.fill: parent; enabled: l.toca; pressAndHoldInterval: 450; onClicked: l.tocou(); onPressAndHold: l.segurou() }
    Rectangle { id: b; visible: !!l.icone && !l.marca; width: 36; height: 36; radius: 18; color: l.cor; anchors.verticalCenter: parent.verticalCenter; Icone { anchors.centerIn: parent; text: l.icone; tam: 20 } }
    Bolinha { visible: !!l.ident; ident: l.ident; tam: 36; anchors.verticalCenter: parent.verticalCenter }
    Rectangle { visible: l.marca; x: 6; width: 22; height: 22; radius: 11; color: "transparent"; border.width: 2; border.color: l.marcada ? raiz.realce : Qt.rgba(1, 1, 1, .8); anchors.verticalCenter: parent.verticalCenter
        Rectangle { anchors.centerIn: parent; width: 12; height: 12; radius: 6; color: raiz.realce; visible: l.marcada } }
    Column { id: t; x: l.icone || l.ident || l.marca ? 48 : 0; width: l.width - x - (r.width ? r.width + 12 : 0) - (s.visible ? 26 : 0); anchors.verticalCenter: parent.verticalCenter
        Txt { width: parent.width; text: l.nome; tam: 16; font.weight: Font.DemiBold; maximumLineCount: 2; wrapMode: Text.Wrap }
        Txt { width: parent.width; visible: !!text; text: l.sub; tam: 13; opacity: .75; maximumLineCount: l.linhasSub; wrapMode: Text.Wrap } }
    Row { id: r; anchors.right: parent.right; anchors.rightMargin: s.visible ? 26 : 0; anchors.verticalCenter: parent.verticalCenter; spacing: 8 }
    Icone { id: s; visible: l.seta; text: "chevron_right"; tam: 24; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter }
}
