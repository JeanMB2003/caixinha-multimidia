import QtQuick
import ".."
import "../pecas"
import "../paginas"
import "../barras"
// como na 1.0: brilho em cima e uma linha por assunto, com o valor de agora. Tocar abre a escolha por cima
Column { id: pt; spacing: 12
    property var res: ({ lista: [], dele: "", atual: "" })
    Component.onCompleted: res = sis.modos()
    readonly property string pos: raiz.paisagem ? "deitada" : "pe"
    readonly property var lados: [["deitada", "Paisagem", "", "stay_current_landscape"], ["pe", "Retrato", "", "stay_current_portrait"], ["deitada_inv", "Paisagem (virado)", "", "stay_current_landscape"], ["pe_inv", "Retrato (virado)", "", "stay_current_portrait"]]
    readonly property var tons: [[-2, "Fria"], [-1, "Pouco fria"], [0, "Natural"], [1, "Pouco quente"], [2, "Quente"]]
    readonly property var letras: [[.9, "Menor"], [1, "Normal"], [1.08, "Maior"], [1.15, "Grande"]]
    readonly property var escalas: [[110, "110%", "Tudo maior"], [100, "100%", ""], [90, "90%", ""], [80, "80%", ""], [70, "70%", "Cabe mais coisa"]]
    readonly property int escala: (aj.v.tela_escala || {})[pos] || 100
    readonly property var modos: [["", "Automática", res.dele ? "A do monitor, " + res.dele.replace("x", " × ") : "A do monitor"]].concat(res.lista.map(m => [m, m.replace("x", " × "), ""]))
    function nome(l, v) { var o = l.find(x => x[0] === v); return o ? o[1] : "" }
    Caixa { visible: wd.brilho >= 0; Item { width: 1; height: 6 } Txt { text: "Brilho"; tam: 16; font.weight: Font.DemiBold; height: 30 } Brilho { width: parent.width; height: 42 } Item { width: 1; height: 8 } }
    Caixa { Lin { icone: "palette"; cor: "#D85A30"; nome: "Tom da tela"; sub: pt.nome(pt.tons, aj.v.cor_balanco); seta: true; onTocou: eTom.aberta = true }
        Lin { icone: "dark_mode"; cor: "#5A4BC0"; nome: "Modo noturno"; sub: a.sub("noturno"); seta: true; onTocou: a.vai("noturno") }
        Lin { icone: "bedtime"; cor: "#3949AB"; nome: "Modo descanso"; sub: a.sub("descanso"); seta: true; onTocou: a.vai("descanso") } }
    Rotulo { text: "Tamanho" }
    Caixa { Lin { icone: "format_size"; cor: "#378ADD"; nome: "Tamanho do texto"; sub: pt.nome(pt.letras, aj.v.escala); seta: true; onTocou: eTexto.aberta = true }
        Lin { icone: "zoom_out_map"; cor: "#534AB7"; nome: "Escala da tela"; sub: pt.escala + "%"; seta: true; onTocou: eEscala.aberta = true } }
    Rotulo { text: "Monitor" }
    Caixa { Lin { icone: "screen_rotation"; cor: "#0F7F8C"; nome: "Orientação"; sub: pt.nome(pt.lados, aj.v.tela_lado); seta: true; onTocou: eLado.aberta = true }
        Lin { visible: pt.res.lista.length > 0; icone: "aspect_ratio"; cor: "#185FA5"; nome: "Resolução"; sub: pt.res.atual ? pt.res.atual.replace("x", " × ") : "Automática" + (pt.res.dele ? ", " + pt.res.dele.replace("x", " × ") : ""); seta: true; onTocou: eModo.aberta = true } }
    EscolheUm { id: eTom; titulo: "Tom da tela"; opcoes: pt.tons; valor: aj.v.cor_balanco; onEscolheu: v => aj.muda("cor_balanco", v) }
    EscolheUm { id: eTexto; titulo: "Tamanho do texto"; opcoes: pt.letras; valor: aj.v.escala; onEscolheu: v => aj.muda("escala", v) }
    EscolheUm { id: eEscala; titulo: "Escala da tela"; opcoes: pt.escalas; valor: pt.escala; nota: "Vale só para " + (raiz.paisagem ? "paisagem" : "retrato") + ". A outra posição guarda a dela."
        onEscolheu: v => { var e = Object.assign({ pe: 100, deitada: 80 }, aj.v.tela_escala); e[pt.pos] = v; aj.muda("tela_escala", e) } }
    EscolheUm { id: eLado; titulo: "Orientação"; opcoes: pt.lados; valor: aj.v.tela_lado; nota: "Vire o monitor também. Retrato e paisagem guardam cada um a sua tela inicial."; onEscolheu: v => aj.muda("tela_lado", v) }
    EscolheUm { id: eModo; titulo: "Resolução"; opcoes: pt.modos; valor: pt.res.atual
        onEscolheu: v => raiz.pergunta("Trocar a resolução?", "A interface reinicia e fecha os apps abertos. Depois ela pergunta se ficou bom; sem resposta em 15 segundos, volta como era.", "Trocar", () => sis.poeModo(v)) } }
