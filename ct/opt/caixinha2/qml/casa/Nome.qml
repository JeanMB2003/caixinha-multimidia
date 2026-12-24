import QtQuick
import ".."
import "../pecas"
// outro nome para um aparelho: e um so e muda para todos. Escurece a pagina toda, com a cabeca
Dialogo { id: n; parent: pn.palco; raio: 28; property string ident; readonly property var a: raiz.aparelhos[ident] || ({}); titulo: "Nome"
    function abre(id) { ident = id; cp.texto = a.nome || ""; aberto = true; cp.foca() }
    function salva(t) { wd.renomeia(ident, t); aberto = false }
    onAbertoChanged: if (!aberto && cp.ativo) cp.larga()
    onVisibleChanged: if (!visible) aberto = false
    Campo { id: cp; width: parent.width; icone: "edit"; dica: "Nome"; maximo: 40; onPronto: n.salva(texto) }
    Txt { width: parent.width; wrapMode: Text.Wrap; elide: Text.ElideNone; tam: 14; opacity: .8; text: "Muda em todo lugar: aqui, no computador, na página web e na voz." }
    pe: [BotaoTexto { texto: "Cancelar"; onTocou: n.aberto = false }, BotaoTexto { texto: "Salvar"; destaque: true; onTocou: n.salva(cp.texto) }] }
