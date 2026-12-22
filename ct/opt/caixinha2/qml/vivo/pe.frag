void main() {
  vec2 p = .5 + (area.xy + qt_TexCoord0 * area.zw - .5) * corte;
  vec3 c = vivo(p, gl_FragCoord.xy) * (1. - veu.a) + veu.rgb;
  vec2 q = abs(qt_TexCoord0 - .5) * tam - tam * .5 + raio; float d = length(max(q, 0.)) - raio, m = raio > 0. ? 1. - smoothstep(-.6, .6, d) : 1.;
  saida = vec4(c, 1.) * m * qt_Opacity;
}
