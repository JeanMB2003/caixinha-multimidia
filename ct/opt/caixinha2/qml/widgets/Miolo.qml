import QtQuick
import "Catalogo.js" as Cat
// O que ha dentro de um widget. Nao sabe da grade: quem usa (tela inicial, grupo, galeria, personalizar) da o tamanho.
// Os arquivos dos widgets enxergam este item pelo nome "w".
Item {
    id: w
    property string tipo
    property var salvo: ({})
    property string chave              // nome unico (widget do Linux guarda a janela por ela)
    property bool vivo: false          // esta mesmo a vista: so assim le dados e toca video
    property bool amostra: false       // galeria: nada de abrir janela
    property bool nu: false            // dentro de um cartao de grupo: sem fundo proprio
    property var grava: null           // (chave, valor)
    property string contra: ""       // dentro de um grupo que passa: o sentido que sobra para quem tambem passa (lado, cima)
    property var fimDaVolta: null      // dentro de um grupo: avisa que ja mostrou todos; devolve se o grupo de fora passou
    property var pesos: null           // grupo "juntos": divisas mudando agora, pelo dedo
    readonly property var cfg: Cat.completa(tipo, salvo)
    readonly property string estilo: cfg.estilo || ""
    readonly property string desenho: { var e = Cat.estilo(tipo, estilo); return !e ? "" : nu ? Cat.noGrupo(tipo, e[2], width, height) : e[2] }
    // nunca estica: ver LIM no Catalogo.js
    readonly property var lim: Cat.limite(desenho, cfg)
    readonly property real encolhe: Math.max(.2, Math.min(1, width / lim[0], height / lim[1]))
    readonly property bool claro: cfg.fundo === "claro" && !nu
    readonly property bool semFundo: cfg.fundo === "nenhum" || nu
    property real raio: cfg.canto      // cantos de quem enche o espaco (video)
    readonly property real et: cfg.texto / 100
    // sem fundo, a letra fica direto no papel de parede: preta ou branca, a mesma da tela inicial inteira (Papel.js), sem contorno nem sombra
    property var area: null            // onde esta na tela (so a tela inicial informa)
    property bool pretoDeFora: false   // dentro de um grupo: a letra que o cartao do grupo pede
    readonly property bool solta: semFundo && !nu
    readonly property bool relogio: tipo === "relogio" && solta
    readonly property bool pb: cfg.cor === "auto"                      // preto ou branco
    readonly property bool preto: nu ? pretoDeFora : solta && !!area && raiz.letraDe.preta
    readonly property bool doTema: cfg.cor === "tema" || cfg.cor === "destaque"
    readonly property color tx: claro ? "#1D1620" : preto ? "#121214" : "white"
    readonly property color corFundo: semFundo ? "transparent" : Qt.alpha(claro ? "#FFFFFF" : cfg.fundo === "escuro" ? "#0C0C10" : raiz.painel, 1 - cfg.transp / 100)
    readonly property color ac: pb ? tx : doTema ? (claro ? Qt.darker(raiz.realce, 1.7) : raiz.realce) : cfg.cor
    readonly property color sobreAc: doTema && !claro ? raiz.sobreRealce : (ac.r * .3 + ac.g * .59 + ac.b * .11 > .55 ? "#1D1620" : "white")
    readonly property color leve: Qt.alpha(tx, .10)      // fundo de botoes e linhas
    readonly property color risco: Qt.alpha(tx, .14)
    readonly property real cheiura: 1 - cfg.transp / 100
    readonly property color contorno: Qt.alpha(tx, .14 * cheiura)      // some junto com o fundo
    readonly property int comContorno: semFundo || cheiura < .04 ? 0 : 1
    // aparelho ligado, direto no papel de parede: a transparencia vale para ele tambem
    readonly property color aceso: semFundo ? ac : Qt.alpha(ac, .3 + .7 * cheiura)
    // ha uma lista que rola nesse ponto? (x, y contados em "de")
    function temLista(o, de, x, y) {
        if (!o || !o.visible) return false
        if (o.contentHeight !== undefined && o.flickableDirection !== undefined && o.contentHeight > o.height + 2 && o.orientation !== ListView.Horizontal && o.contains(o.mapFromItem(de, x, y))) return true
        for (var c of o.children) if (temLista(c, de, x, y)) return true
        return false }
    function muda(k, v) { if (grava) grava(k, v) }
    readonly property alias item: dentro.item      // o desenho carregado (o grupo em volta fala com ele)
    Loader { id: dentro; anchors.centerIn: parent; width: Math.min(w.lim[2], w.width / w.encolhe); height: Math.min(w.lim[3], w.height / w.encolhe); scale: w.encolhe
        source: w.desenho ? Qt.resolvedUrl(w.desenho + ".qml") : "" }
}
