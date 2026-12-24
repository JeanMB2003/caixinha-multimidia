import QtQuick
import ".."
import "../pecas"
import "../ajustes/Palavras.js" as W
// o nome dele: o da palavra que chama, que troca junto com ela, ou um que a pessoa escreve. Vazio no arquivo = igual a ativacao
Folha { id: n; titulo: "Nome"; property bool meu: false; property bool esperando: false
    signal salvou(string campo, string texto)
    function abre() { cn.texto = pq.quem.nome || ""; meu = !!cn.texto; esperando = false; aberta = true }
    function salva() { if (esperando) return; if (cn.ativo) cn.larga(); esperando = true; salvou("nome", meu ? cn.texto.trim() : "") }
    onAbertaChanged: if (!aberta && cn.ativo) cn.larga()
    Caixa {
        Lin { marca: true; marcada: !n.meu; nome: "Igual à ativação"; sub: pq.palavra ? W.chamado(pq.palavra) + ", de “" + pq.palavra + "”. Muda junto com a palavra." : "Quíron. Ele não acorda pelo nome."; onTocou: { if (cn.ativo) cn.larga(); n.meu = false } }
        Lin { marca: true; marcada: n.meu; nome: "Personalizado"; sub: "Você escreve, e ele fica mesmo se a palavra mudar."; onTocou: { n.meu = true; if (!cn.texto) cn.foca() } } }
    Campo { id: cn; visible: n.meu; width: parent.width; maximo: 24; dica: "Escreva o nome"; fim: 76; onPronto: n.salva()
        Txt { anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter; tam: 13; opacity: .75; text: cn.texto.length + " de 24" } }
    Rectangle { width: parent.width; height: av.height + 24; radius: 18; color: Qt.rgba(1, 1, 1, .08)
        Icone { x: 14; y: 12; text: "hearing"; tam: 22 }
        Column { id: av; x: 48; y: 12; width: parent.width - 62; spacing: 2
            Txt { width: parent.width; wrapMode: Text.Wrap; font.weight: Font.DemiBold; text: pq.palavra ? "Para chamar, diga “" + pq.palavra + "”" : "Ele não acorda pelo nome" }
            Txt { width: parent.width; wrapMode: Text.Wrap; tam: 13; opacity: .8; text: n.meu ? "O nome aparece na tela e quando ele se apresenta. Não muda a palavra de chamar." : "Para mudar a palavra, vá em Ajustes, Palavra e voz." } } }
    pe: [BotaoTexto { width: (parent.width - 10) / 2; texto: "Cancelar"; onTocou: n.aberta = false }, BotaoTexto { width: (parent.width - 10) / 2; texto: n.esperando ? "Salvando…" : "Salvar"; destaque: true; onTocou: n.salva() }] }
