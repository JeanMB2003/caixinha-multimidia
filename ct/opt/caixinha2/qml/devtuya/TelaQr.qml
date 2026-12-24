import QtQuick
import ".."
Tela { id: t; readonly property bool busca: dv.fase === "busca"; titulo: "Escaneie com o celular"; sub: dv.tr.ref ? "No lugar de: " + (dv.alvo.nome || "") : "Passo 2 de 4"
    Passos { feito: dv.tr.ref ? 1 : 2 }
    Rectangle { width: parent.width; height: c.height + 68; radius: 22; color: Qt.rgba(1, 1, 1, .08)
        Column { id: c; y: 34; width: parent.width; spacing: 10
            Rectangle { anchors.horizontalCenter: parent.horizontalCenter; width: Math.min(320, c.width - 40); height: width; radius: 22; color: "white"
                Canvas { id: cv; anchors.fill: parent; anchors.margins: 22; visible: dv.fase === "qr"; property var m: dt.qr; onMChanged: requestPaint(); onVisibleChanged: requestPaint(); onWidthChanged: requestPaint()
                    onPaint: { const g = getContext("2d"), n = m.length; g.fillStyle = "white"; g.fillRect(0, 0, width, height); if (!n) return; const l = Math.floor(width / n), f = (width - l * n) / 2; g.fillStyle = "#121214"
                        for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (m[y][x] === "1") g.fillRect(f + x * l, f + y * l, l, l) } }
                Txt { visible: !cv.visible; anchors.centerIn: parent; color: "#121214"; text: t.busca ? "Escaneado" : "Preparando o QR…" } }
            Txt { width: parent.width; topPadding: 14; horizontalAlignment: Text.AlignHCenter; tam: 21; font.weight: Font.DemiBold; text: t.busca ? "Buscando seus aparelhos…" : "Esperando o celular…" }
            Txt { x: 20; width: parent.width - 40; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; opacity: .85; text: t.busca ? "Pode levar um minuto." : "No app da Tuya, toque no + e em Escanear.\nDepois confirme no celular." } } } }
