"""Tabel editabil legat direct de o tabelă din baza de date: fiecare modificare se salvează imediat."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QCompleter, QHBoxLayout, QHeaderView, QMessageBox,
                               QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)


@dataclass
class Coloana:
    camp: str                       # numele coloanei din baza de date
    titlu: str                      # ce vede utilizatorul
    tip: str = "text"               # text | real | int | lista | calculat
    latime: int = 120
    lista: list = field(default_factory=list)      # pentru tip „lista”: valori fixe
    sursa: str | None = None        # pentru tip „lista” cu valori din altă tabelă: "SELECT id, nume FROM …"
    zecimale: int = 2
    optiuni: object = None          # funcție (con, valori_rand) -> listă de texte; pentru liste care depind de rând
    depinde: str | None = None      # câmpul de care depinde lista (ex. localitatea depinde de județ)
    adauga_nou: object = None       # funcție (con, valori_rand, text): o valoare scrisă care nu e în listă intră în listă


def _format_numar(v, zecimale: int) -> str:
    if v is None or v == "":
        return ""
    s = f"{float(v):,.{zecimale}f}"
    return s.replace(",", " ").replace(".", ",")


def _citeste_numar(s: str):
    s = (s or "").strip().replace(" ", "").replace(" ", "")
    if not s:
        return None
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    return float(s)


class TabelBaza(QWidget):
    """Tabel cu butoanele „Adaugă” și „Șterge rândul”; filtrul opțional leagă tabelul de un rând părinte."""
    schimbat = Signal()
    selectat = Signal(object)       # id-ul rândului selectat sau None

    def __init__(self, con: sqlite3.Connection, tabela: str, coloane: list[Coloana],
                 ordine: str = "id", filtru: tuple[str, object] | None = None,
                 text_adauga: str = "+ Adaugă", parent=None):
        super().__init__(parent)
        self.con, self.tabela, self.coloane, self.ordine, self.filtru = con, tabela, coloane, ordine, filtru
        self._incarc = False
        self.ids: list[int] = []

        self.t = QTableWidget(0, len(coloane))
        self.t.setHorizontalHeaderLabels([c.titlu for c in coloane])
        self.t.verticalHeader().setVisible(False)
        self.t.verticalHeader().setDefaultSectionSize(22)          # rânduri înguste: încap cât mai multe
        self.t.verticalHeader().setMinimumSectionSize(20)
        self.t.setStyleSheet("QTableWidget QComboBox { min-height: 18px; max-height: 21px; border: none; "
                             "padding: 0 4px; background: transparent; } "
                             "QTableWidget QComboBox QLineEdit { min-height: 18px; padding: 0; } "
                             "QTableWidget { font-size: 9pt; }")
        self.t.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.t.setSelectionMode(QAbstractItemView.SingleSelection)
        self.t.setAlternatingRowColors(False)
        h = self.t.horizontalHeader()
        for i, c in enumerate(coloane):
            self.t.setColumnWidth(i, c.latime)
        h.setStretchLastSection(True)
        h.setSectionResizeMode(QHeaderView.Interactive)
        self.t.itemChanged.connect(self._modificat)
        self.t.itemSelectionChanged.connect(lambda: self.selectat.emit(self.id_selectat()))

        self.b_adauga = QPushButton(text_adauga)
        self.b_adauga.setMaximumHeight(26)
        self.b_adauga.setObjectName("primar")
        self.b_sterge = QPushButton("Șterge rândul")
        self.b_sterge.setMaximumHeight(26)
        self.b_adauga.clicked.connect(self.adauga)
        self.b_sterge.clicked.connect(self.sterge)
        bara = QHBoxLayout()
        bara.addWidget(self.b_adauga)
        bara.addWidget(self.b_sterge)
        bara.addStretch(1)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addLayout(bara)
        lay.addWidget(self.t)
        self.incarca()

    # ------------------------------------------------------------------ date
    def seteaza_filtru(self, filtru):
        self.filtru = filtru
        self.incarca()

    def _optiuni(self, c: Coloana, valori=None) -> list[tuple[object, str]]:
        if c.optiuni:
            return [(v, v) for v in c.optiuni(self.con, valori or {})]
        if c.sursa:
            return [(r[0], r[1] or "") for r in self.con.execute(c.sursa)]
        return [(v, v) for v in c.lista]

    def incarca(self):
        self._incarc = True
        campuri = ", ".join(["id"] + [c.camp for c in self.coloane if c.tip != "calculat"])
        sql = f"SELECT {campuri} FROM {self.tabela}"
        par = ()
        if self.filtru:
            if self.filtru[1] is None:
                sql += " WHERE 0"
            else:
                sql += f" WHERE {self.filtru[0]} = ?"
                par = (self.filtru[1],)
        sql += f" ORDER BY {self.ordine}"
        randuri = self.con.execute(sql, par).fetchall()
        self.t.setRowCount(0)
        self.ids = []
        for r in randuri:
            self._adauga_rand(r)
        self.b_adauga.setEnabled(not (self.filtru and self.filtru[1] is None))
        self._incarc = False

    def _adauga_rand(self, r):
        rand = self.t.rowCount()
        self.t.insertRow(rand)
        self.ids.append(r[0])
        valori = dict(zip([c.camp for c in self.coloane if c.tip != "calculat"], r[1:]))
        for j, c in enumerate(self.coloane):
            v = valori.get(c.camp)
            if c.tip == "lista":
                cb = QComboBox()
                cb.addItem("", None)
                for val, text in self._optiuni(c, valori):
                    cb.addItem(text, val)
                idx = cb.findData(v)
                if idx < 0 and v not in (None, ""):
                    cb.addItem(str(v), v)          # valoare veche, care nu mai e în listă: rămâne afișată
                    idx = cb.count() - 1
                cb.setCurrentIndex(idx if idx >= 0 else 0)
                if c.optiuni:
                    cb.setEditable(True)           # se poate scrie: lista se restrânge la ce se potrivește
                    cb.setInsertPolicy(QComboBox.NoInsert)
                    cb.completer().setCompletionMode(QCompleter.PopupCompletion)
                    cb.completer().setFilterMode(Qt.MatchContains)
                    cb.activated.connect(lambda _i, rr=r[0], cc=c, w=cb: self._salveaza(rr, cc.camp, w.currentData()))
                    if c.adauga_nou:
                        cb.lineEdit().editingFinished.connect(
                            lambda rr=r[0], cc=c, w=cb, vv=valori: self._valoare_noua(rr, cc, w, vv))
                else:
                    cb.currentIndexChanged.connect(lambda _i, rr=r[0], cc=c, w=cb: self._salveaza(rr, cc.camp, w.currentData()))
                self.t.setCellWidget(rand, j, cb)
            elif c.tip == "calculat":
                it = QTableWidgetItem(self.calculeaza(c.camp, r[0]))
                it.setFlags(it.flags() & ~Qt.ItemIsEditable)
                it.setForeground(Qt.darkGray)
                self.t.setItem(rand, j, it)
            else:
                text = _format_numar(v, c.zecimale) if c.tip == "real" else ("" if v is None else str(v))
                it = QTableWidgetItem(text)
                if c.tip in ("real", "int"):
                    it.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.t.setItem(rand, j, it)

    def _valoare_noua(self, id_rand, c: Coloana, cb: QComboBox, valori):
        text = cb.currentText().strip()
        if not text or cb.findText(text) >= 0 and cb.currentData() == text:
            return
        if cb.findText(text) < 0:
            c.adauga_nou(self.con, valori, text)
            cb.addItem(text, text)
            cb.setCurrentIndex(cb.findText(text))
        self._salveaza(id_rand, c.camp, text)

    def calculeaza(self, camp: str, id_rand: int) -> str:
        """Suprascrisă pentru coloanele calculate."""
        return ""

    def _modificat(self, it: QTableWidgetItem):
        if self._incarc:
            return
        c = self.coloane[it.column()]
        if c.tip in ("lista", "calculat"):
            return
        id_rand = self.ids[it.row()]
        text = it.text()
        try:
            if c.tip == "real":
                v = _citeste_numar(text)
            elif c.tip == "int":
                v = None if not text.strip() else int(_citeste_numar(text))
            else:
                v = text.strip() or None
        except ValueError:
            QMessageBox.warning(self, "Valoare greșită", f"„{text}” nu este un număr.")
            self.incarca()
            return
        self._salveaza(id_rand, c.camp, v)
        if c.tip == "real":
            self._incarc = True
            it.setText(_format_numar(v, c.zecimale))
            self._incarc = False

    def _salveaza(self, id_rand, camp, v):
        try:
            self.con.execute(f"UPDATE {self.tabela} SET {camp} = ? WHERE id = ?", (v, id_rand))
            self.con.commit()
        except sqlite3.IntegrityError as e:
            QMessageBox.warning(self, "Nu se poate salva", f"Valoarea există deja sau nu este permisă.\n{e}")
            self.con.rollback()
            self.incarca()
            return
        if self.tabela == "firme" and camp == "inspector":
            from .baza import completeaza_dupa_inspector
            completeaza_dupa_inspector(self.con, id_rand)      # e-mailul și IZRM-ul inspectorului, de la altă firmă
            self.con.commit()
        if self.tabela == "firme" and camp in ("judet", "localitate"):
            from .baza import actualizeaza_cod_postal
            actualizeaza_cod_postal(self.con, id_rand)
            self.con.commit()
        if camp in ("localitate", "inspector") or any(c.depinde == camp for c in self.coloane):
            for c in self.coloane:            # județ schimbat → localitatea veche nu mai e valabilă
                if c.depinde == camp:
                    self.con.execute(f"UPDATE {self.tabela} SET {c.camp} = NULL WHERE id = ?", (id_rand,))
            self.con.commit()
            rand = self.t.currentRow()
            self.incarca()                 # lista dependentă (ex. localitățile județului) se reface
            if rand >= 0:
                self.t.selectRow(rand)
        self._reimprospateaza_calculate()
        self.schimbat.emit()

    def _reimprospateaza_calculate(self):
        self._incarc = True
        for j, c in enumerate(self.coloane):
            if c.tip == "calculat":
                for i, id_rand in enumerate(self.ids):
                    self.t.item(i, j).setText(self.calculeaza(c.camp, id_rand))
        self._incarc = False

    def adauga(self):
        if self.filtru:
            self.con.execute(f"INSERT INTO {self.tabela}({self.filtru[0]}) VALUES (?)", (self.filtru[1],))
        else:
            self.con.execute(f"INSERT INTO {self.tabela} DEFAULT VALUES")
        self.con.commit()
        self.incarca()
        self.t.selectRow(self.t.rowCount() - 1)
        self.t.scrollToBottom()
        self.schimbat.emit()

    def sterge(self):
        r = self.t.currentRow()
        if r < 0:
            return
        try:
            self.con.execute(f"DELETE FROM {self.tabela} WHERE id = ?", (self.ids[r],))
            self.con.commit()
        except sqlite3.IntegrityError:
            self.con.rollback()
            QMessageBox.warning(self, "Nu se poate șterge",
                                "Rândul este folosit în altă parte (de exemplu, o firmă care are perimetre).")
            return
        self.incarca()
        self.schimbat.emit()

    def id_selectat(self):
        r = self.t.currentRow()
        return self.ids[r] if 0 <= r < len(self.ids) else None
