import QtQuick
import ".."
import "../widgets"
// todas as paginas pequenas: arrastar muda a ordem, a casinha marca a tela inicial, a lixeira tira, o + poe outra
Item { id: og; anchors.fill: parent; z: 18
    property bool aberto: false
    property real t: 0                         // 0 = a pagina em tela cheia, 1 = no lugar dela aqui
    property int voa: 0                        // pagina que cresce ou encolhe
    readonly property int cols: ini.deitada ? 4 : 3
    readonly property real cw: ini.deitada ? 264 : 196
    readonly property real esc: cw / ini.width
    readonly property real ch: ini.height * esc
    readonly property real vao: (width - cols * cw) / (cols + 1)
    readonly property real topo: ini.deitada ? 104 : 142
    function lugar(i) { return Qt.point(vao + (i % cols) * (cw + vao), topo + 24 + Math.floor(i / cols) * (ch + 74)) }
    function abre() { if (aberto) return; voa = ini.pagina; ro.contentY = 0; aberto = true; vai.stop(); vai.to = 1; vai.start() }
    function fecha(i) { if (!aberto) return; voa = Math.max(0, Math.min(i === undefined ? ini.pagina : i, ini.listaPg.count - 1)); ini.salta(voa); vai.stop(); vai.to = 0; vai.start() }
    function some() { vai.stop(); t = 0; aberto = false; nova.aberto = false }
    NumberAnimation { id: vai; target: og; property: "t"; duration: 340; easing.type: Easing.OutCubic; onFinished: if (og.t === 0) og.some() }
    visible: aberto
    Rectangle { anchors.fill: parent; color: "#0D0717"; opacity: .72 * og.t }
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; onWheel: {} }

    component Foto: ShaderEffectSource { property int de: 0; sourceItem: og.aberto ? ini.listaPg.contentItem : null; sourceRect: Qt.rect(ini.listaPg.originX + de * ini.width, 0, ini.width, ini.height); live: true; smooth: true; mipmap: true }

    Flickable { id: ro; anchors.fill: parent; opacity: Math.max(0, og.t * 2 - 1); contentHeight: og.lugar(ini.listaPg.count).y + og.ch + 90; interactive: contentHeight > height && !og.pega; boundsBehavior: Flickable.StopAtBounds
        Repeater { model: ini.pags
            Item { id: c; required property int index; required property string pid; required property string app
                readonly property bool lar: ini.casaIndice === index; readonly property bool pego: og.pega === pid; property real px; property real py
                readonly property point l: og.lugar(index); x: pego ? px : l.x; y: pego ? py : l.y; z: pego ? 5 : 1; width: og.cw; height: og.ch + 34
                Behavior on x { enabled: og.t === 1 && !c.pego; NumberAnimation { duration: 300; easing.type: Easing.OutCubic } } Behavior on y { enabled: og.t === 1 && !c.pego; NumberAnimation { duration: 300; easing.type: Easing.OutCubic } }
                Item { width: og.cw; height: og.ch; scale: c.pego ? 1.07 : 1; Behavior on scale { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
                    Rectangle { anchors.fill: parent; radius: 20; color: Qt.rgba(1, 1, 1, .1) }
                    Recorte { anchors.fill: parent; raio: 20; visible: !(vai.running && og.voa === c.index); Foto { anchors.fill: parent; de: c.index; textureSize: Qt.size(og.cw * 2, og.ch * 2) } }
                    Rectangle { anchors.fill: parent; radius: 20; color: "transparent"; border.width: c.lar ? 4 : 2; border.color: c.lar ? raiz.realce : Qt.rgba(1, 1, 1, .2) } }
                Txt { y: og.ch + 10; width: parent.width; horizontalAlignment: Text.AlignHCenter; tam: 15; font.weight: Font.DemiBold; text: c.app ? raiz.nomeApp(c.app) : ini.temNa(c.index) ? "Widgets" : "Em branco"; elide: Text.ElideRight }
                MouseArea { id: mc; anchors.fill: parent; preventStealing: og.pega === c.pid; pressAndHoldInterval: 260; property point p0; property bool andou: false
                    function pega(e) { if (og.pega) return; c.px = c.x; c.py = c.y; og.pega = c.pid }
                    onPressed: e => { p0 = mapToItem(ro.contentItem, e.x, e.y); andou = false }
                    onPressAndHold: e => pega(e)
                    onPositionChanged: e => { var q = mapToItem(ro.contentItem, e.x, e.y), dx = q.x - p0.x, dy = q.y - p0.y
                        if (!og.pega) { if (Math.hypot(dx, dy) < 9 || (ro.interactive && Math.abs(dy) > Math.abs(dx))) return; pega(e) }
                        if (!c.pego) return; andou = true
                        c.px += dx; c.py += dy; p0 = q
                        var m = 1e9, b = 0; for (var i = 0; i < ini.listaPg.count; i++) { var l = og.lugar(i), d = Math.hypot(l.x - c.px, l.y - c.py); if (d < m) { m = d; b = i } }
                        if (b !== c.index) ini.movePagina(c.index, b) }
                    onReleased: og.pega = ""; onCanceled: og.pega = ""
                    onClicked: if (!andou) og.fecha(c.index) }
                Bola { icone: "home"; on: c.lar; tam: 46; x: (og.cw - 46) / 2; y: -23; visible: !c.pego; onTocou: { ini.poeCasa(c.pid); cx.aviso("Esta agora é a tela inicial") } }
                Bola { icone: "delete"; tam: 44; x: og.cw - 34; y: og.ch - 32; visible: !c.pego && !c.lar && ini.listaPg.count > 1; onTocou: og.tira(c.index) } } }
        Item { id: mais; readonly property point l: og.lugar(ini.listaPg.count); x: l.x; y: l.y; width: og.cw; height: og.ch; Behavior on x { enabled: og.t === 1; NumberAnimation { duration: 300; easing.type: Easing.OutCubic } } Behavior on y { enabled: og.t === 1; NumberAnimation { duration: 300; easing.type: Easing.OutCubic } }
            Rectangle { anchors.fill: parent; radius: 20; color: Qt.rgba(1, 1, 1, mm.pressed ? .18 : .07); border.width: 2; border.color: Qt.rgba(1, 1, 1, .22) } Icone { anchors.centerIn: parent; text: "add"; tam: 52; color: raiz.realce }
            MouseArea { id: mm; anchors.fill: parent; onClicked: nova.aberto = true } } }
    property string pega: ""
    component Bola: Rectangle { id: bl; property string icone; property bool on: false; property real tam: 46; signal tocou(); width: tam; height: tam; radius: tam / 2; color: on ? raiz.realce : raiz.barraCor; border.width: 1; border.color: Qt.rgba(1, 1, 1, .18); scale: mb.pressed ? .9 : 1; Behavior on scale { NumberAnimation { duration: 110 } }
        Icone { anchors.centerIn: parent; text: bl.icone; tam: bl.tam * .5; color: bl.on ? raiz.sobreRealce : "white" } MouseArea { id: mb; anchors.fill: parent; anchors.margins: -5; onClicked: bl.tocou() } }
    function tira(i) { if (!ini.temNa(i)) return ini.tiraPagina(i); var p = ini.pags.get(i).pid; raiz.pergunta("Tirar esta página?", "Os widgets e ícones dela saem junto, com a tela na vertical e na horizontal.", "Tirar", () => ini.tiraPagina(ini.indiceDe(p))) }

    Rectangle { width: parent.width; height: og.topo - 24; color: "transparent"; opacity: ro.opacity
        Column { x: 30; y: ini.deitada ? 16 : 26; spacing: 2; Txt { text: "Páginas"; tam: 28; font.weight: Font.DemiBold } Txt { tam: 15; opacity: .8; text: "Arraste para mudar a ordem. A casinha marca a tela inicial" } }
        BotaoTexto { anchors.right: parent.right; anchors.rightMargin: 26; y: ini.deitada ? 18 : 28; height: 50; texto: "Concluir"; destaque: true; onTocou: og.fecha() } }

    // a pagina da vez cresce e encolhe entre a tela cheia e o lugar dela
    Item { id: vo; visible: vai.running; readonly property point l: og.lugar(og.voa); x: l.x * og.t; y: (l.y - ro.contentY) * og.t; width: ini.width + (og.cw - ini.width) * og.t; height: ini.height + (og.ch - ini.height) * og.t
        Recorte { anchors.fill: parent; raio: 34 * Math.min(1, og.t * 4) * (1 - .4 * og.t); Foto { anchors.fill: parent; de: og.voa; textureSize: Qt.size(ini.width * raiz.densidade, ini.height * raiz.densidade) } } }
    NovaPagina { id: nova }
}
