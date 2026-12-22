import QtQuick
import ".."
import "../pecas"
import "Palavras.js" as W
// "Palavra que chama": as da casa primeiro, a segunda palavra junto e as prontas com busca
Subida { id: ep; property bool segunda: false; property bool todas: false
    readonly property string qual: segunda ? "palavra2" : "palavra1"; readonly property var e: hv.v[qual]; readonly property string valor: e ? e.v : ""
    readonly property string outra: (hv.v[segunda ? "palavra1" : "palavra2"] || { v: "" }).v
    readonly property var ops: e ? W.lista(e.ops, valor).filter(o => W.chave(o) !== W.chave(outra) || o === valor) : []
    readonly property string q: raiz.simples(cb.texto)
    readonly property var prontas: ops.filter(o => !W.sua(o) && (!q || raiz.simples(W.nome(o)).indexOf(q) >= 0))
    titulo: segunda ? "Segunda palavra" : "Palavra que chama"; volta: segunda; onVoltou: segunda = false
    onAbertaChanged: if (!aberta) { segunda = false; todas = false; if (cb.ativo) cb.larga(); cb.texto = "" }
    onSegundaChanged: rolo.contentY = 0
    function poe(o) { if (o !== valor) hv.poe(qual, o); if (segunda) segunda = false; else aberta = false }
    component Uma: Lin { id: um; property string o; readonly property bool sim: ep.valor === o; nome: W.nome(o); toca: true; onTocou: ep.poe(o); Icone { visible: um.sim; text: "check_circle"; tam: 24; color: raiz.realce } }
    Rotulo { visible: !ep.q && sa.count > 0; text: "Suas" }
    Caixa { visible: !ep.q && sa.count > 0; Repeater { id: sa; model: ep.ops.filter(W.sua); Uma { required property string modelData; o: modelData } } }
    Caixa { visible: !ep.q && !ep.segunda && !!hv.v.palavra2 && ep.valor !== "no_wake_word"; Lin { nome: "Chamar também por outra"; sub: hv.v.palavra2 ? W.nome(hv.v.palavra2.v) : ""; seta: true; onTocou: ep.segunda = true } }
    Rotulo { text: "Prontas" }
    Campo { id: cb; width: parent.width; icone: "search"; dica: "Buscar entre as outras"; onAtivoChanged: if (ativo) ep.rolo.contentY = 0 }
    Caixa { visible: ep.prontas.length > 0; Repeater { model: ep.q || ep.todas ? ep.prontas : ep.prontas.filter((o, i) => i < 3 || o === ep.valor); Uma { required property string modelData; o: modelData } }
        Lin { visible: !ep.q && !ep.todas && ep.prontas.length > 3; nome: "Ver todas"; toca: true; onTocou: ep.todas = true; Icone { text: "expand_more"; tam: 24 } } }
    Txt { visible: !ep.prontas.length; x: 4; text: "Nenhuma com esse nome"; tam: 15; opacity: .75 }
    Caixa { visible: !ep.q; Uma { o: "no_wake_word"; nome: ep.segunda ? "Só uma palavra" : "Não acordar pelo nome" } } }
