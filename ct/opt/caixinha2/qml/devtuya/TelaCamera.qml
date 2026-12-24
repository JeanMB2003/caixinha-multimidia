import QtQuick
import ".."
import "../pecas"
import "Tipos.js" as T
Tela { id: t; readonly property var a: dv.ap; readonly property var e: T.estado(a); readonly property bool fora: T.fora(a); titulo: a.nome || ""; sub: (e.texto === "Em repouso" ? "Acordando a câmera…" : e.texto) + (a.area ? " · " + a.area : ""); ponto: e.cor; icTopo: "settings"; onTopo: dv.ir("ajustes")
    readonly property var fs: a.camera || []; readonly property var ps: a.posicoes || []; readonly property var qs: T.CAM_ORDEM.map(d => fs.find(f => f.dp === d)).filter(f => !!f); readonly property var grupos: T.camGrupos(fs)
    property bool edita: false; property string grupo; readonly property var aberto: grupos.find(g => g.nome === grupo) || ({ opcoes: [] })
    readonly property bool larga: width >= 560      // o controle ao lado dos botoes. A imagem fica no app Cameras; aqui ela so aparece ao guardar uma posicao
    function vai(p) { if (edita || !p.n) { dv.pos = p; dv.ir("posicao") } else dt.faz("ponto", { ref: a.ref, quer: "vai", id: p.id }) }

    Recado { visible: t.fora; icone: "wifi_off"; titulo: t.e.texto; texto: "Veja se ela está na tomada. Se pareou de novo ou trocou de câmera, toque aqui."; toca: true; onTocou: dv.ir("troca") }
    Item { visible: !!t.a.gira || t.qs.length > 0; width: parent.width; height: Math.max(t.a.gira ? gi.height : 0, t.larga ? 0 : t.a.gira ? gi.height + 10 + 128 : 128, t.larga && !t.a.gira ? 128 : 0)
        Girar { id: gi; visible: !!t.a.gira; a: t.a; x: t.larga ? 0 : (parent.width - width) / 2 }
        Bolas { id: bs; visible: t.qs.length > 0; a: t.a; qs: t.qs; x: t.larga && gi.visible ? gi.width + 16 : 0; y: t.larga ? (gi.visible ? 25 : 0) : gi.visible ? gi.height + 10 : 0; width: parent.width - x; onManda: (d, v) => dv.manda(t.a.ref, d, v) } }
    FaixaAviso { texto: bs.aviso }

    Secao { visible: !!t.a.pontos || t.ps.length > 0; texto: "Ir para"
        Pequeno { visible: t.ps.length > 0; destaque: t.edita; texto: t.edita ? "Pronto" : "Editar"; onTocou: t.edita = !t.edita }
        Pequeno { visible: !!t.a.pontos; icone: "add"; texto: "Nova"; onTocou: { dv.pos = {}; dv.ir("posicao") } } }
    Txt { visible: !!t.a.pontos && !t.ps.length; x: 4; width: parent.width - 8; wrapMode: Text.Wrap; tam: 15; opacity: .8; text: "Gire a câmera até um lugar e toque em Nova. Depois é só tocar no nome, ou pedir ao Quíron." }
    Grid { id: gp; visible: t.ps.length > 0; width: parent.width; columns: 2; spacing: 10
        Repeater { model: t.ps.length; Quadro { required property int index; readonly property var q: t.ps[index] || ({}); width: (gp.width - 10) / 2; height: 60; icone: !q.n ? "wrong_location" : q.confere ? "help_outline" : "place"; nome: q.nome || ""; sub: !q.n ? "Sem lugar. Toque para salvar" : q.confere ? "Confira o lugar" : ""; ponta: t.edita ? "edit" : ""; onTocou: t.vai(q) } } }

    Caixa { visible: t.grupos.length > 0
        Repeater { model: t.grupos.length; Lin { required property int index; readonly property var q: t.grupos[index] || ({ opcoes: [] }); risco: index > 0; icone: q.icone || "tune"; cor: q.cor || "#5F6B8A"; nome: q.nome || ""; sub: T.resumo(q.opcoes); seta: true; onTocou: { t.grupo = q.nome; fo.aberta = true } } } }
    Folha { id: fo; titulo: t.grupo
        Repeater { model: t.aberto.opcoes.length; Opcao { required property int index; q: t.aberto.opcoes[index] || ({}); aparelho: t.a.ref || ""; ligado: !!t.a.ligado; risco: index > 0; so: t.aberto.opcoes.length === 1 } } } }
