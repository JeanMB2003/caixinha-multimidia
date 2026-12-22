import QtQuick
// painel aprovado em 18-20/12: faixa embaixo, luz que corre, palavra falada em destaque, X na borda
Item {
    id: k
    property var v: cx.voz
    property real fechada: 0
    property bool aberto: v.estado !== "parado" && !(fechada && (v.estado !== "ouvindo" || v.em < fechada + 1.5))
    property string mostra: "ouvindo"
    onVChanged: if (v.estado !== "parado") { mostra = v.estado; if (fechada && v.estado === "ouvindo" && v.em >= fechada + 1.5) fechada = 0 } else fechada = 0
    property bool erro: mostra === "erro"
    property string titulo: erro ? (v.fala ? "Algo deu errado" : "Não entendi") : ({ ouvindo: "Ouvindo", pensando: "Só um instante", respondendo: "Quíron" })[mostra] || ""
    property var pal: (v.resposta || "").split(" ")
    function esc(s) { return s.replace(/&/g, "&amp;").replace(/</g, "&lt;") }
    property string texto: erro ? (v.fala ? "Tente de novo daqui a pouco." : "Chame de novo e fale mais perto.") : mostra === "respondendo" ? (v.i < 0 ? esc(v.resposta || "") : "<font color='" + c("kDita") + "'>" + esc(pal.slice(0, v.i).join(" ")) + "</font> <b><font color='#fff'>" + esc(pal[v.i] || "") + "</font></b> " + esc(pal.slice(v.i + 1).join(" "))) : esc(v.fala || "")
    function c(n) { return cx.cores[n] || "#4A1030" }
    height: 30 + tt.height + (tx.text ? 8 + Math.min(tx.height, 176) : 0) + 32 + 20
    Behavior on height { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
    y: aberto ? parent.height - height : parent.height + 50
    Behavior on y { NumberAnimation { duration: 360; easing.type: Easing.OutCubic } }
    visible: y < parent.height + 45
    opacity: descansa.escuro ? .5 : 1; Behavior on opacity { NumberAnimation { duration: 400 } }
    Rectangle { anchors.fill: parent; color: k.c("kFundo") }
    MouseArea { anchors.fill: parent }
    Txt { id: tt; x: 44; y: 30; text: k.titulo; tam: 22; color: k.c("kRotulo") }
    Item { x: 44; y: 38 + tt.height; width: k.width - 88; height: 176; clip: true
        Text { id: tx; width: parent.width; wrapMode: Text.WordWrap; textFormat: Text.StyledText; text: k.texto; color: k.mostra === "respondendo" && k.v.i >= 0 ? k.c("kRotulo") : k.c("kLuz"); font.family: "Noto Sans"; font.pixelSize: 32
            y: height <= 176 ? 0 : -Math.min(height - 176, Math.max(0, (k.v.i / Math.max(1, k.pal.length)) * height - 44)); Behavior on y { NumberAnimation { duration: 300 } } } }
    Rectangle { width: parent.width; height: 20; anchors.bottom: parent.bottom; color: k.erro ? "#BA7517" : k.c("kFaixa")
        Rectangle { id: luz; visible: !k.erro; height: 20; radius: 10; color: k.c("kLuz"); property real f: 0; NumberAnimation on f { running: k.visible; from: 0; to: 6283.185; duration: 6283185 }
            property real larg: k.mostra === "ouvindo" ? .30 + .16 * Math.sin(f * 2.9) : k.mostra === "pensando" ? .22 : .58 + .2 * Math.sin(f * 6.3) * (.7 + .3 * Math.sin(f * 2.1))
            width: k.width * larg; x: k.width / 2 - width / 2 + (k.mostra === "pensando" ? k.width * .36 * Math.sin(f * 3.6) : 0) } }
    Rectangle { width: 72; height: 72; radius: 36; x: k.width - 96; y: -36; color: k.c("kFundo"); border.width: 2; border.color: Qt.alpha(k.c("kRotulo"), .55)
        Icone { text: "close"; tam: 34; color: k.c("kLuz"); anchors.centerIn: parent }
        MouseArea { anchors.fill: parent; anchors.margins: -8; onClicked: { k.fechada = Date.now() / 1000; cx.calaKronos() } } }
}
