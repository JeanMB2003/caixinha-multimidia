.pragma library
// icone e cor de cada tipo de arquivo (arquivos/disco.py)
var T = { pasta: ["folder", "#E0A526"], img: ["image", "#E2557A"], vid: ["movie", "#8A5AF0"], mus: ["music_note", "#E8622C"], doc: ["description", "#3C8DE0"], zip: ["folder_zip", "#8C7355"], app: ["install_desktop", "#0E8F7E"], arq: ["insert_drive_file", "#6B7391"],
    sis: ["apps", "#16A37A"], lixo: ["delete", "#6B6485"], outro: ["more_horiz", "#7D86A8"] }
function de(t) { return T[t] || T.arq }
function tempo(s) { s = Math.max(0, Math.floor(s || 0)); var h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60, q = ("0" + s % 60).slice(-2); return h ? h + ":" + ("0" + m).slice(-2) + ":" + q : m + ":" + q }
