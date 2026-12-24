const { contextBridge, ipcRenderer, webUtils } = require('electron');
const chama = (c) => (...a) => ipcRenderer.invoke(c, ...a);
contextBridge.exposeInMainWorld('app', {
  estado: chama('estado'), config: chama('config'), eventos: chama('eventos'), foto: chama('foto'), ptz: chama('ptz'),
  pip: chama('pip'), pausar: chama('pausar'), testarAlerta: chama('testarAlerta'), abrir: chama('abrir'), fecharPip: chama('fecharPip'), segurar: chama('segurar'), pipTroca: chama('pipTroca'), pipReplay: chama('pipReplay'), telaCheia: chama('telaCheia'), monitores: chama('monitores'), programas: chama('programas'), progIcone: chama('progIcone'), progAbre: chama('progAbre'),
  casa: chama('casa'), casaBusca: chama('casaBusca'), casaToca: chama('casaToca'), casaLuz: chama('casaLuz'), haEntrar: chama('haEntrar'), haSair: chama('haSair'),
  cxProcura: chama('cxProcura'), cxCodigo: chama('cxCodigo'), cxPareia: chama('cxPareia'), cxSair: chama('cxSair'), cxComando: chama('cxComando'), cxApps: chama('cxApps'), cxSistema: chama('cxSistema'), cxWifi: chama('cxWifi'), cxPapel: chama('cxPapel'), cxPapelMini: chama('cxPapelMini'), cxPapelFoto: chama('cxPapelFoto'), cxTexto: chama('cxTexto'), cxFtp: chama('cxFtp'), cxServicos: chama('cxServicos'), cxAjustes: chama('cxAjustes'), cxPrefs: chama('cxPrefs'), abreEvento: chama('abreEvento'), avisoVer: chama('avisoVer'), areaTexto: chama('areaTexto'),
  ctlVai: chama('ctlVai'), ctlToque: chama('ctlToque'), ctlEscreve: chama('ctlEscreve'), telaAbre: chama('telaAbre'), telaFecha: chama('telaFecha'), telaJanela: chama('telaJanela'), telaTamanho: chama('telaTamanho'), lanMouse: chama('lanMouse'), lanMouseImporta: chama('lanMouseImporta'), pipLugar: chama('pipLugar'),
  ouveTela: (f) => { ipcRenderer.on('tela', (_e, x) => f(x)); },
  tema: chama('tema'), temaFoto: chama('temaFoto'), exporta: chama('exporta'), fotoGravada: chama('fotoGravada'), gravacoes: chama('gravacoes'), horasGravadas: chama('horasGravadas'), abrePasta: chama('abrePasta'), haNome: chama('haNome'), copia: chama('copia'),
  cxIcone: chama('cxIcone'), cxPessoas: chama('cxPessoas'), voz: chama('voz'), vozPoe: chama('vozPoe'), conversa: chama('conversa'), vozChama: chama('vozChama'), nomeAudio: chama('nomeAudio'), nomeSit: chama('nomeSit'), nomeNivel: chama('nomeNivel'), vozAudio: chama('vozAudio'), vozFecha: chama('vozFecha'), arqPC: chama('arqPC'), arqPasta: chama('arqPasta'), arqAbre: chama('arqAbre'), arqCx: chama('arqCx'), arqCopia: chama('arqCopia'), arqPara: chama('arqPara'), arqMini: chama('arqMini'), arqVe: chama('arqVe'), ssh: chama('ssh'), sshAbre: chama('sshAbre'), extensao: chama('extensao'), extAbre: chama('extAbre'), extProcura: chama('extProcura'), cfgSalva: chama('cfgSalva'), cfgVolta: chama('cfgVolta'), casaImporta: chama('casaImporta'), appProcura: chama('appProcura'), atalho: chama('atalho'),
  caminhoDe: (f) => webUtils.getPathForFile(f),
  link: chama('link'), flut: chama('flut'),
  ouve: (f) => { ipcRenderer.on('novidade', (_e, x) => f(x)); },
});
