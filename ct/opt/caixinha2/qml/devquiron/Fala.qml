import QtQuick
import ".."
import "Textos.js" as T
// um pedido e a resposta dele: a pessoa a direita, o Quiron a esquerda, e embaixo o que ele fez
Column { id: f; property var p: ({}); property bool ultima: false; signal repete(string t); width: parent ? parent.width : 400; spacing: 8
    readonly property bool pronto: p.fase === "pronto"; readonly property bool espera: !pronto && !(p.fase === "falar" && p.resposta); readonly property real larg: Math.min(640, width * .84)
    // tocar no pedido escreve ele de novo no campo
    Rectangle { visible: !!f.p.texto || f.pronto; anchors.right: parent.right; width: Math.min(tp.implicitWidth, tp.width) + 36; height: tp.height + 24; radius: 22; bottomRightRadius: 6; color: me.pressed ? Qt.darker(raiz.realce, 1.12) : raiz.realce
        Txt { id: tp; x: 18; y: 12; width: Math.min(implicitWidth, f.larg - 36); wrapMode: Text.Wrap; color: raiz.sobreRealce; text: f.p.texto || "Áudio" }
        MouseArea { id: me; anchors.fill: parent; enabled: !!f.p.texto; onClicked: f.repete(f.p.texto) } }
    Rectangle { width: f.espera ? 77 : co.width + 36; height: f.espera ? 50 : co.height + 28; radius: 22; bottomLeftRadius: 6; color: Qt.rgba(1, 1, 1, .09); border.width: 1; border.color: Qt.rgba(1, 1, 1, .12)
        Row { visible: f.espera; anchors.centerIn: parent; spacing: 7
            Repeater { model: 3; Rectangle { id: b; required property int index; width: 9; height: 9; radius: 5; color: "white"; opacity: .85
                transform: Translate { id: pulo } SequentialAnimation { running: f.espera && f.visible; loops: Animation.Infinite; onStopped: pulo.y = 0
                    PauseAnimation { duration: b.index * 130 } NumberAnimation { target: pulo; property: "y"; to: -5; duration: 260; easing.type: Easing.OutQuad } NumberAnimation { target: pulo; property: "y"; to: 0; duration: 260; easing.type: Easing.InQuad } PauseAnimation { duration: 520 - b.index * 130 } } } } }
        Column { id: co; visible: !f.espera; x: 18; y: 14; spacing: 10
            Txt { id: tr; width: Math.min(implicitWidth, f.larg - 36); wrapMode: Text.Wrap; tam: 17; text: f.p.resposta || "Sem resposta" }
            Repeater { model: f.p.feito || []
                Item { id: fe; required property var modelData; width: tf.width + 28; height: tf.height + 10
                    Rectangle { width: co.width; height: 1; color: Qt.rgba(1, 1, 1, .1) }
                    Icone { y: 9; text: fe.modelData.ensaio ? "science" : fe.modelData.ok ? "check_circle" : "error"; tam: 20; color: fe.modelData.ensaio ? "white" : fe.modelData.ok ? "#37C978" : "#FF8A82" }
                    Txt { id: tf; x: 28; y: 10; width: Math.min(implicitWidth, f.larg - 64); wrapMode: Text.Wrap; tam: 14; text: T.feito(fe.modelData) } } }
            // "Qual delas?": tocar responde. Passado o prazo da pergunta, vai a frase inteira
            Flow { visible: f.ultima && f.pronto && !!f.p.pergunta && !!(f.p.opcoes || []).length; width: visible ? f.larg - 36 : 0; spacing: 8
                Repeater { model: parent.visible ? f.p.opcoes : []; Ficha { required property var modelData; texto: modelData[0]; onTocou: pq.envia(Date.now() / 1000 < (f.p.ate || 0) ? modelData[0] : modelData[1]) } } } } }
    Txt { visible: f.pronto && !!f.p.via; leftPadding: 6; height: 26; tam: 13; opacity: .75; text: pq.detalhe !== f.p.id ? "Como foi?" : (f.p.via === "regra" ? "Entendeu na hora" : "Precisou pensar") + (f.p.pesquisou ? " e pesquisou na internet" : "") + " · respondeu em " + T.tempo(f.p.tempos)
        MouseArea { anchors.fill: parent; anchors.margins: -8; onClicked: pq.detalhe = pq.detalhe === f.p.id ? -1 : f.p.id } } }
