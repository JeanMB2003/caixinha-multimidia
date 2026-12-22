void main() { vec4 c = logo(qt_TexCoord0 * tam); saida = vec4(c.rgb * c.a, c.a) * qt_Opacity; }
