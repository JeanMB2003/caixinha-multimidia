import QtQuick
import "relogio/Tempo.js" as T
import "abrir"
import "bandeja" as Bj
import "relogio" as Re
import "guardados" as Gd
// barra: em pe 6 lugares e ate 5 fixados; deitada 13 e 12. Com mais apps abertos, o ultimo lugar vira o "+N" (BarraMais.qml)
Rectangle {
    id: b
    readonly property int cabem: Math.max(3, Math.min(13, Math.floor((width - (raiz.segundo ? 82 : raiz.paisagem ? 330 : 312)) / 64)))      // no segundo monitor (monitores/Area.qml) os fixados sao os dele, e a hora, a bandeja e o teclado ficam so na caixinha
    readonly property int vao: !raiz.paisagem && !raiz.segundo && lugares > 5 ? 62 : 64
    readonly property int lugares: itens.length + (sobra.length ? 1 : 0)
    readonly property int maxFixos: cabem - 1
    readonly property var todosFixos: (raiz.segundo ? cx.fixadosPor[raiz.chave] || [] : cx.fixados).filter(i => raiz.app(i))
    readonly property var fixos: todosFixos.slice(0, maxFixos)
    function guardaFixos(l) { l = l.concat(todosFixos.slice(maxFixos).filter(i => l.indexOf(i) < 0)); if (raiz.segundo) cx.poeFixadosDe(raiz.chave, l); else cx.poeFixados(l) }      // os que so cabem com a tela deitada continuam guardados
    property var itens: []           // o que esta desenhado
    property var ordem: []           // lugar de cada um (muda enquanto arrasta)
    property var sobra: []           // os que foram para o "+N"
    property var par: []             // dois apps guardados juntos: um icone so, no lugar do primeiro
    property int espaco: -1          // lugar aberto para um app que vem de fora
    property bool fora: false        // app da barra levado para a tela
    property bool tocando: dedo.active
    PointHandler { id: dedo }
    radius: 24; color: Qt.alpha(raiz.barraCor, .93); border.width: 1; border.color: Qt.rgba(1, 1, 1, .10)

    function atualiza() {
        if (arrasto.ativo) return
        espaco = -1; fora = false
        var f = fixos, ab = [], s = [], q = raiz.par.map(u => raiz.identDe(u)).filter(i => i)
        if (q.length && f.indexOf(q[1]) >= 0 && f.indexOf(q[0]) < 0) q.reverse()      // o que ja mora na barra leva o outro
        par = q
        if (q.length) f = f.filter(x => x !== q[1])
        for (var i = 0; i < raiz.janelas.count; i++) { var n = raiz.janelas.get(i).ident; if (!raiz.aberto(n) || raiz.noOutro(n)) continue; if (n !== q[1] && f.indexOf(n) < 0 && ab.indexOf(n) < 0) ab.push(n) }
        for (var c of raiz.chegandoAqui) if (f.indexOf(c) < 0 && ab.indexOf(c) < 0) ab.push(c)      // abrindo minimizado: o lugar ja aparece
        if (f.length + ab.length > cabem) {   // o app que esta na tela tem preferencia no lugar que sobrar
            ab = ab.filter(x => raiz.visivel(x)).concat(ab.filter(x => !raiz.visivel(x)))
            f = f.slice(0, maxFixos); s = ab.slice(maxFixos - f.length); ab = ab.slice(0, maxFixos - f.length)
        }
        var t = f.concat(ab)
        if (String(t) !== String(itens)) itens = t
        ordem = itens; casa()
        if (String(s) !== String(sobra)) sobra = s
        if (!s.length) raiz.mais = false
    }
    // so entra quem chegou e sai quem saiu: refazer todos os icones a cada app aberto engasgava a animacao
    ListModel { id: postos }
    function casa() {
        for (var i = postos.count - 1; i >= 0; i--) if (itens.indexOf(postos.get(i).ident) < 0) postos.remove(i)
        for (var id of itens) { var tem = false; for (i = 0; i < postos.count; i++) if (postos.get(i).ident === id) { tem = true; break } if (!tem) postos.append({ ident: id }) } }
    Component.onCompleted: atualiza()
    onFixosChanged: atualiza()
    Connections { target: raiz; function onVersaoChanged() { b.atualiza() } }

    // quem esta no dedo sai da barra e o lugar dele se fecha; desistindo, abre de novo antes de ele chegar. Do par, sai so o que foi puxado e o outro fica
    readonly property string levado: arrasto.ativo && (arrasto.de === "barra" || arrasto.de === "mini") ? arrasto.ident : ""
    readonly property bool umDoPar: !!levado && arrasto.de === "mini" && par.indexOf(levado) >= 0
    readonly property int buraco: levado && !umDoPar && !arrasto.voltando && (arrasto.de === "mini" || fora) ? ordem.indexOf(levado) : -1
    readonly property real cheia: Math.max(0, lugares * vao - 6)      // largura da fileira com todos nela
    function meioDe(w) { return Math.round(62 + Math.max(0, dir.x - 66 - w) / 2) }
    function poucoDe(id) { var c = centro(id), k = par.indexOf(id), y = raiz.height - 43; return k < 0 ? { x: c.x, y: y, tam: 46 } : { x: c.x - 10.5 + k * 21, y: y - 6.5 + k * 13, tam: 33 } }      // o ponto exato do icone, mesmo dentro do par
    function xDe(i) { return b.x + meioDe(cheia) + i * vao + 29 }
    function centro(ident) {   // para onde as janelas minimizam
        var i = itens.indexOf(par[1] === ident ? par[0] : ident)
        if (i < 0 && sobra.indexOf(ident) >= 0) i = itens.length
        return Qt.point(i < 0 ? raiz.width / 2 : xDe(i), raiz.height - 41)
    }
    readonly property string sobre: nm.k >= 0 && nm.k < ordem.length ? ordem[nm.k] : ""        // app embaixo do mouse
    function centroX(ident) { return faixa.x + Math.max(0, ordem.indexOf(ident)) * vao + 29 }
    function podeFixar() { return fixos.length < maxFixos }
    function aviso() { raiz.avisa("A barra fixa até " + maxFixos + " apps. Desafixe um antes.") }
    function fixa(ident, sim) {
        if (sim && !podeFixar()) return aviso()
        guardaFixos(sim ? fixos.concat([ident]) : fixos.filter(x => x !== ident))
    }

    // -- app que vem de fora (gaveta, inicio, "+N") por cima da barra
    function abreEspaco(x) {
        if (x < 0 || !podeFixar() || fixos.indexOf(arrasto.ident) >= 0) { espaco = -1; return }
        espaco = Math.max(0, Math.min(fixos.length, Math.floor((x - xDe(0)) / vao) + 1))
    }
    function recebe(ident) {
        if (fixos.indexOf(ident) >= 0) return false
        if (!podeFixar()) { aviso(); return false }
        var k = Math.max(0, espaco), f = fixos.slice()
        f.splice(k, 0, ident)
        arrasto.encaixa(xDe(k), raiz.height - 46, 46, () => guardaFixos(f))
        return true
    }
    // -- arrastar um app da propria barra: de lado muda a ordem, para cima vai para a tela
    function leva(x, y) {
        if (!fora && y < raiz.height - (raiz.paisagem && raiz.height < 900 ? 98 : 116)) {      // na horizontal os destinos sao baixos: aparecem assim que o icone sai da barra
            fora = true; ordem = itens } else if (fora && y > raiz.height - 84) fora = false
        if (fora) return false
        var id = arrasto.ident, k = Math.max(0, Math.min(itens.length - 1, Math.round((arrasto.fx - xDe(0)) / vao))), o = itens.filter(i => i !== id)
        o.splice(k, 0, id)
        if (String(o) !== String(ordem)) ordem = o
        return true
    }
    function solta() {
        var id = arrasto.ident, k = ordem.indexOf(id), n = fixos.length, novo = null
        if (fixos.indexOf(id) >= 0) novo = ordem.filter(i => fixos.indexOf(i) >= 0)
        else if (k < n || (k === n && k !== itens.indexOf(id))) {   // aberto solto entre os fixados: fixa ali
            if (podeFixar()) novo = ordem.filter(i => i === id || fixos.indexOf(i) >= 0); else aviso()
        }
        if (novo && par.length && fixos.indexOf(par[1]) >= 0) novo.push(par[1])
        if (!novo) { ordem = itens; k = itens.indexOf(id) }
        arrasto.encaixa(xDe(k), raiz.height - 46, 46, () => { if (novo && String(novo) !== String(fixos)) guardaFixos(novo) })
    }

    // tocar: inicio. Segurar (ou botao direito): gaveta de apps
    // mouse parado em cima dele: um anel se completa e a gaveta abre. Depois de clicar, so de novo quando o mouse sair e voltar
    Item { id: pa; property bool feito: false; readonly property bool conta: hv.hovered && !feito && !raiz.gaveta && !arrasto.ativo; x: 7; width: 54; height: 54; anchors.verticalCenter: parent.verticalCenter; z: 1
        onContaChanged: if (conta) enche.restart(); else { enche.stop(); an.v = 0 }
        Connections { target: raiz; function onGavetaChanged() { pa.feito = true } }
        Re.Anel { id: an; anchors.fill: parent; esp: 3; v: 0; cor: raiz.realce; visible: v > 0 }
        SequentialAnimation { id: enche; PauseAnimation { duration: 150 } NumberAnimation { target: an; property: "v"; from: 0; to: 1; duration: 500 } ScriptAction { script: { pa.feito = true; raiz.gaveta = true } } } }
    Redondo { HoverHandler { id: hv; acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad; onHoveredChanged: if (!hovered) pa.feito = false }
        direito: true; icone: "radio_button_unchecked"; tam: 48; x: 10; anchors.verticalCenter: parent.verticalCenter; onTocou: { pa.feito = true; raiz.vaiInicio() } onSegurou: raiz.gaveta = !raiz.gaveta }

    // um dos dois do icone duplo. Puxado o outro, este toma o lugar inteiro; desistindo, os dois se ajeitam de novo
    component DoPar: Bolinha { id: dp; property int k: 0; ident: b.par[k] || ""; readonly property bool foi: b.umDoPar && b.levado === ident; readonly property bool so: b.umDoPar && !foi && !arrasto.voltando; property real s: so ? 1 : 0; Behavior on s { NumberAnimation { duration: 190; easing.type: Easing.OutCubic } }
        tam: 33 + 13 * s; x: k * 21 * (1 - s) + 4 * s; y: k * 13 * (1 - s); property real vis: 1; opacity: vis; scale: .4 + .6 * vis; onFoiChanged: { some1.stop(); if (foi) some1.restart(); else vis = 1 } NumberAnimation { id: some1; target: dp; property: "vis"; from: 1; to: 0; duration: 150; easing.type: Easing.OutCubic } }
    Item {
        id: faixa
        width: Math.max(0, b.cheia - (b.buraco >= 0 ? b.vao : 0)); height: 60
        // no meio do que sobra entre o inicio e os botoes da direita: nunca encosta neles
        x: b.meioDe(width); Behavior on x { NumberAnimation { duration: 170; easing.type: Easing.OutCubic } } anchors.verticalCenter: parent.verticalCenter
        Repeater {
            model: postos
            Item {
                id: it
                required property string ident
                readonly property string modelData: ident
                readonly property int lugar: b.ordem.indexOf(modelData)
                readonly property bool sai: b.espaco >= 0 && b.sobra.length > 0 && lugar === b.itens.length - 1   // desliza para dentro do "+N"
                width: 58; height: 60
                x: (lugar - (b.buraco >= 0 && lugar > b.buraco ? 1 : 0) + (b.espaco >= 0 && lugar >= b.espaco ? 1 : 0)) * b.vao; Behavior on x { NumberAnimation { duration: 170; easing.type: Easing.OutCubic } }
                opacity: sai ? 0 : vis
                readonly property bool foi: b.levado === modelData && !b.umDoPar; property real vis: 1
                onFoiChanged: { sumindo.stop(); if (!foi) vis = 1; else if (arrasto.de === "barra") vis = 0; else sumindo.restart() }      // puxado da propria barra ja esta no dedo; da miniatura, encolhe e some daqui
                NumberAnimation { id: sumindo; target: it; property: "vis"; from: 1; to: 0; duration: 150; easing.type: Easing.OutCubic } scale: .4 + .6 * vis
                readonly property bool dupla: b.par[0] === modelData
                Item { visible: it.dupla; x: 2; y: 5; width: 54; height: 46; DoPar { k: 0 } DoPar { k: 1 } }
                Bolinha { id: bo; opacity: it.dupla || abertura.esconde(it.modelData, "bar") || (voo.naBarra && voo.ident === it.modelData) ? 0 : 1; ident: it.modelData; tam: 46; x: 6; y: 5; scale: tq.pressed ? .9 : tq.sob ? 1.1 : 1; Behavior on scale { NumberAnimation { duration: 130 } } }
                Loader { active: raiz.chegandoAqui.indexOf(it.modelData) >= 0; x: 2; y: 1; width: 54; height: 54; sourceComponent: Gira { traco: 3; vale: !voo.naBarra } }
                PontoApp { ident: it.modelData }
                ToqueApp { id: tq; anchors.fill: parent; ident: it.modelData; de: "barra"; circulo: bo; direto: true; onTocou: raiz.abre(it.modelData, "cheia", 0, 0) }
                // sem som (tirado na miniatura): clicar no selo devolve. Fica por cima do toque do icone, entao o icone nao reage junto
                Rectangle { id: sm; readonly property var quais: (it.dupla ? b.par : [it.modelData]).filter(i => sap.mudos.indexOf(i) >= 0); visible: opacity > 0; enabled: quais.length > 0
                    opacity: quais.length && (bo.opacity > 0 || it.dupla) ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 130 } }
                    x: 36; y: 33; width: 20; height: 20; radius: 10; color: "#D64541"; border.width: 2; border.color: ms.containsMouse ? "white" : raiz.painel; Icone { anchors.centerIn: parent; text: "volume_off"; tam: 12; color: "white" }
                    MouseArea { id: ms; anchors.fill: parent; anchors.margins: -4; hoverEnabled: true; onClicked: { for (var i of sm.quais) sap.solta(i) } } }
            }
        }
        Item {
            visible: b.sobra.length > 0; x: (b.itens.length - (b.buraco >= 0 ? 1 : 0)) * b.vao; Behavior on x { NumberAnimation { duration: 170; easing.type: Easing.OutCubic } } width: 58; height: 60
            Rectangle {
                x: 6; y: 5; width: 46; height: 46; radius: 23
                color: raiz.mais ? raiz.realce : Qt.rgba(1, 1, 1, mm.pressed ? .28 : .12); border.width: raiz.mais ? 0 : 2; border.color: Qt.rgba(1, 1, 1, .45)
                Txt { anchors.centerIn: parent; text: "+" + b.sobra.length; tam: 17; font.weight: Font.DemiBold; color: raiz.mais ? raiz.sobreRealce : "white" }
            }
            MouseArea { id: mm; anchors.fill: parent; onClicked: raiz.mais = !raiz.mais }
        }
    }
    // nome do app com o mouse em cima
    Rectangle {
        id: nm
        readonly property int k: ponteiro.visible && ponteiro.y > raiz.height - 72 && raiz.docaVista && !arrasto.ativo && !menuApp.aberto && !raiz.mais ? Math.floor((ponteiro.x - b.x - faixa.x) / b.vao) : -1
        readonly property var ap: k >= 0 && k < b.itens.length ? raiz.app(b.itens[k]) : null
        visible: !!ap && !(miniaturas.aberta && miniaturas.ident === b.sobre); x: faixa.x + k * b.vao + 29 - width / 2; y: -42; width: nt.implicitWidth + 28; height: 32; radius: 16
        color: Qt.alpha(raiz.painel, .97); border.width: 1; border.color: Qt.rgba(1, 1, 1, .12)
        Txt { id: nt; anchors.centerIn: parent; tam: 14; text: nm.ap ? nm.ap.nome : "" }
    }
    Row {
        id: dir
        anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter; spacing: 8
        Gd.Botao { visible: !raiz.segundo }
        Bj.Setinha { visible: !raiz.segundo }
        Redondo { visible: !raiz.segundo && (!bj.dentro || raiz.teclado); icone: raiz.teclado ? "keyboard_hide" : "keyboard"; tam: 46; onTocou: { raiz.teclado = !raiz.teclado; gavetaItem.campo = "busca"; gavetaItem.digitando = raiz.gaveta && raiz.teclado } }
        Rectangle {
            id: ph; visible: !raiz.segundo; readonly property bool aceso: raiz.central || ajustesSolto.aberto; readonly property var t: tp.tempos.find(x => x.fim) || null; readonly property bool cabe: !!t && b.lugares < b.cabem
            width: cabe ? pt.width + 28 : 92; height: 46; radius: 23; color: ph.aceso ? raiz.realce : Qt.rgba(1, 1, 1, .12)
            Txt { id: pt; anchors.centerIn: parent; text: raiz.hora + (ph.cabe ? " · " + T.conta(T.resta(ph.t, raiz.agora)) : ""); tam: 17; font.weight: Font.DemiBold; color: ph.aceso ? raiz.sobreRealce : "white" }
            MouseArea { anchors.fill: parent; onClicked: if (ajustesSolto.aberto) ajustesSolto.aberto = false; else raiz.central = !raiz.central }
        }
    }
}
