#version 440
// 64 faixas (e 64 picos) que vem do Python em 8 matrizes viram uma textura de 64 x 2
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 saida;
layout(std140, binding = 0) uniform buf { mat4 qt_Matrix; float qt_Opacity; mat4 m0; mat4 m1; mat4 m2; mat4 m3; mat4 m4; mat4 m5; mat4 m6; mat4 m7; };
void main() {
  int i = int(clamp(qt_TexCoord0.x * 64., 0., 63.)) + (qt_TexCoord0.y > .5 ? 64 : 0), q = i / 16, c = (i % 16) / 4, l = i % 4;
  mat4 m = q == 0 ? m0 : q == 1 ? m1 : q == 2 ? m2 : q == 3 ? m3 : q == 4 ? m4 : q == 5 ? m5 : q == 6 ? m6 : m7;
  saida = vec4(vec3(m[c][l]), 1.);
}
