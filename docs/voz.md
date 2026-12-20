# Assistente de voz (opcional)

A caixinha vira um satélite de voz do Home Assistant, usando o
[linux-voice-assistant](https://github.com/OHF-Voice/linux-voice-assistant) 2.2.1 (Apache-2.0) com ajustes próprios.

| Peça | Onde | O que faz |
|---|---|---|
| `voz-assistente` | `/opt/voz/lva` | o programa de voz: ouve a palavra e fala com o Home Assistant |
| `voz-ponte` | `ct/opt/voz/ponte.py` | pausa a música e publica o estado em `/run/voz/` |
| `voz-tela` | `ct/opt/voz/barra.py` | o painel na telinha |
| `remendo.py` | `ct/opt/voz/` | aplica o eco, a segunda checagem e a posição da fala no programa de voz |

## Montar
1. Instale o linux-voice-assistant 2.2.1 em `/opt/voz/lva`, com o ambiente Python em `/opt/voz/lva/.venv`.
2. Copie `ct/opt/voz/` para `/opt/voz/` e rode **uma vez** `python3 /opt/voz/remendo.py`.
3. Copie `60-caixinha-microfone.conf` para `~som/.config/pipewire/pipewire.conf.d/`. Ele e o `caixinha-mic-aplica` usam
   a placa 3 (`hw:3,0`): troque pelo número da sua placa.
4. Coloque `kronos.json` e o modelo em `/opt/voz/lva/wakewords/custom/microwakeword/`. O modelo não vem aqui: está em
   [Tater-Wake-Words](https://github.com/TaterTotterson/Tater-Wake-Words).
5. `systemctl enable --now voz-assistente voz-ponte voz-tela`
6. Em **Ajustes > Conexões > ia-local**, aponte o Whisper. A segunda checagem de "Kronos" e de "Hey Quíron" usa ele.

## Arquivos com segredo (nunca vão para o repositório)
- `/etc/multimidia/filtro-voz.chave`: chave do cadastro de pessoas.
- `/etc/multimidia/ha-admin.env`: `HA_TOKEN=` de um administrador, só para trocar a voz da resposta pela telinha.

O servidor do filtro de voz e do cadastro de pessoas (portas 10350 e 10351) roda em outro container e não está neste
repositório. Sem ele, a página **Pessoas** não funciona, mas o resto sim.
