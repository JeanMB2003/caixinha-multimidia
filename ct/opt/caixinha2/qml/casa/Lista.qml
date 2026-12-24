import QtQuick
import ".."
import "../pecas"
import "../devtuya" as Dt
// "Tudo": busca, filtros e a casa por comodo, um ao lado do outro. Comodo com um aparelho ocupa um lugar so; tocar no nome do comodo dobra. Igual ao app do Windows
Item { id: p; property bool editando: false; property string filtro: "tudo"; property string q: ""
    readonly property int cols: Math.max(1, Math.min(5, Math.round(width / 225))); readonly property real um: Math.floor((width - 10 * (cols - 1)) / cols)
    function limpo(t) { return String(t || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "") }
    readonly property bool procura: !!q.trim() || filtro !== "tudo"
    readonly property var todos: Object.values(raiz.aparelhos).concat(pn.cams.map(c => ({ id: "cam:" + c.ref, nome: c.nome, area: c.area, dom: "camera", on: false }))).concat(pn.outros.map(c => ({ id: "ap:" + c.ref, nome: c.nome, area: c.area, dom: c.dom, on: false }))); readonly property var dobrados: aj.v.casa_dobrados || []
    function dobra(k) { aj.muda("casa_dobrados", dobrados.indexOf(k) >= 0 ? dobrados.filter(x => x !== k) : dobrados.concat([k])) }
    readonly property var acoesDaCasa: ["scene", "script", "button", "input_button"]
    // guardados como texto: a casa fala o tempo todo e a lista so refaz quando ela muda mesmo
    readonly property string areasT: { var t = limpo(q).split(/\s+/).filter(x => x), m = {}
        for (var a of todos) { var acao = acoesDaCasa.indexOf(a.dom) >= 0, n = limpo(a.nome + " " + (a.area || "")), k = acao ? "Cenas" : a.area || "Sem cômodo"
            if (acao && !(t.length && filtro === "tudo") || filtro === "ligados" && !a.on || filtro !== "tudo" && filtro !== "ligados" && a.dom !== filtro || !t.every(x => n.indexOf(x) >= 0)) continue
            (m[k] = m[k] || []).push(a) }
        var fim = k => k === "Sem cômodo" || k === "Cenas", l = Object.keys(m).sort((a, b) => fim(a) - fim(b) || m[b].length - m[a].length || a.localeCompare(b)).map(k => [k, m[k].sort((a, b) => a.nome.localeCompare(b.nome)).map(a => a.id), dobrados.indexOf(k) >= 0]), o = []
        // cada linha leva os comodos que cabem no que sobrou, para nao ficar buraco
        while (l.length) { var livre = cols; for (var i = 0; i < l.length && livre;) { var w = l[i][2] ? 1 : Math.min(cols, l[i][1].length); if (w <= livre) { livre -= w; o.push(l.splice(i, 1)[0]) } else i++ } }
        return JSON.stringify(o) }
    readonly property string cenasT: JSON.stringify(todos.filter(a => a.dom === "scene").sort((a, b) => a.nome.localeCompare(b.nome)).slice(0, 12).map(a => [a.id, a.nome]))
    property var areas: []; property var cenas: []
    onAreasTChanged: areas = JSON.parse(areasT); onCenasTChanged: cenas = JSON.parse(cenasT)
    Component.onCompleted: { areas = JSON.parse(areasT); cenas = JSON.parse(cenasT) }
    onVisibleChanged: if (!visible && !pn.dentro) { editando = false; cb.texto = ""; q = "" }      // foi ver um aparelho: volta como estava

    readonly property real topo: av.visible ? av.height + 12 : 0
    Dt.Recado { id: av; readonly property var f: pn.faixa || ({}); visible: !!pn.faixa && !p.editando; tom: f.caiu ? "#E5534B" : "#E0A21A"; icone: f.icone || "info"; titulo: f.nome || ""; texto: f.sub || ""; toca: !f.caiu; onTocou: pn.veFaixa() }
    Campo { id: cb; y: p.topo; width: parent.width; icone: "search"; dica: "Buscar por nome ou cômodo"; onEscreveu: s => p.q = s; onPronto: s => p.q = s
        Icone { visible: !!cb.texto; text: "close"; tam: 20; opacity: .7; anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter; MouseArea { anchors.fill: parent; anchors.margins: -12; onClicked: { cb.texto = ""; p.q = ""; cb.larga() } } } }
    Fichas { id: fl; y: p.topo + 60; width: parent.width; valor: p.filtro; onMudou: v => p.filtro = v
        opcoes: [["tudo", "Tudo"], ["light", "Luzes"], ["switch", "Tomadas"], ["camera", "Câmeras"], ["cover", "Cortinas"], ["ligados", "Ligados"]] }
    Rola { id: ro; y: p.topo + 60 + fl.height + 14; width: parent.width; height: parent.height - y
        Flow { visible: !p.procura && p.cenas.length > 0; width: ro.width; spacing: 8; Repeater { model: p.cenas; Rectangle { id: ce; required property var modelData; width: tc.implicitWidth + 32; height: 42; radius: 21; color: Qt.rgba(1, 1, 1, mc.pressed ? .26 : .12); Txt { id: tc; anchors.centerIn: parent; text: ce.modelData[1]; tam: 14; font.weight: Font.DemiBold } MouseArea { id: mc; anchors.fill: parent; onClicked: { wd.toca(ce.modelData[0]); cx.aviso(ce.modelData[1] + " ativada") } } } } }
        Flow { width: ro.width; spacing: 10
            Repeater { model: p.areas
                Column { id: ar; required property var modelData; readonly property bool dob: modelData[2]; readonly property int w: dob ? 1 : Math.min(p.cols, modelData[1].length); readonly property int nOn: modelData[1].filter(i => (raiz.aparelhos[i] || {}).on).length; width: w * p.um + (w - 1) * 10; spacing: 6; bottomPadding: 4
                    Item { width: parent.width; height: tc1.height; opacity: mt.pressed ? 1 : .85
                        Txt { id: tc1; x: 4; width: Math.min(implicitWidth, parent.width - 30); text: ar.modelData[0]; tam: 14 } Icone { x: tc1.x + tc1.width + 2; anchors.verticalCenter: tc1.verticalCenter; text: ar.dob ? "chevron_right" : "expand_more"; tam: 18 }
                        MouseArea { id: mt; anchors.fill: parent; anchors.topMargin: -8; anchors.bottomMargin: -5; onClicked: p.dobra(ar.modelData[0]) } }
                    Rectangle { visible: ar.dob; width: ar.width; height: 78; radius: 18; color: Qt.rgba(1, 1, 1, md.pressed ? .2 : .10)
                        Txt { x: 14; width: parent.width - 28; anchors.verticalCenter: parent.verticalCenter; tam: 13; opacity: .8; text: ar.modelData[1].length + (ar.modelData[1].length === 1 ? " aparelho · " : " aparelhos · ") + (ar.nOn ? ar.nOn + (ar.nOn === 1 ? " ligado" : " ligados") : "tudo desligado") } MouseArea { id: md; anchors.fill: parent; onClicked: p.dobra(ar.modelData[0]) } }
                    Grid { visible: !ar.dob; columns: ar.w; spacing: 10; Repeater { model: ar.dob ? [] : ar.modelData[1]; Aparelho { required property string modelData; ident: modelData; width: p.um; editando: p.editando } } } } } }
        Txt { visible: !p.areas.length; width: ro.width; topPadding: 40; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; opacity: .8; text: p.procura ? "Nada encontrado" : p.todos.length ? "Nenhum aparelho por aqui" : dt.ligado ? "Nenhum aparelho ainda. Toque em Adicionar para trazer os que você já usa no app Tuya ou Smart Life." : "Procurando os aparelhos…" } } }
