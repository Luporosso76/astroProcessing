"""Verifica in aritmetica razionale delle tabelle dei pesi dei candidati di C-03 (docs/contracts/C-03-debayer.md §4).

Uso: python3 -S tools/check_demosaic_weights.py             controlli, fattori di varianza, impronte SHA-256
     python3 -S tools/check_demosaic_weights.py --tabelle   in più le tabelle effettive per esteso

Le tabelle si ricavano dalle definizioni delle fonti (C-03 §4.2-§4.4). Uscita 0 se ogni controllo passa; altrimenti
sys.exit con la diagnosi. Strumento dell'unità che scrive il contratto: non è l'oracle dei test (D2b).
"""

import hashlib
import sys
from fractions import Fraction as F

PATTERNS = ("RGGB", "BGGR", "GRBG", "GBRG")
OUT = ("R", "G", "B")
SITES = ("R", "Gr", "Gb", "B")
SITE_COLOR = {"R": "R", "Gr": "G", "Gb": "G", "B": "B"}
SITE_POS = {"R": (0, 0), "Gr": (1, 0), "Gb": (0, 1), "B": (1, 1)}  # posizione del tipo di sito su RGGB, offset (0, 0)
IDENT = {(0, 0): F(1)}


def fail(msg):
    sys.exit("CONTROLLO FALLITO: " + msg)


def color(x, y, pat, xo, yo):
    return pat[((y + yo) % 2) * 2 + ((x + xo) % 2)]


def site_type(x, y, pat, xo, yo):
    c = color(x, y, pat, xo, yo)
    if c != "G":
        return c
    return "Gr" if color(x + 1, y, pat, xo, yo) == "R" else "Gb"


def rel_color(st, dx, dy):
    x0, y0 = SITE_POS[st]
    return color(x0 + dx, y0 + dy, "RGGB", 0, 0)


def kern(rows, scale):
    """Matrice centrata (righe = y dall'alto, colonne = x da sinistra) -> {(dx, dy): peso}, senza zeri."""
    n = len(rows)
    if n % 2 != 1 or any(len(row) != n for row in rows):
        fail("kernel non quadrato o di lato pari")
    r = n // 2
    return {(i - r, j - r): F(v) / scale for j, row in enumerate(rows) for i, v in enumerate(row) if v != 0}


# Alleysson, Suesstrunk, Herault 2005, eq. (2): filtri del bilineare sui canali riempiti di zeri.
F_RB = kern([[1, 2, 1], [2, 4, 2], [1, 2, 1]], 4)
F_G = kern([[0, 1, 0], [1, 4, 1], [0, 1, 0]], 4)
# Stessa fonte, eq. (9): luminanza 3x3 (a = 1/16, b = 1/8, c = 1/4).
L3 = kern([[1, 2, 1], [2, 4, 2], [1, 2, 1]], 16)
# Stessa fonte, Fig. 4-b: luminanza 11x11, /128.
L11 = kern([
    [0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0],
    [0, 0, 0, -1, 0, -2, 0, -1, 0, 0, 0],
    [0, 0, 1, 1, 2, 1, 2, 1, 1, 0, 0],
    [0, -1, 1, -5, 3, -9, 3, -5, 1, -1, 0],
    [1, 0, 2, 3, 1, 7, 1, 3, 2, 0, 1],
    [0, -2, 1, -9, 7, 104, 7, -9, 1, -2, 0],
    [1, 0, 2, 3, 1, 7, 1, 3, 2, 0, 1],
    [0, -1, 1, -5, 3, -9, 3, -5, 1, -1, 0],
    [0, 0, 1, 1, 2, 1, 2, 1, 1, 0, 0],
    [0, 0, 0, -1, 0, -2, 0, -1, 0, 0, 0],
    [0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0],
], 128)


def eff_bilinear(x, y, pat, xo, yo, c):
    """C-03 §4.2: convoluzione del canale c riempito di zeri con F_G o F_RB."""
    k = F_G if c == "G" else F_RB
    return {d: v for d, v in k.items() if color(x + d[0], y + d[1], pat, xo, yo) == c}


def eff_freqsel(x, y, pat, xo, yo, c, lum):
    """C-03 §4.4, passi 1-5: y_c = Phi + K_c * (m_c (x - Phi)), Phi = L * x."""
    kc = F_G if c == "G" else F_RB
    w = dict(lum)
    for (qx, qy), kv in kc.items():
        if color(x + qx, y + qy, pat, xo, yo) != c:
            continue
        w[(qx, qy)] = w.get((qx, qy), F(0)) + kv
        for (lx, ly), lv in lum.items():
            s = (qx + lx, qy + ly)
            w[s] = w.get(s, F(0)) - kv * lv
    return {s: v for s, v in w.items() if v != 0}


def table_from_definition(fn):
    """Tabella per tipo di sito su RGGB (0, 0), confrontata con 4 pattern x 4 offset su una griglia 4x4."""
    base = {}
    for y in range(2):
        for x in range(2):
            base[site_type(x, y, "RGGB", 0, 0)] = {c: fn(x, y, "RGGB", 0, 0, c) for c in OUT}
    for pat in PATTERNS:
        for xo in (0, 1):
            for yo in (0, 1):
                for y in range(4):
                    for x in range(4):
                        st = site_type(x, y, pat, xo, yo)
                        for c in OUT:
                            if fn(x, y, pat, xo, yo, c) != base[st][c]:
                                fail("tabella non invariante per traslazione: %s offset (%d,%d) pixel (%d,%d) canale %s"
                                     % (pat, xo, yo, x, y, c))
    return base


def check_luminance(lum, name):
    """Condizioni di eq. (9) di Alleysson et al.: pesi totali di R, G, B uguali a 1/4, 1/2, 1/4 in ogni sito."""
    for st in SITES:
        acc = {"R": F(0), "G": F(0), "B": F(0)}
        for (dx, dy), v in lum.items():
            acc[rel_color(st, dx, dy)] += v
        if acc != {"R": F(1, 4), "G": F(1, 2), "B": F(1, 4)}:
            fail("%s, sito %s: pesi R %s, G %s, B %s (attesi 1/4, 1/2, 1/4)" % (name, st, acc["R"], acc["G"], acc["B"]))
    return "%s: pesi di R, G, B = 1/4, 1/2, 1/4 in ogni sito (condizioni di eq. (9))" % name


def swap_rb(c):
    return {"R": "B", "B": "R", "G": "G"}[c]


def check_method(name, tab):
    radius = 0
    for st in SITES:
        for c in OUT:
            w = tab[st][c]
            for (dx, dy), v in w.items():
                radius = max(radius, abs(dx), abs(dy))
                if v.denominator & (v.denominator - 1) != 0 or abs(v.numerator) >= 2 ** 53:
                    fail("%s: peso %s non rappresentabile esattamente in f64" % (name, v))
                if w.get((-dx, dy), 0) != v or w.get((dx, -dy), 0) != v:
                    fail("%s %s->%s: non simmetrico per specchio in (%d,%d)" % (name, st, c, dx, dy))
                if st in ("R", "B") and w.get((dy, dx), 0) != v:
                    fail("%s %s->%s: non simmetrico per trasposizione" % (name, st, c))
            for k in OUT:
                sel = {d: v for d, v in w.items() if rel_color(st, *d) == k}
                if sum(sel.values(), F(0)) != (1 if k == c else 0):
                    fail("%s %s->%s: somma sui siti %s diversa da [k = c]: campo costante colorato non riprodotto"
                         % (name, st, c, k))
                if sum((v * d[0] for d, v in sel.items()), F(0)) != 0 or sum((v * d[1] for d, v in sel.items()), F(0)) != 0:
                    fail("%s %s->%s: momento del primo ordine non nullo sui siti %s: rampa non riprodotta" % (name, st, c, k))
    for c in OUT:
        if {(dy, dx): v for (dx, dy), v in tab["Gr"][c].items()} != tab["Gb"][c]:
            fail("%s: Gr->%s non è la trasposta di Gb->%s" % (name, c, c))
        if tab["R"][c] != tab["B"][swap_rb(c)] or tab["Gr"][c] != tab["Gb"][swap_rb(c)]:
            fail("%s: simmetria dello scambio R<->B violata per il canale %s" % (name, c))
    if not all(tab[st][SITE_COLOR[st]] == IDENT for st in SITES):
        fail("%s: il campione misurato non ha peso 1 da solo (measured_preserved)" % name)
    wmin = min(abs(v) for s in SITES for c in OUT for v in tab[s][c].values())
    lines = ["raggio r = %d; termini massimi per campione = %d; peso minimo in modulo = %s"
             % (radius, max(len(tab[s][c]) for s in SITES for c in OUT), wmin)]
    for st in SITES:
        s2 = [sum((v * v for v in tab[st][c].values()), F(0)) for c in OUT]
        cov = [sum((tab[st][a][d] * tab[st][b][d] for d in tab[st][a] if d in tab[st][b]), F(0))
               for a, b in (("R", "G"), ("R", "B"), ("G", "B"))]
        l1 = [sum((abs(v) for v in tab[st][c].values()), F(0)) for c in OUT]
        lines.append("sito %s: Sigma w^2 (R,G,B) %s, %s, %s; Sigma w_c w_e (RG,RB,GB) %s, %s, %s; Sigma |w| (R,G,B) %s, %s, %s"
                     % (st, *s2, *cov, *l1))
    return lines


def canonical(tab):
    """Righe 'sito canale dx dy num/den', sito R, Gr, Gb, B; canale R, G, B; dy poi dx crescenti; terminatore \\n."""
    out = []
    for st in SITES:
        for c in OUT:
            for (dx, dy), v in sorted(tab[st][c].items(), key=lambda kv: (kv[0][1], kv[0][0])):
                out.append("%s %s %d %d %d/%d" % (st, c, dx, dy, v.numerator, v.denominator))
    return "\n".join(out) + "\n"


def arctan_inv(n, terms):
    s = sum((F((-1) ** k, (2 * k + 1) * n ** (2 * k + 1)) for k in range(terms)), F(0))
    return s, F(1, (2 * terms + 1) * n ** (2 * terms + 1))


def gibbs_interval():
    """R_os = Si(pi)/pi - 1/2 (C-03 §9.3), con pi da Machin e Si dalla serie alternata, estremi razionali."""
    a, ra = arctan_inv(5, 30)
    b, rb = arctan_inv(239, 30)
    lo_pi, hi_pi = 16 * a - 4 * b - (16 * ra + 4 * rb), 16 * a - 4 * b + (16 * ra + 4 * rb)

    def si(x, terms=30):
        s, fact = F(0), 1
        for n in range(terms):
            if n > 0:
                fact *= (2 * n) * (2 * n + 1)
            s += F((-1) ** n) * x ** (2 * n + 1) / ((2 * n + 1) * fact)
        rest = x ** (2 * terms + 1) / ((2 * terms + 1) * fact * (2 * terms) * (2 * terms + 1))
        return s - rest, s + rest

    si_lo, _ = si(lo_pi)  # Si è crescente su [0, pi]
    _, si_hi = si(hi_pi)
    lo, hi = si_lo / hi_pi - F(1, 2), si_hi / lo_pi - F(1, 2)
    if not 0 < lo < hi:
        fail("intervallo di R_os non valido")
    return lo, hi


def main():
    show = "--tabelle" in sys.argv[1:]
    unknown = [a for a in sys.argv[1:] if a != "--tabelle"]
    if unknown:
        sys.exit("uso: python3 -S tools/check_demosaic_weights.py [--tabelle]")
    print("# Tabelle dei pesi di C-03 (aritmetica razionale)")
    print(check_luminance(L3, "luminanza eq. (9)"))
    print(check_luminance(L11, "luminanza Fig. 4-b"))
    # Valori scritti a mano dalle fonti: eq. (1) di Alleysson et al. (R a G in riga R, R a B) ed eq. (1) di
    # Malvar et al. 2004 (G a R e G a B: media dei quattro verdi in croce), su RGGB con offset (0, 0).
    cross = {(0, -1): F(1, 4), (-1, 0): F(1, 4), (1, 0): F(1, 4), (0, 1): F(1, 4)}
    expected = (
        ((1, 0), "R", {(-1, 0): F(1, 2), (1, 0): F(1, 2)}, "R a G in riga R, eq. (1) di Alleysson et al."),
        ((1, 1), "R", {(-1, -1): F(1, 4), (1, -1): F(1, 4), (-1, 1): F(1, 4), (1, 1): F(1, 4)},
         "R a B, eq. (1) di Alleysson et al."),
        ((0, 0), "G", cross, "G a R, eq. (1) di Malvar et al."),
        ((1, 1), "G", cross, "G a B, eq. (1) di Malvar et al."),
    )
    for (x, y), c, w, what in expected:
        if eff_bilinear(x, y, "RGGB", 0, 0, c) != w:
            fail("bilineare: eq. (2) sui canali riempiti di zeri non ridà %s" % what)
    print("bilineare: eq. (2) sui canali riempiti di zeri ridà eq. (1) di Alleysson et al. (R a G, R a B) e"
          " eq. (1) di Malvar et al. (G a R, G a B)")
    methods = (
        ("K-BIL", table_from_definition(eff_bilinear)),
        ("K-FS3", table_from_definition(lambda x, y, p, xo, yo, c: eff_freqsel(x, y, p, xo, yo, c, L3))),
        ("K-FS11", table_from_definition(lambda x, y, p, xo, yo, c: eff_freqsel(x, y, p, xo, yo, c, L11))),
    )
    for name, tab in methods:
        print("\n## %s" % name)
        lines = check_method(name, tab)
        print("somma 1, campo costante colorato e rampe per canale riprodotti, simmetrie, measured_preserved, pesi esatti in f64,"
              " invarianza su 4 pattern x 4 offset: ok")
        for line in lines:
            print(line)
        print("SHA-256 della tabella canonica: %s" % hashlib.sha256(canonical(tab).encode("ascii")).hexdigest())
        if show:
            for st in SITES:
                for c in OUT:
                    items = sorted(tab[st][c].items(), key=lambda kv: (kv[0][1], kv[0][0]))
                    print("%s -> %s: %s" % (st, c, "; ".join("(%d,%d) %s" % (d[0], d[1], v) for d, v in items)))
    lo, hi = gibbs_interval()
    print("\nR_os = Si(pi)/pi - 1/2 in [%.15f, %.15f], ampiezza %.1e" % (float(lo), float(hi), float(hi - lo)))
    scale = 10 ** 15
    thr = F((lo.numerator * scale) // lo.denominator, scale)  # per difetto: thr <= lo <= R_os
    if not thr <= lo:
        fail("soglia per difetto non valida")
    print("soglia di O (C-03 §9.3): estremo inferiore razionale troncato a 15 decimali = %d/%d = 0.%015d"
          % (thr.numerator, thr.denominator, thr.numerator * (scale // thr.denominator)))
    print("ESITO: tutti i controlli superati")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        sys.exit("check_demosaic_weights: errore inatteso: %r" % (e,))
