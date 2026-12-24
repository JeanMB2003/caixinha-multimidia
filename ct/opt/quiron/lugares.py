"""Onde fica cada peca. O endereco da IA e o mesmo de Ajustes > Conexoes; os testes trocam tudo pelo ambiente."""
import os

E = os.environ.get
SOQUETE = E("QUIRON_SOQUETE", "/run/quiron/quiron.sock")
CAIXINHA = E("QUIRON_CAIXINHA", "/run/som/caixinha2.sock")
DISPOSITIVOS = E("DISP_SOQUETE", "/run/dispositivos/motor.sock")
MODELO = E("QUIRON_MODELO", "gemma4:e2b-it-qat")      # so se nenhum estiver na placa: trocar de modelo ali custa caro para todos


def _conexao(k, padrao):
    try:
        with open("/etc/multimidia/conexoes.env", encoding="utf8") as f:
            for l in f:
                a, _, v = l.strip().partition("=")
                if a == k and v.strip():
                    return v.strip()
    except OSError:
        pass
    return padrao


def _par(chave, porta):
    v = E(chave) or f"{_conexao('IA_LOCAL', '127.0.0.1').split('://')[-1].split('/')[0].split(':')[0]}:{porta}"
    h, p = v.rsplit(":", 1)
    return h, int(p)


def hub():
    return _par("QUIRON_HUB", 10700)      # Whisper e Piper no mesmo endereco


def ollama():
    return _par("QUIRON_OLLAMA", 11434)



def busca():
    v = E("QUIRON_BUSCA") or _conexao("IA_BUSCA", "").split("://")[-1].split("/")[0]
    h, _, p = v.partition(":")
    return (h, int(p) if p.isdigit() else 8888) if h else _par("QUIRON_BUSCA", 8888)


SAIDAS = E("QUIRON_SAIDAS") or _conexao("MA_URL", "http://127.0.0.1:8095").rstrip("/")      # servico caixinha-bt: saida de som e bluetooth
BLUETOOTH = E("QUIRON_BLUETOOTH") or E("DBUS_SYSTEM_BUS_ADDRESS", "unix:path=/mnt/dbus-host/system_bus_socket")      # o bluez fica no hospedeiro
DADOS = E("QUIRON_DADOS", "/var/lib/multimidia")      # so le: papel de parede de agora, alarmes e temporizadores
