// Papel de parede vivo no fundo das janelas, fosco como os painéis da caixinha. O movimento é o mesmo texto de qml/vivo/vivo.glsl.
const VIVO_JEITO = { azul: { t: 0 }, Misty: { t: 0 }, Hazy: { t: 2 }, Berry: { t: 2 }, Mystery: { t: 2 }, Peachy: { t: 2 }, Shimmery: { t: 2 }, Stormy: { t: 2 }, Swirly: { t: 2 },
    Bubbly: { t: 1, b: [[.27, .99, .60, .58], [.70, .0, .60, .48]] }, Dreamy: { t: 1, b: [[.83, 1.05, .74, .70], [.05, .62, .47, .57]] },
    Fizzy: { t: 1, b: [[.33, .85, .47, .48], [.75, .70, .50, .55]] }, Spacey: { t: 1, b: [[.665, .495, .455, .455]] } };
const VIVO_GLSL = `// Papel de parede vivo: anima a imagem de verdade, sem trocar o desenho. O mesmo texto serve a caixinha (Qt) e o app do Windows (WebGL).
// Precisa de: vec3 nitida(vec2), vec3 pequena(vec2), t (segundos), tipo (0 cores, 1 bolhas, 2 seda), b1 e b2 (bolhas: centro e raios), forca, vidro (1 = fosco)
vec2 espelha(vec2 p) { return 1. - abs(1. - mod(p, 2.)); }
// media bem lisa da imagem pequena (bicubica em 4 leituras): sem quadradinho nas cores que correm
vec3 lisa(vec2 p) {
  p = espelha(p) * 10. + .5; vec2 i = floor(p), f = fract(p), g = f * f * (3. - 2. * f);
  vec2 w0 = (1. - f) * (1. - f) * (1. - f) / 6., w1 = (4. - 6. * f * f + 3. * f * f * f) / 6., w3 = f * f * f / 6., w2 = 1. - w0 - w1 - w3;
  vec2 s0 = w0 + w1, s1 = w2 + w3, a = (i - 1.5 + w1 / s0) / 10., b = (i + .5 + w3 / s1) / 10.;
  return (pequena(a) * s0.x + pequena(vec2(b.x, a.y)) * s1.x) * s0.y + (pequena(vec2(a.x, b.y)) * s0.x + pequena(b) * s1.x) * s1.y;
}
// pano: ondas que se dobram umas nas outras
vec2 pano(vec2 p, float a) {
  vec2 q = p + a * vec2(sin(p.y * 4.1 + t * .42) + .55 * sin(p.x * 6.3 - t * .31 + 1.7), sin(p.x * 3.7 - t * .36 + .6) + .55 * sin(p.y * 5.9 + t * .27 + 4.1));
  return q + a * .75 * vec2(sin(q.y * 7.3 - t * .53 + 2.2), cos(q.x * 6.7 + t * .47));
}
// bolha: anda inteira, gira e respira; em volta o fundo cede macio. Devolve o deslocamento e quanto e bolha
vec3 bolha(vec2 p, vec4 b, float n) {
  vec2 c = p - b.xy, anda = vec2(sin(t * .31 + n * 2.4) + .35 * sin(t * .73 + n), cos(t * .26 + n * 1.7) + .3 * sin(t * .61 + n * 3.)) * .062 * forca;
  float d = length((c - anda) / b.zw), g = .10 * sin(t * .23 + n * 2.) * forca, s = 1. + .035 * sin(t * .52 + n * 1.3) * forca, an = atan(c.y, c.x);
  float pele = (sin(an * 3. + t * .62 + n) + .5 * sin(an * 2. - t * .41 + n * 2.)) * .008 * forca * exp(-(d - 1.) * (d - 1.) * 14.);
  vec2 r = c - anda; r = mat2(cos(g), sin(g), -sin(g), cos(g)) * r / s + normalize(c + 1e-5) * pele;
  float w = 1. - smoothstep(1.03, 1.75, d);
  return vec3((r - c) * w, w);
}
vec3 vivo(vec2 p, vec2 tela) {
  p = .5 + (p - .5) * .93; vec2 q = p;
  if (tipo < .5) q = pano(p, .05 * forca);
  else if (tipo < 1.5) { vec3 x = bolha(p, b1, 0.), y = b2.z > 0. ? bolha(p, b2, 1.9) : vec3(0.); q = p + x.xy + y.xy * (1. - x.z); }
  else q = pano(p, .034 * forca);
  vec3 base = lisa(q), cor = mix(nitida(espelha(q)), base, vidro);
  // as cores escorrem por dentro do desenho: a diferenca entre a media daqui e a de um lugar que gira devagar
  float gira = t * .19; vec2 leva = vec2(sin(gira + q.y * 3.2) + .5 * sin(t * .33 + q.x * 4.), cos(gira * .83 + q.x * 2.9) + .5 * cos(t * .29 - q.y * 3.6));
  leva *= (tipo < .5 ? .26 : .17) * forca;
  cor += (lisa(q + leva) - base) * (tipo < .5 ? 1. : tipo < 1.5 ? .62 : .75);
  // um fio de luz larga passeia por cima
  float l = .5 + .5 * sin(dot(q, vec2(2.6, 3.8)) + .7 * sin(q.x * 4. + t * .3) - t * .45); cor += (l * l * l - .3) * .055 * forca * (.35 + cor);
  float r = fract(sin(dot(tela, vec2(12.9898, 78.233))) * 43758.5453) - .5;      // disfarca os degraus de cor
  return clamp(cor + r / 160., 0., 1.);
}
`;
const Vivo = { c: null, t: 20, v: 1, s: 1, chave: '', vez: 0 };
function preparaVivo() {
  const c = document.createElement('canvas'); c.id = 'vivo'; c.setAttribute('aria-hidden', 'true'); const x = c.getContext('webgl', { alpha: false, antialias: false, depth: false, powerPreference: 'low-power' }); if (!x) return false;
  const parte = (k, z) => { const q = x.createShader(k); x.shaderSource(q, z); x.compileShader(q); if (!x.getShaderParameter(q, x.COMPILE_STATUS)) throw new Error(x.getShaderInfoLog(q)); return q; }, p = x.createProgram();
  x.attachShader(p, parte(x.VERTEX_SHADER, 'attribute vec2 z; varying vec2 v; void main() { v = vec2(z.x * .5 + .5, .5 - z.y * .5); gl_Position = vec4(z, 0., 1.); }'));
  x.attachShader(p, parte(x.FRAGMENT_SHADER, 'precision highp float; uniform sampler2D mini; uniform float t, tipo, forca, vidro; uniform vec4 b1, b2, cima, baixo; uniform vec2 corte; varying vec2 v;\nvec3 pequena(vec2 p) { return texture2D(mini, p).rgb; }\nvec3 nitida(vec2 p) { return pequena(p); }\n' + VIVO_GLSL + '\nvoid main() { vec4 veu = mix(cima, baixo, v.y); gl_FragColor = vec4(mix(vivo(.5 + (v - .5) * corte, gl_FragCoord.xy), veu.rgb, veu.a), 1.); }'));
  x.bindAttribLocation(p, 0, 'z'); x.linkProgram(p); if (!x.getProgramParameter(p, x.LINK_STATUS)) throw new Error(x.getProgramInfoLog(p)); x.useProgram(p);
  x.bindBuffer(x.ARRAY_BUFFER, x.createBuffer()); x.bufferData(x.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), x.STATIC_DRAW); x.enableVertexAttribArray(0); x.vertexAttribPointer(0, 2, x.FLOAT, false, 0, 0);
  x.bindTexture(x.TEXTURE_2D, x.createTexture()); for (const q of [x.TEXTURE_WRAP_S, x.TEXTURE_WRAP_T]) x.texParameteri(x.TEXTURE_2D, q, x.CLAMP_TO_EDGE); x.texParameteri(x.TEXTURE_2D, x.TEXTURE_MIN_FILTER, x.LINEAR);
  const onde = {}; Vivo.x = x; Vivo.u = (n) => (onde[n] ??= x.getUniformLocation(p, n)); c.addEventListener('webglcontextlost', () => paraVivo()); Vivo.c = c; return true;
}
function paraVivo() { Vivo.vez++; if (Vivo.c) { Vivo.c.remove(); Vivo.c = null; } Vivo.chave = ''; }
// t = o que app.tema() contou; tons1 = as cores dos painéis
async function poeVivo(t, tons1) {
  const serve = document.querySelector('.corpo') || document.body.classList.contains('flut'), nome = t.vivo && t.vivo.id, jeito = VIVO_JEITO[nome];
  if (!serve || t.windows || t.fundo === 'liso' || !jeito || !t.vivo.liga || matchMedia('(prefers-reduced-motion: reduce)').matches) return paraVivo();
  try {
    if (!Vivo.c && !preparaVivo()) return; const vez = ++Vivo.vez, x = Vivo.x, u = Vivo.u, i = await abreImagem(t.imagem || `papeis/${nome}.jpg`); if (vez !== Vivo.vez || !Vivo.c) return;
    const m = document.createElement('canvas'), k = m.getContext('2d'); let l = i, w = i.width; m.width = m.height = 10; for (const d of [80, 10]) { const y = document.createElement('canvas'); y.width = y.height = d; const z = y.getContext('2d'); z.imageSmoothingQuality = 'high'; z.drawImage(l, 0, 0, d, d); l = y; } k.drawImage(l, 0, 0);
    x.texImage2D(x.TEXTURE_2D, 0, x.RGB, x.RGB, x.UNSIGNED_BYTE, m); const b = jeito.b || [], cor = (h, a) => [1, 3, 5].map((n) => parseInt(h.slice(n, n + 2), 16) / 255).concat(a);
    x.uniform1f(u('tipo'), jeito.t); x.uniform1f(u('forca'), 1.15); x.uniform1f(u('vidro'), 1); x.uniform4fv(u('b1'), b[0] || [0, 0, 0, 0]); x.uniform4fv(u('b2'), b[1] || [0, 0, 0, 0]); x.uniform4fv(u('cima'), cor(tons1.painel, 0.74)); x.uniform4fv(u('baixo'), cor(tons1.barra, 0.84));
    Vivo.prop = w / i.height; Vivo.ritmo = [0.5, 1, 1.9][t.vivo.vel ?? 1]; if (!Vivo.c.isConnected) document.body.prepend(Vivo.c); let antes = performance.now();
    const anda = (agora) => {
      if (vez !== Vivo.vez || !Vivo.c) return; requestAnimationFrame(anda); if (agora - antes < 38) return; const d = Math.min(0.1, (agora - antes) / 1000); antes = agora; // 25 por segundo bastam para um movimento lento; escondida, a janela nem chama
      if (Vivo.t > 2400) Vivo.s = -1; else if (Vivo.t < 15) Vivo.s = 1; Vivo.v += (Vivo.s * Vivo.ritmo - Vivo.v) * Math.min(1, d * 0.8); Vivo.t += d * Vivo.v;
      const W = 360, H = Math.max(1, Math.round((360 * innerHeight) / innerWidth)), p = innerWidth / innerHeight; if (Vivo.c.width !== W || Vivo.c.height !== H) { Vivo.c.width = W; Vivo.c.height = H; } x.viewport(0, 0, W, H);
      x.uniform2fv(u('corte'), p < Vivo.prop ? [p / Vivo.prop, 1] : [1, Vivo.prop / p]); x.uniform1f(u('t'), Vivo.t); x.drawArrays(x.TRIANGLE_STRIP, 0, 4);
    }; requestAnimationFrame(anda);
  } catch (e) { console.error('papel vivo', e); paraVivo(); }
}
