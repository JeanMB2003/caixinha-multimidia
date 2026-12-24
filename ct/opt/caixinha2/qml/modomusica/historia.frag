#version 440
// a textura desce "anda" linhas e a de cima recebe o som de agora
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 saida;
layout(std140, binding = 0) uniform buf { mat4 qt_Matrix; float qt_Opacity; float anda; };
layout(binding = 1) uniform sampler2D antes;
layout(binding = 2) uniform sampler2D somT;
void main() {
  float y = qt_TexCoord0.y - anda / 48.;
  saida = y < 0. ? vec4(texture(somT, vec2(qt_TexCoord0.x, .25)).rgb, 1.) : texture(antes, vec2(qt_TexCoord0.x, y));
}
