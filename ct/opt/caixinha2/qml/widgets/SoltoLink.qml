import QtQuick
import ".."
SoltoBase { id: s; nome: w.cfg.nome
    readonly property var cores: ["#C2571A", "#4A56C4", "#0B7FAE", "#56707A", "#C4302B", "#1F8A5F", "#8A3AA8"]
    readonly property bool letra: w.cfg.glifo === "public"
    Rectangle { anchors.fill: parent; radius: width * .27; color: s.cores[Array.from(w.cfg.nome || "a").reduce((n, c) => n + c.charCodeAt(0), 0) % s.cores.length]
        Txt { visible: s.letra; anchors.centerIn: parent; text: (w.cfg.nome || "?")[0].toUpperCase(); tam: s.bola * .46; font.weight: Font.Bold }
        Icone { visible: !s.letra; anchors.centerIn: parent; text: w.cfg.glifo; tam: s.bola * .5 } }
    onTocou: wd.abreLink(w.cfg.url) }
