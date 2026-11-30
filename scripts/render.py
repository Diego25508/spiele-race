"""Bar Chart Race Renderer (Pillow + ffmpeg).

Aufruf:
    python scripts/render.py --kategorie alle   [--von 2011-01 --bis 2026-11] [--out videos/alle.mp4]
    python scripts/render.py --kategorie pc --von 2011-01 --bis 2011-12 --out test.mp4
    python scripts/render.py --kategorie alle --frames 2014-03,2020-11 --png-dir qa/   (nur Einzelbilder)
"""
import argparse, colorsys, csv, math, os, re, shutil, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(__file__))
from spiele_config import SPIELE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
SEK_PRO_MONAT = 0.6
FRAMES_PRO_MONAT = round(FPS * SEK_PRO_MONAT)  # 18
TOP_N = 10

MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August",
          "September", "Oktober", "November", "Dezember"]

KATEGORIEN = {
    "alle":    dict(filter=None,      titel="Die meistgespielten Spiele seit 2011", sub="Monatlich aktive Spieler · alle Plattformen"),
    "pc":      dict(filter="PC",      titel="Die meistgespielten PC-Spiele seit 2011", sub="Monatlich aktive Spieler · PC"),
    "konsole": dict(filter="Konsole", titel="Die meistgespielten Konsolen-Spiele seit 2011", sub="Monatlich aktive Spieler · Konsole (Gesamt-MAU)"),
    "mobile":  dict(filter="Mobile",  titel="Die meistgespielten Mobile-Spiele seit 2011", sub="Monatlich aktive Spieler · Smartphone & Tablet"),
}

# Farben / Layout
BG = (14, 17, 23)
FG = (240, 242, 246)
MUTED = (140, 148, 160)
GRID = (40, 46, 56)
CHART_X0 = 60
CHART_TOP = 500
ROW_H = 118
BAR_H = 92
LOGO = 84
LABEL_GAP = 14
NUM_W = 210  # Platz für "142 Mio." rechts
BAR_MAX = W - CHART_X0 - LOGO - LABEL_GAP * 2 - NUM_W - 20


def font(name, size):
    return ImageFont.truetype(os.path.join(ROOT, "fonts", name), size)


F_TITLE = font("Inter-ExtraBold.otf", 54)
F_SUB = font("Inter-SemiBold.otf", 32)
F_DATE = font("Inter-ExtraBold.otf", 124)
F_NAME = font("Inter-Bold.otf", 38)
F_NAME_S = font("Inter-Bold.otf", 30)
F_NUM = font("Inter-Bold.otf", 42)
F_TICK = font("Inter-SemiBold.otf", 26)
F_FOOT = font("Inter-Regular.otf", 28)
F_INIT = font("Inter-ExtraBold.otf", 34)
F_EMPTY = font("Inter-SemiBold.otf", 34)


def m2i(m):
    y, mo = map(int, m.split("-"))
    return y * 12 + mo - 1


def i2m(i):
    return f"{i // 12:04d}-{i % 12 + 1:02d}"


def datum_de(mi):
    return f"{MONATE[mi % 12]} {mi // 12}"


def fmt_zahl(v):
    mio = v / 1e6
    if mio >= 10:
        return f"{mio:.0f} Mio."
    return f"{mio:.1f} Mio.".replace(".", ",", 1)


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ease(t):
    return t * t * (3 - 2 * t)


def slug(name):
    s = name.lower().replace("é", "e")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def lade_daten(kat_filter):
    daten = {}
    with open(os.path.join(ROOT, "data", "spiele.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if kat_filter and kat_filter not in r["plattform"].split("/"):
                continue
            daten.setdefault(m2i(r["monat"]), {})[r["spiel"]] = float(r["spieler"])
    return daten


# ---------- Logos ----------
_logo_cache = {}


def badge(spiel):
    """Quadratisches Logo-Badge (LOGO x LOGO, RGBA). Fallback: Kreis mit Initialen."""
    if spiel in _logo_cache:
        return _logo_cache[spiel]
    farbe = hex2rgb(SPIELE[spiel]["farbe"])
    ss = 4  # Supersampling für glatte Kanten
    S = LOGO * ss
    pfad = os.path.join(ROOT, "logos", slug(spiel) + ".png")
    if os.path.exists(pfad):
        logo = Image.open(pfad).convert("RGBA")
        # Hintergrund je nach Helligkeit des Logos wählen
        px = [p for p in list(getattr(logo.resize((64, 64)), "get_flattened_data", None) and logo.resize((64, 64)).get_flattened_data() or logo.resize((64, 64)).getdata()) if p[3] > 128]
        lum = sum(0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2] for p in px) / max(1, len(px))
        hell = lum > 170
        bgc = (26, 30, 38, 255) if hell else (255, 255, 255, 255)
        b = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        mask = Image.new("L", (S, S), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=18 * ss, fill=255)
        fl = Image.new("RGBA", (S, S), bgc)
        b.paste(fl, (0, 0), mask)
        pad = 8 * ss
        lw, lh = logo.size
        sc = min((S - 2 * pad) / lw, (S - 2 * pad) / lh)
        logo = logo.resize((max(1, int(lw * sc)), max(1, int(lh * sc))), Image.LANCZOS)
        b.alpha_composite(logo, ((S - logo.width) // 2, (S - logo.height) // 2))
        # dünner Rand in Spielfarbe
        ImageDraw.Draw(b).rounded_rectangle([0, 0, S - 1, S - 1], radius=18 * ss, outline=farbe + (255,), width=3 * ss)
    else:
        b = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(b)
        d.ellipse([0, 0, S - 1, S - 1], fill=farbe + (255,), outline=(255, 255, 255, 255), width=3 * ss)
        woerter = [w for w in re.split(r"[\s\-]+", spiel) if w and w[0].isupper() or (w and w[0].isdigit())]
        init = "".join(w[0] for w in woerter)[:2] if len(woerter) > 1 else spiel[:2].upper()
        fi = font("Inter-ExtraBold.otf", 34 * ss)
        d.text((S / 2, S / 2), init, font=fi, fill=(255, 255, 255, 255), anchor="mm",
               stroke_width=1 * ss, stroke_fill=(0, 0, 0, 120))
    b = b.resize((LOGO, LOGO), Image.LANCZOS)
    _logo_cache[spiel] = b
    return b


def hat_logo(spiel):
    return os.path.exists(os.path.join(ROOT, "logos", slug(spiel) + ".png"))


# ---------- Skala ----------
def nice_step(maxv):
    raw = maxv / 4
    mag = 10 ** math.floor(math.log10(raw))
    for m in (1, 2, 2.5, 5, 10):
        if raw <= m * mag:
            return m * mag
    return 10 * mag


def ranking(werte):
    top = sorted(werte.items(), key=lambda kv: -kv[1])
    return {k: i for i, (k, _) in enumerate(top)}


def text_mit_schatten(d, xy, txt, f, fill, anchor="la"):
    d.text((xy[0] + 2, xy[1] + 2), txt, font=f, fill=(0, 0, 0, 140), anchor=anchor)
    d.text(xy, txt, font=f, fill=fill, anchor=anchor)


def lesbare_textfarbe(rgb):
    r, g, b = rgb
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    return (20, 20, 24) if lum > 175 else (255, 255, 255)


def render_frame(daten, kat, mi, t, statisch_bg):
    a = daten.get(mi, {})
    b = daten.get(mi + 1, {})
    te = ease(t)
    spiele = set(a) | set(b)
    rank_a, rank_b = ranking(a), ranking(b)
    # Neu auftauchende/verschwindende Spiele behalten ihren belegten Wert (kein Wachsen aus 0)
    werte = {s: a.get(s, b.get(s, 0)) + (b.get(s, a.get(s, 0)) - a.get(s, b.get(s, 0))) * te for s in spiele}

    # Skala: Maximum der sichtbaren Werte, weich interpoliert
    max_a = max(a.values()) if a else 1
    max_b = max(b.values()) if b else max_a
    maxv = max(1.0, max_a + (max_b - max_a) * te)
    maxv = max(maxv, max(werte.values()) if werte else 1)

    img = statisch_bg.copy()
    d = ImageDraw.Draw(img, "RGBA")

    # Datum (springt in der Mitte der Überblendung auf den nächsten Monat)
    datum = datum_de(mi + 1 if t >= 0.5 and (mi + 1) in daten else mi)
    text_mit_schatten(d, (W - 60, 330), datum, F_DATE, FG, anchor="rm")

    # Gitter / Achse
    step = nice_step(maxv)
    k = 0
    while k * step <= maxv * 1.001:
        x = CHART_X0 + BAR_MAX * (k * step) / maxv
        d.line([(x, CHART_TOP - 20), (x, CHART_TOP + ROW_H * TOP_N - 10)], fill=GRID, width=2)
        lbl = "0" if k == 0 else fmt_zahl(k * step)
        d.text((x, CHART_TOP - 30), lbl, font=F_TICK, fill=MUTED, anchor="ms")
        k += 1

    if not spiele:
        d.text((W / 2, CHART_TOP + 400), "Für diesen Monat liegen", font=F_EMPTY, fill=MUTED, anchor="mm")
        d.text((W / 2, CHART_TOP + 450), "keine belegten Daten vor", font=F_EMPTY, fill=MUTED, anchor="mm")
        return img

    zeilen = []
    for s in spiele:
        # Spiele ohne Daten im Nachbarmonat werden an ihrem Zielplatz ein- bzw. ausgeblendet
        ra = rank_a.get(s, rank_b.get(s))
        rb = rank_b.get(s, ra)
        if min(ra, rb) >= TOP_N:
            continue
        ra, rb = min(ra, TOP_N + 0.5), min(rb, TOP_N + 0.5)
        pos = ra + (rb - ra) * te
        zeilen.append((pos, s))
    # unten zuerst zeichnen, damit obere Balken beim Überholen vorne liegen
    zeilen.sort(reverse=True)

    for pos, s in zeilen:
        v = werte[s]
        y = CHART_TOP + pos * ROW_H + (ROW_H - BAR_H) / 2
        alpha = 255
        if pos > TOP_N - 1:  # Ein-/Ausblenden unter Platz 10
            alpha = int(255 * max(0.0, min(1.0, (TOP_N + 0.5 - pos) / 1.5)))
        if s not in a or s not in b:  # neu auftauchend / verschwindend: weich ein-/ausblenden
            f = (te - 0.55) / 0.45 if s not in a else 1 - te / 0.45  # erst einblenden, wenn Platz frei ist
            alpha = min(alpha, int(255 * max(0.0, min(1.0, f))))
        if alpha <= 0:
            continue
        farbe = hex2rgb(SPIELE[s]["farbe"])
        bw = max(6, BAR_MAX * v / maxv)
        x1 = CHART_X0 + bw
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)) if alpha < 255 else None
        dd = ImageDraw.Draw(layer, "RGBA") if layer else d
        # Balken mit leichtem Verlauf (obere Kante heller)
        dd.rounded_rectangle([CHART_X0, y, x1, y + BAR_H], radius=12, fill=farbe + (255,))
        hl = tuple(min(255, int(c * 1.18 + 12)) for c in farbe)
        dd.rounded_rectangle([CHART_X0, y, x1, y + BAR_H * 0.42], radius=12, fill=hl + (90,))

        # Spielname im Balken
        tc = lesbare_textfarbe(farbe)
        name_f = F_NAME
        tw = dd.textlength(s, font=name_f)
        if tw + 36 > bw:
            name_f = F_NAME_S
            tw = dd.textlength(s, font=name_f)
        logo_x = x1 + LABEL_GAP
        num_x = logo_x + LOGO + LABEL_GAP
        if tw + 36 <= bw:
            dd.text((CHART_X0 + 18, y + BAR_H / 2), s, font=name_f, fill=tc + (255,), anchor="lm")
            name_aussen = False
        else:
            name_aussen = True

        # Logo am Balkenende
        lg = badge(s)
        ly = int(y + (BAR_H - LOGO) / 2)
        (layer if layer else img).alpha_composite(lg, (int(logo_x), ly))
        dd = ImageDraw.Draw(layer if layer else img, "RGBA")

        # Zahl rechts daneben (+ Name, falls Balken zu kurz)
        if name_aussen:
            dd.text((num_x, y + BAR_H / 2 - 2), fmt_zahl(v), font=F_NUM, fill=FG + (255,), anchor="ls")
            dd.text((num_x, y + BAR_H / 2 + 6), s, font=F_NAME_S, fill=hl + (255,), anchor="lt")
        else:
            dd.text((num_x, y + BAR_H / 2), fmt_zahl(v), font=F_NUM, fill=FG + (255,), anchor="lm")

        if layer:
            r, g, bb, al = layer.split()
            al = al.point(lambda p: p * alpha // 255)
            layer.putalpha(al)
            img.alpha_composite(layer)
            d = ImageDraw.Draw(img, "RGBA")
    return img


def statischer_hintergrund(kat):
    img = Image.new("RGBA", (W, H), BG + (255,))
    d = ImageDraw.Draw(img, "RGBA")
    # dezenter Verlauf oben
    for i in range(440):
        a = (1 - i / 440) ** 2 * 0.35
        c = tuple(int(BG[j] + ((40, 60, 110)[j] - BG[j]) * a) for j in range(3))
        d.line([(0, i), (W, i)], fill=c + (255,))
    cfg = KATEGORIEN[kat]
    titel = cfg["titel"]
    f = F_TITLE
    while d.textlength(titel, font=f) > W - 100:
        f = font("Inter-ExtraBold.otf", f.size - 2)
    text_mit_schatten(d, (W / 2, 130), titel, f, FG, anchor="mm")
    d.text((W / 2, 200), cfg["sub"], font=F_SUB, fill=MUTED, anchor="mm")
    d.text((W / 2, H - 70), "Daten teils geschätzt – Quellen in der Beschreibung", font=F_FOOT, fill=MUTED, anchor="mm")
    return img


def ffmpeg_bin():
    exe = shutil.which("ffmpeg")
    if not exe:
        sys.exit("ffmpeg nicht gefunden – bitte setup.ps1 ausführen (winget install Gyan.FFmpeg)")
    return exe


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kategorie", default="alle", choices=KATEGORIEN)
    ap.add_argument("--von", default="2011-01")
    ap.add_argument("--bis", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--frames", default=None, help="Kommagetrennte Monate (JJJJ-MM[@t]) nur als PNG exportieren")
    ap.add_argument("--png-dir", default=os.path.join(ROOT, "qa"))
    args = ap.parse_args()

    kat = args.kategorie
    daten = lade_daten(KATEGORIEN[kat]["filter"])
    alle_monate = sorted(daten) if daten else [m2i(args.von)]
    m0 = m2i(args.von)
    m1 = m2i(args.bis) if args.bis else max(alle_monate)
    bg = statischer_hintergrund(kat)

    if args.frames:
        os.makedirs(args.png_dir, exist_ok=True)
        for spec in args.frames.split(","):
            mo, _, tt = spec.partition("@")
            t = float(tt) if tt else 0.0
            im = render_frame(daten, kat, m2i(mo), t, bg).convert("RGB")
            p = os.path.join(args.png_dir, f"{kat}_{mo}{'_' + tt if tt else ''}.png")
            im.save(p)
            print(p)
        return

    out = args.out or os.path.join(ROOT, "videos", f"{kat}.mp4")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    cmd = [ffmpeg_bin(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
           "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = 0
    # Startbild 1 s halten
    first = render_frame(daten, kat, m0, 0.0, bg).convert("RGB").tobytes()
    for _ in range(FPS):
        p.stdin.write(first); n += 1
    for mi in range(m0, m1):
        for f in range(FRAMES_PRO_MONAT):
            t = f / FRAMES_PRO_MONAT
            p.stdin.write(render_frame(daten, kat, mi, t, bg).convert("RGB").tobytes()); n += 1
        if (mi - m0) % 12 == 0:
            print(f"  {kat}: {i2m(mi)} ({n} Frames)", flush=True)
    last = render_frame(daten, kat, m1, 0.0, bg).convert("RGB").tobytes()
    for _ in range(FPS * 3):  # Endbild 3 s halten
        p.stdin.write(last); n += 1
    p.stdin.close()
    if p.wait() != 0:
        sys.exit("ffmpeg-Fehler")
    print(f"fertig: {out} ({n} Frames, {n / FPS:.1f} s)")


if __name__ == "__main__":
    main()
