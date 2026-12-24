import QtQuick
import ".."
import "../devtuya" as Dt
import "../devtuya/Tipos.js" as T
// a Casa, igual na pagina inteira, na central e solta na tela: "Meu deck" e "Tudo". Segurar num aparelho abre a pagina dele; cortina, camera e medidor abrem ao tocar.
// Quem hospeda desenha a cabeca com titulo, sub, ponto, temVolta, topo (a engrenagem), arruma (mostra o lapis) e editando.
// Codigos: "light.x" e "switch.x" sao luzes e tomadas (raiz.aparelhos); "cam:<ref>" camera; "ap:<ref>" cortina ou medidor
Item { id: pn; property string tela: "deck"; property Item palco: pn; property bool largo: false      // pagina inteira: quadros maiores
    signal saiu()          // abriu outra coisa por cima: quem hospeda decide se fecha
    readonly property bool dentro: !!dev.tela; readonly property bool arruma: !dentro      // tem o lapis: no deck muda os quadros, em Tudo abre os ajustes e poe no deck
    readonly property bool temVolta: dentro && dev.temVolta; readonly property string topo: dentro ? dev.topo : ""; readonly property color ponto: dentro ? dev.ponto : "transparent"
    readonly property bool editando: arruma && !!ld.item && ld.item.editando
    readonly property int acesas: Object.values(raiz.aparelhos).filter(a => a.dom === "light" && a.on).length
    readonly property string titulo: dentro ? dev.titulo : "Casa"
    readonly property string sub: dentro ? dev.sub : dt.v.caiu ? "Sem contato com os aparelhos" : editando ? (tela === "deck" ? "Puxe o canto, arraste ou toque" : "Toque para mudar. O pino põe no deck") : acesas ? acesas + (acesas === 1 ? " luz acesa" : " luzes acesas") : "Tudo apagado"
    function volta() { dev.volta() }
    function fecha() { dev.sai() }
    function tocaTopo() { dev.tocaTopo() }
    function edita() { if (ld.item) ld.item.editando = !ld.item.editando }
    Component.onCompleted: dt.abre()

    // -- os aparelhos que nao sao luz nem tomada. Em texto: so avisa quando muda de verdade
    readonly property var meus: dt.v.meus || []
    readonly property string rcams: JSON.stringify(meus.filter(a => a.tipo === "cam").map(a => ({ ref: a.ref, nome: a.nome, area: a.area || "" }))); readonly property var cams: JSON.parse(rcams)
    readonly property string routros: JSON.stringify(meus.filter(a => a.tipo === "cor" || a.tipo === "out" && !(a.luzes || []).length).map(a => ({ ref: a.ref, nome: a.nome, area: a.area || "", dom: a.tipo === "cor" ? "cover" : "sensor" }))); readonly property var outros: JSON.parse(routros)
    function achaMeu(r) { return r ? meus.find(a => a.ref === r) : undefined }
    function daImagem(k) { var c = cx.cameras.find(x => x.id === k), n = c ? " " + T.limpo(c.nome) + " " : "", l = c ? cams.filter(a => (" " + T.limpo(a.nome + " " + a.area) + " ").indexOf(n) >= 0) : []; return l.length === 1 ? l[0].ref : "" }
    // os dados do quadro de quem nao esta em raiz.aparelhos
    function quadro(id) { return id.startsWith("cam:") ? quadroCam(id.slice(4)) : quadroAp(id.slice(3)) }
    function quadroCam(k) { var a = achaMeu(k), c = cx.cameras.find(x => x.id === k); if (!a) return { nome: c ? c.nome : "Câmera", estado: dt.ligado ? "Sem controle" : "Procurando…", ic: "videocam", on: false, fora: dt.ligado, dom: "camera", area: "" }
        var v = d => (a.camera || []).some(o => o.dp === d && o.v === true), f = T.fora(a); return { nome: a.nome, area: a.area || "", ic: "videocam", dom: "camera", fora: f, on: !f && (v("159") || v("138")), estado: f ? "Fora do ar" : v("159") ? "Sirene ligada" : v("105") ? "Modo privado" : v("138") ? "Holofote ligado" : "Pronta" } }
    function quadroAp(r) { var a = achaMeu(r); if (!a) return { nome: "Não encontrado", estado: dt.ligado ? "" : "Procurando…", ic: "help", on: false, fora: dt.ligado, dom: "", area: "" }
        var c = a.tipo === "cor", f = T.fora(a); return { nome: a.nome, area: a.area || "", ic: c ? "blinds" : "speed", dom: c ? "cover" : "sensor", fora: f, on: false, estado: f ? "Fora do ar" : !a.ligado ? T.estado(a).texto : c ? "Abrir ou fechar" : T.medida(a) || "Toque para ver" } }
    function consumo(id) { var q = raiz.aparelhos[id]; if (!q || q.dom !== "switch" || !q.on) return ""; var a = achaMeu(q.ref); return a && T.teclas(a).length === 1 ? T.medida(a) : "" }
    function oQueE(id) { var q = raiz.aparelhos[id], a = achaMeu(q ? q.ref : id.slice(id.indexOf(":") + 1)); if (!a) return ""; var l = q ? (a.luzes || []).find(x => x.num === q.num) : null; return l && l.dp && T.varias(a) ? (a.tipo === "out" ? "Função " : "Tecla ") + l.dp : T.tipo(a.tipo)[0] }
    function idDe(a, num) { if (!a || !a.ref) return ""; if (a.tipo === "cam") return "cam:" + a.ref; if (num) { var q = Object.values(raiz.aparelhos).find(x => x.num === num); return q ? q.id : "" } return a.tipo === "cor" || a.tipo === "out" ? "ap:" + a.ref : "" }

    // -- o que pede atencao, e adicionar. Um aviso aparece inteiro; varios viram uma linha so
    readonly property var avisos: T.avisos(dt.v); readonly property var faixa: dt.v.caiu ? { caiu: true, icone: "sync_problem", nome: "A caixinha perdeu contato com os aparelhos", sub: "Os interruptores da parede continuam funcionando. Ela tenta de novo sozinha." }
        : avisos.length > 1 ? { icone: "error_outline", nome: avisos.length + " avisos da casa", sub: avisos.map(a => a.curto).join(" · ") } : avisos[0] || null
    function veFaixa() { if (avisos.length > 1) dev.ir("avisos"); else if (avisos.length) dev.vai(avisos[0].ref, avisos[0].num, avisos[0].pagina) }
    function adiciona() { dev.adiciona() }

    // -- a pagina de um aparelho
    readonly property string onde: dev.deAparelho ? idDe(dev.ap, (dev.luz || {}).num) : ""
    function abre(id, pagina) { var q = raiz.aparelhos[id], r = q ? q.ref : /^(cam|ap):/.test(id) ? id.slice(id.indexOf(":") + 1) : ""
        if (achaMeu(r) || r && !dt.ligado) dev.vai(r, q ? q.num : "", pagina || "ap"); else cx.aviso(id.startsWith("cam:") ? "Esta câmera não tem controle aqui" : "Este aparelho não está mais na Casa") }
    // tocar: luz e tomada ligam; o resto, ou quem esta fora do ar, abre a pagina
    function toca(id) { var q = raiz.aparelhos[id]; if (q && !q.fora) raiz.tocaAparelho(id); else abre(id) }

    // -- o que esta no deck
    readonly property var itens: aj.v.deck ? acerta(aj.v.deck) : padrao
    // camera guardada quando o deck mostrava imagem: vira o quadro de controle
    function acerta(l) { if (!l.some(i => i.t === "cam" && cx.cameras.some(c => c.id === i.k))) return l; var ja = {}; return l.map(i => { if (i.t !== "cam" || !cx.cameras.some(c => c.id === i.k)) return i; var r = daImagem(i.k); return Object.assign({}, i, { w: 2, h: 1 }, r ? { id: "cam:" + r, k: r } : {}) }).filter(i => ja[i.id] ? false : ja[i.id] = true) }
    readonly property var padrao: [{ id: "player:", t: "player", w: 4, h: 1 }].concat((aj.v.casa_fixos || wd.casaFixos).filter(i => raiz.aparelhos[i]).slice(0, 8).map(i => ({ id: "ha:" + i, t: "ha", k: i, w: 2, h: 1 }))).concat(cams.slice(0, 1).map(c => ({ id: "cam:" + c.ref, t: "cam", k: c.ref, w: 2, h: 1 })))
    readonly property var noDeck: itens.filter(i => i.t === "ha" || i.t === "cam" || i.t === "ap").map(i => i.t === "ha" ? i.k : i.id)
    function guarda(l) { aj.muda("deck", l) }
    function doDeck(id) { var t = /^(cam|ap):/.test(id) ? id.slice(0, id.indexOf(":")) : "ha"; return { id: t === "ha" ? "ha:" + id : id, t: t, k: t === "ha" ? id : id.slice(t.length + 1), w: 2, h: 1 } }
    function poeNoDeck(ids, sim) { var l = ids.map(doDeck), k = l.map(i => i.id); guarda(itens.filter(i => sim || k.indexOf(i.id) < 0).concat(sim ? l.filter(n => !itens.some(i => i.id === n.id)) : [])) }
    function pino(id) { poeNoDeck([id], noDeck.indexOf(id) < 0) }
    Rectangle { id: ab; visible: !pn.dentro; width: parent.width; height: 46; radius: 23; color: Qt.rgba(1, 1, 1, .08); Rectangle { x: pn.tela === "deck" ? 4 : 4 + width; y: 4; width: (ab.width - 8) / 2; height: 38; radius: 19; color: raiz.realce; Behavior on x { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } } }
        Row { x: 4; y: 4; Repeater { model: [["deck", "Meu deck"], ["lista", "Tudo"]]; Rectangle { id: q; required property var modelData; readonly property bool on: pn.tela === modelData[0]; width: (ab.width - 8) / 2; height: 38; radius: 19; color: "transparent"
        Txt { anchors.centerIn: parent; text: q.modelData[1]; tam: 15; font.weight: Font.DemiBold; color: q.on ? raiz.sobreRealce : "white"; Behavior on color { ColorAnimation { duration: 160 } } } MouseArea { anchors.fill: parent; onClicked: pn.tela = q.modelData[0] } } } } }
    Entra { alvo: ld; ao: pn.dentro ? 2 : pn.tela === "deck" ? 0 : 1 } Entra { alvo: dev; ao: dev.fundura }
    Loader { id: ld; y: 58; width: parent.width; height: parent.height - y; visible: !pn.dentro; source: pn.tela === "deck" ? "Quadros.qml" : "Lista.qml" }
    Dt.Pagina { id: dev; width: parent.width; height: parent.height; visible: !!tela; casa: pn; palco: pn.palco } }
