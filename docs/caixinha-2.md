# Caixinha 2.0 (beta)

Em vez de sway + GTK, a 2.0 é uma tela própria em Qt 6 que também abre os apps. Som e Bluetooth continuam os mesmos por baixo.
Casa, voz, telinha e app do Windows agora funcionam sem o Home Assistant, que fica opcional.

> **Beta.** Está em uso num único aparelho. A 1.4 continua na ramificação `telinha-1.4.0`.

## O que falta em relação à 1.4

Se você usa algum destes itens, fique na 1.4 por enquanto.

| Na 1.4 | Na 2.0 beta |
|---|---|
| Instalador (`install.sh`) | **Ainda não monta a 2.0** nem os serviços novos (Tuya Local, Quíron, Alexa e Caixinha Web). Instale e siga o passo a passo abaixo |
| Atualização em Ajustes > Sistema | **Não tem.** É copiar os arquivos de novo. Quem está na 1.4 não recebe a 2.0 sozinho |
| Moonlight / Sunshine e tela virtual (sem HDMI) | **Não tem.** Sem a tela física, a interface espera. A tela ao vivo só aparece no app do Windows |
| Trocar a tela entre o HDMI e outro container | A 2.0 espera a tela ficar livre, mas não volta sozinha |
| Lan Mouse | **Não tem.** O teclado e o mouse vêm pelo app do Windows |
| Calibração do toque | **Não tem nos Ajustes** |
| Resolução, escala e tela deitada | Têm nos Ajustes, mas foram pouco testadas num monitor de verdade |
| Bloquear apps com PIN | **Não tem.** O PIN vale para sair do descanso e abrir as Conexões |
| Aviso de USB ligado ou desligado | **Não tem** |
| Reiniciar a interface com 4 dedos por 5 segundos | **Não tem** |
| Aviso de limite de apps abertos | **Não tem** |
| Tema claro em toda a interface | Só o visual escuro, com as cores do papel de parede |
| Pen drive e pastas da rede nos Arquivos | Pen drive não foi testado; pastas da rede **não têm** |

## O que tem de novo

- **Tela inicial** com widgets soltos, grupos, pastas e tamanho livre, guardada separada para em pé e deitada.
- **Apps como páginas**: Casa, Câmeras, Links, Relógio, Música, Arquivos, Fotos e Monitor podem ocupar uma página inteira da tela inicial (segure o app na gaveta > Usar como página). Em Páginas dá para mudar a ordem, tirar, pôr outra e marcar qual é a inicial. Por fora: `pagina`, `paginas`, `pagina_inicial`, `usar_como_pagina`, `tirar_pagina`.
- **Busca de verdade nos Links** (app e página): endereço abre, texto pesquisa, conta simples sai na hora. O resultado do Google aparece ali dentro e só vai para a tela cheia quando você toca num link. Dá para ditar.
- **Widgets de pesquisa** do Google e do YouTube, em sete formatos. Por fora: `pesquisar` e `pesquisar_falando`.
- **Downloads do Chromium na barra**: pausar, continuar, cancelar, baixar de novo e jogar na Lixeira (com desfazer). Por fora: `downloads`. Usa uma extensão que só conversa com a própria caixinha.
- **Player no descanso**: se você ligar o descanso com música tocando, um player pequeno fica embaixo do relógio (some na tela escura). Os avisos abrem espaço ao lado dele e a música espera o alarme.
- **Central, Ajustes e bandeja** refeitos, sempre do mesmo tamanho. Apps podem morar na bandeja e abrir num flutuante.
- **Vários monitores** com as mesmas funções, taxa de atualização por monitor e som por HDMI ou DisplayPort ([som-monitor.md](som-monitor.md)). Só dois monitores e placa NVIDIA foram provados de verdade.
- **Apps em janela**, tela dividida que encaixa no formato do vídeo, dois apps num ícone só e miniatura ao vivo na barra.
- **Efeitos de abrir app** à sua escolha, em Ajustes > Janelas.
- **Papel de parede animado:** os próprios papéis do sistema se mexem devagar. Dá para mudar a velocidade ou desligar.
- **Logo animado ao ligar**, na orientação em que a tela estava.
- **Fotos** por dia, com informações da imagem, zoom e apresentação.
- **Câmeras** com histórico, linha do tempo, busca, vídeo por cima de tudo e aviso que abre a gravação na hora certa.
- **Casa** em deck: mude o tamanho puxando o canto, arraste e dê outro nome sem mexer no Home Assistant.
- **Arquivos** com Lixeira e FTP, **Vídeo**, **Música**, **Monitor** (servidor e containers) e **Relógio** completo.
- **Tuya Local:** luzes, tomadas, interruptores e câmera Tuya pela rede da casa, sem o Home Assistant. Só foi testado com poucos aparelhos; os de
  protocolo 3.5 e os dimmers ainda precisam de prova.
- **App Assistente de voz (Quíron):** conversa escrita, quem ele é (nome e jeito), o estado de cada parte e os ajustes de voz (palavra, voz, pessoas e microfone). Pesquisa na internet pelo seu SearXNG.
- **Alexa:** skill pessoal que leva a frase ao Quíron ([skill-alexa/LEIA-ME.md](../skill-alexa/LEIA-ME.md)).
- **Caixinha Web:** a caixinha no celular e no computador, só na rede da casa ([caixinha-web.md](caixinha-web.md)).
- **Modo Música** na caixinha e na telinha: Disco, Montanhas, Barras e Líquido.
- **Quíron por voz** (antes "Kronos"): faixa embaixo na cor do tema, palavras de ativação, voz e pessoas no app Assistente de voz, em Ajustes.
- **ia-local** (`ia-local/hub.py`): Whisper, Piper e palavra de ativação numa conexão Wyoming só.
- **App do Windows** ([windows/README.md](../windows/README.md)) e **extensão 2.1** para Chrome e Edge (o YouTube do PC vira o controle da caixinha).
- Tudo pode ser acionado por fora (`acoes/`), para o assistente de voz.

## Montar sobre a 1.4

Faça antes uma **cópia do container** e mexa só na cópia.

1. Dentro do container (Debian 13), instale os pacotes:

   ```bash
   apt install g++ python3-pyside6.qtdbus python3-pyside6.qtgui python3-pyside6.qtqml python3-pyside6.qtquick \
     python3-pyside6.qtnetwork qt6-base-dev qt6-base-private-dev qt6-declarative-dev qt6-multimedia-dev qt6-wayland \
     qt6-wayland-dev qt6-wayland-private-dev qt6-qpa-plugins qml6-module-qtquick-controls qml6-module-qtquick-effects \
     qml6-module-qtquick-layouts qml6-module-qtquick-shapes qml6-module-qtwayland-compositor \
     libgstreamer1.0-dev libgstreamer-plugins-base1.0-dev libxkbcommon-dev
   ```

2. Baixe o repositório (`git clone https://github.com/JeanMB2003/caixinha-multimidia`) e copie `ct/opt/caixinha2`, `ct/opt/caixinha-bt` e `ct/opt/multimidia` para `/opt`.
3. Compile a parte nativa: `sh /opt/caixinha2/compila.sh` e `sh /opt/caixinha2/compila-monitor.sh` (segundo monitor ao vivo; opcional).
4. Faça a sessão abrir a 2.0, em `/etc/systemd/system/multimidia-sessao.service.d/zzz-qt.conf`:

   ```ini
   [Service]
   Environment=XDG_CURRENT_DESKTOP=Caixinha
   ExecStart=
   ExecStart=/opt/caixinha2/sobe.sh
   TimeoutStopSec=4
   ```

5. `systemctl daemon-reload && systemctl restart multimidia-sessao`. Para voltar à 1.4, apague esse arquivo e reinicie.

### Serviços novos (opcionais)

Copie a pasta de `ct/opt` e o serviço de mesmo nome de `ct/etc/systemd/system`, preencha os `*.exemplo` e ligue com `systemctl enable --now`.

| Serviço | Pasta | O que precisa |
|---|---|---|
| `dispositivos` | `dispositivos` | Rodar `instala.sh` e preencher `/etc/dispositivos/tuya.env` com a sua identificação de cliente da Tuya |
| `quiron`, `quiron-voz` | `quiron`, `voz` | Um servidor com Ollama, Whisper e Piper. SearXNG para pesquisar |
| `caixinha-alexa` | `alexa` | Uma skill sua e um endereço com HTTPS: [skill-alexa/LEIA-ME.md](../skill-alexa/LEIA-ME.md) |
| `caixinha-web` | `caixinha-web` | Um PIN: [caixinha-web.md](caixinha-web.md) |

`sobe.sh` foi feito para uma NVIDIA e uma tela de toque chamada "ELAN Touchscreen": troque esse nome pelo da sua
(`cat /sys/class/input/event*/device/name`). Os endereços dos serviços ficam em **Ajustes > Conexões** e começam vazios.
O `host/2.0/caixinha-troca` alterna entre o container antigo e o novo; os números dos containers estão no topo dele.
