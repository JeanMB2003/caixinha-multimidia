import QtQuick
import ".."
import "../pecas"
import "../paginas"
import "../barras"
Column { id: p; spacing: 12
    Rotulo { text: "Cores tiradas do papel" }
    Grid { columns: 4; spacing: 10; width: parent.width; Repeater { id: fm1; readonly property var de: est.misturas; model: de.length; Rectangle { id: q; required property int index; readonly property var modelData: fm1.de[index] || fm1.de[fm1.de.length - 1] || ({}); readonly property bool on: est.escolhida === index; width: (p.width - 30) / 4; height: 84; radius: 18; color: modelData.painel; border.width: on ? 3 : 1; border.color: on ? "white" : Qt.rgba(1, 1, 1, .25)
        Rectangle { x: 12; y: 12; width: parent.width - 24; height: 24; radius: 12; color: q.modelData.realce } Txt { x: 6; width: parent.width - 12; y: 40; height: 40; tam: 12; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; wrapMode: Text.Wrap; maximumLineCount: 2; text: q.modelData.n } MouseArea { anchors.fill: parent; onClicked: est.poeMistura(q.index) } } } }
    Txt { width: parent.width; tam: 13; opacity: .7; wrapMode: Text.Wrap; maximumLineCount: 2; text: "A telinha e o app do Windows acompanham." }
    Caixa { Txt { text: "Letra da tela inicial"; tam: 16; font.weight: Font.DemiBold; height: 38; verticalAlignment: Text.AlignVCenter }
        Fichas { opcoes: [["auto", "Muda com o papel"], ["branca", "Branca"], ["preta", "Preta"]]; valor: est.c.fonte_auto ? "auto" : est.c.fonte_cor; onMudou: v => est.poe("letra", v) }
        Txt { width: parent.width; tam: 13; opacity: .7; bottomPadding: 10; topPadding: 6; wrapMode: Text.Wrap; maximumLineCount: 2; text: "Vale para o relógio e o nome dos apps, sempre na mesma cor." } }
    Rotulo { text: "Papel de parede"; BotaoTexto { height: 40; icone: "add_photo_alternate"; texto: "Sua foto"; onTocou: if (est.link) est.fechaEnvio(); else { est.abreEnvio(); est.procuraFotos() } } }
    Caixa { visible: !!est.link; Item { width: parent.width; height: 226; Rectangle { y: 12; width: 200; height: 200; radius: 16; color: "white"; Canvas { id: qr; anchors.fill: parent; anchors.margins: 14; property var m: est.qr; onMChanged: requestPaint(); onPaint: { var c = getContext("2d"); c.reset(); c.fillStyle = "#000"; var n = m.length, t = width / Math.max(1, n); for (var i = 0; i < n; i++) for (var j = 0; j < n; j++) if (m[i][j] === "1") c.fillRect(j * t, i * t, t + .4, t + .4) } } }
            Column { x: 216; y: 14; width: parent.width - 216; spacing: 8; Txt { width: parent.width; wrapMode: Text.Wrap; elide: Text.ElideNone; text: "Aponte a câmera do celular"; tam: 17; font.weight: Font.DemiBold } Txt { width: parent.width; wrapMode: Text.WrapAnywhere; elide: Text.ElideNone; tam: 13; opacity: .8; text: "Ou abra " + est.link.replace("http://", "") + " no mesmo Wi-Fi. Vale 10 minutos." } } }
        Rotulo { visible: est.fotos.length > 0; text: "Do pendrive ou das pastas" } Grid { visible: est.fotos.length > 0; columns: 4; spacing: 8; bottomPadding: 10; Repeater { model: est.link ? est.fotos.slice(0, 24) : []; Image { required property string modelData; width: (p.width - 52) / 4; height: width; source: "file://" + modelData; fillMode: Image.PreserveAspectCrop; asynchronous: true; sourceSize: Qt.size(200, 200); MouseArea { anchors.fill: parent; onClicked: est.usaFoto(parent.modelData) } } } } }
    Caixa { Lin { icone: "animation"; cor: "#D4477A"; nome: "Papel animado"; sub: (raiz.casa || raiz).vivo || est.c.vivo === false || cx.cores.noturno ? "Na tela inicial, no descanso e atrás dos painéis" : "Vale para os papéis do sistema, não para fotos"; Chave { valor: est.c.vivo !== false; onMudou: v => est.poe("vivo", v) } }
        Fichas { visible: est.c.vivo !== false; opcoes: [[0, "Calmo"], [1, "Normal"], [2, "Vivo"]]; valor: est.c.vivo_vel === undefined ? 1 : est.c.vivo_vel; onMudou: v => est.poe("vivo_vel", v) }
        Item { width: 1; height: est.c.vivo !== false ? 10 : 0 } }
    Papeis { width: parent.width; colunas: a.solto ? 4 : 5 }
    Component.onDestruction: est.fechaEnvio() }
