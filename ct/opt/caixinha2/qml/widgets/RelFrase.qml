import QtQuick
import "Hora.js" as H
Item { id: p; Cartaz {} readonly property real t: Math.min(width / 9.6, height * .22)
    readonly property int h: +H.hora(raiz.agora, w.cfg.h24)
    Column { x: p.width * .05; anchors.verticalCenter: parent.verticalCenter
        WTxt { text: H.num(p.h) + (p.h === 1 ? " hora" : " horas") + (raiz.agora.getMinutes() ? " e" : ""); t: p.t; fontSizeMode: Text.HorizontalFit; minimumPixelSize: 10; font.weight: Font.Light; width: p.width * .92 }
        WTxt { visible: raiz.agora.getMinutes() > 0; text: H.num(raiz.agora.getMinutes(), true); t: p.t * 1.12; fontSizeMode: Text.HorizontalFit; minimumPixelSize: 10; font.weight: Font.Bold; width: p.width * .92; color: w.cfg.cor === "tema" && !w.solta ? w.tx : w.ac }
        WTxt { visible: w.cfg.data; text: raiz.dia; t: Math.min(16, p.t * .5); width: p.width * .92 } } }
