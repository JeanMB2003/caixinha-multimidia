import QtQuick
import "Tipos.js" as T
// app Tuya Local: qual tela aparece e o que elas dividem. Cada tela e um arquivo Tela*.qml; quem fala com os aparelhos e o motor (dt)
Item { id: dv; readonly property real mg: width < 560 ? 14 : 22; readonly property real limite: raiz.teclado ? Math.max(240, dv.mapFromItem(raiz, 0, raiz.pe).y - 8) : height
    readonly property var v: dt.v; readonly property string fase: v.fase || ""; readonly property var tr: v.troca || ({})
    readonly property var meus: v.meus || []; readonly property var achados: v.achados || []
    property string pagina: "lista"; property string qual; readonly property var ap: meus.find(a => a.ref === qual) || ({}); readonly property var alvo: meus.find(a => a.ref === tr.ref) || ({})
    property var pos: null                 // posicao da camera aberta: {} e uma nova
    property string codigo                 // codigo de usuario, so enquanto o app esta aberto
    property string novoAp                 // substituir: o escolhido
    property var fila: []; property int vez: 0; property var antes: null      // recem-adicionados, um por um
    readonly property var usados: { const u = []; meus.forEach(a => [a.area].concat((a.luzes || []).map(l => l.area)).forEach(x => { if (x && u.indexOf(x) < 0) u.push(x) })); return u }

    // tela nova: um arquivo e uma linha aqui
    readonly property var telas: ({ abre: "TelaEspera", parou: "TelaEspera", vazio: "TelaEspera", lista: "TelaLista", ap: "TelaAparelho", cam: "TelaCamera", posicao: "TelaPosicao", ajustes: "TelaAjustes", tipo: "TelaTipo",
        entra: "TelaCodigo", mao: "TelaMao", qr: "TelaQr", achados: "TelaAchados", troca: "TelaCodigo", escolhe: "TelaEscolhe", confere: "TelaConfere", trocado: "TelaTrocado" })
    readonly property bool deAparelho: pagina === "ap" || pagina === "ajustes" || pagina === "posicao" || pagina === "tipo" || pagina === "troca"
    readonly property string tela: !dt.ligado ? (v.caiu ? "parou" : "abre") : fase === "qr" || fase === "pede" || fase === "busca" ? "qr" : fase === "achados" ? (tr.ref ? "escolhe" : "achados") : fase === "confere" || fase === "trocado" ? fase
        : pagina === "lista" || deAparelho && !ap.ref ? (meus.length ? "lista" : "vazio") : pagina === "ap" && ap.tipo === "cam" ? "cam" : pagina
    Component.onCompleted: dt.abre()
    onTelaChanged: raiz.teclado = false
    onFaseChanged: { if (fase === "trocado") { qual = tr.ref; pagina = "ap" } }
    onMeusChanged: if (antes) { const n = meus.filter(a => antes.indexOf(a.ref) < 0).map(a => a.ref); if (n.length) { antes = null; fila = n; vez = 0; qual = n[0]; pagina = "tipo" } }
    onQualChanged: if (olha.running) olha.restart()      // passou para o proximo aparelho: pergunta ja, sem esperar a vez
    Timer { id: olha; interval: 25000; repeat: true; triggeredOnStart: true; running: dt.ligado && dv.deAparelho && !!dv.ap.ref; onTriggered: dt.faz("olha", { ref: dv.qual }) }

    function manda(ref, dp, x) { dt.faz("manda", { ref: ref, dp: dp, v: x }) }
    function configura(m) { dt.faz("configura", m) }
    function abre(a) { qual = a.ref; fila = []; pagina = a.pronto || a.tipo === "cam" ? "ap" : "tipo" }
    function troca(a) { qual = a.ref; pagina = "troca" }
    function esperaNovos() { antes = meus.map(a => a.ref) }
    function proximo() { if (vez + 1 < fila.length) { vez++; qual = fila[vez]; return } const n = fila.length; cx.aviso(n > 1 ? "Aparelhos adicionados" : n ? "Aparelho adicionado" : "Guardado"); pagina = n ? "lista" : "ap"; fila = [] }
    function volta() {
        antes = null; if (v.erro && !fase) dt.faz("cancela", {})
        if (fase === "confere") dt.faz("escolhe", {})
        else if (fase === "trocado") conclui()
        else if (fase) dt.faz("cancela", {})
        else if (pagina === "mao") pagina = "entra"
        else if (pagina === "tipo") { if (fila.length || !ap.pronto) { fila = []; pagina = "lista" } else pagina = "ajustes" }
        else if (pagina === "ajustes" || pagina === "posicao" || pagina === "troca") pagina = "ap"
        else pagina = "lista" }
    function conclui() { pagina = "lista"; dt.faz("cancela", {}) }
    // nome ou apelido que ja e de outra luz: o Quiron teria de perguntar qual
    function dono(ref, dp, nomes) {
        const n = nomes.map(T.limpo).filter(s => !!s)
        for (const a of meus) for (const l of a.luzes || []) if (!(a.ref === ref && (l.dp === dp || !dp)) && [l.nome].concat(l.apelidos || []).some(x => n.indexOf(T.limpo(x)) >= 0)) return l.nome
        return "" }
    // a imagem ao vivo desta camera, se uma so da casa tiver o nome ou o comodo dela
    function camDe(a) {
        const c = cx.cameras || [], t = " " + T.limpo((a.nome || "") + " " + (a.area || "")) + " ", s = c.filter(x => T.limpo(x.nome) && t.indexOf(" " + T.limpo(x.nome) + " ") >= 0)
        return s.length === 1 ? s[0].id : "" }

    Loader { anchors.fill: parent; source: dv.telas[dv.tela] + ".qml" }
}
