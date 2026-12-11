"""Modulul 1 – Date de bază: firme, perimetre (cu suprafețele pe UAT), substanțe și parametrii comuni."""
from __future__ import annotations

import sqlite3

from PySide6.QtWidgets import (QFileDialog, QFrame, QHBoxLayout, QLabel, QMessageBox, QPushButton, QSplitter,
                               QTabWidget, QVBoxLayout, QWidget)
from PySide6.QtCore import Qt

from .baza import accepta_valoare_noua, adauga_trezorerie, valori_folosite, judete, localitati_judet, trezorerii_judet, um_substanta
from .fisa import Fisa
from .import_excel import exporta, importa
from .tabel import Coloana as C, TabelBaza


def antet(titlu: str, descriere: str, compact: bool = False) -> QWidget:
    w = QWidget()
    l = QVBoxLayout(w)
    l.setContentsMargins(0, 0, 0, 2 if compact else 8)
    t = QLabel(titlu)
    t.setObjectName("titlu")
    d = QLabel(descriere)
    d.setObjectName("descriere")
    d.setWordWrap(True)
    l.addWidget(t)
    if compact:                       # descrierea apare doar când ții mouse-ul pe titlu
        t.setToolTip(descriere)
        t.setStyleSheet("font-size: 14pt;")
    else:
        l.addWidget(d)
    return w


def nota(text: str) -> QLabel:
    n = QLabel(text)
    n.setObjectName("nota")
    n.setWordWrap(True)
    return n


class TabelPerimetre(TabelBaza):
    def calculeaza(self, camp, id_rand):
        if camp == "um":
            r = self.con.execute("SELECT substanta_id FROM perimetre WHERE id=?", (id_rand,)).fetchone()
            return {"to": "tone", "mc": "m³"}.get(um_substanta(self.con, r[0]) if r else "", "")
        if camp == "suma_uat":
            s, n = self.con.execute("SELECT SUM(suprafata_km2), COUNT(*) FROM perimetre_uat WHERE perimetru_id=?",
                                    (id_rand,)).fetchone()
            if not n:
                return ""
            tot = self.con.execute("SELECT suprafata_km2 FROM perimetre WHERE id=?", (id_rand,)).fetchone()[0]
            semn = "" if tot is None or s is None or abs((tot or 0) - (s or 0)) < 0.0005 else "  ≠ total!"
            return f"{(s or 0):.3f}".replace(".", ",") + semn
        return ""


class FisaPerimetru(Fisa):
    def calculeaza(self, camp):
        return TabelPerimetre.calculeaza(self, camp, self.id_rand)


class PaginaDate(QWidget):
    def __init__(self, con: sqlite3.Connection, parent=None):
        super().__init__(parent)
        self.con = con
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 8, 16, 8)
        lay.setSpacing(4)
        cap = QHBoxLayout()
        cap.addWidget(antet("Date de bază",
                            "Firmele și perimetrele se introduc o singură dată; toate celelalte module își iau "
                            "datele de aici. Orice modificare se salvează imediat.", compact=True), 1)
        b_imp = QPushButton("Importă din Excel…")
        b_exp = QPushButton("Exportă în Excel…")
        b_imp.clicked.connect(self._importa)
        b_exp.clicked.connect(self._exporta)
        cap.addWidget(b_imp, 0, Qt.AlignTop)
        cap.addWidget(b_exp, 0, Qt.AlignTop)
        lay.addLayout(cap)
        tab = QTabWidget()
        lay.addWidget(tab, 1)

        # Firme: fișa firmei selectate pe mai multe linii, sus; tabelul cu toate datele firmelor, jos
        cj = C("judet", "Județ", "lista", 130, optiuni=judete)
        cl = C("localitate", "Localitate", "lista", 200, optiuni=localitati_judet, depinde="judet")
        ct = C("trezorerie", "Trezorerie", "lista", 220, optiuni=trezorerii_judet, adauga_nou=adauga_trezorerie)
        c = {k: C(k, t, latime=l) for k, t, l in [
            ("denumire", "Denumire", 200), ("cui", "CUI", 90), ("reg_com", "Nr. Reg. Com.", 110),
            ("admin_nume", "Administrator – nume", 150), ("admin_prenume", "Administrator – prenume", 160),
            ("cod_postal", "Cod poștal", 90), ("adresa", "Adresă (stradă, nr.)", 200), ("telefon", "Telefon", 100),
            ("email", "E-mail", 150), ("iban", "IBAN", 200), ("banca", "Banca", 120), ("izrm", "IZRM", 90),
            ("inspector", "Inspector", 140), ("email_inspector", "E-mail inspector", 200)]}
        # IZRM, inspector, e-mail inspector: liste cu valorile scrise deja la celelalte firme (se poate scrie și una nouă)
        c["izrm"] = C("izrm", "IZRM", "lista", 120, optiuni=valori_folosite("izrm"), adauga_nou=accepta_valoare_noua)
        c["inspector"] = C("inspector", "Inspector", "lista", 160, optiuni=valori_folosite("inspector", "izrm"),
                           adauga_nou=accepta_valoare_noua)
        c["email_inspector"] = C("email_inspector", "E-mail inspector", "lista", 220,
                                 optiuni=valori_folosite("email_inspector", "inspector"), adauga_nou=accepta_valoare_noua)
        self.fisa_firma = Fisa(con, "firme", [
            [c["denumire"], c["cui"], c["reg_com"]],
            [c["admin_nume"], c["admin_prenume"], c["telefon"], c["email"]],
            [cj, cl, c["cod_postal"], c["adresa"]],
            [c["iban"], c["banca"], ct],
            [c["izrm"], c["inspector"], c["email_inspector"]]], titlu="Fișa firmei – selectează sau adaugă o firmă în tabel")
        firme = TabelBaza(con, "firme", [
            c["denumire"], c["cui"], c["reg_com"], c["admin_nume"], c["admin_prenume"], cj, cl, c["cod_postal"],
            c["adresa"], c["telefon"], c["email"], c["iban"], c["banca"], ct, c["izrm"], c["inspector"], c["email_inspector"]],
            ordine="denumire COLLATE NOCASE", text_adauga="+ Firmă nouă")
        self.firme = firme

        def firma_selectata(id_f):
            self.fisa_firma.incarca(id_f)
            n = (self.fisa_firma.valori.get("denumire") or "(firmă nouă)") if id_f else None
            self.fisa_firma.titlu.setText(f"Fișa firmei – {n}" if n else "Fișa firmei – selectează sau adaugă o firmă în tabel")

        def fisa_schimbata():
            id_f = self.fisa_firma.id_rand
            firme.incarca()
            if id_f in firme.ids:
                firme.t.blockSignals(True)
                firme.t.selectRow(firme.ids.index(id_f))
                firme.t.blockSignals(False)
            firma_selectata(id_f)

        firme.selectat.connect(firma_selectata)
        self.fisa_firma.schimbat.connect(fisa_schimbata)
        fw = QSplitter(Qt.Vertical)
        fw.addWidget(self.fisa_firma)
        jos_f = QWidget()
        jfl = QVBoxLayout(jos_f)
        jfl.setContentsMargins(0, 8, 0, 0)
        et = QLabel("Toate firmele")
        et.setObjectName("cardTitlu")
        jfl.addWidget(et)
        jfl.addWidget(firme)
        fw.addWidget(jos_f)
        fw.setSizes([222, 528])
        tab.addTab(fw, "Firme")

        # Perimetre: fișa perimetrului și suprafețele pe UAT, sus; tabelul tuturor perimetrelor, jos
        cp = {
            "denumire": C("denumire", "Perimetru", latime=170),
            "substanta_id": C("substanta_id", "Substanță", "lista", 150, sursa="SELECT id, denumire FROM substante ORDER BY denumire"),
            "um": C("um", "U.M.", "calculat", 60),
            "nr_puncte": C("nr_puncte", "Nr. puncte de contur", "int", 80),
            "suprafata_km2": C("suprafata_km2", "Suprafață totală km²", "real", 105, zecimale=3),
            "firma_id": C("firma_id", "Titular", "lista", 190, sursa="SELECT id, denumire FROM firme ORDER BY denumire"),
            "tip_act": C("tip_act", "Act", "lista", 90, lista=["Licență", "Permis"]),
            "nr_act": C("nr_act", "Nr. act", latime=100), "data_act": C("data_act", "Data actului", latime=100),
            "suma_uat": C("suma_uat", "Suma pe UAT km²", "calculat", 130),
            "observatii": C("observatii", "Observații", latime=200)}
        self.fisa_perim = FisaPerimetru(con, "perimetre", [
            [cp["denumire"], cp["substanta_id"], cp["um"]],
            [cp["firma_id"], cp["tip_act"], cp["nr_act"], cp["data_act"]],
            [cp["nr_puncte"], cp["suprafata_km2"], cp["suma_uat"]],
            [cp["observatii"]]], titlu="Fișa perimetrului – selectează sau adaugă un perimetru în tabel")
        self.perimetre = TabelPerimetre(con, "perimetre", list(cp.values()),
                                        ordine="denumire COLLATE NOCASE", text_adauga="+ Perimetru nou")
        self.uat = TabelBaza(con, "perimetre_uat", [
            C("uat", "UAT", latime=200), C("suprafata_km2", "Suprafață în UAT km²", "real", 150, zecimale=3)],
            filtru=("perimetru_id", None), text_adauga="+ UAT")
        self.perimetre.selectat.connect(self._perimetru_selectat)
        self.uat.schimbat.connect(self._uat_schimbat)
        self.fisa_perim.schimbat.connect(self._fisa_perim_schimbata)
        firme.schimbat.connect(self.perimetre.incarca)
        self.fisa_firma.schimbat.connect(self.perimetre.incarca)

        sus = QWidget()
        sl = QHBoxLayout(sus)
        sl.setContentsMargins(0, 0, 0, 0)
        sl.addWidget(self.fisa_perim, 5)
        uat_card = QFrame()
        uat_card.setObjectName("card")
        ul = QVBoxLayout(uat_card)
        ul.setContentsMargins(8, 6, 8, 6)
        ul.setSpacing(4)
        self.eticheta_uat = QLabel("Suprafața pe UAT")
        self.eticheta_uat.setObjectName("cardTitlu")
        ul.addWidget(self.eticheta_uat)
        self.eticheta_uat.setToolTip("Partea UAT (45%) din redevență se împarte proporțional cu aceste suprafețe; "
                                     "suma lor trebuie să fie egală cu suprafața totală.")
        ul.addWidget(self.uat, 1)
        sl.addWidget(uat_card, 2)
        jos = QWidget()
        jl = QVBoxLayout(jos)
        jl.setContentsMargins(0, 8, 0, 0)
        et = QLabel("Toate perimetrele")
        et.setObjectName("cardTitlu")
        jl.addWidget(et)
        jl.addWidget(self.perimetre)
        pw = QSplitter(Qt.Vertical)
        pw.addWidget(sus)
        pw.addWidget(jos)
        pw.setSizes([185, 565])
        tab.addTab(pw, "Perimetre")
        firme.schimbat.connect(self.perimetre.incarca)

        substante = TabelBaza(con, "substante", [
            C("denumire", "Denumire", latime=200), C("cod", "Cod", latime=80),
            C("um", "Unitate de măsură", "lista", 140, lista=["to", "mc"])],
            ordine="denumire COLLATE NOCASE", text_adauga="+ Substanță")
        substante.schimbat.connect(self.perimetre.incarca)
        tab.addTab(substante, "Substanțe")

        trez = QWidget()
        tl = QVBoxLayout(trez)
        tl.setContentsMargins(8, 8, 8, 8)
        tl.addWidget(nota("Lista trezoreriilor din care se alege la firme, cu conturile lor pentru plăți (cele 11 trezorerii din lista ta sunt deja introduse). O trezorerie nouă se poate adăuga aici sau "
                          "scriind-o direct în coloana Trezorerie a firmei; în listă apar întâi cele din județul firmei."))
        self.trezorerii = TabelBaza(con, "trezorerii", [
            C("denumire", "Trezorerie", latime=280), C("judet", "Județ", "lista", 130, optiuni=judete),
            C("cont_redeventa", "Cont redevență (buget de stat)", latime=230),
            C("cont_taxa_exploatare", "Cont taxa de exploatare", latime=230),
            C("cont_taxa_verificare", "Cont taxa de verificare", latime=230),
            C("observatii", "Observații", latime=200)],
            ordine="judet, denumire COLLATE NOCASE", text_adauga="+ Trezorerie")
        tl.addWidget(self.trezorerii, 1)
        self.trezorerii.schimbat.connect(firme.incarca)
        tab.addTab(trez, "Trezorerii")
        tab.currentChanged.connect(lambda i: self.trezorerii.incarca() if tab.widget(i) is trez else None)

        tab.addTab(self._parametri(), "Parametri")

    def showEvent(self, e):
        # suprafețele pot fi trecute din modulul Suprafețe
        if hasattr(self, "perimetre"):
            id_p = self.fisa_perim.id_rand
            self.perimetre.incarca()
            if id_p in self.perimetre.ids:
                self.perimetre.t.selectRow(self.perimetre.ids.index(id_p))
            self.uat.incarca()
        super().showEvent(e)

    def _importa(self):
        f, _ = QFileDialog.getOpenFileName(self, "Importă firme și perimetre", "", "Excel (*.xlsx)")
        if not f:
            return
        try:
            rez = importa(self.con, f)
        except Exception as e:
            self.con.rollback()
            QMessageBox.warning(self, "Importul nu a reușit", f"{type(e).__name__}: {e}")
            return
        self.firme.incarca()
        self.perimetre.incarca()
        self.trezorerii.incarca()
        QMessageBox.information(self, "Import încheiat", "\n".join(f"{k}: {v}" for k, v in rez.items()))

    def _exporta(self):
        f, _ = QFileDialog.getSaveFileName(self, "Exportă firme și perimetre", "Date de baza e-EEM PRO.xlsx", "Excel (*.xlsx)")
        if f:
            exporta(self.con, f)
            QMessageBox.information(self, "Export încheiat", f"Datele au fost salvate în:\n{f}")

    def _perimetru_selectat(self, id_p):
        self.uat.seteaza_filtru(("perimetru_id", id_p))
        self.fisa_perim.incarca(id_p)
        n = (self.fisa_perim.valori.get("denumire") or "(perimetru nou)") if id_p else None
        self.fisa_perim.titlu.setText(f"Fișa perimetrului – {n}" if n else
                                      "Fișa perimetrului – selectează sau adaugă un perimetru în tabel")
        self.eticheta_uat.setText(f"Suprafața pe UAT – {n}" if n else "Suprafața pe UAT")

    def _fisa_perim_schimbata(self):
        id_p = self.fisa_perim.id_rand
        self.perimetre.incarca()
        if id_p in self.perimetre.ids:
            self.perimetre.t.blockSignals(True)
            self.perimetre.t.selectRow(self.perimetre.ids.index(id_p))
            self.perimetre.t.blockSignals(False)
        self._perimetru_selectat(id_p)

    def _uat_schimbat(self):
        self.perimetre._reimprospateaza_calculate()
        self.fisa_perim.incarca(self.fisa_perim.id_rand)

    def _parametri(self) -> QWidget:
        con = self.con
        sub = QTabWidget()
        sub.setDocumentMode(True)

        def bloc(text, tabel):
            w = QWidget()
            l = QVBoxLayout(w)
            l.setContentsMargins(8, 8, 8, 8)
            l.addWidget(nota(text))
            l.addWidget(tabel, 1)
            return w

        sub.addTab(bloc("Rata medie anuală a inflației publicată de INS. Indicele ANRM al anului N = 1 + rata anului N-1 "
                        "(ex. I2024 = 1,104 din rata 2023 de 10,4%). Un singur tabel pentru garanții și pentru cotele "
                        "de redevență. Valorile de dinainte de 2023 sunt de verificat.",
                        TabelBaza(con, "indici_anrm", [C("an", "An", "int", 80), C("rata_medie", "Rata medie anuală INS %", "real", 180)],
                                  ordine="an DESC", text_adauga="+ An")), "Indici ANRM")
        sub.addTab(bloc("Cursul din Jurnalul Oficial al UE, din prima zi lucrătoare a lui octombrie; se trece în dreptul "
                        "anului în care se aplică (cursul din octombrie 2026 → anul 2027).",
                        TabelBaza(con, "curs_euro", [C("an_aplicare", "Se aplică în anul", "int", 130), C("curs", "Lei / euro", "real", 110, zecimale=4),
                                                     C("data_publicarii", "Data publicării", latime=130)],
                                  ordine="an_aplicare DESC", text_adauga="+ Curs")), "Curs euro")
        sub.addTab(bloc("Cota de redevență pe unitate (euro/t sau euro/m³), pe substanță, valabilă de la anul și trimestrul "
                        "indicate până la rândul următor al aceleiași substanțe. O cotă nouă = un rând nou.",
                        TabelBaza(con, "cote_redeventa", [
                            C("substanta_id", "Substanță", "lista", 170, sursa="SELECT id, denumire FROM substante ORDER BY denumire"),
                            C("an_de_la", "De la anul", "int", 90), C("trim_de_la", "Trimestrul", "lista", 90, lista=[1, 2, 3, 4]),
                            C("cota_eur", "Cotă euro / u.m.", "real", 130, zecimale=4), C("observatii", "Sursa / observații", latime=220)],
                            ordine="substanta_id, an_de_la DESC, trim_de_la DESC", text_adauga="+ Cotă")), "Cote redevență")
        sub.addTab(bloc("Cota taxei de exploatare pe an (lei / km²). Taxa = suprafața perimetrului × cota anului.",
                        TabelBaza(con, "cote_taxa_exploatare", [C("an", "An", "int", 80), C("cota_lei_km2", "Lei / km²", "real", 130)],
                                  ordine="an DESC", text_adauga="+ An")), "Taxa de exploatare")
        sub.addTab(bloc("Taxa de verificare a perimetrului: suma de bază acoperă un număr de puncte; fiecare punct în plus "
                        "adaugă suma pe punct. Valorile se iau din ordinul ANRM.",
                        TabelBaza(con, "taxa_verificare", [C("de_la_data", "Valabil de la (aaaa-ll-zz)", latime=170),
                                                          C("baza_lei", "Bază lei", "real", 100), C("puncte_incluse", "Puncte incluse", "int", 110),
                                                          C("lei_punct_suplimentar", "Lei / punct în plus", "real", 140), C("act", "Ordinul ANRM", latime=200)],
                                  ordine="de_la_data DESC", text_adauga="+ Valoare")), "Taxa de verificare")
        sub.addTab(bloc("Tranșele cotei valorice a lucrărilor miniere: valoarea devizului fără TVA intră într-o singură tranșă "
                        "(prima al cărei prag o cuprinde), iar procentul ei se aplică la toată valoarea.",
                        TabelBaza(con, "transe_cota_valorica", [C("de_la_data", "Valabil de la (aaaa-ll-zz)", latime=170),
                                                               C("pana_la_lei", "Până la (lei, fără TVA)", "real", 170, zecimale=0),
                                                               C("procent", "Procent %", "real", 90), C("act", "Ordinul ANRM", latime=220)],
                                  ordine="de_la_data DESC, pana_la_lei", text_adauga="+ Tranșă")), "Cota valorică")
        sub.addTab(bloc("Repartizarea redevenței calculate pe destinații (%).",
                        TabelBaza(con, "repartizare_redeventa", [C("de_la_data", "Valabil de la (aaaa-ll-zz)", latime=170),
                                                                C("stat_pct", "Buget de stat %", "real", 120), C("judet_pct", "Consiliul Județean %", "real", 150),
                                                                C("uat_pct", "UAT %", "real", 90), C("act", "Actul normativ", latime=200)],
                                  ordine="de_la_data DESC", text_adauga="+ Rând")), "Repartizare redevență")
        return sub
