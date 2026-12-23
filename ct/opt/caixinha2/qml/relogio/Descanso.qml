import QtQuick
import "../vivo" as Vv
import QtQuick.Effects
import ".."
import "../pecas"
// modo descanso: o papel desfoca e o relogio grande aparece; depois a tela apaga e fica so o relogio fraco, andando devagar.
// Quando abre e quando escurece: relogio/descanso.py
Item {
    id: d
    readonly property bool aberto: descansa.aberto
    readonly property bool escuro: descansa.escuro
    property real p: aberto ? 1 : 0; Behavior on p { NumberAnimation { duration: d.aberto ? 600 : 450; easing.type: Easing.OutCubic } }
    property real e: escuro ? 1 : 0; Behavior on e { NumberAnimation { duration: d.escuro ? 1200 : 500; easing.type: Easing.OutCubic } }
    readonly property bool cobre: p >= .995      // nada atras precisa ser desenhado
    readonly property bool deitada: width > height
    readonly property real s: deitada ? Math.min(width / 1280, height / 720) : Math.min(width / 720, height / 1280)
    readonly property bool noite: !!cx.cores.noturno
    readonly property bool claro: !noite && !!cx.cores.claro
    readonly property bool temPapel: !noite && !!cx.cores.papel
    readonly property color letra: noite ? "#ECECEE" : claro ? "#1C1B1F" : "white"
    readonly property color fraca: "#6B6B70"
    readonly property color cor: Qt.rgba(letra.r + (fraca.r - letra.r) * e, letra.g + (fraca.g - letra.g) * e, letra.b + (fraca.b - letra.b) * e, 1)
    visible: p > 0; opacity: Math.min(1, p * 3)

    // ---- fundo
    Rectangle { anchors.fill: parent; visible: !d.temPapel; gradient: Gradient {
        GradientStop { position: 0; color: d.noite ? "#26282C" : Qt.darker(raiz.painel, 1.05) } GradientStop { position: .55; color: d.noite ? "#1D1E21" : raiz.barraCor } GradientStop { position: 1; color: d.noite ? "#18191B" : Qt.darker(raiz.barraCor, 1.25) } } }
    Image { id: papel; anchors.fill: parent; visible: false; fillMode: Image.PreserveAspectCrop; source: d.temPapel ? "file://" + cx.cores.papel : ""; asynchronous: true }
    MultiEffect { anchors.fill: parent; visible: d.temPapel && d.e < 1 && !(pv.item && pv.item.pronto); source: papel; autoPaddingEnabled: false; blurEnabled: true; blurMax: 64; blur: d.p }
    Loader { id: pv; anchors.fill: parent; active: d.visible && d.temPapel && !!raiz.vivo; sourceComponent: Vv.PapelVivo { visible: pronto && d.e < 1 } }      // papel vivo: as formas continuam andando no descanso
    Rectangle { anchors.fill: parent; visible: d.temPapel && d.e < 1; opacity: d.p
        gradient: Gradient { GradientStop { position: 0; color: Qt.alpha(d.veu1, .30) } GradientStop { position: .4; color: Qt.alpha(d.veu1, .16) } GradientStop { position: 1; color: Qt.alpha(d.veu2, .40) } } }
    readonly property color veu1: cx.cores.veu1 || "#1A1A1A"
    readonly property color veu2: cx.cores.veu2 || "#141414"
    Rectangle { anchors.fill: parent; color: "black"; opacity: d.e; visible: opacity > 0 }

    // ---- quem divide a tela: relogio, avisos embaixo dele e o player no pe. O relogio sobe e, se preciso, encolhe: nada cobre nada
    readonly property bool comPlayer: descansa.player && !escuro && !!cx.faixa.titulo
    readonly property real pe: comPlayer ? 156 * s : 24 * s
    // so o relogio encolhe: o aviso fica no tamanho escolhido nos Ajustes
    readonly property real soRelogio: lt.fim + 28 * s - lt.topo
    readonly property bool aperta: comPlayer || ex.vista
    readonly property real cabeEk: aperta ? Math.max(.4, Math.min(1, (height - pe - 40 * s - ex.alto * s) / soRelogio)) : 1
    property real ek: cabeEk; Behavior on ek { NumberAnimation { duration: 420; easing.type: Easing.OutCubic } }
    property real ey: aperta ? Math.max(40 * s, Math.min(lt.topo, height - pe - soRelogio * cabeEk - ex.alto * s)) - lt.topo : 0; Behavior on ey { NumberAnimation { duration: 420; easing.type: Easing.OutCubic } }

    // ---- relogio: em pe, horas em cima dos minutos; deitada, lado a lado
    component Numero: Text { id: n; property real meio; property real base
        font.family: "Noto Sans"; font.weight: Font.ExtraLight; font.pixelSize: (d.deitada ? 400 : 560) * d.s; font.letterSpacing: (d.deitada ? -10 : -14) * d.s; renderType: Text.CurveRendering
        TextMetrics { id: tm; font: n.font; text: n.text }
        readonly property real tinta: tm.tightBoundingRect.width
        x: meio - tinta / 2 - tm.tightBoundingRect.x; y: base - baselineOffset }
    component Letras: Item { id: l; property color cor: "white"
        width: d.width; height: d.height
        TextMetrics { id: alto; font.family: "Noto Sans"; font.weight: Font.ExtraLight; font.pixelSize: hh.font.pixelSize; text: "0" }
        readonly property real alt: alto.tightBoundingRect.height
        readonly property real vao: (d.deitada ? 90 : 70) * d.s
        readonly property real topo: d.deitada ? (height - alt - 86 * d.s) / 2 - 10 * d.s : Math.max(40 * d.s, (height - 2 * alt - vao - 82 * d.s) / 2 - 40 * d.s)
        readonly property real fim: dt.y + dt.height
        readonly property real x0: (width - hh.tinta - vao - mm.tinta) / 2
        Numero { id: hh; color: l.cor; text: raiz.hora.slice(0, 2); base: l.topo + l.alt; meio: d.deitada ? l.x0 + tinta / 2 : l.width / 2 }
        Numero { id: mm; color: l.cor; text: raiz.hora.slice(3); base: d.deitada ? l.topo + l.alt : l.topo + 2 * l.alt + l.vao; meio: d.deitada ? l.x0 + hh.tinta + l.vao + tinta / 2 : l.width / 2 }
        Txt { id: dt; color: l.cor; opacity: .85; text: raiz.dia; tam: (d.deitada ? 30 : 26) * d.s; font.weight: Font.Light; anchors.horizontalCenter: parent.horizontalCenter; y: mm.base + (d.deitada ? 50 : 46) * d.s } }
    Item { id: rel; width: d.width; height: d.height; opacity: Math.max(0, (d.p - .35) / .65)
        property real dx: 0; property real dy: 0; property int dur: 3000
        Behavior on dx { NumberAnimation { duration: rel.dur; easing.type: Easing.InOutQuad } } Behavior on dy { NumberAnimation { duration: rel.dur; easing.type: Easing.InOutQuad } }
        function anda(x, y, t) { dur = t; dx = x; dy = y }
        transform: [Scale { origin.x: rel.width / 2; origin.y: lt.topo; xScale: d.ek; yScale: d.ek }, Translate { y: d.ey }, Scale { origin.x: rel.width / 2; origin.y: rel.height * (d.deitada ? .5 : .42); xScale: (.94 + .06 * rel.opacity) * (1 - .22 * d.e); yScale: xScale }, Translate { x: rel.dx * d.s; y: rel.dy * d.s }]
        Letras { id: ls; cor: d.claro ? "white" : "black"; visible: false; layer.enabled: d.visible }
        MultiEffect { y: 4 * d.s; width: d.width; height: d.height; visible: d.e < 1; source: ls; autoPaddingEnabled: false; blurEnabled: true; blurMax: 40; blur: 1; opacity: .32 }
        Letras { id: lt; cor: d.cor }
        Extras { id: ex; onChegando: d.endireita(); teto: d.deitada ? 340 : 560; escuro: d.escuro; cor: d.cor; width: d.width / d.s; scale: d.s / d.ek; transformOrigin: Item.Top; anchors.horizontalCenter: parent.horizontalCenter; y: lt.fim + 28 * d.s } }
    // o relogio nunca fica parado no mesmo ponto: nao marca a tela
    Timer { interval: 45000; repeat: true; running: d.cobre && descansa.antiburn && !ex.vista; onTriggered: { var r = d.escuro ? 110 : 26, a = (Math.random() * 2 - 1) * r, b = (Math.random() * 2 - 1) * r; if (d.deitada) rel.anda(a * 1.6, b * .5, 3000); else rel.anda(a * .6, b, 3000) } }
    onEscuroChanged: if (!escuro) rel.anda(0, 0, 600)
    function endireita() { rel.anda(0, 0, 520) }      // chegou aviso: o relogio, que passeia para nao marcar a tela, volta para o meio
    onAbertoChanged: if (aberto) { rel.anda(0, 0, 1); raiz.gaveta = false; raiz.central = false; raiz.mais = false; raiz.teclado = false; menuApp.aberto = false }

    Txt { anchors.horizontalCenter: parent.horizontalCenter; y: d.height - 54 * d.s - height / 2; visible: !d.pede; text: d.escuro ? "toque para acordar" : "toque na tela para voltar"; tam: 18 * d.s; font.weight: Font.Light; color: d.cor; opacity: d.aperta ? 0 : rel.opacity * (.6 - .35 * d.e); Behavior on opacity { NumberAnimation { duration: 250 } } }
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; preventStealing: true; onWheel: {} onClicked: if (d.aberto) descansa.toca() }
    PlayerDescanso { aberto: d.comPlayer && d.p > .6 && !kronos.aberto && !d.pede; cor: d.letra; scale: d.s; width: Math.min(620, d.width / d.s - 60); transformOrigin: Item.Bottom; anchors.horizontalCenter: parent.horizontalCenter; y: d.height - 44 * d.s - height; transform: Translate { x: rel.dx * d.s; y: rel.dy * d.s * .5 } }
    // PIN para sair (Ajustes > Seguranca)
    property bool pede: false
    Connections { target: descansa; function onPedePin() { d.pede = true; cansa.restart() } function onMudou() { if (!descansa.aberto) d.pede = false } }
    Timer { id: cansa; interval: 20000; onTriggered: d.pede = false }
    Rectangle { anchors.fill: parent; visible: d.pede; color: "#B0000000"; MouseArea { anchors.fill: parent; onClicked: d.pede = false } Pin { anchors.centerIn: parent; onNChanged: cansa.restart(); onCerto: { d.pede = false; descansa.libera() } } }
}
