# Spiele-Race – Bar Chart Race der meistgespielten Spiele seit 2011

Animierte Bar-Chart-Race-Videos (Hochformat 1080×1920, 30 fps, 0,6 s pro Monat) mit den Spielen, die von Januar 2011 bis November 2026 die meisten **monatlich aktiven Spieler (MAU)** hatten.

| Datei | Inhalt |
|---|---|
| `videos/alle.mp4` | alle Plattformen |
| `videos/pc.mp4` | Spiele, die im jeweiligen Monat auf PC verfügbar waren |
| `videos/konsole.mp4` | Spiele, die im jeweiligen Monat auf Konsole verfügbar waren |
| `videos/mobile.mp4` | Spiele, die im jeweiligen Monat auf Smartphone/Tablet verfügbar waren |
| `videos/alle_teile/` | `alle.mp4` in drei Teilen: 2011–2015, 2016–2020, 2021–2026 |
| `quellen.md` | alle Quellen, zum Kopieren in die Videobeschreibung |
| `data/anker.csv` | die recherchierten, belegten Werte (Ankerpunkte) mit Quelle |
| `data/spiele.csv` | Monatsreihe: `monat, spiel, plattform, spieler, quelle, geschaetzt` |
| `logos/` | Logos als PNG (Herkunft und Lizenz in `logos/LIZENZEN.md`) |

## Auf Windows neu erzeugen

```powershell
powershell -ExecutionPolicy Bypass -File setup.ps1     # installiert Python, ffmpeg (winget) und Pillow
python scripts/alles_bauen.py                          # Daten -> quellen.md -> Test 2011 -> vier Videos
python scripts/alles_bauen.py --logos                  # zusätzlich Logos neu von Wikimedia Commons laden
```

Einzelne Teile: `scripts/daten_bauen.py`, `scripts/quellen_bauen.py`, `scripts/logos_laden.py`, `scripts/render.py --kategorie pc` (Einzelbilder zur Kontrolle: `--frames 2014-03,2020-11@0.5`).

## Getroffene Entscheidungen

**Kennzahl.** Überall monatlich aktive Spieler. Wo ein Publisher nur einen Jahres- oder Quartalswert nennt, steht der Wert im Monat bzw. Quartalsende, auf das er sich bezieht. Ausnahmen, die bewusst drin sind und in `quellen.md` stehen:
- *World of Warcraft*: Abonnentenzahlen (Blizzard hat nie MAU genannt; Abos sind die engste verfügbare Größe).
- *Call of Duty*: 2011/12 Franchise-MAU laut Activision, ab 2015 die MAU des Activision-Segments (fast vollständig Call of Duty; ab Q4/2019 inkl. Call of Duty Mobile).
- *Angry Birds*: Rovio-MAU über alle Angry-Birds-Titel.
- *Honor of Kings*: 2019 und 2024 nur China, 2025 weltweit.
- *CityVille, FarmVille, Texas HoldEm Poker*: Facebook-MAU laut AppData.
- *GTA 5*: Take-Two/Rockstar haben nie MAU veröffentlicht. Offiziell gibt es nur „8 Millionen Spieler pro Woche“ in GTA Online (Take-Two, Quartal bis 09/2015), als Untergrenze eingetragen, sowie die Drittanbieter-Schätzung von Ampere Analysis für 2025 (18,3 Mio.). Die tatsächliche MAU dürfte höher liegen.
- *GTA 6*: erschienen am 19.11.2026. Sony meldet über 39 Mio. verschiedene PS5-Spieler in den ersten vier Tagen. Das ist eine Untergrenze für November 2026 (ohne Xbox), deshalb erscheint GTA 6 erst im letzten Monat.

**Was als geschätzt gilt (`geschaetzt = ja`).**
1. Monate zwischen zwei belegten Werten: lineare Interpolation.
2. Vor dem ersten Beleg: lineare Rampe ab Release bzw. Durchbruch (Fortnite BR 09/2017, Valorant 06/2020, Among Us 06/2020, PUBG Mobile 03/2018, Candy Crush 04/2012, Subway Surfers 05/2012, Angry Birds 12/2009); bei allen anderen Spielen wird der erste Wert höchstens 6 Monate rückwärts gehalten (nie vor dem Erscheinen des Spiels).
3. Nach dem letzten Beleg wird der Wert höchstens 18 Monate gehalten. Danach fällt das Spiel aus der Wertung, weil keine Zahlen mehr existieren. Lieber eine Lücke als eine erfundene Zahl.
4. Belegte Werte, die selbst nur Schätzungen von Dritten sind (SuperData, Business of Apps, Sacra, Tracker-Seiten), sind ebenfalls `ja` und in `quellen.md` mit * markiert.

**Bewusst weggelassen**, weil es keine öffentlichen MAU-Zahlen gibt: Garena Free Fire und PUBG (nur DAU oder Spitzenwerte gleichzeitiger Spieler), Genshin Impact, Clash of Clans, Rocket League, GTA Online (nur Gesamtspielerzahlen oder intransparente Tracker-Schätzungen). SteamCharts/SteamDB messen gleichzeitige Spieler, nicht MAU. Eine Umrechnung in MAU wäre geraten, deshalb fließen diese Daten nicht ein.

**Plattform-Videos.** Publisher schlüsseln MAU fast nie nach Plattform auf. Ein Spiel erscheint daher mit seiner **Gesamt-MAU** in jedem Plattform-Video, auf dessen Plattform es im jeweiligen Monat erschienen war (z. B. Fortnite ab 04/2018 auch in „Mobile“, Roblox ab 10/2015 auch in „Konsole“, Call of Duty ab 10/2019 auch in „Mobile“). Die Spalte `plattform` in `spiele.csv` gibt das je Monat an. Im Konsolen-Video gibt es vor 2015 nur Call of Duty, weil für Konsolen-Titel aus dieser Zeit keine MAU-Zahlen veröffentlicht wurden.

**Darstellung.**
- Kopf: Kategorie-Pille (gelb), Titel und Zeile „seit 2011 · monatlich aktive Spieler“. Dunkler Verlaufshintergrund mit weichen Farbflächen.
- Top 10 mit Platzziffern links. Balken mit abgerundeten, geglätteten Enden, Farbverlauf, Glanzkante und Schatten. Feste Farbe je Spiel (`scripts/spiele_config.py`).
- Zahlen ausgeschrieben mit deutschem Tausenderpunkt (z. B. „380.000.000“), auf volle Tausend gerundet. So zählen die Werte beim Abspielen sichtbar hoch und runter.
- Werte und Platzierungen werden zwischen den Monaten mit Smoothstep-Easing interpoliert. Neue Spiele werden an ihrem Platz ein- und ausgeblendet.
- Die x-Achse skaliert weich auf den größten Wert, mit gestrichelten Gitterlinien.
- Der Spielname steht im Balken. Ist der Balken dafür zu kurz, steht der Name klein unter der Zahl rechts neben dem Logo, damit nichts abgeschnitten wird oder überlappt.
- Logos sitzen als runde Badges mit Ring in Spielfarbe am Balkenende. Fehlt ein Logo, erscheint ein farbiger Kreis mit Initialen.
- Unten: Monat und Jahr groß, daneben „Top 10 zusammen“ (Summe der zehn Balken), darunter eine Zeitleiste 2011–2026 mit Fortschrittspunkt und der Hinweis „Daten teils geschätzt – Quellen in der Beschreibung“.
- Schrift: Inter (OFL, in `fonts/` beigelegt, damit es unter Windows identisch aussieht).
- Start- und Endbild stehen 1 bzw. 3 Sekunden. Gesamtlänge pro Video 118 s.

**Logos.** Ausschließlich Wikimedia Commons, bevorzugt kompakte Bildmarken. Für World of Warcraft, CityVille, FarmVille, Texas HoldEm Poker, Candy Crush Saga, Subway Surfers und Mobile Legends gibt es auf Commons kein frei nutzbares Logo, bzw. die Commons-API hat weitere Abfragen gedrosselt. Diese Spiele erscheinen mit Initialen-Kreis. Ein späterer Lauf von `python scripts/logos_laden.py` ergänzt fehlende Logos automatisch.

## Kennzahlen des Datensatzes

- 23 Spiele, 111 belegte Ankerwerte aus öffentlichen Quellen (davon 18 Drittanbieter-Schätzungen)
- 1.703 Monatswerte in `spiele.csv`, davon 1.611 (94,6 %) interpoliert, fortgeschrieben oder Drittanbieter-Schätzung
