
import os,json,socket,subprocess,time,shutil
D='/tmp/disp/pc'; shutil.rmtree(D,ignore_errors=True); os.makedirs(D,0o700)
json.dump({'camref000001':{'id':'id-camera-0001','chave':'abcdefghij012345','nome':'EKAZA','categoria':'sp','produto':'','modelo':'','local':True,'central':False,'tipo':'cam'}},open(D+'/aparelhos.json','w'))
m=subprocess.Popen(['python3','/tmp/disp/falso.py'],env={**os.environ,'DISP_DADOS':D,'DISP_SOQUETE':D+'/m.sock','TUYA_CLIENTE':'x'},stdout=subprocess.DEVNULL,stderr=open('/tmp/disp/err','w'))
def v(n,ok,x=''): print('ok ' if ok else 'FALHOU',n,x)
def o(op,**k): x=socket.create_connection(('127.0.0.1',16700)); x.sendall(json.dumps(dict(ap='id-camera-0001',o=op,**k)).encode()); r=json.loads(x.recv(9999)); x.close(); return r[0]
try:
    time.sleep(1.5); s=socket.socket(socket.AF_UNIX); s.connect(D+'/m.sock'); s.settimeout(.2); b=b''; st={}; tudo=b''
    def le(seg=.8):
        global b,st,tudo
        t=time.time()
        while time.time()-t<seg:
            try: d=s.recv(65536)
            except TimeoutError: continue
            b+=d; tudo+=d; *l,b=b.split(b'\n')
            if l: st=json.loads(l[-1])['estado']['meus'][0]
        return st
    def faz(f,**k): s.sendall((json.dumps(dict(faz=f,ref='camref000001',**k))+'\n').encode())
    F=lambda d: next(f for f in st['camera'] if f['dp']==d)
    le(); v('nao liga sem alguem olhando',not st['ligado'],st['texto'])
    faz('olha'); le(1.5); L=['138','159','160','105','124','161','103','104','188','134','106','139']
    v('ligou e mostra so as conferidas',st['ligado'] and [f['dp'] for f in st['camera']]==[d for d in L],[f['dp'] for f in st['camera']]); v('nada como luz',st['funcoes']==[] and st['luzes']==[])
    o('mexe',m={'138':True}); le(); v('app da Tuya, com aviso',F('138')['v'] is True)
    o('cala',m={'124':'color_mode'}); t=time.time()
    while F('124')['v']!='color_mode' and time.time()-t<8: le(.2)
    v('app da Tuya, sem aviso',F('124')['v']=='color_mode','%.1f s'%(time.time()-t))
    n=len(o('x')); faz('manda',dp='138',v=False); le(); v('daqui',o('x')[n:]==[{'138':False}])
    n=len(o('x'))
    for d,x in (('110',4),('109','x'),('117',1),('111',True),('162',True),('238','x'),('234',False),('240','1'),('169','x'),('138',1),('138','x'),('124','zzz'),('160',101),('160',50.5),('160',True),('151','3'),('151','2'),('168',True),('150',True),('119','3'),('116',True),('178','{}')): faz('manda',dp=d,v=x)
    le(); v('proibidos nao saem',o('x')[n:]==[],o('x')[n:])
    for d,x in (('160',50.0),('160',0),('124','ir_mode'),('188','2')): faz('manda',dp=d,v=x); le(.5)
    v('permitidos saem',o('x')[n:]==[{'160':50},{'160':1},{'124':'ir_mode'},{'188':'2'}],o('x')[n:])
    # girar e pontos
    v('mostra setas e pontos',st['gira'] and st['pontos'] and st['posicoes']==[])
    n=len(o('x')); faz('gira',lado='3'); faz('gira',lado=''); le(1); v('toque curto: gira e para, em duas ordens',o('x')[n:]==[{'119':'3'},{'116':True}],o('x')[n:])
    n=len(o('x')); faz('gira',lado='1'); t=time.time()
    while len(o('x'))<n+2 and time.time()-t<5: le(.1)
    v('tela sumiu: para sozinha',o('x')[n:]==[{'119':'1'},{'116':True}] and 1.8<time.time()-t<2.8,'%.1f s'%(time.time()-t))
    n=len(o('x')); [(faz('gira',lado='7'),le(.7)) for _ in range(5)]; v('segurando 3,5 s: uma ordem so, sem parar',o('x')[n:]==[{'119':'7'}],o('x')[n:]); faz('gira',lado=''); le(.6); v('soltou: parou',o('x')[n:]==[{'119':'7'},{'116':True}])
    n=len(o('x')); faz('gira',lado='5'); le(.4); faz('gira',lado='3'); le(.4); faz('gira',lado=''); le(1); v('troca de lado sem soltar',o('x')[n:]==[{'119':'5'},{'119':'3'},{'116':True}],o('x')[n:])
    n=len(o('x')); faz('gira',lado=''); [faz('gira',lado=x) for x in ('2','9',8,None,True)]; [faz('ponto',quer=q,v=x) for q,x in (('vai','x'),('vai','9999'),('vai','0'),('vai',''),('apaga','x'),('esquece','1'),('','1'))]; faz('ponto',quer='vai',id='naotem'); faz('ponto',quer='salva'); le(1); v('pedido torto nao sai',o('x')[n:]==[],o('x')[n:])
    P=lambda n: next((p for p in st['posicoes'] if p['nome']==n),{}); U=lambda: json.loads(o('x')[-1]['178'])
    faz('ponto',quer='guarda',nome=' Garagem ',apelidos='portão, Garagem, carro',v='2'); le(.5); g=P('Garagem'); v('nome para o que ja existe',(g.get('n'),g.get('apelidos'),g.get('confere'))==('2',['portão','carro'],False),g); v('dar nome nao mexe na camera',o('x')[n:]==[])
    for k in (dict(nome='PORTAO',v='3'),dict(nome='Rua',apelidos='garagem',v='3'),dict(nome='Rua',v=''),dict(nome='Rua',v='x'),dict(nome='  ',v='3')): faz('ponto',quer='guarda',**k)
    le(.5); v('nome repetido ou vazio nao guarda',len(st['posicoes'])==1)
    faz('ponto',quer='vai',id=g['id']); le(); v('ir pela posicao',U()=={'type':3,'data':{'mpId':'2'}},U())
    s.sendall((json.dumps(dict(faz='ponto',quer='vai',id=g['id']))+'\n').encode()); n=len(o('x')); le(.6); v('ir so com o id, sem dizer a camera',len(o('x'))-n in (0,1) and U()['data']=={'mpId':'2'})
    faz('ponto',quer='vai',v='5'); le(); v('ir pelo numero',U()['data']=={'mpId':'5'})
    faz('ponto',quer='salva',nome='Portão da rua'); le(); q=P('Portão da rua'); v('salvar o lugar de agora',U()=={'type':1,'data':{'name':'Portão-da-rua'}} and (q.get('n'),q.get('confere'))==('3',True),(q,U()))
    faz('ponto',quer='salva',nome='Quintal'); le(); v('salvar de novo, resposta igual',P('Quintal').get('n')=='4',P('Quintal'))
    o('resp',m={'error':0,'mpId':9}); faz('ponto',quer='salva',nome='Escada'); le(); v('a camera disse o numero',P('Escada').get('n')=='9',P('Escada'))
    o('resp',m={'error':10001}); faz('ponto',quer='salva',nome='Cheia'); le(); v('camera recusou: nao guarda',not P('Cheia') and not st['salvando'])
    o('resp',m={}); faz('ponto',quer='salva',nome='Muda'); le(1); v('salvando',st['salvando']); le(10.5); v('camera nao confirmou: nao guarda',not P('Muda') and not st['salvando']); o('resp',m={'error':0})
    faz('ponto',quer='guarda',id=q['id'],nome='Rua',apelidos='calçada',v='6'); le(.5); r=P('Rua'); v('mudar nome e numero, mesmo id',(r.get('id'),r.get('n'),r.get('confere'))==(q['id'],'6',False),r)
    faz('ponto',quer='esquece',id=r['id']); le(.5); v('apagar daqui',not P('Rua') and len(st['posicoes'])==3); d=json.load(open(D+'/aparelhos.json'))['camref000001']; v('guardado no disco',[p['nome'] for p in d['pontos']]==['Garagem','Quintal','Escada'])
    for e in (0,1):
        o('resp',m={'error':e}); i=P('Quintal' if e else 'Escada'); faz('ponto',quer='apaga',id=i['id']); le(); v('apagar na camera, resposta %d'%e,U()=={'type':2,'data':{'num':1,'sets':[{'devId':'0','mpId':i['n']}]}} and [p['nome'] for p in st['posicoes']]==(['Garagem'] if e else ['Garagem','Quintal']) and not st['salvando'],U())
    faz('ponto',quer='apaga',v='7'); le(); v('apagar uma sem nome',U()['data']['sets'][0]['mpId']=='7' and len(st['posicoes'])==1)
    o('resp',m={'error':10001}); faz('ponto',quer='apaga',id=g['id']); le(); v('camera recusou apagar: continua na lista',len(st['posicoes'])==1); o('resp',m={'error':0})
    faz('ponto',quer='salva',nome='Volta'); le(); v('a nova ocupa o numero que ficou livre',P('Volta').get('n')=='4',P('Volta')); o('resp',m={'seq':8,'pan':1,'tilt':2,'zoom':0}); faz('ponto',quer='salva',nome='Seq'); le(); v('numero no outro formato da Tuya',P('Seq').get('n')=='8',P('Seq')); o('resp',m={'error':0})
    v('sem nome nao vira palpite',json.load(open(D+'/aparelhos.json'))['camref000001']['livres']==['9'])
    # trocar o lugar, com o mesmo nome
    G=lambda: next(p for p in st['posicoes'] if p['id']==g['id']); R=lambda n: [(lambda y:(y['type'],y['data'].get('name') or y['data'].get('mpId') or y['data']['sets'][0]['mpId']))(json.loads(x['178'])) for x in o('x')[n:]]
    o('mexe',m={'138':False}); [(faz('ponto',quer='esquece',id=p['id']),le(.3)) for p in list(st['posicoes']) if p['id']!=g['id']]
    n=len(o('x')); faz('ponto',quer='troca',id=g['id']); le(1.5); v('troca: apaga e salva, nome e apelidos ficam',R(n)==[(2,'2'),(1,'Garagem')] and G()=={**g,'n':'2','confere':True} and not st['salvando'],(R(n),G()))
    faz('ponto',quer='guarda',id=g['id'],nome='Garagem',apelidos='carro',v='2'); le(.5); v('mudar so o apelido nao conta como conferido',G()['confere'] and G()['apelidos']==['carro']); faz('ponto',quer='certo',id=g['id']); le(.5); v('e o lugar certo',not G()['confere'])
    o('resp',m={'2':{'error':10001},'1':{'error':0}}); n=len(o('x')); faz('ponto',quer='troca',id=g['id']); le(1.5); v('nao deixou apagar: nada muda e nao salva outra',R(n)==[(2,'2')] and G()['n']=='2' and not st['salvando'],R(n))
    o('resp',m={'2':{'error':0},'1':{'error':10001}}); faz('ponto',quer='troca',id=g['id']); le(1.5); v('nao deixou salvar: fica o nome, sem lugar',(G()['n'],G()['nome'])==('','Garagem') and not st['salvando'],G())
    n=len(o('x')); faz('ponto',quer='vai',id=g['id']); le(.6); v('sem lugar nao vai a lugar nenhum',o('x')[n:]==[]); faz('ponto',quer='guarda',id=g['id'],nome='Garagem nova',v=''); le(.5); v('sem lugar pode mudar de nome',G()['nome']=='Garagem nova')
    o('resp',m={'error':0}); n=len(o('x')); faz('ponto',quer='troca',id=g['id']); faz('ponto',quer='troca',id=g['id']); le(1.5); v('salvar de novo: so salva, uma vez',R(n)==[(1,'Garagem-nova')] and G()['n']=='2',(R(n),G()))
    faz('ponto',quer='guarda',nome='Outra',v='2'); le(.5); v('dois nomes no mesmo numero nao',len(st['posicoes'])==1)
    le(4); v('segue ligado',st['ligado'])
    o('cai'); le(3); v('caiu e voltou',st['ligado'])
    o('cai',volta=False); le(1.5); n=len(o('x')); faz('ponto',quer='vai',id=g['id']); le(2); a=len(o('x'))-n; o('volta'); le(7); v('camera dormindo: acorda e vai',a==0 and len(o('x'))-n==1,(a,len(o('x'))-n))
    v('segredos fora do soquete',not any(x in tudo for x in (b'abcdefghij012345',b'id-camera',b'senhasecreta')))
finally: m.terminate(); print(open('/tmp/disp/err').read()[-600:])
