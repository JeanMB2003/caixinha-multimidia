import QtQuick
// gaveta de apps: 4 colunas, ordem propria e pastas (guardadas por partes/prateleira.py)
Rectangle {
    id: g
    readonly property int cw: 121        // tamanho de cada lugar
    readonly property int ch: 108
    property string busca: ""
    property bool digitando: false
    property string campo: "busca"       // onde o teclado escreve: busca ou nome (da pasta)
    property var itens: []
    property var pastas: ({})
    property var vis: []                 // o que esta desenhado
    property var ordem: []               // lugar de cada um
    property string pasta: ""            // pasta aberta
    property var pApps: []
    property var pOrdem: []
    property string alvo: ""             // app embaixo do dedo: vira pasta
    property var antes: null             // como estava antes do arrasto
    property bool saiu: false            // o app ja saiu da pasta dele neste arrasto
    property int rolando: 0
    readonly property real rolagem: grade.contentY
    readonly property int cols: raiz.paisagem ? 5 : 4
    width: cols * cw + 36; height: Math.min(raiz.paisagem ? Math.min(622, 92 + Math.max(3, Math.ceil(itens.length / cols)) * ch) : 622, base - 12); radius: 26; color: Qt.alpha(raiz.painel, .99); border.width: 1; border.color: Qt.rgba(1, 1, 1, .12)

    // -- dados
    function copia(o) { return JSON.parse(JSON.stringify(o)) }
    function le() { var d = JSON.parse(cx.gaveta); pastas = d.pastas; itens = d.itens; monta() }
    function salva() { cx.poeGaveta(JSON.stringify({ itens: itens, pastas: pastas })) }
    function poe(l, p) { pastas = p; itens = l; monta(); salva() }
    function bate(n) { var q = raiz.simples(busca.trim()), s = raiz.simples(n); return s.startsWith(q) || s.split(/[ .\-]+/).some(p => p.startsWith(q)) }
    function monta() {
        var v = itens
        if (busca.trim()) {   // busca: lista corrida, com os que estao nas pastas
            v = []
            itens.forEach(i => { v = v.concat(i.startsWith("pasta:") ? pastas[i.slice(6)].apps : [i]) })
            v = v.filter(i => raiz.app(i) && bate(raiz.app(i).nome))
        }
        ordem = v      // o lugar vem antes: quem nasce ja nasce no lugar certo
        if (String(v) !== String(vis)) { vis = v; casa() }
    }
    // so entra quem chegou e sai quem saiu: os outros icones nao sao refeitos (criar uma pasta redesenhava a gaveta toda)
    ListModel { id: postos }
    function casa() {
        for (var i = postos.count - 1; i >= 0; i--) if (vis.indexOf(postos.get(i).ident) < 0) postos.remove(i)
        var tem = {}; for (i = 0; i < postos.count; i++) tem[postos.get(i).ident] = true
        for (var id of vis) if (!tem[id]) postos.append({ ident: id }) }
    Component.onCompleted: le()
    onBuscaChanged: { monta(); grade.contentY = 0 }
    Connections { target: cx; function onGavetaMudou() { if (!arrasto.ativo) g.le() } }

    function reabre() { fechaPasta(); busca = ""; digitando = false; campo = "busca"; le(); grade.contentY = 0 }
    function nome(i) {
        if (i.startsWith("pasta:")) { var p = pastas[i.slice(6)]; return p && p.nome || "Sem nome" }
        var a = raiz.app(i); return a ? a.nome : i
    }
    function centro(i) {   // centro do icone na tela
        var k = Math.max(0, ordem.indexOf(i)), p = folha.mapToItem(raiz, k % cols * cw + cw / 2, Math.floor(k / cols) * ch + 44), t = grade.mapToItem(raiz, 0, 0).y
        return Qt.point(p.x, Math.max(t + 44, Math.min(t + grade.height - 64, p.y)))
    }
    function abrir(i) { if (i.startsWith("pasta:")) return abrePasta(i.slice(6)); raiz.gaveta = false; raiz.mostra(i, "cheia") }

    // -- teclado
    function escreve(onde) { campo = onde; digitando = true; raiz.teclado = true }
    function letra(t) { if (campo === "nome") renomeia(pastas[pasta].nome + t); else busca += t }
    function apaga() { if (campo === "nome") renomeia(pastas[pasta].nome.slice(0, -1)); else busca = busca.slice(0, -1) }

    // -- pastas
    function donoDe(id) { for (var k in pastas) if (pastas[k].apps.indexOf(id) >= 0) return "pasta:" + k; return id }
    function abrePasta(k) { if (!pastas[k]) return; pOrdem = pastas[k].apps.slice(); pApps = pOrdem; pasta = k }
    function fechaPasta() {
        if (campo === "nome") { if (digitando) raiz.teclado = false; digitando = false; campo = "busca"; salva() }
        pasta = ""
    }
    function renomeia(n) { var p = copia(pastas); p[pasta].nome = n; pastas = p }
    function desmancha(p, l) {   // pasta com um app so deixa de ser pasta
        for (var k in p) if (p[k].apps.length < 2) { var i = l.indexOf("pasta:" + k); if (i >= 0) l.splice(i, 1, ...p[k].apps); delete p[k] }
    }
    function puxa(k, id) { var p = copia(pastas), l = itens.slice(); p[k].apps = p[k].apps.filter(x => x !== id); l.splice(l.indexOf("pasta:" + k) + 1, 0, id); return [l, p] }
    function tiraDaPasta(k, id) { var r = puxa(k, id); desmancha(r[1], r[0]); fechaPasta(); poe(r[0], r[1]) }

    // -- arrastar (quem chama e o Arrasto.qml)
    function comeca() { antes = { itens: itens.slice(), pastas: copia(pastas) }; saiu = false; largou = false; alvo = "" }
    // na horizontal ela fica na frente da metade da esquerda: o app saiu dela (ou foi ate a beirada), ela sai da frente ate soltar
    property bool largou: false
    readonly property bool recua: largou && arrasto.ativo && !arrasto.voltando
    function dentro(item, x, y) { var p = item.mapFromItem(raiz, x, y); return p.x >= 0 && p.x < item.width && p.y >= 0 && p.y < item.height }
    function leva(x, y) {   // true: o app continua aqui dentro
        var id = arrasto.ident
        if (arrasto.de === "pasta" && !saiu) {
            if (dentro(caixa, x, y)) { mexePasta(id, x, y); return true }
            var r = puxa(pasta, id); saiu = true; pasta = ""; pastas = r[1]; itens = r[0]; monta()   // continua no dedo, agora na grade
        }
        rolando = 0
        if (largou || !dentro(g, x, y) || (raiz.paisagem && x < g.x + 16)) { espera.stop(); alvo = ""; if (id.startsWith("pasta:")) return true; if (raiz.paisagem || raiz.segundo) largou = true; return false }
        if (!busca.trim()) mexeGrade(id, x, y)
        return true
    }
    function mexePasta(id, x, y) {
        var c = caixa.colunas, q = caixa.folha.mapFromItem(raiz, x, y), o = pApps.filter(i => i !== id)
        o.splice(Math.max(0, Math.min(pApps.length - 1, Math.floor(q.y / ch) * c + Math.max(0, Math.min(c - 1, Math.floor(q.x / cw))))), 0, id)
        if (String(o) !== String(pOrdem)) pOrdem = o
    }
    function mexeGrade(id, x, y) {
        var t = grade.mapFromItem(raiz, x, y).y, f = folha.mapFromItem(raiz, x, y)
        rolando = t < 40 ? -1 : t > grade.height - 40 ? 1 : 0
        var lin = Math.floor(f.y / ch), col = Math.max(0, Math.min(cols - 1, Math.floor(f.x / cw))), n = lin * cols + col, k = Math.max(0, Math.min(ordem.length - 1, n)), sob = ordem[k]
        var junta = n === k && sob !== id && !id.startsWith("pasta:") && Math.hypot(f.x - col * cw - cw / 2, f.y - lin * ch - 44) < 36
        alvo = junta ? sob : ""
        if (junta || ordem.indexOf(id) === k) { espera.stop(); return }
        if (espera.k !== k || !espera.running) { espera.k = k; espera.restart() }
    }
    // parado um pouco ali: os outros abrem espaco (antes disso da para cair em cima de um app)
    Timer { id: espera; property int k; interval: 320; onTriggered: { var o = g.ordem.filter(i => i !== arrasto.ident); o.splice(k, 0, arrasto.ident); g.ordem = o } }
    FrameAnimation {
        running: g.rolando !== 0 && arrasto.ativo && !arrasto.voltando
        onTriggered: { grade.contentY = Math.max(0, Math.min(Math.max(0, grade.contentHeight - grade.height), grade.contentY + g.rolando * 780 * frameTime)); g.leva(arrasto.fx + arrasto.dx, arrasto.fy + arrasto.dy) }
    }
    function solta() {
        var id = arrasto.ident, a = alvo, c, p = copia(pastas), l = ordem.slice()
        espera.stop(); rolando = 0
        if (arrasto.de === "pasta" && !saiu) {   // mudou de lugar dentro da pasta
            var n = pOrdem.indexOf(id), k = pasta
            c = caixa.folha.mapToItem(raiz, n % caixa.colunas * cw + cw / 2, Math.floor(n / caixa.colunas) * ch + 44)
            p[k].apps = pOrdem.slice()
            arrasto.encaixa(c.x, c.y, 64, () => poe(itens, p)); return
        }
        c = centro(a || id)
        if (busca.trim()) { arrasto.encaixa(c.x, c.y, 64, null); return }
        if (a) {   // em cima de outro app: pasta
            l = l.filter(i => i !== id)
            if (a.startsWith("pasta:")) p[a.slice(6)].apps.push(id)
            else { var nova = Date.now().toString(16).slice(-8); p[nova] = { nome: "", apps: [a, id] }; l[l.indexOf(a)] = "pasta:" + nova }
        }
        desmancha(p, l)
        arrasto.encaixa(c.x, c.y, a ? 24 : 64, () => { alvo = ""; poe(l, p) })
    }
    function desfaz() {
        espera.stop(); rolando = 0; alvo = ""
        if (!antes) return
        pastas = antes.pastas; itens = antes.itens; pOrdem = pApps; antes = null; saiu = false; monta()
    }

    // -- desenho
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; onWheel: e => { e.accepted = true } }
    Item {
        x: 18; y: 10; width: g.width - 36; height: 42; opacity: g.pasta ? .3 : 1
        Icone { text: "search"; tam: 22; x: 8; opacity: .7; anchors.verticalCenter: parent.verticalCenter }
        Txt { x: 42; width: parent.width - 90; tam: 16; anchors.verticalCenter: parent.verticalCenter; text: g.busca || (g.digitando && g.campo === "busca" ? "" : "Buscar apps"); opacity: g.busca ? 1 : .6 }
        TextMetrics { id: tm; font.family: "Noto Sans"; font.pixelSize: 16; text: g.busca }
        Rectangle { visible: g.digitando && g.campo === "busca"; x: 43 + (g.busca ? tm.advanceWidth : 0); width: 2; height: 20; anchors.verticalCenter: parent.verticalCenter; color: raiz.realce }
        MouseArea { anchors.fill: parent; enabled: !g.pasta; onClicked: g.escreve("busca") }
        Icone { visible: g.busca !== ""; text: "close"; tam: 20; anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter; MouseArea { anchors.fill: parent; anchors.margins: -10; onClicked: g.busca = "" } }
    }
    Rectangle { x: 22; y: 58; width: g.width - 44; height: 1; color: Qt.rgba(1, 1, 1, .12) }
    Flickable {
        id: grade
        x: 18; y: 68; width: g.width - 36; height: g.height - 82; clip: true; contentHeight: folha.height; boundsBehavior: Flickable.DragOverBounds; interactive: !g.pasta
        opacity: g.pasta ? .04 : 1; Behavior on opacity { NumberAnimation { duration: 140 } }
        Item {
            id: folha; width: g.width - 36; height: Math.max(1, Math.ceil(g.vis.length / g.cols)) * g.ch
            Repeater {
                model: postos
                GavetaApp { required ident; colunas: g.cols; lugar: Math.max(0, g.ordem.indexOf(ident)); alvo: g.alvo === ident; toque.enabled: !g.pasta }
            }
        }
    }
    Txt { visible: !g.vis.length; text: "Nenhum app encontrado"; tam: 15; opacity: .6; anchors.horizontalCenter: parent.horizontalCenter; y: 100 }
    MouseArea { anchors.fill: parent; visible: g.pasta !== ""; onClicked: g.fechaPasta() }
    GavetaPasta { id: caixa }
}
