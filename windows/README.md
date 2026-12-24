# Caixinha Plugin Windows 1.0 (beta)

App para o Windows que conversa com a [Caixinha 2.0](../docs/caixinha-2.md): câmeras, casa, música, arquivos e o mouse e o
teclado do PC passando para a tela dela. Também funciona **sem caixinha**, só com o Home Assistant e o Frigate. Com a caixinha pareada, as luzes vêm dela, e o Home Assistant não é usado.

> **Beta.** Só foi usado num único PC (Windows 11) e só funciona com a caixinha **2.0 beta**.

## O que faz

- **Câmeras:** ao vivo com pouco atraso, histórico com linha do tempo e zoom, vídeo solto por cima de tudo e aviso quando
  o Frigate detecta algo.
- **Casa:** os aparelhos da casa num deck que você arruma, pela caixinha ou pelo Home Assistant. Com a caixinha dá para adicionar um aparelho Tuya por QR, dar nome, trocar, substituir e tirar; quem faz é ela, e as chaves nunca vêm para o PC. Sem ela, o nome muda só no PC.
- **Teclado e mouse:** passe pela borda da tela e continue na caixinha. `Ctrl+Shift+F11` liga e desliga a passagem.
- **Caixinha:** ver e controlar a tela ao vivo, som, Bluetooth, rede e Ajustes.
- **Arquivos:** ver, enviar, baixar, renomear e apagar os arquivos da caixinha, com Lixeira. O FTP liga e desliga por aqui.
- **Terminal (SSH):** vem desligado. Entra só com uma chave criada neste PC, por um tempo que você escolhe.
- **Assistente de voz:** falar com ele pelo PC, por botão, atalho ou **pelo nome** (desligado de início; o microfone só manda som quando alguém fala, para o servidor de IA da casa). O nome precisa existir no servidor de palavra de ativação (`hey_quiron` ou `kronos`).
- **Sem caixinha:** nos Ajustes, para câmeras e casa apenas. Teclado e mouse, tela ao vivo e chamar pelo nome param de verdade.
- **Aparência:** segue o papel de parede e as cores da caixinha, com o fundo animado. Dá para usar as cores do Windows.
- **Extensão do navegador:** o app já traz a "Tocar na Caixinha" e a mantém atualizada.

## Instalar

1. Baixe o `.zip` na página de [versões](https://github.com/JeanMB2003/caixinha-multimidia/releases) e extraia numa pasta.
2. Abra `Caixinha.exe`. O arquivo **não é assinado**, então o Windows pode mostrar um aviso.
3. Deixe a tela da caixinha ligada. No app, digite o endereço dela e depois o código que aparece na tela da caixinha.

## Montar pelo código

Com o Node.js 22 ou mais novo:

```powershell
npm install
npm start          # roda direto da pasta
npm run teste      # testes
node monta.js      # monta a pasta pronta, com o Caixinha.exe
```

O teclado e o mouse usam `nativo/entrada.cs`, compilado pelo `monta.js` com o compilador que já vem no Windows.

## O que falta

- Instalador e atualização automática: o app avisa que há versão nova, mas a troca é à mão.
- Assinatura do programa.
- Arrastar arquivos do app para outras janelas do Windows.
- Abrir pastas da rede ou pen drive da caixinha.
- Modo Música.
- Pouco testado com mais de um monitor e com escala diferente de 100%.

## Segurança

- A conversa com a caixinha é cifrada, e o app só aceita o certificado que viu ao parear.
- Tokens ficam em `%APPDATA%\Caixinha`, protegidos pela conta do Windows. Nada disso vem neste repositório.
- Os papéis de parede são do ChromeOS (Google) e não vêm aqui: o app baixa cada um na primeira vez.
