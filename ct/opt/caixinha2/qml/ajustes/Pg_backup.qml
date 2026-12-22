import QtQuick
import ".."
import "../pecas"
import "../paginas"
import "../barras"
Column { spacing: 12; Txt { width: parent.width; wrapMode: Text.Wrap; maximumLineCount: 4; tam: 14; opacity: .8; text: "Guarda a tela inicial, a barra, a gaveta, os ajustes e as conexões. Restaurar volta tudo como estava." }
    BotaoTexto { width: parent.width; icone: "backup"; texto: "Fazer uma cópia agora"; destaque: true; onTocou: sis.copia() }
    Caixa { Repeater { id: r; model: sis.copias; Lin { id: l; required property var modelData; nome: modelData.nome; sub: modelData.tam; BotaoTexto { height: 40; texto: "Restaurar"; onTocou: raiz.pergunta("Voltar para " + l.nome + "?", "Os ajustes de agora ficam guardados em outra cópia. A interface reinicia.", "Restaurar", () => sis.restaura(l.modelData.id)) } Redondo { icone: "delete"; tam: 40; onTocou: raiz.pergunta("Apagar esta cópia?", l.nome, "Apagar", () => sis.apaga(l.modelData.id)) } } } Lin { visible: !r.count; nome: "Nenhuma cópia ainda" } } }
