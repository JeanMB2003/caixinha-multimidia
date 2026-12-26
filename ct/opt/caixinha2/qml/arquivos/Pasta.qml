import QtQuick
import ".."
import "../pecas"
import "Tipos.js" as T
// uma pasta, um tipo, uma busca ou a lixeira: em lista ou em grade. Segurar (ou botao direito) escolhe
Item { id: p; property var sel: []; signal nova(); signal renomeia(var f); signal saiu()
    property bool soLixo: false; property bool noFloat: false      // o app Lixeira usa esta mesma lista, com os itens dele
    readonly property bool lix: soLixo || arq.lugar === "lixeira"; readonly property string aqui: soLixo ? "lixeira" : arq.lugar; readonly property bool pasta: aqui.startsWith("/"); readonly property bool grade: arq.grade && !lix
    readonly property var maos: arq.mao.l || []
    property var l: []; readonly property string js: JSON.stringify(soLixo ? arq.lixos : arq.itens); property string de
    onJsChanged: poe(); Component.onCompleted: poe()
    // so redesenha se mudou de verdade, e fica no mesmo ponto
    function poe() { var y = vi.contentY, mesma = de === aqui; de = aqui; l = JSON.parse(js); sel = sel.filter(s => l.some(f => f.p === s)); if (mesma) vi.contentY = Math.max(0, Math.min(y, vi.contentHeight - vi.height)) }
    function marca(f) { sel = sel.indexOf(f.p) >= 0 ? sel.filter(x => x !== f.p) : sel.concat([f.p]) }
    function toca(f) { if (sel.length) marca(f); else if (!lix) raiz.abreArq(f.p); else marca(f) }
    Cabeca { id: cab; titulo: p.sel.length ? p.sel.length + (p.sel.length > 1 ? " selecionados" : " selecionado") : p.noFloat ? (p.l.length ? p.l.length + (p.l.length === 1 ? " item" : " itens") : "Vazia") : p.soLixo ? "Lixeira" : arq.nome; volta: !p.noFloat || p.sel.length > 0; sub: p.sel.length ? "" : p.lix ? "Some sozinho depois de 30 dias" : p.pasta ? arq.caminho : p.l.length ? p.l.length + (p.l.length === 1 ? " item" : " itens") : ""
        onVoltou: if (p.sel.length) p.sel = []; else if (p.soLixo) p.saiu(); else arq.volta()
        Redondo { visible: p.sel.length > 0; icone: "select_all"; tam: 46; onTocou: p.sel = p.l.map(f => f.p) }
        BotaoTexto { visible: p.lix && !p.sel.length && !inicioItem.temApp("lixeira"); height: 44; icone: "add_to_home_screen"; texto: "Pôr no início"; onTocou: inicioItem.adiciona("app", { app: "lixeira" }) }
        BotaoTexto { visible: p.lix && !p.sel.length && p.l.length > 0; height: 44; icone: "delete_forever"; texto: "Esvaziar"; onTocou: raiz.esvaziaLixo() }
        Redondo { visible: !p.lix && !p.sel.length; icone: p.grade ? "view_list" : "grid_view"; tam: 46; onTocou: arq.poeGrade(!arq.grade) }
        Redondo { id: bo; visible: p.pasta && !p.sel.length; icone: "sort"; tam: 46; onTocou: { var q = bo.mapToItem(raiz, 0, 0); menuApp.abreCom([["nome", "Nome"], ["data", "Mais novos"], ["tamanho", "Maiores"], ["tipo", "Tipo"]].map(o => [arq.ordem === o[0] ? "check" : "sort", o[1], () => arq.poeOrdem(o[0])]), q.x + 23, q.y, q.y + 46) } }
        Redondo { visible: p.pasta && !p.sel.length; icone: "create_new_folder"; tam: 46; onTocou: p.nova() } }
    GridView { id: vi; y: cab.height; width: parent.width; height: parent.height - y; clip: true; boundsBehavior: Flickable.StopAtBounds; model: p.l; bottomMargin: 120; cacheBuffer: 600
        readonly property int cols: p.grade ? Math.max(2, Math.floor(width / 190)) : 1
        cellWidth: width / cols; cellHeight: p.grade ? 196 : 66
        delegate: Item { id: it; readonly property bool gr: p.grade; required property var modelData; readonly property bool on: p.sel.indexOf(modelData.p) >= 0; width: vi.cellWidth; height: vi.cellHeight; opacity: !!arq.mao.mover && p.maos.indexOf(modelData.p) >= 0 ? .45 : 1
            Rectangle { anchors.fill: parent; anchors.margins: p.grade ? 4 : 2; radius: 18; color: it.on ? Qt.alpha(raiz.realce, .32) : Qt.rgba(1, 1, 1, mi.pressed ? .1 : 0) }
            Miniatura { x: 10; y: it.gr ? 10 : 9; width: it.gr ? parent.width - 20 : 58; height: it.gr ? 126 : 48; raio: it.gr ? 14 : 12; p: it.modelData.p; t: it.modelData.t; tempo: it.gr }
            Txt { x: p.grade ? 14 : 82; y: p.grade ? 142 : 11; width: parent.width - x - (p.grade ? 14 : fim.width + 20); text: it.modelData.n; tam: p.grade ? 14 : 16; font.weight: Font.DemiBold; elide: Text.ElideMiddle }
            Txt { x: p.grade ? 14 : 82; y: p.grade ? 162 : 34; width: parent.width - x - (p.grade ? 14 : fim.width + 20); tam: 13; opacity: .7; text: it.modelData.g + (p.lix ? " · some em " + it.modelData.dias + (it.modelData.dias === 1 ? " dia" : " dias") : it.modelData.q ? " · " + it.modelData.q : "") }
            MouseArea { id: mi; anchors.fill: parent; pressAndHoldInterval: 450; acceptedButtons: Qt.LeftButton | Qt.RightButton; property bool seg; onPressed: seg = false; onPressAndHold: { seg = true; p.marca(it.modelData) } onClicked: e => { if (seg) return; if (e.button === Qt.RightButton) p.marca(it.modelData); else p.toca(it.modelData) } }
            Row { id: fim; visible: !p.grade || it.on; spacing: 6; anchors.right: parent.right; anchors.rightMargin: 12; y: p.grade ? 14 : (parent.height - height) / 2
                BotaoTexto { visible: p.lix && !p.sel.length; height: 42; icone: "restore_from_trash"; texto: "Recuperar"; onTocou: arq.recupera([it.modelData.p]) }
                Icone { visible: p.sel.length > 0; text: it.on ? "check_circle" : "radio_button_unchecked"; tam: 24; color: it.on ? raiz.realce : "white" } Icone { visible: !p.sel.length && it.modelData.t === "pasta" && !p.lix; text: "chevron_right"; tam: 24; opacity: .7 } } } }
    Column { visible: !p.l.length; anchors.centerIn: parent; spacing: 12; Icone { anchors.horizontalCenter: parent.horizontalCenter; text: arq.lendo && !p.soLixo ? "hourglass_empty" : p.lix ? "delete" : p.aqui.startsWith("busca:") ? "search_off" : "folder_open"; tam: 80; opacity: .5 }
        Txt { anchors.horizontalCenter: parent.horizontalCenter; opacity: .75; text: arq.lendo && !p.soLixo ? (arq.lugar === "repetidos" ? "Comparando os arquivos…" : "Abrindo…") : p.lix ? "A lixeira está vazia" : p.pasta ? "Esta pasta está vazia" : "Nada por aqui" } }
    // o que fazer com os escolhidos
    Rectangle { visible: p.sel.length > 0; anchors.bottom: parent.bottom; width: parent.width; height: 78; radius: 28; color: Qt.lighter(raiz.painel, 1.35); border.width: 1; border.color: Qt.rgba(1, 1, 1, .18); MouseArea { anchors.fill: parent }
        Row { id: ra; anchors.fill: parent; anchors.margins: 6
            readonly property var ops: p.lix ? [["restore_from_trash", "Recuperar", () => { arq.recupera(p.sel); p.sel = [] }], ["delete_forever", "Apagar de vez", () => { var s = p.sel; raiz.pergunta("Apagar de vez?", (s.length === 1 ? "1 item some" : s.length + " itens somem") + " para sempre.", "Apagar", () => { arq.someDeVez(s); p.sel = [] }) }]]
                : [["content_copy", "Copiar", () => { arq.pega(p.sel, false); p.sel = [] }], ["drive_file_move", "Mover", () => { arq.pega(p.sel, true); p.sel = [] }], ["star", "Favoritar", () => { arq.fixa(p.sel); p.sel = [] }]].concat(p.sel.length === 1 ? [["edit", "Renomear", () => p.renomeia(p.l.find(f => f.p === p.sel[0]))]] : []).concat([["delete", "Apagar", () => { arq.apaga(p.sel); p.sel = [] }]])
            Repeater { model: ra.ops; Item { id: o; required property var modelData; width: ra.width / ra.ops.length; height: ra.height; Rectangle { anchors.fill: parent; radius: 22; color: "white"; opacity: mo.pressed ? .12 : 0 } Icone { text: o.modelData[0]; tam: 25; anchors.horizontalCenter: parent.horizontalCenter; y: 9 } Txt { text: o.modelData[1]; tam: 13; anchors.horizontalCenter: parent.horizontalCenter; y: 39 } MouseArea { id: mo; anchors.fill: parent; onClicked: o.modelData[2]() } } } } } }
