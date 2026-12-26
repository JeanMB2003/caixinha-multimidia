import QtQuick
// pontinho embaixo do app: aberto (branco) ou na tela agora (comprido, na cor do tema)
Rectangle {
    property string ident
    property bool vivo: { raiz.versao; return raiz.aberto(ident) && !raiz.noOutro(ident) }
    property bool naTela: { raiz.versao; return raiz.visivel(ident) && !raiz.noOutro(ident) }
    anchors.horizontalCenter: parent.horizontalCenter; y: 55; height: 4; radius: 2
    color: naTela ? raiz.realce : "white"; opacity: vivo ? 1 : 0
    width: naTela ? 20 : 6; Behavior on width { NumberAnimation { duration: 180 } }
}
