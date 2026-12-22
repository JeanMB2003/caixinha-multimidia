import QtQuick
import ".."
Txt { property real t: 16; tam: t * w.et; color: w.tx; renderType: w.tipo === "relogio" ? Text.CurveRendering : Text.QtRendering }
