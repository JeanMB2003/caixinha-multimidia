# Extensão "Tocar na Caixinha" (Chrome / Edge)

Manda o vídeo ou a música que está aberta no **YouTube** ou no **YouTube Music** do PC para tocar no
YouTube Music da caixinha, **no mesmo ponto em que estava**. O PC fica mudo e pausado.

Os arquivos estão em [`extensao-caixinha/`](../extensao-caixinha). É uma extensão Manifest V3, carregada
sem compactação, e não vai para a loja do Chrome.

## Instalar

1. Baixe esta pasta `extensao-caixinha` para o PC: clone o repositório ou use "Download ZIP" e extraia.
2. Abra `chrome://extensions` (ou `edge://extensions`) e ligue o **Modo do desenvolvedor**.
3. Clique em **Carregar sem compactação** e escolha a pasta `extensao-caixinha`.
4. A página de opções abre. Preencha:
   - **Endereço:** o IP da caixinha, por exemplo `192.168.0.104`;
   - **Chave:** a chave da ponte, que aparece na caixinha em **Ajustes › Sistema** (informações) e no app
     **Conexões**. Ela fica em `/var/lib/multimidia/ponte.chave` e é gerada sozinha na primeira vez.
5. Clique em **Salvar e testar**. Deve aparecer "Salvo. A caixinha respondeu e a chave está certa."

## Usar

A extensão funciona como um **interruptor**:

- **Ativada**, com o selo azul "ON" no ícone: todo vídeo que você abrir no YouTube ou no YT Music vai direto
  para a caixinha, no ponto em que está, e **nada toca no PC**.
- **Desativada:** a extensão não faz nada e o PC toca normal.

Há três jeitos de ligar e desligar:
- o botão **Caixinha**, que flutua no canto do player;
- um clique no ícone da extensão;
- o atalho **Alt+Shift+C**.

Com o **botão direito num link de vídeo**, a opção **Tocar na Caixinha** manda só aquele vídeo, mesmo com a
extensão desativada.

## Como funciona

A interface da caixinha (`ponte_inicia`, em `ct/opt/multimidia/multimidia.py`) escuta em
`http://<caixinha>:8097`:

| Pedido | O que faz |
|---|---|
| `GET /status` | Responde `{"ok": true, "nome": "Caixinha"}`, usado no "Salvar e testar" |
| `POST /tocar {chave, video, t, titulo}` | Põe o vídeo logo depois da música atual na fila do YT Music, toca e pula para `t` segundos. Se for a mesma música, só pula |
| `POST /controle {chave, acao}` | `play` (alterna tocar/pausar), `next` ou `previous` a partir do PC |

O YT Music da caixinha precisa do plugin **API Server** ligado, em `127.0.0.1:26538`.
Sem a chave certa, a ponte recusa o pedido.

## Arquivos

| Arquivo | Para quê |
|---|---|
| `manifest.json` | Permissões (storage, menu de contexto, notificações), atalho e scripts |
| `background.js` | Fala com a caixinha, cuida do interruptor, do menu do botão direito e do atalho |
| `content.js` / `content.css` | Dentro do YouTube: o botão flutuante, deixa o player mudo e pausado e lê o tempo atual |
| `opcoes.html` / `opcoes.js` | Endereço e chave da caixinha |
| `icone32.png`, `icone128.png` | Ícones |

## Problemas comuns

- **A caixinha não responde:** confira o IP e se o PC alcança a porta 8097 da caixinha.
- **"A chave está errada":** copie de novo a chave em Ajustes. Se ela foi trocada, cole a nova nas opções.
- **Abre na caixinha mas não toca:** abra o YouTube Music na caixinha uma vez e confira o plugin API Server.
