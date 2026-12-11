"""Importul și exportul datelor de bază în Excel (foile „Firme”, „Perimetre”, „UAT”).

La import, o firmă existentă (același CUI sau, fără CUI, aceeași denumire) se actualizează doar cu
celulele completate; una nouă se adaugă. Perimetrele se recunosc după denumire, iar titularul și
substanța după denumirea lor. Celulele goale din Excel nu șterg nimic din program."""
from __future__ import annotations

import sqlite3
from pathlib import Path

FIRME = [("denumire", "Denumire"), ("cui", "CUI"), ("reg_com", "Nr. Reg. Com."),
         ("admin_nume", "Administrator – nume"), ("admin_prenume", "Administrator – prenume"),
         ("judet", "Județ"), ("localitate", "Localitate"), ("cod_postal", "Cod poștal"),
         ("adresa", "Adresă (stradă, nr.)"), ("telefon", "Telefon"), ("email", "E-mail"), ("iban", "IBAN"),
         ("banca", "Banca"), ("trezorerie", "Trezorerie"), ("izrm", "IZRM"), ("inspector", "Inspector"),
         ("email_inspector", "E-mail inspector")]
# alte denumiri acceptate la import pentru aceleași coloane
ALIAS = {"email": "E-mail inspector", "e-mail inspector": "E-mail inspector", "adresă": "Adresă (stradă, nr.)",
         "reg. comerțului": "Nr. Reg. Com.", "bancă": "Banca", "administrator nume": "Administrator – nume",
         "administrator prenume": "Administrator – prenume"}
PERIMETRE = ["Perimetru", "Substanță", "Nr. puncte", "Suprafață totală km²", "Titular", "Act",
             "Nr. act", "Data actului", "Observații"]
UAT = ["Perimetru", "UAT", "Suprafață în UAT km²"]
TITLURI = {t for _, t in FIRME} | set(PERIMETRE) | set(UAT)


def _text(v):
    if v is None:
        return None
    import datetime
    if isinstance(v, (datetime.datetime, datetime.date)):
        return f"{v:%d.%m.%Y}"
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    s = str(v).strip()
    return s or None


def _numar(v):
    if v is None or str(v).strip() == "":
        return None
    if isinstance(v, (int, float)):
        return float(v)
    return float(str(v).strip().replace(" ", "").replace(",", "."))


def _foaie(wb, nume):
    for ws in wb.worksheets:
        if ws.title.strip().lower() == nume.lower():
            return ws
    return None


def _randuri(ws):
    rows = ws.iter_rows(values_only=True)
    try:
        cap = [(_text(h) or "") for h in next(rows)]
        cap = [h if h in TITLURI else ALIAS.get(h.lower(), h) for h in cap]
    except StopIteration:
        return
    for r in rows:
        if r is None or all(v is None or str(v).strip() == "" for v in r):
            continue
        yield {cap[i]: r[i] for i in range(min(len(cap), len(r))) if cap[i]}


def importa(con: sqlite3.Connection, fisier: str | Path) -> dict[str, int]:
    from openpyxl import load_workbook
    wb = load_workbook(fisier, data_only=True)
    rez = {"firme noi": 0, "firme actualizate": 0, "perimetre noi": 0, "perimetre actualizate": 0, "UAT": 0}

    ws = _foaie(wb, "Firme")
    if ws is not None:
        for r in _randuri(ws):
            val = {camp: _text(r.get(titlu)) for camp, titlu in FIRME}
            if not val["denumire"]:
                continue
            ex = None
            if val["cui"]:
                ex = con.execute("SELECT id FROM firme WHERE cui=?", (val["cui"],)).fetchone()
            if ex is None:
                ex = con.execute("SELECT id FROM firme WHERE denumire=?", (val["denumire"],)).fetchone()
            pline = {k: v for k, v in val.items() if v is not None}
            if ex:
                con.execute(f"UPDATE firme SET {', '.join(k + '=?' for k in pline)} WHERE id=?", (*pline.values(), ex[0]))
                rez["firme actualizate"] += 1
            else:
                con.execute(f"INSERT INTO firme({', '.join(pline)}) VALUES ({', '.join('?' * len(pline))})",
                            tuple(pline.values()))
                rez["firme noi"] += 1
            if val["trezorerie"]:
                from .baza import adauga_trezorerie
                adauga_trezorerie(con, val, val["trezorerie"])

    ws = _foaie(wb, "Perimetre")
    if ws is not None:
        for r in _randuri(ws):
            nume = _text(r.get("Perimetru"))
            if not nume:
                continue
            sub = _text(r.get("Substanță"))
            sid = None
            if sub:
                x = con.execute("SELECT id FROM substante WHERE lower(denumire)=lower(?) OR lower(cod)=lower(?)",
                                (sub, sub)).fetchone()
                sid = x[0] if x else con.execute("INSERT INTO substante(denumire) VALUES (?)", (sub,)).lastrowid
            tit = _text(r.get("Titular"))
            fid = None
            if tit:
                x = con.execute("SELECT id FROM firme WHERE lower(denumire)=lower(?)", (tit,)).fetchone()
                fid = x[0] if x else con.execute("INSERT INTO firme(denumire) VALUES (?)", (tit,)).lastrowid
            act = _text(r.get("Act"))
            if act:
                act = "Licență" if act.lower().startswith("lic") else "Permis" if act.lower().startswith("perm") else act
            pct = _numar(r.get("Nr. puncte"))
            val = {"denumire": nume, "substanta_id": sid, "nr_puncte": int(pct) if pct is not None else None,
                   "suprafata_km2": _numar(r.get("Suprafață totală km²")), "firma_id": fid, "tip_act": act,
                   "nr_act": _text(r.get("Nr. act")), "data_act": _text(r.get("Data actului")),
                   "observatii": _text(r.get("Observații"))}
            pline = {k: v for k, v in val.items() if v is not None}
            ex = con.execute("SELECT id FROM perimetre WHERE lower(denumire)=lower(?)", (nume,)).fetchone()
            if ex:
                con.execute(f"UPDATE perimetre SET {', '.join(k + '=?' for k in pline)} WHERE id=?", (*pline.values(), ex[0]))
                rez["perimetre actualizate"] += 1
            else:
                con.execute(f"INSERT INTO perimetre({', '.join(pline)}) VALUES ({', '.join('?' * len(pline))})",
                            tuple(pline.values()))
                rez["perimetre noi"] += 1

    ws = _foaie(wb, "UAT")
    if ws is not None:
        for r in _randuri(ws):
            nume, uat = _text(r.get("Perimetru")), _text(r.get("UAT"))
            if not nume or not uat:
                continue
            p = con.execute("SELECT id FROM perimetre WHERE lower(denumire)=lower(?)", (nume,)).fetchone()
            if not p:
                continue
            s = _numar(r.get("Suprafață în UAT km²"))
            ex = con.execute("SELECT id FROM perimetre_uat WHERE perimetru_id=? AND lower(uat)=lower(?)", (p[0], uat)).fetchone()
            if ex:
                con.execute("UPDATE perimetre_uat SET suprafata_km2=? WHERE id=?", (s, ex[0]))
            else:
                con.execute("INSERT INTO perimetre_uat(perimetru_id, uat, suprafata_km2) VALUES (?,?,?)", (p[0], uat, s))
            rez["UAT"] += 1
    from .baza import completeaza_coduri_lipsa
    completeaza_coduri_lipsa(con)
    con.commit()
    return rez


def exporta(con: sqlite3.Connection, fisier: str | Path) -> None:
    """Toate firmele, perimetrele și suprafețele pe UAT, în aceeași formă în care se importă."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    cap = Font(bold=True)
    fond = PatternFill("solid", fgColor="D9E2EC")

    def foaie(ws, titluri, randuri, latimi):
        ws.append(titluri)
        for c in ws[1]:
            c.font, c.fill = cap, fond
        for r in randuri:
            ws.append(list(r))
        for i, l in enumerate(latimi):
            ws.column_dimensions[chr(65 + i)].width = l
        ws.freeze_panes = "A2"

    ws = wb.active
    ws.title = "Firme"
    foaie(ws, [t for _, t in FIRME],
          con.execute(f"SELECT {', '.join(c for c, _ in FIRME)} FROM firme ORDER BY denumire COLLATE NOCASE"),
          [30, 12, 16, 18, 20, 14, 26, 10, 36, 14, 30, 28, 16, 24, 14, 18, 30])
    foaie(wb.create_sheet("Perimetre"), PERIMETRE, con.execute(
        "SELECT p.denumire, s.denumire, p.nr_puncte, p.suprafata_km2, f.denumire, p.tip_act, p.nr_act, p.data_act, "
        "p.observatii FROM perimetre p LEFT JOIN substante s ON s.id=p.substanta_id "
        "LEFT JOIN firme f ON f.id=p.firma_id ORDER BY p.denumire COLLATE NOCASE"), [20, 18, 10, 18, 28, 10, 12, 14, 30])
    foaie(wb.create_sheet("UAT"), UAT, con.execute(
        "SELECT p.denumire, u.uat, u.suprafata_km2 FROM perimetre_uat u JOIN perimetre p ON p.id=u.perimetru_id "
        "ORDER BY p.denumire COLLATE NOCASE, u.uat"), [20, 26, 20])
    wb.save(fisier)
