"""Calculul suprafețelor din coordonatele Stereo 70 (fără interfață, ca să poată fi verificat separat).

Convenție (ca în e-PROVOL): X = nord, Y = est; în fișierele XYZ prima coordonată este X, a doua Y."""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Punct:
    nume: str
    x: float          # nord
    y: float          # est
    z: float | None = None


@dataclass
class Rezultat:
    puncte: list[Punct]
    avertismente: list[str] = field(default_factory=list)


_SEP = re.compile(r"[;\t ]+")


def _numar(s: str) -> float:
    return float(s.strip().replace(",", "."))


def _e_numar(s: str) -> bool:
    try:
        _numar(s)
        return True
    except ValueError:
        return False


def citeste_puncte(text: str) -> Rezultat:
    """Citește puncte din text (fișier .xyz, .txt, .csv): „nr X Y [Z]” sau „X Y [Z]”; separatori spațiu, tab, ; sau ,."""
    puncte: list[Punct] = []
    avert: list[str] = []
    for nr_linie, linie in enumerate(text.splitlines(), 1):
        l = linie.strip()
        if not l or l.startswith("#"):
            continue
        t = [x for x in _SEP.split(l) if x]
        if len(t) < 3 and "," in l:                 # separat doar prin virgulă
            t = [x.strip() for x in l.split(",") if x.strip()]
        if len(t) < 2:
            continue
        numerice = [_e_numar(x) for x in t]
        if not any(numerice[1:]):                   # cap de tabel
            continue
        try:
            if len(t) >= 3 and (not numerice[0] or abs(_numar(t[0])) < 100000):
                nume, x, y = t[0], _numar(t[1]), _numar(t[2])
                z = _numar(t[3]) if len(t) > 3 and numerice[3] else None
            else:
                nume, x, y = str(len(puncte) + 1), _numar(t[0]), _numar(t[1])
                z = _numar(t[2]) if len(t) > 2 and numerice[2] else None
        except (ValueError, IndexError):
            avert.append(f"Linia {nr_linie} nu a putut fi citită: „{l}”")
            continue
        puncte.append(Punct(nume, x, y, z))
    # conturul închis: ultimul punct identic cu primul se scoate
    if len(puncte) > 3 and abs(puncte[0].x - puncte[-1].x) < 0.001 and abs(puncte[0].y - puncte[-1].y) < 0.001:
        puncte.pop()
        avert.append("Ultimul punct era identic cu primul (contur închis) și nu a fost numărat de două ori.")
    avert += verifica(puncte)
    return Rezultat(puncte, avert)


def citeste_fisier(cale: str | Path) -> Rezultat:
    b = Path(cale).read_bytes()
    for cod in ("utf-8-sig", "cp1250", "latin-1"):
        try:
            return citeste_puncte(b.decode(cod))
        except UnicodeDecodeError:
            continue
    return citeste_puncte(b.decode("latin-1", errors="replace"))


def verifica(p: list[Punct]) -> list[str]:
    a = []
    if len(p) < 3:
        a.append("Un contur are nevoie de cel puțin 3 puncte.")
        return a
    for pt in p:
        if not (200000 <= pt.x <= 800000 and 100000 <= pt.y <= 900000):
            a.append(f"Punctul {pt.nume} ({pt.x:.2f}; {pt.y:.2f}) nu pare în Stereo 70 "
                     "(X nord 200.000–800.000, Y est 100.000–900.000). Verifică ordinea coloanelor.")
            break
    vazute = {}
    for pt in p:
        k = (round(pt.x, 2), round(pt.y, 2))
        if k in vazute:
            a.append(f"Punctele {vazute[k]} și {pt.nume} au aceleași coordonate.")
        vazute[k] = pt.nume
    if se_intersecteaza(p):
        a.append("Conturul se intersectează cu el însuși: punctele nu sunt în ordinea conturului.")
    return a


def suprafata_m2(p: list[Punct]) -> float:
    """Metoda Gauss (formula trapezelor) pe punctele în ordinea conturului."""
    n = len(p)
    if n < 3:
        return 0.0
    s = sum(p[i].x * (p[(i + 1) % n].y - p[i - 1].y) for i in range(n))
    return abs(s) / 2


def km2_rotunjit(m2: float) -> float:
    """Suprafața în km² cu trei zecimale, rotunjită matematic (0,0005 → în sus), cum se trece în acte."""
    from decimal import ROUND_HALF_UP, Decimal
    return float((Decimal(repr(m2)) / Decimal(1_000_000)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP))


def perimetru_m(p: list[Punct]) -> float:
    n = len(p)
    return sum(math.hypot(p[(i + 1) % n].x - p[i].x, p[(i + 1) % n].y - p[i].y) for i in range(n)) if n > 1 else 0.0


def _seg_inters(a, b, c, d) -> bool:
    def o(p, q, r):
        v = (q[1] - p[1]) * (r[0] - q[0]) - (q[0] - p[0]) * (r[1] - q[1])
        return 0 if abs(v) < 1e-9 else (1 if v > 0 else 2)
    o1, o2, o3, o4 = o(a, b, c), o(a, b, d), o(c, d, a), o(c, d, b)
    return o1 != o2 and o3 != o4 and 0 not in (o1, o2, o3, o4)


def se_intersecteaza(p: list[Punct]) -> bool:
    n = len(p)
    if n < 4:
        return False
    s = [((p[i].x, p[i].y), (p[(i + 1) % n].x, p[(i + 1) % n].y)) for i in range(n)]
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            if _seg_inters(*s[i], *s[j]):
                return True
    return False
