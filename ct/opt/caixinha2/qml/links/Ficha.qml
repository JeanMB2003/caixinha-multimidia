import QtQuick
import ".."
import "../pecas"
import "Cores.js" as C
// novo link ou editar um
Dialogo { id: f; property var s: ({}); readonly property bool velho: !!s.id; titulo: velho ? "Editar link" : "Novo link"
    function abre(d) { s = Object.assign({ nome: "", url: "", glifo: "", grupo: "", w: 1, h: 1 }, d); no.texto = s.nome; ur.texto = s.url; gr1.texto = s.grupo || ""; aberto = true; if (!velho) (s.url ? no : ur).foca() }
    function poe(k, v) { var o = Object.assign({}, s); o[k] = v; s = o }
    function salva() { var o = Object.assign({}, s, { nome: no.texto, url: ur.texto, grupo: gr1.texto.trim() }); if (!lk.poe(o)) return cx.aviso(ur.texto.trim() ? "Esse endereço não serve" : "Falta o endereço"); fecha() }
    function fecha() { for (var c of [no, ur, gr1]) if (c.ativo) c.larga(); aberto = false }
    onAbertoChanged: if (!aberto) for (var c of [no, ur, gr1]) if (c.ativo) c.larga()
    Campo { id: ur; width: parent.width; icone: "link"; dica: "Endereço, exemplo youtube.com"; onPronto: { if (!no.texto) no.texto = lk.nomeDe(texto) } }
    Campo { id: no; width: parent.width; icone: "edit"; dica: "Nome (opcional)"; maximo: 40; onEscreveu: f.poe("nome", texto) }
    Campo { id: gr1; width: parent.width; icone: "folder"; dica: "Grupo (opcional)"; maximo: 24 }
    Rotulo { text: "Ícone" }
    Flow { width: parent.width; spacing: 9; Repeater { model: C.ICONES; Item { id: q; required property var modelData; readonly property bool on: (f.s.glifo || "") === modelData[0]; width: 48; height: 48
        Rectangle { visible: q.on; anchors.fill: parent; radius: 16; color: "transparent"; border.width: 3; border.color: "white" } Selo { anchors.centerIn: parent; tam: 38; dado: ({ nome: f.s.nome || lk.nomeDe(ur.texto) || "A", glifo: q.modelData[0], url: ur.texto, cor: q.modelData[0] === (f.s.glifo || "") ? f.s.cor || "" : q.modelData[0] ? q.modelData[1] : "" }) } MouseArea { anchors.fill: parent; onClicked: f.poe("glifo", q.modelData[0]) } } } }
    Rotulo { text: "Cor" }
    Flow { width: parent.width; spacing: 9; Repeater { model: C.CORES; Rectangle { required property string modelData; width: 38; height: 38; radius: 19; color: modelData; border.width: f.s.cor === modelData ? 3 : 0; border.color: "white"; MouseArea { anchors.fill: parent; onClicked: f.poe("cor", f.s.cor === parent.modelData ? "" : parent.modelData) } } } }
    Rotulo { text: "Tamanho" }
    Fichas { opcoes: [["1x1", "Normal"], ["2x1", "Largo"], ["2x2", "Grande"]]; valor: (f.s.w || 1) + "x" + (f.s.h || 1); onMudou: v => { f.poe("w", +v[0]); f.poe("h", +v[2]) } }
    BotaoTexto { visible: f.velho; icone: "add_to_home_screen"; texto: "Pôr na tela inicial"; onTocou: inicioItem.adiciona("link", { nome: f.s.nome, url: f.s.url, glifo: f.s.glifo || "public" }) }
    pe: [BotaoTexto { visible: f.velho; texto: "Apagar"; tinta: "#FF8A80"; onTocou: { lk.tira(f.s.id); f.fecha() } }, BotaoTexto { texto: "Cancelar"; onTocou: f.fecha() }, BotaoTexto { texto: "Salvar"; destaque: true; onTocou: f.salva() }]
}
