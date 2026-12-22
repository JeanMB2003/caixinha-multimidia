import QtQuick
import ".."
// volume ou brilho mudou por tecla, voz ou Home Assistant: a barra aparece embaixo e some sozinha.
// No volume, com musica, o player vem junto. No brilho nunca
Rectangle {
    id: o
    property string tipo: "volume"
    property bool vista: false
    readonly property bool player: tipo !== "brilho" && !!cx.faixa.titulo && (!!cx.faixa.tocando || tipo === "musica")
    function mostra(t) { if (raiz.central && centralItem.temBarras) return; tipo = t; vista = true; some.restart() }
    Connections { target: acoes; function onBarra(t) { o.mostra(t) } }
    Timer { id: some; interval: 2600; onTriggered: if (bv.mexendo || bb.mexendo) restart(); else o.vista = false }
    width: player ? 520 : 380; height: col.height + 20; radius: 29; color: Qt.alpha(raiz.painel, .98); border.width: 1; border.color: Qt.rgba(1, 1, 1, .2)
    anchors.horizontalCenter: parent.horizontalCenter
    y: raiz.pe - height - 14 + (vista ? 0 : 24); Behavior on y { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
    opacity: vista ? 1 : 0; visible: opacity > 0; Behavior on opacity { NumberAnimation { duration: 180 } }
    MouseArea { anchors.fill: parent }
    Column { id: col; x: 10; y: 10; width: parent.width - 20; spacing: 10
        Item { visible: o.player; width: parent.width; height: 58
            Capinha { width: 58; height: 58; radius: 15 }
            Column { x: 72; width: parent.width - 72 - 164; anchors.verticalCenter: parent.verticalCenter
                Txt { width: parent.width; text: cx.faixa.titulo || ""; tam: 17; font.weight: Font.DemiBold } Txt { width: parent.width; text: cx.faixa.artista || ""; tam: 14; opacity: .8 } }
            Row { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 8
                Redondo { icone: "skip_previous"; tam: 46; onTocou: { acoes.faz("anterior") } } Redondo { icone: cx.faixa.tocando ? "pause" : "play_arrow"; destaque: true; tam: 46; onTocou: acoes.faz("play") } Redondo { icone: "skip_next"; tam: 46; onTocou: acoes.faz("proxima") } } }
        Volume { id: bv; visible: o.tipo !== "brilho"; width: parent.width }
        Brilho { id: bb; visible: o.tipo === "brilho"; width: parent.width } }
}
