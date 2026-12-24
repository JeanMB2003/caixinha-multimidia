import QtQuick
import ".."
import "Palavras.js" as W
// cartao do assistente: a palavra em destaque e "Testar agora", que so diz se ela foi ouvida (nao faz pedido nenhum)
Rectangle { id: tp; property string fase: ""       // "", ouve, ouviu, nada, mudo
    readonly property string p1: hv.v.palavra1 ? hv.v.palavra1.v : ""; readonly property string p2: hv.v.palavra2 ? hv.v.palavra2.v : "no_wake_word"; readonly property bool tem: !!p1 && p1 !== "no_wake_word"
    width: parent ? parent.width : 400; height: a.solto ? 226 : 292; radius: 22; color: Qt.rgba(1, 1, 1, .08)
    function comeca() { if (!som.kronos) { fase = "mudo"; return } fase = "ouve"; prazo.restart() }
    Timer { id: prazo; interval: 10000; onTriggered: if (tp.fase === "ouve") tp.fase = "nada" }
    Timer { id: cala; interval: 250; onTriggered: cx.calaKronos() }
    Connections { target: cx; function onVozMudou() { if (tp.fase === "ouve" && cx.voz.estado === "ouvindo") { prazo.stop(); tp.fase = "ouviu"; cala.restart() } } }
    onP1Changed: { prazo.stop(); fase = "" }
    Column { anchors.centerIn: parent; width: parent.width - 32; spacing: 6
        Rectangle { width: a.solto ? 56 : 84; height: width; radius: width / 2; anchors.horizontalCenter: parent.horizontalCenter; color: tp.tem ? raiz.realce : Qt.rgba(1, 1, 1, .14); Icone { anchors.centerIn: parent; tam: a.solto ? 28 : 42; text: tp.fase === "ouviu" ? "check" : tp.tem ? "mic" : "mic_off"; color: tp.tem ? raiz.sobreRealce : "white" } }
        Item { width: 1; height: a.solto ? 0 : 6 }
        Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: !tp.p1 ? "Sem resposta" : tp.tem ? W.nome(tp.p1) : "Sem palavra"; tam: a.solto ? 24 : 30; font.weight: Font.DemiBold; maximumLineCount: 1; elide: Text.ElideRight }
        Txt { width: parent.width; height: 40; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; maximumLineCount: 2; tam: 15; opacity: .8
            text: !tp.p1 ? "O programa de voz não respondeu" : !tp.tem ? "Ele não acorda pelo nome" : tp.fase === "ouve" ? "Fale agora…" : tp.fase === "ouviu" ? "Ouvi você!" : tp.fase === "nada" ? "Não ouvi. Fale mais perto ou escolha Fácil aqui embaixo" : tp.fase === "mudo" ? "Ele não está escutando agora. Ligue em Quíron e voz"
                : tp.p2 !== "no_wake_word" ? "Também atende por " + W.nome(tp.p2) : "É assim que você chama" }
        BotaoTexto { visible: tp.tem; anchors.horizontalCenter: parent.horizontalCenter; destaque: tp.fase !== "ouve"; icone: "hearing"; texto: tp.fase === "ouve" ? "Ouvindo…" : tp.fase ? "Testar de novo" : "Testar agora"; onTocou: if (tp.fase !== "ouve") tp.comeca() } } }
