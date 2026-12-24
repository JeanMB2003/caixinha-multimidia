import QtQuick
import ".."
import "../pecas"
import "../avisos"
Item { id: p
    Component.onCompleted: Qt.callLater(cp.foca)
    Campo { id: cp; width: p.width; icone: "search"; dica: "Música ou artista"; onPronto: s => mus.busca(s); onEscreveu: esp.restart() }
    Timer { id: esp; interval: 700; onTriggered: if (cp.texto.length > 2) mus.busca(cp.texto) }
    Column { visible: !mus.resultados.length || !!mus.estado; anchors.centerIn: parent; spacing: 14
        Txt { anchors.horizontalCenter: parent.horizontalCenter; opacity: .75; text: ({ buscando: "Buscando…", nada: "Não achei nada", abrindo: "Abrindo o YT Music…", fechado: "O YT Music não abriu", erro: "A busca falhou, tente de novo" })[mus.estado] || "" }
        BotaoTexto { visible: mus.estado === "fechado"; anchors.horizontalCenter: parent.horizontalCenter; texto: "Abrir o YT Music"; destaque: true; onTocou: { raiz.central = false; raiz.mostra("ytmusic", "cheia") } } }
    Rola { visible: !mus.estado; y: 60; width: p.width; height: p.height - 60
        Caixa { visible: mus.resultados.length > 0; Repeater { model: mus.resultados
            Item { id: r; required property var modelData; width: parent.width; height: 66; Rectangle { visible: r.y > 1; width: parent.width; height: 1; color: Qt.rgba(1, 1, 1, .1) }
                Capao { width: 48; height: 48; cantos: 12; url: r.modelData.capa; anchors.verticalCenter: parent.verticalCenter }
                Column { x: 60; width: parent.width - 60 - 104; anchors.verticalCenter: parent.verticalCenter; Txt { width: parent.width; text: r.modelData.t; tam: 15; font.weight: Font.DemiBold } Txt { width: parent.width; text: r.modelData.a; tam: 13; opacity: .75 } }
                Row { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 8; Redondo { icone: "queue_music"; tam: 44; onTocou: mus.toca(r.modelData.id, false) } Redondo { icone: "play_arrow"; destaque: true; tam: 44; onTocou: { cp.larga(); mus.toca(r.modelData.id, true) } } } } } } } }
