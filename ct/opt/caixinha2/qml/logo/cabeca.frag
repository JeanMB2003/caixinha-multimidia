#version 440
// parte do Qt; o desenho esta em logo.glsl. Compilar: sh faz.sh
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 saida;
layout(std140, binding = 0) uniform buf { mat4 qt_Matrix; float qt_Opacity; float t; float junta; float bate; float abre; float pronto; vec2 tam; };
