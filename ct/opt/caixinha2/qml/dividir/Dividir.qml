import QtQuick
import ".."
// metade vazia: escolher o segundo app. Tres jeitos (cartoes | gaveta | fileira); o ultimo escolhido vira o padrao
Item { id: d
    readonly property bool vazia: raiz.dividida && (!raiz.a || !raiz.b) && !(voo.reserva && voo.indo)
    // o app pedido para uma metade da tela vazia ainda esta nascendo: a lista ja entra com a folha dele, sem esperar a janela existir
    readonly property bool adianta: voo.indo && !!voo.ate && !!voo.ate.lado && raiz.livre && !faixa && !(raiz.uidDe(voo.ident) && raiz.casa.visivel(voo.ident))
    readonly property bool mostra: vazia || adianta
    property bool segura: false      // ja tem dono, mas a folha dele ainda esta crescendo por cima
    Connections { target: voo; function onFaseChanged() { if (voo.fase !== "voa") d.segura = false } }
    readonly property int fica: raiz.a || raiz.b                  // o app que ja esta na tela
    readonly property string modo: aj.v.seg_app
    readonly property bool faixa: modo === "fileira" && !todos && !raiz.paisagem    // so uma faixa: o primeiro app continua grande
    readonly property int altFaixa: 224
    property bool todos: false
    property string busca: ""
    readonly property var modos: [["cartoes", "view_carousel"], ["gaveta", "apps"], ["fileira", "view_stream"]]
    visible: mostra || entra > 0 || aquece; clip: true
    // desenhar tudo isto pela primeira vez e o que travava ao dividir: depois que a lista muda, ela e desenhada uma vez fora da tela, com a caixinha parada
    property bool aquece: false
    Timer { id: esquenta; interval: 1800; onTriggered: { if (d.visible || voo.ativo || raiz.gaveta || raiz.central) { restart(); return } d.aquece = true; esfria.restart() } }
    Timer { id: esfria; interval: 250; onTriggered: d.aquece = false }
    property real entra: mostra || segura ? 1 : 0; Behavior on entra { enabled: d.mostra; NumberAnimation { duration: 340; easing.type: Easing.BezierSpline; easing.bezierCurve: [.2, 0, 0, 1, 1, 1] } }      // o mesmo tempo e a mesma curva do app que encolhe (Janela.qml)
    // quanto falta para chegar. Vem encostada na borda do app: nunca atrasa, nunca passa por cima dele. Com o app vindo na folha, anda no relogio dela
    readonly property real passo: raiz.paisagem ? width : height
    readonly property bool comVoo: mostra && voo.fase === "voa" && !!voo.ate && !!voo.ate.lado
    readonly property real colada: { if (!vazia || voo.ativo) return 0; var pe = !raiz.paisagem, w = segunda ? raiz.pux.ja : raiz.pux.jb; if (!w) return 0
        return Math.max(0, Math.min(passo, segunda ? (pe ? w.y + w.height - raiz.dy : w.x + w.width - raiz.dx) + 14 - (pe ? y : x) : (pe ? y + height : x + width) + 14 - (pe ? w.y - raiz.dy : w.x - raiz.dx))) }
    readonly property real falta: comVoo ? (1 - voo.k) * passo : Math.max((1 - entra) * passo, colada)
    // de que lado esta: so muda enquanto a metade esta vazia; saindo, some por onde entrou
    property bool segunda: true
    Binding { target: d; property: "segunda"; value: d.vazia || !voo.ate ? !!raiz.a : voo.ate.lado === "cima"; when: (d.vazia && d.fica > 0) || d.adianta; restoreMode: Binding.RestoreNone }
    readonly property var parte: raiz.metade(segunda ? "baixo" : "cima", adianta && !vazia ? raiz.vao / 2 : raiz.corte)
    transform: Translate { x: raiz.paisagem ? (d.segunda ? d.falta : -d.falta) : 0; y: raiz.paisagem ? 0 : d.segunda ? d.falta : -d.falta }
    x: parte.x; y: parte.y; width: parte.w; height: parte.h; readonly property real util: width - 48
    onVaziaChanged: { if (!vazia && raiz.dividida && voo.fase === "voa") segura = true; if (vazia && !mostrou1) monta(); todos = false; busca = ""; Qt.callLater(acerta) }
    property bool mostrou1: false; onMostraChanged: { if (mostra) monta(); mostrou1 = mostra }
    onFaixaChanged: acerta()
    onModoChanged: { todos = false; busca = "" }
    function acerta() { if (vazia && !raiz.mexeCorte) raiz.corte = !faixa ? raiz.vao / 2 : raiz.a ? raiz.areaH - altFaixa - 7 : altFaixa + 7 }
    function inverte() { raiz.inverte(); acerta() }
    function pega(id) { if (faixa) raiz.corte = raiz.vao / 2; raiz.abre(id, segunda ? "baixo" : "cima", 0, 0) }
    // o que da para por aqui: os abertos (o usado por ultimo primeiro) e o resto (os da barra primeiro).
    // Fica montado mesmo fora da tela: assim entra junto com o app que encolhe, sem esperar os icones nascerem
    property var abertos: []
    property var resto: []
    function monta() {
        var l = [], r = trocaItem.recentes, o = u => { var k = r.indexOf(u); return k < 0 ? 999 : k }
        for (var i = 0; i < raiz.janelas.count; i++) { var j = raiz.janelas.get(i); if (raiz.app(j.ident) && !raiz.vejo(j.ident) && !(d.adianta && j.ident === voo.ident)) l.push({ id: j.ident, uid: j.uid }) }
        l.sort((x, y) => o(x.uid) - o(y.uid)); if (JSON.stringify(l) !== JSON.stringify(abertos)) abertos = l
        var f = cx.fixados.filter(i => raiz.app(i)), t = f.concat(cx.apps.map(x => x.id).filter(i => f.indexOf(i) < 0).sort((x, y) => raiz.app(x).nome.localeCompare(raiz.app(y).nome))).filter(i => !raiz.vejo(i) && !(d.adianta && i === voo.ident))
        if (String(t) !== String(resto)) resto = t }
    Timer { id: depois; interval: 700; onTriggered: d.monta() }
    Connections { target: raiz; function onVersaoChanged() { if (d.vazia) d.monta(); else depois.restart() } }
    Connections { target: cx; function onMudou() { depois.restart() } function onBarraMudou() { depois.restart() } }
    Component.onCompleted: depois.start()
    readonly property var lista: { if (modo === "cartoes") return resto.filter(i => !abertos.some(x => x.id === i)); var q = raiz.simples(busca.trim()); return q ? resto.filter(i => raiz.simples(raiz.app(i).nome).indexOf(q) >= 0) : resto }
    // as listas mudam so no que mudou: quem ja tem icone montado fica como esta (refazer tudo era a demora ao dividir)
    ListModel { id: mGrade } ListModel { id: mAbertos }
    function acertaLista(m, l) {
        for (var i = m.count - 1; i >= 0; i--) if (!l.some(x => x.id === m.get(i).id && x.uid === m.get(i).uid)) m.remove(i)
        for (i = 0; i < l.length; i++) { var k = -1; for (var j = i; j < m.count; j++) if (m.get(j).id === l[i].id && m.get(j).uid === l[i].uid) { k = j; break }
            if (k < 0) m.insert(i, l[i]); else if (k !== i) m.move(k, i, 1) } }
    onRestoChanged: esquenta.restart()
    onListaChanged: acertaLista(mGrade, lista.map(i => ({ id: i, uid: 0 })))
    onAbertosChanged: { acertaLista(mAbertos, abertos); esquenta.restart() }
    readonly property var poucos: { var l = abertos.map(x => x.id); return l.concat(resto.filter(i => l.indexOf(i) < 0)).slice(0, 5) }

    Fundo { x: -d.x; y: -d.y; width: raiz.width; height: raiz.height; liso: true }
    Row { id: cab; x: 24; y: 18; width: d.util; spacing: 10
        Column { width: parent.width - md.width - 46 * 2 - 30; anchors.verticalCenter: parent.verticalCenter
            Txt { width: parent.width; text: "Dividir com…"; tam: 22; font.weight: Font.DemiBold }
            Txt { width: parent.width; text: d.fica || d.adianta ? (d.fica ? raiz.nomeDe(d.fica) : raiz.nomeApp(voo.ident)) + (raiz.paisagem ? (d.segunda ? " fica na esquerda" : " fica na direita") : d.segunda ? " fica em cima" : " fica embaixo") : ""; tam: 14; opacity: .75 } }
        // o jeito de escolher
        Rectangle { id: md; width: 3 * 46 + 8; height: 48; radius: 24; color: Qt.rgba(1, 1, 1, .1)
            Repeater { model: d.modos; Rectangle { id: bm; required property int index; required property var modelData; readonly property bool on: d.modo === modelData[0]
                x: 4 + index * 46; y: 4; width: 46; height: 40; radius: 20; color: on ? raiz.realce : bt.pressed ? Qt.rgba(1, 1, 1, .16) : "transparent"
                Icone { anchors.centerIn: parent; text: bm.modelData[1]; tam: 22; color: bm.on ? raiz.sobreRealce : "white" }
                MouseArea { id: bt; anchors.fill: parent; onClicked: { d.todos = false; d.busca = ""; aj.muda("seg_app", bm.modelData[0]) } } } } }
        Redondo { icone: raiz.paisagem ? "swap_horiz" : "swap_vert"; tam: 46; anchors.verticalCenter: parent.verticalCenter; onTocou: d.inverte() }
        Redondo { icone: "close"; tam: 46; anchors.verticalCenter: parent.verticalCenter; onTocou: if (d.fica) raiz.poe(d.fica, "cheia") } }

    Item { x: 24; y: 82; width: d.util; height: d.height - 82; clip: true
        // faixa com os mais usados
        Row { visible: d.faixa; y: 8
            Repeater { model: d.faixa ? d.poucos : []; IconeApp { required property string modelData; ident: modelData; bola: 70; width: 112; aoTocar: () => d.pega(modelData) } }
            Item { width: 112; height: 104; Rectangle { width: 70; height: 70; radius: 35; x: 21; color: Qt.rgba(1, 1, 1, mt.pressed ? .26 : .14); Icone { anchors.centerIn: parent; text: "apps"; tam: 34 } }
                Txt { width: parent.width; anchors.bottom: parent.bottom; horizontalAlignment: Text.AlignHCenter; tam: 15; text: "Todos" } MouseArea { id: mt; anchors.fill: parent; onClicked: d.todos = true } } }
        Loader { id: ab; active: d.modo === "cartoes" && d.abertos.length > 0; visible: active; width: parent.width; height: active ? 218 : 0; sourceComponent: Abertos { itens: mAbertos; aoPegar: id => d.pega(id) } }
        Loader { id: bu; active: !d.faixa && d.modo !== "cartoes"; visible: active; width: parent.width; height: active ? 82 : 0; sourceComponent: Item { Campo { y: 6; width: d.util; height: 46; radius: 23; border.width: 0; color: Qt.rgba(1, 1, 1, ativo ? .2 : .12); icone: "search"; dica: "Buscar apps"; onEscreveu: s => d.busca = s } } }
        Txt { id: ou; visible: ab.active; y: ab.height; text: "Outros apps"; tam: 14; opacity: .75 }
        GridView { visible: !d.faixa; y: ab.height + bu.height + (ab.active ? 28 : 0); width: d.util; height: parent.height - y; clip: true; cellWidth: Math.floor(d.util / Math.floor(d.util / 130)); cellHeight: 122; boundsBehavior: Flickable.StopAtBounds; bottomMargin: 20
            model: mGrade; cacheBuffer: 1200; reuseItems: true
            delegate: Item { id: ei; required property var model; readonly property string ident: model.id; width: GridView.view.cellWidth; height: 122; IconeApp { ident: ei.ident; anchors.horizontalCenter: parent.horizontalCenter; y: 4; width: 124; aoTocar: () => d.pega(ei.ident) } } }
        Txt { visible: !d.faixa && !d.lista.length && !!d.busca; y: 104; width: parent.width; horizontalAlignment: Text.AlignHCenter; text: "Nenhum app com esse nome"; opacity: .7 } }
    CantosPretos { }
}
