import QtQuick
import QtWayland.Compositor
import QtWayland.Compositor.XdgShell
import QtQuick.Effects
import QtQml
import "monitores"
import "monitores/monitores.js" as Mon
import "abrir/Efeitos.js" as E
// uma janela: app de verdade (superficie Wayland) ou tela da propria caixinha. Decide sozinha onde ficar pelo "raiz.a/raiz.b"
Item {
    id: j
    readonly property Item janelaEu: j
    required property int uid
    required property string ident
    required property bool interno
    property var topo: raiz.tops[uid] || null
    readonly property var t: { raiz.versao; return raiz.donoDe(uid) || raiz }      // a tela onde ele esta (ou ficou guardado): monitores/Tela.qml
    onTChanged: Qt.callLater(arruma)
    property string lugar: t.a === uid ? (t.dividida ? "cima" : "cheia") : t.dividida && t.b === uid ? "baixo" : raiz.ehSolta(uid) && !t.atras[uid] ? "janela" : "min"      // atras: as janelas soltas que a divisao daquela tela cobriu
    // solto em janela (TituloJanela.qml): lugar e tamanho proprios
    property bool eraSolto: false    // guardado enquanto era janela: continua janela ate terminar de encolher
    readonly property bool solto: lugar === "janela" || (lugar === "min" && eraSolto && f > 0)
    readonly property var g: raiz.soltas[uid] || ({ x: t.dx, y: t.dy, w: t.width, h: t.height })
    // o app desenha o proprio cabecalho (Chromium, Telegram): os botoes e o arrasto do cabecalho dele tambem mandam na janela
    readonly property bool proprio: !interno && !!topo && !!topo.toplevel && topo.toplevel.decorationMode === XdgToplevel.ClientSideDecoration
    readonly property int titulo: solto && !tela ? 28 : 0      // a faixa da pilula
    // o app diz o menor tamanho em que cabe (Chromium: uns 500). Menor que isso ele nao encolhe, e os botoes da ponta ficavam cortados
    readonly property size menor: topo && topo.toplevel && topo.toplevel.minSize ? topo.toplevel.minSize : Qt.size(0, 0)
    readonly property int minW: Math.max(330, Math.min(t.width - 20, Math.ceil(menor.width / 2) * 2))
    readonly property int minH: Math.max(300, Math.min(t.height - 90, Math.ceil(menor.height / 2) * 2 + 28))
    function cabe() { if (!raiz) return; var s = raiz.soltas[uid]; if (solto && s && (s.w < minW || s.h < minH)) raiz.mexeSolta(uid, { w: Math.max(s.w, minW), h: Math.max(s.h, minH) }) }
    onMinWChanged: Qt.callLater(cabe)
    onMinHChanged: Qt.callLater(cabe)
    onSoltoChanged: Qt.callLater(cabe)
    readonly property bool lado: t.paisagem && (lugar === "cima" || lugar === "baixo")      // tela deitada: as metades ficam lado a lado
    readonly property var parte: lado ? t.metade(lugar, t.corte) : null
    readonly property int larg: solto ? g.w : lado ? parte.w : t.width
    property bool mexeTam: false
    // de janela para tela cheia e de volta: cresce e encolhe. Fora disso a janela solta segue o dedo, sem atraso
    property bool virando: false
    function vira() { eraPreso = !solto; saiuDe = { x: x, y: y, w: width, h: height }; if (solto) { alvoX = x; alvoY = y; alvoW = width; alvoH = height } vp = 0; virando = true; vai.restart(); viraFim.restart() }   // parte de onde esta: os quatro lados andam juntos
    // indo para janela: vp leva de onde ele estava ate g, e g pode andar no meio (o dedo puxando). Um Behavior aqui recomecava a cada movimento da mao, e o app desgrudava aos trancos
    property var saiuDe: ({ x: 0, y: 0, w: 1, h: 1 }); property bool eraPreso: false; property real vp: 1
    NumberAnimation { id: vai; target: j; property: "vp"; from: 0; to: 1; duration: 340; easing.type: Easing.BezierSpline; easing.bezierCurve: j.curvaS }
    function meioDe(a, b) { return virando && vp < 1 ? a + (b - a) * vp : b }
    readonly property real tituloVe: virando && eraPreso ? titulo * vp : titulo      // a faixa da pilula abre junto
    // a imagem da janela recortada fica de um tamanho so enquanto ela muda: refazer a cada quadro custava caro em monitor largo
    readonly property size folhaTam: solto && virando ? Qt.size(Math.max(saiuDe.w, g.w), Math.max(saiuDe.h, g.h)) : mexeTam ? Qt.size(Math.ceil(width / 160) * 160, Math.ceil(height / 160) * 160) : Qt.size(width, height)      // com a mao puxando, de 160 em 160
    Timer { id: viraFim; interval: 360; onTriggered: { j.virando = false; if (!j.esperaTam) return; if (j.serve()) j.chegouTam(); else prazo.restart() } }
    property bool saindo: false
    property bool seco: false        // fechado pela miniatura da barra: recolhe ali mesmo, sem voar para o icone
    property bool naTela: lugar !== "min" && !saindo
    property point origem: raiz.centroDe(uid, ident)
    property real meta: (lado ? t.areaH : lugar === "cima" ? t.corte - 7 : lugar === "baixo" ? t.areaH - t.corte - 7 : lugar === "janela" ? g.h - titulo : t.areaH)
    property bool pronto: false      // o app desenhou, ou a tela da caixinha terminou de montar
    // o app e a janela trocam de tamanho em ordem, para nunca sobrar preto nem esticar:
    // encolher = a janela fecha por cima e so no fim o app muda; crescer = o app muda primeiro, depois a janela abre
    property bool cheio: false       // o app pediu tela cheia (video): vale dentro do espaco dele
    // tela cheia pedida pelo app (video, F11): sempre dentro do espaco que ele tem. Solto, enche a janela; numa metade, a metade; a tela toda, so quando ele ja esta em tela cheia
    readonly property bool tela: !!raiz.soltas[uid] && !!raiz.soltas[uid].tela
    property real alvoY: 0
    property real alvoH: t.areaH
    property real alvoX: 0
    property real alvoW: t.width
    property bool esperaTam: false   // parada ate o app desenhar no tamanho certo
    property bool veu: false
    // a parte da imagem que e a janela mesmo: ao tocar no aumentar dele, o Chromium desenha por um instante com sombra em volta, e ela aparecia como uma moldura torta
    readonly property rect geo: { var s = topo && topo.surface && topo.surface.windowGeometry ? topo.surface.windowGeometry : null; return s && s.width > 0 && s.height > 0 ? s : sup && sup.surface ? Qt.rect(0, 0, sup.surface.destinationSize.width, sup.surface.destinationSize.height) : Qt.rect(0, 0, 0, 0) }
    readonly property real supW: sup && sup.surface && sup.surface.destinationSize.width > 0 ? geo.width : 0
    readonly property real supH: sup && sup.surface && sup.surface.destinationSize.height > 0 ? geo.height : 0
    function serve() { return interno || (Math.abs(supH - meta) < 3 && Math.abs(supW - larg) < 3) }
    function obedece() { return !!topo && !!topo.toplevel && typeof topo.toplevel.sendConfigure === "function" }     // o app pode ter acabado de fechar
    // -- o app se redesenha junto com a moldura, puxando a borda, a divisoria ou numa animacao: a cada resposta dele sai o pedido do tamanho de agora (sem resposta, ate tres de cada vez).
    // crescendo, pede um pouco adiante: quando o desenho chega a moldura ja andou. O que ainda faltar e esticado naquele quadro
    readonly property bool puxando: mexeTam || t.mexeCorte
    readonly property bool vivo: !interno && naTela && f === 1 && !coberta && (puxando || veu)
    readonly property real cabeX: vivo && supW > 0 ? Math.max(1, width / supW) : 1; readonly property real cabeY: vivo && supH > 0 ? Math.max(1, (height - tituloVe) / supH) : 1
    // ate "folego" pedidos sem resposta ao mesmo tempo: esperando um por um, o app desenhava so um quadro a cada dois ou tres
    property int folego: 3; property var fila: []
    function andaFila(em) { for (var k = fila.length - 1; k >= 0; k--) if (Math.abs(supW - fila[k].w) < 4 && Math.abs(supH - fila[k].h) < 4) { fila.splice(0, k + 1); break } while (fila.length && em - fila[0].em > 120) fila.shift(); return fila.length < folego }
    property size pedido: Qt.size(0, 0); property real pedidoEm: 0; property var antes: ({ w: 0, h: 0, em: 0 })
    function adiante(v, a, dt, fim) { if (puxando || dt <= 0 || v <= a) return v; return Math.min(Math.max(fim, v), v + (v - a) / dt * 34) }
    function aoVivo() { if (!vivo) return; var em = Date.now(), dt = antes.em ? em - antes.em : 0, w0 = width, h0 = height - tituloVe, chega = puxando || (!assenta.running && !virando)
        var w = chega ? larg : Math.round(adiante(w0, antes.w, dt, larg) / 2) * 2, h = chega ? Math.round(meta) : Math.round(adiante(h0, antes.h, dt, meta) / 2) * 2; antes = { w: w0, h: h0, em: em }
        if (pedido.width === w && pedido.height === h || w < 60 || h < 60 || !obedece()) return
        if (!andaFila(em)) return
        fila.push({ w: w, h: h, em: em }); pedido = Qt.size(w, h); pedidoEm = em; topo.toplevel.sendConfigure(pedido, [cheio ? 2 : 1, 4]) }
    FrameAnimation { running: j.vivo; onRunningChanged: { j.antes = { w: 0, h: 0, em: 0 }; j.fila = [] } onTriggered: j.aoVivo() }
    function configura() { pedido = Qt.size(larg, Math.round(meta)); pedidoEm = Date.now(); if (naTela && obedece()) topo.toplevel.sendConfigure(Qt.size(larg, Math.round(meta)), [cheio ? 2 : 1, 4]) }
    // guardado, fora da vista: volta para o tamanho da tela, que e como quase sempre reabre. Quem abre em outro tamanho avisa na saida
    function prepara(w, h) { if (naTela || f > 0) return; alvoX = t.dx; alvoY = t.dy; alvoW = w; alvoH = h; if (!interno && obedece() && (Math.abs(supW - w) > 2 || Math.abs(supH - h) > 2)) topo.toplevel.sendConfigure(Qt.size(w, Math.round(h)), [1, 4]) }
    function descansa1() { if (!naTela && f === 0 && !saindo && pronto && t.par.indexOf(uid) < 0 && !raiz.soltas[uid]) prepara(t.width, t.areaH) }
    Connections { target: j.t; function onParChanged() { Qt.callLater(j.descansa1) } }
    function posta() { alvoX = t.dx + (lado ? parte.x : 0); alvoW = larg; alvoY = t.dy + (lugar === "baixo" && !lado ? t.corte + 7 : 0); alvoH = meta + titulo }
    function arruma() {
        if (!naTela) return
        if (interno) { posta(); return }
        if (t.mexeCorte || mexeTam) { veu = false; esperaTam = false; posta(); return }
        // veu: mudando de tamanho, com o app acompanhando (aoVivo)
        if (solto && virando && f === 1 && !coberta) { if (serve()) return; veu = true; esperaTam = true; return }
        if (veu && f === 1 && !coberta) { posta(); esperaTam = true; prazo.restart(); Qt.callLater(chegouTam); return }
        if (veu || f === 0 || coberta) { posta(); configura(); esperaTam = !serve() || assenta.running; if (esperaTam) prazo.restart(); else veu = false; return }
        if (solto) { posta(); configura(); return }
        if (serve() && Math.abs(meta - height) < 2 && Math.abs(larg - width) < 2) { posta(); return }      // so mudou de lugar
        veu = true; esperaTam = true; assenta.restart(); posta(); prazo.restart() }
    Timer { id: assenta; interval: j.anda + 20; onTriggered: j.chegouTam() }
    function chegouTam() { if (esperaTam && !virando && !assenta.running && serve()) { prazo.stop(); esperaTam = false; veu = false; if (naTela) posta() } }
    onSupWChanged: if (t.paisagem) chegouTam()
    onSupHChanged: { chegouTam(); if (vivo) return; if (naTela && !interno && !serve()) insiste.restart(); else insiste.vezes = 0 }
    // o app mudou de tamanho por conta propria (video em tela cheia toma o tamanho da tela): volta para o espaco dele
    Timer { id: insiste; property int vezes: 0; interval: 60; onTriggered: { if (!j.naTela || !j.obedece() || j.serve() || assenta.running || j.t.mexeCorte || j.mexeTam || ++vezes > 4) return
        j.topo.toplevel.sendConfigure(Qt.size(j.larg, Math.round(j.meta) - 1), [j.cheio ? 2 : 1, 4]); j.configura(); restart() } }
    // tudo parado e o app ainda no tamanho errado (o Shortwave, ao trocar de monitor com outra densidade, ficava assim ate mexerem na divisoria): pede de novo, ate ele obedecer
    readonly property bool torto: !interno && naTela && f === 1 && pronto && !mexeTam && !t.mexeCorte && !virando && !assenta.running && supW > 0 && (Math.abs(supW - larg) > 2 || Math.abs(supH - meta) > 2)
    onTortoChanged: if (!torto) corrige.vezes = 0
    Timer { id: corrige; property int vezes: 0; interval: 350; repeat: true; running: j.torto && vezes < 8; onTriggered: { vezes++; if (!j.obedece()) return; j.topo.toplevel.sendConfigure(Qt.size(j.larg, Math.round(j.meta) - 2), [j.cheio ? 2 : 1, 4]); j.configura() } }
    Timer { id: prazo; interval: 900; onTriggered: { if (j.veu && !j.serve()) j.configura(); j.esperaTam = false; j.veu = false; if (j.naTela) j.posta() } }   // app que nao obedece ao tamanho
    onLugarChanged: { if (lugar !== "min") eraSolto = lugar === "janela"; Qt.callLater(arruma) }
    Component.onCompleted: { eraSolto = lugar === "janela"; decideMora(); decideNitida() }
    onCheioChanged: { tampa.opacity = 1; destampa.restart(); insiste.vezes = 0; configura(); insiste.restart() }
    Connections { target: j.t; function onMexeCorteChanged() { Qt.callLater(j.arruma) } }
    Connections { target: j.topo ? j.topo.toplevel : null
        function onStartMove() { j.moveApp() }
        function onSetMinimized() { if (!j.agoraMesmo()) return; j.dorme(); Qt.callLater(raiz.minimiza, j.uid) }
        function onSetMaximized() { j.alterna() }
        function onUnsetMaximized() { j.alterna() }
        function onSetFullscreen() { j.mudouCheio = Date.now(); if (j.cheio) j.configura(); j.cheio = true }
        function onUnsetFullscreen() { j.mudouCheio = Date.now(); if (!j.cheio) j.configura(); j.cheio = false } }
    // -- cabecalho do proprio app. So vale o pedido que veio de um toque ou clique: ao abrir, alguns pedem para aumentar sozinhos
    property real mudouCheio: 0      // ao sair da tela cheia o Chromium tambem pede para mudar o aumentar: nao foi o botao
    property real toque: 0; property bool noDedo: false; property bool peloApp: false; property point dedo; property point pegou; property point era
    function naFrente() { if (raiz.foco === uid) return; if (raiz.ehSolta(uid)) raiz.traz(uid); else if (naTela) raiz.foco = uid; else return; foca() }
    // guardado pelo botao dele: sem avisar que perdeu a vez, ao voltar o Chromium nao aceitava mais clique no cabecalho. O configura() da volta devolve a vez
    function dorme() { if (obedece()) topo.toplevel.sendConfigure(Qt.size(larg, Math.round(meta)), [1]) }
    function agoraMesmo() { return proprio && Date.now() - toque < 1200 }
    function moveApp() { if (!proprio || !noDedo || !solto || tela) return; raiz.traz(uid); raiz.andando = uid; peloApp = true }
    function mexeu(p) { dedo = p; if (peloApp) { if (raiz.flutU === uid) raiz.flutU = 0; raiz.leva(uid, era.x + p.x - pegou.x, era.y + p.y - pegou.y, pegou.x, p) } }
    function tocouApp(on, p) { toque = Date.now(); noDedo = on; if (on) { dedo = p; pegou = p; era = Qt.point(g.x, g.y) } else if (peloApp) { peloApp = false; raiz.largou(uid) } }
    // o botao de aumentar dele (ou dois toques no cabecalho) faz o mesmo que o "Aumentar" da pilula: a janela enche o monitor com a barra e volta ao tamanho de antes, sem deixar de ser janela. Em tela cheia, vira janela; numa metade, toma a tela
    function alterna() { configura(); if (!agoraMesmo()) return; toque = 0; Qt.callLater(() => { if (cheio || Date.now() - mudouCheio < 1000) return; if (solto) raiz.aumenta(uid); else if (lugar === "cheia") t.solta(uid); else if (presa) t.poe(uid, "cheia") }) }
    onLargChanged: Qt.callLater(arruma)
    onMexeTamChanged: Qt.callLater(arruma)
    readonly property var curvaS: [.2, 0, 0, 1, 1, 1]; readonly property var curvaV: [1, 0, .8, 1, 1, 1]      // S: tudo o que abre ou muda de lugar; V: a volta, o S de tras para a frente
    readonly property int anda: t.trocando ? 420 : t.voo.ativo ? 460 : 340
    x: solto ? meioDe(saiuDe.x, g.x) : alvoX; width: solto ? meioDe(saiuDe.w, larg) : alvoW; y: solto ? meioDe(saiuDe.y, g.y) : alvoY; height: solto ? meioDe(saiuDe.h, g.h) : alvoH
    Behavior on x { enabled: !j.solto && !j.t.mexeCorte && !j.coberta && j.f > .5; NumberAnimation { duration: j.anda; easing.type: Easing.BezierSpline; easing.bezierCurve: j.curvaS } }
    Behavior on width { enabled: !j.solto && !j.t.mexeCorte && !j.coberta && j.f > .5; NumberAnimation { duration: j.anda; easing.type: Easing.BezierSpline; easing.bezierCurve: j.curvaS } }
    Behavior on y { enabled: !j.solto && !j.t.mexeCorte && !j.coberta && j.f > .5; NumberAnimation { duration: j.anda; easing.type: Easing.BezierSpline; easing.bezierCurve: j.curvaS } }
    Behavior on height { enabled: !j.solto && !j.t.mexeCorte && !j.coberta && j.f > .5; NumberAnimation { duration: j.anda; easing.type: Easing.BezierSpline; easing.bezierCurve: j.curvaS } }
    property real f: naTela && pronto && (aberta || !esperaTam) ? 1 : 0           // 0 = no icone da barra, 1 = aberta
    Behavior on f { enabled: !j.t.abertura.ativa && !j.coberta; NumberAnimation { duration: j.seco ? 190 : j.naTela ? 460 : 368; easing.type: Easing.BezierSpline; easing.bezierCurve: j.naTela || j.seco ? j.curvaS : j.curvaV } }
    property bool aberta: false
    // embaixo da folha do Voo.qml: vai direto para o lugar, e a folha so some com o app ja no tamanho certo
    readonly property var folha: t.voo      // a folha da tela onde ele esta abrindo
    readonly property bool coberta: (folha.indo && folha.ident === ident) || naRota || (ident === "ajustes" && ajustesSolto.passa)      // ou embaixo do painel dos Ajustes, que encolhe e cresce por cima
    readonly property bool naRota: raiz.rota.leva && raiz.rota.uids.indexOf(uid) >= 0      // indo para outro monitor: a folha da viagem cobre os dois lados (abrir/Rota.qml)
    readonly property bool firme: f === 1 && !esperaTam
    function descobre() { if (f === 1 && !esperaTam) { folha.mostrou(ident); if (ident === "ajustes") ajustesSolto.chegou() } }
    onEsperaTamChanged: if (!esperaTam) Qt.callLater(descobre)
    onFChanged: { if (f === 0) Qt.callLater(descansa1); Qt.callLater(() => aberta = f > 0); if (f === 1) { Qt.callLater(t.abertura.mostrou, ident); Qt.callLater(() => Qt.callLater(j.descobre)) } if (saindo && f === 0) Qt.callLater(acaba) }
    function acaba() { if (t.abertura.jan === j) t.abertura.aoFim = () => raiz.some(uid); else raiz.some(uid) }      // a imagem dele ainda esta encolhendo
    onSaindoChanged: if (saindo && f === 0) Qt.callLater(acaba)   // fechou guardado: nao ha animacao para esperar
    // tela nossa guardada que alguem esta mostrando (miniatura da barra, folha que abre): desenha fora da vista, para a imagem sair viva
    property int olhos: 0
    readonly property bool espiada: olhos > 0
    readonly property bool naFolha: t.abertura.jan === j || t.voo.jan === j      // a folha que cresce ou encolhe leva a imagem dele
    // -- nos outros monitores: a mesma superficie desenhada tambem la (monitores/Copia.qml), so enquanto a janela encosta neles
    readonly property bool varios: raiz.mons.length > 1
    readonly property bool naMao: varios && (raiz.andando === uid || mexeTam)      // com o dedo ou o botao apertado nada some: quem comecou o gesto vai ate o fim
    readonly property bool presa: lugar === "cheia" || lugar === "cima" || lugar === "baixo"
    readonly property bool dela: varios && t !== raiz && !naMao && (presa || !raiz.soltas[uid] || !Mon.toca(raiz.mons[0], g))      // mora em outro monitor, mesmo guardada
    readonly property bool fora: dela && f > 0 && (!interno || !!moraEm)      // inteira la: aqui nao desenha nada, nem enquanto ela abre ou guarda
    // toca na tela x?
    function encosta(x) { return varios && f > 0 && (presa || !solto ? t === x : x.meu.w > 0 && Mon.toca(x.meu, g)) }
    // pagina da propria caixinha: existe em um monitor so, inteira. Muda de lado quando a mao solta, e e montada de novo la (a camera nunca abre duas vezes)
    readonly property var deveEm: !interno || !varios || !raiz.passa(ident) ? null : naMao ? moraEm : dela ? t : null
    property var moraEm: null      // null = a Caixinha. Sem ligacao com deveEm: so decideMora muda, para a pagina de antes ainda poder contar onde estava
    readonly property bool moraLa: !!moraEm
    function decideMora() { if (naMao || moraEm === deveEm) return; if (ident === "ajustes" && ajustesSolto.cheio) raiz.levado = ajustesSolto.cheio.pag || ""; if (ident === "video" && raiz.videoVivo) raiz.videoVivo.passa(); moraEm = deveEm }
    onDeveEmChanged: Qt.callLater(decideMora)
    // em qual densidade o app desenha: com ele na mao fica a que estava, senao pegar o titulo ja o fazia redesenhar
    property var nitidaEm: null
    function decideNitida() { if (!naMao) nitidaEm = dela ? t : null }
    onDelaChanged: Qt.callLater(decideNitida)
    onNaMaoChanged: { Qt.callLater(decideNitida); Qt.callLater(decideMora) }
    // uma copia por monitor da lista: entrou um monitor, entra uma; saiu, ela sai junto
    Instantiator { id: copias; model: raiz.outras
        delegate: Loader { id: cp; required property var modelData; parent: modelData; z: j.z; active: false; sourceComponent: Copia { j: janelaEu; chao: cp.modelData }
            readonly property bool quer: j.moraEm === modelData || (!j.interno && (j.encosta(modelData) || (j.naFolha && j.t === modelData)))
            function decide() { active = quer || (active && j.naMao) }
            onQuerChanged: decide(); Component.onCompleted: decide(); onActiveChanged: if (!active && modelData && modelData.janelaQt) modelData.janelaQt.solta()
            Connections { target: j; function onNaMaoChanged() { cp.decide() } } } }
    function copiaEm(x) { for (var i = 0; i < copias.count; i++) { var c = copias.objectAt(i); if (c && c.modelData === x) return c.item } return null }
    // a imagem dele nesta tela, ou null se ali nao ha: ai quem precisa tira uma foto da mioloMora
    function mioloEm(x) { copias.count; if (x === raiz) return moraEm ? null : miolo; var c = copiaEm(x); return c ? c.miolo : null }
    readonly property Item mioloMora: { var c = moraEm ? copiaEm(moraEm) : null; return c ? c.miolo : miolo }
    readonly property real tam0: Math.min(.12, 86 / Math.max(1, width))      // recolhido: do tamanho do icone, em qualquer largura
    readonly property real tamF: seco ? .3 + .7 * f : tam0 + (1 - tam0) * f
    // recolhendo ou abrindo, o canto e o mesmo da folha de tela cheia, medido na tela: sem dividir pelo tamanho ele encolhia junto e o app ficava quadrado
    readonly property bool voando: f > 0 && (f < 1 || (lugar === "min" && !solto))
    function raioEm(c) { return voando ? Math.min(width / 2, height / 2, E.canto(43, f, c) / tamF) : solto ? c : 0 }
    readonly property real voaX: espiada && f === 0 ? -5000 : seco ? (1 - f) * width * .35 : (1 - f) * (origem.x - x - width * tam0 / 2)
    readonly property real voaY: espiada && f === 0 ? 0 : seco ? (1 - f) * height * .35 : (1 - f) * (origem.y - y - height * tam0 / 2)
    visible: (f > 0 && !fora) || espiada; opacity: naRota && raiz.rota.fase === "viaja" ? 0 : folha.fase === "voa" && folha.ate && folha.ident === ident ? 0 : espiada ? 1 : Math.min(1, f * 7)      // enquanto a folha voa, ele ja esta no lugar, sem aparecer. Encolhe opaco e so some bem pequeno: antes o fundo aparecia no meio do texto
    transform: [Scale { origin.x: 0; origin.y: 0; xScale: j.tamF; yScale: xScale },
                Translate { x: j.voaX; y: j.voaY }]
    onMetaChanged: Qt.callLater(arruma)
    onNaTelaChanged: { if (naTela) { seco = false; Qt.callLater(arruma); foca() } }
    onProntoChanged: foca()
    function foca() { if (naTela && sup) sup.takeFocus() }
    property var sup: null
    readonly property bool comMenu: { for (var i = 0, n = raiz.menusApps.count; i < n; i++) { var x = raiz.pops[raiz.menusApps.get(i).uid]; if (x && topo && raiz.popRaiz(x) === topo.surface) return true } return false }
    readonly property alias miolo: miolo      // a imagem do app, para o cartao de "Dividir com"
    Rectangle { visible: j.solto; anchors.fill: parent; radius: j.raioEm(raiz.canto); color: "transparent"; border.width: 1; border.color: Qt.rgba(1, 1, 1, .28); z: 3 }
    PointHandler { enabled: j.solto || raiz.mons.length > 1; onActiveChanged: if (active) j.naFrente() }
    // solto: barra e app sao uma peca so, recortada nos quatro cantos (o app em si e sempre quadrado)
    Rectangle { id: molde; anchors.fill: parent; radius: j.raioEm(raiz.canto); visible: false; layer.enabled: j.solto || j.voando; layer.smooth: true; layer.textureSize: peca.layer.textureSize }
    Item { id: peca; anchors.fill: parent
        layer.enabled: j.solto || j.voando; layer.smooth: true; layer.textureSize: Qt.size(Math.round(j.folhaTam.width * 1.5), Math.round(j.folhaTam.height * 1.5))
        layer.effect: MultiEffect { autoPaddingEnabled: false; maskEnabled: true; maskThresholdMin: .5; maskSpreadAtMin: 1; maskSource: molde }
        Rectangle { visible: j.solto; anchors.fill: parent; color: raiz.painel }
        TituloJanela { visible: j.titulo > 0; width: parent.width; uid: j.uid }
    Item { id: miolo; anchors.fill: parent; anchors.topMargin: j.tituloVe; clip: true
        Rectangle { anchors.fill: parent; color: j.interno ? "transparent" : j.veu ? raiz.painel : "#121214" }
        Fundo { visible: j.interno; anchors.fill: parent; liso: true }
        MouseArea { visible: j.interno; anchors.fill: parent; acceptedButtons: Qt.AllButtons; onWheel: {} }      // o que a pagina nao usa para aqui: o botao direito ia parar na tela inicial
        Bolinha { visible: j.interno && !!j.moraEm; ident: j.ident; tam: 96; y: (miolo.height - 96) / 2; x: (Math.max(0, j.x) + Math.min(raiz.width, j.x + j.width)) / 2 - j.x - 48 }      // chegando do outro monitor, ainda na mao: no meio do pedaco que se ve
        Loader { x: -j.geo.x * j.cabeX; y: -j.geo.y * j.cabeY; width: parent.width; height: parent.height; transform: Scale { xScale: j.cabeX; yScale: j.cabeY } active: !j.interno && !!j.topo; sourceComponent: superficie }
        Loader { anchors.fill: parent; active: j.interno && !j.moraEm; asynchronous: true; source: raiz.arquivoDa(j.ident); onLoaded: { if (item.hasOwnProperty("ident")) item.ident = j.ident; if (item.hasOwnProperty("jan")) item.jan = j; j.pronto = true } } }
 }
    Repeater { model: j.interno ? 0 : raiz.menusApps
        Item { id: mp; required property int uid; property var x0: raiz.pops[uid]; property bool meu: !!x0 && !!j.topo && raiz.popRaiz(x0) === j.topo.surface
            property var pos: meu ? raiz.popPos(x0, raiz.limiteDe(j, x0)) : ({ x: 0, y: 0 })
            property rect g: x0 ? x0.s.windowGeometry : Qt.rect(0, 0, 0, 0)
            visible: meu; x: pos.x - g.x; y: pos.y - g.y + j.titulo; onGChanged: if (meu && g.height > 0) raiz.popCabe(x0, Qt.size(g.width, g.height))
            Superficie { id: ms; focusOnClick: false      // o teclado fica na janela: ao perder, o Chromium fecha o menu antes de o clique valer
                Component.onCompleted: if (mp.meu) shellSurface = mp.x0.s
                onSurfaceDestroyed: raiz.popSome(mp.uid) } } }
    // entrar / sair da tela cheia: a ultima imagem do app fica parada enquanto ele se acerta, e a nova aparece por cima
    Rectangle { id: tampa; radius: j.solto ? raiz.canto : 0; anchors.fill: parent; color: "black"; opacity: 0; visible: opacity > 0; clip: true
        Loader { y: j.titulo; active: tampa.visible && !j.interno; sourceComponent: ShaderEffectSource { sourceItem: miolo; live: false; Component.onCompleted: { width = miolo.width; height = miolo.height } } }
        NumberAnimation on opacity { id: some1; running: false; to: 0; duration: 160 } Timer { id: destampa; interval: 260; onTriggered: some1.start() } }
    Loader { active: j.solto; z: 4; anchors.fill: parent; sourceComponent: BordasJanela { j: janelaEu } }
    Loader { active: j.titulo > 0; z: 5; anchors.fill: parent; sourceComponent: Item { PilulaJanela { uid: j.uid } } }
    CantosPretos { liga: j.t.dividida && !j.solto }      // das metades
    Component { id: superficie
        Superficie { id: s; output: (j.nitidaEm || raiz).tela      // so no outro monitor: o app desenha na densidade de la, sem reduzir
            // dentro da superficie: o app fica com o clique, e quem esta por fora nao o ve
            PointHandler { acceptedButtons: Qt.AllButtons; onActiveChanged: { j.tocouApp(active, raiz.cena(point.scenePosition, null)); if (active) j.naFrente() } onPointChanged: if (active) j.mexeu(raiz.cena(point.scenePosition, null)) }
            Component.onCompleted: { shellSurface = j.topo.surface; j.sup = s; if (s.surface && s.surface.hasContent) j.pronto = true }   // app rapido ja desenhou antes de chegar aqui
            onSurfaceDestroyed: { bufferLocked = true; if (j.lugar === "cheia" && j.f === 1 && !j.seco) j.t.abertura.volta(j.ident, () => { j.saindo = true; j.t.tiraDaTela(j.uid) }); else { j.saindo = true; if (j.lugar === "cheia" && j.seco) j.t.tiraDaTela(j.uid); else raiz.tira(j.uid) } }      // seco: ele ja recolhe sozinho, sem a folha com a cor do app por cima
            Connections { target: s.surface; function onHasContentChanged() { if (s.surface && s.surface.hasContent) j.pronto = true } } } }
}
