import QtQuick
import ".."
import "../widgets"
import "../widgets/Catalogo.js" as Cat
Folha { id: g
    property string secao: ""
    property string busca: ""
    property bool digitando: false
    property var linux: []
    property var links: []
    property bool paraGrupo: false          // aberta pelo "Adicionar ao grupo"
    property var aoEscolher: null
    function abre(s, f) { aoEscolher = f || null; secao = s; busca = ""; linux = wd.nativos(); links = wd.links(); aberta = true; lv.contentY = 0 }
    onFechou: digitando = false
    onDigitandoChanged: raiz.escreveEm(digitando ? g : null)
    function letra(t) { busca += t } function apaga() { busca = busca.slice(0, -1) } function pronto() { digitando = false }
    function escolhe(tipo, cfg, lw, lh) { var f = aoEscolher; if (f) { f(tipo, cfg); aberta = false; return } ini.adiciona(tipo, cfg, lw, lh) }
    // cada linha: { s: secao, n: nome, d: descricao, tipo, cfg, w, h } (widget) ou { icone: ... } (atalho)
    readonly property var tudo: {
        var l = []
        for (var t in Cat.T) { var o = Cat.T[t]; if (o.solto || t === "grupo" || t === "nativo") continue; for (var e of o.est) l.push({ s: o.secao, n: o.est.length > 1 ? e[1] : o.nome, d: o.nome, tipo: t, cfg: { estilo: e[0] }, w: e[3], h: e[4] }) }
        for (var x of linux) l.push({ s: "Linux", n: x.nome, d: x.sub, tipo: "nativo", cfg: { plugin: x.id, nome: x.nome }, w: 320, h: 300, arq: x.arq })
        if (!aoEscolher) {
            for (var a of raiz.apps) l.push({ s: "Apps", n: a.nome, d: "App", tipo: "app", cfg: { app: a.id } })
            for (var c of cx.cameras) l.push({ s: "Atalhos", n: c.nome, d: "Câmera", tipo: "camicone", cfg: { camera: c.id } })
            for (var k of links) l.push({ s: "Atalhos", n: k.nome, d: "Link", tipo: "link", cfg: k })
            var ap = raiz.aparelhos; Object.keys(ap).sort((p, q) => ap[p].nome.localeCompare(ap[q].nome)).forEach(p => l.push({ s: "Atalhos", n: ap[p].nome, d: "Aparelho", tipo: "aparelho", cfg: { aparelho: p } })) }
        return l }
    readonly property var vistos: { if (!aberta) return []; var b = raiz.simples(busca); return tudo.filter(x => (b ? raiz.simples(x.n + " " + x.d + " " + x.s).indexOf(b) >= 0 : secao ? x.s === secao : x.s !== "Apps" && x.s !== "Atalhos")) }
    Txt { x: 28; y: 34; text: g.aoEscolher ? "Adicionar ao grupo" : "Widgets"; tam: 26; font.weight: Font.DemiBold }
    Redondo { icone: "close"; tam: 46; x: g.corpo.width - 72; y: 28; onTocou: g.aberta = false }
    Rectangle { id: cb; x: 24; y: 88; width: g.corpo.width - 48; height: 50; radius: 25; color: Qt.rgba(1, 1, 1, .1); border.width: g.digitando ? 2 : 0; border.color: raiz.realce
        Icone { text: "search"; x: 16; anchors.verticalCenter: parent.verticalCenter; tam: 22 } Txt { x: 50; width: parent.width - 100; anchors.verticalCenter: parent.verticalCenter; text: g.busca || (g.digitando ? "" : "Buscar widgets, apps e aparelhos"); opacity: g.busca ? 1 : .7 }
        MouseArea { anchors.fill: parent; onClicked: g.digitando = true } Redondo { visible: !!g.busca; icone: "close"; tam: 36; anchors.right: parent.right; anchors.rightMargin: 7; y: 7; onTocou: g.busca = "" } }
    ListView { id: fs; x: 24; y: 152; width: g.corpo.width - 48; height: 46; orientation: ListView.Horizontal; spacing: 8; clip: true; model: [""].concat(Cat.SECOES, g.aoEscolher ? [] : ["Apps", "Atalhos"])
        delegate: Ficha { required property string modelData; texto: modelData || "Todos"; aceso: g.secao === modelData && !g.busca; onTocou: { g.busca = ""; g.secao = modelData; lv.contentY = 0 } } }
    Txt { visible: !g.vistos.length; x: 28; y: 230; text: g.secao === "Linux" ? "Nenhum widget do Linux instalado" : "Nada encontrado"; opacity: .7 }
    GridView { id: lv; x: 18; y: 212; width: g.corpo.width - 36; height: g.corpo.height - 212 - 32 - (g.digitando ? 390 : 0); clip: true; boundsBehavior: Flickable.StopAtBounds; model: g.vistos
        readonly property int n: Math.floor(width / 300); cellWidth: width / n; cellHeight: 236; cacheBuffer: 200; bottomMargin: 20
        delegate: Item { id: d; required property var modelData; readonly property var q: modelData; width: GridView.view.cellWidth; height: 236
            Rectangle { id: qd; x: 6; width: d.width - 12; height: 170; radius: 22; color: Qt.rgba(1, 1, 1, .07); clip: true
                Loader { anchors.centerIn: parent; active: d.q.tipo !== "nativo"; readonly property real e: d.q.w ? Math.min(1, (qd.width - 24) / d.q.w, 146 / d.q.h) : 1; scale: e; sourceComponent: Miolo { width: d.q.w || 130; height: d.q.h || 130; tipo: d.q.tipo; salvo: d.q.cfg; amostra: true; enabled: false } }
                Column { visible: d.q.tipo === "nativo"; anchors.centerIn: parent; spacing: 8
                    Image { anchors.horizontalCenter: parent.horizontalCenter; visible: !!d.q.arq; source: d.q.arq ? "file://" + d.q.arq : ""; width: 72; height: 72; sourceSize: Qt.size(144, 144) } Icone { visible: !d.q.arq; anchors.horizontalCenter: parent.horizontalCenter; text: "extension"; tam: 60 } } }
            Column { x: 12; y: 178; width: d.width - 24 - bm.width - 8; Txt { width: parent.width; text: d.q.n; tam: 15; font.weight: Font.DemiBold } Txt { width: parent.width; text: d.q.d; tam: 13; opacity: .7 } }
            BotaoTexto { id: bm; anchors.right: parent.right; anchors.rightMargin: 8; y: 178; height: 44; texto: "Adicionar"; onTocou: g.escolhe(d.q.tipo, d.q.cfg, d.q.w, d.q.h) } } }
}
