"""Fereastra principală e-EEM: bara de module din stânga și pagina modulului ales."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMainWindow, QStackedWidget,
                               QVBoxLayout, QWidget)

from . import __version__, baza
from .pagina_date import PaginaDate, antet, nota
from .pagina_suprafete import PaginaSuprafete

MODULE = [
    ("1  Date de bază", None),
    ("2  Suprafețe", "Calculul suprafeței din coordonatele Stereo 70 (import XYZ), desenul conturului cu săgeata "
                     "nordului și suprafața pe fiecare UAT; rezultatul trece automat la perimetru."),
    ("3  Producție și redevență", "Producția pe trimestru și perimetru, redevența calculată cu cota și cursul "
                                  "valabile atunci, repartizarea 20% / 35% / 45% și plățile, cu termen pe 25 a lunii "
                                  "de după trimestru."),
    ("4  Taxa de exploatare", "Suprafața × cota anului; licențe – în decembrie pentru anul următor, permise – la "
                              "depunerea documentației."),
    ("5  Garanții de mediu", "Calculatorul de recalculare a garanției pe fiecare perimetru, cota valorică a "
                             "lucrărilor miniere și fișa anuală."),
    ("6  Documente", "Comenzi de verificare a perimetrelor, scrisori și notificări de plată, cu sumele calculate "
                     "din datele programului; rapoartele după modelele primite."),
    ("7  Protecție", "Parolă pentru ștergerea bazei de date și copiile de siguranță automate."),
]


class FereastraPrincipala(QMainWindow):
    def __init__(self, cale_baza=None):
        super().__init__()
        self.setWindowTitle(f"e-EEM PRO – Evidența exploatărilor miniere  {__version__}")
        self.resize(1280, 820)
        try:
            baza.copie_de_siguranta(cale_baza)
        except Exception:
            pass
        self.con = baza.deschide(cale_baza)

        nav_panou = QWidget()
        nav_panou.setObjectName("navPanou")
        nav_panou.setFixedWidth(240)
        nl = QVBoxLayout(nav_panou)
        nl.setContentsMargins(12, 16, 12, 12)
        t = QLabel("e-EEM PRO")
        t.setObjectName("navProiect")
        s = QLabel("Evidența exploatărilor miniere")
        s.setObjectName("navSub")
        nl.addWidget(t)
        nl.addWidget(s)
        nl.addSpacing(12)
        self.nav = QListWidget()
        self.nav.setObjectName("nav")
        for nume, _ in MODULE:
            self.nav.addItem(QListWidgetItem(nume))
        nl.addWidget(self.nav, 1)
        self.copie = QLabel(f"Copie de siguranță: {baza.ultima_copie()}")
        self.copie.setObjectName("navSub")
        self.copie.setWordWrap(True)
        nl.addWidget(self.copie)

        self.pagini = QStackedWidget()
        self.pagini.addWidget(PaginaDate(self.con))
        self.pagini.addWidget(PaginaSuprafete(self.con))
        for nume, desc in MODULE[2:]:
            self.pagini.addWidget(self._in_lucru(nume[3:], desc))
        self.nav.currentRowChanged.connect(self.pagini.setCurrentIndex)
        self.nav.setCurrentRow(0)

        centru = QWidget()
        centru.setObjectName("fundal")
        cl = QHBoxLayout(centru)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.setSpacing(0)
        cl.addWidget(nav_panou)
        cl.addWidget(self.pagini, 1)
        self.setCentralWidget(centru)
        self.statusBar().showMessage(f"Baza de date: {baza.fisier_baza() if cale_baza is None else cale_baza}")

    @staticmethod
    def _in_lucru(titlu: str, descriere: str) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(24, 20, 24, 20)
        l.addWidget(antet(titlu, descriere))
        l.addWidget(nota("Modulul este în lucru și va apărea într-o versiune următoare."))
        l.addStretch(1)
        return w

    def closeEvent(self, e):
        try:
            self.con.close()
        finally:
            super().closeEvent(e)
