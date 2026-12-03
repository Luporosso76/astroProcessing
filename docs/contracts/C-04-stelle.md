# Contratto C-04: stelle, metriche PSF, G-NOISE-L, G-PSF, scoring per frame

Stadio: C-04 (registro, stadio `M3.entry`; `decided_by` ADR-09.b, riga 4117; testo §10.5, righe 1405-1419). Requisiti: F-REG-01 (riga 1853; registro riga 3194), G-NOISE-L «Rumore lineare» e G-PSF «PSF lineare e fondo fissato» (righe 3563, 3565). Archi: F-REG-01 `requires_all` F-IO-04, F-CAL-06.b, C-04 (righe 3740-3742); G-NOISE-L e G-PSF `requires_all` F-REG-01 (righe 4375, 4378); `G-NOISE-NL requires_all G-NOISE-L` (riga 4377). Testi del piano usati: §8.15 (righe 1190-1196), §10.1 (template), §10.16 C-15 campi 2, 3, 6, §11.11 (righe 1984, 1986), §13.2 famiglie 3 e 7 (righe 2049, 2053). Dipendenze fra contratti: [ADR-09.b](ADR-09-algoritmi.md) §b.1-§b.4, riga e; [ADR-03.b](ADR-03-pixel-maschere.md) §b.4, §b.13, §b.14; [ADR-17](ADR-17-varianza.md) (`.a`, «Sorgente della varianza degli input»; `.b` §b.4, §b.8); [ADR-06](ADR-06-budget-scheduler.md), «Estensione M3.e»; [BASE-confini](BASE-confini.md) §2.5, emendamento J; [ADR-07](ADR-07-cpu-simd.md). Dipendenze dal codice di M3.c: C4v (`variance_scope`), C6 (voce «saturazione valutata» del report della `.b`). Lacune decise: `docs/decisions/M3e-lacune.md` (L1-L18); decisioni del coordinatore sulle interfacce: `docs/decisions/M3-interfacce.md` del checkout principale, non ancora versionato (qui «DI-M3 punto N»), punti 4, 7, 8, 11, 14, 23, 27, 28, 29, 31, 38, 42, 48 b, 53, 61 d, 66, 71, 73, 77, 83 d, 87. Unità che lo implementano: M3.e, E2a-E12 di `plans/M3e.md`.

Ogni clausola è una **regola** (vincolo del prodotto, verificato dal test indicato), un **fatto** (con derivazione, fonte o comando che lo ricalcola) o un'**ipotesi** (dichiarata, con il test o il limite che la riguarda). I numeri marcati «(V)» li ricalcola `python3 -S tools/c04_numerics.py` e li confronta col letterale scritto nella riga che li dichiara, con tolleranza di mezza unità dell'ultima cifra (uscita ≠ 0 se un controllo non torna; la sezione è indicata fra parentesi).

Stato della scelta (ADR-09.b §b.1). Kernel di detection e famiglia del profilo restano due candidati ciascuno (§4); il confronto lo fanno E3a ed E3b con il protocollo e il criterio scritti qui. Il metodo nominato entra con un emendamento di una riga per scelta (§4.4), con review. Fino a quell'emendamento E4 accetta nella ricetta solo valori che lo stop `stars.kernel` o `stars.profile` rifiuta, e nessun codice di prodotto implementa un candidato.

Fuori da C-04, ognuno con motivo:

- **Deblending** di sorgenti sovrapposte (§10.5 campi 1 e 3; §13.4 riga 2076): i candidati vicini si marcano `overlapped`, non si separano.
- **PSF variabile sul campo** (§11.11 riga 1986; C-15 campo 3): G-PSF la rileva come `invalid` (§6.7), non la modella.
- **Ingressi `marginal`** (RGB da debayer, pile): dominio del nodo `independent` (L1, DI-M3 punto 7). Le misure sulla pila le fa M3.h con le funzioni pure di §1.3 (DI-M3 punti 23, 27).
- **Cosmici su frame singolo come operatore**: nessun nodo del registro; qui solo la regola di rigetto dei compatti (§6.2, L8).
- **Ottimizzazioni del campo 11** (ROI, downsampling, refine): fuori da P0 (§11).
- **Flag di evento** dello scoring (nuvole, satellite, trailing): nessun rilevatore definito (L10; §6.8).
- **X-Trans e CFA non Bayer**: stop `stars.cfa_pattern` (§2).
- **Residenza a blocchi**: L13; limite in §8 e nel report.

## 1. Problema matematico

### 1.1 Notazione e modello del dato

Coordinate pixel in base 0, centro del pixel sulle coordinate intere, nell'immagine così come entra nella misura, cioè dopo il crop dichiarato (DI-M3 punto 4, L11): il pixel `p = (p_x, p_y)` copre `[p_x − ½, p_x + ½) × [p_y − ½, p_y + ½)`. Sui CFA le coordinate sono in pixel nativi dell'immagine CFA dopo il crop (L2). `x_p` è il campione, `v_p` la varianza del piano, `C` la covarianza dei pixel (diagonale `diag(v)` per un ingresso `independent`).

Modello (ADR-09.b §b.2 riga e), per i pixel validi di uno stampo che contiene una sola sorgente:

```
x_p = b_p + F · P̄_p(θ) + ε_p ,   P̄_p(θ) = ∫_pixel(p) P(u − u₀; θ) du ,   ε ~ N(0, C)
```

con `P` normalizzato (`∫ P = 1`), `u₀ = (x₀, y₀)` il centro, `θ` i parametri di forma della famiglia (§1.2), `F` il flusso in unità dell'immagine (`adu`), `b_p` il fondo. Con il piano `observed_clamped` della calibrazione (ADR-17.a, riga 28) `v_p` è calcolato dal valore osservato: i pesi `1/v_p` dipendono dal rumore dello stesso pixel e i minimi quadrati pesati non sono la massima verosimiglianza (ipotesi violata in modo noto, L18; §3, §6.4).

### 1.2 Famiglie del profilo candidate

Forma comune: matrice di forma `M = [[A, B], [B, C₂]]` definita positiva (`A > 0`, `A·C₂ − B² > 0`), `Q(d) = A d_x² + 2B d_x d_y + C₂ d_y²`, `d = u − u₀`, `D = A·C₂ − B²`.

| Famiglia | `P(d)` | Parametri di forma | FWHM sull'asse `i` (`λ_i` autovalori di `M`) |
|---|---|---|---|
| `P-GAUSS` (Gaussiana ellittica) | `√D/(2π) · exp(−Q/2)` | `A, B, C₂` | `2·√(2 ln 2 / λ_i)` |
| `P-MOFFAT` (Moffat ellittica) | `(1 − γ)√D/π · (1 + γQ)^(−1/γ)`; per `γ = 0` il limite `√D/π · exp(−Q)` | `A, B, C₂, γ`, con `γ = 1/β ∈ [0; 2/3]` (`β ≥ 1,5`) | `2·√((2^γ − 1)/(γ λ_i))`; per `γ = 0`, `2·√(ln 2 / λ_i)` |

Fatto: le normalizzazioni sono gli integrali sul piano (Gaussiana: `2π/√D`; Moffat: `∫(1 + γQ)^(−1/γ) = π/((1 − γ)√D)` per `γ < 1`, che per `γ → 0` tende a `∫exp(−Q) = π/√D`). Con la parametrizzazione in `γ` il limite gaussiano `γ = 0` sta dentro il dominio chiuso: una stella gaussiana si fitta con `γ̂ = 0` senza bordo aperto (§6.3). Fuori da `γ = 0` resta un bias di modello su stelle gaussiane (§4.3, E3b). Per `γ ≤ 2⁻¹⁰` il fattore `(2^γ − 1)/γ` si calcola con lo sviluppo `ln 2·(1 + γ ln 2/2 + (γ ln 2)²/6 + (γ ln 2)³/24)`, errore relativo `≤ (γ ln 2)⁴/120 < 10⁻¹³`. Derivata rispetto a `γ` (Jacobiano di `pixel_profile_jacobian`): `∂ln P/∂γ = −1/(1 − γ) + L'(γ)` con `L(γ) = −log1p(γQ)/γ`; per `γQ ≥ 2⁻¹⁰` si usa la forma diretta `L' = log1p(γQ)/γ² − Q/(γ(1 + γQ))`, la cui cancellazione costa un errore relativo `≤ 4u/(γQ) ≤ 2⁻⁴¹`; per `γQ < 2⁻¹⁰` la serie `L' = Q²/2 − 2γQ³/3 + 3γ²Q⁴/4 − 4γ³Q⁵/5`, resto alterno `≤ 5γ⁴Q⁶/6`, errore relativo `≤ (5/3)(γQ)⁴ < 2⁻³⁹`; verificata in T-M3E-PRF-01.

Parametri del fit di una stella: `(x₀, y₀, F, b, A, B, C₂)` con `P-GAUSS` (7), più `γ` con `P-MOFFAT` (8 = `p_max` di ADR-06). `b` è il fondo locale costante dello stampo, libero (L4 = B).

### 1.3 Grandezze stimate e funzioni pure esportate

Il nodo `stars.detect` produce, per un light calibrato: lista stelle (`astro.stars.v1`), scoring per frame (`astro.stars.score.v1`), PSF del frame con fondo fissato (`astro.psf.v1`, G-PSF), esito del controllo del modello di rumore (`astro.noise_linear.v1`, G-NOISE-L), report JSON e testo (`astro.stars.report.v1`). Catena (E9): fondo, passo 1 → detection, passo 1 → fondo, passo 2 con la maschera delle sorgenti → detection, passo 2 → G-NOISE-L → fit → metriche → G-PSF → scoring (§6; M2 di L4, §4.5).

Funzioni pure esportate (un header pubblico per unità; nessuna seconda implementazione nei consumatori; DI-M3 punti 23, 27, 29, 38, 48 b). La covarianza dei pixel è un argomento: **diagonale** (piano di varianza) oppure **fattore** `G` con `C = GᵀG` (righe di sensibilità per riferimento, ADR-17.b §b.4), restrizione ai pixel richiesti.

| Funzione | Ingressi | Uscita | Dominio | Unità |
|---|---|---|---|---|
| `background_value` | campioni, maschera di esclusione (bit d'invalidità, più una maschera di sorgenti se il chiamante la dà), griglia | mappa del fondo (§6.1) | ogni immagine lineare, `marginal` compresa; nessuna covarianza (DI-M3 punto 29) | E5 |
| `background_uncertainty` | mappa, covarianza | varianza per nodo e per pixel `wᵀCw` (§6.1) | come sopra, con covarianza fornita | E5 |
| `noise_linear_check` | campioni, maschera di esclusione, maschera delle sorgenti dilatata, mappa, covarianza, `t_obs` (§6.5) | esito G-NOISE-L tipizzato | covarianza fornita; `not_evaluable` altrimenti | E5 |
| `detect` | campioni, invalidità, mappa, covarianza, parametri di §2.2 | candidati (§6.2) | lineare, covarianza fornita | E6 |
| `pixel_profile`, `pixel_profile_jacobian` | famiglia, parametri, pixel | `P̄_p(θ)` e `∂P̄_p/∂(x₀, y₀, A, B, C₂[, γ])` | dominio dei parametri di §6.3 | E7a |
| `fit_star` | stampo (campioni, validità), covarianza dello stampo, valori iniziali, famiglia | parametri, covarianza, χ² e suo atteso, esito (§6.3) | come sopra | E7a |
| `star_metrics` | risultato del fit, esito G-NOISE-L, esito radiometrico, scala | metriche di §6.6 | — | E7b |
| `frame_psf` | stelle con i loro fit, campioni, maschera di esclusione del passo 2 (per la mappa di G-PSF, §6.7), covarianza, famiglia | esito G-PSF e artefatto (§6.7) | come sopra | E8 |

## 2. Dominio, unità e prerequisiti

### 2.1 Ingresso del nodo

Due ruoli (ADR-06, «Estensione M3.e», «Ingresso»): `light`, un FITS `.b` mono o CFA Bayer con `phase = calibrated`, `lin = linear`, `unit = adu`, `variance` presente con `variance_scope = independent` (tipo di C4v di M3.c); `report`, il report JSON della `.b` (formato `json` di BASE §2.5, emendamento J), letto con la serializzazione di C6 di M3.c (DI-M3 punti 61 d, 87 h), con la voce «saturazione valutata» del ruolo `light` (DI-M3 punto 15) e i campi di ADR-17.a `shot_estimator` e `conversion_gain_e_per_adu` del light (`ADR-17-varianza.md`, righe 18, 28, 63).

Regola: il preflight esegue i controlli seguenti in quest'ordine. Il primo che fallisce ferma il job con il suo codice, 0 calcoli (contatore del `fault_injector` a 0) e nessun artefatto (T-M3E-DOM-01). I controlli 1-6 e 9 si leggono dagli header del light, prima del piano di memoria (il 9 dopo il 6); 7-8 dopo il piano, la prenotazione e la lettura verificata del report, prima di ogni calcolo (ADR-06, «Stop»). I parametri della ricetta si controllano alla creazione del nodo (§2.2), prima di tutto.

| # | Condizione | Categoria | Codice | Fonte |
|---|---|---|---|---|
| 1 | `lin` diverso da `linear` (o assente) | `incompatible` | `op.linear_ancestor_missing` | `require_operation_allowed(linear_ancestor_required, …)`, ADR-03.b §b.14 |
| 2 | Fase diversa da `calibrated` (anche assente, `raw`, `prestacked`) | `incompatible` | `stars.phase` | §2.1 |
| 3 | `variance` assente | `metadata_missing` | `stars.variance_absent` | ADR-09.b riga e |
| 4 | `variance` presente, `variance_scope` assente | `metadata_missing` | `var.scope_unknown_input` | DI-M3 punto 16 |
| 5 | `variance_scope = marginal` | `unsupported` | `var.marginal_input` | ADR-17.b §b.8, L1 |
| 6a | `layout` diverso da `mono` e `cfa` (`rgb`, `multi_plane`) | `unsupported` | `stars.layout` | L1, ADR-17.b §b.13 |
| 6b | `cfa` non Bayer 2×2 | `unsupported` | `stars.cfa_pattern` | L2 |
| 6c | `unit` diversa da `adu` | `incompatible` | `stars.unit` | §6.5 (`t_obs`) |
| 6d | `require_measure_ready` con l'insieme geometrico (§2.3) | `incompatible` | `measure.limit_blocked` (codici nel contesto) | ADR-03.b §b.13, L12 |
| 7 | Voce «saturazione valutata» del ruolo `light` assente o `false` | `metadata_missing` | `stars.saturation_not_evaluated` | L7 |
| 8 | `shot_estimator` assente o diverso da `observed_clamped` (il solo valore che ADR-17.a definisce); `conversion_gain_e_per_adu` assente o ≤ 0 | `metadata_missing` | `stars.noise_model_missing` | §6.5, ADR-17.a |
| 9 | Light CFA senza `cfa_fit_channel` nella ricetta (il contrario è già fermato alla creazione del nodo, §2.2) | `metadata_missing` | `stars.param.cfa_fit_channel` | L2 |

Gli stop di integrità e di risorse della base (OB-11, budget di ADR-06, ambiente FP di ADR-07) restano quelli della base, nella loro posizione.

- **Calibrazione parziale o senza master** (§10.5 campo 2): ammessa; i codici `calib.*` passano dall'insieme geometrico e decidono l'insieme radiometrico (§2.3).
- **Pixel scale** (F-IO-04): opzionale. Con scala dichiarata nei metadati, le grandezze angolari si aggiungono in arcosecondi; senza, solo pixel. Nessuna scala si stima.
- **Piano esatto delle fixture**: il job accetta solo `observed_clamped`. Le varianti di E2a con piano esatto passano dalle funzioni pure di §1.3 con `t_obs = 0` (§6.5); nessun valore nuovo di `shot_estimator`.

### 2.2 Ricetta

Ogni parametro è obbligatorio e senza default: assente → `metadata_missing`, `stars.param.<nome>`; fuori dominio → `invalid_input`, stesso codice; nessun nodo (T-M3E-NODE-01). I parametri entrano nella chiave del nodo con operatore `stars.detect` e la sua versione.

Unità nel percorso CFA (L2 = D, §6.9): «griglia» = superpixel 2×2; «nativi» = pixel dell'immagine CFA dopo il crop; «canale» = pixel del sottoreticolo del canale del fit. Su mono le tre coincidono coi pixel dell'immagine.

| Parametro | Tipo e dominio | Uso | Unità con CFA |
|---|---|---|---|
| `threshold_sigma` | reale, `ν ∈ [3, 1000]` | soglia di significatività sul filtrato (§6.2) | — |
| `kernel` | il kernel nominato (§4.4); un altro valore → `unsupported`, `stars.kernel` | §6.2 | — |
| `kernel_radius_px` | intero `r_k ∈ [1, 16]` | supporto del kernel; `stars_kernel_radius` di ADR-06 | griglia |
| `profile` | la famiglia nominata (§4.4); un'altra → `unsupported`, `stars.profile` | §6.3 | — |
| `stamp_side_px` | intero dispari `m ∈ [7, 63]` | stampo del fit; `stars_stamp_side` | canale |
| `edge_margin_px` | intero; mono `≥ max(r_k, (m − 1)/2)`; CFA `≥ max(2r_k, m)` | margine ai bordi (§6.2); garantisce che lo stampo di ogni stella non `edge` stia nell'immagine (§6.3, §6.9) | nativi |
| `min_separation_px` | reale `> 0` | separazione minima fra àncore (§6.2) | nativi |
| `bkg_cell_px` | intero `c ∈ [32, 1024]` | lato della cella del fondo; `stars_bkg_cell` | griglia (anche per la mappa del canale: pixel del canale) |
| `mask_dilation_px` | intero `∈ [0, 32]` | dilatazione della maschera delle sorgenti (§6.1, §6.5) | griglia |
| `min_fwhm_px` | reale, `1 ≤ min_fwhm_px ≤ (m − 1)/4` | regola dei compatti (§6.2), limite inferiore della FWHM e valore iniziale nel fit (§6.3) | nativi (sui superpixel la regola usa `min_fwhm_px/2`) |
| `min_valid_pixels` | intero `≥ 3·p` (`p` parametri della famiglia), `≤ m²` | minimo di pixel validi dello stampo | canale |
| `hfd_radius_px` | reale `∈ [1, (m − 1)/2]` mono, `∈ [1, m − 1]` CFA | raggio dell'HFD (§6.6) | nativi |
| `max_candidates` | intero `N_c ≥ 1` | tetto dei candidati per passo (DI-M3 punto 73); `stars_candidates` di ADR-06 | — |
| `cfa_fit_channel` | `R`, `Gr`, `Gb`, `B`; la sua presenza dichiara una ricetta CFA; su un light mono → `invalid_input`, `stars.param.cfa_fit_channel_unused` | canale del fit (L2 = D) | — |
| `undersampled_fwhm_px` | reale `≥ 2`; obbligatorio con `cfa_fit_channel`, vietato senza (`stars.param.undersampled_fwhm_px_unused`) | astensione `stars.undersampled` (L2) | nativi |
| `simd` | come ADR-07 | percorso nel `backend` del nodo (L14) | — |

I domini che legano più parametri (`edge_margin_px`, `min_fwhm_px`, `hfd_radius_px` con `m` e `r_k`) si controllano alla creazione del nodo con la variante (mono o CFA) dichiarata dalla presenza di `cfa_fit_channel`.

### 2.3 Insiemi `measure_acceptance` (L12)

Regola (ADR-03.b §b.13, «Misure di C-04»): due insiemi, applicati dopo `linear_ancestor_required` (controllo 1).

- **Geometrico** (detection, centroide, covarianza del centroide, FWHM, HFD, componenti di forma ed eccentricità, scoring, G-PSF): accetta `calib.omitted.dark_subtraction`, `calib.omitted.bias_subtraction`, `calib.omitted.dark_flat_subtraction`, `calib.omitted.flat_bias_subtraction`, `calib.omitted.flat_normalization`, `calib.omitted.flat_division`, `calib.offset.known_not_removed`, `calib.offset.unknown`, `calib.assumption.h_dprime`, `calib.assumption.flat_thermal`, `calib.assumption.decoder_black`. Blocca ogni altro codice, in particolare `history.unknown`, `linearity.nonlinear`, `linearity.unknown`, `variance.absent`, `variance.scope_unknown`, `variance.marginal`, `variance.fixed_weight_approximation`, `samples.interpolated` (controllo 6d; i codici derivati di varianza e linearità li fermano già i controlli 1-5).
- **Radiometrico** (SNR; flusso come misura radiometrica): il geometrico meno `calib.omitted.flat_division`, `calib.omitted.dark_subtraction`, `calib.offset.unknown`. Non ferma il nodo: con un codice bloccante l'SNR è assente con motivo `radiometric_blocked` e i codici nel campo `radiometric_status` di ogni documento; il flusso `F` resta pubblicato come parametro del modello, marcato non radiometrico (§7.1). T-M3E-MEAS-01.

## 3. Ipotesi e limiti

- **H-PT (sorgenti puntiformi non risolte, PSF localmente costante nello stampo)**, §10.5 campo 3. Su galassie, stelle doppie strette e PSF fortemente variabile il fit non stima la stella.
- **H-BKG (fondo liscio)**: nello stampo il fondo è costante (fit) e su una cella è descritto dalla mappa bilineare (§6.1) entro l'errore di stima della mappa. La nebulosità estesa viola H-BKG: limite di affidabilità del campo 3, caratterizzato da T-M3E-NEB-01 (classe C), non conteggiato come falso positivo del rumore.
- **H-IND (rumore gaussiano indipendente col piano dichiarato)**: verificata da G-NOISE-L (§6.5) sul fondo; non sulle stelle.
- **H-CLAMP (piano `observed_clamped`)**: `t = 1/(g·√v)` (inverso del rumore in elettroni del pixel), in media quadratica sui pixel di fondo usati, `≤ t_max = 0,4` (§6.5). Bias dei minimi quadrati pesati derivato in E2c(4); margine P in E1 (L18).
- **H-FWHM (dominio delle FWHM)**: il prodotto ammette FWHM `∈ [1; 31]` px su mono e `∈ [2; 62]` pixel nativi su CFA; la ricetta lo restringe a `[min_fwhm_px, F_max]`, `F_max = (m − 1)/2` mono e `m − 1` CFA (§6.3). Estremi, ciascuno con test (T-M3E-FIT-01, T-M3E-CFA-02, T-M3E-PSF-01): **sottocampionato**, mono `1 ≤ FWHM < 2` px: fit regolare (modello integrato sul pixel esatto, quadratura verificata a 1 px, `σ_CR` valido), flag `undersampled_regime` nella lista; CFA sotto `undersampled_fwhm_px` (`≥ 2`): astensione `undersampled`; sotto `min_fwhm_px`: regola dei compatti o `bound_reached`. **Molto sovracampionato**, FWHM maggiore `> (m − 1)/6` mono, `> (m − 1)/3` CFA: lo stampo del fit copre meno di `±3·FWHM`; fit regolare con informazione delle ali persa (la `σ` lo riflette), flag `wings_truncated`; G-PSF usa il proprio stampo `2⌈3·F_med⌉ + 1`, che copre `±3·FWHM` fino a `F_max` (§6.7), quindi è valido su tutto il dominio (tabella di §4.5, da 1 a 31 px); oltre `F_max` `fit_failed`, `bound_reached`. Il flag `undersampled_regime` lo decide la FWHM minore, `wings_truncated` la FWHM maggiore. La detection con `r_k ≤ 16` ha un kernel più stretto delle stelle molto larghe: efficienza minore, già nel riferimento di C04-01, calcolato col kernel della ricetta.
- **H-CROWD (affollamento)**: densità massima del dominio: frazione `ε_b,max = 0,05` dei pixel di ogni cella del fondo coperti da sorgenti (rilevate o no); il dominio delle soglie P di §9 ammette vicini a distanza ≥ `2·FWHM` con flusso ≤ a quello della stella; oltre, la stella si marca `overlapped` (§6.2) ed esce da G-PSF; le sue metriche restano pubblicate con il flag.
- **H-SRC (sorgenti sotto soglia nel fondo)**: frazione `ε_u` dei pixel usati da G-NOISE-L con eccesso da sorgenti non rilevate `≤ ε_max = 0,01`; nella mappa del passo 2 la stessa frazione (§6.1, §6.5). La popolazione non si stima dal frame: limite del dominio.
- **Non affidabile**: campi affollati oltre H-CROWD; stelle sature (escluse, §6.2); cosmici estesi (tre o più pixel allineati) e stelle con FWHM sotto `min_fwhm_px`, che la regola dei compatti mette dalla parte sbagliata; con `min_fwhm_px < 1,2` (sui superpixel CFA: `< 2,4`) i cosmici di due pixel di uguale ampiezza non si rigettano (§6.2); stelle CFA sotto `undersampled_fwhm_px` (astensione).

## 4. Alternative e scelta

### 4.1 Candidati (L3 = A)

| Sigla | Oggetto | Definizione |
|---|---|---|
| `K-BIN` | kernel di detection | Kernel binomiale separabile di ordine `2r_k`: `k(d) = C(2r_k, r_k + d_x)·C(2r_k, r_k + d_y)`, `|d_x|, |d_y| ≤ r_k`. Approssimazione discreta della Gaussiana di varianza `r_k/2` per asse (FWHM ≈ `2,3548·√(r_k/2)`). Pesi 1D interi; il peso 2D è il prodotto arrotondato in f64, esatto per `r_k ≤ 14` (`C(28, 14)² < 2^53`), e `k(d)²` esatto per `r_k ≤ 7`; oltre, l'arrotondamento della tabella entra nel bound di T-M3E-DET-01 (regola I) |
| `K-HAT` | kernel di detection | Cappello circolare: `k(d) = 1` per `d_x² + d_y² ≤ r_k²`, altrimenti 0 |
| `P-GAUSS` | famiglia del profilo | §1.2 |
| `P-MOFFAT` | famiglia del profilo | §1.2, `γ = 1/β ∈ [0; 2/3]` |

Il kernel gaussiano «di larghezza dichiarata» di L3 è `K-BIN`: la Gaussiana campionata richiederebbe `exp` nel calcolo dei pesi, il binomiale ha pesi interi e lo stesso limite (teorema del limite centrale per la somma di `2r_k` variabili di Bernoulli). Filtro matched sull'intera PSF e deblending (§10.5 campo 4) sono fuori: il primo richiede la PSF prima della detection, il secondo non è P0.

### 4.2 Confronto dei kernel (E3a)

Fissato prima del confronto (ADR-09.b §b.1):

- **Fixture di sviluppo**: generatore di E2a con seed disgiunti dal gate (registro dei seed in E1), stelle isolate `P-GAUSS` e `P-MOFFAT` (`β ∈ {2,5; 4}`), FWHM `∈ {2; 3; 5}` px, SNR integrato `∈ {5; 7; 10; 15; 25}`, piano esatto; campi di solo rumore per la soglia.
- **Larghezza per candidato**: per ogni FWHM della griglia, `r_k` intero che minimizza `|FWHM_kernel − FWHM_stella|` (per `K-HAT` `FWHM_kernel = 2r_k`).
- **Soglia comune**: per ogni candidato e larghezza, la `ν` che dà lo stesso `E[N_comp]` per area (riferimento di E2c(1), §9.3) pari a `10⁻⁴` componenti per pixel interno.
- **Metrica**: completezza secondo la definizione operativa (§9.1) per SNR, a soglia comune.
- **Criterio**: vince il candidato con la completezza media più alta sulla griglia (SNR × FWHM × famiglia, pesi uguali); a parità entro l'errore Monte Carlo (due errori standard), `K-BIN` per la varianza del filtrato meno sensibile ai bordi del supporto. Nessun altro criterio.

### 4.3 Confronto delle famiglie (E3b)

- **Fixture di sviluppo**: stelle isolate generate con `P-GAUSS` e con `P-MOFFAT` (`β ∈ {2; 3; 4,765}`, cioè `γ ∈ {0,5; 0,333; 0,2099}`), FWHM `∈ {2; 3; 5}` px, ellitticità `∈ {0; 0,2}`, SNR `∈ {20; 50; 200}`, piano esatto.
- **Dominio dei parametri** del prototipo: quello di §6.3 (`γ ∈ [0; 2/3]` per `P-MOFFAT`, limite gaussiano compreso; arresto in `γ = 0` regolare).
- **Metrica**: per ogni famiglia fittata e ogni configurazione, frazione `f_fail` delle stelle con `fit_failed` (qualunque motivo, `bound_reached` compreso) e, sulle stelle convergenti, rapporto `RMSE/σ_CR` di FWHM equivalente, `e₁`, `e₂` (§6.6) e centroide, con `σ_CR` dell'oracle di E2b **del modello vero della fixture**; bias di modello derivato (fit della famiglia sbagliata sul profilo vero senza rumore).
- **Criterio**: è esclusa una famiglia con `f_fail > 0,01` in una configurazione o con bias di modello oltre `0,75·σ_CR` (stesso limite di §9.4); fra le rimaste vince quella col massimo, su configurazioni e metriche, di `RMSE/σ_CR` più piccolo. Se nessuna resta, il gate della funzione resta FAIL e decide il coordinatore (`plans/M3e.md` §11). Il record riporta `f_fail` per configurazione e motivo.

### 4.4 Nomina

Emendamento di questa sezione, una riga per scelta, dopo il commit del protocollo E1 e del record del confronto (`docs/evidence/M3e-E3a.md`, `M3e-E3b.md`): «Kernel P0: `<sigla>`; famiglia P0: `<sigla>`». Gli altri candidati restano fuori da P0.

### 4.5 Fondo ed esclusione delle sorgenti (L4 = M2; DI-M3 punto 87 a)

La condizione di M1 (punto 71) è stata verificata prima di scrivere il contratto e non regge. Fatto (V, `psfbkg`): per una stella gaussiana di FWHM 3 px con fondo tenuto fisso e rumore di fondo, uno spostamento del fondo `Δb` produce sulla larghezza un bias di `4,63·(Δb/σ)` volte il suo `σ_CR` (flusso: `6,55·(Δb/σ)`); nel fit congiunto di `N` stelle uguali il rapporto cresce come `√N`. Con M1 alla densità massima `ε_b,max = 0,05` di H-CROWD la mediana si sposta di `Φ⁻¹(1/(2(1 − ε)))·σ = 0,06601σ` (V, `costanti`), e il bias di forma resta sotto `0,5·σ_CR` solo fino a 2 stelle. Con M2 la contaminazione residua è quella delle sorgenti non rilevate, `ε_u ≤ 0,01` (H-SRC): `Δb = 0,01266σ`.

**Fondo in G-PSF** (DI-M3 punto 87 b e suo complemento). Con il fondo tenuto fisso il bias di forma da `Δb` è sistematico, uguale per ogni stella, mentre `σ_CR` cala come `1/√N`: un tetto sul rapporto limita le stelle proprio dove il campionamento è migliore, e aggiungere stelle «peggiora» il rapporto senza peggiorare la stima. Opzioni valutate, con i numeri sulla griglia delle FWHM 2, 3, 4, 5, 8, 12, 16 px e sui tre profili (V, `psfgrid`; stella isolata, rumore di fondo, stampo di semilato `min(31, ⌈3·FWHM⌉)`, peggiore fra tre posizioni rispetto ai nodi e fra `c = 32` e `c = 64`):

- (a) **stampo e regione del fondo scalati con la FWHM**: da soli non tolgono il bias di un `Δb` costante, che non dipende dallo stampo (stesso rapporto con stampi 15, 31, 63 a FWHM 3 px); servono a (b), perché allontanano i nodi del fondo dallo stampo;
- (b) **offset di fondo libero per stella** (`β_i`, sopra la mappa) nel fit congiunto: assorbe esattamente la parte costante dell'errore della mappa sullo stampo, quindi tutto lo spostamento di H-SRC; resta la parte non costante (variazione bilineare fra nodi), che con i nodi più lontani dello stampo è piccola e si maggiora dai limiti dell'errore di nodo. Costo in varianza: `κ` = rapporto delle `σ` di forma con e senza offset. Un offset **comune** a tutte le stelle non assorbe le differenze fra nodi: scartato. Un **piano** per stella senza mappa lascia la curvatura del fondo, maggiorabile solo dalle differenze seconde dei nodi rumorosi: bound più largo (per `P-GAUSS`, FWHM 8 px, `c = 64`: `0,40` contro `0,22` per stella): scartato;
- (c) **correzione analitica del flusso delle ali**: con M2 le ali della stella stanno nella maschera dilatata e lo spostamento viene dalle sorgenti non rilevate (H-SRC), la cui popolazione non si conosce: non correggibile per via analitica; scartata.

**Scelta: (a) + (b)** (§6.7). Stampo di G-PSF `m_psf = 2⌈3·F_med⌉ + 1` (`F_med` mediana di §6 della FWHM maggiore delle stelle ammesse), che cresce con la FWHM fino a `3m − 2` per `F_med = F_max`, indipendente dallo stampo del fit (strada (i) del complemento: copre tutto il dominio di H-FWHM; costo in ADR-06, `T_psf` e `T_bkg`). Mappa del fondo di G-PSF con celle di lato `c_psf = max(c, 2·m_psf)`. Offset `β_i` libero per stella. Errore dei nodi diviso in due parti: la parte statistica (deviazione della mediana) entra come **varianza** nella covarianza pubblicata; lo spostamento di H-SRC, positivo su ogni nodo e di ampiezza ignota, è il solo termine **sistematico**, `σ_sys`, pubblicato separato. Nessun prefisso: tutte le stelle ammesse sono utilizzabili. Su tutto il dominio delle FWHM vale `κ ≤ 1,3` e G-PSF dà un esito valido con almeno `2·N_PSF_MIN = 10` stelle ammesse.

Tabella (V, `psfgrid`; stella isolata, rumore di fondo, stampo `2⌈3·FWHM⌉ + 1`, peggiore fra tre posizioni rispetto ai nodi e fra `c = 32` e `c = 64`; FWHM da 1 px, estremo inferiore, a 31 px, estremo superiore con `m = 63`): «prima» = fondo fisso col prefisso di bias `≤ 0,5·σ_CR`; «dopo» = la scelta, con tutte le stelle ammesse. `κ` = rapporto delle `σ` di forma con e senza offset; `σ_sys/σ_stat` con 100 stelle (il termine sistematico non cala con `N`: con una stella vale un decimo, cioè al più `0,10`); `σ_map/σ_stat` = contributo della varianza dei nodi alla `σ` di forma di una stella.

| Profilo | Grandezza | 1 px | 2 px | 3 px | 4 px | 5 px | 8 px | 12 px | 16 px | 31 px |
|---|---|---|---|---|---|---|---|---|---|---|
| `P-GAUSS` | prima: stelle utilizzabili `N*` | 300 | 149 | 72 | 41 | 27 | 10 | 4 | 2 | 0 |
| `P-GAUSS` | dopo: costo `κ` sulla σ di forma | 1,06 | 1,03 | 1,03 | 1,03 | 1,03 | 1,03 | 1,03 | 1,03 | 1,03 |
| `P-GAUSS` | dopo: `σ_sys/σ_stat` con 100 stelle | 0,02 | 0,05 | 0,08 | 0,11 | 0,14 | 0,22 | 0,32 | 0,43 | 0,83 |
| `P-GAUSS` | dopo: `σ_map/σ_stat` per stella | 0,006 | 0,016 | 0,024 | 0,024 | 0,024 | 0,024 | 0,024 | 0,024 | 0,024 |
| `P-MOFFAT`, β = 2,5 | prima: stelle utilizzabili `N*` | 131 | 57 | 28 | 16 | 10 | 4 | 1 | 1 | 0 |
| `P-MOFFAT`, β = 2,5 | dopo: costo `κ` sulla σ di forma | 1,18 | 1,10 | 1,10 | 1,10 | 1,10 | 1,10 | 1,10 | 1,10 | 1,10 |
| `P-MOFFAT`, β = 2,5 | dopo: `σ_sys/σ_stat` con 100 stelle | 0,02 | 0,06 | 0,10 | 0,13 | 0,17 | 0,26 | 0,39 | 0,52 | 1,00 |
| `P-MOFFAT`, β = 2,5 | dopo: `σ_map/σ_stat` per stella | 0,007 | 0,020 | 0,029 | 0,029 | 0,029 | 0,029 | 0,029 | 0,029 | 0,029 |
| `P-MOFFAT`, β = 4,765 | prima: stelle utilizzabili `N*` | 198 | 91 | 44 | 25 | 16 | 6 | 2 | 1 | 0 |
| `P-MOFFAT`, β = 4,765 | dopo: costo `κ` sulla σ di forma | 1,10 | 1,06 | 1,06 | 1,06 | 1,06 | 1,06 | 1,06 | 1,06 | 1,06 |
| `P-MOFFAT`, β = 4,765 | dopo: `σ_sys/σ_stat` con 100 stelle | 0,02 | 0,05 | 0,10 | 0,13 | 0,16 | 0,25 | 0,37 | 0,49 | 0,95 |
| `P-MOFFAT`, β = 4,765 | dopo: `σ_map/σ_stat` per stella | 0,007 | 0,019 | 0,027 | 0,027 | 0,027 | 0,027 | 0,027 | 0,027 | 0,027 |

Fatto (V, `psfgrid`): con una stella `σ_sys ≤ 0,10·σ_stat` su tutta la griglia; `κ ≤ 1,3` con il massimo `1,18` a FWHM 1 px (Moffat, β = 2,5).

M2 cambia solo la catena di E9 e la funzione del fondo di E5, che riceve la maschera di esclusione dal chiamante (L4); il vincolo del punto 29 resta: il valore del fondo usa solo campioni e maschera di esclusione, senza covarianza. Effetto su ADR-06: nessun piano in più (la maschera del passo 1 sta nel piano di `S` byte di `G_n`; la mappa di G-PSF, con celle non più piccole di `c`, sovrascrive quella del passo 2; §8); lo stampo di G-PSF fino a `3m − 2` porta `T_psf = 8·(3m − 2)²·(5 + 2p_max)` e `T_bkg = 16·max(c, 2(3m − 2))²`, la mappa pubblicata il termine `MSK` (emendamento di ADR-06, «Estensione M3.e»).

## 5. Riferimenti indipendenti e stato

Nessuno dei testi è stato riletto in questa unità; i numeri usati sono derivati qui e ricalcolati da `tools/c04_numerics.py`. Lettura prima del gate: E3a, E3b, E2c.

- Detection e fit di profili: P. B. Stetson, «DAOPHOT: A computer program for crowded-field stellar photometry», *PASP* 99, 191, 1987. Profilo: A. F. J. Moffat, «A theoretical investigation of focal stellar images in the photographic emulsion…», *A&A* 3, 455, 1969.
- Limite di Cramér–Rao per immagini stellari: I. R. King, «Accuracy of measurement of star images on a pixel array», *PASP* 95, 163, 1983; R. A. Mendez, J. F. Silva, R. Lobos, «Analysis of the Cramér–Rao bound in the joint estimation of astrometry and photometry», *PASP* 125, 580, 2013. Rao 1945, Cramér 1946 come ADR-09.b §b.8.
- Caratteristica di Eulero dei campi gaussiani: R. J. Adler, *The Geometry of Random Fields*, Wiley 1981; R. J. Adler, J. E. Taylor, *Random Fields and Geometry*, Springer 2007; K. J. Worsley, «The geometry of random images», *Chance* 9(1), 1996.
- Statistiche robuste: F. R. Hampel, «The influence curve and its role in robust estimation», *JASA* 69, 383, 1974; P. J. Rousseeuw, C. Croux, «Alternatives to the median absolute deviation», *JASA* 88, 1273, 1993. Hoeffding 1963 e Clopper–Pearson 1934 come ADR-09.b §b.8.
- Minimi quadrati non lineari: D. W. Marquardt, «An algorithm for least-squares estimation of nonlinear parameters», *SIAM J. Appl. Math.* 11, 431, 1963; QR e condizionamento: Higham 2002, cap. 19-20 (EQ). Quadratura: L. N. Trefethen, «Is Gauss quadrature better than Clenshaw–Curtis?», *SIAM Review* 50(1), 67, 2008 (teorema 4.5, bound per funzioni analitiche nell'ellisse di Bernstein).

Nessuna derivazione da software esistente (NC-15, DEC-02). **Brevetti** (regola «Uso commerciale» di `AGENTS.md`): ricerca su Google Patents con «star detection astronomical image matched filter threshold connected components centroid PSF fitting». Risultati pertinenti: WO2017025970A1 (sorgenti a emissione variabile in sequenze con PSF diverse), CN102903105A (estrazione di stelle da carte stellari per soglia e accrescimento di regioni), US8218013B1 (sensore stellare per satelliti di osservazione terrestre): nessuno rivendica la combinazione di §6 (filtro a pesi fissi con varianza dal piano, componenti, fit pesato di una famiglia dichiarata, controllo del piano per MAD con soglia di Hoeffding). Gli elementi di §6 sono pubblicati prima del 2006 (Stetson 1987, Moffat 1969, Marquardt 1963, Hampel 1974, Hoeffding 1963). La ricerca è un solo interrogativo e non è esaustiva: si ripete al Gate M3.e con le parole chiave di ciascun passo (§15, questione 5).

## 6. Numerica, stabilità e varianza

Aritmetica f64, ordine delle operazioni fissato, ambiente FP di ADR-07. Funzioni trascendenti: `sqrt` IEEE; `exp` e `log1p` (famiglia `log`) correttamente arrotondate dalla base, `third_party/core-math/` adottata dall'unità K2a di M3.k (DI-M3 punti 42, 66, 87 g): E7a ed E8 si fondono dopo K2a; nessuna funzione di libreria senza arrotondamento corretto. La Moffat si valuta come `exp(−log1p(γQ)/γ)` per `γ > 0`, `exp(−Q)` per `γ = 0`.

**Mediana** (regola del progetto, ADR-16.a §6, DI-M3 punto 83 d): elemento centrale con `n` dispari; con `n` pari somma dei due centrali arrotondata in f64 e metà esatta; somma non finita → `numeric`, `stars.median_sum`. Vale per i nodi del fondo, i centri di cella di G-NOISE-L, le mediane dello scoring e `σ_b` di G-PSF. Eccezione dichiarata: la MAD di G-NOISE-L usa l'elemento di rango `⌈n/2⌉` (mediana inferiore), perché l'equivalenza fra `T` e il conteggio binomiale di §6.5 vale per una statistica d'ordine. Costanti scritte a 17 cifre e ricalcolate da (V).

### 6.1 Funzione Φ e fondo

**Φ del prodotto** (G-NOISE-L, regola dei compatti). `Φ(x) = ½ + ½·erf(x/√2)` per `|x| ≤ 4`, con `erf(z) = (2/√π) Σ_{n≥0} t_n/(2n + 1)`, `t_0 = z`, `t_{n+1} = −t_n·z²/(n + 1)`, somma in ordine crescente di `n` fino al primo `|t_n| ≤ 2⁻⁶⁰` compreso; costanti `2/√π = 1.1283791670955126`, `1/√2 = 0.7071067811865476`. Solo `+ − × ÷` in ordine fissato: risultato funzione dei soli operandi, riprodotto con tolleranza 0 da un oracle razionale che arrotonda ogni operazione come IEEE (classe E). Bound analitico rispetto a `Φ` vero (classe D): con `N` il numero di termini sommati, `|Φ_prodotto(x) − Φ(x)| ≤ B(x) = (1/√π)·(2⁻⁶⁰ + γ_{4N+6}·Σ_{n≤N}|t_n|/(2n + 1)) + 2u + u·(½ + 2|x|φ(x))`, `γ_k = ku/(1 − ku)`, `u = 2⁻⁵³`: il primo addendo è il resto della serie alterna (termini decrescenti dopo l'arresto), il secondo l'arrotondamento di ogni termine (al più `3n + 1` operazioni) e della somma (Higham 2002, §3), il terzo le due operazioni finali, il quarto l'arrotondamento delle costanti `2/√π` (relativo `≤ u` su `½·erf`) e `1/√2` col prodotto `x·(1/√2)` (relativo `≤ 2u` sull'argomento, cioè `≤ 2u|x|φ(x)` su `Φ`). Fatto (V, `phi`): `max_x B(x) = 7,2·10⁻¹²` su `[−4, 4]`. Un argomento fuori da `[−4, 4]` è un bug (`ASTRO_ASSERT`): i domini di §6.2 e §6.5 non lo raggiungono. Prova: T-M3E-PHI-01.

**Griglia.** Sulla griglia di detection (pixel nativi per mono, superpixel per CFA, §6.9) di lato `W_d × H_d`: `K_x = ⌈W_d/c⌉` celle per asse con confini `⌊i·W_d/K_x⌋`, `i = 0…K_x` (lati `≤ c`), idem per `y`. Nodo della cella = centro del rettangolo, `((x_0 + x_1 − 1)/2, (y_0 + y_1 − 1)/2)`.

**Valore** (`background_value`). Per cella: mediana (regola del progetto, sopra) dei campioni non esclusi; nodo **valutabile** se `n ≥ N_NODE_MIN = 512`, altrimenti `not_evaluable` con motivo `too_few_samples` e conteggio. Valore nel pixel: interpolazione bilineare dei quattro nodi che lo racchiudono, con estrapolazione lineare dai due nodi più vicini oltre la prima e l'ultima fila di nodi (esatta sui piani); con una sola fila di nodi su un asse, costante su quell'asse. Formula in quest'ordine: `u = (p_x − X_0)/(X_1 − X_0)`, `w` idem; `b_0 = b_00 + u·(b_10 − b_00)`, `b_1 = b_01 + u·(b_11 − b_01)`, `b̂_p = b_0 + w·(b_1 − b_0)`. Un pixel che dipende da un nodo non valutabile ha fondo **indefinito**: non entra in detection, G-NOISE-L e fit (conteggio nel report). Tutti i nodi non valutabili → stop `incompatible`, `stars.background_not_evaluable`. Esclusione: bit d'invalidità di ADR-03 (compreso `saturated`) nel passo 1; più la maschera delle sorgenti dilatata (§6.2) nel passo 2. Fatto: su un campo costante il valore è esatto. Su un piano senza esclusioni l'insieme dei valori della cella è simmetrico rispetto al valore al centro, quindi l'elemento centrale (`n` dispari) o la media dei due centrali, simmetrici (`n` pari), vale esattamente il piano al centro in aritmetica esatta; in f64 l'oracle riproduce `fl(a + b)/2` e l'interpolazione con tolleranza 0 (E), e lo scarto dal piano analitico è `≤ u·|a + b|/2` più l'arrotondamento dell'interpolazione e dei campioni della fixture (D) (T-M3E-BKG-01).

**Incertezza** (`background_uncertainty`). Linearizzazione dichiarata della mediana con l'efficienza asintotica gaussiana: `Var(m_j) ≈ (π/2)·(1/n_j²)·1ᵀC_j1` (pesi `w = 1/n_j` sui campioni del nodo `j`); nel pixel `Var(b̂_p) = (π/2)·Σ_{j,j'} β_j(p)β_{j'}(p)·(1/(n_j n_{j'}))·1ᵀC_{jj'}1` con `β` i pesi bilineari. Con `C` diagonale i termini fra nodi diversi sono nulli. Approssimazione: esatta asintoticamente per campioni gaussiani i.i.d. di uguale varianza; con covarianza non diagonale e con contaminazione è dichiarata (§14). Il valore è lo stesso di `background_value` sugli stessi campioni (una sola implementazione).

**Spostamento atteso** (fatto, per il limite H-SRC): contaminazione lontana dal fondo in frazione `ε` della cella sposta la mediana di `Φ⁻¹(1/(2(1 − ε)))·σ` (`0,01266σ` a `ε = 0,01`; al primo ordine `√(π/2)·ε·σ = 1,2533·ε·σ`, V `costanti`).

**Errore del fondo stimato sulla detection** (fatto, per i riferimenti di §9.3): l'errore del fondo nel pixel sposta la significatività di `δ_z = (Σk/√Σk²)·δ_b/√v`, quasi costante sulla scala del kernel; con la linearizzazione sopra `σ_δ,p = (Σk/√Σk²)·√(Var(b̂_p)/v_p)`.

### 6.2 Detection (E6)

Su `y_p = x_p − b̂_p` (fondo del passo corrente), pixel con `y` definito:

```
f_p = Σ_{d ∈ S, p+d definito} k(d)·y_{p+d}
σ²_f,p = Σ_{d,d'} k(d) k(d') C_{p+d, p+d'}     (diagonale: Σ_d k(d)² v_{p+d})
ρ_p = Σ_{d valido} k(d)² / Σ_{d ∈ S} k(d)²
z_p = f_p / σ_f,p
```

somme per `d_y` crescente, poi `d_x` crescente. Pixel di detection: `y_p` definito, `ρ_p ≥ ½`, `z_p ≥ ν`. I pixel con `ρ_p < ½` sono contati come `support_incomplete` nel report (nessun campione interpolato). Fatto: sotto H0 (solo rumore, fondo esatto) `z_p ~ N(0, 1)` qualunque maschera.

- **Componenti**: connettività 8, etichettatura per scansione raster con unione per rango, deterministica. Ogni componente è un candidato. Più di `N_c` candidati → stop `limit_exceeded`, `stars.max_candidates`, nessun artefatto (DI-M3 punto 73).
- **Picco**: il pixel di `z` massimo della componente (pari: primo in ordine raster). È l'**àncora** del candidato.
- **Rigetto dei compatti** (L8). `R_c = (2Φ(½/s) − 1)² / (2Φ(1,5/s) − 1)²`, `s = min_fwhm_px / 2.3548200450309493` (sui superpixel CFA `s = (min_fwhm_px/2) / 2.3548200450309493`: un superpixel integra 2×2 pixel nativi): rapporto fra il pixel centrale e il 3×3 di una Gaussiana circolare di FWHM `min_fwhm_px` centrata nel pixel, il massimo fra le PSF ammesse (un profilo ellittico, una Moffat o un centro fuori dal centro del pixel danno un rapporto minore). Con `S_3 = Σ_{3×3} y` attorno al picco e `D = y_pk − R_c·S_3`, il candidato è `rejected_compact` se `D > ν_c·√Var(D)`, `ν_c = 5`, `Var(D) = aᵀC a` con `a = 1 − R_c` sul picco e `a = −R_c` sugli otto vicini (con `C` diagonale `(1 − R_c)² v_pk + R_c² Σ_{8 vicini} v`). Fatto: per una stella con rapporto vero `≤ R_c` la probabilità di rigetto è `≤ 1 − Φ(5) = 2,9·10⁻⁷`; un cosmico di un pixel ha rapporto 1, di due pixel uguali 0,5; `R_c = 0,5795` con FWHM minima 1 px, `0,4566` con 1,2 px, `0,3343` con 1,5 px (V, `compact`). Un 3×3 con un pixel non definito → regola non applicabile, candidato tenuto con `compact_undetermined` nel report. I rigettati non entrano nella lista; conteggio e àncore nel report.
- **Sovrapposizione**: `overlapped` se la componente ha almeno due massimi locali stretti di `z` (8-vicinato interno alla componente), oppure se l'àncora di un altro candidato dista meno di `min_separation_px` (distanza fra àncore in pixel nativi; sui CFA l'àncora è la posizione nativa di §6.9). Nessuna separazione.
- **Bordo**: `edge` se l'àncora (posizione nativa) dista meno di `edge_margin_px` da un bordo dell'immagine; nessun fit.
- **Saturazione** (L7): `saturated` se la componente dilatata di un pixel (8-vicinato) tocca un pixel col bit `saturated`. Ogni gruppo 8-connesso di pixel `saturated` che non tocca alcuna componente è un candidato a sé, `saturated`, con àncora nel suo primo pixel in ordine raster. Nessun fit, nessuna metrica, centroide assente; rettangolo e numero di pixel saturi nella lista.
- **Maschera delle sorgenti**: unione delle componenti dei candidati (compresi i rigettati) e dei gruppi saturi, dilatata di `mask_dilation_px` col disco `d_x² + d_y² ≤ r²`.
- **Due passi** (M2): passo 1 con il fondo senza maschera, passo 2 con il fondo ricalcolato escludendo la maschera del passo 1; i candidati e la maschera del nodo sono quelli del passo 2. Il tetto `N_c` vale per ogni passo.

Ordine della lista: àncore in ordine raster (`y`, poi `x`); l'identificativo della stella è la posizione nella lista. Nessuno spareggio serve: due candidati non hanno la stessa àncora.

### 6.3 Fit della stella (E7a)

- **Stampo**: `m × m` pixel centrato sull'àncora (CFA: pixel del canale, §6.9); pixel usati = validi (nessun bit d'invalidità; i saturi non entrano mai). Meno di `min_valid_pixels` → `fit_failed`, `too_few_pixels`. Con il dominio di `edge_margin_px` (§2.2) lo stampo di una stella non `edge` sta nell'immagine: mono, semilato `(m − 1)/2 ≤ edge_margin_px`; CFA, il pixel del canale più vicino dista al più 1 pixel nativo dalla posizione nativa e il semilato è `m − 1` pixel nativi, quindi l'estensione `≤ m ≤ edge_margin_px`.
- **Profilo integrato** (`pixel_profile`): Gauss–Legendre a 8 nodi per asse su ognuna delle 2×2 sottocelle del pixel (256 valutazioni), nodi e pesi a 17 cifre scritti nel codice e verificati dal test. Jacobiano (`pixel_profile_jacobian`): derivate analitiche della densità integrate con la stessa regola. Fatto (V, `quad`): errore massimo per pixel `1,2·10⁻¹⁵` (Gaussiana) e `9,5·10⁻¹³` (Moffat, `β = 1,5`) del flusso con FWHM 1 px sulle posizioni campionate. Il bound di classe D di T-M3E-PRF-01 lo deriva l'oracle di E2b dal teorema di Trefethen (§5) sul dominio dei parametri qui sotto; se supera `10⁻¹⁰` del flusso per pixel, la regola si emenda prima del codice.
- **Dominio dei parametri** (unità: pixel nativi): FWHM di ciascun asse in `[min_fwhm_px, F_max]`, `F_max = (m − 1)/2` mono, `m − 1` CFA; `γ ∈ [0; 2/3]`; centro nel quadrato `|x₀ − a_x|, |y₀ − a_y| ≤ F_max/2` attorno alla posizione iniziale; `F > 0`.
- **Valori iniziali** (regola fissa, nessun valore di ripiego): centro = àncora (CFA: posizione nativa di §6.9); `b` = `b̂` all'àncora; `F₀ = Σ (x_p − b)` sui pixel validi dello stampo; forma circolare con FWHM `2·min_fwhm_px` (dentro il dominio per `min_fwhm_px ≤ (m − 1)/4`, §2.2), `B = 0`; `γ = 1/3`. `F₀ ≤ 0` → `fit_failed`, `invalid_start`, contato nel report; nessun altro valore iniziale si prova.
- **Algoritmo**: Levenberg–Marquardt su `χ²(θ) = Σ w_p (x_p − μ_p(θ))²`, `w_p = 1/C_pp`. Passo `δ` dal QR di EQ sulla matrice aumentata `[√W·J; √λ·D_s]`, `D_s = diag(‖colonne di √W·J‖)` al primo passo, `r = √W·(x − μ)`. Il punto di prova `θ + δ` con `γ` fuori da `[0; 2/3]` si proietta su quell'intervallo (vincolo di scatola su `γ`); con un altro parametro fuori dominio il passo è rifiutato. Passo accettato se `χ²` diminuisce: `λ ← λ/10`; altrimenti `λ ← 10λ`. `λ₀ = 10⁻³`. Arresto: `χ²_{k−1} − χ²_k ≤ 10⁻¹²·χ²_k` e `|δ_i| ≤ 10⁻¹⁰·(|θ_i| + 10⁻¹⁰)` per ogni parametro libero (con `γ` sul vincolo attivo, la sua componente del passo proiettato). Esiti: 200 iterazioni o `λ > 10¹⁰` → `fit_failed`, `not_converged`; arresto con un parametro diverso da `γ` a meno di `10⁻⁶` relativo dal bordo del dominio, o con `γ = 2/3` → `fit_failed`, `bound_reached`; arresto con `γ = 0` → regolare (limite gaussiano); rango numerico di `√W·J` minore del numero di parametri liberi secondo EQ → `fit_failed`, `degenerate`. Nessun metodo alternativo (T-M3E-FBK-01).
- **Covarianza dei parametri** al punto finale, sui parametri liberi (con `γ = 0` attivo, `γ` è fisso: `gamma_sigma` assente con motivo `at_bound`): `Σ_θ = (JᵀWJ)⁻¹` con `C` diagonale; con `C` non diagonale la forma a sandwich `(JᵀWJ)⁻¹ JᵀWCWJ (JᵀWJ)⁻¹`, che coincide con la prima quando `C = W⁻¹` (DI-M3 punto 27; L16 B di M3.h). Inversa dal fattore `R` di EQ.
- **χ² e suo atteso**: `χ²` al punto finale e `E[χ²] = tr(W(I − P)C(I − P)ᵀ)`, `P = J(JᵀWJ)⁻¹JᵀW`, calcolati nella stessa funzione; vale `n − p` solo con `C = W⁻¹` (T-M3E-FIT-02).
- **Stato** della stella: `measured` se il fit converge; con CFA e FWHM minore sotto `undersampled_fwhm_px`, `undersampled` (parametri non pubblicati, L2).

### 6.4 Pesi `observed_clamped` (L18 = A)

Pesi dal piano così com'è. Fatto (L18): il bias al primo ordine del flusso vale `E[ΔF̂] ≈ −(1/g)·Σ(P̄_p/v_p)/Σ(P̄_p²/v_p)`, quello di centro e forma lo deriva E2c(4). Regola di dominio: nelle prove P di §9 il bias derivato `b_clamp` di ogni parametro entra in `b_d` (§9.4); se `b_d > 0,75·σ_CR` in un punto della griglia del dominio, decide il coordinatore senza allentare il criterio (`plans/M3e.md` §11).

### 6.5 G-NOISE-L (L5; DI-M3 punti 31, 53)

Controlla che il piano di varianza descriva i dati sul fondo. Esiti: `consistent`, `inconsistent`, `not_evaluable` con motivo. Statistica N1 (scala robusta dei residui standardizzati centrati per cella).

**Pixel usati**: validi, fuori dalla maschera delle sorgenti dilatata del passo 2, con fondo definito. Celle = celle del fondo; una cella entra se ha almeno `N_CELL_MIN = 512` pixel usati. `n` = pixel usati delle celle che entrano, `K` = celle che entrano. `n < N_NOISE_MIN = 80 000` → `not_evaluable`, `too_few_background_pixels`.

**Percorso**: lo sceglie la rappresentazione della covarianza ricevuta. Diagonale (piano di varianza) → statistica N1 qui sotto. Fattore → forma sbiancata (in fondo alla sezione), anche se il fattore descrive una covarianza diagonale.

**Statistica** (covarianza diagonale):

```
r_p = (x_p − b̂_p)/√v_p ;   r̃_p = r_p − med_k(r)  (mediana di §6 della cella k di p)
MAD = elemento di rango k* = ⌈n/2⌉ di {|r̃_p|} ;   T = MAD / q ,  q = Φ⁻¹(3/4) = 0.6744897501960817
```

Fatto: `T ≤ τ ⇔ N(τq) ≥ k*` con `N(s) = #{p : |r̃_p| ≤ s}`; con centri esatti e `r` i.i.d. N(0,1), `N(s) ~ Bin(n, p(s))`, `p(s) = 2Φ(s) − 1`.

**Soglie** (forma calcolabile nel prodotto da `n`, dalla partizione in celle e dai conteggi dei nodi, senza quantità dell'oracle; `α_G = 10⁻⁶` di falso rifiuto, `α_G/2` per coda):

```
h      = √(ln(2/α_G) / (2n)) ,  ln(2/α_G) = 14.508657738524219
m_hi   = 4 · φ(1) · (π/2) · (1/n_cell + 2/n_node) ,  φ(1) = 0.24197072451914337
m_lo   = 4 · 0,5 / n_cell
s_hi   = min { s : p(s) ≥ k*/n + h + m_hi } ;  s_lo = max { s : p(s) ≤ k*/n − h − m_lo }
τ_hi*  = (s_hi/q) · (1 + 1,1664·ε_max) ;  τ_lo* = (s_lo/q) · (1 − m_oc)
```

con `n_cell` il minimo dei pixel usati fra le celle che entrano, `n_node` il minimo dei campioni fra i nodi da cui dipendono, `ε_max = 0,01`, `m_oc = 0,005`. `s_hi`, `s_lo` per bisezione su `[0, 3]` con 64 iterazioni e la Φ di §6.1 (estremo superiore della forcella per `s_hi`, inferiore per `s_lo`, cioè dalla parte conservativa); se il secondo membro esce da `(0, p(3))`, `not_evaluable`, `too_few_background_pixels`. Esito: `consistent` se `τ_lo* ≤ T ≤ τ_hi*`, `inconsistent` altrimenti (con il lato).

Derivazione (fatti e margini scelti, separati):

- `h`: maggiorazione di Hoeffding della coda del conteggio binomiale (fatto, per centri esatti); vicino a `p = ½` vale quasi quanto la binomiale esatta, perché `p(1 − p) ≤ ¼` è il caso di Hoeffding.
- Centri stimati e fondo stimato: con un centro sbagliato di `c` indipendente dai campioni `p(s, c) = Φ(s + c) − Φ(c − s) ≤ p(s)`, deficit al secondo ordine `s φ(s) c²` (al primo ordine si annulla per simmetria), maggiorato da `φ(1)·c²` perché `max_s s φ(s) = φ(1)`; `E[c²] ≈ (π/2)/n_cell` per la mediana di cella e `≈ (π/2)·2/n_node` per la variazione del fondo bilineare dentro la cella. `m_hi` è quel deficit moltiplicato per il fattore 4 (scelta). La mediana di cella contiene i pixel stessi: con `n` dispari il campione mediano ha scarto 0 (circa mezzo pixel in più per cella); con `n` pari i due centrali hanno scarto pari a metà della loro distanza, quasi sempre entro la soglia (fino a circa un pixel in più per cella); `m_lo` vale mezzo pixel per cella per il fattore 4 (scelta), che copre anche il caso pari. I due margini sono derivati all'ordine dominante, non dimostrati come maggiorazioni: E2c(3) li verifica (T-M3E-NOISE-01).
- Sorgenti non rilevate (H-SRC): la funzione d'influenza di `σ̂_MAD` è limitata da `1/(4qφ(q)) = 1,1664` in valore relativo (V, `costanti`); al primo ordine `ε_u` sposta `T` al più di `1,1664·ε_u` verso l'alto: margine `1,1664·ε_max` sulla soglia superiore.
- `observed_clamped` (H-CLAMP): con `v̂ = v·(1 + tε)`, `r = ε/√(1 + tε)` è monotona, la mediana resta 0 e il bias relativo di `σ̂_MAD` vale `−0,12%` a `t = 0,2`, `−0,49%` a `t = 0,4`, `−0,61%` a `t = 0,45` (V, `clamped`); è sempre negativo, quindi `m_oc = 0,005` sta solo sulla soglia inferiore e copre `t ≤ t_max = 0,4`. Il bias va come `t²` al secondo ordine, quindi `t_obs` (argomento) = `√(Σ_p t_p²/n)` sui pixel usati, `t_p = 1/(g·√v_p)`, con `g` = `conversion_gain_e_per_adu` del report (approssimazione al secondo ordine, dichiarata); `0` dalle funzioni pure con piano esatto delle fixture. `t_obs > t_max` → `not_evaluable`, `clamped_outside_domain`.

**Potenza** (fatto, V `noise`, con la stessa maggiorazione del criterio): con `n = N_NOISE_MIN`, celle e nodi di 512 pixel e piano sbagliato di un fattore `1 ± δ_G`, `δ_G = 0,25`, la probabilità di non rifiutare è `≤ 4,6·10⁻¹⁷` (lato alto) e `≤ 6,6·10⁻⁷⁷` (lato basso); con `n = 20 000` il lato alto sale a `0,20`.

**Soglie di riferimento** (V, `noise`): `τ_lo* = 0,9640`, `τ_hi* = 1,0556` a `n = 80 000` con celle e nodi di 512 pixel; `τ_lo* = 0,9876`, `τ_hi* = 1,0208` a `n = 10⁶` con celle e nodi di 3906 pixel (`c = 64`, celle intere).

**Statistiche pubblicate**: esito, lato, `T`, `τ_lo*`, `τ_hi*`, `n`, `K`, `n_cell`, `n_node`, `t_obs`, margini, rapporto stimato varianza osservata / piano `T²` con l'intervallo `[T²/τ_hi*², T²/τ_lo*²]` (l'insieme dei fattori di scala del piano che il controllo non rifiuterebbe), riferimento del modello (digest del light e chiave del nodo del piano di varianza; chiave della mappa del fondo).

**Forma sbiancata** (covarianza data come fattore, DI-M3 punto 53). Per ogni cella `k`, `U_k` = pixel usati in ordine raster, `G_k` = colonne del fattore su `U_k`. Se una riga del fattore tocca pixel usati di due celle diverse → `not_evaluable`, `cross_cell_covariance`: celle senza covarianza fra loro sono un obbligo del chiamante, che esclude con la maschera i pixel di guardia fra le celle (DI-M3 punti 77, 87 i). QR con pivoting di EQ: `G_k Π = Q R`; rango numerico `< |U_k|` → `not_evaluable`, `covariance_not_pd`. Residui sbiancati `u = R⁻ᵀ Πᵀ (x − b̂)_{U_k}`, con `u_i` attribuito alla posizione del pixel `Π(i)`; poi la statistica N1 con `u` al posto di `r`. Fatto: con un fattore diagonale `R = Πᵀ diag(√v) Π` e `{u}` di ogni cella coincide come multiinsieme con `{r}`: stessa `T` di N1 (T-M3E-NOISE-03); le soglie restano quelle della forma sbiancata. Margine di linearizzazione: il fondo stimato sposta i residui sbiancati di `δ·a`, `a = R⁻ᵀΠᵀ1`, non costante nella cella; `m_hi` cresce di `4·φ(1)·max_k (δ_max·(max a_k − min a_k)/med a_k)²`, `δ_max = 0,01266 + 4·√((π/2)/n_node)` (spostamento di H-SRC più quattro deviazioni della mediana del nodo). Costo `O(|U_k|³)` per cella: la dimensione la sceglie il chiamante (griglia come argomento) e la memoria è del job chiamante (ADR-06, «Estensione M3.e», perimetro). Covarianza non fornita, in particolare ingresso `marginal` senza covarianza → `not_evaluable`, `covariance_absent`; mai un esito calcolato come se fosse `independent` (DI-M3 punto 23; T-M3E-NOISE-02).

**Conseguenza** (L5 = A con (i)): nel nodo `inconsistent` ferma il job prima di ogni artefatto, `incompatible`, `stars.noise_inconsistent`, con le statistiche nel contesto; `not_evaluable` toglie l'SNR con motivo e rende G-PSF `invalid` (§6.7), lascia le metriche geometriche. Sulla pila l'esito lo calcola M3.h con questa funzione (DI-M3 punto 23). Nessuna stima del rumore dai dati sostituisce il piano (ADR-09.b riga e).

### 6.6 Metriche per stella (E7b)

Dai parametri `θ̂` e da `Σ_θ` (propagazione al primo ordine `σ²_g = ∇gᵀ Σ_θ ∇g`, gradienti analitici, solo per grandezze derivabili su tutto il dominio, quindi `_sigma` sempre finito):

- Centroide `(x₀, y₀)` con la covarianza 2×2 estratta da `Σ_θ` (per `σ²(AᵀA)⁻¹` di C-05).
- **Forma** (DI-M3 punto 87 f), dalla matrice dei momenti `M⁻¹`: `e₁ = (C₂ − A)/(A + C₂)`, `e₂ = −2B/(A + C₂)`, con covarianza 2×2; derivabili anche nel caso circolare (`e₁ = e₂ = 0`). `|e| = √(e₁² + e₂²) = (λ_max − λ_min)/(λ_max + λ_min)`, `λ` autovalori di `M`. FWHM equivalente `FWHM_eq = 2√(2 ln 2)·D^(−1/4)` (`P-GAUSS`), `2√((2^γ − 1)/γ)·D^(−1/4)` (`P-MOFFAT`), con `_sigma`.
- **Grandezze derivate senza incertezza** (non derivabili nel caso circolare): FWHM maggiore e minore `FWHM_eq·((1 + |e|)/(1 − |e|))^(±1/4)`; eccentricità `√(2|e|/(1 + |e|)) = √(1 − λ_min/λ_max)` (F-REG-01). L'angolo non si pubblica: M3.f e M3.p lo ricavano da `(e₁, e₂)` se serve.
- `γ` con `_sigma`, o `gamma_sigma` assente con motivo `at_bound` (§6.3).
- HFD (diametro a metà flusso), definizione univoca: pixel validi dello stampo con `d_p ≤ R_h` (`hfd_radius_px`), `d_p² = (p_x − x̂₀)² + (p_y − ŷ₀)²` calcolata in quest'ordine, `y'_p = x_p − b̂_fit`. I pixel con lo stesso `d_p` (uguaglianza esatta in f64) formano un nodo; nodi in ordine di `d` crescente, `d_(1) < … < d_(K)`, somma dentro il nodo in ordine raster. `S_0 = 0`, `d_(0) = 0`, `S_k = S_{k−1} + Σ_{nodo k} y'`; `S(r)` lineare a tratti fra i punti `(d_(k), S_k)`, `k = 0…K`. `H = S_K`. `r_½` = più piccolo `r` con `S(r) = H/2`: primo `k` con `S_{k−1} < H/2 ≤ S_k` (scansione crescente), `r_½ = d_(k−1) + (H/2 − S_{k−1})·(d_(k) − d_(k−1))/(S_k − S_{k−1})`; se `d_(k) = d_(k−1)` (solo per `k = 1` con `d_(1) = 0`), `r_½ = 0`. `HFD = 2r_½`. Assente con `hfd_undefined` se `H ≤ 0` o se i pixel non validi superano il 10% dei centri di pixel nel disco. Incertezza al primo ordine con `b̂_fit` fisso: `S' = (S_k − S_{k−1})/(d_(k) − d_(k−1))` del segmento che contiene `r_½`; `∂r_½/∂x_p = (½·1[d_p ≤ R_h] − w_p)/S'`, con `w_p = 1` per i nodi `< k`, `(r_½ − d_(k−1))/(d_(k) − d_(k−1))` per il nodo `k`, `0` oltre; `hfd_sigma` assente con motivo `hfd_slope_undefined` se il segmento ha lunghezza 0.
- SNR `= F̂/σ_F̂` solo se G-NOISE-L è `consistent` e l'insieme radiometrico passa; altrimenti assente con motivo `noise_not_consistent` o `radiometric_blocked` (DI-M3 punto 7).
- Arcosecondi solo con scala dichiarata: FWHM e HFD per la scala.

### 6.7 G-PSF: PSF del frame con fondo fissato (L6 = A; E8)

> **Stato della sezione: non normativa.** G-PSF è in definizione nell'unità E0c (`docs/decisions/M3-interfacce.md`, punto 98). Finché E0c non è chiusa, le unità che implementano o provano G-PSF (E7a per la parte congiunta, E8, T-M3E-PSF-01…04) non partono, e i numeri di questa sezione, di `psfgrid` e dei termini `T_psf`, `T_bkg`, `MSK` di ADR-06 non valgono come criterio. Il resto del contratto è normativo.

- **Precondizioni**: G-NOISE-L `consistent` (altrimenti `invalid`, `noise_model_not_consistent`); maschera di esclusione del passo 2 fornita, da cui G-PSF calcola la propria mappa del fondo (altrimenti `invalid`, `background_not_fixed`); `lin = linear` (altrimenti `invalid`, `nonlinear_input`).
- **Stelle ammesse**: `measured`, non `overlapped`, non `edge`, `F̂/σ_F̂ ≥ 20`, in ordine di `F̂/σ_F̂` decrescente (pari: ordine della lista); `N_a` il loro numero. `N_a < 2·N_PSF_MIN` (`N_PSF_MIN = 5`) → `invalid`, `too_few_stars`.
- **Modello**: forma comune `(A, B, C₂[, γ])`; per stella `(x₀,i, y₀,i, F_i, β_i)`; `μ_p = b̂ᵖˢᶠ_p + β_i + F_i·P̄_p` sullo stampo di lato `m_psf = 2⌈3·F_med⌉ + 1 ≤ 3m − 2` (`F_med` mediana di §6 della FWHM maggiore delle stelle ammesse; pixel del canale su CFA, con `F_med` in pixel del canale). Una stella ammessa il cui stampo di G-PSF esce dall'immagine non entra (conteggio `psf_stamp_outside` nel report). `b̂ᵖˢᶠ` = mappa del fondo con la regola di §6.1 su celle di lato `c_psf = max(c, 2·m_psf)` (griglia di detection; sul sottoreticolo del canale per CFA), con l'esclusione del passo 2: è il fondo fissato che l'artefatto consegna ai consumatori (C-15 campo 6) e che pubblica per intero (§7.1); `β_i` è un parametro di disturbo della stima, non un fondo pubblicato. Levenberg–Marquardt con le costanti e i vincoli di §6.3; il passo si risolve per complemento di Schur: ogni stella calcola i propri blocchi `J_iᵀWJ_i` e gradiente, la riduzione dei complementi sulla forma la esegue un solo thread nell'ordine delle stelle ammesse (ADR-06), il sistema ridotto `S` si risolve col QR di EQ, poi la sostituzione all'indietro per stella. `χ²/ν` con `ν = Σ n_i − (4N + p_s)` e `E[χ²]` di §6.3. Tutte le `N_a` stelle ammesse entrano nel fit; nessun prefisso.
- **Errore della mappa sullo stampo**: lineare negli errori dei nodi `e_j`, `Δb_p = Σ_j h_j(p)·e_j`, `h_j` pesi di interpolazione o estrapolazione del nodo `j` (§6.1). Al punto finale, per ogni nodo che tocca uno stampo, `R_j = Σ_i` complemento di Schur di `J_iᵀW_i·h_j` (stessa riduzione del gradiente; `β_i` e centro liberi assorbono la parte costante e, per simmetria, quella dispari) e `g_j = S⁻¹R_j` riportato con la Jacobiana alle grandezze di forma `q = (FWHM_eq, e₁, e₂[, γ])`. Ogni `e_j` ha due parti:
  - **statistica**, la deviazione della mediana del nodo, indipendente fra i nodi, con la varianza della linearizzazione di §6.1, `Var(e_j) = (π/2)·σ²_b,j/n_j` (`n_j` campioni del nodo, `σ_b,j` mediana di §6 di `√v` sui suoi campioni; con `C` non diagonale la forma `wᵀCw` di §6.1). Entra nella **covarianza pubblicata** della forma: `Σ_q = Σ_q,fit + Σ_j g_j g_jᵀ·Var(e_j)` (`Σ_q,fit` blocco di forma dell'inversa, a sandwich con `C` non diagonale), da cui la `σ_stat` pubblicata;
  - **sistematica**, lo spostamento di H-SRC: le sorgenti non rilevate aggiungono solo flusso, quindi `e_j^sys ∈ [0, E_j]`, `E_j = 0,01266·σ_b,j` (§6.1). Bound per ogni grandezza di forma, sui valori peggiori dentro quegli intervalli: `σ_sys,q = max(Σ_j max(g_j,q, 0)·E_j, Σ_j max(−g_j,q, 0)·E_j)`, pubblicato separato da `σ_stat`. Vale per ogni `N` e non cala con `N` (V, `psfgrid`: con una stella `σ_sys ≤ 0,10·σ_stat` su tutta la griglia).
- **Normalizzazione e supporto**: integrale unitario analitico; raggio di supporto `R_s` = il più piccolo con flusso fuori dal cerchio `≤ η_s = 10⁻³` sull'asse di `λ_min`: Gaussiana `R_s = √(2 ln(1/η_s)/λ_min)`, Moffat `R_s = √((η_s^(−γ/(1−γ)) − 1)/(γ λ_min))` per `γ > 0`, `√(ln(1/η_s)/λ_min)` per `γ = 0`; supporto pubblicato `2⌈R_s⌉ + 1`, errore di troncamento `≤ η_s`.
- **Variabilità sul campo**, sulle `N_a` stelle ammesse: quattro zone (quadranti divisi a `⌊W/2⌋`, `⌊H/2⌋`, stella assegnata dal centro fittato); una zona è confrontabile se essa e il suo complemento hanno ciascuno almeno `N_PSF_MIN` stelle; per ogni zona confrontabile si fittano la zona e il complemento (insiemi disgiunti) e si confrontano FWHM equivalente e forma: FWHM equivalente variabile se `(|Δ| − δ_V·FWHM_eq − σ_sys,zona − σ_sys,complemento)/σ_Δ > z_V`, `σ²_Δ` somma delle due varianze pubblicate (mappa compresa), `z_V = Φ⁻¹(1 − 10⁻³/16) = 3.8361`; forma variabile se, con `Δe = (e₁, e₂)_zona − (e₁, e₂)_complemento`, `Σ_Δ` somma delle due covarianze 2×2 pubblicate e `Δe'` = `Δe` ridotto in norma di `Δe_tol + σ_sys,e,zona + σ_sys,e,complemento` (zero se la norma è minore; `σ_sys,e` il maggiore dei bound di `e₁` ed `e₂`), vale `Δe'ᵀ Σ_Δ⁻¹ Δe' > χ²_V = 2·ln(1/α_V)`, `α_V = 10⁻³/8`, `χ²_V = 17.9744` (quantile esatto della χ² a 2 gradi; V, `costanti`). Il confronto del vettore evita il bias verso l'alto di `|e|` stimato su insiemi di dimensione diversa. `δ_V = 0,05`, `Δe_tol = 0,05`; livello complessivo `10⁻³` (FWHM: quattro zone e due code a `10⁻³/16`; forma: quattro zone a `10⁻³/8`). Una zona variabile → `invalid`, `psf_variable`; meno di due zone confrontabili → `invalid`, `variability_not_evaluable`. Il criterio è una regola di decisione del prodotto con livello nominale, non una soglia di §9.
- **Esito**: `valid` o `invalid` con motivi; esiti del fit `not_converged`, `degenerate`, `bound_reached` → `invalid` con quel motivo.

### 6.8 Scoring per frame (L10 = A; E9)

Sulle stelle `measured` non `overlapped`, `n_s` = loro numero:

- **Punteggio** `score` = mediana (§6) della FWHM maggiore (px; più basso è migliore): misura insieme nitidezza e allungamento, senza rumore (F-STK-03; il rumore entra solo nei pesi di C-07). Nessuna normalizzazione sul lotto.
- **Vettore**: mediana e intervallo della FWHM equivalente, della FWHM maggiore, dell'eccentricità, dell'HFD e dell'SNR (quest'ultimo assente con il motivo dell'SNR se l'SNR manca); `n_s`; numero di stelle per stato; fondo mediano (mediana di §6 di `b̂_p` della mappa del passo 2 sui pixel usati da G-NOISE-L, calcolata insieme a G-NOISE-L, prima che la mappa di G-PSF la sovrascriva) e mediana di `√v_p` sugli stessi (rumore dal piano); frazione di pixel validi; esito di G-NOISE-L.
- **Intervallo della mediana** (DI-M3 punto 87 e; binomiale esatto sulle statistiche d'ordine, senza seed e senza distribuzione): ordinati i valori, `[X_(j), X_(n_s+1−j)]` con `j` il più grande intero `≥ 1` per cui `2·P(Bin(n_s, ½) ≤ j − 1) ≤ 0,3173`; copertura `≥ 68,27%`. Calcolo nel prodotto: `r_m = 1` con `m = ⌊n_s/2⌋`, `r_{i−1} = r_i·i/(n_s − i + 1)` e `r_{i+1} = r_i·(n_s − i)/(i + 1)`, `T_r = Σ_{i=0}^{n_s} r_i` in ordine di indice, coda `Σ_{i<j} r_i` in ordine; condizione `2·(coda + n_s·2⁻¹⁰²²)·(1 + γ_{3n_s+3}) ≤ 0,3173·T_r·(1 − γ_{3n_s+3})` (maggiorazione dell'arrotondamento; i termini delle code che scendono sotto `2⁻¹⁰²²`, subnormali o nulli, da `n_s ≈ 1030` in su, sono maggiorati in valore assoluto dal termine `n_s·2⁻¹⁰²²`: la copertura dichiarata non scende mai sotto il livello). Fatto (V, `score`): per `n_s = 3…1499` e per `n_s ∈ {2000, 5000, 10 000}` l'algoritmo dà lo stesso `j` della binomiale esatta in aritmetica intera; `n_s = 8` → `j = 3`, `[X_(3), X_(6)]`; `n_s = 100` → `j = 45`, `[X_(45), X_(56)]`; per `n_s ≤ 2` l'intervallo non esiste.
- `n_s < N_SCORE_MIN = 3` (con almeno una stella `measured`) → punteggio, mediane e intervalli assenti con motivo `too_few_stars` e avviso (L9).
- Dichiarazione nel documento: `contains_noise_term: false`.

### 6.9 Percorso CFA (L2 = D; E6c)

- **Detection** sull'immagine superpixel 2×2 (cella `(i, j)` = pixel nativi `2i…2i+1`, `2j…2j+1`): campione somma dei quattro, varianza somma delle varianze (esatta per `independent`), invalido se un sottopixel ha un bit d'invalidità, con `saturated` se uno è saturo; celle incomplete sul bordo dispari invalide. Fondo, detection e G-NOISE-L sulla griglia superpixel, con i parametri «griglia» di §2.2 (G-NOISE-L controlla le somme di quattro canali: §14).
- **Coordinate**: àncora superpixel `(i, j)` → posizione nativa `(2i + ½, 2j + ½)`; il fattore 2 vale solo in questa mappatura. Bordo, separazione e saturazione si valutano sulla posizione nativa e sui parametri «nativi».
- **Fit** sul sottoreticolo del canale `cfa_fit_channel` (fase `(φ_x, φ_y)` dal pattern e dagli offset di ADR-03.a): stampo `m × m` pixel del canale centrato sul pixel del canale più vicino alla posizione nativa (pari: `x` minore, poi `y` minore); modello `P̄` integrato sul pixel nativo alle posizioni native del canale. Unità: centro, matrice di forma, FWHM e HFD in pixel nativi; `F` = flusso del canale in adu, riferito a un pixel nativo pieno (come se ogni pixel avesse la risposta del canale); `b` = fondo per pixel del canale in adu.
- **Mappa del fondo del canale** (fondo fisso di G-PSF e valore iniziale di `b`): regola di §6.1 sulla griglia del sottoreticolo del canale, celle di lato `c` pixel del canale; esclusione = pixel del canale con un bit d'invalidità oppure il cui superpixel sta nella maschera delle sorgenti del passo 2; nodo valutabile con almeno `N_NODE_MIN` campioni.
- FWHM minore `< undersampled_fwhm_px` → stato `undersampled`, nessun parametro pubblicato, nessun altro metodo.

## 7. Maschere, metadati e bordi

- Bit d'invalidità di ADR-03: nessun pixel con un bit entra in fondo, detection, G-NOISE-L o fit; nessun campione si interpola. `saturated` decide lo stato della stella (§6.2). Nessun bit nuovo.
- Bordi: `ρ_p < ½` (§6.2) e il margine `edge_margin_px`; lo stampo di ogni stella non `edge` sta nell'immagine (§2.2).
- La maschera non si perde verso la registrazione (§10.5 campo 7): la lista porta digest del light e chiave del nodo; le stelle sature hanno il rettangolo.
- Metadati letti: geometria e `roi` del crop, filtro, binning, scala (F-IO-04), `cfa` e offset, `measure`.

### 7.1 Documenti d'uscita (JSON canonico, BASE §2.5)

Numeri f64 nella forma canonica (`ecmascript_number`); nessun valore non finito: un dato assente è `null` con il campo `<nome>_absent_reason`. Ogni documento ha `schema`, `operator` = `stars.detect`, `operator_version`, `node_key`, `light_digest`, `coord_convention` = `base0_pixel_center_integer`, `frame` `{width, height, roi: [x0, y0, w, h]}`, `radiometric_status` `{state: ready|blocked, codes}`.

- **`astro.stars.v1`** (lista; lettore di E9 sopra il lettore `json` di E4j, rifiuta versione o convenzione diverse): metadati più `filter`, `binning`, `scale_arcsec_per_px` o `null`, parametri della ricetta, kernel, famiglia, conteggi per stato; per stella: `id`, `anchor` `[x, y]`, `state` (`measured`, `saturated`, `edge`, `fit_failed`, `undersampled`; precedenza: `saturated`, poi `edge`, poi l'esito del fit), booleani `saturated`, `edge`, `overlapped`, `fit_failed` (tutti valorizzati, indipendenti dalla precedenza), `fit_failed_reason`; per `measured`: `x`, `y`, `centroid_cov` `[[s_xx, s_xy], [s_xy, s_yy]]`, `flux_adu`, `flux_sigma_adu`, `flux_is_radiometric`, `background_adu`, `shape` `{A, B, C, gamma}` con la loro covarianza, `fwhm_eq_px` e `fwhm_eq_sigma_px`, `e1`, `e2` con la loro covarianza 2×2, `gamma_sigma` o il motivo dell'assenza, `fwhm_major_px`, `fwhm_minor_px`, `eccentricity` (derivate, senza `_sigma`), booleani `undersampled_regime` e `wings_truncated` (H-FWHM), `hfd_px` con `hfd_sigma_px` o i motivi dell'assenza, `snr` o `null` con motivo, `chi2`, `chi2_expected`, `n_pixels`, e le grandezze in arcosecondi se c'è la scala; per `saturated`: `bbox` `[x0, y0, x1, y1]`, `saturated_pixels`.
- **`astro.stars.score.v1`**: §6.8.
- **`astro.psf.v1`**: famiglia, forma e covarianza, normalizzazione (`1`), `support_side_px`, `truncation_bound`, `chi2_per_dof`, `chi2_expected`, `n_stars` (`N_a`) e identificativi con gli offset `β_i`, `stamp_side_px` (`m_psf`), per ogni grandezza di forma `sigma_stat` (mappa compresa) e `sigma_sys` separati con la covarianza della forma, zone e confronti, `state`, `reasons`; **mappa del fondo di G-PSF pubblicata** (DI-M3, arbitraggio del giro 2 di E0b), perché il consumatore usi lo stesso `b`: `background_map` = `{grid: detection|channel, cell_px: c_psf, x_bounds, y_bounds, nodes}` con `x_bounds`, `y_bounds` i confini delle celle (§6.1) e, per ogni nodo in ordine di riga, `{i, j, x, y, value, n, sigma_b, e_sys, var}` (`e_sys` = `E_j`, `var` = `Var(e_j)`; nodi non valutabili con `value` `null` e motivo); `exclusion_mask` = `{grid, width, height, encoding: bits_lsb_row_major_base64, data, sha256}` (maschera di esclusione del passo 2, un bit per pixel della griglia, bit 0 del primo byte = pixel (0, 0), base64 RFC 4648 senza a capo; i bit d'invalidità restano nell'immagine); `background_map_sha256` dei byte canonici di `background_map`. Ricostruzione: `background_value` di §6.1 sui nodi pubblicati e la stessa interpolazione dà `b̂ᵖˢᶠ` bit a bit (T-M3E-PSF-04). Dimensione al più `MSK` di ADR-06 (`4·⌈⌈S_d/8⌉/3⌉ + 256·⌈W_d/c⌉·⌈H_d/c⌉` byte), dentro `OUT`; oltre, `stars.output_bytes`. M3.h scrive lo stesso schema per la pila.
- **`astro.noise_linear.v1`**: §6.5, statistiche pubblicate. M3.k lo legge (IK10) senza ricalcolare.
- **`astro.stars.report.v1`** e testo: soglia, kernel, famiglia, maschera (conteggi di pixel invalidi, esclusi, `support_incomplete`, fondo indefinito), versione, esiti dei due controlli, conteggi per stato, rigettati compatti con àncore, `compact_undetermined`, `measure_limits`, piano di memoria, residenza `whole` e «residenza a blocchi non prevista».

## 8. Determinismo e memoria

- Nessun seed nel prodotto. Somme in ordine fissato (§6.2, §6.3); mediane con la regola di §6 (operazioni fissate, nessuna dipendenza dall'ordine di arrivo); conteggi interi; etichettatura e lista in ordine raster; ogni stella scrive i propri risultati nella posizione della lista; riduzione di G-PSF da un solo thread nell'ordine della lista. Uscita bit-identica con 1, 2, 4 worker, per ogni `tile_rows` e su riesecuzione (T-M3E-DET-02). Il campo 11 è fuori da P0: detection e fit sull'intera immagine a piena risoluzione, nessun effetto sul determinismo.
- Percorsi `cpu_scalar` e `cpu_avx2`: stesso codice scalare (L14), uscita identica.
- **Memoria**: modello di ADR-06, «Estensione M3.e» (residenza intera; minimo `S_min`; stop prima di ogni prenotazione). M2 non aggiunge piani: la maschera delle sorgenti del passo 1 sta nel piano di `S` byte di `G_n`, la mappa del passo 2 sovrascrive quella del passo 1, la seconda detection riusa `A_d`; la mappa di G-PSF (celle `c_psf ≥ c`, quindi non più nodi) sovrascrive quella del passo 2 dopo G-NOISE-L e le metriche, con il lavoro per cella in `T_bkg = 16·max(c, 2(3m − 2))²`; lo stampo di G-PSF fino a `3m − 2` in `T_psf`; la mappa e la maschera pubblicate in `MSK`, dentro `OUT`. CFA: due mappe del fondo (superpixel e canale del fit), `BKG` emendato in ADR-06; G-NOISE-L sui superpixel resta dentro `G_n = 9·S`. Fatto (V, `memory`): mono `S_min = 95 940 292`, CFA `S_min = 83 757 948` (tabella di ADR-06 ricalcolata).
- Limiti dei documenti d'uscita: la somma dei byte dei cinque documenti JSON e del report testuale `≤ N_c·Q_o + O_0` (il termine `OUT` di ADR-06) e ciascun documento `≤ json_limits::max_file_bytes` (BASE §2.5, emendamento J); il primo limite superato → `limit_exceeded`, `stars.output_bytes` (documento, byte, limite nel contesto), in `finalize`, prima di `write_files`, nessun file scritto (T-M3E-OUT-01).

## 9. Fixture, metriche, soglia e gate

### 9.1 Definizioni operative

- **Stella rilevata**: elemento della lista finale (qualunque stato tranne quelli assenti dalla lista) non `edge`; gli `overlapped` contano; i `rejected_compact` no.
- **Appaiamento** verità-detection: raggio `r_m = max(1,5; 0,5·FWHM_vera)` px fra àncora e centro vero; appaiamento uno a uno per distanza crescente (pari: indice vero, poi indice della lista).
- **Falso positivo sul rumore**: componente connessa (connettività 8, la stessa dell'oracle) del passo 2 che produce una stella rilevata in un campo di solo rumore stazionario, nell'area interna (pixel a distanza `≥ edge_margin_px` dal bordo).

### 9.2 Fixture

`FIX-SYN-STARS-01` (E2a, E2b, E2c; scritta da chi non scrive l'operatore, senza codice di prodotto): profili `P-GAUSS` e `P-MOFFAT` ellittici integrati sul pixel; fondo costante, planare, con nebulosità; rumore gaussiano con varianza vera `rn² + max(μ_p − offset, 0)/g` e piano esatto oppure `observed_clamped`; campi di solo rumore; campi isolati e affollati (H-CROWD); popolazioni sotto soglia fino a `ε_max`; stelle sature con bit e NaN; pixel invalidi e bordi; cosmici di uno e due pixel; CFA a stelle colorate con risposte di canale dichiarate. Seed, `K`, griglie: protocollo E1.

### 9.3 Soglie (ADR-09.b §b.4)

`α = 10⁻³` per test con Bonferroni sulle `m` statistiche del test (valore di `m` per test nel protocollo E1); `β = 10⁻³`. Il margine P è una scelta; `b_d` (bias deterministico derivato prima della misura: modello da E3b, `observed_clamped` da E2c(4), quadratura; per G-PSF il termine del fondo non sta in `b_d`: è il bound `σ_sys` che il prodotto calcola e pubblica, §6.7) è un fatto.

**Fondo stimato nei riferimenti della detection** (DI-M3 punto 87 d). Il prodotto filtra `x − b̂`, non `x − b`: i riferimenti di C04-01 e C04-02 si calcolano con l'errore del fondo stimato, non si allarga il margine. Con `δ_z ~ N(0, σ_δ,p²)` (§6.1) le densità della caratteristica di Eulero mediate su `δ_z` hanno forma chiusa: `E[ρ_0] = 1 − Φ(u/√(1 + σ_δ²))`, `E[ρ_1] = e^{−u²/(2(1+σ_δ²))}/(2π√(1 + σ_δ²))`, `E[ρ_2] = u·e^{−u²/(2(1+σ_δ²))}/((2π)^{3/2}(1 + σ_δ²)^{3/2})`; E2c(1) le integra sui pixel interni con `σ_δ,p` della linearizzazione e ne stima l'errore (dipendenza fra `δ` e campo, variazione di `δ` sulla scala del kernel) dentro `e_χ`. Fatto (V, `fpref`), fattore del fondo stimato sul termine d'area a `ν = 5` con `K-BIN`, `r_k = 4`: `σ_δ = 0,102` e fattore `1,120` con `c = 64`, fattore `1,52` con `c = 32`. Stesso trattamento per `P_b` di E2c(2).

| Test | Stimando, unità | Classe | Riferimento (fatto) | Criterio (margine: scelta) | Alternativa per la potenza |
|---|---|---|---|---|---|
| C04-01 completezza | frazione rilevata per bin di SNR | S | `P_b` di E2c(2) con il fondo stimato (sopra), errore `e_b` dichiarato da E2c | FAIL se l'estremo superiore Clopper–Pearson unilaterale a `α/m` della frazione osservata `< (1 − 0,02)·(P_b − e_b)` | completezza `(1 − 0,04)(P_b − e_b)` |
| C04-02 falsi positivi | frazione di campi con ≥ 1 falso positivo | S | `π_ref = min(1, E[χ](1 + m_EC))`; `E[χ] = Σ_pixel interni √det Λ·E[ρ_2] + (L_x√Λ_xx + L_y√Λ_yy)·E[ρ_1] + E[ρ_0]` con le densità mediate sul fondo stimato (sopra), `u = ν`, area interna `L_x × L_y`, `Λ` covarianza del gradiente del filtrato normalizzato; senza errore del fondo (`σ_δ = 0`) è la formula di Adler e Taylor con i termini di bordo; `m_EC` = `e_χ` di E2c(1) (griglia, soglia finita, `E[χ]` per `E[N_comp]`, linearizzazione del fondo) più 0,1; `P(N ≥ 1) ≤ E[N]` (Markov) | FAIL se l'estremo inferiore Clopper–Pearson unilaterale `> π_ref` | frazione `2π_ref` |
| C04-05 cosmici | frazione rigettata per popolazione; frazione di stelle vere rigettate | S | denominatore: cosmici della fixture nell'area interna che producono un candidato nel passo 2; due popolazioni separate: un pixel con `(1 − R_c)A ≥ (ν_c + 3,1)σ_D`, due pixel uguali con `(1 − 2R_c)A ≥ (ν_c + 3,1)σ_D` (solo con `R_c < 0,5`): rigetto `≥ 1 − 10⁻³`; stelle con FWHM `≥ min_fwhm_px`: rigetto `≤ 2,9·10⁻⁷` | per ciascuna popolazione FAIL se l'estremo superiore della frazione rigettata `< 0,99`; FAIL se l'inferiore delle stelle rigettate `> 10⁻³` | rigetto `0,98`; stelle rigettate `2·10⁻³` |
| C04-03 centroide | `x₀`, `y₀` (px) | P (verifica S) | `σ_CR` dall'informazione di Fisher dell'oracle E2b (modello integrato sul pixel; sul sottoreticolo per CFA) | proporzione degli eventi `|θ̂ − θ| ≤ 1,959964·(1 + m_P)σ_CR + b_d`: FAIL se l'estremo superiore `< 0,95`; `m_P = 0,25` isolate, `0,5` affollate (H-CROWD); richiesto `b_d ≤ 0,75σ_CR` | stimatore gaussiano con `σ = (1 + 2m_P)σ_CR`: proporzione `0,8976` (`m_P = 0,25`) |
| C04-04 forma | `FWHM_eq` (px), `e₁`, `e₂`, `γ` (§6.6) | P (verifica S) | `σ_CR` di ciascuna componente per metodo delta dall'informazione di Fisher (definito anche nel caso circolare) | come C04-03, componente per componente; con `γ` vero `= 0` la prova su `γ` è la frazione di `γ̂ ≤ 1,959964(1 + m_P)σ_CR,γ + b_d` (vincolo attivo compreso) | come C04-03 |
| PSF-01 | forma di G-PSF, `q = (FWHM_eq, e₁, e₂[, γ])` | P (verifica S), E | `σ_CR` del fit congiunto con gli offset `β_i` e la mappa realizzata (stesso modello del prodotto, senza la varianza dei nodi); spostamento realizzato `Δq_real = Σ_j g_j·(b̂_j − b_j)`, lineare, calcolato dall'oracle col fondo vero `b` e i nodi pubblicati; normalizzazione e supporto esatti (E) | proporzione degli eventi `|q̂ − q − Δq_real| ≤ 1,959964·(1 + m_P)σ_CR + b_d` (`b_d` di modello, `observed_clamped`, quadratura, linearizzazione di `Δq_real`), `m_P = 0,25`: FAIL se l'estremo superiore `< 0,95`; griglie con `m` fissato: `m = 63` (FWHM 1, 1,5, 2, 3, 4, 5, 8, 12, 16, 31 px, cioè da 1 px a `F_max`) e `m = 15` (FWHM 1, 2, 3, 5, 7 px, `F_max = 7`), tre profili, esito `valid` atteso ovunque; supporto e troncamento contro l'oracle analitico | come C04-03: con lo spostamento realizzato sottratto il residuo ha la distribuzione dello stimatore efficiente; stimatore gaussiano con `σ = (1 + 2m_P)σ_CR`, proporzione `0,8976` |
| PSF-03 | copertura di `σ_sys` | B, S di coerenza | fixture con popolazioni sotto soglia fino a `ε_max`: l'oracle calcola la mappa con e senza la popolazione sulla stessa realizzazione del rumore, `Δq_SRC = Σ_j g_j·(b̂_j^con − b̂_j^senza)`, e la parte statistica `Δq_stat = Σ_j g_j·(b̂_j^senza − b_j)` | (a) `|Δq_SRC,q| ≤ σ_sys,q` per ogni frame e ogni grandezza (B); (b) controllo di coerenza: frazione di `|Δq_stat,q|/σ_map,q ≤ 1,959964`, `σ_map,q = √(Σ_j g²_j,q Var(e_j))`, con intervallo Clopper–Pearson bilaterale al 99,9% che deve contenere 0,95 | — (B; coerenza) |
| NOISE-01 | rifiuti di G-NOISE-L sotto H0; distribuzione di `T`; potenza | S con potenza | E2c(3): Monte Carlo indipendente del calcolo completo su seed propri | (a) FAIL se l'estremo inferiore della frazione di rifiuti `> 10⁻³` (`α_G = 10⁻⁶` nominale); (b) controllo di coerenza (ADR-09.b §b.3, senza potenza dichiarata): quantili 0,01 e 0,99 di `T` stimati da E2c con errore `e_MC` dichiarato da E2c; per ciascuno, l'intervallo Clopper–Pearson bilaterale al 99,9% della frazione dei `T` del prodotto oltre il quantile deve intersecare `[0,01 − e_MC, 0,01 + e_MC]`; (c) con `V = (1 ± 0,25)V_piano`, `n ≥ N_NOISE_MIN`: FAIL se l'estremo inferiore della frazione di non rifiuti `> 10⁻³` | (a) rifiuti `2·10⁻³` |
| NOISE-03 | forma sbiancata | E, S | atteso in frazioni sui casi piccoli; Monte Carlo con covarianza nota | E: uguaglianza entro la regola I; S: come NOISE-01 (a) | come NOISE-01 (a) |

Le altre prove sono di classe B o E (§12), con tolleranza 0 dove l'oracle riproduce le operazioni nell'ordine del contratto, altrimenti la regola I (ADR-09.b §b.3).

### 9.4 Regole sul bias derivato

Il bound sistematico `σ_sys` di G-PSF non è un `b_d`: fa parte del risultato pubblicato; PSF-01 sottrae lo spostamento realizzato e PSF-03 prova che `σ_sys` ne copre la parte di H-SRC. Se E2c o E3b danno `b_d > 0,75·σ_CR` per un parametro in un punto della griglia del dominio, la prova P non ha un criterio valido in quel punto: si ferma il metodo e decide il coordinatore (formulazione, dominio), senza allentare `m_P` (ADR-09.b §b.3, «Regole comuni»).

### 9.5 Che cosa fissa il protocollo E1

Seed del gate disgiunti da E2c, E3a, E3b; `K` per test dalla potenza delle alternative di §9.3; griglie di SNR, FWHM, ellitticità, affollamento; varianti piano esatto, `observed_clamped`, CFA; `m` per test; i valori numerici di `P_b`, `e_b`, `m_EC`, `b_d` calcolati dagli oracle prima della misura. E1 non cambia criteri né margini di questo contratto.

### 9.6 Dati reali e gate

PUB-LFC-01 (g `ccd.037.0.fits`, i `ccd.043.0.fits`): classe R (bit-identità, ordine, esiti tipizzati) e C (conteggi, distribuzioni). PUB-REG-01: classe C, primo controllo «saturazione valutata» = `true` con `saturation_adu` = 65535. G-NOISE-L `inconsistent` su PUB-LFC-01: T-M3E-REAL-01 verifica stop tipizzato e riproducibile, il punto 6 del gate resta aperto, il modello di rumore torna a M3.c (L5 (i)). Gate: `plans/M3e.md` §9.

## 10. Failure mode, warning e provenance

Stop (nessun artefatto, provenance dell'arresto con categoria, codice, contesto; NC-21):

| Codice | Categoria | Quando | Contesto |
|---|---|---|---|
| `stars.param.<nome>` | `metadata_missing` / `invalid_input` | ricetta (§2.2), senza nodo | parametro, valore, dominio |
| controlli 1-9 di §2.1 | vedi tabella | preflight | campo, valore |
| `sched.job_exceeds_budget` | `budget` | ADR-06 | `minimum_feasible_bytes`, `budget_bytes`, residenza |
| `resources.planner_input` | `invalid_input` | ADR-06 | campo |
| `stars.max_candidates` | `limit_exceeded` | §6.2, ogni passo | `N_c`, passo |
| `stars.no_valid_pixels` | `invalid_input` | nessun pixel valido con fondo definito | conteggi |
| `stars.median_sum` | `numeric` | somma non finita dei due centrali (§6) | statistica |
| `stars.background_not_evaluable` | `incompatible` | §6.1 | nodi, motivi |
| `stars.noise_inconsistent` | `incompatible` | §6.5 | statistiche di G-NOISE-L |
| `stars.none_detected` | `incompatible` | zero stelle `measured` (L9) | conteggi per stato |
| `stars.output_bytes` | `limit_exceeded` | §8 (somma dei documenti oltre `N_c·Q_o + O_0`, o un documento oltre `json_limits::max_file_bytes`) | documento, byte, limite |

Avvisi (nel report, il nodo pubblica): `too_few_stars` (scoring assente), G-NOISE-L `not_evaluable` (SNR assente), G-PSF `invalid`, `invalid_start`, `undersampled_regime` e `wings_truncated` con conteggi, `radiometric_blocked`, stelle `fit_failed` e `undersampled` con conteggi, fondo indefinito, `compact_undetermined`. Provenance: soglia, kernel, famiglia, maschere (conteggi), modello del fondo e chiave del nodo del piano di varianza, versione dell'operatore e del contratto, piano di memoria (§10.5 campo 10).

## 11. Ottimizzazione

ROI, downsampling per la detection e refine a piena risoluzione (campo 11 del piano): fuori da P0. Ammesse senza emendamento solo le ottimizzazioni che non cambiano un bit dell'uscita (stesse operazioni nello stesso ordine). Costo di filtro e fit: baseline di NFR-TEST-03 (carichi B1, B2), nessuna soglia di tempo.

## 12. Test pianificati

Righe in `docs/test-matrix.md`, sezione «M3.e: ID di lavoro di C-04»; mappa `tests/trace/M3e.tsv`.

| ID | Clausola verificata | Classe | Unità |
|---|---|---|---|
| T-M3E-DEV-01 | §4.2 (record e nomina) | non di gate | E3a |
| T-M3E-DEV-02 | §4.3 | non di gate | E3b |
| T-M3E-NODE-01 | §2.2: chiave, parametri assenti o fuori dominio senza nodo (domini legati compresi: `edge_margin_px`, `min_fwhm_px`, `hfd_radius_px` nelle varianti mono e CFA), `stars.kernel`, `stars.profile`, parametri CFA senza `cfa_fit_channel` | B | E4 |
| T-M3E-DOM-01 | §2.1 controlli 1-9 nell'ordine (`shot_estimator` diverso da `observed_clamped` compreso), 0 calcoli, nessun artefatto (prestacked senza varianza, RAW non calibrato, RGB da file, `marginal`, X-Trans compresi) | B | E4 |
| T-M3E-MEAS-01 | §2.3: insieme geometrico e radiometrico, `radiometric_status`, flusso non radiometrico | B | E4 |
| T-M3E-PHI-01 | §6.1: Φ del prodotto contro l'oracle razionale che riproduce ogni arrotondamento, tolleranza 0 (E); contro `Φ` vero, entro il bound analitico `B(x)` calcolato dall'oracle per ogni punto (D); bit-identità fra percorsi | E, D | E5 |
| T-M3E-BKG-01 | §6.1: valore esatto su campi costanti; su piani senza esclusioni, celle con `n` pari e dispari, tolleranza 0 contro l'oracle che riproduce la mediana del progetto e l'interpolazione (E) e bound D contro il piano analitico; stop `stars.median_sum`; esclusioni e nodi non valutabili; estrapolazione; `wᵀCw` diagonale e non diagonale contro l'oracle; valore su `marginal` senza covarianza uguale bit a bit; varianza della mediana contro `(π/2)` di Monte Carlo come coerenza | E, S di coerenza, B | E5 |
| T-M3E-NOISE-01 | §6.5, §9.3 | S con potenza | E5 |
| T-M3E-NOISE-02 | §6.5: esiti, motivi (`too_few_background_pixels`, `clamped_outside_domain`, `covariance_absent`, `covariance_not_pd`, `cross_cell_covariance`), effetti (SNR assente, stop `stars.noise_inconsistent`, G-PSF `invalid`) | B | E5 |
| T-M3E-NOISE-03 | §6.5 forma sbiancata: casi piccoli in frazioni, stessa `T` di N1 con un fattore diagonale (soglie della forma sbiancata), margine di linearizzazione, falso rifiuto | E, S | E5 |
| T-M3E-DET-01 | §6.2: filtrato, `σ_f`, `ρ`, soglia esatta, componenti, àncora, compatti, sovrapposti, bordo, saturi, maschera dilatata, due passi | E, B | E6 |
| T-M3E-CFA-01 | §6.9: superpixel, maschere, mappatura delle quattro fasi, stampo sul canale dentro l'immagine al margine minimo, unità dei parametri (regola dei compatti con `min_fwhm_px/2`, separazione e bordo in pixel nativi), mappa del fondo del canale con la sua esclusione | E, B | E6c |
| T-M3E-CFA-02 | §6.9, H-FWHM: `undersampled` sotto `undersampled_fwhm_px`, nessun fit sul superpixel; estremo superiore `m − 1` pixel nativi (`bound_reached`) | B | E6c |
| T-M3E-FIT-01 | §6.3, H-FWHM: recupero senza rumore entro bound D + E agli estremi del dominio (FWHM 1, 1,5, `(m − 1)/6`, `0,95·F_max`; flag `undersampled_regime` e `wings_truncated`; oltre `F_max` `bound_reached`); pixel saturi e invalidi mai usati; esiti `not_converged`, `bound_reached`, `degenerate`, `too_few_pixels`, `invalid_start` (`F₀ ≤ 0`); `γ` proiettato e arresto regolare in `γ = 0` su stelle gaussiane | D + E, B | E7a |
| T-M3E-FIT-02 | §6.3: covarianza contro Fisher dell'oracle; sandwich; `E[χ²]` | E | E7a |
| T-M3E-PRF-01 | §6.3: profilo integrato e Jacobiano per ogni famiglia nominata | D + E | E7a |
| T-M3E-SAT-01 | §6.2, §6.3 (L7) | B | E7a, E9 |
| T-M3E-MET-01 | §6.6: `e₁`, `e₂`, `FWHM_eq` e le loro incertezze (finite anche nel caso circolare), grandezze derivate senza `_sigma`, contro l'oracle; HFD discreta contro l'oracle razionale con la definizione univoca (nodi a pari distanza, primo attraversamento, `r_½ = 0`, `hfd_undefined`, `hfd_slope_undefined`) (E) e contro il diametro a metà flusso dell'immagine pixelata (D, bound per caso: flusso nell'anello `|d − r_½| ≤ √2/2` diviso `2S'(r_½)`); SNR assente con motivo | E, D + E, B | E7b |
| T-M3E-PSF-01 | §6.7, §9.3, H-FWHM: griglie con `m` fissato (63 e 15) dagli estremi 1 px a `F_max`, spostamento realizzato sottratto | P (verifica S), E | E8 |
| T-M3E-PSF-03 | §6.7, §9.3: `σ_sys` copre lo spostamento di H-SRC (B); parte statistica coerente con `Var(e_j)` | B, S di coerenza | E8 |
| T-M3E-PSF-04 | §7.1: mappa del fondo e maschera pubblicate in `astro.psf.v1`, schema, byte canonici, `sha256`, ricostruzione bit a bit di `b̂ᵖˢᶠ` dai nodi pubblicati, decodifica della maschera, dimensione entro `MSK` e `stars.output_bytes` oltre | B | E8, E9 |
| T-M3E-PSF-02 | §6.7: `too_few_stars`, `psf_stamp_outside`, `σ_sys` e la covarianza con la varianza dei nodi contro l'oracle su casi costruiti, `m_psf` e `c_psf`, `psf_variable` (FWHM con `z_V`, forma con χ² a 2 gradi e bound sistematico sottratto), `variability_not_evaluable`, `noise_model_not_consistent`, `background_not_fixed`, `nonlinear_input` | B | E8 |
| T-M3E-SCORE-01 | §6.8: punteggio e intervalli contro l'oracle (indice `j` contro la binomiale esatta in aritmetica razionale); `too_few_stars` sotto 3 | E, B | E9 |
| T-M3E-REP-01 | §7.1: cinque documenti, byte canonici, lettori, rifiuto di versione e convenzione, `null` con motivo, provenance | B | E9 |
| T-M3E-DET-02 | §8: ordine e bit-identità con 1, 2, 4 worker, `tile_rows`, riesecuzione | B | E9 |
| T-M3E-ZERO-01 | §10: `stars.none_detected`, `stars.no_valid_pixels`, nessuna lista vuota | B | E9 |
| T-M3E-MEM-01 | §8, ADR-06 casi ea-es | B | E10 |
| T-M3E-OUT-01 | §8: somma dei documenti oltre `N_c·Q_o + O_0` e documento oltre `json_limits::max_file_bytes` (limiti ridotti iniettati nel test) → `limit_exceeded`, `stars.output_bytes` in `finalize`, nessun file scritto | B | E10 |
| T-M3E-JOB-01 | voce del registro e suite T-M3BASE-* | B | E10 |
| T-M3E-FBK-01 | §6.3, §6.5, §6.7, §10: nessun percorso alternativo (soglia MAD, centroide per momenti, altra famiglia) | B | E10 |
| T-M3E-C04-01…05 | §9.3 | S, P | E11 |
| T-M3E-NEB-01 | §3 H-BKG: conteggi nel record | C | E11 |
| T-M3E-REAL-01 | §9.6 | R, C | E12 |

## 13. Modifiche ad altri documenti

- ADR-06, «Estensione M3.e»: `BKG` con due mappe del fondo per CFA e frase su M2 (§8); casi ef ed eg ricalcolati (V, `memory`); accettato (DI-M3 punto 87 j). In più, per G-PSF (§6.7, §7.1): `m_p = 3m − 2`, `T_bkg = 16·max(c, 2·m_p)²`, `T_psf = 8·m_p²·(5 + 2p_max)` in `per_task_s`, `MSK` (mappa e maschera pubblicate) in `OUT`, record `Q_m = 256`; tabella ricalcolata (V, `memory`: casi ea, ec, ed, ef, eh, ei).
- `docs/test-matrix.md`: righe di §12 precisate, T-M3E-PHI-01 e T-M3E-OUT-01 nuove.
- `tests/trace/M3e.tsv`: T-M3E-PHI-01 sotto F-REG-01 e G-NOISE-L, T-M3E-OUT-01 sotto F-REG-01.
- `plans/M3e.md`: E7a ed E8 dopo K2a di M3.k (DI-M3 punto 87 g).
- `plans/M3c.md`, offerta di C6 a M3.e: estesa a `shot_estimator` e `conversion_gain_e_per_adu` del light (DI-M3 punto 87 h).
- Nessuna modifica a ADR-03.b (§b.13 rimanda qui), a BASE §2.5, a `preflight_table`, ad ADR-17 (nessun valore nuovo di `shot_estimator`).

## 14. Limiti dichiarati

- I margini `m_hi`, `m_lo` e il margine di linearizzazione di G-NOISE-L sono derivati all'ordine dominante con un fattore 4 scelto, non dimostrati come maggiorazioni; li verifica E2c(3) nel dominio. Anche `t_obs` in media quadratica è un'approssimazione al secondo ordine.
- G-NOISE-L sui CFA controlla le somme dei quattro canali: un errore di scala di un solo canale si vede diluito.
- G-NOISE-L richiede almeno 80 000 pixel di fondo usati: su frame piccoli è `not_evaluable` e l'SNR manca.
- `t_max = 0,4` esclude i frame con rumore di fondo sotto 2,5 e⁻ per pixel (CMOS a basso rumore, pose brevi, banda stretta): G-NOISE-L `not_evaluable`, SNR assente, G-PSF `invalid`.
- L'incertezza del fondo usa l'efficienza asintotica gaussiana della mediana.
- Il bound sistematico di G-PSF vale con `ε_u ≤ 0,01` (H-SRC); la parte statistica dei nodi usa la varianza asintotica della mediana (§6.1). Il bound è una maggiorazione sui valori peggiori dello spostamento: conservativa, non cala con `N` (§4.5).
- Su immagini piccole con FWHM grandi lo stampo di G-PSF (fino a `3m − 2`) può uscire dall'immagine per molte stelle (`psf_stamp_outside`): sotto 10 stelle ammesse G-PSF è `invalid` con `too_few_stars`, per i dati, non per il dominio.
- La regola dei compatti non rigetta cosmici di tre o più pixel e, con `min_fwhm_px < 1,2` (CFA `< 2,4`), quelli di due pixel uguali.
- HFD con fondo del fit tenuto fisso nell'incertezza; con centro esattamente sul centro di un pixel che contiene metà del flusso, `HFD = 0` (discretizzazione).
- Residenza intera: un sensore il cui minimo supera il budget si ferma.
- I riferimenti di DI-M3 rimandano a un file del checkout principale non ancora versionato.
- Nessun test è eseguito.

## 15. Questioni aperte per il coordinatore

Decise (DI-M3 punto 87): `exp` e `log` da CORE-MATH con K2a (g); componenti `(e₁, e₂)` al posto dell'angolo (f); gain e `shot_estimator` dal report della `.b` (h); celle senza covarianza fra loro come obbligo del chiamante, in H0s (i); emendamento di ADR-06 (j).

Dipendenza (decisione del coordinatore, complemento del punto 87 g): K2a di M3.k adotta da CORE-MATH anche `log1p`, con lo stesso audit di `log`; E7a ed E8 dipendono da K2a.

1. **Brevetti**: ricerca da ripetere al Gate M3.e passo per passo (§5).
