# Protocollo preregistrato M3.h: test statistici della pila

**Preregistrato: si committa prima del primo record di misura dei test che regola e non si modifica dopo; una modifica è un protocollo nuovo con SHA-256 nuovo (§15).**

Versione 1. Unità H1 di `plans/M3h.md`. Fonti: `docs/contracts/C-07-stacking.md` §1, §2, §6.1-§6.6, §7, §9, §12, §14 (criteri, classi, test, limiti); `docs/contracts/ADR-09-algoritmi.md` §b.3, §b.4, T-M3-ADR09-01; `docs/contracts/ADR-17-varianza.md` §b.10 (regola I), §b.12 (MC-lin), «Sorgente della varianza degli input» (`noise_model`); `docs/contracts/C-06-resampling.md` del commit `6747b6a` (contratto chiuso di M3.g, SHA-256 `6a5e5d19695d3e58f5f6bb3fee6be565c680ad394cfbcecfd45a069f9d0143c9`) §2.2, §2.4, §6.4, §7.3, §8.1 (trasformazione, parametri del nodo, righe, bordi, pesi del kernel); `docs/contracts/C-04-stelle.md` §2.2, §4.4, §6.1-§6.3, §6.5, §6.7, §6.8, §10 (ricetta, fondo, detection, fit, G-NOISE-L, arresto con il decremento di Newton, scoring, stop), versione fissata alla chiusura dell'unità E0c (§9.10); `docs/decisions/M3-interfacce.md` punti 77, 100, 106, 108 e 111 (d), (e); `docs/evidence/M3b-protocollo.md` §1 (generatore e quantili). Criteri e classi stanno in C-07; qui ci sono fixture, seed, `K`, `P`, `T`, `m`, margini, regioni di accettazione, potenze e il progetto del test di §8.8 del piano master (C-07 §9.2, punto 108). Il record di ogni misura cita il commit e lo SHA-256 di questo file.

Conti: `python3 -S tools/check_m3h_protocol.py` (uscita 0; `--print` stampa i conti). Lo script ricalcola ogni numero di questo file e lo controlla nella riga o nella cella che lo dichiara; i parametri che non entrano in un conto li confronta con le proprie costanti; un censimento finale fallisce se una riga contiene un numero che nessun controllo copre, fuori dai riferimenti (sezioni, contratti, test, unità, punti, percorsi, seed) e dalle costanti strutturali 0, 1 e 2, che il censimento non conta; le formule in cui quelle costanti contano (`ŝ_H`, `Δ_max`, `t_lo` e `t_hi`, la dimostrazione del fatto 2) hanno controlli propri. Esegue `tools/m3h_conti.py` come processo per i numeri di C-07 che qui si usano e controlla lo SHA-256 di questo file scritto nel record `docs/evidence/M3h-H1.md` e quello di C-06 al commit citato (`git show`). Non chiama il prodotto: nessuna misura precede questo protocollo.

## 1. Regole comuni

**Ambito.** I test di classe S di C-07 §9.2 e §12: T-M3C-VAR-08 (parte MC), T-M3H-C07-05 (parte S), T-M3H-SNR-01 (parte S), T-M3H-SIG-01 (parte S), T-M3H-ART-01 (parte S) e T-M3H-BIAS-01 (parti S, compreso il test di §8.8, §9). Le caratterizzazioni di classe C collegate stanno in §10, i seed dei test E e B che estraggono in §11, i test fuori dal protocollo e la versione 2 in §12.

**Livello.** `α = 10⁻³` per test, Bonferroni sulle `m` statistiche del test, discriminanti e controlli insieme: ogni statistica al livello `α/m`, e un criterio bilaterale mette `α/(2m)` in ogni coda. I test S di questo protocollo sono sei: per la disuguaglianza di Boole la probabilità che almeno uno fallisca con prodotto e modello corretti è ≤ 6·10⁻³. Un fallimento si indaga; non si ripete con altri seed (ADR-09.b §b.3).

**Quantili normali** (bisezione su `erfc`):

| `m` | `α/(2m)` | `z_(1−α/(2m))` |
|---|---|---|
| 1 | 5.000·10⁻⁴ | 3.2905 |
| 5 | 1.000·10⁻⁴ | 3.7190 |
| 6 | 8.333·10⁻⁵ | 3.7648 |
| 8 | 6.250·10⁻⁵ | 3.8361 |
| 10 | 5.000·10⁻⁵ | 3.8906 |

Mancata rilevazione dichiarata di ogni test con potenza: `β = 10⁻³`, `z_(1−β) = 3.0902`.

**Generatore.** `gauss_stream` di `tests/fixtures/syn_cal.hpp` (`docs/evidence/M3b-protocollo.md` §1): un `std::mt19937_64` per flusso, costruito col seed della tabella di §2; metodo polare di Marsaglia con `U = (w >> 11)·2⁻⁵³`, `z` consumate in sequenza su tutto il flusso. Prima della misura il test verifica che il 10000° valore di un `std::mt19937_64` costruito di default sia 9981545732273789042, valore prescritto dallo standard C++; se non lo è, si ferma senza misura. Fatto: `v₁` e `v₂` sono multipli di 2⁻⁵², quindi `s ≥ 2⁻¹⁰⁴` e `|z| ≤ sqrt(−2 ln s) ≤ sqrt(208 ln 2) = 12.0073 < 12.011`; i margini e i maggioranti deterministici di questo file usano `|z| ≤ 12.011`. Lo scarto della distribuzione di `z` da `N(0, 1)` (discretizzazione di `U`, arrotondamenti di `ln`, `sqrt` e dei prodotti, troncamento delle code, asimmetria di `v = 2U − 1`, che vale `−1` ma mai `+1`) è un limite dichiarato fuori dal margine, uguale per ogni test e riportato nel record. Ordine del flusso, se il test non dice altro: realizzazione `k` crescente; dentro, frame per indice di generazione (mai l'ordine canonico, che dipende dai digest); dentro, pixel in ordine di riga (`y` crescente, poi `x`); solo i campioni con varianza > 0 consumano estrazioni.

**Campioni.** f64. Campione `x̂ = fl(S + fl(σ·z))`: prima `σ·z`, poi `+ S`, ciascuno arrotondato in f64; con `σ` potenza di due il prodotto è esatto. La verità è la distribuzione continua con i parametri dichiarati (ADR-09.b §b.3); lo scarto d'arrotondamento dell'ingresso `r = x̂ − (S + σz)`, noto in razionali, entra nel margine `τ_k`.

**Margini deterministici `τ_k`.** Per la realizzazione `k` e la grandezza confrontata, `τ_k` è l'ampiezza dell'intervallo della regola I (ADR-17.b §b.10): l'oracle riesegue la sequenza di C-07 §6.1-§6.5 (e, dove c'è, la catena di ADR-16.b §b.12 e le righe di C-06) in aritmetica degli intervalli su razionali, dagli ingressi realizzati come intervalli puntuali, con i pesi riportati dal prodotto come ingressi puntuali e il fattore `[1 − u, 1 + u]`, `u = 2⁻⁵³`, per ogni operazione arrotondata; più lo scarto `r` degli ingressi propagato coi coefficienti della statistica; più mezzo ulp del `sample_type` se è f32. `τ_k` dipende solo dagli ingressi e dalla sequenza, mai dal valore del prodotto. Criterio binario, parte di ogni test S: ogni valore del prodotto confrontato sta nel suo intervallo. Implementazione dell'oracle come in M3b-protocollo §1 (estremi in long double allargati di `(u + 2⁻⁶⁰)|·|`). Una realizzazione che non soddisfa le condizioni della regola I (underflow, denominatore il cui intervallo contiene 0) o in cui gli intervalli di `x − μ` e della soglia di `sigma_clip` si sovrappongono esce prima della misura ed è contata nel record; nei test del segno vale la regola dei pareggi.

**Quantili e regioni.** χ²: gamma incompleta regolarizzata invertita, con `tests/unit/chi2_exact.hpp` nel test (C-02.a §9) e serie e frazione continua in dominio logaritmico nello script; per la potenza le code in dominio logaritmico. Binomiale con `p = 1/2`: aritmetica intera esatta (script e test). Binomiale con `p` irrazionale (T-M3H-C07-05): somma dei termini in dominio logaritmico, con la distanza relativa delle code dal livello verificata ≥ 10⁻⁶, così che gli interi della regione non dipendano dall'arrotondamento. Regione `[a, b]`: `a` il massimo intero con `P(X < a) ≤ α/(2m)`, `b` il minimo con `P(X > b) ≤ α/(2m)`; il test passa se il conteggio sta in `[a, b]`. La funzione di mancata rilevazione non è monotona in `T`: ogni `T` di questo file è verificato. Prima della misura il test ricalcola quantili e regioni: un quantile diverso di più di 10⁻⁴ dal valore scritto qui, o un intero di una regione diverso, è un ricalcolo difettoso e il test si ferma senza misura.

**Pareggi dei test del segno.** Una prova si scarta e si conta se l'intervallo della regola I della statistica contiene la verità, o se un confronto di `sigma_clip` della prova è ambiguo: la decisione dipende solo dagli ingressi realizzati. `T` è il numero delle prove senza pareggio e la regione si ricalcola con la stessa regola per il `T` realizzato. Le mancate rilevazioni dichiarate valgono per il `T` nominale; il record riporta anche quella ricalcolata per il `T` realizzato, con le stesse alternative (attesa uguale: pareggi attesi 0). Fatto: con le fixture di questo file (verità 0 esatta, oppure la condizione di binade di §6) lo stimatore in aritmetica esatta sugli ingressi arrotondati è dispari nel rumore, e fuori dai pareggi il segno calcolato è quello esatto. La probabilità di un pareggio per prova è dell'ordine dell'ampiezza relativa della regola I; l'asimmetria che le esclusioni possono indurre è un limite dichiarato fuori dal livello, con il conteggio nel record (atteso 0).

**Seed di sviluppo e del gate.** Due insiemi disgiunti per test (§2). Prima del record ogni esecuzione usa i seed di sviluppo; il test sceglie l'insieme con una costante nel proprio sorgente, `sviluppo` durante le unità. Il passaggio a `gate` è un commit a sé, l'ultimo prima del run del record, e il primo run con i seed del gate che valuta anche un solo criterio è la misura registrata. Un run interrotto dall'esterno (timeout, kill, memoria, build fallita) prima di valutare un criterio non è una misura e si ripete identico sullo stesso commit; un run interrotto dopo si ripete identico, senza commit in mezzo, e i criteri già valutati vanno nel record. Una terminazione anomala per causa del prodotto (segnale, sanitizer, abort) è un FAIL. Ipotesi procedurale dichiarata, che gli strumenti non verificano: nessuno esegue un test coi seed del gate prima del commit di passaggio, nemmeno fuori da Git.

**Ordine dei controlli.** Ogni run esegue due fasi. Fase 1, senza chiamare il prodotto: verifica del generatore; ricalcolo di quantili e regioni; generazione delle realizzazioni; conteggio delle estrazioni di ogni flusso (§13); condizioni delle fixture (binade, mediana del flat, regola I sulle realizzazioni senza rumore). Un controllo che fallisce ferma il run senza misura. Fase 2: prodotto e criteri. Nessun criterio si valuta né si stampa prima della fine della fase 1. Uno stop del prodotto su una realizzazione è un FAIL del test.

**Stop stocastici del percorso.** Il livello vale solo se nessuno stop che dipende dai valori realizzati scatta con un prodotto corretto. T-M3H-C07-05, SNR-01, SIG-01, ART-01, BIAS-01 (a): pile mono da file con `level_rel_tol = none`, pesi dichiarati o assenti; fra gli stop di C-07 §10.2 nessuno dipende dai valori dei campioni finiti, quindi la probabilità è 0. T-M3C-VAR-08: gli stop della calibrazione che dipendono dai valori (mediana del flat non positiva) non scattano con `|z| ≤ 12.011` e i valori di §3.1, e la fase 1 verifica la mediana del flat su ogni realizzazione; probabilità 0. Test di §8.8 (§9): `stars.noise_inconsistent` ha probabilità 0, perché un light 256 × 256 ha al più 65536 pixel usati, sotto `N_NOISE_MIN = 80000` di C-04 §6.5, e G-NOISE-L è `not_evaluable`; `stars.max_candidates`, `stars.none_detected`, `stars.background_not_evaluable` e `stack.frame_lost` con `weight_not_computable` (meno di 3 stelle nello scoring, C-04 §6.8) dipendono dal comportamento di C-04 sulle 25 stelle della fixture e sul rumore di fondo, e il protocollo non ne dimostra un maggiorante. Per loro, e per gli stessi stop nei controlli (c) e (d), uno stop resta un FAIL; la loro probabilità con un prodotto conforme è un limite dichiarato fuori dal livello, come la distribuzione di `z`, con il conteggio nel record (atteso 0).

**Ingressi da file.** Dove il test non usa il percorso del prodotto, i frame sono immagini lette da file attraverso il confine di lettura verificata (C-07 §2.1, L11 = E): mono, f64, fase `calibrated`, `lin = linear`, `variance_scope = independent` con piano `VARIANCE` uguale alle varianze vere, `COVERAGE` = 1, stessa `exposure_s`, WCS assente su tutti; il report porta `imported_independence_not_verified`.

## 2. Riepilogo

| Test | Classe | Unità | `m` | Dimensioni | Seed del gate | Seed di sviluppo |
|---|---|---|---|---|---|---|
| T-M3C-VAR-08 | S, MC-lin con potenza | H10 | 8 | `K = 4000` | 202611118001…202611118006 (R1…R6) | 202611118051…202611118056 |
| T-M3H-C07-05 | S, con potenza | H10 | 1 | `K = 25`, `P = 4096`, `T = 102400` | 202611118011 | 202611118061 |
| T-M3H-SNR-01 | S, con potenza | H10 | 10 | `K = 2`, `P = 4096`, `K·P = 8192` | 202611118021…202611118025 (L1…L5) | 202611118071…202611118075 |
| T-M3H-SIG-01 | S, con potenza | H10 | 5 | `K = 500`, 64 stelle, `T = 32000` | 202611118031 | 202611118081 |
| T-M3H-ART-01 | S, con potenza | H10 | 6 | `K = 32`, `P = 1024` per gruppo, `T = 32768` | 202611118032 | 202611118082 |
| T-M3H-BIAS-01 | S, con potenza | H10 | 8 | (a) `K = 8`, `P = 4096`, `T = 32768`; (b) `K = 1495`; (c), (d) `K = 48`, `P = 10000` | 202611118041…202611118046 | 202611118091…202611118096 |

Seed di T-M3H-BIAS-01, nell'ordine: (a) flusso omoschedastico, (a) flusso eteroschedastico, (b) test di §8.8, (c) controllo, (d) frame della pila, (d) frame dei pesi. Fatto (script): tutti i seed di questo file sono distinti, stanno nei blocchi di 12 cifre 2026111180xx…2026111186xx e non compaiono negli altri protocolli presenti in `docs/evidence/`.

## 3. T-M3C-VAR-08, parte MC (H10)

**Grandezza e ipotesi.** Varianza della pila con master comuni (C-07 §6.4; ADR-17.b §b.6). Ipotesi nulla: il prodotto calcola calibrazione, resampling e pila secondo i contratti entro `τ_k` e riporta `V` secondo C-07 §6.4; le sorgenti seguono la fixture. Allora `(K − 1)·var_K(φ_lin)/V ~ χ²_(K−1)` esattamente e, se vale (A), (B) fallisce con probabilità ≤ `α/m` (fatti di ADR-17.b §b.12).

**Criteri.** (A), (B), (C) di ADR-17.b §b.12 con `K = 4000`; `τ_k` = ampiezza dell'intervallo della regola I della realizzazione `k` (catena di ADR-16.b §b.12 composta con le righe e con la sequenza di C-07 §6.1 sui pesi della ricetta; C-07 §9.2); `Δ = sd_K(φ_ex − φ_lin) + sqrt(K/(K − 1))·max_k τ_k`. Statistiche: `φ = Ŝ(p)` della pila nei pixel delle statistiche, `m = 8`.

**Quantili di VAR-08.** `χ²_3999` alle code `α/16`: `q_lo = 3665.0372`, `q_hi = 4351.2486`.

### 3.1 Fixture

Comune: immagini mono f64 in memoria, `variance_source = plane`, piani uguali alle varianze vere; deviazioni standard sui pixel con rumore `σ_L = 1/2` (light), `σ_B = 1` (bias master), `σ_F = 1/2` (flat master) ADU, varianze uguali ai quadrati esatti. Valori veri: `B* = 512`, `N* = 8192` ADU, `normalization = global_median` sull'intero flat. Scene R1…R4: immagini 8 × 8, pixel delle statistiche `p0 = (0, 0)` e `p1 = (1, 0)`; gli altri pixel senza rumore, con `Q* = 1`, `F* = L* = 512 + 8192`. Con flat: `F* = 512 + N*·Q*`, `L* = 512 + ρ·N*·Q*`, quindi `C* = ρ·N*`; `p0`: `ρ = 1/2`, `Q* = 5/4`; `p1`: `ρ = 2`, `Q* = 3/2`. Senza flat (`flat.none`): `L* = 4608` in `p0`, `C* = 4096`. Il flat ha rumore solo nei pixel delle statistiche, quindi 62 pixel su 64 hanno `Fc = N*` esatto e `N = N*` per costruzione (condizione di ADR-17.b §b.12; il test la verifica su ogni realizzazione, fase 1). Pesi: `mean`, oppure `weighted_mean` con `weights_source = declared` e pesi (1, 1, 2, 2, 3, 3, 4, 4) ai frame per indice di generazione. Registrazione: nodi `warp.resample` di C-06 con `interpolator = bilinear`, `border_policy = invalidate`, `conserved_quantity = integrated_flux` (C-06 §2.4), modello `translation` con parità `direct`; R1…R4 traslazione nulla; R5 frame `i` traslato di `(i, 0)` pixel, `i = 0…7`, light e master 16 × 8, rumore solo nel pixel `(i, 0)` del light `i` e nei pixel `(0…7, 0)` del bias, così che il pixel `p0` della pila legga in ogni frame un pixel diverso del master; R6 frame `i` traslato di `(i/8, 0)`, immagini 8 × 8, rumore solo nel supporto della riga di `p0`, cioè `(0, 0)` del light 0, `(0, 0)` e `(1, 0)` dei light 1…7 e del bias, con `L* = 4608` e `B* = 512` in quei pixel. Righe (fatto, C-06 §2.2, §6.4, §7.3, §8.1): con traslazione `t` intera la posizione `x = p + t` è esatta, `f = 0`, `w_0 = fl(1 − 0) = 1` e `w_1 = 0`, che non entra nella riga; con `Ĵ = 1` la riga è il solo tap `p + t` con peso 1 e il pixel è valido. In R6 la posizione di `p0` è `i/8`, esatta: `f = i/8`, pesi `1 − i/8` su `(0, 0)` e `i/8` su `(1, 0)`, esatti, peso 1 lungo `y`. Fase 2: le righe di `p0` riportate dal prodotto (C-06 §6.4) uguali a queste con tolleranza 0; una differenza è un FAIL. Fatto: sui pixel delle statistiche `σ_r = sqrt(Var(Fc))/Fc* ≤ 1.092·10⁻⁴ < 10⁻³` (condizione di ADR-17.b §b.12). Gli altri parametri obbligatori delle ricette di calibrazione li fissa la fixture di H10 nel codice, committato prima del record, con due vincoli: ogni ricetta è ammissibile e nei pixel delle statistiche nessun bit si accende (fase 2: un bit acceso è un FAIL).

| Scena | Ricetta | `N`, pesi | Sorgenti con rumore, nell'ordine del flusso | Estrazioni per realizzazione |
|---|---|---|---|---|
| R1 | `light.bias` + `flat.none` | 3, `mean` | L₀, L₁, L₂ in `p0`; B in `p0` | 4 |
| R2 | `light.bias` + `flat.none` | 8, `weighted_mean` | L₀…L₇ in `p0`; B in `p0` | 9 |
| R3 | `light.bias` + `flat.bias` | 3, `mean` | per `p0`, poi `p1`: L₀, L₁, L₂, B, F | 10 |
| R4 | `light.bias` + `flat.bias` | 8, `weighted_mean` | per `p0`, poi `p1`: L₀…L₇, B, F | 20 |
| R5 | `light.bias` + `flat.none`, traslazioni intere | 8, `mean` | L₀…L₇ nei pixel `(i, 0)`; B nei pixel `(0…7, 0)` | 16 |
| R6 | `light.bias` + `flat.none`, traslazioni subpixel | 8, `mean` | L₀ in `(0, 0)`; L₁…L₇ in `(0, 0)`, `(1, 0)`; B in `(0, 0)`, `(1, 0)` | 17 |

### 3.2 Valori preregistrati

`V` in razionali esatti dalle sensibilità di ADR-17.b §b.2 (con `Q = Fc/N`: `∂C_i/∂L_i = 1/Q`, `∂C_i/∂B = (ρ − 1)/Q`, `∂C_i/∂F = −ρ/Q`): `V = (Σ a_i² σ_L² + σ_B² (ρ − 1)² + σ_F² ρ²)/Q*²` con flat, `V = Σ a_i² σ_L² + σ_B²` senza; con le righe `r_it` di R6, `V = Σ_i a_i² Σ_t r_it² σ_L² + σ_B² Σ_t (Σ_i a_i r_it)²`. Modello ingenuo «frame indipendenti»: `V_0 = Σ a_i² Var(C_i)`, senza i termini fra frame del master comune. In R5 i frame leggono pixel diversi del master, quindi il modello dei frame indipendenti coincide con `V` (controllo senza potenza) e il modello discriminante è il limite di Cauchy–Schwarz `(Σ |a_i| sd_i)²` (C-07 §9.2).

| Statistica | `V` (ADU²) | `V_0` (ADU²) | `V_0/V − 1` | Modello di `V_0` | `Δ_max/√V` | log₁₀ P(mancata discriminazione) |
|---|---|---|---|---|---|---|
| R1 `p0` | 13/12 | 5/12 | −8/13 | frame indipendenti | 2.24·10⁻¹⁰ | −253.3 |
| R2 `p0` | 83/80 | 3/16 | −68/83 | frame indipendenti | 2.29·10⁻¹⁰ | −716.6 |
| R3 `p0` | 19/75 | 3/25 | −10/19 | frame indipendenti | 7.57·10⁻² | −32.5 |
| R3 `p1` | 25/27 | 1/3 | −16/25 | frame indipendenti | 5.50·10⁻² | −136.3 |
| R4 `p0` | 28/125 | 27/500 | −85/112 | frame indipendenti | 8.05·10⁻² | −214.2 |
| R4 `p1` | 163/180 | 3/20 | −136/163 | frame indipendenti | 5.56·10⁻² | −466.7 |
| R5 `p0` | 5/32 | 5/4 | 7 | Cauchy–Schwarz | 5.91·10⁻¹⁰ | −3771.3 |
| R6 `p0` | 1083/2048 | 215/2048 | −868/1083 | frame indipendenti | 3.21·10⁻¹⁰ | −651.9 |

**`Δ_max`.** Serve solo alla potenza. `Δ ≤ Δ_max = sqrt(K/(K − 1))·(D_det + τ_max)`, perché `sd_K(y) ≤ sqrt(K/(K − 1))·max_k |y_k|`. `D_det` è il maggiorante deterministico di `|φ_ex − φ_lin|` da `|z| ≤ 12.011`: senza flat solo l'arrotondamento degli ingressi; con flat in più il resto della catena `|C − C_lin| ≤ C*·(A·D + (1 + A)·D²/(1 − D))`, con `A = 12.011·(σ_L + σ_B)/Lc*` e `D = 12.011·(σ_F + σ_B)/Fc*` (da `C = N·Lc/Fc` con `Lc = Lc*(1 + α)`, `Fc = Fc*(1 + δ)`: `(1 + α)/(1 + δ) − (1 + α − δ) = −αδ + (1 + α)δ²/(1 + δ)`). `τ_max ≤ 2⁻⁴⁴·|C*|` maggiora la regola I della catena, delle righe e della media pesata (al più `6N + 7` operazioni arrotondate, fattore di cancellazione `(|L| + |B|)/|L − B|` ≤ 1.25). La mancata discriminazione è `P(t_lo ≤ χ²_3999 ≤ t_hi)` con `t_lo = 3999·max(0, sqrt(V_0 q_lo/3999) − 2Δ_max)²/V` e `t_hi = 3999·(sqrt(V_0 q_hi/3999) + 2Δ_max)²/V`, maggiorata dalla coda dalla parte di `V_0`.

**Regola di potenza.** Ogni statistica discriminante ha `|V_0/V − 1| ≥ 0.25` e mancata discriminazione ≤ 10⁻⁶ (tabella). I valori di R5 e R6 usano le righe di §3.1, fissate da C-06; se il prodotto riporta righe diverse il test è FAIL (fase 2), e la potenza non si ricalcola.

## 4. T-M3H-C07-05, parte S (H10)

**Grandezza e ipotesi.** Tasso dei rifiuti di `sigma_clip` sotto H0 (C-07 §9.2). Fixture: `mean` + `sigma_clip`, `κ_low = κ_high = 2.5`, `clip_max_iter = 1`, `clip_min_kept = 2`, `min_samples_per_pixel = 20`; `N = n = 20` frame da file, 64 × 64 (`P = 4096`), `S = 0`, `σ = 1` in ogni frame; `K = 25` realizzazioni. Campione designato di ogni pixel: quello del frame con indice di generazione 0. Statistica: numero dei campioni designati rifiutati, cioè la somma sulle realizzazioni del conteggio dei rifiutati del frame designato nel report (C-07 §10.3). Ipotesi nulla: il prodotto segue C-02.b §b.1 e i campioni sono iid gaussiani; allora il conteggio è `Bin(T, p_0)`, perché pixel e realizzazioni sono indipendenti e ogni pixel dà una prova.

**Valori.** Da `tools/m3h_conti.py`: `p_0 = 6.3478·10⁻³`; alternative `p(20, 2.25) = 1.6329·10⁻²`, `p(20, 2.75) = 2.0348·10⁻³`, divisore `n` `p(20, 2.5·√(19/20)) = 8.1951·10⁻³`. Con `T = 102400`: regione `[568, 735]` (`m = 1`, code ≤ `α/2`), mancata rilevazione `8.64·10⁻¹⁴⁹`, `8.96·10⁻⁹⁴` e `1.23·10⁻⁴` per le tre alternative, tutte ≤ `β`; distanza relativa minima delle code dal livello `3.5·10⁻²`. Un pixel con un confronto ambiguo (regola I) esce con tutte le sue prove; la regione si ricalcola per il `T` realizzato. La parte E (appartenenza esatta, caso sulla soglia) è di H4b; il tasso di rilevazione dei cosmici è una caratterizzazione (§10).

## 5. T-M3H-SNR-01, parte S (H10; gate)

**Grandezza e ipotesi.** SNR e bias dei metodi lineari a pesi fissati contro il modello (C-07 §9.2). Ipotesi nulla: il prodotto calcola `Ŝ` secondo C-07 §6.1 e la varianza secondo §6.4; allora `Ŝ(p) − S(p) ~ N(0, V)` con `V = Σ a_i² σ_i²` noto, indipendente fra pixel e realizzazioni. Fixture: frame da file 64 × 64, `S(p) = 1000 + (p mod 37)` ADU con `p = x + 64y`, `σ_i` per frame (tabella), `K = 2`, `P = 4096`. Per configurazione due statistiche:

- **bias**: `|media(Ŝ − S)| ≤ z_(1−α/(2m))·sqrt(V/(K·P)) + max_k τ_k`; potenza contro `δ = 0.1·√V` con mancata rilevazione ≤ `β`: `K·P ≥ ((z_(1−α/(2m)) + z_(1−β))/0.1)²`;
- **dispersione**: criterio (B) di MC-lin sui `K·P` scarti, `sd ∈ [sqrt(V q_lo/ν) − Δ, sqrt(V q_hi/ν) + Δ]`, `ν = K·P − 1`, `Δ = sd(φ_ex − φ_lin) + sqrt(K·P/(K·P − 1))·max τ`; più il criterio (C): il piano `VARIANCE` della pila uguale a `V` entro la regola I. Potenza contro `V_alt = 1.25·V` e `0.75·V` con mancata rilevazione ≤ `β`.

**Dimensioni di SNR-01.** `m = 10` (cinque configurazioni, due statistiche): `K·P` minimo 4874, scelto `K·P = 8192`, `ν = 8191`, `q_lo = 7702.4312`, `q_hi = 8698.4169` (`χ²_8191` alle code `α/20`). `Δ ≤ Δ_max = sqrt(K·P/(K·P − 1))·(2u·(1036 + 12.011·max σ_i) + 2⁻⁴⁴·1036)`: due arrotondamenti dell'ingresso, scena ≤ 1036 ADU, e la regola I come in §3.2; `Δ_max/√V ≤ 9.64·10⁻¹¹` in ogni configurazione. Le mancate rilevazioni della tabella usano gli estremi allargati di `2Δ_max` come in §3.2; alla prima cifra decimale del logaritmo coincidono con quelle senza `Δ`.

| Config. | Metodo | `σ_i` (ADU) | Pesi | `V` (ADU²) | log₁₀ P(mancata), `1.25·V` | log₁₀ P(mancata), `0.75·V` | Estrazioni |
|---|---|---|---|---|---|---|---|
| L1 | `mean` | 2, 2 | uniformi | 2 | −23.8 | −50.7 | 16384 |
| L2 | `mean` | 1, 1, 2, 2, 4, 4, 8, 8 | uniformi | 85/32 | −23.8 | −50.7 | 65536 |
| L3 | `weighted_mean` | 1, 1, 2, 2, 4, 4, 8, 8 | `1/σ_i²` | 32/85 | −23.8 | −50.7 | 65536 |
| L4 | `weighted_mean` | 1, 1, 2, 2, 4, 4, 8, 8 | 8, 7, 6, 5, 4, 3, 2, 1 | 359/432 | −23.8 | −50.7 | 65536 |
| L5 | `single` | 4 | — | 16 | −23.8 | −50.7 | 8192 |

Nuvole e rumore correlato: caratterizzazione di classe C (§10).

## 6. T-M3H-SIG-01, parte S (H10)

**Grandezza e ipotesi.** Perdita di segnale con PSF uguali: flusso d'apertura di sorgenti note dopo la pila, per metodo (C-07 §9.2, §12). Fixture: `N = 11` frame da file 128 × 128, `σ = 16` ADU in ogni frame, 64 stelle gaussiane circolari integrate sul pixel con FWHM 3 px, centri nei centri dei pixel `(8 + 16u, 8 + 16v)`, `u, v = 0…7`, flusso `F = 5000` ADU, fondo `b0 = 1280` ADU; scena `S(p) = b0 + Σ F·P̄(p)` calcolata in long double e arrotondata a f64, e la verità è quel valore f64. Apertura: disco di raggio 5 px attorno al centro, `n_A = 81` pixel. Statistica per stella e realizzazione: `X = Σ_{p∈A} (Ŝ(p) − S(p))`, somma esatta. Metodi sulle stesse realizzazioni: `mean`; `weighted_mean` dichiarato con `w_i = i + 1`; `mean` + `sigma_clip` con `κ = 3` (`N = 11` è il primo `n` non inerte), `clip_max_iter = 3`, `clip_min_kept = 2`; `median`; `winsorized` con `g = 2`; `min_samples_per_pixel = 11`. `m = 5`, `K = 500`, `T = 32000`.

**Forma normale** (`mean`, `weighted_mean`): `|media(X)| ≤ z_(1−α/10)·sqrt(V_X/T) + max τ`, con `V_X = n_A·σ²·Σ a_i²`; potenza contro `δ = 0.01·F = 50` ADU con mancata rilevazione ≤ `β`: `T ≥ ((z_(1−α/10) + z_(1−β))·sd_X/δ)²`.

| Metodo | `V_X` (ADU²) | `sd_X` (ADU) | `δ/sd_X` | `T` minimo |
|---|---|---|---|---|
| `mean` | 20736/11 | 43.418 | 1.1516 | 35 |
| `weighted_mean` | 26496/11 | 49.079 | 1.0188 | 45 |

**Forma del segno** (`sigma_clip`, `median`, `winsorized`): conteggio delle prove con `X > 0` nella regione della tabella di §8.1; potenza contro `|P(X > 0) − 1/2| ≥ 0.02`. Fatto (simmetria): la scena sta in `[1280.000, 1746.007]`, dentro `[1024 + 12.011σ, 2048 − 12.011σ] = [1216.176, 1855.824]`; quindi `S ± |σz|` resta nella binade `[1024, 2048)`, dove la griglia f64 è uniforme e contiene `S`, e `fl(S + e) − S` è dispari in `e` (anche nei casi di parità, perché `S + k·ulp` e `S − k·ulp` hanno la stessa parità). Gli stimatori in aritmetica esatta sono equivarianti per traslazione e dispari con `κ_low = κ_high`, quindi `X` esatto è simmetrico attorno a 0; fuori dai pareggi il segno calcolato è quello esatto. Picco della stella `466.007` ADU.

PSF diverse fra i frame: caratterizzazione di classe C (§10).

## 7. T-M3H-ART-01, parte S (H10)

**Grandezza e ipotesi.** Bias per gruppo di `m` campioni validi alle transizioni di conteggio (C-07 §12). Fixture: `N = 11` frame da file 96 × 32, `S = 0`, `σ = 1`; tre blocchi 32 × 32: A tutti i campioni validi (`m = 11`), B campioni dei frame 0, 1, 2 invalidi (`m = 8`), C campioni dei frame 0…5 invalidi (`m = 5`); i campioni invalidi hanno il bit `master_invalid` e valore 2²⁰, così che un campione invalido entrato nel valore si veda; solo i campioni validi consumano estrazioni; `min_samples_per_pixel = 5`. Metodi: `mean` (forma normale, criterio di §5 con `V = 1/m`) e `median` (forma del segno). Statistiche: due metodi per tre gruppi, `m = 6`; `P = 1024` pixel per gruppo, `K = 32`, `T = 32768` prove per gruppo. Forma normale: `K·P` minimo 4700. Forma del segno: §8.1. Parte E (scena costante dyadic senza rumore) e parte B: senza estrazioni.

## 8. T-M3H-BIAS-01 (H10; parte (b) di gate)

`m = 8`: (a) quattro test del segno, (b) test di §8.8 e stima diretta del bias (§9, due statistiche), (c) controllo con pesi stimati dagli stessi frame sui pixel di fondo, (d) controllo con pesi da dati disgiunti. `z_(1−α/16) = 3.8361`.

**(a) Bias dei metodi d'ordine e della rejection.** `N = 20` frame da file 64 × 64, `S = 0`, `K = 8`, `T = 32768` prove per metodo. Flusso omoschedastico (`σ = 1`): `median`; `winsorized` con `g = 2`; `mean` + `sigma_clip` con `κ_low = κ_high = 2.5`, `clip_max_iter = 5`, `clip_min_kept = 2`. Flusso eteroschedastico (`σ_i = 1` per `i` pari, 2 per `i` dispari): `weighted_mean` + `sigma_clip` dichiarato con `w_i = 1/σ_i²`, stessi parametri. `min_samples_per_pixel = 20`. Statistica: conteggio dei pixel con `Ŝ > 0`; regione e potenza in §8.1 (con `N = 20` una mediana inferiore dà circa 0.09, C-07 §9.2).

**(c) Controllo con pesi stimati dagli stessi frame** (C-07 §9.2). Geometria, stelle e parametri dei frame di §9.5, con `variance_source = plane` (piano uguale alle varianze vere, che non dipendono dai valori). FWHM dalle funzioni pure di C-04 (`fit_star`, `star_metrics`, regola della mediana di C-04 §6) sugli stampi centrati nei centri progettati, col fondo fissato `b0` esatto; i documenti di scoring entrano nella pila e i pesi `quality_noise` li calcola il prodotto. `𝒫`: i primi 10000 pixel in ordine di riga fuori dai 25 stampi 15 × 15. `Z_k = Σ_{p∈𝒫} (Ŝ_k(p) − S(p))/sqrt(P·V_p(a_k))`, `V_p(a) = Σ_i a_i² σ_ip²`, condizionato ai pesi `N(0, 1)` esatto. Righe dell'identità (§9.5): il supporto delle righe composte di un pixel è il pixel stesso, quindi gli stampi allargati di quel supporto sono gli stampi e due pixel distinti distano più del supporto; `𝒫` soddisfa la condizione di C-07 §9.2. Criterio `|Σ_k Z_k| ≤ z_(1−α/16)·√K + Σ_k τ'_k`, `τ'_k = Σ_{p∈𝒫} τ_kp/sqrt(P·V_p(a_k))`. Potenza contro un bias di `0.01·√V` per pixel con mancata rilevazione ≤ `β`: `K ≥ ((z_(1−α/16) + z_(1−β))/(√P·0.01))²`, cioè `K = 48` con `P = 10000`. C-07 §9.2 porta lo stesso criterio, con Bonferroni sulle otto statistiche del test (emendamento di H1, punto 111 e).

**(d) Controllo con pesi da dati disgiunti.** Come (c), ma i documenti di scoring vengono dai frame di un flusso indipendente (sesto seed di T-M3H-BIAS-01) con gli stessi parametri, e la pila dai frame del quinto seed: i pesi sono indipendenti da ogni dato impilato e le `Z_k` sono iid `N(0, 1)` esatte. `K = 48`, `P = 10000`, stesso criterio.

### 8.1 Regioni dei test del segno

| Test | `m` | `T` | `[a, b]` | Mancata rilevazione (`p = 0.52` o `0.48`) |
|---|---|---|---|---|
| T-M3H-SIG-01 | 5 | 32000 | [15667, 16333] | 3.03·10⁻⁴ |
| T-M3H-ART-01 | 6 | 32768 | [16043, 16725] | 2.60·10⁻⁴ |
| T-M3H-BIAS-01 (a) | 8 | 32768 | [16037, 16731] | 3.33·10⁻⁴ |

## 9. Test di §8.8 (T-M3H-BIAS-01, parte (b); gate)

### 9.1 Grandezza

Pila `weighted_mean` con `weights_source = quality_noise` e `quality_metric = fwhm_eq`, senza rejection, fatta dal percorso del prodotto completo: calibrazione con `variance_source = noise_model`, `stars.detect` di C-04 (detection, mappa del fondo, fit, scoring) su ogni light calibrato, resampling, pila. Per una stella `j` con apertura `A_j`, flusso d'apertura della pila `F̂_j = Σ_{p∈A_j} (Ŝ(p) − b0)`. Con `Ŝ = Σ_i a_i y_i`, `a_i = w_i/W`, `Σ_i a_i = 1`:

```
F̂_j − T_j(a) = Σ_i a_i e_ij + ρ,   T_j(a) = Σ_i a_i t_ij,   t_ij = Σ_{p∈A_j} (scena_i(p) − b0),   e_ij = Σ_{p∈A_j} n_i(p)
```

con `n_i(p)` il rumore del pixel e `ρ` l'arrotondamento. `T_j(a)` è la verità condizionata ai pesi: con PSF diverse la frazione del flusso nell'apertura cambia da frame a frame, e la pila osserva `P_S = Σ a_i P_i` (C-07 §1). Il bias è `E[Σ_i a_i e_ij] = Σ_i Cov(a_i, e_ij)`: nullo con pesi indipendenti dai dati (controllo (d)), diverso da zero se i pesi dipendono dal rumore delle aperture.

### 9.2 Da dove nasce l'accoppiamento

- **FWHM**: `q_i = (r_ref/r_i)²` con `r_i` la mediana della FWHM equivalente delle `n_s` stelle `measured` non `overlapped` del frame (C-04 §6.8); la FWHM della stella `j` si fitta sul suo stampo, che contiene i pixel dell'apertura. Accoppiamento d'ordine `1/n_s`.
- **Piano di varianza stimato dai valori** (`noise_model`, ADR-17.a): il piano vale `v̂_ip = rn² + max(X_ip − offset, 0)/g_i` col valore osservato `X_ip`, quindi `σ̂²_i` (C-07 §6.2), mediana del piano su tutti i pixel validi del light, dipende dai pixel dell'apertura. Accoppiamento d'ordine `n_A/n_pix`.
- **Mappa del fondo e detection di C-04**: leggono anche i pixel delle stelle e cambiano il valore iniziale dei fit, le àncore e i candidati vicini alla soglia. Canale fuori dagli intervalli di `R_k` (ipotesi H-LOC): lo comprende `R'_k`, e il test di §9.4 lo misura.

### 9.3 Maggiorante per realizzazione

**Notazione.** `J'` è l'insieme delle `k = 4` stelle designate. `R_j` è il quadrato 15 × 15 centrato sul centro progettato della stella `j` (stampo di C-04 con `stamp_side_px = 15`; contiene `A_j`, perché il raggio dell'apertura è 7 = semilato dello stampo, e con le righe dell'identità di §9.5 la controimmagine di `A_j` nel light è `A_j`); `R = ∪_{j∈J'} R_j`, 900 pixel per frame. Controfattuale: il rumore dei pixel di `R`, in ogni frame, sostituito da una copia indipendente con la stessa legge; tutto il resto uguale. `ã_i` sono i pesi che il prodotto calcolerebbe sui dati del controfattuale.

**Ipotesi H-LOC** (tetto con test, §9.4). In ogni frame `i` la mediana `r̃_i` che il prodotto calcola sul controfattuale sta in `[r_i^lo, r_i^hi]`, gli estremi del fatto 2 calcolati sulla lista dei dati. Condizione sufficiente: presenza e FWHM equivalente di ogni elemento della lista il cui stampo non interseca `R` uguali sui dati e sul controfattuale, perché allora `r̃_i` è la mediana di `O_i` e di elementi liberi con valori in `[ℓ, u]` (fatto 2). Le FWHM dei due fit coincidono solo entro la regola d'arresto (§9.4), quindi H-LOC si formula sugli estremi della mediana, che il test di §9.4 misura.

**Fatti** (per `r̃_i` il fatto 2, e da lì il 4 e il 5, valgono sotto H-LOC; `D'_i` e `R'_k`, che usano `r̃_i` misurato, valgono senza):

1. `ã` è funzione dei dati fuori da `R` e della copia, quindi indipendente dal rumore dei pixel di `R` e da ogni `e_ij` con `j ∈ J'`. Il valore del piano di varianza in un pixel è funzione del solo valore di quel pixel (ADR-17.a), quindi fuori da `R` non cambia; frame diversi sono indipendenti.
2. **Intervallo della FWHM.** Nel frame `i` cambiano solo gli elementi «liberi»: le `k` stelle designate (presenti o no nella lista realizzata) e le stelle della lista il cui stampo interseca `R`; ciascuno può mancare o valere qualunque FWHM nel dominio del fit `[ℓ, u]`, `ℓ = min_fwhm_px = 1.5`, `u = F_max = 7` (C-04 §6.3: FWHM di ciascun asse in `[min_fwhm_px, F_max]`, e la FWHM equivalente è la loro media geometrica). Con `O_i` le FWHM degli altri elementi della lista e `k_i` il numero degli elementi liberi, `r_i ∈ [r_i^lo, r_i^hi]`, e `r̃_i` per H-LOC, con `r_i^lo = med(O_i ∪ {ℓ}^(k_i))` e `r_i^hi = med(O_i ∪ {u}^(k_i))`, `med` la regola del progetto. Dimostrazione: aggiungere un valore ≤ di tutti non aumenta la mediana (con `n` pari la nuova mediana è l'elemento di rango `n/2` dei vecchi, con `n` dispari la media dei ranghi `(n − 1)/2` e `(n + 1)/2`), aggiungere un valore ≥ di tutti non la diminuisce, e la mediana è monotona non decrescente in ogni elemento; quindi ogni configurazione degli elementi liberi (assenti o con valori in `[ℓ, u]`) dà una mediana fra i due estremi. In f64 la regola (somma arrotondata dei due centrali, metà esatta) è monotona, quindi gli estremi calcolati con la stessa regola maggiorano anche i valori calcolati.
3. **Intervallo della mediana del piano.** Il valore alternativo di un pixel `p ∈ R` sta in `[scena − 12.011·σ*_ip, scena + 12.011·σ*_ip]` (più l'arrotondamento), e il valore del piano `v̂_ip` è monotono non decrescente in `X_ip`; con `P_i` i valori del piano fuori da `R` e `lo_p`, `hi_p` i valori del piano negli estremi (formula di ADR-17.a, intervallo allargato di `4u`), `med_i, m̃ed_i ∈ [med(P_i ∪ {lo_p}), med(P_i ∪ {hi_p})]`.
4. **Intervallo del peso.** `a_i = (1/e_i)/Σ_l (1/e_l)` con `e_l = γ_l²·med_l·r_l²` (`γ_l = 1`: traslazione nulla), decrescente in `e_i` e crescente in ogni `e_l`, `l ≠ i`. Con `e_l^lo = med_l^lo·(r_l^lo)²` e `e_l^hi = med_l^hi·(r_l^hi)²`, `D_i = a_i(e_i^lo; e_(−i)^hi) − a_i(e_i^hi; e_(−i)^lo) + 2(2N + 8)u`, calcolato in razionali; il termine finale copre lo scarto fra i pesi f64 del prodotto e la formula esatta (al più `2N + 8` operazioni arrotondate). Allora `|a_i − ã_i| ≤ D_i` quasi certamente: entrambi stanno nell'intervallo. Senza H-LOC: `D'_i` è lo stesso calcolo con gli intervalli della FWHM allargati a `[min(r_l^lo, r̃_l), max(r_l^hi, r̃_l)]`, `r̃_l` letto sul controfattuale (§9.4); `|a_i − ã_i| ≤ D'_i` quasi certamente, perché `r_l` sta nell'intervallo del fatto 2 per costruzione, `r̃_l` in quello allargato, `med_l` e `m̃ed_l` in quello del fatto 3 (V3); `D'_i ≥ D_i`, uguale se H-LOC vale.
5. **Scomposizione.** Con `s_j` la normalizzazione di §9.5 e `e^g_ij = Σ_{p∈A_j} σ*_ip z_ip` la parte gaussiana del rumore:

```
X_k = Σ_{j∈J'} (F̂_jk − T_jk(a_k)) / s_j = X⁰_k + δ_k + ρ_k
X⁰_k = Σ_j Σ_i ã_ik e^g_ijk / s_j,   |δ_k| ≤ R'_k = Σ_j Σ_i D'_ik |e^g_ijk| / s_j,   |ρ_k| ≤ τ_k
```

   `R_k` è la stessa somma con `D_ik`: `R_k ≤ R'_k`, uguale sotto H-LOC. Condizionati a `ã` (di tutte le realizzazioni), gli `X⁰_k` sono indipendenti `N(0, V⁰_k)` con `V⁰_k = Σ_j Σ_i ã_ik² v_ij/s_j² ≤ V⁺_k = Σ_j Σ_i (a_ik + D'_ik)² v_ij/s_j²`, `v_ij = Σ_{p∈A_j} σ*_ip²` (aperture disgiunte, pixel e frame indipendenti, `0 ≤ ã ≤ a + D'`). `τ_k = Σ_j [Σ_{p∈A_j} τ_kp + Σ_i a_ik·|Σ_{p∈A_j} r_ipk|]/s_j`, con `τ_kp` l'ampiezza della regola I di `Ŝ_k(p)` e `r_ipk` lo scarto d'arrotondamento dell'ingresso.

**Criterio.** PASS se e solo se

```
|Σ_k X_k| ≤ z_(1−α/16) · sqrt(Σ_k V⁺_k) + Σ_k (R'_k + τ_k)
```

**Livello** (fatto). `|Σ X_k| ≤ |Σ X⁰_k| + Σ (R'_k + τ_k)` quasi certamente, e `P(|Σ X⁰_k| > z·sqrt(Σ V⁺_k)) ≤ P(|N(0, 1)| > z) = α/m`, perché `Σ V⁰_k ≤ Σ V⁺_k`. Un prodotto che segue C-07 §6.2 e C-04 fallisce con probabilità ≤ `α/m` anche senza H-LOC (V1 e V3 sono verifiche, non ipotesi), senza approssimazioni asintotiche. `R'_k` è il maggiorante derivato dell'accoppiamento per realizzazione (C-07 §9.2, seconda forma).

**Che cosa vede il criterio.** `|δ_k| ≤ R'_k` vale realizzazione per realizzazione appena valgono V1 e V3: l'accoppiamento fra rumore e pesi, nei canali coperti da `R_k` e in quelli di H-LOC, non fa mai fallire il criterio, qualunque sia la sua grandezza (un C-04 che rende la FWHM molto rumorosa allarga `R'_k` e passa). Il criterio fallisce solo per un difetto della pila (media di `X⁰_k` diversa da 0: pesi del report non applicati, verità `t_ij` sbagliata, valori di `Ŝ` fuori dal loro intervallo) o per un errore di `τ_k`. Il bias dei pesi lo misurano la stima diretta di §9.6, con soglia e potenza proprie, e il maggiorante `R̄/k`, la media di `R'_k` per stella in unità di `s_j`, che maggiora il bias del flusso d'apertura di una stella che determina i pesi.

### 9.4 H-LOC: canali non coperti, verifiche, tetto e test

Coperti dal maggiorante: la FWHM delle stelle designate e delle stelle con stampo che interseca `R` (presenza compresa), il piano di varianza nei pixel di `R`. Non coperti dagli intervalli di `R_k`, cioè l'ipotesi H-LOC (li comprende `R'_k`): la mappa del fondo di C-04 (il passo 1 legge i pixel di `R`, la maschera del passo 2 dipende dalla detection del passo 1) cambia il fondo `b̂` anche fuori da `R`, e da lì (i) il valore iniziale `b₀` dei fit delle altre stelle, (ii) le àncore, quindi gli stampi, (iii) i candidati di rumore vicini alla soglia, che possono entrare nella lista; inoltre (iv) un candidato di rumore che sul controfattuale nasce con il supporto del filtro di detection dentro `R` e il cui stampo interseca `R` è un elemento libero che sui dati realizzati non c'è, e può rendere `overlapped` una stella vicina. Un candidato con l'àncora dentro `R` dista dal centro meno di `7·√2 < 10 = min_separation_px` e rende `overlapped` sé e la stella designata (rilevata in ogni frame realizzato, V2), che resta fra gli elementi liberi: il caso (iv) riguarda solo le àncore fuori da `R`.

Verifiche nella fase 2 di ogni realizzazione, prima del criterio:

- **V1** (E, tolleranza 0): `r_i` ricalcolato dall'oracle con la regola di C-04 §6.8 sulla lista del prodotto, e `med_c` ricalcolato sul piano di varianza del light calibrato, uguali ai valori del report della pila; inoltre `|a_i − a_i^f| ≤ (2N + 8)u` per ogni frame, con `a_i` dai pesi del report e `a_i^f = (1/e_i)/Σ_l (1/e_l)`, `e_l = med_l·r_l²`, in razionali dai valori del report (fatto: il prodotto arrotonda `r·r`, il prodotto per `med_c` e il quoziente `e_min/e_i` di C-07 §6.2, quindi l'errore relativo di `w_i` è ≤ `5u/(1 − 5u)` e `|a_i − a_i^f| ≤ 10u/(1 − 10u) < (2N + 8)u`). Una differenza è un FAIL del test (il maggiorante non descriverebbe il prodotto).
- **V2**: l'àncora di ogni stella progettata è il pixel del suo centro in ogni frame. Una stella progettata con un'àncora diversa conta fra gli elementi liberi del frame (`k_i + 1`), anche se il suo stampo non interseca `R`.
- **V3** (E, tolleranza 0, sul controfattuale del test di H-LOC qui sotto): `m̃ed_i ∈ [med_i^lo, med_i^hi]` del fatto 3, con `m̃ed_i` la mediana del piano del light calibrato controfattuale. Il fatto 3 lo garantisce: una violazione è un FAIL.

Stime della parte non verificata (non dimostrate; lo script le ricalcola): spostamento di un nodo del fondo per la sostituzione del rumore di `R` `δb ≈ sqrt(π/2)·sqrt(2·900)·σ/4096 = 1.30·10⁻²·σ` (influenza linearizzata della mediana, tutti i 900 pixel nella stessa cella da 4096); spostamento della significatività `δz ≤ 9·δb/σ = 0.117` (`Σk ≤ sqrt(81)·sqrt(Σk²)` per Cauchy–Schwarz con `kernel_radius_px = 4`); candidati di rumore con picco entro `δz` dalla soglia `ν = 5`: in media ≤ `65536·φ(5)·δz = 1.14·10⁻²` per frame, ciascuno capace di spostare la mediana di al più un intervallo fra statistiche d'ordine contigue, contro i `k` intervalli del maggiorante: ≤ `2.85·10⁻³` del margine del frame; per (iv), candidati di rumore con `z ≥ ν` e supporto del filtro (raggio 4) che interseca `R`: in media ≤ `2116·(1 − Φ(5)) = 6.07·10⁻⁴` per frame (2116 = `4·(15 + 2·4)²` pixel), ≤ `1.52·10⁻⁴` del margine del frame. Il valore iniziale `b₀` non cambia il minimo del fit, perché `b` è un parametro libero; i due punti d'arrivo differiscono entro la regola d'arresto di C-04 §6.3, che il punto 111 (d) porta al decremento di Newton di C-04 §6.7 (`Λ² ≤ ε_Λ`: ogni parametro entro `√ε_Λ = 10⁻⁶` volte la propria `σ` dal minimo linearizzato), nella versione di C-04 fissata alla chiusura di E0c (§9.10).

**Tetto e test di H-LOC** (punto 111 e). Tetto: `3·10⁻³` del margine del criterio, la somma delle due stime qui sopra (`3.00·10⁻³`). Test, in H10 e nel run del gate, su ogni realizzazione: il test genera la copia del rumore dei pixel di `R` (§9.5: flusso del seed (b), dopo le estrazioni dei frame della realizzazione), costruisce i light controfattuali, li calibra ed esegue `stars.detect` del prodotto con la stessa ricetta (8 esecuzioni in più per realizzazione, nessuna pila in più), e ne legge `r̃_i` (ricalcolato dall'oracle come in V1) e `m̃ed_i` (V3). Con `D'_ik` del fatto 4 (intervalli della FWHM allargati a `[min(r_i^lo, r̃_i), max(r_i^hi, r̃_i)]`) e `R'_k ≥ R_k` del fatto 5, la statistica è `H = Σ_k (R'_k − R_k)/Σ_k (R_k + τ_k)`, la frazione che il canale non coperto aggiunge al margine `Σ_k (R_k + τ_k)` degli intervalli di `R_k` (0 se H-LOC vale in ogni frame). Estremo superiore unilaterale al 99.9 %: `H⁺ = H + 3.0902·ŝ_H`, `ŝ_H² = Σ_k (n_k − H·d_k)²/(K(K − 1)·d̄²)`, con `n_k = R'_k − R_k`, `d_k = R_k + τ_k` e `d̄` la media dei `d_k` (approssimazione normale del rapporto, dichiarata). Regola: con `H⁺ ≤ 3·10⁻³` il tetto regge e l'esito di (b) vale; con `H⁺ > 3·10⁻³` le stime qui sopra sono smentite: un PASS di (b) non è un verdetto e si scrive una versione nuova del protocollo (§15), mentre un FAIL resta FAIL, quello della stima diretta di §9.6 perché `b̂` non dipende da H-LOC, quello del criterio perché il suo livello con `R'_k` non dipende da H-LOC. `H` decide se il test vale e non entra in `m`. Il record riporta anche il numero dei frame in cui la lista fuori da `R` differisce (presenza, àncore), il massimo `|ΔFWHM|` delle stelle accoppiate fuori da `R` e il numero dei frame con `r̃_i` fuori da `[r_i^lo, r_i^hi]`.

**Unità del tetto.** Le stime danno frazioni dell'intervallo `[r_i^lo, r_i^hi]` del frame, `H` frazioni del margine del criterio. Conversione: spostare un estremo dell'intervallo della FWHM del frame `l` di una frazione `f` della sua ampiezza `w_l` allarga l'intervallo di `e_l = med_l·r_l²` di al più `f·(2r_l^hi + f·w_l)/(r_l^hi + r_l^lo)` volte la sua ampiezza, perché `e_l^hi − e_l^lo ≥ med_l^hi·((r_l^hi)² − (r_l^lo)²)`: cioè `f` al primo ordine in `w_l/r_l`. `D_i` cresce con le ampiezze degli intervalli degli `e` ed è lineare in esse al primo ordine, quindi in media `Σ_k (R'_k − R_k) ≤ f·Σ_k R_k ≤ f·Σ_k (R_k + τ_k)` al primo ordine: le stime, come frazioni dell'intervallo, sono le stesse frazioni nelle unità di `H`, e la soglia di `H` è `3·10⁻³` senza fattori.

### 9.5 Fixture

`N = 8` light FITS mono f64 (`BITPIX = −64`) 256 × 256; catena `light.none` + `flat.none` con `variance_source = noise_model`, `conversion_gain_e_per_adu = g_i`, `read_noise_adu = 4`, `offset_adu = 0` dichiarati nella ricetta, `saturation_adu = 65535` dichiarato; `exposure_s` uguale, WCS assente su tutti. Registrazione: artefatti dichiarati dalla fixture con trasformazione identità (traslazione nulla, `γ_i = 1`); resampling come in §3.1 (`bilinear`, `invalidate`, `integrated_flux`) con traslazione nulla: righe dell'identità e ogni pixel valido (fatto di §3.1), quindi `t_ij` e `R_j` non dipendono dal kernel; fase 2: righe del prodotto uguali all'identità, altrimenti FAIL. Ricetta della pila: `weighted_mean`, `rejection = none`, `weights_source = quality_noise`, `quality_metric = fwhm_eq`, `min_samples_per_pixel = 8`, `exposure_rel_tol = 0`, `level_rel_tol = none`, `selection = null`. Ricetta di `stars.detect` (C-04 §2.2): `threshold_sigma = 5`, `kernel` e `profile` quelli nominati da C-04 §4.4 (riportati nel record), `kernel_radius_px = 4`, `stamp_side_px = 15`, `edge_margin_px = 8`, `min_separation_px = 10`, `bkg_cell_px = 64`, `mask_dilation_px = 3`, `min_fwhm_px = 1.5`, `min_valid_pixels = 64`, `hfd_radius_px = 6`, `max_candidates = 1000`.

Scena del frame `i`: `scena_i(p) = b0 + Σ_j F·P̄_i(p − c_j)`, `b0 = 1000` ADU, `F = 20000` ADU, 25 stelle con centri `c_j = (48 + 40u, 48 + 40v)`, `u, v = 0…4`, nei centri dei pixel, gaussiane circolari integrate sul pixel con la FWHM del frame; calcolata in long double, arrotondata a f64, e la verità è quel valore. Varianza vera del pixel `σ*_ip²`, con `σ*_ip = fl(sqrt(fl(16 + fl(scena_i(p)/g_i))))`; campione `x̂ = fl(scena + fl(σ*·z))`. Ogni pixel consuma un'estrazione, nell'ordine di §1; dopo i frame della realizzazione, la copia del controfattuale (§9.4): per ogni frame, nell'ordine di generazione, i 900 pixel di `R` in ordine di riga, con la stessa formula. Stelle designate: centri `(88, 88)`, `(168, 88)`, `(88, 168)`, `(168, 168)`. Apertura: disco di raggio 7 px attorno al centro, `n_A = 149` pixel.

Normalizzazione (definizione, costante per costruzione): `s_j = sqrt(Σ_i (a⁰_i)² v⁰_ij)`, con `a⁰` i pesi della formula di C-07 §6.2 sui valori veri `e⁰_i = (16 + b0/g_i)·FWHM_i²` e `v⁰_ij = Σ_{p∈A_j} (16 + (b0 + F·P̄_i(p − c_j))/g_i)`: `s_j = 148.15` ADU per le quattro stelle designate.

| Frame `i` | FWHM (px) | `g_i` (e⁻/ADU) | `a⁰_i` | SNR per frame | Picco (ADU) |
|---|---|---|---|---|---|
| 0 | 2.5 | 1 | 0.1976 | 48.3 | 2626 |
| 1 | 2.75 | 0.75 | 0.1229 | 41.9 | 2197 |
| 2 | 3 | 1.25 | 0.1708 | 53.9 | 1864 |
| 3 | 3.25 | 0.5 | 0.0589 | 34.3 | 1600 |
| 4 | 3.5 | 1.5 | 0.1500 | 59.0 | 1388 |
| 5 | 3.75 | 1 | 0.0878 | 48.3 | 1215 |
| 6 | 4 | 2 | 0.1520 | 67.8 | 1072 |
| 7 | 4.25 | 0.875 | 0.0599 | 45.2 | 953 |

### 9.6 Statistica, livello, potenza, dimensioni

Per la realizzazione `k`: `X_k`, `R_k`, `R'_k`, `V⁺_k` e `τ_k` di §9.3, con `a_ik = w_ik/W_k` dai pesi del report (razionali esatti), `e^g` dalle `z` estratte, `D_ik` dagli intervalli dei fatti 2-4 sui dati del prodotto (lista delle stelle di ogni frame con àncore e FWHM, piano di varianza del light calibrato, `med_c` e pesi del report), `D'_ik` con in più `r̃_i` del controfattuale (§9.4). `m = 8`, `z_(1−α/16) = 3.8361`.

**Potenza del criterio.** Alternativa: un difetto della pila che porta la media di `X_k` oltre il margine di `δ_alt = 0.1` per stella designata, in unità di `s_j`, cioè `|E[X_k]| ≥ E[R'_k + τ_k] + k·δ_alt`; non è un'alternativa sul bias dei pesi, che sta sempre nel margine. Condizioni dichiarate, verificate nel record e non criteri: (P1) media di `V⁺_k` ≤ `1.1·k`; (P2) `sd(X_k − R'_k − τ_k)` ≤ `1.2·√k`. Con l'approssimazione normale della somma, la mancata rilevazione è ≤ `β` per `K ≥ ((z_(1−α/16)·sqrt(1.1) + z_(1−β)·1.2)/(√k·δ_alt))²`, cioè `K = 1495`. Se (P1) o (P2) non valgono nei dati del gate, il record lo dichiara e la potenza dichiarata non è raggiunta; il criterio non cambia.

**Stima diretta del bias** (seconda statistica della parte (b)). `b̂ = Σ_k X_k/(K·k)` in unità di `s_j`, con `ŝ_b = sd_K(X_k)/(k·√K)`; atteso `ŝ_b ≈ sqrt(1.1/(k·K)) = 0.0136` con (P1). Soglia `b_max = 0.1`: un bias di un decimo della deviazione standard del flusso della pila aumenta l'errore quadratico medio di `+1 %`, la stessa tolleranza `δ = 0.1·√V` dei test di bias di C-07 §9.2. Criterio: FAIL se `|b̂| − z_(1−α/16)·ŝ_b > b_max`. Livello: con un bias per stella `|b| ≤ b_max` la probabilità di FAIL è ≤ `α/m` (una coda ≤ `α/(2m)` per verso) con l'approssimazione normale della somma di `K` realizzazioni indipendenti (dichiarata: `X⁰_k` è gaussiana esatta condizionata ad `ã`, `δ_k` è limitata da `R'_k`). Potenza contro il bias: un bias per stella `|b| ≥ b_max + (z_(1−α/16) + z_(1−β))·0.0136 = 0.194` dà FAIL con mancata rilevazione ≤ `β`.

**Valore atteso del maggiorante** (stima dello script dalla fixture, non dimostrata): `R̄/k ≈ 0.0412` in unità di `s_j` con `R'_k = R_k` (H-LOC), al più `0.0413` con le stime di §9.4 (`Σ_k (R'_k − R_k) ≤ f·Σ_k R_k`, unità del tetto). Ipotesi della stima: precisione della FWHM dalla matrice di Fisher del profilo gaussiano circolare integrato sullo stampo, con `x₀, y₀, F, b, FWHM` liberi e `γ` sul vincolo 0; estremi della mediana delle FWHM ai valori attesi delle statistiche d'ordine 9 e 13 delle 21 stelle non designate; estremi della mediana del piano dai quantili della scena fuori da `R` col rumore; `E|e^g_ij| = sqrt(2·v_ij/π)`.

### 9.7 Controlli ed esclusioni

Fase 1: generatore; conteggio delle estrazioni (`8·65536 + 8·900` per realizzazione, con la copia del controfattuale); scena senza campioni oltre `saturation_adu` (massimo `b0 + 2626 + 12.011·σ*`); quadrati `R_j` dentro l'immagine e disgiunti dagli stampi delle altre stelle progettate (passo 40 > 15); `s_j` ricalcolato uguale a quello di §9.5 alla seconda decimale. Fase 2: V1, V2 e V3 di §9.4 e righe del resampling (§9.5); uno stop del prodotto su una realizzazione è un FAIL (stop stocastici: §1). Una stella designata assente dalla lista di un frame resta fra gli elementi liberi. Nessuna realizzazione si esclude.

### 9.8 Registrazione

Per realizzazione: `X_k`, `R_k`, `R'_k`, `τ_k`, `V⁺_k`, `k_i` e `r̃_i` di ogni frame, esito di V1, V2 e V3. Totali: `Σ X_k`, `sqrt(Σ V⁺_k)`, `Σ R_k`, `Σ R'_k`, `Σ τ_k`, esito del criterio; `b̂`, `ŝ_b`, intervallo bilaterale al 99.9 % `b̂ ± 3.2905·ŝ_b`, esito della stima diretta; maggiorante del bias per stella `R̄/k` (media di `R'_k/k`; unità di `s_j`, e `R̄/k·s_j/F` relativo al flusso) con l'estremo superiore `U_R` dell'intervallo normale bilaterale al 99.9 %; `H`, `H⁺` e i conteggi di §9.4; media di `V⁺_k/k` e `sd(X_k − R'_k − τ_k)/√k` (condizioni di potenza); kernel e famiglia di C-04; versione di C-04 (§9.10); seed, commit, SHA-256 di questo file; tempo.

**Regola per il limite «Bias dei pesi `quality_noise`» di C-07 §14**, scritta prima del record e applicata senza scelte. Con `H⁺ ≤ 3·10⁻³` e criterio e stima diretta PASS: (i) se `U_R ≤ b_max` il limite diventa un maggiorante misurato, bias del flusso d'apertura di una stella che determina i pesi ≤ `U_R` deviazioni standard del flusso della pila, nella fixture di §9.5; (ii) altrimenti, se `|b̂| + 3.2905·ŝ_b ≤ b_max`, diventa un valore misurato sotto la tolleranza, con l'intervallo di `b̂`, e il maggiorante non è conclusivo; (iii) altrimenti resta un limite dichiarato con l'intervallo di `b̂`, senza dichiarazione di conformità a §8.8. Con la stima diretta FAIL il test è FAIL e i pesi `quality_noise` tornano al coordinatore, qualunque sia `H⁺` (`b̂` non dipende da H-LOC); con `H⁺ > 3·10⁻³` la regola (i)-(iii) non si applica e vale §9.4.

### 9.9 Alternative scartate

- Equivalenza contro una tolleranza dichiarata come unico criterio (due test a una coda): il livello dipenderebbe dall'approssimazione normale di statistiche non gaussiane; la tolleranza resta nella stima diretta di §9.6, accanto al criterio esatto.
- Maggiorante analitico al primo ordine (funzione d'influenza della mediana, correlazione fra FWHM e flusso): non è un maggiorante, e la correlazione dipende dal fit di C-04 su ogni stella.
- Pesi ricalcolati togliendo una stella alla volta: richiede `N·n_s` esecuzioni del prodotto per realizzazione.
- Tutte le `n_s` stelle nella statistica: il controfattuale deve liberarle tutte insieme, e il maggiorante cresce come `k²` mentre il rumore cresce come `√k`; `k = 4` tiene `K` sotto 1500 con un maggiorante di pochi intervalli fra statistiche d'ordine.
- Solo pesi da dati disgiunti: non prova il percorso del prodotto; resta come controllo (d).

### 9.10 Dipendenza da C-04

Le regole di C-04 che il maggiorante, le verifiche e H-LOC usano (ricetta di §2.2, kernel e famiglia di §4.4, mappa del fondo a due passi, detection su `y = x − b̂`, dominio `[min_fwhm_px, F_max]` del fit con `F_max = (m − 1)/2` e `fit_failed` al bordo, arresto con il decremento di Newton, regola `overlapped` con `min_separation_px`, mediana di §6 e scoring di §6.8, G-NOISE-L con `N_NOISE_MIN`, stop di §10) stanno nella versione di C-04 in revisione nell'unità E0c. La versione (commit e SHA-256 di `docs/contracts/C-04-stelle.md`) si fissa alla chiusura di E0c, prima del record: H10 la scrive nel record prima del primo run coi seed del gate, e la fase 1 verifica che il C-04 del commit del run abbia quello SHA-256, altrimenti si ferma senza misura. Se quella versione cambia una delle regole elencate rispetto a questo file, prima del record serve una versione nuova del protocollo (§15). Dipendenza dichiarata in `plans/M3h.md` (H1, H10).

## 10. Caratterizzazioni (classe C)

Nessuna soglia: il record riporta stime e intervalli di confidenza al 99.9 %. Seed unici (nessun insieme di sviluppo: una caratterizzazione non ha criterio da proteggere), `K` e grandezze fissati qui.

| Voce | Test | Seed | `K` | Grandezze registrate |
|---|---|---|---|---|
| Nuvole (un frame con livello ridotto del 10 %) | T-M3H-SNR-01 | 202611118101 | 2000 | bias e SNR per metodo, rifiuti per frame |
| Rumore correlato fra pixel | T-M3H-SNR-01 | 202611118102 | 2000 | SNR empirico contro il piano, per metodo |
| PSF diverse fra i frame | T-M3H-SIG-01 | 202611118103 | 500 | flusso d'apertura relativo per metodo |
| Rilevazione dei cosmici iniettati | T-M3H-C07-05 | 202611118104 | 25 | tasso con Clopper–Pearson |
| Varianza a pesi `quality_noise` congelati | T-M3H-BIAS-01 | 202611118105 | 2000 | rapporto fra varianza empirica e dichiarata |
| Varianza a insieme `sigma_clip` congelato | T-M3H-BIAS-01 | 202611118106 | 2000 | rapporto fra varianza empirica e dichiarata |
| Piano `κ`, frame eteroschedastici | T-M3H-BIAS-01 | 202611118107 | 2000 | rapporto per `m` |
| Piano `κ`, master comune senza registrazione | T-M3H-BIAS-01 | 202611118108 | 2000 | rapporto, contro `(κ(m) − 1/m)·ρ² v` |
| Piano `κ`, master registrati con dithering | T-M3H-BIAS-01 | 202611118109 | 2000 | rapporto per `m` |
| Blocco `λ̂_T` di una pila `rgb` | T-M3H-BIAS-01 | 202611118110 | 2000 | correlazione empirica contro quella dichiarata |
| Efficienza dei pesi `quality_noise` | T-M3H-BIAS-01 | 202611118111 | 2000 | varianza contro quella dei pesi ottimi dell'oracle |

`K` è il numero di realizzazioni della pila; le fixture usano la geometria del test indicato (64 × 64 per SNR-01, C07-05 e i piani `κ`; §6 per SIG-01; §9.5 per le voci con pesi `quality_noise`).

## 11. Seed dei test E e B che estraggono

Questi test non hanno soglie statistiche, ma le loro fixture possono estrarre valori: cambiare seed o casi esclusi dopo un esito è un allentamento (ADR-09.b §b.3). Stesso generatore di §1. Dimensioni, posizioni e parametri si fissano nel codice della fixture, committato prima del primo record del test. Un test che non estrae nulla non usa il seed e il record lo dichiara.

| Test | Seed |
|---|---|
| T-M3H-C07-01 | 202611118201 |
| T-M3H-C07-04 | 202611118202 |
| T-M3H-C07-05 | 202611118203 |
| T-M3H-COV-01 | 202611118204 |
| T-M3H-BPM-01 | 202611118205 |
| T-STK-03 | 202611118206 |
| T-M3H-WGT-01 | 202611118207 |
| T-M3H-MSR-01 | 202611118208 |
| T-M3H-RPT-01 | 202611118209 |
| T-M3H-DET-01 | 202611118210 |

## 12. Fuori dal protocollo e versione 2

Senza componente stocastica, fuori dal protocollo: T-M3H-LAM-01 (classe P; errore dichiarato e oracle di H4c), T-M3H-C07-02, C07-03, EST-01, DSC-01, MEM-01, JOB-01, la parte E di T-M3H-ART-01, T-M3C-VAR-11 (parte M3.h). T-M3H-PUB-01 è di classe R senza verità e non ha seed. I test rieseguiti restano con fixture e seed delle slice che li hanno introdotti.

Versione 2, dopo l'emendamento di C-04 per la pila (H0s): criteri, soglie, `K` e seed di T-M3H-SNL-01, SFT-01, SPSF-01, SDET-01 e delle parti statistiche di SRGB-01 (`plans/M3h.md`, H0s). Restano riservati i seed 2026111185xx (gate) e 2026111186xx (sviluppo). La versione 2 non cambia §1…§11: i record già registrati restano legati alla versione 1 e al suo SHA-256.

## 13. Costo stimato e chi lo misura

| Test | Estrazioni gaussiane | Esecuzioni del prodotto |
|---|---|---|
| T-M3C-VAR-08 | 304000 | 4000 pile per scena, immagini 8 × 8 e 16 × 8 |
| T-M3H-C07-05 | 2048000 | 25 pile 64 × 64 da 20 frame |
| T-M3H-SNR-01 | 221184 | 10 pile 64 × 64 |
| T-M3H-SIG-01 | 90112000 | 2500 pile 128 × 128 da 11 frame |
| T-M3H-ART-01 | 786432 | 64 pile 96 × 32 da 11 frame |
| T-M3H-BIAS-01 (a) | 1310720 | 32 pile 64 × 64 da 20 frame |
| T-M3H-BIAS-01 (b) | 794574560 | 1495 pile 256 × 256 da 8 frame, con 23920 esecuzioni di `stars.detect` (11960 sui dati, 11960 sui controfattuali) |
| T-M3H-BIAS-01 (c), (d) | 75497472 | 96 pile 256 × 256 da 8 frame |

Il tempo non ha soglia (ADR-09.b §b.4 punto 7). Stima per ordine di grandezza di T-M3H-BIAS-01 (b), non una misura (`stars.detect` e la pila non esistono ancora e i test di M3.e non hanno tempi): il fit di una stella valuta il profilo integrato su 225 pixel con 256 nodi per pixel (C-04 §6.3); con 20 valutazioni di modello e Jacobiano per fit (ipotesi) sono 1152000 valutazioni per stella, 28800000 per esecuzione (25 stelle), 460800000 per realizzazione (16 esecuzioni) e 688896000000 per il test, cioè da 1.9 a 9.6 ore su un thread in `release` a 10-50 ns per valutazione, più il fattore del sanitizer in `dev-full`. È un rischio dichiarato, con il punto di decisione qui sotto. H10 lo misura con i seed di sviluppo nei preset del gate (`dev-full` con sanitizer e `release`) e fissa il `TIMEOUT` ctest di ogni test prima del commit di passaggio ai seed del gate; la struttura del calcolo non dipende dai seed. Nel run del gate il `TIMEOUT` non si alza: un timeout è un run senza verdetto (§1). Etichetta `slow` ed esecuzione seriale per T-M3C-VAR-08, T-M3H-SIG-01 e T-M3H-BIAS-01; T-M3H-BIAS-01 (b) domina il costo. Se il tempo misurato rende impraticabile il run del gate, si torna al coordinatore prima del passaggio: `K` non si riduce.

## 14. Registrazione al gate

- H10 scrive `docs/evidence/M3h-H10.md` con i run dei test di §3-§9: commit e SHA-256 di questo protocollo; commit del passaggio ai seed del gate e del codice di fixture e oracle; per test seed, `K`, `P`, `T`, `m`, quantili e regioni ricalcolati con lo scarto da questo file, estrazioni consumate per flusso, esclusioni e pareggi con motivo, statistiche, margini `τ_k` massimi, esiti; per §9 i valori di §9.8, compresi `b̂`, `H⁺`, la versione di C-04 (§9.10) e l'esito della regola per C-07 §14; per §3 i valori di R6 calcolati prima della misura; il limite fuori dal margine (distribuzione di `z`); ambiente, preset, tempo.
- Le unità dei test E e B di §11 riportano nel proprio record il seed usato o la dichiarazione che il test non estrae.
- H12 riporta nel record del gate (`docs/evidence/M3-h.md`) gli esiti dei test di questo protocollo dal run completo del gate, con commit, passati/totali e non passati.
- Il coordinatore verifica che ogni record citi lo SHA-256 di questo file uguale a quello di `docs/evidence/M3h-H1.md`.

## 15. Immutabilità ed emendamenti

Lo SHA-256 di questo file sta nel record `docs/evidence/M3h-H1.md`, e `tools/check_m3h_protocol.py` fallisce se il file non ha più quello SHA-256. Il protocollo si committa prima del primo record di misura (T-M3-ADR09-01). La finestra degli emendamenti di un test si chiude al primo run coi suoi seed del gate che ha valutato un criterio; dopo, cambiare seed, `K`, `P`, `T`, fixture, statistiche o casi esclusi è un allentamento (ADR-09.b §b.3). Una correzione è una versione nuova del file, con SHA-256 nuovo nel record e, per i test già misurati, seed del gate nuovi; il record precedente resta. Seed del gate nuovi sono ammessi senza misura solo dopo uno stop della fase 1.
