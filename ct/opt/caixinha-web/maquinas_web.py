"""Conteineres e maquinas do Proxmox: ligar, desligar, reiniciar e forcar a parada. Nada do servidor em si, e nada de apagar.

Usa a conexao de caixinha-bt/sistema_pc.py (o mesmo do app do Windows). O Proxmox aceita o pedido e trabalha depois: aqui se acompanha a tarefa ate ela acabar de verdade.
"""
import socket
import threading
import time
import urllib.parse

ACOES = {"ligar": ("start", "Ligando", "ligar"), "desligar": ("shutdown", "Desligando", "desligar"), "reiniciar": ("reboot", "Reiniciando", "reiniciar"), "forcar": ("stop", "Forçando a parada", "parar")}
PRAZO, RECADO = 240, 45


class Maquinas:
    def __init__(self, sistema_pc, depois):
        self.px, self.depois = sistema_pc, depois      # depois(): a lista mudou, ler de novo
        self.fazendo, self.recados, self.tarefas, self.trava, self.passo = {}, {}, {}, threading.Lock(), 2

    @staticmethod
    def eu(m):
        return m["nome"] == socket.gethostname()      # o "esta" de sistema_pc pode apontar para o conteiner antigo

    def conta(self, ident):
        """O que esta sendo feito nela agora e, por um tempo, o que nao deu certo."""
        r = self.recados.get(ident)
        return {"fazendo": self.fazendo.get(ident, ""), "recado": r[0] if r and time.monotonic() - r[1] < RECADO else ""}

    def faz(self, ident, acao):
        if type(ident) is not int or acao not in ACOES:
            return 400, "Pedido inválido"
        try:
            m = next((x for x in self.px.sistema().get("maquinas", []) if x["id"] == ident), None)
            if not m:
                return 400, "Essa máquina não existe mais"
            if self.eu(m) and acao != "reiniciar":
                return 409, "A Caixinha Web roda nesta: daqui só dá para reiniciar"
            if m["ligada"] == (acao == "ligar"):
                return 409, f"{m['nome']} já está {'ligada' if m['ligada'] else 'desligada'}"
            verbo, indo, nome = ACOES[acao]
            with self.trava:
                # so a parada forcada passa na frente: e para quando o desligar travou
                if ident in self.fazendo and acao != "forcar":
                    return 409, f"{m['nome']}: espere terminar o que já está fazendo"
                self.fazendo[ident] = indo
                self.recados.pop(ident, None)
                antes = self.tarefas.pop(ident, None)
            no = self.px._conf()[1]
            if antes:      # o Proxmox prende a maquina enquanto a tarefa anda: sem cancelar, a parada forcada esperaria o desligar travado
                try:
                    self.px._req(f"/nodes/{no}/tasks/{urllib.parse.quote(str(antes), safe='')}", "DELETE")
                except self.px.Falha:
                    pass      # ja tinha acabado
            try:
                tarefa = self.px._req(f"/nodes/{no}/{'qemu' if m['tipo'] == 'qemu' else 'lxc'}/{ident}/status/{verbo}", "POST", {"overrule-shutdown": 1} if acao == "forcar" else None)
                with self.trava:
                    if self.fazendo.get(ident) == indo:
                        self.tarefas[ident] = tarefa
            except Exception:
                self._acabou(ident, indo)
                raise
        except self.px.Falha as e:
            return 502, str(e)
        print(f"[maquinas] {acao} {ident}", flush=True)
        threading.Thread(target=self._olha, args=(no, tarefa, ident, indo, f"Não deu para {nome}"), daemon=True).start()
        return None

    def _olha(self, no, tarefa, ident, indo, ruim):
        ate, falhas, fim = time.monotonic() + PRAZO, 0, ""
        while time.monotonic() < ate and falhas < 5:
            time.sleep(self.passo)
            try:
                s = self.px._req(f"/nodes/{no}/tasks/{urllib.parse.quote(str(tarefa), safe='')}/status") or {}
                falhas = 0
            except self.px.Falha:
                falhas += 1
                continue
            if s.get("status") == "stopped":
                fim = str(s.get("exitstatus") or "")
                break
        self._acabou(ident, indo, "" if fim == "OK" or fim.startswith("WARNINGS") else ruim if fim else "O Proxmox não disse se terminou")

    def _acabou(self, ident, indo, recado=""):
        with self.trava:
            if self.fazendo.get(ident) == indo:      # uma parada forcada pode ter tomado o lugar
                del self.fazendo[ident]
                self.tarefas.pop(ident, None)
                if recado:
                    self.recados[ident] = (recado, time.monotonic())
        self.px._cache["em"] = 0
        self.depois()
