# Contratto C-07: pila di frame allineati

Stadio: C-07 (registro riga 3436, stadio `M3.entry`; `decided_by` ADR-09.b, riga 4120; testo §10.8, righe 1455-1469). Requisiti: F-STK-01 (riga 1866), F-STK-02 (riga 1867), F-STK-03 (riga 1868; `verified_by` T-STK-03, riga 3775; testo del test riga 2346); uscita §21.5 (riga 2690). Archi: F-STK-01 `requires_all` F-REG-03, F-CAL-06.b, C-07 (righe 3758-3760); F-STK-02 `requires_all` F-REG-03 (riga 3761); F-STK-03 `requires_all` F-STK-01, F-STK-02, F-REG-01 (righe 3762-3764); M3.h `requires_all` F-STK-03 (riga 4250). Testo normativo: §8.8 (righe 1069-1104), §7.3 (riga 702), §8.12 punto 5 (riga 1147), §8.13 (righe 1166-1167). Dipendenze fra contratti: [ADR-09.b](ADR-09-algoritmi.md) §b.1-§b.4 (riga h di §b.2, riga C-07 di §b.4); [ADR-17.b](ADR-17-varianza.md) §b.1, §b.3, §b.4, §b.6, §b.8, §b.10, §b.11, §b.12; [ADR-03.b](ADR-03-pixel-maschere.md) §b.4, §b.5, §b.6, §b.13, §b.14 (riga `stack`), §b.20; [C-02.b](C-02-master.md) §b.1, §b.4, §b.6, §b.8 (metodi e kernel riusati); [ADR-06](ADR-06-budget-scheduler.md), «Estensione M3.h»; [BASE-confini](BASE-confini.md) §2, §3. Dipendenze da contratti in altri rami: C-04 §6.6 e §6.8 (FWHM equivalente, HFD e scoring per frame `astro.stars.score.v1`, E0b di M3.e); C-06 (righe del resampling, politica dei bordi, grandezza conservata, G1 di M3.g); C-03 (righe del debayer, D0b di M3.d). Lacune decise: `docs/decisions/M3h-lacune.md` (L1-L21; punti 77 e 100 di `docs/decisions/M3-interfacce.md`, e punti 51 b, 53, 65 d). Unità che lo implementano: H1-H12 di `plans/M3h.md`; le misure di C-04 sulla pila sono di H0s.

Ogni clausola è una **regola** (vincolo del prodotto, verificato dal test indicato), un **fatto** (con derivazione o fonte) o un'**ipotesi** (dichiarata, con il test o il limite che la riguarda).

Fuori da C-07, ognuno con stop o motivo dichiarato:

- **Normalizzazione fra frame**, pedestal e gradienti variabili: F-STK-05 (P1, M6.f). La pila non normalizza; l'uguaglianza dei livelli è un'ipotesi con il controllo dichiarato di §2.5 (L10).
- **Rejection avanzata** (residui normalizzati, Chauvenet, ESD, linear fit clipping) e confronto dei metodi robusti: F-STK-04 (P1, M6.f).
- **Mediana pesata** e mediana o winsorized con pesi per frame: un altro stimatore, senza `κ` in C-02.b né in `robust_kappa`. Una ricetta con pesi e un metodo d'ordine si ferma (§10).
- **Drizzle**: F-STK-06 (P1, M6.e). **Pile per filtro, multi-sessione e combinazione di pile importate** (`prestacked` in ingresso): F-STK-07 (P1, M6.f); la riga `stack` non ammette `prestacked` (`op.phase_blocked`). **Mosaici**: F-STK-08 (P2, M9.a). **Bersagli mobili**: F-STK-09 (P2, M9.e).
- **Pila di CFA prima del debayer**: nessun ID nel registro; il resampling di una CFA è vietato (`resample.cfa_input`, C-06), quindi non esistono CFA allineate. Layout `cfa`: stop di §10.
- **Misure di C-04 sulla pila** (lista, PSF, G-PSF, G-NOISE-L, nodo `stack.stars`): emendamento di C-04 di H0s (L16-L20). Qui solo ciò che la pila espone a quelle misure (righe di §6.7, report di §10.3).
- **Costo misurato delle covarianze per riferimento**: baseline B1 di M3.s (NFR-TEST-03, L15); la pila registra solo contatori (§11).
- **Export** di pila, conteggi e `Neff` in un solo file: C-10.b, NFR-EXP-01.b (M3.s). **Resa del report nella GUI**: M4.

## 1. Problema matematico

**Stimando.** `N` frame allineati sulla stessa griglia d'uscita, indicizzati nell'ordine canonico (§8), osservano per ogni piano `c` e pixel `p` lo stesso stimando:

```
y_{i,c}(p) = S_c(p) + e_{i,c}(p),   E[e_{i,c}(p)] = 0
```

Regola: `S_c(p)` è l'intensità della scena convoluta con la PSF effettiva della pila nel piano `c`, `P_{S,c} = Σ_i a_{i,c} P_{i,c}`, sulla griglia d'uscita, nella grandezza conservata comune ai frame (`surface_brightness` o `integrated_flux`, ADR-03.b §b.20), dove `P_{i,c}` è la PSF del frame `i` nel piano `c` e `a_{i,c} = w_{i,c} / Σ_j w_{j,c}` il suo peso normalizzato (con pesi per piano la PSF effettiva cambia da canale a canale, §3). Fatto: con `P_{i,c}` normalizzate `∫ P_{S,c} = Σ_i a_{i,c} = 1`, quindi il flusso integrato di una sorgente puntiforme non dipende dai pesi, mentre la forma della PSF della pila sì (§8.8, riga 1082: «il contratto deve specificare se stima intensità sulla griglia, brillanza o flusso con risposta PSF dichiarata»). Il modello del rumore del frame è quello dei suoi piani di varianza (ADR-17.a) e delle covarianze per riferimento (ADR-17.b §b.4).

**Valore.** Per ogni piano e pixel, `V(p)` è l'insieme dei frame con campione valido (nessun bit acceso, §7.1), `m = |V(p)|`, e `K(p) ⊆ V(p)` l'insieme tenuto dopo la rejection (`K = V` senza rejection). Con `z_1 ≤ … ≤ z_m` i campioni di `V(p)` nell'ordine totale di §8:

| `combine` | `rejection` | `Ŝ(p)` | Pesi |
|---|---|---|---|
| `single` | `none` | `y_1(p)` | — |
| `mean` | `none` | `(Σ_{i∈V} y_i) / m` | `w_i = 1` |
| `weighted_mean` | `none` | `(Σ_{i∈V} w_i y_i) / (Σ_{i∈V} w_i)` | per frame, §6.2 |
| `median` | `none` | `m` dispari: `z_((m+1)/2)`; `m` pari: `(z_(m/2) + z_(m/2+1)) / 2` | uniformi, implicite |
| `winsorized` | `none` | `(Σ_k v_k) / m`, `v_k = z_(g+1)` per `k ≤ g`, `z_(m−g)` per `k > m − g`, `z_k` altrimenti; `g = winsor_g` | uniformi, implicite |
| `mean` | `sigma_clip` | `(Σ_{i∈K} y_i) / \|K\|` | `w_i = 1` |
| `weighted_mean` | `sigma_clip` | `(Σ_{i∈K} w_i y_i) / (Σ_{i∈K} w_i)` | per frame, §6.2 |

**`sigma_clip`** (L2 = A, punto 77). Regola: la selezione è la procedura di C-02.b §b.1 sui campioni di `V(p)` con `μ` e `s` non pesati, soglie strette, parametri `clip_kappa_low`, `clip_kappa_high`, `clip_max_iter`, `clip_min_kept`; poi la media (pesata per `weighted_mean`) dell'insieme tenuto `K(p)`. La differenza di rumore fra frame entra nei pesi, non nella soglia. Un insieme tenuto con meno di `clip_min_kept` campioni rende il pixel invalido (§7.1).

**Grandezze per pixel** (§7.3 riga 702: grandezze distinte): `m` (campioni validi prima della rejection), `|K|` (campioni tenuti), coverage (§7.2), `Neff = (Σ_{i∈K} w_i)² / Σ_{i∈K} w_i²` (ADR-09.b riga h), varianza (§6.4, §6.5).

**`N` basso** (§8.8 riga 1086, F-STK-01). Regola: con `N = 1` il solo metodo è `single`; con `N = 2` nessuna rejection; con `N = 3` la mediana limita un campione anomalo ma il prodotto non dichiara mai un outlier identificato: il report porta `outlier_identification = not_claimed` per ogni metodo, e i campioni tolti da `sigma_clip` sono «rifiutati dalla regola», non «outlier identificati».

**Perdita dopo la selezione** (F-STK-01, NC-21). Regola: un frame perso dopo la selezione ferma il job (§10, L4 = A); un campione perso in un pixel segue la regola per pixel di §7.1 (L3 = A3): stesso metodo con `m` campioni, oppure pixel invalido; mai un metodo, un parametro o un insieme di frame diversi.

## 2. Dominio, unità e prerequisiti

### 2.1 Ingressi

Regola (L11 = E, punto 77). Percorso del prodotto: le uscite dei nodi `warp.resample` del progetto sulla stessa griglia (I5, I6 di `plans/M3h.md`), compreso il frame di riferimento (traslazione nulla, punti 5 e 6). In più, immagini lette da file attraverso il confine di lettura verificata (BASE §2.5), con l'ammissione di ADR-17.b §b.8 prima di ogni calcolo:

- `variance_scope = marginal` letto da file, o portata assente con piano presente (`variance.scope_unknown`, punto 16): ingresso senza riferimento, `unsupported`, `var.marginal_input`, 0 calcoli;
- `variance_scope = independent`: ammesso per H-IND (ADR-17.b §b.1), con l'ipotesi `imported_independence_not_verified:<digest>` nel report. La stessa ipotesi vale per ogni frame la cui catena parte da un'immagine importata, anche attraverso il resampling (L10 A di M3.g): per quei frame il termine dei master non si compone (manca `covariance_sources`) e la disgiunzione dei master si verifica solo fra i frame del prodotto.

Layout ammessi: `mono`, `rgb`, `multi_plane` (da 1 a 16 piani), uguale per tutti gli ingressi; `cfa`: stop (`stack.layout_cfa`).

### 2.2 Ricetta e nodo

Il nodo `stack.combine` contiene gli ingressi nell'ordine canonico (§8), la ricetta e `stack_algorithm_version`. Parametri, tutti senza default; un parametro di un metodo non scelto presente è uno stop:

| Parametro | Dominio | Con |
|---|---|---|
| `combine` | `single`, `mean`, `weighted_mean`, `median`, `winsorized` | sempre |
| `rejection` | `none`, `sigma_clip` | sempre |
| `clip_kappa_low`, `clip_kappa_high` | f64 finito > 0 | solo `sigma_clip` |
| `clip_max_iter` | intero ≥ 1 | solo `sigma_clip` |
| `clip_min_kept` | intero in `[2, N]` | solo `sigma_clip` |
| `winsor_g` | intero ≥ 1, `2g + 1 ≤ N` | solo `winsorized` |
| `weights_source` | `declared`, `quality_noise` | solo `weighted_mean` |
| `weights` | mappa da chiave del nodo d'ingresso (o digest del file) a un f64 finito > 0, una voce per ingresso; chiave mancante, in più o ripetuta → `stack.param.weights` | solo `declared` |
| `quality_metric` | `fwhm_eq`, `hfd` | solo `quality_noise` |
| `min_samples_per_pixel` | intero in `[n_min(metodo), N]` (§2.3) | sempre |
| `exposure_rel_tol` | f64 finito ≥ 0 | sempre |
| `level_rel_tol` | f64 finito > 0, oppure `none` | sempre (L10 = B, punto 77) |
| `scale_rel_tol` | f64 finito ≥ 0 | solo con ingressi `surface_brightness` (§2.5; punto 100 f) |
| `selection` | documento canonico della selezione (frame candidati esclusi con motivo, dichiarati da chi crea il nodo), oppure `null` | sempre |

Il report porta `weights_source` con il valore `uniform` per i metodi senza pesi (punto 39).

### 2.3 Domini dei metodi

| `combine` | `rejection` | `N` | `n_min` (minimo per pixel) |
|---|---|---|---|
| `single` | `none` | 1 | 1 |
| `mean`, `weighted_mean` | `none` | 2 … 2^24 | 1 |
| `median` | `none` | 3 … 1024 | 1 |
| `winsorized` | `none` | `2g + 1` … 1024 | `2g + 1` |
| `mean`, `weighted_mean` | `sigma_clip` | 3 … 2^24, non inerte in `N` | `clip_min_kept` |

Regole e fatti:

- `N > 1024` con `median` o `winsorized`: fuori dominio (punto 77). Fatto: 1024 è `kappa_n_max` (`src/core/include/astro/master_kappa.hpp:15`), il dominio entro cui `κ` è verificato (C-02.b §b.2, T-M3B-C02-05).
- `N ≤ 2^24`: fatto, i piani del conteggio sono f32 (L7 = B) e rappresentano esattamente gli interi fino a 2^24; con pesi uniformi `(Σ w)² = m² ≤ 2^48 < 2^53`, quindi `Neff = m` esatto in f64 (§6.3).
- `sigma_clip` inerte in `N`: nessuna delle due disuguaglianze `(N − 1)² > κ² N` vale per `κ ∈ {clip_kappa_low, clip_kappa_high}`, confrontate in aritmetica esatta sui valori f64 (Samuelson, C-02.b §b.1; codice riusato `samuelson_admits`, `src/core/master.cpp:252`). Fatto (verificato da `tools/m3h_conti.py`): il primo `n` non inerte vale 6 con `κ = 2`, 9 con `κ = 2,5`, 11 con `κ = 3`, 15 con `κ = 3,5`, 18 con `κ = 4`.
- Su un pixel con `m < N` la rejection può essere inerte anche quando non lo è in `N` (§7.1): regola d'inerzia per pixel di L3 = A3, leggibile dai piani del conteggio.
- `min_samples_per_pixel` è libero nell'intervallo `[n_min, N]`: chi vuole che nessun pixel valido di una pila con rejection sia privo di rejection possibile dichiara il primo `n` non inerte (11 con `κ = 3`; opzione A2 di L3, contenuta in A3).
- Pesi: `weights` e `weights_source` solo con `weighted_mean`; con ogni altro metodo i pesi sono vietati, quindi mediana e winsorized hanno pesi uniformi per costruzione (L1 = B).

### 2.4 Proposta a priori

Regola (ADR-09.b riga h; L1 = B, punto 77): la proposta segue la forma e la tabella di C-02.b §b.4, colonna dei ruoli non flat, ed è una funzione di `N` applicata prima di guardare i campioni. Non inventa parametri, quindi non propone mai `weighted_mean`, `winsorized` né `sigma_clip`.

| `N` | Proposta | Motivo riportato |
|---|---|---|
| 1 | `single` | `n_single`: copia del frame con la sua varianza, nessuna rejection |
| 2 | `mean` + `none` | `n_low`: nessuna rejection statistica con due campioni |
| 3 … 1024 | `median` + `none` | `robust_without_parameters`; il motivo dichiara che la pila non avrà righe (§6.7) e che i consumatori per riferimento si fermeranno con `var.marginal_input` |
| > 1024 | `mean` + `none` | `kappa_domain`: `median` fuori dal dominio di `κ` |

La scelta fra proposta e alternativa esperta si registra nel report (`proposal`, `proposal_followed`; avviso `proposal_not_followed`). La catena di PUB-REG-01 (H11, O8) dichiara `mean` + `sigma_clip`, perché le misure di `stack.stars` richiedono le righe (punto 77).

### 2.5 Precondizioni dello stimando

Regola: tutte prima di ogni lettura di campioni, dagli header (`peek_header`, senza prenotazioni nel pool), nell'ordine di §10.1; una difformità ferma con i digest degli ingressi nel contesto:

- stesse larghezza, altezza, layout, numero di piani, `sample_type`, `pixel_unit`;
- riga `stack` di ADR-03.b §b.14: fase `calibrated`, linearità `linear` (`require_operation_allowed`, `src/core/operations.cpp:83`);
- stessa presenza del piano di varianza; coverage presente su ogni ingresso (L6 la usa; nessun valore implicito per un'immagine senza coverage);
- `exposure_s` presente e `max_i t_i / min_i t_i − 1 ≤ exposure_rel_tol` (criterio simmetrico: l'ammissione non dipende da quale frame ha il digest minore);
- stato del WCS e WCS identici su tutti gli ingressi, anche tutti `absent` o tutti `invalid` (l'uscita porta lo stato comune); nessuna chiamata a G-WCS (punto 65 c); stessa `conserved_quantity`, assenza compresa (ADR-03.b §b.20); card dell'elenco chiuso di ADR-03.b §b.20 uguali (H3g);
- con `conserved_quantity = surface_brightness`: `max_i |det J_i| / min_i |det J_i| − 1 ≤ scale_rel_tol`, con `J_i = ∂x_light/∂x_ref` della trasformazione del frame letta dall'artefatto della registrazione (punto 88; la parità cambia solo il segno del determinante); oltre: `incompatible`, `stack.mismatch.scale`, con i valori e il rinvio a `integrated_flux` nel contesto. Motivo: in `surface_brightness` il valore è la brillanza per pixel nativo e la somma di una sorgente sui pixel d'uscita vale `F / |det J_i|` (§6.2), quindi frame con scale diverse non osservano lo stesso stimando; `integrated_flux` rende i frame confrontabili. Con `integrated_flux` `scale_rel_tol` è vietato (parametro non usato).

**Livelli** (L10 = B con dichiarazione obbligatoria, punto 77). Per ogni frame `i` e piano `c`, `ℓ_{i,c}` è la mediana (regola del progetto, ADR-16.a §6) dei campioni sull'impronta comune: pixel validi nel piano `c` in tutti gli `N` frame. Diagnostica sempre calcolata e riportata (caratterizzazione). Con `level_rel_tol` = un valore `τ`: `ℓ̄_c = (Σ_i ℓ_{i,c}) / N`; `ℓ̄_c ≤ 0`, non finito o impronta comune vuota → stop `stack.level_undefined`; `|ℓ_{i,c} / ℓ̄_c − 1| > τ` per un frame → stop `stack.level_mismatch`, con i livelli nel contesto. Con `none`: nessun controllo, avviso `level_not_checked` e ipotesi `stationary_mean_not_verified` nel report. Il controllo non corregge nulla: o la pila si fa sui livelli dichiarati, o si ferma.

## 3. Ipotesi e limiti

- **Stesso stimando** (`stationary_mean`): fondo e trasparenza uguali fra i frame. Non verificata, salvo il controllo dei livelli di §2.5. Con nuvole o fondi diversi la media resta definita, ma il valore è la media pesata di stimandi diversi e la soglia di `sigma_clip` scarta di preferenza i campioni dei frame più chiari: limite, misurato in T-M3H-SNR-01 (classe C).
- **PSF diverse**: lo stimando contiene `P_S`, che dipende dai pesi (§1). Con rejection o mediana e PSF diverse il nucleo delle stelle più nitide può essere rifiutato o compresso: perdita di segnale misurata come limite (T-M3H-SIG-01, parte C).
- **H-IND** (ADR-17.b §b.1): esposizioni distinte indipendenti; immagini importate indipendenti fra loro e dalle sorgenti del progetto (`imported_independence_not_verified`).
- `mean`, `weighted_mean` a pesi dichiarati: varianza esatta al primo ordine (§6.4). Pesi `quality_noise`, `sigma_clip`, `median`, `winsorized`: approssimazioni dichiarate (`variance.fixed_weight_approximation`).
- `median`, `winsorized`: piano `κ` e blocco `λ_T` sotto `iid_gaussian` e `continuous_samples` (C-02.b §b.3); con varianze diverse fra i campioni del pixel `v̄` è un'approssimazione; caratterizzazione in T-M3H-BIAS-01 (classe C).
- **Saturazione** (punto 100 d): un campione saturo esce dal pixel (§7.1), quindi dove saturano solo i frame più brillanti il valore è distorto verso il basso (censura). Il pixel resta valido con il segno `saturated_sample_count > 0` (§7.3) e la regola per i consumatori di §7.3; limite in §14.
- **PSF per canale**: con pesi `quality_noise` per piano `P_{S,c}` cambia da canale a canale, quindi i colori misurati con aperture finite e gli aloni cromatici dipendono dai pesi; limite in §14.
- `sigma_clip` con frame eteroschedastici: soglia unica su `s` non pesata (L2 = A); limite, caratterizzato in T-M3H-BIAS-01.
- Modello dei pesi `quality_noise` (§6.2): ipotesi H-DIL e fondo dominante; un errore del modello cambia solo l'efficienza, mai il valore atteso né la varianza dichiarata (§6.2, fatto).

## 4. Alternative e scelta

Confrontati i metodi di §10.8 campo 4 (riga 1462): media, media pesata, mediana, sigma clipping, winsorized. Stanno nella stessa formulazione P0 (ADR-09.b §b.1: stesso stimando, stesso modello, elencati dal campo 4). Ciascuno è disponibile come scelta esperta nel suo dominio; la proposta a priori è quella di §2.4.

- **Varianza dei metodi d'ordine** (L1 = B): piano `κ(m)·v̄_ind + V_M`, nessuna riga. Scartate: righe congelate (varianza sbagliata di un fattore che cresce come `2n/π`), righe equivalenti `√(κ/m)` (covarianze fra pixel sbagliate e non conservative: −25 % e −51 % sui funzionali a somma nulla con correlazione 0,5 e 0,8), nessun piano, mediana fuori da P0 (lascerebbe i cosmici nelle pile con `N` fra 3 e 10). Fatti e conti in `docs/decisions/M3h-lacune.md`, L1.
- **Rejection e pesi** (L2 = A): selezione di C-02.b, poi media pesata dell'insieme tenuto. Scartate: residui normalizzati (inerzia e soglie da derivare da capo, F-STK-04), `sigma_clip` solo a pesi uguali.
- **Campioni persi nel pixel** (L3 = A3): minimo per pixel obbligatorio, inerzia per pixel leggibile dai due piani del conteggio. Scartati: bit «rejection inerte» (un bit significa invalidità, ADR-03.a), pixel invalido appena manca un frame, cambio di metodo per pixel (vietato).
- **Pesi** (L5 = D con correzioni): `declared` (scelta esperta, varianza esatta) e `quality_noise` (peso del prodotto, §6.2). Scartati: solo rumore (non soddisfa «qualità e rumore»), punteggio di C-04 come fattore di qualità (è il ranking, punto 71), rumore stimato sul frame ricampionato (pesa la fase subpixel: col bilineare a mezzo pixel per asse `Σ r² = 1/4`, peso quattro volte quello del riferimento senza differenza di rumore).
- **Coverage** (L6 = A): minimo delle coverage dei campioni validi prima della rejection. Scartate: massimo (nasconde i contributi parziali), media pesata (si avvicina a una somma di pesi, esclusa da ADR-03.b §b.5), unione geometrica (richiede le impronte, non le frazioni).

## 5. Riferimenti indipendenti e stato

Nessuno dei testi è stato riletto in questa unità. Il contratto non dipende da un loro valore numerico: le derivazioni sono in §6 e §9, e i numeri sono ricalcolati da `tools/m3h_conti.py`.

- Statistica robusta: P. J. Huber, *Robust Statistics*, Wiley 1981; P. J. Rousseeuw, A. M. Leroy, *Robust Regression and Outlier Detection*, Wiley 1987 (§10.8 campo 5); punto di rottura ed efficienza della mediana come C-02.b §b.5.
- Disuguaglianza di Samuelson: P. A. Samuelson, *JASA* 63(324), 1968.
- Distribuzione del residuo studentizzato di un campione gaussiano: W. R. Thompson, *Annals of Mathematical Statistics* 6(4), 1935. Funzione di ripartizione di Student con gradi interi in forma finita: M. Abramowitz, I. A. Stegun, *Handbook of Mathematical Functions*, 26.7.3-26.7.4. Lo script verifica la forma chiusa contro l'integrale della densità Beta.
- Pesi e area equivalente di rumore di una PSF: I. R. King, *PASP* 95, 1983; M. V. Newberry, *PASP* 103, 1991; S. B. Howell, *Handbook of CCD Astronomy*, 2ª ed., 2006; B. Zackay, E. O. Ofek, *ApJ* 836, 2017 (somma pesata e coaddizione ottimale).
- Intervallo binomiale esatto: C. J. Clopper, E. S. Pearson, *Biometrika* 26, 1934. Errore d'arrotondamento delle somme: N. J. Higham, *Accuracy and Stability of Numerical Algorithms*, 2ª ed., SIAM 2002 (`γ_n`).

Nessuna derivazione da software esistente (DEC-02, NC-15). **Brevetti**: media, media pesata con l'inverso della varianza, mediana, winsorized, sigma clipping e peso dall'area equivalente della PSF sono metodi classici; la ricerca di brevetti attivi su questi metodi e sulla forma del peso di §6.2 non è stata fatta in H0 (nessun accesso esterno) e si registra al gate di M3.h; un metodo coperto da un brevetto attivo esce da P0.

## 6. Numerica, stabilità e varianza

Accumulo in f64, ordine canonico dei frame (§8), un solo arrotondamento al `sample_type` per ogni grandezza d'uscita.

### 6.1 Valori: ordine delle operazioni

Regola (riuso dei kernel di C-02.b §b.6 parametrizzati da `m`, L14 = A; codice esistente `mean_value`, `weighted_value`, `robust_value`, `clip_value` in `src/core/master.cpp:1242`, `:1267`, `:1296`, `:1338`, che H4a estrae in `combine_kernels`):

- `single`: copia del campione f64.
- `mean`: `s = Σ_{i∈V} y_i` da sinistra a destra, poi `s / m`.
- `weighted_mean`: `p_i = w_i · y_i`; `A = Σ p_i`, `W = Σ w_i`, entrambe sull'insieme (`V` o `K`) nell'ordine canonico; `Ŝ = A / W`.
- `median`, `winsorized`: ordinamento totale (§8); mediana pari: somma dei due centrali, poi `/ 2`; winsorized: `Σ v_k` per `k` crescente, poi `/ m`.
- `sigma_clip`: la sequenza di C-02.b §b.6 sui campioni di `V(p)` (`μ`, `Σ (x − μ)²`, `/ (m − 1)`, `sqrt` IEEE, soglie `κ · s`, confronti stretti); poi la formula del metodo su `K(p)`.

Fatto: ogni operazione è fra quelle che IEEE 754 arrotonda correttamente, quindi l'oracle che riproduce in aritmetica razionale l'arrotondamento al più vicino pari di ciascuna verifica il valore con tolleranza 0 (ADR-09.b §b.3, classe E, punto 1).

### 6.2 Pesi per frame

**`declared`**: `w_i` dalla mappa della ricetta (chiave del nodo d'ingresso o digest del file → peso), mai per posizione; varianza esatta a pesi fissati (§6.4).

**`quality_noise`** (L5 = D, punto 77). Regola:

```
w_{i,c} = q_i / σ̂²_{i,c},   q_i = (r_ref / r_i)²
```

- `r_i` = la metrica dichiarata da `quality_metric`, letta dallo scoring per frame `astro.stars.score.v1` del light del frame (C-04 §6.8): mediana della FWHM equivalente (`fwhm_eq`, `FWHM_eq` di C-04 §6.6) o mediana dell'HFD (`hfd`), in pixel del light. Il documento di scoring deve dichiarare `contains_noise_term: false`; `true` è uno stop (`stack.weights_double_count`). Rumore, fondo, SNR e punteggio di C-04 non entrano in `q_i` (punto 77: il punteggio resta per il ranking).
- `σ̂²_{i,c}` = mediana (ADR-16.a §6) del piano di varianza del **light calibrato** (ingresso del resampling, mai il frame ricampionato) sui suoi pixel validi del canale `c` (per una pila `rgb`, i pixel della CFA del colore `c`, G1 e G2 insieme per il verde; per mono tutti), convertita nella grandezza conservata: `σ̂²_{i,c} = γ_i² · med_c`, con `γ_i = 1` per `integrated_flux` e `γ_i = 1 / |det J_i|` per `surface_brightness`, `J_i` lo Jacobiano costante della trasformazione P0 (traslazione, similitudine, affine) letta dall'artefatto della registrazione, nel verso `J_i = ∂x_light/∂x_ref` (`x_frame = T(F x_ref)`, punto 88; la parità entra solo nel segno, il modulo non cambia); con `conserved_quantity` assente (immagine importata mai ricampionata) `γ_i` non è definito e il peso non è calcolabile (`stack.frame_lost`, `weight_not_computable`).
- Ordine: `e_{i,c} = (γ_i · γ_i) · med_c · (r_i · r_i)` in f64; `e_min,c = min_i e_{i,c}`; `w_{i,c} = e_min,c / e_{i,c}`, quindi `0 < w ≤ 1` e `w = 1` esatto per il frame che realizza il minimo (normalizzazione dichiarata). Regolarizzazione: nessuna (dichiarata; una regolarizzazione cambierebbe lo stimatore senza un modello). `e` o `w` non normali o non finiti: stop `stack.param.weights`.
- Peso non calcolabile (scoring assente o con la metrica assente, per esempio `too_few_stars`; light senza piano di varianza o senza pixel validi nel canale): `stack.frame_lost` con motivo `weight_not_computable` (L4).

**Derivazione** (fatto). Stimando del modello dei pesi: flusso `F` di una sorgente puntiforme isolata, a fondo dominante, stimato in ogni frame calibrato col filtro adattato alla PSF (dove H-IND dà rumore bianco di varianza `σ²_i`). Con `P_i(x) = s_i⁻² P_0(x / s_i)` (ipotesi **H-DIL**: PSF dilatazioni di un profilo comune) `Var(F̂_i) = σ²_i / Σ_x P_i(x)² ≈ σ²_i s²_i / ∫ P_0²`, quindi i pesi a varianza minima della combinazione dei `F̂_i` sono `∝ 1 / (σ²_i s²_i)`. FWHM e HFD sono proporzionali a `s_i` sotto H-DIL. Per una gaussiana ellittica `∫ P² = 1/(4π σ_1 σ_2)`, quindi `FWHM_eq` (media geometrica degli assi, C-04 §6.6) dà il rapporto esatto anche con ellitticità diverse; l'HFD lo dà solo per profili isotropi (ipotesi aggiuntiva dichiarata con `hfd`). La conversione `γ_i` porta `F̂_i` nella grandezza conservata della pila: in `integrated_flux` il flusso si conserva, in `surface_brightness` la somma sui pixel d'uscita vale `F / |det J_i|`.

**Effetto di un errore del modello** (fatto). Con pesi `w_i = (1 + ε_i)/v_i` al posto dei pesi ottimi `1/v_i`, e `π_i = (1/v_i) / Σ_j (1/v_j)`, `Var / Var_min = 1 + Var_π(ε) / (1 + E_π ε)²`: l'errore entra al secondo ordine e solo nell'efficienza; il valore atteso resta `S` per pesi indipendenti dai campioni e la varianza dichiarata usa i pesi effettivi. Esempio verificato dallo script: la differenza fra `Σ_x P²` campionata e `∫ P²` per una gaussiana è al più `3,24·10⁻³` per FWHM ≥ 2 px, che dà una perdita d'efficienza ≤ `1,06·10⁻⁵`. Integrazione sul pixel, profili non dilatati e sorgenti non a fondo dominante sono limiti (§14), con efficienza misurata in T-M3H-BIAS-01.

`σ̂` e `r_i` vengono dai dati: la varianza della pila con `quality_noise` è a pesi congelati, con `variance.fixed_weight_approximation` (ADR-09.b riga h). Il report porta `weights_source`, `quality_metric`, `r_i`, `med_c`, `γ_i`, `e_{i,c}` e `w_{i,c}` (§10.3).

### 6.3 `Neff`

Regola: `s_1 = Σ_{i∈K} w_i`, `s_2 = Σ_{i∈K} (w_i · w_i)` nell'ordine canonico, `Neff = (s_1 · s_1) / s_2`, un arrotondamento a f32 (L7 = B). Pixel invalido: NaN. Fatti: per Cauchy–Schwarz `1 ≤ Neff ≤ |K|`, con uguaglianza a destra se e solo se i pesi di `K` sono uguali; con `w = 1` `s_1 = s_2 = m` esatti e `Neff = m` esatto (`m ≤ 2^24`); con pesi dichiarati tutti uguali a `c ≠ 1` l'errore relativo f64 di `Neff` è al più `γ_{2m+1}`, sotto `2⁻²⁵` per `m ≤ 2^24` (verificato da `tools/m3h_conti.py`), quindi sotto mezzo ulp f32 di `m`, e l'arrotondamento a f32 dà `m` esatto. Per `median` e `winsorized` `Neff = m` (punto 77); l'efficienza `order_equivalent_samples = 1/κ(m)` è una grandezza separata del report (§10.3), non `Neff`.

### 6.4 Varianza a pesi fissati o congelati

Vale per `single`, `mean`, `weighted_mean` e le due varianti `sigma_clip`. Regola (ADR-17.b §b.6, sull'insieme `K(p)` e con i pesi di `K(p)`): la varianza è il pullback fino alle sorgenti. Per ogni frame `i ∈ K(p)` la riga di `y_i(p)` fino alle sorgenti è l'elenco delle coppie `(s, ρ_{i,p,s})`, con `ρ_{i,p,s} = r_{i,p,x} · ρ_{i,·}(x)` (in quest'ordine): `r` dalle righe composte del resampling e del debayer (G7 di M3.g, tipo «riga» di M3.d) e `ρ_{i,L}(x)`, `ρ_{i,M}(x)` dalla sequenza per pixel di ADR-17.b §b.3 (funzioni pure di C9 e C6 di M3.c, punto 61 b); per un'immagine importata `independent` la sorgente è il suo campione e `ρ = r`. Sequenza, in f64:

```
W      = Σ_{i∈K} w_i                                    ordine canonico
per i ∈ K (ordine canonico), per (s, ρ) nella riga di y_i(p) (ordine canonico della riga):
         b = w_i · ρ
         g[s] = b alla prima voce di s, altrimenti g[s] + b      un accumulatore per sorgente
T      = Σ_s (g[s] · g[s]) · v_s                        ordine canonico delle sorgenti: digest dell'artefatto, piano, y, x
Var    = T / (W · W)
```

`v_s` è `Var(L_i(x))` per il campione di un light del prodotto, `Var(M(x))` per un master, il valore del piano per un'immagine importata. Fatti: è §b.6 di ADR-17.b scritta per sorgente (le sorgenti di un light compaiono in un solo frame, quelle di un master possono comparire in più frame e i loro coefficienti si sommano); senza registrazione e senza debayer si riduce a `Σ w_i² Var(C_i(p)) + Σ_{i≠j} w_i w_j Cov(C_i(p), C_j(p))` diviso `W²`. Per `single` il piano è la copia del piano del frame (§6.1), che coincide col pullback in aritmetica esatta.

Regole:

- Il termine dei master è sempre presente quando la pila dichiara una varianza; se le funzioni pure di M3.c (I2) o le righe di M3.g (I8) non esistono, la pila non calcola la varianza come se i frame fossero indipendenti: lo stop è quello della dipendenza mancante.
- Disgiunzione dei master fra tutti i frame del prodotto, prima di ogni calcolo: `unsupported`, `var.master_frames_overlap`, con i digest; per i master esterni con digest diversi `master_frames_disjoint_not_verified:<digest>` nel report.
- `quality_noise` e `sigma_clip`: pesi e insieme congelati, `variance.fixed_weight_approximation`.
- Ingressi senza piano di varianza: con `declared` o senza pesi la pila non ha piano (`variance.absent`, codice derivato di ADR-03.b §b.13), mai una varianza inventata; con `quality_noise` il peso non è calcolabile (`stack.frame_lost`, `weight_not_computable`).
- Portata d'uscita: `marginal` se un ingresso è `marginal`, altrimenti `independent` (ADR-17.b §b.6).
- Un risultato non finito di una funzione pura di M3.c (`var.reference_covariance_nonfinite`) si propaga come stop; un intermedio non rappresentabile della sequenza qui sopra rende il pixel `result_nonfinite` (ADR-17.b §b.10).

### 6.5 Varianza di `median` e `winsorized` (L1 = B)

Regola, su `V(p)` con `m` campioni e pesi uniformi (punto 100 c):

```
u_{i,c}  = Σ_{(s, ρ) nella riga di y_{i,c}(p)} (ρ · ρ) · v_s      varianza marginale di y_i(p): sorgenti indipendenti e parte del master propria del frame
v̄_c      = (Σ_{i∈V} u_{i,c}) / m
g_c[s]   = Σ_{i∈V} ρ_{i,p,s},  q_c[s] = Σ_{i∈V} ρ_{i,p,s} · ρ_{i,p,s}      sole sorgenti di master, accumulate come in §6.4 con w_i = 1
V_M,c    = (Σ_{s di master} (g_c[s] · g_c[s] − q_c[s]) · v_s) / (m · m)     parte incrociata dei master (frame diversi che leggono la stessa sorgente)
Var_c    = κ(m) · v̄_c + V_M,c
```

- `κ(1) = 1` per definizione (la mediana di un campione è il campione); `κ(m)` per `2 ≤ m ≤ N` da `robust_kappa` (`median`, `g = 0`; `winsorized`, `g = winsor_g`, `m ≥ 2g + 1`) con `check_kappa_accuracy` (`master_kappa.hpp:26`, `:30`), calcolati una volta nel preflight per ogni `m` in `[min_samples_per_pixel, N]`, riportati nel report; accuratezza non raggiunta: `numeric`, `master.kappa_accuracy` (codice della funzione riusata).
- Fatti: con `m = 1` la formula dà la varianza marginale di `y_1(p)` (`g² − q = 0`); con `m = 2` (`κ_med(2) = 1/2`) dà la varianza della media di due campioni. Master registrati con dithering (ogni sorgente del master entra nel pixel da un solo frame): `V_M = 0` e la parte del master sta in `v̄`, moltiplicata per `κ(m)`, esatta sotto `iid_gaussian` (il rumore del master allarga la distribuzione dei campioni del pixel). Master comune senza registrazione (stessa sensibilità `ρ` in tutti i frame): la formula dà `κ(m)·ρ² v + (1 − 1/m)·ρ² v` contro il valore esatto `ρ² v` (`median(x_i + c) = median(x_i) + c`), quindi è conservativa di `(κ(m) − 1/m)·ρ² v`. `Var_c ≥ 0` in aritmetica esatta perché `κ(m) ≥ 1/m`; un valore calcolato negativo rende il pixel `result_nonfinite`, mai un piano azzerato.
- Ipotesi dichiarate nel report: `iid_gaussian`, `continuous_samples`, `m` nel dominio di `κ`; avviso `gaussian_reference_not_verified`; `measure` con `variance.fixed_weight_approximation`.
- **Nessuna riga** (§6.7): ogni consumatore per riferimento si ferma con `var.marginal_input`. Il report conta i pixel con mediana su `m ≤ 2`, dove la mediana non resiste ad alcun campione anomalo (punto 77).

### 6.6 Blocco fra canali

Regola (ADR-17.b §b.4, OB-21): ogni pila `rgb` con piano di varianza porta il blocco fra canali.

- Metodi di §6.4 con ingressi `marginal` (uscite del resampling, che portano sempre il blocco): `Cov_{cd}(p) = (Σ_s g_c[s] · g_d[s] · v_s) / (W_c · W_d)`, accumulatori `g_c` del piano `c` come in §6.4, ciascun piano col proprio `K_c(p)` e i propri pesi, ordine canonico delle sorgenti.
- Tutti gli ingressi `independent`: blocco presente e nullo.
- Un ingresso `rgb` `marginal` senza blocco non arriva alla pila: letto da file è senza riferimento e si ferma prima (§2.1), e l'uscita del resampling con varianza porta sempre il blocco.
- `median` e `winsorized`: §6.6.1 (L21 = D, punto 100 a).

#### 6.6.1 Blocco dei metodi d'ordine

**Definizione.** `λ_T(m, g, r) = Cov(T(X), T(Y))`, con `(X_k, Y_k)`, `k = 1…m`, coppie iid gaussiane standard di correlazione `r` e `T` lo stimatore (mediana, `g = 0`, o winsorized con `g`): la covarianza esatta a `m` finito sotto la stessa ipotesi `iid_gaussian` di `κ`. `λ_T(1, 0, r) = r` per definizione.

**Fatti** (sviluppo di Mehler nei polinomi di Hermite di `T`): `λ_T(m, g, r) = Σ_{d dispari} a_d r^d` con `a_d ≥ 0`, `a_1 = 1/m` (identità di Stein: `E[T X_k] = E[∂_k T] = 1/m` per l'equivarianza di posizione e la simmetria fra i campioni) e `Σ_d a_d = κ_T(m, g)`. Quindi `λ(m, g, 0) = 0`, `λ(m, g, 1) = κ_T(m, g)`, `λ` è dispari in `r`, `|λ| ≤ κ_T`, e `λ(r) − r/m` ha coefficienti non negativi; con `m = 2` la mediana è la media e `λ = r/2` esatto.

**Regola**, per pixel e coppia di piani `(c, d)`. Per `median` e `winsorized` su una pila `rgb` con piano di varianza (dove si calcola il blocco) l'insieme dei campioni validi è comune ai piani: un frame è in `V(p)` se il suo campione è valido in tutti i piani (regola a priori del metodo, non un cambio dopo la selezione); `valid_sample_count` è uguale fra i piani e `saturated_sample_count` di ogni piano conta ogni campione tolto da quel piano per la saturazione di un piano qualsiasi del frame (§7.3). Senza piano di varianza non c'è blocco e gli insiemi restano per piano (§7.1). Con `m = |V(p)|`, `u_{i,cd} = Σ_s ρ_{ic,s} · ρ_{id,s} · v_s` (covarianza propria del frame fra i piani: sorgenti indipendenti e parte propria dei master), `c̄_cd = (Σ_{i∈V} u_{i,cd}) / m`, `r̄_cd = (c̄_cd / sqrt(v̄_c)) / sqrt(v̄_d)` e la parte incrociata dei master `C^X_cd = (Σ_{s di master} (g_c[s] · g_d[s] − Σ_{i∈V} ρ_{ic,s} · ρ_{id,s}) · v_s) / (m · m)`:

```
Cov_cd(p) = λ_T(m, g, r̄_cd) · sqrt(v̄_c) · sqrt(v̄_d) + C^X_cd
```

con il primo termine 0 esatto se `v̄_c = 0` o `v̄_d = 0` (allora `c̄_cd = 0`). Fatto: `|r̄_cd| ≤ 1` in aritmetica esatta (media di matrici 2×2 semidefinite). Un `|r̄_cd|` calcolato in `(1, 1 + 2⁻²⁶]` viene dall'arrotondamento delle somme e si valuta a `±1`; oltre: `numeric`, `stack.lambda_domain`, impossibile in aritmetica esatta. `measure` con `variance.fixed_weight_approximation`, modello `kappa_lambda_reference` nel report.

**Semidefinitezza** (fatto, dimostrazione). Sia `K` il blocco 3×3 del pixel, con diagonale `Var_c` di §6.5. Allora `K = Λ + C^X` con `Λ_cd = λ(r̄_cd)·sqrt(v̄_c v̄_d)` e `Λ_cc = κ v̄_c`. Dallo sviluppo, `Λ = Ū/m + R` con `Ū = [c̄_cd]` (`Ū_cc = v̄_c`) e `R = Σ_{d≥3} a_d (r̄^{∘d}) ∘ (√v̄ √v̄ᵀ)`, semidefinita per il teorema del prodotto di Schur (`r̄` è una matrice di correlazione). E `Ū/m + C^X = (1/m²)[Σ_i A_i + Σ_s g[s] g[s]ᵀ v_s]`, con `A_i` la covarianza delle sorgenti indipendenti del frame `i` (semidefinita), perché la covarianza propria del frame è `A_i + Σ_s ρ_i[s] ρ_i[s]ᵀ v_s`. Somma di matrici semidefinite: `K ⪰ 0` per ogni `λ̂` con `a_1 = 1/m`, coefficienti successivi non negativi e `λ̂(1) = κ_T`.

**Errore dichiarato.** La pila usa un'approssimazione `λ̂_T` con `|λ̂_T(m, g, r) − λ_T(m, g, r)| ≤ ε_λ(m, g)·κ_T(m, g)` per ogni `r ∈ [−1, 1]`; `ε_λ(m, g)` è dichiarato per ogni `(m, g)` usato, sta nel report e nel limite di misura del blocco (un consumatore che mescola i canali eredita `variance.fixed_weight_approximation` e il limite). L'errore del modello non tocca la semidefinitezza, che dipende solo dalla forma di `λ̂_T` (sopra).

**Famiglie ammesse** (punto 106 c; il metodo lo progetta e lo prova H4c, unità di progetto e codice con review propria, che emenda questo paragrafo fissando famiglia, `ε_λ` e tetto per ogni `(m, g)`):

- tabelle certificate di `λ_T(m, g, ·)`, generate fuori linea da uno strumento del progetto con errore controllato e fissate per hash nel codice (la versione dell'algoritmo cambia con le tabelle), dove il costo di generazione lo permette;
- altrimenti la forma `λ̂_T(r) = r/m + (κ_T − 1/m)·h(r)`, con `h` dispari a coefficienti non negativi dal grado 3 e `h(1) = 1`: semidefinita per il teorema di Schur e uguale a `λ_T` nel coefficiente `a_1 = 1/m` e nella somma `κ_T`. Fatto: per `r ∈ [0, 1]` sia `λ_T(r) − r/m` sia `(κ_T − 1/m)·h(r)` stanno in `[0, (κ_T − 1/m)·r³]`, quindi l'errore è al più `(κ_T − 1/m)·|r|³`; H4c lo stringe e lo dimostra, ed è dichiarato come approssimazione con il suo limite di misura.

Se H4c non regge costo e accuratezza insieme, decide il coordinatore: nessuno stop di ripiego sulle pile OSC.

**Tetto di costo del preflight.** Il preflight non integra: carica le tabelle (al più 16 MiB, compresi in `C_n` di ADR-06 «Estensione M3.h», verificati per hash) o valuta la forma chiusa; una valutazione di `λ̂_T` per pixel e coppia di piani costa al più 256 operazioni f64. Tetto dichiarato, confermato da H4c, verificato da T-M3H-LAM-01 (contatore delle operazioni e nessuna quadratura nel preflight).

**Garanzia sul blocco consegnato.** Fatto: `V_M,c ≥ −v̄_c/m` (la parte sottratta `Σ_s q_c[s] v_s` è al più `Σ_i u_{i,c}`), quindi sempre `Var_c ≥ (κ_T − 1/m)·v̄_c`. Sia `δ_λ` l'errore della parte `λ̂_T − r/m` consegnata relativo a `κ_T − 1/m`: errore di calcolo e, per la famiglia a tabelle, l'errore della tabella rispetto a `λ_T` (un'interpolazione non ha coefficienti di Mehler non negativi, quindi la semidefinitezza viene dalla garanzia d'errore, non dalla forma). Poiché `|Δλ|·sqrt(v̄_c v̄_d) ≤ δ_λ·(κ_T − 1/m)·sqrt(v̄_c v̄_d) ≤ δ_λ·sqrt(Var_c Var_d)`, l'errore relativo su `ρ_cd` del blocco consegnato è al più `e_f + δ_λ` per ogni `(m, g)`, senza fattori, con `e_f` l'errore delle somme (`γ_n ≤ 2⁻²⁶`, righe fino a 2^27 termini) e dell'arrotondamento f32, `e_f ≤ 1,49·10⁻⁷` (script). Con la mediana e `m = 2` `κ_T − 1/m = 0`, `λ = r/2` esatto e `λ̂_T − r/m ≡ 0` senza divisioni. Requisito di H4c: `δ_λ ≤ 2⁻²¹ − e_f = 3,28·10⁻⁷` per ogni `(m, g)` della sua famiglia (ε di ADR-17.b §b.4), dichiarato nella tabella. La pila controlla il blocco con la regola di §b.4 prima di scriverlo: un fallimento è di causa numerica, `numeric`, `stack.channel_covariance_rounding`, mai un blocco corretto a valle.


### 6.7 Righe esposte a valle (O3)

Regola: per `single`, `mean`, `weighted_mean` e le varianti `sigma_clip` la pila espone, come funzione pura del nodo, la riga di ogni pixel valido: le coppie (campione d'ingresso `(chiave del nodo o digest del file, piano, x, y)`, `a_i = w_i / W`) per `i ∈ K(p)` nell'ordine canonico, coordinate in base 0 col centro sugli interi (punti 3 e 4); la composizione con le righe a monte la fa il pullback generico di G7. Il piano `VARIANCE` e il pullback di queste righe sono la stessa grandezza: il test confronta i due calcoli entro la somma delle due tolleranze della regola I (T-M3H-MSR-01).

- Riga di un pixel invalido della pila: `invalid_input`, `stack.rows_invalid_pixel` (punti 69 e 76).
- `median`, `winsorized`: nessuna riga (il blocco di §6.6.1 è per pixel, non una covarianza fra pixel); richiesta → `unsupported`, `var.marginal_input`, con il metodo nel contesto, 0 calcoli.

### 6.8 Arrotondamento e invarianza al riscalamento

Fatto (bound analitico, ADR-09.b §b.3 classe E punto 3; Higham, `γ_k = k u / (1 − k u)`, `u = 2⁻⁵³`): per `Ŝ = A / W` di §6.1 su `n = |K|` campioni con `w_i > 0`, senza underflow né overflow,

```
|Ŝ_calcolato − Ŝ_esatto| ≤ (Σ_{i∈K} w_i |y_i| / W) · (γ_n (1 + u) + u + γ_{n−1}) / (1 − γ_{n−1})
```

più mezzo ulp del `sample_type` se è f32. Derivazione: `fl(A) = Σ w_i y_i (1 + θ_i)` con `|θ_i| ≤ γ_n` (prodotto più somma ricorsiva), `fl(W) = W (1 + θ_W)` con `|θ_W| ≤ γ_{n−1}` (termini positivi), divisione `(1 + δ)`; allora `fl(A)(1 + δ)/fl(W) − A/W = [e_A (1 + δ) + A (δ − θ_W)] / (W (1 + θ_W))`, con `|e_A| ≤ γ_n Σ |w y|` e `|A| ≤ Σ |w y|`.

Regola (§8.8, riga 1080; T-STK-03): un riscalamento comune dei pesi non cambia pila, varianza, `Neff` e righe in aritmetica esatta. Con un fattore `2^k` senza overflow né underflow ogni prodotto, somma e quoziente si scala esattamente: uscite bit-identiche. Con un fattore `c` generico e pesi `c·w_i` rappresentabili esattamente, i valori esatti coincidono e ogni uscita calcolata sta nel proprio intervallo della regola I: la differenza fra le due uscite è al più la somma delle due ampiezze.

### 6.9 Rappresentabilità

Vale la regola di C-02.a §6.3 e di ADR-17.b §b.10 per ogni operazione nuova: prodotti e quozienti con operandi non nulli che danno zero o un subnormale, somme di termini non negativi non tutti nulli con quel risultato e risultati non finiti rendono il pixel `result_nonfinite` (bit 8), campione, varianza e `Neff` NaN. Somme e differenze con segno (`Σ w y`, `x − μ`) sono valide come in `.a`.

## 7. Maschere, coverage, conteggi, metadati e bordi

### 7.1 Regola per pixel (L3 = A3, L8 = A)

Per ogni piano e pixel:

1. `V(p)` = frame con campione valido nel piano: nessun bit acceso (per `median` e `winsorized` su `rgb` con piano di varianza, campione valido in tutti i piani, §6.6.1) (bordi, `support_incomplete` del resampling, saturazione, `master_invalid` della bad pixel map, ogni altro bit). Un campione invalido non entra mai nel valore, né con peso nullo.
2. `m < min_samples_per_pixel`: pixel invalido, bit `support_incomplete` più l'unione dei bit dei `N` campioni del pixel (il motivo resta leggibile; per `median` e `winsorized` su `rgb` con piano di varianza l'unione comprende, in ogni piano, anche i bit che hanno tolto un frame per un altro piano, per esempio `saturated` in G e B per un frame saturo solo in R), campione, varianza e `Neff` NaN. Lo stesso per `sigma_clip` con meno di `clip_min_kept` tenuti.
3. Altrimenti: stesso metodo con `m` campioni (mediana con `κ(m)`; `sigma_clip` che con `m` piccolo non può rifiutare resta lo stesso metodo). Pixel valido senza bit.
4. Pixel `result_nonfinite` (§6.9): bit 8 più l'unione dei bit dei campioni.

Regola della maschera degli operatori di combinazione (emendamento di ADR-03.a riga 49, ADR-03.b §b.14 riga `stack`): al posto dell'unione dei bit di tutti gli ingressi vale questa regola, dichiarata nella voce del registro di `stack.combine` e verificata dalla suite di conformità (punto 72 a), non da `operator_output_invariants_hold`. «La maschera si propaga a stacking» (F-CAL-04) significa: il campione marcato non entra nel valore e il conteggio scende; marcato in tutti i frame, il pixel è invalido con `master_invalid` fra i bit (T-M3H-BPM-01).

**Inerzia per pixel** (A3). Fatto: con i due piani del conteggio e i due `κ` del report ogni consumatore ricava se la rejection era possibile nel pixel: possibile se `(m − 1)² > clip_kappa_high² · m` oppure `(m − 1)² > clip_kappa_low² · m`. Il report conta i pixel validi con rejection inerte.

### 7.2 Coverage (L6 = A)

Regola: `coverage(p) = min_{i∈V(p)} c_i(p)`, copia esatta di un valore d'ingresso, calcolata sui campioni validi prima della rejection (non dipende dalla rejection); `m = 0` → coverage 0 e pixel invalido. È una regola dichiarata e conservativa (maggiorante dell'area coperta da tutti i contributi), non una misura d'area: limite in §14. Fatto: un campione valido ha coverage > 0 (coverage 0 implica `support_incomplete`, ADR-03.b §b.5), quindi coverage 0 nella pila implica `support_incomplete`. Con coverage in `(0, 1)` la politica dei pixel è quella dei bordi e della grandezza conservata del resampling, uguale su tutti gli ingressi (§2.5) e riportata (O4).

**Nessun bordo nero**: nessun campione di riempimento (zero, NaN fuori dal supporto) entra in un pixel valido; i pixel senza copertura sono invalidi, mai zero (§8.8 riga 1094).

### 7.3 Conteggi e `Neff` (L7 = B)

Artefatti del nodo per ruolo, sempre presenti, `image` invariato: `valid_sample_count` (`m`, prima della rejection), `kept_sample_count` (`|K|`; 0 sui pixel invalidi) e `saturated_sample_count` (campioni del pixel esclusi per saturazione: bit `saturated` acceso nel campione del piano, oppure, per `median` e `winsorized` su `rgb` con piano di varianza, in un piano qualsiasi del frame; punti 100 d e 106 b), f32 con valori interi esatti, un piano per piano della pila; `neff` (§6.3), f32. Geometria e piani della pila; maschera, varianza, coverage assenti; `pixel_unit = dimensionless`.

Regola per i consumatori (richiesta a M3.e per `stack.stars` di H0s e a M3.q per la fotometria del colore): una stella il cui stampo o la cui apertura contiene un pixel della pila con `saturated_sample_count > 0` esce dalla fotometria e dal fit della PSF, con il motivo; un pixel valido con campioni saturi esclusi porta sempre il segno nel proprio conteggio.

### 7.4 Metadati e capability

- Fase `prestacked`, `lin = linear` (riga `stack`, L9 = A); `demosaic` assente; `conserved_quantity` e `wcs_status` comuni copiati; card dell'elenco chiuso di ADR-03.b §b.20 dal primo frame canonico (uguali per §2.5); le altre card non interpretate non si copiano (diverse fra frame; restano nella provenance). `exposure_s` assente: l'esposizione effettiva è nel report (§10.3), mai un valore che sembri l'esposizione di un frame.
- `measure` = `merge_measure` degli ingressi più `variance.fixed_weight_approximation` con `sigma_clip`, `quality_noise`, `median` o `winsorized` (ADR-03.b §b.13). La pila non toglie codici e non aggiunge `samples.interpolated` (lo eredita).
- `variance_scope` secondo §6.4; blocco fra canali secondo §6.6.

## 8. Determinismo

- Ordine canonico dei frame: digest SHA-256 dell'artefatto d'ingresso crescente. Ogni somma per pixel e ogni accumulatore seguono quell'ordine; l'ordine delle sorgenti è quello di §6.4.
- Ordinamento per pixel: ordine totale sulle coppie (valore, indice canonico); a parità di valore, compreso `−0 == +0`, prima il frame canonico minore (C-02.b §b.8).
- Ogni grandezza per pixel dipende solo dai campioni del pixel e dalle costanti del preflight: pila, piani, artefatti per ruolo e report sono bit-identici con ogni `tile_rows` e numero di worker e dopo la riapertura del progetto. Le somme del report sono per riga in ordine di colonna, poi per righe in ordine crescente.
- Un solo percorso di codice scalare per i due backend di ADR-07 (come i kernel del master); `backend` nel nodo. Nessun seed: nessun componente stocastico.

## 9. Fixture, metriche, soglie e gate

### 9.1 Fixture

`FIX-SYN-STK-01` (H2a, `tests/fixtures/syn_stk.hpp`, scritta da chi non scrive l'operatore, con `tests/fixtures/exact_rational.hpp`): repliche dello stesso stimando con rumore gaussiano di varianza nota per frame (anche eteroschedastico); `N ∈ {1, 2, 3, 8, 11, 20}`; cosmici in posizioni note, separabili per costruzione (rumore limitato nella variante E); saturazione; frame con livello ridotto («nuvole»); pixel invalidi per frame con conteggio atteso; coverage nota; pesi e metriche dichiarati; sorgenti di flusso noto; transizioni di coverage e conteggio. Oracle della varianza di ADR-17.b §b.6 con master comuni e righe (H2b, `tests/fixtures/stk_variance_oracle.hpp`). Verità analitica nel test, mai col codice del prodotto.

### 9.2 Soglie (ADR-09.b §b.4)

Classi della riga C-07 di ADR-09.b §b.4: valori E, varianza S (MC-lin), `Neff` e invarianza E, casi `N` e frame perso B, rejection S con potenza, PUB-REG-01 R.

- **Valori** (T-M3H-C07-01): classe E, tolleranza 0 (§6.1, ADR-09.b §b.3 E punto 1); `κ(m)` riportato uguale a `robust_kappa` bit per bit, `κ(1) = 1`. Piano `κ`: regola I con `κ` puntuale.
- **Varianza** (T-M3C-VAR-08): oracle esatto con regola I; MC-lin di ADR-17.b §b.12 con `K = 4000`, criteri (A) con `τ_k` = ampiezza dell'intervallo della regola I della realizzazione `k`, (B), (C); modelli `V_0`: frame indipendenti e limite di Cauchy–Schwarz `(Σ |w_i| sd_i)²`; mancata discriminazione ≤ 10⁻⁶.
- **`Neff` e invarianza** (T-STK-03): `Neff` classe E tolleranza 0 (operazioni corrette, §6.3), `Neff = m` esatto con pesi uniformi; riscalamento: fattori `2^k` bit-identità, fattore generico con `c·w_i` esatti entro la somma delle ampiezze della regola I (§6.8).
- **Rejection** (T-M3H-C07-05): parte E, appartenenza esatta a `K(p)` su cosmici separabili, con iterazioni (l'oracle riesegue la procedura; un confronto il cui intervallo si sovrappone alla soglia esce dalla fixture prima della misura). Parte S, tasso dei rifiuti sotto H0: `n = 20` campioni iid gaussiani di uguale varianza, `κ_low = κ_high = 2,5`, `clip_max_iter = 1`; per ogni pixel un campione designato, pixel e realizzazioni indipendenti, `T = K·P` prove. Fatto: `n (x_i − x̄)² / ((n − 1)² s²) ~ Beta(1/2, (n − 2)/2)` (Thompson), quindi `p_0 = P(|x_i − x̄| > κ s) = P(|t_{n−2}| > κ √(n(n − 2) / ((n − 1)² − n κ²)))`, nullo quando `sigma_clip` è inerte (Samuelson). Valori (script): `p_0(20, 2,5) = 6,3478·10⁻³`; alternative `κ·(1 ∓ 0,1)`: `p(20, 2,25) = 1,63288·10⁻²`, `p(20, 2,75) = 2,0348·10⁻³`; alternativa del divisore `n` al posto di `n − 1`, cioè `κ·√((n − 1)/n)`: `p(20, 2,5·√(19/20)) = 8,1951·10⁻³` (punto 100 e). Criterio: conteggio dei rifiuti in `[a, b]`, quantili della binomiale esatta `Bin(T, p_0)` con code ≤ `α/2` ciascuna, `α = 10⁻³`, `m = 1`. Potenza: H1 sceglie `T` con mancata rilevazione ≤ `β = 10⁻³` per le tre alternative, calcolata con la binomiale esatta (la funzione non è monotona in `T`: si verifica il `T` scelto). Esempio verificato dallo script: `T = 100 000` dà `[a, b] = [554, 719]` e mancata rilevazione `1,74·10⁻⁴` per il divisore `n` (molto sotto per le altre due); con `T = 10 000` il divisore `n` sfuggirebbe con probabilità `0,855`. Caso esatto sulla soglia (parte E): scarti `(3, −2, −1, 1, −1)`, `μ = 0`, `s² = 4` esatti, `κ = 1,5`, `n = 5` non inerte: la disuguaglianza stretta tiene il campione `3`, una regola non stretta o col divisore `n` lo rifiuta. Tasso di rilevazione dei cosmici iniettati: caratterizzazione C nel record.
- **SNR e bias** (T-M3H-SNR-01, T-M3H-BIAS-01, T-M3H-SIG-01, T-M3H-ART-01): classe S, `α = 10⁻³` con Bonferroni sulle `m` statistiche del test, prove indipendenti (pixel distinti e realizzazioni). Metodi lineari a pesi fissati: `Ŝ − S` gaussiano con varianza `V` nota, criterio normale esatto `|media| ≤ z_{1−α/(2m)} √(V / (K·P)) + max_k τ_k`; potenza contro un bias `δ = 0,1·√V` con mancata rilevazione ≤ `10⁻³`: `K·P ≥ ((z_{1−α/(2m)} + z_{1−β}) / 0,1)²`, cioè 4072 con `m = 1` e 4874 con `m = 10` (script). **Controllo** con pesi `quality_noise` stimati dagli stessi frame impilati (punti 106 d e 108 c; su questi pixel il bias è nullo per costruzione, quindi il controllo non soddisfa §8.8 del piano master): ogni realizzazione `k` è una pila completa di frame nuovi, con i pesi calcolati dal prodotto (FWHM dalle stelle di quegli stessi frame, `σ̂` dai piani di varianza dei loro light, sorgente di varianza `plane` di ADR-17.a dichiarata dalla fixture); statistica per realizzazione `Z_k = Σ_{p∈𝒫} (Ŝ_k(p) − S(p)) / √(P · V_p(a_k))` su `P` pixel di fondo fuori da ogni stampo di fit allargato del supporto delle righe composte, e a distanza maggiore di quel supporto fra loro, con `V_p(a_k)` dai pesi realizzati, calcolata dall'oracle. La detection e la mappa del fondo di C-04, che leggerebbero anche i pixel di `𝒫`, non entrano nel controllo: la fixture fissa l'elenco delle stelle e il fondo usati per le FWHM. Fatto: allora i pesi dipendono solo dal rumore degli stampi, indipendente da quello dei pixel di `𝒫`, quindi condizionato ai pesi `Z_k ~ N(0, 1)` esatto e le `Z_k` sono iid. Criterio: `|Σ_k Z_k| ≤ z_{1−α/16} · √K + Σ_k τ'_k`, con `τ'_k = Σ_{p∈𝒫} τ_kp / √(P · V_p(a_k))` il margine della regola I normalizzato come `Z_k` e Bonferroni sulle `m = 8` statistiche di T-M3H-BIAS-01 (protocollo di H1, §8; `K = 48` come chiede il punto 111 e); potenza contro un bias di `0,01·√V` per pixel (spostamento `√P·0,01` per realizzazione) con mancata rilevazione ≤ `10⁻³`: `K ≥ ((z_{1−α/16} + z_{1−β}) / (√P · 0,01))²`, cioè `K = 48` realizzazioni con `P = 10 000` (script); test `slow`. Anche il test con pesi da dati disgiunti resta come controllo. **Test di §8.8** (punto 108 b e c; gate): flussi d'apertura delle stelle che determinano i pesi (quelle usate per le FWHM), misurati nella pila fatta con pesi `quality_noise` stimati sugli stessi frame dal percorso del prodotto completo (detection, mappa del fondo e FWHM di C-04, sorgente di varianza `noise_model` compresa); una statistica per realizzazione indipendente (il flusso relativo medio sulle stelle, contro la verità della fixture); criterio di equivalenza per realizzazione contro la tolleranza o maggiorante derivato dell'accoppiamento fra rumore e pesi (influenza di una stella sulla mediana delle FWHM, `O(1/n_s)`; influenza di un pixel sulle mediane dei piani di varianza) nel margine. Dimensioni (`K`, stelle, frame), margine e soglie li fissa il protocollo di H1 (`docs/evidence/M3h-protocollo.md` §9: maggiorante per realizzazione, stima diretta del bias con soglia `0,1` deviazioni standard del flusso della pila, tetto dell'ipotesi H-LOC con il suo test) prima di ogni misura. `median`, `winsorized` e `sigma_clip` con `κ_low = κ_high`, rumore simmetrico e piani di varianza fissati: fatto, lo stimatore è equivariante e dispari nei campioni, quindi `Ŝ − S` (e la somma su un'apertura) è simmetrico attorno a 0 e `P(Ŝ > S) = 1/2` esatto; fixture con `S = 0` esatto (l'arrotondamento al più vicino pari è dispari attorno a 0, quindi la simmetria vale anche in virgola mobile); i pareggi `Ŝ = S` si scartano e si contano nel record, `T` è il numero delle prove senza pareggio; criterio sul conteggio dei segni positivi con la binomiale esatta `Bin(T, 1/2)`, code ≤ `α/(2m)`; potenza contro `|P(Ŝ > S) − 1/2| ≥ 0,02` (una mediana inferiore con `N = 20` dà circa 0,09): esempio verificato dallo script con `m = 1`, `T = 30 000`, regione `[14 715, 15 285]`, mancata rilevazione `1,40·10⁻⁴`. Flusso d'apertura: `δ = 0,01·F` con le stesse due forme. SNR dei metodi lineari: criterio (B) di MC-lin con `V` dal piano (gate). Varianza dei metodi d'ordine (piano `κ`, blocco `λ_T`), di `sigma_clip` e dei pesi stimati rispetto alla varianza empirica, compreso il caso «master registrati con dithering» (punto 100 c): classe C (errore non derivato, ADR-17.b §b.13).
- **Costo**: prenotazioni entro il piano di ADR-06 «Estensione M3.h» (T-M3H-MEM-01); il tempo non ha soglia.

### 9.3 Protocollo H1

`docs/evidence/M3h-protocollo.md`, committato prima del primo record di misura (T-M3-ADR09-01): seed, `K`, `P`, parametri della fixture di ogni test S (T-M3C-VAR-08, T-M3H-C07-05, T-M3H-SNR-01, T-M3H-SIG-01, T-M3H-ART-01, T-M3H-BIAS-01), `m` per test, margini `τ_k`, il `T` di T-M3H-C07-05 con la sua potenza verificata per le tre alternative, i `T` dei test del segno e i `K·P` dei test normali con la loro potenza.

### 9.4 Gate

Gate di M3.h (`plans/M3.md` riga 82, §21.5 riga 2690): T-STK-03; T-M3H-C07-02 (casi `N = 1, 2, 3`); T-M3H-C07-03 e T-M3H-C07-04 (perdita dopo la selezione, nessun cambio di metodo); T-M3H-SNR-01 e T-M3H-BIAS-01, parti S (SNR e bias); T-M3H-COV-01 (coverage). Gli altri test di §12 passati, le caratterizzazioni registrate con le stime.

## 10. Failure mode, warning e provenance

### 10.1 Ordine dei controlli

Prima di ogni prenotazione e di ogni lettura di campioni: (1) ricetta e domini (funzione pura, senza ingressi); (2) header degli ingressi: formato, layout, geometria, unità, riga `stack`, ammissione di ADR-17.b §b.8, presenza di varianza e coverage, esposizione, WCS, grandezza conservata, card; (3) risoluzione degli artefatti a monte con la funzione di G11 di M3.g estesa alla pila (O7): righe, light, scoring; (4) disgiunzione dei master; (5) piano di memoria (ADR-06). Poi la prenotazione e, nel `prepare`, a lettura verificata: (6) passata P0 dei blocchi con l'impronta di validità e il controllo del frame interamente invalido; (7) livelli; (8) pesi `quality_noise`. Nessuna combinazione prima della fine di (8). Un evento del `prepare` ferma il job senza pila di `N − 1` frame.

### 10.2 Stop

| Condizione | Categoria | Codice | Test |
|---|---|---|---|
| Coppia (`combine`, `rejection`) fuori tabella, `N` fuori dal dominio del metodo (§2.3) | `unsupported` | `stack.method_domain` | T-M3H-C07-02 |
| `N = 0` | `invalid_input` | `stack.no_frames` | T-M3H-C07-02 |
| `N > 2^24` | `limit_exceeded` | `stack.frames_over_limit` | T-M3H-C07-02 |
| Due ingressi con lo stesso digest | `invalid_input` | `stack.duplicate_input` | T-M3H-DSC-01 |
| Parametro assente, fuori dominio, o di un metodo non scelto | `invalid_input` | `stack.param.<nome>` | T-M3H-C07-02 |
| `sigma_clip` inerte in `N` | `invalid_input` | `stack.param.sigma_clip_inert` | T-M3H-C07-02 |
| Pesi assenti, in numero diverso da `N`, non finiti o ≤ 0; pesi con un metodo diverso da `weighted_mean`; costanti di §6.2 non rappresentabili | `invalid_input` | `stack.param.weights` | T-M3H-WGT-01 |
| `κ` senza l'accuratezza richiesta | `numeric` | `master.kappa_accuracy` | T-M3H-C07-01 |
| Tabella di `λ_T` con hash diverso, o `ε_λ` dichiarato oltre il requisito di §6.6.1 | `numeric` | `stack.lambda_accuracy` | T-M3H-LAM-01 |
| `\|r̄_cd\|` calcolato oltre `1 + 2⁻²⁶` (§6.6.1) | `numeric` | `stack.lambda_domain` | T-M3H-LAM-01 |
| Blocco `λ̂_T` che non supera il controllo di ADR-17.b §b.4 prima della scrittura (§6.6.1) | `numeric` | `stack.channel_covariance_rounding` | T-M3H-LAM-01 |
| Layout `cfa` | `unsupported` | `stack.layout_cfa` | T-M3H-EST-01 |
| Geometria, layout, piani, `sample_type`, unità, presenza della varianza, WCS, stato del WCS, grandezza conservata o card diversi; esposizione fuori tolleranza; `\|det J_i\|` fuori da `scale_rel_tol` in `surface_brightness` (`stack.mismatch.scale`) | `incompatible` | `stack.mismatch.<campo>` | T-M3H-EST-01 |
| Fase o linearità fuori dalla riga `stack` | `incompatible` | `op.phase_blocked`, `op.linearity_blocked` | T-M3H-EST-01 |
| Fase o `exposure_s` assenti | `metadata_missing` | `stack.metadata.<campo>` | T-M3H-EST-01 |
| Coverage assente su un ingresso | `unsupported` | `stack.coverage_absent` | T-M3H-EST-01 |
| Ingresso senza riferimento (§2.1) | `unsupported` | `var.marginal_input` | T-M3C-VAR-11 |
| Master del prodotto con frame comuni | `unsupported` | `var.master_frames_overlap` | T-M3C-VAR-08 |
| Ingresso assente o cambiato (BASE §2.5) | `io`, `integrity` | `input.missing`, `input.digest_mismatch`, `input.consumed_digest` | T-M3H-C07-03 |
| Frame perso dopo la selezione: nodo di resampling o di scoring non più valido, artefatto della registrazione assente, frame senza campioni validi, peso non calcolabile | `invalid_input` | `stack.frame_lost` (motivo `resample_node_invalid`, `score_node_invalid`, `registration_absent`, `frame_all_invalid`, `weight_not_computable`) | T-M3H-C07-03 |
| Scoring con `contains_noise_term: true` | `invalid_input` | `stack.weights_double_count` | T-M3H-WGT-01 |
| Livelli fuori tolleranza | `incompatible` | `stack.level_mismatch` | T-M3H-EST-01 |
| Livello medio ≤ 0 o non finito, impronta comune vuota (con `level_rel_tol` dichiarato) | `invalid_input` | `stack.level_undefined` | T-M3H-EST-01 |
| Riga di un pixel invalido | `invalid_input` | `stack.rows_invalid_pixel` | T-M3H-MSR-01 |
| Riga di una pila `median` o `winsorized` | `unsupported` | `var.marginal_input` | T-M3H-MSR-01 |
| Budget, scratch, quota, campi del pianificatore (ADR-06 «Estensione M3.h») | `budget`, `invalid_input` | `sched.job_exceeds_budget`, `spill.quota_exceeded`, `resources.planner_input` | T-M3H-MEM-01 |

Ogni stop porta nel contesto i valori che lo motivano (metodo, `N`, parametri, digest, livelli, pesi) e nessun percorso alternativo parte (NFR-FBK-01, NC-21, BASE §2.6).

### 10.3 Report e avvisi

Report JSON versionato `astro.stack_report.v1` con resa testuale (O4): frame integrati (almeno un campione tenuto con peso > 0) e frame senza campioni tenuti (`all_samples_rejected`); candidati esclusi prima della pila dal documento `selection`, con motivo; per frame `exposure_s`, pesi e loro costanti (§6.2), campioni invalidi, rifiutati, saturi; `weights_source`; esposizione effettiva `Σ t_i` sui frame integrati (L13 = A); `Neff` per piano (mediana, minimo, massimo sui pixel validi); per `median` e `winsorized` `order_equivalent_samples = 1/κ(m)` con le stesse statistiche, la tabella di `κ` e i nodi e l'errore stimato delle tabelle di `λ_T`; campioni saturi esclusi per piano (pixel con `saturated_sample_count > 0`, totale); coverage e pixel senza copertura; conteggi per bit, piano e frame; pixel validi con rejection inerte (§7.1) e pixel con mediana su `m ≤ 2`; proposta, motivo e `proposal_followed`; livelli per frame e piano; saturazione valutata della pila (vera solo se lo è per ogni frame integrato, dalla voce di C6 di M3.c nel report della `.b`; elenco dei frame non valutati; punto 15); politica dei pixel con coverage in `(0, 1)` (politica dei bordi e grandezza conservata del resampling, regola di §7.2; R2 di M3.o); `variance_propagation` (`linear_weights` o `fixed_weight_approximation`, ADR-17.b §b.11) e il modello (`pullback`, `kappa_reference`, `kappa_lambda_reference`); `outlier_identification = not_claimed`; ipotesi non verificate; contatori del pullback (§11).

Avvisi: `low_n` (`N ≤ 2`, con il motivo dell'assenza di rejection, §14.2 riga 2275), `level_not_checked`, `proposal_not_followed`, `gaussian_reference_not_verified`, `frozen_selection_approximation`, `estimated_weights_approximation`, `imported_independence_not_verified:<digest>`, `master_frames_disjoint_not_verified:<digest>`, `stationary_mean_not_verified`.

Provenance: frame, pesi e costanti, parametri della rejection, motivo degli scarti, proposta; le costanti del preflight (`κ`, `w`, livelli) nei `details` del job.

## 11. Ottimizzazione

Ingressi letti a mattonelle quadrate del tile d'uscita e artefatti a monte letti per finestre rettangolari che contengono la controimmagine del tile, uscita residente o nello staging, tile ridotto sotto budget prima dei worker; la memoria per task non dipende dalla larghezza del frame né dalla rotazione oltre il fattore 2 del rettangolo circoscritto. Piano di memoria, residenza, budget dei casi di prova e stop in ADR-06 «Estensione M3.h». Nessun checkpoint: il job si rilancia come job nuovo (T-M3BASE-15 e 19 non si applicano a `stack.combine`). Contatori deterministici del pullback (somma delle lunghezze delle righe attraversate, voci degli accumulatori) e tempo nel report come caratterizzazione senza soglia (L15 = A); la baseline è di B1 di M3.s.

## 12. Test pianificati

| ID | Unità | Verifica | Classe e criterio |
|---|---|---|---|
| T-M3H-LAM-01 | H4c | `λ̂_T` contro un oracle indipendente scritto nel test (identità di Hoeffding `Cov = ∫∫ (F_{T_X,T_Y} − F_{T_X} F_{T_Y})` con quadratura diversa da quella di H4c) per la mediana con `m` ∈ {3, 4, 5, 7, 11, 64, 256, 1024} e il winsorized con `(m, g)` ∈ {(5, 1), (7, 2), (64, 1), (256, 8), (1024, 32)}, `r` ∈ {0, ±0,5, ±0,9, ±0,99, ±1}: errore ≤ `ε_λ(m, g)·κ_T` dichiarato più l'errore stimato dell'oracle; `λ(·, 0) = 0` e disparità bit a bit, `λ(·, 1) = κ_T`, `λ(1, 0, r) = r`, `λ(2, 0, r) = r/2` esatto; hash delle tabelle; tetto di costo (contatore, nessuna quadratura nel preflight); blocco semidefinito con `r̄` singolare e con parte incrociata dei master negativa; `stack.lambda_accuracy`, `stack.lambda_domain` e `stack.channel_covariance_rounding` iniettati | P (errore entro `ε_λ` più l'errore dell'oracle, come T-M3B-C02-05), B |
| T-M3H-C07-01 | H4b | Valori di ogni metodo con `m` variabile per pixel, pareggi `−0`/`+0`; `κ(1) = 1`, `κ(m)` di `robust_kappa`; piano `κ`; `master.kappa_accuracy` iniettato | E, tolleranza 0 sui valori (§6.1); regola I sul piano `κ` |
| T-M3H-C07-02 | H3, H4b, H8 | `N = 1, 2, 3`: proposta e motivo, domini, stop di §10.2 della ricetta, avvisi `low_n`, `outlier_identification = not_claimed`; confini `N = 1024`/`1025` per `median` e `winsorized`, `2^24`/`2^24 + 1` sulla funzione pura dei domini; `sigma_clip` inerte al primo `n` non inerte e al precedente | B |
| T-M3H-C07-03 | H9 | Ogni evento di frame perso e ogni evento di BASE §2.5: codice e motivo; nessuna pila di `N − 1` frame; contatore del `fault_injector` sul percorso di combinazione a zero (T-FBK-01 parte M3.h) | B |
| T-M3H-C07-04 | H4b | Campioni persi nel pixel: `m < min_samples_per_pixel` invalido con i bit di §7.1, `m ≥` stesso metodo; inerzia per pixel ricavata dai due conteggi e dai `κ` del report contro l'oracle; conteggi del report | B |
| T-M3H-C07-05 | H4b, H10 | Appartenenza esatta a `K(p)` su cosmici separabili, con iterazioni, e caso esatto sulla soglia (§9.2); tasso dei rifiuti sotto H0 con potenza contro `κ·(1 ∓ 0,1)` e `κ·√((n − 1)/n)` | E; S con potenza (§9.2) |
| T-M3H-COV-01 | H5 | Coverage di §7.2, piani del conteggio (`saturated_sample_count` compreso: campione saturo in un solo frame, pixel valido col conteggio 1; frame saturo solo in R con `median` su `rgb` con varianza: R, G e B col conteggio 1 e `valid_sample_count` uguale fra i piani; lo stesso frame senza varianza: R col conteggio 1, G e B con 0), `m = 0` invalido, nessun campione di riempimento in un pixel valido | E tolleranza 0, B |
| T-M3H-BPM-01 | H5 | Pixel marcato dalla bad pixel map in un frame: escluso, conteggio −1; marcato in tutti: invalido con `master_invalid` | B |
| T-STK-03 | H5, H6 | Invarianza al riscalamento (§6.8); `Neff` contro l'oracle, `= m` con pesi uniformi; copertura | E, B |
| T-M3H-WGT-01 | H6 | Costanti di §6.2 contro l'oracle; `stack.weights_double_count`; pesi non validi; peso non calcolabile | E tolleranza 0, B |
| T-M3H-EST-01 | H3, H3g | Precondizioni di §2.5 e stop collegati; esposizione col criterio simmetrico; `surface_brightness` con `\|det J_i\|` entro e oltre `scale_rel_tol` (`stack.mismatch.scale`), `scale_rel_tol` assente e vietato; livelli (`stack.level_mismatch`, `stack.level_undefined`, `level_not_checked`); WCS tutti `absent` o tutti `invalid` ammessi | B |
| T-M3H-DSC-01 | H3 | Ricetta, nodo, chiave e versione per ogni metodo; `stack.duplicate_input` | B |
| T-M3H-MSR-01 | H7a, H7b, H8 | `measure`, `variance_scope`, blocco fra canali (§6.6, compreso il blocco `λ_T` di una pila mediana `rgb` contro l'oracle e il controllo di `validate_image`), `variance.absent` senza piano; righe esposte e loro pullback contro il piano; righe assenti per `median` e `winsorized`, `stack.rows_invalid_pixel` | B; regola I sul confronto |
| T-M3H-RPT-01 | H8 | Report campo per campo contro l'oracle, saturazione valutata vera e falsa, politica dei pixel con coverage in `(0, 1)`, indipendenza dai blocchi | B, E |
| T-M3H-DET-01 | H9 | Bit-identità con `tile_rows` ∈ {1, 7, 64}, worker ∈ {1, 4}, dopo riapertura | B |
| T-M3H-MEM-01 | H9 | Casi `sa`-`sy` di ADR-06 «Estensione M3.h» | B |
| T-M3H-JOB-01 | H9 | Suite di BASE §3.2 sulla voce `stack.combine` (T-M3BASE-01…14, 16-18, 20-23; 15 e 19 non si applicano, nessun checkpoint); regola della maschera della voce (punto 72 a) | B |
| T-M3H-SNR-01 | H10 | SNR e bias per metodo contro il modello; nuvole e rumore correlato | S (metodi lineari, gate), C |
| T-M3H-SIG-01 | H10 | Flusso d'apertura di sorgenti note dopo la pila, per metodo, con e senza rejection; PSF uguali (S) e diverse (C) | S, C |
| T-M3H-ART-01 | H10 | Scena costante dyadic senza rumore: ogni pixel valido uguale a `S` anche alle transizioni; nessun residuo dei cosmici rifiutati; bias per gruppo di `m` con rumore | E tolleranza 0, B, S |
| T-M3H-BIAS-01 | H1, H10 | Bias di valore con rejection e metodi d'ordine (test del segno); test di §8.8: flussi d'apertura delle stelle che determinano i pesi nella pila con pesi `quality_noise` stimati sugli stessi frame, `noise_model` compreso, dimensioni e soglie da H1 (gate); controlli: pixel di fondo con pesi stimati dagli stessi frame (`K = 48`, `slow`) e pesi da dati disgiunti; varianza a pesi congelati, piano `κ` e blocco `λ̂_T` contro la varianza empirica, con frame eteroschedastici, master comuni senza registrazione e master registrati con dithering; efficienza dei pesi | S, C |
| T-M3H-PUB-01 | H11 | PUB-REG-01 con `mean` + `sigma_clip`: ripetibilità bit a bit, invarianti di `Neff` (`1 ≤ Neff ≤ \|K\|`), coverage e conteggi, report; misure di `stack.stars` registrate | R, C |
| T-M3C-VAR-08 | H7a, H10 | ADR-17.b §b.12 (riga del test), con la tolleranza di §9.2 | E (regola I), S (MC-lin) |
| T-M3C-VAR-11 | H7a, H7b | Parte M3.h: ingresso da file `marginal` e con portata assente → `var.marginal_input`, 0 calcoli; `rgb` letto senza `CHANCOV` (`marginal`: uscita senza blocco; `independent`: blocco nullo; la fixture `independent` porta l'HDU `COVERAGE`, §2.5) | B |

## 13. Modifiche ad altri documenti

- ADR-03.b §b.14: riga `stack` e sue regole (fase d'uscita `prestacked`, significato di `prestacked` esteso a «impilata, importata o prodotta», regola della maschera della combinazione al posto dell'unione di ADR-03.a riga 49).
- ADR-17.b: §b.6, metodi d'ordine (L1 = B; parte propria e incrociata dei master e blocco `λ_T`, punto 100 a e c) e insieme per pixel; §b.4, misura del costo (L15 = A).
- ADR-06: «Estensione M3.h», piano del job `stack.combine`.
- ADR-09.b riga h: nessun emendamento (`Neff` invariato, proposta come C-02.b).
- C-04: misure sulla pila, H0s (fuori da questa unità).

## 14. Limiti dichiarati

- Stimando stazionario non verificato oltre il controllo dei livelli; nessuna normalizzazione (F-STK-05).
- Coverage come minimo: regola dichiarata, non area dell'unione delle impronte.
- Righe a pesi congelati (`sigma_clip`, `quality_noise`) e piano `κ`: errore non derivato, caratterizzato (T-M3H-BIAS-01).
- Pila `median` o `winsorized`: nessuna riga, consumatori per riferimento fermi (`var.marginal_input`); su `rgb` con piano di varianza insieme dei campioni validi comune ai piani (§6.6.1); piano `κ` conservativo di `(κ(m) − 1/m)·ρ² v` per un master comune senza registrazione (§6.5).
- Saturazione: i campioni saturi escono dal pixel, che resta valido con un valore distorto verso il basso; il segno è `saturated_sample_count` e la regola dei consumatori è in §7.3.
- PSF effettiva per canale `P_{S,c}` con pesi per piano: colori ad apertura finita e aloni cromatici dipendono dai pesi.
- I pesi `quality_noise` sono ottimi per la combinazione dei flussi per frame `Σ w_i F̂_i`, non per la pila per pixel seguita dalla fotometria con `P_{S,c}`: perdita di sola efficienza, misurata in T-M3H-BIAS-01.
- Costo nel preflight: `robust_kappa` per ogni `m` fino a 1024 (misurato da H4b) e `λ̂_T` entro il tetto di §6.6.1 (H4c): tempo senza soglia, registrato.
- Coverage obbligatoria sugli ingressi (§2.5): in pratica esclude i FITS di terzi, che non scrivono `COVERAGE`, pur ammessi da L11 = E.
- `N` massimo per dimensione e budget (ADR-06 «Estensione M3.h», formula `N_max(B) = max_t floor((B − c_0(t)) / c_1(t))`): con il budget dei casi di prova (8 GiB, non un limite del prodotto) e gli ingressi dei casi, oltre stop di budget e mai un metodo ridotto:

  | Caso | Rotazione | `N` massimo |
  |---|---|---|
  | `osc`, `rgb` 6000×4000 con varianza | 1° | 2 199 |
  | `osc`, `rgb` 6000×4000 con varianza | 45° | 2 099 |
  | `osc`, `rgb` 6000×4000 con varianza | 90° | 2 199 |
  | `pub`, mono 1030×1030 con varianza | 0° | 22 389 |
  | `rgb` 1000×1000 con varianza | 0° | 5 080 |

  Domini: `N ≤ 2^24`, `N ≤ 1024` per i metodi d'ordine. Gli ingressi dei casi sono assunti, non misurati: `b_u` = 26 byte per pixel della catena (conferma H7a), i maggioranti del Jacobiano e la controimmagine dei tile (fornitore G11 di M3.g, conferma H9), `P_L` e `S_L` dei light (conferma H6 e H9); li verifica T-M3H-MEM-01 sul codice.
- Bias dei pesi `quality_noise` stimati dagli stessi dati (§8.8 del piano master), compresa la dipendenza dal piano di varianza stimato dai valori (sorgente `noise_model`): limite dichiarato fino al record del test di §8.8 (T-M3H-BIAS-01 (b), H10); il record lo sostituisce con la regola preregistrata del protocollo di H1 (§9.8): maggiorante misurato, valore misurato sotto la tolleranza `0,1`, oppure limite che resta con l'intervallo misurato.
- Accuratezza del blocco dei metodi d'ordine: `ε_λ(m, g)` dichiarato da H4c (§6.6.1).
- Modello dei pesi `quality_noise`: H-DIL, fondo dominante, PSF campionata senza integrazione sul pixel; solo efficienza.
- `exposure_s` della pila assente; card non interpretate dei frame non copiate.
- H-IND per le immagini importate non verificata.
- Costo del pullback stimato, non misurato (baseline B1 di M3.s).
- Ricerca di brevetti da registrare al gate (§5).

## 15. Rinvii

| Cosa | Verso | ID |
|---|---|---|
| Normalizzazione fra frame, pedestal, gradienti | M6.f | F-STK-05 |
| Rejection avanzata, confronto dei metodi robusti | M6.f | F-STK-04 |
| Drizzle | M6.e | F-STK-06 |
| Pile per filtro, multi-sessione, pile importate | M6.f | F-STK-07 |
| Mosaici | M9.a | F-STK-08 |
| Bersagli mobili | M9.e | F-STK-09 |
| Costo misurato delle covarianze per riferimento | M3.s | NFR-TEST-03 |
| Export di pila, conteggi e `Neff` | M3.s | NFR-EXP-01.b, C-10.b |
| Misure di C-04 sulla pila | M3.h, H0s | C-04, G-PSF, G-NOISE-L |
| Mediana pesata, pila di CFA | nessuno | nessun ID nel registro: un'aggiunta passa dal registro |
