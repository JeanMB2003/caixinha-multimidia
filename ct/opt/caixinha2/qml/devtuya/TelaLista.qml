import QtQuick
import ".."
import "../pecas"
import "Tipos.js" as T
Tela { id: t; temVolta: false; titulo: "Tuya Local"; botaoTopo: "Adicionar"; icBotaoTopo: "add"; onTopo: dv.pagina = "entra"
    readonly property var fora: dv.meus.filter(a => T.fora(a)); readonly property var caidos: fora.filter(a => !a.sugere)
    sub: dv.meus.length + (dv.meus.length > 1 ? " aparelhos" : " aparelho") + (fora.length ? " · " + fora.length + " fora do ar" : ""); ponto: fora.length ? T.ATENCAO : T.OK
    readonly property var novos: dv.meus.filter(a => !a.pronto && a.tipo !== "cam"); readonly property var prontos: dv.meus.filter(a => a.pronto || a.tipo === "cam")
    // com varias teclas: um cartao com os quadros. Com uma so: uma linha com a chave
    readonly property var cartoes: prontos.filter(a => (a.tipo === "int" || a.tipo === "tom") && T.teclas(a).length > 1)
    readonly property var simples: prontos.filter(a => a.tipo === "int" && cartoes.indexOf(a) < 0); readonly property var luzes: prontos.filter(a => (a.tipo === "lam" || a.tipo === "tom") && cartoes.indexOf(a) < 0)
    readonly property var cams: prontos.filter(a => a.tipo === "cam"); readonly property var outros: prontos.filter(a => a.tipo === "cor" || a.tipo === "out")

    Repeater { model: dv.meus.filter(a => a.sugere); Recado { required property var modelData; icone: "tips_and_updates"; titulo: modelData.nome + " sumiu e apareceu um parecido"; texto: "É do mesmo modelo. Quer colocar no lugar?"; botao: "Ver a troca"; onTocou: dv.troca(modelData) } }
    Recado { visible: t.caidos.length > 0; toca: t.caidos.length === 1; icone: "wifi_off"; titulo: t.caidos.length === 1 ? t.caidos[0].nome + " não está respondendo" : t.caidos.length + " aparelhos não estão respondendo"; texto: t.caidos.length === 1 ? "Toque para ver o que fazer" : t.caidos.map(a => a.nome).join(", "); onTocou: dv.abre(t.caidos[0]) }
    Secao { visible: t.novos.length > 0; texto: "Falta dar nome" } Grupo { l: t.novos }
    Secao { visible: t.cartoes.length + t.simples.length > 0; texto: "Interruptores" }
    Repeater { model: t.cartoes.length
        Caixa { id: c; required property int index; readonly property var q: t.cartoes[index] || ({})
            Lin { icone: T.tipo(c.q.tipo)[1]; cor: T.tipo(c.q.tipo)[2]; nome: c.q.nome || ""; sub: T.contaTeclas(T.teclas(c.q).length) + " · " + (c.q.ligado ? T.acesas(T.teclas(c.q)) : T.estado(c.q).texto); seta: true; onTocou: dv.abre(c.q) }
            Teclas { a: c.q; forma: "baixo" } Item { width: 1; height: 8 } } }
    Grupo { l: t.simples }
    Secao { visible: t.luzes.length > 0; texto: "Lâmpadas e tomadas" } Grupo { l: t.luzes }
    Secao { visible: t.cams.length > 0; texto: "Câmeras" } Grupo { l: t.cams }
    Secao { visible: t.outros.length > 0; texto: "Outros" } Grupo { l: t.outros }

    component Grupo: Caixa { id: g; property var l: []; visible: l.length > 0
        Repeater { model: g.l.length
            Lin { id: um; required property int index; readonly property var q: g.l[index] || ({}); readonly property var k: T.teclas(q); readonly property var so: T.unica(q); readonly property bool tem: !!q.pronto && k.length === 1; readonly property int np: (q.posicoes || []).length
                risco: index > 0; icone: T.tipo(q.tipo)[1]; cor: T.tipo(q.tipo)[2]; nome: (tem ? so.nome : q.nome) || ""; seta: true; onTocou: dv.abre(q)
                sub: q.tipo === "cam" ? (np ? np + (np > 1 ? " posições · " : " posição · ") : "") + T.estado(q).texto : !q.pronto ? "Toque para configurar" : [so.area, !q.ligado ? T.estado(q).texto : !tem ? (k.length ? T.acesas(k) : "Respondendo") : q.tipo === "tom" ? (k[0].v ? "Ligada" : "Desligada") : k[0].v ? "Acesa" : "Apagada"].filter(s => !!s).join(" · ")
                Chave { visible: um.tem; enabled: !!um.q.ligado; valor: um.tem && um.k[0].v === true; onMudou: v => dv.manda(um.q.ref, um.k[0].dp, v) } } } } }
