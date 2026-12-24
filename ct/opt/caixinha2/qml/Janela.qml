import QtQuick
import QtWayland.Compositor
import QtQuick.Effects
// uma janela: app de verdade (superficie Wayland) ou tela da propria caixinha. Decide sozinha onde ficar pelo "raiz.a/raiz.b"
Item {
    id: j
    readonly property Item janelaEu: j
    required property int uid
    required property string ident
    required property bool interno
    property var topo: raiz.tops[uid] || null
    property string lugar: raiz.dividida ? (raiz.a === uid ? "cima" : raiz.b === uid ? "baixo" : "min") : raiz.a === uid ? "cheia" : raiz.ehSolta(uid) ? "janela" : "min"
    // solto em janela (TituloJanela.qml): lugar e tamanho proprios
    property bool eraSolto: false    // guardado enquanto era janela: continua janela ate terminar de encolher
    readonly property bool solto: lugar === "janela" || (lugar === "min" && eraSolto && f > 0)
    readonly property var g: raiz.soltas[uid] || ({ x: 0, y: 0, w: raiz.width, h: raiz.height })
    readonly property int titulo: solto ? 46 : 0
    readonly property bool lado: raiz.paisagem && (lugar === "cima" || lugar === "baixo")      // tela deitada: as metades ficam lado a lado
    readonly property var parte: lado ? raiz.metade(lugar, raiz.corte) : null
    readonly property int larg: solto ? g.w : lado ? parte.w : raiz.width
    property bool mexeTam: false
    // de janela para tela cheia e de volta: cresce e encolhe. Fora disso a janela solta segue o dedo, sem atraso
    property bool virando: false
    function vira() { if (solto) { alvoX = g.x; alvoY = g.y; alvoW = g.w; alvoH = g.h } virando = true; viraFim.restart() }   // parte de onde esta: os quatro lados andam juntos
    Timer { id: viraFim; interval: 340; onTriggered: j.virando = false }
    property bool saindo: false
    property bool seco: false        // fechado pela miniatura da barra: recolhe ali mesmo, sem voar para o icone
    property bool naTela: lugar !== "min" && !saindo
    property point origem: raiz.barraItem.centro(ident)
    property real meta: (lado ? raiz.areaH : lugar === "cima" ? raiz.corte - 7 : lugar === "baixo" ? raiz.areaH - raiz.corte - 7 : lugar === "janela" ? g.h - 46 : raiz.areaH)
    property bool pronto: false      // o app desenhou, ou a tela da caixinha terminou de montar
    // o app e a janela trocam de tamanho em ordem, para nunca sobrar preto nem esticar:
    // encolher = a janela fecha por cima e so no fim o app muda; crescer = o app muda primeiro, depois a janela abre
    property bool cheio: false       // o app pediu tela cheia (video): vale dentro do espaco dele
    property real alvoY: 0
    property real alvoH: raiz.areaH
    property real alvoX: 0
    property real alvoW: raiz.width
    property bool esperaTam: false   // parada ate o app desenhar no tamanho certo
    property bool veu: false
    readonly property real supW: sup && sup.surface ? sup.surface.destinationSize.width : 0
    readonly property real supH: sup && sup.surface ? sup.surface.destinationSize.height : 0
    function serve() { return interno || (Math.abs(supH - meta) < 3 && Math.abs(supW - larg) < 3) }
    function obedece() { return !!topo && !!topo.toplevel && typeof topo.toplevel.sendConfigure === "function" }     // o app pode ter acabado de fechar
    function configura() { if (naTela && obedece()) topo.toplevel.sendConfigure(Qt.size(larg, Math.round(meta)), [cheio ? 2 : 1, 4]) }
    // guardado, fora da vista: volta para o tamanho da tela, que e como quase sempre reabre. Quem abre em outro tamanho avisa na saida
    function prepara(w, h) { if (naTela || f > 0) return; alvoX = 0; alvoY = 0; alvoW = w; alvoH = h; if (!interno && obedece() && (Math.abs(supW - w) > 2 || Math.abs(supH - h) > 2)) topo.toplevel.sendConfigure(Qt.size(w, Math.round(h)), [1, 4]) }
    function descansa1() { if (!naTela && f === 0 && !saindo && pronto && raiz.par.indexOf(uid) < 0 && !raiz.soltas[uid]) prepara(raiz.width, raiz.areaH) }
    Connections { target: raiz; function onParChanged() { Qt.callLater(j.descansa1) } }
    function posta() { alvoX = lado ? parte.x : 0; alvoW = larg; alvoY = lugar === "baixo" && !lado ? raiz.corte + 7 : 0; alvoH = meta + titulo }
    function arruma() {
        if (!naTela) return
        fim.stop()
        if (interno) { posta(); return }
        if (raiz.mexeCorte || mexeTam) { veu = true; posta(); return }
        if (veu || f === 0 || coberta) { posta(); configura(); esperaTam = !serve(); if (esperaTam) prazo.restart(); else veu = false; return }
        if (solto && virando) { if (larg * meta > supW * supH) configura(); else fim.restart(); return }     // encolhendo: a moldura fecha por cima e so no fim o app muda
        if (solto) { posta(); configura(); return }
        if (meta < height - 1 || larg < width - 1) { posta(); fim.restart(); return }
        configura()
        if (serve()) posta(); else { esperaTam = true; prazo.restart() } }
    function chegouTam() { if (esperaTam && serve()) { prazo.stop(); esperaTam = false; veu = false; if (naTela) posta() } }
    onSupWChanged: if (raiz.paisagem) chegouTam()
    onSupHChanged: { chegouTam(); if (naTela && !interno && !serve()) insiste.restart(); else insiste.vezes = 0 }
    // o app mudou de tamanho por conta propria (video em tela cheia toma o tamanho da tela): volta para o espaco dele
    Timer { id: insiste; property int vezes: 0; interval: 60; onTriggered: { if (!j.naTela || !j.obedece() || j.serve() || fim.running || raiz.mexeCorte || j.mexeTam || ++vezes > 4) return
        j.topo.toplevel.sendConfigure(Qt.size(j.larg, Math.round(j.meta) - 1), [j.cheio ? 2 : 1, 4]); j.configura(); restart() } }
    Timer { id: prazo; interval: 350; onTriggered: { j.esperaTam = false; j.veu = false; if (j.naTela) j.posta() } }   // app que nao obedece ao tamanho
    Timer { id: fim; interval: 310; onTriggered: j.configura() }
    onLugarChanged: { if (lugar !== "min") eraSolto = lugar === "janela"; Qt.callLater(arruma) }
    Component.onCompleted: eraSolto = lugar === "janela"
    onCheioChanged: { tampa.opacity = 1; destampa.restart(); insiste.vezes = 0; configura(); insiste.restart() }
    Connections { target: raiz; function onMexeCorteChanged() { Qt.callLater(j.arruma) } }
    Connections { target: j.topo ? j.topo.toplevel : null
        function onSetFullscreen() { if (j.cheio) j.configura(); j.cheio = true }
        function onUnsetFullscreen() { if (!j.cheio) j.configura(); j.cheio = false } }
    onLargChanged: Qt.callLater(arruma)
    onMexeTamChanged: Qt.callLater(arruma)
    x: solto ? g.x : alvoX; width: solto ? larg : alvoW; y: solto ? g.y : alvoY; height: solto ? g.h : alvoH
    Behavior on x { enabled: (!j.solto || j.virando) && !raiz.mexeCorte && !j.coberta && j.f > .5; NumberAnimation { duration: 300; easing.type: Easing.OutCubic } }
    Behavior on width { enabled: (!j.solto || j.virando) && !raiz.mexeCorte && !j.coberta && j.f > .5; NumberAnimation { duration: 300; easing.type: Easing.OutCubic } }
    Behavior on y { enabled: (!j.solto || j.virando) && !raiz.mexeCorte && !j.coberta && j.f > .5; NumberAnimation { duration: 300; easing.type: Easing.OutCubic } }
    Behavior on height { enabled: (!j.solto || j.virando) && !raiz.mexeCorte && !j.coberta && j.f > .5; NumberAnimation { duration: 300; easing.type: Easing.OutCubic } }
    property real f: naTela && pronto && (aberta || !esperaTam) ? 1 : 0           // 0 = no icone da barra, 1 = aberta
    Behavior on f { enabled: !abertura.ativa && !j.coberta; NumberAnimation { duration: j.seco ? 190 : 290; easing.type: Easing.OutCubic } }
    property bool aberta: false
    // embaixo da folha do Voo.qml: vai direto para o lugar, e a folha so some com o app ja no tamanho certo
    readonly property bool coberta: (voo.indo && voo.ident === ident) || (ident === "ajustes" && ajustesSolto.passa)      // ou embaixo do painel dos Ajustes, que encolhe e cresce por cima
    function descobre() { if (f === 1 && !esperaTam) { voo.mostrou(ident); if (ident === "ajustes") ajustesSolto.chegou() } }
    onEsperaTamChanged: if (!esperaTam) Qt.callLater(descobre)
    onFChanged: { if (f === 0) Qt.callLater(descansa1); Qt.callLater(() => aberta = f > 0); if (f === 1) { Qt.callLater(abertura.mostrou, ident); Qt.callLater(() => Qt.callLater(j.descobre)) } if (saindo && f === 0) Qt.callLater(acaba) }
    function acaba() { if (abertura.jan === j) abertura.aoFim = () => raiz.some(uid); else raiz.some(uid) }      // a imagem dele ainda esta encolhendo
    onSaindoChanged: if (saindo && f === 0) Qt.callLater(acaba)   // fechou guardado: nao ha animacao para esperar
    // tela nossa guardada que alguem esta mostrando (miniatura da barra, folha que abre): desenha fora da vista, para a imagem sair viva
    property int olhos: 0
    readonly property bool espiada: olhos > 0
    visible: f > 0 || espiada; opacity: voo.fase === "voa" && voo.ate && voo.ident === ident ? 0 : espiada ? 1 : Math.min(1, f * 7)      // enquanto a folha voa, ele ja esta no lugar, sem aparecer. Encolhe opaco e so some bem pequeno: antes o fundo aparecia no meio do texto
    transform: [Scale { origin.x: 0; origin.y: 0; xScale: j.seco ? .3 + .7 * j.f : .12 + .88 * j.f; yScale: xScale },
                Translate { x: j.espiada && j.f === 0 ? -5000 : j.seco ? (1 - j.f) * j.width * .35 : (1 - j.f) * (j.origem.x - j.x - j.width * .06); y: j.espiada && j.f === 0 ? 0 : j.seco ? (1 - j.f) * j.height * .35 : (1 - j.f) * (j.origem.y - j.y - j.height * .06) }]
    onMetaChanged: Qt.callLater(arruma)
    onNaTelaChanged: { if (naTela) { seco = false; Qt.callLater(arruma); foca() } }
    onProntoChanged: foca()
    function foca() { if (naTela && sup) sup.takeFocus() }
    property var sup: null
    readonly property bool comMenu: { for (var i = 0, n = raiz.menusApps.count; i < n; i++) { var x = raiz.pops[raiz.menusApps.get(i).uid]; if (x && topo && raiz.popRaiz(x) === topo.surface) return true } return false }
    readonly property alias miolo: miolo      // a imagem do app, para o cartao de "Dividir com"
    Rectangle { visible: j.solto; anchors.fill: parent; radius: 18; color: "transparent"; border.width: 1; border.color: Qt.rgba(1, 1, 1, .28); z: 3 }
    PointHandler { enabled: j.solto; onActiveChanged: if (active && raiz.ehSolta(j.uid)) { raiz.traz(j.uid); j.foca() } }
    // solto: barra e app sao uma peca so, recortada nos quatro cantos (o app em si e sempre quadrado)
    Rectangle { id: molde; anchors.fill: parent; radius: 18; visible: false; layer.enabled: j.solto; layer.smooth: true; layer.textureSize: peca.layer.textureSize }
    Item { id: peca; anchors.fill: parent
        layer.enabled: j.solto; layer.smooth: true; layer.textureSize: Qt.size(Math.round(width * 1.5), Math.round(height * 1.5))
        layer.effect: MultiEffect { autoPaddingEnabled: false; maskEnabled: true; maskThresholdMin: .5; maskSpreadAtMin: 1; maskSource: molde }
        Rectangle { visible: j.solto; anchors.fill: parent; color: raiz.painel }
        TituloJanela { visible: j.solto; width: parent.width; uid: j.uid; ident: j.ident }
    Item { id: miolo; anchors.fill: parent; anchors.topMargin: j.titulo; clip: true
        Rectangle { anchors.fill: parent; color: j.interno ? "transparent" : "#121214" }
        Fundo { visible: j.interno; anchors.fill: parent; liso: true }
        Loader { anchors.fill: parent; active: !j.interno && !!j.topo; sourceComponent: superficie }
        Loader { anchors.fill: parent; active: j.interno; asynchronous: true; source: ({ cameras: "cameras/Pagina.qml", relogio: "Relogio.qml", casa: "casa/Cheia.qml", links: "links/Pagina.qml", ajustes: "ajustes/Cheio.qml", arquivos: "arquivos/Pagina.qml", lixeira: "lixeira/Pagina.qml", video: "video/Pagina.qml", musicas: "musica/Pagina.qml", fotos: "fotos/Pagina.qml", monitor: "monitor/Pagina.qml", devtuya: "devtuya/Pagina.qml", devquiron: "devquiron/Pagina.qml" })[j.ident] || "Falta.qml"; onLoaded: { if (item.hasOwnProperty("ident")) item.ident = j.ident; if (item.hasOwnProperty("jan")) item.jan = j; j.pronto = true } } }
    // veu: enquanto a divisoria anda (e ate o app se ajustar) fica a ultima imagem dele, desfocada. Ela fica no tamanho real, presa em cima a esquerda como o app: encolher corta, aumentar mostra a beirada dela continuando. Nunca da zoom
    Item { id: vu; anchors.fill: miolo; clip: true; visible: opacity > 0; opacity: j.veu ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 140 } }
        Loader { active: vu.visible && !j.interno; sourceComponent: Item { id: fo; property real w0: 1; property real h0: 1
            Component.onCompleted: { w0 = miolo.width; h0 = miolo.height; tira.sourceItem = miolo; pe.sourceItem = miolo; lado.sourceItem = miolo }
            ShaderEffectSource { id: tira; visible: false; live: false; width: fo.w0 / 2; height: fo.h0 / 2; sourceRect: Qt.rect(0, 0, fo.w0, fo.h0); textureSize: Qt.size(Math.round(fo.w0 / 2), Math.round(fo.h0 / 2)) }
            // poucos pontos de largura: a beirada vira so cor, sem riscos
            ShaderEffectSource { id: pe; visible: height > 0; live: false; smooth: true; y: fo.h0 - 1; width: fo.w0; height: Math.max(0, vu.height - y); sourceRect: Qt.rect(0, fo.h0 - 6, fo.w0, 4); textureSize: Qt.size(24, 1) }
            ShaderEffectSource { id: lado; visible: width > 0; live: false; smooth: true; x: fo.w0 - 1; width: Math.max(0, vu.width - x); height: Math.max(fo.h0, vu.height); sourceRect: Qt.rect(fo.w0 - 6, 0, 4, fo.h0); textureSize: Qt.size(1, 24) }
            MultiEffect { source: tira; width: tira.width; height: tira.height; transformOrigin: Item.TopLeft; scale: 2; autoPaddingEnabled: false; blurEnabled: true; blurMax: 16; blur: .55 } } }
        Rectangle { anchors.fill: parent; color: "black"; opacity: .22 } } }
    Repeater { model: j.interno ? 0 : raiz.menusApps
        Item { id: mp; required property int uid; property var x0: raiz.pops[uid]; property bool meu: !!x0 && !!j.topo && raiz.popRaiz(x0) === j.topo.surface
            property var pos: meu ? raiz.popPos(x0, Qt.rect(-j.x, -j.y - j.titulo, raiz.width, raiz.areaH)) : ({ x: 0, y: 0 })
            property rect g: x0 ? x0.s.windowGeometry : Qt.rect(0, 0, 0, 0)
            visible: meu; x: pos.x - g.x; y: pos.y - g.y + j.titulo
            Superficie { id: ms; focusOnClick: false      // o teclado fica na janela: ao perder, o Chromium fecha o menu antes de o clique valer
                Component.onCompleted: if (mp.meu) shellSurface = mp.x0.s
                onSurfaceDestroyed: raiz.popSome(mp.uid) } } }
    // entrar / sair da tela cheia: a ultima imagem do app fica parada enquanto ele se acerta, e a nova aparece por cima
    Rectangle { id: tampa; radius: j.solto ? 18 : 0; anchors.fill: parent; color: "black"; opacity: 0; visible: opacity > 0; clip: true
        Loader { y: j.titulo; active: tampa.visible && !j.interno; sourceComponent: ShaderEffectSource { sourceItem: miolo; live: false; Component.onCompleted: { width = miolo.width; height = miolo.height } } }
        NumberAnimation on opacity { id: some1; running: false; to: 0; duration: 160 } Timer { id: destampa; interval: 260; onTriggered: some1.start() } }
    Loader { active: j.solto; z: 4; anchors.fill: parent; sourceComponent: BordasJanela { j: janelaEu } }
    Repeater { model: raiz.dividida && !j.solto ? 4 : 0   // cantos arredondados das metades
        Canvas { required property int index; width: 22; height: 22; x: index % 2 ? j.width - 22 : 0; y: index > 1 ? j.height - 22 : 0; rotation: [0, 90, 270, 180][index]
            onPaint: { var c = getContext("2d"); c.reset(); c.fillStyle = "#000"; c.moveTo(0, 0); c.lineTo(22, 0); c.arc(22, 22, 22, -Math.PI / 2, Math.PI, true); c.closePath(); c.fill() } } }
    Component { id: superficie
        Superficie { id: s
            Component.onCompleted: { shellSurface = j.topo.surface; j.sup = s; if (s.surface && s.surface.hasContent) j.pronto = true }   // app rapido ja desenhou antes de chegar aqui
            onSurfaceDestroyed: { bufferLocked = true; if (j.lugar === "cheia" && j.f === 1 && !j.seco) abertura.volta(j.ident, () => { j.saindo = true; raiz.tiraDaTela(j.uid) }); else { j.saindo = true; if (j.lugar === "cheia" && j.seco) raiz.tiraDaTela(j.uid); else raiz.tira(j.uid) } }      // seco: ele ja recolhe sozinho, sem a folha com a cor do app por cima
            Connections { target: s.surface; function onHasContentChanged() { if (s.surface && s.surface.hasContent) j.pronto = true } } } }
}
