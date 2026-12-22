import QtQuick
import ".."
import "../pecas"
// a Casa: busca, fixados (com Editar para arrastar), cenas e, em tela cheia, tudo por comodo
Item { id: p; property bool cheia: false; property int cols: 2; property bool editando: false; property string filtro: "tudo"; property string q: ""
    signal ajusta(string id)
    // dentro do flutuante, o pino poe e tira do deck e os comodos ja vem abertos
    property bool doDeck: false; property var noDeck: []; signal pinou(string id)
    readonly property var pinos: doDeck ? noDeck : fixos
    readonly property var fixos: { var l = aj.v.casa_fixos || wd.casaFixos, o = []; for (var i of l) if (raiz.aparelhos[i] && o.indexOf(i) < 0) o.push(i); return o }
    function pino(id) { if (doDeck) return pinou(id); aj.muda("casa_fixos", fixos.indexOf(id) >= 0 ? fixos.filter(x => x !== id) : fixos.concat([id])) }
    function limpo(t) { return String(t || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "") }
    readonly property bool procura: !!q.trim() || filtro !== "tudo"
    readonly property var utils: Object.values(raiz.aparelhos).filter(a => ["scene", "script", "button", "input_button"].indexOf(a.dom) < 0)
    // guardados como texto: o Home Assistant fala o tempo todo e a lista so refaz quando ela muda mesmo
    readonly property string achadosT: { if (!procura) return "[]"; var t = limpo(q).split(/\s+/).filter(x => x), l = q.trim() ? Object.values(raiz.aparelhos) : utils
        if (filtro === "ligados") l = l.filter(a => a.on); else if (filtro !== "tudo") l = l.filter(a => a.dom === filtro)
        return JSON.stringify(l.filter(a => { var n = limpo(a.nome + " " + (a.area || "")); return t.every(x => n.indexOf(x) >= 0) }).sort((a, b) => a.nome.localeCompare(b.nome)).slice(0, 60).map(a => a.id)) }
    readonly property string areasT: { if (!cheia || procura) return "[]"; var m = {}; for (var a of utils) { var k = a.area || "Sem cômodo"; (m[k] = m[k] || []).push(a) } return JSON.stringify(Object.keys(m).sort((a, b) => (a === "Sem cômodo") - (b === "Sem cômodo") || a.localeCompare(b)).map(k => [k, m[k].sort((a, b) => a.nome.localeCompare(b.nome)).map(a => a.id)])) }
    readonly property string cenasT: JSON.stringify(Object.values(raiz.aparelhos).filter(a => a.dom === "scene" && fixos.indexOf(a.id) < 0).sort((a, b) => a.nome.localeCompare(b.nome)).slice(0, 12).map(a => [a.id, a.nome]))
    property var achados: []; property var areas: []; property var cenas: []
    onAchadosTChanged: achados = JSON.parse(achadosT); onAreasTChanged: areas = JSON.parse(areasT); onCenasTChanged: cenas = JSON.parse(cenasT)
    Component.onCompleted: { achados = JSON.parse(achadosT); areas = JSON.parse(areasT); cenas = JSON.parse(cenasT) }
    property var abertas: ({})
    onVisibleChanged: if (!visible) { editando = false; nm.aberto = false; cb.texto = ""; q = "" }

    Campo { id: cb; width: parent.width; icone: "search"; dica: p.cheia ? "Buscar por nome ou cômodo" : "Buscar luz, tomada, cena…"; onEscreveu: s => p.q = s; onPronto: s => p.q = s
        Icone { visible: !!cb.texto; text: "close"; tam: 20; opacity: .7; anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter; MouseArea { anchors.fill: parent; anchors.margins: -12; onClicked: { cb.texto = ""; p.q = ""; cb.larga() } } } }
    Fichas { id: fl; visible: p.cheia; y: 60; width: parent.width; opcoes: [["tudo", "Tudo"], ["light", "Luzes"], ["switch", "Tomadas"], ["climate", "Clima"], ["ligados", "Ligados"]]; valor: p.filtro; onMudou: v => p.filtro = v }
    Rola { id: ro; y: p.cheia ? 60 + fl.height + 14 : 60; width: parent.width; height: parent.height - y; clip: true
        Item { visible: !p.procura && !p.doDeck; width: ro.width; height: 40; Txt { text: "Fixados"; tam: 17; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter } Txt { x: 72; text: "· " + p.fixos.length; tam: 14; opacity: .75; anchors.verticalCenter: parent.verticalCenter }
            BotaoTexto { visible: p.fixos.length > 0; height: 40; anchors.right: parent.right; texto: p.editando ? "Pronto" : "Editar"; destaque: p.editando; onTocou: p.editando = !p.editando } }
        Deck { id: dk; visible: !p.procura && !p.doDeck && p.fixos.length > 0; width: ro.width; height: implicitHeight; paginado: false; cols: p.cols; alvo: 62; podeMais: false; editando: p.editando; itens: p.fixos.map(i => ({ id: i })); peca: Component { Quadro {} }
            onTocou: d => { if (p.editando) nm.abre(d.id); else raiz.tocaAparelho(d.id) } onSegurou: d => { if ((raiz.aparelhos[d.id] || {}).dom === "light") p.ajusta(d.id); else p.editando = true } onTirou: d => p.pino(d.id); onMudou: l => aj.muda("casa_fixos", l.map(i => i.id)) }
        Txt { visible: !p.procura && !p.doDeck && !p.fixos.length; width: ro.width; wrapMode: Text.Wrap; opacity: .75; text: Object.keys(raiz.aparelhos).length ? "Busque um aparelho e toque no pino para ele ficar aqui." : "Esperando o Home Assistant…" }
        Txt { visible: p.editando; tam: 13; opacity: .75; text: "Segure e arraste para mudar de lugar; toque para dar outro nome" }
        Txt { visible: p.procura; opacity: .75; tam: 14; text: p.achados.length ? p.achados.length + (p.achados.length === 1 ? " aparelho" : " aparelhos") : "Nada encontrado" }
        component Blocos: Grid { id: bg; property var ids: []; columns: p.cols; spacing: 10; Repeater { model: bg.ids; ComPino { required property string modelData; ident: modelData; fixos: p.pinos; width: (ro.width - 10 * (p.cols - 1)) / p.cols; onPino: p.pino(ident); onAjusta: if ((raiz.aparelhos[ident] || {}).dom === "light") p.ajusta(ident) } } }
        Blocos { visible: p.procura; ids: p.achados }
        Rotulo { visible: !p.procura && p.cenas.length > 0; text: "Cenas" }
        Flow { visible: !p.procura && p.cenas.length > 0; width: ro.width; spacing: 8; Repeater { model: p.cenas; Rectangle { id: ce; required property var modelData; width: tc.implicitWidth + 32; height: 42; radius: 21; color: Qt.rgba(1, 1, 1, mc.pressed ? .26 : .12); Txt { id: tc; anchors.centerIn: parent; text: ce.modelData[1]; tam: 14; font.weight: Font.DemiBold } MouseArea { id: mc; anchors.fill: parent; onClicked: { wd.toca(ce.modelData[0]); cx.aviso(ce.modelData[1] + " ativada") } } } } }
        Repeater { model: p.areas; Rectangle { id: ar; required property var modelData; readonly property bool ab: !!p.abertas[modelData[0]] !== p.doDeck; readonly property int on: modelData[1].filter(i => (raiz.aparelhos[i] || {}).on).length; width: ro.width; height: ab ? 62 + bl.height + 14 : 62; radius: 22; color: Qt.rgba(1, 1, 1, .07); clip: true
            Column { x: 18; y: 10; Txt { text: ar.modelData[0]; tam: 16; font.weight: Font.DemiBold } Txt { tam: 13; opacity: .75; text: ar.modelData[1].length + (ar.modelData[1].length === 1 ? " aparelho" : " aparelhos") + " · " + (ar.on ? ar.on + (ar.on === 1 ? " ligado" : " ligados") : "tudo desligado") } }
            Icone { text: ar.ab ? "expand_less" : "expand_more"; tam: 26; anchors.right: parent.right; anchors.rightMargin: 18; y: 18 } MouseArea { width: parent.width; height: 62; onClicked: { var o = Object.assign({}, p.abertas); o[ar.modelData[0]] = !o[ar.modelData[0]]; p.abertas = o } }
            Grid { id: bl; visible: ar.ab; x: 12; y: 62; columns: p.cols; spacing: 10; Repeater { model: ar.ab ? ar.modelData[1] : []; ComPino { required property string modelData; ident: modelData; fixos: p.pinos; width: (ar.width - 24 - 10 * (p.cols - 1)) / p.cols; onPino: p.pino(ident); onAjusta: if ((raiz.aparelhos[ident] || {}).dom === "light") p.ajusta(ident) } } } } } }
    Nome { id: nm } }
