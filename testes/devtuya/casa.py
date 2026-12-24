"""A casa de mentira: um aparelho de cada tipo."""
import json, sys
K = "abcdefghij012345"
ap = lambda i, n, c, t, **k: dict(id=i, chave=K, nome=n, categoria=c, produto="", modelo="", local=True, central=False, tipo=t, pronto=True, **k)
CASA = {"a1": ap("id-interruptor-1", "Interruptor de trás", "kg", "int", teclas={"1": {"num": "n1", "nome": "Refletor do quintal", "area": "Quintal"}, "2": {"num": "n2", "nome": "Lavanderia", "area": "Lavanderia", "apelidos": ["tanque"]}, "3": {"num": "n3", "nome": "Churrasqueira", "area": "Quintal"}, "4": {"num": "n4", "nome": "Corredor", "uso": "nao"}}),
        "b2": ap("id-lampada-001", "Lâmpada do quarto", "dj", "lam", area="Quarto", teclas={"20": {"num": "n5"}}), "b3": ap("id-chave-errada", "Garagem", "kg", "int", area="Garagem", teclas={"1": {"num": "n6"}}),
        "c3": ap("id-morta-0001", "Abajur", "cz", "tom", area="Sala", teclas={"1": {"num": "n7", "nome": ""}}),
        "d4": ap("id-camera-0001", "Câmera da rua", "sp", "cam", area="Rua", pontos=[{"id": "p1", "n": "1", "nome": "Portão", "apelidos": ["entrada"]}, {"id": "p2", "n": "2", "nome": "Carro", "apelidos": [], "confere": True}, {"id": "p3", "n": "", "nome": "Jardim", "apelidos": []}])}
if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[2] in ("passos_casa.py", "passos_casa2.py", "passos_unida.py", "passos_unida2.py", "passos_unida3.py", "passos_unida4.py", "passos_portao.py"):
        CASA["b2"]["produto"] = "keytg5kq8gvkv9dh"
        CASA["e5"] = ap("id-tomada-0001", "Cafeteira", "cz", "tom", area="Cozinha", teclas={"1": {"num": "n8"}})
        CASA["f6"] = dict(ap("id-cortina-001", "Cortina da sala", "cl", "cor"), pronto=False)
        CASA["h8"] = dict(ap("id-sensor-0001", "Sensor da caixa", "yy", "out", area="Quintal"), pronto=False)
        CASA["g7"] = ap("id-outro-00001", "Irrigador", "xx", "out", teclas={"1": {"num": "n9", "nome": "Horta", "uso": "luz"}})
    json.dump(CASA, open(sys.argv[1], "w"))
