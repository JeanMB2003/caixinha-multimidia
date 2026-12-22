import QtQuick
import ".."
import "../widgets" as W
// um app aberto: a ultima imagem dele em cima, icone e nome embaixo
Item { id: c
    property string ident
    property int uid
    readonly property var janela: { for (var i = 0; i < reps.count; i++) { var w = reps.itemAt(i); if (w && w.uid === uid) return w } return null }
    signal tocou()
    width: 210; height: 180; scale: m.pressed ? .96 : 1; Behavior on scale { NumberAnimation { duration: 120 } }
    W.Recorte { anchors.fill: parent; raio: 22
        Rectangle { anchors.fill: parent; color: raiz.painel }
        ShaderEffectSource { id: im; Connections { target: escolhe; function onVaziaChanged() { if (escolhe.vazia) im.scheduleUpdate() } } width: 210; height: 130; live: false; smooth: true; mipmap: true; sourceItem: c.janela ? c.janela.miolo : null
            sourceRect: c.janela ? Qt.rect(0, 0, c.janela.miolo.width, c.janela.miolo.width * 130 / 210) : Qt.rect(0, 0, 0, 0); textureSize: Qt.size(420, 260) }
        Rectangle { y: 130; width: 210; height: 50; color: Qt.rgba(1, 1, 1, .1) } }
    Bolinha { id: bo; ident: c.ident; tam: 32; x: 10; y: 139 }
    Txt { x: 52; y: 130; height: 50; width: 148; verticalAlignment: Text.AlignVCenter; tam: 15; font.weight: Font.DemiBold; text: raiz.app(c.ident) ? raiz.app(c.ident).nome : "" }
    MouseArea { id: m; anchors.fill: parent; onClicked: { abertura.nasce(c.ident, bo, "inicio"); c.tocou() } }
}
