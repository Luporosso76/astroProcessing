# Protocollo preregistrato M3.f: test statistici della registrazione

**Preregistrato: si committa prima del primo record di misura (F4, misure di sviluppo) e non si modifica dopo; una modifica è una versione nuova con SHA-256 nuovo, secondo §15. Lo SHA-256 di questa versione sta nel record `docs/evidence/M3f-F1.md`.**

Versione 1. Unità F1 di `plans/M3f.md`. Fonti: `docs/contracts/C-05-registrazione.md` (§3 ipotesi, §6.3 stima robusta, §6.5-§6.6 scelta del modello e adeguatezza, §9 fixture, ricetta R-REF e criteri, §12 test, §14 limiti); `docs/decisions/M3f-lacune.md` (L4, L6, L7); `docs/contracts/ADR-09-algoritmi.md` §b.3 (classe S, potenza) e §b.4 punto 4; `docs/decisions/M3-interfacce.md` punti 75, 88, 99 (g), 102, 109. Criteri, classi e forme dei bound stanno in C-05; qui stanno campi, varianti, seed, dimensioni, soglie di conteggio, alternative e potenze, il metodo delle misure di sviluppo e la regola delle versioni. Le scelte su cui C-05 taceva o era incoerente le ha decise il coordinatore al punto 109 (a…h), riassunte in §16; gli emendamenti di C-05 che ne seguono (§9.3, §14) sono scritti nella stessa unità.

Conti: `python3 -S tools/check_m3f_protocol.py` (uscita 0). Lo script ricalcola ogni numero delle tabelle marcate `<!-- tabella … -->` e lo confronta con la sua cella; ogni numero fuori dalle tabelle sta in una frase che lo script cerca solo nella propria sezione e confronta parola per parola, e un numero della prosa fuori da quelle frasi fa fallire il controllo; controlla i seed (distinti, nel blocco proprio, assenti dagli altri file del perimetro di §14) e lo SHA-256 riportato nel record. Soglie di conteggio, code e potenze binomiali a parametro razionale sono in aritmetica razionale esatta; quantili, code della F e della chi quadro (anche non centrali) e limiti di Clopper–Pearson sono in decimale a 80 cifre con confronti che esigono uno scarto oltre 10⁻⁵⁰. Nessun numero dipende da una misura.

## 1. Regole comuni

**Ambito.** Il protocollo fissa, per ogni test statistico o con soglia di C-05 §12: ipotesi, statistica, livello, soglia di conteggio, alternativa e potenza, dimensioni, campi e varianti della fixture `FIX-SYN-WARP-01` che C-05 lascia a F1, generatore e seed, metodo delle misure di sviluppo di `U_3`, `U_A`, `ε_h`, regola delle versioni, contenuto dei record. Test S nella famiglia di Bonferroni (`m` = 6, C-05 §9.3): T-M3F-REC-01, T-M3F-AMB-01 (parte S), T-M3F-FALSE-01, T-M3F-MOD-01, le due proporzioni di T-M3F-TRI-02. Test P verificati con la classe S, fuori dalla famiglia con livello proprio (L4): variante a due liste rumorose di T-M3F-REC-01, T-M3F-IMG-01. Test B con seed fissati: T-M3F-INL-01 (§11) e le fixture dei test B ed E di §13.

**Unità di prova.** La realizzazione (un campo, una variante, un'estrazione del rumore, un seed del prodotto): mai la coppia di triangoli né la stella, che dentro un campo condividono i vertici.

**Campi e realizzazioni.** Un **design** è la parte deterministica di un campo: posizioni senza rumore, flussi, covarianze nominali, trasformazione vera, parità, sottolista dei modelli. Un **campo** è la coppia (design, variante `κ²`), con `κ²` il fattore fra la covarianza vera del rumore e quella nominale dichiarata nella lista (`κ² ∈ {1, s2_max}`, C-05 §9.1). La realizzazione estrae dal flusso del campo il seed del prodotto e il rumore. I termini `b` e `U_3` sono **per campo** (C-05 §9.3, L4): `U_3` maggiora una probabilità per realizzazione di quel campo, quindi le realizzazioni del gate usano gli **stessi design** delle realizzazioni di sviluppo, con flussi di rumore e seed del prodotto disgiunti (seed diversi, §14). **Divergenza dalla lettera di §13.15** (DI-M3 punto 109 f): §13.15 chiede seed del gate disgiunti da quelli dello sviluppo; qui i seed del rumore e del prodotto lo sono, i seed dei design no. Motivo: i termini misurati (`U_3`, `U_A`, `ε_h`) valgono per design, quindi i design del gate devono coincidere con quelli misurati; le soglie sono derivate, non tarate sullo sviluppo; la ricetta R-REF è fissata nel contratto prima di ogni misura e i design non portano parametri del prodotto: lo sviluppo misura soltanto termini dei bound.

**Insiemi di seed.** Design (comuni), sviluppo (misure di F4), gate (record di F8 e F9), `tempo` (misura del tempo di F2a e insieme di lavoro dello sviluppo, nessun record di misura), più i seed delle fixture dei test B ed E (§13). Tabella in §14.

**Ordine dei controlli.** Ogni run di misura (F4 sullo sviluppo, F8 e F9 sul gate) esegue due fasi; nessun criterio si valuta né si stampa prima della fine della fase 1.

1. Controlli senza chiamare il prodotto: SHA-256 di questo file uguale a quello del record di F1; verifica di `std::mt19937_64` (§3); impronte dei design uguali al record di F2a; vincoli di §4.3 su ogni design, verificati dall'oracle di F2c; per F4 l'impronta del prodotto, che il record riporta; per F8 e F9 anche il record di F4 con esito PASS (§5.4), l'impronta del prodotto uguale a quella del record di F4 e nessun seed del prodotto del gate fra quelli dello sviluppo. Un controllo che fallisce ferma il run senza misura.
2. Calcolo e criteri, solo se ogni controllo della fase 1 vale.

**Codice misurato.** L'impronta del prodotto è lo SHA-256 dell'elenco canonico (una riga ASCII per file: percorso relativo alla radice del repository e SHA-256 del contenuto, in ordine di percorso) di questi file, e di nessun altro: `src/core/include/astro/registration.hpp`, `src/core/include/astro/registration_fit.hpp`, `src/core/registration_triangles.cpp` (F3), `src/core/registration_robust.cpp` (F4), `src/core/registration_fit.cpp` (F5), `src/core/registration.cpp`, `src/core/registration_artifact.cpp`, `src/core/registration_report.cpp` (nodo di F6); `src/core/include/astro/linalg_qr.hpp` e `src/core/linalg_qr.cpp` (EQ); ogni file sotto `third_party/core-math/` (CORE-MATH); `CMakeLists.txt` della radice, `src/core/CMakeLists.txt`, `CMakePresets.json` e `cmake/third_party_libs.cmake`; per ciascun sorgente `.cpp` dell'elenco una riga con la riga di comando di compilazione (compilatore, versione e flag) letta da `compile_commands.json` del preset del gate. Il record di F4 riporta l'elenco, con il commit, e l'impronta; F8 e F9 ricalcolano l'elenco sullo stesso perimetro. Se in F8 o F9 l'impronta differisce da quella del record di F4, il run si ferma nella fase 1 senza misura e il seguito è una versione nuova secondo §5.4. Ipotesi procedurale, che gli strumenti non verificano: nessuno esegue il prodotto sui flussi di sviluppo prima della misura di F4 né sui flussi del gate prima del record di F8, nemmeno fuori da Git; il lavoro di sviluppo usa i flussi `tempo` e le fixture dei test B ed E.

**Esclusioni.** Nessuna realizzazione si scarta dopo l'estrazione del rumore, salvo la variante a margine di INL-01 (§11), che non serve ai criteri S. Un design che viola un vincolo di §4.3 si rigenera dallo stesso flusso prima di ogni rumore (§4.2): il vincolo dipende solo dal design, quindi lo scarto non altera la distribuzione del rumore.

**Gate.** F8 sceglie l'insieme con una costante nel sorgente del test, `tempo` durante lo sviluppo; il passaggio a `gate` è un commit a sé, l'ultimo prima del run del record, e il primo run con l'insieme del gate che valuta anche un solo criterio è la misura registrata. Un run interrotto dall'esterno prima di valutare un criterio non è una misura e si ripete identico sullo stesso commit; un run interrotto dopo si ripete identico sullo stesso commit e i criteri già valutati vanno nel record. Una misura di sviluppo di F4 interrotta dall'esterno si ripete identica sullo stesso commit e con la stessa impronta del prodotto: le prove sono deterministiche, i conteggi parziali non si usano e vale l'esito della ripetizione completa.

## 2. Costanti

<!-- tabella K -->
| Simbolo | Valore | Significato e fonte |
|---|---|---|
| `α` | 10⁻³ | livello per test (ADR-09.b §b.3) |
| `m` | 6 | statistiche della famiglia di Bonferroni (C-05 §9.3) |
| `α/m` | 1/6000 | livello dei test senza `S*` (FALSE-01, TRI-02) |
| `α/(2m)` | 1/12000 | livello della soglia di conteggio dei test con `S*` e di AMB-01 (L4 (b), DI-M3 punto 75) |
| `η` | 1/12000 | bilancio di confidenza delle misure di sviluppo di ciascun test con termine misurato |
| `V` | 2 | versioni del protocollo al più (DI-M3 punto 88) |
| `η_v` | 1/24000 | `η/V`, confidenza spesa da una versione |
| `P` | 10 | campi su cui si misura `U_3` (§4.1) |
| `η_v/P` | 1/240000 | livello di ciascun limite di `U_3` (Bonferroni sui campi) |
| `R` | 6600 | realizzazioni di sviluppo per campo per `U_3` e per `U_A` (DI-M3 punto 88) |
| `b_max` | 3/1000 | bilancio del termine `b` per realizzazione |
| `β` | 10⁻³ | probabilità massima di non rilevare l'alternativa |
| `P_A` | 4 | campi su cui si misura `U_A` (§8) |
| `η_v/(2P_A)` | 1/192000 | livello di ciascun limite di `U_A`: metà di `η_v` a `U_A` (§8) |
| `U_A,max` | 3/1000 | bilancio di `U_A` (§8) |
| `R_h` | 20 000 | prove di sviluppo per campo per `ε_h` (§12) |
| `L_h` | 4 | limiti di `ε_h`: campi A1-A4 (§12) |
| `η_v/(2L_h)` | 1/192000 | livello di ciascun limite di `ε_h`: l'altra metà di `η_v` (§8) |
| `π₀` | 1/20 | livello del quantile di `F_r` nell'indicatore di REC-01 (C-05 §9.3) |
| `m_P` | 1/4 | margine dei test P (C-05 §9.3) |
| `γ_P` | 4/9 | `(1 + 2m_P)⁻²`: il prodotto pubblica `γ_P·C` nell'alternativa dei test P (§6.5, §10) |
| `w₁₀₀₀₀` | 9981545732273789042 | 10000° valore di `std::mt19937_64` costruito di default ([rand.predef]) |
| `T_svil` | 100 ore di CPU | tetto della stima del tempo delle misure di sviluppo di una versione (§17) |
| `T_gate` | 24 ore di CPU | tetto della stima del tempo del run del gate di F8 (§17) |
| `n*` | 24 | corrispondenze vere fra le `K` stelle selezionate di ogni lista nei campi C1-C10 |
| `N_W` | 876 | accoppiamenti errati nella somma di `E2`: `K_a K_b − n*` |
| `D` | 40 | distanza di Mahalanobis minima di ogni accoppiamento errato dal modello di riferimento (§5.1) |
| `Λ` | 4 | tetto di `λ_max(G_ij')` (§5.1) |
| `μ̄_D` | 5,5 | tetto dello scarto sistematico per stella nel campo distorto C10 (§7.2) |
| `π_u,max` | 10⁻⁶ | tetto per campo della probabilità di scegliere un modello più piccolo del vero (§6.2) |
| `π_s,max` | 10⁻⁶ | tetto per campo della probabilità di uno stop di parità o di scala su `S*` (§6.3) |
| `γ` | 2/3 | fattore dell'alternativa di REC-01: il prodotto pubblica `γ·C` (§6.4) |
| `β_D` | 1/10 | probabilità massima di non fermarsi sul campo distorto, sull'insieme vero (§7.2) |
| `m'` | 1 | statistiche di ciascun test P (§6.5, §10) |
| `√s2_max·t` | 11 | soglia applicata del consenso in distanza di Mahalanobis (R-REF) |
| `ν_c` | 42 | gradi di libertà del modello del ciclo affine su `n*` corrispondenze: `2n* − 6` |
| `k_A` | 23 | consenso vero minimo di ciascuna ipotesi nei campi A: `⌈ρ·min(K_a, K_b)⌉` (C-05 §6.3.6) |
| `s_A` | 5 | corrispondenze comuni massime fra le due ipotesi nei campi A: `⌊(f_s/2)·k_A⌋` |

## 3. Generatore delle fixture

Diverso da quello del prodotto (SplitMix64, C-05 §6.3.1): un `std::mt19937_64` per flusso, costruito col seed di §14 (algoritmo e inizializzazione fissati dallo standard C++, [rand.predef]). Prima di generare, il codice della fixture verifica che il valore di un `std::mt19937_64` costruito di default sia `w₁₀₀₀₀` della tabella K, valore prescritto dallo standard; altrimenti si ferma senza misura. Nessuna distribuzione di `<random>`.

- **Intero uniforme** in `[lo, hi]`: `n = hi − lo + 1`, `τ = 2^64 mod n`; si estrae la parola successiva `w` finché `w ≥ τ`, poi `lo + (w mod n)`.
- **Uniforme in (0, 1)**: `u = ((w ≫ 12) + 1/2) · 2⁻⁵²`, esatto in f64: il numeratore `2(w ≫ 12) + 1` è dispari e sotto `2^53`.
- **Normali standard**: metodo polare di Marsaglia: `v₁ = 2u₁ − 1`, `v₂ = 2u₂ − 1`, `s = v₁² + v₂²`, coppia rifiutata se `s ≥ 1`; altrimenti `f = sqrt(−2 log(s)/s)` e le due normali `v₁ f`, `v₂ f`, con `log` di CORE-MATH (arrotondato correttamente) e `sqrt` IEEE 754: la sequenza è la stessa su ogni piattaforma conforme ad ADR-07. Limite dichiarato: le normali sono esatte nei reali e arrotondate in f64; la deviazione dalla legge gaussiana è dell'ordine dell'arrotondamento e non entra nei conti.
- **Rumore di una stella**: `e = κ · C z`, con `C` il fattore di Cholesky inferiore 2×2 in forma chiusa della covarianza nominale `Σ_nom` e `z` due normali standard; la lista riporta `Σ_nom` come `centroid_cov`.
- **Una realizzazione** consuma il flusso del proprio campo in quest'ordine: una parola, che è il parametro `seed` del prodotto (intero a 64 bit, C-05 §2.2); il rumore delle stelle del frame nell'ordine del design (tutte, comprese le non selezionate); il rumore del riferimento nell'ordine del design, solo nella variante a due liste (§6.5); gli indici estratti dai test che ne hanno (TRI-02, §10; `ε_h`, §12). Le realizzazioni `k = 0, 1, …` si susseguono sullo stesso flusso.

## 4. Campi

### 4.1 Elenco

<!-- tabella CAMPI -->
| Campo | Design | `κ²` | `models` | Modello vero | `parity` | Geometria | Test |
|---|---|---|---|---|---|---|---|
| C1 | D1 | 1 | `[translation]` | traslazione | `direct` | uniforme | REC-01 (S, P), TRI-02, INL-01 |
| C2 | D1 | `s2_max` | `[translation]` | traslazione | `direct` | uniforme | REC-01 (S, P), TRI-02, INL-01 |
| C3 | D2 | 1 | `[translation, similarity]` | similitudine | `mirrored` | uniforme | REC-01 (S, P), TRI-02, INL-01 |
| C4 | D2 | `s2_max` | `[translation, similarity]` | similitudine | `mirrored` | uniforme | REC-01 (S, P), TRI-02, INL-01 |
| C5 | D3 | 1 | completa | affine | `direct` | raggruppata | REC-01 (S, P), TRI-02, INL-01 |
| C6 | D3 | `s2_max` | completa | affine | `direct` | raggruppata | REC-01 (S, P), TRI-02, INL-01 |
| C7 | D4 | 1 | completa | affine | `mirrored` | affollata | REC-01 (S, P), TRI-02, INL-01 |
| C8 | D4 | `s2_max` | completa | affine | `mirrored` | affollata | REC-01 (S, P), TRI-02, INL-01 |
| C9 | D5 | `s2_max` | completa | similitudine | `direct` | uniforme | MOD-01 (realizzazioni corrette) |
| C10 | D6 | 1 | completa | affine con distorsione radiale | `direct` | due anelli | MOD-01 (realizzazioni distorte) |
| A1 | Q1 | 1 | completa | due ipotesi vere | `direct` | quasi simmetrica centrale | AMB-01 (S), TRI-02, `ε_h` |
| A2 | Q1 | `s2_max` | completa | due ipotesi vere | `direct` | quasi simmetrica centrale | AMB-01 (S), TRI-02, `ε_h` |
| A3 | Q2 | 1 | completa | due ipotesi vere | `direct` | quasi reticolo | AMB-01 (S), TRI-02, `ε_h` |
| A4 | Q2 | `s2_max` | completa | due ipotesi vere | `direct` | quasi reticolo | AMB-01 (S), TRI-02, `ε_h` |

I campi C1-C10 sono i `P` campi di `U_3` (un campo = un design con una variante: DI-M3 punto 109 a). C9 e C10 hanno una sola variante: C10 perché la rilevazione della distorsione con l'insieme vero come punto fisso è fattibile solo con `κ²` = 1 (§7.2); C9 con `κ² = s2_max`, la variante in cui `π_u` e i termini di selezione sono più grandi. Ricetta: R-REF di C-05 §9.2, con `models` e `parity` del campo, `seed` dalla realizzazione, e `selection_alpha` uguale ad `α_sel` della riga «tra → sim (C9)» della tabella L nel solo campo C9 (§7.1). REC-01 non usa C9 e C10: il suo bound richiede il modello vero ultimo della sottolista (C-05 §9.3). Realizzazioni e campo di ogni realizzazione dei test: tabella N.

<!-- tabella N -->
| Prove | Campi | Numero | Campo o variante della prova `k` |
|---|---|---|---|
| REC-01 | C1-C8 | 1000 | `C_{(k mod 8) + 1}` |
| REC-01 (P) | C1-C8 | 650 | `C_{(k mod 8) + 1}` |
| MOD-01 (C9) | C9 | 700 | C9 |
| MOD-01 (C10) | C10 | 700 | C10 |
| AMB-01 (S) | A1-A4 | 1500 | `A_{(k mod 4) + 1}` |
| FALSE-01 | non correlati | 8000 | `κ²` = 1 per `k` pari, `κ² = s2_max` per `k` dispari |
| TRI-02 | C1-C8, A1-A4 | 6000 | campo di indice `k mod 12` nell'ordine C1…C8, A1…A4; nei campi A ipotesi H1 per `⌊k/12⌋` pari e H2 per `⌊k/12⌋` dispari |
| IMG-01 | immagini di F2b | 900 | dalle immagini di F2b |
| INL-01 | C1-C8 | 200 | `C_{(k mod 8) + 1}`, realizzazioni accettate |
| `ε_h` | A1-A4 | 20 000 per campo | ipotesi H1 per `k` pari e H2 per `k` dispari |

### 4.2 Parametri e generazione dei design

<!-- tabella FIX -->
| Parametro | Valore |
|---|---|
| scala della similitudine e dell'affine | da 0,95 a 1,05 |
| anisotropia dell'affine `σ₁/σ₂ − 1` | da 1/200 a 1/150 |
| rotazione della parte lineare | `(−π, π]` |
| traslazione del centro `δ = T(F c) − c`, per componente | da −64 a 64 px |
| raggio `r_D` del disco delle posizioni del riferimento attorno a `c` | 413 px |
| `σ` dei centroidi (radici degli autovalori di `Σ_nom`) | da 1/20 a 1/4 px |
| rapporto dei due `σ` di una stella | `≤ 2` |
| modulo di `Σ_xy` di ogni stella del frame | `≥ 2⁻²⁰` px² |
| `Σ_ref` del riferimento esatto | `2⁻¹⁰⁰·I` px² |
| tetto `B_L` di `‖L‖_F` per l'identità di `Σ_eff` | 8 |
| geometria delle liste | 1024 × 1024 |
| stelle per lista, selezionate | 40, 30 |
| tentativi massimi per design | 10 000 |

Scala e anisotropia sono strettamente dentro gli intervalli di R-REF (`scale_min`, `scale_max`, `anisotropy_max`), mai sul bordo. **Traslazione**: è lo spostamento `δ` del centro `c` della geometria, comune alle due liste (`(W − 1)/2` per componente in coordinate a base 0, `W` il lato della tabella), non il parametro `t` di `T` (C-05 §1.1), che ne segue come `t = c + δ − L F c`; con `mirrored` o con una rotazione ampia `t` esce dall'intervallo di `δ`. Nei campi A l'intervallo vale per ciascuna delle due ipotesi. **Posizioni del riferimento**: nel disco di raggio `r_D` attorno a `c`. Fatto (script): per ogni trasformazione degli intervalli della tabella, `|(T(F x) − c)_i| ≤ σ₁ r_D + δ_max ≤ (W − 1)/2 − D·σ_max` con `σ₁ ≤ s_max(1 + a_max)`, `s_max`, `a_max`, `δ_max` e `σ_max` i massimi della tabella, quindi V10 vale per costruzione fuori da D6; `r_D` è il più grande intero per cui la disuguaglianza vale. Le `K` stelle più brillanti di ciascuna lista contengono le `n*` corrispondenze vere; le altre selezionate del riferimento non hanno partner fra le selezionate del frame e le altre selezionate del frame sono spurie; le stelle non selezionate hanno flusso più basso di ogni selezionata. I flussi sono deterministici (nessun rumore sul flusso), quindi l'insieme delle selezionate dipende solo dal design. Ogni design porta anche, per ogni stella del riferimento, una covarianza nominale generata con le regole della tabella (`σ`, rapporto, modulo di `Σ_xy`), che usa la sola variante a due liste (§6.5).

**Riferimento esatto** (campi S): posizioni del riferimento senza rumore e `centroid_cov = 2⁻¹⁰⁰·I`. Una covarianza nulla violerebbe la validità della lista (C-05 §2.1 punto 2). Fatto (script): con `‖L‖_F ≤ B_L` ogni voce di `L Σ'_ref Lᵀ` è sotto mezzo ulp della voce corrispondente di `Σ_frame` (diagonale `≥ σ_min²`, fuori diagonale `≥ 2⁻²⁰` in modulo), quindi in f64 `Σ_eff = Σ_frame` bit per bit e il prodotto calcola esattamente ciò che calcolerebbe con `Σ_ref = 0`: i criteri S esatti di C-05 valgono sul calcolo del prodotto (DI-M3 punto 109 e; C-05 §14). L'identità vale per le parti lineari del rifit su `S*` con `‖L‖_F ≤ B_L`; la vera ha `‖L‖_F ≤ √2·σ₁`, sotto `B_L` con ampio margine per ogni trasformazione della tabella (controllo dello script); un'ipotesi del campionamento con `‖L‖_F > B_L` non ha l'identità garantita e non entra nei criteri S esatti, che si calcolano sul rifit su `S*`.

**Generazione.** Ogni design si genera dal proprio flusso (§14) con la procedura che F2a scrive nel codice della fixture: si estraggono design candidati in successione e il primo che soddisfa tutti i vincoli di §4.3, V4 compreso, è il design del campo, uguale per le due varianti dello stesso design. F2a genera e registra i design solo dopo che EQ ha dichiarato `ε_EQ` (V4), prima di eseguire il prodotto su qualsiasi design della fixture e prima di ogni misura di F4: nel proprio record l'elenco canonico di ogni design (una riga ASCII per stella e una per la trasformazione, numeri come float esadecimali) con il suo SHA-256; da lì il design non cambia (§15). Se un flusso non dà un design entro i tentativi massimi della tabella, F2a si ferma e lo dichiara: il seguito è una versione nuova del protocollo, preregistrata prima di ogni misura (§15). Geometrie: «uniforme» = posizioni uniformi nel disco; «raggruppata» = gruppi di stelle con vuoti fra loro; «affollata» = distanze fra vicini prossime al minimo ammesso da `D`; «due anelli» = corrispondenze vere su due circonferenze concentriche di raggio diverso, scelte da F2a perché valgano i vincoli V8; «quasi simmetrica centrale» = un insieme che la rotazione di 180° attorno al centro porta quasi su sé stesso; «quasi reticolo» = un reticolo rettangolare con le stelle spostate di poco dai nodi.

### 4.3 Vincoli sui design (verificati dall'oracle di F2c, solo sul design)

Le grandezze `T̄` (modello di riferimento), `G_ij'`, le non centralità e i margini si calcolano dall'oracle in aritmetica razionale o con maggioranti razionali; `T̄` è il fit pesato del modello del ciclo sulle posizioni senza rumore di `S*` con i pesi nominali, che coincide con la trasformazione vera nei campi senza distorsione.

- **V1.** `K_a` e `K_b` uguali a `K` di R-REF e `n*` corrispondenze vere nei campi C1-C10; nei campi A le due ipotesi vere hanno lo stesso numero `k(H1) = k(H2) ≥ k_A` di corrispondenze vere fra le selezionate e al più `s_A` corrispondenze in comune (C-05 §6.3.6), così il criterio `c(B2) ≥ ρ·c(B1)` ha sui consensi veri un margine di `(1 − ρ)·k(H1)` stelle.
- **V2.** Ogni accoppiamento errato `(i, j')` fra stelle selezionate ha distanza di Mahalanobis da `T̄`, nella metrica nominale del frame, `≥ D` (nei campi A, da entrambe le ipotesi).
- **V3.** `λ_max(G_ij') ≤ Λ` per ogni accoppiamento errato, con `G_ij'` di L4 (`E2`) nella metrica nominale.
- **V4.** `κ₁ ≤ κ_max(m, p)/2` per ogni modello della sottolista su `S*` (C-05 §9.1). Il vincolo dipende dalla costante `ε_EQ` di EQ (DI-M3 punto 99 a): finché EQ non la dichiara, F2a non genera i design (§4.2).
- **V5.** Per ogni modello `l` più piccolo del vero nella sottolista, la non centralità `λ_l/κ²` (`λ_l` nella metrica nominale) è `≥ λ_min` della riga corrispondente della tabella L (§6.2), per ciascuna variante del design.
- **V6.** `y_s = ε_s²/λ_max(C*_L) ≥ y_min` della tabella Y (§6.3), con `C*_L = κ²` volte il blocco dei parametri lineari di `(AᵀWA)⁻¹` su `S*`, per ciascuna variante.
- **V7.** Identità di `Σ_eff` in f64 (§4.2): il modulo di `Σ_xy` di ogni stella del frame non è sotto il valore della tabella FIX.
- **V8.** Solo D6: scarto sistematico `μ_i = ‖Σ_i^{−1/2}(x⁰_i − T̄(x_i))‖ ≤ μ̄_D` per ogni corrispondenza vera e non centralità `λ_D = Σ_i μ_i² ≥ λ_D,min` (tabella DIST, §7.2).
- **V9.** Solo Q1 e Q2: per ciascuna ipotesi vera, ogni sua corrispondenza vera ha distanza di Mahalanobis dal proprio modello di riferimento `≤ μ̄_D`.
- **V10.** Le immagini delle stelle del riferimento sotto la trasformazione vera (nei campi A sotto ciascuna ipotesi, in D6 con la distorsione) cadono nella geometria del frame con un margine di almeno `D` volte il `σ` massimo della tabella FIX; la traslazione del centro di ogni trasformazione vera sta nell'intervallo della tabella FIX.

## 5. Evento di selezione, termine `b` e misura di `U_3`

### 5.1 Termini analitici

Per realizzazione (C-05 §9.3, L4), con soglia applicata del consenso `√s2_max · t` (tabella K) e covarianza vera `κ²` volte la nominale:

- `E1`: ogni corrispondenza vera ha distanza `≤ √s2_max · t` dal rifit su `S*`; `P(E1^c) ≤ n* e^{−t²/2}` per ogni `κ² ≤ s2_max`.
- `E2`: ogni accoppiamento errato ha distanza `> √s2_max · t`; `P(E2^c) ≤ N_W exp(−(D − √s2_max·t)²/(2κ²Λ))` (V2, V3).
- `E1_D` (solo C10, `κ²` = 1): con lo scarto sistematico `μ_i ≤ μ̄_D`, `d_i ≤ μ_i + ‖z‖` con `‖z‖²` dominata da `κ²χ²₂`, quindi `P(E1^c) ≤ n* exp(−(√s2_max·t − μ̄_D)²/2)`. `E2` in C10 si calcola rispetto a `T̄` con la stessa formula (DI-M3 punto 109 c; C-05 §9.3).

<!-- tabella E -->
| Termine | Formula | Valore |
|---|---|---|
| `E1` | `n* e^{−t²/2}`, ogni `κ² ≤ s2_max` | 6,4790·10⁻⁶ |
| `E2(κ²=1)` | `N_W exp(−(D − √s2_max·t)²/(2Λ))`, maggiorante | 2,0·10⁻⁴³ |
| `E2(κ²=4)` | `N_W exp(−(D − √s2_max·t)²/(8Λ))`, maggiorante | 3,4·10⁻⁹ |
| `E1_D` | `n* exp(−(√s2_max·t − μ̄_D)²/2)`, solo C10 | 6,4790·10⁻⁶ |
| `b_an` | massimo sui campi di `E1 + E2` (o `E1_D + E2`), maggiorante | 6,4824·10⁻⁶ |
| `b_max − b_an` | bilancio di `U_3` per campo | 2,9935·10⁻³ |

### 5.2 Misura di `U_3` (F4)

Per ciascun campo C1-C10, sulle `R` realizzazioni del flusso di sviluppo del campo, F4 esegue la procedura del prodotto (selezione, triangoli, stima robusta con il `seed` della realizzazione, ciclo di riselezione) e l'oracle di F2c valuta esattamente `E1` ed `E2` sul rumore realizzato. Prova di Bernoulli per realizzazione: `Y = 1` se `S_sel ≠ S*` (compreso ogni stop prima della selezione finale) **e** valgono `E1` ed `E2` (evento congiunto, non condizionato: L4). `x_c` = numero di `Y = 1` nel campo `c`; `U_3,c` = limite superiore di Clopper–Pearson di livello `1 − η_v/P` con `x_c` eventi su `R` prove. La misura si fa una volta per versione, su tutti i campi, prima di ogni esecuzione sui seed del gate.

### 5.3 Bilancio e soglie dei limiti

`b_c = b_an + U_3,c ≤ b_max` per ogni campo; equivalente a `x_c ≤ x_max`. La stessa forma vale per `U_A` (§8) e per `ε_h` (§12).

<!-- tabella CP -->
| Grandezza | Prove per limite | Livello per limite | `x_max` | Limite con 0 eventi | con 1 | con 2 | con 3 | Primo limite oltre il bilancio |
|---|---|---|---|---|---|---|---|---|
| `U_3` | 6600 | 1/240000 | 3 | 1,876·10⁻³ | 2,297·10⁻³ | 2,655·10⁻³ | 2,981·10⁻³ | 3,286·10⁻³ |
| `U_A` | 6600 | 1/192000 | 3 | 1,842·10⁻³ | 2,261·10⁻³ | 2,617·10⁻³ | 2,941·10⁻³ | 3,245·10⁻³ |
| `ε_h` | 20 000 | 1/192000 | 3 | 6,081·10⁻⁴ | 7,465·10⁻⁴ | 8,641·10⁻⁴ | 9,713·10⁻⁴ | 1,072·10⁻³ |

I limiti sono arrotondati per eccesso; l'ultima colonna, il limite con `x_max + 1` eventi, è arrotondata al più vicino. Bilanci: `b_max − b_an` per `U_3`, `U_A,max` per `U_A`, `ε_h` di R-REF per `ε_h`.

### 5.4 Esito e versioni

- **PASS delle misure di sviluppo**: `x_c ≤ x_max` per ogni campo C1-C10 (`U_3`), per ogni campo A1-A4 (`U_A`) e per ogni limite di `ε_h`. Solo allora F8 parte.
- **FAIL della versione** di `U_3` o di `U_A`: F8 non parte; l'esito si registra nel record di F4. L'unico seguito ammesso è una versione nuova di questo protocollo, preregistrata prima di una nuova misura, con seed di sviluppo nuovi e disgiunti da ogni seed precedente e da quelli del gate, che rimisura `U_3`, `U_A` ed `ε_h` su tutti i campi. Al più `V` versioni, ciascuna con livelli calcolati da `η_v`: la probabilità di procedere con un limite di `U_3` che non vale è `≤ V·η_v = η`, e lo stesso per i limiti di `U_A` ed `ε_h` insieme, che si dividono `η_v` a metà (§8). Falso fallimento: REC-01 e MOD-01 `≤ α/(2m) + η = α/m` incondizionato; AMB-01 `≤ α/(2m) + η = α/m` sotto H-EPS-T (§8). Dopo il FAIL della seconda versione non ce n'è una terza nella slice: decide il coordinatore. Mai una rimisura fino al rientro, mai un cambio di `R`, del modello del ciclo, di `J_max` o della regola del ciclo dopo una misura.
- **Modifica del prodotto dopo una misura**: ogni modifica di un file dell'impronta del prodotto (§1) dopo il primo calcolo di una prova di sviluppo chiede una versione nuova con le regole del punto precedente (seed di sviluppo nuovi, rimisura di `U_3`, `U_A` ed `ε_h` su tutti i campi), anche dopo un PASS; conta nel tetto `V`, e il record di F4 elenca le versioni con la loro impronta.
- **FAIL di `ε_h`**: l'ipotesi H-EPS-H non è sostenuta al valore di R-REF; F8 non parte e il seguito è una decisione del coordinatore su C-05, perché `ε_h` è un parametro del contratto e non del protocollo (DI-M3 punto 109 g). Una nuova misura di `ε_h` dopo un cambio di C-05 è una versione nuova con le regole del primo punto e conta nel tetto `V`.

## 6. T-M3F-REC-01

### 6.1 Statistica e indicatore (S)

Campi C1-C8, realizzazioni di gate e campo di ciascuna dalla tabella N. Statistica (C-05 §9.3): `F_r = (θ̂ − θ)ᵀ C⁻¹ (θ̂ − θ)/p`, con `θ̂` e `C = s²(AᵀW*A)⁻¹` pubblicati nell'artefatto e `θ` vero; su `S*` col modello vero `F_r ~ F(p, ν)`, `ν = 2n* − p`. Indicatore `I_r = 1` se il nodo non pubblica, se `S_sel ≠ S*` (dalle corrispondenze del report), se il modello scelto non è il vero, oppure se `F_r > F⁻¹_{p,ν}(1 − π₀)`, `π₀` della tabella K. Fatto (C-05 §9.3): `P(I_r = 1) ≤ π₀ + π_u + α_ad + π_s + b`, e con `π_u ≤ π_u,max`, `π_s ≤ π_s,max`, `b ≤ b_max` il conteggio `Σ I_r` è dominato da `Bin(N, π_R)`, con `N` della tabella N e `π_R` della tabella S, colonna «`p` nulla». FAIL se `Σ I_r ≥ c`.

### 6.2 `π_u`: non centralità minime

Sotto il modello vero `l*`, ultimo della sottolista, scegliere `l < l*` richiede `p_{l,l*} > α_sel`, quindi `π_u ≤ Σ_{l<l*} P(F'(d₁, ν, λ_l/κ²) ≤ f_crit)` con `F'` la F non centrale, `d₁ = p_{l*} − p_l`, `ν = ν_{l*}` e `f_crit = F⁻¹_{d₁,ν}(1 − α_sel)`. Il vincolo V5 chiede `λ_l/κ² ≥ λ_min`, il più piccolo intero pari per cui la probabilità è `≤ π_u,max/2`, così `π_u ≤ π_u,max` su ogni campo (al più due modelli più piccoli). Calcolo: miscela di Poisson dei beta incompleti a parametri interi, troncata con la massa residua sommata come maggiorante. L'ultima colonna mostra il valore a `λ_min − 2`, sopra `π_u,max/2`.

<!-- tabella L -->
| Confronto | `d₁` | `ν` | `α_sel` | `f_crit` | `λ_min` | `P(F' ≤ f_crit)` a `λ_min` | a `λ_min − 2` |
|---|---|---|---|---|---|---|---|
| sim → aff | 2 | 42 | 1/100 | 5,1491 | 70 | 3,64·10⁻⁷ | 6,43·10⁻⁷ |
| tra → aff | 4 | 42 | 1/100 | 3,8021 | 82 | 3,72·10⁻⁷ | 6,16·10⁻⁷ |
| tra → sim | 2 | 44 | 1/100 | 5,1226 | 70 | 3,25·10⁻⁷ | 5,76·10⁻⁷ |
| tra → sim (C9) | 2 | 44 | 1/10 | 2,4274 | 52 | 2,96·10⁻⁷ | 5,88·10⁻⁷ |

### 6.3 `π_s`: stop di parità e di scala su `S*`

Su `S*` `θ̂` è gaussiano con covarianza `C* = κ²(AᵀWA)⁻¹`. Per il teorema di Weyl i valori singolari di `L̂` distano da quelli veri al più `‖L̂ − L‖₂ ≤ ‖L̂ − L‖_F`; `ε_s` è il margine della trasformazione vera da ogni confine di stop: per l'affine `min(σ₂ − scale_min, scale_max − σ₁, ((1 + a)σ₂ − σ₁)/(2 + a), σ₂)`, per la similitudine `min(s − scale_min, scale_max − s)` con `s = √(a² + b²)`; la traslazione non ha stop di parità né di scala. Con `y_s = ε_s²/λ_max(C*_L)`: `π_s ≤ P(χ²_q > y_s)`, `q` = 4 per l'affine e 2 per la similitudine, in forma chiusa. Il vincolo V6 chiede `y_s ≥ y_min`, il più piccolo intero per cui la coda è `≤ π_s,max`.

<!-- tabella Y -->
| Distribuzione | `y_min` | Coda a `y_min` |
|---|---|---|
| `χ²₂` | 28 | 8,32·10⁻⁷ |
| `χ²₄` | 34 | 7,46·10⁻⁷ |

### 6.4 Alternativa e potenza (S)

Alternativa (C-05 §9.3, «`C` ridotta di un fattore dichiarato in F1»): il prodotto pubblica `γ·C`, `γ` della tabella K. Allora `F_r = F*/γ` e, poiché su `E^c` vale comunque `I_r = 1`, `P(I_r = 1) ≥ P(F(p, ν) > γ F⁻¹_{p,ν}(1 − π₀)) = π₁(p)`, esatta. La potenza usa il minimo sui campi; il conteggio è allora stocasticamente maggiore di `Bin(N, π₁)`. L'alternativa «covarianza non pesata» di C-05 non ha una distribuzione chiusa di `F_r` e non si usa per la potenza.

<!-- tabella REC-ALT -->
| `p` | `ν` | `F⁻¹_{p,ν}(1 − π₀)` | `π₁(p)` |
|---|---|---|---|
| 2 | 46 | 3,1996 | 0,1300 |
| 4 | 44 | 2,5837 | 0,1621 |
| 6 | 42 | 2,3240 | 0,1860 |

### 6.5 Variante a due liste rumorose (P)

Campi C1-C8 con il riferimento rumoroso: la lista del riferimento riporta come `centroid_cov` la covarianza nominale del riferimento del design (§4.2) e le posizioni del riferimento hanno rumore `κ · C_ref z`, con `C_ref` il suo fattore di Cholesky e lo stesso `κ²` del campo, estratto dal flusso della realizzazione dopo il rumore del frame (§3). Realizzazioni del flusso `REC-01-P-gate` e campo di ciascuna dalla tabella N. Successo: il nodo pubblica, il modello scelto è il vero e `F_r ≤ (1 + m_P)² F⁻¹_{p,ν}(0,95)`, `m_P` della tabella K. FAIL se l'estremo superiore di Clopper–Pearson a `α/m'` della proporzione di successi è `< 0,95`, cioè se i successi sono `≤ s_c` (tabella P). Alternativa: il prodotto pubblica `γ_P·C`, `γ_P` della tabella K; sotto di essa la probabilità di successo, calcolata con la legge di riferimento al primo ordine (H-FIRST), è al più quella della colonna «alternativa» di P-ALT; la potenza usa il massimo sui campi. La colonna «modello» riporta la probabilità di successo al primo ordine senza alternativa, sopra 0,95 col margine `m_P`.

<!-- tabella P-ALT -->
| `p` | `ν` | Successo, modello | Successo, alternativa |
|---|---|---|---|
| 2 | 46 | 0,9892 | 0,8801 |
| 4 | 44 | 0,9929 | 0,8529 |
| 6 | 42 | 0,9946 | 0,8328 |

## 7. T-M3F-MOD-01

### 7.1 Forma: due conteggi (DI-M3 punto 109 b)

C-05 §9.3 scrive una sola statistica con `p_r ≤ π_M` per le realizzazioni corrette e per le distorte. Con una sola soglia l'alternativa che tocca solo una delle due parti si diluisce nell'altra e non si raggiunge la potenza `1 − β` contro nessuna delle due alternative di C-05 a dimensioni praticabili. Il protocollo applica la decisione del punto 109 (b): il livello `α/(2m)` di MOD-01 si divide fra due conteggi a `α/(4m)` ciascuno (Bonferroni dentro il test). `m`, `η` e il bilancio non cambiano: falso fallimento di MOD-01 `≤ 2·α/(4m) + η = α/m`. FAIL se uno dei due conteggi raggiunge la propria soglia.

- **Realizzazioni corrette** (C9, realizzazioni di gate dalla tabella N). `I_r = 1` se il nodo non pubblica, se `S_sel ≠ S*` o se il modello scelto non è la similitudine. `P(I_r = 1) ≤ α_sel + π_u + α_ad + π_s + b`, con `α_sel` della riga «tra → sim (C9)» della tabella L (variazione di R-REF dichiarata qui, ammessa da C-05 §9.2): sotto il modello vero, la scelta dell'affine ha probabilità `≤ α_sel` (test esatto su `S*`). Alternativa: `α_sel` effettivo raddoppiato, cioè probabilità `2α_sel` di scegliere il modello più grande su `S*`, che dà `P(I_r = 1) ≥ 2α_sel`. Quel valore rende la potenza raggiungibile con le realizzazioni della tabella N; con `selection_alpha` di R-REF servirebbero decine di migliaia di realizzazioni, perché gli altri termini del bound non si sottraggono dall'alternativa.
- **Realizzazioni distorte** (C10, realizzazioni di gate dalla tabella N). `I_r = 1` se il nodo non si ferma con `reg.model_inadequate`. `P(I_r = 1) ≤ β_D + b`: su `E` l'adeguatezza si calcola su `S*` con i pesi nominali, dove `ν_c s²_c/κ²` segue la chi quadro non centrale `χ'²(ν_c, λ_D)`; fuori da `E` vale il termine `b` del campo C10, misurato con `U_3` (DI-M3 punto 109 c; C-05 §9.3, riga MOD-01). Alternativa: distorsione non rilevata con probabilità `2β_D`.

### 7.2 Distorsione del campo C10

Distorsione radiale attorno al centro del frame, `x_frame = T(x_ref) + k‖u‖²u` con `u = T(x_ref) − c_frame`, ampiezza `k` scelta da F2a perché valga V8. Lo stop d'adeguatezza scatta se `χ²_c ≥ s2_max · q_ν`, con `q_ν` il quantile `1 − α_ad` di `χ²_{ν_c}`, `ν_c` della tabella K. Con `κ²` = 1: `P(nessuno stop su S*) = P(χ'²(ν_c, λ_D) < s2_max q_ν)`, decrescente in `λ_D`; `λ_D,min` è il più piccolo intero per cui è `≤ β_D`. Fattibilità: la soglia d'adeguatezza a `s2_max` volte il nominale chiede uno scarto medio di qualche `σ`, mentre `E1_D` chiede ogni scarto lontano dalla soglia del consenso; con `κ² = s2_max` le due condizioni non stanno insieme con `n*` corrispondenze, quindi C10 ha solo la variante `κ²` = 1 (DI-M3 punto 109 c).

<!-- tabella DIST -->
| Grandezza | Valore |
|---|---|
| `q_ν` | 76,0838 |
| `λ_D,min` | 309 |
| `β_D(λ_D,min)` | 9,607·10⁻² |
| `β_D(λ_D,min − 1)` | 1,008·10⁻¹ |
| rms dello scarto | 3,59 |

L'ultima riga è `√(λ_D,min/n*)`, sotto `μ̄_D`: V8 è soddisfacibile con scarti quasi uniformi fra le stelle, da qui la geometria a due anelli.

## 8. T-M3F-AMB-01 (parte S)

Campi A1-A4, realizzazioni di gate e campo di ciascuna dalla tabella N. Conteggio: realizzazioni in cui il nodo pubblica. Fatto (C-05 §6.3.6, sotto H-EPS-T e H-EPS-H): `P(pubblica) ≤ 2(β_R + ε_t/δ + ε_h) + U_A = π_A`. `U_A` si misura come `U_3`: per ciascun campo A, `R` realizzazioni del flusso di sviluppo, prova `Y = 1` se la traccia della contabilità mostra viste entrambe le ipotesi vere («vista» secondo L6: un'ipotesi ricevuta non distinta dalla vera e con consenso `≥ ρ·k(H)`) e il nodo non si ferma con `reg.ambiguous`; limite di livello `1 − η_v/(2P_A)`. Il protocollo fissa il bilancio `U_A,max` (DI-M3 punto 109 g; C-05 §9.3 rinvia a F1): la soglia `c` si calcola prima della misura con `π_A,max = 2(β_R + ε_t/δ + ε_h) + U_A,max`, e una misura con `x > x_max` è un FAIL della versione con le regole di §5.4.

**Contabilità del livello.** Due grandezze di `π_A` si misurano nello sviluppo, `U_A` ed `ε_h` (§12), e si dividono il bilancio `η` di AMB-01 a metà: per versione, `P_A` limiti di `U_A` a `η_v/(2P_A)` e `L_h` limiti di `ε_h` a `η_v/(2L_h)` spendono `η_v/2 + η_v/2 = η_v`, e `V` versioni spendono `η` (controllo dello script). `ε_t` non si misura prima del gate (lo verifica T-M3F-TRI-02 (a) nello stesso run): la garanzia vale sotto H-EPS-T. Falso fallimento di AMB-01 `≤ α/(2m) + η = α/m` sotto H-EPS-T. Il livello di `U_A` segue dai `P_A` campi A e dalla divisione con `ε_h`, non dai `P` campi di `U_3`; C-05 §6.3.6 rinvia a questo paragrafo. Alternativa (C-05): frazione pubblicata `5π_A,max`.

## 9. T-M3F-FALSE-01

Coppie di campi non correlati: realizzazioni del flusso `FALSE-01-gate` dalla tabella N; ogni realizzazione genera dal flusso un design di riferimento e un design del frame indipendenti (stesse regole della tabella FIX, nessuna corrispondenza imposta), poi il rumore con la variante `κ²` della tabella N, ricetta R-REF con `models` completa e `parity = direct`. Conteggio: realizzazioni in cui il nodo pubblica. `π_F` (tabella S, colonna «`p` nulla») è una scelta di C-05 (nessun bound analitico). FAIL se l'estremo inferiore di Clopper–Pearson unilaterale a `α/m` supera `π_F`, cioè se il conteggio è `≥ c` (tabella S). Alternativa: tabella S. Nessun termine misurato.

## 10. T-M3F-TRI-02 e T-M3F-IMG-01

**TRI-02.** Campi C1-C8 e A1-A4, realizzazioni del flusso `TRI-02-gate`, campo e ipotesi di ciascuna dalla tabella N (le due varianti `κ²` sono entrambe presenti, C-05 §3); nei campi C l'ipotesi è la vera. Per realizzazione, dopo il rumore, F3 produce la lista delle coppie e: (a) si estrae con l'intero uniforme di §3 una delle `C(k(H), 3)` coppie vere dell'ipotesi (triangolo di inlier del riferimento, triangolo corrispondente del frame, permutazione corretta), `Y_a = 1` se manca dalla lista; (b) si estrae una delle coppie corrette dell'ipotesi presenti nella lista, `Y_b = 1` se l'ipotesi che ne ricava F4 (§6.3.2 di C-05) non è non distinta da `H` (§6.3.5, con il rifit di `H` su `S*` al posto di `B1`) o ha consenso `< ρ·k(H)`; una realizzazione senza coppie corrette presenti conta `Y_b = 1`. Due conteggi, ciascuno a `α/m`: FAIL se l'estremo inferiore di Clopper–Pearson unilaterale supera `ε_t` (risp. `ε_h`). Alternative: L6, tabella S.

**IMG-01** (F9, classe P verificata con S). Realizzazioni del flusso `IMG-01-gate` sulle immagini di F2b, dalla tabella N. Successo: il nodo pubblica, il modello scelto è il vero e `F_r ≤ (1 + m_P)² F⁻¹_{p,ν}(0,95)` con la `C` pubblicata. FAIL se l'estremo superiore di Clopper–Pearson a `α/m'` è `< 0,95`. Alternativa: il prodotto pubblica `γ_P·C`, `γ_P` della tabella K, cioè la `C` di C-05 ridotta di `(1 + 2m_P)²` (DI-M3 punto 109 d; C-05 §9.3, riga IMG-01: una covarianza dei centroidi sottostimata di un fattore comune non cambia `F_r`, perché `C = s²(AᵀWA)⁻¹` non dipende dalla scala comune di `W`). La potenza usa il massimo della probabilità di successo sotto l'alternativa su `p ∈ {2, 4, 6}` e `ν` pari da `2k_min − p` a `2K − p`.

<!-- tabella P -->
| Test | Realizzazioni | Livello | `s_c` | Successo sotto l'alternativa, massimo | P(non rilevata) |
|---|---|---|---|---|---|
| REC-01 (P) | 650 | 1/1000 | 598 | 0,8801 | 3,9·10⁻⁴ |
| IMG-01 | 900 | 1/1000 | 833 | 0,8902 | 1,5·10⁻⁴ |

## 11. T-M3F-INL-01 (classe B)

Variante a margine dichiarato di F2c (C-05 §9.3): realizzazioni accettate dal flusso `INL-01` e campo di ciascuna dalla tabella N, con riferimento esatto. F2c accetta una realizzazione se, col rifit razionale su `S*` nel modello del ciclo, ogni corrispondenza vera ha `d² ≤ (√s2_max·t − m_r)²` e ogni accoppiamento errato `d² ≥ (√s2_max·t + m_r)²`, con `m_r` il maggiorante dell'errore del prodotto su `d` calcolato dall'oracle per realizzazione (bound di FIT-01 più regola I); le altre si scartano e si contano nel record di F2c. La variante non serve ai criteri S. Criterio: `S_sel = S*` su ogni realizzazione accettata; un esito rosso è un difetto della procedura (`E3`), non della fixture. Se F2c scarta più realizzazioni di quante ne accetta, si ferma e lo dichiara: indica un design o un bound che non segue questo protocollo.

## 12. Misura di sviluppo di `ε_h` (F4)

H-EPS-H (C-05 §3) entra in `π_A`; si misura sui campi dove serve, A1-A4. Per ciascun campo, `R_h` prove dal flusso `A<i>-eps_h`, una per realizzazione: ipotesi dalla tabella N, una coppia corretta presente nella lista estratta con l'intero uniforme, `Y = 1` come `Y_b` di TRI-02. `L_h` limiti di Clopper–Pearson, ciascuno di livello `1 − η_v/(2L_h)` (metà del bilancio di AMB-01, §8); il massimo sulle due varianti `κ²` dello stesso design è quello che C-05 usa. PASS se ogni limite è `≤ ε_h` (tabella CP); altrimenti §5.4. La monotonia in `κ²` fra le due varianti resta un'ipotesi di C-05 §3, verificata solo agli estremi.

## 13. Riepilogo dei test S e seed dei test B ed E

<!-- tabella S -->
| Test | Campi | Realizzazioni | `p` nulla | Livello | Soglia `c` | Coda a `c` | Alternativa | P(non rilevata) |
|---|---|---|---|---|---|---|---|---|
| REC-01 | C1-C8 | 1000 | 27001/500000 | 1/12000 | 84 | 5,78·10⁻⁵ | `π₁ ≥ 0,1300` | 1,9·10⁻⁶ |
| MOD-01 (C9) | C9 | 700 | 52001/500000 | 1/24000 | 107 | 3,93·10⁻⁵ | `1/5` | 5,6·10⁻⁴ |
| MOD-01 (C10) | C10 | 700 | 103/1000 | 1/24000 | 107 | 2,66·10⁻⁵ | `1/5` | 5,6·10⁻⁴ |
| AMB-01 (S) | A1-A4 | 1500 | 2701/500000 | 1/12000 | 22 | 3,78·10⁻⁵ | `2701/100000` | 5,0·10⁻⁴ |
| FALSE-01 | non correlati | 8000 | 1/1000 | 1/6000 | 21 | 9,30·10⁻⁵ | `1/200` | 3,6·10⁻⁴ |
| TRI-02 (a) | C1-C8, A1-A4 | 6000 | 1/10000 | 1/6000 | 6 | 3,88·10⁻⁵ | `3/1000` | 3,2·10⁻⁴ |
| TRI-02 (b) | C1-C8, A1-A4 | 6000 | 1/1000 | 1/6000 | 18 | 5,63·10⁻⁵ | `3/500` | 3,3·10⁻⁴ |

`c` è il più piccolo intero con `P(Bin(N, p) ≥ c) ≤` livello (coda binomiale esatta in razionali); FAIL se il conteggio è `≥ c`. Per FALSE-01 e TRI-02 la condizione equivale a «estremo inferiore di Clopper–Pearson unilaterale al livello `> p`». La potenza è `P(Bin(N, alternativa) ≤ c − 1)`, arrotondata per eccesso, tutte `≤ β`. La `p` nulla di REC-01 è `π₀ + π_u,max + α_ad + π_s,max + b_max`, quella di MOD-01 (C9) `α_sel + π_u,max + α_ad + π_s,max + b_max` con `α_sel` della riga «tra → sim (C9)» della tabella L, di MOD-01 (C10) `β_D + b_max`, di AMB-01 `π_A,max`. La soglia di REC-01 comprende `π_u`, `α_ad`, `π_s`, che il criterio di C-05 §9.3 contiene (DI-M3 punto 109 h).

**Seed dei test B ed E** (`AGENTS.md`: cambiare seed o casi dopo un esito è un allentamento): `syn_warp-test` (test del generatore di F2a), `TRI-01`, `CYC-01`, `FIT-01`, `SEL-01`, `AMB-01-B` (campi esattamente simmetrici di AMB-01, parte B, con `pairs_max` = 2^20 come C-05 §9.1), `DET-01`, `FBK-01`, nella tabella di §14. Dimensioni e casi si fissano nel codice della fixture, committato prima del primo record del test. T-M3F-RAN-01 usa i valori di riferimento di C-05 §6.3.1 e non ha seed. Nessun seed per PAR-01, LST-01, ART-01, NODE-01, REP-01, JOB-01, MEM-01, OUT-01; T-M3F-REAL-01 e REAL-02 sono di classe R e C senza verità.

## 14. Seed

Tutti distinti, consecutivi in un blocco proprio, 2026111170xx; l'inizializzazione di `std::mt19937_64` decorrela i flussi di seed consecutivi. Perimetro del controllo dello script: nessun seed del blocco compare negli altri file di `docs/`, `tests/`, `tools/`, `plans/` e `src/` con estensione `.md`, `.py`, `.hpp`, `.cpp`, `.h`, `.tsv`, `.sh`, `.txt`. Ogni seed inizializza un flusso `std::mt19937_64` proprio.

<!-- tabella SEED -->
| Nome | Seed | Uso |
|---|---|---|
| D1 | 202611117001 | design D1 |
| D2 | 202611117002 | design D2 |
| D3 | 202611117003 | design D3 |
| D4 | 202611117004 | design D4 |
| D5 | 202611117005 | design D5 |
| D6 | 202611117006 | design D6 |
| Q1 | 202611117007 | design Q1 |
| Q2 | 202611117008 | design Q2 |
| C1-sviluppo | 202611117011 | `U_3` |
| C2-sviluppo | 202611117012 | `U_3` |
| C3-sviluppo | 202611117013 | `U_3` |
| C4-sviluppo | 202611117014 | `U_3` |
| C5-sviluppo | 202611117015 | `U_3` |
| C6-sviluppo | 202611117016 | `U_3` |
| C7-sviluppo | 202611117017 | `U_3` |
| C8-sviluppo | 202611117018 | `U_3` |
| C9-sviluppo | 202611117019 | `U_3` |
| C10-sviluppo | 202611117020 | `U_3` |
| C1-gate | 202611117021 | REC-01 |
| C2-gate | 202611117022 | REC-01 |
| C3-gate | 202611117023 | REC-01 |
| C4-gate | 202611117024 | REC-01 |
| C5-gate | 202611117025 | REC-01 |
| C6-gate | 202611117026 | REC-01 |
| C7-gate | 202611117027 | REC-01 |
| C8-gate | 202611117028 | REC-01 |
| C9-gate | 202611117029 | MOD-01 (C9) |
| C10-gate | 202611117030 | MOD-01 (C10) |
| C1-tempo | 202611117031 | tempo |
| C2-tempo | 202611117032 | tempo |
| C3-tempo | 202611117033 | tempo |
| C4-tempo | 202611117034 | tempo |
| C5-tempo | 202611117035 | tempo |
| C6-tempo | 202611117036 | tempo |
| C7-tempo | 202611117037 | tempo |
| C8-tempo | 202611117038 | tempo |
| C9-tempo | 202611117039 | tempo |
| C10-tempo | 202611117040 | tempo |
| A1-sviluppo | 202611117041 | `U_A` |
| A2-sviluppo | 202611117042 | `U_A` |
| A3-sviluppo | 202611117043 | `U_A` |
| A4-sviluppo | 202611117044 | `U_A` |
| A1-gate | 202611117045 | AMB-01 (S) |
| A2-gate | 202611117046 | AMB-01 (S) |
| A3-gate | 202611117047 | AMB-01 (S) |
| A4-gate | 202611117048 | AMB-01 (S) |
| A1-tempo | 202611117049 | tempo |
| A2-tempo | 202611117050 | tempo |
| A3-tempo | 202611117051 | tempo |
| A4-tempo | 202611117052 | tempo |
| A1-eps_h | 202611117053 | `ε_h` |
| A2-eps_h | 202611117054 | `ε_h` |
| A3-eps_h | 202611117055 | `ε_h` |
| A4-eps_h | 202611117056 | `ε_h` |
| TRI-02-gate | 202611117057 | TRI-02 |
| FALSE-01-gate | 202611117058 | FALSE-01 |
| FALSE-01-tempo | 202611117059 | tempo |
| INL-01 | 202611117060 | INL-01 |
| REC-01-P-gate | 202611117061 | REC-01 (P) |
| REC-01-P-tempo | 202611117062 | tempo |
| IMG-01-gate | 202611117063 | IMG-01 (F9) |
| syn_warp-test | 202611117064 | test del generatore (F2a) |
| TRI-01 | 202611117065 | T-M3F-TRI-01 |
| CYC-01 | 202611117066 | T-M3F-CYC-01 |
| FIT-01 | 202611117067 | T-M3F-FIT-01 |
| SEL-01 | 202611117068 | T-M3F-SEL-01 |
| AMB-01-B | 202611117069 | T-M3F-AMB-01 (B) |
| DET-01 | 202611117070 | T-M3F-DET-01 |
| FBK-01 | 202611117071 | T-M3F-FBK-01 |
| TRI-02-tempo | 202611117072 | tempo |

I flussi dei campi A e di TRI-02 usano i design Q1, Q2 e D1-D4 della tabella; il flusso `FALSE-01-gate` genera anche i propri design.

## 15. Record, immutabilità ed emendamenti

| Record | Chi | Quando | Contenuto |
|---|---|---|---|
| `docs/evidence/M3f-F1.md` | F1 | col commit di questo file | SHA-256 di questo file; esito dello script |
| record di F2a | F2a | design dopo `ε_EQ` e prima di eseguire il prodotto su un design; tempo prima di ogni misura di F4 | verifica di `std::mt19937_64`; elenchi canonici e SHA-256 dei design D1-D6, Q1, Q2, con i tentativi usati; tempo medio per prova sull'insieme `tempo` e stime delle ore di CPU confrontate con `T_svil` e `T_gate` (§17; DI-M3 punto 99 g) |
| record di F2c | F2c | prima di ogni misura di F4 | vincoli V1-V10 per design, con i valori (`D` minimo, `λ_max(G)` massimo, `λ_l/κ²`, `y_s`, `μ_i` massimo e `λ_D`, `κ₁/κ_max`); scarti della variante di INL-01 |
| record di F4 | F4 | prima di ogni run sui seed del gate | commit e SHA-256 di questo file; elenco dei file e impronta del prodotto (§1), per ogni versione; per ogni campo `x_c`, `R`, `U_3,c`; per ogni campo A `x`, `U_A`; per ogni limite di `ε_h` `x`, `R_h`, limite; PASS o FAIL della versione |
| `docs/evidence/M3f-F8.md` | F8 | run del gate | commit del protocollo, del passaggio al gate, del codice di fixture e oracle; impronta del prodotto, uguale a quella del record di F4; fase 1; per ogni test della tabella S il conteggio, la soglia e l'esito; per REC-01 (P) i successi e `s_c`; per INL-01 l'esito per realizzazione |
| record di F9 | F9 | run del gate | impronta del prodotto, uguale a quella del record di F4; IMG-01: successi, `s_c`, esito |
| `docs/evidence/M3-f.md` | coordinatore | gate | i record sopra; T-M3-ADR09-01: commit del protocollo anteriore al primo record di misura, nessuna modifica successiva |

- **Immutabilità.** Il record di F1 porta lo SHA-256 di questo file e lo script fallisce se non coincide. Una versione nuova è ammessa senza vincoli solo prima del primo calcolo di una prova di sviluppo o di gate (`U_3`, `U_A`, `ε_h`, un criterio): motivo, SHA-256 della versione precedente, dichiarazione che nessun record di misura è stato registrato con quella, decisione del coordinatore in `docs/decisions/M3f-lacune.md`.
- **Dopo quel calcolo** il file non si modifica. L'unica versione successiva ammessa è quella di §5.4, con seed di sviluppo nuovi; cambiare seed, dimensioni, campi, vincoli, alternative o soglie dopo un esito è un allentamento (ADR-09.b §b.3). Una soglia si stringe solo con una revisione di C-05 verificata su realizzazioni nuove.

## 16. Decisioni del coordinatore applicate (DI-M3 punto 109)

Opzioni scartate: `docs/decisions/M3f-lacune.md`, sezione «Lacune del protocollo F1».

- **N1** (109 a). «Campo» di `U_3` = (design, `κ²`): `P` = 10 conta le varianti, come i numeri di DI-M3 punto 88 (`P`, `R`, `η_v/P`).
- **N2** (109 b). MOD-01 con due conteggi a `α/(4m)` (§7.1) invece di una statistica.
- **N3** (109 c). MOD-01, realizzazioni distorte: bound `β_D + b` col termine `b` del campo C10, `E1_D` e `E2` rispetto a `T̄`, sola variante `κ²` = 1.
- **N4** (109 d). IMG-01: alternativa sulla `C` pubblicata, non sulla scala comune delle covarianze dei centroidi.
- **N5** (109 e). Riferimento esatto realizzato con `centroid_cov = 2⁻¹⁰⁰·I` (identità in f64 di `Σ_eff`, §4.2).
- **N6** (109 f). Design comuni a sviluppo e gate, rumore e seed del prodotto disgiunti; divergenza dalla lettera di §13.15 dichiarata in §1; il codice misurato è legato dall'impronta del prodotto e lo sviluppo non esegue il prodotto sui flussi di misura (§1, §5.4).
- **N7** (109 g). Bilancio `U_A,max` con la regola di §5.4; livello dei limiti di `ε_h` e seguito di un loro FAIL.
- **109 h.** Soglia di REC-01 con `π_u`, `α_ad`, `π_s` (tabella S).

## 17. Costo e misura del tempo

Prove per insieme (una prova di registrazione completa salvo dove indicato): sviluppo `P·R` per `U_3` e `P_A·R` per `U_A`, più `L_h·R_h` prove di `ε_h` (lista delle coppie e una ipotesi, senza stima robusta); gate: le realizzazioni della tabella S (TRI-02 con lista e una ipotesi), di P e di INL-01. Il tempo non ha soglia d'accuratezza (ADR-09.b §b.3); ha i tetti di costo `T_svil` e `T_gate` della tabella K. F2a misura il tempo medio per prova sugli insiemi `tempo` (seed di §14, disgiunti da sviluppo e gate: il run di misura del tempo genera le fixture e chiama il prodotto senza calcolare né stampare alcun criterio), dopo la registrazione dei design e prima di ogni misura di F4, e scrive nel proprio record e nel piano le stime delle ore di CPU delle misure di sviluppo di una versione e del run del gate (tempo medio per prova moltiplicato per il numero di prove). Se una stima supera il suo tetto, F2a si ferma e lo dichiara, e decide il coordinatore prima della misura di F4 (DI-M3 punto 99 g). Il numero di realizzazioni o di prove (tabella N, `R`, `R_h`) si cambia solo con una versione nuova del protocollo prima di ogni misura (§15), con soglie e potenze ricalcolate dallo script. I test hanno etichetta `slow` ed esecuzione seriale nel run del gate; il `TIMEOUT` ctest si fissa dal run `tempo` prima del record e non si alza dopo.
