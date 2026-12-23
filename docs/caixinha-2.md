# Caixinha 2.0 (beta)

A 2.0 troca **só a interface**: em vez de sway + GTK, ela é uma tela própria em Qt 6 que também abre os apps.
O que fica por baixo (som, Bluetooth, ponte com o Home Assistant, voz e telinha) continua o mesmo.

> **Beta.** Está em uso num único aparelho. A versão estável continua na ramificação `main`.

## O que falta em relação à 1.4

Se você usa algum destes itens, fique na 1.4 por enquanto.

| Na 1.4 | Na 2.0 beta |
|---|---|
| Instalador (`install.sh`) | **Ainda não monta a 2.0.** Instale a 1.4 e siga o passo a passo abaixo |
| Atualização em Ajustes > Sistema | **Não tem.** É copiar os arquivos de novo |
| Moonlight / Sunshine e tela virtual (sem HDMI) | **Não tem.** Sem a tela física, a interface espera. A tela ao vivo só aparece no app do Windows |
| Trocar a tela entre o HDMI e outro container | A 2.0 espera a tela ficar livre, mas não volta sozinha |
| Lan Mouse | **Não tem.** O teclado e o mouse vêm pelo app do Windows |
| Taxa de atualização (Hz) e calibração do toque | **Não tem nos Ajustes** |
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
- **Apps em janela**, tela dividida que encaixa no formato do vídeo, dois apps num ícone só e miniatura ao vivo na barra.
- **Efeitos de abrir app** à sua escolha, em Ajustes > Janelas.
- **Papel de parede animado:** os próprios papéis do sistema se mexem devagar. Dá para mudar a velocidade ou desligar.
- **Logo animado ao ligar**, na orientação em que a tela estava.
- **Fotos** por dia, com informações da imagem, zoom e apresentação.
- **Câmeras** com histórico, linha do tempo, busca, vídeo por cima de tudo e aviso que abre a gravação na hora certa.
- **Casa** em deck: mude o tamanho puxando o canto, arraste e dê outro nome sem mexer no Home Assistant.
- **Arquivos** com Lixeira e FTP, **Vídeo**, **Música**, **Monitor** (servidor e containers) e **Relógio** completo.
- **Quíron** (o assistente, antes "Kronos"): faixa embaixo na cor do tema, palavras de ativação, voz e pessoas nos Ajustes.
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

2. Baixe esta ramificação (`git clone -b caixinha-2.0-beta https://github.com/JeanMB2003/caixinha-multimidia`) e copie `ct/opt/caixinha2`, `ct/opt/caixinha-bt` e `ct/opt/multimidia` para `/opt`.
3. Compile a parte nativa: `sh /opt/caixinha2/compila.sh`.
4. Faça a sessão abrir a 2.0, em `/etc/systemd/system/multimidia-sessao.service.d/zzz-qt.conf`:

   ```ini
   [Service]
   Environment=XDG_CURRENT_DESKTOP=Caixinha
   ExecStart=
   ExecStart=/opt/caixinha2/sobe.sh
   TimeoutStopSec=4
   ```

5. `systemctl daemon-reload && systemctl restart multimidia-sessao`. Para voltar à 1.4, apague esse arquivo e reinicie.

`sobe.sh` foi feito para uma NVIDIA e uma tela de toque chamada "ELAN Touchscreen": troque esse nome pelo da sua
(`cat /sys/class/input/event*/device/name`). Os endereços dos serviços ficam em **Ajustes > Conexões** e começam vazios.
O `host/2.0/caixinha-troca` alterna entre o container antigo e o novo; os números dos containers estão no topo dele.
