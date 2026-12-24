// Modo Musica na telinha: quatro cenas nas cores da capa (disco, montanhas, barras e liquido).
// Um toque mostra os botoes; arrastar para o lado troca a cena. as quatro acompanham o som que toca na caixinha:
// ela manda as faixas ate 30 vezes por segundo (UDP) e aqui so se redesenha o que mudou. O Liquido, que e a tela toda, anda mais devagar.
#pragma once
#include <Arduino.h>
#include <lvgl.h>

void musicaAbre(const String &titulo, const String &artista, bool tocando, const uint16_t *capa, bool conta);  // capa 120x120, ou nullptr
void musicaFecha(bool conta);  // conta: foi a pessoa, aqui; a caixinha faz o mesmo
void musicaCena(int n);
bool musicaAberta();
void musicaAtualiza(const String &titulo, const String &artista, bool tocando);
void musicaCapa(const uint16_t *capa);  // chegou outra capa (ou nenhuma)
void musicaSom(const char *onde);  // "ip:porta" de onde pedir o ritmo da musica
void musicaLoop();  // esconde o que ja deu o tempo

// main.cpp
void musicaPede(const char *metodo);  // Previous, PlayPause, Next
void musicaConta(bool aberta);        // para a caixinha abrir ou fechar o dela junto
void musicaContaCena(int cena);
