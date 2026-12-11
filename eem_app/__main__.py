"""Pornirea aplicației e-EEM:  python -m eem_app
Jurnalul programului (inclusiv erorile) se scrie în Documente\\e-EEMPRO\\eem_jurnal.txt."""
import sys


def _jurnal():
    import datetime
    import faulthandler
    import traceback
    try:
        from .baza import documente
        d = documente()
        d.mkdir(parents=True, exist_ok=True)
        f = open(d / "eem_jurnal.txt", "a", encoding="utf-8", buffering=1)
    except Exception:
        return None
    f.write(f"\n=== e-EEM PRO pornit {datetime.datetime.now():%d.%m.%Y %H:%M:%S} ===\n")
    if sys.stdout is None:
        sys.stdout = f
    if sys.stderr is None:
        sys.stderr = f
    faulthandler.enable(f, all_threads=True)

    def eroare(t, v, tb):
        traceback.print_exception(t, v, tb, file=f)
        try:
            from PySide6.QtWidgets import QApplication, QMessageBox
            if QApplication.instance():
                QMessageBox.critical(None, "e-EEM PRO – eroare", f"{t.__name__}: {v}\n\nDetaliile sunt în jurnal:\n{f.name}")
        except Exception:
            pass
    sys.excepthook = eroare
    return f


def main():
    _jurnal()
    from PySide6.QtWidgets import QApplication
    from .fereastra import FereastraPrincipala
    from .stil import QSS
    app = QApplication(sys.argv)
    app.setApplicationName("e-EEM PRO")
    app.setStyleSheet(QSS)
    try:
        from pathlib import Path
        from PySide6.QtGui import QIcon
        r = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1])) / "resurse" / "eem.png"
        app.setWindowIcon(QIcon(str(r)))
    except Exception:
        pass
    w = FereastraPrincipala()
    w.show()
    if "--test-pornire" in sys.argv:
        from PySide6.QtCore import QTimer
        QTimer.singleShot(1500, app.quit)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
