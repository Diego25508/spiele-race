"""Lädt Spiele-Logos von Wikimedia Commons als PNG nach logos/ und protokolliert Lizenz/Urheber.

Für Spiele ohne festen Dateinamen wird Commons durchsucht; es werden nur Treffer genommen,
deren Dateiname den Spielnamen enthält. Ohne Treffer zeigt das Video einen Initialen-Kreis.
"""
import json, os, re, sys, time, urllib.parse, urllib.request

sys.path.insert(0, os.path.dirname(__file__))
from spiele_config import SPIELE
from render import slug

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "SpieleRaceBot/1.0 (https://github.com/diego25508/spiele-race; Bar-Chart-Race)"}

# Bevorzugte Commons-Dateien (möglichst kompakte Bildmarken statt breiter Schriftzüge)
DATEIEN = {
    "League of Legends": ["League of Legends-style-L-letter.png", "League of Legends 2019 vector.svg"],
    "Minecraft": ["Minecraft cube.svg", "Updated Minecraft cube.svg", "Minecraft Logo-en.svg"],
    "Fortnite": ["Fortnite logo 2.svg", "Fortnite logo padded.svg"],
    "Roblox": ["Roblox Logo Black.svg", "Roblox logo 2017.svg"],
    "Call of Duty": ["Call of Duty logo 2023.svg"],
    "Dota 2": ["Dota-2-simplified-logo.svg"],
    "Counter-Strike": ["Counter-Strike CS logo.svg", "Counter-Strike 2 logo.svg"],
    "Valorant": ["Valorant logo - pink color version.svg", "Valorant logo.svg"],
    "Apex Legends": ["Apex Legends logo.svg", "Apex Legends logo.png"],
    "Angry Birds": ["Angry Birds logo.svg"],
    "Pokémon GO": ["Pokémon GO logo.svg"],
    "Honor of Kings": ["Honor of Kings Wordmark Logo.png"],
    "PUBG Mobile": ["PUBG Mobile simple logo black.svg"],
    "Among Us": ["Among Us Logo.svg"],
}
SUCHE = {
    "World of Warcraft": ["World of Warcraft", "WoW icon"],
    "Candy Crush Saga": ["Candy Crush", "Candy Crush Saga"],
    "Subway Surfers": ["Subway Surfers"],
    "CityVille": ["CityVille"],
    "FarmVille": ["FarmVille"],
    "Texas HoldEm Poker": ["Zynga Poker", "Zynga logo"],
    "Mobile Legends": ["Mobile Legends Bang Bang", "Mobile Legends"],
}


def api(**params):
    params.update(format="json")
    url = API + "?" + urllib.parse.urlencode(params)
    for _ in range(2):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30))
        except Exception as e:
            print("   warte (", e, ")")
            time.sleep(20)
    raise RuntimeError("Commons nicht erreichbar")


def upload_urls(titel):
    import hashlib
    n = titel.replace(" ", "_")
    h = hashlib.md5(n.encode()).hexdigest()
    q = urllib.parse.quote(n)
    base = f"https://upload.wikimedia.org/wikipedia/commons"
    urls = [f"{base}/thumb/{h[0]}/{h[:2]}/{q}/500px-{q}" + (".png" if not n.lower().endswith(".png") else "")]
    if n.lower().endswith(".png"):
        urls.append(f"{base}/{h[0]}/{h[:2]}/{q}")
    return urls


def info(titel):
    """Metadaten über die API (best effort); Download läuft direkt über upload.wikimedia.org."""
    try:
        d = api(action="query", titles="File:" + titel, prop="imageinfo", iiprop="url|extmetadata", iiurlwidth=400)
    except Exception:
        return dict(titel=titel, png=None, seite="https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(titel.replace(" ", "_")),
                    lizenz="siehe Dateiseite", autor="")
    page = next(iter(d["query"]["pages"].values()))
    if "imageinfo" not in page:
        return None
    ii = page["imageinfo"][0]
    md = ii.get("extmetadata", {})
    strip = lambda s: re.sub(r"<[^>]+>", "", s or "").strip()
    return dict(titel=titel, png=ii.get("thumburl") or ii["url"], seite=ii["descriptionurl"],
                lizenz=strip(md.get("LicenseShortName", {}).get("value")),
                autor=strip(md.get("Artist", {}).get("value")))


def suche(begriff, spiel):
    d = api(action="query", list="search", srsearch=begriff, srnamespace=6, srlimit=15)
    key = re.sub(r"[^a-z]", "", spiel.lower().split()[0])
    for x in d["query"]["search"]:
        t = x["title"][5:]
        if key in re.sub(r"[^a-z]", "", t.lower()) and re.search(r"\.(svg|png)$", t, re.I) and "logo" in t.lower() or (
                key in re.sub(r"[^a-z]", "", t.lower()) and "icon" in t.lower()):
            return t
    return None


def main():
    os.makedirs(os.path.join(ROOT, "logos"), exist_ok=True)
    zeilen, fehlend = [], []
    lz = os.path.join(ROOT, "logos", "LIZENZEN.md")
    alt = {}
    if os.path.exists(lz):
        for line in open(lz, encoding="utf-8"):
            if line.startswith("| ") and not line.startswith("| Spiel"):
                alt[line.split("|")[1].strip()] = line.rstrip("\n")
    for spiel in SPIELE:
        ziel = os.path.join(ROOT, "logos", slug(spiel) + ".png")
        if os.path.exists(ziel) and spiel in alt:
            zeilen.append(alt[spiel]); print("vorhanden", spiel); continue
        kandidaten = list(DATEIEN.get(spiel, []))
        for b in SUCHE.get(spiel, []):
            try:
                t = suche(b, spiel)
            except Exception:
                t = None
            time.sleep(3)
            if t:
                kandidaten.append(t)
        ok = None
        for t in kandidaten:
            i = info(t)
            time.sleep(3)
            if not i:
                continue
            try:
                data = None
                for u in upload_urls(t):
                    for versuch in range(8):
                        try:
                            data = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read()
                            break
                        except Exception as e:
                            print("   ", u, e, flush=True)
                            if "429" not in str(e):
                                break
                            time.sleep(30 + 15 * versuch)
                    if data:
                        break
                if data is None:
                    raise RuntimeError("kein Download")
                open(ziel, "wb").write(data)
                from PIL import Image
                Image.open(ziel).convert("RGBA").save(ziel)
                ok = i
                break
            except Exception as e:
                print("   Fehler", t, e)
                time.sleep(10)
        if ok:
            print(flush=True); print(f"OK   {spiel}: {ok['titel']} ({ok['lizenz']})")
            zeilen.append(f"| {spiel} | [{ok['titel']}]({ok['seite']}) | {ok['lizenz']} | {ok['autor'][:80]} |")
        else:
            print(f"FEHLT {spiel}")
            fehlend.append(spiel)
    with open(os.path.join(ROOT, "logos", "LIZENZEN.md"), "w", encoding="utf-8") as f:
        f.write("# Logo-Herkunft\n\nAlle Logos stammen von Wikimedia Commons. Marken gehören den jeweiligen Rechteinhabern.\n\n")
        f.write("| Spiel | Datei | Lizenz | Urheber |\n|---|---|---|---|\n" + "\n".join(zeilen) + "\n")
        if fehlend:
            f.write("\n**Ohne Logo (Initialen-Kreis im Video):** " + ", ".join(fehlend) + "\n")


if __name__ == "__main__":
    main()
