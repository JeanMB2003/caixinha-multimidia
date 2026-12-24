# O que já funciona

Tudo abaixo está em uso na caixinha, numa tela touch em pé de 720×1280, com toque direto, pelo Moonlight
ou com o mouse do PC pelo Lan Mouse.

## Início
- Relógio grande com a data.
- Player do que está tocando, com capa, anterior, play/pause, próxima, barra de tempo e busca do YouTube Music.
- Cartão das câmeras do Frigate **ao vivo**: deslizar troca de câmera e tocar abre a câmera.
- Grade de apps paginada: apps instalados entram sozinhos e dá para arrastar e organizar.
- Atalhos para entidades do Home Assistant, com a cor do estado, e para links.

## Barra de baixo
- Botão HOME redondo, apps fixados e apps abertos.
- Painel **"+N"** quando passam de 5 apps. Ele tem 5 colunas e cabe até 80 apps abertos. No limite, a caixinha
  pergunta se pode fechar o app mais antigo.
- Menu de ações no botão direito ou segurando: fechar, informações, fixar, meia tela. Tocar fora fecha o menu.
- Data, Bluetooth, volume e hora. Tocar abre a **central de ações rápidas**.
- Na tela dividida, a barra se esconde sozinha. Ela fica na tela enquanto a gaveta ou o painel "+N" estão abertos.

## Central de ações rápidas
- Brilho, volume, Bluetooth, Não perturbe, modo noturno e outros botões.
- Os atalhos abrem as páginas dos Ajustes num painel flutuante do mesmo tamanho, sem piscar ao ir e voltar.

## Apps
- **Música:** YouTube Music, Rádio (Shortwave), MPD/Music Assistant e o celular por Bluetooth. Toca um player de
  cada vez: os outros pausam.
- **Casa (Home Assistant):** a grade de botões do Stream Deck do PC, em tempo real por WebSocket. Tem lâmpadas
  com cor, temperatura e brilho, câmeras e páginas, e abre flutuante ou em tela cheia.
- **Câmeras (Frigate):** vídeo ao vivo pelo substream H.264, decodificado por hardware, gravações, clipes e
  PTZ por MQTT.
- **Sistema (Proxmox):** containers e VMs com ligar/desligar e confirmação.
- **Conexões:** edita os endereços, tokens e senhas, como HA, Frigate, MQTT, Proxmox, Sunshine, Lan Mouse e a
  chave da extensão. Pode pedir PIN para abrir.
- **Links**, **Calendário**, **Relógio**, **Papel de parede** (com foto sua) e **Lixeira** para desinstalar.
- Chromium e a **Loja** (GNOME Software com Flathub). Os apps Flatpak funcionam no container graças ao
  `bwrap-lxc`.

## Tela dividida
- Dois apps, um em cima e outro embaixo, ou um app e o relógio com o player.
- Arrastar um app da gaveta ou da barra para uma metade abre ele ali.
- Inverter, maximizar e fechar uma metade. Quando o app de uma metade fecha, ela volta para a escolha de apps.

## Apps em tela cheia
- Quando o app fecha pelo próprio X, a caixinha traz o último app usado ou volta para o início.

## Gaveta
- Todos os apps, com busca e pastas.
- Segurar e arrastar move o app, manda para a barra ou abre em meia tela.

## Ajustes
- **Som:** saída e volume.
- **Bluetooth:** aparelhos, parear e visibilidade.
- **Tela:** orientação em pé e brilho, inclusive por DDC no monitor. Na saída HDMI: resolução (só 16:9) e taxa de
  atualização, e calibração do toque com 4 alvos. A calibração fica no espaço do painel, então continua certa se a
  tela girar. Toda troca pergunta "Manter?" e volta sozinha em 15 s se ninguém confirmar.
- **Tema:** claro, escuro ou automático, e modo noturno com horário. O modo noturno também limita o brilho.
- **Notificações:**
  - do Home Assistant, por MQTT `caixinha/notificar`;
  - do Frigate, com uma chave para cada tipo: **pessoa**, **carro**, **moto** e animais/outros.
- **Câmera no aviso:** com um app aberto, na tela inicial ou no descanso, a detecção mostra um **cartão com a
  câmera ao vivo** acima da barra.
  - Tocar abre a câmera, o X fecha e o cartão some em 30 s.
  - Eventos seguidos só atualizam o cartão.
  - No descanso escuro, a tela volta para o claro e o relógio abre espaço.
- **Segurança:** PIN de 4 a 6 números para sair do descanso, abrir Conexões e abrir **apps bloqueados**,
  escolhidos um a um. Um app liberado fica livre até fechar ou a caixinha entrar no descanso.
- **Teclado:** teclado virtual próprio em ABNT2, com acentos ao segurar a tecla. Abre sozinho em apps de fora
  como Chromium.
- **Sistema:** informações, versão, rede e reiniciar a interface.

## Voz (opcional)
- Painel do Quíron (antes "Kronos"): sobe ao chamar, mostra o que entendeu e acompanha a resposta palavra por palavra. O **X** cala.
- Ajustes > **Microfone** e app **Assistente de voz** > Ajustes: entrada, sensibilidade, palavra de ativação, voz da resposta e pessoas.
- Como montar: [voz.md](voz.md).

## Modo descanso
- Entra depois de um tempo sem toque, mouse ou música. Mexer no mouse do PC pelo Lan Mouse também conta como uso.
- Relógio grande com **anti-burn-in**, que move o relógio devagar.
- **Escuro** depois de 1, 2, 5, 10 ou 15 minutos, com fundo preto e relógio menor.
- Opções:
  - **brilho mais baixo à noite**, no horário do modo noturno;
  - **música tira do descanso**.
- Com dois toques, o primeiro acende a tela e recentraliza o relógio.

## Avisos do sistema
- Pílula discreta acima da barra.
- **USB desconectado / reconectado**, com nome amigável. Juntam vários de uma vez num aviso só.
- **Lan Mouse desconectado do PC / conectado**.
- Avisos do HA e do Frigate. O do Frigate pode ser tocado para abrir a câmera.

## Integrações
- **Home Assistant (MQTT):** dispositivo "Caixinha Bluetooth" com saída de som, visibilidade, PIN do Moonlight,
  saída do MPD e notificações.
- **Moonlight / Sunshine:** a caixinha inteira no celular ou no PC, com toque.
- **Lan Mouse:** o mouse e o teclado do PC passam para a caixinha pela borda da tela.
- **Extensão "Tocar na Caixinha":** o YouTube do PC toca na caixinha. Veja [extensao-chrome.md](extensao-chrome.md).
