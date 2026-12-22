// Logo ao ligar: as barras dancam como musica, se juntam e viram a caixinha; o alto-falante bate e a onda abre a tela inicial.
// Precisa de: t (segundos), junta 0..1, bate 0..1 (detalhes e batida), abre 0..1 (a onda), pronto 0..1 (barrinha), tam (tela em pontos)
float pulso(float x) { x = fract(x); return exp(-5.5 * x) * smoothstep(0., .06, x) * 1.25; }
float caixa(vec2 p, vec2 m, float r) { vec2 q = abs(p) - m + r; return length(max(q, 0.)) + min(max(q.x, q.y), 0.) - r; }
vec3 arco(float u) { vec3 a = vec3(1., .56, .44), b = vec3(1., .37, .66), c = vec3(.65, .42, 1.), d = vec3(.37, .55, 1.), e = vec3(.33, .84, .91);
  return u < .25 ? mix(a, b, u * 4.) : u < .5 ? mix(b, c, u * 4. - 1.) : u < .75 ? mix(c, d, u * 4. - 2.) : mix(d, e, min(1., u * 4. - 3.)); }
float altura(float i, float t) { float g = pulso(t * 1.55 - abs(i - 3.) * .035);
  float v = .5 + .5 * sin(t * (3.1 + .7 * i) + i * 2.1) * sin(t * (1.7 + .33 * i) + i * 4.7); return (.10 + .62 * v * (.45 + .55 * g) + .22 * g * (1. - abs(i - 3.) * .2)) * smoothstep(i * .07, .7 + i * .07, t); }
vec4 logo(vec2 px) {
  float s = min(tam.x, tam.y) * .40, z = 1. + .5 * abre; vec2 p = (px - vec2(tam.x * .5, tam.y * .5 - s * .22)) / z, meio = p * z;
  float g = pulso(t * 1.55), cone = 1. + .10 * bate * (1. - bate) * 4. * sin(bate * 9.4);
  vec3 fundo = vec3(.020, .018, .040) + arco(clamp(.5 + p.x / s * .22, 0., 1.)) * exp(-dot(p, p) / (s * s * 1.6)) * (.055 + .06 * g * (1. - junta)) * (1. - .5 * junta);
  vec3 azul = vec3(.424, .796, 1.), cor = fundo; vec2 inteira = vec2(.32, .475) * s * (1. + .05 * sin(junta * 3.14159));
  float soma = 0., liga = mix(.9, .16, smoothstep(0., .25, junta) * (1. - smoothstep(.6, 1., junta))) * 100. / s; vec3 tinta = vec3(0.);      // as barras se fundem como liquido
  for (int n = 0; n < 7; n++) { float i = float(n), k = clamp(junta * 1.35 - abs(i - 3.) * .115, 0., 1.); k = k * k * (3. - 2. * k);
    vec2 m = mix(vec2(.052 * s, max(.052, altura(i, t) * .56) * s), inteira, k); float d = caixa(p - vec2((i - 3.) * .205 * s * (1. - k), 0.), m, mix(.052 * s, .15 * s, k));
    float w = exp(-liga * clamp(d, -60., 90.)); soma += w; tinta += w * mix(arco(i / 6.) + .14 * clamp(-p.y / m.y, -1., 1.), azul * (1.02 - .10 * p.y / s), smoothstep(.35, 1., k)); }
  tinta /= soma; float melhor = -log(soma) / liga;
  float some = 1. - smoothstep(0., .45, abre), aa = .75;
  cor = mix(cor, tinta, (1. - smoothstep(-aa, aa, melhor)) * some);
  float nasce = smoothstep(0., .45, bate); vec3 escuro = vec3(.047, .184, .31);
  if (nasce > 0.) { float r1 = length(p - vec2(0., -.255 * s)) - .068 * s * nasce, c2 = length(p - vec2(0., .165 * s)), R = .205 * s * nasce * cone;
    cor = mix(cor, escuro, max(1. - smoothstep(-aa, aa, r1), 1. - smoothstep(-aa, aa, c2 - R)) * some); cor = mix(cor, azul, (1. - smoothstep(-aa, aa, c2 - .098 * s * smoothstep(.2, .6, bate) * cone * cone)) * some); }
  // barrinha
  vec2 b = meio - vec2(0., .5 * s + s * .52); float larg = .47 * s, cheio = clamp(mix(.92 * (1. - exp(-t / 3.2)), 1., pronto), 0., 1.), e = smoothstep(.3, 1.1, t) * (1. - smoothstep(0., .25, abre));
  cor = mix(cor, vec3(.22, .21, .27), (1. - smoothstep(-aa, aa, caixa(b, vec2(larg, 2.2), 2.2))) * e);
  float lw = max(2.2, larg * cheio); cor = mix(cor, azul, (1. - smoothstep(-aa, aa, caixa(b - vec2(lw - larg, 0.), vec2(lw, 2.2), 2.2))) * e);
  // a onda que sai do alto-falante e mostra a tela inicial
  float a = 1.; if (abre > 0.) { vec2 c = px - vec2(tam.x * .5, tam.y * .5 - s * .055); float R = abre * abre * (length(tam) * .62) + abre * .2 * s, d = length(c) - R, larga = s * (.05 + .30 * abre) ;
    a = smoothstep(-1.5, 1.5, d); float anel = exp(-max(0., d) / larga * 2.2) * step(0., d); cor += arco(abs(atan(c.y, c.x)) / 3.14159) * anel * .85 * (1. - abre * .6); 
    float atras = exp(d / (larga * .8)) * step(d, 0.) * .55 * (1. - abre); cor = mix(arco(abs(atan(c.y, c.x)) / 3.14159), cor, a); a = max(a, atras); }
  cor += (fract(sin(dot(px, vec2(12.9898, 78.233))) * 43758.5453) - .5) / 170.;
  return vec4(clamp(cor, 0., 1.), a);
}
