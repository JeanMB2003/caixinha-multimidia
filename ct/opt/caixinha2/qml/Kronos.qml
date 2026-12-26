import QtQuick
import "Kronos.js" as F
// a voz: faixa embaixo, luz que corre, a palavra falada em destaque, X na borda. Resposta comprida e sem cartao ocupa a tela toda, como um teleprompter.
// O que aparece em cima da faixa (previsao, paginas) e o RespostaVoz.qml
Item {
    id: k
    property var v: cx.voz
    property real fechada: 0
    property bool fica: false       // acabou de falar, e o cartao ainda espera a pessoa ler
    property bool aberto: fica || v.estado !== "parado" && !(fechada && (v.estado !== "ouvindo" || v.em < fechada + 1.5))
    property var m: ({ estado: "ouvindo" })      // o que esta desenhado. Ao fechar nao muda mais: a faixa desce inteira, com o texto e a luz como estavam
    property bool acabou: false                 // falou tudo, e o cartao ainda espera
    readonly property string mostra: m.estado
    onVChanged: {
        if (v.estado !== "parado") {
            if (fechada && v.estado === "ouvindo" && v.em >= fechada + 1.5) fechada = 0
            if (!fechada) { m = v; acabou = false; fica = v.estado === "respondendo" && temCartao; some.stop() } }
        else { fechada = 0; if (fica) { acabou = true; if (!some.running) some.start() } } }
    property bool leu: false; onAbertoChanged: if (aberto) { leu = false; inteira = true }
    Timer { id: some; interval: k.leu ? 45000 : 6000; onTriggered: k.fica = false }
    function lendo() { leu = true; if (some.running) some.restart() }      // tocou no cartao: da tempo de ler
    function fecha() { fechada = v.estado === "parado" ? 0 : Date.now() / 1000; fica = false; some.stop(); if (v.estado !== "parado") cx.calaKronos() }

    property bool erro: mostra === "erro"
    readonly property bool responde: mostra === "respondendo"
    property var aviso: m.aviso || ({})
    readonly property var cartao: m.cartao || ({})
    readonly property bool temCartao: !!cartao.tipo
    readonly property bool procura: mostra === "pensando" && m.etapa === "procurando"
    readonly property bool tudo: responde && !temCartao && (m.resposta || "").length > 170
    property string titulo: erro && aviso.titulo ? aviso.titulo : procura ? "Só um instante" : !erro && !responde && etapas[m.etapa] ? etapas[m.etapa] : erro ? (m.fala ? "Algo deu errado" : "Não entendi") : ({ ouvindo: "Ouvindo", pensando: "Só um instante", respondendo: m.nome || "Quíron" })[mostra] || ""
    property var etapas: ({ entendendo: "Entendendo" })

    property var pal: (m.resposta || "").split(" ")
    readonly property var frases: F.frases(pal)
    readonly property int i: acabou ? pal.length : m.i === undefined ? -1 : m.i
    readonly property int agora: i < 0 ? -1 : F.frase(frases, i)
    readonly property int dia: temCartao && cartao.dias && responde ? F.dia(pal, i, frases[agora], cartao.dias) : -1
    function esc(s) { return s.replace(/&/g, "&amp;").replace(/</g, "&lt;") }
    function trecho(a, b) { return esc(pal.slice(a, b).join(" ")) }
    property string texto: erro && aviso.texto ? aviso.texto : erro ? (m.fala ? "Tente de novo daqui a pouco." : "Chame de novo e fale mais perto.") : !responde ? (procura ? "" : esc(m.fala || (mostra === "ouvindo" ? "Pode falar" : "")))
        : agora < 0 ? esc(m.resposta || "") : [[0, i, c("kDita")], [i, i + 1, "#ffffff"], [i + 1, pal.length, c("kApagada")]].filter(p => p[0] < p[1] && p[0] < pal.length).map(p => "<font color='" + p[2] + "'>" + trecho(p[0], p[1]) + "</font>").join(" ")      // palavra por palavra, sem negrito: a linha nao pode mudar de lugar no meio da fala
    function c(n) { return n === "kApagada" ? String(Qt.tint(c("kFundo"), "#7affffff")) : cx.cores[n] || "#4A1030" }
    readonly property real cabe: tudo ? k.height - tx0.y - 60 : 176
    readonly property real altura: tudo && parent ? parent.height : 30 + tt.height + (dis.visible ? 6 + dis.height : 0) + (tx.text ? 8 + Math.min(tx.height, 176) : 0) + 32 + 20
    // quanto da faixa aparece, do pe da tela para cima. Um movimento so: abrir, crescer, encolher e fechar nunca disputam, e o pe nunca descola
    property real aparece: -50
    property bool inteira: true      // abrindo: sobe inteira, sem esticar
    readonly property real alvo: aberto ? altura : -50
    onAlvoChanged: {
        anda.stop(); anda.to = alvo; anda.easing.type = aberto ? Easing.OutCubic : Easing.InOutQuad
        anda.duration = aberto ? 360 : 340 + 320 * Math.min(1, Math.max(0, aparece) / Math.max(1, parent.height)); anda.start() }      // tela cheia tem mais caminho: desce em mais tempo
    NumberAnimation { id: anda; target: k; property: "aparece"; onFinished: if (k.aberto) k.inteira = false }
    height: inteira || !aberto ? Math.max(altura, aparece) : Math.max(20, aparece)
    y: parent.height - aparece
    visible: y < parent.height + 45
    opacity: descansa.escuro ? .5 : 1; Behavior on opacity { NumberAnimation { duration: 400 } }
    Rectangle { anchors.fill: parent; color: k.c("kFundo") }
    MouseArea { anchors.fill: parent }
    Txt { id: tt; x: 44; y: k.tudo ? 64 : 30; width: parent.width - 170; text: k.titulo; tam: 22; color: k.c("kRotulo") }
    // o que a pessoa disse, menor, enquanto ele procura ou responde
    Item { id: dis; visible: (k.responde || k.procura) && !!k.m.fala; x: 44; y: tt.y + tt.height + (k.tudo ? 14 : 6); width: k.width - 88; height: 28
        Icone { text: "person"; tam: 20; opacity: .8; anchors.verticalCenter: parent.verticalCenter }
        Txt { x: 28; width: parent.width - 28; anchors.verticalCenter: parent.verticalCenter; maximumLineCount: 1; tam: k.tudo ? 21 : 18; opacity: .8; text: k.m.fala || "" } }
    Item { id: tx0; x: 44; y: 8 + (dis.visible ? dis.y + dis.height + (k.tudo ? 26 : 0) : tt.y + tt.height); width: k.width - 88; height: k.cabe; clip: true
        readonly property real linha: k.tudo ? 62 : 44
        Text { id: tx; width: parent.width; wrapMode: Text.WordWrap; textFormat: Text.StyledText; text: k.texto; color: k.c("kLuz"); font.family: "Noto Sans"; font.pixelSize: k.tudo ? 44 : 32; lineHeight: tx0.linha; lineHeightMode: Text.FixedHeight
            y: height <= tx0.height || k.agora < 0 ? 0 : -Math.max(0, Math.min(height - tx0.height, ate.height - tx0.linha - tx0.height * (k.tudo ? .28 : .01))); Behavior on y { NumberAnimation { duration: 450; easing.type: Easing.OutCubic } } }
        // onde comeca a linha da palavra de agora: a mesma fala, so ate ela
        Text { id: ate; visible: false; width: parent.width; wrapMode: Text.WordWrap; textFormat: Text.StyledText; font: tx.font; lineHeight: tx0.linha; lineHeightMode: Text.FixedHeight; readonly property var f: k.frases[Math.min(k.agora, k.frases.length - 1)]
            text: !k.responde || k.agora < 0 || !f ? "" : k.trecho(0, tx0.height > 170 && (f[1] - f[0]) < 16 ? f[0] + 1 : Math.max(f[0], Math.min(k.i, f[1] - 1)) + 1) } }
    Rectangle { width: parent.width; height: 20; anchors.bottom: parent.bottom; color: k.erro && !k.aviso.leve ? "#BA7517" : k.c("kFaixa")
        Rectangle { id: luz; visible: !k.erro; opacity: k.acabou ? 0 : 1; Behavior on opacity { NumberAnimation { duration: 260 } } height: 20; radius: 10; color: k.c("kLuz"); property real f: 0; NumberAnimation on f { running: k.visible; from: 0; to: 6283.185; duration: 6283185 }
            property real larg: k.mostra === "ouvindo" ? .30 + .16 * Math.sin(f * 2.9) : k.mostra === "pensando" ? .22 : .58 + .2 * Math.sin(f * 6.3) * (.7 + .3 * Math.sin(f * 2.1))
            width: k.width * larg; x: k.width / 2 - width / 2 + (k.mostra === "pensando" ? k.width * .36 * Math.sin(f * 3.6) : 0) } }
    Rectangle { width: 72; height: 72; radius: 36; x: k.width - 96; y: k.tudo ? 40 : -36; color: k.c("kFundo"); border.width: 2; border.color: Qt.alpha(k.c("kRotulo"), .55)
        Icone { text: "close"; tam: 34; color: k.c("kLuz"); anchors.centerIn: parent }
        MouseArea { anchors.fill: parent; anchors.margins: -8; onClicked: k.fecha() } }
}
