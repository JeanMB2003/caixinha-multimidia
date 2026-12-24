"""A casa de mentira das provas de integracao: grava aparelhos.json no formato do motor."""
import json, sys
K = "abcdefghij012345"
ap = lambda i, n, c, t, **k: dict(id=i, chave=K, nome=n, categoria=c, produto="", modelo="", local=True, central=False, tipo=t, pronto=True, **k)
CASA = {"a1": ap("id-interruptor-1", "Interruptor", "kg", "int", area="", teclas={"1": {"nome": "Cozinha", "area": "Cozinha"}, "2": {"nome": "Spot", "area": "Sala", "apelidos": ["balcão"]}, "3": {"nome": "Corredor"}, "4": {"nome": "Teto", "area": "Sala"}}),
        "b2": ap("id-lampada-001", "Quarto", "dj", "lam", area="Quarto"), "c3": ap("id-morta-0001", "Varanda", "kg", "int", teclas={"1": {"nome": "Varanda"}})}
if __name__ == "__main__":
    json.dump(CASA, open(sys.argv[1], "w"))
