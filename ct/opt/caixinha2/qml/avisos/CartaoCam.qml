import QtQuick
import ".."
import "../cameras"
import "../widgets" as W
// aviso de camera, com o mesmo desenho do app do Windows: imagem de ponta a ponta com etiquetas, rodape com a hora e a contagem.
// Quando o evento termina, a imagem vira a repeticao do que aconteceu. Com o mouse em cima ele nao fecha
Rectangle { id: k
    property var a
    property string escolhido: "m"
    readonly property bool grande: escolhido === "g"
    readonly property real larg: grande ? 692 : 460
    property bool vista: false
    property real resta: a.segundos || 12
    property int vez: 0
    property bool volta: false              // a repeticao esta na frente
    readonly property bool vendo: volta && rep.pronto      // ate a repeticao ter imagem, continua o ao vivo
    property bool semVolta: false           // a pessoa preferiu o ao vivo
    readonly property bool parado: hh.hovered || toque.pressed || luzes.aberta || (volta && !rep.pronto)
    readonly property color cor: "#FFC46B"
    signal acabou(); signal cresceu()
    function sai() { if (!vista) return; vista = false; fim.start() }
    function renova() { resta = a.segundos || 12; if (volta) { volta = false; rep.larga() } semVolta = false }
    function responde() {}
    function hora(t) { return Qt.formatTime(new Date(t * 1000), "HH:mm") }
    onAChanged: if (a.fim && !volta && !semVolta && !busca.running && vista) { busca.n = 0; busca.start() }
    width: parent ? parent.width : 460; height: im.height + pe.height + 4; radius: 26; color: Qt.alpha(raiz.painel, .98)
    opacity: vista ? Math.max(.2, 1 - Math.abs(x) / 500) : 0; Behavior on opacity { NumberAnimation { duration: 180 } }
    Behavior on x { enabled: !toque.drag.active; NumberAnimation { duration: 160 } }
    Component.onCompleted: vista = true
    Component.onDestruction: rep.larga()
    HoverHandler { id: hh; acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad }
    Timer { interval: 250; running: k.vista; repeat: true; onTriggered: if (!k.parado) { k.resta -= .25; if (k.resta <= 0) k.sai() } }
    Timer { interval: 12000; running: k.volta && !rep.pronto; onTriggered: { k.volta = false; k.semVolta = true; rep.larga() } }      // a gravacao nao veio
    Timer { id: fim; interval: 200; onTriggered: k.acabou() }
    // o Frigate leva uns segundos para fechar a gravacao: pergunta ate ela existir
    Timer { id: busca; property int n: 0; interval: 1500; repeat: true; triggeredOnStart: true; onTriggered: { if (++n > 12) return stop(); k.vez = -Math.floor(Math.random() * 1e8) - 1; gr.pedacos(k.vez, k.a.cam, k.a.inicio - 3, k.a.fim + 2) } }
    Connections { target: gr; function onPedacosChegaram(v, s) { if (v !== k.vez || !busca.running) return; var l = s ? JSON.parse(s) : []; if (!l.length || l[l.length - 1][1] < k.a.fim - .5) return
        busca.stop(); var de = Math.floor(k.a.inicio) - 3, ate = Math.ceil(k.a.fim) + 2; k.volta = true; k.resta = Math.max(k.resta, Math.min(30, ate - de + 1)); rep.abre(gr.url("/vod/" + k.a.cam + "/start/" + de + "/end/" + ate + "/master.m3u8"), de, l) } }
    MouseArea { id: toque; anchors.fill: parent; drag.target: k; drag.axis: Drag.XAxis; onReleased: if (Math.abs(k.x) > 130) k.sai(); else k.x = 0; onCanceled: k.x = 0; onClicked: { raiz.abreAviso(k.a); k.sai() } }
    component Etiqueta: Rectangle { id: e; property string texto; property string icone; property color fundo: "#CC0A0F1C"; property color tinta: "white"; property bool ponto: false; width: re.width + 20; height: 28; radius: 14; color: fundo
        Row { id: re; anchors.centerIn: parent; spacing: 6; Rectangle { visible: e.ponto; width: 8; height: 8; radius: 4; color: "#FF6B5E"; anchors.verticalCenter: parent.verticalCenter } Icone { visible: !!e.icone; text: e.icone; tam: 17; color: e.tinta; anchors.verticalCenter: parent.verticalCenter } Txt { text: e.texto; tam: 13; font.weight: Font.DemiBold; color: e.tinta; anchors.verticalCenter: parent.verticalCenter } } }
    Item { id: im; x: 2; y: 2; width: parent.width - 4; height: Math.round(width * 9 / 16)
        W.Recorte { anchors.fill: parent; raio: 24; Rectangle { anchors.fill: parent; color: "#05070D" } Video { anchors.fill: parent; cam: k.a.cam || ""; visible: !k.vendo } Replay { id: rep; anchors.fill: parent; visible: k.vendo; onFalhou: { k.volta = false; rep.larga() } } }
        Row { x: 12; y: 12; spacing: 6; Etiqueta { ponto: !k.vendo; texto: k.vendo ? "Replay " + k.hora(k.a.inicio) : "Ao vivo"; fundo: k.vendo ? raiz.realce : "#CC0A0F1C"; tinta: k.vendo ? raiz.sobreRealce : "white" } Etiqueta { visible: !!texto && !k.volta; texto: k.a.titulo.split(" · ")[0]; icone: k.a.icone; fundo: k.cor; tinta: "#2B1A00" } }
        Row { anchors.right: parent.right; anchors.rightMargin: 12; y: 12; spacing: 8; Bot { icone: "open_in_full"; tam: 42; onTocou: { raiz.abreCamera(k.a.cam); k.sai() } } Bot { icone: "close"; tam: 42; onTocou: k.sai() } } }
    Column { id: pe; anchors.top: im.bottom; width: parent.width; topPadding: 12; bottomPadding: 16; spacing: 12
        Column { x: 18; width: parent.width - 36
            Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: k.a.titulo; tam: 17; font.weight: Font.DemiBold }
            Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; tam: 13; opacity: .8; text: (k.volta ? "Durou " + Math.max(1, Math.round(k.a.fim - k.a.inicio)) + " s" : k.a.inicio ? k.hora(k.a.inicio) : "Agora") + (hh.hovered ? " · fica aberto com o mouse em cima" : " · fecha em " + Math.max(0, Math.ceil(k.resta)) + " s") } }
        Row { anchors.horizontalCenter: parent.horizontalCenter; spacing: 10
            BotaoTexto { height: 44; icone: k.volta ? "videocam" : "open_in_full"; texto: k.volta ? "Ao vivo" : "Abrir"; destaque: true; onTocou: if (k.volta) { k.semVolta = true; k.volta = false; rep.larga(); k.resta = k.a.segundos || 12 } else { raiz.abreAviso(k.a); k.sai() } }
            BotaoTexto { height: 44; visible: k.volta; icone: "download"; texto: "Salvar"; onTocou: gr.trecho(k.a.cam, k.a.inicio - 3, k.a.fim + 3) }
            BotaoTexto { height: 44; visible: !k.volta; icone: "lightbulb"; texto: "Luz"; onTocou: { var l = (aj.v.notif_luz || {})[k.a.cam]; if (l) acoes.faz("acende", l); else luzes.aberta = !luzes.aberta } }
            BotaoTexto { height: 44; icone: "snooze"; texto: "1 hora"; onTocou: { av.silencia(k.a.cam, 60); k.sai() } } }
        // na primeira vez pergunta qual e a luz dessa camera, e guarda
        Column { id: luzes; property bool aberta: false; visible: aberta; x: 18; width: parent.width - 36; spacing: 8
            Txt { text: "Qual luz fica nessa câmera?"; tam: 14; opacity: .8 }
            Flow { width: parent.width; spacing: 8; Repeater { model: luzes.aberta ? Object.values(raiz.aparelhos).filter(x => x.dom === "light" || x.dom === "switch").slice(0, 14) : []
                BotaoTexto { required property var modelData; height: 42; texto: modelData.nome; onTocou: { var m = Object.assign({}, aj.v.notif_luz || {}); m[k.a.cam] = modelData.id; aj.muda("notif_luz", m); luzes.aberta = false; acoes.faz("acende", modelData.id) } } } } } }
    Rectangle { anchors.fill: parent; radius: parent.radius; color: "transparent"; border.width: 2; border.color: k.cor }
}
