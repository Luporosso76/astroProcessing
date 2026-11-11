"""Conti di ADR-10, parte WCS: soglie del controllo strutturale e bound dell'errore in mas, controllati nel loro posto.

Uso: python3 -S tools/adr10_wcs_conti.py            controlla ogni numero scritto nel contratto e stampa i conti
     python3 -S tools/adr10_wcs_conti.py --print    stampa i conti senza confronto
Uscita 0 se ogni valore del contratto coincide con il calcolato nella cella o nella riga che lo dichiara; altrimenti la
diagnosi su stderr e uscita non nulla.

Modello d'errore (ADR-10 §w.6): aritmetica IEEE binary64 con arrotondamento al più vicino, u = 2^-53, nessuna
contrazione in FMA; seno, coseno, atan2 e hypot della libm con errore entro U_LIBM ulp (tetto dichiarato, confermato da
T-M3G-WCS-01); cr_sin e cr_cos di CORE-MATH correttamente arrotondate (0,5 ulp) nella sola conversione CROTA -> CD;
sqrt correttamente arrotondata. Ogni termine è un bound del primo ordine; i termini di ordine superiore sono coperti dal
fattore (1 + 2^-20): ciascuno è c·t_i·t_j con t_i, t_j termini del primo ordine, quindi la loro somma è al più c·S² con S
la somma del primo ordine; basta c <= c_lim = 2^-20 / S, calcolato qui sul massimo delle S di tutti i totali (il valore
3 del contratto è una stima, ADR-10 §w.6), e lo script fallisce se c_lim scende sotto 16.
Le tolleranze dei test si calcolano per caso con le stesse funzioni (forward, inverse, metric, oracle_ld) valutate sui
parametri del caso (scala, condizione, coordinate, trasformazione); la tabella delle classi di §w.11 le ricalcola qui.
I valori in mas si arrotondano per eccesso alla terza cifra significativa: il valore scritto non è mai minore del bound.
"""

import math
import os
import re
import sys
from fractions import Fraction

sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADR10 = "docs/contracts/ADR-10-colore-wcs.md"

U = 2.0**-53            # unità di arrotondamento binary64
U_LD = 2.0**-64         # unità di arrotondamento del long double x87 (oracolo dei test)
U_LIBM = 4              # tetto dichiarato, in ulp, per sin, cos, atan2, hypot (binary64 e long double)
Q_MAX = 1024            # soglia del controllo strutturale su fl(||CD||_F^2) / fl(|det CD|)
S_MAX = 3282            # soglia del controllo strutturale su fl(||CD||_F^2), in deg^2 per pixel^2
X_MAX = 2**20           # dominio dei pixel base 0 delle conversioni, per componente
A_MAX = 2**21           # dominio della diagnostica: |A_j1 p1| + |A_j2 p2| + |t_j| per componente
N_GRID = 17             # punti per asse della griglia dello scarto diagnostico
W_MULT = 16             # tetto dichiarato: errore di WCSLIB 8.10 entro W_MULT volte il bound del prodotto sul caso
D_MIN = 2.0**-1000      # soglia inferiore di fl(|det CD|), deg^2 per pixel^2: niente sottoflusso in det_K
U_CR = 0.5              # cr_sin, cr_cos di CORE-MATH: correttamente arrotondate
RAD_TO_MAS = 180.0 / math.pi * 3600.0 * 1000.0
FIRST_ORDER_CAP = 2.0**-24
HIGHER_ORDER = 1.0 + 2.0**-20


def gamma(n, u=U):
    return n * u / (1.0 - n * u)


def e_trig(u, ulps):
    # sincosd: riduzione esatta in [-45, 45] gradi, argomento r*fl(pi/180) con errore relativo <= 2u + u^2,
    # derivata <= 1 su |r| <= pi/4, errore della libm <= ulps * ulp(y) <= 2*ulps*u*|y| <= 2*ulps*u.
    return (2.0 * u + u * u) * math.pi / 4.0 + 2.0 * ulps * u


def kappa_from_q(q):
    # kappa(CD) <= kappa_F = ||CD||_F^2/|det| e il valore calcolato q ha errore relativo <= gamma(4) + gamma(2)*kappa_F
    # (cancellazione nel determinante): il kappa vero resta sotto il punto fisso calcolato qui.
    k = q
    for _ in range(4):
        k = q * (1.0 + gamma(4) + gamma(2) * k) / (1.0 - gamma(2) * k)
    return k


def case(s, q, x_axis, a):
    """Parametri di un caso: s = fl(||CD||_F^2), q del controllo, |x_j| <= x_axis, dominio a della diagnostica."""
    sigma_deg = math.sqrt(s * (1.0 + gamma(4)))
    sigma_rad = sigma_deg * math.pi / 180.0
    # I pixel del frame nella diagnostica arrivano ad a, ma oltre x_max lo scarto non si calcola (diagnostic_domain).
    x_frame = min(max(x_axis, a), float(X_MAX))
    return {"kappa_max": kappa_from_q(q), "sigma_deg": sigma_deg, "sigma_rad": sigma_rad,
            "phi": sigma_rad * math.sqrt(2.0) * x_axis, "a": a,
            "phi_f": sigma_rad * math.sqrt(2.0) * x_frame}


def domain():
    return case(float(S_MAX), float(Q_MAX), float(X_MAX), float(A_MAX))


def cd_case(c11, c22, x_axis, a):
    s = c11 * c11 + 0.0 + 0.0 + c22 * c22
    det = c11 * c22
    return case(s, s / abs(det), x_axis, a)


CLASSES = [
    ("C-PUB", "6,688889E-05", "2", "1030", "2048", cd_case(6.688889e-05, 6.688889e-05, 1030.0, 2048.0)),
    ("C-WIDE", "0,05", "2", "8192", "16384", cd_case(0.05, 0.05, 8192.0, 16384.0)),
    ("C-ANISO", "0,001 e 1E-06", "1000,001", "4096", "8192", cd_case(1e-3, 1e-6, 4096.0, 8192.0)),
    ("C-SUP", "57,2887", "1024", "2^20", "2^21", None),
]


def forward_terms(d, u=U, ulps=U_LIBM):
    et = e_trig(u, ulps)
    g2 = gamma(2, u)
    eps_k = 2.0 * math.sqrt(2.0) * (g2 + et) + math.sqrt(2.0) * g2
    a = eps_k + math.sqrt(2.0) * g2 + 2.0 * u
    return [
        ("F1", "piano: matrice K, prodotto, scarto dal pixel di riferimento", a * d["kappa_max"]),
        ("F2", "conversione a base 1 e scarto dal pixel di riferimento (parte in |x|)", u * d["phi"]),
        ("F3", "rotazione al sistema celeste (seno e coseno di delta0, due somme)", 2.0 * (g2 + et)),
        ("F4", "atan2 della longitudine", 2.0 * math.pi * ulps * u),
        ("F5", "atan2 e hypot della latitudine", math.pi * ulps * u + ulps * u),
        ("F6", "radianti in gradi, somma con CRVAL1 e riduzioni in [0, 360)", 9.0 * math.pi * u + math.pi * u),
    ]


def inverse_terms(d, u=U, ulps=U_LIBM):
    et = e_trig(u, ulps)
    g2 = gamma(2, u)
    eps_k = 2.0 * math.sqrt(2.0) * (g2 + et) + math.sqrt(2.0) * g2
    k = d["kappa_max"]
    return [
        ("S1", "differenza di longitudine e riduzione in [-180, 180]", 4.0 * math.pi * u),
        ("S2", "vettore celeste da seno e coseno", math.sqrt(2.0) * (2.0 * et + u) + et),
        ("S3", "rotazione al sistema nativo", math.sqrt(2.0) * (g2 + math.sqrt(2.0) * et)),
        ("S4", "divisioni per la componente lungo il punto tangente", u),
        ("S5", "inversa di K e prodotto matrice-vettore", (g2 * k + u) + math.sqrt(2.0) * u * k + eps_k * k
         + math.sqrt(2.0) * g2 * k),
        ("S6", "somma del pixel di riferimento e conversione a base 0", 2.0 * u * d["phi"] + u * k),
    ]


def metric_terms(d, fwd_total, fwd_frame_total, u=U, ulps=U_LIBM):
    et = e_trig(u, ulps)
    t_pix = gamma(3, u) * math.sqrt(2.0) * d["a"] * d["sigma_rad"]
    v = (2.0 * math.sqrt(3.0) * (2.0 * et + u) + 2.0 * math.sqrt(3.0) * gamma(2, u) + gamma(4, u) + gamma(3, u)
         + 2.0 * math.pi * ulps * u + 2.0 * math.pi * u)
    return [
        ("M1", "pixel del riferimento in cielo (bound F)", fwd_total),
        ("M2", "pixel del frame in cielo (bound F con il massimo fra x_c e a_c)", fwd_frame_total),
        ("M3", "T(F p) in virgola mobile", t_pix),
        ("M4", "distanza angolare fra i due versori e conversione in mas", v),
    ]


def oracle_ld_terms(d):
    # Oracolo in long double per la via (phi, theta) di Paper II: stessa struttura dei termini, unità del long double,
    # più la distanza calcolata in long double fra il risultato del prodotto e quello dell'oracolo.
    terms = [("L" + tid, text, v) for tid, text, v in forward_terms(d, U_LD, U_LIBM)]
    et = e_trig(U_LD, U_LIBM)
    extra = [
        ("LV", "via (phi, theta): atan2 di phi e theta, seno e coseno di theta e di phi - phi_p",
         2.0 * math.pi * U_LIBM * U_LD + math.pi * U_LIBM * U_LD + U_LIBM * U_LD + 4.0 * et + 2.0 * math.pi * U_LD),
        ("LD2", "distanza in long double", 2.0 * math.sqrt(3.0) * (2.0 * et + U_LD) + 2.0 * math.sqrt(3.0)
         * gamma(2, U_LD) + gamma(4, U_LD) + gamma(3, U_LD) + 2.0 * math.pi * U_LIBM * U_LD),
    ]
    return terms + extra


FIRST_ORDER_SUMS = []


def total(terms):
    s = sum(t[2] for t in terms)
    FIRST_ORDER_SUMS.append(s)
    if s > FIRST_ORDER_CAP:
        sys.exit(f"adr10_wcs_conti: somma del primo ordine {s:.3e} oltre 2^-24: il fattore (1 + 2^-20) non basta")
    return s * HIGHER_ORDER


def mas_up(rad):
    """Valore in mas arrotondato per eccesso alla terza cifra significativa, con la virgola decimale."""
    v = Fraction(rad * RAD_TO_MAS)
    if v <= 0:
        sys.exit("adr10_wcs_conti: bound non positivo")
    e = math.floor(math.log10(float(v))) - 2
    scale = Fraction(10) ** e
    n = math.ceil(v / scale)
    if n >= 1000:
        n = math.ceil(Fraction(n, 10))
        e += 1
    digits = str(n)
    if e >= 0:
        s = digits + "0" * e
    else:
        k = -e
        s = digits.rjust(k + 1, "0")
        s = s[:-k] + "," + s[-k:]
    return s


def bounds(d):
    fwd = forward_terms(d)
    inv = inverse_terms(d)
    f_tot = total(fwd)
    s_tot = total(inv)
    d_f = dict(d, phi=d["phi_f"])
    f_frame = total(forward_terms(d_f))
    met = metric_terms(d, f_tot, f_frame)
    m_tot = total(met)
    ld = oracle_ld_terms(d)
    ld_tot = total(ld)
    ld_frame = total(oracle_ld_terms(d_f))
    ld_tpix = gamma(3, U_LD) * math.sqrt(2.0) * d["a"] * d["sigma_rad"]
    tol = {
        "TOL-LD-F": f_tot + ld_tot,
        "TOL-LD-S": s_tot + ld_tot,
        "TOL-W-F": f_tot + W_MULT * f_tot,
        "TOL-W-S": s_tot + W_MULT * s_tot,
        "TOL-W-LD": W_MULT * f_tot + ld_tot,
        "TOL-M-LD": m_tot + ld_tot + ld_frame + ld_tpix,
        "TOL-M-W": m_tot + W_MULT * f_tot + W_MULT * f_frame + U * d["phi_f"],
    }
    return {"d": d, "fwd": fwd, "inv": inv, "met": met, "ld": ld, "F": f_tot, "S": s_tot, "M": m_tot,
            "LD": ld_tot, "tol": tol}


def model():
    m = bounds(domain())
    m["classes"] = [(key, cells, bounds(cd if cd is not None else domain())) for key, *cells, cd in CLASSES]
    m["e_cr"] = (2.0 * U + U * U) * math.pi / 4.0 + 2.0 * U_CR * U
    m["c_lim"] = 2.0**-20 / max(FIRST_ORDER_SUMS)
    return m


def report(m):
    d = m["d"]
    out = [
        f"u = 2^-53, U_libm = {U_LIBM} ulp, e_t = {e_trig(U, U_LIBM) / U:.4f} u",
        f"kappa_max = {d['kappa_max']:.12f} (soglia q <= {Q_MAX})",
        f"sigma_max <= {d['sigma_deg']:.6f} deg/pixel = {d['sigma_rad']:.9f} rad/pixel (soglia {S_MAX})",
        f"Phi = sigma_max * sqrt(2) * 2^20 = {d['phi']:.3f} rad",
    ]
    for name, terms, tot in (("diretta", m["fwd"], m["F"]), ("inversa", m["inv"], m["S"]),
                             ("scarto", m["met"], m["M"]), ("oracolo LD", m["ld"], m["LD"])):
        out.append(f"-- {name}")
        for tid, text, v in terms:
            out.append(f"   {tid}  {mas_up(v):>12} mas  {text}")
        out.append(f"   totale {mas_up(tot)} mas")
    out.append(f"e_cr = {m['e_cr'] / U:.4f} u")
    out.append(f"c_lim = 2^-20 / max S = {m['c_lim']:.1f}")
    for key, cells, b in m["classes"]:
        out.append(f"{key} ({', '.join(cells)}): F {mas_up(b['F'])}, S {mas_up(b['S'])}, M {mas_up(b['M'])}, "
                   f"LD {mas_up(b['LD'])} mas")
        for k, v in b["tol"].items():
            out.append(f"   {k}: {mas_up(v)} mas")
    return out


def read(rel):
    try:
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError) as exc:
        sys.exit(f"adr10_wcs_conti: impossibile leggere {rel}: {exc}")


def section(text, title, rel, errors):
    """Il corpo della sezione che inizia con la riga `title` fino al titolo successivo di pari livello o superiore; errore se manca o compare più volte."""
    lines = text.splitlines()
    level = len(title) - len(title.lstrip("#"))
    starts = [i for i, ln in enumerate(lines) if ln.startswith(title)]
    if len(starts) != 1:
        errors.append(f"{rel}: la sezione «{title}» compare {len(starts)} volte invece di 1")
        return None
    end = len(lines)
    fence = False
    for i in range(starts[0] + 1, len(lines)):
        if lines[i].startswith("```"):
            fence = not fence
        elif not fence and re.match(rf"^#{{1,{level}}} ", lines[i]):
            end = i
            break
    return "\n".join(lines[starts[0]:end])


def table_rows(text, first_cell_re):
    rows = {}
    for ln in text.splitlines():
        mm = re.match(rf"^\| ({first_cell_re}) \| (.*) \|$", ln)
        if mm:
            if mm.group(1) in rows:
                rows[mm.group(1)] = None
            else:
                rows[mm.group(1)] = [c.strip() for c in mm.group(2).split(" | ")]
    return rows


def expect_cell(errors, rows, key, col, want, where):
    row = rows.get(key)
    if row is None:
        errors.append(f"{ADR10}: riga «{key}» assente o duplicata ({where})")
        return
    if col >= len(row) or row[col] != want:
        got = row[col] if col < len(row) else "<assente>"
        errors.append(f"{ADR10}: riga «{key}», colonna {col + 2}: «{got}» invece di «{want}» ({where})")


def check_all(m):
    errors = []
    text = section(read(ADR10), "## Parte WCS (ADR-10.w)", ADR10, errors)
    if text is None:
        return errors
    rows = table_rows(text, r"[A-Za-z][A-Za-z0-9_-]*")
    for terms, where in ((m["fwd"], "bound diretto"), (m["inv"], "bound inverso"), (m["met"], "scarto"),
                         (m["ld"], "oracolo LD")):
        for tid, _, v in terms:
            expect_cell(errors, rows, tid, 1, f"{mas_up(v)} mas", where)
    for key, v in (("F", m["F"]), ("S", m["S"]), ("M", m["M"]), ("LD", m["LD"])):
        expect_cell(errors, rows, key, 1, f"{mas_up(v)} mas", "totali")
    order = ["TOL-LD-F", "TOL-LD-S", "TOL-W-F", "TOL-W-S", "TOL-W-LD", "TOL-M-LD", "TOL-M-W"]
    for key, cells, b in m["classes"]:
        for col, want in enumerate(cells):
            expect_cell(errors, rows, key, col, want, "parametri della classe")
        for i, name in enumerate(order):
            expect_cell(errors, rows, key, 4 + i, f"{mas_up(b['tol'][name])} mas", f"tolleranza {name}")
        if b["LD"] > b["F"] / 100.0:
            errors.append(f"{key}: il bound dell'oracolo long double supera F/100: la stima prudente non basta")
    consts = {
        "U_libm": f"{U_LIBM} ulp",
        "q_max": f"{Q_MAX}",
        "s_max": f"{S_MAX} deg²/pixel²",
        "x_max": "2^20 pixel",
        "a_max": "2^21 pixel",
        "n_g": f"{N_GRID}",
        "w_mult": f"{W_MULT}",
        "d_min": "2^-1000 deg²/pixel²",
        "U_cr": "0,5 ulp",
    }
    for key, want in consts.items():
        expect_cell(errors, rows, key, 0, want, "costanti")
    d = m["d"]
    line = [ln for ln in text.splitlines() if ln.startswith("Dominio numerico D:")]
    if len(line) != 1:
        errors.append(f"{ADR10}: la riga «Dominio numerico D:» compare {len(line)} volte invece di 1")
    else:
        for needle in (f"κ ≤ {d['kappa_max']:.10f}".replace(".", ","),
                       f"σ_max ≤ {d['sigma_deg']:.4f} deg/pixel".replace(".", ","),
                       f"Φ ≤ {d['phi']:.1f} rad".replace(".", ",")):
            if needle not in line[0]:
                errors.append(f"{ADR10}: la riga del dominio non contiene «{needle}»")
    if not d["sigma_rad"] < 1.0:
        errors.append("s_max non garantisce sigma_max < 1 rad/pixel")
    if not D_MIN * (math.pi / 180.0) ** 2 >= 2.0**-1022:
        errors.append("d_min non garantisce det_K normale")
    if m["c_lim"] < 16:
        errors.append(f"il coefficiente 16 del secondo ordine supera il limite 2^-20/S = {m['c_lim']:.1f}")
    want_c = f"c_lim = {math.floor(m['c_lim'])}"
    if text.count(want_c) != 1:
        errors.append(f"{ADR10}: «{want_c}» compare {text.count(want_c)} volte invece di 1")
    want_cr = f"e_cr = {m['e_cr'] / U:.4f} u".replace(".", ",")
    if text.count(want_cr) != 1:
        errors.append(f"{ADR10}: «{want_cr}» compare {text.count(want_cr)} volte invece di 1")
    if N_GRID * N_GRID != 289 or f"{N_GRID * N_GRID} punti" not in text:
        errors.append(f"{ADR10}: il numero dei punti della griglia ({N_GRID * N_GRID}) non è scritto")
    return errors


def main(argv):
    m = model()
    for line in report(m):
        print(line)
    if "--print" in argv:
        return
    errors = check_all(m)
    if errors:
        sys.exit("adr10_wcs_conti:\n" + "\n".join(errors))
    print("adr10_wcs_conti: tutti i valori coincidono")


if __name__ == "__main__":
    try:
        main(sys.argv)
    except Exception as e:  # diagnosi su stderr, mai un'eccezione non gestita
        sys.exit(f"adr10_wcs_conti: errore inatteso: {type(e).__name__}: {e}")
