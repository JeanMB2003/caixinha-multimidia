import QtQuick
import ".."
import "../pecas"
import "Indice.js" as I
// os Ajustes. O mesmo conteudo serve solto (Solto.qml) e em tela cheia
Item { id: a
    property bool solto: false
    property string pag: ""
    property string entrada: ""       // aberto direto nesta pagina, vindo da central: voltar daqui e voltar para ela
    property bool ja: false           // alguem espera por ela: monta a pagina de uma vez, em vez de um pedaco por quadro
    property bool aberto: false       // o PIN ja foi digitado nesta vez
    signal fechou(); signal paraCentral(); signal muda()     // muda: solto <-> tela cheia
    readonly property bool pronta: !pag || (!naLista && (tranca || naVista === pag))
    property string naVista         // a pagina que aparece agora; pag e a que foi pedida
    property int vez: 0
    property bool naLista: true       // a lista so sai quando a pagina esta montada: sem buraco no meio
    property string vinha           // a pagina que estava a vista: diz de que lado a nova entra
    function funda(p) { var n = 0; while (p && n < 5) { n++; p = I.de(p) ? I.de(p)[4] : "" } return n }
    Entra { id: et; alvo: rolo }
    onPagChanged: chama()
    // pode ser pedida antes de as vagas existirem (tela cheia abrindo ja numa pagina): elas chamam de novo quando nascem
    function chama() { var x = vagas.itemAt(vez), y = vagas.itemAt(1 - vez); if (!x || !y) return
        if (!pag) { voltando = false; if (vinha) et.vai(-1); vinha = ""; naVista = ""; naLista = true; x.quem = ""; y.quem = "" } else if (x.quem === pag) y.quem = ""; else y.quem = pag }
    function montou(i) { if (vagas.itemAt(i).quem !== pag) return; var l = voltando || funda(vinha) > funda(pag) ? -1 : 1, o = vagas.itemAt(1 - i); vinha = pag; naVista = pag; vez = i; naLista = false; voltando = false; rolo.contentY = 0; et.vai(l); Qt.callLater(acende); Qt.callLater(() => { if (o.quem !== pag) o.quem = "" }) }
    onTrancaChanged: if (tranca) naLista = false
    readonly property var info: tranca ? I.de(pag) : pag && !naLista ? I.de(naVista) : null      // o cabecalho troca junto com o conteudo, nunca antes
    property string veio            // o Microfone aberto pelo Assistente de voz volta para ele
    property bool voltando: false
    property real altura: 0         // onde a lista estava: voltar cai no mesmo lugar
    function acima(p) { return p === "mic" && veio ? veio : I.de(p)[4] }
    function vai(p) { p = I.VELHOS[p] || p; if (!I.de(p)) p = ""; if (p !== "mic") veio = ""; else if (pag === "voz") veio = "voz"; pag = p }
    onNaListaChanged: if (!naLista) { altura = busca.texto ? 0 : rolo.contentY; busca.texto = ""; rolo.contentY = 0 } else Qt.callLater(() => { if (a.naLista) rolo.contentY = Math.min(a.altura, Math.max(0, rolo.coluna.height + rolo.folga - rolo.height)) })
    onVisibleChanged: if (!visible && pag === "cadastro") vai("pessoas")      // saiu no meio: o cadastro para (Pg_cadastro.qml)
    // achado na busca: abre a pagina, rola ate a linha e a acende um pouco
    property string linha
    function acha(p, l) { linha = l; vai(p) }
    function procuraLinha(i, n) { for (var f of i.children) if (f.visible) { if (f.objectName === n) return f; var r = procuraLinha(f, n); if (r) return r } return null }
    function acende() { var l = linha, p = pagina; linha = ""; if (!l || !p) return; if (p.prepara) p.prepara(l)
        Qt.callLater(() => { var i = a.pagina ? a.procuraLinha(a.pagina, "l:" + l) : null; if (!i) return; var y = i.mapToItem(rolo.coluna, 0, 0).y
            rolo.contentY = Math.max(0, Math.min(rolo.coluna.height + rolo.folga - rolo.height, y - rolo.height / 3)); luz.parent = i; pisca.restart() }) }
    readonly property Item pagina: naLista || tranca || !vagas.itemAt(vez) ? null : vagas.itemAt(vez).item
    Rectangle { id: luz; parent: a; anchors.fill: parent; anchors.leftMargin: -10; anchors.rightMargin: -10; radius: 14; z: -1; color: raiz.realce; opacity: 0; visible: opacity > 0 }
    SequentialAnimation { id: pisca; NumberAnimation { target: luz; property: "opacity"; to: .35; duration: 200 } PauseAnimation { duration: 1700 } NumberAnimation { target: luz; property: "opacity"; to: 0; duration: 500 } }
    onPaginaChanged: { pisca.stop(); luz.opacity = 0; luz.parent = a }
    function volta() { if (!pag || (solto && pag === entrada)) { if (solto) paraCentral(); else fechou() } else { voltando = true; vai(acima(pag)) } }
    readonly property bool tranca: aj.temPin && !aberto && (pag === "seguranca" || (pag === "conexoes" && aj.v.pin_conexoes))
    readonly property bool dois: mon.mesa.mons.length > 1
    function serve(q) { return !q || (q === "2" ? dois : q === "p" ? dois && mon.temPrincipal : q === "t" ? mon.segundo.tem : q === "v" ? mon.segundo.vivo : q === "c" ? aj.v.cantos_retos !== undefined : q === "s" ? ssh.e.tem : web.e.tem) }
    function achados(t) { var q = raiz.simples(t), n = x => raiz.simples(x).indexOf(q) >= 0; return I.P.filter(x => x && x[0] !== "cadastro" && x[0] !== "ftp" && x[0] !== "app" && n(x[3] + " " + x[5])).map(x => [x[0], x[1], x[2], x[3], ""]).concat(I.LINHAS.filter(x => a.serve(x[4]) && n(x[0] + " " + x[3])).map(x => { var p = I.de(x[1]); return [x[1], p[1], p[2], x[0], x[2]] })) }
    function sub(id) { var d = aj.v.d; switch (id) {
        case "rede": return red.cabo.on ? "Cabo" + (wd.wifi.rede ? " e Wi-Fi" : "") : wd.wifi.rede || "Sem rede"
        case "bluetooth": return ((wd.bt.itens || []).find(x => x.on) || {}).nome || (wd.bt.ligado ? "Ligado" : "Desligado")
        case "conexoes": return "Frigate · MQTT · IA Local"
        case "especiais": return "Telinha e PC" + (web.e.tem ? " · Caixinha Web" : "") + " · FTP" + (ssh.e.tem ? " · SSH" : "")
        case "voz": return "Palavra, voz, pessoas e microfone"
        case "palavra": return "Em Assistente de voz"
        case "pessoas": return "Em Assistente de voz"
        case "aparelhos": var n = con.pcs.filter(x => x.on).length; return n ? (n > 1 ? n + " computadores ligados" : con.pcs.find(x => x.on).nome + " ligado") : "Papel, cores e controle"
        case "som": return som.atual || "Saída e volume"
        case "mic": return hv.mic.fonte === "frontal" ? "Microfone da frente" : "Microfone principal"
        case "dnd": return aj.calado ? "Ligado" : aj.v.dnd_prog ? "Das " + aj.v.dnd_ini + "h às " + aj.v.dnd_fim + "h" : "Desligado"
        case "notif": return "Câmeras · Casa · apps"
        case "tela": return dois ? mon.mesa.mons.length > 2 ? mon.mesa.mons.length + " monitores · tamanho" : mon.mesa.mons[0].nome + " e " + mon.segundo.nome : "Brilho · modo noturno"
        case "displays": return "Como os apps abrem e dividem"
        case "descanso": return d.ativo ? "Após " + d.minutos + " min" : "Só quando pedir"
        case "papel": var p = est.papeis.find(x => x.id === est.c.papel), m = est.misturas[est.escolhida]; return (p ? p.nome : "") + (m ? " · " + m.n : "")
        case "apps": return raiz.apps.length + " instalados"
        case "teclado": return "Windows, Alt+Tab, volume"
        case "seguranca": return aj.temPin ? "Com PIN" : "Sem PIN"
        case "sistema": return "Caixinha 2.0"
        case "hora": return raiz.hora + " · " + raiz.dia
        case "backup": return sis.copias.length ? "Última: " + sis.copias[0].nome : "Nenhuma cópia ainda"
        case "noturno": return cx.cores.noturno ? "Ligado" : est.c.modo === "auto" ? "Sozinho, à noite" : "Desligado" }
        return "" }
    function le() { con.lePcs(); wd.le("bt"); wd.le("wifi"); red.le(); som.le(); est.relista(); mon.olha(); web.le(); ssh.le() }
    function zera() { pag = ""; aberto = false; busca.texto = ""; altura = 0; linha = ""; rolo.contentY = 0; if (busca.ativo) busca.larga() }
    function limpaBusca() { busca.texto = ""; if (busca.ativo) busca.larga() }
    Component.onCompleted: if (!solto) le()
    Item { id: cab; x: solto ? 16 : 24; y: solto ? 14 : 22; width: parent.width - 2 * x; height: 48
        Redondo { id: vo; visible: a.solto || !a.naLista; icone: "arrow_back"; tam: 46; onTocou: a.volta() }
        Txt { x: vo.visible ? 60 : 4; width: parent.width - x - 116; text: a.info ? a.info[3] : "Ajustes"; tam: a.solto ? 20 : 28; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
        Row { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 8; Redondo { visible: !raiz.segundo; icone: a.solto ? "open_in_full" : "picture_in_picture_alt"; tam: 46; onTocou: a.muda() } Redondo { icone: "close"; tam: 46; onTocou: a.fechou() } } }
    Campo { id: busca; visible: a.naLista; x: cab.x; y: cab.y + 60; width: cab.width; icone: "search"; dica: "Buscar nos ajustes" }
    Rola { id: rolo; x: cab.x; y: cab.y + (a.naLista ? 122 : 62); width: cab.width; height: a.height - y - (a.solto ? 12 : 30) - (rod.item ? rod.height + 12 : 0); visible: !a.tranca
        // duas vagas: a pagina que esta a vista so sai quando a nova terminou de ser montada na outra
        Repeater { id: vagas; model: 2; onItemAdded: if (a.pag && a.naVista !== a.pag) Qt.callLater(a.chama)
            Loader { id: pg; required property int index; property string quem; width: parent.width; active: !!quem && !a.tranca; asynchronous: !a.ja; source: quem ? "Pg_" + quem + ".qml" : ""
                visible: a.vez === index && !a.naLista && status === Loader.Ready; onLoaded: a.montou(index) } }
        Txt { visible: a.naLista && !!busca.texto && !gs.achou; width: parent.width; topPadding: 30; horizontalAlignment: Text.AlignHCenter; opacity: .75; text: "Nada encontrado" }
        Repeater { id: gs; readonly property bool achou: count > 0 && !!itemAt(0) && itemAt(0).quantos > 0; model: busca.texto ? [0] : 7
            Caixa { id: g; required property int index; readonly property int quantos: rl.count; visible: a.naLista && rl.count > 0
                Repeater { id: rl; model: { if (busca.texto) return a.achados(busca.texto); var k = 0, l = []; for (var x of I.P) { if (!x) k++; else if (k === g.index && !x[4]) l.push([x[0], x[1], x[2], x[3], ""]) } return l }
                    Lin { required property var modelData; icone: modelData[1]; cor: modelData[2]; nome: modelData[3]; sub: modelData[4] ? "Em " + I.de(modelData[0])[3] : a.sub(modelData[0]); linhasSub: 1; seta: true; onTocou: modelData[4] ? a.acha(modelData[0], modelData[4]) : a.vai(modelData[0]) } } } } }
    // o que a pagina quer preso embaixo (Desfazer e Aplicar)
    Loader { id: rod; x: cab.x; width: cab.width; y: a.height - height - (a.solto ? 14 : 30); sourceComponent: a.pagina && a.pagina.rodape ? a.pagina.rodape : null }
    Assistente { id: pq; anchors.fill: parent; z: 6; usa: a.visible && [a.pag, a.naVista].some(p => p === "voz" || p === "palavra") }
    Loader { anchors.centerIn: parent; active: a.tranca; sourceComponent: Pin { onCerto: a.aberto = true } }
}
