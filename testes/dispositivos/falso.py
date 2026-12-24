# conta e aparelhos de mentira para provar o motor; nada aqui fala com a Tuya nem com aparelho de verdade
import sys,os,json,socket,threading,time
sys.path[:0]=['/tmp/disp','/tmp/disp/libs']
import motor,conta,rede,tinytuya
from tinytuya.core import message_helper as mh, crypto_helper as ch
K='abcdefghij012345'
import fio
class Ap:
    """Aparelho falso 3.3: responde estado, aceita comando e avisa quem estiver ligado, como o de verdade."""
    def __init__(s,porta,dps):
        s.dps,s.cs,s.recebidos,s.aceita=dps,[],[],True; s.resp={'error':0}; s.p=socket.create_server(('127.0.0.1',porta)); threading.Thread(target=s.l,daemon=True).start()
    def l(s):
        while True:
            c=s.p.accept()[0]
            if not s.aceita: c.close(); continue
            s.cs.append(c); threading.Thread(target=s.um,args=(c,),daemon=True).start()
    def cifra(s,o): return ch.AESCipher(K.encode()).encrypt(json.dumps(o).encode(),use_base64=False)
    def empurra(s,m):
        s.dps.update(m)
        for c in list(s.cs):
            try: c.sendall(mh.pack_message(tinytuya.TuyaMessage(0,8,0,b'\0\0\0\0'+b'3.3'+b'\0'*12+s.cifra({"devId":"x","dps":m}),0,True,0x55aa,None)))
            except OSError: s.cs.remove(c)
    def cai(s,volta=True):
        s.aceita=volta
        for c in s.cs:
            try: c.shutdown(2)
            except OSError: pass
        s.cs=[]
    def um(s,c):
        try:
            while True:
                d=c.recv(4096)
                if not d: return
                m=mh.unpack_message(d,no_retcode=True)
                if m.cmd==7:
                    p=m.payload; p=p[15:] if p[:3]==b'3.3' else p
                    x=json.loads(ch.AESCipher(K.encode()).decrypt(p,use_base64=False))['dps']; s.recebidos.append(x)
                    if '178' in x: x={**x,'178':json.dumps({'type':json.loads(x['178'])['type'],'data':s.resp.get(str(json.loads(x['178'])['type']),s.resp)})}
                    c.sendall(mh.pack_message(tinytuya.TuyaMessage(m.seqno,7,0,b'\0\0\0\0',0,True,0x55aa,None))); s.empurra(x)
                elif m.cmd==9: c.sendall(mh.pack_message(tinytuya.TuyaMessage(m.seqno,9,0,b'\0\0\0\0',0,True,0x55aa,None)))
                else: c.sendall(mh.pack_message(tinytuya.TuyaMessage(m.seqno,m.cmd,0,b'\0\0\0\0'+s.cifra({"devId":"x","dps":s.dps}),0,True,0x55aa,None)))
        except OSError: pass
AP={'id-lampada-002':Ap(16673,{'20':False,'21':'white','22':500,'23':500,'24':'0031001303e8','26':0}),'id-lampada-bra':Ap(16674,{'20':False,'21':'white','22':500,'23':500}),'id-inter-tres1':Ap(16675,{'1':False,'2':False,'3':False,'16':True}),'id-interruptor-1':Ap(16668,{'1':True,'2':False,'3':False,'4':False,'7':0,'14':'off','16':True}),'id-lampada-001':Ap(16670,{'20':False,'21':'white','22':1000,'23':1000,'24':'0031001303e8','26':0}),
    'id-chave-errada':Ap(16671,{'1':True}),'id-camera-0001':Ap(16672,{'116':True,'119':'3','178':'{"type":3,"data":{"error":10001}}','103':False,'104':True,'105':False,'106':'0','109':'0|0|0','110':5,'117':0,'124':'auto','134':False,'138':False,'139':False,'150':False,'151':'1','159':False,'160':21,'161':False,'168':False,'169':'','188':'0','234':True,'235':'192.168.0.60','236':True,'238':'senhasecreta12345','240':'0'})}
_f=fio.Fio.__init__
def ini(s,a,acha,avisa,porta=6668): _f(s,a,acha,avisa,{'id-lampada-002':16673,'id-lampada-bra':16674,'id-inter-tres1':16675,'id-interruptor-1':16668,'id-lampada-001':16670,'id-chave-errada':16671,'id-camera-0001':16672}.get(a['id'],16669))
fio.Fio.__init__=ini
def ordens():      # a prova manda mexer nos aparelhos por aqui
    p=socket.create_server(('127.0.0.1',16700))
    while True:
        c=p.accept()[0]; o=json.loads(c.recv(4096)); a=AP[o['ap']]
        if o['o']=='mexe': a.empurra(o['m'])
        elif o['o']=='cala': a.dps.update(o['m'])      # muda sem avisar ninguem
        elif o['o']=='resp': a.resp=o['m']      # o que a camera diz ao salvar ou ir
        elif o['o']=='cai': a.cai(o.get('volta',True))
        elif o['o']=='volta': a.aceita=True
        elif o['o']=='some': E.eu.vistos.pop(o['ap'],None); a.cai(False); E.eu.avisa()
        elif o['o']=='aparece': a.aceita=True; E.eu.vistos[o['ap']]=dict(ip='127.0.0.1',versao=3.3,produto=o.get('produto',''),quando=0); E.eu.avisa()
        c.sendall(json.dumps([a.recebidos,a.dps]).encode()); c.close()
threading.Thread(target=ordens,daemon=True).start()
passo={'ok':False,'n':0}
def pede(c):
    if c=='errado1': raise conta.Falha('A Tuya não aceitou esse código. Confira no app e tente de novo')
    passo['n']+=1; return 'ficha%d'%passo['n']
conta.pede_qr=pede
conta.escaneou=lambda f,c: {'x':1} if os.path.exists('/tmp/disp/escaneou') else None
def ap(i,nome,cat,prod='',local=True,central=False,chave=K): return dict(id=i,chave=chave,nome=nome,categoria=cat,produto=prod,modelo='',local=local,central=central)
NOVOS=lambda:[ap('id-lampada-002','Lâmpada nova','dj','keytg5kq8gvkv9dh'),ap('id-lampada-bra','Lâmpada branca','dj','outroproduto0001'),ap('id-inter-tres1','Interruptor novo','kg','outroproduto0002')]+([ap('id-chave-errada','Interruptor da cozinha','kg')] if os.path.exists('/tmp/disp/chaveboa') else []) if os.path.exists('/tmp/disp/novos') else []
conta.aparelhos=lambda r,c:(lambda n:n+[x for x in VELHOS() if x['id'] not in {y['id'] for y in n}])(NOVOS())
VELHOS=lambda:[ap('id-interruptor-1','Interruptor da frente','kg','key5ckdnys3pqgec'),ap('id-lampada-001','Lâmpada do quarto','dj','keytg5kq8gvkv9dh'),ap('id-chave-errada','Interruptor da cozinha','kg',chave='0'*16),ap('id-morta-0001','Tomada da sala','cz'),ap('id-porta-00001','Sensor de porta','mcs',local=False),ap('id-central-001','Botão do corredor','wxkg',central=True),ap('id-camera-0001','Câmera da rua','sp'),ap('id-fora-000001','Cortina do quarto','cl')]
class E:
    def __init__(s,avisa):
        E.eu=s; s.avisa=avisa; s.vistos={i:{'ip':'127.0.0.1','versao':3.3,'produto':'','quando':0} for i in ('id-interruptor-1','id-lampada-001','id-chave-errada','id-morta-0001','id-camera-0001','id-de-outro')}
rede.Escuta=E
motor.SUMIDO=2
if __name__=='__main__': motor.main()
