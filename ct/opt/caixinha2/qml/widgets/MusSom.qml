import QtQuick
// volume do player: icone (tocar deixa mudo), fio fino e o numero
Item { id: c; height: 26
    WIcone { text: cx.volume ? "volume_up" : "volume_off"; tam: 20; anchors.verticalCenter: parent.verticalCenter; MouseArea { anchors.fill: parent; anchors.margins: -6; onClicked: acoes.faz("mudo") } }
    WLinha { fina: true; x: 30; width: c.width - 30 - 42; height: 26; valor: cx.volume / 100; onMudou: v => cx.mudaVolume(Math.round(v * 100)) }
    WTxt { t: 12; opacity: .8; anchors.right: parent.right; text: cx.volume + "%"; anchors.verticalCenter: parent.verticalCenter } }
