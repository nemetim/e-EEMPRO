"""Fișă pe mai multe linii pentru rândul selectat dintr-o tabelă (în locul unui tabel foarte lat).
Fiecare câmp se salvează când se părăsește sau când se alege din listă."""
from __future__ import annotations

import sqlite3

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QComboBox, QCompleter, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QScrollArea,
                               QVBoxLayout, QWidget)

from .tabel import Coloana, _citeste_numar, _format_numar


class Fisa(QScrollArea):
    """`randuri` = liste de câmpuri, câte o listă pe fiecare linie a fișei (câmpurile se întind pe lățime)."""
    schimbat = Signal()

    def __init__(self, con: sqlite3.Connection, tabela: str, randuri: list[list[Coloana]], titlu: str = "", parent=None):
        super().__init__(parent)
        self.con, self.tabela, self.randuri = con, tabela, randuri
        self.id_rand = None
        self.valori: dict = {}
        self.campuri: dict[str, QWidget] = {}
        self._incarc = False
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.NoFrame)
        corp = QFrame()
        corp.setObjectName("card")
        v = QVBoxLayout(corp)
        v.setContentsMargins(10, 6, 10, 6)
        v.setSpacing(4)
        self.titlu = QLabel(titlu)
        self.titlu.setObjectName("cardTitlu")
        v.addWidget(self.titlu)
        g = QGridLayout()
        g.setHorizontalSpacing(14)
        g.setVerticalSpacing(3)
        latime = 12                                  # grilă de 12: încap 1, 2, 3, 4 sau 6 câmpuri pe linie
        for i, rand in enumerate(randuri):
            span = latime // len(rand)
            for j, c in enumerate(rand):
                # eticheta pe același rând cu câmpul: fișa ocupă jumătate din înălțime
                e = QLabel(c.titlu)
                e.setObjectName("eticheta")
                w = self._camp(c)
                w.setMinimumHeight(24)
                w.setMaximumHeight(26)
                cel = QWidget()
                h = QHBoxLayout(cel)
                h.setContentsMargins(0, 0, 0, 0)
                h.setSpacing(6)
                h.addWidget(e)
                h.addWidget(w, 1)
                g.addWidget(cel, i, j * span, 1, span)
                self.campuri[c.camp] = w
        for k in range(latime):
            g.setColumnStretch(k, 1)
        v.addLayout(g)
        v.addStretch(1)
        self.setWidget(corp)
        self.incarca(None)

    def _coloane(self):
        return [c for r in self.randuri for c in r]

    def _camp(self, c: Coloana) -> QWidget:
        if c.tip == "lista":
            cb = QComboBox()
            if c.optiuni:
                cb.setEditable(True)
                cb.setInsertPolicy(QComboBox.NoInsert)
                cb.completer().setCompletionMode(QCompleter.PopupCompletion)
                cb.completer().setFilterMode(Qt.MatchContains)
                cb.lineEdit().editingFinished.connect(lambda cc=c, w=cb: self._text_lista(cc, w))
            cb.activated.connect(lambda _i, cc=c, w=cb: self._salveaza(cc, w.currentData()))
            return cb
        le = QLineEdit()
        if c.tip == "calculat":
            le.setReadOnly(True)
            le.setStyleSheet("background: #F4F6F8;")
            return le
        if c.tip in ("real", "int"):
            le.setProperty("numeric", True)
            le.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        le.editingFinished.connect(lambda cc=c, w=le: self._text(cc, w))
        return le

    def _text(self, c: Coloana, le: QLineEdit):
        text = le.text().strip()
        try:
            if c.tip == "real":
                v = _citeste_numar(text)
            elif c.tip == "int":
                v = None if not text else int(_citeste_numar(text))
            else:
                v = text or None
        except ValueError:
            QMessageBox.warning(self, "Valoare greșită", f"„{text}” nu este un număr.")
            self.incarca(self.id_rand)
            return
        self._salveaza(c, v)

    def calculeaza(self, camp: str) -> str:
        """Suprascrisă pentru câmpurile calculate (se afișează, nu se scriu)."""
        return ""

    def _umple_lista(self, c: Coloana, cb: QComboBox, v):
        cb.blockSignals(True)
        cb.clear()
        cb.addItem("", None)
        if c.optiuni:
            for t in c.optiuni(self.con, self.valori):
                cb.addItem(t, t)
        elif c.sursa:
            for val, t in self.con.execute(c.sursa):
                cb.addItem(t or "", val)
        else:
            for t in c.lista:
                cb.addItem(str(t), t)
        idx = cb.findData(v)
        if idx < 0 and v not in (None, ""):
            cb.addItem(str(v), v)
            idx = cb.count() - 1
        cb.setCurrentIndex(max(idx, 0))
        cb.blockSignals(False)

    def incarca(self, id_rand):
        self._incarc = True
        self.id_rand = id_rand
        cols = self._coloane()
        if id_rand is None:
            self.valori = {}
        else:
            camp = [c.camp for c in cols if c.tip != "calculat"]
            r = self.con.execute(f"SELECT {', '.join(camp)} FROM {self.tabela} WHERE id=?", (id_rand,)).fetchone()
            self.valori = dict(zip(camp, r)) if r else {}
        for c in cols:
            w = self.campuri[c.camp]
            v = self.valori.get(c.camp)
            if isinstance(w, QComboBox):
                self._umple_lista(c, w, v)
            elif c.tip == "calculat":
                w.setText(self.calculeaza(c.camp) if id_rand is not None else "")
            elif c.tip == "real":
                w.setText(_format_numar(v, c.zecimale))
            else:
                w.setText("" if v is None else str(v))
            w.setEnabled(id_rand is not None)
        self._incarc = False

    def _text_lista(self, c: Coloana, cb: QComboBox):
        if self._incarc or self.id_rand is None:
            return
        text = cb.currentText().strip()
        if text == (self.valori.get(c.camp) or ""):
            return
        if text and cb.findText(text) < 0:
            if not c.adauga_nou:
                cb.setEditText(self.valori.get(c.camp) or "")   # doar valori din listă
                return
            c.adauga_nou(self.con, self.valori, text)
        self._salveaza(c, text or None)

    def _salveaza(self, c: Coloana, v):
        if self._incarc or self.id_rand is None or v == self.valori.get(c.camp):
            return
        self.con.execute(f"UPDATE {self.tabela} SET {c.camp}=? WHERE id=?", (v, self.id_rand))
        for d in self._coloane():                       # județ schimbat → localitatea se golește
            if d.depinde == c.camp:
                self.con.execute(f"UPDATE {self.tabela} SET {d.camp}=NULL WHERE id=?", (self.id_rand,))
        if self.tabela == "firme" and c.camp == "inspector":
            from .baza import completeaza_dupa_inspector
            completeaza_dupa_inspector(self.con, self.id_rand)      # e-mailul și IZRM-ul inspectorului, de la altă firmă
            self.con.commit()
        if self.tabela == "firme" and c.camp in ("judet", "localitate"):
            from .baza import actualizeaza_cod_postal
            actualizeaza_cod_postal(self.con, self.id_rand)     # codul poștal vine din localitate
        self.con.commit()
        self.incarca(self.id_rand)
        self.schimbat.emit()
