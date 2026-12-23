"""Conta simples escrita na busca: "12*8", "3,5 x 4", "20% de 150", "(2+3)/4". Nada alem de numeros e sinais e aceito."""
import ast
import operator as op
import re

FAZ = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv, ast.Mod: op.mod}


def _v(n):
    if isinstance(n, ast.Constant) and type(n.value) in (int, float):
        return n.value
    if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
        return -_v(n.operand) if isinstance(n.op, ast.USub) else _v(n.operand)
    if isinstance(n, ast.BinOp) and type(n.op) in FAZ:
        return FAZ[type(n.op)](_v(n.left), _v(n.right))
    raise ValueError


def conta(t):
    """O resultado escrito do nosso jeito, ou ""."""
    s = t.strip().lower().rstrip("=").strip()
    if len(s) > 60 or re.fullmatch(r"\d+-\d+-\d+|\d{4,}-\d{4,}", s) or not re.search(r"\d", s) or not re.fullmatch(r"[\d\s.,+\-*/x×÷()%de]+", s):
        return ""
    s = re.sub(r"(\d+(?:[.,]\d+)?)\s*%\s*de\s+", r"\1/100*", s)
    s = re.sub(r"(?<=\d)\.(?=\d{3}(\D|$))", "", s) if "," in s else s        # 1.500,50
    s = s.replace(",", ".").replace("×", "*").replace("x", "*").replace("÷", "/")
    if not re.search(r"[\d)]\s*[+\-*/%]\s*[\d(\-]", s) or re.search(r"[de]", s):
        return ""
    try:
        r = round(float(_v(ast.parse(s, mode="eval").body)), 6)
    except (ValueError, SyntaxError, ZeroDivisionError, OverflowError, RecursionError):
        return ""
    if abs(r) >= 1e15:
        return ""
    i, _, f = f"{r:,.6f}".rstrip("0").rstrip(".").partition(".")
    i = i.replace(",", ".")
    return i + ("," + f if f else "")
