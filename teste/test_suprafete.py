"""Calculul suprafeței din coordonate: citirea fișierelor și metoda Gauss."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eem_app.suprafete import citeste_puncte, perimetru_m, suprafata_m2

# pătrat de 100 × 100 m în Stereo 70: 10.000 m²; formate diferite
for text in ["1 600000 400000 120\n2 600000 400100 121\n3 599900 400100 122\n4 599900 400000 120\n",
             "Nr;X;Y;Z\n1;600000,00;400000,00;120\n2;600000,00;400100,00;121\n3;599900,00;400100,00;122\n4;599900,00;400000,00;120\n",
             "600000\t400000\t120\n600000\t400100\t121\n599900\t400100\t122\n599900\t400000\t120\n600000\t400000\t120\n",
             "P1,600000.0,400000.0\nP2,600000.0,400100.0\nP3,599900.0,400100.0\nP4,599900.0,400000.0\n"]:
    r = citeste_puncte(text)
    assert len(r.puncte) == 4, (text, r)
    assert abs(suprafata_m2(r.puncte) - 10000) < 1e-6
    assert abs(perimetru_m(r.puncte) - 400) < 1e-6
    assert r.puncte[0].x == 600000 and r.puncte[0].y == 400000      # X = nord (prima coordonată)
# ordine greșită → avertisment de intersecție
r = citeste_puncte("1 600000 400000\n2 599900 400100\n3 600000 400100\n4 599900 400000\n")
assert any("intersectează" in a for a in r.avertismente)
# coloane inversate (Y înainte de X) → avertisment Stereo 70
r = citeste_puncte("1 400000 900500\n2 400000 900600\n3 399900 900600\n")
assert any("Stereo 70" in a for a in r.avertismente)
from eem_app.suprafete import km2_rotunjit
assert km2_rotunjit(742049.9) == 0.742 and km2_rotunjit(742500.0) == 0.743 and km2_rotunjit(5484600) == 5.485
print("e-EEM PRO: suprafețe – OK")
