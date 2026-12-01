# -*- coding: utf-8 -*-
"""Instagram-Karussell 'The Declassified Pyramid' (1080x1350 PNGs) fuer @redacted.files.true.
python pyramide.py [ausgabeordner]"""
import math, os, sys
import cairo

W, H = 1080, 1350
AUS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.expanduser("~"), "Desktop", "Redacted Pyramide")
os.makedirs(AUS, exist_ok=True)

ROT = (0.89, 0.12, 0.16)
BG = (0.055, 0.055, 0.065)
PAPIER = (0.93, 0.90, 0.82)

# Stufen von UNTEN (Stufe 1) nach OBEN (Stufe 5)
STUFEN = [
    dict(name="CONFIRMED & DECLASSIFIED", kurz="CONFIRMED", farbe=(0.80, 0.13, 0.15),
         chips=["MKUltra", "Northwoods", "Gulf of Tonkin", "Sea-Spray", "Crypto AG", "Venona", "COINTELPRO", "Paperclip"],
         fakten=[("MKUltra", "CIA mind-control research. Exposed in Senate hearings, 1977."),
                 ("Operation Northwoods", "1962 false-flag plan by the Joint Chiefs. Declassified 1997."),
                 ("Gulf of Tonkin", "NSA's own history (2005): the 2nd attack never happened."),
                 ("Operation Sea-Spray", "1950: the U.S. Navy sprayed bacteria over San Francisco."),
                 ("Crypto AG", "Swiss cipher firm secretly owned by the CIA and BND."),
                 ("Venona", "Soviet cables cracked by the U.S. Kept secret until 1995."),
                 ("COINTELPRO", "FBI program against American groups. Exposed in 1971."),
                 ("Operation Paperclip", "Over 1,600 German scientists brought to the U.S.")]),
    dict(name="ADMITTED YEARS LATER", kurz="ADMITTED", farbe=(0.87, 0.33, 0.12),
         chips=["Area 51", "Project Iceworm", "Acoustic Kitty", "The Thing", "Popeye", "Stargate"],
         fakten=[("Area 51", "Officially acknowledged in CIA documents released in 2013."),
                 ("Project Iceworm", "A nuclear missile plan hidden under Greenland's ice."),
                 ("Acoustic Kitty", "The CIA really tried to turn a cat into a spy."),
                 ("The Thing", "A wooden seal, gifted by Soviet children, bugged the U.S. ambassador."),
                 ("Operation Popeye", "The U.S. seeded clouds to flood supply trails in Vietnam."),
                 ("Stargate", "A U.S. psychic spy program. Declassified in 1995.")]),
    dict(name="NEAR MISSES", kurz="NEAR MISSES", farbe=(0.92, 0.55, 0.10),
         chips=["Arkhipov 1962", "Petrov 1983", "Able Archer", "Goldsboro", "Palomares"],
         fakten=[("Vasili Arkhipov, 1962", "Refused to approve a nuclear torpedo launch."),
                 ("Stanislav Petrov, 1983", "Judged a missile alert to be false. He was right."),
                 ("Able Archer 83", "A NATO drill that alarmed Moscow."),
                 ("Goldsboro, 1961", "A hydrogen bomb fell on North Carolina. One switch held."),
                 ("Palomares, 1966", "The U.S. lost four hydrogen bombs over Spain.")]),
    dict(name="PARTLY EXPLAINED", kurz="PARTLY EXPLAINED", farbe=(0.93, 0.74, 0.18),
         chips=["Dyatlov Pass", "Tunguska", "Mary Celeste", "Business Plot"],
         fakten=[("Dyatlov Pass, 1959", "Nine hikers fled their tent at night. Questions remain."),
                 ("Tunguska, 1908", "A blast flattened a huge forest and left no crater."),
                 ("Mary Celeste, 1872", "Found adrift, seaworthy, cargo intact. Crew gone."),
                 ("The Business Plot, 1934", "A general testified about a plot against FDR.")]),
    dict(name="STILL UNSOLVED", kurz="UNSOLVED", farbe=(0.96, 0.92, 0.80),
         chips=["D.B. Cooper", "Wow! Signal", "Voynich", "Roanoke"],
         fakten=[("D.B. Cooper, 1971", "Jumped from a jet with $200,000. Never identified."),
                 ("The Wow! Signal, 1977", "72 seconds from space. Never heard again."),
                 ("The Voynich Manuscript", "A 600-year-old book nobody can read."),
                 ("Roanoke, 1590", "115 colonists vanished. One word was carved: CROATOAN."),
                 ("Flannan Isles, 1900", "Three lighthouse keepers vanished without a trace.")]),
]


def schrift(c, gewicht="Segoe UI Black", groesse=40):
    c.select_font_face(gewicht, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(groesse)


def text_mitte(c, txt, x, y, farbe=(1, 1, 1)):
    e = c.text_extents(txt)
    c.move_to(x - e.width / 2 - e.x_bearing, y); c.set_source_rgb(*farbe); c.show_text(txt)


def umbrechen(c, txt, breite):
    zeilen, z = [], ""
    for w in txt.split():
        t = (z + " " + w).strip()
        if c.text_extents(t).width > breite and z:
            zeilen.append(z); z = w
        else:
            z = t
    return zeilen + ([z] if z else [])


def hintergrund(c):
    c.set_source_rgb(*BG); c.paint()
    # feines Raster wie Aktenpapier
    c.set_line_width(1)
    for x in range(0, W, 54):
        c.move_to(x, 0); c.line_to(x, H)
    for y in range(0, H, 54):
        c.move_to(0, y); c.line_to(W, y)
    c.set_source_rgba(1, 1, 1, 0.035); c.stroke()
    g = cairo.RadialGradient(W / 2, H * 0.45, 100, W / 2, H * 0.45, 900)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.55)
    c.set_source(g); c.paint()


def stempel(c, txt, x, y, winkel=-0.12, groesse=34):
    c.save(); c.translate(x, y); c.rotate(winkel)
    schrift(c, "Segoe UI Black", groesse)
    e = c.text_extents(txt)
    c.rectangle(-e.width / 2 - 18, -e.height - 14, e.width + 36, e.height + 28)
    c.set_line_width(5); c.set_source_rgba(*ROT, 0.9); c.stroke()
    c.move_to(-e.width / 2 - e.x_bearing, 0); c.set_source_rgba(*ROT, 0.95); c.show_text(txt)
    c.restore()


def fuss(c, nr, gesamt):
    schrift(c, "Consolas", 24)
    c.set_source_rgba(1, 1, 1, 0.5)
    c.move_to(60, H - 50); c.show_text("@redacted.files.true")
    t = f"{nr}/{gesamt}"
    e = c.text_extents(t); c.move_to(W - 60 - e.width, H - 50); c.show_text(t)


def pyramide(c, y0, y1, hervor=None):
    n = len(STUFEN)
    hoehe = (y1 - y0) / n
    for k in range(n):                       # k=0 oben
        st = STUFEN[n - 1 - k]
        ya, yb = y0 + k * hoehe + 6, y0 + (k + 1) * hoehe - 6
        wa = 170 + (k / n) * 780; wb = 170 + ((k + 1) / n) * 780
        alpha = 1.0 if hervor is None or hervor == n - 1 - k else 0.25
        c.move_to(W / 2 - wa / 2, ya); c.line_to(W / 2 + wa / 2, ya)
        c.line_to(W / 2 + wb / 2, yb); c.line_to(W / 2 - wb / 2, yb); c.close_path()
        g = cairo.LinearGradient(0, ya, 0, yb)
        g.add_color_stop_rgba(0, *[min(1, v * 1.12) for v in st["farbe"]], alpha)
        g.add_color_stop_rgba(1, *[v * 0.85 for v in st["farbe"]], alpha)
        c.set_source(g); c.fill()
        dunkel = sum(st["farbe"]) > 2.2
        tf = (0.1, 0.08, 0.08) if dunkel else (1, 1, 1)
        schrift(c, "Segoe UI Black", 25)
        text_mitte(c, st["kurz"], W / 2, ya + 34, tf)
        schrift(c, "Segoe UI Semibold", 19)
        breite = (wa + wb) / 2 - 70
        zeilen = umbrechen(c, "  ·  ".join(st["chips"]), breite)
        for j, z in enumerate(zeilen[:3]):
            c.set_source_rgba(*tf, 0.85 * alpha)
            e = c.text_extents(z); c.move_to(W / 2 - e.width / 2, ya + 64 + j * 25); c.show_text(z)


def speichern(fl, name):
    p = os.path.join(AUS, name); fl.write_to_png(p); return p


def main():
    gesamt = 2 + len(STUFEN)
    fl = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(fl)
    # 1) Titel + Pyramide
    hintergrund(c)
    schrift(c, "Consolas", 26); c.set_source_rgba(*ROT, 1)
    text_mitte(c, "// CLASSIFIED -> DECLASSIFIED", W / 2, 95, ROT)
    schrift(c, "Segoe UI Black", 76); text_mitte(c, "THE DECLASSIFIED", W / 2, 185)
    schrift(c, "Segoe UI Black", 96); text_mitte(c, "PYRAMID", W / 2, 285, ROT)
    schrift(c, "Segoe UI Semibold", 30)
    text_mitte(c, "Real conspiracies, ranked by how much they admitted", W / 2, 340, (0.85, 0.85, 0.85))
    pyramide(c, 380, 1170)
    schrift(c, "Segoe UI Black", 34)
    text_mitte(c, "Comment  FILES  for the original documents", W / 2, 1240, PAPIER)
    fuss(c, 1, gesamt)
    speichern(fl, "01_pyramide.png")
    # 2-6) Stufen von unten nach oben
    for i, st in enumerate(STUFEN):
        hintergrund(c)
        schrift(c, "Consolas", 26); text_mitte(c, f"// LEVEL {i + 1} OF {len(STUFEN)}", W / 2, 95, ROT)
        schrift(c, "Segoe UI Black", 62)
        for j, z in enumerate(umbrechen(c, st["name"], W - 140)):
            text_mitte(c, z, W / 2, 180 + j * 70, st["farbe"] if sum(st["farbe"]) < 2.2 else PAPIER)
        y = 360
        for titel, fakt in st["fakten"]:
            schrift(c, "Segoe UI Black", 34)
            c.set_source_rgb(*st["farbe"] if sum(st["farbe"]) < 2.2 else PAPIER)
            c.rectangle(70, y - 26, 10, 26); c.fill()
            c.move_to(98, y); c.set_source_rgb(1, 1, 1); c.show_text(titel)
            schrift(c, "Segoe UI Semibold", 29)
            zeilen = umbrechen(c, fakt, W - 200)
            for j, z in enumerate(zeilen):
                c.move_to(98, y + 44 + j * 38); c.set_source_rgba(1, 1, 1, 0.75); c.show_text(z)
            y += 44 + len(zeilen) * 38 + (46 if len(st["fakten"]) <= 6 else 30)
        if i == 0:
            stempel(c, "TRUE", W - 170, 300, 0.12)
        if i == len(STUFEN) - 1:
            stempel(c, "OPEN CASE", W - 230, H - 200, 0.1)
        fuss(c, i + 2, gesamt)
        speichern(fl, f"{i + 2:02d}_level{i + 1}.png")
    # 7) Aufruf
    hintergrund(c)
    stempel(c, "DECLASSIFIED", W / 2, 330, -0.08, 64)
    schrift(c, "Segoe UI Black", 66)
    text_mitte(c, "Want the original", W / 2, 560)
    text_mitte(c, "documents?", W / 2, 640)
    schrift(c, "Segoe UI Semibold", 34)
    text_mitte(c, "Comment the word", W / 2, 760, (0.85, 0.85, 0.85))
    rrect_w = 420
    c.rectangle(W / 2 - rrect_w / 2, 800, rrect_w, 130); c.set_source_rgb(*ROT); c.fill()
    schrift(c, "Segoe UI Black", 86); text_mitte(c, "FILES", W / 2, 897)
    schrift(c, "Segoe UI Semibold", 32)
    text_mitte(c, "and we'll reply with the official sources.", W / 2, 1000, (0.85, 0.85, 0.85))
    text_mitte(c, "Which level should be the next deep-dive?", W / 2, 1080, PAPIER)
    fuss(c, gesamt, gesamt)
    speichern(fl, f"{gesamt:02d}_files.png")
    print("fertig:", AUS)


if __name__ == "__main__":
    main()
