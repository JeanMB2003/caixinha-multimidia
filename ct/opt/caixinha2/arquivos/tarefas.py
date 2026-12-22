"""Copiar e mover, fora da linha da tela. Nada e trocado sem perguntar; o que for trocado vai antes para a lixeira."""
import os
import shutil
import stat
import threading
import time

from arquivos import disco, lixeira


class Parou(Exception):
    pass


def conflitos(lista, para):
    return [os.path.basename(p) for p in lista if os.path.lexists(os.path.join(para, os.path.basename(p))) and os.path.realpath(os.path.dirname(p)) != os.path.realpath(para)]


class Tarefa:
    """avisa(dict | None) sai da outra linha: quem recebe leva para a tela."""
    def __init__(self, lista, para, mover, troca, avisa, fim):
        self.lista, self.para, self.mover, self.troca, self.avisa, self.fim = lista, para, mover, troca, avisa, fim
        self.feito, self.total, self.para_ja, self.t = 0, 0, False, 0
        threading.Thread(target=self._roda, daemon=True).start()

    def _mede(self, p):
        if os.path.isdir(p) and not os.path.islink(p):
            return sum(os.lstat(os.path.join(r, f)).st_size for r, _d, fs in os.walk(p) for f in fs)
        return os.lstat(p).st_size

    def _anda(self, n, nome):
        self.feito += n
        if self.para_ja:
            raise Parou
        if time.monotonic() - self.t > .15:
            self.t = time.monotonic()
            self.avisa({"nome": nome, "mover": self.mover, "parte": self.feito / self.total if self.total else 0})

    def _arquivo(self, de, para):
        if os.path.islink(de):
            os.symlink(os.readlink(de), para)
            return
        if not stat.S_ISREG(os.lstat(de).st_mode):
            raise OSError("tem um arquivo especial que não dá para copiar")
        with open(de, "rb") as a, open(para, "xb") as b:
            while bloco := a.read(4 << 20):
                b.write(bloco)
                self._anda(len(bloco), os.path.basename(de))
            b.flush()
            os.fsync(b.fileno())
        shutil.copystat(de, para)

    def _copia(self, de, para):
        """Vai para um nome provisorio e so no fim ganha o nome certo: pela metade nunca parece pronto."""
        prov = os.path.join(os.path.dirname(para), f".{os.path.basename(para)}.parcial")
        self._limpa(prov)
        try:
            if os.path.isdir(de) and not os.path.islink(de):
                os.makedirs(prov)
                for r, ds, fs in os.walk(de):
                    rel = os.path.relpath(r, de)
                    for d in ds:
                        o = os.path.join(r, d)
                        if os.path.islink(o):
                            os.symlink(os.readlink(o), os.path.join(prov, rel, d))
                        else:
                            os.makedirs(os.path.join(prov, rel, d), exist_ok=True)
                    for f in fs:
                        self._arquivo(os.path.join(r, f), os.path.join(prov, rel, f))
            else:
                self._arquivo(de, prov)
            os.rename(prov, para)
        except BaseException:
            self._limpa(prov)
            raise

    @staticmethod
    def _limpa(prov):
        if os.path.isdir(prov) and not os.path.islink(prov):
            shutil.rmtree(prov, ignore_errors=True)
        elif os.path.lexists(prov):
            os.unlink(prov)

    def _roda(self):
        ok, erro = 0, ""
        try:
            self.total = sum(self._mede(p) for p in self.lista)
            livre = shutil.disk_usage(self.para).free
            outro = [p for p in self.lista if os.lstat(p).st_dev != os.stat(self.para).st_dev]
            if (sum(self._mede(p) for p in outro) if self.mover else self.total) > livre - (200 << 20):
                raise OSError("não cabe: falta espaço")
            for p in self.lista:
                self._um(p)
                ok += 1
        except Parou:
            erro = "parado"
        except (OSError, shutil.Error) as e:
            erro = e.strerror or str(e)
            print("arquivos:", type(e).__name__, e.errno if isinstance(e, OSError) else "", flush=True)
        self.fim(ok, erro)

    def _um(self, p):
        nome, para = os.path.basename(p), os.path.realpath(self.para)
        real = os.path.join(os.path.realpath(os.path.dirname(p)), nome)
        if (para + "/").startswith(real + "/") and not os.path.islink(p):
            raise OSError("não dá para pôr uma pasta dentro dela mesma")
        mesma = os.path.dirname(real) == para
        if mesma and self.mover:
            return
        alvo = os.path.join(para, nome)
        if os.path.lexists(alvo):
            if self.troca and not mesma:
                lixeira.joga(alvo)
            else:
                alvo = os.path.join(para, lixeira._livre(para, nome))
        if self.mover and os.lstat(p).st_dev == os.stat(para).st_dev:
            os.rename(p, alvo)
            return
        self._copia(p, alvo)
        if self.mover:      # outro disco: so tira o original depois de a copia estar inteira
            if self._mede(p) != self._mede(alvo):
                raise OSError("a cópia não ficou igual; o original continua lá")
            if os.path.isdir(p) and not os.path.islink(p):
                shutil.rmtree(p)
            else:
                os.unlink(p)
