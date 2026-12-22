import QtQuick
import ".."
import "../pecas" as Pc
// quais apps ficam na bandeja e como cada um abre
Pc.Rola { id: r
    Item { width: parent.width; height: 56; Column { width: parent.width - 70; anchors.verticalCenter: parent.verticalCenter; Txt { text: "Teclado dentro da bandeja"; font.weight: Font.DemiBold } Txt { text: "Sai da barra e vira um ícone aqui"; tam: 13; opacity: .7 } }
        Pc.Chave { anchors.right: parent.right; valor: bj.dentro; onMudou: v => bj.poeTeclado(v) } }
    Rectangle { width: parent.width; height: 1; color: Qt.rgba(1, 1, 1, .12) }
    Repeater { model: raiz.apps
        Item { id: l; required property var modelData; readonly property string a: modelData.id; readonly property bool janela: { bj.modos; return bj.modo(a) === "janela" }
            readonly property bool sozinho: bandejaItem.itens.some(x => x.linux && x.app === a)
            width: r.coluna.width; height: 56
            Bolinha { ident: l.a; tam: 42; anchors.verticalCenter: parent.verticalCenter }
            Column { x: 54; width: parent.width - 54 - 122; anchors.verticalCenter: parent.verticalCenter; Txt { width: parent.width; text: l.modelData.nome; tam: 16; font.weight: Font.DemiBold } Txt { width: parent.width; tam: 13; opacity: .7; text: l.janela ? "Abre em janelinha" : "Abre em tela inteira" } }
            Redondo { anchors.right: parent.right; anchors.rightMargin: 64; anchors.verticalCenter: parent.verticalCenter; tam: 42; icone: l.janela ? "picture_in_picture" : "fullscreen"; onTocou: bj.trocaModo(l.a) }
            Pc.Chave { anchors.right: parent.right; enabled: !l.sozinho; valor: l.sozinho || bj.fixos.indexOf(l.a) >= 0; onMudou: v => bj.poe(l.a, v) } } }
}
