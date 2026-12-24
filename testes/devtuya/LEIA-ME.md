# Tela nova do Tuya Local

Feita a partir do mockup aprovado. Fica em `ct/opt/caixinha2/qml/devtuya`.

## Pôr um recurso novo

| O motor ganhou | O que fazer na tela |
|---|---|
| opção de câmera (`camera`: `dp`, `nome`, `k`, `v`, `opcoes`, `aviso`) | nada: aparece em "Mais opções". Nome bonito e grupo: `Tipos.js`, `CAM_TEXTOS` e `CAM_GRUPOS`. Quadro grande: `CAM_QUADROS` e a posição em `CAM_ORDEM` |
| medida nova numa tomada (`funcoes`, `k: "le"`) | nada: vira uma caixinha em "Consumo agora" |
| função que liga e desliga (`k: "liga"`, sem `tecla`) | nada: vira uma linha com chave |
| controle de outro jeito (`k` novo) | desenhar em `TelaAparelho.qml` ou, na câmera, em `Opcao.qml` |
| tipo de aparelho | uma linha em `TIPOS`, no `Tipos.js`, e o grupo dele em `TelaLista.qml` |
| tela | arquivo `TelaX.qml` começando com `Tela { }` e uma linha em `telas`, no `Pagina.qml` |

## Peças
`Tela` (título, voltar, rolagem, botões embaixo), `Folha` (painel que sobe), `Quadro` (aparelho que acende), `Teclas`, `Opcao`, `Arrasta`, `Faixa`, `Nomes`, `Recado`, `Secao`, `Pequeno`, `Marca`, `Girar`, `Imagem`, `LadoCam` (imagem e controles, lado a lado com a tela deitada).

## Testar
`PROXMOX=<endereço> bash testes/devtuya/tudo.sh <pasta das fotos>` roda sete provas na tela virtual da 113, uma por vez, com aparelhos de mentira. Uma só: `testes/devtuya/leva.sh <pasta> passos3.py 1280x720`. Pedir a vez ao Supervisor antes.
- `passos`: lista, interruptor, lâmpada, câmera e posições. `passos2`: adicionar, à mão, substituir, lista vazia.
- `passos3`: tomada, cortina, "Outro", sensor, imagem da câmera, teclado, troca com várias teclas, sem contato. `passos4`: sair no meio.
