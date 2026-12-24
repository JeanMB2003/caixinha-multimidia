# Caixinha Web

A tela inicial da caixinha 2.0 numa página da rede da casa, porta 8090, para computador e celular.

- Código: `ct/opt/caixinha-web`. Serviço: `ct/etc/systemd/system/caixinha-web.service`.
- Só atende endereços da rede local e pede PIN, ou um código de 6 números mostrado na tela da caixinha.
- Sem HTTPS: não abrir para a internet.
- Roda com usuário temporário. Os tokens ficam no servidor e nunca vão para o navegador.
- Contêineres e máquinas: ligar, desligar, reiniciar e forçar parada, com pergunta antes. O da própria caixinha só reinicia. Não apaga contêiner nem desliga o servidor.

## Ligar pela primeira vez

O instalador ainda não põe a Caixinha Web sozinho. Depois de copiar os arquivos, dentro do contêiner:

```sh
install -d -m 700 /etc/caixinha-web
(umask 077; python3 -c 'import secrets; print("%08d" % secrets.randbelow(10**8))' > /etc/caixinha-web/pin)
systemctl daemon-reload
systemctl enable --now caixinha-web
```

Ler o PIN: `cat /etc/caixinha-web/pin`. Desligar: `systemctl disable --now caixinha-web`.
Mudou algo em Conexões: `systemctl restart caixinha-web` (os tokens são lidos ao ligar).

## Testar

`python testes/caixinha_web.py`: usa casa e caixinha de mentira, não aciona nada de verdade.

## Casa

As luzes vêm direto do motor Tuya da caixinha (`dispositivos.service`), sem o Home Assistant.

- "Tudo": busca por nome ou cômodo, filtros (Tudo, Luzes, Tomadas, Ligados) e os cômodos lado a lado. Tocar no nome do cômodo mostra só ele. "Tomadas" só aparece quando há alguma.
- "Meu deck": música, controles da câmera e os aparelhos escolhidos no lápis. Começa com os do deck da caixinha (só lido); depois de mexer, vale a escolha feita aqui, guardada no `arrumacao.json` da página.
- Câmera do Tuya Local: só controle, sem imagem (a imagem fica na página Câmeras). Tocar abre girar, posições, holofote, sirene, privado e as outras opções que o motor conta. O servidor só aceita o que está nessa lista e confere o valor; ligar a sirene e o modo privado pede um segundo toque, desligar as detecções pergunta antes, e o servidor recusa sem isso. Criar e mudar posições fica no Tuya Local.
- Luzes: ligar, apagar e brilho, com confirmação do aparelho. São guardadas pelo `num`: renomear ou substituir o aparelho não perde a luz.
- Segurar, botão direito ou a paleta abre a página da luz: brilho, temperatura, cor, nome e atalho no início, como na tela da caixinha. As contas são as de `/opt/multimidia/casa_local.py`, que precisa estar instalado.
- Nome: o lápis ao lado de "Casa" (ou o da página da luz) troca o nome no próprio motor, então vale na casa toda.
- Tomadas: ligar e desligar, com confirmação, pelo mesmo pedido das luzes. "Apagar as N" não mexe nelas. Portões, energia e sensores: o motor ainda não tem, e a página não mostra.
- O jeito antigo, pelo Home Assistant, saiu; está no histórico do git (`02c8de9`).
- Prova (Linux): `python3 testes/casa_motor.py`. Com uma porta no fim, deixa a página aberta 3 minutos.

### Aparelhos na Casa
- Botão + no alto da Casa: código do app Tuya, QR, escolher os achados, tipo, nome e cômodo. Aparelho novo entra só em Tudo.
- Engrenagem na janela do aparelho: nome, cômodo, outros jeitos de falar, tipo, Meu deck, substituir e tirar. Fora do ar, o toque abre o que fazer.
- Cortina, portão, medidor e câmera aparecem em Tudo, com os filtros Câmeras e Cortinas. A setinha dobra o cômodo só naquele navegador. A imagem da câmera só aparece ao guardar uma posição.
- Rotas: `GET /api/aparelhos` (espera novidade por até 20 s), `POST /api/aparelhos` e `POST /api/cortina`, só com a página aberta pelo PIN. Todo navegador com o PIN pode cadastrar: não há níveis de acesso. `/pc/aparelhos` continua só do PC; a Web usa `aparelhos_pc.py` direto no motor.
- Substituir, tirar, apagar posição e mexer no portão pedem `sim` no servidor também. Parar o portão vai direto. A chave do aparelho não sai do motor.
- Um cadastro por vez; sair da página cancela o cadastro daquela entrada.
- Precisa do `/opt/caixinha-bt/aparelhos_pc.py`: instale a caixinha antes da Web.
- Prova: `python3 testes/casa_unida_web.py` no Linux; com uma porta, abre a página com a casa de mentira.

## Início

Os widgets ficam numa grade (24 colunas na tela larga, 8 em pé), cada formato com o seu arranjo. O arranjo fica em `/var/lib/caixinha-web/arrumacao.json` e vale para todos os aparelhos.

## Câmeras

- Tudo passa pelo servidor: o navegador nunca fala com o Frigate.
- Girar e zoom vão pelo MQTT (`frigate/<câmera>/ptz`). Se o navegador some, o servidor manda parar em 1,5 s.
- As gravações são H.265. O servidor troca a etiqueta `hev1` por `hvc1`, exigida pelo iPhone. Navegador que não toca mostra foto a foto.
- Para ver, até 130 s por vez; para baixar, até 30 minutos.
- Não há som ao vivo.
- Aviso na hora: o servidor ouve `frigate/events` no MQTT da caixinha e a página, aberta e na frente, mostra um recado com a foto. Segue os ajustes da caixinha (o que avisar, Não perturbe, repetição). Ligar e o som são de cada aparelho, no painel. Com a página fechada não avisa: o navegador exige HTTPS.

## Links

Uma lista só para a caixinha, a Web e o app do Windows. A Web lê o `links.json` da caixinha e pede as mudanças em `127.0.0.1:8095/links` (mesmo contrato de `/pc/links`, `v: 2`); o serviço não escreve em `/var/lib/multimidia`. Caixinha antiga ou sem resposta: a lista aparece e a mudança é recusada com aviso.

O que só existia na Web entra uma vez com `juntar`; depois o arquivo antigo vira `links.json.antes` e não é mais lido.

## Música

A busca usa o YT Music já aberto na caixinha (`ytbuscar`, `yttocar`, `ytfila`), o mesmo caminho da telinha.
