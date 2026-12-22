import QtQuick
import ".."
import "../pecas"
import "../arquivos" as Ar
// ver uma foto: ela cresce da miniatura; arrasta para o lado passa, dois dedos ou dois toques dao zoom; a tira de baixo pula; "i" conta tudo dela
Rectangle { id: f; property var lista: []; property bool aberta: false; property bool limpa: false; property bool info: false
    readonly property var atual: lista[ls.currentIndex] || null; readonly property string p: atual ? atual.p : ""
    readonly property bool deitada: width > height; property var dados: ({ quando: "", linhas: [], cor: "#15131c" }); property bool fav: false
    property real q: aberta ? 1 : 0; Behavior on q { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }      // fundo e botoes
    property real k: info ? 1 : 0; Behavior on k { NumberAnimation { duration: 300; easing.type: Easing.OutCubic } }
    property real c1: limpa || vo.indo ? 0 : 1; Behavior on c1 { NumberAnimation { duration: 180 } }
    color: "transparent"; visible: q > 0 || vo.indo
    property color tom: dados.cor || "#15131c"; Behavior on tom { ColorAnimation { duration: 450 } }
    onPChanged: if (p) { ft.conta(p); fav = ft.fixa(p) } onAbertaChanged: if (!aberta) { info = false; if (raiz.campo === cn) cn.larga() }
    Connections { target: ft; function onContou(p, j) { if (p === f.p) f.dados = JSON.parse(j) } function onPedeInfo() { if (f.aberta) f.info = !f.info } }
    function abre(p, l) { vo.origem = null; vo.pagina = null; mostra(p, l) }
    function mostra(p, l) { lista = l.filter(x => x.t === "img"); if (!lista.some(x => x.p === p)) lista = [{ p: p, n: p.split("/").pop(), t: "img", g: "", q: "" }]
        ls.currentIndex = -1; ls.positionViewAtIndex(0, ListView.Beginning); var i = lista.findIndex(x => x.p === p); ls.currentIndex = i; ls.positionViewAtIndex(i, ListView.SnapPosition); limpa = false; info = false; aberta = true }
    // da miniatura para a tela e de volta: a mesma imagem muda de lugar e de tamanho
    readonly property string voando: vo.indo ? vo.p : ""
    function abreDe(p, l, r, pag) { vo.pagina = pag; vo.p = p; vo.vai(r, true); mostra(p, l) }
    function fecha() { if (!aberta) return; if (raiz.campo === cn) cn.larga(); var r = vo.pagina && vo.pagina.visible ? vo.pagina.lugar(p) : null, d = ls.currentItem; if (r && !info && d && d.z1 <= 1.01) { vo.p = p; vo.vai(r, false) } aberta = false }
    function tira(p) { arq.apaga([p]); lista = lista.filter(x => x.p !== p); if (!lista.length) aberta = false }
    MouseArea { anchors.fill: parent; enabled: f.aberta; onWheel: {} }
    Rectangle { anchors.fill: parent; opacity: f.q; gradient: Gradient { GradientStop { position: 0; color: f.limpa ? "black" : f.tom; Behavior on color { ColorAnimation { duration: 300 } } } GradientStop { position: 1; color: f.limpa ? "black" : Qt.darker(f.tom, 2.2); Behavior on color { ColorAnimation { duration: 300 } } } } }
    readonly property real ladoInfo: Math.min(400, width * .4)
    ListView { id: ls; anchors.fill: parent; opacity: vo.indo ? 0 : f.q; orientation: ListView.Horizontal; snapMode: ListView.SnapOneItem; highlightRangeMode: ListView.StrictlyEnforceRange; highlightMoveDuration: 220; boundsBehavior: Flickable.DragOverBounds; model: f.visible ? f.lista : []; clip: true; cacheBuffer: width; interactive: !currentItem || currentItem.z1 <= 1.01
        delegate: Item { id: d; required property var modelData; width: ls.width; height: ls.height; property real z1: im.scale
            Item { id: palco; width: d.width - (f.deitada ? f.k * (f.ladoInfo + 20) : 0); height: d.height - (f.deitada ? 0 : f.k * (pi.height + 8)); clip: false
                Image { id: im; width: palco.width; height: palco.height; y: f.deitada ? 0 : 30 * f.k; fillMode: Image.PreserveAspectFit; asynchronous: true; autoTransform: true; source: arq.url(d.modelData.p); sourceSize: Qt.size(1920, 1920) } }
            Column { visible: im.status === Image.Error; anchors.centerIn: parent; spacing: 10; Icone { text: "broken_image"; tam: 70; opacity: .6; anchors.horizontalCenter: parent.horizontalCenter } Txt { text: "Esta imagem não abriu"; opacity: .8 } }
            PinchHandler { target: im; minimumScale: 1; maximumScale: 6; minimumRotation: 0; maximumRotation: 0; onActiveChanged: if (!active && im.scale < 1.05) d.arruma() }
            DragHandler { target: im; enabled: im.scale > 1.01 }
            ParallelAnimation { id: az; property real para: 1; NumberAnimation { target: im; property: "scale"; to: az.para; duration: 220; easing.type: Easing.OutCubic } NumberAnimation { target: im; property: "x"; to: 0; duration: 220; easing.type: Easing.OutCubic } NumberAnimation { target: im; property: "y"; to: 0; duration: 220; easing.type: Easing.OutCubic } onStopped: if (para === 1) im.y = Qt.binding(() => f.deitada ? 0 : 30 * f.k) }
            function arruma(s) { az.para = s || 1; az.restart() }
            WheelHandler { acceptedModifiers: Qt.ControlModifier; onWheel: e => { var s = Math.max(1, Math.min(6, im.scale * (e.angleDelta.y > 0 ? 1.18 : .85))); if (s < 1.04) d.arruma(); else im.scale = s } }
            TapHandler { onDoubleTapped: d.arruma(im.scale > 1.01 ? 1 : 2.5); onSingleTapped: if (f.info) f.info = false; else f.limpa = !f.limpa } } }
    // voo
    Item { id: vo; property var origem: null; property var pagina: null; property string p; property rect de; property bool abre: true; property real t: 1; property bool indo: false; visible: indo; clip: true
        function vai(r, a) { de = r; abre = a; t = 0; indo = true; if (vi.status === Image.Ready) at.restart() }
        readonly property real e: abre ? t : 1 - t; readonly property real pr: vi.implicitHeight ? vi.implicitWidth / vi.implicitHeight : 1; readonly property real fw: Math.min(f.width, f.height * pr); readonly property real fh: fw / pr
        x: de.x + ((f.width - fw) / 2 - de.x) * e; y: de.y + ((f.height - fh) / 2 - de.y) * e; width: de.width + (fw - de.width) * e; height: de.height + (fh - de.height) * e
        Image { id: vi; anchors.fill: parent; source: vo.p ? arq.url(vo.p) : ""; fillMode: Image.PreserveAspectCrop; asynchronous: true; autoTransform: true; sourceSize: Qt.size(1920, 1920); onStatusChanged: if (vo.indo && !at.running) { if (status === Image.Ready) at.restart(); else if (status === Image.Error) vo.indo = false } }
        Ar.Miniatura { anchors.fill: parent; p: vo.p; t: "img"; raio: 0; visible: vi.status !== Image.Ready }
        NumberAnimation { id: at; target: vo; property: "t"; from: 0; to: 1; duration: vo.abre ? 320 : 260; easing.type: Easing.OutCubic; onFinished: vo.indo = false } }
    // em cima
    Rectangle { width: parent.width; height: 110; y: -30 * (1 - f.c1 * f.q); opacity: f.c1 * f.q; visible: opacity > 0; gradient: Gradient { GradientStop { position: 0; color: "#B0000000" } GradientStop { position: 1; color: "#00000000" } }
        Redondo { x: 14; y: 14; icone: "arrow_back"; tam: 46; onTocou: f.fecha() }
        Column { x: 74; y: 15; width: parent.width - 200; Txt { width: parent.width; text: f.atual ? f.atual.n.replace(/\.[^.]+$/, "") : ""; font.weight: Font.DemiBold; elide: Text.ElideMiddle } Txt { width: parent.width; tam: 13; opacity: .8; text: f.atual ? (ls.currentIndex + 1) + " de " + f.lista.length + (f.dados.quando ? " · " + f.dados.quando : "") : "" } }
        Row { anchors.right: parent.right; anchors.rightMargin: 14; y: 14; spacing: 8; Redondo { visible: f.lista.length > 1; icone: "slideshow"; tam: 46; onTocou: { f.info = false; passeio.abre(f.lista, f.p) } } Redondo { visible: f.deitada; icone: "info"; destaque: f.info; tam: 46; onTocou: f.info = !f.info } } }
    // embaixo: a tira das vizinhas e o que da para fazer
    Item { id: pe; width: parent.width; height: 170; y: parent.height - height + 40 * (1 - f.c1 * f.q) + f.k * 60; opacity: f.c1 * f.q * (1 - f.k); visible: opacity > 0
        Rectangle { anchors.fill: parent; gradient: Gradient { GradientStop { position: 0; color: "#00000000" } GradientStop { position: 1; color: "#90000000" } } }
        ListView { id: tf; visible: f.lista.length > 1; width: Math.min(parent.width - 24, 660); height: 56; y: 8; anchors.horizontalCenter: parent.horizontalCenter; orientation: ListView.Horizontal; spacing: 5; clip: true; model: f.visible ? f.lista : []; currentIndex: ls.currentIndex; highlightMoveDuration: 220; highlightRangeMode: ListView.ApplyRange; preferredHighlightBegin: width / 2 - 30; preferredHighlightEnd: width / 2 + 30
            delegate: Item { id: mt; required property var modelData; required property int index; readonly property bool on: ListView.isCurrentItem; width: on ? 60 : 42; height: 56; Behavior on width { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } } opacity: on ? 1 : .6
                Ar.Miniatura { anchors.fill: parent; anchors.margins: mt.on ? 3 : 0; p: mt.modelData.p; t: "img"; raio: 9 } Rectangle { visible: mt.on; anchors.fill: parent; radius: 11; color: "transparent"; border.width: 2; border.color: "white" } MouseArea { anchors.fill: parent; onClicked: ls.currentIndex = mt.index } } }
        Rectangle { width: Math.min(parent.width - 24, 560); height: 78; y: 78; anchors.horizontalCenter: parent.horizontalCenter; radius: 26; color: Qt.alpha(raiz.painel, .78); border.width: 1; border.color: Qt.rgba(1, 1, 1, .12)
            Row { id: ac; anchors.fill: parent; anchors.margins: 6
                readonly property var ops: [[f.fav ? "star" : "star_border", "Favorita", () => { arq.fixa([f.p]); f.fav = !f.fav }], ["info", "Informações", () => f.info = true], ["wallpaper", "Papel", () => { var p = f.p; raiz.pergunta("Usar como papel de parede?", "A foto vira o fundo da caixinha.", "Usar", () => arq.usaPapel(p)) }], ["content_copy", "Copiar", () => f.copia()], ["delete", "Lixeira", () => f.tira(f.p)]]
                Repeater { model: 5; Item { id: o; required property int index; readonly property var m: ac.ops[index]; width: ac.width / 5; height: ac.height; Rectangle { anchors.fill: parent; radius: 20; color: "white"; opacity: mo.pressed ? .14 : 0; Behavior on opacity { NumberAnimation { duration: 120 } } }
                    Icone { text: o.m[0]; tam: 25; anchors.horizontalCenter: parent.horizontalCenter; y: 9; color: o.index === 0 && f.fav ? raiz.realce : "white"; scale: mo.pressed ? .84 : 1; Behavior on scale { NumberAnimation { duration: 140; easing.type: Easing.OutBack } } } Txt { text: o.m[1]; tam: 13; anchors.horizontalCenter: parent.horizontalCenter; y: 40 } MouseArea { id: mo; anchors.fill: parent; onClicked: o.m[2]() } } } } } }
    function copia() { arq.pega([p], false); raiz.avisa("Copiada. Abra a pasta e toque em Colar") }
    Info { id: pi; f: f.dadosDe; visible: f.k > 0; width: f.deitada ? f.ladoInfo : Math.min(f.width - 16, 640); height: f.deitada ? f.height - 20 : Math.min(alt, f.height * .62)
        x: f.deitada ? f.width - (width + 10) * f.k : (f.width - width) / 2; y: f.deitada ? 10 : f.height - (height + 8) * f.k
        onFechou: f.info = false; onCopia: f.copia(); onNome: { cn.texto = f.atual.n; dn.aberto = true; cn.foca() } onPasta: { var d = f.p.replace(/\/[^/]+$/, ""); f.aberta = false; arq.vai(d); raiz.mostra("arquivos", "cheia") } }
    readonly property var dadosDe: dados
    Dialogo { id: dn; titulo: "Renomear"; onAbertoChanged: if (!aberto && cn.ativo) cn.larga()
        function vai() { var n = cn.texto.trim(), e = (f.atual.n.match(/\.[^.]+$/) || [""])[0]; if (!n) return; if (e && !n.toLowerCase().endsWith(e.toLowerCase())) n += e
            if (arq.renomeia(f.p, n)) { var i = ls.currentIndex, l = f.lista.slice(); l[i] = Object.assign({}, l[i], { p: f.p.replace(/[^/]+$/, n), n: n }); cn.larga(); aberto = false; var era = f.info; f.mostra(l[i].p, l); f.info = era; ft.le() } }
        Campo { id: cn; width: parent.width; icone: "edit"; dica: "Nome"; maximo: 120; onPronto: dn.vai() }
        pe: [BotaoTexto { texto: "Cancelar"; onTocou: dn.aberto = false }, BotaoTexto { texto: "Salvar"; destaque: true; onTocou: dn.vai() }] } }
