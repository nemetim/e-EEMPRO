"""Verifică baza de date și pornirea ferestrei (fără ecran)."""
import os, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["EEM_DOSAR"] = tempfile.mkdtemp()
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from eem_app import baza

con = baza.deschide()
assert con.execute("SELECT COUNT(*) FROM substante").fetchone()[0] == 8
assert abs(baza.indice_anrm(con, 2024) - 1.104) < 1e-9, "I2024 trebuie să fie 1,104"
assert con.execute("SELECT curs FROM curs_euro WHERE an_aplicare=2026").fetchone()[0] == 5.0821
assert con.execute("SELECT COUNT(*) FROM curs_euro").fetchone()[0] == 12
assert con.execute("SELECT cota_lei_km2 FROM cote_taxa_exploatare WHERE an=2022").fetchone()[0] == 41275
# indicele cumulat față de 2023 (ca în tabelul de cote): 2025 → 1,166, 2026 → 1,251
cum = 1.0
for an in (2024, 2025, 2026):
    cum *= baza.indice_anrm(con, an)
    assert round(cum, 3) == {2024: 1.104, 2025: 1.166, 2026: 1.251}[an], (an, cum)
con.execute("INSERT INTO firme(denumire) VALUES ('Firmă test')")
fid = con.execute("SELECT id FROM firme").fetchone()[0]
sid = con.execute("SELECT id FROM substante WHERE cod='NP'").fetchone()[0]
con.execute("INSERT INTO perimetre(denumire, substanta_id, firma_id, suprafata_km2, nr_puncte, tip_act) "
            "VALUES ('Dealul Tătarului', ?, ?, 5.485, 9, 'Licență')", (sid, fid))
pid = con.execute("SELECT id FROM perimetre").fetchone()[0]
con.executemany("INSERT INTO perimetre_uat(perimetru_id, uat, suprafata_km2) VALUES (?,?,?)",
                [(pid, "Livada", 4.811), (pid, "Medieșu Aurit", 0.674)])
con.commit()
assert baza.um_substanta(con, sid) == "mc"
s = con.execute("SELECT SUM(suprafata_km2) FROM perimetre_uat WHERE perimetru_id=?", (pid,)).fetchone()[0]
assert abs(s - 5.485) < 1e-9
con.close()
assert baza.copie_de_siguranta() is not None

from PySide6.QtWidgets import QApplication
from eem_app.fereastra import FereastraPrincipala
from eem_app.stil import QSS
app = QApplication([])
app.setStyleSheet(QSS)
w = FereastraPrincipala()
w.show()
app.processEvents()
for i in range(w.nav.count()):
    w.nav.setCurrentRow(i)
    app.processEvents()
print("e-EEM: baza de date și fereastra – OK")

# Migrarea unei baze 0.1.1: administratorul scris întreg se împarte în nume și prenume
import sqlite3
vechi = Path(os.environ["EEM_DOSAR"]) / "veche.sqlite"
v = sqlite3.connect(str(vechi))
v.execute("CREATE TABLE firme (id INTEGER PRIMARY KEY, denumire TEXT NOT NULL DEFAULT '', cui TEXT, reg_com TEXT, "
          "administrator TEXT, adresa TEXT, telefon TEXT, email TEXT, iban TEXT, banca TEXT, trezorerie TEXT, izrm TEXT, inspector TEXT)")
v.execute("INSERT INTO firme(denumire, administrator) VALUES ('X SRL', 'POPESCU Ion Mihai')")
v.commit(); v.close()
c2 = baza.deschide(vechi)
assert {"cod_postal", "judet", "localitate"} <= baza._coloane(c2, "firme")
assert c2.execute("SELECT admin_nume, admin_prenume FROM firme").fetchone() == ("POPESCU", "Ion Mihai")
c2.close()
print("e-EEM PRO: migrarea nume / prenume – OK")

assert len(baza.judete()) == 42
assert "Livada" in baza.localitati_judet(None, {"judet": "Satu Mare"})
assert "Medieșu Aurit" in baza.localitati_judet(None, {"judet": "Satu Mare"})
print("e-EEM PRO: județe și localități – OK")

c3 = baza.deschide()
baza.adauga_trezorerie(c3, {"judet": "Satu Mare"}, "Trezoreria Operativă Municipiul Satu Mare")
baza.adauga_trezorerie(c3, {"judet": "Cluj"}, "Trezoreria Operativă Municipiul Cluj-Napoca")
assert baza.trezorerii_judet(c3, {"judet": "Satu Mare"})[0] in ("CAREI", "NEGREȘTI OAȘ", "SATU MARE", "TĂȘNAD", "Trezoreria Operativă Municipiul Satu Mare")
assert c3.execute("SELECT cont_redeventa FROM trezorerii WHERE denumire='SATU MARE'").fetchone()[0] == "RO79TREZ5462030010501XXX"
assert c3.execute("SELECT COUNT(*) FROM trezorerii WHERE cont_taxa_exploatare LIKE 'RO%'").fetchone()[0] == 11
c3.close()
print("e-EEM PRO: trezorerii – OK")

# Exportul și importul în Excel păstrează datele
from eem_app.import_excel import exporta, importa
c4 = baza.deschide()
f = Path(os.environ["EEM_DOSAR"]) / "export.xlsx"
exporta(c4, f)
rez = importa(c4, f)
assert rez["firme noi"] == 0 and rez["perimetre noi"] == 0, rez
c4.close()
print("e-EEM PRO: export / import Excel – OK")

assert baza.cod_postal("Satu Mare", "Iojib (com. Medieșu Aurit)") == "447187"
assert baza.cod_postal("Satu Mare", "Livada") == "447180"
assert baza.cod_postal("Satu Mare", "Satu Mare") is None      # oraș mare: codul depinde de stradă
print("e-EEM PRO: coduri poștale – OK")

c5 = baza.deschide(Path(os.environ["EEM_DOSAR"]) / "liste.sqlite")
c5.execute("INSERT INTO firme(denumire, izrm, inspector, email_inspector) VALUES ('A', 'BAIA MARE', 'Leontin SĂLĂJAN', 'l.s@anrm.ro')")
c5.execute("INSERT INTO firme(denumire, izrm, inspector) VALUES ('B', 'TIMIȘOARA', 'Adrian ANESCU')")
c5.execute("INSERT INTO firme(denumire, inspector) VALUES ('C', 'Leontin SĂLĂJAN')")
idc = c5.execute("SELECT id FROM firme WHERE denumire='C'").fetchone()[0]
assert baza.valori_folosite("izrm")(c5, {}) == ["BAIA MARE", "TIMIȘOARA"]
assert baza.valori_folosite("inspector", "izrm")(c5, {"izrm": "TIMIȘOARA"})[0] == "Adrian ANESCU"
baza.completeaza_dupa_inspector(c5, idc)
assert c5.execute("SELECT email_inspector, izrm FROM firme WHERE id=?", (idc,)).fetchone() == ("l.s@anrm.ro", "BAIA MARE")
c5.rollback(); c5.close()
print("e-EEM PRO: liste IZRM / inspector – OK")
