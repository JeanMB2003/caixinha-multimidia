import QtQuick
import QtQuick.Effects
import ".."
// o pedaco de uma janela que cai em outro monitor. O Janela.qml decide tudo; aqui e so o desenho, com o mesmo titulo e as mesmas bordas
Item { id: c
    property var j                 // a janela (Janela.qml)
    readonly property real nitido: chao ? chao.scale : 1.5      // pixels do monitor por ponto: a camada sai do tamanho exato, sem esticar
    property Item chao             // o desenho do segundo monitor, em pontos (Segunda.qml)
    // sempre em pixel inteiro do monitor: com o tamanho em 70% (1,4 pixel por ponto) a janela solta caia em meio pixel e o texto dela embacava
    function px(v) { return Math.round(v * nitido) / nitido }
    x: chao ? px(j.x - chao.dx) : 0; y: chao ? px(j.y - chao.dy) : 0; width: chao ? px(j.x - chao.dx + j.width) - x : j.width; height: chao ? px(j.y - chao.dy + j.height) - y : j.height; opacity: j.opacity; visible: !j.interno || j.f > 0 || j.espiada      // espiada: fora da vista, mas com o fundo montado, senao a folha que cresce sai transparente
    transform: [Scale { xScale: j.tamF; yScale: j.tamF }, Translate { x: j.voaX; y: j.voaY }]
    PointHandler { onActiveChanged: if (active) c.j.naFrente() }
    readonly property alias miolo: miolo
    Rectangle { id: molde; anchors.fill: parent; radius: c.j.raioEm(c.chao ? c.chao.canto : 18); visible: false; layer.enabled: true; layer.smooth: true; layer.textureSize: peca.layer.textureSize }
    Item { id: peca; anchors.fill: parent
        layer.enabled: true; layer.smooth: true; layer.textureSize: c.j.mexeTam || c.j.virando ? Qt.size(Math.round(c.j.folhaTam.width * c.nitido), Math.round(c.j.folhaTam.height * c.nitido)) : Qt.size(Math.round(c.width * c.nitido), Math.round(c.height * c.nitido))
        layer.effect: MultiEffect { autoPaddingEnabled: false; maskEnabled: true; maskThresholdMin: .5; maskSpreadAtMin: 1; maskSource: molde }
        Rectangle { anchors.fill: parent; color: raiz.painel }
        TituloJanela { visible: c.j.titulo > 0; width: parent.width; uid: c.j.uid; chao: c.chao }
        Item { id: miolo; anchors.fill: parent; anchors.topMargin: c.px(c.j.tituloVe); clip: true
            Rectangle { visible: !c.j.interno; anchors.fill: parent; color: c.j.veu ? raiz.painel : "#121214" }
            Fundo { visible: c.j.interno; anchors.fill: parent; liso: true }
            MouseArea { visible: c.j.interno; anchors.fill: parent; acceptedButtons: Qt.AllButtons; onWheel: {} }      // o que a pagina nao usa para aqui: o botao direito ia parar na tela inicial
            Bolinha { visible: c.j.interno && !(pg.item && pg.item.pronta); ident: c.j.ident; tam: 96; y: (miolo.height - 96) / 2; x: c.chao ? (Math.max(0, c.x) + Math.min(c.chao.width, c.x + c.width)) / 2 - c.x - 48 : 0 }
            // pagina da propria caixinha: montada por dentro da Area, para "raiz" ser este monitor
            Loader { id: pg; anchors.fill: parent; active: c.j.interno && c.j.moraEm === c.chao; sourceComponent: c.chao ? c.chao.pagina : null
                onLoaded: { item.quem = c.j; item.source = raiz.arquivoDa(c.j.ident) } }
            Item { x: -c.j.geo.x * c.j.cabeX; y: -c.j.geo.y * c.j.cabeY; width: parent.width; height: parent.height; transform: Scale { xScale: c.j.cabeX; yScale: c.j.cabeY } visible: !c.j.interno
                Espelho { chao: c.chao; visible: !c.j.interno; PointHandler { acceptedButtons: Qt.AllButtons; onActiveChanged: { c.j.tocouApp(active, raiz.cena(point.scenePosition, c.chao)); if (active) c.j.naFrente() } onPointChanged: if (active) c.j.mexeu(raiz.cena(point.scenePosition, c.chao)) } Component.onCompleted: if (c.j.topo) surface = c.j.topo.surface.surface } } }
 }
    CantosPretos { liga: c.j.presa && c.chao.dividida }
    Rectangle { visible: c.j.solto && !c.j.tela; anchors.fill: parent; radius: c.j.raioEm(c.chao.canto); color: "transparent"; border.width: 1; border.color: Qt.rgba(1, 1, 1, .28) }
    BordasJanela { visible: c.j.solto && !c.j.tela && !(c.j.g && c.j.g.max); j: c.j; chao: c.chao }
    PilulaJanela { visible: c.j.titulo > 0; uid: c.j.uid; chao: c.chao }
    // menus do app: por cima da borda e das pegas
    Repeater { model: raiz.menusApps
        Item { id: mp; required property int uid; property var x0: raiz.pops[uid]; property bool meu: !!x0 && !!c.j.topo && raiz.popRaiz(x0) === c.j.topo.surface
            property var pos: meu ? raiz.popPos(x0, raiz.limiteDe(c.j, x0)) : ({ x: 0, y: 0 })
            property rect g: x0 ? x0.s.windowGeometry : Qt.rect(0, 0, 0, 0)
            visible: meu; x: pos.x - g.x; y: pos.y - g.y + c.j.titulo
            Espelho { chao: c.chao; Component.onCompleted: if (mp.meu) surface = mp.x0.s.surface } } }
}
