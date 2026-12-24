import QtQuick
import "../casa" as Casa
// a camera ao vivo dentro da pagina. So existe quando a caixinha ja mostra esta camera
Item { id: i; property var a: ({}); readonly property string cam: dv.camDe(a); visible: !!cam; width: parent ? parent.width : 400; height: cam ? Math.round(width * 9 / 16) : 0
    Loader { anchors.fill: parent; active: !!i.cam; sourceComponent: Casa.CamVivo { cam: i.cam } } }
