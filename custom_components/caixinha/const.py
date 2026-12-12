"""Constantes da integracao Caixinha."""

DOMAIN = "caixinha"
PORTA = 8096  # porta da caixinha so para o Home Assistant (GET /ha/info, POST /ha/codigo e /ha/configurar)
MPD_PORTA = 6600

CONF_ID = "id"
CONF_NODE = "node"
CONF_USUARIO = "usuario"  # usuario do HA criado para a caixinha (MQTT + painel Casa)

APPS = ["youtube music", "rádio", "câmeras", "casa", "bluetooth", "ajustes", "links", "navegador", "início"]
ACOES_MIDIA = ["pausar", "continuar", "tocar_pausar", "proxima", "anterior", "volume", "aumentar", "diminuir"]
