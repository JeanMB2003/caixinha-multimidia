import QtQuick
import ".."
import "../pecas"
import "../arquivos/Tipos.js" as T
// a musica de agora, grande
Rectangle { id: t; property bool aberta: false; color: raiz.painel; visible: y < height; y: aberta ? 0 : height; Behavior on y { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } } signal pasta(string p)
    readonly property var f: ms.faixa; readonly property real lado: Math.min(width - 100, 440, height - 420)
    Fundo { anchors.fill: parent; liso: true } MouseArea { anchors.fill: parent; onWheel: {} }
    Redondo { x: 20; y: 20; icone: "keyboard_arrow_down"; tam: 48; onTocou: t.aberta = false } Txt { y: 34; anchors.horizontalCenter: parent.horizontalCenter; width: parent.width - 260; horizontalAlignment: Text.AlignHCenter; tam: 15; opacity: .8; text: t.f.np ? "Tocando de " + t.f.np : "" }
    BotaoTexto { id: bs; anchors.right: parent.right; anchors.rightMargin: 20; y: 20; icone: "timer"; destaque: ms.falta > 0; texto: ms.falta > 0 ? T.tempo(ms.falta) : ""; onTocou: { var q = bs.mapToItem(raiz, 0, 0); menuApp.abreCom([[15, "15 minutos"], [30, "30 minutos"], [60, "1 hora"], [0, "Não desligar"]].map(o => [o[0] ? "timer" : "timer_off", o[1], () => ms.dorme(o[0])]), q.x + 20, q.y, q.y + 48) } }
    Column { width: Math.min(560, t.width - 60); anchors.horizontalCenter: parent.horizontalCenter; y: Math.max(84, (t.height - height) / 2); spacing: 8
        Capa { visible: t.lado > 90; width: Math.max(90, t.lado); height: width; raio: 34; url: t.f.capa || ""; anchors.horizontalCenter: parent.horizontalCenter } Item { width: 1; height: 10 }
        Txt { width: parent.width; text: t.f.t || ""; tam: 28; font.weight: Font.DemiBold } Txt { width: parent.width; tam: 17; opacity: .75; text: (t.f.a || "Artista desconhecido") + (t.f.al ? " · " + t.f.al : "") }
        Deslizante { id: d; width: parent.width; property real alvo: -1; valor: alvo >= 0 ? alvo : ms.dur > 0 ? Math.min(1, ms.pos / ms.dur) : 0; onMudou: x => alvo = x; onMexendoChanged: if (!mexendo && alvo >= 0) { ms.vaiPara(alvo * ms.dur); alvo = -1 } }
        Item { width: parent.width; height: 18; Txt { tam: 14; opacity: .7; text: T.tempo(d.valor * ms.dur) } Txt { tam: 14; opacity: .7; anchors.right: parent.right; text: T.tempo(ms.dur) } }
        Item { width: parent.width; height: 100; Row { anchors.centerIn: parent; spacing: Math.min(26, (parent.width - 320) / 4)
            Redondo { icone: "shuffle"; destaque: ms.ale; tam: 56; anchors.verticalCenter: parent.verticalCenter; onTocou: ms.aleatorio() } Redondo { icone: "skip_previous"; tam: 60; anchors.verticalCenter: parent.verticalCenter; onTocou: ms.faz("ant") } Redondo { icone: ms.toca ? "pause" : "play_arrow"; destaque: true; tam: 86; onTocou: ms.faz("alterna") }
            Redondo { icone: "skip_next"; tam: 60; anchors.verticalCenter: parent.verticalCenter; onTocou: ms.faz("prox") } Redondo { icone: ms.rep === 2 ? "repeat_one" : "repeat"; destaque: ms.rep > 0; tam: 56; anchors.verticalCenter: parent.verticalCenter; onTocou: ms.repete() } } }
        Row { spacing: 10; BotaoTexto { height: 44; icone: "speaker"; texto: "Saída de som"; onTocou: { raiz.central = true; centralItem.vai("som") } } BotaoTexto { height: 44; icone: "folder_open"; texto: "Ver na pasta"; onTocou: { arq.vai(t.f.pasta); raiz.mostra("arquivos", "cheia") } } } } }
