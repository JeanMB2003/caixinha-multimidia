.pragma library
// O movimento de cada papel do sistema: tipo (0 cores, 1 bolhas, 2 seda) e, nas bolhas, centro e raios (a da frente primeiro).
var JEITO = { azul: { t: 0 }, Misty: { t: 0 }, Hazy: { t: 2 }, Berry: { t: 2 }, Mystery: { t: 2 }, Peachy: { t: 2 }, Shimmery: { t: 2 }, Stormy: { t: 2 }, Swirly: { t: 2 },
    Bubbly: { t: 1, b: [[.27, .99, .60, .58], [.70, .0, .60, .48]] }, Dreamy: { t: 1, b: [[.83, 1.05, .74, .70], [.05, .62, .47, .57]] },
    Fizzy: { t: 1, b: [[.33, .85, .47, .48], [.75, .70, .50, .55]] }, Spacey: { t: 1, b: [[.665, .495, .455, .455]] } }
function de(p) { return JEITO[p] || null }      // foto da pessoa nao se mexe: entortaria rostos e paredes
