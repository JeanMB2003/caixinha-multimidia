"""Prova do "Substituir aparelho" com aparelhos de mentira: numero proprio, migracao, os 4 casos, desfazer, reinicio. Roda ao lado de falso.py."""
import json, os, shutil, socket, subprocess, sys, time
B='/tmp/disp'; D=B+'/pt'; so=D+'/m.sock'; f=D+'/aparelhos.json'; K='abcdefghij012345'
shutil.rmtree(D,ignore_errors=True); os.makedirs(D,0o700)
for x in ('escaneou','novos','chaveboa'):
    if os.path.exists(B+'/'+x): os.unlink(B+'/'+x)
open(B+'/escaneou','w').close(); open(B+'/novos','w').close()
sys.path[:0]=[B]
import hashlib
sha=lambda i: hashlib.sha256(i.encode()).hexdigest()[:12]
def ap(i,nome,cat,tipo,prod='',**k): return dict(id=i,chave=K,nome=nome,categoria=cat,produto=prod,modelo='',local=True,central=False,tipo=tipo,**k)
I,L,E_=sha('id-interruptor-1'),sha('id-lampada-001'),sha('id-chave-errada')
# arquivo no formato que esta hoje na caixinha: sem numero nenhum
velho={I:ap('id-interruptor-1','Interruptor da frente','kg','int','key5ckdnys3pqgec',pronto=True,teclas={'1':{'nome':'Garagem','area':'Garagem','uso':'luz'},'2':{'nome':'Churrasqueira','area':'Quintal'},'3':{'nome':'Corredor','area':'Sala','apelidos':['Passagem']},'4':{'nome':'Jardim','area':'Quintal'}}),
       L:ap('id-lampada-001','Lâmpada do quarto','dj','lam','keytg5kq8gvkv9dh',pronto=True,area='Quarto'),E_:{**ap('id-chave-errada','Cozinha','kg','int',pronto=True,area='Cozinha',teclas={'1':{'area':'Pia'}}),'chave':'0'*16}}
json.dump(velho,open(f,'w')); ruim=0; tudo=b''
def v(n,ok,x=''):
    global ruim
    ruim+=not ok; print('ok    ' if ok else 'FALHOU',n,x)
def sobe():
    global s,b,e
    p=subprocess.Popen([sys.executable,B+'/falso.py'],env={**os.environ,'DISP_DADOS':D,'DISP_SOQUETE':so,'TUYA_CLIENTE':'x'},stdout=subprocess.DEVNULL,stderr=open(D+'/err','a'))
    for _ in range(80):
        time.sleep(.1)
        try: s=socket.socket(socket.AF_UNIX); s.connect(so); break
        except OSError: pass
    s.settimeout(.2); b=b''; e={}; return p
def le(cond=lambda e:False,t=6):
    global b,e,tudo
    fim=time.time()+t
    while time.time()<fim:
        if e and cond(e): return True
        try: d=s.recv(65536)
        except TimeoutError: continue
        tudo+=d; b+=d; *l,b=b.split(b'\n')
        for x in l:
            e=json.loads(x)['estado']
            if cond(e): return True
    return False
def m(faz,**k): s.sendall((json.dumps(dict(faz=faz,**k))+'\n').encode())
def o(a,op,**k): c=socket.create_connection(('127.0.0.1',16700)); c.sendall(json.dumps(dict(ap=a,o=op,**k)).encode()); r=json.loads(c.recv(9999)); c.close(); return r
q=lambda r: next(x for x in e['meus'] if x['ref']==r)
lz=lambda r: {x['nome']:x for x in q(r)['luzes']}
disco=lambda: json.load(open(f))
def qr(r): m('qr',codigo='abc123',lugar=r); return le(lambda e:e['fase'] in ('achados','trocado'),8)
A=lambda n: next(x for x in e['achados'] if x['nome']==n)
def escolhe(n): m('escolhe',novo=A(n)['ref']); return le(lambda e:e['fase']=='confere' and e['troca'].get('ligado') and e['troca'].get('mapa'))
p=sobe()
try:
    # 1 migracao
    v('migra: todos ligam',le(lambda e:all(x['ligado'] for x in e['meus'] if x['ref']!=E_) and all(x['luzes'] for x in e['meus'] if x['ref']!=E_)))
    n0={k:x['num'] for k,x in lz(I).items()}; nl=lz(L)['Lâmpada do quarto']['num']; d=disco()
    v('migra: mesmos aparelhos, nomes, comodos e teclas',set(d)==set(velho) and all(d[r][k]==velho[r][k] for r in velho for k in velho[r] if k!='teclas') and all(d[I]['teclas'][t][k]==c[k] for t,c in velho[I]['teclas'].items() for k in c))
    v('cada tecla tem numero, sem repetir',len(set(n0.values())|{nl})==5 and all(len(x)==12 for x in n0.values()),list(n0))
    v('migra: numero mesmo sem nunca ter ligado',len(disco()[E_]['teclas']['1'].get('num',''))==12 and disco()[E_]['teclas']['1']['area']=='Pia')
    from luzes import das
    casa=lambda: sorted((x['nome'],x['area'],x['ligado']) for x in das(e) if x['ligado']); q0=casa(); v('Quiron sabe da luz fora do ar',[(x['nome'],x['area']) for x in das(e) if not x['ligado']]==[('Cozinha','Pia')]); v('Quiron ve as luzes',[x[0] for x in q0]==['Churrasqueira','Corredor','Garagem','Jardim','Lâmpada do quarto'],q0)
    p.terminate(); p.wait(); p=sobe(); le(lambda e:e['meus'] and all(x['ligado'] for x in e['meus'] if x['ref']!=E_)); v('reinicio: numeros iguais',{k:x['num'] for k,x in lz(I).items()}==n0 and lz(L)['Lâmpada do quarto']['num']==nl)
    n=len(o('id-interruptor-1','x')[0]); m('manda',num=n0['Corredor'],v=True); le(lambda e:any(z['nome']=='Corredor' and z['v'] for z in q(I)['funcoes'])); v('manda pelo numero da luz',o('id-interruptor-1','x')[0][n:]==[{'3':True}])
    m('configura',ref=I,teclas={'1':{'apelidos':' Balcão ,  bancada;balcão, '}}); m('configura',ref=L,teclas={'20':{'apelidos':['cabeceira']}}); le(lambda e:lz(L)['Lâmpada do quarto']['apelidos'] and lz(I)['Garagem']['apelidos'])
    from luzes import acha
    v('apelidos limpos e o Quiron acha por eles',lz(I)['Garagem']['apelidos']==['Balcão','bancada'] and [x['nome'] for x in acha('luz do balcao',das(e))[0]]==['Garagem'] and [x['nome'] for x in acha('cabeceira',das(e))[0]]==['Lâmpada do quarto'])
    # quem guarda o numero da luz (Alexa, Quiron) nao pode perder a ligacao
    CONTRATO={'num','nome','area','apelidos','uso','dp','ligado','v'}; v('formato: nenhum campo da lista de luzes sumiu',all(CONTRATO<=set(x) for a in e['meus'] for x in a['luzes']))
    g=lz(I)['Garagem']; m('configura',ref=I,teclas={'1':{'nome':'Portão velho','area':'Rua'}}); le(lambda e:'Portão velho' in lz(I)); x=lz(I)['Portão velho']
    v('renomear e mudar de comodo: mesmo numero e apelidos',(x['num'],x['apelidos'],x['area'])==(g['num'],g['apelidos'],'Rua'))
    m('configura',ref=I,teclas={'1':{'nome':'Garagem','area':'Garagem'}}); le(lambda e:'Garagem' in lz(I))
    p.terminate(); p.wait(); d=disco(); d[I]['campo_de_outra_versao']=1; json.dump(d,open(f,'w')); antes={(l['num'],tuple(l['apelidos'])) for r in (I,L) for l in q(r)['luzes']}
    p=sobe(); le(lambda e:e['meus'] and all(x['ligado'] for x in e['meus'] if x['ref']!=E_)); v('atualizar o app: numeros e apelidos iguais, sem perder dado',{(l['num'],tuple(l['apelidos'])) for r in (I,L) for l in q(r)['luzes']}==antes and disco()[I]['campo_de_outra_versao']==1)
    # 2 a mesma, pareada de novo
    v('chave velha aparece como erro',le(lambda e:'chave' in q(E_)['texto'],10)); open(B+'/chaveboa','w').close(); qr(E_)
    v('mesma: resolve sozinha',e['fase']=='trocado' and e['troca']=={'ref':E_,'mesma':True},e['fase']); v('mesma: liga e mantem nome e comodo',le(lambda e:q(E_)['ligado'] and q(E_)['luzes']) and q(E_)['nome']=='Cozinha' and q(E_)['area']=='Cozinha' and not q(E_)['trocado']); m('cancela'); le(lambda e:e['fase']=='')
    # 3 outra igual
    o('id-lampada-001','some'); le(lambda e:not q(L)['ligado']); v('sem parecido: nao sugere',not q(L)['sugere'])
    o('id-lampada-002','aparece',produto='keytg5kq8gvkv9dh'); v('sugere a parecida, depois de um tempo',le(lambda e:q(L)['sugere'],8))
    o('id-lampada-bra','aparece',produto='x'); o('id-inter-tres1','aparece',produto='y'); qr(L)
    v('motivos de quem nao serve',{k:A(k)['motivo'] for k in ('Lâmpada do quarto','Interruptor da frente','Sensor de porta','Botão do corredor','Cortina do quarto','Lâmpada nova')}=={'Lâmpada do quarto':'É o aparelho antigo','Interruptor da frente':'Já está em uso aqui','Sensor de porta':'Não aceita ligação direta','Botão do corredor':'Fica atrás de uma central','Cortina do quarto':'É outro tipo de aparelho','Lâmpada nova':''},A('Lâmpada nova')['igual'])
    m('escolhe',novo=A('Interruptor da frente')['ref']); le(t=.6); v('nao aceita um em uso',e['fase']=='achados')
    escolhe('Lâmpada nova'); v('confere: igual, nada falta',e['troca']['falta']==[] and e['troca']['tem']==['Brilho','Tom','Cor'],e['troca'])
    m('prova',dp='20',v=True); le(lambda e:'20' in e['troca'].get('acesas',[])); m('prova',dp='22',v=True); m('prova',dp='99',v=True); m('prova',dp='20',v='x'); le(t=.6); v('teste acende so o novo',o('id-lampada-002','x')[0]==[{'20':True}] and disco()[L]['id']=='id-lampada-001')
    m('escolhe'); v('volta para a escolha sem trocar',le(lambda e:e['fase']=='achados') and disco()[L]['id']=='id-lampada-001'); escolhe('Lâmpada nova'); m('troca')
    v('outra: troca feita',le(lambda e:e['fase']=='trocado' and q(L)['ligado']) and disco()[L]['id']=='id-lampada-002'); v('outra: mesmo numero, nome e comodo',lz(L)['Lâmpada do quarto']['num']==nl and q(L)['area']=='Quarto' and q(L)['trocado'] and casa()==q0+[] or [x[:2] for x in casa() if x[0]!='Cozinha']==[x[:2] for x in q0],casa())
    p.terminate(); p.wait(); p=sobe(); o('id-lampada-001','some'); o('id-lampada-002','aparece',produto='z'); v('outra: vale depois de reiniciar',le(lambda e:q(L)['ligado'] and q(L)['luzes']) and lz(L)['Lâmpada do quarto']['num']==nl)
    m('configura',ref=L,nome='Abajur'); le(lambda e:q(L)['nome']=='Abajur'); m('desfaz',ref=L); le(lambda e:not q(L)['trocado']); v('desfazer: volta o antigo, fica o nome de agora',disco()[L]['id']=='id-lampada-001' and 'antes' not in disco()[L] and q(L)['nome']=='Abajur' and disco()[L]['teclas']['20']['num']==nl)
    # 4 a nova faz menos
    o('id-lampada-bra','aparece',produto='x'); o('id-inter-tres1','aparece',produto='y'); o('id-lampada-002','aparece',produto='z'); qr(L); escolhe('Lâmpada branca'); v('menos: avisa que falta cor',e['troca']['falta']==['cor'],e['troca']['tem'])
    # reinicio no meio
    p.terminate(); p.wait(); p=sobe(); o('id-lampada-001','some'); le(lambda e:e['meus']); v('reinicio no meio: nada trocado',e['fase']=='' and e['troca']=={} and disco()[L]['id']=='id-lampada-001')
    o('id-lampada-bra','aparece',produto='x'); o('id-inter-tres1','aparece',produto='y'); qr(L); escolhe('Lâmpada branca'); m('troca'); v('menos: troca mesmo assim',le(lambda e:e['fase']=='trocado' and q(L)['ligado']) and [z['k'] for z in q(L)['funcoes']]==['liga','brilho','tom'] and lz(L)['Abajur']['num']==nl); m('cancela')
    # 5 interruptor com menos teclas
    o('id-interruptor-1','some'); le(lambda e:not q(I)['ligado']); qr(I); escolhe('Interruptor novo'); t=e['troca']; v('teclas: sugere as mesmas e uma fica sem',t['teclas']==['1','2','3'] and [t['mapa'][n0[k]] for k in ('Garagem','Churrasqueira','Corredor','Jardim')]==['1','2','3',''])
    x=dict(zip((n0[k] for k in ('Garagem','Churrasqueira','Corredor','Jardim')),('1','1','3','')))
    m('troca',mapa=x); v('teclas: nao aceita duas luzes na mesma',le(lambda e:'diferente' in e['erro']) and disco()[I]['id']=='id-interruptor-1')
    for z in ({**x,n0['Churrasqueira']:'9'},{n0['Garagem']:'1'}): m('troca',mapa=z)
    le(t=.6); v('teclas: nem tecla que nao existe, nem luz esquecida',disco()[I]['id']=='id-interruptor-1')
    x=dict(zip((n0[k] for k in ('Garagem','Churrasqueira','Corredor','Jardim')),('2','','1','3'))); m('troca',mapa=x); le(lambda e:e['fase']=='trocado' and q(I)['ligado'])
    v('teclas: cada luz foi para a sua',{k:(y['num'],y['dp']) for k,y in lz(I).items()}=={'Garagem':(n0['Garagem'],'2'),'Corredor':(n0['Corredor'],'1'),'Jardim':(n0['Jardim'],'3'),'Churrasqueira':(n0['Churrasqueira'],'')}); g=next(y for y in das(e) if y['nome']=='Garagem')
    v('teclas: apelido vai junto com a luz',lz(I)['Garagem']['apelidos']==['Balcão','bancada'] and lz(I)['Corredor']['apelidos']==['Passagem'] and [x['dp'] for x in acha('balcao',das(e))[0]]==['2'])
    v('teclas: Quiron acende a luz na tecla nova',(g['dp'],g['area'])==('2','Garagem') and not any(y['nome']=='Churrasqueira' and y['ligado'] for y in das(e))); m('manda',ref=g['ref'],dp=g['dp'],v=True); m('manda',num=n0['Jardim'],v=True); m('manda',num=n0['Churrasqueira'],v=True); le(t=.8); v('teclas: comandos certos',o('id-inter-tres1','x')[0]in ([{'2':True},{'3':True}],[{'2':True,'3':True}]),o('id-inter-tres1','x')[0])
    m('cancela'); m('configura',ref=I,teclas={'2':{'nome':'Portaria'}}); le(lambda e:'Portaria' in lz(I)); m('desfaz',ref=I); le(lambda e:not q(I)['trocado']); d=disco()[I]
    v('teclas: desfazer devolve as quatro, com o nome de agora',{t:(c['num'],c['nome']) for t,c in d['teclas'].items()}=={'1':(n0['Garagem'],'Portaria'),'2':(n0['Churrasqueira'],'Churrasqueira'),'3':(n0['Corredor'],'Corredor'),'4':(n0['Jardim'],'Jardim')} and not d.get('espera') and d['id']=='id-interruptor-1')
    # antigo reaproveitado em outro lugar
    qr(I); escolhe('Interruptor novo'); m('troca'); le(lambda e:e['fase']=='trocado'); m('cancela'); le(lambda e:e['fase']==''); o('id-interruptor-1','aparece'); m('qr',codigo='abc123'); le(lambda e:e['fase']=='achados',8); m('guarda',refs=[A('Interruptor da frente')['ref']]); le(lambda e:len(e['meus'])==4)
    v('antigo volta como outro aparelho, com numero novo',len(e['meus'])==4 and len({x['ref'] for x in e['meus']})==4 and q(I)['luzes'][0]['num']==n0['Garagem']); m('desfaz',ref=I); v('nao desfaz se o antigo esta em outro lugar',le(lambda e:'em uso' in e['erro']) and disco()[I]['id']=='id-inter-tres1')
    m('esquece',ref=I,num=n0['Jardim']); v('esquece a luz sem tecla',le(lambda e:'Jardim' not in lz(I)))
    m('qr',codigo='abc123',lugar=I); le(lambda e:e['fase']=='achados',8); m('tira',ref=I); v('tirar no meio da troca cancela',le(lambda e:e['fase']=='' and len(e['meus'])==3)); m('troca'); m('escolhe',novo='x'); m('desfaz',ref='x'); m('qr',codigo='abc123',lugar='naoexiste'); v('pedidos fora de hora nao derrubam',le(lambda e:e['fase']=='achados' and e['troca']=={},8))
    v('arquivo so do dono',oct(os.stat(f).st_mode&0o777)=='0o600'); v('chave e ID nunca saem',not any(x in tudo for x in (K.encode(),b'id-lampada',b'id-inter',b'id-chave')))
finally:
    p.terminate(); print('falhas',ruim); print(open(D+'/err').read()[-900:])
