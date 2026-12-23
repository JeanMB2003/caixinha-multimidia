import QtQuick
import ".."
import "../pecas"
import "../pesquisa" as Pq
// Links: uma barra que abre endereco, guarda e pesquisa; embaixo, o deck. Os resultados do Google aparecem aqui mesmo
Item { id: p; property var jan: null; readonly property bool estreita: width < 560; readonly property bool baixa: height < 760; readonly property real mg: estreita ? 14 : 24
    property bool res: false
    readonly property bool sug: br.ativo && !res
    readonly property bool cheio: sug || res       // some o deck, a barra sobe
    readonly property real ate: raiz.teclado && br.ativo ? Math.min(height, mapFromItem(raiz, 0, tecladoItem.y).y - 8) : height
    Item { id: cab; x: p.mg; y: p.cheio && p.baixa ? -50 : 18; width: p.width - 2 * p.mg; height: 54; opacity: p.cheio && p.baixa ? 0 : 1; enabled: opacity > .5; Behavior on y { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } } Behavior on opacity { NumberAnimation { duration: 180 } }
        Column { Txt { text: "Links"; tam: 27; font.weight: Font.DemiBold } Txt { tam: 13; opacity: .75; text: g.editando ? "Segure e arraste. Toque para editar" : "Seus atalhos, em um lugar só" } }
        Row { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 8
            BotaoTexto { visible: !p.res; height: 44; icone: g.editando ? "check" : "dashboard_customize"; texto: g.editando ? "Pronto" : p.estreita ? "" : "Organizar"; onTocou: g.editando = !g.editando } BotaoTexto { height: 44; icone: "add"; texto: p.estreita ? "" : "Novo link"; destaque: true; onTocou: fi.abre({ url: lk.arruma(br.texto), grupo: g.grupo }) } } }
    Pq.BarraPesq { id: br; x: p.mg; y: cab.y + cab.height + 14; width: p.width - 2 * p.mg; sempreX: p.cheio; dica: p.estreita ? "Pesquisar ou digitar endereço" : "Pesquisar no Google ou digitar um endereço"
        onAtivoChanged: if (ativo) { p.res = false; pq.sugere(texto, "g") } onEscreveu: s => { p.res = false; pq.sugere(s, "g") } onLimpou: p.limpa(); onPronto: s => p.vai(s) }
    function limpa() { res = false; br.texto = ""; br.campo.larga() }
    function vai(s) { var u = lk.arruma(s); if (u) { limpa(); return wd.abreLink(u) } busca(s) }
    function busca(q) { br.texto = q; br.campo.larga(); res = true; bw.pesquisa(q, "tudo", rg) }
    Connections { target: bw; function onEstadoChanged() { if (!bw.estado && p.res) p.limpa() } }
    Grade { id: g; x: p.mg; y: br.y + br.height + 16 + (p.cheio ? 30 : 0); width: p.width - 2 * p.mg; height: ext.y - (br.y + br.height + 16) - 12; opacity: p.cheio ? 0 : 1; visible: opacity > 0; enabled: !p.cheio; onEdita: d => fi.abre(d)
        Behavior on opacity { NumberAnimation { duration: 200 } } Behavior on y { NumberAnimation { duration: 280; easing.type: Easing.OutCubic } } }
    Pq.Sugestoes { x: p.mg; y: br.y + br.height + 14 + (p.sug ? 0 : 16); width: br.width; height: p.ate - (br.y + br.height + 14) - 8; links: true; opacity: p.sug ? 1 : 0; visible: opacity > 0; enabled: p.sug
        Behavior on opacity { NumberAnimation { duration: 200 } } Behavior on y { NumberAnimation { duration: 280; easing.type: Easing.OutCubic } }
        onBusca: q => p.busca(q); onAbriu: p.limpa(); onCompleta: q => { br.texto = q; pq.sugere(q, "g"); br.campo.foca() } onGuarda: u => { fi.abre({ url: u, nome: lk.nomeDe(u), grupo: g.grupo }); p.limpa() } }
    Pq.Resultado { id: rg; vista: p.res && p.visible; x: p.mg; y: br.y + br.height + 14; width: br.width; height: p.height - y - 14; opacity: p.res ? 1 : 0; visible: opacity > 0; transform: Translate { y: p.res ? 0 : 36; Behavior on y { NumberAnimation { duration: 320; easing.type: Easing.OutCubic } } } Behavior on opacity { NumberAnimation { duration: 220 } }
        onMostra: { if (p.jan) raiz.mostra("links", "cheia"); else inicioItem.vaiPagina(inicioItem.paginaDoApp("links")) } }
    Rectangle { id: ext; x: p.mg; y: p.height - (visible ? height + 26 : 14); visible: !p.baixa; opacity: p.cheio ? 0 : 1; Behavior on opacity { NumberAnimation { duration: 180 } } width: p.width - 2 * p.mg; height: 70; radius: 24; color: Qt.rgba(1, 1, 1, .08); Icone { x: 20; text: "extension"; tam: 26; anchors.verticalCenter: parent.verticalCenter; color: raiz.realce }
        Column { x: 60; width: parent.width - 76; anchors.verticalCenter: parent.verticalCenter; Txt { width: parent.width; text: "Mandar um site do computador para cá"; font.weight: Font.DemiBold } Txt { width: parent.width; tam: 13; opacity: .75; text: "Com a extensão instalada no navegador dele: Alt+Shift+L" } } }
    onVisibleChanged: if (!visible) { g.editando = false; if (!res) br.para() }
    Ficha { id: fi } }
