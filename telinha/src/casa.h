// Painel "Casa": as luzes do Tuya Local, que a caixinha conta (porta 8096): botoes, busca com teclado e lampada.
#pragma once
#include <Arduino.h>
#include <lvgl.h>

void casaCria(lv_obj_t *tela);  // cria as telas (escondidas)
void casaInicia();              // depois do Wi-Fi: tarefa que conversa com a Casa da caixinha
void casaAbre();                // botao Casa da barra
bool casaAberta();
void casaLoop();                // no loop principal: aplica na tela o que chegou

// main.cpp
void casaAbreYt();                          // busca de musica no YT Music da central (teclado)
void casaYtResultados(const String &json);  // resultados da caixinha (MQTT ytmusic/resultados)
void ytPublica(const char *sub, const String &valor);  // main.cpp: publica em caixinha/<NODE>/<sub>
void casaReconecta();  // derruba a conexao com a caixinha e busca os estados de novo
void casaFecha();

void uiBarraNaFrente();  // main.cpp: barra de baixo por cima da Casa
void uiCamera();         // main.cpp: abre a camera
