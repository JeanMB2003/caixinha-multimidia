"""A segunda parte de assistente.py: as abas, com o servico de pe e caindo."""
import sys

exec(compile(open(sys.argv[1].replace("_abas", ""), encoding="utf8").read(), "assistente.py", "exec"))
