import QtQuick
import ".."
// quanto da memoria esta usado e os atalhos de sempre
Item { id: p; Cartaz {}
    readonly property var d: gd.w.discos[0] || ({ parte: 0, txt: "" }); readonly property bool baixo: height < 170
    function vai(l) { if (l === "lixeira") return raiz.mostra(l, "cheia"); arq.vai(l); raiz.mostra("arquivos", "cheia") }
    Item { x: 18; y: 14; width: p.width - 36; height: 52; WIcone { id: ic; text: "folder"; tam: 26; color: w.ac; y: 2 } WTxt { x: 36; text: "Arquivos"; t: 16; font.weight: Font.DemiBold; y: 2 } WTxt { anchors.right: parent.right; y: 4; text: Math.round(p.d.parte * 100) + "% usado"; t: 14; opacity: .8 }
        Rectangle { y: 38; width: parent.width; height: 8; radius: 4; color: w.risco; Rectangle { width: parent.width * p.d.parte; height: 8; radius: 4; color: p.d.parte > .9 ? "#FF6B5E" : w.ac } } MouseArea { anchors.fill: parent; enabled: !w.amostra; onClicked: p.vai("inicio") } }
    Grid { id: g; x: 12; y: 74; width: p.width - 24; columns: p.baixo || p.width > 430 ? (p.width > 430 ? 6 : 4) : 3; readonly property real alt: Math.min(92, (p.height - 84) / Math.ceil(Math.min(rp.count, 6) / columns))
        Repeater { id: rp; model: [["image", "#E2557A", "Imagens", "imagens"], ["movie", "#8A5AF0", "Vídeos", "videos"], ["music_note", "#E8622C", "Músicas", "musicas"], ["download", "#16A37A", "Downloads", "baixados"], ["description", "#3C8DE0", "Documentos", "documentos"], ["delete", "#6B6485", "Lixeira", "lixeira"]].filter((x, i) => g.columns !== 4 || [0, 1, 3, 5].indexOf(i) >= 0)
            Item { id: q; required property var modelData; width: g.width / g.columns; height: g.alt; Rectangle { width: Math.min(46, q.height - 24); height: width; radius: width / 2; color: q.modelData[1]; anchors.horizontalCenter: parent.horizontalCenter; scale: mq.pressed ? .92 : 1; Icone { anchors.centerIn: parent; text: q.modelData[0]; tam: parent.width * .52 }
                    Rectangle { visible: q.modelData[3] === "lixeira" && arq.lixo > 0; x: parent.width - 14; y: -4; width: Math.max(20, tl.width + 10); height: 20; radius: 10; color: "#FF5A52"; Txt { id: tl; anchors.centerIn: parent; text: arq.lixo; tam: 12; font.weight: Font.Bold } } }
                WTxt { y: Math.min(46, q.height - 24) + 4; width: parent.width; horizontalAlignment: Text.AlignHCenter; t: 12; text: q.modelData[2] } MouseArea { id: mq; anchors.fill: parent; enabled: !w.amostra; onClicked: p.vai(q.modelData[3]) } } } } }
