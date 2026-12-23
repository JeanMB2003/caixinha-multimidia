import QtQuick
// Tela dividida com um video em tela cheia numa das metades. So existe em pe. As regras:
//  1. abriu a tela cheia: a metade vai para o tamanho exato do video, nem mais nem menos;
//  2. so fica maior se a pessoa puxou a divisoria para ficar maior (e ela pode diminuir quando quiser, ate o video);
//  3. fechou a tela cheia: volta para onde estava, a nao ser que ela tenha puxado durante o video;
//  4. sozinha, a divisoria so anda quando o formato do video muda de verdade.
Item { id: e
    readonly property var janela: { raiz.versao; reps.count; return !raiz.dividida ? null : dono(raiz.a) || dono(raiz.b) }
    function dono(u) { for (var i = 0; i < reps.count; i++) { var w = reps.itemAt(i); if (w && u && w.uid === u) return w.cheio && !w.interno && w.f === 1 ? w : null } return null }
    readonly property bool ativo: !!janela && !raiz.paisagem      // lado a lado a altura ja e a da tela: nao ha o que encaixar
    readonly property bool emCima: ativo && janela.uid === raiz.a
    readonly property real espaco: emCima ? raiz.corte - 7 : raiz.areaH - raiz.corte - 7
    readonly property real teto: raiz.areaH - 274
    readonly property real comum: raiz.width * 9 / 16
    property real alt: 0             // altura do video de agora: e o minimo do puxador
    property bool dela: false        // o tamanho de agora foi a pessoa que escolheu, puxando
    property bool maior: false       // e com o video aberto ela quis mais que o tamanho dele
    property real antes: 0           // onde a divisoria estava antes do video
    property real cand: 0; property int vezes: 0
    onAtivoChanged: Qt.callLater(comeca)      // depois que o lado (cima ou baixo) tambem ja estiver certo
    function comeca() {
        vezes = 0; cand = 0
        if (ativo) { if (alt) return; antes = raiz.corte; alt = par(comum); maior = dela && espaco > alt + 3; if (!maior) poe(alt) }
        else if (alt) { alt = 0; maior = false; if (raiz.dividida && antes) raiz.corte = antes; antes = 0 } }
    function par(h) { return Math.round(Math.min(teto, h) / 2) * 2 }
    function poe(h) { raiz.corte = emCima ? h + 7 : raiz.areaH - h - 7 }
    // soltou o puxador; meio = parou no meio da tela, que e o lugar de sempre e nao conta como escolha
    function escolheu(meio) { if (ativo) { maior = espaco > alt + 3; dela = maior; antes = raiz.corte } else dela = !meio }
    function esquece() { dela = false }       // divisao nova
    onEmCimaChanged: if (ativo && alt) Qt.callLater(() => { if (!e.ativo || !e.alt) return; e.antes = raiz.areaH - e.antes; var h = e.emCima ? raiz.areaH - raiz.corte - 7 : raiz.corte - 7; e.poe(e.maior ? h : e.alt) })       // inverteu os apps
    // limites do puxador
    function prende(y) { var m = raiz.paisagem ? 340 : 260, lo = m, hi = raiz.vao - m; if (ativo && alt) { if (emCima) lo = Math.min(hi, alt + 7); else hi = Math.max(lo, raiz.areaH - alt - 7) } return Math.max(lo, Math.min(hi, y)) }
    Timer { interval: 600; repeat: true; running: e.ativo && !raiz.mexeCorte && !descanso.cobre; onTriggered: { var j = e.janela, h = e.espaco; if (!j || Math.abs(j.miolo.height - h) > 3 || !j.serve()) return
        j.miolo.grabToImage(r => { if (e.janela === j && Math.abs(e.espaco - h) < 1 && !raiz.mexeCorte) e.leu(faixas.mede(r.image, raiz.width, h), h) }, Qt.size(raiz.width / 2, Math.round(h / 2))) } }
    // sobra em cima e embaixo so serve para DIMINUIR o minimo: os botoes do player entram na faixa e fazem o video parecer maior.
    // para crescer tem que sobrar dos lados, num formato de video conhecido. Cena escura engana: so vale o que se repetir
    function leu(m, h) {
        if (!m.alt || m.justo) { vezes = 0; cand = 0; return }
        var a = m.alt
        if (m.lados) {
            if (!m.certo) { vezes = 0; return }
            if (m.dupla) a = Math.min(a, Math.max(alt, comum))                       // a faixa esta gravada no proprio video
            else if (a > raiz.width) a = Math.max(alt, raiz.areaH / 2)               // video em pe: nao toma o lugar do outro app
        }
        a = par(a)
        if (m.lados ? a <= alt + 3 : a >= alt - 3) { vezes = 0; return }
        if (Math.abs(a - cand) > 6) { cand = a; vezes = 1; return }
        if (++vezes < (m.lados ? 3 : 4)) return
        vezes = 0; cand = 0; alt = a
        if (maior && h >= a) return
        maior = false; poe(a) }
}
