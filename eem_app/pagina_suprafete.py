"""Modulul 2 – Suprafețe: importul punctelor de contur (Stereo 70), suprafața, desenul conturului și
trecerea suprafeței la perimetru sau la UAT."""
from __future__ import annotations

import datetime
import math
import sqlite3
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel,
                               QMessageBox, QPushButton, QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout,
                               QWidget)

from .pagina_date import antet, nota
from .suprafete import Punct, citeste_fisier, km2_rotunjit, perimetru_m, suprafata_m2, verifica


def _nr(v: float, z: int = 2) -> str:
    return f"{v:,.{z}f}".replace(",", " ").replace(".", ",")


class Desen(QWidget):
    """Conturul în plan: X (nord) în sus, Y (est) la dreapta, cu săgeata nordului și scara grafică."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.contururi: list[tuple[str, list[Punct], bool]] = []   # (nume, puncte, este conturul curent)
        self.setMinimumSize(360, 360)

    def seteaza(self, contururi):
        self.contururi = contururi
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#FFFFFF"))
        toate = [pt for _, pts, _ in self.contururi for pt in pts]
        if len(toate) < 2:
            p.setPen(QColor("#4A5563"))
            p.drawText(self.rect(), Qt.AlignCenter, "Importă punctele conturului\n(fișier XYZ, TXT sau CSV)")
            return
        xmin, xmax = min(t.x for t in toate), max(t.x for t in toate)
        ymin, ymax = min(t.y for t in toate), max(t.y for t in toate)
        m = 56
        w, h = self.width() - 2 * m, self.height() - 2 * m
        k = min(w / max(ymax - ymin, 1e-6), h / max(xmax - xmin, 1e-6))
        ox = m + (w - (ymax - ymin) * k) / 2
        oy = m + (h - (xmax - xmin) * k) / 2

        def ecran(pt):
            return QPointF(ox + (pt.y - ymin) * k, oy + (xmax - pt.x) * k)

        f = QFont(self.font())
        f.setPointSizeF(8.5)
        p.setFont(f)
        for nume, pts, curent in sorted(self.contururi, key=lambda c: c[2]):
            if len(pts) < 2:
                continue
            poli = QPolygonF([ecran(t) for t in pts])
            if curent:
                p.setBrush(QBrush(QColor(14, 92, 99, 40)))
                p.setPen(QPen(QColor("#0E5C63"), 2))
            else:
                p.setBrush(QBrush(QColor(163, 84, 15, 18)))
                p.setPen(QPen(QColor("#A3540F"), 1, Qt.DashLine))
            p.drawPolygon(poli)
            if curent:
                for t in pts:
                    q = ecran(t)
                    p.setBrush(QColor("#0E5C63"))
                    p.setPen(Qt.NoPen)
                    p.drawEllipse(q, 3, 3)
                    p.setPen(QColor("#1C2733"))
                    p.drawText(q + QPointF(5, -5), t.nume)
            elif nume:
                c = poli.boundingRect().center()
                p.setPen(QColor("#A3540F"))
                p.drawText(QRectF(c.x() - 80, c.y() - 10, 160, 20), Qt.AlignCenter, nume)

        # săgeata nordului
        ax, ay = self.width() - 34, 20
        p.setPen(QPen(QColor("#1C2733"), 1.5))
        p.setBrush(QColor("#1C2733"))
        path = QPainterPath()
        path.moveTo(ax, ay)
        path.lineTo(ax - 7, ay + 22)
        path.lineTo(ax, ay + 16)
        path.closeSubpath()
        p.drawPath(path)
        p.setBrush(Qt.NoBrush)
        p.drawLine(QPointF(ax, ay + 16), QPointF(ax, ay + 30))
        p.drawPolyline(QPolygonF([QPointF(ax, ay), QPointF(ax + 7, ay + 22), QPointF(ax, ay + 16)]))
        fn = QFont(f)
        fn.setBold(True)
        fn.setPointSizeF(10)
        p.setFont(fn)
        p.drawText(QRectF(ax - 10, ay + 30, 20, 16), Qt.AlignCenter, "N")

        # scara grafică
        p.setFont(f)
        tinta = (self.width() * 0.22) / k
        pas = 10 ** math.floor(math.log10(tinta))
        lung = max(v * pas for v in (1, 2, 5, 10) if v * pas <= tinta * 1.0001)
        x0, y0 = 16, self.height() - 18
        p.setPen(QPen(QColor("#1C2733"), 2))
        p.drawLine(QPointF(x0, y0), QPointF(x0 + lung * k, y0))
        p.drawLine(QPointF(x0, y0 - 4), QPointF(x0, y0 + 4))
        p.drawLine(QPointF(x0 + lung * k, y0 - 4), QPointF(x0 + lung * k, y0 + 4))
        p.drawText(QPointF(x0, y0 - 7), f"{lung:g} m")


class PaginaSuprafete(QWidget):
    def __init__(self, con: sqlite3.Connection, parent=None):
        super().__init__(parent)
        self.con = con
        self.puncte: list[Punct] = []
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 20, 24, 20)
        lay.addWidget(antet("Suprafețe din coordonate",
                            "Importă punctele de contur în Stereo 70 (X nord, Y est; în fișier întâi X, apoi Y). "
                            "Programul calculează suprafața prin metoda Gauss, desenează conturul și o trece la "
                            "perimetru sau la UAT-ul ales."))

        bara = QHBoxLayout()
        self.cb_perim = QComboBox()
        self.cb_perim.setMinimumWidth(220)
        self.cb_contur = QComboBox()
        self.cb_contur.setMinimumWidth(240)
        b_imp = QPushButton("Importă puncte (XYZ / TXT / CSV)…")
        b_imp.setObjectName("primar")
        self.b_sterge = QPushButton("Șterge conturul")
        for e, w in (("Perimetru", self.cb_perim), ("Contur", self.cb_contur)):
            l = QLabel(e)
            l.setObjectName("eticheta")
            bara.addWidget(l)
            bara.addWidget(w)
        bara.addSpacing(12)
        bara.addWidget(b_imp)
        bara.addWidget(self.b_sterge)
        bara.addStretch(1)
        lay.addLayout(bara)

        # stânga: rezultatul și punctele; dreapta: desenul
        st = QWidget()
        sl = QVBoxLayout(st)
        sl.setContentsMargins(0, 0, 0, 0)
        card = QFrame()
        card.setObjectName("card")
        g = QGridLayout(card)
        g.setContentsMargins(14, 12, 14, 12)
        self.v = {}
        for i, (k, t) in enumerate([("n", "Puncte"), ("m2", "Suprafață m²"), ("ha", "Suprafață ha"),
                                    ("km2", "Suprafață km²"), ("per", "Perimetru m"), ("db", "În Date de bază")]):
            e = QLabel(t)
            e.setObjectName("eticheta")
            v = QLabel("–")
            v.setObjectName("cifraValoare")
            g.addWidget(e, (i // 3) * 2, i % 3)
            g.addWidget(v, (i // 3) * 2 + 1, i % 3)
            self.v[k] = v
        self.b_trece = QPushButton("Trece suprafața și numărul de puncte la perimetru")
        self.b_trece.setObjectName("primar")
        g.addWidget(self.b_trece, 4, 0, 1, 3)
        sl.addWidget(card)
        self.avert = QLabel("")
        self.avert.setObjectName("nota")
        self.avert.setWordWrap(True)
        self.avert.setStyleSheet("color: #8C470B;")
        sl.addWidget(self.avert)
        self.t = QTableWidget(0, 5)
        self.t.setHorizontalHeaderLabels(["Nr.", "Punct", "X (nord)", "Y (est)", "Z"])
        self.t.verticalHeader().setVisible(False)
        self.t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        for i, l in enumerate((44, 70, 120, 120, 70)):
            self.t.setColumnWidth(i, l)
        self.t.horizontalHeader().setStretchLastSection(True)
        sl.addWidget(self.t, 1)
        sl.addWidget(nota("Fișierul: un punct pe rând, „nr X Y Z” sau „X Y Z”, separate prin spațiu, tab, punct și "
                          "virgulă sau virgulă; punctele în ordinea conturului. Contururile pe UAT se importă "
                          "separat, alegând UAT-ul la „Contur”."))
        self.desen = Desen()
        split = QSplitter(Qt.Horizontal)
        split.addWidget(st)
        split.addWidget(self.desen)
        split.setSizes([480, 600])
        lay.addWidget(split, 1)

        self.cb_perim.currentIndexChanged.connect(self._perim_ales)
        self.cb_contur.currentIndexChanged.connect(self._contur_ales)
        b_imp.clicked.connect(self._importa)
        self.b_sterge.clicked.connect(self._sterge)
        self.b_trece.clicked.connect(self._trece)
        self.reincarca()

    # ------------------------------------------------------------------ alegeri
    def showEvent(self, e):
        self.reincarca()       # perimetrele sau UAT-urile pot fi schimbate în Date de bază
        super().showEvent(e)

    def reincarca(self):
        cur = self.cb_perim.currentData()
        self.cb_perim.blockSignals(True)
        self.cb_perim.clear()
        for id_p, n in self.con.execute("SELECT id, denumire FROM perimetre ORDER BY denumire COLLATE NOCASE"):
            self.cb_perim.addItem(n or "(fără nume)", id_p)
        i = self.cb_perim.findData(cur)
        self.cb_perim.setCurrentIndex(i if i >= 0 else 0)
        self.cb_perim.blockSignals(False)
        self._perim_ales()

    def _perim_ales(self):
        cur = self.cb_contur.currentData()
        id_p = self.cb_perim.currentData()
        self.cb_contur.blockSignals(True)
        self.cb_contur.clear()
        if id_p is not None:
            self.cb_contur.addItem("Perimetrul întreg", None)
            for id_u, u in self.con.execute("SELECT id, uat FROM perimetre_uat WHERE perimetru_id=? ORDER BY id", (id_p,)):
                self.cb_contur.addItem(f"Partea din UAT {u or '?'}", id_u)
        i = self.cb_contur.findData(cur)
        self.cb_contur.setCurrentIndex(i if i >= 0 else 0)
        self.cb_contur.blockSignals(False)
        self._contur_ales()

    def _id_contur(self):
        id_p, id_u = self.cb_perim.currentData(), self.cb_contur.currentData()
        if id_p is None:
            return None
        r = self.con.execute("SELECT id FROM contururi WHERE perimetru_id=? AND uat_id IS ?", (id_p, id_u)).fetchone()
        return r[0] if r else None

    def _puncte_contur(self, id_c) -> list[Punct]:
        return [Punct(n or "", x, y, z) for n, x, y, z in
                self.con.execute("SELECT nume, x, y, z FROM puncte WHERE contur_id=? ORDER BY ordine", (id_c,))]

    def _contur_ales(self):
        id_p, id_u = self.cb_perim.currentData(), self.cb_contur.currentData()
        id_c = self._id_contur()
        self.puncte = self._puncte_contur(id_c) if id_c else []
        self.t.setRowCount(0)
        for i, pt in enumerate(self.puncte):
            self.t.insertRow(i)
            for j, v in enumerate((str(i + 1), pt.nume, _nr(pt.x, 3), _nr(pt.y, 3), "" if pt.z is None else _nr(pt.z, 2))):
                it = QTableWidgetItem(v)
                if j != 1:
                    it.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.t.setItem(i, j, it)
        s = suprafata_m2(self.puncte)
        ok = len(self.puncte) >= 3
        self.v["n"].setText(str(len(self.puncte)) if self.puncte else "–")
        self.v["m2"].setText(_nr(s, 2) if ok else "–")
        self.v["ha"].setText(_nr(s / 1e4, 4) if ok else "–")
        self.v["km2"].setText(_nr(km2_rotunjit(s), 3) if ok else "–")
        self.v["per"].setText(_nr(perimetru_m(self.puncte), 2) if ok else "–")
        if id_p is None:
            db = None
        elif id_u is None:
            db = self.con.execute("SELECT suprafata_km2, nr_puncte FROM perimetre WHERE id=?", (id_p,)).fetchone()
        else:
            db = self.con.execute("SELECT suprafata_km2, NULL FROM perimetre_uat WHERE id=?", (id_u,)).fetchone()
        if db and db[0] is not None:
            self.v["db"].setText(_nr(db[0], 3) + " km²" + (f" · {db[1]} pct." if db[1] else ""))
        else:
            self.v["db"].setText("–")
        self.b_trece.setText("Trece suprafața și numărul de puncte la perimetru" if id_u is None
                             else "Trece suprafața la UAT-ul ales")
        self.b_trece.setEnabled(ok)
        self.b_sterge.setEnabled(bool(id_c))
        av = verifica(self.puncte) if self.puncte else []
        self.avert.setText("\n".join("⚠ " + a for a in av))
        # desenul: conturul curent plus celelalte contururi ale perimetrului
        alte = []
        if id_p is not None:
            for id_c2, id_u2, u in self.con.execute(
                    "SELECT c.id, c.uat_id, u.uat FROM contururi c LEFT JOIN perimetre_uat u ON u.id=c.uat_id "
                    "WHERE c.perimetru_id=?", (id_p,)).fetchall():
                if id_c2 != id_c:
                    alte.append((u or "perimetru", self._puncte_contur(id_c2), False))
        self.desen.seteaza(alte + ([("", self.puncte, True)] if self.puncte else []))

    # ------------------------------------------------------------------ acțiuni
    def _importa(self):
        id_p = self.cb_perim.currentData()
        if id_p is None:
            QMessageBox.information(self, "Suprafețe", "Adaugă întâi perimetrul în Date de bază.")
            return
        f, _ = QFileDialog.getOpenFileName(self, "Punctele conturului", "",
                                           "Coordonate (*.xyz *.txt *.csv *.dat);;Toate fișierele (*.*)")
        if not f:
            return
        rez = citeste_fisier(f)
        if len(rez.puncte) < 3:
            QMessageBox.warning(self, "Import", "În fișier nu s-au găsit cel puțin 3 puncte.\n\n" + "\n".join(rez.avertismente))
            return
        id_c = self._id_contur()
        if id_c and QMessageBox.question(self, "Import", "Conturul are deja puncte. Le înlocuiești cu cele din fișier?") \
                != QMessageBox.Yes:
            return
        self.salveaza_contur(id_p, self.cb_contur.currentData(), rez.puncte, Path(f).name)
        self._contur_ales()
        if rez.avertismente:
            QMessageBox.information(self, "Import", f"S-au citit {len(rez.puncte)} puncte.\n\n" + "\n".join(rez.avertismente))

    def salveaza_contur(self, id_p, id_u, puncte: list[Punct], fisier: str = ""):
        self.con.execute("DELETE FROM contururi WHERE perimetru_id=? AND uat_id IS ?", (id_p, id_u))
        id_c = self.con.execute("INSERT INTO contururi(perimetru_id, uat_id, fisier, data_import, suprafata_m2) "
                                "VALUES (?,?,?,?,?)", (id_p, id_u, fisier, f"{datetime.datetime.now():%d.%m.%Y %H:%M}",
                                                       suprafata_m2(puncte))).lastrowid
        self.con.executemany("INSERT INTO puncte(contur_id, ordine, nume, x, y, z) VALUES (?,?,?,?,?,?)",
                             [(id_c, i, p.nume, p.x, p.y, p.z) for i, p in enumerate(puncte)])
        self.con.commit()

    def _sterge(self):
        id_c = self._id_contur()
        if id_c and QMessageBox.question(self, "Șterge conturul", "Ștergi punctele acestui contur?") == QMessageBox.Yes:
            self.con.execute("DELETE FROM contururi WHERE id=?", (id_c,))
            self.con.commit()
            self._contur_ales()

    def _trece(self):
        id_p, id_u = self.cb_perim.currentData(), self.cb_contur.currentData()
        km2 = km2_rotunjit(suprafata_m2(self.puncte))       # suprafața se ia cu trei zecimale
        if id_u is None:
            vechi = self.con.execute("SELECT suprafata_km2, nr_puncte FROM perimetre WHERE id=?", (id_p,)).fetchone()
            text = (f"Suprafața: {_nr(vechi[0], 3) if vechi[0] is not None else '–'} → {_nr(km2, 3)} km²\n"
                    f"Număr de puncte: {vechi[1] if vechi[1] is not None else '–'} → {len(self.puncte)}")
        else:
            vechi = self.con.execute("SELECT suprafata_km2 FROM perimetre_uat WHERE id=?", (id_u,)).fetchone()
            text = f"Suprafața în UAT: {_nr(vechi[0], 3) if vechi[0] is not None else '–'} → {_nr(km2, 3)} km²"
        if QMessageBox.question(self, "Trece în Date de bază", text + "\n\nSalvezi valorile calculate?") != QMessageBox.Yes:
            return
        if id_u is None:
            self.con.execute("UPDATE perimetre SET suprafata_km2=?, nr_puncte=? WHERE id=?", (km2, len(self.puncte), id_p))
        else:
            self.con.execute("UPDATE perimetre_uat SET suprafata_km2=? WHERE id=?", (km2, id_u))
        self.con.commit()
        self._contur_ales()
