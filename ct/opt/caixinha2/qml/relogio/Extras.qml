import QtQuick
import ".."
import "../widgets" as W
import "../avisos"
import "Tempo.js" as T
// no descanso, embaixo da data: temporizador, alarme, contagem de avisos e o aviso que acabou de chegar.
// Chegou aviso: o relogio volta para o meio, a tela acende se estava apagada, e so entao o cartao aparece. Quando ele sai, a tela
// volta a apagar (relogio/descanso.py). O que pode aparecer e o tamanho: Ajustes > Notificacoes
Item { id: ex; property bool escuro; property color cor: "white"; property var a: null; property bool vista: false; property int vindos: 0
    property real teto: 560          // altura que o cartao pode ter
    signal chegando()
    readonly property var t: T.primeiro(tp.tempos)
    readonly property string tam: aj.v.notif_descanso_tam || aj.v.notif_tam || "m"
    readonly property real alto: vista ? 58 + ct.height : 34      // quanto ocupa agora: o relogio abre espaco
    readonly property bool cam: !!a && !!a.cam
    readonly property bool video: cam && aj.v.notif_pip
    Connections { target: descansa; function onMudou() { if (!descansa.aberto) { espera.stop(); ex.vista = false; ex.vindos = 0 } } }
    Connections { target: av
        function onChega(id, renova) {
            if (!descansa.aberto) return
            var n = av.lista.find(y => y.id === id), q = aj.v.notif_descanso; if (!n) return
            if (!renova) ex.vindos++
            if (q === "nada" || (q === "urgentes" && !n.cam)) return
            ex.chegando(); espera.novo = n; espera.interval = ex.escuro ? 720 : ex.vista ? 1 : 260; if (ex.escuro) descansa.desperta(); espera.restart() }
        function onAtualizou(id) { if (ex.vista && ex.a && ex.a.id === id) { var n = av.lista.find(y => y.id === id); if (n) ex.a = n } }
        function onRecolhe(id) { if (ex.a && ex.a.id === id) ex.vista = false }
        function onSome(id) { if (ex.a && ex.a.id === id) ex.vista = false } }
    Timer { id: espera; property var novo: null; onTriggered: { if (ex.vista && ex.a && ex.a.id !== novo.id) av.fora(ex.a.id); ex.a = novo; ex.vista = true; av.dentro(novo.id); some.interval = novo.cam ? aj.v.notif_segundos * 1000 : 9000; some.restart(); corre.restart() } }
    Timer { id: some; onTriggered: ex.vista = false }
    onVistaChanged: if (vista) apaga.stop(); else { apaga.restart(); if (a) av.fora(a.id) }
    Timer { id: apaga; interval: 1600; onTriggered: descansa.avisoSaiu() }
    component Ficha: Row { id: f; property string icone; property string texto; spacing: 6; visible: !!texto; Icone { text: f.icone; tam: 21; color: ex.cor; anchors.verticalCenter: parent.verticalCenter } Txt { text: f.texto; tam: 19; color: ex.cor } }
    Row { anchors.horizontalCenter: parent.horizontalCenter; spacing: 26; opacity: ex.escuro ? .8 : .95
        Ficha { icone: "hourglass_top"; texto: ex.t ? T.conta(T.resta(ex.t, raiz.agora)) : "" } Ficha { icone: "alarm"; texto: tp.proximo.hora ? (tp.proximo.dia === "hoje" ? "" : tp.proximo.dia + " ") + tp.proximo.hora : "" } Ficha { icone: "notifications"; texto: ex.vindos ? String(ex.vindos) : "" } }

    Rectangle { id: ct
        readonly property real quer: ({ p: 440, m: 560, g: 660 })[ex.tam] || 560
        width: Math.min(ex.width - 28, ex.video ? Math.min(quer, (ex.teto - pe.height - 16) * 16 / 9 + 16) : quer); height: ex.video ? vd.height + 8 + pe.height : pe.height
        anchors.horizontalCenter: parent.horizontalCenter; radius: 30; color: Qt.alpha(raiz.painel, .94); border.width: 1; border.color: Qt.rgba(1, 1, 1, .16); transformOrigin: Item.Top
        y: 48 + (ex.vista ? 0 : 46); opacity: ex.vista ? 1 : 0; scale: ex.vista ? 1 : .9; visible: opacity > 0
        Behavior on y { NumberAnimation { duration: ex.vista ? 460 : 260; easing.type: ex.vista ? Easing.OutBack : Easing.InCubic; easing.overshoot: .9 } }
        Behavior on scale { NumberAnimation { duration: ex.vista ? 420 : 260; easing.type: Easing.OutCubic } } Behavior on opacity { NumberAnimation { duration: 260 } }
        Loader { id: vd; active: ex.video && ct.visible; x: 8; y: 8; width: ct.width - 16; height: Math.round(width * 9 / 16); sourceComponent: W.Recorte { raio: 23; Rectangle { anchors.fill: parent; color: "#05070D" } Video { anchors.fill: parent; cam: ex.a && ex.a.cam || "" } } }
        Item { id: pe; readonly property real k: ex.tam === "g" ? 1.12 : ex.tam === "p" ? .9 : 1; width: parent.width; height: Math.max(56 * k, tx.height) + 34; y: ex.video ? vd.height + 8 : 0
            Bola { id: bl; a: ex.a || ({}); tam: 54 * pe.k; x: 20; anchors.verticalCenter: parent.verticalCenter; visible: !!ex.a }
            Column { id: tx; anchors.left: bl.right; anchors.leftMargin: 16; anchors.right: parent.right; anchors.rightMargin: 24; anchors.verticalCenter: parent.verticalCenter; spacing: 2
                readonly property bool esconde: !ex.cam && aj.v.notif_privado
                Txt { width: parent.width; tam: 21 * pe.k; font.weight: Font.DemiBold; text: !ex.a ? "" : tx.esconde ? ex.a.gnome : ex.a.titulo }
                Txt { width: parent.width; tam: 16.5 * pe.k; opacity: .8; maximumLineCount: 2; wrapMode: Text.Wrap; text: !ex.a ? "" : tx.esconde ? "Mensagem nova" : ex.a.texto || ex.a.gnome } } }
        // quanto falta para ele sair
        Rectangle { height: 3; radius: 2; x: 30; anchors.bottom: parent.bottom; anchors.bottomMargin: 6; color: raiz.realce; opacity: .8; property real q: 1; width: (ct.width - 60) * q; NumberAnimation on q { id: corre; running: false; from: 1; to: 0; duration: some.interval } } }
}
