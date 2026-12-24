import QtQuick
import "Tipos.js" as T
// os aparelhos de perto: pagina, ajustes, avisos, adicionar e substituir. Diz qual tela aparece e guarda o que elas dividem.
// Cada tela e um arquivo Tela*.qml; quem fala com os aparelhos e o motor (dt). Mora dentro da Casa (casa): a cabeca e dela, e sem tela nenhuma aparece a lista
Item { id: dv; property var casa: null; readonly property bool dentro: !!casa; property Item palco: dv      // palco: onde as folhas sobem
    readonly property real mg: dentro ? 0 : width < 560 ? 14 : 22; readonly property real limite: raiz.teclado ? Math.max(240, dv.mapFromItem(raiz, 0, raiz.pe).y - 8) : height
    readonly property var v: dt.v; property bool cadastro: false      // o cadastro em andamento e desta tela: a Casa pode estar aberta em mais de um lugar
    readonly property string fase: dentro && !(cadastro && dt.meu) ? "" : v.fase || ""; readonly property bool ocupado: dentro && !!v.fase && v.fase !== "trocado" && !dt.meu; readonly property var tr: v.troca || ({})
    readonly property var meus: v.meus || []; readonly property var achados: v.achados || []
    property string pagina: "lista"; property var pilha: []; property string qual; property string num      // num: a luz do aparelho que a pessoa tocou
    readonly property var ap: meus.find(a => a.ref === qual) || ({}); readonly property var alvo: meus.find(a => a.ref === tr.ref) || ({}); readonly property var luz: T.luzNum(ap, num)
    readonly property string id: casa ? casa.idDe(ap, (luz || {}).num) : ""
    property var pos: null                 // posicao da camera aberta: {} e uma nova
    property string codigo                 // codigo de usuario, so enquanto o app esta aberto
    property string novoAp                 // substituir: o escolhido
    property var fila: []; property int vez: 0; property var antes: null; property var novos: []      // recem-adicionados, um por um
    readonly property var usados: { const u = []; meus.forEach(a => [a.area].concat((a.luzes || []).map(l => l.area)).forEach(x => { if (x && u.indexOf(x) < 0) u.push(x) })); return u }

    // tela nova: um arquivo e uma linha aqui
    readonly property var telas: ({ abre: "TelaEspera", parou: "TelaEspera", ap: "TelaAparelho", cam: "TelaCamera", posicao: "TelaPosicao", ajustes: "TelaAjustes", tipo: "TelaTipo", avisos: "TelaAvisos",
        entra: "TelaCodigo", mao: "TelaMao", qr: "TelaQr", achados: "TelaAchados", pronto: "TelaPronto", ocupado: "TelaOcupado", troca: "TelaCodigo", escolhe: "TelaEscolhe", confere: "TelaConfere", trocado: "TelaTrocado" })
    readonly property bool deAparelho: ["ap", "ajustes", "posicao", "tipo", "troca"].indexOf(pagina) >= 0; readonly property bool deCadastro: ["entra", "mao", "troca"].indexOf(pagina) >= 0
    readonly property string tela: pagina === "lista" && !fase ? "" : !dt.ligado ? (v.caiu ? "parou" : "abre") : fase === "qr" || fase === "pede" || fase === "busca" ? "qr" : fase === "achados" ? (tr.ref ? "escolhe" : "achados") : fase === "confere" || fase === "trocado" ? fase
        : ocupado && deCadastro ? "ocupado" : pagina === "lista" || deAparelho && !ap.ref ? "" : pagina === "ap" && ap.tipo === "cam" ? "cam" : pagina
    // a cabeca, para quem hospeda
    readonly property var item: ld.item; readonly property string titulo: item ? item.titulo : ""; readonly property string sub: item ? item.sub : ""; readonly property color ponto: item ? item.ponto : "transparent"; readonly property bool temVolta: !!item && item.temVolta; readonly property string topo: item ? item.icTopo : ""
    readonly property int fundura: tela === "" ? 0 : ["", "avisos", "ap", "cam", "ajustes", "posicao", "tipo", "troca", "entra", "mao", "ocupado", "abre", "parou", "qr", "achados", "escolhe", "confere", "trocado", "pronto"].indexOf(tela)
    function tocaTopo() { if (item) item.topo() }
    Component.onCompleted: dt.abre()
    onTelaChanged: raiz.teclado = false
    onFaseChanged: { if (fase === "trocado") { qual = tr.ref; pagina = "ap"; pilha = [] } }
    onMeusChanged: { if (antes) { const n = meus.filter(a => antes.indexOf(a.ref) < 0).map(a => a.ref); if (n.length) { antes = null; fila = n; vez = 0; num = ""; qual = n[0]; pilha = []; pagina = "tipo"; return } }
        if (dentro && dt.ligado && deAparelho && !ap.ref) sai() }      // tiraram o aparelho em outro lugar
    onQualChanged: if (olha.running) olha.restart()      // passou para o proximo aparelho: pergunta ja, sem esperar a vez
    Timer { id: olha; interval: 25000; repeat: true; triggeredOnStart: true; running: dt.ligado && dv.visible && dv.deAparelho && !!dv.ap.ref; onTriggered: dt.faz("olha", { ref: dv.qual }) }

    function manda(ref, dp, x) { dt.faz("manda", { ref: ref, dp: dp, v: x }) }
    function configura(m) { dt.faz("configura", m) }
    function ir(p) { pilha = pilha.concat([pagina]); pagina = p }
    function sai() { pagina = "lista"; pilha = []; fila = []; antes = null; cadastro = false }
    function vai(r, n, p) { qual = r; num = n || ""; fila = []; ir(p) }      // direto a um aparelho
    function abre(a) { vai(a.ref, "", a.pronto || a.tipo === "cam" ? "ap" : "tipo") }
    function troca(a) { vai(a.ref, "", "troca") }
    function adiciona() { if (v.fase && dt.meu) cadastro = true; pilha = []; pagina = "lista"; ir("entra") }
    function comeca(m) { if (ocupado) return; cadastro = true; dt.faz("qr", m) }
    function semCadastro() { if (ocupado) cx.aviso("Já estão adicionando em outro lugar. Espere terminar"); return !ocupado }      // no motor, desfazer uma troca tambem cancela o cadastro
    function esperaNovos() { antes = meus.map(a => a.ref) }
    function proximo() { if (vez + 1 < fila.length) { vez++; qual = fila[vez]; return } const n = fila.length; novos = fila; fila = []; cadastro = false; if (dentro && n) { pilha = []; pagina = "pronto"; return } cx.aviso(n > 1 ? "Aparelhos adicionados" : n ? "Aparelho adicionado" : "Guardado"); if (n) sai(); else volta() }
    function volta() {
        antes = null; if (v.erro && !v.fase) dt.faz("cancela", {})
        if (fase === "confere") dt.faz("escolhe", {})
        else if (fase === "trocado") conclui()
        else if (fase) dt.faz("cancela", {})
        else if (pagina === "tipo" && fila.length && vez > 0) { vez--; qual = fila[vez] }
        else if (!pilha.length) sai()
        else { pagina = pilha[pilha.length - 1]; pilha = pilha.slice(0, -1); if (!deCadastro) cadastro = false } }
    function conclui() { sai(); dt.faz("cancela", {}) }
    // nome ou apelido que ja e de outra luz: o Quiron teria de perguntar qual
    function dono(ref, dp, nomes) {
        const n = nomes.map(T.limpo).filter(s => !!s)
        for (const a of meus) for (const l of a.luzes || []) if (!(a.ref === ref && (l.dp === dp || !dp)) && [l.nome].concat(l.apelidos || []).some(x => n.indexOf(T.limpo(x)) >= 0)) return l.nome
        return "" }
    // a imagem ao vivo desta camera, se uma so da casa tiver o nome ou o comodo dela
    function camDe(a) {
        const c = cx.cameras || [], t = " " + T.limpo((a.nome || "") + " " + (a.area || "")) + " ", s = c.filter(x => T.limpo(x.nome) && t.indexOf(" " + T.limpo(x.nome) + " ") >= 0)
        return s.length === 1 ? s[0].id : "" }

    Loader { id: ld; anchors.fill: parent; source: dv.tela ? dv.telas[dv.tela] + ".qml" : "" }
}
