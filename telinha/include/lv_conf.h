/* Configuracao do LVGL 8.3 para a telinha (o que nao estiver aqui usa o padrao de lv_conf_internal.h) */
#if 1
#ifndef LV_CONF_H
#define LV_CONF_H

#include <stdint.h>

#define LV_COLOR_DEPTH 16
#define LV_COLOR_16_SWAP 0            /* a troca de bytes e feita no envio ao TFT */
#define LV_ATTRIBUTE_FAST_MEM __attribute__((section(".iram1.lvgl")))   /* o miolo do desenho roda da memoria rapida, nao da flash */

/* memoria do LVGL no heap geral (malloc), nao num bloco fixo de 56 KB: o bloco fixo enchia com as telas da
   Casa + teclado + listas e o LVGL travava (a placa reiniciava). No heap ele cresce conforme precisa. */
#define LV_MEM_CUSTOM 1
#define LV_MEM_CUSTOM_INCLUDE <stdlib.h>
#define LV_MEM_CUSTOM_ALLOC malloc
#define LV_MEM_CUSTOM_FREE free
#define LV_MEM_CUSTOM_REALLOC realloc

#define LV_TICK_CUSTOM 1
#define LV_TICK_CUSTOM_INCLUDE "Arduino.h"
#define LV_TICK_CUSTOM_SYS_TIME_EXPR (millis())

#define LV_DISP_DEF_REFR_PERIOD 10
#define LV_INV_BUF_SIZE 96            /* Modo Musica: redesenha so a ponta de cada barra, uma area para cada */
#define LV_INDEV_DEF_READ_PERIOD 10   /* le o toque 100 vezes por segundo */
#define LV_DPI_DEF 130

#define LV_USE_LOG 0
#define LV_USE_PERF_MONITOR 0
#define LV_USE_MEM_MONITOR 0
#define LV_USE_ASSERT_NULL 1
#define LV_USE_ASSERT_MALLOC 1
#define LV_ASSERT_HANDLER_INCLUDE "trava.h"
#define LV_ASSERT_HANDLER travou(__FILE__, __LINE__);

#define LV_SHADOW_CACHE_SIZE 0
#define LV_IMG_CACHE_DEF_SIZE 0

/* fontes embutidas: so para os simbolos (fallback das fontes com acento em src/fontes) */
#define LV_FONT_MONTSERRAT_14 1
#define LV_FONT_MONTSERRAT_18 1
#define LV_FONT_MONTSERRAT_28 1
#define LV_FONT_DEFAULT &lv_font_montserrat_14

#define LV_TXT_ENC LV_TXT_ENC_UTF8
#define LV_USE_THEME_DEFAULT 1
#define LV_THEME_DEFAULT_DARK 1
#define LV_THEME_DEFAULT_GROW 0             /* nada cresce nem passa aos poucos: a resposta e na hora */
#define LV_THEME_DEFAULT_TRANSITION_TIME 0

#define LV_USE_ANIMIMG 0
#define LV_USE_CALENDAR 0
#define LV_USE_CHART 0
#define LV_USE_COLORWHEEL 0
#define LV_USE_IMGBTN 0
#define LV_USE_KEYBOARD 0
#define LV_USE_LED 0
#define LV_USE_MENU 0
#define LV_USE_METER 0
#define LV_USE_MSGBOX 0
#define LV_USE_SPINBOX 0
#define LV_USE_SPINNER 0
#define LV_USE_TABVIEW 0
#define LV_USE_TILEVIEW 0
#define LV_USE_WIN 0
#define LV_USE_SPAN 0

#endif
#endif
