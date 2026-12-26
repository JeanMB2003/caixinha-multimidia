import QtQuick
import QtQuick.Window
import QtWayland.Compositor
import "monitores.js" as Mon
import "../vivo"
import "../logo"
// um monitor alem da Caixinha: papel de parede, relogio e as janelas soltas que passam da caixinha para ele. Quem poe na tela certa e o partes/segunda.py
Window { id: j; visible: false; color: "black"; title: "Caixinha 2.0 (segunda tela)"; flags: Qt.Window | Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus
    readonly property string papel: est.c.papel || ""
    readonly property string pequeno: cx.cores.papel ? "file://" + cx.cores.papel : ""
    property date agora: new Date()
    // so redesenha quando o minuto vira
    Timer { running: true; repeat: true; triggeredOnStart: true; interval: 60000 - (new Date().getTime() % 60000) + 50; onTriggered: { j.agora = new Date(); interval = 60000 - (j.agora.getTime() % 60000) + 50 } }
    // para o Main.qml (raiz.segunda) e o nativo.cpp: qual monitor e este e onde as janelas entram
    readonly property string nome: screen ? screen.name : ""
    readonly property var eu: Mon.mon(mon.mesa.mons, nome) || ({ x: 0, y: 0, w: width, h: height, id: nome, edid: "", giro: 0, area: [0, 0, width, height] })
    readonly property alias chao: chao
    readonly property alias tela: saida
    readonly property alias ponteiroItem: chao.ponteiroItem
    // um app saiu daqui: com este monitor parado, a ultima imagem dele so seria solta no proximo desenho, e ele esperaria. Desenha de novo ja
    function solta() { limpa.n = 0; limpa.restart() }
    Timer { id: limpa; property int n: 0; interval: 60; repeat: true; onTriggered: { j.update(); if (++n >= 4) stop() } }
    // entra e sai da lista de telas da casa (raiz.telas): ligar ou tirar o cabo e so isto
    onVisibleChanged: if (visible) raiz.entraTela(chao); else raiz.saiTela(chao)
    WaylandOutput { id: saida; compositor: comp; window: j; sizeFollowsWindow: false; scaleFactor: Math.max(1, Math.ceil(chao.scale - .02)); manufacturer: "Caixinha"; model: "Monitor " + (chao.num + 1)
        position: Qt.point(chao.dx, chao.dy); availableGeometry: Qt.rect(0, 0, chao.width, chao.height) }
    // em pontos, como a caixinha: a diferenca de tamanho do ponto entre as duas telas fica toda nesta escala
    Area { id: chao; clip: true; casa: raiz; eu: j.eu; janelaQt: j; tela: saida; z: 0
        readonly property real curto: Math.min(width, height)      // na vertical, o relogio se mede pela largura
        readonly property bool virado: j.eu.giro % 180 !== 0
        width: j.eu.w; height: j.eu.h; rotation: j.eu.giro
        x: j.eu.area[0] + (j.eu.area[2] - width) / 2; y: j.eu.area[1] + (j.eu.area[3] - height) / 2
        readonly property real ex: (virado ? j.eu.area[3] : j.eu.area[2]) / width
        readonly property real ey: (virado ? j.eu.area[2] : j.eu.area[3]) / height
        scale: Math.abs(ex / ey - 1) < .01 ? Math.max(ex, ey) : Math.min(ex, ey)      // os pontos sao inteiros: sem isto sobrava meio pixel preto na emenda
        // o recorte do tema e para tela em pe; aqui vai a foto inteira, e o recorte so se ela faltar
        Image { id: im; z: -2; visible: !(pv.item && pv.item.pronto); anchors.fill: parent; opacity: descansa.aberto ? 0 : 1; fillMode: Image.PreserveAspectCrop; asynchronous: true; sourceSize.width: 2560
            property string falhou
            readonly property string inteiro: !j.papel ? "" : j.papel === "azul" ? Qt.resolvedUrl("../../papel/azul.jpg") : "file:///opt/multimidia/papeis/" + j.papel + ".jpg"
            source: inteiro && falhou !== inteiro ? inteiro : j.pequeno
            onStatusChanged: if (status === Image.Error && String(source) === inteiro) falhou = inteiro }
        // o papel vivo tambem aqui, por cima da foto parada. Para (e a placa descansa) com o monitor todo coberto por janelas, no descanso e desligado nos Ajustes
        // desenhado a parte (layer): um app mexendo por cima nao refaz a conta do papel. Em tela cheia nem aparece
        readonly property bool coberto: { var s = raiz.soltas, l = []; for (var k in s) if (s[k].on && raiz.donoDe(+k) === chao) l.push(s[k]); return (!chao.livre && !(chao.dividida && !(chao.a && chao.b))) || Mon.cobre(l, { x: dx, y: dy, w: width, h: height - Mon.BARRA }) }
        readonly property bool papelAnda: !!pv.item && pv.item.anda
        Loader { id: pv; z: -2; anchors.fill: parent; active: !!raiz.vivo
            sourceComponent: PapelVivo { folha: chao; para: !j.visible || chao.coberto; visible: pronto && !chao.tomada && im.opacity > 0
                layer.enabled: true; layer.smooth: true; layer.textureSize: Qt.size(Math.round(width * chao.scale), Math.round(height * chao.scale)) } }
        Rectangle { z: -2; anchors.fill: parent; visible: im.opacity > 0; gradient: Gradient { GradientStop { position: .4; color: "transparent" } GradientStop { position: 1; color: "#A0000000" } } }
        Segue { z: 18; anchors.fill: parent; dona: logoItem }
        Column { z: -1; visible: chao.vazio || descansa.aberto; x: chao.curto * .06; anchors.bottom: parent.bottom; anchors.bottomMargin: 74 + chao.curto * .05; opacity: descansa.aberto ? .35 : 1
            Text { text: Qt.formatTime(j.agora, "HH:mm"); color: "white"; font.family: "Noto Sans"; font.pixelSize: chao.curto * .17; font.weight: Font.Light }
            Text { color: "white"; opacity: .85; font.family: "Noto Sans"; font.pixelSize: chao.curto * .032
                text: ["domingo", "segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado"][j.agora.getDay()] + ", " + j.agora.getDate() + " de " + ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"][j.agora.getMonth()] } }
    } }
