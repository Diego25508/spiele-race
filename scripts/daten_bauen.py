"""Erzeugt data/spiele.csv aus den belegten Ankerpunkten in data/anker.csv.

Regeln (siehe README):
- Belegte Monate: geschaetzt=nein (außer die Quelle ist selbst eine Drittanbieter-Schätzung -> ja)
- Monate zwischen zwei Belegen: linear interpoliert, geschaetzt=ja
- Vor dem ersten Beleg: lineare Rampe ab Release (rampe_ab) bei 0, sonst max. 6 Monate rückwärts gehalten
- Nach dem letzten Beleg: max. 18 Monate gehalten, danach keine Daten (Spiel fällt aus der Wertung)
"""
import csv, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from spiele_config import SPIELE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START, ENDE = "2011-01", "2026-11"
HALTEN_VOR, HALTEN_NACH = 6, 18

def m2i(m): y, mo = map(int, m.split("-")); return y * 12 + mo - 1
def i2m(i): return f"{i // 12:04d}-{i % 12 + 1:02d}"

def plattform(spiel, mi):
    p = SPIELE[spiel]["plattformen"][0][1]
    for ab, val in SPIELE[spiel]["plattformen"]:
        if m2i(ab) <= mi: p = val
    return p

def main():
    anker = {}
    for r in csv.DictReader(open(os.path.join(ROOT, "data", "anker.csv"), encoding="utf-8")):
        anker.setdefault(r["spiel"], []).append((m2i(r["monat"]), float(r["spieler_mio"]), r["quelle"], r["drittschaetzung"]))
    rows = []
    s0, s1 = m2i(START), m2i(ENDE)
    for spiel, pts in anker.items():
        pts.sort()
        cfg = SPIELE[spiel]
        werte = {}
        # Anker
        for mi, v, q, d in pts:
            werte[mi] = (v, q, d)
        # Zwischen Ankern interpolieren
        for (a, va, qa, _), (b, vb, qb, _) in zip(pts, pts[1:]):
            for mi in range(a + 1, b):
                t = (mi - a) / (b - a)
                werte[mi] = (va + (vb - va) * t, f"interpoliert zwischen {i2m(a)} und {i2m(b)}", "ja")
        a, va, qa, _ = pts[0]
        if cfg["rampe_ab"] and m2i(cfg["rampe_ab"]) < a:
            r0 = m2i(cfg["rampe_ab"])
            for mi in range(r0, a):
                werte[mi] = (va * (mi - r0) / (a - r0), f"Rampe ab Start {cfg['rampe_ab']} bis Beleg {i2m(a)} (interpoliert)", "ja")
        else:
            release = m2i(cfg["plattformen"][0][0])  # nie vor Erscheinen des Spiels
            for mi in range(max(a - HALTEN_VOR, release), a):
                werte[mi] = (va, f"Wert von {i2m(a)} rückwärts gehalten", "ja")
        b, vb, qb, _ = pts[-1]
        for mi in range(b + 1, b + HALTEN_NACH + 1):
            werte[mi] = (vb, f"Wert von {i2m(b)} fortgeschrieben", "ja")
        for mi in sorted(werte):
            if s0 <= mi <= s1:
                v, q, g = werte[mi]
                if v <= 0: continue
                rows.append([i2m(mi), spiel, plattform(spiel, mi), int(round(v * 1_000_000)), q, g])
    rows.sort(key=lambda r: (r[0], -r[3]))
    with open(os.path.join(ROOT, "data", "spiele.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["monat", "spiel", "plattform", "spieler", "quelle", "geschaetzt"])
        w.writerows(rows)
    g = sum(1 for r in rows if r[5] == "ja")
    print(f"{len(rows)} Zeilen, davon geschätzt: {g} ({100*g/len(rows):.1f} %)")

if __name__ == "__main__":
    main()
