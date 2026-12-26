import QtQuick
import ".."
import "../pecas"
import "../paginas"
import "../barras"
import "../monitores/monitores.js" as M
import "Encaixe.js" as E
// a tela e os monitores numa pagina so. Com dois: o desenho deles no alto, o que e do escolhido, e o que vale para todos. Com um, comeca direto nas opcoes.
// so a posicao e o principal ficam em rascunho ate Aplicar. O resto vale na hora
Item { id: pt; height: Math.max(esq.height, dir.y + dir.height)
    readonly property bool larga: width > 1052      // duas colunas
    readonly property real col: larga ? (width - 28) / 2 : width
    property var rasc: null                 // { principal, mons }: ainda nao aplicado
    readonly property var mesa: rasc || mon.mesa
    readonly property var mons: mesa.mons
    readonly property bool dois: mons.length > 1
    property int sel: 0
    readonly property bool muitos: mons.length > 2      // ai o que e de cada monitor aparece so para o escolhido: com dez, uma linha por monitor encheria a pagina
    readonly property int i: Math.max(0, Math.min(sel, mons.length - 1))      // 0 = a Caixinha
    readonly property var eu: mons[i] || null
    readonly property bool minha: i === 0
    readonly property string qual: dois && eu ? " · " + eu.nome : ""
    property var res: ({ lista: [], dele: "", atual: "" })
    Component.onCompleted: res = sis.modos()
    // taxa de atualizacao do monitor escolhido: so as que ele aceita na resolucao de agora
    readonly property var tx: sis.hzVez && eu && eu.id ? sis.taxas(eu.id) : ({ lista: [], agora: 0, escolhida: 0 })
    readonly property var hzs: [[0, "Automática", "A do monitor"]].concat(tx.lista.map((h, k) => [h, h + " Hz", k === 0 && tx.lista.length > 1 ? "A mais fluida" : ""]))
    function escolheTaxa(v) { if (v !== tx.escolhida) sis.poeTaxa(eu.id, v) }      // na hora, com tudo aberto; ModoTela.qml pergunta se ficou bom
    Connections { target: mon; function onMudou() { pt.rasc = null } }
    function prepara(l) { if (l === "brilho") sel = 0; else if (l === "usar") sel = 1 }      // da busca: a linha que e de um monitor so
    function muda(p, l) { var o = mon.mesa, igual = p === o.principal && l.every((m, i) => m.x - l[0].x === o.mons[i].x - o.mons[0].x && m.y - l[0].y === o.mons[i].y - o.mons[0].y); rasc = igual ? null : { principal: p, mons: l } }
    function aplica() { if (mon.aplica(JSON.stringify(mons.map(m => ({ id: m.id, x: m.x, y: m.y }))), mesa.principal)) rasc = null }
    // -- a Caixinha guarda a escala de cada orientacao; o segundo e o mon.veste
    readonly property bool deitada: (raiz.casa || raiz).paisagem
    readonly property var giros: [[0, "Horizontal", "", "stay_current_landscape"], [270, "Vertical", "", "stay_current_portrait"], [90, "Vertical (virado)", "", "stay_current_portrait"]]
    readonly property var lados: [["deitada", "Horizontal", "", "stay_current_landscape"], ["pe", "Vertical", "", "stay_current_portrait"], ["deitada_inv", "Horizontal (virado)", "", "stay_current_landscape"], ["pe_inv", "Vertical (virado)", "", "stay_current_portrait"]]
    readonly property var tons: [[-2, "Fria"], [-1, "Pouco fria"], [0, "Natural"], [1, "Pouco quente"], [2, "Quente"]]
    readonly property var letras: [[.9, "Menor"], [1, "Normal"], [1.08, "Maior"], [1.15, "Grande"]]
    readonly property var escalas: [[110, "110%", "Tudo maior"], [100, "100%", ""], [90, "90%", ""], [80, "80%", ""], [70, "70%", "Cabe mais coisa"]]
    readonly property int escala: minha ? (aj.v.tela_escala || {})[deitada ? "deitada" : "pe"] || 100 : eu.tam || 100
    function vezes(t) { return t.replace("x", " × ") }
    // a saida do segundo fica sempre na resolucao dele; a menor e desenhada no meio, sem esticar
    readonly property var modos: { if (minha) return [["", "Automática", res.dele ? "A do monitor, " + vezes(res.dele) : "A do monitor"]].concat(res.lista.map(m => [m, vezes(m), ""]))
        var w = eu.px[0], h = eu.px[1], c = Math.round(h * 16 / 9 / 2) * 2, l = [[true, w + " × " + h, "Recomendada"]]; if (c <= w * .98) l.push([false, c + " × " + h, "No meio, com barras pretas dos lados"]); return l }
    function nome(l, v) { var o = l.find(x => x[0] === v); return o ? o[1] : "" }
    function escolheEscala(v) { if (!minha) return mon.veste(eu.giro, v, eu.larga, eu.edid); var e = Object.assign({ pe: 100, deitada: 80 }, aj.v.tela_escala); e[deitada ? "deitada" : "pe"] = v; aj.muda("tela_escala", e) }
    function escolheModo(v) { if (!minha) return mon.veste(eu.giro, eu.tam, v, eu.edid)
        raiz.pergunta("Trocar a resolução?", "A interface reinicia e fecha os apps abertos. Depois ela pergunta se ficou bom; sem resposta em 15 segundos, volta como era.", "Trocar", () => sis.poeModo(v)) }
    readonly property string fecha: mon.segundo.vivo ? "" : " A interface reinicia e fecha os apps abertos."
    function liga() { if (mon.segundo.vivo) return mon.ligaSegundo(true); raiz.pergunta("Ligar " + mon.segundo.nome + "?", fecha.trim(), "Ligar", () => mon.ligaSegundo(true)) }
    function desliga() { var e = dois && !minha ? eu.edid : ""; raiz.pergunta("Desligar " + (e ? eu.nome : mon.segundo.nome) + "?", "As janelas dele vêm para o " + mons[0].nome + ". A posição e os ajustes dele ficam guardados." + fecha, "Desligar", () => e ? mon.desligaUm(e) : mon.ligaSegundo(false)) }
    readonly property Component rodape: rasc ? botoes : null
    Component { id: botoes; Row { spacing: 10; BotaoTexto { width: (parent.width - 10) / 2; texto: "Desfazer"; onTocou: pt.rasc = null } BotaoTexto { width: (parent.width - 10) / 2; texto: "Aplicar"; destaque: true; onTocou: pt.aplica() } } }

    Column { id: esq; width: pt.col; spacing: 12
        Rectangle { id: q; objectName: "l:arr"; visible: pt.dois; width: parent.width; height: pt.muitos ? 330 : 270; radius: 22; color: Qt.rgba(0, 0, 0, .28); clip: true
            // o desenho inteiro cabe com folga; durante o arrasto ele nao muda de tamanho
            property int pega: -1; property real px: 0; property real py: 0
            property var v: ({ k: .1, x: 0, y: 0 })
            function conta() { var l = pt.mons; if (!l.length || pega >= 0) return
                var x0 = Math.min(...l.map(m => m.x)), y0 = Math.min(...l.map(m => m.y)), w = Math.max(...l.map(m => m.x + m.w)) - x0, h = Math.max(...l.map(m => m.y + m.h)) - y0, k = Math.min((width - 56) / w, (height - 56) / h)
                v = { k: k, x: (width - w * k) / 2 - x0 * k, y: (height - h * k) / 2 - y0 * k } }
            onWidthChanged: conta(); Component.onCompleted: conta()
            Connections { target: pt; function onMonsChanged() { q.conta() } }
            Repeater { model: pt.mons.length
                Rectangle { id: t; required property int index; readonly property var m: pt.mons[index] || ({ x: 0, y: 0, w: 1, h: 1, nome: "", id: "", num: 0 }); readonly property bool minha: q.pega === index
                    x: minha ? q.px : q.v.x + m.x * q.v.k; y: minha ? q.py : q.v.y + m.y * q.v.k; z: minha ? 2 : 1; width: m.w * q.v.k - 3; height: m.h * q.v.k - 3; radius: Math.min(10, width * .16, height * .16)
                    Behavior on x { enabled: q.pega < 0; NumberAnimation { duration: 170; easing.type: Easing.OutCubic } } Behavior on y { enabled: q.pega < 0; NumberAnimation { duration: 170; easing.type: Easing.OutCubic } }
                    color: Qt.tint("#3A4150", Qt.alpha(raiz.realce, pt.sel === index ? .45 : 0)); border.width: pt.sel === index ? 2 : 1; border.color: pt.sel === index ? raiz.realce : Qt.rgba(1, 1, 1, .3)
                    Column { anchors.centerIn: parent; width: parent.width - 8
                        Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: t.m.num; tam: Math.max(12, Math.min(30, t.width * .5, t.height * .45)); font.weight: Font.DemiBold }
                        Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: t.m.nome; tam: 13; visible: t.width > 62 && t.height > 62 }
                        Icone { visible: mon.temPrincipal && pt.mesa.principal === t.m.id; width: parent.width; text: "star"; tam: 18; color: "#F2C14E" } }
                    MouseArea { anchors.fill: parent; preventStealing: true; property point de; property point era
                        onPressed: e => { pt.sel = t.index; de = mapToItem(q, e.x, e.y); era = Qt.point(t.x, t.y) }
                        onPositionChanged: e => { var a = mapToItem(q, e.x, e.y); if (q.pega < 0 && Math.hypot(a.x - de.x, a.y - de.y) < 8) return
                            q.px = Math.max(-t.width / 2, Math.min(q.width - t.width / 2, era.x + a.x - de.x)); q.py = Math.max(-t.height / 2, Math.min(q.height - t.height / 2, era.y + a.y - de.y)); q.pega = t.index }
                        onReleased: { if (q.pega < 0) return; var l = E.gruda(pt.mons, t.m.id, (q.px - q.v.x) / q.v.k, (q.py - q.v.y) / q.v.k, n => M.mesaValida(n)); q.pega = -1; pt.muda(pt.mesa.principal, l); q.conta() }
                        onCanceled: { q.pega = -1; q.conta() } } } } }
        // pelo nome: no desenho, um monitor de muitos fica pequeno para o dedo
        Flow { visible: pt.muitos; width: parent.width; spacing: 8
            Repeater { model: pt.muitos ? pt.mons.length : 0
                Rectangle { id: ch; required property int index; readonly property var m: pt.mons[index] || ({ num: 0, nome: "" }); readonly property bool eu: pt.i === index; width: Math.min(tn.implicitWidth + 28, pt.col); height: 40; radius: 20
                    color: eu ? raiz.realce : Qt.rgba(1, 1, 1, .1); Txt { id: tn; anchors.centerIn: parent; width: Math.min(implicitWidth, ch.width - 24); text: ch.m.num + " · " + ch.m.nome; tam: 15; color: ch.eu ? raiz.sobreRealce : "white" }
                    MouseArea { anchors.fill: parent; onClicked: pt.sel = ch.index } } } }
        Txt { visible: pt.dois; x: 4; width: parent.width - 8; text: "Arraste cada monitor para o lado em que ele está de verdade."; tam: 13; opacity: .75; wrapMode: Text.WordWrap; maximumLineCount: 3 }
        Item { objectName: "l:ident"; visible: pt.dois && mon.temCima; width: bi.width; height: bi.height; BotaoTexto { id: bi; texto: "Identificar"; icone: "looks_one"; enabled: !pt.rasc; opacity: enabled ? 1 : .5; onTocou: mon.identifica() } }
        Rotulo { visible: pt.dois; text: pt.dois ? pt.eu.num + " · " + pt.eu.nome : "" }
        Caixa { Column { objectName: "l:brilho"; visible: pt.minha && wd.brilho >= 0; width: parent.width; bottomPadding: 8; topPadding: 6; Txt { text: "Brilho"; tam: 16; font.weight: Font.DemiBold; height: 30 } Brilho { width: parent.width; height: 42 } }
            Lin { objectName: "l:or"; visible: pt.minha || mon.segueVeste; icone: "screen_rotation"; cor: "#0F7F8C"; nome: "Orientação"; sub: pt.minha ? pt.nome(pt.lados, aj.v.tela_lado) : pt.nome(pt.giros, pt.eu.giro); seta: true; onTocou: pt.minha ? eLado.aberta = true : eGiro.aberta = true }
            Lin { objectName: "l:res"; visible: !pt.minha || pt.res.lista.length > 0; icone: "aspect_ratio"; cor: "#185FA5"; nome: "Resolução"; seta: pt.minha || mon.segueVeste && pt.modos.length > 1; onTocou: eModo.aberta = true
                sub: !pt.minha ? pt.eu.area[2] + " × " + pt.eu.area[3] + (pt.eu.larga === false ? ", com barras pretas" : "") : pt.res.atual ? pt.vezes(pt.res.atual) : "Automática" + (pt.res.dele ? ", " + pt.vezes(pt.res.dele) : "") }
            Lin { objectName: "l:hz"; visible: pt.tx.lista.length > 0; icone: "speed"; cor: "#C2571A"; nome: "Taxa de atualização"; sub: (pt.tx.escolhida ? "" : "Automática, ") + pt.tx.agora + " Hz"; seta: true; onTocou: eHz.aberta = true }
            Lin { objectName: "l:esc"; visible: pt.minha || mon.segueVeste; icone: "zoom_out_map"; cor: "#534AB7"; nome: "Escala"; sub: pt.escala + "%"; seta: true; onTocou: eEscala.aberta = true }
            Lin { objectName: "l:usar"; visible: pt.dois && !pt.minha; icone: "desktop_windows"; cor: "#5F6B8A"; nome: "Usar este monitor"; linhasSub: 3
                sub: pt.eu.ligado ? "Desligado, as janelas dele vêm para o " + pt.mons[0].nome : "Sem resposta. Veja se ele está ligado e se o cabo está firme"
                Chave { valor: true; onMudou: { pediu = -1; pt.desliga() } } } } }

    Column { id: dir; x: pt.larga ? pt.col + 28 : 0; y: pt.larga ? 0 : esq.height + 12; width: pt.col; spacing: 12
        Caixa { visible: pt.dois && mon.temPrincipal; Lin { objectName: "l:prin"; icone: "star"; cor: "#C98A0C"; nome: "Monitor principal"; sub: { var p = pt.mons.find(m => m.id === pt.mesa.principal); return (p ? p.nome : "") + " · fica com a hora, a central e os avisos" } seta: true; onTocou: ePrin.aberta = true } }
        Rotulo { text: pt.dois ? "Vale para todos" : "Cor e texto" }
        Caixa { Lin { objectName: "l:tom"; icone: "palette"; cor: "#D85A30"; nome: "Tom da tela"; sub: pt.nome(pt.tons, aj.v.cor_balanco); seta: true; onTocou: eTom.aberta = true }
            Lin { objectName: "l:txt"; icone: "format_size"; cor: "#378ADD"; nome: "Tamanho do texto"; sub: pt.nome(pt.letras, aj.v.escala); seta: true; onTocou: eTexto.aberta = true }
            Lin { icone: "dark_mode"; cor: "#5A4BC0"; nome: "Modo noturno"; sub: a.sub("noturno"); seta: true; onTocou: a.vai("noturno") }
            Lin { icone: "bedtime"; cor: "#3949AB"; nome: "Modo descanso"; sub: a.sub("descanso"); seta: true; onTocou: a.vai("descanso") } }
        Caixa { visible: pt.dois && mon.temCima || !pt.dois && mon.segundo.tem || !!mon.segundo.vivo
            Lin { objectName: "l:toque"; visible: pt.dois && mon.temCima; icone: "touch_app"; cor: "#149A72"; nome: "Conferir o toque"; sub: "Uma tela por vez. Só confere, não muda nada"; seta: true; onTocou: mon.confereToque() }
            Lin { objectName: pt.dois ? "" : "l:usar"; visible: !pt.dois && mon.segundo.tem; icone: mon.segundo.ligada ? "desktop_windows" : "tv_off"; cor: "#5F6B8A"; nome: mon.segundo.nome; linhasSub: 3
                sub: mon.procurando ? "Procurando…" : mon.segundo.ligada ? "Sem resposta. Veja se ele está ligado e se o cabo está firme" : "Desligado"
                BotaoTexto { visible: mon.segundo.ligada; texto: "Desligar"; onTocou: pt.desliga() }
                BotaoTexto { visible: !mon.procurando; texto: mon.segundo.ligada ? "Tentar" : "Ligar"; onTocou: pt.liga() } }
            Repeater { model: mon.apagados; Lin { id: la; required property var modelData; icone: "tv_off"; cor: "#5F6B8A"; nome: modelData.nome; sub: "Desligado"; BotaoTexto { texto: "Ligar"; onTocou: mon.ligaUm(la.modelData.porta) } } }
            Lin { objectName: "l:procura"; visible: !!mon.segundo.vivo; icone: "search"; cor: "#0F7F8C"; nome: "Procurar monitores"; sub: mon.procurando ? "Procurando…" : "Se o monitor não apareceu sozinho"; seta: !mon.procurando; onTocou: mon.procura() } } }

    EscolheUm { id: ePrin; titulo: "Monitor principal"; opcoes: pt.mons.map(m => [m.id, m.num + " · " + m.nome, ""]); valor: pt.mesa.principal; nota: "Só muda depois de Aplicar."; onEscolheu: v => pt.muda(v, pt.mons) }
    EscolheUm { id: eTom; titulo: "Tom da tela"; opcoes: pt.tons; valor: aj.v.cor_balanco; onEscolheu: v => aj.muda("cor_balanco", v) }
    EscolheUm { id: eTexto; titulo: "Tamanho do texto"; opcoes: pt.letras; valor: aj.v.escala; onEscolheu: v => aj.muda("escala", v) }
    EscolheUm { id: eEscala; titulo: "Escala" + pt.qual; opcoes: pt.escalas; valor: pt.escala; nota: !pt.minha ? "Muda só neste monitor." : "Vale só para " + (pt.deitada ? "horizontal" : "vertical") + ". A outra orientação guarda a dela."; onEscolheu: v => pt.escolheEscala(v) }
    EscolheUm { id: eLado; titulo: "Orientação" + pt.qual; opcoes: pt.lados; valor: aj.v.tela_lado; nota: "Vire o monitor também. Horizontal e vertical guardam cada um a sua tela inicial."; onEscolheu: v => aj.muda("tela_lado", v) }
    EscolheUm { id: eGiro; titulo: "Orientação" + pt.qual; opcoes: pt.giros; valor: pt.eu ? pt.eu.giro : 0; nota: "Vire o monitor também."; onEscolheu: v => mon.veste(v, pt.eu.tam, pt.eu.larga, pt.eu.edid) }
    EscolheUm { id: eHz; titulo: "Taxa de atualização" + pt.qual; opcoes: pt.hzs; valor: pt.tx.escolhida; nota: "Quanto maior, mais liso o movimento."; onEscolheu: v => pt.escolheTaxa(v) }
    EscolheUm { id: eModo; titulo: "Resolução" + pt.qual; opcoes: pt.modos; valor: pt.minha ? pt.res.atual : pt.eu.larga !== false; onEscolheu: v => pt.escolheModo(v) } }
