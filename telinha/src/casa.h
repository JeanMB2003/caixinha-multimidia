// Painel "Casa": botoes do Home Assistant (mesma logica do app Casa do PC), busca com teclado e lampada.
#pragma once
#include <Arduino.h>
#include <lvgl.h>

void casaCria(lv_obj_t *tela);  // cria as telas (escondidas)
void casaInicia();              // depois do Wi-Fi: tarefa que conversa com o HA
void casaAbre();                // botao Casa da barra
bool casaAberta();
void casaLoop();                // no loop principal: aplica na tela o que chegou do HA
bool casaLuzAberta();             // tela da lampada aberta (esta usando o buffer da capa)

// main.cpp
uint16_t *capaEmprestada();  // buffer 120x120 RGB565 da capa, emprestado para a roda de cores
void capaDevolvida();        // pede a capa de novo ao MQTT (mensagem retida)
void casaAbreYt();                          // busca de musica no YT Music da central (teclado)
void casaYtResultados(const String &json);  // resultados da caixinha (MQTT ytmusic/resultados)
void ytPublica(const char *sub, const String &valor);  // main.cpp: publica em caixinha/<NODE>/<sub>
void casaReconecta();  // derruba a conexao com o HA e busca os estados de novo
void casaFecha();

void uiBarraNaFrente();  // main.cpp: barra de baixo por cima da Casa
void uiEntra(lv_obj_t *o, int dx, int dy, int ms = 230);  // main.cpp: a peca chega deslizando de (dx, dy) ate o lugar dela
void uiAperta(lv_obj_t *o, int quanto = 2);               // main.cpp: encolhe um pouco enquanto o dedo esta em cima
void uiCamera();         // main.cpp: abre a camera
