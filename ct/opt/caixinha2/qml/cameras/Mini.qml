import QtQuick
import ".."
import "../avisos" as V
// miniatura de um evento
V.Capao { property var e: ({}); cantos: 10; url: e.id ? gr.url("/api/events/" + e.id + "/thumbnail.jpg") : "" }
