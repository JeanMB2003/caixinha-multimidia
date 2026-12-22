// Papel de parede vivo: anima a imagem de verdade, sem trocar o desenho. O mesmo texto serve a caixinha (Qt) e o app do Windows (WebGL).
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
