# Tocar na Caixinha (extensão Chrome / Edge)

Manda o vídeo/música do **YouTube** e do **YouTube Music** do PC para tocar no YT Music da caixinha,
no mesmo ponto em que estava, e pausa no PC.

## Instalar
1. Abra `chrome://extensions` (ou `edge://extensions`) e ligue o **Modo do desenvolvedor**.
2. **Carregar sem compactação** → escolha esta pasta (`extensao-caixinha`).
3. Abre a página de opções: endereço `<ip-da-caixinha>` e a **chave** (aparece na caixinha em
   Ajustes → informações; fica em `/var/lib/multimidia/ponte.chave`). **Salvar e testar**.

## Usar (é um interruptor)
- **Ativada** (selo azul "ON" no ícone): todo vídeo que você abrir no YouTube / YT Music vai direto para a
  caixinha, no ponto em que está. **Nada toca no PC**: o player daqui fica mudo e pausado.
- **Desativada**: a extensão não faz nada (o PC toca normal).
- Liga/desliga: botão **Caixinha** flutuando no canto do player, clique no ícone da extensão, ou **Alt+Shift+C**.
- Botão direito num link de vídeo → **Tocar na Caixinha** (funciona mesmo desativada).

## Como funciona
A central da caixinha (`ct/multimidia.py`, `ponte_inicia`) escuta em `http://<ip-da-caixinha>:8097`:
`POST /tocar {chave, video, t, titulo}` e `POST /controle {chave, acao: play|next|previous}`.
O vídeo entra logo depois da música atual na fila do YT Music e toca na hora; depois pula para `t`.
