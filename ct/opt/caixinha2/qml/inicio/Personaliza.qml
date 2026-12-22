import QtQuick
import ".."
import "../widgets"
import "../widgets/Catalogo.js" as Cat
// personalizar um widget: previa em cima, opcoes embaixo (as opcoes de cada um estao no Catalogo.js)
Item { id: p; anchors.fill: parent
    property string uid
    property string tipo
    property var cfg: ({})
    property bool fixo: false
    property var tam: [300, 200]
    property bool mudouTam: false
    property var pesos: null                  // divisas do grupo enquanto o dedo arrasta
    property var pilha: []                    // editando alguem dentro de um grupo: volta para o grupo depois
    readonly property var o: Cat.T[tipo] || ({ est: [], op: [], nome: "" })
    readonly property var cheio: Cat.completa(tipo, cfg)
    property alias aberta: f.aberta
    // miniaturas e lista de opcoes nao acompanham cada milimetro do dedo: era isso que travava ao mexer na transparencia
    readonly property string est: cheio.estilo || ""
    readonly property bool alterna: tipo === "camera" && cheio.camera === "*"
    readonly property var ops: { var e = est, al = alterna, rola = pilha.length > 0 && pilha[pilha.length - 1].cfg.estilo !== "juntos"; var dentro = pilha.length > 0; return o.op.filter(q => Cat.serve(q, e) && !(q[0] === "camAuto" && !al) && !(q[0] === "camSentido" && (!al || rola)) && !(dentro && (q[0] === "fundo" || q[0] === "transp" || q[0] === "cartao" || (q[0] === "canto" && tipo !== "luz")))) }      // dentro do grupo o fundo e do grupo
    property var cfgMini: ({})
    onCfgChanged: calma.restart()
    onTipoChanged: cfgMini = cfg
    Timer { id: calma; interval: 350; onTriggered: p.cfgMini = p.cfg }
    property bool livre: false
    property bool direto: false               // entrou pelo menu num widget do grupo: Salvar ja guarda e fecha
    // grupo dentro de um que passa: so o sentido contrario (ou juntos)
    readonly property var ests: { var a = pilha.length ? pilha[pilha.length - 1].cfg.estilo || "lado" : ""; return tipo === "grupo" && a && a !== "juntos" ? o.est.filter(e => e[0] !== a) : o.est }
    readonly property bool sai: !pilha.length || (direto && pilha.length === 1)      // os botoes fecham o painel; senao voltam um nivel
    // grupo de dentro desfeito: os widgets dele ficam no grupo de fora
    function desfazDentro() { var k = pilha[pilha.length - 1].k, l = cheio.membros.map(m => { var x = Object.assign({}, m); delete x.peso; return x }); direto = false; volta(false); var ms = Cat.completa(tipo, cfg).membros.slice(); ms.splice(k, 1, ...l); poe("membros", ms) }
    function abreDentro(u, k) { abre(u); entra(k); direto = true }
    function abre(u) { var i = ini.pega(u); if (!i) return; uid = u; direto = false; pilha = []; tipo = i.tipo; cfg = JSON.parse(i.cfgt); cfgMini = cfg; fixo = i.fixo; livre = i.livre; tam = [i.lw, i.lh]; mudouTam = false; op.contentY = 0; f.aberta = true }
    function poe(k, v) { if (tipo === "musica" && k === "barras" && !pilha.length) { var q = Cat.estilo(tipo, cheio.estilo)[2]; tam = [tam[0], tam[1] + Cat.maisAlto(q, v) - Cat.maisAlto(q, cheio.barras)]; mudouTam = true } var c = Object.assign({}, cfg); c[k] = v; cfg = c }
    function estilo(e) { if (e[0] === est) return; var antes = est, c = Object.assign({}, cfg); c.estilo = e[0]; if (tipo === "grupo") c.membros = Cat.cruza(e[0], c.membros || []); if (tipo === "luz") { if (e[0] === "dupla" && !(c.aparelhos || []).length && c.aparelho) c.aparelhos = [c.aparelho]; if (e[0] !== "dupla" && !c.aparelho && (c.aparelhos || []).length) c.aparelho = c.aparelhos[0] } cfg = c; var t = Cat.tamanhoPara(tipo, antes, e[0], tam, Cat.completa(tipo, c)); tam = [Math.min(t[0], ini.cols * ini.pw - 16), Math.min(t[1], ini.lins * ini.ph - 12)]; mudouTam = true }
    function entra(k) { var m = cheio.membros[k]; pilha = pilha.concat([{ tipo: tipo, cfg: cfg, tam: tam, mudouTam: mudouTam, k: k }]); tipo = m.tipo; cfg = m.cfg || {}; var g = pilha[pilha.length - 1], gc = Cat.completa("grupo", g.cfg), W = tam[0], H = tam[1]      // na previa, do tamanho que ele tem la dentro
        if (gc.estilo === "juntos") { var d = Cat.eixo(gc, W, H), q = Cat.partilha(gc.membros, d, d ? W : H, null)[k]; tam = d ? [q[1], H - 24] : [W - 24, q[1]] } else tam = [W - 32, H - 50]
        op.contentY = 0 }
    function volta(guarda) { var a = pilha[pilha.length - 1], c = cfg; pilha = pilha.slice(0, -1); tipo = a.tipo; cfg = a.cfg; tam = a.tam; mudouTam = a.mudouTam; if (guarda) poe("membros", Cat.completa(tipo, cfg).membros.map((m, i) => i === a.k ? Object.assign({}, m, { cfg: c }) : m)) }
    function salva() { if (pilha.length) { var so = direto && pilha.length === 1; volta(true); if (!so) return } ini.poe(uid, { fixo: fixo }); ini.solta1(uid, livre); ini.aplica(uid, cfg, mudouTam ? tam : null); f.aberta = false }
    Folha { id: f; topo: 400
        BotaoTexto { x: f.corpo.width - bs.width - width - 34; y: 26; texto: p.sai ? "Cancelar" : "Voltar"; onTocou: p.sai ? f.aberta = false : p.volta(false) }
        BotaoTexto { id: bs; x: f.corpo.width - width - 24; y: 26; texto: p.sai ? "Salvar" : "Pronto"; destaque: true; onTocou: p.salva() }
        Txt { x: 28; y: 34; width: f.corpo.width - 330; text: p.tipo === "nativo" ? p.cheio.nome : p.o.nome; tam: 25; font.weight: Font.DemiBold }
        Flickable { id: op; x: 24; y: 90; width: f.corpo.width - 48; height: f.corpo.height - 90 - 32; contentHeight: cl.height + 30; clip: true; boundsBehavior: Flickable.StopAtBounds
            Column { id: cl; width: parent.width; spacing: 16
                Column { visible: p.o.est.length > 1; width: parent.width; spacing: 8; Txt { text: p.tipo === "grupo" ? "Jeito" : "Estilo"; tam: 14; opacity: .8 }
                    ListView { width: parent.width; height: 122; orientation: ListView.Horizontal; spacing: 10; clip: true; model: f.aberta && p.ests.length > 1 ? p.ests : []
                        delegate: Item { id: es; required property var modelData; readonly property bool on: p.cheio.estilo === modelData[0]; width: 122; height: 120
                            Rectangle { width: 122; height: 90; radius: 18; color: Qt.rgba(1, 1, 1, .08); border.width: es.on ? 3 : 0; border.color: raiz.realce; clip: true
                                Miolo { width: es.modelData[3]; height: es.modelData[4]; anchors.centerIn: parent; scale: Math.min(104 / width, 74 / height); tipo: p.tipo; salvo: Object.assign({}, p.cfgMini, { estilo: es.modelData[0] }); amostra: true; enabled: false } }
                            Txt { y: 96; width: parent.width; horizontalAlignment: Text.AlignHCenter; text: es.modelData[1]; tam: 13; color: es.on ? raiz.realce : "white"; font.weight: es.on ? Font.Bold : Font.Normal } MouseArea { anchors.fill: parent; onClicked: p.estilo(es.modelData) } } } }
                Repeater { model: p.ops; Opcao { required property var modelData; q: modelData; width: cl.width } }
                Rectangle { visible: !p.pilha.length; width: parent.width; height: 64; radius: 18; color: Qt.rgba(1, 1, 1, .07)
                    Column { x: 18; anchors.verticalCenter: parent.verticalCenter; Txt { text: "Fixar no lugar"; font.weight: Font.DemiBold } Txt { text: "Não move sem querer ao tocar ou arrastar"; tam: 13; opacity: .7 } }
                    Chave { anchors.right: parent.right; anchors.rightMargin: 18; anchors.verticalCenter: parent.verticalCenter; v: p.fixo; onMudou: v => p.fixo = v } }
                Rectangle { visible: !p.pilha.length; width: parent.width; height: 64; radius: 18; color: Qt.rgba(1, 1, 1, .07)
                    Column { x: 18; anchors.verticalCenter: parent.verticalCenter; Txt { text: "Fora da grade"; font.weight: Font.DemiBold } Txt { text: "Para em qualquer ponto da tela, sem encaixar"; tam: 13; opacity: .7 } }
                    Chave { anchors.right: parent.right; anchors.rightMargin: 18; anchors.verticalCenter: parent.verticalCenter; v: p.livre; onMudou: v => p.livre = v } }
                BotaoTexto { visible: p.tipo === "grupo"; width: parent.width; icone: "layers_clear"; texto: "Desfazer o grupo"; onTocou: { if (p.pilha.length) return p.desfazDentro(); f.aberta = false; ini.desfaz(p.uid) } } } } }
    // previa
    Item { visible: f.a > 0; opacity: f.a; clip: true; x: 0; y: 0; width: f.lado ? f.width - f.corpo.width : f.width; height: f.lado ? f.height : f.topo
        Fundo { width: ini.width; height: ini.height; letras: true }
        Miolo { id: pv; width: p.tam[0]; height: p.tam[1]; anchors.centerIn: parent; scale: Math.min(1, (parent.width - 60) / width, (parent.height - 60) / height); tipo: f.a > 0 ? p.tipo : ""; salvo: p.cfg; nu: p.pilha.length > 0; amostra: true; area: Qt.rect(0, 0, 1, 1); vivo: f.aberta; enabled: false; pesos: p.pesos }
        // grupo "juntos": a divisa se arrasta aqui mesmo, como a dos apps
        Divisas { x: pv.x; y: pv.y; width: pv.width; height: pv.height; scale: pv.scale; cfg: p.cheio; ms: p.tipo === "grupo" && p.est === "juntos" ? p.cheio.membros : []; pesos: p.pesos
            onArrasta: l => p.pesos = l; onCancela: p.pesos = null; onPronto: m => { p.poe("membros", m); p.pesos = null } }
        Txt { visible: p.tipo === "grupo" && p.est === "juntos" && p.cheio.membros.length > 1; anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; anchors.bottomMargin: 14; text: "Arraste a barrinha para dividir o espaço"; tam: 14; opacity: .85 } }
}
