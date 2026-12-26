# Mudanças

A caixinha mostra o resumo de cada versão em **Ajustes > Sistema > Atualizações** (arquivo `ct/opt/multimidia/VERSAO`).

## 2.0.0 beta 4 (26/12/2026)

- **Vários monitores:** cada um com barra, tela inicial e apps próprios, com as mesmas funções. Liga e desliga o cabo com tudo aberto. Provado
  com 10 monitores virtuais; de verdade, só com dois e placa NVIDIA.
- **Janelas:** encaixe nas bordas e em 21:9, 16:9, 4:3, 1:1 e 9:16; arrastar entre monitores; a divisão inteira vai para outro monitor. Vídeo em
  tela cheia fica dentro da janela solta. Menus dos apps não saem do lugar deles.
- **Redimensionar** redesenha o app no caminho. Animações refeitas, iguais em todos os monitores.
- **Pílulas** de risco fino: o mouse em cima abre; o dedo toca ou arrasta.
- **Ajustes > Tela:** posição, orientação, resolução, escala e taxa de atualização de cada monitor. A taxa troca sem reiniciar.
- **Som pelo monitor** (HDMI ou DisplayPort) como mais uma saída: [docs/som-monitor.md](docs/som-monitor.md).
- **App Trackpad**, chave para bloquear o SSH e chave da Caixinha Web em Recursos especiais.
- **App do Windows:** sem caixinha, a Casa entra pelo link dela, sem Home Assistant; dá para ocultar aparelhos; avisa quando o SSH está
  bloqueado; com "Passar pela borda" desligado, o mouse volta só pelo atalho ou botão.
- **Falta conferir em uso:** troca de taxa ao vivo, fluidez em monitor ultralargo, três ou mais monitores, placas AMD e Intel.

## 2.0.0 beta 3 (24/12/2026)

- **Casa com o Tuya Local dentro**, na caixinha, na Caixinha Web e no app do Windows: adicionar, ajustar, substituir e tirar aparelhos sem
  sair da Casa. O app Tuya Local separado saiu. Portão só abre ou fecha no segundo toque.
- **Lista única de links:** adicionar, mudar ou apagar em um lugar vale na caixinha, na Web e no app do Windows. O app do Windows guarda o que
  mudar sem conexão e manda depois; com "Este PC tem uma caixinha" desligado, os links ficam só nele.
- **Assistente de voz:** o Quíron virou o app Assistente de voz, com linha nos Ajustes. O nome acompanha a palavra de ativação ou é o que você
  escrever, e a conversa segue o assunto nas perguntas curtas e na pesquisa.
- **Tela inicial:** página nova entra à esquerda, e a vizinha não aparece mais na borda com a gaveta aberta.
- **Câmera:** holofote, sirene, posições e os outros controles na Casa; no Meu deck ela é só controle, sem imagem.
- **Segurança:** a porta interna da caixinha recusa pedido vindo de navegador, e a caixinha já sabe dar a um PC acesso só à Casa e às câmeras
  (o app do Windows ainda não oferece esse modo).

## 2.0.0 beta 2 (24/12/2026)

A 2.0 passa a morar na `main`. A 1.4 continua na ramificação `telinha-1.4.0`.

- **Sem o Home Assistant:** casa, voz, telinha, app do Windows e Caixinha Web funcionam sem ele. Ele continua opcional.
- **Tuya Local** (`ct/opt/dispositivos`): luzes, tomadas, interruptores e câmera Tuya pela rede da casa. Entrada por QR, nome, cômodo e
  apelido por tecla, brilho e cor, câmera com girar e posições guardadas, troca de aparelho sem perder o nome.
- **Quíron** (`ct/opt/quiron`): assistente com IA local (Ollama), Whisper e Piper. Controla luzes, música, alarmes e a câmera; lembra o
  assunto da conversa; pesquisa na internet por um SearXNG seu; não abre portão nem porta. Tem app próprio e nome e jeito à sua escolha.
- **Alexa** (`skill-alexa`, `ct/opt/alexa`): skill pessoal que leva a frase ao Quíron. O que vem de fora só alcança uma lista fechada.
- **Caixinha Web** (`ct/opt/caixinha-web`): tela inicial, música, Casa, câmeras com aviso na hora, links e monitor, com PIN e só na rede local.
- **Modo Música:** Disco, Montanhas, Barras e Líquido, na caixinha e na telinha.
- **Telinha:** servidor de mensagens e clima da própria caixinha, busca do YouTube, Casa pelo Tuya Local; se a rede travar, ela se solta
  em 5 segundos em vez de reiniciar.
- **App do Windows 1.1.2:** funciona só com a caixinha, abre as páginas certas da central e tem brilho e cor nas luzes.
- **Central:** Papel de parede, segurar um botão e "Mais ajustes" abrem a parte certa dos Ajustes, e voltar cai na central.
- **Monitor:** um monitor a mais na placa não toma o lugar do HDMI, e a tela volta quando a NVIDIA sobe sem ler o monitor.

## 2.0.0 beta (22/12/2026)

- Interface nova em Qt 6. **O que ainda falta em relação à 1.4** e o que é novo: [docs/caixinha-2.md](docs/caixinha-2.md).
- **Caixinha Plugin Windows 1.0**: [windows/README.md](windows/README.md).
- **Extensão 2.0**: o que toca, busca, fila, "Trazer para este PC" e envio de links. Não vem mais com endereço preenchido.
- O assistente agora se chama **Quíron** (antes "Kronos").
- **Telinha**: barras de música ao ligar, papel de parede que se mexe, e tempo, despertador e última câmera embaixo do
  relógio. Um toque no relógio abre a página **Agora**, com a previsão de três dias.
- **SSH para o app do Windows**: vem desligado. Entra só com a chave do PC pareado, com prazo, sem túnel.
- Câmera sem resposta não enche mais a memória da placa de vídeo.
- Os endereços dos serviços não vêm mais preenchidos. Quem usava os de fábrica precisa pôr os seus em Conexões.

## 1.4.0 (20/12/2026)

### Novo
- **Telinha** (`telinha/`): programa do ESP32-2432S028R, o controle de mesa que fala com a caixinha por MQTT. Ver
  [telinha/README.md](telinha/README.md).
  - Papel de parede e cores iguais aos da caixinha, ou escolhidos só para ela.
  - Início com relógio e música, descanso, painel Casa, busca e volume.
  - Conversa com o Kronos: ouvindo, pensando e a resposta acompanhando a fala.
  - Foto da câmera a cada 2 segundos quando o Frigate detecta alguém (dá para desligar).
  - Ajustes: som, saídas, Bluetooth, voz, papel e cores, e a própria telinha.
- **Lado da caixinha** (`telinha.py` e `telinha_tema.py`, dentro do serviço `caixinha-bt`): prepara as imagens em 256
  cores e manda tema, voz, câmera e ajustes em `caixinha/<node>/telinha/`.
- A faixa publicada no MQTT agora tem posição e duração.

### Corrigido
- A telinha ligava no primeiro ponto de Wi-Fi que achava, mesmo fraco. Agora procura todos e usa o mais forte.

## 1.3.0 (20/12/2026)

### Novo
- **Painel do Kronos** na telinha (`ct/opt/voz/barra.py`): sobe ao chamar e mostra ouvindo, pensando e respondendo.
  - Texto da resposta rolando junto com a voz, palavra por palavra.
  - Botão **X** para calar ou cancelar, com toque só no botão: o resto da tela continua livre.
  - Cores do tema da caixinha (papel de parede, cor escolhida e modo noturno).
- **Ponte da voz** (`ponte.py`): pausa a música e abaixa os outros sons durante a conversa, e devolve tudo depois.
- **Cancelamento de eco** (`eco.py`): dá para chamar e interromper enquanto ele fala.
- **Segunda checagem da palavra** (`confirma.py`): o Whisper confirma antes de acordar com "Kronos" ou
  "Hey Quíron". Outras palavras acordam direto.
- **"Hey Quíron" como segunda palavra** (`hey_quiron.json`): modelo treinado em casa, com corte de 0,97. O arquivo do
  modelo não vai no repositório.
- **Guardar ativações** (opcional, desligado por padrão): com `VOZ_GUARDA_DIAS=3` no `voz-assistente`, os trechos de
  "Hey Quíron" que acordaram ou foram barrados ficam só na caixinha, em `/var/lib/voz/ativacoes`, para melhorar o modelo.
- **Encerrar por voz** (`encerra.py`): "parar", "stop" e "tchau" acabam a conversa sem resposta.
- **Ajustes > Microfone:** microfone traseiro ou frontal, nível ao vivo, volume, sensibilidade, ganho automático,
  redução de ruído e teste que grava 5 segundos e toca de volta.
- **Ajustes > Voz:** chamar pelo nome, palavra e exigência, segunda palavra, voz da resposta, quando parar de ouvir,
  som enquanto pensa e cadastro de pessoas em 30 frases.
- **Conexões > ia-local:** Whisper, filtro de voz, cadastro, palavra de ativação, Ollama, filtro do Ollama, SearXNG e
  IA local, com endereço editável e bolinha de estado.
- `caixinha-mic-aplica`: refaz a entrada e a sensibilidade do microfone toda vez que o som sobe.

### Corrigido
- O texto corria na frente da voz na segunda resposta de uma conversa: era medido pelo áudio da resposta anterior.
- A resposta se interrompia sozinha e voltava a ouvir: a própria voz da caixinha soava como "Kronos". Agora a
  interrupção também passa pela segunda checagem.
- "Hey Quíron" acordava à toa quando o Whisper não ouvia fala ou demorava. Na dúvida, agora exige um sinal forte.
- O modo descanso abria no meio da conversa. Agora o Kronos aberto conta como uso, e os minutos contam do fim dela.
- A barra de tarefas piscava por cima do Kronos e ficava por cima do modo descanso depois de uma chamada.
- O alerta de câmera e os avisos sobem quando o Kronos está aberto, em vez de ficarem escondidos.
- Nos Ajustes, a linha divisória cortava a opção entre o título e os botões. Agora separa uma opção da outra.

### Observações
- A voz é **opcional** e não é ligada pelo instalador nem pela atualização automática: veja [docs/voz.md](docs/voz.md).

## 1.2.1 (18/12/2026)
- O mouse do Lan Mouse volta para o PC mesmo com a barra, um painel ou o modo descanso abertos.
- O teclado na tela não some mais sozinho enquanto você escreve nem trava a barra.
- Segurar 4 dedos na tela por 5 segundos reinicia a interface.

## 1.2.0 (12/12/2026)
- Integração "Caixinha" para o Home Assistant, nome da caixinha e identidade própria de cada uma.
