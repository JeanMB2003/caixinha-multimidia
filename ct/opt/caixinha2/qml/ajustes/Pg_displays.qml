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
    Rotulo { text: "Como fazer" }
    Caixa { Lin { icone: "splitscreen"; cor: "#0E7D5C"; nome: "Dividir a tela"; sub: "Segure um app na barra e escolha a metade, ou use Windows + ← e →" }
        Lin { icone: "picture_in_picture"; cor: "#5A4BC0"; nome: "Soltar em janela"; sub: "Botão direito (ou segurar) no app, ou Windows + V" } }
    EscolheUm { id: eSeg; titulo: "Escolher o segundo app"; opcoes: pj.segundos; valor: aj.v.seg_app; onEscolheu: v => aj.muda("seg_app", v) }
    EscolheUm { id: ePar; titulo: "Ao minimizar os dois"; opcoes: pj.pares; valor: aj.v.min_par === "juntos" ? "juntos" : "separados"; onEscolheu: v => aj.muda("min_par", v) }
    EscolheUm { id: eFundo; titulo: "Fundo enquanto abre"; opcoes: pj.fundos; valor: aj.v.ef_fundo === "tema" ? "tema" : "app"; onEscolheu: v => aj.muda("ef_fundo", v) } }
