/* O LVGL, quando falta memoria, parava num laco sem fim: a tela ficava morta ate alguem tirar da tomada.
   Agora a placa anota onde foi, reinicia e conta no diag. */
#pragma once
#ifdef __cplusplus
extern "C" {
#endif
void travou(const char *arquivo, int linha);
#ifdef __cplusplus
}
#endif
