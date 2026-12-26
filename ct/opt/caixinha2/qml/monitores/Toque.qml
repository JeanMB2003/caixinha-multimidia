import QtQuick
import ".."
// Conferir o toque, em cada tela (ajustes/toque.py manda). O botao Sair fica sempre na Caixinha: o outro monitor pode nao ter toque
Rectangle { id: t; color: "#F2101318"; property int tela: 0; property string nome
    readonly property var c: mon.toque
    readonly property bool minha: c.fase !== "fim" && c.vez === tela
    readonly property bool cantos: minha && c.fase === "cantos"
    readonly property var como: ({ ok: "Toque certo", torto: "O toque cai fora do lugar", sem: "Sem toque" })
    MouseArea { anchors.fill: parent; hoverEnabled: true; onWheel: {} }
    MultiPointTouchArea { anchors.fill: parent; mouseEnabled: false; onPressed: l => mon.tocou(t.tela, l[0].x, l[0].y, t.width, t.height) }
    Column { anchors.centerIn: parent; width: Math.min(parent.width - 60, 560); spacing: 14
        Icone { width: parent.width; text: t.c.fase === "fim" ? "check_circle" : "touch_app"; tam: 72; color: raiz.realce; opacity: t.minha || t.c.fase === "fim" ? 1 : .4 }
        Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; tam: 30; font.weight: Font.DemiBold; wrapMode: Text.Wrap
            text: t.c.fase === "fim" ? (t.como[t.c.r[t.tela]] || "") : !t.minha ? "Espere" : t.cantos ? "Toque no círculo" : "Toque aqui" }
        Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; tam: 17; opacity: .8; wrapMode: Text.Wrap; maximumLineCount: 4
            text: t.c.fase === "fim" ? t.nome + (t.c.r[t.tela] === "sem" ? ": ninguém tocou nesta tela. Nada mudou." : t.c.r[t.tela] === "torto" ? ": nada mudou. Confira a orientação da tela." : "")
                : !t.minha ? (t.c.outra ? "Esse toque saiu nesta tela, e não na certa." : "Agora é a vez de outra tela.")
                : t.cantos && t.c.ponto.length ? "O ponto branco mostra onde o toque caiu. " + t.c.falta + " s" : (t.cantos ? "Canto " + (t.c.canto + 1) + " de 4. " : "Se esta tela não tem toque, é só esperar. ") + t.c.falta + " s" }
        BotaoTexto { visible: t.tela === 0; anchors.horizontalCenter: parent.horizontalCenter; texto: t.c.fase === "fim" ? "Pronto" : "Sair"; destaque: t.c.fase === "fim"; onTocou: mon.toqueSai() } }
    Rectangle { visible: t.cantos; width: 90; height: 90; radius: 45; color: "transparent"; border.width: 5; border.color: raiz.realce
        x: (t.c.canto === 0 || t.c.canto === 3 ? t.c.margem : t.width - (t.c.margem || 0)) - 45; y: ((t.c.canto || 0) < 2 ? t.c.margem : t.height - (t.c.margem || 0)) - 45
        Rectangle { anchors.centerIn: parent; width: 14; height: 14; radius: 7; color: raiz.realce } }
    Rectangle { visible: t.minha && t.c.ponto.length > 0; width: 26; height: 26; radius: 13; color: "white"; x: visible ? t.c.ponto[0] - 13 : 0; y: visible ? t.c.ponto[1] - 13 : 0 } }
