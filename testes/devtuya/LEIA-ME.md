# Os aparelhos dentro da Casa

Feita a partir do mockup aprovado. Fica em `ct/opt/caixinha2/qml/devtuya` e só abre por dentro da Casa (`qml/casa/Painel.qml`). O app Tuya Local, separado, saiu em 24/12/2026.

## Pôr um recurso novo

| O motor ganhou | O que fazer na tela |
|---|---|
| opção de câmera (`camera`: `dp`, `nome`, `k`, `v`, `opcoes`, `aviso`) | nada: aparece em "Mais opções". Nome bonito e grupo: `Tipos.js`, `CAM_TEXTOS` e `CAM_GRUPOS`. Quadro grande: `CAM_QUADROS` e a posição em `CAM_ORDEM` |
| medida nova numa tomada (`funcoes`, `k: "le"`) | nada: vira uma caixinha em "Consumo agora" |
| função que liga e desliga (`k: "liga"`, sem `tecla`) | nada: vira uma linha com chave |
| controle de outro jeito (`k` novo) | desenhar em `TelaAparelho.qml` ou, na câmera, em `Opcao.qml` |
| tipo de aparelho | uma linha em `TIPOS`, no `Tipos.js` |
| tela | arquivo `TelaX.qml` começando com `Tela { }` e uma linha em `telas`, no `Pagina.qml` |

## Peças
`Tela` (título, voltar, rolagem, botões embaixo), `Folha` (painel que sobe), `Quadro` (aparelho que acende), `Teclas`, `Opcao`, `Arrasta`, `Faixa`, `Nomes`, `Recado`, `Secao`, `Pequeno`, `Marca`, `Girar`, `Imagem`, `LadoCam` (imagem e controles, lado a lado com a tela deitada).

## Testar
`PROXMOX=<endereço> bash testes/devtuya/tudo.sh <pasta das fotos>` roda as provas na tela virtual da 113, uma por vez, com aparelhos de mentira; se outra tela estiver aberta, espera. Algumas só: `tudo.sh <pasta> "passos_unida 1280x720"`. Pedir a vez ao Supervisor antes.
- `passos_unida`: avisos, cortina, medidor, tecla, ajustes, adicionar até o fim e tirar. `passos_unida2`: cadastro aberto no computador, substituir e desfazer, posições, central e motor caído.
- `passos_unida3`: interruptor, lâmpada, fora do ar, câmera inteira, teclado e sair no meio. `passos_unida4`: erros do cadastro, teclas repetidas, aparelho parecido e a Casa vazia.
- `passos_codigo`: o código do app do Windows diz se é só para a Casa.
- `passos_portao`: abrir e fechar portão só no segundo toque.
- `passos_casa`, `2` e `3`: Tudo, busca, filtros, deck, janela solta e página do início.
- Os atalhos do app antigo, no PC: `python testes/atalhos/prova.py`.
