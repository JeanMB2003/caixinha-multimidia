import QtQuick
import ".."
import "../pecas"
import "../paginas"
import "../barras"
// Janelas: tudo sobre como os apps abrem, dividem e guardam, num lugar so (o app do Windows tem a mesma pagina)
Column { id: pj; spacing: 12
    readonly property var segundos: [["cartoes", "Cartões abertos", "Os apps já abertos, em miniatura"], ["gaveta", "Lista de apps", "A gaveta na outra metade"], ["fileira", "Fileira", "Ícones numa linha só"]]
    readonly property var pares: [["juntos", "Guardam juntos", "Viram um ícone só na barra, e voltam juntos"], ["separados", "Cada um sozinho", "O outro passa para a tela toda"]]
    readonly property var fundos: [["app", "Cor do app", ""], ["tema", "Cor do tema", ""]]
    function nome(l, v) { var o = l.find(x => x[0] === v); return (o || l[0])[1] }
    Rotulo { text: "Dois apps" }
    Caixa { Lin { icone: "splitscreen"; cor: "#0E7D5C"; nome: "Escolher o segundo app"; sub: pj.nome(pj.segundos, aj.v.seg_app); seta: true; onTocou: eSeg.aberta = true }
        Lin { icone: "layers"; cor: "#5F6B8A"; nome: "Ao minimizar os dois"; sub: pj.nome(pj.pares, aj.v.min_par); seta: true; onTocou: ePar.aberta = true } }
    Rotulo { text: "Barra" }
    Caixa { Lin { icone: "preview"; cor: "#2563D9"; nome: "Miniatura ao vivo"; sub: "Com o mouse parado em um app aberto"; Chave { valor: aj.v.mini_barra !== false; onMudou: v => aj.muda("mini_barra", v) } } }
    Efeitos { width: parent.width }
    Caixa { Lin { icone: "palette"; cor: "#B8447A"; nome: "Fundo enquanto abre"; sub: pj.nome(pj.fundos, aj.v.ef_fundo); seta: true; onTocou: eFundo.aberta = true } }
    // cantos_retos guarda quem esta SEM canto redondo nos apps (Janela.qml); cantos_tela, quem esta COM as pontas pretas na tela (Moldura.qml). A escolha de um monitor ausente continua guardada
    function prepara(l) { if (l === "cantos") cApps.abre = true; else if (l === "moldura") cTela.abre = true }
    function sem(q, l) { return (aj.v[q] || []).filter(k => l.indexOf(k) < 0) }
    Rotulo { text: "Cantos redondos" }
    Caixa {
        Cantos { id: cApps; objectName: "l:cantos"; icone: "rounded_corner"; nome: "Arredondar os apps"; dica: "As pontas de cada janela"
            tem: k => (aj.v.cantos_retos || []).indexOf(k) < 0; poe: (l, sim) => aj.muda("cantos_retos", pj.sem("cantos_retos", l).concat(sim ? [] : l)) }
        Cantos { id: cTela; objectName: "l:moldura"; risco: true; icone: "crop_free"; cor: "#5F6B8A"; nome: "Arredondar o monitor"; dica: "Pinta de preto as pontas da tela"
            tem: k => (aj.v.cantos_tela || []).indexOf(k) >= 0; poe: (l, sim) => aj.muda("cantos_tela", pj.sem("cantos_tela", l).concat(sim ? l : [])) } }
    EscolheUm { id: eSeg; titulo: "Escolher o segundo app"; opcoes: pj.segundos; valor: aj.v.seg_app; onEscolheu: v => aj.muda("seg_app", v) }
    EscolheUm { id: ePar; titulo: "Ao minimizar os dois"; opcoes: pj.pares; valor: aj.v.min_par === "juntos" ? "juntos" : "separados"; onEscolheu: v => aj.muda("min_par", v) }
    EscolheUm { id: eFundo; titulo: "Fundo enquanto abre"; opcoes: pj.fundos; valor: aj.v.ef_fundo === "tema" ? "tema" : "app"; onEscolheu: v => aj.muda("ef_fundo", v) } }
