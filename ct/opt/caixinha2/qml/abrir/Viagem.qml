import QtQuick
import ".."
import "Efeitos.js" as E
// o pedaco desta tela da folha (ou das duas, da divisao) que viaja entre monitores (Rota.qml)
Item { id: v; clip: true
    readonly property var r: raiz.casa.rota
    readonly property real px: r.f.x - raiz.dx; readonly property real py: r.f.y - raiz.dy
    visible: r.ativa && px < width && py < height && px + r.f.w > 0 && py + r.f.h > 0
    Repeater { model: v.r.folhas.length; Rectangle { id: fo; required property int index; readonly property var l: v.r.lugar(index); readonly property string ident: (v.r.folhas[index] || { ident: "" }).ident
        x: l.x - raiz.dx; y: l.y - raiz.dy; width: l.w; height: l.h; border.width: v.r.dupla ? 1 : 0; border.color: Qt.rgba(1, 1, 1, .25); radius: Math.min(v.r.raio, width / 2, height / 2); opacity: v.r.cobre; color: Qt.rgba(raiz.painel.r, raiz.painel.g, raiz.painel.b, 1)
        Loader { anchors.centerIn: parent; active: v.visible; sourceComponent: Bolinha { ident: fo.ident; tam: E.tamIco(fo.width, fo.height, 120) } } } } }
