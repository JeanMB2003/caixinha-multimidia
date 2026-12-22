import QtQuick
// borda de "tem alguem aqui", com o canto redondo de quem ela contorna
Rectangle { property real raio: 20; anchors.fill: parent; radius: Math.min(raio, height / 2); color: "transparent"; border.width: 4; border.color: w.ac }
