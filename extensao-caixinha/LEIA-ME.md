# Tocar na Caixinha (extensão Chrome / Edge)

Manda o vídeo/música do **YouTube** e do **YouTube Music** do PC para tocar no YT Music da caixinha,
no mesmo ponto em que estava. A aba do PC fica muda e controla a caixinha.

## Instalar
Pelo app do Windows (página **Extensão**) a pasta já vem com o endereço e a chave. À mão:

1. Abra `chrome://extensions` (ou `edge://extensions`) e ligue o **Modo do desenvolvedor**.
2. **Carregar sem compactação** → escolha esta pasta (`extensao-caixinha`).
3. Abre a página de opções: endereço `<ip-da-caixinha>` e a **chave** (aparece na caixinha em
   Ajustes → informações; fica em `/var/lib/multimidia/ponte.chave`). **Salvar e testar**.

## Usar
- **Tocar na caixinha** e **Pôr na fila** ficam embaixo do título do vídeo. Continua lá, do mesmo ponto.
- Depois de mandar, **a página do YouTube vira o controle da caixinha**: play, pausa, barra de tempo e velocidade mexem lá, e a aba fica muda.
- **Próxima e anterior** seguem a fila do **seu** YouTube no PC; a música nova toca na caixinha. Quando a música acaba lá, passa para a próxima da sua fila.
- **Tocar aqui** (no aviso pequeno da página) traz o som de volta para o PC. Enquanto toca na caixinha, o volume do YouTube e do YouTube Music é o volume dela (barra, teclas e mudo); ao voltar para o PC, o volume dele fica como estava.
- O vídeo continua carregando no PC, então ele também usa internet.
- **Ícone da extensão**: o que toca na caixinha, tempo, volume, busca e **Trazer para este PC**.
- **Tudo do YouTube na caixinha** (no ícone, ou **Alt+Shift+C**): todo vídeo aberto vai direto para lá e o PC fica calado.
- Botão direito em qualquer link → **Abrir este link na caixinha**; em qualquer página → **Abrir esta página na caixinha**
  (ou **Alt+Shift+L**). Vídeo do YouTube toca no app de música; o resto abre no navegador dela.

## Como funciona
A central da caixinha (`ct/multimidia.py`, `ponte_inicia`) escuta em `http://<ip-da-caixinha>:8097`:
`POST /tocar {chave, video, t, titulo}` e `POST /controle {chave, acao: play|pausa|next|previous|ir|volume, valor}`,
`POST /estado`, `POST /busca {q}`, `POST /fila {video}`,
`POST /link {chave, url}` e `POST /oi {chave, nav, versao}` (diz ao app que a extensão está instalada).
O vídeo entra logo depois da música atual na fila do YT Music e toca na hora; depois pula para `t`.
