"""Erzeugt quellen.md (zum Kopieren in die Videobeschreibung) aus data/anker.csv."""
import csv, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MON = ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"]
spiele = {}
for r in csv.DictReader(open(os.path.join(ROOT, "data", "anker.csv"), encoding="utf-8")):
    spiele.setdefault(r["spiel"], []).append(r)
out = ["# Quellen", "",
       "Kennzahl: monatlich aktive Spieler (MAU). Zwischen belegten Monaten wurde linear interpoliert; "
       "diese Werte sind als geschätzt markiert (data/spiele.csv). Mit * markierte Werte sind Schätzungen von Drittanbietern "
       "(z. B. SuperData, Business of Apps, Sacra, Tracker-Seiten). World of Warcraft: Abonnentenzahlen. "
       "Call of Duty ab 2015: MAU des Activision-Segments (überwiegend Call of Duty, ab Q4/2019 inkl. CoD Mobile). "
       "League of Legends bis 2016, danach keine reinen LoL-Zahlen veröffentlicht. "
       "GTA 5: Take-Two hat nie MAU veröffentlicht; 2015 offiziell 8 Mio. Spieler pro WOCHE in GTA Online (Untergrenze), 2025 Schätzung von Ampere Analysis. "
       "GTA 6: erschienen am 19.11.2026; Sony: über 39 Mio. verschiedene PS5-Spieler in den ersten vier Tagen (Untergrenze, ohne Xbox).", ""]
for spiel in sorted(spiele):
    out.append(f"## {spiel}")
    for r in sorted(spiele[spiel], key=lambda r: r["monat"]):
        y, m = r["monat"].split("-")
        stern = "*" if r["drittschaetzung"] == "ja" else ""
        wert = f"{float(r['spieler_mio']):g}".replace(".", ",")
        out.append(f"- {MON[int(m)-1]} {y}: {wert} Mio.{stern} – {r['quelle']}")
    out.append("")
out += ["## Logos", "Wikimedia Commons, Details in logos/LIZENZEN.md. Marken gehören den jeweiligen Rechteinhabern.", ""]
open(os.path.join(ROOT, "quellen.md"), "w", encoding="utf-8").write("\n".join(out))
print("quellen.md geschrieben")
