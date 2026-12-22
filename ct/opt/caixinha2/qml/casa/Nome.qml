import QtQuick
import ".."
import "../pecas"
// outro nome para um aparelho: vale em todo o app Casa; no Home Assistant continua o de la
Dialogo { id: n; property string ident; readonly property var a: raiz.aparelhos[ident] || ({}); titulo: "Nome"
    function abre(id) { ident = id; cp.texto = a.nome || ""; aberto = true; cp.foca() }
    function salva(t) { wd.renomeia(ident, t); aberto = false }
    onAbertoChanged: if (!aberto && cp.ativo) cp.larga()
    onVisibleChanged: if (!visible) aberto = false
    Campo { id: cp; width: parent.width; icone: "edit"; dica: "Nome"; maximo: 40; onPronto: n.salva(texto) }
    Txt { width: parent.width; wrapMode: Text.Wrap; elide: Text.ElideNone; tam: 14; opacity: .8; text: "No Home Assistant: " + (n.a.nomeHa || "") + "\nMuda em todo o app Casa. Lá não muda." }
    pe: [BotaoTexto { visible: !!n.a.nomeHa && n.a.nome !== n.a.nomeHa; texto: "Nome original"; onTocou: n.salva("") }, BotaoTexto { texto: "Cancelar"; onTocou: n.aberto = false }, BotaoTexto { texto: "Salvar"; destaque: true; onTocou: n.salva(cp.texto) }] }
