import QtQuick
import "pecas"
import "avisos"
// busca de musica por cima de tudo: a lupa do player abre aqui, sem passar pela central
Item { id: b; property bool aberta: false
    anchors.fill: parent; visible: opacity > 0; opacity: aberta ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 170 } }
    function abre() { cp.texto = ""; mus.busca(""); raiz.central = false; raiz.gaveta = false; aberta = true; cp.foca() }
    Connections { target: raiz; function onVersaoChanged() { if (b.aberta) b.fecha() } }
    function fecha() { aberta = false; cp.larga() }
    Rectangle { anchors.fill: parent; color: Qt.rgba(0, 0, 0, .55) }
    MouseArea { anchors.fill: parent; onClicked: b.fecha(); onWheel: {} }
    Item { id: cx1; x: 30; width: parent.width - 60; height: parent.height; y: b.aberta ? 0 : -26; Behavior on y { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
        Rectangle { id: topo; y: 80; width: parent.width; height: 68; radius: 26; color: Qt.alpha(raiz.painel, .98); border.width: 1; border.color: Qt.rgba(1, 1, 1, .18)
            MouseArea { anchors.fill: parent }
            Campo { id: cp; x: 10; y: 10; width: parent.width - 76; icone: "search"; dica: "Música ou artista"; onPronto: s => mus.busca(s); onEscreveu: esp.restart() }
            Redondo { icone: "close"; tam: 48; x: parent.width - 58; y: 10; onTocou: b.fecha() } }
        Timer { id: esp; interval: 600; onTriggered: if (cp.texto.trim().length > 1) mus.busca(cp.texto); else mus.busca("") }
        Rectangle { y: 160; width: parent.width; height: Math.min(lv.contentHeight + 56, raiz.pe - y - 14); visible: mus.resultados.length > 0 && !mus.estado; radius: 26; color: topo.color; border.width: 1; border.color: Qt.rgba(1, 1, 1, .18)
            MouseArea { anchors.fill: parent }
            Txt { x: 20; y: 14; tam: 13; opacity: .75; text: "Toque para tocar agora. O botão do lado põe na fila." }
            ListView { id: lv; x: 12; y: 42; width: parent.width - 24; height: parent.height - 54; clip: true; boundsBehavior: Flickable.StopAtBounds; model: mus.resultados
                delegate: Rectangle { id: r; required property var modelData; width: lv.width; height: 66; radius: 14; color: mr.pressed ? Qt.rgba(1, 1, 1, .12) : "transparent"
                    MouseArea { id: mr; anchors.fill: parent; onClicked: { mus.toca(r.modelData.id, true); b.fecha() } }
                    Capao { x: 8; width: 50; height: 50; cantos: 12; url: r.modelData.capa; anchors.verticalCenter: parent.verticalCenter }
                    Column { x: 72; width: parent.width - 72 - 64; anchors.verticalCenter: parent.verticalCenter; Txt { width: parent.width; text: r.modelData.t; tam: 16; font.weight: Font.DemiBold } Txt { width: parent.width; text: r.modelData.a; tam: 13; opacity: .75 } }
                    Redondo { icone: "queue_music"; tam: 44; anchors.right: parent.right; anchors.rightMargin: 8; anchors.verticalCenter: parent.verticalCenter; onTocou: mus.toca(r.modelData.id, false) } } } }
        Rectangle { y: 160; width: parent.width; height: ce.height + 32; visible: !!mus.estado; radius: 26; color: topo.color; border.width: 1; border.color: Qt.rgba(1, 1, 1, .18)
            Column { id: ce; y: 16; width: parent.width; spacing: 12
                Txt { anchors.horizontalCenter: parent.horizontalCenter; text: ({ buscando: "Buscando…", nada: "Não achei nada", abrindo: "Abrindo o YT Music…", fechado: "O YT Music não abriu", erro: "A busca falhou, tente de novo" })[mus.estado] || "" }
                BotaoTexto { visible: mus.estado === "fechado"; anchors.horizontalCenter: parent.horizontalCenter; texto: "Abrir o YT Music"; destaque: true; onTocou: { b.fecha(); raiz.mostra("ytmusic", "cheia") } } } } }
}
