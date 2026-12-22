import QtQuick
// tela dividida com um video em tela cheia numa das metades: a divisoria encosta no video, e dali nao diminui.
// O video manda so no minimo: se a pessoa puxou para ficar maior, fica do tamanho dela, mesmo trocando de video.
// O formato e medido na propria imagem, entao acompanha: num filme 21:9 encolhe, no proximo 16:9 cresce de novo.
Item { id: e
    readonly property var janela: { raiz.versao; reps.count; return !raiz.dividida ? null : dono(raiz.a) || dono(raiz.b) }
    function dono(u) { for (var i = 0; i < reps.count; i++) { var w = reps.itemAt(i); if (w && u && w.uid === u) return w.cheio && !w.interno && w.f === 1 ? w : null } return null }
    readonly property bool ativo: !!janela && !raiz.paisagem      // lado a lado a altura ja e a da tela: nao ha o que encaixar
    readonly property bool emCima: ativo && janela.uid === raiz.a
    readonly property real espaco: emCima ? raiz.corte - 7 : raiz.areaH - raiz.corte - 7
    property real alt: 0             // altura do video de agora (0 = ainda medindo)
    property real piso: 0            // faixa gravada no video: nao tentar menos que isto
    property real quer: 0            // altura que a pessoa escolheu puxando a divisoria (0 = nao mexeu)
    property int dono1: 0            // de quem e essa escolha
    property real antes: 0           // divisao de antes do video
    property real cand: 0; property int vezes: 0
    readonly property real teto: raiz.areaH - 274
    onAtivoChanged: Qt.callLater(comeca)      // depois que o lado (cima ou baixo) tambem ja estiver certo
    function comeca() { alt = 0; piso = 0; vezes = 0; cand = 0; if (ativo && janela.uid !== dono1) quer = 0
        if (ativo) { dono1 = janela.uid; if (!antes) antes = raiz.corte; vai(raiz.width * 9 / 16) } else if (antes) { if (raiz.dividida && !quer) raiz.corte = antes; antes = 0 } }
    function escolheu() { if (ativo) quer = espaco > alt + 3 ? espaco : 0 }      // soltou o puxador; encostado no minimo volta a acompanhar o video
    onEmCimaChanged: if (ativo && alt) Qt.callLater(() => { if (e.ativo) e.vai(e.alt) })       // inverteu os apps
    function vai(h) { h = Math.round(Math.min(teto, h) / 2) * 2; alt = h; h = Math.max(h, quer); raiz.corte = emCima ? h + 7 : raiz.areaH - h - 7 }
    // limites do puxador
    function prende(y) { var m = raiz.paisagem ? 340 : 260, lo = m, hi = raiz.vao - m; if (ativo && alt) { if (emCima) lo = Math.min(hi, alt + 7); else hi = Math.max(lo, raiz.areaH - alt - 7) } return Math.max(lo, Math.min(hi, y)) }
    Timer { interval: 600; repeat: true; running: e.ativo && !raiz.mexeCorte && !descanso.cobre; onTriggered: { var j = e.janela, h = e.espaco; if (!j || Math.abs(j.miolo.height - h) > 3 || !j.serve()) return
        j.miolo.grabToImage(r => { if (e.janela === j && Math.abs(e.espaco - h) < 1 && !raiz.mexeCorte) e.leu(faixas.mede(r.image, raiz.width, h), h) }, Qt.size(raiz.width / 2, Math.round(h / 2))) } }
    function leu(m, h) {
        if (!m.alt) return
        if (m.justo) { piso = 0; vezes = 0; cand = 0; if (!quer) alt = h; return }
        var a = m.alt; if (a > raiz.width) a = Math.max(h, raiz.areaH / 2)      // video em pe: nao toma o lugar do outro app
        if (m.dupla) piso = a; else if (a > h + 3) piso = 0              // sobrou so dos lados: ja e outro video
        a = Math.max(a, piso)
        // cena escura engana: so vale o que se repetir; crescer e mais rapido que encolher
        if (Math.abs(a - cand) > 6) { cand = a; vezes = 1; return }
        if (++vezes < (a > h ? 2 : 4)) return
        a = Math.min(teto, a); alt = Math.round(a / 2) * 2
        if (Math.abs(Math.max(a, quer) - h) > 3) vai(a) }
}
