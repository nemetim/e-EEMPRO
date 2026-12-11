"""Culorile și foaia de stil e-EEM (aceleași ca la e-PROVOL)."""

ARDEZIE = "#1C2733"
NAV = "#22303F"
NAV_ACTIV = "#34465A"
CUPRU = "#A3540F"
CUPRU_DESCHIS = "#D98A3D"
ALBASTRU = "#1F5A8C"
FUNDAL = "#EEF1F4"
BORDURA = "#D5DCE3"
TEXT_SECUNDAR = "#4A5563"

QSS = f"""
QMainWindow, QWidget#fundal {{ background: {FUNDAL}; }}
QWidget {{ font-family: "Segoe UI", "IBM Plex Sans", "DejaVu Sans", sans-serif; font-size: 10pt; color: {ARDEZIE}; }}
QMenuBar {{ background: #FFFFFF; border-bottom: 1px solid {BORDURA}; }}
QMenuBar::item {{ padding: 6px 10px; }}
QMenuBar::item:selected {{ background: {FUNDAL}; }}
QToolBar {{ background: #F7F8FA; border-bottom: 1px solid {BORDURA}; spacing: 4px; padding: 4px 8px; }}
QToolBar QToolButton {{ padding: 6px 10px; border-radius: 6px; }}
QToolBar QToolButton:hover {{ background: #E6EAEE; }}
QToolButton#calculeaza {{ background: {CUPRU}; color: #FFFFFF; font-weight: 600; }}
QToolButton#calculeaza:hover {{ background: #8C470B; }}

QListWidget#nav {{ background: {NAV}; color: #D5DEE7; border: none; padding: 8px; outline: none; }}
QListWidget#nav::item {{ padding: 9px 10px; border-radius: 6px; margin: 1px 0; }}
QListWidget#nav::item:selected {{ background: {NAV_ACTIV}; color: #FFFFFF; }}
QListWidget#nav::item:hover:!selected {{ background: #2B3B4D; }}
QLabel#navTitlu {{ color: #A9B8C7; font-size: 8pt; font-weight: 600; letter-spacing: 1px; }}
QLabel#navProiect {{ color: #FFFFFF; font-size: 11pt; font-weight: 600; }}
QLabel#navSub {{ color: #A9B8C7; }}
QWidget#navPanou {{ background: {NAV}; }}

QLabel#pas {{ color: #5B6875; font-size: 8pt; font-weight: 600; letter-spacing: 1px; }}
QLabel#titlu {{ font-size: 17pt; font-weight: 600; }}
QLabel#descriere {{ color: {TEXT_SECUNDAR}; }}
QLabel#cardTitlu {{ font-size: 11pt; font-weight: 600; }}
QLabel#eticheta {{ color: {TEXT_SECUNDAR}; font-size: 9pt; font-weight: 500; }}
QLabel#nota {{ color: {TEXT_SECUNDAR}; font-size: 9pt; }}
QLabel#cifraValoare {{ font-family: "Consolas", "IBM Plex Mono", monospace; font-size: 15pt; font-weight: 600; }}
QLabel#unghiGeneral {{ font-family: "Consolas", monospace; font-size: 20pt; font-weight: 600; color: {ALBASTRU}; }}
QFrame#card {{ background: #FFFFFF; border: 1px solid {BORDURA}; border-radius: 8px; }}
QFrame#cifra {{ background: #FFFFFF; border: 1px solid {BORDURA}; border-radius: 8px; }}
QFrame#evidentiat {{ background: #EAF1F8; border: 1px solid #C5D7EA; border-radius: 8px; }}
QFrame#atentie {{ background: #FDF1E3; border: 1px solid #F0CFA6; border-radius: 8px; }}

QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {{ min-height: 28px; border: 1px solid #C2CCD6; border-radius: 5px; padding: 0 8px; background: #FFFFFF; }}
QLineEdit:focus, QComboBox:focus {{ border: 2px solid {ALBASTRU}; }}
QLineEdit[numeric="true"] {{ font-family: "Consolas", "IBM Plex Mono", monospace; }}
QPushButton {{ min-height: 30px; padding: 0 14px; border: 1px solid #C2CCD6; border-radius: 6px; background: #FFFFFF; }}
QPushButton:hover {{ background: #F1F4F7; }}
QPushButton#primar {{ background: {CUPRU}; color: #FFFFFF; border: 1px solid {CUPRU}; font-weight: 600; }}
QPushButton#primar:hover {{ background: #8C470B; }}
QPushButton:disabled {{ color: #8A96A3; background: #F1F3F5; }}
QRadioButton, QCheckBox {{ spacing: 8px; }}

QTableWidget {{ background: #FFFFFF; border: 1px solid {BORDURA}; border-radius: 6px; gridline-color: #E3E8ED; selection-background-color: #DCE8F4; selection-color: {ARDEZIE}; }}
QHeaderView::section {{ background: #F4F6F8; border: none; border-bottom: 1px solid {BORDURA}; padding: 6px; font-weight: 600; color: {TEXT_SECUNDAR}; }}
QTabWidget::pane {{ border: 1px solid {BORDURA}; border-radius: 6px; background: #FFFFFF; }}
QTabBar::tab {{ padding: 6px 14px; }}
QTabBar::tab:selected {{ font-weight: 600; }}
QStatusBar {{ background: #DDE3E9; border-top: 1px solid #C9D1DA; color: #3E4955; }}
QScrollArea {{ border: none; background: transparent; }}
QPlainTextEdit {{ background: #FFFFFF; border: 1px solid {BORDURA}; border-radius: 6px; font-family: "Consolas", monospace; }}
"""
