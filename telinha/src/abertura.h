// Logo ao ligar: as mesmas barras de musica da caixinha, que se juntam e viram o alto-falante; a onda abre o Inicio.
#pragma once
#include <Arduino.h>
#include <TFT_eSPI.h>
#include <lvgl.h>

void aberturaToca(TFT_eSPI &tft);                          // barras -> caixinha (uns 3,5 s; a rede vai ligando enquanto isso)
extern int aberturaQuadros;                                 // quantos quadros deu (diagnostico)
void aberturaOnda();                                       // a onda que sai do alto-falante e mostra a tela ja montada
bool aberturaRecorta(TFT_eSPI &tft, const lv_area_t *a, lv_color_t *c);  // no envio da tela: so o que a onda ja alcancou
