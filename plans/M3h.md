# ExecPlan M3.h: stacking (F-STK-01, F-STK-02, F-STK-03)

Stato: **PLANNED**, H0 scritta (contratto `docs/contracts/C-07-stacking.md`, emendamenti di ADR-03.b, ADR-06 e ADR-17.b, scheletro di `tests/trace/M3h.tsv`, conti in `tools/m3h_conti.py`; review con `tools/review.sh M3h-H0-roundN`). Lacune L1-L20 decise (punto 77, e prima 51 b, 53, 65 d), L21 decisa al punto 100 (a) = D; correzioni della review di H0 (giro 1) secondo il punto 100. H1 scritta: protocollo `docs/evidence/M3h-protocollo.md` versione 1, conti in `tools/check_m3h_protocol.py`, record `docs/evidence/M3h-H1.md`, review con `tools/review.sh M3h-H1-roundN`. Convenzione: `PLANS.md`. Piano madre: `plans/M3.md` (riga 82 della slice M3.h, «Base comune», «Questioni aperte», «Dati pubblici e blocchi», «Benchmark»). Modello di formato: `plans/M3b.md`. Lacune: `docs/decisions/M3h-lacune.md` (L1…L20; L16, L17 e L20 decise dal coordinatore, punti 65 d, 53 e 51 b, le altre aperte). Riconciliato con le decisioni del coordinatore sulle interfacce (`docs/decisions/M3-interfacce.md`, punti 1-45, e nel passaggio finale 51, 52, 53, 61-65; qui «punto N») e con le richieste delle altre slice: elenco in `M3h-lacune.md`, «Riconciliazione delle interfacce».

## 1. Ambito

Perimetro dal registro (`python3 -S tools/trace.py ids --stage M3.h`): F-STK-01, F-STK-02, F-STK-03 e la consegna M3.h. Testo di accettazione nel piano attivo `ASTRO_POSTPROCESSING_PLAN_v2.2.1.md`:

- F-STK-01 (riga 1866): media, media pesata e almeno un metodo robusto per rejection; prerequisiti statistici espliciti; con `N = 1` e `N = 2` un percorso senza rejection scelto a priori; con `N = 3` nessuna identificazione dell'outlier dichiarata provata; una perdita di campioni dopo la selezione non autorizza il cambio di metodo.
- F-STK-02 (riga 1867): coverage, pixel invalidi, maschere e footprint; nessun bordo nero nei pixel validi; coverage map e conteggio dei campioni per pixel.
- F-STK-03 (riga 1868): peso per frame da qualità e rumore, stesso stimando, senza doppio conteggio del rumore; report con frame integrati, scartati, esposizione effettiva, `Neff` e motivazione; stesso input e stessi parametri, stesso risultato. `verified_by` T-STK-03 (riga 3775; test, riga 2346: «invarianza al riscalamento comune; `Neff`; copertura»).
- Uscita §21.5 (riga 2690): «SNR, bias, coverage, casi N = 1, 2, 3». Riga di `plans/M3.md`: «T-STK-03; casi N = 1, 2, 3; frame perso dopo la selezione → stop, nessun cambio di metodo». Matrice §5.9 (riga 557), riga «Stacking»: criterio «SNR, bias, coverage, casi limite».

Testo normativo da cui si scrive il contratto: §10.8 C-07 (righe 1455-1469, undici campi); §8.8 (righe 1069-1094: varianza a pesi fissati, pesi e qualità, N basso, `Neff`, pixel senza copertura invalido); §7.3 (riga 702: conteggio, coverage, somma dei pesi, alpha e `Neff` sono grandezze distinte); §8.12 punto 5 e §8.13 (righe 1147, 1166-1167). Contratti esistenti che vincolano la slice: ADR-09.b §b.2 riga h (riga 40) e §b.4 riga C-07 (riga 125); ADR-17.b §b.1, §b.4, §b.6, §b.8, §b.11, §b.12 (T-M3C-VAR-08, T-M3C-VAR-11), §b.13; ADR-03.b §b.4, §b.5, §b.6, §b.13, §b.14; C-02.b §b.1, §b.4, §b.6-§b.8 (precedente dei metodi); BASE-confini §2-§3; ADR-06 (piano di memoria del job).

Dentro:

- contratto C-07 (prima unità, documento con review) e protocollo preregistrato delle soglie;
- metodi: `single` (copia del frame per `N = 1`), `mean`, `weighted_mean`, `mean` + `sigma_clip`, e `median` e `winsorized` (L1 = B; §10.8 C-07 campo 4, riga 1462, li elenca entrambi; ADR-09.b righe 21 e 40); proposta a priori secondo `N`; dominio di ogni metodo e regola per pixel quando il numero di campioni validi scende (L3);
- coverage map, piano del conteggio dei campioni, piano di `Neff` per pixel e canale, regola della maschera d'uscita (L6, L7, L8);
- pesi per frame da rumore e qualità senza doppio conteggio (L5), invarianza al riscalamento comune;
- varianza della pila di ADR-17.b §b.6 per riferimento (righe di M3.g, sensibilità di M3.c), disgiunzione dei master, ammissione degli ingressi `marginal` (§b.8);
- righe della pila esposte a valle per `mean`, `weighted_mean` e `mean` + `sigma_clip` (ADR-17.b §b.1 e §b.4: senza di esse le slice successive non hanno riferimento); per `median` e `winsorized` piano `κ` senza righe e stop dei consumatori per riferimento (L1);
- report, `measure`, job registrato con suite di conformità e modello di memoria ADR-06;
- misure di C-04 sulla pila `marginal` (lista di stelle, PSF con covarianza e G-PSF, G-NOISE-L; completezza e falsi positivi della detection solo come caratterizzazione, L19) con la covarianza per riferimento, riusando le funzioni pure di M3.e (deciso dal coordinatore, punti 23 e 27; unità H0s, H2c, H7c, H7d, H9s); per una pila `rgb` una lista da un piano di detection dichiarato e PSF, G-PSF e G-NOISE-L per canale (L20); fornitore della covarianza per riferimento e risoluzione degli artefatti a monte esposti come funzioni riusabili (O6, O7);
- pila di PUB-REG-01 prodotta dal progetto, con lista, PSF, G-PSF e G-NOISE-L misurate: è il dato reale profondo di T-POST-10 e del Gate M3 (deciso dal coordinatore, punto 40; H11, O8);
- verifica della propagazione della maschera dei pixel difettosi di F-CAL-04 allo stack (rinviata da M3.c, `.claude/worktrees/m3c-c0c/plans/M3c.md` C11b e §12).

Fuori:

- normalizzazione fra frame, pedestal e gradienti variabili (F-STK-05, P1, M6.f): la pila P0 non normalizza (L10);
- rejection avanzata e confronto dei metodi robusti (F-STK-04, P1, M6.f); drizzle (F-STK-06, P1, M6.e); stack per filtro e multi-sessione (F-STK-07, P1, M6.f); mosaici (F-STK-08, P2, M9.a) e bersagli mobili (F-STK-09, P2, M9.e);
- pila di immagini `prestacked` importate (combinazione di pile già impilate, rinvio a F-STK-07); ingressi letti da file oltre all'ammissione di ADR-17.b §b.8 (L11 = E, C-07 §2.1: `marginal` o portata assente → `var.marginal_input`, `independent` per H-IND); pila di CFA prima del debayer (nessun ID nel registro; il resampling della CFA è vietato dalla bozza di M3.g, L10 A, quindi non esistono CFA allineate da impilare);
- benchmark del costo delle covarianze per riferimento: carico B1 di M3.s (L15);
- GUI del report (M4), GPU (M7).

## 2. Prerequisiti e dipendenze reali

- **Gate M3.g DONE** (catena delle consegne a→…→g→h, `plans/M3.md` riga 71). Oggi nessuna fra M3.c…M3.g ha codice: le interfacce che questo piano assume sono in §3.
- **Codice delle slice precedenti che le unità usano davvero** (oltre al gate): `variance_scope` (tipo, `ASTRVSCP`, validazione) lo crea M3.c nell'unità C4v, prima di C5; `channel_covariance` e `CHANCOV` restano a M3.d (D5) (deciso dal coordinatore, punto 1; riga T-M3A-TYP-06 divisa fra M3.c e M3.d). Servono a H7a, H7b, H8 e T-M3H-MSR-01. Il codice `variance.fixed_weight_approximation` esiste già (`image.hpp:320`, `image.cpp:316`, usato in `master.cpp:1187`): D4a di M3.d (`M3d.md` riga 142) aggiunge solo la regola del codice con `demosaic`, che la pila non scrive; nessuna dipendenza da D4a. Il tipo «riga» (identità del campione d'ingresso: chiave del nodo, piano, x, y; ordine canonico) e le righe del debayer li crea M3.d, composizione e pullback generico M3.g in G7 (punto 3): servono a H7a e H7b; l'interfaccia del fornitore della covarianza per riferimento la fissa G7 e H7c la implementa (punto 52 c). La funzione di risoluzione degli artefatti a monte delle righe la possiede G11 di M3.g (punto 52 a): serve a H9s, che la estende alla pila. Il tipo WCS e il campo della grandezza conservata li crea M3.g (G8 e L2 A della bozza `m3g-plan`, righe 174-180): servono a H3g. Funzioni pure di M3.c (I2, punto 61 b): C9 espone la sequenza per pixel di ADR-17.b §b.3 (`ρ_{i,M}(x)`), il confronto degli insiemi di digest e il valutatore del termine dei master, C6 espone `covariance_sources`; servono a H7a, che le compone senza riscriverle. La lettura degli artefatti JSON come ingresso di un job (formato `json` nel confine degli input) la scrive l'unità E4j di M3.e (punti 14 e 26): serve a H9 per lo scoring e a H9s; M3.h non scrive un lettore proprio. La marcatura della bad pixel map (C0b di M3.c: riuso del bit 3 `master_invalid`, L3 di M3.c decisa) serve a T-M3H-BPM-01. La saturazione valutata per ruolo nel report della `.b` (C6 di M3.c, T-M3C-SAT-01; punto 15) serve a H8 (report della pila) e a H7d (stop di saturazione non valutata sulla pila).
- **D.6** (appendice D): `M3.h requires_all F-STK-03` (riga 4250); `F-STK-01 requires_all F-REG-03, F-CAL-06.b, C-07` (righe 3758-3760); `F-STK-02 requires_all F-REG-03` (riga 3761); `F-STK-03 requires_all F-STK-01, F-STK-02, F-REG-01` (righe 3762-3764), `verified_by T-STK-03` (riga 3775); `C-07 decided_by ADR-09.b` (riga 4120). C-07 ha stadio `M3.entry` (riga 3436) e non esiste in `docs/contracts/` (verificato: nessun file `C-07*`).
- **Chiusura dei prerequisiti** (`python3 -S tools/trace.py prereqs M3.h`, 106 ID). Gli ID a stadio M3 che `trace.py check --stage M3.h` richiede coperti nella mappa: F-IO-02, 03, 04, 08, F-CAL-01.b, 02.b, 03.b, 04, 06.b, F-CAL-08, F-REG-01, 02, 03, NFR-LIC-01.d, ADR-03.b, 08.b, 09.b, 10, 16.b, 17.b, C-01.b, C-02.b, C-03, C-04, C-05, C-06, C-07, D-09.b, D-16, D-17.b, G-CAL, più le consegne aggregate M3.a…M3.g (calcolato con le funzioni di `tools/trace.py` sul registro).
- **Contratti letti**: ADR-17.b §b.1-§b.13; ADR-03.b §b.4-§b.6, §b.13, §b.14 e la regola d'unione di ADR-03.a (riga 49); ADR-09.b §b.1-§b.4; C-02.b §b.1-§b.10; BASE-confini §1-§3; ADR-06 «Estensione R2.r». Piano corrente di M3.c (`.claude/worktrees/m3c-c0c/plans/M3c.md`, sola lettura): C0b, C6, C9, C11b, §12.
- **Codice esistente da riusare**, verificato con `codegraph` e `grep` nel checkout principale:
  - kernel per pixel del master in `src/core/master.cpp`, namespace anonimo: `sample_variance`, `mean_value`, `weighted_value`, `robust_value`, `clip_value`, `samuelson_admits`, `require_sigma_clip_not_inert`, ordinamento su `sort_slot` (valore, indice canonico); `codegraph impact clip_value`: chiamanti `method_band`, `combine_rows`, solo in `master.cpp`;
  - `robust_kappa` e `check_kappa_accuracy` (`src/core/include/astro/master_kappa.hpp`, pubblici; `kappa_n_max = 1024`); `codegraph impact robust_kappa`: `preflight_kappa`, `make_plan`, test `test_master_b5`, `test_master_b9`;
  - tipi: `coverage_plane` (`image.hpp:143`, campo `:352`), bit 9 `support_incomplete` (`:61`), `measure_capability` con `merge_measure` (`:327`, `:421`). `variance_scope` e `channel_covariance` **non esistono** (`image.hpp:334-356`; solo l'enumeratore `measure_limit::variance_scope_unknown`, `:319`): `variance_scope` lo crea M3.c (C4v), `channel_covariance` M3.d (D5) (riga precedente); `require_operation_allowed` (`src/core/operations.cpp:83`, 14 simboli toccati, fra cui `master.cpp`, `calibration.cpp`, `calibration_analysis.cpp`, `calibration_job.cpp` e i test di inventario, import e analisi);
  - job con output multipli per ruolo già scritti con `write_files` (`src/core/include/astro/job.hpp:77`).
- **Riuso dai master di M3.b, cosa sì e cosa no** (decisione in L14):
  - si riusa: aritmetica dei valori di `mean`, `weighted_mean` (`M = Σ w x / W` nell'ordine canonico), `median`/`winsorized` (ordine totale, pareggi `−0`/`+0`), procedura `sigma_clip` (soglie strette, `clip_max_iter`, `clip_min_kept` → `support_incomplete`, controllo di Samuelson in aritmetica esatta), `κ` di `robust_kappa` nel suo dominio (`master_kappa.hpp:23`: `median` con `g = 0` e `2 ≤ n ≤ 1024`, `winsorized` con `2g + 1 ≤ n ≤ 1024`; fuori, `master.variance_domain`), regola di rappresentabilità e un solo arrotondamento al `sample_type`. Per `m = 1` la mediana è il campione stesso: `κ(1) = 1` per definizione nel contratto, senza chiamare `robust_kappa`; `N > 1024` con mediana o winsorized è fuori dominio (stop, come C-02.b che sopra 1024 propone `mean`, `C-02-master.md` riga 336);
  - i kernel del master calcolano valore e piano nella stessa passata (`pixel_value {m, v, ok}`, `master.cpp:1241-1300`): estrarre il solo valore ristruttura i kernel del master, non li sposta soltanto (rischio in §12, unità H4a);
  - non si riusa: i piani di varianza del master (`s²/n`, `Σ c_f (x − M)²`, `κ s²`, `frozen_selection` empirica) perché la varianza della pila è propagata dagli ingressi (ADR-17.b §b.6), non stimata dalla dispersione; il dominio `2 max w < W` e `n ≥ 3` di `weighted_mean` (serve allo stimatore empirico del master, non alla formula propagata); la regola «un campione invalido rende invalido il pixel» (C-02.b §b.7), perché nella pila un campione invalido esce dal pixel e il conteggio scende (L3, L8); `single` del master (modello di rumore), perché con `N = 1` la pila copia il frame con la sua varianza; analisi dei gruppi e proposta per ruolo.
- **Dato pubblico**: PUB-REG-01 ACQUISITO l'11/11/2026 (punto 13; `data/public/eso-092.D-0449A/`, record `docs/datasets/PUB-REG-01.md` nel checkout principale): 48 file EFOSC2, light con WCS TAN nelle card, binning 2×2, 1030×1030. Gli hash identificano la copia acquisita: i test usano la copia locale e non riscaricano. I test leggono i FITS decompressi in `data/public/eso-092.D-0449A/fits/` e ne verificano lo SHA-256 dal record; nessuna decompressione nei test né nel prodotto (punto 24). La pila prodotta da H11 è il dato reale profondo di T-POST-10 e del Gate M3 (punto 40). `saturation_adu` = 65535 (BITPIX 16, `BZERO` 32768, `BSCALE` 1; fonte ESO, pagina «CCD#40 on EFOSC2», nel record del dataset) è dichiarato dalla ricetta della `.b` (punto 64).

## 3. Interfacce attese dalle slice precedenti e offerte alle successive

Assunzioni: nessuna delle slice c…g ha codice né piano approvato. Il coordinatore le riconcilia con i piani di M3.c…M3.g; una differenza cambia le unità H3, H3g, H5, H6, H7a, H7b e H9.

**Da M3.c (calibrazione `.b`)**
- I1. Light calibrati `phase = calibrated`, `lin = linear`, `variance_scope = independent` (tipo creato da M3.c in C4v, scritto da C5; punto 1), bit di invalidità con la marcatura della bad pixel map decisa in M3.c (C0b di M3.c: riuso del bit 3 `master_invalid`), campione e varianza NaN sui pixel marcati, `measure` con i codici `calib.*`; saturazione valutata per ruolo nel report della `.b`, artefatto dello stesso nodo (C6, T-M3C-SAT-01; punto 15).
- I2. Offerta di M3.c (punto 61 b; C9 e C6, `calibration_covariance.cpp`): C9 espone come funzioni pure pubbliche la sequenza per pixel di ADR-17.b §b.3 (`ρ_{i,M}(x)` per light e master), il confronto degli insiemi di digest e il valutatore del termine dei master (L10 A di M3.c); C6 espone `covariance_sources`. Per ogni light, accesso deterministico (funzione pura del nodo e degli artefatti del DAG) alle sensibilità `ρ_{i,M}(x)` di ADR-17.b §b.2, a `covariance_sources` e agli insiemi dei frame sorgente dei master del prodotto (ADR-17.b §b.3), per il controllo `var.master_frames_overlap` fra light diversi della pila (§b.6) e per il termine dei master.

**Da M3.d (debayer)**
- I3. Immagini `rgb` con `demosaic`, `variance_scope = marginal`, blocco `channel_covariance` (D5), righe del debayer nel tipo «riga» di M3.d (D6; ADR-17.b §b.1; punto 3).

**Da M3.e (stelle e scoring)**
- I4. L'artefatto di scoring per frame di M3.e (E9 della bozza `m3e-plan`, schema in C-04 secondo L10 di M3.e; offerta «e → M3.f, M3.h, Scoring per frame», `plans/M3e.md` §7.1), legato al digest del light o alla chiave del suo nodo, con la dichiarazione se una metrica contiene il rumore. La pila consuma quel tipo e legge solo le metriche PSF dichiarate indipendenti dal rumore (L5); l'SNR non entra nel peso. H6 si fonde dopo il Gate M3.e col tipo di E9: nessuna struttura provvisoria nel ramo comune.

- I9. Funzioni pure di C-04 offerte da M3.e (bozza corretta `m3e-plan/plans/M3e.md` §7.1): fondo e G-NOISE-L (E5, con la statistica e la distribuzione nulla di C-04 scritte in E0b ed E5; punto 31), detection (E6), fit del profilo con QR condiviso (E7a, EQ), metriche (E7b), G-PSF (E8), schema `astro.stars.v1` (E9) e lettore `json` (E4j). La covarianza dei pixel entra come argomento: M3.e la calcola dal piano (`independent`), H7c la fornisce per riferimento. E5, E6, E7a ed E8 prendono la covarianza dei pixel come argomento (deciso dal coordinatore, punto 27): nessuna copia in M3.h. Con L16 = B (punto 65 d) sandwich e valore atteso del χ² si calcolano dentro E7a; L17 = A (deciso dal coordinatore, punto 53): E5 calcola G-NOISE-L sui residui sbiancati sotto la covarianza `C` ricevuta, con statistica e distribuzione nulla della forma sbiancata in C-04; `not_evaluable` solo dove lo sbiancamento non è definito (`C` non definita positiva o non fornita).

**Da M3.g (resampling)**
- I5. Uscite del nodo di resampling sulla stessa griglia d'uscita per tutti i frame di una pila (larghezza, altezza e WCS identici, dichiarati nella ricetta del resampling), anche per il frame di riferimento (traslazione nulla, compresa nei modelli P0 {traslazione ⊂ similitudine ⊂ affine}, punto 5). Ogni frame ricampionato porta il WCS del frame di riferimento, identico per tutti i frame della pila; lo scarto col WCS composto del frame è solo diagnostica nel report del resampling (deciso dal coordinatore, punto 6).
- I6. `coverage_plane` per piano, bit `support_incomplete` dove la politica dei bordi invalida, campione NaN fuori dal supporto (nessuno zero di riempimento), `variance_scope = marginal`, blocco fra canali per `rgb`, `measure` con `samples.interpolated`. Fase dell'uscita `calibrated`: la bozza corretta di M3.g aggiunge la riga `resample` con uscita `calibrated` (`m3g-plan/plans/M3g.md` righe 25 e 196; `M3g-lacune.md` L15 A), coerente con L9.
- I7. Grandezza conservata (`surface_brightness` o `integrated_flux`) come campo dell'immagine con keyword FITS (L2 A di M3.g, emendamento in G0a, codice in G8) e politica dei bordi nei parametri del nodo (C-06; `plans/M3.md` riga 81).
- I8. Righe del resampling nel tipo «riga» di M3.d, composte col pullback generico di G7 (punto 3): per ogni campione d'uscita le coppie (campione d'ingresso, `r_px`) in ordine canonico, coordinate pixel in base 0 col centro sugli interi (punto 4), funzione pura di ingressi e parametri (ADR-17.b §b.1, §b.5); nel modo flusso includono `|det J|`. È il punto più rischioso: senza I8 la varianza di §b.6 con master comuni non è calcolabile e H7a è bloccata.

**Offerte a M3.k e successive (M3.i, l, m, n, o, q, r, s)**
- O1. Immagine della pila: campioni, piano `VARIANCE` con `variance_scope` (`marginal` se un ingresso è `marginal`, ADR-17.b §b.6), blocco fra canali secondo la regola di ADR-17.b §b.4 per la combinazione di frame (con ingresso `rgb` `marginal` senza blocco l'uscita resta senza blocco, mai zeri), `coverage` per piano, bit di invalidità secondo L8, `phase` secondo L9, `lin = linear`, `measure` = `merge_measure` degli ingressi più i codici propri (`variance.fixed_weight_approximation` con rejection, mediana o pesi stimati dai dati).
- O2. Artefatti per ruolo: conteggio dei campioni per pixel e piano (validi prima della rejection e tenuti, secondo L3); `Neff` per pixel e piano (L7). F-ANA-01.a (M3.r) richiede F-STK-02 (riga 3886).
- O3. Righe della pila per `mean`, `weighted_mean` e `mean` + `sigma_clip` (pesi congelati per pixel e frame, insieme tenuto), funzione pura del nodo, nel tipo «riga» di M3.d con coordinate pixel in base 0 e centro sulle coordinate intere (punti 3 e 4): servono a ogni consumatore «per riferimento» di ADR-17.b §b.4 e §b.8 (apertura, fondo, rumore per scala). Per questi metodi il piano `VARIANCE` è il pullback di queste stesse righe: una sola varianza per pixel. Per `median` e `winsorized` nessuna riga (L1, raccomandazione B): il piano è quello `κ` di L1 con le sue ipotesi dichiarate, e ogni consumatore per riferimento si ferma con `unsupported`, `var.marginal_input` (ADR-17.b §b.8, riga 308).
- O5. Misure di C-04 sulla pila (punto 23), artefatti del nodo `stack.stars` (L18): lista di stelle `astro.stars.v1` della pila (schema di M3.e, E9, con i suoi metadati: geometria, digest e chiave del nodo dell'immagine della pila, che M3.j usa per il controllo della lineage; coordinate in base 0, covarianza del centroide per riferimento); artefatto PSF normalizzato con supporto, errore, fondo fissato e stato G-PSF (C-15 campo 2), nel formato PSF di M3.e (L6 di M3.e), nessun tipo nuovo; esito di G-NOISE-L sulla pila con statistiche e riferimento del modello. Pila `rgb` (L20 = A, deciso dal coordinatore, punto 51 b): una sola lista dal piano di detection dichiarato nella ricetta di `stack.stars` senza default (un canale, oppure una combinazione a pesi fissi dichiarati; combinazione senza blocco fra canali → `var.channel_covariance_absent`, 0 calcoli), un artefatto PSF per canale con il proprio stato G-PSF, un esito G-NOISE-L per canale. Su una pila con `median` o `winsorized` (nessuna riga, L1) `stack.stars` si ferma con `var.marginal_input`. Regole di M3.e riusate, non riscritte: zero stelle rilevate → stop `stars.none_detected` senza artefatto (L9 di M3.e), propagato ai consumatori; saturazione non valutata su almeno un frame della pila (report di H8, punto 15) → stop `stars.saturation_not_evaluated` prima del calcolo (L7 di M3.e). Completezza e falsi positivi della detection sulla pila: caratterizzazione di classe C, nessuna soglia (L19). Consumatori, che dichiarano la dipendenza da H7d/H9s e non rifanno il fit: M3.j (maschera stellare, punto 29), M3.k (G-NOISE-NL), M3.l (denoise lineare), M3.n (riduzione stellare), M3.o (deconvoluzione), M3.q (matching e fotometria del colore), M3.r (Advisor). Prima di H7c, G-NOISE-L su un ingresso `marginal` restituisce `not_evaluable` con motivo, mai un esito calcolato come `independent`.
- O6. Fornitore della covarianza per riferimento (H7c), funzione pura esportata che implementa l'interfaccia del fornitore di G7 di M3.g (deciso dal coordinatore, punto 52 c: insieme di pixel e piani dato, insieme `D` degli scarti con covarianza possibilmente non nulla, simmetrico, dichiarato dal fornitore, qui comprese le separazioni dei master comuni) aggiungendo il termine dei master: dato il nodo della pila e gli artefatti a monte risolti da O7, (a) un insieme di pixel della pila (piano, x, y in base 0) → matrice densa `Cov(y_p, y_q)` nell'ordine canonico dell'insieme; (b) una lista di coppie di pixel → le covarianze delle coppie, senza la matrice densa. Coppie anche fra canali diversi per `rgb` (blocco fra canali e righe del debayer); termine dei master comuni compreso. Pila senza righe (`median`, `winsorized`, L1) o ingresso senza riferimento → `var.marginal_input`, 0 calcoli. Consumatori, che non riscrivono il pullback: M3.i (I4, I6b) e M3.j (J11) per gli ingressi che discendono da una pila, perché il termine dei master comuni lo contiene solo questo fornitore (deciso dal coordinatore, punto 65 b; G7 da solo vale per le catene senza pila), M3.l (AT2, `ρ_T` e `ρ_T^{cd}`), M3.m (tramite AT2, SH5b), M3.n (N5, N6: covarianza densa del gruppo), M3.q (Q6b: apertura e anello sui tre canali). Test T-M3H-STC-01.
- O7. Risoluzione degli artefatti a monte: riuso della funzione di G11 di M3.g, che la possiede (deciso dal coordinatore, punto 52 a); H9s la usa e la estende alla pila dove serve (righe della pila, master comuni), senza una seconda implementazione: nodo della pila → insieme degli artefatti che le righe richiedono (frame ricampionati, debayer, light calibrati, master, con i piani di varianza), ciascuno con l'identità attesa (chiave del nodo e digest), letti col confine di lettura verificata (`read_verified_input`, `src/core/include/astro/hash.hpp:84`); artefatto assente o con identità diversa → stop tipizzato prima di ogni calcolo. Il job `stack.stars` usa questa stessa funzione: una sola implementazione, in G11. Consumatori dell'estensione alla pila: M3.n (N11, che dipende da G11 e da H9s solo per ciò che H9s aggiunge; divergenza D6 di `plans/M3n.md` §3, chiusa dal punto 52 a), e chi costruisce O6 su un ingresso che discende dalla pila (M3.l DN5b, M3.m SH5b, M3.q Q6b). Test T-M3H-SRES-01.
- O8. Catena di test di PUB-REG-01 (H11) riusabile: helper di test (`tests/fixtures/pub_reg01_chain.hpp`, nome indicativo) che costruisce, nello store di un progetto di test, calibrazione, registrazione, resampling, pila e artefatti di `stack.stars` dalla copia locale verificata. M3.n (N12c) la chiede e la riusa; M3.i (ricetta reale del protocollo I1b), M3.o (O11) e M3.s (S14) costruiscono la stessa pila e possono riusarla invece di riscriverla. Test T-M3H-PUB-01, che la usa.
- O4. Report JSON versionato (`astro.stack_report.v1`, nome proposto) con resa testuale, letto da M3.r (Advisor: `Neff` e scarti, §5.9 riga 557). Contiene anche, in forma leggibile dai consumatori e senza campi nuovi di `image`: la saturazione valutata della pila (vera solo se lo è per ogni frame integrato secondo C6 di M3.c, con l'elenco dei frame non valutati; punto 15) e la politica dei pixel con coverage in `(0, 1)` (politica dei bordi e grandezza conservata del resampling, uguali su tutti gli ingressi per H3g, e regola di coverage di L6), richiesta R2 di M3.o (`plans/M3o.md` §3).

**Punti da riconciliare col coordinatore** (bozze vicine lette in sola lettura):
- R1. Fase delle uscite del resampling: la bozza corretta di M3.g scrive la riga `resample` con uscita `calibrated` (L15 A di M3.g, I6), come questo piano assume; convergente, si conferma con la decisione su L15 di M3.g. Questo piano non scrive la riga `resample`.
- R2. Frame di riferimento e WCS della pila: deciso dal coordinatore (punti 5 e 6): traslazione nulla fra i modelli P0, WCS del riferimento su ogni frame ricampionato. Chiuso.
- R3. Ingressi da file: la bozza di M3.g (G11) legge già «da file dichiarato»; con la raccomandazione E di L11 anche la pila li accetta, con l'ammissione di ADR-17.b §b.8. Nessuna divergenza se L11 sceglie E.
- R5. Rinvii di M3.e superati dal punto 23 e covarianza come argomento di E5, E6, E7a, E8: deciso dal coordinatore (punto 27): i rinvii di M3.e per le misure su `marginal` puntano a M3.h (H7c, H7d, job `stack.stars`), non a M3.n, M3.o, M3.l, M3.k, e le funzioni pure prendono la covarianza dei pixel come argomento. Chiuso.
- R4. Chi crea `variance_scope`: deciso dal coordinatore (punto 1): M3.c nell'unità C4v; `channel_covariance` resta a M3.d (D5). Questo piano dipende da C4v e da D5. Chiuso.
- R6. Ingresso di `stack.stars` (richiesta D4 di `plans/M3n.md` §3: ammettere ogni immagine lineare con riferimento, per esempio l'uscita del fondo di M3.i). Non accolta in questo piano: cambia il dominio deciso per `stack.stars` (punto 23, «sulla pila»; L18) e farebbe dipendere il codice di M3.h dalle righe di slice successive nella catena (M3.i); da decidere dal coordinatore: resta aperta (punto 51 c), si decide prima dell'unità del contratto di M3.n. Fino ad allora l'ingresso di `stack.stars` è il nodo della pila.

## 4. Deliverable

- Contratto: `docs/contracts/C-07-stacking.md` (undici campi del §10.1, campo 9 secondo ADR-09.b §b.4); emendamenti di ADR-03.b (riga `stack` della tabella delle operazioni, regola della maschera per gli operatori di combinazione, fase d'uscita), di ADR-06 (piano di memoria del job), di ADR-17.b §b.6 se L1 ammette mediana e winsorized (piano `κ`, nessuna riga); nessun emendamento di ADR-09.b riga h (`Neff` con la sua formula, L1); emendamento di C-04 per la pila (H0s); decisioni di L1…L20 in `docs/decisions/M3h-lacune.md`.
- Protocollo preregistrato: `docs/evidence/M3h-protocollo.md` (K, P, seed, `α`, `m`, margini), committato prima del primo record di misura (T-M3-ADR09-01).
- Codice (nomi indicativi, la scelta è dell'autore): `src/core/include/astro/stack.hpp`, `src/core/stack_recipe.cpp` (ricetta, nodo, preflight), `src/core/combine_kernels.cpp` e `src/core/include/astro/combine_kernels.hpp` (kernel estratti da `master.cpp`, L14), `src/core/stack_kernel.cpp` (metodi per pixel), `src/core/stack_coverage.cpp`, `src/core/stack_weights.cpp`, `src/core/stack_variance.cpp`, `src/core/stack_report.cpp`, `src/core/stack_job.cpp`, `src/core/stack_stars.cpp` e `src/core/stack_stars_job.cpp` (H7c, H7d, H9s), `src/core/stack_upstream.cpp` (risoluzione degli artefatti a monte esportata, O7, H9s). Helper di test riusabile `tests/fixtures/pub_reg01_chain.hpp` (O8, H11).
- Test e fixture: `tests/fixtures/syn_stk.hpp` (`FIX-SYN-STK-01`), oracle della varianza di §b.6 in `tests/fixtures/stk_variance_oracle.hpp`, `tests/unit/test_stack_*.cpp`.
- Tracciabilità: `tests/trace/M3h.tsv` con le righe di F-STK-01, F-STK-02, F-STK-03, M3.h, C-07 e di **tutti** gli ID a stadio M3 della chiusura elencati in §2 (righe riprese dalle mappe di M3.a…M3.g). Scheletro in H0; ogni unità aggiunge i token dei propri test alla chiusura; H12 la verifica. Voce `M3.h:tests/trace/M3h.tsv:trace-check-m3h.txt` nel ciclo di `step_trace` di `tools/check.sh` (riga 150, oggi solo M2, M3.a, M3.b), aggiunta in H0.
- Evidenza: `docs/evidence/M3h-H<n>.md` per unità, `docs/evidence/M3-h.md` per il gate; `docs/test-matrix.md` (righe di §8) e `STATO.md` aggiornati alla chiusura delle unità.

File condivisi fra unità: `src/core/CMakeLists.txt`, `tests/unit/CMakeLists.txt`, `docs/test-matrix.md`, `tests/trace/M3h.tsv`, `tools/check.sh` (una riga, H0), `src/core/include/astro/stack.hpp`. Regola di fusione: ogni unità aggiunge righe in un proprio blocco contiguo, senza riordinare né modificare righe altrui; un conflitto di rebase si risolve per unione dei blocchi; nella mappa ogni unità aggiunge i propri token alle righe dello scheletro di H0, la matrice la aggiorna il coordinatore alla chiusura dell'unità. `stack.hpp` lo crea H3; le unità successive vi aggiungono dichiarazioni in coda al proprio blocco.

File e contratti condivisi con altre slice (punti 36 e 45): l'ordine degli emendamenti è quello dei gate lungo la catena delle dipendenze del registro (`tools/trace.py prereqs`), e la catena per `operations.*` e per le tabelle ordinate dei testi condivisi è d → g → h → k → j → i → l → m (punto 65 a). Quindi H0 parte dal testo lasciato da C0a, D0a, G0a e si fonde dopo G0a; H3 aggiunge la riga `stack` a `src/core/operations.hpp` e `operations.cpp` dopo il ff del Gate M3.g; H0 emenda la tabella di ADR-03.b §b.14, ADR-06 (H0, H0s) e ADR-17.b §b.6 (se L1 B); le slice successive (M3.k, M3.j, M3.i, M3.l, M3.m) partono dal testo lasciato da M3.h. C-04 lo emenda H0s dopo E0b di M3.e, che lo precede.

## 5. Metodo per ogni unità

Contratto letto; test scritti da un agente diverso dall'autore del codice e visti fallire; `codegraph impact` sui simboli condivisi toccati, con i test elencati rieseguiti; codice; `tools/check.sh` e `tools/mutate.sh`; review con `tools/review.sh M3h-H<n>-roundN` (tetto 2 giri); record. Il modello di ogni delega si legge da `tools/model-routing.tsv`. Le soglie non si allentano dopo una misura. Test statistici in esecuzione seriale, al 70% di CPU e RAM, temporanei in `tmp/`.

## 6. Unità (ordine topologico)

Ordine: **H0 → H1 → H2a → H2b**; **H3** dopo H0 e il ff del Gate M3.g (punto 65 a); **H4a** dopo la decisione di L14 e H2a, anche in parallelo a H3 (solo `master.cpp` e `combine_kernels`); **{H4b, H5, H6}** dopo H3 (H4b anche dopo H4a), in parallelo (file distinti); **H3g** dopo H3 e il codice di G8 di M3.g (WCS, grandezza conservata); **H4c** (`λ_T`, L21 = D) dopo H0 e H2a, indipendente dal codice delle slice precedenti; **H7a** dopo H2b, H4b, H4c, H6 e il codice di M3.c (I2: C9 e C6; C4v), M3.d (D5, tipo «riga» e righe del debayer, I3) e M3.g (G7, I8); **H7b** dopo H7a; **H0s** (emendamento di C-04 per la pila) dopo H0 e E0b di M3.e; **H2c** (fixture stellare della pila) dopo H0s e H2b; **H7c** dopo H7b, H2c e il codice di M3.e (E5, statistica e distribuzione nulla di C-04, punto 31), M3.d (tipo «riga») e M3.g (G7); **H7d** dopo H7c e il codice di M3.e (E6, E7a, E7b, E8, EQ, E9); **H9s** dopo H7d, H9 e il codice di G11 di M3.g (funzione di risoluzione degli artefatti a monte, punto 52 a); **H8** dopo H4b, H5, H6, H7b; **H9** dopo H8 e H3g; **H10** dopo H7b e H9; **H11** dopo H9, H9s e S2c di M3.s (PUB-REG-01 è acquisito, punto 13; la pila reale porta le misure di `stack.stars`, punto 40); **H12** (gate e verifica della mappa) per ultima. Unità in parallelo secondo la regola del carico (punto 10; CLAUDE.md, «Modelli e parallelismo»), mai due sugli stessi file sorgente.

Possono partire prima del Gate M3.g, perché sono documenti, test o funzioni pure su tipi già esistenti:

- H1 (protocollo): subito, anche durante M3.c…M3.g. H0 (contratto) si scrive partendo dal testo lasciato da C0a, D0a, G0a e si fonde dopo G0a (punto 65 a); richiede il testo di C-06 per I5…I8 solo nelle parti che lo citano, e lo marca come dipendenza.
- H2a (fixture dei valori): dopo H0.
- H2b (oracle di §b.6): dopo H0 e dopo il contratto C-06 (definizione delle righe), non dopo il codice di M3.g.
- H0s e H2c: dopo il contratto C-04 (E0b di M3.e) e il testo di C-06; i test rossi di H7c e H7d dopo H2c.
- H3, H4a, H4b, H5, H6: usano immagini sintetiche costruite in memoria con i tipi che esistono oggi in `image.hpp` (`coverage_plane`, bit 9, piano di varianza, `plane_layout`, `process_phase`); nessuna di queste legge `variance_scope` o `channel_covariance`, che non esistono ancora (§2). Tecnicamente non dipendono dal codice di M3.d…M3.g, ma H3 aggiunge la riga `stack` a `operations.*` e la catena dei file condivisi mette h dopo d e g (punto 65 a): H3 si fonde dopo il ff del Gate M3.g e le altre si fondono dopo H3 (crea `stack.hpp`); il lavoro nel worktree può partire prima. Eccezioni: in H5 la parte di T-M3H-BPM-01 sulla marcatura usa il bit 3 `master_invalid` (L3 di M3.c decisa) e non richiede codice di M3.c; la parte sulla catena del prodotto richiede il codice di C11b. H6 legge l'artefatto di scoring di M3.e (I4, E9) e si fonde dopo il Gate M3.e.
- Non possono partire prima del codice delle slice precedenti: H3g (G8 di M3.g), H7a e H7b (M3.c, M3.d, M3.g), H8 (via H7b), H9 (lettura dei nodi di resampling, unità JSON di M3.e), H9s (G11 di M3.g), H10, H11.

**Fusione del codice e gate** (deciso dal coordinatore, punti 10 e 18): nessuna unità di codice si fonde prima del ff del gate della slice da cui dipende il suo codice, anche se dipende da una sola unità già fusa; documenti, protocolli, fixture, test rossi e codice preparato nel worktree possono partire prima. Slice il cui gate apre la fusione, per unità di codice: H4a → M3.b (`master.cpp`); H3 → M3.g (riga `stack` in `operations.*` dopo G11 e D7, punto 65 a); H4b, H5, H6 → dopo H3 (`stack.hpp`), quindi dopo il Gate M3.g (H6 anche dopo il Gate M3.e, tipo di E9); H3g → M3.g; H7a, H7b → M3.g (dipendono anche da M3.c e M3.d, che lo precedono nella catena); H8 → M3.g (via H7b); H9 → M3.g (nodi di resampling; unità JSON e scoring di M3.e); H7c, H7d, H9s → M3.g (H7c implementa l'interfaccia del fornitore di G7, H9s usa la funzione di G11, punto 52; dipendono anche da M3.d ed M3.e, che lo precedono nella catena). H0 è un documento e si fonde dopo G0a (punto 65 a); H0s dopo H0 e E0b di M3.e; H1, H2a, H2b, H2c sono documenti o fixture e si fondono quando sono pronti. Test rossi (punto 34): i test di ogni unità si scrivono prima e restano nel ramo della loro unità; si fondono nel ramo comune solo insieme al codice che li rende verdi, dopo il ff del gate richiesto da quel codice. H10 e H11 sono solo test, ma provano codice di M3.h: H10 si fonde dopo H7b e H9, H11 dopo H9s e S2c di M3.s.

### Modelli per unità (si legge prima di ogni delega)

| Unità | Test (agente diverso dal codice) | Codice | Motivo |
|---|---|---|---|
| H0, H1 | n/d | n/d | solo documenti; nessuna riga in `tools/model-routing.tsv` |
| H2a | Opus | n/d | fixture con verità analitica in aritmetica razionale esatta, oracolo dei valori |
| H2b | Opus | n/d | oracolo esatto del pullback di ADR-17.b §b.6 con master comuni e righe |
| H3 | Sonnet | Sonnet | tipi, ricetta, domini, codici, preflight senza statistica |
| H3g | Sonnet | Sonnet | precondizioni binarie su WCS e grandezza conservata |
| H4a | Opus | Opus | estrazione dei kernel del master con bit-identità |
| H4b | Opus | Opus | kernel della pila, numero di campioni variabile per pixel, `κ(m)` |
| H4c | Opus | Opus | progetto del calcolo di `λ_T` con errore dichiarato (emendamento di C-07 §6.6.1 con review propria), codice, oracle indipendente nel test fino a `m = 1024` |
| H5 | Sonnet | Sonnet | coverage, conteggio, maschera: regole binarie |
| H6 | Opus | Opus | pesi, `Neff`, invarianza al riscalamento con bound d'arrotondamento |
| H7a | Opus | Opus | varianza per riferimento, pullback, disgiunzione, ammissione |
| H7b | Opus | Opus | righe esposte, blocco fra canali, coerenza piano-righe |
| H0s | n/d | n/d | solo documento |
| H2c | Opus | n/d | fixture stellare della pila, covarianza nota, bound di Cramér–Rao |
| H7c | Opus | Opus | covarianza locale per pullback, fondo e G-NOISE-L su `marginal` |
| H7d | Opus | Opus | fit con covarianza correlata, metriche, G-PSF |
| H8 | Sonnet | Sonnet | report e `measure` |
| H9 | Sonnet | Sonnet | job, registro, memoria, conformità |
| H9s | Sonnet | Sonnet | job `stack.stars`, registro, memoria, conformità |
| H10 | Opus | n/d | Monte Carlo e test statistici (S), solo test |
| H11 | Sonnet | n/d | dato reale e riesecuzioni, solo test |
| H12 | n/d | n/d | gate: run completi e mappa; passi meccanici Haiku |

Righe proposte per `tools/model-routing.tsv` (non modificato da questo piano; colonne unità, test, codice; per le unità di soli test la colonna codice ripete il modello dei test):

```
H2a	opus	opus
H2b	opus	opus
H3	sonnet	sonnet
H3g	sonnet	sonnet
H4a	opus	opus
H4b	opus	opus
H4c	opus	opus
H5	sonnet	sonnet
H6	opus	opus
H7a	opus	opus
H7b	opus	opus
H2c	opus	opus
H7c	opus	opus
H7d	opus	opus
H8	sonnet	sonnet
H9	sonnet	sonnet
H9s	sonnet	sonnet
H10	opus	opus
H11	sonnet	sonnet
```

Revisione: `tools/review.sh` (Argon, poi `--reviewer claude`). Ricognizione e passi meccanici: Haiku.

### H0. Contratto C-07 ed emendamenti — solo documenti

ID: C-07 (stadio M3.entry), decisioni di L1…L15 (L16…L20 vanno a H0s). Prima unità della slice, con review (`tools/review.sh M3h-H0-roundN`). C-07 non ha test propri in H0: la sua riga della mappa la coprono i test delle unità successive (§8, tabella ID → test).
Fa: `docs/contracts/C-07-stacking.md` con gli undici campi di §10.1 e il campo 9 di ADR-09.b §b.4 (riga C-07: valori dei metodi E; varianza S con MC-lin di T-M3C-VAR-08; `Neff` e invarianza E; casi `N = 1, 2, 3` e frame perso B; rejection S con potenza o come controllo di coerenza; PUB-REG-01 R). Scrive la formulazione P0 unica di ADR-09.b riga h (stimando, metodi, proposta a priori secondo `N`). Emendamenti, secondo le decisioni: ADR-03.b (riga `stack` della tabella delle operazioni §b.14, regola della maschera per gli operatori di combinazione al posto dell'unione di ADR-03.a riga 49, fase d'uscita), ADR-06 (piano di memoria del job: `N` fasce di campioni, varianza, maschera e coverage in ingresso; buffer di ordinamento e indicatori di rejection per worker; accumulatori del pullback `O(K·ℓ)` per worker di ADR-17.b §b.4; accumulatori del report per riga; piani d'uscita per fascia: pila, `VARIANCE`, coverage, conteggi di L3 e L7, `Neff`, e per `rgb` i tre piani di `channel_covariance`; la passata preliminare che stima `σ̂_i` per frame se L5 sceglie B o D; checkpoint del job sì o no, che decide se T-M3BASE-15 e 19 si applicano), ADR-17.b §b.6 se L1 ammette mediana e winsorized (piano `κ` con le sue ipotesi, nessuna riga, L1 B); emendamenti scritti sul testo lasciato da C0a, D0a, G0a e fusi dopo G0a (punti 36, 45 e 65 a, §4). Scheletro di `tests/trace/M3h.tsv` (righe di §8, senza token) e voce M3.h in `tools/check.sh` (§4).
Nessun test, nessun codice di prodotto. Decisioni: punto 77 (L1-L15, L18, L19), più L16, L17, L20 già decise; L21 = D e correzioni della review di H0 al punto 100 (blocco `λ_T`, parte incrociata dei master, `saturated_sample_count`, `scale_rel_tol`, modello di memoria senza termini `N·S` residenti e budget di riferimento). ADR-06 «Estensione M3.h»: nessun checkpoint per `stack.combine`, quindi T-M3BASE-15 e 19 non si applicano a T-M3H-JOB-01.

### H1. Protocollo preregistrato — solo documento

Stato: scritta, versione 1, corretta dopo il giro 1 di review (`tools/review.sh M3h-H1-roundN`). Test di §8.8 (protocollo §9): maggiorante per realizzazione, stima diretta del bias con soglia `0,1` e potenza propria, H-LOC come tetto `3·10⁻³` del margine con il suo test in H10 (protocollo §9.4, punto 111 e). Dipendenza: la versione di C-04 (commit e SHA-256) si fissa alla chiusura di E0c, prima del record di H10 (protocollo §9.10); il kernel di resampling viene da C-06 del commit `6747b6a` (protocollo §3.1).
ID: C-07 campo 9; ADR-09.b §b.4 e T-M3-ADR09-01.
Compito aggiuntivo (punto 108 b e c): il test di §8.8 di C-07 §9.2 (flussi d'apertura delle stelle che determinano i pesi, nella pila con pesi `quality_noise` stimati sugli stessi frame, sorgente `noise_model` compresa): H1 ricava il maggiorante dell'accoppiamento fra rumore e pesi o fissa il criterio di equivalenza per realizzazione, con dimensioni, margine e soglie, prima di ogni misura; se non lo chiude torna al coordinatore prima di H6.
File `docs/evidence/M3h-protocollo.md`: per ogni test S `K`, `P`, seed, parametri, `α = 10⁻³` con Bonferroni sulle `m` statistiche, margini deterministici `τ_k` dalla regola I (ADR-17.b §b.10); quantili χ² e binomiali esatti; potenza della rejection o dicitura «controllo di coerenza». Committato prima del primo record di misura.

### H2a. Fixture `FIX-SYN-STK-01`: generatore e oracle dei valori — ~400 righe, solo test

`tests/fixtures/syn_stk.hpp`, scritto da chi non scrive l'operatore, con `tests/fixtures/exact_rational.hpp`. Repliche dello stesso stimando `S` con rumore di varianza nota per frame (anche eteroschedastico); `N` ∈ {1, 2, 3, 8, 11, 20}; outlier iniettati in posizioni note (cosmici, separabili per costruzione); saturazione; frame con trasparenza ridotta («nuvole», stimando diverso, per la caratterizzazione di L10); pixel invalidi per frame (bpm, bordi) con conteggio atteso per pixel; coverage per frame nota; pesi e metriche PSF dichiarati; sorgenti di flusso noto (perdita di segnale) e transizioni di coverage e di conteggio (artefatti) per H10. Oracle dei valori in aritmetica razionale esatta per ogni metodo (compresi `median` e `winsorized` se L1 li ammette) con numero di campioni variabile per pixel. Senza codice di prodotto.

### H2b. Oracle della varianza di §b.6 — ~350 righe, solo test

`tests/fixtures/stk_variance_oracle.hpp`. Pullback esatto `J diag(v) Jᵀ` in aritmetica razionale fino alle sorgenti: light, master comuni (catene di ADR-16.b §b.5 con sensibilità di ADR-17.b §b.2 ricavate dal test, non dal prodotto), righe di resampling ricavate dalla definizione del kernel di C-06 su griglie fino a 16×16. Casi di T-M3C-VAR-08: pile di 3 e di 8 frame con master comuni, senza registrazione (identità) e con spostamenti subpixel e interi diversi. Dipende dal testo di C-06, non dal codice di M3.g.

### H3. Tipi, ricetta, nodo, preflight — ~350 righe

ID: F-STK-01 (domini, proposta a priori), F-STK-03 (stesso stimando: precondizioni sui tipi esistenti), C-07 campi 2, 4, 10; ADR-03.b §b.14 (riga `stack`).
Fa: `stack_recipe` (metodo, rejection, parametri di `sigma_clip` come in C-02.b §b.10, `winsor_g`, minimo di campioni per pixel secondo L3, specifica dei pesi secondo L5, eventuale tolleranza dei livelli secondo L10), nodo `stack.combine` con ingressi in ordine canonico (digest del light crescente) e `stack_algorithm_version`; proposta a priori secondo `N` (C-07, sul modello di C-02.b §b.4); validazione dei domini: `N = 1` solo `single` (copia con avviso), `N = 2` senza rejection, `sigma_clip` inerte per `N` → stop (Samuelson in aritmetica esatta, riuso di `samuelson_admits`), `median` o `winsorized` con `N > 1024` (`kappa_n_max`) → stop, mediana o winsorized con pesi non uniformi → stop secondo L1, metodo fuori tabella o parametro assente o vietato → stop tipizzato; precondizioni dello stimando sui soli tipi esistenti, prima di ogni lettura di campioni: stesse dimensioni, stesso layout e canali, stessa unità, esposizione entro tolleranza dichiarata, fase e linearità con `require_operation_allowed` sulla riga `stack` (aggiunta a `operations.cpp`). WCS e grandezza conservata in H3g.
Test: T-M3H-C07-02 (parte domini e proposta, confine `N = 1024`/`1025`), T-M3H-EST-01 (parte tipi esistenti), T-M3H-DSC-01.
Rischio: `require_operation_allowed` tocca 14 simboli (`codegraph impact`); la riga nuova non cambia le righe esistenti: T-M2R1-05 e T-M3A-TYP-18 rieseguiti. `operations.hpp/.cpp` li modifica H3 dopo il ff del Gate M3.g, dopo D7 e G11, e prima delle slice successive della catena (punti 36, 45 e 65 a).

### H3g. Precondizioni su WCS e grandezza conservata — ~150 righe

Dopo H3 e il codice di G8 di M3.g (tipo WCS e campo della grandezza conservata, L2 A e L6 di M3.g).
ID: F-STK-03 (stesso stimando); C-07 campo 2; I5, I7.
Fa: nel preflight, prima di ogni lettura di campioni, stato del WCS e WCS identici su tutti gli ingressi (anche tutti `absent` o tutti `invalid`: l'uscita porta lo stato comune, punto 6) e stessa grandezza conservata; stop tipizzato con i digest nel contesto solo sulla difformità. Non chiama il controllo G-WCS (deciso dal coordinatore, punto 65 c).
Test: T-M3H-EST-01 (parte WCS e grandezza conservata).

### H4a. Estrazione dei kernel di valore dal master — ~250 righe

Dopo C4v di M3.c, dal cui testo parte (L14 = A, punto 77: bit-identità sui master della versione 5), e H2a (oracle dei valori); non dipende da H3. ID: L14; C-02.b (bit-identità dei master).
Fa: estrazione dei kernel di valore da `master.cpp` in `combine_kernels` come funzioni pure parametrizzate dal numero di campioni `m` del pixel (stessa aritmetica, stesso ordine; i master restano bit-identici e `master_algorithm_version` non cambia). Oggi valore e piano si calcolano nella stessa passata (`master.cpp:1241-1300`): l'estrazione separa il valore e lascia il piano nel master, quindi ristruttura i kernel del master, non li sposta soltanto. Nessun codice della pila.
Test: riesecuzione di tutti i test `test_master*` (T-M3B-C02-*, T-M3B-FLAT-*, T-M2R2-*) con master bit-identici a prima; test unitari dei kernel estratti contro l'oracle di H2a.
Rischio: è una modifica a un confine condiviso del master (§12).

### H4c. Blocco fra canali dei metodi d'ordine, `λ_T` — unità di progetto e codice

Dopo H0 e H2a; non chiama codice delle slice precedenti. ID: L21 (= D, punti 100 a e 106 c); C-07 §6.6.1; ADR-17.b §b.6. Review propria del progetto (`tools/review.sh M3h-H4c-roundN`) prima del codice.
Fa: progetto del metodo e emendamento di C-07 §6.6.1 che fissa, per ogni `(m, g)`, la famiglia (tabelle certificate generate fuori linea da uno strumento del progetto e fissate per hash dove il costo lo permette; altrimenti la forma `r/m + (κ_T − 1/m)·h(r)` con `h` dispari a coefficienti non negativi dal grado 3 e `h(1) = 1`, con il bound d'errore dimostrato), l'errore dichiarato `ε_λ(m, g)`, `δ_λ` col requisito della garanzia sul blocco e il tetto di costo del preflight; poi il codice: funzione pura di valutazione, stop `stack.lambda_accuracy`, `stack.lambda_domain` e `stack.channel_covariance_rounding`, contatori. Punto di partenza non normativo: `docs/decisions/M3h-lambda-note.md`. Se costo e accuratezza non reggono insieme, torna al coordinatore: nessuno stop di ripiego sulle pile OSC.
Test: T-M3H-LAM-01 (oracle indipendente nel test fino a `m = 1024`, mediana e winsorized; proprietà; semidefinitezza del blocco; tetto di costo; stop).

### H4b. Metodi per pixel della pila — ~300 righe

Dopo H3 e H4a. ID: F-STK-01; C-07 campi 4, 6, 8; L1, L2, L3.
Fa: kernel della pila per `mean`, `weighted_mean`, `mean` + `sigma_clip` (selezione come C-02.b, poi combinazione dell'insieme tenuto secondo L2), e `median` e `winsorized` se L1 li ammette, con `κ(m)` precalcolato nel preflight: `κ(1) = 1` per definizione, `robust_kappa` per `2 ≤ m ≤ N ≤ 1024` (median con `g = 0`; winsorized `κ_T(m, g)` con `m ≥ 2g + 1`, minimo per pixel di L3); regola per pixel di L3 (sotto il minimo: `support_incomplete`, campione e varianza NaN, nessun cambio di metodo; `sigma_clip` che non può rifiutare su un pixel resta lo stesso metodo e si marca per pixel secondo L3); con `N = 3` nessuna dichiarazione di outlier identificato.
Test: T-M3H-C07-01, T-M3H-C07-04, T-M3H-C07-05 (parte appartenenza esatta su outlier separabili).

### H5. Coverage, conteggio, maschera, bordi — ~300 righe

ID: F-STK-02; F-CAL-04 (verifica della propagazione, rinviata da M3.c); C-07 campo 7; ADR-03.b §b.5, §b.6; L6, L7, L8.
Fa: coverage della pila secondo L6 (sui campioni validi prima della rejection, così non dipende dalla rejection); piani del conteggio per pixel e piano secondo L3 e L7 (campioni validi, campioni tenuti); pixel con conteggio 0 → coverage 0, `support_incomplete`, campione e varianza NaN (mai zero); maschera d'uscita secondo L8; un campione invalido (bordo, bpm, saturo, `support_incomplete` del resampling) non entra mai nel valore. Nessun bordo nero: nessun campione di riempimento entra nei pixel validi.
Test: T-M3H-COV-01, T-M3H-BPM-01 (marcatura secondo C0b di M3.c; parte della catena dopo il codice di C11b, vedi §6), T-STK-03 (parte copertura).

### H6. Pesi e `Neff` — ~300 righe

ID: F-STK-03 (pesi, doppio conteggio, `Neff`); C-07 campi 3, 6; L5.
Fa: peso per frame e piano secondo C-07 §6.2 (L5 = D, punto 77): `declared`, oppure `quality_noise` con `σ̂²` dal piano di varianza del light calibrato prima del resampling, convertito nella grandezza conservata, e `q_i` dalla FWHM equivalente o dall'HFD dello scoring di M3.e (I4), calcolato nel `prepare` prima di ogni combinazione, normalizzazione `w = e_min / e` e nessuna regolarizzazione, costanti nel report; scoring con `contains_noise_term: true` → `stack.weights_double_count`; pesi non finiti, negativi o tutti nulli → stop; `Neff = (Σ w)² / Σ w²` (ADR-09.b riga h, invariata) per pixel e piano sull'insieme dei campioni usati (tenuti, con rejection); per `median` e `winsorized`, a pesi uniformi obbligatori (L1), la stessa formula dà `Neff = m`, con oracle il conteggio dei campioni validi del pixel (H2a); l'efficienza `1/κ(m)` è una grandezza separata del report (H8), non `Neff`; invarianza al riscalamento comune dei pesi (identità bit a bit per fattori potenza di 2, bound d'arrotondamento derivato nel contratto per gli altri).
Test: T-STK-03 (invarianza e `Neff`), T-M3H-WGT-01.

### H7a. Varianza della pila, disgiunzione, ammissione — ~300 righe

Dopo H2b, H4b (insieme tenuto per pixel), H4c (`λ_T`), H6 (pesi) e il codice di M3.c (I2: C9 e C6; C4v `variance_scope`), M3.d (D5, tipo «riga» e righe del debayer per `rgb`, I3) e M3.g (G7 pullback, I8).
ID: F-STK-01 (varianza), F-CAL-06.b (uso); ADR-17.b §b.3, §b.6, §b.8; I2, I3, I8.
Fa: varianza per pixel con la formula di §b.6 (termine dei light per pullback lungo le righe composte; termine dei master comuni composto con le funzioni pure di C9 e C6 di M3.c, `ρ_{i,M}(x)`, insiemi di digest e valutatore, lungo le righe di G7, senza riscriverle: punto 61 b) sull'insieme tenuto e con i pesi di H6; per `median` e `winsorized` il piano `κ` di L1 (`κ(m)·v̄_ind + V_M`, ipotesi dichiarate, nessuna riga); controllo di disgiunzione dei master del prodotto fra tutti i frame prima di ogni calcolo (`var.master_frames_overlap`, 0 calcoli) e, per i master esterni con digest diversi, ipotesi `master_frames_disjoint_not_verified:<digest>` nel report (§b.6); ammissione di §b.8 (`var.marginal_input` senza riferimento, 0 calcoli) con la funzione di ammissione di G7, più i soli controlli propri della pila (disgiunzione dei master, `variance.scope_unknown`), sugli ingressi ammessi da L11, compreso l'ingresso da file con `VARIANCE` e portata assente (`variance.scope_unknown`, punto 16), trattato come ingresso senza riferimento; ingressi senza `VARIANCE`: con pesi dichiarati (L5 C) pila senza piano di varianza e codice `variance_absent` in `measure`, mai una varianza inventata; con pesi da rumore (L5 B) stop, perché `σ̂_i` non è calcolabile; `variance_scope` d'uscita.
Test: T-M3C-VAR-08 (parte oracle, con H2b), T-M3C-VAR-11 (parte M3.h, con l'ingresso da file secondo L11), T-M3H-MSR-01 (parte varianza e `variance_scope`).
Bloccata finché I2 (C9 e C6), I3 e I8 non esistono nel codice di M3.c, M3.d e M3.g.

### H7b. Righe esposte e blocco fra canali — ~250 righe

Dopo H7a.
ID: ADR-17.b §b.1, §b.4, §b.6; L1.
Fa: righe della pila esposte come funzione pura del nodo (O3): pesi congelati con `variance.fixed_weight_approximation` per rejection e pesi stimati dai dati, per `median` e `winsorized` nessuna riga (L1): il nodo le dichiara assenti e un consumatore per riferimento si ferma con `var.marginal_input`, 0 calcoli; verifica che il piano `VARIANCE` coincida col pullback delle righe esposte; blocco fra canali con la regola di ADR-17.b §b.4 (ingresso `rgb` `marginal` senza blocco → uscita senza blocco, nessuno zero; `independent` → blocco presente e nullo).
Test: T-M3C-VAR-11 (parte blocco fra canali sulla combinazione di frame), T-M3H-MSR-01 (parte blocco e `variance.fixed_weight_approximation`).

### H0s. Emendamento di C-04 per le misure sulla pila — solo documento

Dopo H0 e il contratto C-04 (E0b di M3.e). ID: C-04 (criteri), G-PSF, G-NOISE-L; ADR-17.b §b.4-§b.6, §b.8 (riga «somma o media su più pixel con incertezza dichiarata … sì, con riferimento»); punto 23. Con review (`tools/review.sh M3h-H0s-roundN`).
Fa: sezione di C-04 «immagini `marginal` con riferimento»: criteri di C-04 applicati alla pila solo dove l'oracle vale con rumore correlato: fit, centroide, PSF e G-PSF (L16) e G-NOISE-L (L17), con metriche e soglie di C-04; completezza e falsi positivi della detection dichiarati come limite, caratterizzazione di classe C senza soglia (L19); stop di `stack.stars` su una pila con `median` o `winsorized` (L1); pila `rgb` secondo L20 (piano di detection dichiarato, PSF, G-PSF e G-NOISE-L per canale); stop riusati da M3.e (zero stelle, saturazione non valutata sulla pila, O5); statistica e distribuzione nulla di G-NOISE-L quelle di C-04 (E0b, E5; punto 31), con la covarianza della pila come argomento; covarianza dei pixel dello stampo e del fondo per pullback lungo le righe della pila (O3) composte con quelle del resampling e del debayer fino alle sorgenti; stimatore del fit e covarianza dei parametri (L16); statistica di G-NOISE-L con pixel correlati (L17); casa degli artefatti (L18); `not_evaluable` di G-NOISE-L su `marginal` senza riferimento; piano di memoria del job `stack.stars` (emendamento di ADR-06), con la decisione se `stack.stars` ha un checkpoint, che decide se T-M3BASE-15 e 19 si applicano a T-M3H-SJOB-01; criteri di classe e soglie nel protocollo (H1, versione 2) prima della misura. Nessun codice.

### H2c. Fixture stellare della pila — ~350 righe, solo test

Dopo H0s e H2b. `FIX-SYN-STARS-01` di M3.e (E2a, E2b) estesa alla pila: campi di stelle gaussiane e Moffat con centro, FWHM e flusso noti in ogni frame, registrazione nota, pila sintetica con righe note (traslazioni subpixel e interi, master comuni), quindi covarianza dei pixel esatta per costruzione; `C` fissata e indipendente dai parametri (nessun rumore fotonico della stella nella covarianza dell'oracle, L16); oracle del bound di Cramér–Rao `(Jᵀ C⁻¹ J)⁻¹` e del sandwich esatto ai parametri veri, calcolati con un risolutore diretto scritto nel test (eliminazione di Gauss con pivoting parziale in `long double`, o aritmetica razionale sui casi piccoli), indipendente dal modulo QR del prodotto e senza librerie esterne (deciso dal coordinatore, punto 28); per G-NOISE-L campi di fondo con piano corretto e piano sbagliato del fattore preregistrato e oracle della covarianza dei residui `C_r` con il fondo stimato dai dati (L17); campi di rumore puro della pila e stelle iniettate per la caratterizzazione della detection (L19); pila `rgb` con blocco fra canali noto, PSF diversa per canale e una variante senza blocco (L20). Scritta da chi non scrive H7c e H7d.

### H7c. Covarianza locale, fondo e G-NOISE-L sulla pila — ~350 righe

Dopo H7b, H2c e il codice di M3.e (E5, con la statistica e la distribuzione nulla di C-04; punto 31), M3.d (tipo «riga») e M3.g (G7). ID: C-04 campi 2, 3, 6 (sezione di H0s); G-NOISE-L; ADR-17.b §b.4, §b.8; L17 (decisa, punto 53).
Fa: fornitore della covarianza per riferimento su un insieme di pixel della pila (stampo, finestra del fondo, kernel di detection), che implementa l'interfaccia del fornitore di G7 di M3.g (punto 52 c) con il termine dei master (composto in H7a con le funzioni pure di C9 e C6 di M3.c, non riscritte) sopra il pullback di G7 e l'insieme `D` dichiarato comprese le separazioni dei master comuni: `Cov(y_p, y_q)` per pullback lungo le righe della pila, del resampling e del debayer, compreso il termine dei master comuni; esportato come funzione pura per le altre slice (O6): insieme di pixel → matrice densa in ordine canonico, lista di coppie → covarianze delle coppie, coppie fra canali per `rgb`; varianza del filtrato della detection per pullback; fondo con il valore della funzione di E5 e incertezza per pullback (riga «fondo» di §b.8); G-NOISE-L sulla pila secondo L17 = A (punto 53: E5 calcola la statistica di C-04 sui residui sbiancati sotto la `C` fornita da H7c, con la distribuzione nulla della forma sbiancata di C-04; `not_evaluable` con motivo solo dove lo sbiancamento non è definito, `C` non definita positiva o non fornita; mai un esito come se i residui fossero indipendenti; punto 31), con esito tipizzato e riferimento del modello; ingresso `marginal` senza riferimento, o pila con `median`/`winsorized` senza righe (L1) → `var.marginal_input`, 0 calcoli. Funzioni pure, nessun job.
Test: T-M3H-STC-01, T-M3H-SBG-01, T-M3H-SNL-01.
Rischio: costo del pullback per stampo (§12).

### H7d. Fit, metriche, G-PSF e lista della pila — ~350 righe

Dopo H7c e il codice di M3.e (E6, E7a, E7b, E8, EQ, E9). ID: C-04 campi 1, 6, 7, 8, 10; G-PSF; C-15 campo 2; L16, L19.
Fa: detection di E6 sulla pila con la varianza del filtrato di H7c; fit di E7a con la covarianza dello stampo di H7c secondo L16 = B (deciso dal coordinatore, punto 65 d: parametri e covarianza dei parametri, sandwich e valore atteso del χ² calcolati dentro E7a); completezza e falsi positivi della detection sulla pila misurati come caratterizzazione (L19); metriche di E7b con l'esito di G-NOISE-L di H7c; G-PSF di E8 col fondo fissato di H7c; lista `astro.stars.v1` della pila (O5) nell'ordine deterministico di C-04, artefatto PSF ed esito di G-NOISE-L. Pila `rgb` secondo L20: detection e fit sul piano dichiarato nella ricetta (combinazione senza blocco → `var.channel_covariance_absent`, 0 calcoli), una lista; G-PSF di E8 sulle stelle della lista e fondo e G-NOISE-L di E5 per canale, con la covarianza del canale da H7c. Stop riusati da M3.e prima del calcolo o senza artefatto: saturazione non valutata sulla pila (argomento della funzione; H9s lo legge dal report di H8) → `stars.saturation_not_evaluated`; zero stelle → `stars.none_detected`. Riusa le funzioni di M3.e senza copiarle (punto 27).
Test: T-M3H-SFT-01, T-M3H-SPSF-01, T-M3H-SLST-01, T-M3H-SDET-01, T-M3H-SRGB-01.

### H8. Report e `measure` — ~350 righe

ID: F-STK-03 (report); C-07 campo 10; ADR-03.b §b.13; L13.
Fa: report con frame integrati e scartati con motivo, pesi e loro costanti, esposizione effettiva (L13), `Neff` per piano (mediana, minimo, massimo sui pixel validi), e per `median` e `winsorized` `order_equivalent_samples = 1/κ(m)` (nome proposto) con le stesse statistiche, grandezza separata da `Neff` (L1), coverage e pixel senza copertura, conteggi per bit e per frame (campioni invalidi, rifiutati, saturi), saturazione valutata della pila (vera solo se lo è per ogni frame integrato, dalla voce di C6 di M3.c nel report della `.b` di ogni light; elenco dei frame non valutati; punto 15), politica dei pixel con coverage in `(0, 1)` (politica dei bordi e grandezza conservata del resampling, regola di L6; richiesta R2 di M3.o, O4), avviso di `N` basso con il motivo dell'assenza di rejection (§8.8 riga 1086; §14.2 riga 2275), pixel con rejection inerte secondo L3, `outlier_identification` non dichiarata per `N = 3`, ipotesi non verificate (stimando stazionario, L10), diagnostiche dei livelli per frame (caratterizzazione), `variance_propagation`; somme per riga in ordine di colonna, poi per righe in ordine crescente (indipendenti dai blocchi). `measure` d'uscita con `merge_measure`.
Test: T-M3H-RPT-01, T-M3H-MSR-01 (parte capability).

### H9. Job `stack.combine` — ~400 righe

ID: F-STK-03 (determinismo), F-STK-01 (frame perso); BASE-confini §2-§3; ADR-06 (emendamento di H0).
Fa: voce nel registro dei tipi di job (BASE §3.1) con costruttore minimo; lettura degli ingressi dai nodi di resampling (I5) e, se L11 li ammette, da file dichiarato, attraverso il confine di lettura verificata; lettura dell'artefatto di scoring di M3.e (I4) tramite E4j di M3.e, che dichiara il formato `json` nel confine degli input (punti 14 e 26; dipendenza dichiarata, nessun lettore proprio); lettura della saturazione valutata dal report della `.b` di ogni light (C6 di M3.c, punto 15) per H8; fasce di righe con pool e cancel; piano di memoria ADR-06 con stop prima di ogni prenotazione; frame perso dopo la selezione (ingresso assente, cambiato, nodo di resampling o scoring non più valido, artefatto di registrazione assente perché M3.f non pubblica nulla con esito negativo (punto 26), frame interamente invalido) → stop tipizzato senza pila di `N − 1` frame (L4); bit-identità con qualunque `tile_rows` e numero di worker; artefatti per ruolo (O1, O2) e report.
Cucitura di test per il documento di scoring (punto 111 e; protocollo §8 (c), (d)): nei controlli (c) e (d) di T-M3H-BIAS-01 il test di H10 costruisce il documento `astro.stars.score.v1` dalle FWHM delle funzioni pure di C-04 (`fit_star`, `star_metrics`, mediana di §6.8) con lo scrittore JSON canonico di C-04 §7.1 e `contains_noise_term: false`; il job lo accetta come artefatto di scoring a monte dichiarato per file, con la stessa lettura verificata (I4) e lo stesso lettore E4j del percorso del prodotto, gli stessi controlli (`stack.weights_double_count`, `weight_not_computable`) e nessun ramo riservato ai test. È l'unica cucitura di test della pila; il test di §8.8 (parte (b)) usa il percorso completo, senza cucitura.
Test: T-M3H-JOB-01 (suite completa di BASE-confini §3.2 sulla voce nuova, T-M3BASE-01…22 senza 15 e 19, perché `stack.combine` non ha checkpoint (ADR-06 «Estensione M3.h»); T-M3BASE-23, OB-20 per tipo, `docs/test-matrix.md` riga 314), T-M3H-MEM-01 (minimo − 1 → stop, minimo → esecuzione), T-M3H-C07-03 (T-FBK-01 parte M3.h: contatore del `fault_injector` sul percorso di combinazione a zero dopo la perdita), T-M3H-DET-01.

### H9s. Job `stack.stars` — ~250 righe

Dopo H7d, H9 e il codice di G11 di M3.g (punto 52 a). ID: BASE-confini §2-§3; ADR-06 (emendamento di H0s); L15, L18.
Fa: voce nel registro dei tipi di job per le misure sulla pila (L18), ingresso dal nodo della pila e dagli artefatti a monte che le righe richiedono, risolti e riverificati dalla funzione di G11 di M3.g estesa alla pila (O7, punto 52 a: nodo della pila → artefatti con identità attesa, `read_verified_input`; assente o diverso → stop prima di ogni calcolo), che il job chiama come ogni altro consumatore; lettura dei parametri di detection e fit (per `rgb` il piano di detection, L20) e della saturazione valutata dal report della pila (H8); piano di memoria con stop prima di ogni prenotazione; contatori deterministici del pullback per stella (lunghezza delle righe attraversate) nel report, come caratterizzazione senza soglia (L15); bit-identità con worker e blocchi; artefatti di O5.
Test: T-M3H-SJOB-01 (suite completa di BASE-confini §3.2 sulla voce nuova, con T-M3BASE-15 e 19 solo se l'emendamento di ADR-06 in H0s dà a `stack.stars` un checkpoint; T-M3BASE-23), T-M3H-SMEM-01 (minimo − 1 → stop, minimo → esecuzione), T-M3H-SRES-01 (estensione alla pila della funzione di G11, O7).

### H10. Monte Carlo e metriche — ~400 righe, solo test

ID: C-07 campo 9 (SNR, bias, perdita di segnale, artefatti, riga 1467); C-07 campo 6 (rejection e pesi stimati, riga 1464); §8.8; ADR-17.b §b.12 (MC-lin).
Fa: T-M3C-VAR-08 parte MC (criteri (A), (B), (C) di ADR-17.b §b.12; modelli `V_0`: frame indipendenti, limite di Cauchy–Schwarz), T-M3H-C07-05 parte statistica (rejection su cosmici: potenza o controllo di coerenza), T-M3H-SNR-01 (SNR e bias contro il modello per ogni metodo; nuvole e rumore correlato come caratterizzazione C secondo L10), T-M3H-SIG-01 (perdita di segnale), T-M3H-ART-01 (artefatti), T-M3H-BIAS-01 (bias di valore e varianza con pesi stimati dai dati, L5 B, e con rejection, a pesi congelati, contro la varianza empirica). Criteri e classi in C-07 campo 9 (H0) e parametri nel protocollo di H1, prima della misura.
Compiti del protocollo (punto 111 e): (1) test di H-LOC in ogni realizzazione di T-M3H-BIAS-01 (b): copia del rumore di `R`, `stars.detect` del prodotto sui light controfattuali, statistica `H` contro il tetto `3·10⁻³` del margine; con `H⁺` oltre il tetto, versione nuova del protocollo (protocollo §9.4); (2) costo di T-M3H-BIAS-01 misurato con i seed di sviluppo nei preset del gate prima del commit di passaggio, `K` non riducibile: se il tempo rende impraticabile il run del gate si torna al coordinatore (protocollo §13); (3) cucitura del documento di scoring nei controlli (c) e (d), dichiarata in H9; (4) versione di C-04 scritta nel record e verificata in fase 1 (protocollo §9.10); (5) regola preregistrata per il limite di C-07 §14 applicata al record (protocollo §9.8).

### H11. Dato reale e riesecuzioni — ~200 righe, solo test

Dopo H9, H9s e S2c di M3.s (supporto comune dei test su `data/public`, fuso in fase 0: punto 63 d). ID: NFR-TEST-02; C-07 campo 9 (PUB-REG-01, classe R); C-04 sulla pila (H0s); punto 40.
Fa: primo controllo del test: la ricetta della `.b` dichiara `saturation_adu` = 65535 (punto 64) e il report della `.b` ha «saturazione valutata» = `true`; altrimenti il test si ferma (nessuna stima dai dati, punto 61 a). Catena calibrazione (bias della sera e flat, nessun dark nel record del dato; i 10 bias del mattino sono di un altro programma con lettura diversa e non si mescolano, punto 13), registrazione, resampling, pila con `mean` + `sigma_clip` (punto 77, L1: la pila deve esporre le righe) e `stack.stars` su PUB-REG-01, scritta come helper di test riusabile (O8): ripetibilità bit a bit, `Neff`, coverage, conteggi e report coerenti, nessuna verità sui valori; sulla pila lista, PSF con stato G-PSF ed esito di G-NOISE-L misurati e registrati nel record con le loro statistiche. È il dato reale profondo di T-POST-10 e del Gate M3 (punto 40): un esito G-PSF non `valid` o G-NOISE-L non `consistent` si registra con lo stop tipizzato e si comunica al coordinatore; non si allenta nessuna soglia e nessun prerequisito. Quel FAIL tiene aperti il gate di M3.o e il Gate M3 (lettura di `plans/M3r.md` e `plans/M3s.md`, «Dato reale profondo»); lo stesso vale per T-M3L-PUB-01, T-M3N-RED-PUB-01 e T-M3N-SEP-PUB-01: uno stop tipizzato o un'astensione sulla pila reale non li fa passare e tiene aperto il gate della loro slice (punto 62 d); per il gate di M3.h conta che la catena giri, sia ripetibile e che la misura sia registrata. Riesecuzione di T-M2F-02 (nessuna syscall di rete sul percorso).
Test: T-M3H-PUB-01.
PUB-REG-01 è acquisito (punto 13): copia locale, nessun riscaricamento; i test leggono i FITS decompressi in `data/public/eso-092.D-0449A/fits/` col supporto comune di S2c di M3.s (punto 63 d) e ne verificano lo SHA-256 dal record, senza decompressione (punto 24).

### H12. Gate e mappa di tracciabilità

Run completi del gate (§10), verifica di `tests/trace/M3h.tsv` (scheletro di H0, token aggiunti dalle unità; tabella ID → test di §8) con i due comandi espliciti del punto 32 (§10 punto 7), entrambi con uscita 0 e «0 non coperti»; `tools/check.sh --step trace` usa solo il junit dei test `fast` ed è informativo, non vale come verifica del gate; `docs/evidence/M3-h.md`. Passi meccanici a Haiku; verifica del coordinatore.

## 7. Contratto scientifico (cosa le unità rendono verificabile)

Il testo normativo sarà C-07 (H0); qui i vincoli già fissati dal piano attivo e dai contratti esistenti.

| Aspetto | Regola |
|---|---|
| Modello | Frame allineati sulla stessa griglia, stesso stimando, stesse unità: `y_i(p) = S(p) + e_i(p)` (§10.8 campi 1-3). Nessuna normalizzazione fra frame in P0 (L10): l'uguaglianza di fondo e trasparenza è un'ipotesi dichiarata non verificata |
| Valore | `Ŝ = Σ w y / Σ w` con pesi fissati prima della combinazione (ADR-09.b riga h); mediana e `sigma_clip` secondo L1, L2 |
| Varianza | `w^T C_y w / (Σ w)²` per pesi fissati; `1/Σ w` solo con indipendenza e `w_i = 1/v_i` esatti (§8.8, riga 1072-1080; §10.8 campo 6); pullback con master comuni (ADR-17.b §b.6); pesi stimati dai dati e rejection a pesi congelati, `variance.fixed_weight_approximation`; mediana e winsorized: piano `κ` di L1 senza righe; per gli altri metodi piano = pullback delle righe esposte |
| `N` basso | `N = 1, 2`: nessuna rejection statistica, percorso scelto a priori, avviso sul numero di campioni (§8.8 riga 1086); `N = 3`: mediana robusta senza identificazione dell'outlier dichiarata (§10.8 campo 4) |
| Perdita dopo la selezione | Nessun cambio di metodo (F-STK-01): frame perso → stop (L4); campioni persi in un pixel → regola di L3, mai un metodo diverso |
| Coverage e conteggio | Coverage geometrica (ADR-03.b §b.5), conteggio e `Neff` grandezze distinte (§7.3 riga 702); pixel senza copertura invalido, mai zero (§8.8 riga 1094) |
| Pesi | Qualità e rumore senza doppio conteggio (§8.8 riga 1084): un fattore di qualità che contiene il rumore non si moltiplica per l'inverso della varianza (L5) |
| Riproducibilità | Ordine canonico dei frame, ordine totale per pixel, accumulo f64, un solo arrotondamento; bit-identità con `tile_rows`, worker e blocchi; nessun seed (nessun componente stocastico) |
| Errore | Stop tipizzati con valori nel contesto; nessun nodo, nessun artefatto, nessun percorso alternativo (NC-21, BASE §2.6) |

## 8. Test e misure

Test già in `docs/test-matrix.md` assegnati a M3.h (`grep -n "M3.h" docs/test-matrix.md`): T-M3C-VAR-08 (riga 232) → H7a (oracle) e H10 (MC); T-M3C-VAR-11 (riga 235, parte M3.h) → H7a (ammissione, ingresso da file secondo L11) e H7b (blocco fra canali). Nessun'altra riga della matrice cita M3.h; T-STK-03 non è in matrice e va aggiunto.

**Da aggiungere alla matrice** (etichette di lavoro; criteri e classi fissati in C-07 campo 9 in H0, prima della misura):

| ID | Verifica | Classe (ADR-09.b §b.3) | Unità |
|---|---|---|---|
| T-STK-03 | Invarianza al riscalamento comune dei pesi (pila e varianza); `Neff = (Σ w)²/Σ w²` per pixel e canale contro l'oracle (per `median` e `winsorized`, a pesi uniformi, oracle = conteggio dei campioni validi del pixel di H2a); copertura | E, B | H5, H6 |
| T-M3H-LAM-01 | `λ_T` contro l'oracle indipendente, proprietà (`λ(·, 0) = 0`, disparità, `λ(·, 1) = κ_T`, `m = 1, 2`), semidefinitezza del blocco, stop `stack.lambda_accuracy` e `stack.lambda_domain` (L21 = D, C-07 §6.6.1) | P, B | H4c |
| T-M3H-C07-01 | Valori di ogni metodo (compresi `median` e `winsorized`, L1 = B) contro l'oracle razionale, con numero di campioni variabile per pixel, pareggi `−0`/`+0`; `κ(1) = 1` e `κ(m)` di `robust_kappa` per pixel | E | H4b |
| T-M3H-C07-02 | `N = 1, 2, 3`: proposta a priori, domini, stop della rejection fuori dominio, avvisi, nessuna identificazione dichiarata con `N = 3`; confine `N = 1024` ammesso e `N = 1025` fuori dominio per `median` e `winsorized` | B | H3, H4b, H8 |
| T-M3H-C07-03 | Frame perso dopo la selezione → stop, nessuna pila di `N − 1` frame (T-FBK-01 parte M3.h) | B | H9 |
| T-M3H-C07-04 | Campioni persi in un pixel: regola di L3, nessun cambio di metodo; pixel con rejection inerte marcati per pixel secondo L3 | B | H4b |
| T-M3H-C07-05 | Rejection su cosmici: appartenenza esatta su outlier separabili; potenza o controllo di coerenza | E, S | H4b, H10 |
| T-M3H-COV-01 | Coverage secondo L6, conteggio per pixel, pixel senza copertura invalido, nessun bordo nero nei validi; `saturated_sample_count` per piano (punto 100 d) | B, E | H5 |
| T-M3H-BPM-01 | Pixel marcato dalla bad pixel map in un frame: escluso dalla pila in quel pixel, conteggio −1; marcato in tutti → pixel invalido secondo L8 (verifica di F-CAL-04 «la maschera si propaga a stacking») | B | H5 |
| T-M3H-WGT-01 | Pesi: costanti contro l'oracle, doppio conteggio → stop, pesi non validi → stop | E, B | H6 |
| T-M3H-EST-01 | Precondizioni dello stimando: dimensioni, layout, unità, esposizione, fase e linearità (H3); WCS e grandezza conservata (H3g): stop solo sulla difformità, ingressi tutti `absent` o tutti `invalid` ammessi con lo stato comune → stop prima di ogni lettura; `surface_brightness` con `\|det J_i\|` oltre `scale_rel_tol` → `stack.mismatch.scale` (punto 100 f) | B | H3, H3g |
| T-M3H-DSC-01 | Ricetta, nodo, chiave e versione dell'algoritmo per ogni metodo | B | H3 |
| T-M3H-MSR-01 | `measure` d'uscita, `variance_scope`, blocco fra canali, `variance.fixed_weight_approximation`, `variance_absent` (richiede C4v di M3.c e D5 di M3.d; il codice `variance.fixed_weight_approximation` esiste già); righe assenti per `median` e `winsorized` e stop del consumatore per riferimento (L1) | B | H7a, H7b, H8 |
| T-M3H-RPT-01 | Report completo, campo per campo, contro l'oracle, compresi saturazione valutata della pila (vera e falsa, con l'elenco dei frame) e politica dei pixel con coverage in `(0, 1)`; indipendente dai blocchi | B, E | H8 |
| T-M3H-DET-01 | Bit-identità di pila, piani, artefatti e report con `tile_rows` ∈ {1, 7, 64} e worker ∈ {1, 4}, e dopo riapertura del progetto | B | H9 |
| T-M3H-MEM-01 | Piano di memoria: minimo − 1 → stop prima di ogni prenotazione; minimo → esecuzione | B | H9 |
| T-M3H-JOB-01 | Suite completa di BASE-confini §3.2 (oggi T-M3BASE-01…22; 15 e 19 se il job ha checkpoint secondo ADR-06) e T-M3BASE-23 sulla voce `stack.combine` | B | H9 |
| T-M3H-SNR-01 | SNR e bias per metodo contro il modello; nuvole e rumore correlato come caratterizzazione | S, C | H10 |
| T-M3H-SIG-01 | Perdita di segnale: flusso di sorgenti note dopo la pila, per metodo, con e senza rejection, contro la verità della fixture | S | H10 |
| T-M3H-ART-01 | Artefatti: nessuna struttura spuria alle transizioni di coverage e di conteggio, residui di cosmici rifiutati, bordi | B, S | H10 |
| T-M3H-BIAS-01 | Bias di valore e di varianza con pesi stimati dai dati (L5 B) e con rejection, a pesi congelati, contro la varianza empirica Monte Carlo (C-07 campo 6); piano `κ` di `median` e `winsorized` contro la varianza empirica per pixel, con frame di varianza diversa e master comuni registrati (L1); caso «master registrati con dithering» (punto 100 c) | S, C | H10 |
| T-M3H-PUB-01 | PUB-REG-01 (FITS decompressi con SHA-256 verificato, punto 24): ripetibilità, `Neff`, coverage, report; sulla pila lista, PSF, stato G-PSF ed esito G-NOISE-L misurati e registrati (dato reale profondo del Gate M3, punto 40) | R | H11 |
| T-M3H-STC-01 | Covarianza locale dello stampo e del filtrato per pullback (righe della pila, del resampling, master comuni) contro l'oracle esatto di H2b/H2c; funzione esportata di O6 con l'interfaccia del fornitore di G7 (punto 52 c): forma densa e forma per coppie uguali entrata per entrata, insieme `D` dichiarato uguale a quello dell'oracle (separazioni dei master comprese) e simmetrico, coppie fra canali per `rgb` contro l'oracle, pila senza righe o ingresso senza riferimento → `var.marginal_input`, 0 calcoli | E, B | H7c |
| T-M3H-SBG-01 | Fondo sulla pila: valore uguale alla funzione di E5, incertezza per pullback contro l'oracle; `marginal` senza riferimento, o pila con `median`/`winsorized` (L1) → `var.marginal_input`, 0 calcoli | E, B | H7c |
| T-M3H-SNL-01 | G-NOISE-L sulla pila: `consistent` col piano corretto, `inconsistent` col piano sbagliato del fattore preregistrato, tasso di falso allarme con il fondo stimato dai dati dalla funzione di E5 (non il fondo vero) e potenza contro la distribuzione della forma sbiancata sotto `C` (L17 = A, punto 53); `not_evaluable` con motivo con `C` non definita positiva, non fornita o senza riferimento | S, B | H7c |
| T-M3H-SFT-01 | Fit sulla pila: covarianza empirica Monte Carlo dei parametri contro la covarianza dichiarata dal fit (L16) e contro il bound di Cramér–Rao `(Jᵀ C⁻¹ J)⁻¹` con `C` nota e fissata; controllo E: sandwich dichiarato ai parametri veri uguale all'oracle esatto di H2c; χ² riportato col suo valore atteso sotto `C`, mai contro `n − p`; il fit che ignora le correlazioni sottostima l'incertezza (discriminazione) | E, S | H7d |
| T-M3H-SPSF-01 | G-PSF sulla pila: PSF normalizzata, supporto, errore e fondo fissato contro la verità della fixture; esito `invalid` con motivo sotto il minimo di stelle | E, S, B | H7d |
| T-M3H-SLST-01 | Lista `astro.stars.v1` della pila: schema, ordine deterministico, coordinate in base 0, flag e motivi, covarianza del centroide, bit-identità | B | H7d |
| T-M3H-SDET-01 | Detection sulla pila: completezza per SNR e falsi positivi per unità di area, Monte Carlo sulla fixture H2c, stime con incertezza nel record, nessuna soglia (limite dichiarato in H0s, L19) | C | H7d |
| T-M3H-SJOB-01 | Suite completa di BASE-confini §3.2 (15 e 19 se `stack.stars` ha checkpoint secondo l'emendamento di ADR-06 di H0s) e T-M3BASE-23 sulla voce `stack.stars` | B | H9s |
| T-M3H-SMEM-01 | Piano di memoria di `stack.stars`: minimo − 1 → stop; minimo → esecuzione | B | H9s |
| T-M3H-SRGB-01 | Pila `rgb` in `stack.stars` (L20): una lista dal piano di detection dichiarato; un artefatto PSF per canale nel formato di M3.e, ciascuno con il proprio stato G-PSF, ed esito G-NOISE-L per canale contro la verità della fixture H2c; combinazione di canali senza blocco → `var.channel_covariance_absent`, 0 calcoli; piano di detection assente nella ricetta → stop di parametro; zero stelle → `stars.none_detected` senza artefatto; saturazione non valutata → `stars.saturation_not_evaluated` prima del calcolo | B, E | H7d |
| T-M3H-SRES-01 | Estensione alla pila della funzione di risoluzione di G11 (O7, punto 52 a): insieme e identità attese contro la fixture, uguali a quelle usate dal job `stack.stars`; artefatto assente o cambiato → stop prima di ogni calcolo (contatore del `fault_injector` a zero) | B | H9s |

**Tabella ID → test → unità** (base della mappa `tests/trace/M3h.tsv`: scheletro in H0, token aggiunti da ogni unità, verifica in H12). `tools/trace.py` richiede un test per ogni ID non aggregato dell'universo M3 (`AGGREGATE_CLASSES = {Milestone, Delivery}`, riga 18; `evaluate`, «nessun test» e «prerequisito non coperto»): C-07 è di classe `C`, quindi senza riga `trace.py check --stage M3.h` riporta «prerequisito C-07 non coperto».

| ID | Test | Unità |
|---|---|---|
| F-STK-01 | T-M3H-LAM-01, T-M3H-C07-01, 02, 03, 04, 05, T-M3H-DSC-01, T-M3H-EST-01, T-M3C-VAR-08, T-M3C-VAR-11, T-M3H-SNR-01, T-M3H-SIG-01, T-M3H-ART-01, T-M3H-PUB-01 | H3, H3g, H4b, H7a, H7b, H9, H10, H11 |
| F-STK-02 | T-M3H-COV-01, T-M3H-BPM-01, T-STK-03 | H5 |
| F-STK-03 | T-STK-03, T-M3H-WGT-01, T-M3H-RPT-01, T-M3H-MSR-01, T-M3H-DET-01, T-M3H-MEM-01, T-M3H-JOB-01, T-M3H-BIAS-01 | H6, H8, H9, H10 |
| C-07 | T-M3H-LAM-01, T-M3H-C07-01…05, T-M3H-DSC-01, T-M3H-EST-01, T-M3H-COV-01, T-M3H-WGT-01, T-M3H-RPT-01, T-M3H-SNR-01, T-M3H-SIG-01, T-M3H-ART-01, T-M3H-BIAS-01, T-M3H-DET-01, T-M3H-MEM-01, T-STK-03, T-M3H-MSR-01, T-M3H-BPM-01, T-M3H-JOB-01, T-M3H-PUB-01 (i test di C-07 §12; ogni campo da 2 a 11 ha almeno un test) | H3…H11 |
| ADR-03.b | righe di `M3b.tsv` più T-M3H-EST-01 (riga `stack` di §b.14), T-M3H-COV-01 (§b.5, §b.6, regola della maschera di L8) | H3, H5 |
| ADR-17.b | righe delle mappe di M3.c…M3.g più T-M3C-VAR-08, T-M3C-VAR-11, T-M3H-MSR-01, T-M3H-LAM-01 (§b.6, §b.8, gli emendamenti di L1 e di L21) | H4c, H7a, H7b, H10 |
| ADR-09.b, D-09.b | test statistici eseguiti dalla slice (deciso dal coordinatore, punto 9): T-M3C-VAR-08 (parte MC), T-M3H-C07-05, T-M3H-SNR-01, T-M3H-SIG-01, T-M3H-BIAS-01, T-M3H-SNL-01, T-M3H-SFT-01, T-M3H-SDET-01. In `tests/trace/M3b.tsv` le due righe sono vuote (righe 7 e 10) | H4b, H7c, H7d, H10 |
| ADR-06 | T-M3H-MEM-01 (emendamento di H0), T-M3H-SMEM-01 (emendamento di H0s). ADR-06 non è nella chiusura di M3.h (calcolata con `prereq_map` e `closure` di `tools/trace.py`): riga aggiunta per l'emendamento, non richiesta dalla verifica | H9, H9s |
| F-CAL-04 | test di M3.c più T-M3H-BPM-01 (propagazione allo stack, rinvio di M3.c) | H5 |
| F-CAL-06.b | test di M3.c più T-M3H-WGT-01 e T-STK-03 (voce «pesi» di F-CAL-06, rinvio di M3.c) | H6 |
| C-04 (righe di M3.e più) | T-M3H-STC-01, T-M3H-SBG-01, T-M3H-SNL-01, T-M3H-SFT-01, T-M3H-SPSF-01, T-M3H-SLST-01, T-M3H-SDET-01, T-M3H-SRGB-01, T-M3H-SJOB-01, T-M3H-SRES-01, T-M3H-PUB-01 (sezione `marginal` di H0s; C-04 è nella chiusura di M3.h, una riga per ID) | H7c, H7d, H9s, H11 |
| G-PSF, G-NOISE-L | test di M3.e più T-M3H-SPSF-01, T-M3H-SNL-01, T-M3H-SRGB-01 e T-M3H-PUB-01 (pila reale, punto 40). Non sono nella chiusura di M3.h (stadio M3.e): righe aggiunte per il punto 23, non richieste dalla verifica | H7c, H7d, H11 |
| M3.h | aggregato | H12 |
| altri ID a stadio M3 della chiusura (§2) | righe riprese da `tests/trace/M3a.tsv`, `M3b.tsv` e dalle mappe di M3.c…M3.g con gli stessi token | H0 (scheletro), H12 |

- **Fixture**: `FIX-SYN-STK-01` (H2a), oracle di §b.6 (H2b), `FIX-SYN-STARS-01` di M3.e estesa alla pila con l'oracle di Cramér–Rao (H2c), `FIX-SYN-CAL-08` di M3.b e M3.c per i master comuni, fixture di M3.g per le righe. Verità analitica scritta nel test, non col codice del prodotto; gli oracle densi (Cramér–Rao, sandwich, `C_r`) sono risolutori diretti scritti nel test (Gauss con pivoting parziale in `long double` o razionali), indipendenti dal QR del prodotto, senza librerie esterne (punto 28).
- **Tolleranze**: zero dove l'oracle verifica esatta ogni operazione (casi dyadic); altrove regola I (ADR-17.b §b.10) più mezzo ulp del `sample_type`; MC-lin di ADR-17.b §b.12 per la varianza; `α = 10⁻³` per test con Bonferroni; K, P e seed nel protocollo di H1.
- **Dati reali**: PUB-REG-01, acquisito (mono, 15 light da 150 s in 3 puntamenti da 5, WCS TAN, binning 2×2, 1030×1030; 11 bias della sera, flat R#642, nessun dark; i 10 bias del mattino sono di un altro programma); FITS decompressi verificati per SHA-256 (punto 24). La pila prodotta in H11, con lista, PSF, G-PSF e G-NOISE-L, è il dato reale profondo di T-POST-10 e del Gate M3 (punto 40). Il g e l'i di PUB-LFC-01 non sono lo stesso stimando e non servono (`plans/M3.md`, riga della slice h nella tabella dei test). Limite: un solo filtro, nessun CFA, nessuna verità sui valori.

## 9. Lacune dei contratti

Decise dal coordinatore: L1-L15, L18, L19 al punto 77, L16, L17, L20 prima (punti 65 d, 53, 51 b); esiti e precisazioni in fondo a ogni lacuna di `docs/decisions/M3h-lacune.md`, scelte di H0 in «Scelte di H0». **L21** (blocco fra canali di una pila `median` o `winsorized` da ingressi `rgb` `marginal`) decisa = D al punto 100 (a): `λ_T` esatto a `m` finito, unità H4c. L'elenco qui sotto resta come indice delle domande.

- **L1** — varianza, righe esposte, `Neff` e pesi dei metodi robusti a ordine (mediana, winsorized): ADR-17.b §b.6 copre solo pesi fissati. Prima di H0.
- **L2** — rejection insieme ai pesi e a frame di rumore diverso. Prima di H0.
- **L3** — campioni persi in un pixel (bordi, invalidi, bpm) e divieto di cambio di metodo: minimo per pixel e marcatura dei pixel con rejection inerte. Prima di H0.
- **L4** — definizione operativa di «frame perso dopo la selezione» e codice di stop (C-07 campo 10). Prima di H0.
- **L5** — forma del peso per frame (qualità e rumore), chi lo calcola, pesi dichiarati, segnalazione dei pesi stimati dai dati. Prima di H0.
- **L6** — coverage della pila: regola di combinazione delle coverage dei frame. Prima di H0.
- **L7** — rappresentazione del conteggio e di `Neff`: campo nuovo di `image` o artefatti per ruolo. Prima di H0.
- **L8** — maschera d'uscita: la regola d'unione di ADR-03.a (riga 49, T-M2E-14) è incompatibile con la pila. Prima di H0.
- **L9** — riga `stack` della tabella delle operazioni e fase dell'uscita (`prestacked` o valore nuovo; emendamento di ADR-03.b). Prima di H0.
- **L10** — stimando senza normalizzazione fra frame (F-STK-05 è P1): precondizioni, ipotesi, diagnostica, nuvole. Prima di H0.
- **L11** — ingressi ammessi: solo uscite del resampling, o anche immagini lette da file con l'ammissione di ADR-17.b §b.8 (C-07 campo 2; T-M3C-VAR-11). Prima di H0.
- **L12** — T-STK-03: stadio M3.s nel registro, gate di M3.h nel piano. Prima di H12.
- **L13** — esposizione effettiva: definizione (C-07 campo 10, report). Prima di H0.
- **L14** — riuso dei kernel del master: estrazione da `master.cpp` o copia. Prima di H4a.
- **L16** — stimatore del fit su `marginal`. **Decisa dal coordinatore** (punto 65 d): B, minimi quadrati pesati con covarianza a sandwich e χ² atteso; E7a di M3.e la implementa già così.
- **L17** — statistica di G-NOISE-L con pixel correlati. **Decisa dal coordinatore** (punto 53): A, residui sbiancati sotto `C` in E5.
- **L18** — casa delle misure sulla pila: nodo `stack.stars` proprio o ruoli del nodo della pila. Prima di H0s.
- **L19** — completezza e falsi positivi della detection sulla pila: riferimento valido per un campo correlato, caratterizzazione di classe C o fuori. Prima di H0s.
- **L20** — pila `rgb` in `stack.stars`: piano di detection, lista, PSF, G-PSF e G-NOISE-L per canale (richieste R1 di M3.q, D3 di M3.n, R1 di M3.o). **Decisa dal coordinatore** (punto 51 b): A.
- **L15** — misura del costo delle covarianze per riferimento: ADR-17.b §b.4 la assegna a M3.h, `plans/M3.md` mette B1 in M3.s. Prima di H9.
- **L21** — blocco fra canali delle pile `median` e `winsorized` su ingressi `rgb` `marginal` (nata in H0). **Decisa** = D (punto 100 a), unità H4c.

## 10. Gate M3.h

Criterio di uscita (`plans/M3.md` riga 82; §21.5 riga 2690; C-07 campo 9 da H0): **T-STK-03; casi `N = 1, 2, 3`; frame perso dopo la selezione → stop, nessun cambio di metodo; SNR, bias, coverage**. Verificabile così:

1. Un solo run completo, sullo stesso commit, di `ctest --preset dev-full` (sanitizer, slow compresi) e di `release`, ogni test del preset passato. Rilancio del singolo test = diagnosi, non PASS.
2. Test del gate: T-STK-03; T-M3H-C07-02 (casi `N = 1, 2, 3`); T-M3H-C07-03 e T-M3H-C07-04 (perdita dopo la selezione, nessun cambio di metodo); T-M3H-SNR-01 (SNR e bias); T-M3H-COV-01 (coverage).
3. Tutti gli altri test di §8 (compresi T-M3H-SIG-01, T-M3H-ART-01 e T-M3H-BIAS-01, metriche di C-07 campo 9, e le misure di C-04 sulla pila T-M3H-STC-01, SBG-01, SNL-01, SFT-01, SPSF-01, SLST-01, SJOB-01, SMEM-01, SRGB-01, SRES-01, e la caratterizzazione SDET-01, da cui dipendono M3.j, M3.k, M3.l, M3.m, M3.n, M3.o, M3.q) passati o, per le caratterizzazioni, registrati con le stime nel record senza soglia inventata; T-M3C-VAR-08 e la parte M3.h di T-M3C-VAR-11 verdi.
4. Riesecuzioni: test dei master (`test_master*`, T-M2R2-*, T-M3B-*) bit-identici dopo l'estrazione dei kernel (H4a); T-M2R1-05 e T-M3A-TYP-18 dopo la riga `stack`; T-M2F-02.
5. T-FBK-01 parte M3.h (T-M3H-C07-03, T-M3H-WGT-01, T-M3H-EST-01): ogni guasto si inietta sul percorso del prodotto e nessun percorso alternativo parte.
6. Dato reale PUB-REG-01 usato (T-M3H-PUB-01), copia locale acquisita, FITS decompressi verificati per SHA-256 (punto 24); pila e misure di `stack.stars` registrate (lista, PSF, stato G-PSF, esito G-NOISE-L), dato reale profondo del Gate M3 (punto 40; esito non `valid` o non `consistent` registrato con lo stop e comunicato, come in H11).
7. Tracciabilità con i due comandi espliciti (punto 32), entrambi con uscita 0 e «0 non coperti»:
   `python3 -S tools/trace.py check --stage M3.h --map tests/trace/M3h.tsv --build-dir build/dev --ctest-junit tmp/dev-full-junit.xml`
   `python3 -S tools/trace.py check --stage M3.h --map tests/trace/M3h.tsv --build-dir build/release --ctest-junit tmp/release-junit.xml`
   `tools/check.sh --step trace` (solo junit `fast`) è informativo e non sostituisce questi due comandi. Protocollo `M3h-protocollo.md` committato prima del primo record di misura (T-M3-ADR09-01).
8. Review PASS per ogni unità (tetto 2 giri); build pulita dev e release.

Ogni dichiarazione di chiusura cita comando, commit, passati/totali, elenco dei non passati.

## 11. Evidenza

`docs/evidence/M3h-H<n>.md` per unità e `docs/evidence/M3-h.md` per il gate: comando, commit, hash dei dati (SHA-256 della copia locale di PUB-REG-01 dal suo record), versioni, ambiente (CPU, RAM, compilatore, preset, worker, percorso SIMD), esito, limiti. `K`, `P` e seed dal protocollo preregistrato. Blocchi evidenza rigenerati con `tools/evidence.py`.

## 12. Rollback e rischi

- Rollback: ogni unità è un commit coerente. La pila è un operatore nuovo: toglierla non cambia gli artefatti esistenti. L'estrazione dei kernel (H4a) si annulla con un solo commit; i master restano bit-identici per costruzione e per test.
- **Confini condivisi toccati** (dichiarati, da rivedere con `codegraph impact` prima del codice):
  - `master.cpp` (H4a): oggi i kernel calcolano valore e piano nella stessa passata (`pixel_value {m, v, ok}`, `master.cpp:1241-1300`), quindi l'estrazione del valore in `combine_kernels` ristruttura i kernel del master (il piano resta nel master e legge il valore estratto); chiamanti interni `method_band`, `combine_rows`; test da rieseguire `test_master`, `test_master_stats`, `test_master_b3`…`test_master_b17`, `test_master_kappa`, `test_simd`, `test_calibration_real`; nessuna chiave di nodo cambia (`master_algorithm_version` invariata). Se un bit cambia, il difetto è dell'estrazione e si corregge lì.
  - `operations.cpp` (H3): riga `stack` nella tabella delle operazioni; 14 simboli toccati da `require_operation_allowed`; le righe esistenti invariate.
  - ADR-03.a riga 49 (H0, L8): la regola d'unione resta per gli operatori per pixel; la pila ha una regola propria. Solo testo; `operator_output_invariants_hold` non verifica l'unione e non cambia. Se L7 sceglie un campo nuovo di `image`, cambiano `validate_image`, `equivalent_content`, lettore e scrittore FITS e `max_file_bytes` (T-M2A-05 sul nuovo confine e T-M3A-TYP-07, 12 rieseguiti; T-M3A-TYP-11 si esegue solo in M3.g, punti 2 e 30): è il motivo per cui L7 raccomanda gli artefatti per ruolo.
  - Registro dei tipi di job (H9): voce nuova, suite di conformità; nessun tipo esistente cambia.
- **Interfacce di M3.c, M3.d e M3.g non ancora scritte** (I2, I3, I8; `variance_scope` di C4v, `channel_covariance` di D5, tipo «riga» di M3.d): se M3.c non espone C9 e C6 (I2) o M3.g non espone le righe, H7a non può calcolare il termine dei master; si dichiara il blocco, non si ripiega su frame indipendenti (vietato da ADR-17.b §b.6, «il termine dei master è parte della varianza di ogni pila che dichiara una varianza»).
- **Costo del pullback per stella** (H7c, H7d): con L16 = B il sandwich chiede solo il pullback delle `p` righe di `JᵀW`, `O(p·n·K·ℓ)` (con `p = 5`: circa 2,7·10⁵); con L17 A la covarianza dei residui della finestra del fondo di `n_f` pixel aggiunge `O(n_f²·K·ℓ)` e uno sbiancamento `O(n_f³)` a blocchi; con migliaia di stelle è il passo più caro della slice. Contatori in H9s (L15), nessuna soglia inventata; un costo inaccettabile riapre ADR-17.b §b.4, non toglie le correlazioni in silenzio (un fit che le ignora è vietato, non un ripiego); un budget insufficiente è uno stop.
- **Costo del pullback** (ADR-17.b §b.4: `O(K·ℓ)` per pixel, stima non misurata): un costo inaccettabile riapre ADR-17.b, non cambia il modello in silenzio; un budget insufficiente è uno stop.
- **Mediana e winsorized senza modello di varianza a pesi fissati** (L1): se il coordinatore li esclude, il metodo robusto P0 è `mean` + `sigma_clip`, inerte fino a `n = 10` con `κ = 3` (Samuelson, C-02.b); i cosmici con `N` piccolo restano nella pila, dichiarati come limite. Ammessi con L1 = B (punto 77): la pila con mediana o winsorized non serve ai consumatori per riferimento (stop dichiarato; conseguenza per l'utente scritta in L1).
- **Stimando non stazionario** (L10): fondo e trasparenza che cambiano fra frame danno bias senza normalizzazione; misurato come caratterizzazione, non corretto (F-STK-05 è P1).
- **Test statistici lunghi** (H10): esecuzione seriale; mai alzare il timeout.
- Una funzione P0 mancante blocca la milestone: nessun metodo, nessuna parte del report e nessun piano si declassa a P1.

## 13. Divergenze registro e riepiloghi

Il registro (appendice D) vince.

- **T-STK-03**: stadio M3.s nel registro (riga 3550); `plans/M3.md` riga 82 lo mette nel gate di M3.h e F-STK-03 (stadio M3.h) è `verified_by` T-STK-03. Proposta in L12: si esegue in M3.h e la riga di M3.s lo richiama.
- **F-STK-02 e F-STK-03**: la tabella §11.6 (righe 1867-1868) dice milestone «M3»; l'appendice D li mette a M3.h (righe 3205-3206). Seguito il registro.
- **Benchmark del costo delle covarianze**: ADR-17.b §b.4 (riga 243) e D-17.b dicono «benchmark di M3.h»; NFR-TEST-03 ha stadio M3.s e `plans/M3.md` («Benchmark») mette il carico B1 in M3.s. Proposta in L15.
- **«Metodi e proposta a priori secondo N come C-02.b»** (ADR-09.b riga h): la proposta di C-02.b mette la mediana per `n = 3…1024` e C-07 campo 4 elenca anche winsorized, ma ADR-17.b §b.6 non dà la varianza di nessuno dei due. Conflitto aperto in L1.
- **«Al massimo due slice attive insieme»** (`plans/M3.md`, «Ordine proposto»): sostituito dalla regola del carico di CLAUDE.md (deciso dal coordinatore, punto 10).
- **Propagazione della maschera di F-CAL-04**: F-CAL-04 ha stadio M3.c; la sua clausola «la maschera si propaga a stacking» si verifica qui (T-M3H-BPM-01), come la bozza di M3.c rinvia. La riga di F-CAL-04 in `tests/trace/M3h.tsv` aggiunge T-M3H-BPM-01 ai test di M3.c.
- **Pesi di F-CAL-06** («propaga ... pesi»): il piano di M3.c (`.claude/worktrees/m3c-c0c/plans/M3c.md`, §12, voce «Pesi») li rinvia allo stack. Si chiudono qui con T-M3H-WGT-01 e T-STK-03, che la riga di F-CAL-06.b in `tests/trace/M3h.tsv` aggiunge ai test di M3.c (F-CAL-06 aggregato non è nella chiusura di M3.h, F-CAL-06.b sì).

## 14. Rinvii

| Cosa | Verso | ID che lo verifica |
|---|---|---|
| Normalizzazione fra frame, pedestal, gradienti variabili | M6.f | F-STK-05 |
| Rejection avanzata e confronto dei metodi robusti | M6.f | F-STK-04 |
| Drizzle | M6.e | F-STK-06 |
| Stack per filtro, multi-sessione, combinazione di pile `prestacked` importate | M6.f | F-STK-07 |
| Mosaici | M9.a | F-STK-08 |
| Bersagli mobili | M9.e | F-STK-09 |
| Pila di CFA prima del debayer | nessuna (fuori P0) | nessun ID nel registro; un'aggiunta passa dal registro. Oggi impossibile: il resampling della CFA è vietato (bozza di M3.g, L10 A) |
| Costo misurato delle covarianze per riferimento (baseline) | M3.s | NFR-TEST-03 (carico B1), secondo L15 |
| Export FITS di pila, coverage, conteggio e `Neff` | M3.s | NFR-EXP-01.b, C-10.b |
| Resa del report nella GUI | M4 | F-UX (progettazione col proprietario) |

## 15. Chiusura

Stato del gate: aperto. Alternative scartate: in `docs/decisions/M3h-lacune.md` (opzioni di ogni lacuna) e in C-07 §4; nessuna lacuna aperta.

## 16. Prossimo comando

`python3 -S tools/trace.py ids --stage M3.h`; poi `git status --short --branch` e `codegraph sync`. Prossimi passi: review di H0 (`tools/review.sh M3h-H0-round1`), `python3 -S tools/m3h_conti.py`, H1 (protocollo) e H0s dopo E0b di M3.e. Primo test rosso, dopo H0: T-M3H-C07-02, ricetta `sigma_clip` con `N = 2` → `stack.method_domain` prima di ogni lettura di campioni.
