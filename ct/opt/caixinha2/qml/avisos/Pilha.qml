import QtQuick
import ".."
// avisos na tela: ate 3, os novos embaixo. O descanso cuida dos dele (relogio/AvisosDescanso.qml)
Column { id: p
    property var ids: []
    property var dados: ({})
    readonly property int quantos: m.count
    // ha uma pilha em cada monitor (esta tambem mora em monitores/Area.qml). Qual delas mostra: Ajustes > Avisos. Com um monitor so, a da caixinha
    readonly property string escolha: aj.v.notif_monitor || "prin"
    readonly property bool dois: raiz.mons.length > 1
    readonly property bool ambas: dois && escolha === "2"
    readonly property bool daqui: { if (!dois) return !raiz.segundo; if (ambas) return true; if (escolha === "prin") return mon.temPrincipal ? mon.mesa.principal === raiz.meu.id : !raiz.segundo; if (escolha === "l") return raiz.num === 1; var ha = raiz.mons.some(m => m.n && m.chave === escolha); return ha ? raiz.chave === escolha : !raiz.segundo }
    readonly property bool conta: !ambas || !raiz.segundo      // a telinha acompanha uma vez so
    onDaquiChanged: if (!daqui) limpa()
    x: 14; width: raiz.width - 28; spacing: 10
    // tamanho e lugar: Ajustes > Notificacoes. O grande ocupa a largura toda, entao so vale em cima ou embaixo
    readonly property string tam: aj.v.notif_tam || "m"
    readonly property string lugar: aj.v.notif_lugar || "bd"
    readonly property bool emCima: lugar[0] === "c" || raiz.central || raiz.gaveta || raiz.guardados || raiz.mais || raiz.bandeja || !raiz.segundo && ajustesSolto.aberto      // com um painel aberto embaixo, o aviso sobe para nao tampar
    readonly property real chao: Math.min(raiz.pe - 14, !raiz.segundo && aparece.vista ? aparece.y - 12 : 9999, raiz.segundo ? 9999 : raiz.kronosY - 14, !raiz.segundo && modoMus.quer ? modoMus.chaoAviso : 9999)
    y: emCima ? 14 : chao - height
    Behavior on y { enabled: m.count > 0; NumberAnimation { duration: 340; easing.type: Easing.InOutCubic } }
    move: Transition { NumberAnimation { property: "y"; duration: 260; easing.type: Easing.OutCubic } }
    function poe(id, renova) {
        var a = av.lista.find(x => x.id === id); if (!a) return
        for (var i = 0; i < r.count; i++) { var w = r.itemAt(i); if (w && w.uid === id) { w.item.a = a; w.item.renova(); if (conta) av.dentro(id); return } }
        if (conta) av.dentro(id); m.append({ uid: id, msg: !!a.cam && naTela(a.cam) }); if (m.count > 3) { if (conta) av.fora(m.get(0).uid); m.remove(0) } }
    // a camera ja aparece em algum lugar (app, janelinha, widget)? Entao basta a mensagem
    function naTela(cam) { return (raiz.vivas[cam] || 0) > 0 }
    function tira(id) { for (var i = 0; i < m.count; i++) if (m.get(i).uid === id) { m.remove(i); if (conta) av.fora(id); if (ambas) av.recolhe(id); return } }      // nos dois: fechou em um, fecha no outro
    function responde(id) { poe(id, false); for (var i = 0; i < r.count; i++) if (r.itemAt(i).uid === id) r.itemAt(i).item.responde() }
    function limpa() { for (var i = 0; i < m.count; i++) av.fora(m.get(i).uid); m.clear() }
    // a central ja mostra a lista: as mensagens que estavam na tela se recolhem, em vez de voar por cima dela
    Connections { target: raiz; function onCentralChanged() { if (raiz.central && aj.v.central.avisos !== false) for (var i = 0; i < r.count; i++) { var w = r.itemAt(i); if (w && w.item && !w.item.a.cam && !w.item.respondendo) w.item.sai() } } }
    ListModel { id: m }
    Repeater { id: r; model: m
        Loader { id: ld; required property string uid; required property bool msg; property bool anda: false
            width: item ? item.larg : 0; x: p.lugar[1] === "e" ? 0 : p.lugar[1] === "c" ? (p.width - width) / 2 : p.width - width
            Behavior on width { enabled: ld.anda; NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
            Timer { interval: 250; running: true; onTriggered: ld.anda = true }
            // entra pelo lado dele: da borda da direita, da esquerda, ou de cima/baixo quando fica no meio
            property real ent: 0; NumberAnimation on ent { from: 0; to: 1; duration: 380; easing.type: Easing.OutCubic }
            transform: Translate { x: (1 - ld.ent) * (p.lugar[1] === "e" ? -120 : p.lugar[1] === "c" ? 0 : 120); y: p.lugar[1] === "c" ? (1 - ld.ent) * (p.emCima ? -70 : 70) : 0 }
            function poe(cam, tam) { setSource(cam ? "CartaoCam.qml" : "Cartao1.qml", Object.assign({ a: av.lista.find(x => x.id === uid) || ({ titulo: "", texto: "", acoes: [], segundos: 1 }), escolhido: tam || Qt.binding(() => ld.msg ? "p" : p.tam) }, cam ? {} : { soMsg: ld.msg })) }
            Component.onCompleted: { var x = av.lista.find(x => x.id === uid); poe(!!x && !!x.cam && aj.v.notif_pip && !msg && p.tam !== "p", "") }
            Connections { target: item; function onAcabou() { p.tira(ld.uid) } function onCresceu() { Qt.callLater(ld.poe, true, "m") } } } }
    Connections { target: av
        function onChega(id, renova) { if (descansa.aberto || !p.daqui) return; if (pip.aberta && id === "cam:" + pip.cam) { var v = av.lista.find(x => x.id === id); return pip.diz(v ? v.titulo.split(" · ")[0] + " agora" : "Movimento", v ? v.icone : "") } p.poe(id, renova) }
        function onAtualizou(id) { var a = av.lista.find(x => x.id === id); for (var i = 0; a && i < r.count; i++) { var w = r.itemAt(i); if (w && w.uid === id && w.item) w.item.a = a } }
        function onRecolhe(id) { for (var i = 0; i < r.count; i++) { var w = r.itemAt(i); if (w && w.uid === id && w.item && !(p.ambas && w.item.parado)) w.item.sai() } }      // o que a pessoa esta usando aqui fica
        function onSome(id) { p.tira(id) } }
}
