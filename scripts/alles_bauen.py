"""Kompletter Lauf: Daten -> Quellen -> (optional Logos) -> Test 2011 -> 4 Videos.
Aufruf:  python scripts/alles_bauen.py [--logos]
"""
import os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
py = sys.executable
def run(*a):
    print(">", " ".join(a), flush=True)
    subprocess.check_call([py, *a], cwd=ROOT)
run("scripts/daten_bauen.py")
run("scripts/quellen_bauen.py")
if "--logos" in sys.argv:
    run("scripts/logos_laden.py")
run("scripts/render.py", "--kategorie", "alle", "--von", "2011-01", "--bis", "2011-12", "--out", os.path.join("qa", "test_2011.mp4"))
for k in ("alle", "pc", "konsole", "mobile"):
    run("scripts/render.py", "--kategorie", k)
