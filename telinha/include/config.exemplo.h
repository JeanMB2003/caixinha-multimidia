// Copie para include/config.h (que fica fora do git) e preencha.
#pragma once

#define WIFI_SSID "minha-rede"
#define WIFI_SENHA "senha-do-wifi"

// Servidor de mensagens da caixinha: o endereco dela na rede (usuario e senha os de /etc/caixinha/mqtt.env)
#define MQTT_HOST "192.168.0.10"
#define MQTT_PORTA 1883
#define MQTT_USUARIO "usuario"
#define MQTT_SENHA "senha"

// NODE da caixinha: os topicos sao caixinha/<NODE>/... (veja "Topicos" no caixinha_bt.py)
#define CAIXINHA_NODE "caixinha_bt"

// Fuso horario (POSIX). Brasilia: "<-03>3"
#define FUSO "<-03>3"

// Senha da atualizacao pelo Wi-Fi (OTA). Use a mesma em platformio.ini (upload_flags --auth=...)
#define OTA_SENHA "troque-esta-senha"

// Cores trocadas (fundo azul aparece laranja, capa em negativo)? Troque entre 1 e 0.
#define TELA_INVERTIDA 1

// Calibracao do toque (valores crus do XPT2046 nas bordas da tela)
#define TOQUE_X_MIN 200
#define TOQUE_X_MAX 3700
#define TOQUE_Y_MIN 240
#define TOQUE_Y_MAX 3800

// Casa: a caixinha atende na porta 8096. A chave fica nela, em /var/lib/multimidia/telinha/casa.chave (16 letras ou mais)
#define CASA_URL "http://192.168.0.10:8096"
#define CASA_CHAVE "a mesma de casa.chave"
