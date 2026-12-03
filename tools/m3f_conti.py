"""Conti di M3.f in aritmetica razionale e intera: soglie dei criteri S, iterazioni della stima robusta, piano di memoria.

Uso: python3 -S tools/m3f_conti.py            controlla ogni numero scritto nei documenti e stampa i conti
     python3 -S tools/m3f_conti.py --print    stampa i conti senza confronto
Uscita 0 se ogni valore atteso coincide con il calcolato e ogni documento citato contiene i valori; altrimenti la
diagnosi su stderr e uscita non nulla.

Ogni numero che i testi citano è cercato nei documenti nella forma scritta (virgola decimale, spazi nelle migliaia),
generata dal valore calcolato. Documenti che citano i numeri: docs/decisions/M3f-lacune.md (L4, L6), docs/contracts/ADR-06-budget-scheduler.md
(Estensione M3.f), docs/contracts/C-05-registrazione.md (numeri marcati «(V)»). Ogni costante del modello di memoria è un limite, non una misura: la conferma l'unità che la usa.
"""

import math
import os
import re
import sys
from fractions import Fraction as Fr

ALPHA = Fr(1, 1000)
M_STAT = 6
LEVEL = ALPHA / M_STAT
LEVEL_HALF = ALPHA / (2 * M_STAT)
ETA = ALPHA / (2 * M_STAT)
VERSIONS = 2          # versioni del protocollo, eta_v = eta / V
FIELDS = 10           # campi P, un limite di U_3 per campo a livello eta_v / P
ETA_FIELD = ETA / VERSIONS / FIELDS
R_FIELD = 6600        # realizzazioni di sviluppo per campo
KP = 1000
PI0 = Fr(5, 100)


def binom_terms(n, p):
    q = 1 - p
    t = q**n
    terms = [t]
    for k in range(1, n + 1):
        t = t * Fr(n - k + 1, k) * p / q
        terms.append(t)
    return terms


def upper_tail(n, p, c):
    return sum(binom_terms(n, p)[c:], Fr(0))


def crit(n, p, level):
    """Il più piccolo c con P(Bin(n, p) >= c) <= level, e la coda."""
    terms = binom_terms(n, p)
    tail = Fr(0)
    c = n + 1
    for k in range(n, -1, -1):
        if tail + terms[k] > level:
            break
        tail += terms[k]
        c = k
    return c, tail


def cp_upper_zero(eta, r):
    """Limite superiore di Clopper-Pearson di livello 1 - eta con zero eventi su r prove: 1 - eta^(1/r)."""
    return 1 - math.exp(math.log(float(eta)) / r)


def runs_for_zero(eta, u):
    """Prove minime perché il limite con zero eventi sia <= u."""
    return math.ceil(math.log(float(eta)) / math.log1p(-float(u)))


def n_iterations(m, k_rho, delta, beta_r):
    """N(M) = ceil(ln beta_R / ln(1 - (1 - delta) C(k_rho, 3) / M)); None fuori dal dominio."""
    if m == 0:
        return None
    x = (1 - delta) * math.comb(k_rho, 3) / m
    if x >= 1:
        return None
    return math.ceil(math.log(float(beta_r)) / math.log1p(-float(x)))


def statistics():
    out = {}
    for b in (Fr(0), Fr(3, 1000), Fr(1, 200)):
        c, tail = crit(KP, PI0 + b, LEVEL_HALF)
        out[("c", b)] = c
        out[("tail", b)] = tail
    c83 = out[("c", Fr(3, 1000))]
    for pi1 in (Fr(12, 100), Fr(10, 100)):
        out[("miss", pi1)] = 1 - upper_tail(KP, pi1, c83)
    for r in (5000, R_FIELD, 10000):
        out[("u3", r)] = cp_upper_zero(ETA_FIELD, r)
    # Con i termini analitici di E1 ed E2 sotto 11/10000, U_3 deve restare sotto 19/10000 per rispettare b_max = 3/1000.
    out["r_for_b"] = runs_for_zero(ETA_FIELD, Fr(19, 10000))
    out["r_form_a"] = runs_for_zero(ETA, LEVEL_HALF / KP)
    # Dominanza: una somma di Bernoulli indipendenti con p_r <= p è dominata da Bin(n, p).
    ps = [Fr(1, 10), Fr(3, 100), Fr(7, 100), Fr(1, 20)]
    dist = [Fr(1)]
    for p in ps:
        new = [Fr(0)] * (len(dist) + 1)
        for k, v in enumerate(dist):
            new[k] += v * (1 - p)
            new[k + 1] += v * p
        dist = new
    pm = max(ps)
    out["dominance"] = all(sum(dist[c:], Fr(0)) <= upper_tail(len(ps), pm, c) for c in range(len(ps) + 1))
    # TRI-02: una coppia per realizzazione, binomiale esatta a alpha/m.
    c_t, tail_t = crit(3000, Fr(1, 10**4), LEVEL)
    out["tri02_et_c"], out["tri02_et_tail"] = c_t, tail_t
    out["tri02_et_miss"] = 1 - upper_tail(3000, Fr(3, 1000), c_t)
    c_h, tail_h = crit(3000, Fr(1, 1000), LEVEL)
    out["tri02_eh_c"], out["tri02_eh_tail"] = c_h, tail_h
    out["tri02_eh_miss"] = 1 - upper_tail(3000, Fr(6, 1000), c_h)
    # Iterazioni della stima robusta (k_rho = 6, delta = 1/2, beta_R = 1e-6).
    for m in (0, 10, 20, 100, 10000):
        out[("N", m)] = n_iterations(m, 6, Fr(1, 2), Fr(1, 10**6))
    for kk in (1000, 3000):
        out[("hoeffding", kk)] = (math.sqrt(math.log(M_STAT / float(ALPHA)) / (2 * kk))
                                  + math.sqrt(math.log(1 / 1e-3) / (2 * kk)))
    per_h = Fr(1, 10**6) + Fr(1, 10**4) / Fr(1, 2) + Fr(1, 1000)
    out["amb_per_h"] = per_h
    out["amb_two"] = 2 * per_h
    return out


# Piano di memoria del job della registrazione (ADR-06, Estensione M3.f). Costanti: limiti, non misure.
Q_MIN = 16        # byte minimi di una stella nel documento canonico (limite sul numero di stelle: N <= R / Q_MIN)
Q_STAR = 80       # stella di registrazione in memoria
Q_SEL = 96        # stella selezionata (coordinate, covarianza, flusso, identificativo, flag)
Q_TRI = 96        # triangolo con indici dei vertici, invarianti, segno, tolleranze e indice di ricerca
Q_PAIR = 16       # coppia di triangoli (due indici, permutazione dei vertici)
H_N = 3           # ipotesi tenute: migliore, migliore distinta, corrente
Q_MATCH = 8       # corrispondenza (due indici u32)
Q_CAND = 16       # candidata del consenso (d2 f64, due indici u32; C-05 §6.3.4)
Q_OUT = 512       # byte di JSON canonico di report per corrispondenza
O_0 = 2**20       # documenti fissi
MARGIN = 2**20    # margine M come in R3.1
P_MAX = 6         # parametri del modello più grande della lista


def plan(k, pairs_max, p, bytes_ref, bytes_frame):
    r_in = 160 * (bytes_ref + bytes_frame)
    n_a, n_b = bytes_ref // Q_MIN, bytes_frame // Q_MIN
    stars = Q_STAR * (n_a + n_b)
    sel = 2 * k * Q_SEL
    c3 = k * (k - 1) * (k - 2) // 6
    tri = 2 * c3 * Q_TRI
    pair = pairs_max * Q_PAIR
    hyp = H_N * (8 * (p + p * p) + Q_MATCH * k)
    sets = 2 * k * Q_MATCH
    fit = 8 * k * (4 * p + 10)
    cand = k * k * Q_CAND
    out = k * Q_OUT + O_0
    shared = r_in + stars + sel + tri + pair + hyp + sets + fit + cand + out + MARGIN
    return {"r_in": r_in, "stars": stars, "sel": sel, "tri": tri, "pair": pair, "hyp": hyp, "sets": sets,
            "fit": fit, "cand": cand, "out": out, "c3": c3, "s_min": shared}


CASES = [
    # nome, k, pairs_max, p, bytes_ref, bytes_frame
    ("fa", 100, 2**20, 6, 2**18, 2**18),
    ("fc", 200, 2**20, 6, 2**18, 2**18),
    ("fe", 100, 2**20, 2, 2**18, 2**18),
    ("fg", 30, 2**16, 4, 2**16, 2**16),
]



def memory():
    return {name: plan(k, mp, p, br, bf) for (name, k, mp, p, br, bf) in CASES}


def fmt(x):
    return f"{x:,}".replace(",", " ")


def report(stats, mem):
    lines = []
    for b in (Fr(0), Fr(3, 1000), Fr(1, 200)):
        lines.append(f"b_max={b} c={stats[('c', b)]} coda={float(stats[('tail', b)]):.3e}")
    for pi1 in (Fr(12, 100), Fr(10, 100)):
        lines.append(f"potenza pi1={pi1} P(non rilevata)={float(stats[('miss', pi1)]):.3e}")
    for r in (5000, R_FIELD, 10000):
        lines.append(f"U3 R={r} per campo (eta/(2P)=1/240000, zero eventi)={stats[('u3', r)]:.3e}")
    lines.append(f"R minimo per campo per b_max=3/1000 con termini analitici 11/10000: {stats['r_for_b']}")
    lines.append(f"forma (a): R di sviluppo >= {stats['r_form_a']}")
    lines.append(f"dominanza verificata: {stats['dominance']}")
    lines.append(f"TRI-02 eps_t=1e-4: c={stats['tri02_et_c']} coda={float(stats['tri02_et_tail']):.3e} "
                 f"P(non rilevata, 3e-3)={float(stats['tri02_et_miss']):.3e}")
    lines.append(f"TRI-02 eps_h=1e-3: c={stats['tri02_eh_c']} coda={float(stats['tri02_eh_tail']):.3e} "
                 f"P(non rilevata, 6e-3)={float(stats['tri02_eh_miss']):.3e}")
    for m in (0, 10, 20, 100, 10000):
        lines.append(f"N(M={m})={stats[('N', m)]}")
    lines.append(f"ambiguità per ipotesi={stats['amb_per_h']} due ipotesi={float(stats['amb_two']):.4e}")
    for name, v in mem.items():
        lines.append(f"{name}: " + ", ".join(f"{key}={fmt(val)}" for key, val in v.items()))
    return lines


def tail_comb(n, p, c):
    """Coda binomiale per somma diretta dei termini comb(n, k) p^k q^(n-k): calcolo indipendente dalla ricorrenza."""
    q = 1 - p
    return sum((math.comb(n, k) * p**k * q ** (n - k) for k in range(c, n + 1)), Fr(0))


def sci(x, digits):
    """Notazione dei testi: 5,87·10⁻⁵ (mantissa con la virgola, esponente in apice)."""
    exp = math.floor(math.log10(abs(x)))
    mant = round(x / 10**exp, digits - 1)
    if mant >= 10:
        mant, exp = mant / 10, exp + 1
    sup = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")
    return f"{mant:.{digits - 1}f}".replace(".", ",") + "·10" + str(exp).translate(sup)


def cite(v):
    return fmt(v) if v >= 10000 else str(v)


EXPECT_STATS = {
    ("c", Fr(0)): 79,
    ("c", Fr(3, 1000)): 83,
    ("c", Fr(1, 200)): 85,
    "dominance": True,
    "tri02_et_c": 5,
    "tri02_eh_c": 12,
    ("N", 0): None,
    ("N", 10): None,
    ("N", 20): 20,
    ("N", 100): 132,
    ("N", 10000): 13809,
    "amb_per_h": Fr(1201, 10**6),
    "amb_two": Fr(2402, 10**6),
}

LACUNE = "docs/decisions/M3f-lacune.md"
C05 = "docs/contracts/C-05-registrazione.md"
ADR06 = "docs/contracts/ADR-06-budget-scheduler.md"
SECTION = "## Estensione M3.f"

# Termini del piano di memoria citati nel testo di ADR-06: caso -> (inizio della riga che li dichiara, termini).
CITED_TERMS = {
    "fa": ("Calcolata con", [("R_in", "r_in"), ("STARS", "stars"), ("SEL", "sel"), ("C3", "c3"), ("TRI", "tri"),
                             ("PAIR", "pair"), ("HYP", "hyp"), ("SETS", "sets"), ("FIT", "fit"), ("CAND", "cand"),
                             ("OUT", "out"), ("S_min", "s_min")]),
    "fc": ("- `K` = 200:", [("C3", "c3"), ("TRI", "tri"), ("SEL", "sel"), ("HYP", "hyp"), ("SETS", "sets"),
                            ("FIT", "fit"), ("CAND", "cand"), ("OUT", "out"), ("S_min", "s_min")]),
    "fe": ("- `p` = 2", [("HYP", "hyp"), ("FIT", "fit"), ("S_min", "s_min")]),
    "fg": ("- `K` = 30,", [("R_in", "r_in"), ("STARS", "stars"), ("C3", "c3"), ("TRI", "tri"), ("PAIR", "pair"),
                           ("CAND", "cand"), ("S_min", "s_min")]),
}

BUDGET_WIDE = 209715200


def table_expect(mem):
    """Righe fa..fr: (B atteso, sottostringhe attese nella colonna Atteso)."""
    sm = {k: mem[k]["s_min"] for k in mem}
    peak = f"`peak` {fmt(sm['fa'])}"
    exp = {}
    for ok, bad, key in (("fa", "fb", "fa"), ("fc", "fd", "fc"), ("fe", "ff", "fe"), ("fg", "fh", "fg")):
        exp[ok] = (sm[key], [f"`peak` {fmt(sm[key])}"])
        exp[bad] = (sm[key] - 1, [f"`minimum_feasible_bytes` {fmt(sm[key])}"])
    exp["fi"] = (BUDGET_WIDE, [peak, "nessuno stop"])
    for name in "jklmnopqr":
        exp["f" + name] = (BUDGET_WIDE, ["stop `invalid_input`, `resources.planner_input`"])
    return exp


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


def lines_with(text, marker):
    return [ln for ln in text.splitlines() if marker in ln]


def line_needles(stats):
    """(documento, marcatore della riga, ago): l'ago compare una volta nella riga che lo dichiara."""
    n = []
    b_line = "- (b) **Forma per realizzazione**"
    for b in (Fr(0), Fr(3, 1000), Fr(1, 200)):
        n.append((LACUNE, b_line, f"`c = {stats[('c', b)]}` (coda `{sci(float(stats[('tail', b)]), 3)}`)"))
    n.append((LACUNE, b_line, sci(float(stats[("miss", Fr(12, 100))]), 2)))
    n.append((LACUNE, b_line, sci(float(stats[("miss", Fr(10, 100))]), 2)))
    for r in (5000, R_FIELD, 10000):
        n.append((LACUNE, b_line, f"`{sci(stats[('u3', r)], 3)}` con `R = {cite(r)}`"))
    n.append((LACUNE, b_line, f"chiede `R = {R_FIELD}` realizzazioni"))
    n.append((LACUNE, b_line, f"il minimo è {stats['r_for_b']}"))
    n.append((LACUNE, b_line, f"({fmt(R_FIELD * FIELDS)} con `P = {FIELDS}`"))
    n.append((LACUNE, "- (a) Statistica aggregata", fmt(stats["r_form_a"])))
    tri_line = "- Minorante di `c(H)`"
    n.append((LACUNE, tri_line, f"`c = {stats['tri02_et_c']}` (coda `{sci(float(stats['tri02_et_tail']), 3)}`)"))
    n.append((LACUNE, tri_line, f"`{sci(float(stats['tri02_et_miss']), 2)}`"))
    n.append((LACUNE, tri_line, f"{stats[('hoeffding', 3000)]:.3f}".replace(".", ",")))
    n_line = "- Formula: `N(M)"
    for m in (20, 100, 10000):
        n.append((LACUNE, n_line, f"`M = {fmt(m)}` → `N = {fmt(stats[('N', m)])}`"))
    ex = "  - Esempio (frazioni"
    n.append((LACUNE, ex, "`1201/10⁶`"))
    n.append((LACUNE, ex, f"`{sci(float(stats['amb_two']), 4)}`"))
    n.append((LACUNE, ex, f"`c = {stats['tri02_eh_c']}` (coda `{sci(float(stats['tri02_eh_tail']), 3)}`)"))
    n.append((LACUNE, ex, f"`{sci(float(stats['tri02_eh_miss']), 2)}`"))
    return n


def check(stats, mem, root):
    errors = []
    for key, want in EXPECT_STATS.items():
        if stats[key] != want:
            errors.append(f"{key}: atteso {want}, calcolato {stats[key]}")
    for b in (Fr(0), Fr(3, 1000), Fr(1, 200)):
        c = stats[("c", b)]
        p = PI0 + b
        if tail_comb(KP, p, c) != upper_tail(KP, p, c) or tail_comb(KP, p, c) > LEVEL_HALF:
            errors.append(f"coda b_max={b}: somma diretta e ricorrenza non coincidono o superano il livello")
        if tail_comb(KP, p, c - 1) <= LEVEL_HALF:
            errors.append(f"c non minimo per b_max={b}")
    if stats["r_for_b"] > R_FIELD or stats[("u3", R_FIELD)] > 0.0019:
        errors.append(f"R per campo {R_FIELD} non basta: minimo {stats['r_for_b']}, U3 {stats[('u3', R_FIELD)]}")
    if not 0.071 <= stats[("hoeffding", 3000)] <= 0.073:
        errors.append(f"Hoeffding K=3000: calcolato {stats[('hoeffding', 3000)]}")
    written = [83886080, 2621440, 19200, 31046400, 16777216, 3408, 1600, 27200, 160000, 1099776, 1048576]
    if sum(written) != mem["fa"]["s_min"]:
        errors.append(f"somma dei termini scritti per fa: {sum(written)} invece di {mem['fa']['s_min']}")
    texts = {}
    for rel in (LACUNE, ADR06):
        with open(os.path.join(root, rel), encoding="utf-8") as f:
            texts[rel] = f.read()
    sec = section(texts[ADR06], SECTION, ADR06, errors)
    if sec is None:
        return errors
    for rel, marker, needle in line_needles(stats):
        hits = lines_with(texts[rel], marker)
        if len(hits) != 1:
            errors.append(f"{rel}: la riga «{marker}» compare {len(hits)} volte invece di 1")
        elif hits[0].count(needle) != 1:
            errors.append(f"{rel}: «{needle}» compare {hits[0].count(needle)} volte nella riga «{marker}»")
    # Termini del piano, nella riga che li dichiara.
    for name, (marker, terms) in CITED_TERMS.items():
        hits = [ln for ln in sec.splitlines() if ln.startswith(marker)]
        if len(hits) != 1:
            errors.append(f"{ADR06}: la riga «{marker}» compare {len(hits)} volte")
            continue
        for label, key in terms:
            rx = rf"`{label}` = (?:[^;,]*= )?{re.escape(cite(mem[name][key]))}(?!\d)(?! \d{{3}})"
            if not re.search(rx, hits[0]):
                errors.append(f"{ADR06}: «{label}» di {name} non vale {cite(mem[name][key])} nella riga «{marker}»")
    # Tabella fa..fr, cella per cella.
    rows = {}
    for ln in sec.splitlines():
        m = re.match(r"^\| (f[a-r]) \| (.*?) \| (.*?) \| (.*) \|$", ln)
        if m:
            rows[m.group(1)] = (m.group(2).strip(), m.group(4).strip())
    for name, (want_b, want_att) in table_expect(mem).items():
        if name not in rows:
            errors.append(f"{ADR06}: manca la riga {name} della tabella")
            continue
        got_b, got_att = rows[name]
        if got_b != fmt(want_b):
            errors.append(f"{ADR06}: riga {name}, B = «{got_b}» invece di «{fmt(want_b)}»")
        for sub in want_att:
            if sub not in got_att:
                errors.append(f"{ADR06}: riga {name}, Atteso senza «{sub}»")
    if len(rows) != 18:
        errors.append(f"{ADR06}: righe fa..fr trovate {len(rows)} invece di 18")
    return errors


# Ricetta di riferimento R-REF di C-05 §9.2 (valori usati nei conti dei numeri «(V)»).
RREF = {"K": 30, "k_min": 8, "rho": Fr(3, 4), "t": Fr(11, 2), "beta_r": Fr(1, 10**6), "delta": Fr(1, 2),
        "eps_t": Fr(1, 10**4), "eps_h": Fr(1, 1000), "pairs_max": 2**16, "d2": 300, "s2_max": 4, "p_c": 6}


def splitmix64(seed, n):
    mask = 2**64 - 1
    s, out = seed, []
    for _ in range(n):
        s = (s + 0x9E3779B97F4A7C15) & mask
        z = s
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & mask
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & mask
        out.append(z ^ (z >> 31))
    return out


def f_tail(d1, d2, f):
    """P(F(d1, d2) > f) in razionali, d1 e d2 pari: somma binomiale chiusa (C-05 §6.5)."""
    a, b = d1 // 2, d2 // 2
    x = Fr(d1) * f / (d2 + d1 * f)
    return sum((math.comb(a + b - 1, j) * x**j * (1 - x) ** (a + b - 1 - j) for j in range(a)), Fr(0))


def dec(x, digits):
    return f"{x:.{digits}f}".replace(".", ",")


def c05_numbers():
    """(numero calcolato, ago come appare nel contratto): ogni ago deve comparire una volta sola in C-05."""
    k_max = 3
    while math.comb(k_max + 1, 3) <= 2**32 - 1:
        k_max += 1
    q = 2 * math.log(3 / float(RREF["eps_t"]))
    words = splitmix64(0, 3)
    k_rho = -((-RREF["rho"] * RREF["k_min"]).numerator // (RREF["rho"] * RREF["k_min"]).denominator)
    n_star = n_iterations(RREF["pairs_max"], k_rho, RREF["delta"], RREF["beta_r"])
    ratio = math.log(float(RREF["beta_r"])) / math.log1p(-float((1 - RREF["delta"]) * math.comb(k_rho, 3)) / RREF["pairs_max"])
    pi_a = 2 * (RREF["beta_r"] + RREF["eps_t"] / RREF["delta"] + RREF["eps_h"])
    f_q = 10 * (0.05 ** -0.1 - 1)
    chi6 = math.exp(-25) * (1 + 25 + 312.5)
    e1 = RREF["K"] * math.exp(-float(RREF["t"]) ** 2 / 2)
    mem = memory()
    nu_min = 2 * k_rho - RREF["p_c"]
    factor = (1 + 1 / RREF["rho"]) * RREF["p_c"]
    d2_tail = f_tail(RREF["p_c"], nu_min, Fr(RREF["d2"]) / factor)
    t2_eff = RREF["s2_max"] * RREF["t"] ** 2
    n_poly = 24
    needles = [
        f"`3 ≤ K ≤ {k_max}`",
        f"C({k_max},3) = {math.comb(k_max, 3)} (V)",
        f"`q_t` = {dec(q, 4)}, `√q_t` = {dec(math.sqrt(q), 4)} (V)",
        "le prime tre parole sono " + ", ".join(f"`0x{w:016x}`" for w in words),
        "`τ = " + str(2**64 % 3) + "` per `M = 3`, `τ = " + str(2**64 % 65536) + "` per `M = 65536`, `τ = "
        + str(2**64 % 1000) + "` per `M = 1000`",
        f"`N*` = {n_star} (V)",
        f"`= {int(pi_a * 10**6)}/10⁶` (V)",
        f"= {dec(f_q, 4)}.",
        f"= {sci(chi6, 5)}.",
        f"= {sci(e1, 5)};",
        f"(`k_ρ` = {k_rho}, V)",
        f"`S_min` = {fmt(mem['fa']['s_min'])}.",
        f"`q_s` = {dec(RREF['s2_max'] * q, 4)} (V)",
        f"`s2_max · t²` = {t2_eff}, V",
        f"{n_poly * math.comb(n_poly, 3)} per `n` = {n_poly} (V)",
        f"`ν_min = 2k_ρ − p_c` = {nu_min}",
        f"`ν ≥ 2k_min − p_c` = {2 * RREF['k_min'] - RREF['p_c']}",
        f"`P({factor}·F({RREF['p_c']}, {nu_min}) > {RREF['d2']})` = {sci(float(d2_tail), 5)} (V)",
    ]
    errors = []
    if k_max != 2954:
        errors.append(f"K massimo {k_max} invece di 2954")
    if abs(ratio - round(ratio)) < 1e-6:
        errors.append(f"N* vicino a un intero ({ratio}): il conto in virgola mobile non decide")
    if pi_a * 10**6 != int(pi_a * 10**6):
        errors.append("pi_A non intero in milionesimi")
    if d2_tail > Fr(1, 1000):
        errors.append(f"distinct_d2: coda {float(d2_tail)} oltre 1e-3")
    if t2_eff.denominator != 1:
        errors.append("s2_max t^2 non intero")
    if f_tail(2, 20, Fr(34928, 10000)) <= Fr(5, 100) or f_tail(2, 20, Fr(34929, 10000)) > Fr(5, 100):
        errors.append("quantile 0,95 di F(2, 20) non fra 3,4928 e 3,4929")
    if k_rho != 6:
        errors.append(f"k_rho {k_rho} invece di 6")
    return needles, errors


def check_c05(root):
    needles, errors = c05_numbers()
    with open(os.path.join(root, C05), encoding="utf-8") as f:
        text = f.read()
    for nd in needles:
        if text.count(nd) != 1:
            errors.append(f"{C05}: «{nd}» compare {text.count(nd)} volte invece di 1")
    return errors


def main(argv):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    stats = statistics()
    mem = memory()
    for line in report(stats, mem):
        print(line)
    if "--print" in argv:
        return
    errors = check(stats, mem, root) + check_c05(root)
    if errors:
        sys.exit("m3f_conti:\n" + "\n".join(errors))
    print("m3f_conti: tutti i valori coincidono")


if __name__ == "__main__":
    try:
        main(sys.argv)
    except Exception as e:  # diagnosi su stderr, mai un'eccezione non gestita
        sys.exit(f"m3f_conti: errore inatteso: {e}")
