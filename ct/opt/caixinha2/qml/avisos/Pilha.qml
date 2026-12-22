import QtQuick
import ".."
// avisos na tela: ate 3, os novos embaixo. O descanso cuida dos dele (relogio/AvisosDescanso.qml)
Column { id: p
    property var ids: []
    property var dados: ({})
    x: 14; width: raiz.width - 28; spacing: 10
    // tamanho e lugar: Ajustes > Notificacoes. O grande ocupa a largura toda, entao so vale em cima ou embaixo
    readonly property string tam: aj.v.notif_tam || "m"
    readonly property string lugar: aj.v.notif_lugar || "bd"
    readonly property bool emCima: lugar[0] === "c" || raiz.central || raiz.gaveta || raiz.guardados || raiz.mais || raiz.bandeja || ajustesSolto.aberto      // com um painel aberto embaixo, o aviso sobe para nao tampar
    readonly property real chao: Math.min(raiz.pe - 14, aparece.vista ? aparece.y - 12 : 9999, raiz.kronosY - 14)
    y: emCima ? 14 : chao - height
    Behavior on y { NumberAnimation { duration: 200; easing.type: Easing.OutCubic } }
    move: Transition { NumberAnimation { property: "y"; duration: 200; easing.type: Easing.OutCubic } }
    function poe(id, renova) {
        var a = av.lista.find(x => x.id === id); if (!a) return
        for (var i = 0; i < r.count; i++) { var w = r.itemAt(i); if (w && w.uid === id) { w.item.a = a; w.item.renova(); return } }
        m.append({ uid: id, msg: !!a.cam && naTela(a.cam) }); if (m.count > 3) m.remove(0) }
    // a camera ja aparece em algum lugar (app, janelinha, widget)? Entao basta a mensagem
    function naTela(cam) { return (raiz.vivas[cam] || 0) > 0 }
    function tira(id) { for (var i = 0; i < m.count; i++) if (m.get(i).uid === id) { m.remove(i); return } }
    function responde(id) { poe(id, false); for (var i = 0; i < r.count; i++) if (r.itemAt(i).uid === id) r.itemAt(i).item.responde() }
    function limpa() { m.clear() }
    ListModel { id: m }
    Repeater { id: r; model: m
        Loader { id: ld; required property string uid; required property bool msg; property bool anda: false
            width: item ? item.larg : 0; x: p.lugar[1] === "e" ? 0 : p.lugar[1] === "c" ? (p.width - width) / 2 : p.width - width
            Behavior on width { enabled: ld.anda; NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
            Timer { interval: 250; running: true; onTriggered: ld.anda = true }
            function poe(cam, tam) { setSource(cam ? "CartaoCam.qml" : "Cartao1.qml", Object.assign({ a: av.lista.find(x => x.id === uid) || ({ titulo: "", texto: "", acoes: [], segundos: 1 }), escolhido: tam || Qt.binding(() => ld.msg ? "p" : p.tam) }, cam ? {} : { soMsg: ld.msg })) }
            Component.onCompleted: { var x = av.lista.find(x => x.id === uid); poe(!!x && !!x.cam && aj.v.notif_pip && !msg && p.tam !== "p", "") }
            Connections { target: item; function onAcabou() { p.tira(ld.uid) } function onCresceu() { Qt.callLater(ld.poe, true, "m") } } } }
    Connections { target: av
        function onChega(id, renova) { if (descansa.aberto) return; if (pip.aberta && id === "cam:" + pip.cam) { var v = av.lista.find(x => x.id === id); return pip.diz(v ? v.titulo.split(" · ")[0] + " agora" : "Movimento", v ? v.icone : "") } p.poe(id, renova) }
        function onAtualizou(id) { var a = av.lista.find(x => x.id === id); for (var i = 0; a && i < r.count; i++) { var w = r.itemAt(i); if (w && w.uid === id && w.item) w.item.a = a } }
        function onSome(id) { p.tira(id) } }
}
