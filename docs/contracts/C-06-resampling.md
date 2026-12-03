# C-06: resampling e warp

Registro: C-06 (stadio M3.entry; piano attivo `ASTRO_POSTPROCESSING_PLAN_v2.2.1.md` §10.7, template a undici campi di §10.1; §8.6, §8.6.1, §8.6.2, §8.7). Deciso da ADR-17.b (§b.1, §b.4, §b.5, §b.8, §b.10); formulazione di ADR-09.b riga g; classi delle soglie della riga C-06 di ADR-09.b. Verificato da F-REG-03 (M3.g). Unità che lo implementano: G4 (trasformazione, kernel, righe), G5 (coverage, bordi, maschera), G6 (operatore puro), G7 (righe composte, per rinvio ad ADR-17.b), G11 (job, preflight, provenance); fixture e oracle G3a, G3b; protocollo G2.

Decisioni che il contratto applica (`docs/decisions/M3-interfacce.md`, «punto N»; `docs/decisions/M3g-lacune.md`, «LN»): punti 3, 4, 5, 6, 14, 16, 25, 26, 52, 76, 88, 94, 101 d, 104 d, 106 a, 108 a, 110; L1…L16. Le keyword `ASTRCONS`, `ASTRWCSS`, `ASTRWCSR`, i campi `conserved_quantity` e `wcs_status` e l'elenco chiuso delle card dipendenti dalla geometria sono di ADR-03.b §b.20; la rappresentazione del WCS, il controllo G-WCS e i codici `gwcs.*` e `wcs.artifact_*` sono di ADR-10 §w.7-§w.10; il modello di memoria del job è di ADR-06, «Estensione M3.g»; la riga `resample` della tabella delle operazioni è di ADR-03.b §b.14. Qui non si ridefiniscono. Ogni numero di questo contratto si ricalcola con `python3 -S tools/c06_conti.py`, che lo controlla nella sua cella o nella sua riga e fallisce se uno cambia.

## 1. Problema matematico

**Grandezza.** Dato un ingresso `x` (campioni di un'immagine calibrata, per piano) su una griglia di pixel e la trasformazione `T_out_to_in` che porta il centro di un pixel della griglia d'uscita nelle coordinate dell'ingresso (§2.2), si calcola `y = R x` sulla griglia d'uscita, con `R` fissata da trasformazione, kernel, politica dei bordi e maschera d'ingresso (ADR-17.b §b.5). La riga di `R` di un campione d'uscita è la sua riga nel senso di ADR-17.b §b.1 (§6.4). La varianza si propaga con `C_out = R C_in Rᵀ`: per ingressi `independent` `Var(y_p) = Σ_x r_px² v_x` e `Cov(y_p, y_q) = Σ_x r_px r_qx v_x`, che può essere negativa; per ingressi `marginal` con riferimento con le righe composte fino alle sorgenti (ADR-17.b §b.5). Interpolare il piano di varianza con il kernel del segnale (`Σ r v`) e applicare `Σ r² v` ai soli piani marginali sono vietati.

**Scena e verità.** La scena è una brillanza superficiale continua `s(u)` nelle coordinate dell'ingresso, in unità del valore del pixel per unità di area di un pixel d'ingresso. Un campione d'ingresso è l'integrale della scena sulla sua cella: `x_i = ∫_{cella i} s(u) du = g(i)`, con `g = s * box` e `box` il quadrato unitario. Il pixel d'uscita `p` ha centro `c_p = T(p)` e impronta `Ω_p = c_p + J·Q`, con `Q = [−1/2, 1/2]²` e `J` il Jacobiano costante di `T` (tutti i modelli P0 sono affini, punto 5), quindi `Ω_p` è un parallelogramma di area `|det J|`. Le due verità (L2):

| Modo | Verità del pixel `p` | Significato |
|---|---|---|
| `surface_brightness` | `b_p = (1/|det J|)·∫_{Ω_p} s(u) du` | brillanza media sull'impronta, in unità del valore di un pixel d'ingresso |
| `integrated_flux` | `F_p = ∫_{Ω_p} s(u) du = |det J|·b_p` | flusso integrato sull'impronta |

**Grandezza conservata per interpolatore.** Ogni interpolatore P0 ricostruisce `g` in un punto: `y_p^sb = Σ_i w_i(c_p) x_i ≈ g(c_p)`, che approssima `b_p` (la differenza fra la media su `Q` attorno a `c_p` e la media su `Ω_p` è il termine d'impronta, §6.3). Il modo `integrated_flux` moltiplica ogni peso della riga per `|det J|` (punto 3: senza il fattore nelle righe `Σ r² v` sbaglierebbe di `|det J|²`). La tabella vale per i quattro interpolatori:

| Interpolatore | `surface_brightness` | `integrated_flux` |
|---|---|---|
| nearest, bilineare, bicubica di Keys, Lanczos-3 | riga = pesi del kernel dopo la politica dei bordi; conserva la brillanza (media per unità di area) | riga = pesi del kernel dopo la politica dei bordi per `|det J|`; conserva il flusso integrato |

Il modo si sceglie nel nodo senza default (`conserved_quantity`, §2.4), si scrive nel campo `image.conserved_quantity` dell'uscita (`ASTRCONS`, ADR-03.b §b.20) e nella provenance. `BUNIT` resta l'unità dei pixel (`pixel_unit`).

**Coverage.** Frazione geometrica dell'area di `Ω_p` coperta da celle d'ingresso valide (§8.6.2; ADR-03.b §b.5; L4): non è la somma dei pesi né una maschera. Algoritmo esatto per parallelogrammi in §7.2.

## 2. Dominio, unità e prerequisiti

### 2.1 Coordinate pixel

Base 0 con il centro del pixel sulle coordinate intere (punto 4): il campione di colonna `i` e riga `j` ha centro `(i, j)` e copre `[i − 1/2, i + 1/2] × [j − 1/2, j + 1/2]`; `x` corre lungo `NAXIS1`, `y` lungo `NAXIS2`. Il resampling non vede mai coordinate base 1: la conversione esiste solo dentro il tipo WCS di ADR-10 (§w.2).

### 2.2 Trasformazione e direzione

L'artefatto `astro.registration.v1` di C-05 (letto dal lettore di F6 sopra il formato `json` di E4j, punti 14 e 26) pubblica `x_frame = T(F x_ref)`, `direction = frame_from_reference`, `coord_convention = base0_pixel_center_integer`, il modello e i parametri nell'ordine di C-05 §1.1, `parity` ∈ {`direct`, `mirrored`} con `F = I` oppure `F = diag(1, −1)` (punto 88). La griglia d'uscita è la griglia del frame di riferimento (punto 6); `T_out_to_in` di §8.6 è `T∘F`. Modelli ammessi (punto 5), con `L` la parte lineare e `t = (t_x, t_y)`:

| Modello | Parametri (ordine dell'artefatto) | `L` |
|---|---|---|
| `translation` | `t_x, t_y` | `I` |
| `similarity` | `a, b, t_x, t_y` | `[[a, −b], [b, a]]` |
| `affine` | `l11, l12, l21, l22, t_x, t_y` | `[[l11, l12], [l21, l22]]` |

La parte lineare composta è `M = L·F`: `M_11 = L_11`, `M_21 = L_21`, `M_12 = L_12` e `M_22 = L_22` con `direct`, `M_12 = −L_12` e `M_22 = −L_22` con `mirrored` (cambio di segno esatto). Il Jacobiano è `J = M`, costante. Omografia, euclidea e ogni altro modello: stop `resample.transform_model` (F-REG-05, M6.a). Direzione o convenzione diverse da quelle sopra, o assenti: stop `resample.transform_direction`. `parity` assente o con un valore diverso dai due: stop `resample.parity`, mai `direct` per default (NC-21).

**Dominio della trasformazione `D_T`** (controllato nel preflight dopo la lettura verificata dell'artefatto, prima di ogni calcolo, nell'ordine; §10.1): (1) parametri finiti con `|M_ij| ≤ L_max` e `|t_j| ≤ t_max`, altrimenti `resample.transform_domain` (un parametro non finito, anche una traslazione, è fuori dal dominio); (2) `det = fl(fl(M_11·M_22) − fl(M_12·M_21))`, `Ĵ = abs(det) ≥ det_min` (quindi `det ≠ 0`) e `q̂ = fl(fl(M_11² + M_12² + M_21² + M_22²)/Ĵ) ≤ q_R` (somma da sinistra, ogni quadrato arrotondato), altrimenti `resample.jacobian_degenerate`; (3) il segno di `det` è quello atteso dalla parità (positivo con `direct`, negativo con `mirrored`; C-05 §6.6 garantisce `det L > 0`), altrimenti `resample.parity`. `q̂` maggiora `κ + 1/κ` della parte lineare a meno dell'arrotondamento, come in ADR-10 §w.4.

| Costante | Valore | Motivo | Unità che la conferma | Test |
|---|---|---|---|---|
| L_max | 16 | un fattore di scala oltre 16 per asse non è un ricampionamento con interpolatore a supporto compatto; con `n_f` fissa il numero di celle dell'impronta | G4 | T-M3G-STOP-01 |
| t_max | 2^20 pixel | sedici volte `max_axis_length = 65536` (`fits.hpp:34`): oltre, i due frame non si sovrappongono | G4 | T-M3G-STOP-01 |
| det_min | 2^-8 | un pixel d'uscita più piccolo di 1/16 di pixel d'ingresso per asse non porta informazione nuova; tiene `Ĵ` e i pesi del modo flusso lontani dal sottoflusso | G4 | T-M3G-STOP-01 |
| q_R | 1024 | condizione della parte lineare: come `q_max` di ADR-10 §w.6, copre ogni anisotropia fisica con tre ordini di grandezza di margine e limita l'errore relativo di `Ĵ` (§6.2) | G4 | T-M3G-STOP-01 |
| δ_w | 2^-20 pixel | margine della finestra d'ingresso (§7.5): copre il doppio dell'errore di posizione `e_pos`, il margine delle celle `μ_c = δ_w/2` (§7.2) e gli arrotondamenti delle coordinate globali | G5, G11 | T-M3G-COV-01, T-M3G-MEM-01 |

**Posizione del centro d'uscita** (sequenza normativa, G4): per `p = (p_1, p_2)` interi, `x = fl(fl(fl(M_11·p_1) + fl(M_12·p_2)) + t_x)`, `y = fl(fl(fl(M_21·p_1) + fl(M_22·p_2)) + t_y)`. Sul dominio `D_T` con `|p_j| < 2^16` l'errore rispetto al valore esatto è al più `γ_3·(2·L_max·2^16 + t_max)`, cioè e_pos ≤ 1,05E-09 pixel (Higham, prodotto scalare a tre termini). Il metodo si valuta nella posizione effettiva `i0 + f` della coppia calcolata `(i0, f)` di §8.1, che dista dalla posizione calcolata al più `u/2` per asse; la differenza con la posizione esatta, al più `e_pos + u/2` per asse, entra nella parte E come scarto della verità (§6.2, termine `E_pos`). Una coordinata globale calcolata a partire da una posizione (`fl(c + o)` di §7.2, estremi della finestra di §7.5) ha modulo al più `X_g = 2·L_max·2^16 + t_max + L_max + 1` (maggiora anche `e_pos`, i margini della finestra e `ρ_K`) e il suo arrotondamento è al più `u·X_g`, cioè e_g ≤ 3,50E-10 pixel.

### 2.3 Ingressi ammessi e vietati

Tabella di ADR-17.b §b.8 e L10, con L16; ogni stop avviene prima di ogni calcolo, con 0 calcoli (contatore del `fault_injector`):

| Ingresso | Esito | Varianza d'uscita |
|---|---|---|
| `mono`, `rgb`, `multi_plane` (da 1 a 16 piani, punto 94 d) senza varianza | ammesso: segnale e coverage | assente, `variance_scope` assente |
| `mono`, `rgb`, `multi_plane` con `variance_scope = independent` | ammesso, per piano | `Σ r² v` per piano, `variance_scope = marginal`; `rgb`: blocco fra canali presente con valore 0 dove i due piani sono validi (ADR-17.b §b.4: ogni `rgb` con varianza prodotto da un operatore porta il blocco) |
| `mono`, `rgb` da debayer con `variance_scope = marginal` e riferimento (ADR-17.b §b.4) | ammesso | righe composte fino alle sorgenti (§6.5), `marginal`; `rgb`: blocco fra canali dalle righe composte |
| `marginal` senza riferimento (letto da file); `multi_plane` con `variance_scope = marginal` (L10: ammesso solo `independent`; nessun operatore P0 ne produce uno con riferimento) | `unsupported`, `var.marginal_input` | — |
| varianza con `variance_scope` assente (FITS importato senza `ASTRVSCP`, punto 16) | `unsupported`, `variance.scope_unknown`; mai trattata come `independent` | — |
| CFA (`layout = cfa`) | `unsupported`, `resample.cfa_input` | — |
| coverage presente (anche tutta 1) | `unsupported`, `resample.input_coverage`, sulla presenza del campo (L16; anche per la funzione pura di G6) | — |
| fase `raw` o `prestacked`; linearità `nonlinear` o `unknown` | `incompatible`, `op.phase_blocked` / `op.linearity_blocked` (riga `resample` di ADR-03.b §b.14, solo nel job) | — |

L'uscita ha lo stesso `sample_type` dell'ingresso (f32 o f64), come C-03 e ADR-06 (`out_sample_bytes` 4 o 8), e la geometria della griglia del riferimento.

### 2.4 Parametri del nodo

Tutti obbligatori e senza default; un parametro presente dove non si applica è uno stop, perché un campo ignorato sarebbe una scelta nascosta (come ADR-06).

| Parametro | Valori | Stop se assente o fuori dominio |
|---|---|---|
| `interpolator` | `nearest`, `bilinear`, `bicubic_keys_a-0.5`, `lanczos3_table` | `resample.param.interpolator` |
| `border_policy` | `invalidate`, `renormalize`, `accept_flux_loss` (§7.3) | `resample.param.border_policy`; combinazione non ammessa: `resample.policy_not_allowed` |
| `renorm_min_sum` (`τ`) | razionale finito in `(0, 1]`, solo con `renormalize` su `bicubic_keys_a-0.5` o `lanczos3_table` | `resample.param.renorm_min_sum` (assente dove serve, presente dove non serve, fuori dominio) |
| `conserved_quantity` | `surface_brightness`, `integrated_flux` | `resample.param.conserved_quantity` |
| `footprint_cells` (`n_f`) | intero ≥ 1 (ADR-06, «Estensione M3.g») | `resample.param.footprint_cells`; impronta oltre `n_f`: `resample.footprint_over_cap` |
| `wcs_reference_source` | `header`, `artifact` (punto 25; solo job) | `resample.param.wcs_reference_source` |
| `simd` | `auto`, `scalar`, `avx2` (ADR-07, L12 = C) | codici di ADR-07 |

## 3. Ipotesi e limiti

- **H-LIN**: la trasformazione è fissata (stimata a monte da C-05) e affine; le varianze e le covarianze sono condizionate a `R`, quindi alla geometria e alla maschera (ADR-17.b §b.5). L'incertezza dei parametri geometrici non entra nei piani: `geometry_uncertainty = not_propagated` nel report, limite quantificato da T-M3C-VAR-10 (§8.7).
- **H-BAND**: i bound di discretizzazione (§6.3) valgono per scene il cui spettro è noto (componenti a banda limitata o gaussiane con la coda maggiorata); fuori da queste classi il contratto non dichiara un'accuratezza, ma la formula generale di §6.3 resta valida per ogni scena con spettro integrabile.
- **Sottocampionamento forte**: con `|det J| > 1` (pixel d'uscita più grande del pixel d'ingresso) un interpolatore campiona la ricostruzione in un punto e non integra l'impronta: il termine d'impronta di §6.3 cresce come `|1 − |det J||`; il contratto lo dichiara e lo misura nei gate di flusso e brillanza, senza correzione.
- **Sottoflusso con fasi minuscole**: con la regola di rappresentabilità di §6.1 (ADR-17.b §b.10) una traslazione lecita con fase non nulla ma minuscola ferma il job con `numeric`, `result_nonfinite`, anche se il risultato in sé è rappresentabile: con la bicubica, una fase `f` minuscola su un asse e 0 sull'altro, il peso `b = w_2(f) ≈ −f²/2` è subnormale sotto circa `2^-510`; con `f = 10⁻⁸⁰` i pesi sono normali (il più piccolo vale circa `−5·10⁻¹⁶¹`), ma `fl(r·r)` della varianza per quel tap (circa `2,5·10⁻³²¹`) è subnormale; con la stessa fase sui due assi è già subnormale il prodotto `b = fl(w_2·w_2)`, sotto circa `2^-255`. Limite dichiarato; caso di T-M3G-STOP-01 (traslazione `2^-600`).
- **Lanczos-3 normalizzato** non riproduce le rampe lineari: il primo momento `Σ_k w_k (k − f)` vale fino a circa `2·10⁻²` pixel (riga `f = 1/4`, `−0,0198`), quindi alle basse frequenze la bicubica di Keys è più accurata e Lanczos-3 lo è alle frequenze medio-alte (tabella di §6.3). La scelta dell'interpolatore resta dell'utente; il contratto dichiara il bound di ciascuno.
- **Ricampionamento a più passi**: un ingresso con coverage si ferma (L16); per più trasformazioni si compongono i parametri in un solo passo. Limite dichiarato di M3.g, senza ID (`plans/M3g.md` §12).
- **Drizzle** e modelli distorti: fuori (P1, F-STK-06; F-REG-04.b, F-REG-05).
- **Card strumentali fuori dall'elenco chiuso**: passano invariate (ADR-03.b §b.20).

## 4. Alternative e scelta

| Famiglia | Scelta P0 | Alternative scartate e motivo |
|---|---|---|
| Interpolatori (L1 = A) | nearest; bilineare; bicubica di Keys con `a = −1/2`; Lanczos-3 da tabella fissa a `N_ph` fasi, pesi in virgola fissa a 52 bit, normalizzati a somma 1 esatta | Lanczos con `sin` valutato per tap (L1 B, superata): pesi dipendenti dalla libm e non bit-identici fra CPU; senza Lanczos (L1 C, superata); Keys con `a = −3/4` o `−1`: ordine di accuratezza 1 invece di 3 (Keys 1981); B-spline cubica: non interpolante, richiede un prefiltro globale che rende la riga non locale; Drizzle: P1 |
| Fasi di Lanczos | `N_ph` = 2^14, la più fine che sta nel tetto `T_tab` di ADR-06 (§8.3) | 2^12 o meno: quantizzazione della fase quattro volte più grande per lo stesso costo di calcolo; 2^16: oltre `T_tab` |
| Normalizzazione di Lanczos | a somma 1 esatta per riga, in virgola fissa (§8.3) | senza normalizzazione: il campo costante non si riproduce (L1, fatti); normalizzazione a runtime in binary64: somma 1 solo a meno dell'arrotondamento |
| Trasformazioni (punto 5, L5) | traslazione, similitudine, affine con Jacobiano costante in forma chiusa | inversione numerica di una trasformazione data nella direzione opposta (L5 B, superata); omografia ed euclidea: F-REG-05 |
| Politiche dei bordi (L3 = A) | tre politiche senza default, regola di validità comune | solo `invalidate` (L3 B), politica fissata dal contratto (L3 C): superate |
| Coverage (L4 = A) | ritaglio esatto del parallelogramma sulle celle (Sutherland–Hodgman per cella, coordinate locali alla cella, formula di Gauss), aree in f64 | campionamento a sotto-punti (L4 B, superata): approssimazione evitabile |
| Grandezza conservata (L2 = A) | due modi nel nodo, campo e keyword dell'immagine | solo provenance (L2 B), un solo modo (L2 C): superate |

**Brevetti e licenze (ricerca non esaustiva).** Letto, senza autenticazione e senza dati del progetto nelle richieste: la scheda di US 3,816,726 (Sutherland e Hodgman, «Computer graphics clipping system for polygons», Evans & Sutherland, depositato il 16/10/1972, concesso l'11/06/1974; stato «Expired - Lifetime», scadenza stimata 11/06/1991, Google Patents); i record bibliografici di Keys 1981 (IEEE Trans. ASSP 29(6), 1153-1160, DOI 10.1109/TASSP.1981.1163711) e di Duchon 1979 (J. Appl. Meteor. 18, 1016-1022, DOI 10.1175/1520-0450(1979)018<1016:LFIOAT>2.0.CO;2); una ricerca su brevetti per tabelle polifase di Lanczos, che ha dato US 7,333,141 B2 (filtraggio polifase su un processore con unità parallele, domanda del 22/10/2003): copre un'architettura hardware, non il metodo, e con termine di vent'anni dal deposito è scaduto al più tardi nel 2023. I metodi scelti sono pubblicati fra il 1974 e il 1981, quindi ogni brevetto sul metodo è scaduto; nessun brevetto attivo trovato. Nessun codice di terzi è stato letto o usato per scrivere i kernel, la tabella o la coverage: tutto deriva dalle formule (Keys 1981 eq. 15; definizione di Lanczos; Sutherland e Hodgman 1974); nessun metodo con solo codice GPL o non commerciale è fra i candidati. Al gate G4 e G5 ripetono la ricerca sugli stessi termini e la registrano nel loro record.

## 5. Riferimenti indipendenti e stato

- Keys, R. G. (1981), «Cubic convolution interpolation for digital image processing», IEEE Trans. ASSP 29(6), 1153-1160: kernel e ordine di accuratezza; letti il record bibliografico e l'abstract, il testo non è stato riletto in questa unità. I fatti usati (somma 1, riproduzione dei polinomi di grado ≤ 2, sovraelongazione `2/27`) sono verificati in aritmetica razionale da `tools/c06_conti.py`, non presi dalla fonte.
- Duchon, C. E. (1979), «Lanczos filtering in one and two dimensions», J. Appl. Meteor. 18, 1016-1022: origine del kernel; letti record e sinossi.
- Sutherland, I. E., Hodgman, G. W. (1974), «Reentrant polygon clipping», CACM 17(1), 32-42: algoritmo di ritaglio; letto il record.
- Higham, N. J., *Accuracy and Stability of Numerical Algorithms*, 2ª ed., SIAM 2002: `γ_n`, errori di Horner e delle somme (non riletto; i bound usati sono derivati qui al primo ordine).
- Piano attivo §8.6-§8.7; ADR-17.b §b.1, §b.4, §b.5, §b.10 (regola I); ADR-09.b §b.3; ADR-10 §w.6-§w.10.
- Oracle: G3b ricodifica i pesi dalla definizione di §8 in aritmetica razionale (nearest, bilineare, Keys) e valuta Lanczos in intervalli con un metodo diverso da quello dello script (non legge la tabella); coverage per ritaglio razionale; nessun codice del prodotto (ADR-09.b, «Regole comuni»).

## 6. Numerica, stabilità e varianza

### 6.1 Modello d'errore

Aritmetica IEEE binary64 con arrotondamento al più vicino pari, `u = 2^-53`, `γ_n = n·u/(1 − n·u)`; ambiente FP di ADR-07 (`-fno-fast-math -ffp-contract=off`, nessuna FMA, MXCSR al più vicino senza FTZ né DAZ, altrimenti `numeric`, `cpu.fp_mode`). Pesi, posizioni, accumuli, varianze e aree in f64; un solo arrotondamento finale al `sample_type` dell'uscita (`fl_T`). Nessuna funzione della libm: ogni operazione di §2.2, §7 e §8 è fra `+ − × /` e `floor` (esatta), quindi un oracle che riproduce in aritmetica razionale l'arrotondamento di ciascuna nell'ordine normativo dà lo stesso valore del prodotto (ADR-09.b §b.3, classe E punto 1, tolleranza 0). Rappresentabilità come ADR-17.b §b.10: un prodotto o un quoziente con operandi non nulli e risultato zero o subnormale, una somma di termini non negativi non tutti nulli con quel risultato, un risultato non finito → `numeric`, `result_nonfinite`, anche sui pesi (caso: traslazione `2^-600` sui due assi con la bicubica, prodotto di due pesi in sottoflusso).

### 6.2 Errore di arrotondamento (classe E)

Per un pixel d'uscita con riga di `n` tap (`n = q`: 1, 4, 16, 36), `X = max |x_t|` sui tap con peso non nullo e kernel con `W1 = sup_f Σ_m |w_m(f)|` per asse e `Σe` = somma su un asse dei bound dell'errore assoluto dei pesi (§8.2), la distanza fra il valore calcolato (prima di `fl_T`) e il valore del metodo in aritmetica esatta alla stessa coppia calcolata `(i0, f)` per asse (§8.1: la fase arrotondata fa parte della definizione del metodo, e per Lanczos-3 la riga è quella scelta da quella fase) è al più `E(p)·X`, con il fattore `(1 + 2^-20)` per i termini di ordine superiore e i termini seguenti (`η = 2·W1·Σe + Σe² + u(W1 + Σe)²` per i prodotti separabili, `W̃ = (W1 + Σe)²(1 + u)` maggiorante di `Σ |r̂|`, `ε_J = γ_2·q̂/2 + u` errore relativo di `Ĵ` nel modo flusso e 0 altrimenti):

- politica `invalidate` o `accept_flux_loss`: `E = Ĵ_m·[η + (u + ε_J)·W̃ + γ_n·W̃·(1 + u + ε_J)]`, con `Ĵ_m = Ĵ` nel modo flusso e 1 altrimenti;
- `renormalize`, kernel a pesi positivi (nearest, bilineare): `E = Ĵ_m·[(γ_{n+6} + γ_n(1 + γ_{n+6}))(1 + u + ε_J) + u + ε_J]` (errori relativi: ogni peso e la loro somma sono positivi);
- `renormalize`, kernel a pesi firmati con `S_v ≥ τ`: con `Δ_S = η + γ_n·W̃` e `Δ_r = (η + W1²·Δ_S/τ)/τ + u·W1²/τ`, `E = Ĵ_m·[Δ_r + (u + ε_J)·W̃/τ + γ_n·(W̃/τ + Δ_r)(1 + u + ε_J)]`. La validità è quella della sequenza normativa, con `Ŝ_v` calcolata (§7.3); poiché `|Ŝ_v − S_v| ≤ Δ_S`, il confronto con il metodo esatto (parte E) si fa solo sui pixel con `Ŝ_v ≥ τ + Δ_S`, dove anche la somma esatta supera `τ`; con `Ŝ_v` entro `Δ_S` da `τ` vale solo il confronto con l'oracle che riesegue la sequenza (tolleranza 0, validità compresa).

A questo si aggiunge l'arrotondamento finale: `|fl_T(a) − a| ≤ 2^-24·|a|` per f32, `u·|a|` per f64. Costanti per kernel e valori di `E` in unità di `u` per `X = 1` (colonne: `surface_brightness` con `invalidate`; `integrated_flux` con `q̂ = q_R` e `Ĵ = 1`; `renormalize` con `τ = 1/2` per i kernel firmati):

| Grandezza | nearest | bilineare | bicubica | Lanczos-3 |
|---|---|---|---|---|
| W1 | 1,00E+00 | 1,00E+00 | 1,26E+00 | 1,55E+00 |
| Σe/u | 0 | 1 | 1,62E+01 | 0 |

| Kernel | E sb (u) | E flusso (u) | E rinormalizzato (u) |
|---|---|---|---|
| E-nearest | 3,01E+00 | 1,03E+03 | 9,01E+00 |
| E-bilinear | 8,01E+00 | 1,04E+03 | 1,51E+01 |
| E-bicubic | 6,86E+01 | 1,68E+03 | 5,60E+02 |
| E-lanczos3 | 9,06E+01 | 2,54E+03 | 1,03E+03 |

Il termine dominante del modo flusso è `ε_J`: la cancellazione nel determinante con `q̂ ≤ q_R`. Ogni test di classe E calcola `E(p)` per il proprio caso con le formule sopra (funzione `e_bound` di `tools/c06_conti.py`, ricodificata nel test), con `n`, `X`, `q̂`, `Ĵ`, `τ` del caso; le righe della tabella sono i valori di riferimento che il test ritrova.

`E_pos`: la posizione effettiva `i0 + f` dista dalla esatta al più `e_x = e_pos + u/2` per asse (§2.2, §8.1); la verità continua, valutata nella posizione effettiva invece che nell'esatta, cambia al più di `G·e_x`, con `G` il sup del gradiente della verità sulla scena del caso (analitico per le scene di §9.1). Il test lo aggiunge alla parte E.

Varianze e covarianze (classe E, regola I di ADR-17.b §b.10): l'oracle riesegue la sequenza di §6.5 in intervalli; la tolleranza è l'ampiezza dell'intervallo più mezzo ulp del tipo d'uscita se f32; zero dove l'oracle verifica esatta ogni operazione (pesi diadici). Una riga composta non supera `36·(2r + 1)²` termini con `r` il raggio del debayer di C-03, molto sotto i `2^27` per cui ADR-17.b §b.4 chiede un `ε` proprio.

### 6.3 Errore di discretizzazione (classe D)

**Formula generale** (fatto, linearità e trasformata di Fourier). Per una sola esponenziale complessa `g(u) = e^{2πi k·u}` il metodo separabile restituisce `e^{2πi k·c}·H(k_1, f_x)·H(k_2, f_y)`, con la risposta per asse `H(ν, f) = Σ_m w_m(f)·e^{2πiν(m − f)}`, `m` lo spostamento del tap dal pavimento della posizione e `f` la fase. Per sovrapposizione, per ogni scena con `ĝ` integrabile:

```text
|y_p^sb − g(c_p)| ≤ ∫ |ĝ(k)|·|H(k_1, f_x) H(k_2, f_y) − 1| dk                    (termine di kernel)
|g(c_p) − b_p|    ≤ ∫ |ŝ(k)|·|B(k) − B_J(k)| dk,  B(k) = sinc(k_1) sinc(k_2),
                    B_J(k) = sinc((Jᵀk)_1) sinc((Jᵀk)_2), sinc(z) = sin(πz)/(πz)     (termine d'impronta)
```

perché la media di `e^{2πik·u}` su `c + J·Q` è `e^{2πik·c}·B_J(k)` e `ĝ = ŝ·B`. Nel modo flusso entrambi i termini si moltiplicano per `|det J|`.

**Bound di kernel per banda.** `ε_K(β) = sup_{|ν| ≤ β} sup_f |H_K(ν, f) − 1|` per asse; in due dimensioni `|H_x H_y − 1| ≤ ε_x + ε_y + ε_x ε_y`; fuori banda `|H_x H_y − 1| ≤ 1 + W1²`. Calcolo (`tools/c06_conti.py`): nearest in forma chiusa, `ε = 2 sin(πβ/2)` (la distanza dal tap scelto è al più 1/2); bilineare e Keys su una griglia `(ν, f)` di passo 1/2048 con `f ∈ [0, 1/2]` (i kernel sono simmetrici: `w_m(1 − f) = w_{1−m}(f)`, quindi `|H(ν, 1 − f) − 1| = |H(ν, f) − 1|`), più il resto dell'interpolazione bilineare `(h²/8)(sup|∂²_ν H| + sup|∂²_f H|)` con i sup delle derivate dei polinomi calcolati agli estremi e ai punti critici; Lanczos-3 sulle righe della tabella (fase finita: righe da 0 a `N_ph/2` per simmetria) e su `ν` di passo 1/1024 con il resto in `ν`, più la quantizzazione della fase `π·β·W1/N_ph` (per `f` nel cassetto della riga `m`, `H(ν, f) = e^{−2πiν(f − m/N_ph)}·H(ν, m/N_ph)`). Margine di `10⁻¹¹` per la valutazione in binary64: le esponenziali `e^{2πiνd}` si ottengono con al più 1024 moltiplicazioni complesse cumulate (errore relativo per passo al più `√5·u`, più al più `2u` del fattore calcolato con `cos` e `sin` della libm entro 1 ulp; più l'arrotondamento dell'argomento `θ = 2π·ν·d` di `cos` e `sin` (π in binary64 e i due prodotti, al più `2u` relativo, con `|θ| ≤ 2π·(1/2)·3`, cioè fase `≤ 2π·(3/2)·2u` per tap), quindi l'errore su `H` è al più `1024·(√5 + 2)·u·W1 + 6u·W1 + 2π·(3/2)·2u·W1`, cioè errore di valutazione ≤ 7,48E-13 con il `W1` di Lanczos-3, sotto un decimo del margine; valori arrotondati per eccesso alla terza cifra:

| Banda | nearest | bilineare | bicubica | Lanczos-3 |
|---|---|---|---|---|
| β = 1/64 | 4,91E-02 | 1,21E-03 | 1,71E-05 | 1,95E-03 |
| β = 1/32 | 9,82E-02 | 4,82E-03 | 1,25E-04 | 3,70E-03 |
| β = 1/16 | 1,97E-01 | 1,93E-02 | 1,02E-03 | 6,01E-03 |
| β = 1/8 | 3,91E-01 | 7,62E-02 | 9,26E-03 | 7,08E-03 |
| β = 3/16 | 5,81E-01 | 1,69E-01 | 4,03E-02 | 2,19E-02 |
| β = 1/4 | 7,66E-01 | 2,93E-01 | 1,17E-01 | 2,68E-02 |
| β = 5/16 | 9,43E-01 | 4,45E-01 | 2,53E-01 | 4,47E-02 |
| β = 3/8 | 1,12E+00 | 6,18E-01 | 4,54E-01 | 2,36E-01 |
| β = 7/16 | 1,27E+00 | 8,05E-01 | 7,12E-01 | 5,70E-01 |
| β = 1/2 | 1,42E+00 | 1,01E+00 | 1,01E+00 | 1,01E+00 |

`β` in cicli per pixel d'ingresso (Nyquist = 1/2). Il valore di una banda è il sup su tutte le frequenze fino a quella banda, quindi la funzione è monotona e un caso usa la banda elencata più piccola che contiene la sua frequenza.

**Tolleranze per caso** (il sup sulla banda è il bound del contratto, non la tolleranza dei casi; lezione (5) del brief, punto 104 h per analogia). Ogni test di classe D calcola prima della misura, con le formule di questa sezione ricodificate nel test:

- scena a coseni `s(u) = Σ_n A_n cos(2πk_n·u + φ_n)` (`|k_{n,j}|` strettamente sotto la banda della classe, mai su un suo bordo): `D_ker(p) = Σ_n |A_n|·|B(k_n)|·ε2(k_n)`, con `ε2(k) = ε_x + ε_y + ε_x ε_y` letti alle bande che contengono `|k_1|` e `|k_2|`; `D_imp(p) = Σ_n |A_n|·|B(k_n) − B_J(k_n)|`, valore esatto della scena (calcolato in `long double` con il bound di `sin` di ADR-10 §w.6);
- gaussiana isotropa di flusso `Φ` e deviazione `σ`, `a = 2π²σ²`, `M(β) = erf(β√a)²`: `D_ker(p) = (Φ/(2πσ²))·[Σ_b ε2(β_b)·(M(β_b) − M(β_{b−1})) + (1 + W1²)(1 − M(1/2))]`, somma sulle bande della tabella con `M(0) = 0`; `D_imp(p) = |g(c_p) − b_p|`, calcolato esattamente nel test con `erf` in `long double` (per `J = s·R`, con `R` una rotazione, l'impronta è un quadrato ruotato e la gaussiana isotropa si integra nel sistema ruotato come prodotto di differenze di `erf`); bound dell'errore di `erf` in `long double` dichiarato nel test: al più 4 ulp, tetto come `U_libm` di ADR-10. Precisione necessaria: un errore `δ` su ogni `erf` sposta `b_p` al più di `8δ·Φ` (prodotto di due differenze di `erf`, `|det J| ≥ 1/4`); con `δ ≤ 2^-40` lo spostamento resta cinque ordini sotto la tolleranza di picco più piccola del gate (bicubica, `s = 1/2`), e il tetto di 4 ulp la soddisfa con ampio margine. Conferma del tetto nel test, su 2^16 punti: per `|x| ≤ 6,5` contro la serie di Taylor razionale troncata a N_erf = 149 termini, con `2/√π` sostituito da un intervallo razionale di ampiezza relativa `≤ 10^-24 < 2^-70` (errore relativo della somma al più `2^-70`; totale con il resto sotto `2^-66 + 2^-70 < 2^-65`, mezzo ulp di `long double` sotto 1, trascurabile contro il tetto di 4 ulp) (resto al più il primo termine omesso, perché i termini decrescono da `n > x²`: al più `2^-66`, un quarto di ulp di `long double` sotto 1, e non oltre in errore relativo, perché il rapporto fra resto ed `erf(x)` cresce con `|x|`); per `|x| > 6,5` contro `±(1 − erfc(|x|))` con `0 < erfc(|x|) ≤ e^{−x²}/(|x|√π) < 2^-64`;
- delta d'ingresso (un solo campione a 1): la verità è la risposta del kernel stesso, `D = 0` (la riga del prodotto è confrontata con l'oracle, classe E);
- campo costante, traslazione intera, gradiente lineare per bilineare e Keys, polinomi di grado 2 per Keys: `D = 0` per costruzione (fatti verificati in aritmetica razionale da `tools/c06_conti.py`: somma 1 per ogni riga e fase, primo e secondo momento di Keys nulli).

Criterio di SIG-02 e dei casi a coseni: `|y_p − g(c_p)| ≤ D_ker(p) + E(p)·X + G·e_x + ½ ulp_T`; di SB-01: `|y_p − b_p| ≤ D_ker(p) + D_imp(p) + E(p)·X + G·e_x + ½ ulp_T`; di FLUX-01 lo stesso con `F_p` e il fattore `|det J|`. Il test riporta separate le due parti: `|y_ex − verità|` (D, con `y_ex` il metodo in aritmetica esatta alla coppia calcolata `(i0, f)` per asse, dall'oracle, e la verità valutata nella posizione effettiva `i0 + f`) e `|y_p − y_ex|` (E), e verifica ciascuna contro il proprio bound.

**Scena del gate di flusso e brillanza** (FIX-SYN-WARP-01 parte g): gaussiana isotropa `σ = 8` pixel d'ingresso, `Φ = 1`, centrata in un punto diadico non intero; `J = s·I` e `J = s·R` con `s ∈ {1/2, 2}` e `R` la rotazione pitagorica `(4/5, 3/5)`; pixel interni (impronta e tap tutti nell'ingresso, nessun tap invalido). Rapporto `r` fra la tolleranza di picco (`D_ker + D_imp` maggiorato) e il valore di picco `Φ/(2πσ²)`, calcolato per `J = s·I` con `|g(c) − b| ≤ Φ·|1 − s²|/(24πσ⁴)` (da `|cos α − cos β| ≤ |α² − β²|/2`):

| Kernel | r (s = 1/2) | r (s = 2) |
|---|---|---|
| F-nearest | 2,24E-01 | 2,27E-01 |
| F-bilinear | 1,51E-02 | 1,81E-02 |
| F-bicubic | 1,61E-03 | 4,54E-03 |
| F-lanczos3 | 8,27E-03 | 1,12E-02 |

Fatto, controllato dallo script per ogni riga: `|s² − 1|·(1 − r) > 2r`, quindi al picco il modo sbagliato (flusso senza `|det J|` contro `F_p`, brillanza con `|det J|` contro `b_p`) supera la tolleranza: il criterio del fattore atteso discrimina i due modi per ogni interpolatore.

### 6.4 Righe

La riga del campione d'uscita `(p, π)` (pixel, piano) è la lista delle coppie (campione d'ingresso, peso `r_t`) con `r_t ≠ 0` dopo la politica dei bordi e il fattore del modo flusso, nell'ordine canonico dei tap (`y` crescente, poi `x` crescente: lo stesso ordine di C-03 §6.4), nel tipo «riga» di M3.d con l'identità del campione d'ingresso (riferimento dell'ingresso del nodo `node_input::ref()`, piano, `x`, `y`; punto 3). È una funzione pura degli ingressi e dei parametri del nodo; i pesi sono fissati, quindi la riga è esatta (ADR-17.b §b.1, `variance_propagation = linear_weights`). Chiedere la riga di un campione d'uscita invalido è uno stop `invalid_input`, `resample.row_invalid_sample` (L3): la riga di un campione assente non esiste.

### 6.5 Segnale, varianza, blocco fra canali

Per un campione valido, nell'ordine della riga: `a_0 = 0`, `a_k = fl(a_{k−1} + fl(r_k·x_k))`, `y = fl_T(a_n)`. Varianza per ingresso `independent`: `v_0 = 0`, `v_k = fl(v_{k−1} + fl(fl(r_k·r_k)·var_k))`, uscita `fl_T(v_n)`. Ingresso `marginal` con riferimento: righe composte `ρ = R·D` fino alle sorgenti con la composizione di G7 (ADR-17.b §b.1, §b.4, §b.5), `Var(y_{p,c}) = Σ_s ρ_{pc,s}² v_s` e blocco `Σ_s ρ_{pc,s} ρ_{pd,s} v_s`, sommati nell'ordine canonico delle sorgenti di M3.d; ammissione di ADR-17.b §b.8 prima di ogni calcolo (funzione di G7). `rgb` con ingresso `independent`: blocco fra canali 0 dove i due piani sono validi, NaN altrimenti. Covarianze fra uscite diverse: per riferimento (fornitore di G7, T-M3G-PB-01), mai memorizzate. Campione d'uscita invalido: campione, varianza e blocco NaN (ADR-03.a), mai uno zero di riempimento.

**Tolleranza di MC-lin** (T-M3C-VAR-07, criterio (A) di ADR-17.b §b.12): `τ_k = Σ_p |a_p|·(E(p)·X_{p,k} + ½ ulp_T(y_p))` per la statistica `φ = Σ_p a_p y_p`, con `X_{p,k}` il massimo modulo dei tap nella realizzazione `k`.

## 7. Maschere, metadati e bordi

### 7.1 Validità dei tap

Un tap è valido se il campione sta nell'immagine e il suo `invalid_reason` per il piano è 0; un tap fuori dall'immagine è invalido e non porta bit. Le celle fuori dall'immagine sono celle non valide per la coverage.

### 7.2 Coverage (G5; L4)

Sequenza normativa per il pixel `p` e il piano `π`:

1. Semi-colonne esatte `h_1 = (M_11/2, M_21/2)`, `h_2 = (M_12/2, M_22/2)`; scostamenti dei vertici `o_{σ1σ2} = fl(σ_1 h_1 + σ_2 h_2)` per componente, nell'ordine antiorario `(−,−)`, `(+,−)`, `(+,+)`, `(−,+)` (con `det < 0` l'ordine è orario e l'area si prende in modulo).
2. Celle: per asse, con `x_min`, `x_max` gli estremi di `fl(c + o)` sui quattro vertici calcolati e il margine delle celle `μ_c = δ_w/2`, `a = fl(x_min − μ_c)`, `b = fl(x_max + μ_c)`, `i0 = floor(a)`, `f0 = fl(a − i0)`: `i_lo = i0` se `f0 ≤ 1/2`, altrimenti `i0 + 1`; `i1 = floor(b)`, `f1 = fl(b − i1)`: `i_hi = i1 + 1` se `f1 ≥ 1/2`, altrimenti `i1`. Ordine: `j` crescente, poi `i` crescente. Il margine copre la differenza fra le coordinate globali (arrotondate al più di `e_g`, §2.2) e i vertici locali del passo 3, purché `μ_c ≥ 2·e_g + e_v`: ogni cella che il quadrilatero dei vertici locali interseca con area non nulla è visitata; una cella in più dà area 0.
3. Per ogni cella `(i, j)`: coordinate locali `d = (fl(x − i), fl(y − j))`, arrotondate (la sottrazione non è esatta in generale: per esempio con `x ∈ (−1/2, 0)` non diadico, o con `x = 1 + 2^-52` e `i = −7`, la cella più lontana visitata con `M = 16·I`, dove `x − i = 8 + 2^-52`), con `|d| ≤ hw + 1` per componente sulle celle visitate; vertici locali `v_k = fl(d + o_k)`; ritaglio di Sutherland–Hodgman del quadrilatero contro `x ≥ −1/2`, `x ≤ 1/2`, `y ≥ −1/2`, `y ≤ 1/2`, in quest'ordine; un vertice è dentro se la disuguaglianza vale (confronto esatto); il punto d'intersezione del lato `a → b` con `x = X` è `(X, fl(a_y + fl(fl(fl(X − a_x)·fl(b_y − a_y))/fl(b_x − a_x))))`, simmetrico per `y = Y`; area `A_c = 0,5 · abs(Σ_k fl(fl(x_k·y_{k+1}) − fl(x_{k+1}·y_k)))` con la somma da sinistra (formula di Gauss).
4. `A_t = Σ A_c` su tutte le celle, `A_v = Σ A_c` sulle celle valide, nello stesso ordine; `coverage = fl_T(fl(A_v/A_t))`.

Fatti: con `A_v` somma parziale di termini non negativi nello stesso ordine di `A_t`, la monotonia dell'arrotondamento dà `A_v ≤ A_t`, quindi `coverage ∈ [0, 1]`; con tutte le celle valide `coverage = 1` esatto, senza celle valide `0` esatto. Il numero di celle è al più `n_req(J) = (⌊fl(|M_11| + |M_12|)⌋ + 3)·(⌊fl(|M_21| + |M_22|)⌋ + 3)` (una scatola di larghezza `w` interseca al più `⌊w⌋ + 2` celle per asse, più una per il margine `μ_c` e gli arrotondamenti: le celle visitate per asse sono al più `⌊b − a + u⌋ + 2`, con `b − a ≤ |M_11| + |M_12| + 2μ_c + 4e_g + 2u·hw` e `2μ_c + 4e_g + 2u·hw + u < 1`); `n_req(J) > n_f` è lo stop `resample.footprint_over_cap` di ADR-06, dedotto dal Jacobiano prima di ogni calcolo (con `J = I`, `n_req = 16`, il caso base di ADR-06).

**Bound della coverage** (classe E per il valore, L4: copre l'intera sequenza in f64 e la conversione finale), contro la coverage geometrica esatta del parallelogramma esatto centrato nella posizione calcolata. Con `hw = max(|M_11| + |M_12|, |M_21| + |M_22|)/2`, colonne `c_1`, `c_2` di `M`, perimetro `P = 2(‖c_1‖ + ‖c_2‖)`, diametro `D = ‖c_1‖ + ‖c_2‖`, raggio locale `ρ = 2hw + 1`, errore dei vertici `e_v = √2·u·(4hw + 2)` (per componente: `u·hw` da `o`, `u·(hw + 1)` da `d`, `u·(2hw + 1)` dalla somma `d + o`), `n_c = n_req(J)`, `A = |det J|`:

```text
Δ_A = (1 + 2^-20)·[ √2·P·e_v + n_c·(4·(γ_5·D + u·ρ)·D + 2·(γ_2 + γ_7)) + γ_{n_c}·A ]
|coverage_calcolata − coverage_esatta| ≤ 2·Δ_A/(A − Δ_A) + u          (più ½ ulp_T)
```

Derivazione: (a) ogni cella usa un parallelogramma con vertici spostati al più di `e_v`, e tutti gli spostati stanno nella fascia di larghezza `√2·e_v` attorno al bordo di `Ω`, quindi la somma sulle celle delle differenze d'area è al più l'area della fascia, `√2·P·e_v`; (b) ogni punto d'intersezione ha errore al più `γ_5·D + u·|y|`, con `|y| ≤ ρ`, lungo la retta di ritaglio (cinque operazioni arrotondate prima della somma finale: `X − a_x`, `b_y − a_y`, il prodotto, `b_x − a_x` e il quoziente, con `|X − a_x|/|b_x − a_x| ≤ 1`), e spostare un vertice `v_k` di `δ` cambia l'area con segno del poligono al più di `½·δ·|v_{k+1} − v_{k−1}| ≤ ½·δ·D`; al più otto punti per cella; l'area con segno è lipschitziana nei vertici e il ritaglio contro un semipiano è monotono rispetto alla differenza simmetrica, quindi l'argomento non richiede che il poligono resti semplice; (c) la formula di Gauss su al più otto vertici di modulo ≤ 1/2 ha errore al più `2(γ_2 + γ_7)`; (d) le due somme sulle celle, `γ_{n_c}·A`; (e) il quoziente: `|A_v'/A_t' − A_v/A_t| ≤ (|ΔA_v| + c·|ΔA_t|)/(A_t − |ΔA_t|)`, più `u` della divisione. Termini di ordine superiore nel fattore `(1 + 2^-20)`. Valori:

| Classe | n_c | Bound | `M` |
|---|---|---|---|
| C-ID | 16 | 4,16E-13 | identità |
| C-ROT | 16 | 4,29E-13 | rotazione `(4/5, 3/5)` |
| C-S54 | 16 | 3,87E-13 | `5/4·I` |
| C-S34 | 9 | 2,72E-13 | `3/4·I` |
| C-AFF | 12 | 3,50E-13 | `[[1, 1/4], [−1/8, 3/4]]` |
| C-BIG | 361 | 7,19E-12 | `16·I`, estremo di `L_max` |
| C-SMALL | 9 | 9,71E-12 | `I/16`, estremo di `det_min` |

Il test di COV-01 confronta il prodotto con l'oracle che riproduce la sequenza normativa (tolleranza 0) e l'oracle razionale esatto con il bound del caso (stessa formula, parametri del caso).

### 7.3 Politiche dei bordi e regola di validità (L3)

Sia `V` l'insieme dei tap con peso del kernel `b_t ≠ 0` validi e `X̄` quello dei tap con `b_t ≠ 0` invalidi o fuori dall'immagine, per il piano `π`. Pesi del kernel: `b_t = fl(w_x·w_y)` (§8.1).

| Politica | Pesi della riga | Uscita invalida se |
|---|---|---|
| `invalidate` | `r_t = b_t` | `X̄` non vuoto |
| `renormalize` | `S_v = Σ_{t ∈ V} b_t` (ordine canonico), `r_t = fl(b_t/S_v)` su `V` | kernel positivi: `S_v = 0`; kernel firmati: `S_v < τ` |
| `accept_flux_loss` | `r_t = b_t` su `V`, tap di `X̄` esclusi senza rinormalizzare | (solo la regola comune) |

Nel modo flusso `r_t ← fl(r_t·Ĵ)` dopo la politica. **Regola comune** (L3, per ogni politica e interpolatore): l'uscita è valida solo se `coverage > 0` e `V` non è vuoto; altrimenti, e nei casi della tabella, è invalida con campione, varianza e blocco NaN e con `invalid_reason` = unione dei bit dei tap con `b_t ≠ 0` più `support_incomplete` (bit 9, ADR-03.b §b.6). Un pixel valido ha `invalid_reason = 0`. Coverage 0 implica sempre `support_incomplete` (ADR-03.b §b.5).

Combinazioni ammesse:

| Interpolatore | `invalidate` | `renormalize` | `accept_flux_loss` |
|---|---|---|---|
| nearest | sì | sì (coincide con `invalidate`: un solo tap) | sì (coincide con `invalidate`) |
| bilineare | sì | sì, senza `τ` | sì |
| bicubica, Lanczos-3 | sì | sì, con `τ` obbligatorio | no (punto 110 a): `resample.policy_not_allowed` |

Motivo dell'ultima colonna per i kernel firmati (punto 110 a, lacuna N1): la tabella 8.6.1 del piano master dice per la bicubica che «un input invalido con peso negativo non si esclude banalmente: serve rinormalizzazione o maschera di output», e per Lanczos chiede una politica esplicita; escludere un tap a peso negativo senza rinormalizzare aumenta la somma dei pesi, quindi non è una perdita di flusso. La citazione di `accept_flux_loss` su bicubica e Lanczos nel testo di L3 è superata: la ricetta che la chiede si ferma con `resample.policy_not_allowed`.

Il report conta, per politica, i pixel validi con almeno un tap escluso (con `renormalize` e `accept_flux_loss` un tap escluso può stare fuori dall'impronta, dove la coverage resta 1; L3).

### 7.4 Maschera, metadati, WCS

- Trasferimento dei bit: con la stessa mappatura `T∘F` dei pesi e della coverage (§8.6: la direzione sbagliata sposta la maschera; T-M3G-MASK-01). Le maschere fotografiche e il riordino sono di M3.j (L14).
- Uscita (ADR-03.b §b.14, riga `resample`): fase `calibrated` copiata, linearità invariata, `demosaic` assente (ADR-03.b §b.3), `variance_scope = marginal` se c'è il piano di varianza e assente altrimenti (punto 94 c), coverage presente per ogni piano, `conserved_quantity` dal parametro, `measure` con `samples.interpolated` (ADR-03.b §b.13), geometria e card di campionamento del riferimento (ADR-03.b §b.20, regola delle card dipendenti dalla geometria).
- WCS: l'uscita porta il WCS del frame di riferimento dalla sorgente dichiarata, con il suo stato (ADR-10 §w.7, punto 6); il resampling non si ferma per il WCS (L7); composizione diagnostica e scarto nel report (ADR-10 §w.7); nessun rifit (punto 5). I codici `gwcs.*` e `wcs.artifact_*` sono quelli di ADR-10 §w.10 (punto 101 d).

### 7.5 Finestra d'ingresso di un blocco d'uscita (punto 106 a)

Per un rettangolo di pixel d'uscita (tile), la finestra d'ingresso per asse è `[⌈x_lo − ρ_K − δ_w⌉, ⌊x_hi + ρ_K + δ_w⌋]`, con ogni estremo calcolato in binary64 da sinistra (due operazioni arrotondate) e intersecata con l'immagine, dove `x_lo`, `x_hi` sono il minimo e il massimo della posizione calcolata (§2.2) sui quattro angoli del tile e `ρ_K = max(r_K, hw + 1/2)`, con `r_K` = 1 per nearest e bilineare, 2 per la bicubica, 3 per Lanczos-3 (per ogni tap con peso non nullo `|i − x| ≤ r_K`: gli spostamenti dal pavimento sono `[0, 1]`, `[0, 1]`, `[−1, 2]`, `[−2, 3]`, e con la regola di §8.1 per `f = 1` resta il solo tap `m = 0`) e `hw + 1/2` il raggio delle celle dell'impronta.

Fatto: le posizioni calcolate dei pixel del tile distano da quelle esatte al più `e_pos`, le esatte stanno fra quelle degli angoli (funzione affine) e gli angoli calcolati distano al più `e_pos` dagli esatti, quindi `x ≥ x_lo − 2e_pos` (e simmetrico in alto); le celle del passo 2 di §7.2 hanno `i ≥ x − hw − 1/2 − (μ_c + 2e_g + u·(hw + 1))`, contando gli arrotondamenti di `o`, di `fl(c + o)` e di `fl(x_min − μ_c)`; gli estremi della finestra si arrotondano al più di `2e_g`. Quindi ogni tap e ogni cella dell'impronta di ogni pixel del tile stanno nella finestra se `δ_w ≥ 2e_pos + μ_c + 4e_g + u·(L_max + 1)`, condizione che vale con margine (controllata da `tools/c06_conti.py`).

**Fornitura a M3.h** (C-07 §14 e ADR-06, «Estensione M3.h»; punti 106 a e 108 a). Un solo fornitore, G11, offre come funzioni pure: (i) la finestra di ogni tile per ogni frame, cioè la controimmagine del tile che chiede C-07, con la formula sopra; (ii) `stack_preimage_jacobian = (J_yy, J_yx, J_xx, J_xy)`, maggioranti interi in unità di 2^-16 su tutti i frame della pila: `J_yy = max_i ⌈|M^(i)_22|·2^16⌉`, `J_yx = max_i ⌈|M^(i)_21|·2^16⌉`, `J_xx = max_i ⌈|M^(i)_11|·2^16⌉`, `J_xy = max_i ⌈|M^(i)_12|·2^16⌉`, con `M^(i) = L·F` la parte lineare composta del frame `i` (§2.2: `∂y_L/∂y_o = M_22`, `∂y_L/∂x_o = M_21`, `∂x_L/∂x_o = M_11`, `∂x_L/∂y_o = M_12`). Il prodotto per 2^16 è esatto in binary64 e `⌈·⌉` è esatta, quindi ogni `J_ab ≤ 2^20` è un intero esatto e `J_ab·2^-16 ≥ |M^(i)_ab|` per ogni frame.

Requisito per chi riempie `stack_upstream_radius`: `r_u ≥ max_i ρ_K(M^(i)) + r`, con `r` il raggio del debayer di C-03 (0 senza composizione), perché le righe composte fino alle sorgenti allargano la finestra di `r` per lato. Legame con `h_w = ceil((J_yy·t + J_yx·t)/2^16) + 2·r_u + 2` di ADR-06: le righe a monte di un tile `t × t` di un frame sono al più `(|M_21| + |M_22|)(t − 1) + 2e_pos + 2ρ_K + 2δ_w + 4e_g + 2r + 1` (escursione di `y` sugli angoli calcolati, margini e arrotondamenti degli estremi, più 1 per il conteggio degli interi); con `r_u ≥ ρ_K + r` il termine `2·r_u` copre `2ρ_K + 2r`, `ceil((J_yy + J_yx)·t/2^16) ≥ (|M_21| + |M_22|)·t` copre l'escursione con `|M_21| + |M_22|` di avanzo, e il «+2» copre il «+1» del conteggio e `2e_pos + 2δ_w + 4e_g < 1`. Lo stesso vale per le colonne con `w_w`, `J_xx` e `J_xy`. Caso di test in T-M3G-MEM-01.

## 8. Determinismo e definizione dei kernel

### 8.1 Fase, tap e ordine

Per asse, con la posizione calcolata `x`: `i0 = floor(x)` (esatta) e `f = fl(x − i0)`, arrotondata: la sottrazione è esatta per `x ≥ 0` e per `x ≤ −1/2` (lemma di Sterbenz), mentre per `x ∈ (−1/2, 0)` l'errore è al più `u/2` e `f` può valere 1 (per esempio `x = −2^-60`). Se `f = 1`, si pone `i0 ← i0 + 1` e `f ← 0`, come per `m_f = N_ph`; quindi `f ∈ [0, 1)`. Il metodo è definito sulla coppia calcolata `(i0, f)`: la posizione effettiva `i0 + f` dista da `x` al più `u/2` (§2.2), e pesi, riga di Lanczos-3 e tap si calcolano da questa coppia. Tap per interpolatore (indice `i0 + m`):

| Interpolatore | Spostamenti `m` | Pesi `w_m(f)` |
|---|---|---|
| nearest | 0 oppure 1 | `w_0 = 1` se `f < 1/2`; altrimenti `w_1 = 1` (regola di parità: con `f = 1/2` esatta si sceglie il campione a destra, `i0 + 1`) |
| bilineare | 0, 1 | `w_0 = fl(1 − f)`, `w_1 = f` |
| bicubica di Keys, `a = −1/2` | −1, 0, 1, 2 | sequenze di Horner di §8.2 |
| Lanczos-3 | −2…3 | riga `m_f` della tabella di §8.3 |

Kernel 2D separabile: `b_{ij} = fl(w_x,i · w_y,j)`; ordine canonico `j` crescente, poi `i` crescente; i tap con `b = 0` esatto non entrano nella riga (§6.4). La fase di Lanczos, dalla `f` calcolata sopra: `g = f·N_ph` (esatta, prodotto per una potenza di 2), `m_f = floor(g)` se `g − floor(g) < 1/2`, altrimenti `floor(g) + 1` (stessa regola di parità del nearest: a metà fra due righe si sceglie quella superiore); se `m_f = N_ph`, si pone `i0 ← i0 + 1` e `m_f = 0`. Entrambe le regole sono nella chiave del nodo tramite la versione dell'algoritmo.

### 8.2 Bicubica di Keys

Kernel di Keys 1981 con `a = −1/2`: `W(s) = (3/2)|s|³ − (5/2)|s|² + 1` per `|s| ≤ 1`, `−(1/2)|s|³ + (5/2)|s|² − 4|s| + 2` per `1 < |s| < 2`, 0 altrove. Pesi alla fase `f` (`w_m = W(m − f)`), sequenze normative di Horner (moltiplicazioni per `±1/2`, `±3/2`, `5/2` esatte negli esponenti, arrotondate nel prodotto):

```text
w_−1 = fl(fl(fl(fl(fl(−0.5·f) + 1)·f) − 0.5)·f)          = −f³/2 + f² − f/2
w_0  = fl(fl(fl(fl(fl(1.5·f) − 2.5)·f)·f) + 1)             = 3f³/2 − 5f²/2 + 1
w_1  = fl(fl(fl(fl(fl(−1.5·f) + 2)·f) + 0.5)·f)           = −3f³/2 + 2f² + f/2
w_2  = fl(fl(fl(fl(0.5·f) − 0.5)·f)·f)                    = f³/2 − f²/2
```

Fatti verificati in aritmetica razionale da `tools/c06_conti.py`: `Σ w_m = 1`; primo e secondo momento `Σ w_m (m − f)^j` nulli per `j = 1, 2` (riproduzione dei polinomi di grado ≤ 2); risposta al gradino con sovraelongazione massima `2/27` (a `f = 1/3`) e sottoelongazione massima `−2/27` (a `f = 2/3`). Bound dell'errore assoluto dei pesi: per ogni operazione arrotondata `u` volte il sup su `[0, 1]` del modulo del suo risultato esatto, propagato dai prodotti per `f ≤ 1`; la somma sui quattro pesi è `Σe` della tabella di §6.2.

### 8.3 Tabella di Lanczos-3

Kernel `L(s) = sinc(s)·sinc(s/3)` per `|s| < 3`, 0 altrove. Riga `m` (`m = 0…N_ph − 1`, fase `f_m = m/N_ph`), sei pesi per gli spostamenti `k = −2…3`:

- `m = 0`: `(0, 0, 1, 0, 0, 0)`;
- `m > 0`: `w_k = L(k − f_m)/Σ_j L(j − f_m)`, calcolato come `g_k/Σ_j g_j` con `g_k = (−1)^{k+1}·sin(π(k − f_m)/3)/(k − f_m)²` (il fattore comune `3 sin(πf_m)/π²` si semplifica), `sin(π(k − f)/3) = sin(kπ/3)·cos(πf/3) − cos(kπ/3)·sin(πf/3)`, in aritmetica decimale a 60 cifre;
- quantizzazione in virgola fissa: `n_k` = intero più vicino a `w_k·2^52` (un caso a meno di `10⁻⁴⁰` da un pareggio ferma lo script), poi correzione perché `Σ_k n_k = 2^52` esatto: per `m < N_ph/2` si corregge `n_0`, per `m > N_ph/2` `n_1`, per `m = N_ph/2` metà della differenza (pari per simmetria) a ciascuno dei due; quindi la riga `N_ph − m` è la riga `m` rovesciata;
- valore in tabella `n_k·2^-52`, esatto in binary64; la somma dei sei pesi è 1 anche in binary64 (somme parziali multiple di `2^-52` di modulo < 2).

Costanti e impronta:

| Costante | Valore | Significato |
|---|---|---|
| N_ph | 16384 | righe della tabella (fasi), sei binary64 per riga: 786432 byte, entro `T_tab` di ADR-06 |

SHA-256 della tabella: `d5f20c24ea7f0e178170258a1eda0843fecb7a1b60b47b9c599300ff264852f7` (forma canonica: righe da 0 a `N_ph − 1`, in ogni riga gli spostamenti da −2 a 3, ogni peso come binary64 little-endian, nessun separatore). La tabella si genera con `python3 -S tools/c06_conti.py --write-table <file>`; G4 la include nel sorgente (generata, con l'impronta controllata da T-M3G-KER-01) e non la ricalcola a runtime. Sul gradino: sovraelongazione massima della tabella 1,18E-01, sottoelongazione massima della tabella −1,18E-01 (somme di coda delle righe, esatte). Quantizzazione: per `f` nel cassetto della riga `m` la risposta cambia al più di `π·ν·W1/N_ph` (§6.3); l'arrotondamento dei pesi (al più `6·2^-53` per peso) è parte della definizione del metodo.

### 8.4 Determinismo

Ogni campione d'uscita è una funzione pura della sua riga e degli ingressi, calcolata con la sequenza normativa e senza riduzioni fra pixel: uscita, coverage, varianza e report bit-identici con 1, 2, 4 worker e ogni altezza dei blocchi (T-M3G-DET-01). Nessuna funzione della libm entra nel resampling (la tabella è fissa, i polinomi usano `+ − ×`), quindi l'uscita è bit-identica anche fra CPU diverse con lo stesso ambiente FP; il codice scalare è comune ai percorsi `cpu_scalar` e `cpu_avx2` (L12 = C) e il percorso risolto va nel campo `backend` del nodo. La versione dell'algoritmo (`resample.c06.v1`), l'interpolatore, `τ`, la politica, il modo, la trasformazione (modello, parametri, parità) e l'impronta della tabella sono nella chiave del nodo (ADR-05). Nessun seed.

## 9. Fixture, metriche, soglie e gate

### 9.1 Fixture (FIX-SYN-WARP-01 parte g, G3a; oracle G3b)

Scene con verità analitica sull'area del pixel: campo costante; gradiente lineare; polinomio di grado 2; delta d'ingresso; somme di coseni con frequenze strettamente dentro le bande `1/16`, `1/8`, `1/4`, `3/8` (mai sul bordo di una banda); gaussiana isotropa `σ = 8`, `Φ = 1` (§6.3); gradino verticale. Trasformazioni con oracle esatto: traslazione intera; traslazione diadica (`1/2`, `1/4`, `3/8` per asse, compresa la fase `1/2` del nearest e una fase a metà fra due righe della tabella); rotazione pitagorica `(4/5, 3/5)`; scala diadica `s ∈ {1/2, 3/4, 5/4, 2}`; affine razionale `[[1, 1/4], [−1/8, 3/4]]`; ciascuna anche con `parity = mirrored`. Buchi di pixel invalidi in posizioni note (bit di saturazione e bit di calibrazione), bordi dell'immagine; rumore bianco e correlato (RGB da debayer secondo M3.d) per le varianze; immagini con coverage per lo stop L16. Coordinate base 0. Nessun codice del prodotto nella fixture né nell'oracle.

### 9.2 Test

Classi di ADR-09.b §b.3 (riga C-06); tolleranze calcolate per caso prima della misura con le formule di §6 e §7 (funzioni di `tools/c06_conti.py` ricodificate nel test, che ritrova le righe delle tabelle di §6.2, §6.3, §7.2).

| Test | Unità | Regole | Casi e criteri | Classe |
|---|---|---|---|---|
| T-M3G-KER-01 | G4 | §2.2, §8 | Pesi di ogni interpolatore per fase uguali bit per bit all'oracle razionale che riesegue la sequenza normativa (nearest, bilineare, Keys) su fasi diadiche e non diadiche, comprese `f = 0`, `f = 1/2`, `f` a `2^-40` da 1; coppia `(i0, f)` con `f = fl(x − i0)` uguale bit per bit all'oracle anche sulle posizioni in `(−1/2, 0)` della rotazione pitagorica (bordo sinistro e alto, coefficienti non diadici), con pesi e riga di Lanczos-3 scelti da quella `f`, e con `x = −2^-60` (`f` arrotondata a 1: `i0 + 1`, `f = 0`); ordine dei tap; somma dei pesi per asse (1 esatta per Lanczos e nearest; per Keys entro `Σe + γ_3·(W1 + Σe)`); pesi firmati di Keys e Lanczos; impronta SHA-256 della tabella uguale a quella di §8.3; ogni peso della tabella entro `6·2^-53` dal valore di Lanczos normalizzato valutato in intervalli dall'oracle; regole di parità del nearest e della fase di tabella; posizioni e `Ĵ` uguali bit per bit all'oracle; con `parity = mirrored` la parte lineare `M = L·F` | E (0 contro la sequenza normativa), B |
| T-M3G-SIG-01 | G6 | §6.2, §6.3 | Campo costante (ogni kernel), traslazione intera (ogni kernel, uscita uguale all'ingresso bit per bit), gradiente lineare (bilineare, Keys), polinomio di grado 2 (Keys): uscita uguale all'oracle che riesegue la sequenza (0) e distanza dalla verità entro `E(p)·X + G·e_x + ½ ulp_T` (`G` = 0 per campo costante e traslazione intera), discretizzazione 0 | E |
| T-M3G-SIG-02 | G6 | §6.3 | Scene a coseni nelle quattro bande, delta, gradiente con traslazione subpixel, rotazione, scala e affine, per ogni interpolatore: criterio di §6.3 con le due parti separate, D contro `D_ker`, E contro `E(p)·X + G·e_x`; trasformazione composta `T∘F` con `parity = mirrored` contro l'oracle razionale, con la riflessione omessa o applicata due volte che fa fallire il test (scarto di almeno mezzo pixel sulla scena a coseni a banda `1/8`) | D più E |
| T-M3G-FLUX-01 | G6 | §1, §6.3 | Gate del flusso integrato, per ogni interpolatore: scena gaussiana di §6.3 con `s ∈ {1/2, 2}`, `J = s·I` e `J = s·R`; per ogni pixel interno `|y_p − F_p| ≤ |det J|·(D_ker + D_imp) + E(p)·X + ½ ulp_T`; somma sui pixel interni contro `∫_U s` (integrale analitico sull'unione delle impronte, con `erf`) entro la somma delle tolleranze dei pixel; il prodotto senza il fattore `|det J|` (mutazione) fallisce al picco | D più E |
| T-M3G-SB-01 | G6 | §1, §6.3 | Gate della brillanza superficiale, stessa scena e stesse trasformazioni: `|y_p − b_p| ≤ D_ker + D_imp + E(p)·X + ½ ulp_T`; anche su scene a coseni con `D_imp` esatto; il modo flusso sulla stessa scena fallisce il criterio al picco (tabella F di §6.3) | D più E |
| T-M3G-RING-01 | G6 | §8.2, §8.3 | Gradino: per bicubica e Lanczos-3 i valori dei pixel attorno al gradino uguali alla risposta analitica (oracle, tolleranza `E(p)·X`) a ogni fase della fixture, con il massimo `2/27` di Keys raggiunto a `f = 1/3` e quella della tabella alla sua riga; nearest e bilineare: nessun valore fuori da `[0, 1]` oltre `E(p)·X` | E |
| T-M3G-COV-01 | G5 | §7.2 | Coverage uguale bit per bit all'oracle che riesegue la sequenza normativa, e contro l'oracle razionale esatto entro il bound di §7.2 del caso: bordi dell'immagine, buchi invalidi, rotazione pitagorica, scale `1/2`, `2`, affine, `parity = mirrored`; coordinate locali `d` arrotondate (`x ∈ (−1/2, 0)` non diadico; `x = 1 + 2^-52` con la cella `i = −7` della classe C-BIG (celle visitate da −7 a 9)) e un vertice estremo a meno di `e_g` da un mezzo intero con coordinate globali grandi, dove senza il margine `μ_c` una cella con area non nulla resterebbe fuori; Lanczos con somma dei pesi 1 e coverage < 1; nearest con campione valido e coverage parziale; proprietà: `[0, 1]`, 1 esatto con tutte le celle valide, 0 esatto senza, coverage diversa dalla somma dei pesi, coverage 0 → `support_incomplete`; `n_req(J)` per le classi di §7.2, numero di celle visitate al più `n_req(J)`, e stop `resample.footprint_over_cap` con `n_f = n_req − 1` | E (valore), B |
| T-M3G-EDGE-01 | G5 | §7.3 | Ogni combinazione ammessa di §7.3: valori, validità, varianza cambiata dalla rinormalizzazione (riga con `r = b/S_v`), politica nella provenance; combinazione non ammessa (`accept_flux_loss` su bicubica e Lanczos-3, punto 110 a) → `resample.policy_not_allowed`; `τ` assente, in più o fuori dominio → `resample.param.renorm_min_sum`; nearest con il campione scelto invalido e l'impronta in parte su celle valide → invalido con l'unione dei bit e `support_incomplete`, mai 0; `renormalize` con `S_v = 0` (bilineare) e con `S_v < τ` (Keys, Lanczos) → invalido; conteggio nel report dei pixel validi con tap esclusi, per politica, anche con un tap escluso fuori dall'impronta (coverage 1) | B |
| T-M3G-MASK-01 | G5 | §7.4 | Bit trasferiti con la stessa mappatura `T∘F` di pesi e coverage, unione dei bit dei tap con `b ≠ 0`; trasformazione asimmetrica in cui `T⁻¹` al posto di `T` o la riflessione omessa spostano la maschera (il test fallisce sul prodotto mutato) | B |
| T-M3G-META-01 | G6, G8 | §2.3, §7.4 | Come `plans/M3g.md` §7: `variance_scope = marginal` con il piano di varianza e assente senza; blocco fra canali presente e nullo per `rgb` `independent` con varianza; `demosaic` assente; `samples.interpolated`; coverage per ogni piano; `conserved_quantity` dal parametro (due valori) con `ASTRCONS` scritta e riletta, valore ignoto `fits.conserved_quantity`, `BUNIT` invariata; `equivalent_content` su `conserved_quantity` e `wcs_status`; provenance completa (§10.2) | B |
| T-M3G-STOP-01 | G4, G6, G11 | §2, §6.1, §10.1 | Ogni stop di §10.1 con il suo caso, 0 calcoli (contatore del `fault_injector`) e nessun artefatto; compresi: ingresso con coverage già presente, anche tutta 1 (`resample.input_coverage`, anche per la funzione pura); parametri del nodo assenti o fuori dominio; modello non ammesso; parità assente, ignota o incoerente col segno di `det`; `|M_ij| = 1,5·L_max`, `|t| = 1,5·t_max`; parametri non finiti, anche una sola traslazione (`resample.transform_domain`); `det` calcolato pari a 0 con qualunque parità (`resample.jacobian_degenerate`, non `resample.parity`); `Ĵ = det_min/2`; `q̂ = 2·q_R`; più guasti insieme con il codice del primo nell'ordine di §10.1, lo stesso che attende ADR-06: una trasformazione fuori dominio con budget sotto `B_min` dà lo stop di budget senza lettura dell'artefatto (picco del pool 0), un parametro del nodo fuori dominio con parità assente dà lo stop del parametro, una parità assente con impronta oltre `n_f` dà `resample.parity`; pesi in sottoflusso (`result_nonfinite`); riga di un campione invalido; e i casi di `plans/M3g.md` §7 | B |
| T-M3G-PB-01 | G7 | §6.4, §6.5 | Come `plans/M3g.md` §7 (fornitore della covarianza per riferimento), con le righe di §6.4 | E (regola I) |
| T-M3G-DET-01 | G11 | §8.4 | Come `plans/M3g.md` §7: bit-identità con 1, 2, 4 worker e altezze dei blocchi; chiave diversa per ogni elemento di §8.4; `ASTRO_TEST_SIMD=avx2` sulle stesse attese | B |
| T-M3G-MEM-01 | G11 | ADR-06, §7.5 | Casi di ADR-06 «Estensione M3.g»; `q` dalla colonna `TAPS` di §8.1 (1, 4, 16, 36); fornitura a M3.h di §7.5: ogni tap e ogni cella di ogni pixel del tile dentro la finestra, per tile ai bordi, con rotazione e con `L_max`; `stack_preimage_jacobian` su una pila di tre frame uguale ai valori esatti `max_i ⌈|M^(i)_ab|·2^16⌉` (massimo preso da frame diversi per componenti diverse, un caso con `|M_ab|·2^16` intero e uno non intero, `parity = mirrored`); finestra allargata di `r` per lato con `r_u = ⌈max_i ρ_K⌉ + r` contenuta in `h_w` righe e `w_w` colonne, con rotazione di 45° e con `L_max` | B |
| T-M3G-JOB-01, T-M3G-RES-01, T-M3G-E2E-01 | G11, G13 | — | Come `plans/M3g.md` §7; E2E contro l'oracle con le tolleranze di questo campo | B, E |
| T-M3G-REAL-01 | G13 | — | PUB-REG-01, classe R secondo L13 e il protocollo G2 | R |
| T-M3C-VAR-06 | G6, G7 | §6.4, §6.5 | ADR-17.b §b.12; righe e segnale con la tolleranza di questo contratto (0 contro la sequenza normativa); covarianze con la regola I | E |
| T-M3C-VAR-07 | G12 | §6.5 | ADR-17.b §b.12 MC-lin, criterio (A) con `τ_k` di §6.5; `K`, seed, `m`, `Δ_max` e potenza nel protocollo G2 (`α = 10⁻³` con Bonferroni, mancata discriminazione ≤ 10⁻⁶) | S |
| T-M3C-VAR-10, T-M3C-VAR-11 | G6, G11, G12 | §3, §2.3 | ADR-17.b §b.12 | B, C |

**Valori di confronto per il gate.** G4 registra in `docs/evidence/M3g-G4.md` con `tools/evidence.py` l'impronta SHA-256 della tabella calcolata dal test e il massimo scarto fra tabella e Lanczos in intervalli; G5 il massimo scarto della coverage dall'oracle razionale accanto al bound per classe; G6 in `docs/evidence/M3g-G6.md`, per interpolatore e per caso, le due parti D ed E misurate accanto alle tolleranze, l'errore di flusso e di brillanza, la sovraelongazione; la ricerca di brevetti di §4 ripetuta. I valori misurati non cambiano nessuna soglia (ADR-09.b, «Regole comuni»).

## 10. Failure mode, warning e provenance

### 10.1 Stop

Ogni stop porta codice, categoria e contesto (parametro, valore, limite, identità) secondo ADR-05; nessun ramo di ripiego: nessun cambio di interpolatore, politica, modo o WCS, nessuna trasformazione sostitutiva, nessun troncamento dell'impronta.

| Stop | Categoria | Dove | Unità | Test |
|---|---|---|---|---|
| `resample.param.interpolator` | `invalid_input` | §2.4 | G6, G11 | T-M3G-STOP-01 |
| `resample.param.border_policy` | `invalid_input` | §2.4 | G6, G11 | T-M3G-STOP-01 |
| `resample.policy_not_allowed` | `unsupported` | §7.3 | G5 | T-M3G-EDGE-01 |
| `resample.param.renorm_min_sum` | `invalid_input` | §2.4, §7.3 | G5 | T-M3G-EDGE-01 |
| `resample.param.conserved_quantity` | `invalid_input` | §2.4 | G6, G11 | T-M3G-STOP-01 |
| `resample.param.wcs_reference_source` | `invalid_input` | §2.4 (punto 25) | G11 | T-M3G-STOP-01 |
| `resample.transform_model` | `unsupported` | §2.2 | G4, G11 | T-M3G-STOP-01 |
| `resample.transform_direction` | `invalid_input` | §2.2 | G4, G11 | T-M3G-STOP-01 |
| `resample.parity` | `invalid_input` | §2.2 (punto 88) | G4, G11 | T-M3G-STOP-01 |
| `resample.transform_domain` | `invalid_input` | §2.2 | G4 | T-M3G-STOP-01 |
| `resample.jacobian_degenerate` | `invalid_input` | §2.2 | G4 | T-M3G-STOP-01 |
| `resample.output_grid` | `incompatible` | griglia d'uscita diversa da quella del riferimento (punto 6) | G11 | T-M3G-STOP-01 |
| `resample.row_invalid_sample` | `invalid_input` | §6.4 (L3) | G4 | T-M3G-STOP-01 |
| `resample.cfa_input` | `unsupported` | §2.3 | G6, G11 | T-M3G-STOP-01 |
| `resample.input_coverage` | `unsupported` | §2.3 (L16) | G6, G11 | T-M3G-STOP-01 |
| `variance.scope_unknown` | `unsupported` | §2.3 (punto 16) | G6 | T-M3G-STOP-01 |
| `var.marginal_input` | `unsupported` | §2.3, ADR-17.b §b.8 | G6, G7 | T-M3C-VAR-11, T-M3G-STOP-01 |
| `result_nonfinite` | `numeric` | §6.1 (ADR-17.b §b.10) | G4, G6 | T-M3G-STOP-01 |
| `resample.param.footprint_cells`, `resample.footprint_over_cap`, `resample.checkpoint_scratch` | ADR-06 | ADR-06 «Estensione M3.g»; §7.2 per `n_req` | G11 | T-M3G-MEM-01, T-M3G-COV-01 |
| `op.phase_blocked`, `op.linearity_blocked` | `incompatible` | ADR-03.b §b.14 | G11 | T-M3G-STOP-01 |
| `dag.missing_parent` | `graph` | artefatto della registrazione assente: il nodo dipendente si ferma (ADR-05; punto 26) | G11 | T-M3G-STOP-01 |
| `gwcs.*`, `wcs.artifact_*` | ADR-10 §w.10 | sorgente `artifact` (punto 101 d: codici ripresi, non ridefiniti) | G11 | T-M3G-STOP-01 |

Ordine nel preflight del job, quello di ADR-06, «Estensione M3.g» (nessuna lettura dell'artefatto della registrazione, dell'artefatto WCS o degli artefatti a monte precede il piano): (0) artefatto della registrazione assente, `dag.missing_parent`, prima del job; (1) controlli che si leggono dai parametri e dagli header: riga `resample` (fase, poi linearità), coverage d'ingresso, CFA, ammissione della varianza, parametri del nodo (§2.4, compresi `simd`, `wcs_reference_source` e `footprint_cells`); (2) lettura dell'header del frame di riferimento; (3) piano di memoria e suoi stop (ADR-06); (4) prenotazione; (5) lettura verificata dei file e controlli sul loro contenuto, nell'ordine dell'elenco di ADR-06: parità, direzione, convenzione (§2.2), poi modello e dominio `D_T` (§2.2 nell'ordine scritto), griglia d'uscita, identità, sorgente del WCS (`gwcs.*`, `wcs.artifact_*`), poi `n_req(J) > n_f` (`resample.footprint_over_cap`). Con più guasti vale il primo in quest'ordine (casi in T-M3G-STOP-01 e T-M3G-MEM-01). La funzione pura di G6 applica, nello stesso ordine, i controlli di (1) tranne la riga `resample` (ADR-03.b §b.14) e quelli di (5) sui propri argomenti.

### 10.2 Provenance e report

Nel nodo e nella provenance: `operator = warp.resample`, `contract = C-06`, versione dell'algoritmo `resample.c06.v1`, `interpolator`, impronta della tabella (Lanczos-3), `border_policy`, `renorm_min_sum` se presente, `conserved_quantity`, modello, parametri, `direction = frame_from_reference`, `coord_convention = base0_pixel_center_integer`, `parity`, `Ĵ`, `footprint_cells`, `backend`, `geometry_uncertainty = not_propagated`, `variance_propagation = linear_weights`, identità dell'artefatto della registrazione e del frame di riferimento, sorgente del WCS. Report `astro.resample_report.v1` (contenitore di G11): coverage per piano (minimo, massimo, pixel con coverage 0), pixel validi e invalidi per piano, pixel validi con tap esclusi per politica, grandezza conservata, card tolte e sostituite (ADR-03.b §b.20), blocco WCS di ADR-10 §w.7, `geometry_uncertainty`. Nessun warning sostituisce uno stop.

## 11. Ottimizzazione

Ammesse senza cambiare il contratto, purché l'uscita resti bit-identica alla sequenza normativa: pesi per asse calcolati una volta per riga o colonna d'uscita quando la fase si ripete (traslazione); tile con alone secondo la finestra di §7.5; batch di righe; parallelismo per blocchi d'uscita. Non ammesse: FMA, riordino delle somme, pesi 2D precalcolati con un'altra sequenza, tabella di Lanczos ricalcolata a runtime, un percorso SIMD con un'altra sequenza (L12). GPU in M7 con un proprio bound.
