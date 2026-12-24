import QtQuick
import ".."
import "../pecas"
import "../paginas"
import "../barras"
Column { id: pp; spacing: 12; property bool novo: false; readonly property var e: pes.estado; readonly property bool ok: !!e.ok; Component.onCompleted: pes.le()
    function vai(n) { if (!n.trim()) return; pes.comeca(n); a.vai("cadastro") }
    Caixa { Lin { icone: "shield"; cor: "#1F9D63"; nome: "Separar a voz do fundo"; sub: "Deixa a TV e o barulho de fora"; Chave { enabled: pp.ok; valor: !!pp.e.separar; onMudou: v => pes.poe("separar", v) } }
        Lin { icone: "block"; cor: "#5F6B8A"; nome: "Bloquear desconhecidos"; sub: pp.e.bloquear ? "Só quem está na lista pode falar" : "Todo mundo pode falar com o assistente"; Chave { enabled: pp.ok; valor: !!pp.e.bloquear; onMudou: v => pes.poe("bloquear", v) } } }
    Rotulo { text: "Pessoas cadastradas" }
    Caixa { Lin { visible: !(pp.e.pessoas || []).length; nome: pp.e.erro || (pp.ok ? "Ninguém cadastrado" : "Perguntando ao IA Local…") }
        Repeater { id: rp; readonly property var de: pp.e.pessoas || []; model: de.length
            Lin { required property int index; readonly property var gente: rp.de[index] || ({ id: "", nome: "", falta: false }); icone: "person"; cor: "#7A5BD6"; nome: gente.nome; sub: gente.falta ? "Falta gravar neste microfone" : "Voz cadastrada"
                Redondo { icone: "mic"; tam: 42; onTocou: pp.vai(gente.nome) }
                Redondo { icone: "delete"; tam: 42; onTocou: { var i = gente.id; raiz.pergunta("Descadastrar " + gente.nome + "?", "As gravações dessa pessoa serão apagadas e não dá para desfazer.", "Descadastrar", () => pes.tira(i)) } } } } }
    BotaoTexto { visible: !pp.novo; width: parent.width; icone: "add"; texto: "Cadastrar pessoa"; destaque: true; onTocou: { pp.novo = true; nm.foca() } }
    Caixa { visible: pp.novo; Item { width: 1; height: 10 } Campo { id: nm; width: parent.width; dica: "Nome da pessoa"; icone: "person"; maximo: 30; onPronto: s => pp.vai(s) } Item { width: 1; height: 10 }
        Row { anchors.right: parent.right; spacing: 8; BotaoTexto { texto: "Cancelar"; onTocou: { nm.larga(); nm.texto = ""; pp.novo = false } } BotaoTexto { texto: "Começar"; destaque: true; opacity: nm.texto.trim() ? 1 : .5; onTocou: { var n = nm.texto; if (!n.trim()) return; nm.larga(); pp.vai(n) } } } Item { width: 1; height: 10 } }
    Txt { width: parent.width; wrapMode: Text.Wrap; maximumLineCount: 4; tam: 13; opacity: .75; text: "São " + pes.total + " frases curtas, uns 5 minutos. As gravações ficam só no servidor da casa e somem quando você descadastra a pessoa." } }
