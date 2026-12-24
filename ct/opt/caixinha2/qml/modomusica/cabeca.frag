#version 440
// parte do Qt; as cenas estao em cenas.glsl. Compilar: sh faz.sh
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 saida;
layout(std140, binding = 0) uniform buf { mat4 qt_Matrix; float qt_Opacity; float t; float bx; float cena; float cenb; float mx; float ha; float giro; float cor; float sobe; float lado; float inch; float troca; float abre; vec2 tam; vec2 centro; vec4 on; vec4 k0; vec4 k1; vec4 k2; vec4 k3; };
layout(binding = 1) uniform sampler2D somT;        // o som: linha de cima agora, linha de baixo os picos
layout(binding = 2) uniform sampler2D histT;        // o som dos ultimos dois segundos, o mais novo em cima
layout(binding = 3) uniform sampler2D capaA;
layout(binding = 4) uniform sampler2D capaB;
#define c0 k0.rgb
#define c1 k1.rgb
#define c2 k2.rgb
#define c3 k3.rgb
#define PI 3.14159265
#define R tam
#define S somT
#define H histT
