// O que esta acontecendo agora: tempo la fora, despertador e a ultima deteccao das cameras (telinha/agora, da caixinha).
#pragma once
#include <Arduino.h>
#include <lvgl.h>

#include <vector>

struct Agora {
  bool clima = false;
  int graus = 0, maxima = -99, minima = -99, umidade = -1;
  String ceu, icone, alarme, alarmeDia, camera, cameraHora;
  struct Dia { String nome, icone; int maxima, minima; };
  std::vector<Dia> dias;
};
extern Agora agora;

bool agoraLe(const String &json);          // true = mudou alguma coisa
const char *agoraIcone(const String &i);   // "sol", "chuva"... -> letra da fonte de icones
uint32_t agoraCor(const String &i);
void agoraFichas(lv_obj_t *linha);         // as fichas embaixo do relogio
