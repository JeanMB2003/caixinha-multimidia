#version 440
// parte do Qt; o movimento esta em vivo.glsl. Compilar: sh faz.sh (junta os dois e gera vivo.qsb)
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 saida;
layout(std140, binding = 0) uniform buf { mat4 qt_Matrix; float qt_Opacity; float t; float tipo; float forca; float vidro; float raio; vec2 corte; vec2 tam; vec4 area; vec4 b1; vec4 b2; vec4 veu; };
layout(binding = 1) uniform sampler2D grande;
layout(binding = 2) uniform sampler2D mini;
vec3 nitida(vec2 p) { return texture(grande, p).rgb; }
vec3 pequena(vec2 p) { return texture(mini, p).rgb; }
