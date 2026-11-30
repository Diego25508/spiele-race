"""Bar Chart Race Renderer (Pillow + ffmpeg).

Aufruf:
    python scripts/render.py --kategorie alle   [--von 2011-01 --bis 2026-11] [--out videos/alle.mp4]
    python scripts/render.py --kategorie pc --von 2011-01 --bis 2011-12 --out test.mp4
    python scripts/render.py --kategorie alle --frames 2014-03,2020-11@0.5 --png-dir qa/   (nur Einzelbilder)
"""
import argparse, csv, math, os, re, shutil, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(__file__))
from spiele_config import SPIELE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
SEK_PRO_MONAT = 0.6
FRAMES_PRO_MONAT = round(FPS * SEK_PRO_MONAT)  # 18
TOP_N = 10
START_JAHR, END_JAHR = 2011, 2026

MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August",
          "September", "Oktober", "November", "Dezember"]

KATEGORIEN = {
    "alle":    dict(filter=None,      titel="Die meistgespielten Spiele", sub="ALLE PLATTFORMEN"),
    "pc":      dict(filter="PC",      titel="Die meistgespielten PC-Spiele", sub="PC"),
    "konsole": dict(filter="Konsole", titel="Die meistgespielten Konsolen-Spiele", sub="KONSOLE · GESAMTSPIELERZAHL"),
    "mobile":  dict(filter="Mobile",  titel="Die meistgespielten Mobile-Spiele", sub="SMARTPHONE & TABLET"),
}

# ---------- Design ----------
BG_TOP = (10, 12, 26)
BG_BOT = (20, 16, 40)
FG = (245, 246, 250)
MUTED = (150, 156, 180)
FAINT = (95, 100, 130)
GRID = (255, 255, 255, 34)
ACCENT = (255, 196, 0)

RANK_X = 58            # Mitte der Platzziffern
CHART_X0 = 100         # Balkenanfang
CHART_TOP = 372
ROW_H = 106
BAR_H = 80
RADIUS = 16
LOGO = 76
GAP = 12
NUM_W = 268            # Platz für "380.000.000"
BAR_MAX = W - CHART_X0 - GAP - LOGO - GAP - NUM_W - 24
CHART_BOTTOM = CHART_TOP + ROW_H * TOP_N


def font(name, size):
    return ImageFont.truetype(os.path.join(ROOT, "fonts", name), size)


F_TITLE = font("Inter-ExtraBold.otf", 58)
F_SUB = font("Inter-Bold.otf", 26)
F_SINCE = font("Inter-SemiBold.otf", 26)
F_MONTH = font("Inter-Bold.otf", 64)
F_YEAR = font("Inter-ExtraBold.otf", 190)
F_NAME = font("Inter-Bold.otf", 34)
F_NAME_S = font("Inter-SemiBold.otf", 26)
F_NUM = font("Inter-Bold.otf", 38)
F_RANK = font("Inter-Bold.otf", 30)
F_TICK = font("Inter-SemiBold.otf", 20)
F_FOOT = font("Inter-Regular.otf", 26)
F_TOTAL_L = font("Inter-SemiBold.otf", 24)
F_TOTAL = font("Inter-Bold.otf", 40)
F_TL = font("Inter-SemiBold.otf", 22)
F_EMPTY = font("Inter-SemiBold.otf", 34)


def m2i(m):
    y, mo = map(int, m.split("-"))
    return y * 12 + mo - 1


def i2m(i):
    return f"{i // 12:04d}-{i % 12 + 1:02d}"


def fmt_zahl(v):
    """Ausgeschriebene Zahl mit deutschem Tausenderpunkt, z. B. 380.000.000."""
    return f"{int(round(v)):,}".replace(",", ".")


def fmt_achse(v):
    return fmt_zahl(v)


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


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


# ---------- vorberechnete Grafik-Bausteine (antialiased) ----------
SS = 4


def aa_rounded_mask(w, h, r):
    m = Image.new("L", (w * SS, h * SS), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * SS - 1, h * SS - 1], radius=r * SS, fill=255)
    return m.resize((w, h), Image.LANCZOS)


# Abrundungs-Ecken als Masken: wird für jede Balkenbreite zusammengesetzt
_CAP = aa_rounded_mask(2 * RADIUS + 2, BAR_H, RADIUS)
_CAP_L = _CAP.crop((0, 0, RADIUS + 1, BAR_H))
_CAP_R = _CAP.crop((RADIUS + 1, 0, 2 * RADIUS + 2, BAR_H))


def bar_mask(w):
    w = max(w, 2 * RADIUS + 2)
    m = Image.new("L", (w, BAR_H), 255)
    m.paste(_CAP_L, (0, 0))
    m.paste(_CAP_R, (w - _CAP_R.width, 0))
    return m


_grad_cache = {}


def bar_gradient(spiel):
    """Balkenfläche in voller Länge: Verlauf dunkel->Spielfarbe + Glanzkante oben."""
    if spiel in _grad_cache:
        return _grad_cache[spiel]
    c = hex2rgb(SPIELE[spiel]["farbe"])
    dunkel = mix(c, (0, 0, 0), 0.38)
    hell = mix(c, (255, 255, 255), 0.12)
    g = Image.new("RGB", (BAR_MAX + 40, BAR_H))
    d = ImageDraw.Draw(g)
    for x in range(g.width):
        d.line([(x, 0), (x, BAR_H)], fill=mix(dunkel, hell, min(1, x / (BAR_MAX * 0.9))))
    # vertikale Schattierung: oben Glanz, unten etwas dunkler
    shade = Image.new("L", (1, BAR_H))
    for y in range(BAR_H):
        t = y / (BAR_H - 1)
        shade.putpixel((0, y), int(255 * (0.18 * max(0, 1 - t * 2.4))))
    shade = shade.resize(g.size)
    g = Image.composite(Image.new("RGB", g.size, (255, 255, 255)), g, shade)
    low = Image.new("L", (1, BAR_H))
    for y in range(BAR_H):
        t = y / (BAR_H - 1)
        low.putpixel((0, y), int(255 * 0.22 * max(0, (t - 0.55) / 0.45)))
    g = Image.composite(Image.new("RGB", g.size, (0, 0, 0)), g, low.resize(g.size))
    _grad_cache[spiel] = g
    return g


_logo_cache = {}


def badge(spiel):
    """Rundes Logo-Badge (LOGO x LOGO, RGBA) mit Ring in Spielfarbe. Fallback: Initialen."""
    if spiel in _logo_cache:
        return _logo_cache[spiel]
    farbe = hex2rgb(SPIELE[spiel]["farbe"])
    S = LOGO * SS
    b = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(b)
    ring = 5 * SS
    pfad = os.path.join(ROOT, "logos", slug(spiel) + ".png")
    if os.path.exists(pfad):
        logo = Image.open(pfad).convert("RGBA")
        small = logo.resize((64, 64))
        px = [small.getpixel((x, y)) for x in range(64) for y in range(64)]
        px = [p for p in px if p[3] > 128]
        lum = sum(0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2] for p in px) / max(1, len(px))
        bgc = (24, 26, 44, 255) if lum > 170 else (255, 255, 255, 255)
        d.ellipse([0, 0, S - 1, S - 1], fill=farbe + (255,))
        d.ellipse([ring, ring, S - 1 - ring, S - 1 - ring], fill=bgc)
        inner = S - 2 * ring
        # Logo in den Kreis einpassen (Innenquadrat des Kreises mit etwas Luft)
        box = int(inner * 0.70)
        lw, lh = logo.size
        sc = min(box / lw, box / lh)
        logo = logo.resize((max(1, int(lw * sc)), max(1, int(lh * sc))), Image.LANCZOS)
        b.alpha_composite(logo, ((S - logo.width) // 2, (S - logo.height) // 2))
    else:
        d.ellipse([0, 0, S - 1, S - 1], fill=(255, 255, 255, 255))
        d.ellipse([ring, ring, S - 1 - ring, S - 1 - ring], fill=farbe + (255,))
        woerter = [w for w in re.split(r"[\s\-]+", spiel) if w and (w[0].isupper() or w[0].isdigit())]
        init = "".join(w[0] for w in woerter)[:2] if len(woerter) > 1 else spiel[:2].upper()
        tc = (255, 255, 255, 255) if sum(farbe) < 560 else (20, 20, 30, 255)
        d.text((S / 2, S / 2 + SS), init, font=font("Inter-ExtraBold.otf", 30 * SS), fill=tc, anchor="mm")
    b = b.resize((LOGO, LOGO), Image.LANCZOS)
    # weicher Schatten
    sh = Image.new("RGBA", (LOGO + 16, LOGO + 16), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([8, 11, LOGO + 8, LOGO + 11], fill=(0, 0, 0, 120))
    sh = sh.filter(ImageFilter.GaussianBlur(4))
    sh.alpha_composite(b, (8, 8))
    _logo_cache[spiel] = sh
    return sh


def hat_logo(spiel):
    return os.path.exists(os.path.join(ROOT, "logos", slug(spiel) + ".png"))


# ---------- Skala ----------
def nice_step(maxv):
    raw = maxv / 3.2
    mag = 10 ** math.floor(math.log10(raw))
    for m in (1, 2, 2.5, 5, 10):
        if raw <= m * mag:
            return m * mag
    return 10 * mag


def ranking(werte):
    top = sorted(werte.items(), key=lambda kv: -kv[1])
    return {k: i for i, (k, _) in enumerate(top)}


def shadow_text(img, xy, txt, f, fill, anchor="la", blur=6, alpha=150):
    """Text mit weichem Schlagschatten."""
    l = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(l).text((xy[0], xy[1] + 4), txt, font=f, fill=(0, 0, 0, alpha), anchor=anchor)
    bbox = l.getbbox()
    if bbox:
        x0, y0, x1, y1 = bbox[0] - 12, bbox[1] - 12, bbox[2] + 12, bbox[3] + 12
        crop = l.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(blur))
        img.alpha_composite(crop, (max(0, x0), max(0, y0)))
    ImageDraw.Draw(img).text(xy, txt, font=f, fill=fill, anchor=anchor)


def lesbare_textfarbe(rgb):
    r, g, b = rgb
    return (20, 20, 28) if 0.299 * r + 0.587 * g + 0.114 * b > 190 else (255, 255, 255)


def statischer_hintergrund(kat, teil=None):
    img = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        d.line([(0, y), (W, y)], fill=mix(BG_TOP, BG_BOT, y / H) + (255,))
    # zwei weiche Farbflecken für Tiefe
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-300, -250, 700, 550], fill=(70, 60, 200, 60))
    gd.ellipse([500, 1250, 1500, 2150], fill=(200, 60, 140, 45))
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    img.alpha_composite(glow)

    cfg = KATEGORIEN[kat]
    # Kopfzeile: Kategorie-Pille, Titel, Zeitraum
    d = ImageDraw.Draw(img)
    pill_t = cfg["sub"] + (f" · TEIL {teil}" if teil else "")
    tw = d.textlength(pill_t, font=F_SUB)
    px0, py0 = (W - tw) / 2 - 22, 64
    d.rounded_rectangle([px0, py0, px0 + tw + 44, py0 + 44], radius=22, fill=ACCENT + (255,))
    d.text((W / 2, py0 + 22), pill_t, font=F_SUB, fill=(20, 16, 10), anchor="mm")
    f = F_TITLE
    while d.textlength(cfg["titel"], font=f) > W - 80:
        f = font("Inter-ExtraBold.otf", f.size - 2)
    shadow_text(img, (W / 2, 168), cfg["titel"], f, FG + (255,), anchor="mm")
    d = ImageDraw.Draw(img)
    d.text((W / 2, 226), f"seit {START_JAHR} · monatlich aktive Spieler", font=F_SINCE, fill=MUTED, anchor="mm")


    # Fußzeile
    d.text((W / 2, H - 52), "Daten teils geschätzt – Quellen in der Beschreibung", font=F_FOOT, fill=FAINT, anchor="mm")
    return img


TL_X0, TL_X1, TL_Y = 90, W - 90, 1778


def zeitleiste(d, pos):
    """Fortschrittsbalken 2011–2026 mit Jahresmarken (zeichnet auf ein Overlay)."""
    d.rounded_rectangle([TL_X0, TL_Y - 4, TL_X1, TL_Y + 4], radius=4, fill=(255, 255, 255, 40))
    gesamt = (END_JAHR - START_JAHR) * 12 + 10
    frac = max(0.0, min(1.0, pos / gesamt))
    xe = TL_X0 + (TL_X1 - TL_X0) * frac
    d.rounded_rectangle([TL_X0, TL_Y - 4, max(TL_X0 + 8, xe), TL_Y + 4], radius=4, fill=ACCENT + (255,))
    for jahr in (2011, 2014, 2017, 2020, 2023, 2026):
        x = TL_X0 + (TL_X1 - TL_X0) * ((jahr - START_JAHR) * 12) / gesamt
        aktiv = x <= xe + 1
        d.text((x, TL_Y + 30), str(jahr), font=F_TL, fill=(FG if aktiv else FAINT), anchor="mm")
    d.ellipse([xe - 11, TL_Y - 11, xe + 11, TL_Y + 11], fill=ACCENT + (255,))
    d.ellipse([xe - 5, TL_Y - 5, xe + 5, TL_Y + 5], fill=(255, 255, 255, 255))


def render_frame(daten, kat, mi, t, statisch_bg):
    a = daten.get(mi, {})
    b = daten.get(mi + 1, {})
    te = ease(t)
    spiele = set(a) | set(b)
    rank_a, rank_b = ranking(a), ranking(b)
    # Neu auftauchende/verschwindende Spiele behalten ihren belegten Wert (kein Wachsen aus 0)
    werte = {s: a.get(s, b.get(s, 0)) + (b.get(s, a.get(s, 0)) - a.get(s, b.get(s, 0))) * te for s in spiele}

    max_a = max(a.values()) if a else 1
    max_b = max(b.values()) if b else max_a
    maxv = max(1.0, max_a + (max_b - max_a) * te)
    maxv = max(maxv, max(werte.values()) if werte else 1)

    img = statisch_bg.copy()
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    # Gitter (halbtransparent über Overlay)
    step = nice_step(maxv)
    k = 1
    while k * step <= maxv * 1.001:
        x = CHART_X0 + BAR_MAX * (k * step) / maxv
        for yy in range(CHART_TOP - 8, CHART_BOTTOM, 14):  # gestrichelt
            od.line([(x, yy), (x, yy + 6)], fill=GRID, width=2)
        od.text((x, CHART_TOP - 16), fmt_achse(k * step), font=F_TICK, fill=MUTED, anchor="ms")
        k += 1
    zeitleiste(od, mi - m2i(f"{START_JAHR}-01") + te)
    # Platzziffern nur für belegte Plätze (weich ein-/ausgeblendet)
    n_a, n_b = min(len(a), TOP_N), min(len(b), TOP_N)
    for i in range(max(n_a, n_b)):
        sichtbar = (i < n_a) * (1 - te) + (i < n_b) * te
        y = CHART_TOP + i * ROW_H + ROW_H / 2
        od.text((RANK_X, y), str(i + 1), font=F_RANK, fill=FAINT + (int(255 * sichtbar),), anchor="mm")
    img.alpha_composite(ov)
    d = ImageDraw.Draw(img)

    # Datum groß unten rechts + Top-10-Summe
    anzeige = mi + 1 if t >= 0.5 and (mi + 1) in daten else mi
    shadow_text(img, (W - 56, 1505), MONATE[anzeige % 12], F_MONTH, FG + (235,), anchor="rs")
    shadow_text(img, (W - 50, 1690), str(anzeige // 12), F_YEAR, FG + (255,), anchor="rs", blur=10)
    d = ImageDraw.Draw(img, "RGBA")
    summe = sum(sorted(werte.values(), reverse=True)[:TOP_N])
    if summe > 0:
        d.text((CHART_X0, 1560), "TOP 10 ZUSAMMEN", font=F_TOTAL_L, fill=MUTED, anchor="ls")
        d.text((CHART_X0, 1612), fmt_zahl(round(summe, -3)), font=F_TOTAL, fill=ACCENT + (255,), anchor="ls")
        d.text((CHART_X0, 1650), "Spieler im Monat", font=F_TOTAL_L, fill=MUTED, anchor="ls")

    if not spiele:
        d.text((W / 2, CHART_TOP + 380), "Für diesen Monat liegen", font=F_EMPTY, fill=MUTED, anchor="mm")
        d.text((W / 2, CHART_TOP + 430), "keine belegten Daten vor", font=F_EMPTY, fill=MUTED, anchor="mm")
        return img

    zeilen = []
    for s in spiele:
        # Spiele ohne Daten im Nachbarmonat werden an ihrem Zielplatz ein- bzw. ausgeblendet
        ra = rank_a.get(s, rank_b.get(s))
        rb = rank_b.get(s, ra)
        if min(ra, rb) >= TOP_N:
            continue
        ra, rb = min(ra, TOP_N + 0.5), min(rb, TOP_N + 0.5)
        zeilen.append((ra + (rb - ra) * te, s))
    zeilen.sort(reverse=True)  # unten zuerst, obere Balken liegen beim Überholen vorne

    for pos, s in zeilen:
        v = werte[s]
        y = int(round(CHART_TOP + pos * ROW_H + (ROW_H - BAR_H) / 2))
        alpha = 1.0
        if pos > TOP_N - 1:
            alpha = max(0.0, min(1.0, (TOP_N + 0.5 - pos) / 1.5))
        if s not in a or s not in b:
            f = (te - 0.55) / 0.45 if s not in a else 1 - te / 0.45  # erst einblenden, wenn Platz frei ist
            alpha = min(alpha, max(0.0, min(1.0, f)))
        if alpha <= 0.01:
            continue
        farbe = hex2rgb(SPIELE[s]["farbe"])
        bw = int(max(2 * RADIUS + 2, BAR_MAX * v / maxv))
        x1 = CHART_X0 + bw

        layer = Image.new("RGBA", (W, ROW_H + 40), (0, 0, 0, 0))
        oy = y - 20  # Layer-Ursprung (Platz für Schatten)
        ly = 20
        mask = bar_mask(bw)
        # Schatten
        sh = Image.new("RGBA", (bw, BAR_H), (0, 0, 0, 110))
        layer.paste(sh, (CHART_X0 + 3, ly + 6), mask)
        layer = layer.filter(ImageFilter.GaussianBlur(5))
        # Balken
        layer.paste(bar_gradient(s).crop((0, 0, bw, BAR_H)), (CHART_X0, ly), mask)
        ld = ImageDraw.Draw(layer)

        # Name im Balken
        tc = lesbare_textfarbe(farbe)
        name_f = F_NAME
        tw = ld.textlength(s, font=name_f)
        if tw + 40 > bw:
            name_f = F_NAME_S
            tw = ld.textlength(s, font=name_f)
        name_innen = tw + 40 <= bw
        if name_innen:
            if tc == (255, 255, 255):
                ld.text((CHART_X0 + 21, ly + BAR_H / 2 + 2), s, font=name_f, fill=(0, 0, 0, 90), anchor="lm")
            ld.text((CHART_X0 + 20, ly + BAR_H / 2), s, font=name_f, fill=tc + (255,), anchor="lm")

        # Logo am Balkenende (leicht überlappend)
        lg = badge(s)
        logo_x = x1 + GAP - 8
        layer.alpha_composite(lg, (logo_x - 8, ly + (BAR_H - LOGO) // 2 - 8))
        num_x = logo_x + LOGO + GAP

        # Zahl rechts daneben (+ Name, falls Balken zu kurz)
        if name_innen:
            ld.text((num_x, ly + BAR_H / 2), fmt_zahl(round(v, -3)), font=F_NUM, fill=FG + (255,), anchor="lm")
        else:
            ld.text((num_x, ly + BAR_H / 2 + 2), fmt_zahl(round(v, -3)), font=F_NUM, fill=FG + (255,), anchor="ls")
            hl = mix(farbe, (255, 255, 255), 0.35)
            ld.text((num_x, ly + BAR_H / 2 + 8), s, font=F_NAME_S, fill=hl + (255,), anchor="lt")

        if alpha < 1.0:
            al = layer.getchannel("A").point(lambda p: int(p * alpha))
            layer.putalpha(al)
        img.alpha_composite(layer, (0, oy))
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
    ap.add_argument("--teil", default=None, help='z. B. "1/3" – erscheint in der Kategorie-Pille')
    args = ap.parse_args()

    kat = args.kategorie
    daten = lade_daten(KATEGORIEN[kat]["filter"])
    alle_monate = sorted(daten) if daten else [m2i(args.von)]
    m0 = m2i(args.von)
    m1 = m2i(args.bis) if args.bis else max(alle_monate)
    bg = statischer_hintergrund(kat, args.teil)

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
    first = render_frame(daten, kat, m0, 0.0, bg).convert("RGB").tobytes()
    for _ in range(FPS):  # Startbild 1 s halten
        p.stdin.write(first); n += 1
    for mi in range(m0, m1):
        for f in range(FRAMES_PRO_MONAT):
            p.stdin.write(render_frame(daten, kat, mi, f / FRAMES_PRO_MONAT, bg).convert("RGB").tobytes()); n += 1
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
