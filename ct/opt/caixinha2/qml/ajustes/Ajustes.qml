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
        if (!pag) { if (vinha) et.vai(-1); vinha = ""; naVista = ""; naLista = true; x.quem = ""; y.quem = "" } else if (x.quem === pag) y.quem = ""; else y.quem = pag }
    function montou(i) { if (vagas.itemAt(i).quem !== pag) return; var l = funda(vinha) > funda(pag) ? -1 : 1, o = vagas.itemAt(1 - i); vinha = pag; naVista = pag; vez = i; naLista = false; rolo.contentY = 0; et.vai(l); Qt.callLater(() => { if (o.quem !== pag) o.quem = "" }) }
    onTrancaChanged: if (tranca) naLista = false
    readonly property var info: tranca ? I.de(pag) : pag && !naLista ? I.de(naVista) : null      // o cabecalho troca junto com o conteudo, nunca antes
    function vai(p) { if (!I.de(p)) p = ""; pag = p }
    onNaListaChanged: { rolo.contentY = 0; if (!naLista) busca.texto = "" }
    function volta() { if (!pag || (solto && pag === entrada)) { if (solto) paraCentral(); else fechou() } else vai(I.de(pag)[4]) }
    readonly property bool tranca: aj.temPin && !aberto && (pag === "seguranca" || (pag === "conexoes" && aj.v.pin_conexoes))
    function sub(id) { var d = aj.v.d; switch (id) {
        case "rede": return red.cabo.on ? "Cabo" + (wd.wifi.rede ? " e Wi-Fi" : "") : wd.wifi.rede || "Sem rede"
        case "bluetooth": return ((wd.bt.itens || []).find(x => x.on) || {}).nome || (wd.bt.ligado ? "Ligado" : "Desligado")
        case "conexoes": return "Frigate · MQTT · IA Local"
        case "aparelhos": var n = con.pcs.filter(x => x.on).length; return n ? (n > 1 ? n + " computadores ligados" : con.pcs.find(x => x.on).nome + " ligado") : "Papel, cores e controle"
        case "som": return som.atual || "Saída e volume"
        case "mic": return hv.mic.fonte === "frontal" ? "Microfone da frente" : "Microfone principal"
        case "voz": return som.kronos ? "Ouvindo" : "Não escuta agora"
        case "palavra": var w = hv.v.palavra1; return w && w.v !== "no_wake_word" ? w.v.replace(/^.* - /, "").replace(" (OWW)", "") : "Não acorda pelo nome"
        case "pessoas": var ps = (pes.estado.pessoas || []).length; return ps ? ps + (ps > 1 ? " cadastradas" : " cadastrada") : "Separar a voz do fundo · cadastrar"
        case "dnd": return aj.calado ? "Ligado" : aj.v.dnd_prog ? "Das " + aj.v.dnd_ini + "h às " + aj.v.dnd_fim + "h" : "Desligado"
        case "notif": return "Câmeras · Casa · apps"
        case "tela": return "Brilho · modo noturno"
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
    function le() { con.lePcs(); wd.le("bt"); wd.le("wifi"); red.le(); som.le(); est.relista() }
    function zera() { pag = ""; aberto = false; busca.texto = ""; rolo.contentY = 0; if (busca.ativo) busca.larga() }
    Component.onCompleted: if (!solto) le()
    Item { id: cab; x: solto ? 16 : 24; y: solto ? 14 : 22; width: parent.width - 2 * x; height: 48
        Redondo { id: vo; visible: a.solto || !a.naLista; icone: "arrow_back"; tam: 46; onTocou: a.volta() }
        Txt { x: vo.visible ? 60 : 4; width: parent.width - x - 116; text: a.info ? a.info[3] : "Ajustes"; tam: a.solto ? 20 : 28; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
        Row { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 8; Redondo { icone: a.solto ? "open_in_full" : "picture_in_picture_alt"; tam: 46; onTocou: a.muda() } Redondo { icone: "close"; tam: 46; onTocou: a.fechou() } } }
    Campo { id: busca; visible: a.naLista; x: cab.x; y: cab.y + 60; width: cab.width; icone: "search"; dica: "Buscar nos ajustes" }
    Rola { id: rolo; x: cab.x; y: cab.y + (a.naLista ? 122 : 62); width: cab.width; height: a.height - y - (a.solto ? 12 : 30); visible: !a.tranca
        // duas vagas: a pagina que esta a vista so sai quando a nova terminou de ser montada na outra
        Repeater { id: vagas; model: 2; onItemAdded: if (a.pag && a.naVista !== a.pag) Qt.callLater(a.chama)
            Loader { id: pg; required property int index; property string quem; width: parent.width; active: !!quem && !a.tranca; asynchronous: !a.ja; source: quem ? "Pg_" + quem + ".qml" : ""
                visible: a.vez === index && !a.naLista && status === Loader.Ready; onLoaded: a.montou(index) } }
        Repeater { model: busca.texto ? [0] : 7
            Caixa { id: g; required property int index; visible: a.naLista && rl.count > 0
                Repeater { id: rl; model: { if (busca.texto) { var q = raiz.simples(busca.texto); return I.P.filter(x => x && x[5] && raiz.simples(x[3] + " " + x[5]).indexOf(q) >= 0) } var k = 0, l = []; for (var x of I.P) { if (!x) k++; else if (k === g.index && !x[4]) l.push(x) } return l }
                    Lin { required property var modelData; icone: modelData[1]; cor: modelData[2]; nome: modelData[3]; sub: a.sub(modelData[0]); linhasSub: 1; seta: true; onTocou: a.vai(modelData[0]) } } } } }
    Loader { anchors.centerIn: parent; active: a.tranca; sourceComponent: Pin { onCerto: a.aberto = true } }
}
