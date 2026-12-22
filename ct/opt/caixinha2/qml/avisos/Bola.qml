import QtQuick
import ".."
// de quem e o aviso: foto que veio nele, icone do app ou do assunto
Item { id: b; property var a; property real tam: 46; width: tam; height: tam
    readonly property bool foto: !!a.img && a.grupo !== "cam"
    Bolinha { visible: !b.foto && !!b.a.app; ident: b.a.app || ""; tam: b.tam }
    Rectangle { visible: !b.foto && !b.a.app; anchors.fill: parent; radius: width / 2; color: b.a.cor || "#5F6B8A"; Icone { anchors.centerIn: parent; text: b.a.icone || "notifications"; tam: b.tam * .54 } }
    Loader { active: b.foto; anchors.fill: parent; sourceComponent: Capao { url: b.a.img } }
}
