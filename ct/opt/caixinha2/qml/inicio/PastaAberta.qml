import QtQuick
import ".."
// pasta da tela inicial aberta. Tocar abre o app; segurar (ou botao direito) da o menu; arrastar para fora tira dela
Item { id: f; anchors.fill: parent
    property string uid
    property bool aberta: false
    property bool puxando: false          // um app saiu daqui e esta no dedo: some, mas continua recebendo o dedo
    property var apps: []
    property string nome
    visible: opacity > 0 || puxando; opacity: aberta && !puxando ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 160 } }
    readonly property int cols: Math.max(2, Math.min(4, Math.ceil(Math.sqrt(apps.length))))
    function abre(u) { var o = ini.pega(u); if (!o) return; uid = u; le(); aberta = true }
    function le() { var o = ini.pega(uid); if (!o || o.tipo !== "pasta") { aberta = false; return } var c = JSON.parse(o.cfgt); apps = c.apps || []; nome = c.nome || "" }
    function fecha() { if (cn.ativo) cn.larga(); aberta = false }
    function guardaNome() { nome = cn.texto; ini.mudaCfg(uid, "nome", cn.texto.trim()) }
    Rectangle { anchors.fill: parent; color: "black"; opacity: .45 } MouseArea { anchors.fill: parent; enabled: f.aberta && !f.puxando; acceptedButtons: Qt.AllButtons; onClicked: f.fecha(); onWheel: {} }
    Rectangle { id: cx1; width: f.cols * 140 + 32; height: Math.min(4, Math.ceil(f.apps.length / f.cols)) * 134 + 96; radius: 32; color: Qt.alpha(raiz.painel, .97); border.width: 1; border.color: Qt.rgba(1, 1, 1, .12)
        anchors.horizontalCenter: parent.horizontalCenter; y: Math.max(20, ((raiz.teclado ? raiz.pe : f.height) - height) / 2); scale: f.aberta ? 1 : .9; Behavior on scale { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } } Behavior on y { NumberAnimation { duration: 200; easing.type: Easing.OutCubic } }
        MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons }
        Campo { id: cn; x: 20; y: 16; width: parent.width - 40; icone: "edit"; dica: "Nome da pasta"; maximo: 24; onEscreveu: f.guardaNome(); Binding on texto { when: !cn.ativo; value: f.nome; restoreMode: Binding.RestoreNone } }
        Flickable { x: 16; y: 80; width: f.cols * 140; height: parent.height - 92; clip: true; contentHeight: gr.height; boundsBehavior: Flickable.StopAtBounds; interactive: contentHeight > height + 1
            Grid { id: gr; columns: f.cols; Repeater { model: f.apps; Item { id: a; required property string modelData; readonly property var q: raiz.app(modelData); width: 140; height: 134; opacity: q ? 1 : .5
                Bolinha { id: bo; ident: a.modelData; tam: 84; x: 28; y: 8; scale: am.pressed ? .92 : am.sob ? 1.07 : 1; Behavior on scale { NumberAnimation { duration: 120 } } }
                Txt { x: 4; y: 98; width: 132; horizontalAlignment: Text.AlignHCenter; text: a.q ? a.q.nome : "Removido"; tam: 14; font.weight: Font.DemiBold }
                MouseArea { id: am; anchors.fill: parent; acceptedButtons: Qt.LeftButton | Qt.RightButton; pressAndHoldInterval: 450; preventStealing: segurou || f.puxando; property bool sob: false; property bool segurou: false; property bool rato: false; property point p0
                    function menu() { var p = bo.mapToItem(raiz, 0, 0), l = a.q ? menuApp.monta(a.modelData, "inicio") : []; l.push(null, ["drive_file_move_rtl", "Tirar da pasta", () => ini.tiraDaPasta(f.uid, a.modelData)]); menuApp.abreCom(l, p.x + 42, p.y, p.y + 84, a.modelData) }
                    onPressed: e => { segurou = false; rato = e.source === Qt.MouseEventNotSynthesized; p0 = mapToItem(raiz, e.x, e.y); if (e.button === Qt.RightButton) menu() }
                    onPressAndHold: e => { if (e.button === Qt.LeftButton) segurou = true }
                    onPositionChanged: e => { var p = mapToItem(raiz, e.x, e.y), d = Math.hypot(p.x - p0.x, p.y - p0.y)
                        if (f.puxando) return mao.leva(p.x, p.y)
                        if ((segurou || rato) && d > 14 && (pressedButtons & Qt.LeftButton)) f.puxa(a.modelData, p) }
                    onReleased: { if (f.puxando) return f.larga(true); if (segurou && !rato) menu() }
                    onCanceled: if (f.puxando) f.larga(false)
                    onClicked: e => { if (e.button !== Qt.LeftButton || (segurou && !rato)) return; if (!a.q) return cx.aviso("Esse app não está mais instalado"); abertura.nasce(a.modelData, bo, "inicio"); f.fecha(); raiz.abre(a.modelData, "cheia", 0, 0) } } } } } } }
    // puxar para fora: o app ganha um lugar na tela e vai para o dedo; a pasta so e relida quando soltar (a lista daqui segura o dedo)
    property string saindo
    function puxa(id, p) { if (cn.ativo) cn.larga(); saindo = id; puxando = true; mao.pegaNovo(id, p.x, p.y) }
    function larga(vale) { var s = saindo, u = uid; if (vale) mao.solta(); else mao.desiste(); puxando = false; aberta = false; saindo = ""
        if (ini.novoDaPasta) { ini.novoDaPasta = ""; ini.saiuDaPasta(u, s) } }
}
