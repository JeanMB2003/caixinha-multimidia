import QtQuick
import ".."
// aviso curto numa faixa ambar, igual ao do app do Windows (.avisoc). Abre e fecha macio, e guarda a frase ate sumir
Item { id: f; property string texto; property string mostra; onTextoChanged: if (texto) mostra = texto
    width: parent ? parent.width : 400; height: texto ? t.implicitHeight + 22 : 0; visible: height > 0; opacity: texto ? 1 : 0; clip: true
    Behavior on height { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } } Behavior on opacity { NumberAnimation { duration: 150 } }
    Rectangle { width: parent.width; height: t.implicitHeight + 22; radius: 16; color: Qt.rgba(1, .77, .42, .18)
        Txt { id: t; x: 14; y: 11; width: parent.width - 28; wrapMode: Text.Wrap; maximumLineCount: 3; tam: 15; text: f.mostra } } }
