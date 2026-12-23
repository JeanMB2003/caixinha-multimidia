import QtQuick
import ".."
// a barra de pesquisa: escrever, falar e limpar. O microfone so abre ao tocar nele
Item { id: b; property alias texto: cp.texto; property string dica; property bool sempreX: false; property alias campo: cp; property Component marca: null
    readonly property bool ativo: cp.ativo; readonly property bool ouvindo: pq.voz !== "" && minha; property bool minha: false
    signal pronto(string s); signal escreveu(string s); signal limpou()
    height: 68
    Campo { id: cp; anchors.fill: parent; radius: height / 2; color: Qt.rgba(1, 1, 1, .12); recuo: b.marca ? 66 : 56; fim: bt.width + 18; tamLetra: 18
        dica: b.ouvindo ? (pq.voz === "ouvindo" ? "Pode falar…" : "Só um instante…") : b.dica; onPronto: s => { if (s.trim()) b.pronto(s.trim()) } onEscreveu: s => b.escreveu(s) }
    Loader { x: 14; width: 44; height: 44; anchors.verticalCenter: parent.verticalCenter; sourceComponent: b.marca || lupa; Component { id: lupa; Icone { text: "search"; tam: 26; opacity: .85; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter } } }
    Row { id: bt; anchors.right: parent.right; anchors.rightMargin: 9; anchors.verticalCenter: parent.verticalCenter; spacing: 8
        Item { width: 50; height: 50; visible: !cp.texto || b.ouvindo
            Rectangle { anchors.centerIn: parent; width: 50 + 26 * pq.nivel; height: width; radius: width / 2; color: Qt.alpha(raiz.realce, .35); visible: b.ouvindo; Behavior on width { NumberAnimation { duration: 110 } } }
            Redondo { tam: 50; icone: b.ouvindo && pq.voz === "pensando" ? "more_horiz" : "mic"; destaque: b.ouvindo; onTocou: b.fala() } }
        Redondo { visible: !!cp.texto || b.sempreX; tam: 50; icone: "close"; onTocou: { b.para(); cp.texto = ""; b.limpou() } } }
    function fala() { b.minha = true; if (!pq.voz) { cp.texto = ""; cp.larga() } pq.fala() }
    function para() { if (minha && pq.voz) pq.cala(); minha = false }
    Connections { target: pq; enabled: b.minha; function onEscreveu(t) { cp.texto = t; b.minha = false; b.pronto(t) } }
    onVisibleChanged: if (!visible) para() }
