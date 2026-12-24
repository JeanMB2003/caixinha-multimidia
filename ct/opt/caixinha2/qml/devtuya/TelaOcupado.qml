import QtQuick
import ".."
// ja ha um cadastro no computador. Esperar, ou assumir com o segundo toque: o de la e cancelado
Tela { id: t; titulo: dv.pagina === "troca" ? "Substituir aparelho" : "Adicionar aparelho"; property bool certeza: false
    Timer { id: volta; interval: 5000; onTriggered: t.certeza = false }
    Vazio { icone: "hourglass_top"; cor: "#6a5ae0"; titulo: "Já estão adicionando no computador"; texto: "Só dá para fazer um cadastro por vez. Espere terminar, ou comece por aqui e o de lá é cancelado."
        BotaoTexto { texto: "Voltar para a Casa"; onTocou: dv.sai() }
        BotaoTexto { texto: t.certeza ? "Toque de novo" : "Começar aqui"; destaque: true; onTocou: { if (t.certeza) dt.faz("cancela", {}); else { t.certeza = true; volta.restart() } } } } }
