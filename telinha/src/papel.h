// Imagens que a caixinha manda prontas (papel de parede e miniaturas), gravadas na flash e lidas direto dela.
// Nao ocupam memoria: a area de 128 KB "spiffs" da placa, que estava sem uso, e mapeada e desenhada ponto a ponto.
#pragma once
#include <Arduino.h>
#include <lvgl.h>

enum { PAPEL = 0, MINIS = 1 };
static constexpr int MINI_L = 64, MINI_A = 48;

struct Tema {  // cores vindas do tema da caixinha
  lv_color_t f, c, d, a, t, s, b;  // fundo, cartao, divisa, destaque, texto secundario, destaque forte, barra
};
extern Tema T;

void papelVivo(bool sim);                            // as cores do papel correm devagar
bool papelMexe(int &y1, int &y2);                    // a proxima faixa a redesenhar (false = ainda nao)
void papelInicia();                                  // mapeia a flash e confere o que ja estava gravado
void papelQuer(int qual, uint32_t id, uint32_t n);   // o que a caixinha tem agora (id 0 = nada)
bool papelPronto(int qual);
void papelBloco(const uint8_t *p, unsigned int n);   // chegou um bloco
bool papelLoop(void (*pede)(const String &));        // pede o proximo bloco; true = uma imagem acabou de chegar
void papelDesenha(lv_draw_ctx_t *dc, int qual, int x0, int y0, int w, int h, int linha0);
