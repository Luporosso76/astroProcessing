"""Conti di M3.k (K0): piano di memoria dei job per pixel, dominio di `Δ_max` di MC-lin, protocollo di T-M3K-NNL-03, decisioni, mappe e tabelle, controllati nel loro posto.

Uso: python3 -S tools/m3k_conti.py            controlla ogni numero scritto nei documenti e stampa i conti
     python3 -S tools/m3k_conti.py --print    stampa i conti senza confronto
Uscita 0 se ogni valore calcolato coincide con quello scritto nella riga o nella cella che lo dichiara; altrimenti la
diagnosi su stderr e uscita non nulla.

Documenti controllati, ognuno solo nella sezione della slice M3.k: docs/contracts/ADR-06-budget-scheduler.md
(«Estensione M3.k»), docs/contracts/ADR-17-varianza.md (emendamenti di K0 in §b.7, §b.8, §b.12),
docs/contracts/ADR-03-pixel-maschere.md (righe di M3.k in §b.14), docs/contracts/ADR-09-algoritmi.md (riga C-09 di §b.4),
docs/decisions/M3k-lacune.md (esiti e protocollo di L10), plans/M3k.md (stato di K0, funzioni di CORE-MATH, tabella
ID -> test), docs/test-matrix.md (sezione M3.k), tests/trace/M3k.tsv, tools/check.sh.
Ogni costante del modello di memoria è un limite, non una misura: la conferma l'unità che la usa (K11), la verifica
T-M3K-MEM-01. Le probabilità si maggiorano con Decimal a 60 cifre e con π racchiuso fra 333/106 e 355/113.
"""

import os
import re
import subprocess
import sys
from decimal import Decimal, getcontext, ROUND_CEILING, ROUND_FLOOR

sys.dont_write_bytecode = True
getcontext().prec = 60

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADR06 = "docs/contracts/ADR-06-budget-scheduler.md"
ADR17 = "docs/contracts/ADR-17-varianza.md"
ADR03 = "docs/contracts/ADR-03-pixel-maschere.md"
ADR09 = "docs/contracts/ADR-09-algoritmi.md"
LACUNE = "docs/decisions/M3k-lacune.md"
PLAN = "plans/M3k.md"
MATRIX = "docs/test-matrix.md"
TSV = "tests/trace/M3k.tsv"
CHECK_SH = "tools/check.sh"
SEC_ADR06 = "## Estensione M3.k: piano dei job per pixel"
SEC_B7 = "### b.7 Passo non lineare"
SEC_B8 = "### b.8 Ingressi `marginal` e blocco fra canali assente"
SEC_B12 = "### b.12 Test pianificati"
SEC_B14 = "### b.14 Tabella delle operazioni e ADR-16.b §b.2"
SEC_B4 = "### b.4 Contenuto del campo 9"
SEC_MATRIX = "## M3.k: ID di lavoro di C-09 e degli emendamenti di K0"

# --- costanti del modello di memoria (ADR-06, Estensione M3.k): limiti dichiarati, non misure ---------------------------
F_T = 2**14        # contatori del report e scalari di un task
R_REP = 2**16      # report JSON e testuale del nodo
MARGIN = 2**20     # margine M come in R3.1
D_BUF = 2**20      # buffer di lettura dello staging nel finalize
MAX_HEADER_CARDS = 10000
HB_K = 5 * (MAX_HEADER_CARDS * 80 + 2 * 2880) + (MAX_HEADER_CARDS * 80 + 2880)  # immagine (5 HDU) e clip_map (1 HDU)
WORKERS_CPU = 4
BUDGET_WIDE = 536870912
B_REF = 8 * 2**30  # budget dei casi di prova (ADR-06, Estensione M3.h)


def cdiv(a, b):
    return -(-a // b)


def fmt(x):
    return f"{x:,}".replace(",", " ")


def cite(v):
    return fmt(v) if v >= 10000 else str(v)


def plan(w, h, npl, e, b, inv, var, cov, kc, qm, p, tile_rows=None):
    """Piano di un job per pixel di M3.k; t_a = tile_rows esplicito o automatico come in R3.1; a blocchi il tile scende sotto budget."""
    s = w * h
    ko = 1 if (npl == 3 and var == 1) else 0
    px_in = npl * (e + 2 + e * (var + cov)) + 3 * e * kc
    px_out = npl * (e + 2 + e * (var + cov)) + 3 * e * ko
    a_out = s * (px_out + 4 * npl * qm)
    enc = a_out + HB_K
    shared_w = p + a_out + enc + R_REP + MARGIN
    t_a = tile_rows if tile_rows is not None else min(64, max(1, cdiv(h, 4 * WORKERS_CPU)))
    w_min = shared_w + F_T
    r_raw = w * (npl * (b + 2 * inv + e * (var + cov)) + 3 * e * kc)
    r_band = w * px_in
    g = 1 + inv + var + cov + kc
    g_o = 2 + var + cov + ko + qm
    tpl = 2**20 + 2880 + 2 * (HB_K + g_o * 2880 * cdiv(8 * npl * w, 2880)) + 50 * npl * w

    def blk(t):
        tt = cdiv(h, t)
        in_band = t * (r_raw + r_band)
        out_band = t * w * (px_out + 4 * npl * qm)
        per_task_b = in_band + out_band + F_T
        shared_b = in_band + 32 * tt * (g + g_o) + tpl + R_REP + MARGIN + D_BUF
        return {"T": tt, "in_band": in_band, "out_band": out_band, "per_task_b": per_task_b, "shared_b": shared_b}

    cands = [t_a] if tile_rows is not None else list(range(1, t_a + 1))
    table = {t: blk(t) for t in cands}
    b_min, t_min = min((table[t]["shared_b"] + table[t]["per_task_b"], -t) for t in cands)
    t_min = -t_min
    at = table[t_a]
    return {"K_o": ko, "px_in": px_in, "px_out": px_out, "A_out": a_out, "enc": enc, "shared_w": shared_w, "t": t_a,
            "T": at["T"], "W_min": w_min, "R_raw": r_raw, "R_band": r_band, "G": g, "G_o": g_o,
            "in_band": at["in_band"], "out_band": at["out_band"], "per_task_b": at["per_task_b"], "TPL": tpl,
            "shared_b": at["shared_b"], "t_min": t_min, "B_min": b_min, "Z": a_out,
            "B_a": at["shared_b"] + at["per_task_b"], "_table": table}


def decide(p, b, workers=None, scratch=True, quota=None):
    """(esito, dettagli): whole o blocks con (t, T, workers, picco); stop con (motivo, valore)."""
    if b >= p["W_min"]:
        k = workers if workers is not None else min(WORKERS_CPU, p["T"], (b - p["shared_w"]) // F_T)
        peak = p["shared_w"] + k * F_T
        if peak > b:
            return ("stop", ("peak", peak))
        return ("whole", (p["t"], p["T"], k, peak))
    if not scratch:
        return ("stop", ("scratch", p["W_min"]))
    if quota is not None and p["Z"] > quota:
        return ("stop", ("quota", p["Z"]))
    tab = p["_table"]
    k0 = workers if workers is not None else 1
    fit = [t for t in tab if tab[t]["shared_b"] + k0 * tab[t]["per_task_b"] <= b]
    if not fit:
        if workers is None:
            return ("stop", ("min", p["B_min"]))
        return ("stop", ("peak", min(tab[t]["shared_b"] + k0 * tab[t]["per_task_b"] for t in tab)))
    tile = max(fit)
    q = tab[tile]
    k = workers if workers is not None else min(WORKERS_CPU, q["T"], (b - q["shared_b"]) // q["per_task_b"])
    peak = q["shared_b"] + k * q["per_task_b"]
    return ("blocks", (tile, q["T"], k, peak))


RGB = dict(w=1000, h=1000, npl=3, e=4, b=4, inv=1, var=1, cov=1, kc=1, qm=1, p=110_000_000)
MONO = dict(w=1000, h=1000, npl=1, e=4, b=4, inv=1, var=0, cov=0, kc=0, qm=0, p=10_000_000)
OSC = dict(w=6000, h=4000, npl=3, e=4, b=4, inv=1, var=1, cov=1, kc=1, qm=1, p=2_600_000_000)
QUOTA = 100_000_000
QUOTA_OSC = 4_000_000_000


def model():
    return {"rgb": plan(**RGB), "rgb1": plan(**RGB, tile_rows=1), "mono": plan(**MONO), "osc": plan(**OSC),
            "osc1": plan(**OSC, tile_rows=1)}


def expected_cases(m):
    """Righe ka..kw: nome -> (B atteso, sottostringhe attese in Atteso, sottostringa attesa in Variante)."""
    r, r1, mo, o, o1 = m["rgb"], m["rgb1"], m["mono"], m["osc"], m["osc1"]
    invalid = "stop `invalid_input`, `resources.planner_input`"

    def run(q, b, workers=None, scratch=True, quota=QUOTA):
        res, det = decide(q, b, workers, scratch, quota)
        if res == "stop":
            why, val = det
            if why == "min":
                return ["stop", f"`minimum_feasible_bytes` {fmt(val)}"]
            if why == "scratch":
                return ["stop", f"`minimum_feasible_bytes` {fmt(val)}", "«scratch non dichiarato»"]
            if why == "quota":
                return ["stop `spill.quota_exceeded`"]
            return ["stop", f"`peak` {fmt(val)}"]
        t, tt, k, peak = det
        return [f"`{res}`", f"`t` {t}", f"`T` {tt}", f"workers {k}", f"`peak` {fmt(peak)}"]

    cases = {
        "ka": (r["W_min"], run(r, r["W_min"]), ""),
        "kb": (r["W_min"] - 1, run(r, r["W_min"] - 1), ""),
        "kc": (r["B_min"], run(r, r["B_min"]), ""),
        "kd": (r["B_min"] - 1, run(r, r["B_min"] - 1), ""),
        "ke": (r["W_min"] - 1, run(r, r["W_min"] - 1, scratch=False), "senza `scratch`"),
        "kf": (r["B_min"], run(r, r["B_min"], quota=r["Z"] - 1), f"quota {fmt(r['Z'] - 1)}"),
        "kg": (r["B_min"], run(r, r["B_min"], workers=2), "workers 2 espliciti"),
        "kh": (BUDGET_WIDE, run(r, BUDGET_WIDE), ""),
        "ki": (r["B_a"], run(r1, r["B_a"]), "`tile_rows` 1"),
        "kj": (r["B_a"] - 1, run(r, r["B_a"] - 1), ""),
        "kk": (mo["W_min"], run(mo, mo["W_min"]), "`mono` senza varianza"),
        "kl": (mo["B_min"] - 1, run(mo, mo["B_min"] - 1), "`mono` senza varianza"),
        "km": (B_REF, run(o, B_REF, quota=QUOTA_OSC), "`osc`"),
        "kn": (o["W_min"] - 1, run(o, o["W_min"] - 1, quota=QUOTA_OSC), "`osc`"),
        "ko": (o1["B_min"] - 1, run(o1, o1["B_min"] - 1, quota=QUOTA_OSC), "`osc`, `tile_rows` 1"),
        "kp": (BUDGET_WIDE, [invalid], "`checkpoint` dichiarato"),
        "kq": (BUDGET_WIDE, [invalid], "`frame_count` 1"),
        "kr": (BUDGET_WIDE, [invalid], "`stack_frames` 8"),
        "ks": (BUDGET_WIDE, [invalid], "`post_planes` 2"),
        "kt": (BUDGET_WIDE, [invalid], "`post_channel_block` 1 e `post_planes` 1"),
        "ku": (BUDGET_WIDE, [invalid], "`post_channel_block` 1 e `post_variance` 0"),
        "kv": (BUDGET_WIDE, [invalid], "`post_planes` 0 e `post_variance` 1"),
        "kw": (BUDGET_WIDE, [invalid], "`out_sample_bytes` 16"),
    }
    if decide(r, r["W_min"])[0] != "whole" or decide(r, r["W_min"] - 1)[0] != "blocks":
        sys.exit("m3k_conti: il caso ka non è al confine di W_min")
    if decide(o, B_REF, quota=QUOTA_OSC)[0] != "whole":
        sys.exit("m3k_conti: la pila osc non sta in residenza intera nel budget dei casi")
    if r["B_min"] >= r["B_a"] or o["B_min"] >= o["B_a"] or mo["B_min"] >= mo["B_a"]:
        sys.exit("m3k_conti: il minimo su t non scende sotto il valore al tile automatico")
    res, det = decide(r, r["B_a"] - 1)
    if res != "blocks" or not 1 < det[0] < r["t"]:
        sys.exit("m3k_conti: il caso kj non riduce il tile")
    if decide(r, r["B_a"])[1][0] != r["t"]:
        sys.exit("m3k_conti: con B al tile automatico il tile scende")
    return cases


# --- dominio di Δ_max (ADR-17.b §b.12) e protocollo di T-M3K-NNL-03 (L10) ---------------------------------------------

PI_LO = Decimal(333) / Decimal(106)
PI_HI = Decimal(355) / Decimal(113)
REL = Decimal(10) ** -50   # margine relativo sull'arrotondamento corretto di exp e sqrt a 60 cifre
K_REAL = 4000
BOUND = Decimal(10) ** -6


def phi_up(t):
    return (-(t * t) / 2).exp() * (1 + REL) / (2 * PI_LO).sqrt()


def phi_lo(t):
    return (-(t * t) / 2).exp() * (1 - REL) / (2 * PI_HI).sqrt()


def q_up(t):
    """Maggiorazione di Mills: Q(t) ≤ φ(t)/t."""
    return phi_up(t) / t


def q_lo(t):
    """Minorazione di Mills: Q(t) ≥ φ(t)·t/(1 + t²)."""
    return phi_lo(t) * t / (1 + t * t)


def t_domain(n):
    """Il più piccolo multiplo di 0,01 non minore di 7 con n·2·φ(t)/t ≤ 10⁻⁶ (scelta del protocollo di M3.k)."""
    j = 700
    while n * 2 * q_up(Decimal(j) / 100) > BOUND:
        j += 1
    return j


def stats():
    q7u, q7l = q_up(Decimal(7)), q_lo(Decimal(7))
    cp_ok = int((BOUND / (K_REAL * 2 * q7u)).to_integral_value(rounding=ROUND_FLOOR))
    cp_fail = int((BOUND / (K_REAL * 2 * q7l)).to_integral_value(rounding=ROUND_FLOOR)) + 1
    t_rgb = {pp: t_domain(3 * K_REAL * pp) for pp in (64, 256, 1024)}
    q35 = q_lo(Decimal("3.5"))
    n_a, n_b = K_REAL * 32, K_REAL * 64
    fr_a = n_a * 1 * 2 * q7u
    fr_b = n_b * 3 * 2 * q7u
    miss = (-(n_a * q35)).exp() * (1 + REL)
    n_min = int((Decimal(10**6).ln() * (1 + REL) / q35).to_integral_value(rounding=ROUND_CEILING))
    return {"q7u": q7u, "cp_ok": cp_ok, "cp_fail": cp_fail, "p_ok_rgb": cp_ok // 3, "p_fail_rgb": cdiv(cp_fail, 3),
            "t_rgb": t_rgb, "q35": q35, "n_a": n_a, "n_b": n_b, "fr_a": fr_a, "fr_b": fr_b, "miss": miss,
            "n_min": n_min, "p_min": cdiv(n_min, K_REAL)}


SUP = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")


def sci(x, digits, up):
    """`m·10ᵉ` con `digits` cifre significative, arrotondata per eccesso (up) o per difetto, virgola decimale."""
    e = x.adjusted()
    q = Decimal(1).scaleb(e - digits + 1)
    m = x.quantize(q, rounding=ROUND_CEILING if up else ROUND_FLOOR)
    if m.adjusted() != e:
        e = m.adjusted()
        q = Decimal(1).scaleb(e - digits + 1)
        m = x.quantize(q, rounding=ROUND_CEILING if up else ROUND_FLOOR)
    mant = (m.scaleb(-e)).quantize(Decimal(1).scaleb(-(digits - 1)))
    return f"{str(mant).replace('.', ',')}·10{str(e).translate(SUP)}"


def t_text(j):
    return f"{j // 100},{j % 100:02d}"


def report(m, st):
    out = ["Piano dei job per pixel (ADR-06, Estensione M3.k):"]
    for name in ("rgb", "rgb1", "mono", "osc", "osc1"):
        q = m[name]
        out.append(f"  {name}: " + "; ".join(f"{k} = {fmt(v)}" for k, v in q.items() if not k.startswith("_")))
    for name, (b, att, var) in expected_cases(m).items():
        out.append(f"  {name}: B = {fmt(b)} {var or '—'} -> {', '.join(att)}")
    out.append("Dominio di Δ_max (ADR-17.b §b.12), K = 4000:")
    out.append(f"  Q(7) ≤ {sci(st['q7u'], 4, True)}; t = 7 basta per C·P ≤ {st['cp_ok']} (P ≤ {st['p_ok_rgb']} in rgb); "
               f"non basta per C·P ≥ {st['cp_fail']} (P ≥ {st['p_fail_rgb']} in rgb)")
    out.append("  rgb: " + ", ".join(f"P = {pp}: t = {t_text(j)}" for pp, j in st["t_rgb"].items()))
    out.append("Protocollo di T-M3K-NNL-03 (L10):")
    out.append(f"  gruppo A: N = {fmt(st['n_a'])}, falso rifiuto ≤ {sci(st['fr_a'], 3, True)}; "
               f"Q(3,5) ≥ {sci(st['q35'], 4, False)}; mancato rifiuto ≤ {sci(st['miss'], 2, True)}; "
               f"N ≥ {fmt(st['n_min'])}, P ≥ {st['p_min']}")
    out.append(f"  gruppo B: N = {fmt(st['n_b'])}, falso rifiuto ≤ {sci(st['fr_b'], 3, True)}")
    return out


# --- lettura dei documenti -------------------------------------------------------------------------------------------

def read(rel):
    try:
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError) as exc:
        sys.exit(f"m3k_conti: impossibile leggere {rel}: {exc}")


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


def unique_line(errors, rel, text, prefix):
    hits = [ln for ln in text.splitlines() if ln.startswith(prefix)]
    if len(hits) != 1:
        errors.append(f"{rel}: la riga che inizia con «{prefix}» compare {len(hits)} volte invece di 1")
        return None
    return hits[0]


def term_regex(label, value):
    return rf"`{re.escape(label)}` = (?:[^;`]*?= )?{re.escape(cite(value))}(?!\d)(?! \d{{3}})"


def check_terms(errors, rel, line, terms, who):
    for label, value in terms:
        if not re.search(term_regex(label, value), line):
            errors.append(f"{rel}: «{label}» di {who} non vale {cite(value)} nella riga «{line[:60]}»")


def table_rows(text, first_cell_re):
    rows = {}
    for ln in text.splitlines():
        mm = re.match(rf"^\| ({first_cell_re}) \| (.*) \|$", ln)
        if mm:
            rows[mm.group(1)] = [c.strip() for c in mm.group(2).split(" | ")]
    return rows


# --- controlli -------------------------------------------------------------------------------------------------------

FORMULAS = {
    "K_o        = ": "1 se n_p = 3 e V = 1, altrimenti 0",
    "px_in      = ": "n_p·(E + 2 + E·(V + Cv)) + 3·E·K_c",
    "px_out     = ": "n_p·(E + 2 + E·(V + Cv)) + 3·E·K_o",
    "A_out      = ": "S·(px_out + 4·n_p·Q_m)",
    "enc        = ": "A_out + HB_k",
    "shared_w   = ": "P + A_out + enc + R_rep + M",
    "W_min      = ": "shared_w + F_t",
    "R_raw      = ": "W·(n_p·(b + 2·I + E·(V + Cv)) + 3·E·K_c)",
    "R_band     = ": "W·px_in",
    "G          = ": "1 + I + V + Cv + K_c",
    "G_o        = ": "2 + V + Cv + K_o + Q_m",
    "in_band    = ": "t·(R_raw + R_band)",
    "out_band   = ": "t·W·(px_out + 4·n_p·Q_m)",
    "per_task_b = ": "in_band + out_band + F_t",
    "TPL        = ": "2^20 + 2880 + 2·(HB_k + G_o·2880·ceil(8·n_p·W / 2880)) + 50·n_p·W",
    "shared_b   = ": "in_band + 32·T·(G + G_o) + TPL + R_rep + M + D",
    "B_min      = ": "min su t ∈ [1, t_a] di shared_b(t) + per_task_b(t)",
    "t_min      = ": "il più grande t che dà B_min",
    "tile       = ": "tile_rows esplicito, oppure il più grande t ≤ t_a con shared_b(t) + k·per_task_b(t) ≤ B, k = worker esplicito oppure 1",
    "Z          = ": "A_out",
}

CASE_KEYS = [("K_o", "K_o"), ("px_in", "px_in"), ("px_out", "px_out"), ("A_out", "A_out"), ("enc", "enc"),
             ("shared_w", "shared_w"), ("W_min", "W_min"), ("t", "t"), ("T", "T"), ("R_raw", "R_raw"),
             ("R_band", "R_band"), ("G", "G"), ("G_o", "G_o"), ("in_band", "in_band"), ("out_band", "out_band"),
             ("per_task_b", "per_task_b"), ("TPL", "TPL"), ("shared_b", "shared_b"), ("t_min", "t_min"), ("B_min", "B_min"),
             ("Z", "Z")]

CASE_LINES = (("- Caso `rgb`:", "rgb"), ("- Caso `rgb`, `tile_rows` 1:", "rgb1"), ("- Caso `mono` senza varianza:", "mono"),
              ("- Caso `osc`:", "osc"), ("- Caso `osc`, `tile_rows` 1:", "osc1"))


def check_adr06(errors, m):
    sec = section(read(ADR06), SEC_ADR06, ADR06, errors)
    if sec is None:
        return
    simboli = unique_line(errors, ADR06, sec, "Simboli:")
    if simboli:
        for needle in (f"`F_t = 2^14`", "`R_rep = 2^16`", "`D = 2^20`",
                       f"`HB_k = 5·(max_header_cards·80 + 2·2880) + (max_header_cards·80 + 2880) = {fmt(HB_K)}`"):
            if simboli.count(needle) != 1:
                errors.append(f"{ADR06}: «{needle}» compare {simboli.count(needle)} volte nella riga dei simboli")
    for prefix, formula in FORMULAS.items():
        ln = unique_line(errors, ADR06, sec, prefix)
        if ln is not None and formula not in ln:
            errors.append(f"{ADR06}: la formula «{prefix.strip()}» non è «{formula}»")
    for prefix, name in CASE_LINES:
        ln = unique_line(errors, ADR06, sec, prefix)
        if ln:
            check_terms(errors, ADR06, ln, [(lab, m[name][k]) for lab, k in CASE_KEYS], name)
    for needle in (f"`B_ref` = 8 GiB = {fmt(B_REF)} byte", f"quota {fmt(QUOTA)}", f"quota {fmt(QUOTA_OSC)}",
                   f"`P` = {fmt(RGB['p'])}", f"`P` = {fmt(MONO['p'])}", f"`P` = {fmt(OSC['p'])}"):
        if needle not in sec:
            errors.append(f"{ADR06}: «{needle}» assente dalla sezione M3.k")
    ln = unique_line(errors, ADR06, sec, "- Caso `mono` senza varianza:")
    if ln and f"`scratch` con quota {fmt(QUOTA)}" not in ln:
        errors.append(f"{ADR06}: il caso `mono` non dichiara `scratch` con quota {fmt(QUOTA)}")
    rows = {}
    for name, cells in table_rows(sec, r"k[a-z]").items():
        if len(cells) != 3:
            errors.append(f"{ADR06}: la riga {name} ha {len(cells)} celle dopo il nome invece di 3")
            continue
        rows[name] = cells
    want = expected_cases(m)
    for name, (want_b, want_att, want_var) in want.items():
        if name not in rows:
            errors.append(f"{ADR06}: manca la riga {name} della tabella")
            continue
        got_b, got_var, got_att = rows[name]
        if got_b != fmt(want_b):
            errors.append(f"{ADR06}: riga {name}, B = «{got_b}» invece di «{fmt(want_b)}»")
        if want_var and want_var not in got_var:
            errors.append(f"{ADR06}: riga {name}, Variante senza «{want_var}»")
        if not want_var and got_var != "—":
            errors.append(f"{ADR06}: riga {name}, Variante «{got_var}» invece di «—»")
        for sub in want_att:
            if sub not in got_att:
                errors.append(f"{ADR06}: riga {name}, Atteso senza «{sub}»")
    if len(rows) != len(want):
        errors.append(f"{ADR06}: righe ka..kw trovate {len(rows)} invece di {len(want)}")
    mem = [ln for ln in sec.splitlines() if ln.startswith("| T-M3K-MEM-01 |")]
    prev = ("a-f (R3.1)", "g-o (R3.2)", "p-z (R2.r)", "ba-bi", "da-dk", "ea-es", "fa-fr", "ga-gbb", "sa-sz")
    if len(mem) != 1 or "ka-kw" not in mem[0] or any(p not in mem[0] for p in prev):
        errors.append(f"{ADR06}: la clausola di T-M3K-MEM-01 manca o non cita i casi ka-kw e quelli delle slice precedenti")
    for needle in ("`clip_map`", "`BUNIT = 'dimensionless'`", "`post.clip_map`", "conferma K11", "otto con `post_planes`",
                   "nessun HDU oltre il primario", "`32·T·G_o`", "il budget riduce prima il tile, poi i worker"):
        if needle not in sec:
            errors.append(f"{ADR06}: «{needle}» assente dalla sezione M3.k")


ROWS_B14 = (
    "| `post_balance` | immagine `rgb` lineare (bilanciamento, C-09): uscita di un nodo del progetto oppure FITS con fase dichiarata | `calibrated`, `prestacked` | `linear` |",
    "| `post_levels` | immagine `mono` o `rgb` (livelli, C-09): uscita di un nodo del progetto oppure FITS con fase dichiarata | `calibrated`, `prestacked` | `linear`, `nonlinear` |",
    "| `post_curve` | immagine `mono` o `rgb` (curva per canale, C-09): uscita di un nodo del progetto oppure FITS con fase dichiarata | `calibrated`, `prestacked` | `linear`, `nonlinear` |",
    "| `post_asinh` | immagine `mono` o `rgb` (asinh cromatico, C-09): uscita di un nodo del progetto oppure FITS con fase dichiarata | `calibrated`, `prestacked` | `linear` |",
    "| `post_gamut` | immagine `rgb` (stadio di gamut, C-09): uscita di un nodo del progetto oppure FITS con fase dichiarata | `calibrated`, `prestacked` | `linear`, `nonlinear` |",
)


def check_contracts(errors, st):
    sec = section(read(ADR03), SEC_B14, ADR03, errors)
    if sec is not None:
        for row in ROWS_B14:
            if sec.count(row) != 1:
                errors.append(f"{ADR03}: riga «{row[:20]}» di §b.14 assente o diversa")
        for needle in ("Regole delle righe di M3.k", "`post.plane_layout`", "le sei righe della calibrazione, del debayer, del resampling e della pila",
                       "nessun operatore rende `linear` un ingresso `nonlinear`"):
            if needle not in sec:
                errors.append(f"{ADR03}: «{needle}» assente da §b.14")
    a17 = read(ADR17)
    b7 = section(a17, SEC_B7, ADR17, errors)
    if b7 is not None:
        for needle in ("**Operatori di M3.k** (emendamento di K0 di M3.k", "`J = Id/a`",
                       "`J_p[c, d] = (g(I)·δ_cd + u_c·g'(I)·w_d)/a`", "`J_p[c, d] = δ_cd/m − C'_c·δ_dM/m²`",
                       "`‖J‖_F² = 2/m² + Σ_{c≠M} C'_c²/m⁴`", "`Id − C'·e_Mᵀ` se `Σ_{c≠M} C'_c² > 1`", "`clip_low`",
                       "`clip_map`"):
            if needle not in b7:
                errors.append(f"{ADR17}: «{needle}» assente da §b.7")
    b8 = section(a17, SEC_B8, ADR17, errors)
    if b8 is not None:
        for needle in ("| Bilanciamento, livelli, gamut `clip_per_channel`, asinh su `mono` o con `k = 0` (C-09) | sì | Jacobiano diagonale, come la curva per canale (§b.7) |",
                       "| Gamut `scale_common` (C-09) | sì, con blocco fra canali | mescolamento (§b.7) |"):
            if b8.count(needle) != 1:
                errors.append(f"{ADR17}: riga di §b.8 «{needle[:30]}» assente o diversa")
    b12 = section(a17, SEC_B12, ADR17, errors)
    if b12 is not None:
        ln = unique_line(errors, ADR17, b12, "Testo emendato (K0 di M3.k, punto 78")
        if ln:
            t = st["t_rgb"]
            want = [f"`t = 7` basta solo per `C·P ≤ {st['cp_ok']}` (`P ≤ {st['p_ok_rgb']}` in `rgb`)",
                    f"non basta per `C·P ≥ {st['cp_fail']}` (`P ≥ {st['p_fail_rgb']}` in `rgb`)",
                    f"`t = {t_text(t[64])}` con `P = 64`, `t = {t_text(t[256])}` con `P = 256`, `t = {t_text(t[1024])}` con `P = 1024`",
                    "condizione sufficiente: `t ≥ 7` con `n·2·φ(t)/t ≤ 10⁻⁶`", "più piccolo multiplo di 0,01 che soddisfa la condizione (scelta del protocollo di M3.k)"]
            for needle in want:
                if needle not in ln:
                    errors.append(f"{ADR17}: §b.12, emendamento di K0 senza «{needle}»")
        vline = unique_line(errors, ADR17, b12, "| T-M3C-VAR-11 |")
        if vline and "gamut `scale_common`" not in vline:
            errors.append(f"{ADR17}: la riga di T-M3C-VAR-11 non nomina il gamut `scale_common`")
    b4 = section(read(ADR09), SEC_B4, ADR09, errors)
    if b4 is not None:
        ln = unique_line(errors, ADR09, b4, "| C-09 |")
        if ln:
            for needle in ("K0 di M3.k, L6 = R-B, punto 78", "`__float128` (113 bit di significando)",
                           f"{24 + 53} bit di significando", "64 del `long double`"):
                if needle not in ln:
                    errors.append(f"{ADR09}: riga C-09 senza «{needle}»")


DECISIONS = {"L1": "A", "L2": "A", "L3": "A", "L4": "A", "L5": "A", "L6": "A1 e R-B", "L7": "A", "L8": "A", "L9": "A",
             "L10": "A", "L11": "A", "L12": "A", "L13": "D", "L14": "A", "L15": "A", "L16": "A", "L17": "A", "L18": "A",
             "L19": "A"}


def check_lacune(errors, st):
    text = read(LACUNE)
    for lid, opt in DECISIONS.items():
        start = text.find(f"## {lid}. ")
        if start < 0:
            errors.append(f"{LACUNE}: manca la sezione {lid}")
            continue
        nxt = text.find("\n## ", start + 4)
        sec = text[start:nxt if nxt > 0 else len(text)]
        if not re.search(rf"\*\*Esito: DECISA: {re.escape(opt)}\*\*, coordinatore, punt[oi] (?:42 e )?78", sec):
            errors.append(f"{LACUNE}: {lid} senza «Esito: DECISA: {opt}, coordinatore, punto 78»")
    if "Stato: **DECISE**" not in text:
        errors.append(f"{LACUNE}: lo stato in testa non è DECISE")
    if re.search(r"`tmp/", text):
        errors.append(f"{LACUNE}: riferimento a un file sotto tmp/")
    kst = section(text, "## Stop e costanti introdotti da K0", LACUNE, errors)
    if kst is not None:
        rows = table_rows(kst, r"`[A-Za-z_]+`")
        for name, val in (("`F_t`", F_T), ("`R_rep`", R_REP), ("`HB_k`", HB_K), ("`D`", D_BUF)):
            if name not in rows or rows[name][0] != fmt(val):
                errors.append(f"{LACUNE}: costante {name} assente o diversa da {fmt(val)} nella tabella di K0")
    start = text.find("## L10. ")
    sec = text[start:text.find("\n## ", start + 4)]
    for needle in (f"`Q(7) ≤ {sci(st['q7u'], 4, True)}`", f"`N = {fmt(st['n_a'])}`", f"`N = {fmt(st['n_b'])}`",
                   f"falso rifiuto ≤ `{sci(st['fr_a'], 3, True)}`", f"falso rifiuto ≤ `{sci(st['fr_b'], 3, True)}`",
                   f"`Q(3,5) ≥ {sci(st['q35'], 4, False)}`", f"≤ `{sci(st['miss'], 2, True)}`",
                   f"`N ≥ {fmt(st['n_min'])}`", f"`P ≥ {st['p_min']}`"):
        if needle not in sec:
            errors.append(f"{LACUNE}: L10 senza «{needle}»")


def run_trace(args):
    """Esegue tools/trace.py come processo (nessun import degli script del progetto) e restituisce le righe dell'uscita."""
    cmd = [sys.executable, "-S", os.path.join(ROOT, "tools", "trace.py")] + args
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=120)
    except (OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"m3k_conti: trace.py {' '.join(args)} non eseguibile: {exc}")
    return res.returncode, [ln.strip() for ln in res.stdout.splitlines() if ln.strip()], res.stderr.strip()


def expand_ids(cell):
    out = []
    prefix = None
    for part in re.split(r",\s*", cell):
        part = part.strip()
        mm = re.fullmatch(r"(T-[A-Z0-9-]+?-)(\d{2})…(\d{2})", part)
        if mm:
            out += [f"{mm.group(1)}{i:02d}" for i in range(int(mm.group(2)), int(mm.group(3)) + 1)]
            prefix = mm.group(1)
            continue
        mm = re.match(r"(T-[A-Z0-9-]+-)(\d{2})\b", part)
        if mm:
            out.append(mm.group(1) + mm.group(2))
            prefix = mm.group(1)
            continue
        mm = re.match(r"(\d{2})\b", part)
        if mm and prefix:
            out.append(prefix + mm.group(1))
    return out


def plan_tables(errors):
    text = read(PLAN)
    try:
        a = text.index("**Da aggiungere alla matrice**")
        b = text.index("**Tabella ID → test → unità**")
        c = text.index("- **Fixture**", b)
    except ValueError as exc:
        sys.exit(f"m3k_conti: tabelle del piano non trovate: {exc}")
    new_ids = re.findall(r"^\| (T-M3K-[A-Z0-9]+-\d{2}) \|", text[a:b], re.M)
    mapping = {}
    for ln in text[b:c].splitlines():
        mm = re.match(r"^\| (F-POST-02\.a|F-POST-04\.a|F-POST-06\.a\.1|G-NOISE-NL|C-09|ADR-10|ADR-09\.b|D-09\.b|M3\.k) \| (.+) \| ([^|]+) \|$", ln)
        if mm:
            mapping[mm.group(1)] = expand_ids(mm.group(2))
    return text, new_ids, mapping


def check_plan_k3(errors, text, st):
    k3 = section(text, "### K3. Protocollo preregistrato", PLAN, errors)
    if k3 is None:
        return
    t = st["t_rgb"]
    for needle in (f"`C·P ≤ {st['cp_ok']}`", f"`P ≤ {st['p_ok_rgb']}` in `rgb`", f"`P ≥ {st['p_fail_rgb']}` in `rgb`",
                   f"`t = {t_text(t[64])}` con `P = 64`, `t = {t_text(t[256])}` con `P = 256`, `t = {t_text(t[1024])}` con `P = 1024`",
                   f"`Q(7) ≤ {sci(st['q7u'], 4, True)}`", f"`N = {fmt(st['n_a'])}`, falso rifiuto ≤ `{sci(st['fr_a'], 3, True)}`",
                   f"`Q(3,5) ≥ {sci(st['q35'], 4, False)}`", f"≤ {sci(st['miss'], 2, True)}`",
                   f"`N ≥ {fmt(st['n_min'])}`, cioè `P ≥ {st['p_min']}`",
                   f"`N = {fmt(st['n_b'])}`, falso rifiuto ≤ `{sci(st['fr_b'], 3, True)}`"):
        if needle not in k3:
            errors.append(f"{PLAN}: K3 senza «{needle}»")


def check_plan_matrix_tsv(errors, st):
    text, new_ids, mapping = plan_tables(errors)
    check_plan_k3(errors, text, st)
    if len(new_ids) != 28:
        errors.append(f"{PLAN}: la tabella «Da aggiungere alla matrice» ha {len(new_ids)} ID invece di 28")
    if "Stato: **PLANNED**, K0 scritta" not in text:
        errors.append(f"{PLAN}: lo stato non dichiara K0 scritta")
    k0 = section(text, "### K0. Decisioni ed emendamenti", PLAN, errors)
    if k0 is not None and "Stato: scritta, in attesa di review." not in k0:
        errors.append(f"{PLAN}: la sezione K0 non porta lo stato")
    funcs = "`asinh`, `exp`, `sinh`, `asin`, `log1p`"
    for prefix in ("  - `third_party/` senza libreria matematica", "- OK9.", "- Libreria (K2a"):
        ln = unique_line(errors, PLAN, text, prefix)
        if ln and (funcs not in ln or "`log`, `sin`, `cos`" not in ln):
            errors.append(f"{PLAN}: la riga «{prefix.strip()}» non nomina le otto funzioni del punto 103")
    if re.search(r"`tmp/(?:m3k-num|audit-core-math)", text):
        errors.append(f"{PLAN}: riferimento a un file di note sotto tmp/")
    msec = section(read(MATRIX), SEC_MATRIX, MATRIX, errors) or ""
    for tid in new_ids + ["T-FBK-01 (parte M3.k)"]:
        if len(re.findall(rf"^\| {re.escape(tid)} \|", msec, re.M)) != 1:
            errors.append(f"{MATRIX}: {tid} assente o ripetuto nella sezione M3.k")
    tsv_rows = {}
    for ln in read(TSV).splitlines():
        if ln.startswith("#") or not ln.strip():
            continue
        cells = ln.split("\t")
        if len(cells) != 3:
            errors.append(f"{TSV}: riga con {len(cells)} colonne invece di 3: «{ln[:40]}»")
            continue
        if cells[0] in tsv_rows:
            errors.append(f"{TSV}: ID ripetuto {cells[0]}")
        tsv_rows[cells[0]] = [t for t in cells[1].split(",") if t]
    rc, universe, err = run_trace(["ids", "--stage", "M3"])
    if rc != 0:
        sys.exit(f"m3k_conti: trace.py ids --stage M3 fallito: {err}")
    rc, stage_k, err = run_trace(["ids", "--stage", "M3.k"])
    if rc != 0:
        sys.exit(f"m3k_conti: trace.py ids --stage M3.k fallito: {err}")
    universe = set(universe)
    need = set()
    for i in stage_k:
        rc, cl, err = run_trace(["prereqs", i])
        if rc != 0:
            sys.exit(f"m3k_conti: trace.py prereqs {i} fallito: {err}")
        need |= (set(cl) & universe) | {i}
    if len(need - set(stage_k)) != 44:
        errors.append(f"m3k_conti: la chiusura a stadio M3 ha {len(need - set(stage_k))} ID invece dei 44 del piano")
    for i in tsv_rows:
        if i not in universe:
            errors.append(f"{TSV}: ID fuori dall'universo M3 del registro: {i}")
    for i in sorted(need):
        if i not in tsv_rows:
            errors.append(f"{TSV}: manca la riga dell'ID {i}")
    for rid, ids in mapping.items():
        have = set(tsv_rows.get(rid, []))
        missing = [t for t in ids if t not in have]
        if missing:
            errors.append(f"{TSV}: la riga {rid} non contiene {missing}")
    for tid in new_ids:
        if not any(tid in v for v in tsv_rows.values()):
            errors.append(f"{TSV}: {tid} non compare in nessuna riga")
    sh = read(CHECK_SH)
    if sh.count('"M3.k:tests/trace/M3k.tsv:trace-check-m3k.txt"') != 1:
        errors.append(f"{CHECK_SH}: la voce M3.k del ciclo delle mappe manca o è ripetuta")


def check_all(m, st):
    errors = []
    check_adr06(errors, m)
    check_contracts(errors, st)
    check_lacune(errors, st)
    check_plan_matrix_tsv(errors, st)
    return errors


def main(argv):
    m = model()
    st = stats()
    for line in report(m, st):
        print(line)
    if "--print" in argv:
        return
    errors = check_all(m, st)
    if errors:
        sys.exit("m3k_conti:\n" + "\n".join(errors))
    print("m3k_conti: tutti i valori coincidono")


if __name__ == "__main__":
    try:
        main(sys.argv)
    except Exception as e:  # diagnosi su stderr, mai un'eccezione non gestita
        sys.exit(f"m3k_conti: errore inatteso: {type(e).__name__}: {e}")
