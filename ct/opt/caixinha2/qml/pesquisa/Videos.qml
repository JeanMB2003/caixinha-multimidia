import QtQuick
import ".."
import "../avisos"
// resultados do YouTube, ali mesmo. tipo "musica" toca no YT Music; "video" abre o YouTube
Item { id: v; property string tipo: "musica"; signal abriu()
    readonly property bool mus1: tipo === "musica"
    readonly property var l: mus1 ? mus.resultados : pq.videos
    readonly property string estado: mus1 ? mus.estado : pq.videosEstado
    Rectangle { anchors.fill: parent; radius: 26; color: Qt.alpha(raiz.painel, .96); MouseArea { anchors.fill: parent } }
    GridView { id: gv; anchors.fill: parent; anchors.margins: 10; clip: true; boundsBehavior: Flickable.StopAtBounds; visible: !v.estado; model: v.l; readonly property int cols: width > 860 ? 2 : 1; cellWidth: width / cols; cellHeight: v.mus1 ? 84 : 116
        delegate: Item { id: q; required property var modelData; readonly property var d: modelData; width: gv.cellWidth; height: gv.cellHeight
            Rectangle { anchors.fill: parent; anchors.margins: 3; radius: 18; color: Qt.rgba(1, 1, 1, m.pressed ? .14 : 0) }
            MouseArea { id: m; anchors.fill: parent; onClicked: { if (v.mus1) mus.toca(q.d.id, true); else pq.abreVideo(q.d); v.abriu() } }
            Capao { id: cp; x: 10; width: v.mus1 ? 64 : 172; height: v.mus1 ? 64 : 97; cantos: 14; url: q.d.capa; anchors.verticalCenter: parent.verticalCenter
                Rectangle { visible: !v.mus1; anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 6; width: td.width + 12; height: 21; radius: 6; color: "#C0000000"; Txt { id: td; anchors.centerIn: parent; tam: 12.5; font.weight: Font.DemiBold; text: q.d.dur || "" } } }
            Column { x: cp.x + cp.width + 14; width: parent.width - x - (v.mus1 ? 64 : 14); anchors.verticalCenter: parent.verticalCenter; spacing: 3
                Txt { width: parent.width; text: q.d.t; tam: 16; font.weight: Font.DemiBold; wrapMode: Text.Wrap; maximumLineCount: v.mus1 ? 1 : 2 } Txt { width: parent.width; text: q.d.a || q.d.sub || ""; tam: 13.5; opacity: .75 } }
            Redondo { visible: v.mus1; icone: "queue_music"; tam: 44; anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter; onTocou: mus.toca(q.d.id, false) } } }
    Column { visible: !!v.estado; anchors.centerIn: parent; spacing: 14
        Txt { anchors.horizontalCenter: parent.horizontalCenter; tam: 17; text: ({ buscando: "Buscando…", nada: "Não achei nada", abrindo: "Abrindo o YT Music…", fechado: "O YT Music não abriu", erro: "A busca falhou, tente de novo" })[v.estado] || "" }
        BotaoTexto { visible: v.estado === "fechado"; anchors.horizontalCenter: parent.horizontalCenter; destaque: true; texto: "Abrir o YT Music"; onTocou: { v.abriu(); raiz.mostra("ytmusic", "cheia") } } } }
