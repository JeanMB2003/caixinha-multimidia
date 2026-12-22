"""Entende hora e duracao escritas ou ditas: "6:30", "6 e meia", "10 min arroz", "1h30", "90 segundos"."""
import re

UN = {"h": 3600, "hora": 3600, "horas": 3600, "m": 60, "min": 60, "minuto": 60, "minutos": 60, "s": 1, "seg": 1, "segundo": 1, "segundos": 1}


def hora(s):
    """(h, m, resto do texto) ou None."""
    m = re.match(r"\s*(?:as\s+|às\s+)?(\d{1,2})(?:\s*(?::|h|e)\s*(\d{2}|meia)\b|\s*h(?:oras?)?\b)?\s*(.*)$", str(s or ""), re.I)
    if not m:
        return None
    h, mi = int(m[1]), 30 if (m[2] or "").lower() == "meia" else int(m[2] or 0)
    return (h, mi, m[3].strip()) if h < 24 and mi < 60 else None


def duracao(s):
    """(segundos, resto do texto) ou None. So o numero = minutos; 5:00 = cinco minutos."""
    s = str(s or "").strip()
    m = re.match(r"(\d{1,3}):(\d{2})(?::(\d{2}))?\b\s*(.*)$", s)
    if m:
        a, b, c = int(m[1]), int(m[2]), m[3]
        t = a * 3600 + b * 60 + int(c) if c else a * 60 + b
        return (t, m[4]) if t else None
    t, achou = 0, False
    while (m := re.match(r"(?:e\s+)?(\d{1,4})\s*(horas?|h|minutos?|min|m|segundos?|seg|s)?(?![a-zà-ú])\s*", s, re.I)):
        u = (m[2] or "").lower()
        t += int(m[1]) * UN.get(u, 60)
        s, achou = s[m.end():], True
        if not u:
            break
    s = re.sub(r"^(de|do|da|para o|para a|para)\s+", "", s, flags=re.I)
    return (min(t, 86400), s.strip()) if achou and t else None
