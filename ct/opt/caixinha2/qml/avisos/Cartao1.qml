import QtQuick
import ".."
import "../widgets" as W
// um aviso que acabou de chegar, por cima do app. Pequeno (p), medio (m) ou grande (g); o pequeno cresce no primeiro toque
Rectangle { id: c
    property var a
    property string escolhido: "m"
    property bool aberto: false
    readonly property string tam: escolhido === "p" && (aberto || respondendo) ? "m" : escolhido
    readonly property bool mini: tam === "p"
    readonly property bool grande: tam === "g"
    readonly property real larg: mini ? 390 : grande ? 692 : 460
    property bool vista: false
    property bool respondendo: false
    readonly property bool vivo: !!a.cam && aj.v.notif_pip && !soMsg
    readonly property bool parado: respondendo || toque.pressed 
    property bool soMsg: false              // a camera ja esta na tela: basta dizer o que houve
    signal acabou(); signal cresceu()
    function sai() { vista = false; fim.start() }
    function responde() { respondendo = true; tempo.stop(); Qt.callLater(cp.foca) }
    function renova() { if (a.segundos) { tempo.restart(); corre.restart() } }
    width: parent ? parent.width : 692; height: (mini ? peq.height + 20 : col.height + 26); radius: mini ? 22 : 26; clip: true; color: Qt.alpha(raiz.painel, .98); border.width: 1; border.color: Qt.rgba(1, 1, 1, .16)
    opacity: vista ? Math.max(.2, 1 - Math.abs(x) / 500) : 0; Behavior on opacity { NumberAnimation { duration: 180 } }
    Behavior on x { enabled: !toque.drag.active; NumberAnimation { duration: 160 } }
    Component.onCompleted: { vista = true; renova() }
    Timer { id: tempo; interval: Math.max(1, c.a.segundos) * 1000; onTriggered: if (c.parado) restart(); else c.sai() }
    Timer { id: fim; interval: 200; onTriggered: c.acabou() }
    MouseArea { id: toque; anchors.fill: parent; drag.target: c; drag.axis: Drag.XAxis; onReleased: if (Math.abs(c.x) > 130) c.sai(); else c.x = 0; onCanceled: c.x = 0
        onClicked: { if (c.mini && !c.soMsg) { if (c.vivo) return c.cresceu(); c.aberto = true; c.renova(); return } if (c.a.cam) raiz.abreAviso(c.a); else if (c.a.app) { if (c.a.abre) av.usa(c.a.id, "default"); raiz.mostra(c.a.app, "cheia") } c.sai() } }
    // pequeno: uma linha so
    Row { id: peq; visible: c.mini; x: 10; y: 10; width: parent.width - 20; spacing: 12
        Loader { active: c.mini && c.vivo; visible: active; width: active ? 128 : 0; height: 72; sourceComponent: W.Recorte { raio: 14; Video { anchors.fill: parent; cam: c.a.cam } } }
        Bola { id: bp; visible: !c.vivo; a: c.a; tam: 42; anchors.verticalCenter: parent.verticalCenter }
        Column { width: peq.width - (c.vivo ? 140 : 54) - 50; anchors.verticalCenter: parent.verticalCenter
            Txt { width: parent.width; text: c.a.titulo; tam: 15; font.weight: Font.DemiBold }
            Txt { width: parent.width; text: c.soMsg ? "Toque para ver o momento" : c.a.texto; tam: 13; opacity: .82 } }
        Redondo { icone: "close"; tam: 38; onTocou: c.sai(); anchors.verticalCenter: parent.verticalCenter } }
    Column { id: col; visible: !c.mini; x: 14; y: 13; width: parent.width - 28; spacing: 11
        Row { width: parent.width; spacing: 12
            Bola { id: bl; a: c.a; tam: 46 }
            Column { width: parent.width - 46 - 24 - bts.width; anchors.verticalCenter: parent.verticalCenter
                Txt { width: parent.width; text: c.a.titulo; tam: c.grande ? 17 : 16; font.weight: Font.DemiBold }
                Txt { width: parent.width; text: c.a.texto; tam: 14; opacity: .82; maximumLineCount: c.respondendo ? 6 : 2; wrapMode: Text.Wrap } }
            Row { id: bts; spacing: 8; anchors.verticalCenter: parent.verticalCenter
                Redondo { icone: "close"; tam: 44; onTocou: c.sai() } } }
        // os botoes do app ficam no meio, embaixo
        Row { id: emb; readonly property var bs: c.respondendo ? [] : c.a.resp ? [["", "Responder"]] : c.a.acoes || []; visible: bs.length > 0; spacing: 10; anchors.horizontalCenter: parent.horizontalCenter
            Repeater { model: emb.bs; BotaoTexto { required property var modelData; required property int index; height: 44; width: Math.min((col.width - (emb.bs.length - 1) * 10) / emb.bs.length, Math.max(120, implicitWidth)); clip: true; texto: modelData[1]; icone: c.a.resp ? "reply" : ""; destaque: index === 0; onTocou: if (c.a.resp) c.responde(); else { av.usa(c.a.id, modelData[0]); c.sai() } } } }
        Row { visible: c.respondendo; spacing: 10; width: parent.width
            Campo { id: cp; width: parent.width - 120; dica: "Responder " + c.a.titulo; onPronto: s => { if (s) av.usa(c.a.id, "inline-reply", s); c.sai() } }
            BotaoTexto { width: 110; texto: "Enviar"; destaque: true; onTocou: { cp.larga(); if (cp.texto) av.usa(c.a.id, "inline-reply", cp.texto); c.sai() } } } }
    Rectangle { visible: c.a.segundos > 0 && !c.respondendo; height: 3; radius: 2; x: 26; anchors.bottom: parent.bottom; anchors.bottomMargin: 4; color: raiz.realce; opacity: .8; property real q: 1; width: (c.width - 52) * q
        NumberAnimation on q { id: corre; from: 1; to: 0; duration: Math.max(1, c.a.segundos) * 1000 } }
}
