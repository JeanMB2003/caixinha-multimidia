"""Chamado por ssh_chave.sh, dentro do mundo a parte. Enderecos: 127.0.0.2 faz de PC do app, 127.0.0.3 de outro computador."""
import http.server
import json
import os
import subprocess
import sys
import threading
import time
import unittest
import urllib.error
import urllib.request

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R + "/ct/opt/caixinha-bt")
import ssh_pc  # noqa: E402
from sistema_pc import Falha  # noqa: E402

H = os.path.expanduser("~")
A, B = "a" * 64, "b" * 64
assert len([x for x in os.listdir("/proc") if x.isdigit()]) < 15, "nao estou no mundo a parte"


def chave(n):
    if not os.path.exists(f"{H}/{n}"):
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "", "-f", f"{H}/{n}"], check=True)
    return " ".join(open(f"{H}/{n}.pub").read().split()[:2])


def ssh(n, ip, *c, **k):
    return subprocess.Popen(["ssh", "-F", "none", "-i", f"{H}/{n}", "-b", ip, "-o", "IdentitiesOnly=yes", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null", "-o", "LogLevel=ERROR",
                             "som@127.0.0.1", *c], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, **k)


def entra(n, ip):
    p = ssh(n, ip, "echo dentro; exec sleep 60")
    return p, p.stdout.readline().strip() == "dentro"


class Bloqueio(unittest.TestCase):
    def setUp(self):
        json.dump({A: {"nome": "PC de exemplo"}, B: {"nome": "Outro PC"}}, open(ssh_pc.PCS, "w"))
        for p in (ssh_pc.ARQ, ssh_pc.ARQ + "2", ssh_pc.ESTADO):
            if os.path.exists(p):
                os.remove(p)
        self.pedido = {"chave": chave("pc"), "horas": 1}
        self.abertos = []

    def tearDown(self):
        for p in self.abertos:
            p.kill()
            p.communicate()
        fim = time.time() + 5
        while any(e for _, e in ssh_pc._processos().values()) and time.time() < fim:
            time.sleep(.1)

    def abre(self, n, ip):
        p, ok = entra(n, ip)
        self.abertos.append(p)
        return p, ok

    def test_nasce_como_hoje(self):
        d = ssh_pc.le(A)
        self.assertEqual((d.pop("bloqueado"), sorted(d)), (False, ["host", "pode", "quem", "usuario"]))
        d = ssh_pc.muda(self.pedido, A, "127.0.0.2")
        self.assertEqual([(x["nome"], x["eu"]) for x in d["quem"]], [("PC de exemplo", True)])
        self.assertIn("restrict,pty,expiry-time=", open(ssh_pc.ARQ).read())
        self.assertTrue(self.abre("pc", "127.0.0.2")[1])
        s = ssh_pc.situacao()
        self.assertEqual((s["tem"], [x["nome"] for x in s["uso"]], s["uso"][0]["ate"] > time.time() + 3000), (True, ["PC de exemplo"], True))

    def test_bloquear_encerra_e_recusa(self):
        ssh_pc.muda(self.pedido, A, "127.0.0.2")
        p, ok = self.abre("pc", "127.0.0.2")
        self.assertTrue(ok)
        self.assertTrue(ssh_pc.bloqueia(True))
        p.wait(5)
        self.assertFalse(any(e for _, e in ssh_pc._processos().values()))
        self.assertEqual([x for x in subprocess.run(["ps", "-eo", "stat=,comm="], capture_output=True, text=True).stdout.splitlines() if x.endswith("sleep") and x[0] != "Z"], [])
        self.assertNotIn("caixinha-pc", open(ssh_pc.ARQ).read())
        self.assertFalse(self.abre("pc", "127.0.0.2")[1])
        with self.assertRaises(Falha) as e:
            ssh_pc.muda(self.pedido, A, "127.0.0.2")
        self.assertEqual((str(e.exception), e.exception.mais), ("SSH bloqueado na Caixinha", {"codigo": "ssh_bloqueado"}))
        d = ssh_pc.le(A)
        self.assertEqual((d["bloqueado"], d["quem"], d["pode"]), (True, [], True))
        self.assertFalse(ssh_pc.muda({"tira": A[:16]}, A)["quem"])
        ssh_pc.bloqueia(False)
        self.assertFalse(self.abre("pc", "127.0.0.2")[1])      # a chave antiga nao volta sozinha
        ssh_pc.muda(self.pedido, A, "127.0.0.2")
        self.assertTrue(self.abre("pc", "127.0.0.2")[1])

    def test_ligacao_que_passou_da_hora_tambem_cai(self):
        ssh_pc.muda(self.pedido, A, "127.0.0.2")
        p, _ = self.abre("pc", "127.0.0.2")
        ssh_pc.muda({"tira": A[:16]}, A)
        self.assertTrue(ssh_pc.ligacoes())
        self.assertTrue(ssh_pc.bloqueia(True))
        p.wait(5)

    def test_chave_que_nao_e_do_app_fica(self):
        ssh_pc._grava([chave("outra") + " minha"])
        ssh_pc.muda(self.pedido, A, "127.0.0.2")
        p, _ = self.abre("pc", "127.0.0.2")
        q, ok = self.abre("outra", "127.0.0.3")
        self.assertTrue(ok)
        self.assertEqual(len(ssh_pc.situacao()["uso"]), 1)
        self.assertTrue(ssh_pc.bloqueia(True))
        p.wait(5)
        self.assertIsNone(q.poll())
        self.assertEqual(open(ssh_pc.ARQ).read(), chave("outra") + " minha\n")
        self.assertTrue(self.abre("outra", "127.0.0.3")[1] and ssh_pc.situacao()["outras"])

    def test_estado_estragado_fecha(self):
        open(ssh_pc.ESTADO, "w").write("{")
        with self.assertRaises(Falha):
            ssh_pc.muda(self.pedido, A, "127.0.0.2")

    def test_pedidos_ao_mesmo_tempo(self):
        def pede():
            try:
                ssh_pc.muda(self.pedido, A, "127.0.0.2")
            except Falha:
                pass
        for _ in range(3):
            ssh_pc.bloqueia(False)
            t = [threading.Thread(target=pede) for _ in range(8)]
            for x in t:
                x.start()
            ssh_pc.bloqueia(True)
            for x in t:
                x.join()
            self.assertNotIn("caixinha-pc", "".join(ssh_pc._linhas()))

    def test_pela_rota_do_app(self):
        import pc_mais
        m = pc_mais.Mais.__new__(pc_mais.Mais)

        class P(http.server.BaseHTTPRequestHandler):
            def _resp(self, c, d):
                b = json.dumps(d).encode()
                self.send_response(c)
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)

            def do_GET(self):
                m.ftp = m.baixa = m.aj = type("N", (), {"le": None, "muda": None})
                m.get(self, "/pc/ssh", "")

            def do_POST(self):
                m.post(self, "/pc/ssh", json.loads(self.rfile.read(int(self.headers["Content-Length"]))))

            def log_message(self, *a):
                pass
        s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), P)
        threading.Thread(target=s.serve_forever, daemon=True).start()

        def pede(d=None):
            q = urllib.request.Request(f"http://127.0.0.1:{s.server_port}/pc/ssh", None if d is None else json.dumps(d).encode(), {"Authorization": "Bearer x"})
            try:
                with urllib.request.urlopen(q) as r:
                    return r.status, json.load(r)
            except urllib.error.HTTPError as e:
                return e.code, json.load(e)
        self.assertEqual((pede(self.pedido)[0], ssh_pc._estado()["ips"]), (200, {pc_mais.hashlib.sha256(b"x").hexdigest()[:16]: "127.0.0.1"}))
        ssh_pc.bloqueia(True)
        self.assertEqual(pede(self.pedido), (409, {"erro": "SSH bloqueado na Caixinha", "codigo": "ssh_bloqueado"}))
        for d in ({"bloqueado": False}, {"bloqueado": False, "chave": self.pedido["chave"], "horas": 1}, {"libera": 1}):
            self.assertGreaterEqual(pede(d)[0], 400)
        self.assertEqual((pede()[1]["bloqueado"], ssh_pc.bloqueado()), (True, True))
        s.shutdown()


if __name__ == "__main__":
    unittest.main(warnings="ignore")
