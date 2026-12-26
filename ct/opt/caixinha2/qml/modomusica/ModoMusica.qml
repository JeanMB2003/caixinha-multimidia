import QtQuick
import ".."
import "../widgets" as W
// Modo Musica: quatro cenas que acompanham o som, nas cores da capa. Um toque mostra os botoes, arrastar para o lado troca a cena.
// Um numero para cada coisa que se mexe (os mesmos do mockup); o shader (cenas.glsl) e o que fica por cima so desenham o que esta aqui.
Item { id: m
    readonly property var nomes: ["Disco", "Montanhas", "Barras", "Líquido"]
    readonly property bool dt: raiz.paisagem
    readonly property real k: dt ? width / 960 : width / 405
    property bool quer: false                      // a pessoa quer ele aberto (na saida ja e falso)
    readonly property bool cobre: en >= 1          // nada atras precisa ser desenhado
    readonly property bool toca: !!cx.faixa.tocando
    property real en: 0; property int cena: 0; property int cenb: 0; property real mx: 0; property int depois: -1
    property real cor: 1; property real vida: 1; property real sobe: 0; property real inch: 1; property real ct: 0; property real troca: 1; property real nomeV: 0
    property real t: 0; property real giro: 0; property real bx: 0; property real hAc: 0; property vector4d on: Qt.vector4d(-9, -9, -9, 0); property int qual: 0
    property bool escolhe: false                   // a fileira das cenas, no botao de ajuste
    property bool quieto: false                    // pausado ha um tempo: a imagem fica, sem gastar nada
    anchors.fill: parent; visible: en > 0; enabled: quer

    function fase(x, a, b) { return Math.max(0, Math.min(1, (x - a) / (b - a))) }
    function io(x) { return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2 }
    function saiO(x) { return 1 - Math.pow(1 - x, 3) }
    function mist(a, b) { var x = Qt.color(a), y = Qt.color(b), q = troca; return Qt.vector4d(x.r + (y.r - x.r) * q, x.g + (y.g - x.g) * q, x.b + (y.b - x.b) * q, 1) }

    // ---- abrir e fechar. De onde: a capa que a pessoa tocou; aberto de longe, nasce do pe da tela
    property var origem: null
    property rect de: Qt.rect(0, 0, 80, 80); property real deRaio: 14
    function abre(item) {
        if (quer || !cx.faixa.titulo) return
        if (descansa.aberto) { if (aj.v.pin && aj.v.pin_descanso) return; descansa.fecha() }
        origem = null; saindo.stop(); fimSaida.stop()
        if (item && item.width > 0) { var a = item.mapToItem(raiz, 0, 0), b = item.mapToItem(raiz, item.width, item.height); var l0 = Math.min(b.x - a.x, b.y - a.y); de = Qt.rect((a.x + b.x - l0) / 2, (a.y + b.y - l0) / 2, l0, l0); deRaio = item.raio || item.radius || 14; origem = item }
        else { var l = 92; de = Qt.rect((width - l) / 2, height - l - 40, l, l); deRaio = 18 }
        raiz.gaveta = false; raiz.mais = false; raiz.bandeja = false; raiz.guardados = false; raiz.teclado = false
        if (en <= 0) { cena = 0; mx = 0; depois = -1; ct = 0; nomeV = 0; sobe = 0; inch = 1; t = 0; hAc = 0; on = Qt.vector4d(-9, -9, -9, 0); vida = toca ? 1 : 0; cor = toca ? 1 : .12; troca = 1; escolhe = false; tit = cx.faixa.titulo; art = cx.faixa.artista || ""; novoTit = tit; novoArt = art; capaDe.url = capaPara.url = cx.faixa.capa || ""; mm.capa(cx.faixa.capa || "", cx.faixa.titulo) }
        quer = true; quieto = false; entrando.duration = 1150 * (1 - en); entrando.start(); mm.aberto = true; mm.cena = cena; esconde(true)
        raiz.central = false }
    function esconde(sim) { try { if (origem) origem.opacity = sim ? 0 : 1 } catch (e) { origem = null } }
    // sai pelo disco: e ele que volta a ser a capa
    function sai() { if (!quer) return; quer = false; mm.aberto = false; escolhe = false; ct = 0; nomeV = 0; quieto = false; if (cena !== 0 || mx > 0) { troca0(); fimSaida.interval = 870 } else fimSaida.interval = 1; fimSaida.start() }
    function troca0() { if (mx > 0) { depois = 0; return } cenb = 0; muda.start() }
    // na hora, sem passagem: entrou o descanso ou outra tela
    function fecha() { entrando.stop(); saindo.stop(); fimSaida.stop(); muda.stop(); quer = false; mm.aberto = false; en = 0; mx = 0; esconde(false) }
    NumberAnimation { id: entrando; target: m; property: "en"; to: 1; duration: 1150; onFinished: if (m.quer && !m.toca) m.ct = 1 }
    Timer { id: fimSaida; onTriggered: { saindo.duration = 900 * m.en; saindo.start() } }
    NumberAnimation { id: saindo; target: m; property: "en"; to: 0; onFinished: m.esconde(false) }
    Connections { target: descansa; function onMudou() { if (descansa.aberto && m.en > 0) m.fecha() } }

    // ---- cenas
    function vaiCena(n) { n = ((n % 4) + 4) % 4; if (!quer) return; if (en < 1 || mx > 0) { depois = n; return } if (n === cena) return; cenb = n; mm.cena = n; quieto = false; muda.start(); nomeV = 1; someNome.restart() }
    NumberAnimation { id: muda; target: m; property: "mx"; from: .0001; to: 1; duration: 850; easing.type: Easing.InOutCubic; onFinished: { m.cena = m.cenb; m.mx = 0; m.proxCena() } }
    function proxCena() { var d = depois; depois = -1; if (d >= 0 && d !== cena) { if (quer) vaiCena(d); else troca0() } }
    onEnChanged: if (en >= 1) Qt.callLater(proxCena)
    Timer { id: someNome; interval: 1500; onTriggered: m.nomeV = 0 }
    Behavior on nomeV { NumberAnimation { duration: m.nomeV > .5 ? 350 : 260; easing.type: Easing.OutCubic } }
    Behavior on ct { NumberAnimation { duration: 360; easing.type: Easing.OutCubic } }
    Timer { id: someBotoes; interval: 5000; running: m.quer && m.toca && m.ct >= 1 && !barraT.mexendo && !m.escolhe; onTriggered: m.ct = 0 }

    // ---- pausar: as barras caem, o disco freia e a cor se apaga. Ao voltar, tudo acende junto
    onTocaChanged: if (en > 0) { quieto = false; anVida.stop(); anCor.stop(); anVida.to = toca ? 1 : 0; anVida.duration = toca ? 420 : 620; anCor.to = toca ? 1 : .12; anCor.duration = toca ? 420 : 900; anVida.start(); anCor.start(); if (quer && en >= 1) ct = toca ? 0 : 1; if (toca) { onda(.05); incha.alto = 1.05; incha.ida = 140; incha.volta = 500; incha.restart() } }
    NumberAnimation { id: anVida; target: m; property: "vida"; easing.type: Easing.OutCubic } NumberAnimation { id: anCor; target: m; property: "cor"; easing.type: Easing.OutCubic }
    SequentialAnimation { id: incha; property real alto: 1.05; property int ida: 140; property int volta: 500
        NumberAnimation { target: m; property: "inch"; to: incha.alto; duration: incha.ida; easing.type: Easing.OutCubic } NumberAnimation { target: m; property: "inch"; to: 1; duration: incha.volta; easing.type: Easing.OutBack; easing.overshoot: 1.2 } }
    Timer { interval: 2600; running: m.en >= 1 && !m.toca && !m.quieto; onTriggered: m.quieto = true }

    // ---- avisos: a cena sobe e encolhe um pouco para dar lugar
    readonly property bool temAviso: quer && raiz.avisosItem.quantos > 0
    onTemAvisoChanged: { anSobe.stop(); anSobe.to = temAviso ? 1 : 0; anSobe.duration = temAviso ? 520 : 360; anSobe.easing.type = temAviso ? Easing.OutBack : Easing.InOutCubic; anSobe.start() }
    NumberAnimation { id: anSobe; target: m; property: "sobe"; easing.overshoot: 1.2 }
    readonly property real chaoAviso: height - (dt ? 36 + 84 * ct : 112 + 78 * ct + (escolhe ? 44 : 0)) * k      // pe dos avisos

    // ---- proxima musica: as cores escorrem de uma capa para a outra; o nome sobe e da lugar ao novo
    property string tit; property string art; property string novoTit; property string novoArt; property bool virou: false      // virou: qual das duas capas e a de agora
    readonly property Capa2 capaDe: virou ? kb : ka; readonly property Capa2 capaPara: virou ? ka : kb
    Capa2 { id: ka } Capa2 { id: kb }
    Connections { target: cx; enabled: m.en > 0
        function onMusicaMudou() { var f = cx.faixa; if (!f.titulo) return m.quer ? m.sai() : undefined
            if (f.titulo === m.novoTit && (f.artista || "") === m.novoArt && (f.capa || "") === m.capaPara.url) return
            if (m.troca < 1) return espera.restart()      // outra ja esta passando
            if (f.titulo === m.novoTit) { m.capaPara.url = f.capa || ""; m.capaDe.url = f.capa || ""; mm.capa(f.capa || "", f.titulo); return }      // a capa chegou depois do nome
            m.tit = m.novoTit; m.art = m.novoArt; m.virou = !m.virou; m.troca = 0; m.novoTit = f.titulo; m.novoArt = f.artista || ""; m.capaPara.url = f.capa || ""; mm.capa(f.capa || "", f.titulo); m.quieto = false; ver.n = 0; ver.start() } }
    Timer { id: espera; interval: 300; onTriggered: cx.musicaMudou() }
    Timer { id: ver; property int n: 0; interval: 60; repeat: true; onTriggered: if (m.capaPara.pronta && n > 1 || ++n > 20) { stop(); passa.start(); m.onda(0); incha.alto = .9; incha.ida = 170; incha.volta = 620; incha.restart() } }
    NumberAnimation { id: passa; target: m; property: "troca"; from: 0; to: 1; duration: 1100; easing.type: Easing.InOutCubic }
    Connections { target: mm; function onPronta(u, c) { if (u === ka.url) ka.cores = c; if (u === kb.url) kb.cores = c }
        function onGrande(u, g) { if (u === ka.url) ka.maior = g; if (u === kb.url) kb.maior = g } }

    // ---- o som. So corre com a tela aberta e tocando
    Binding { target: mm; property: "escutando"; value: m.en > 0 && m.toca }
    function onda(d) { var v = [on.x, on.y, on.z]; v[qual++ % 3] = t + d; on = Qt.vector4d(v[0], v[1], v[2], 0) }
    FrameAnimation { running: m.en > 0 && !m.quieto
        onTriggered: { var d = Math.min(.05, frameTime || .0167); m.t += d * (.1 + .9 * m.vida); m.giro += d * .4 * m.vida
            var r = mm.passo(d, m.vida); if (r.length) { som.m0 = r[0]; som.m1 = r[1]; som.m2 = r[2]; som.m3 = r[3]; som.m4 = r[4]; som.m5 = r[5]; som.m6 = r[6]; som.m7 = r[7]; m.bx = r[8]; if (r[9]) m.onda(0) }
            if (m.cena !== 1 && !(m.mx > 0 && m.cenb === 1) && m.t > 3) return          // so as montanhas usam a historia; nos primeiros segundos ela enche
            m.hAc += d * m.vida; var n = 0; while (m.hAc > .045) { m.hAc -= .045; n++ } if (n) { hE.anda = n; hist.scheduleUpdate() } } }
    ShaderEffect { id: som; width: 64; height: 2; visible: false; layer.enabled: true; layer.smooth: true; layer.textureSize: Qt.size(64, 2); blending: false; fragmentShader: "som.qsb"
        property matrix4x4 m0: nada; property matrix4x4 m1: nada; property matrix4x4 m2: nada; property matrix4x4 m3: nada; property matrix4x4 m4: nada; property matrix4x4 m5: nada; property matrix4x4 m6: nada; property matrix4x4 m7: nada
        readonly property matrix4x4 nada: Qt.matrix4x4(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0) }
    ShaderEffect { id: hE; width: 64; height: 48; visible: false; blending: false; fragmentShader: "historia.qsb"; property real anda: 1; property variant antes: hist; property variant somT: som }
    ShaderEffectSource { id: hist; width: 64; height: 48; visible: false; sourceItem: hE; recursive: true; live: false; smooth: true; textureSize: Qt.size(64, 48) }

    // ---- a tela
    Rectangle { anchors.fill: parent; color: "black"; opacity: .6 * m.fase(m.en, 0, .7); visible: m.en < 1 }
    readonly property real rev: io(fase(en, .22, 1)); readonly property point meio: Qt.point(width / 2, height * (dt ? .47 : .44)); readonly property real raioD: (dt ? 132 : 136.5) * k
    ShaderEffect { id: g; anchors.fill: parent; visible: m.en > .2; blending: m.en < 1; fragmentShader: "cenas.qsb"
        // desenha em todos os pontos da tela. fino: fracao deles, so para uma placa de video fraca
        readonly property real fino: aj.v.modo_musica_fino || 1      // pontos
        readonly property vector2d pontos: { var e = raiz.scale * Screen.devicePixelRatio * fino; return Qt.vector2d(Math.round(width * e), Math.round(height * e)) }
        layer.enabled: fino < 1; layer.smooth: true; layer.textureSize: Qt.size(pontos.x, pontos.y)
        property real t: m.t; property real bx: m.bx; property real cena: m.cena; property real cenb: m.cenb; property real mx: m.mx; property real ha: 1 - m.hAc / .045; property real giro: m.giro; property real cor: m.cor
        property real sobe: m.sobe; property real lado: raiz.avisosItem.emCima ? -1 : 1; property real inch: m.inch; property real troca: m.troca; property real abre: m.en >= 1 ? -1 : m.rev * Math.hypot(width, height) * .62 / height
        property vector2d tam: pontos; property vector2d centro: Qt.vector2d(m.meio.x / width, m.meio.y / height); property vector4d on: m.on
        property vector4d k0: m.mist(m.capaDe.cores[0], m.capaPara.cores[0]); property vector4d k1: m.mist(m.capaDe.cores[1], m.capaPara.cores[1]); property vector4d k2: m.mist(m.capaDe.cores[2], m.capaPara.cores[2]); property vector4d k3: m.mist(m.capaDe.cores[3], m.capaPara.cores[3])
        property variant somT: som; property variant histT: hist; property variant capaA: m.capaDe; property variant capaB: m.capaPara }

    MouseArea { anchors.fill: parent; property real x0: 0
        onPressed: e => x0 = e.x
        onReleased: e => { var d = e.x - x0; if (m.en < 1) return; if (Math.abs(d) > 40 * m.k) return m.vaiCena((m.mx > 0 ? m.cenb : m.cena) + (d < 0 ? 1 : -1)); if (!m.toca) return acoes.faz("play"); m.escolhe = false; m.ct = m.ct > .5 ? 0 : 1 } }

    readonly property real txV: saiO(fase(en, .75, 1)); readonly property bool velho: troca < .4; readonly property real txK: velho ? 1 - troca / .4 : saiO((troca - .4) / .6)
    Txt { anchors.right: parent.right; anchors.rightMargin: 26 * m.k; y: 20 * m.k; tam: 15 * m.k; font.weight: Font.DemiBold; text: Qt.formatTime(raiz.agora, "HH:mm"); opacity: m.txV * .85 }
    Column { x: 28 * m.k; width: parent.width - 56 * m.k; y: parent.height - 30 * m.k - height + (1 - m.txV) * 40 * m.k + (m.velho ? -26 : 26) * m.k * (1 - m.txK) - (112 + (m.escolhe ? 44 : 0)) * m.k * m.ct; opacity: m.txV * m.txK * (m.dt ? 1 - Math.min(1, m.sobe) : 1); visible: opacity > 0
        Txt { width: parent.width; tam: 25 * m.k; font.weight: Font.DemiBold; text: m.velho ? m.tit : m.novoTit } Txt { width: parent.width; tam: 15 * m.k; opacity: .85; text: m.velho ? m.art : m.novoArt } }
    Rectangle { anchors.horizontalCenter: parent.horizontalCenter; y: (76 - 22 * (1 - m.nomeV)) * m.k; width: nt.width + 36 * m.k; height: 37 * m.k; radius: height / 2; color: "#120c1c"; opacity: m.nomeV; visible: opacity > 0
        Txt { id: nt; anchors.centerIn: parent; tam: 15 * m.k; font.weight: Font.DemiBold; text: m.nomes[m.mx > 0 ? m.cenb : m.cena] } }

    // ---- botoes
    readonly property color destaque: { var v = m.mist(capaDe.cores[0], capaPara.cores[0]); return Qt.rgba(v.x, v.y, v.z, 1) }
    component B: Rectangle { id: b; property string icone; property bool forte: false; signal tocou(); width: 46 * m.k; height: width; radius: width / 2; color: forte ? m.destaque : Qt.rgba(1, 1, 1, bm.pressed ? .28 : .125); scale: bm.pressed ? .92 : 1; Behavior on scale { NumberAnimation { duration: 110 } }
        Icone { anchors.centerIn: parent; text: b.icone; tam: 24 * m.k; color: b.forte ? "#17132f" : "white" } MouseArea { id: bm; anchors.fill: parent; anchors.margins: -5 * m.k; onClicked: { someBotoes.restart(); b.tocou() } } }
    Rectangle { id: pn; width: m.dt ? 420 * m.k : parent.width - 36 * m.k; height: cp.height + 28 * m.k; anchors.horizontalCenter: parent.horizontalCenter; y: parent.height - 18 * m.k - height + (1 - m.ct) * (height + 24 * m.k); visible: m.ct > 0; radius: 26 * m.k; color: "#1b1428"; border.width: 1; border.color: "#1cffffff"
        MouseArea { anchors.fill: parent; onClicked: someBotoes.restart() }
        Column { id: cp; x: 18 * m.k; y: 14 * m.k; width: parent.width - 36 * m.k; spacing: 10 * m.k
            Row { visible: m.escolhe; spacing: 6 * m.k; anchors.horizontalCenter: parent.horizontalCenter
                Repeater { model: m.nomes; Rectangle { required property int index; required property string modelData; readonly property bool esta: (m.mx > 0 ? m.cenb : m.cena) === index; width: (cp.width - 18 * m.k) / 4; height: 34 * m.k; radius: height / 2; color: esta ? m.destaque : Qt.rgba(1, 1, 1, .125)
                    Txt { anchors.centerIn: parent; text: modelData; tam: 12.5 * m.k; font.weight: Font.DemiBold; color: parent.esta ? "#17132f" : "white" } MouseArea { anchors.fill: parent; onClicked: m.vaiCena(index) } } } }
            Item { id: barraT; width: parent.width; height: 5 * m.k; visible: (cx.faixa.dur || 0) > 0; property real alvo: -1; readonly property bool mexendo: alvo >= 0; readonly property real v: alvo >= 0 ? alvo : Math.min(1, (cx.faixa.pos || 0) / Math.max(1, cx.faixa.dur || 1))
                Rectangle { anchors.fill: parent; radius: height / 2; color: "#33ffffff" } Rectangle { height: parent.height; radius: height / 2; width: Math.max(height, parent.width * barraT.v); color: m.destaque }
                MouseArea { anchors.fill: parent; anchors.margins: -12 * m.k; anchors.bottomMargin: -6 * m.k; preventStealing: true; function p(e) { return Math.max(0, Math.min(1, (e.x - 12 * m.k) / barraT.width)) } onPressed: e => barraT.alvo = p(e); onPositionChanged: e => barraT.alvo = p(e); onReleased: { cx.vaiPara(barraT.alvo * cx.faixa.dur); solta.restart() } }
                Timer { id: solta; interval: 1200; onTriggered: barraT.alvo = -1 } }
            Row { spacing: 18 * m.k; anchors.horizontalCenter: parent.horizontalCenter
                B { icone: "skip_previous"; onTocou: cx.musica("Previous") } B { forte: true; icone: m.toca ? "pause" : "play_arrow"; onTocou: cx.musica("PlayPause") } B { icone: "skip_next"; onTocou: cx.musica("Next") } B { icone: "tune"; onTocou: m.escolhe = !m.escolhe } } } }
    Redondo { x: 14; y: 14; icone: "arrow_back"; tam: 46; color: "#1b1428"; opacity: m.ct; visible: opacity > 0; onTocou: m.sai() }

    // ---- a capa em voo: sai do player, cresce, fica redonda e vira o disco
    Item { id: voa; visible: m.en > 0 && m.en < 1; readonly property real f: m.io(m.fase(m.en, 0, .62)); readonly property real lado: m.de.width + (2 * m.raioD - m.de.width) * f
        width: lado; height: lado; x: m.de.x + m.de.width / 2 + (m.meio.x - m.de.x - m.de.width / 2) * f - lado / 2; y: m.de.y + m.de.height / 2 + (m.meio.y - m.de.y - m.de.height / 2) * f - 70 * m.k * Math.sin(Math.PI * f) * (m.dt ? .3 : 1) - lado / 2
        opacity: 1 - m.fase(m.en, .82, 1); rotation: m.giro * 57.3 * m.fase(f, .4, 1)
        W.Recorte { anchors.fill: parent; raio: m.deRaio + (voa.lado / 2 - m.deRaio) * m.fase(voa.f, .1, .9); ShaderEffectSource { anchors.fill: parent; sourceItem: m.capaPara; smooth: true } } }
}
