"""Baza de date e-EEM (un singur fișier SQLite în Documente\\e-EEMPRO) și copiile de siguranță.

Principii (din analiza programului, 11.12.2026):
- firmele și perimetrele se introduc o singură dată; toate modulele își iau datele de aici;
- parametrii (cote, indici, curs euro) au perioadă de valabilitate: o valoare nouă = un rând nou,
  cele vechi rămân pentru perioadele trecute;
- fiecare calcul își va păstra parametrii folosiți (în tabelele modulelor de calcul).
"""
from __future__ import annotations

import datetime
import os
import shutil
import sqlite3
from pathlib import Path

NUME = "e-EEMPRO"
PASTREAZA_COPII = 30


def documente() -> Path:
    """Dosarul de lucru: Documente\\e-EEMPRO (sau variabila EEM_DOSAR, folosită la teste)."""
    if os.environ.get("EEM_DOSAR"):
        return Path(os.environ["EEM_DOSAR"])
    if os.name == "nt":
        try:
            import ctypes.wintypes
            buf = ctypes.create_unicode_buffer(ctypes.wintypes.MAX_PATH)
            ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf)   # CSIDL_PERSONAL
            return Path(buf.value) / NUME
        except Exception:
            pass
    return Path.home() / "Documents" / NUME


def fisier_baza() -> Path:
    return documente() / "eem_date.sqlite"


def dosar_copii() -> Path:
    return documente() / "copii de siguranta"


SCHEMA = """
CREATE TABLE IF NOT EXISTS firme (
    id INTEGER PRIMARY KEY, denumire TEXT NOT NULL DEFAULT '', cui TEXT, reg_com TEXT,
    administrator TEXT, adresa TEXT, telefon TEXT, email TEXT, iban TEXT, banca TEXT,
    trezorerie TEXT, izrm TEXT, inspector TEXT);
CREATE TABLE IF NOT EXISTS substante (
    id INTEGER PRIMARY KEY, denumire TEXT NOT NULL DEFAULT '', cod TEXT, um TEXT);
CREATE TABLE IF NOT EXISTS perimetre (
    id INTEGER PRIMARY KEY, denumire TEXT NOT NULL DEFAULT '',
    substanta_id INTEGER REFERENCES substante(id), nr_puncte INTEGER,
    suprafata_km2 REAL, firma_id INTEGER REFERENCES firme(id),
    tip_act TEXT, nr_act TEXT, data_act TEXT, observatii TEXT);
CREATE TABLE IF NOT EXISTS perimetre_uat (
    id INTEGER PRIMARY KEY, perimetru_id INTEGER NOT NULL REFERENCES perimetre(id) ON DELETE CASCADE,
    uat TEXT, suprafata_km2 REAL);
CREATE TABLE IF NOT EXISTS indici_anrm (
    id INTEGER PRIMARY KEY, an INTEGER UNIQUE, rata_medie REAL);
CREATE TABLE IF NOT EXISTS curs_euro (
    id INTEGER PRIMARY KEY, an_aplicare INTEGER UNIQUE, curs REAL, data_publicarii TEXT);
CREATE TABLE IF NOT EXISTS cote_redeventa (
    id INTEGER PRIMARY KEY, substanta_id INTEGER REFERENCES substante(id),
    an_de_la INTEGER, trim_de_la INTEGER, cota_eur REAL, observatii TEXT);
CREATE TABLE IF NOT EXISTS cote_taxa_exploatare (
    id INTEGER PRIMARY KEY, an INTEGER UNIQUE, cota_lei_km2 REAL);
CREATE TABLE IF NOT EXISTS taxa_verificare (
    id INTEGER PRIMARY KEY, de_la_data TEXT, baza_lei REAL, puncte_incluse INTEGER,
    lei_punct_suplimentar REAL, act TEXT);
CREATE TABLE IF NOT EXISTS transe_cota_valorica (
    id INTEGER PRIMARY KEY, de_la_data TEXT, pana_la_lei REAL, procent REAL, act TEXT);
CREATE TABLE IF NOT EXISTS repartizare_redeventa (
    id INTEGER PRIMARY KEY, de_la_data TEXT, stat_pct REAL, judet_pct REAL, uat_pct REAL, act TEXT);
CREATE TABLE IF NOT EXISTS setari (cheie TEXT PRIMARY KEY, valoare TEXT);
CREATE TABLE IF NOT EXISTS trezorerii (id INTEGER PRIMARY KEY, denumire TEXT NOT NULL DEFAULT '', judet TEXT,
    cont_redeventa TEXT, cont_taxa_exploatare TEXT, cont_taxa_verificare TEXT, observatii TEXT);
CREATE TABLE IF NOT EXISTS contururi (
    id INTEGER PRIMARY KEY, perimetru_id INTEGER NOT NULL REFERENCES perimetre(id) ON DELETE CASCADE,
    uat_id INTEGER REFERENCES perimetre_uat(id) ON DELETE CASCADE,   -- gol = perimetrul întreg
    fisier TEXT, data_import TEXT, suprafata_m2 REAL);
CREATE TABLE IF NOT EXISTS puncte (
    id INTEGER PRIMARY KEY, contur_id INTEGER NOT NULL REFERENCES contururi(id) ON DELETE CASCADE,
    ordine INTEGER, nume TEXT, x REAL, y REAL, z REAL);
"""

# Valori inițiale (se pun doar într-o bază nouă; toate se pot modifica în program)
SUBSTANTE = [("Andezit", "AND", "to"), ("Argilă", "ARG", "mc"), ("Bentonită", "BEN", "to"),
             ("Calcar", "CAL", "to"), ("Diabaz", "DIA", "to"), ("Gresie", "GRE", "to"),
             ("Nisip și pietriș", "NP", "mc"), ("Perlit", "PER", "to")]
# Rata medie anuală INS (%); 2023–2025 verificate, restul de verificat cu INS / ANRM
INDICI = {1999: 45.8, 2000: 45.7, 2001: 34.5, 2002: 22.5, 2003: 15.3, 2004: 11.9, 2005: 9.0,
          2006: 6.56, 2007: 4.84, 2008: 7.85, 2009: 5.59, 2010: 6.09, 2011: 5.79, 2012: 3.33,
          2013: 3.98, 2014: 1.07, 2015: -0.59, 2016: -1.55, 2017: 1.34, 2018: 4.63, 2019: 3.83,
          2020: 2.63, 2021: 5.05, 2022: 13.8, 2023: 10.4, 2024: 5.6, 2025: 7.3}


# Cursul euro (JO al UE, prima zi lucrătoare din octombrie a anului anterior), pe anul în care se aplică
CURS_EURO = {2015: 4.4090, 2016: 4.4159, 2017: 4.4505, 2018: 4.5878, 2019: 4.6605, 2020: 4.7511, 2021: 4.8740,
             2022: 4.9470, 2023: 4.9479, 2024: 4.9748, 2025: 4.9759, 2026: 5.0821}
# Cota taxei de exploatare (lei / km²), pe ani (lista ing. Mihai Nemeti, 11.12.2026)
TAXA_EXPLOATARE = {2015: 34180, 2016: 34180, 2017: 34180, 2018: 34180, 2019: 34180, 2020: 35923, 2021: 35923,
                   2022: 41275, 2023: 48044, 2024: 53041, 2025: 56011, 2026: 60100}


# Trezoreriile și conturile lor (lista ing. Mihai Nemeti, 11.12.2026): denumire, județ, cont redevențe miniere,
# cont taxe de exploatare. „X” face parte din IBAN-ul conturilor de venituri ale bugetului de stat.
TREZORERII = [
    ("ARAD", "Arad", "RO12TREZ0212030010501XXX", "RO34TREZ02120160104XXXXX"),
    ("BAIA MARE", "Maramureș", "RO16TREZ4362030010501XXX", "RO46TREZ43620160104XXXXX"),
    ("CAREI", "Satu Mare", "RO54TREZ5472030010501XXX", "RO63TREZ54720160104XXXXX"),
    ("CLUJ", "Cluj", "RO84TREZ2162030010501XXX", "RO56TREZ21620160104XXXXX"),
    ("NEGREȘTI OAȘ", "Satu Mare", "RO29TREZ5482030010501XXX", "RO85TREZ54820160104XXXXX"),
    ("SALONTA", "Bihor", "RO14TREZ0832030010501XXX", "RO40TREZ08320160104XXXXX"),
    ("SATU MARE", "Satu Mare", "RO79TREZ5462030010501XXX", "RO41TREZ54620160104XXXXX"),
    ("SIBIU", "Sibiu", "RO08TREZ5762030010501XXX", "RO22TREZ57620160104XXXXX"),
    ("SIGHET", "Maramureș", "RO88TREZ4372030010501XXX", "RO68TREZ43720160104XXXXX"),
    ("TĂȘNAD", "Satu Mare", "RO04TREZ5492030010501XXX", "RO10TREZ54920160104XXXXX"),
    ("VIȘEUL DE SUS", "Maramureș", "RO85TREZ4412030010501XXX", "RO59TREZ44120160104XXXXX"),
]


def _initial(con: sqlite3.Connection) -> None:
    for an, cota in TAXA_EXPLOATARE.items():
        con.execute("INSERT OR IGNORE INTO cote_taxa_exploatare(an, cota_lei_km2) VALUES (?, ?)", (an, cota))
    for den, jud, red, tax in TREZORERII:
        ex = con.execute("SELECT id, cont_redeventa, cont_taxa_exploatare, judet FROM trezorerii "
                         "WHERE upper(denumire) = upper(?)", (den,)).fetchone()
        if ex is None:
            con.execute("INSERT INTO trezorerii(denumire, judet, cont_redeventa, cont_taxa_exploatare) VALUES (?,?,?,?)",
                        (den, jud, red, tax))
        else:   # completează doar ce lipsește; nu suprascrie ce a scris utilizatorul
            con.execute("UPDATE trezorerii SET cont_redeventa=COALESCE(cont_redeventa, ?), "
                        "cont_taxa_exploatare=COALESCE(cont_taxa_exploatare, ?), judet=COALESCE(judet, ?) WHERE id=?",
                        (red, tax, jud, ex[0]))
    for an, curs in CURS_EURO.items():
        con.execute("INSERT OR IGNORE INTO curs_euro(an_aplicare, curs) VALUES (?, ?)", (an, curs))
    if con.execute("SELECT COUNT(*) FROM substante").fetchone()[0] == 0:
        con.executemany("INSERT INTO substante(denumire, cod, um) VALUES (?,?,?)", SUBSTANTE)
    if con.execute("SELECT COUNT(*) FROM indici_anrm").fetchone()[0] == 0:
        con.executemany("INSERT INTO indici_anrm(an, rata_medie) VALUES (?,?)", INDICI.items())
    if con.execute("SELECT COUNT(*) FROM repartizare_redeventa").fetchone()[0] == 0:
        con.execute("INSERT INTO repartizare_redeventa(de_la_data, stat_pct, judet_pct, uat_pct, act) "
                    "VALUES ('2000-01-01', 20, 35, 45, 'de completat')")
    if con.execute("SELECT COUNT(*) FROM taxa_verificare").fetchone()[0] == 0:
        con.execute("INSERT INTO taxa_verificare(de_la_data, baza_lei, puncte_incluse, "
                    "lei_punct_suplimentar, act) VALUES ('2026-01-01', 720, 5, 150, 'de verificat cu ordinul ANRM')")
    if con.execute("SELECT COUNT(*) FROM transe_cota_valorica").fetchone()[0] == 0:
        con.executemany("INSERT INTO transe_cota_valorica(de_la_data, pana_la_lei, procent, act) VALUES (?,?,?,?)",
                        [("2026-01-01", 500000, 1.0, "exemplu – de completat din ordin"),
                         ("2026-01-01", 600000, 0.8, "exemplu – de completat din ordin")])


def _coloane(con: sqlite3.Connection, tabela: str) -> set[str]:
    return {r[1] for r in con.execute(f"PRAGMA table_info({tabela})")}


def _actualizeaza(con: sqlite3.Connection) -> None:
    """Aduce o bază mai veche la structura curentă, fără să piardă date."""
    c = _coloane(con, "firme")
    if "admin_nume" not in c:
        # 0.1.2: administratorul are nume și prenume separate (documentele le folosesc separat)
        con.execute("ALTER TABLE firme ADD COLUMN admin_nume TEXT")
        con.execute("ALTER TABLE firme ADD COLUMN admin_prenume TEXT")
        for id_f, tot in con.execute("SELECT id, administrator FROM firme WHERE administrator IS NOT NULL").fetchall():
            parti = tot.split(maxsplit=1)
            con.execute("UPDATE firme SET admin_nume=?, admin_prenume=? WHERE id=?",
                        (parti[0], parti[1] if len(parti) > 1 else None, id_f))
    if "localitate" not in c:
        # 0.1.3: localitatea și codul poștal separat de adresă (stradă, număr)
        con.execute("ALTER TABLE firme ADD COLUMN localitate TEXT")
        con.execute("ALTER TABLE firme ADD COLUMN cod_postal TEXT")
    if "email_inspector" not in c:
        con.execute("ALTER TABLE firme ADD COLUMN email_inspector TEXT")
    t = _coloane(con, "trezorerii")
    for col in ("cont_redeventa", "cont_taxa_exploatare", "cont_taxa_verificare", "observatii"):
        if col not in t:
            con.execute(f"ALTER TABLE trezorerii ADD COLUMN {col} TEXT")
    if "judet" not in c:
        con.execute("ALTER TABLE firme ADD COLUMN judet TEXT")


def deschide(cale: Path | None = None) -> sqlite3.Connection:
    cale = cale or fisier_baza()
    cale.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(cale))
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SCHEMA)
    _actualizeaza(con)
    _initial(con)
    completeaza_coduri_lipsa(con)
    con.commit()
    return con


def copie_de_siguranta(cale: Path | None = None) -> Path | None:
    """Copie la fiecare pornire; se păstrează ultimele 30."""
    cale = cale or fisier_baza()
    if not cale.exists():
        return None
    d = dosar_copii()
    d.mkdir(parents=True, exist_ok=True)
    tinta = d / f"eem_date_{datetime.datetime.now():%Y-%m-%d_%H%M%S}.sqlite"
    src = sqlite3.connect(str(cale))
    dst = sqlite3.connect(str(tinta))
    with dst:
        src.backup(dst)
    src.close()
    dst.close()
    copii = sorted(d.glob("eem_date_*.sqlite"))
    for vechi in copii[:-PASTREAZA_COPII]:
        try:
            vechi.unlink()
        except OSError:
            pass
    return tinta


def ultima_copie() -> str:
    copii = sorted(dosar_copii().glob("eem_date_*.sqlite"))
    if not copii:
        return "nicio copie încă"
    t = datetime.datetime.fromtimestamp(copii[-1].stat().st_mtime)
    return f"{t:%d.%m.%Y %H:%M}"


def um_substanta(con: sqlite3.Connection, substanta_id) -> str:
    r = con.execute("SELECT um FROM substante WHERE id=?", (substanta_id,)).fetchone()
    return (r[0] or "") if r else ""


def indice_anrm(con: sqlite3.Connection, an: int) -> float | None:
    """Indicele ANRM al anului N = 1 + rata medie anuală INS a anului N-1 (ex. I2024 = 1,104)."""
    r = con.execute("SELECT rata_medie FROM indici_anrm WHERE an=?", (an - 1,)).fetchone()
    return None if r is None or r[0] is None else 1 + r[0] / 100


_LOCALITATI = None


def localitati() -> dict[str, list[str]]:
    """Județele și localitățile din România (SIRUTA): {județ: [localități]}; satele apar cu comuna lor."""
    global _LOCALITATI
    if _LOCALITATI is None:
        import json
        import sys
        baza_res = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1])) / "resurse" / "localitati.json"
        try:
            _LOCALITATI = json.loads(baza_res.read_text(encoding="utf-8"))
        except OSError:
            _LOCALITATI = {}
    return _LOCALITATI


def judete(con=None, valori=None) -> list[str]:
    return sorted(localitati(), key=str.lower)


def localitati_judet(con, valori) -> list[str]:
    return localitati().get((valori or {}).get("judet") or "", [])


def trezorerii_judet(con, valori) -> list[str]:
    """Trezoreriile din nomenclator; dacă firma are județ, întâi cele din județul ei."""
    j = (valori or {}).get("judet")
    rez = [r[0] for r in con.execute(
        "SELECT denumire FROM trezorerii WHERE denumire <> '' ORDER BY (judet IS NOT ?) , denumire COLLATE NOCASE", (j,))]
    return rez


def adauga_trezorerie(con, valori, text: str) -> None:
    if not con.execute("SELECT 1 FROM trezorerii WHERE denumire = ?", (text,)).fetchone():
        con.execute("INSERT INTO trezorerii(denumire, judet) VALUES (?, ?)", (text, (valori or {}).get("judet")))


_CODURI = None


def _u(s: str) -> str:
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower().replace("-", " ").strip()


def cod_postal(judet: str | None, localitate: str | None) -> str | None:
    """Codul poștal al localității (Poșta Română, prin baza publică „baza-de-date-localitati-romania”).
    Pentru orașele de peste 50.000 de locuitori codul depinde de stradă, deci nu se completează automat."""
    global _CODURI
    if not judet or not localitate:
        return None
    if _CODURI is None:
        import json
        import re
        import sys
        f = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1])) / "resurse" / "coduri_postale.json"
        try:
            _CODURI = json.loads(f.read_text(encoding="utf-8"))
        except OSError:
            _CODURI = {"coduri": {}, "mari": {}}
    import re
    m = re.match(r"^(.*?)\s*\(com\. (.*)\)$", localitate)
    baza_, com = (m.group(1), m.group(2)) if m else (localitate, None)
    if _u(baza_) in _CODURI["mari"].get(judet, []) and not com:
        return None
    d = _CODURI["coduri"].get(judet, {})
    if com and f"{_u(baza_)}|{_u(com)}" in d:
        return d[f"{_u(baza_)}|{_u(com)}"]
    if _u(baza_) in d:
        return d[_u(baza_)]
    c = {v for k, v in d.items() if k.split("|")[0] == _u(baza_)}
    return c.pop() if len(c) == 1 else None


def actualizeaza_cod_postal(con, id_firma) -> None:
    """După schimbarea localității: codul poștal al noii localități (sau gol, dacă depinde de stradă)."""
    r = con.execute("SELECT judet, localitate FROM firme WHERE id=?", (id_firma,)).fetchone()
    if r:
        con.execute("UPDATE firme SET cod_postal=? WHERE id=?", (cod_postal(r[0], r[1]), id_firma))


def completeaza_coduri_lipsa(con) -> None:
    for id_f, j, l in con.execute("SELECT id, judet, localitate FROM firme WHERE (cod_postal IS NULL OR cod_postal='') "
                                  "AND localitate IS NOT NULL").fetchall():
        c = cod_postal(j, l)
        if c:
            con.execute("UPDATE firme SET cod_postal=? WHERE id=?", (c, id_f))


def valori_folosite(camp: str, langa: str | None = None):
    """Opțiuni pentru o listă: valorile deja scrise la celelalte firme (ex. IZRM, inspector).
    Cu `langa`, întâi cele care au aceeași valoare la câmpul `langa` (ex. inspectorii aceluiași IZRM)."""
    def optiuni(con, valori):
        ref = (valori or {}).get(langa) if langa else None
        sql = (f"SELECT {camp} FROM firme WHERE {camp} IS NOT NULL AND {camp} <> '' GROUP BY {camp} "
               f"ORDER BY MAX({langa} IS ?) DESC, {camp} COLLATE NOCASE" if langa else
               f"SELECT DISTINCT {camp} FROM firme WHERE {camp} IS NOT NULL AND {camp} <> '' ORDER BY {camp} COLLATE NOCASE")
        return [r[0] for r in con.execute(sql, (ref,) if langa else ())]
    return optiuni


def accepta_valoare_noua(con, valori, text) -> None:
    """O valoare scrisă care nu e încă în listă se acceptă; apare în listă de acum înainte."""


def completeaza_dupa_inspector(con, id_firma) -> None:
    """Inspector ales: e-mailul și IZRM-ul lui se iau de la altă firmă care are același inspector (dacă lipsesc)."""
    r = con.execute("SELECT inspector FROM firme WHERE id=?", (id_firma,)).fetchone()
    if not r or not r[0]:
        return
    alt = con.execute("SELECT email_inspector, izrm FROM firme WHERE inspector=? AND id<>? "
                      "AND (email_inspector IS NOT NULL OR izrm IS NOT NULL) ORDER BY id DESC LIMIT 1",
                      (r[0], id_firma)).fetchone()
    if alt:
        con.execute("UPDATE firme SET email_inspector=COALESCE(NULLIF(email_inspector,''), ?), "
                    "izrm=COALESCE(NULLIF(izrm,''), ?) WHERE id=?", (alt[0], alt[1], id_firma))
