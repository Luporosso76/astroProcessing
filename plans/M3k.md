# ExecPlan M3.k: curve, bilanciamento, asinh cromatico (F-POST-02.a, F-POST-04.a, F-POST-06.a.1, G-NOISE-NL)

Stato: **PLANNED** (bozza per il coordinatore). Convenzione: `PLANS.md`. Piano madre: `plans/M3.md` (riga 83 della slice M3.k, «Base comune», «Questioni aperte», «Dati pubblici e blocchi»). Modello di formato: `plans/M3b.md`. Lacune: `docs/decisions/M3k-lacune.md` (L1…L19, tutte aperte; le parti chiuse dalle decisioni del coordinatore in `docs/decisions/M3-interfacce.md`, punti 1-46, sono indicate come «deciso dal coordinatore» col punto).

## 1. Ambito

Perimetro dal registro (`python3 -S tools/trace.py ids --stage M3.k`): F-POST-02.a, F-POST-04.a, F-POST-06.a.1, la consegna M3.k, G-NOISE-NL. È la prima slice del post-processing: il suo ingresso è lo stack lineare di M3.h, la sua uscita è il primo dato non lineare del prodotto. Testo normativo nel piano attivo `ASTRO_POSTPROCESSING_PLAN_v2.2.1.md`:

- F-POST-02.a (riga 1881, registro riga 3215): curve, livelli e istogram stretch con black point e white point; clipping segnalato; undo e redo ripristinano il dato (la vista è M4). `requires_all` F-PRJ-03 e C-09 (righe 3777-3778).
- F-POST-04.a (riga 1883, registro 3221): bilanciamento dei canali di base; percorso dati lineare e distinto dalla trasformazione ICC; trasformazione cromatica ammessa solo se dichiarata, «con riferimento e bande supportate» (ADR-10, riga 2571: «trasformazione ammessa, riferimento, risposta e bande»; bande in L18). `requires_all` F-POST-02.a, `decided_by` ADR-10 (righe 3786-3787).
- F-POST-06.a.1 (riga 1885, registro 3230): asinh cromatico `C' = g(I) C`, rapporti conservati nel dominio dichiarato. `requires_all` F-POST-04.a e C-09 (righe 3798-3799).
- G-NOISE-NL (registro riga 3564): «Rumore NL con metodo scelto prima dell'esecuzione»; `requires_all` F-POST-06.a.1 e G-NOISE-L (righe 4376-4377); consumatore F-POST-09.a.1 con P-NOISE-NL (riga 4405, M3.l). Matrice §11.11 (riga 1985): trasformazione nota → `Jf`; ignota → modello empirico e confidenza ridotta; «la trasformazione dichiarata precede la stima».
- Uscita §21.5 (riga 2693): «monotonicità, caso analitico `k = 0`, negativi, gamut, rapporti globali nel dominio dichiarato». Riga di `plans/M3.md`: «Monotonicità; `k = 0` identità; negativi, fuori range, gamut; rapporti conservati nel dominio pre-gamut».

Testo da cui si scrivono i contratti: §10.10 C-09 (righe 1487-1503, undici campi), §10.10.1 (righe 1505-1532: tabella degli stadi, riferimento, tre politiche dei negativi, limite `k → 0`, fixture), §8.14 (righe 1174-1188), §8.13 riga 1171, §7.13 (righe 845-864: capability prodotte e revocate, cambio di linearità e unità), §18.4 (riga 2515), ADR-10 (righe 2571, 2594), tabella del rischio riga 3020. Contratti esistenti che vincolano la slice: ADR-17.b §b.1 (righe), §b.4 (blocco fra canali), §b.7 (passo non lineare), §b.8 (ammissione), §b.12 (MC-lin, T-M3C-VAR-09 e 11), §b.13; ADR-03.b §b.3 (validità di `demosaic`, riga 301), §b.4, §b.5, §b.13 (capability), §b.14 (tabella delle operazioni); ADR-09.b §b.1, §b.3 (riga 65: bound in ulp delle funzioni di libreria), §b.4 riga C-09 (riga 132), §b.9 (riga 195: «oggi nessuna fonte è scelta»); ADR-07.a; BASE-confini §3; ADR-06.

Dentro:

- parte colore di ADR-10 (assente) e contratto C-09 (assente), prima di ogni codice, ciascuno con review; protocollo preregistrato delle soglie statistiche;
- bilanciamento per canale con fattori dichiarati e riferimento dichiarato;
- livelli (black point, white point) e curva monotona per canale, con politica esplicita del fuori intervallo e clipping segnalato;
- asinh cromatico con normalizzazione dichiarata (shift e scala), pesi della luminanza dichiarati, politica dei negativi, caso analitico `k = 0`, `k` piccolo e grande come casi separati;
- stadio di gamut esplicito dopo l'asinh, con politica dichiarata e registrata (L4);
- propagazione della varianza col Jacobiano (ADR-17.b §b.7), blocco fra canali, righe esposte a valle (ADR-17.b §b.1), ammissione degli ingressi `marginal` (§b.8);
- controllo G-NOISE-NL: classificazione del modello di rumore non lineare prima dell'esecuzione del consumatore, verifica del regime del primo ordine;
- report, `measure`, provenance dello stadio cotto; job registrati con suite di conformità e modello di memoria ADR-06.

Fuori:

- GUI di curve, bilanciamento e asinh (F-POST-02.b, F-POST-04.b, F-POST-06.a.2, M4.f); primitiva di display e STF (F-POST-01, M4.a);
- GHS e stretch evoluto (F-POST-06.b, M6.i); asinh per canale come operatore (§10.10.1 riga 1514: «percorso di visualizzazione dichiarato, non il P0 cromatico»; L1) e asinh con `k` diverso per canale (riga 1516: «non ammesso senza una motivazione e un test di tinta»): rinvii registrati in §14;
- applicazione con maschera, protezione stelle, maschere di luminanza (C-09 campo 7): le maschere sono M3.j (F-POST-08.a.1 `requires_all` F-POST-02.a, riga 3805);
- fattori di colore stimati da stelle e catalogo (F-POST-05.a.1, M3.q): qui il bilanciamento li riceve dichiarati;
- profilo ICC del TIFF e export fotografico cotto (C-10.b, NFR-EXP-01.b, M3.s); LUT e GPU per il display (C-09 campo 11, M7);
- modello empirico del rumore per trasformazione ignota (M3.l, L10); fondo (M3.i).

## 2. Prerequisiti e dipendenze reali

- **Gate M3.h DONE** (catena delle consegne a→…→h→k, `plans/M3.md` riga 71; `M3.k requires_all M3.h`, riga 4251). Oggi nessuna fra M3.c…M3.h ha codice: le interfacce assunte sono in §3. PUB-REG-01 è acquisito (deciso dal coordinatore, punto 13): della cascata dei dati pubblici di `plans/M3.md` resta solo il blocco del Gate M3.h. **Fusione del codice** (deciso dal coordinatore, punti 10 e 18): nessuna unità di codice di M3.k (K5…K14) si fonde prima del ff del Gate M3.h, anche se usa una sola unità già fusa di M3.c…M3.h; prima possono partire documenti, protocollo, fixture, test rossi e codice preparato nel proprio worktree (§6); i test rossi restano nel ramo della loro unità e si fondono solo col codice che li rende verdi (punto 34). La libreria di K2 (CORE-MATH, punto 42) non usa codice di M3.c…M3.h: si fonde con K0…K4b (§6).
- **D.6**: F-POST-02.a → F-PRJ-03 (M2.b, chiuso), C-09; F-POST-04.a → F-POST-02.a, ADR-10; F-POST-06.a.1 → F-POST-04.a, C-09; C-09 `decided_by` ADR-10 (riga 4122); G-NOISE-NL → F-POST-06.a.1, G-NOISE-L. C-09 e ADR-10 hanno stadio `M3.entry` (righe 3438, 3408) e non esistono in `docs/contracts/` (verificato con `ls`).
- **Chiusura dei prerequisiti** (`python3 -S tools/trace.py prereqs M3.k`: 111 ID). Gli ID a stadio M3 della chiusura, che `trace.py check --stage M3.k` richiede coperti nella mappa (calcolati con `parse_registry`, `prereq_map`, `closure` di `tools/trace.py`), sono 44: F-IO-02, 03, 04, 08; F-CAL-01.b, 02.b, 03.b, 04, 06.b, 08; F-REG-01, 02, 03; F-STK-01, 02, 03; NFR-LIC-01.d; ADR-03.b, 08.b, 09.b, 10, 16.b, 17.b; C-01.b, C-02.b, C-03, C-04, C-05, C-06, C-07, C-09; D-09.b, D-16, D-17.b; M3.a…M3.h; G-CAL, G-NOISE-L.
- **Contratti letti**: ADR-17.b §b.1, §b.4, §b.7, §b.8, §b.10, §b.12, §b.13; ADR-03.a (tipi, regola d'unione riga 49, tabella R1 righe 165-171), ADR-03.b §b.3, §b.4, §b.5, §b.12-§b.14; ADR-09.b §b.1-§b.4, §b.9; ADR-07.a; BASE-confini §1, §3; ADR-06 (indice). Ricerca di testo normativo su C-09, ADR-10, asinh, gamut, bilanciamento, G-NOISE-NL in `docs/contracts/` e `docs/decisions/` (`grep -rn "C-09\|ADR-10\|asinh\|M3\.k\|G-NOISE-NL\|bilanciamento\|gamut"`): solo ADR-09.b righe 11, 41, 65, 132; ADR-17.b righe 109, 230, 285-290, 303, 376, 406, 408; ADR-03.b riga 301 e 490; `docs/decisions/README.md` riga 24 (ADR-10 «Proposto»). Nessun testo definisce le formule di curve e livelli (C-09 campo 1: «formule proprie», non date) né G-NOISE-NL oltre la riga del registro e §11.11.
- **Codice esistente da riusare** (checkout principale, albero `2f4d34e`, `codegraph explore` e `grep`):
  - `image` (`src/core/include/astro/image.hpp:334`) con `lin`, `phase`, `measure`, `variance`, `coverage` (`coverage_plane`, riga 143), bit 9 `support_incomplete` (riga 61), `edit_mask` (riga 121); `measure_limits`, `history_limits`, `merge_measure` (`image.cpp:326-357`): `linearity.nonlinear` è un codice derivato da `lin`, quindi un'uscita con `lin = nonlinear` lo porta senza codici nuovi;
  - `require_operation_allowed`, `blocked_code`, `operation_kind` (`src/core/operations.cpp:9-85`); `codegraph impact require_operation_allowed`: 14 simboli in `master.cpp`, `calibration.cpp`, `calibration_analysis.cpp`, `calibration_job.cpp` e test `test_inventory`, `test_import`, `test_calibration_analysis_u6`;
  - registro `registered_job_types` (`src/core/job_types.cpp:177`, `job_type_entry` in `job_types.hpp:58`); `codegraph impact`: 18 simboli, fra cui `test_conformance.cpp`, `test_conformance_gaps.cpp`, `conformance_network.cpp`;
  - lettura a blocchi `fits_block_source` (`fits_blocks.hpp:29`): oggi solo campioni, `INVALID`, `VARIANCE`; COVERAGE la aggiunge M3.g (bozza, G10), `CHANCOV` M3.d (bozza, D5/D8);
  - **assenti dal codice**: `image::variance_scope`, `image::demosaic`, `image::channel_covariance` (`grep` su `src/core`: solo `measure_limit::variance_scope_unknown`). `variance_scope` e `ASTRVSCP` li introduce M3.c, in un'unità nuova prima di C5 (deciso dal coordinatore, punto 1); `demosaic`, `channel_covariance` e `CHANCOV` li introduce M3.d (D4a, D5; bozza `m3d-plan/plans/M3d.md` righe 18 e 31). La bozza attuale di M3.h (riga 45) li dice assenti, coerente;
  - `image.metadata` (`frame_metadata`) porta campi in ADU letti da `SATURATE`, `OFFSET`, `PEDESTAL`, `EGAIN`, `GAIN` (`fits_header.cpp:18-24`), e gli operatori esistenti copiano i metadati dell'ingresso (`calibration.cpp:746`, `master.cpp:571`): dopo un cambio di unità sarebbero dati sbagliati (L19);
  - `third_party/` senza libreria matematica (cfitsio, googletest, libraw, libtiff, wcslib): `asinh`, `exp`, `sinh`, `asin` binary64 di CORE-MATH le porta K2 in `third_party/core-math/` a un commit fissato, con attribuzione MIT (deciso dal coordinatore, punto 42; audit `tmp/audit-core-math.md` del checkout principale, portato in `docs/decisions/` da K2); `pow` e `atan2` non si adottano;
  - `frame_metadata::filter` (`image.hpp:173`, keyword `FILTER`, `fits_header.cpp:25`): stringa libera, unica informazione di banda nell'immagine; M3.k non la interpreta, la riporta nella provenance (L18).
- **Dato pubblico**: nessuno richiesto (`plans/M3.md`, tabella dei test, riga k: «Non necessario»). Facoltativo l'E2E su uno stack di PUB-REG-01 (acquisito, punto 13; FITS decompressi in `data/public/eso-092.D-0449A/fits/` con SHA-256 verificato, punto 24) come classe R (determinismo), non nel gate.

## 3. Interfacce attese dalle slice precedenti e offerte alle successive

Nessuna delle slice c…h ha codice. Bozze lette in sola lettura: M3.c, M3.d, M3.e, M3.g, M3.h, M3.j, M3.l (sezioni delle interfacce), con le decisioni del coordinatore (`docs/decisions/M3-interfacce.md`); alla riconciliazione anche le richieste di M3.i, M3.m, M3.n, M3.o, M3.q, M3.r, M3.s (sezioni delle interfacce), accolte nelle offerte sotto o elencate fra le divergenze. Una differenza in riconciliazione cambia K5, K7, K9, K11.

**Ingresso principale: immagine dello stack lineare di M3.h (offerta O1 della bozza di M3.h, §3)**

- IK1. Geometria e layout: `mono` o `rgb` (piani 0 = R, 1 = G, 2 = B, ADR-03.b §b.3); `cfa` e `multi_plane` non entrano (L9). `sample_type` f32 o f64; `unit` `adu` o `electron` (o assente da import).
- IK2. Stato: `lin = linear`; `phase = prestacked` (raccomandazione A di L9 della bozza di M3.h) oppure `calibrated` per un frame singolo; `measure` presente (OB-20).
- IK3. Validità: bit di invalidità con campione e varianza NaN; per la pila la regola della maschera di L8 della bozza di M3.h (pixel invalido con `support_incomplete` più l'unione dei bit dei campioni). M3.k non interpreta i bit, li propaga (§7).
- IK4. Varianza: piano `VARIANCE` per canale; `variance_scope` `marginal` (dopo resampling) o `independent` (pila non registrata di frame calibrati); blocco `channel_covariance` per `rgb` secondo ADR-17.b §b.4 (assente con ingresso `rgb` `marginal` senza blocco: la pila non scrive zeri). Portata assente con varianza presente (import, punto 16): L17.
- IK5. `coverage` per piano, finita in `[0, 1]`; la pila la produce secondo L6 della bozza di M3.h. M3.k la copia (le operazioni per pixel non cambiano la geometria).
- IK6. Righe (offerta O3 di M3.h): funzione pura del nodo che dà, per un campione della pila, le coppie (sorgente, sensibilità). Il tipo «riga» lo crea M3.d; composizione e pullback generico sono di M3.g, G7 (deciso dal coordinatore, punto 3). M3.k non la usa per calcolare la propria varianza (gli operatori sono per pixel), la compone con G7 per esporre le proprie righe (K9).
- IK7. Stato del WCS (M3.g, ADR-10 parte WCS) e grandezza conservata (`flux` o `surface_brightness`, M3.g L2): M3.k copia il WCS; la grandezza conservata resta con le operazioni lineari e decade con quelle non lineari (L2).
- IK8. `demosaic` assente dopo il resampling (ADR-03.b §b.3); presente solo su un RGB da debayer non ricampionato. `measure` con `samples.interpolated` e, se dichiarata, `variance.fixed_weight_approximation`.

**Ingressi secondari**

- IK9. Immagini importate F-IO-10 (`prestacked` o `calibrated`, lineari o non lineari dichiarate) con varianza letta da file, `variance_scope` presente o assente, `CHANCOV` presente o assente (L9). Una non lineare importata non ha trasformazione nota: G-NOISE-NL la classifica `transform_unknown` (L10).
- IK10. Esito di G-NOISE-L sull'antenato lineare, letto come artefatto del DAG e mai ricalcolato da M3.k (deciso dal coordinatore, punti 7, 23 e 27): per la pila `marginal` l'esito del nodo `stack.stars` di M3.h (H7c, H7d, H9s; offerta O5 della bozza di M3.h, con la maschera delle sorgenti della detection della pila); per un light calibrato `independent` l'esito del nodo delle stelle di M3.e (E9 compone, E10 è il job; sorgenti da E6). Statistica e distribuzione nulla di G-NOISE-L sono quelle di C-04 (M3.e, E0b) e della funzione pura E5 (punto 31): M3.k le cita e non usa la distribuzione dell'oracle di test E2c. Prima di H7c/H9s, su un ingresso `marginal` l'esito è `not_evaluable` con motivo (punto 23), quindi G-NOISE-NL dà `not_evaluable` (L10). Esiti `consistent`, `inconsistent`, `not_evaluable` (bozza di M3.e, L5).
- IK11. Da M3.c (unità nuova prima di C5, punto 1): tipo `variance_scope`, keyword `ASTRVSCP`, validazione. Da M3.d (D4a, D5): tipi `demosaic`, `channel_covariance`, HDU `CHANCOV`, semidefinitezza del blocco in `validate_image`. Da M3.g: HDU `COVERAGE` letto e scritto, lettura a blocchi di `COVERAGE` (G10). Senza la lettura a blocchi di `COVERAGE` e `CHANCOV` i job di M3.k usano la residenza intera (L12). `max_file_bytes` di T-M2A-05 dopo `CHANCOV` e `COVERAGE`: 34 byte per campione (punto 2); M3.k non aggiunge HDU all'immagine.

**Offerte alle slice successive**

- OK1. Immagine trasformata: `lin` secondo L2 (lineare per bilanciamento, livelli senza clipping e asinh con `k = 0`; non lineare per curva, livelli con clipping, asinh con `k > 0` e gamut), `unit` secondo L2 (`dimensionless` dopo normalizzazione), stessa geometria, `coverage` copiata (regola del mescolamento in L15), WCS copiato, metadati in ADU secondo L19, bit di invalidità secondo §7, varianza propagata col Jacobiano, `variance_scope` secondo ADR-17.b §b.7: invariato per gli operatori a Jacobiano diagonale (bilanciamento, livelli, curva, asinh su `mono`, asinh con `k = 0`, gamut `clip_per_channel`), `marginal` per quelli che mescolano i canali (asinh `rgb` con `k > 0`, gamut `scale_common`, L4); blocco fra canali presente su ogni `rgb` con varianza prodotto da un operatore che mescola; per gli operatori a Jacobiano diagonale con ingresso `rgb` senza blocco: uscita senza blocco se l'ingresso non è `independent`, blocco presente e nullo se è `independent` (ADR-17.b §b.4; T-M3C-VAR-11); `demosaic` copiato dagli operatori diagonali e tolto da quelli che mescolano; `measure` = `merge_measure` degli ingressi.
- OK2. Righe dell'uscita: `J_p` per pixel composto con la riga dell'ingresso, funzione pura del nodo (ADR-17.b §b.1): servono a M3.l (rumore per scala, DN6), M3.j (`mask.apply`, J11), M3.m (SH5b) e a ogni misura per riferimento; a M3.i (I4, I6b) solo per le uscite lineari secondo L2 (bilanciamento, livelli senza clipping, asinh con `k = 0`), perché M3.i rifiuta le `nonlinear` (richiesta R1 di `plans/M3i.md` §3). Ingresso senza righe (per esempio una pila che non le espone, L1 della bozza di M3.h): la funzione delle righe si ferma con `unsupported`, `var.marginal_input`, mai righe calcolate come se le sorgenti fossero indipendenti (K9, T-M3K-ROW-01).
- OK3. Descrizione parametrica della trasformazione nel nodo (famiglia, parametri canonici, versione), compresa la curva come insieme di punti di controllo con dominio e codominio dichiarati: M3.l la usa per `Jf` con P-NOISE-NL (§11.11 «la trasformazione dichiarata precede la stima»). Per ogni operatore, funzione pura che applica la descrizione congelata del nodo a un'immagine in memoria, bit-identica all'artefatto del job sugli stessi ingressi (richiesta X8 di `plans/M3n.md` §3, replay di `T` in N9; verificata in K12 da T-M3K-DET-01).
- OK4. Funzione esportata del controllo G-NOISE-NL con esito tipizzato (L10), per il preflight di M3.l (DN4b), con la mappa per pixel dei pixel fuori regime e dei punti non derivabili (stessa geometria, ruolo dichiarato) e la frazione fuori regime: M3.l la passa ad AT1 come maschera di esclusione insieme alla mappa di clipping (`plans/M3l.md` §3 e DN6). La bozza di M3.l (§3, riga di OK4) nomina gli esiti `jacobian_first_order`, `transform_unknown`, `not_evaluable`; qui `jacobian_first_order` è il metodo e gli esiti sono `jacobian_valid` e `jacobian_regime_limited` (L10): divergenza di nomi da riconciliare (§3, «Divergenze»).
- OK5. Luminanza `I = Σ w_d C_d` con pesi dichiarati, funzione pura esportata (offerta ferma, richiesta della divergenza 2 di `plans/M3j.md` §3, J6b): ingresso `rgb` qualsiasi, pesi validati secondo L8, somma in f64 in ordine fisso, pixel con almeno un piano invalido → valore NaN e unione dei bit dei tre piani (stessa regola del mescolamento, L15). L'asinh di K7 la chiama sui campioni normalizzati `u` e non ha una seconda implementazione. Scritta in K7, verificata da T-M3K-LUM-01.
- OK6. Operatore di bilanciamento che accetta fattori con riferimento dichiarato: M3.q produce i fattori (F-POST-05.a.1 `requires_all` F-POST-04.a, riga 3791). Kernel puro del bilanciamento (K6) con fattori, riferimento e bande come argomenti, senza lettura di file; ricetta con `factors_source` senza default, che in M3.k ammette solo `declared` (valori nella ricetta, L8). Il valore `color_node` (fattori letti a runtime dall'artefatto `astro.color_factors.v1`, schema e lettore di M3.q) lo aggiunge M3.q in Q9b dopo il Gate M3.k come modifica dichiarata del job di K11, chiamando lo stesso kernel (richiesta R2 di `plans/M3q.md` §13).
- OK7. Report JSON versionato (`astro.post_report.v1`, nome proposto) con contatori di clipping, negativi, fuori intervallo, gamut e stadio cotto: letto da M3.r (F-ANA-01.a `requires_all` F-POST-06.a.1, riga 3887; template T0, T-A, T-B, righe 1736-1738) e da M3.s per il manifest.
- OK8. Parte colore di ADR-10: regole per C-16 (M3.q) e C-10.b (M3.s, profilo del TIFF), insieme di bande supportato (L18).
- OK9. `asinh`, `exp`, `sinh`, `asin` binary64 correttamente arrotondate (CORE-MATH in `third_party/core-math/`, `k_ulp = 0,5`), introdotte e verificate da K2 (deciso dal coordinatore, punto 42): M3.q (Q6t) le usa e dipende da K2, con la fusione di quella parte dopo il Gate M3.k; `pow` e `atan2` non sono offerte (le scrive Q6t di M3.q o dimostra che non servono).

**Divergenze di interfaccia lasciate al coordinatore**

- D1. M3.j: M3.k non offre la curva come funzione pura `[0, 1] → [0, 1]`; la bozza di M3.j (`m3j-plan/plans/M3j.md` riga 48) dice che il generatore di luminanza non usa la curva e consuma solo OK5. Nessuna offerta nuova: la curva resta un operatore, descritta in OK3. Linearità: M3.j non deve assumere `lin = nonlinear` per ogni uscita di M3.k; per L2 bilanciamento, livelli `keep` e asinh con `k = 0` danno `linear`. Raccomandazione: M3.j legge `lin` dall'immagine.
- D2. M3.l: nomi degli esiti di G-NOISE-NL (OK4). Raccomandazione: valgono i nomi di L10, che separano metodo ed esito; M3.l li adotta in riconciliazione (DN4b di `plans/M3l.md` usa già `jacobian_first_order` come metodo; la tabella di §3 no).
- D3. M3.q (`plans/M3q.md` Q9b e L7 A di `M3q-lacune.md`): chiede che il bilanciamento di M3.k emetta un codice di `measure` per l'incertezza dei fattori non propagata, verificato da T-M3Q-BAL-01. Non accolta qui: un codice nuovo cambia il confine di `image` (`measure_limit`, `validate_image`, lettore e scrittore FITS, §12) e K10 non ne aggiunge; con `declared` i fattori non hanno incertezza dichiarata, l'incertezza esiste solo col ramo `color_node` di M3.q. Posizione di M3.k: limite dichiarato in C-09 e nel report (K10); se serve un codice, lo crea la slice che possiede i fattori stimati (Q9b), come il punto 35 per M3.l. Decide il coordinatore.

## 4. Deliverable

- Documenti: `docs/contracts/ADR-10-colore-wcs.md`, parte colore (K1; il file nasce in M3.g con la parte WCS secondo L6 della bozza di M3.g, oppure in K1 se M3.g non lo ha creato: L14); `docs/contracts/C-09-stretch-colore.md` (K2, undici campi del §10.1, campo 9 secondo ADR-09.b §b.4, sezione G-NOISE-NL); emendamenti di K0 (ADR-03.b §b.14: righe della tabella delle operazioni; ADR-06: piano dei job per pixel e artefatto `clip_map`; ADR-17.b §b.7 e §b.8: portata degli operatori diagonali e di quelli che mescolano, riga del bilanciamento e del gamut; ADR-17.b §b.12: `t` del dominio di `Δ_max` derivato da `C·K·P`, 7 come minimo; deviazione da ADR-09.b riga 132: oracle del bilanciamento in `__float128` e, se L6 sceglie R-B, riferimento di `asinh` in `__float128`; ADR-07.a riga 14: ammissione di CORE-MATH, deciso dal coordinatore, punto 42); decisioni L1…L19 in `docs/decisions/M3k-lacune.md`; audit di CORE-MATH portato in `docs/decisions/M3k-core-math.md` con il commit fissato e riga in `docs/contracts/U12-third-party.md` (K2).
- Protocollo preregistrato: `docs/evidence/M3k-protocollo.md` (K3), committato prima del primo record di misura (T-M3-ADR09-01).
- Libreria (K2, punto 42): `third_party/core-math/` con i soli `asinh.c`, `exp.c`, `sinh.c`, `asin.c` binary64 e il `LICENSE` MIT, al commit fissato, compilati coi flag del progetto in un target proprio del core.
- Codice (nomi indicativi, la scelta è dell'autore): `src/core/include/astro/post.hpp`, `src/core/post_recipe.cpp` (ricette, nodi, ammissione), `src/core/post_channel.cpp` (bilanciamento, livelli, curva), `src/core/post_asinh.cpp`, `src/core/post_gamut.cpp`, `src/core/post_noise_nl.cpp` (righe e G-NOISE-NL), `src/core/post_report.cpp`, `src/core/post_job.cpp`; valore nuovo di `operation_kind` in `src/core/include/astro/operations.hpp` e righe in `src/core/operations.cpp`, voci in `src/core/job_types.cpp`.
- Test e fixture: `tests/fixtures/syn_post.hpp` (`FIX-SYN-POST-01`, K4a), `tests/fixtures/post_oracle.hpp` (K4b: riferimento indipendente di `asinh` con bound proprio, L6; prodotti esatti in `__float128`; oracle `J Σ Jᵀ` scritto nel test, nessuna libreria esterna, punto 28), `tests/unit/test_post_*.cpp`.
- Tracciabilità (deciso dal coordinatore, punto 9): `tests/trace/M3k.tsv` con le righe di F-POST-02.a, F-POST-04.a, F-POST-06.a.1, G-NOISE-NL, M3.k, C-09, ADR-10 e di **tutti** i 44 ID a stadio M3 della chiusura (§2), una riga per ID (le righe dello stesso ID riprese da `tests/trace/M3a.tsv`, `M3b.tsv` e dalle mappe di M3.c…M3.h si fondono in una); ADR-09.b e D-09.b mappati anche sui test statistici eseguiti da M3.k (T-M3C-VAR-09, T-M3-ADR09-01). Scheletro e voce `M3.k:tests/trace/M3k.tsv:trace-check-m3k.txt` nel ciclo `step_trace` di `tools/check.sh` (riga 150) in K0; le righe dei test di ogni unità entrano alla sua chiusura (regola di fusione sotto); K15 la verifica.
- Evidenza: `docs/evidence/M3k-K<n>.md` per unità, `docs/evidence/M3-k.md` per il gate; `docs/test-matrix.md` (righe di §8) e `STATO.md` aggiornati alla chiusura delle unità.

File condivisi fra unità: `src/core/CMakeLists.txt`, `tests/unit/CMakeLists.txt`, `docs/test-matrix.md`, `tests/trace/M3k.tsv`, `src/core/include/astro/post.hpp`, `tests/fixtures/post_oracle.hpp`; con altre slice: `src/core/operations.cpp` e `operations.hpp`, nell'ordine dei gate secondo la catena del registro (`tools/trace.py prereqs`: M3.h H3, poi M3.k K5, poi M3.j J9a e J11, M3.i I3, M3.l DN4, M3.m SH3 e le slice seguenti; K5 parte dal testo lasciato da H3; deciso dal coordinatore, punti 36 e 45); i contratti emendati da K0 (ADR-03.b §b.14, ADR-06, ADR-17.b §b.7, §b.8, §b.12, ADR-09.b §b.4), nello stesso ordine: K0 parte dal testo lasciato dalle unità di documenti di M3.c…M3.h che toccano lo stesso file (C0a, D0a, E0a, F0a, G0a, H0) e le slice seguenti partono dal testo di K0 (M3.j J0t e J0e, M3.l DN0, poi M3.m SH0 per §b.8); `tools/check.sh` (una riga per slice nel ciclo delle mappe). Regola di fusione: ogni unità aggiunge righe in un proprio blocco contiguo, senza riordinare né modificare righe altrui; un conflitto di rebase si risolve per unione dei blocchi; matrice e mappa le aggiorna il coordinatore alla chiusura dell'unità. `post.hpp` lo crea K5, le unità successive aggiungono dichiarazioni in coda al proprio blocco. `operations.hpp` e `operations.cpp` li tocca solo K5, `job_types.cpp` solo K11, `third_party/core-math/` e il suo target solo K2.

## 5. Metodo per ogni unità

Contratto letto; test scritti da un agente diverso dall'autore del codice e visti fallire; `codegraph impact` sui simboli condivisi toccati, con i test elencati rieseguiti; codice; `tools/check.sh` (a passi se oltre 600 s) e `tools/mutate.sh`; review con `tools/review.sh M3k-K<n>-roundN` (Argon; senza quota, Agent `oh-my-claudecode:code-reviewer` Opus come da `STATO.md`), tetto 2 giri; record. Il modello di ogni delega si legge da `tools/model-routing.tsv`. Le soglie non si allentano dopo una misura. Test statistici in esecuzione seriale, al 70% di CPU e RAM, temporanei in `tmp/`.

## 6. Unità (ordine topologico)

Ordine: **K0 → K1 → K2 → {K3, K4a} → K4b**; **K5** dopo K2; **{K6, K7, K8}** dopo K5 e K4b, in parallelo (file distinti); **K9** dopo K6, K7 e K8 (classifica ogni passo non lineare, gamut compreso); **{K10, K13}** dopo K9 (K13 anche dopo K3), in parallelo; **K11** dopo K10; **K12** dopo K11; **K14** dopo K11; **K15** (gate e mappa) per ultima. Il codice di K5 si prepara dopo K2; i suoi test rossi, come quelli di K6…K14, si scrivono dopo K4b, perché usano la fixture di K4a e i percentili esatti dell'oracle di K4b (T-M3K-HST-01). K0 parte dopo le unità di documenti di M3.c…M3.h che emendano gli stessi contratti (§4, punti 36 e 45), non dopo i loro gate. Unità attive insieme secondo la regola del carico (CLAUDE.md, «Modelli e parallelismo»; punto 10), mai due sugli stessi file sorgente.

**Fusione del codice** (deciso dal coordinatore, punti 10 e 18): K5…K14 si fondono solo dopo il ff del Gate M3.h, che porta il codice di M3.c (tipo `variance_scope`), M3.d (`demosaic`, blocco fra canali, `CHANCOV`, tipo «riga»), M3.e (funzioni di C-04), M3.g (G7, `COVERAGE`, G10) e M3.h (pila, righe, H7c, H7d, H9s); il codice di una singola unità già fusa di quelle slice non è una condizione di fusione. Prima del gate si fondono K0…K4b: K2 porta codice di prodotto (la libreria di `third_party/core-math/` e i suoi test, punto 42) che non usa codice di M3.c…M3.h, quindi nessun gate di quelle slice lo condiziona (punto 10, vincolo per unità). I test rossi di K5…K14 si scrivono prima, restano nel ramo della loro unità insieme al codice preparato nel suo worktree e si fondono solo col codice che li rende verdi, dopo il ff del gate (punto 34).

Grafo (le frecce sono dati che servono davvero):

```
K0 -> K1 -> K2 -+-> K3 ------------------------------------+
                +-> K4a -> K4b --+                         |
                +-> K5 ----------+-> K6 --+                |
                                 +-> K7 --+-> K9 -+-> K10 -> K11 -+-> K12 --+
                                 +-> K8 --+       +-> K13 (con K3) |         +-> K15
                                                                  +-> K14 --+
   [ff Gate M3.h: codice di M3.c, d, e, g, h; H7c/H9s per G-NOISE-L] => fusione di K5…K14
```
K8 entra in K9 (Jacobiano del gamut nelle righe e nella classificazione) e, attraverso K9, in K10 (contatori del gamut, T-M3K-COL-01). La freccia K2 → K5 è il contratto per il codice e la `asinh` di CORE-MATH che K7 chiama; i test rossi di K5 aspettano K4b (fixture e oracle).

Possono partire prima del Gate M3.h (documenti, protocollo, fixture, test rossi, e la libreria di K2, che non usa codice di M3.c…M3.h):

- K0 dopo le unità di documenti di M3.c…M3.h sugli stessi contratti (C0a, D0a, E0a, F0a, G0a, H0; punto 45), anche durante il loro codice; K1 e K2 dopo K0; K3 dopo K2. K1 richiede solo di sapere se M3.g ha già creato il file di ADR-10 (L14).
- K4a e K4b (fixture e oracle): dopo K2; non usano codice del prodotto.
- Test rossi di K5…K14 dopo K4b, nel ramo della loro unità; il codice di K5…K14 si prepara nel worktree dell'unità; test e codice si fondono insieme, quando il codice li rende verdi, dopo il ff del Gate M3.h. K5…K10 e K13 usano immagini sintetiche in memoria; K11 e K12 un job minimo con ingressi FITS sintetici dichiarati `prestacked`, come i master esterni dichiarati di M3.b; K14 l'uscita del nodo di stacking.

### Modelli per unità (si legge prima di ogni delega)

| Unità | Test (agente diverso dal codice) | Codice | Motivo |
|---|---|---|---|
| K0 | n/d | n/d | decisioni ed emendamenti, solo testo, più lo scheletro della mappa e la riga di `tools/check.sh`; nessuna riga in `tools/model-routing.tsv` |
| K1 | n/d | Opus | contratto nuovo: la stesura va in delega su Opus, quindi ha la sua riga nel tsv (come C0b di M3.c); revisione separata |
| K2 | Opus | Opus | contratto C-09 (numerica di `h`, `h'`, bound, regime del primo ordine) e adozione di CORE-MATH (punto 42): test di equivalenza con e senza FMA hardware e di ambiente FP invariato scritti da un agente diverso da chi integra la libreria; revisione separata |
| K3 | n/d | n/d | protocollo, solo documento; nessuna riga |
| K4a | Sonnet | n/d | generatore delle scene, solo test |
| K4b | Opus | n/d | riferimento indipendente di `asinh` con bound proprio (L6), prodotti esatti, oracle `J Σ Jᵀ` |
| K5 | Sonnet | Sonnet | tipi, ricette, nodi, riga della tabella delle operazioni, codici, proposta dell'istogram stretch (L11) |
| K6 | Opus | Opus | curva monotona, derivata, varianza e blocco per canale, bound |
| K7 | Opus | Opus | asinh cromatico: `g`, `g'` con serie, `k` piccolo e grande, `J Σ Jᵀ` |
| K8 | Sonnet | Sonnet | gamut con politica dichiarata, mappa di clipping: regole binarie e una scala |
| K9 | Opus | Opus | righe composte, regime del primo ordine, esiti di G-NOISE-NL |
| K10 | Sonnet | Sonnet | report, `measure`, provenance |
| K11 | Sonnet | Sonnet | scheletro del job, registro, memoria, suite di conformità |
| K12 | Sonnet | Sonnet | determinismo, percorsi CPU, invalidazione selettiva e undo |
| K13 | Opus | n/d | MC-lin di T-M3C-VAR-09 e misura fuori regime con soglia preregistrata, solo test |
| K14 | Sonnet | n/d | E2E dall'uscita dello stacking, solo test |
| K15 | n/d | n/d | gate: run completi e mappa; passi meccanici Haiku |

Righe proposte per `tools/model-routing.tsv` (non modificato da questo piano; colonne unità, test, codice; per le unità di soli test la colonna codice ripete il modello dei test):

```
K1	opus	opus
K2	opus	opus
K4a	sonnet	sonnet
K4b	opus	opus
K5	sonnet	sonnet
K6	opus	opus
K7	opus	opus
K8	sonnet	sonnet
K9	opus	opus
K10	sonnet	sonnet
K11	sonnet	sonnet
K12	sonnet	sonnet
K13	opus	opus
K14	sonnet	sonnet
```

Revisione: `tools/review.sh` (Argon, poi Agent code-reviewer Opus). Ricognizione e passi meccanici: Haiku.

### K0. Decisioni ed emendamenti — solo documenti

ID: nessuno nuovo. (1) Decisioni del coordinatore su L1…L19 (`docs/decisions/M3k-lacune.md`). (2) Emendamenti, solo testo, con review (`tools/review.sh M3k-K0-roundN`): ADR-03.b §b.14, righe della tabella delle operazioni per gli operatori di M3.k con fase, linearità e layout ammessi (L9; il layout si controlla nella validazione della ricetta, non in `process_state`); ADR-06, «piano dei job per pixel di M3.k» (residenza intera o a blocchi senza alone secondo L12: campioni, maschera, varianza, coverage, blocco fra canali in ingresso e in uscita, mappa di clipping, accumulatori del report per riga; minimo fattibile; stop prima di ogni prenotazione) e artefatto `clip_map` (formato e ruolo, L5); ADR-17.b §b.7: portata invariata e nessun blocco per ogni Jacobiano diagonale (asinh su `mono`, asinh con `k = 0` per ogni `s` e `a`, gamut `clip_per_channel`), `marginal` e blocco per l'asinh `rgb` con `k > 0` e per il gamut `scale_common` (L2, L4); ADR-17.b §b.8, righe «bilanciamento (scala per canale)» come curva per canale e «gamut `scale_common`» come mescolamento; chiarimento di L5 (varianza dei pixel clippati); se L17 sceglie B, la regola della portata assente; ADR-17.b §b.12, riga 392: il 7 del dominio `|δFc| ≤ 7` deviazioni standard diventa il minimo, con `t` derivato da `n = C·K·P` perché `n·2Q(t) ≤ 10⁻⁶` (K3); ADR-09.b §b.4, riga C-09 (riga 132, «riferimento in `long double`»): deviazione dichiarata per l'oracle del bilanciamento, che calcola il prodotto esatto in `__float128` (77 bit di significando, non rappresentabile nei 64 del `long double`), e per il riferimento di `asinh` in `__float128` se L6 sceglie R-B; ADR-07.a riga 14 («Nessuna libreria nuova»; nessuna istruzione fusa), deciso dal coordinatore, punto 42: ammissione di `asinh`, `exp`, `sinh`, `asin` binary64 di CORE-MATH in `third_party/core-math/` (MIT, attribuzione), compilati coi flag del progetto; il loro `__builtin_fma` è un'operazione correttamente arrotondata, quindi stesso risultato con FMA hardware o con la `fma()` della libc, verificato da K2; ambiente FP invariato dopo ogni chiamata; `pow` e `atan2` esclusi (`exit` nel core, ambiente FP toccato). Ogni emendamento di K0 parte dal testo lasciato dalle unità di documenti di M3.c…M3.h sullo stesso file (§4; punti 36 e 45). (3) Scheletro di `tests/trace/M3k.tsv` (gli ID di §8 con le colonne dello strumento, senza test) e voce `M3.k` nel ciclo `step_trace` di `tools/check.sh` (riga 150), come C0a di M3.c (punto 9). Nessun test, nessun codice di prodotto. Blocca tutto il resto.

### K1. ADR-10, parte colore — solo documento

ID: ADR-10 (stadio M3.entry, riga 3408; testo righe 2571, 2594); §10.10.1; §18.4; F-POST-04 (riga 1883). Forma secondo L14. Contenuto: insieme di bande supportato (P0: `instrument_rgb`) e regola delle bande dichiarate nella ricetta secondo L18 (nessuna banda dedotta da `FILTER`); separazione fra dato lineare e trasformazione di visualizzazione (l'ICC o sRGB mostra, non riscrive i pixel); tabella degli stadi di §10.10.1 come regola del prodotto (offset, bilanciamento, fattore comune, asinh per canale, asinh cromatico, `k` per canale, gamut, export) con cosa si può dichiarare per ciascuno; riferimento dei rapporti (vettore RGB dopo offset e bilanciamento, prima del mapping comune e del gamut); RGB del prodotto dichiarato come RGB dello strumento non caratterizzato (nessuna matrice colorimetrica in P0); registrazione dello stadio cotto nella provenance e nel report; regola per C-10.b (un profilo incorporato è una dichiarazione di visualizzazione, non una calibrazione) e per C-16 (il WCS valido non certifica il colore); maschere per rinvio alla sezione «Maschere» di ADR-10 scritta da M3.j (J0, punto 29), senza ripeterla. Review separata.

### K2. Contratto C-09 e adozione di CORE-MATH — documento, libreria e test

ID: C-09 (stadio M3.entry, riga 3438), G-NOISE-NL (definizione), decisioni di L1…L11, L15, L17, L18, L19 (L9 già decisa per K0); ADR-09.b §b.3 e §b.9 (fonte del bound in ulp); punto 42 delle decisioni del coordinatore. Contratto della slice, prima di ogni codice degli operatori, con review (`tools/review.sh M3k-K2-roundN`).
Fa: `docs/contracts/C-09-stretch-colore.md` con gli undici campi di §10.1. Contenuto minimo:
- campo 1: formule di bilanciamento, livelli, curva (L1), asinh cromatico con normalizzazione `u_c = (x_c − s_c)/a` (L8), `I = Σ_d w_d u_d`, `x = kI`, `C' = g(I) u`, `g(I) = h(x)/h(k)` e `g'(I) = k·h'(x)/h(k)` con `h(x) = asinh(x)/x`, `h(0) = 1` (forma senza il fattore `k²`, che trabocca per `k > 1,34·10¹⁵⁴`: L7); caso `k = 0`; stadio di gamut con Jacobiano per politica e regola deterministica nei punti di massimo ex aequo e a `m = 1` (L4); funzione di proposta dell'istogram stretch se L11 è A;
- campo 2: dominio e prerequisiti, righe della tabella delle operazioni (L9), intervallo dichiarato dell'asinh `[−U, U]` con `U ≤ U_max` e politica del fuori intervallo (L3, L7), linearità e unità d'uscita (L2), bande dell'ingresso dichiarate nella ricetta e insieme supportato (L18), portata assente in ingresso (L17), metadati in ADU dopo il cambio di unità (L19);
- campo 3: ipotesi e limiti, monotonicità dimostrata (la mappa di luminanza `I ↦ f(k, I)` è strettamente crescente; per canale sull'ortante non negativo con `w ≥ 0`, perché `∂C'_c/∂u_c ≥ f'(k, I) > 0`; non garantita con negativi in altri canali, dichiarato);
- campo 6: numerica di `h` (formula chiusa per `x ≠ 0`, nessuna cancellazione) e di `h'`: la forma chiusa `h'(x) = (x/√(1+x²) − asinh x)/x²` ha la stessa cancellazione di `(f' I − f)/I²`, con errore relativo al primo ordine `((3|a| + β|b|)/|a − b| + 3)·u` (`a = x/√(1+x²)`, `b = asinh x`, `β` bound relativo di `asinh` in unità di `u`), decrescente in `x` e pari a circa `57u` a `x = 0,5` con `β = 1` (`99u` con `β = 4`) ma a `1,3·10⁷·u` a `x = 2⁻¹⁰`; quindi serie di Taylor alternata per `|x| < x_s = 0,5` (27 termini: primo omesso ≤ `2⁻⁵⁴|h'|`, termini decrescenti, `Σ|termini|/|h'| ≤ 1,58`) e forma chiusa sopra; bound dichiarato di `h'` = massimo dei due regimi (derivazione verificata con `python3 -S` in decimal, L7); `k` piccolo e grande (L7) con `k_max` derivato da tutti gli intermedi; valutazione diretta per pixel, nessuna LUT nel core, e fonte del bound in ulp di `asinh`: CORE-MATH, correttamente arrotondata, `k_ulp = 0,5` (punto 42; L6), con un simbolo distinto `k_ulp` per il bound di ADR-09.b; regola di rappresentabilità di ADR-07.a (prodotto o quoziente con operandi non nulli che dà zero o subnormale → `result_nonfinite`): elenco degli intermedi controllati e trattamento di `x = k·I` con `I` subnormale per cancellazione; Jacobiani di ADR-17.b §b.7 per ogni operatore e bound della loro valutazione;
- campo 7: propagazione di maschere, coverage, `demosaic`, blocco fra canali (§7); clipping segnalato (L5);
- campo 9: ogni soglia nella sua classe (ADR-09.b riga C-09: valori E contro il riferimento `long double` con bound proprio, L6; monotonicità, `k = 0`, rapporti pre-gamut, negativi e parametri fuori dominio B o E; banding e clipping P se usati come criterio, L6); shift di tinta: nell'RGB dichiarato pre-gamut è il criterio dei rapporti (zero entro il bound di §7), dopo il gamut è conservato con `scale_common` e alterato, contato e dichiarato con `clip_per_channel`; nessuna metrica di tinta percepita (C-09 campo 3); bound di T-M3C-VAR-09 (che la matrice rinvia a C-09); soglia del regime del primo ordine con il dominio `±7σ` del resto dichiarato, lo stesso per la segnalazione del prodotto e per il criterio di T-M3K-NNL-03 (classe S, protocollo di K3; ADR-17.b §b.7, ultimo punto; L10);
- campo 10: codici di stop, nessun fallback (`k < 0` o non finito → stop; nessuna approssimazione dell'identità dopo errore);
- sezione G-NOISE-NL (L10): metodo dichiarato nel nodo prima dell'esecuzione, esiti tipizzati, verifica del regime, dipendenza da G-NOISE-L.

Adozione di CORE-MATH (deciso dal coordinatore, punto 42), nella stessa unità perché il campo 6 ne cita il bound: sorgenti `asinh`, `exp`, `sinh`, `asin` binary64 copiati in `third_party/core-math/` al commit fissato (hash nel record), `LICENSE` MIT e attribuzione; target compilato coi flag del progetto (`ASTRO_FP_FLAGS`, niente `-mfma`); riga in `docs/contracts/U12-third-party.md` con versione, hash e licenza (NFR-LIC-01.d: inventario prima dell'adozione); audit `tmp/audit-core-math.md` del checkout principale portato in `docs/decisions/M3k-core-math.md`, completato sul commit fissato (compilazione e intestazioni dei quattro file). `pow` e `atan2` non si copiano. Riesecuzioni di `plans/M3.md` riga 67: T-M2F-02 (nessuna syscall di rete) e fuzz breve sotto ASan/UBSan (NFR-SEC-04); T-M2R5-05 rieseguito sui kernel (nessuna istruzione fusa nel codice compilato coi flag del progetto).
Test (scritti da un agente diverso da chi integra la libreria, visti fallire senza la libreria): T-M3K-CMA-01 (per le quattro funzioni, risultato bit-identico fra la build con FMA hardware e quella con la `fma()` software, sui casi difficili dichiarati dalla libreria e su un campione con seme fisso), T-M3K-CMA-02 (modo di arrotondamento e maschere di MXCSR invariati dopo ogni chiamata, nessuno stop `cpu.fp_mode` del preflight di ADR-07.a in una sequenza di chiamate).
Nessun codice degli operatori. L1, L2, L3, L4, L5, L6 (parte del riferimento), L7, L8, L10, L11, L15, L17, L18, L19 bloccano K2 (stesso elenco del file delle lacune).

### K3. Protocollo preregistrato — solo documento

ID: C-09 campo 9; ADR-09.b §b.4 e T-M3-ADR09-01; ADR-17.b §b.12. File `docs/evidence/M3k-protocollo.md`: per T-M3C-VAR-09 `K = 4000` realizzazioni (ADR-17.b §b.12), `P`, seed, statistiche, `α = 10⁻³` con Bonferroni sulle `m` statistiche, quantili χ² esatti, `Δ_max` dal resto di Lagrange sul dominio `|δ| ≤ t·σ`, con `t` derivato da `n = C·K·P` variabili gaussiane (`C` canali, `K` realizzazioni, `P` pixel delle statistiche) perché `n·2Q(t) ≤ 10⁻⁶` (ADR-17.b §b.12): con la maggiorazione di Mills `Q(t) ≤ φ(t)/t`, `t = 7` basta solo per `C·P ≤ 95` con `K = 4000` (`P ≤ 31` in `rgb`) e fallisce sicuramente per `P ≥ 33` in `rgb`; per esempio `t = 7,10` con `P = 64`, `t = 7,29` con `P = 256`, `t = 7,48` con `P = 1024` (`rgb`; calcolo rigoroso in decimal, `python3 -S`); il 7 di §b.12 è il minimo, chiarito nell'emendamento di K0; regime `Δ_max ≤ 0.01·sqrt(V)`, modelli `V_0` (varianza lineare copiata; blocco fra canali ignorato) con `|V_0/V − 1| ≥ 0.25` e potenza ≥ 1 − 10⁻⁶; per T-M3K-NNL-03 (classe S, K13, L10; conti in `tmp/m3k-num/nnl03.py` del worktree del piano, `python3 -S`, frazioni, con `Q(t)` racchiusa dalle maggiorazioni di Mills `φ(t)·t/(1+t²) ≤ Q(t) ≤ φ(t)/t`, `exp` con resto maggiorato e `333/106 < π < 355/113`): una prova è un pixel segnalato per una realizzazione `δ ~ N(0, Σ)` col blocco fra canali, pixel e realizzazioni indipendenti; violazione `|e(δ)| > R₇ + τ_E`, con `e(δ) = f(x+δ) − f(x) − J_p δ` calcolato dal prodotto, `R₇` il resto che il prodotto ha dichiarato sul dominio `|δ_c| ≤ 7σ_c` e `τ_E` il bound E della valutazione di `e` (margine deterministico, ADR-09.b §b.3); dentro il dominio la violazione è impossibile, fuori ha probabilità ≤ `C·2Q(7)` per prova (`Q(7) ≤ 1,305·10⁻¹²`), quindi col prodotto corretto il numero di violazioni `V` è binomiale con `p ≤ C·2Q(7)`; `α = 10⁻³` con Bonferroni su `m = 2` gruppi (`α/m = 5·10⁻⁴`); regola di decisione per gruppo: PASS se e solo se `V = 0`, nessun rilancio; falso rifiuto `1 − (1 − p)^N ≤ N·C·2Q(7)`. Gruppo A, punti non derivabili (ginocchi dei livelli con `clip`, bordi `clip` della curva; pixel posti esattamente sul punto con valori dyadic), per canale (`C = 1`): `K = 4000`, `P = 32`, `N = 128 000`, falso rifiuto ≤ `3,34·10⁻⁷`; potenza contro l'alternativa «resto dichiarato metà del vero»: sul punto non derivabile `|e| = |f'₊ − f'₋|·|δ|` da un solo lato, quindi la violazione ha probabilità `Q(3,5) ≥ 2,305·10⁻⁴` per prova e il mancato rifiuto è ≤ `exp(−N·Q(3,5)) ≤ 1,6·10⁻¹³` ≤ `β = 10⁻⁶` (bastano `N ≥ 59 932`, cioè `P ≥ 15`). Gruppo B, punti lisci di curvatura forte (raccordi della curva, asinh `rgb` con `k` grande vicino a `I = 0`), `C = 3`: `K = 4000`, `P = 64`, `N = 256 000`, falso rifiuto ≤ `2,0·10⁻⁶`; lì il resto di Lagrange non è stretto (con un resto dimezzato la violazione chiede `|δ| > 7σ/√2`, `p ≤ 2,3·10⁻⁶` per prova, e servirebbero `N ≥ 6·10⁶`), quindi il gruppo B è un controllo di coerenza senza potenza dichiarata (ADR-09.b §b.3), accanto alla prova E di T-M3K-NNL-02. Seme a 64 bit scritto nel protocollo, distinto da quello di T-M3C-VAR-09, con lo stesso generatore e la stessa trasformazione gaussiana. Il `t` di T-M3C-VAR-09 resta solo il dominio di `Δ_max` di MC-lin, che non è un resto dichiarato dal prodotto: T-M3K-NNL-03 non lo usa. Committato prima del primo record di misura.

### K4a. Fixture `FIX-SYN-POST-01` — ~300 righe, solo test

`tests/fixtures/syn_post.hpp`, scritto da chi non scrive l'operatore, senza codice del prodotto. Scene: cuneo di gradiente denso (anche attraverso lo zero), carta colore con rapporti noti, stelle con nucleo saturo e ali, casi `k ∈ {0, k_min, k con kI attorno a x_s da entrambi i lati, 1, 10, 10³, k_max, k_max·(1 + 2⁻⁵²)}`, `0 < k < k_min` (`k_min/2` e il più piccolo double positivo), `k < 0`, `k` NaN e ±Inf, ingressi negativi, `I = 0` su vettore non nullo, `I` subnormale per cancellazione, canali a zero (rapporto indefinito), fuori intervallo `|u| > U` per livelli, curva e asinh, casi di gamut (componenti sopra 1, negative, massimo ex aequo), pixel invalidi in un solo piano, `coverage` in `(0, 1)` diversa fra i piani, immagini `mono` e `rgb`, metadati in ADU, `variance_scope` presente e assente, `input_bands` assente, `instrument_rgb` e diverso dalle bande del riferimento, `FILTER` presente, assente e di banda stretta (solo riportato); pixel posti esattamente su black point, white point e bordi `clip` della curva, con valori dyadic (gruppo A di T-M3K-NNL-03). Varianze e blocchi fra canali non nulli e semidefiniti (anche al confine `|ρ| = 1`).

### K4b. Oracle — ~350 righe, solo test

`tests/fixtures/post_oracle.hpp`, stesso vincolo di K4a. Riferimento di `asinh` indipendente dalla libreria del prodotto, con bound proprio (L6: serie con resto dimostrato in `long double` con sole operazioni di base, o in `__float128`; mai `asinhl` né la libreria del prodotto); tolleranza = bound del prodotto + bound del riferimento. Prodotti esatti di un campione f32 per un fattore f64 in `__float128` (77 bit di significando ≤ 113) e intervallo della regola I più mezzo ulp f32 (§8, «Tolleranze»). Jacobiani analitici per ogni operatore e politica (L4) e `J Σ Jᵀ` (oracle di T-M3C-VAR-09); rapporti attesi col bound di §7; contatori attesi di clipping, negativi, fuori intervallo e gamut; percentili esatti dell'istogramma sintetico (L11).

### K5. Tipi, ricette, nodi, ammissione — ~350 righe

ID: F-POST-02.a (istogram stretch, se L11 è A); C-09 campi 2, 10; ADR-03.b §b.14 (emendamento di K0); ADR-17.b §b.8; ADR-07.a (campo `simd`); L3, L4, L8, L9, L11, L12, L13, L17, L18.
Fa: identificativi dei nodi come costanti senza il suffisso `_operator_id` (per esempio `post_balance_kind` = `post.balance`, e così `post.levels`, `post.curve`, `post.asinh`, `post.gamut`, secondo L12): `tools/check_job_types.py` (riga 19; self-test righe 85-95) segnala come «operatore non registrato» ogni costante `*_operator_id` senza voce nel registro, quindi le costanti `*_operator_id` nascono in K11 insieme alle voci; ricette con parametri canonici senza default (fattori con `factors_source`, che in M3.k ammette solo `declared`: assente → `invalid_input`, `post.param.factors_source`, altro valore → `invalid_input` con lo stesso codice; il valore `color_node` lo aggiunge M3.q in Q9b, OK6; riferimento e bande, black e white point e politica, punti della curva, `k`, `s_c`, `a`, pesi, intervallo `U` e politica del fuori intervallo dell'asinh, politica dei negativi, politica del gamut, `simd`); validazione strutturale e di dominio con stop tipizzati prima di ogni lettura di campioni (`invalid_input`, `post.param.<nome>`), compreso il layout (`post.plane_layout`) nella validazione della ricetta, fuori da `blocked_code` e da `process_state` (`operations.hpp:29`: solo fase e linearità), e le bande (L18): parametro `input_bands` della ricetta del bilanciamento senza default (assente → `invalid_input`, `post.param.input_bands`), insieme supportato in P0 `{instrument_rgb}` (altro → `unsupported`, `post.band_unsupported`), uguaglianza con le bande dichiarate dal riferimento dei fattori (diverse → `incompatible`, `post.band_mismatch`), `FILTER` mai letto per decidere e riportato nella provenance; nodi e chiavi con versione dell'algoritmo; righe nuove di `operation_kind` in `operations.cpp` (fase prima della linearità, `op.phase_blocked`, `op.linearity_blocked`); ammissione di ADR-17.b §b.8 prima di ogni calcolo: `var.marginal_input` per chi richiede il riferimento, `var.channel_covariance_absent` per ogni operatore che mescola i canali (asinh `rgb` con `k > 0`, gamut `scale_common`) su `rgb` non `independent` senza blocco; portata assente con varianza presente secondo L17; funzione pura di proposta dell'istogram stretch (percentili dichiarati, L11 A), il cui esito si scrive nella ricetta.
Test: T-M3K-OPS-01, T-M3K-DSC-01, T-M3K-C09-03 (parte parametri), T-M3K-C09-09 (parte bande e `factors_source`), T-M3K-HST-01 (se L11 è A), T-M3C-VAR-11 (parte M3.k: ammissione), T-M3K-INV-01 (parte portata assente, L17).
Rischio: `operation_kind` cambia (14 simboli toccati da `require_operation_allowed`, 12 da `blocked_code`): T-M2R1-05, T-M3A-TYP-18, `test_inventory`, `test_import`, `test_calibration_analysis_u6`, i test del master rieseguiti; nessuna riga esistente cambia esito.

### K6. Operatori per canale: bilanciamento, livelli, curva — ~400 righe

ID: F-POST-04.a; F-POST-02.a; C-09 campi 1, 3, 6, 7; ADR-17.b §b.4, §b.7 (curva di un solo canale), §b.8; ADR-03.b §b.3 (validità di `demosaic`); L1, L2, L3, L5, L18, L19.
Fa: kernel puri su immagine in memoria. Bilanciamento `z_c = s_c x_c` (un solo prodotto, varianza `s_c² v_c`, blocco `s_c s_d c_cd`). Livelli `y = (x − b)/(w − b)` con politica del fuori intervallo (L1, L3). Curva monotona per canale (formulazione di L1) con derivata continua dichiarata e regola della derivata unilaterale di modulo maggiore nei punti non derivabili (§b.7). Varianza `f'² v`, blocco `f'_c f'_d c_cd`, `variance_scope` invariato, `demosaic` copiato; ingresso `rgb` senza blocco: uscita senza blocco e senza zeri se non è `independent`, blocco presente e nullo se è `independent` (ADR-17.b §b.4; parte d'uscita di T-M3C-VAR-11). Bande: nessun controllo nel kernel; la validazione della ricetta di K5 ha già confrontato le bande dichiarate dell'ingresso con quelle del riferimento (L18). Metadati in ADU secondo L19 per gli operatori che cambiano unità o scalano per canale (bilanciamento compreso). Clipping contato per canale e mappa di clipping secondo L5. Pixel invalido: NaN su campione e varianza, bit invariati (operazione per pixel e per piano).
Test: T-M3K-C09-05 (parte curve), T-M3K-C09-07 (parte clipping dei livelli), T-M3K-C09-08, T-M3K-C09-09 (valori, varianza, blocco), T-M3K-INV-01 (parte per canale), T-M3C-VAR-09 (parte curva, oracle), T-M3C-VAR-11 (parte d'uscita della curva per canale).

### K7. Asinh cromatico — ~400 righe

ID: F-POST-06.a.1; C-09 campi 1, 2, 3, 6, 10; §10.10.1; ADR-17.b §b.7 (mescolamento), §b.4; L2, L3, L6, L7, L8, L15, L19.
Fa: funzione pura esportata della luminanza (OK5: ingresso `rgb` qualsiasi, pesi validati secondo L8, somma in f64 in ordine fisso, pixel con un piano invalido → NaN e unione dei bit, L15), che l'asinh chiama sui campioni normalizzati; normalizzazione `u_c = (x_c − s_c)/a`; `I = Σ w_d u_d` dalla funzione della luminanza; `x = kI`, `g = h(x)/h(k)`, `g' = k·h'(x)/h(k)` calcolati una volta per pixel e applicati ai tre canali (rapporti conservati entro il bound di §7); `h'` con la serie di K2 sotto `x_s` e la forma chiusa sopra; caso `k = 0` analitico (con `s = 0`, `a = 1` campioni, varianza e blocco bit-identici all'ingresso, L2); `k ≤ k_max` secondo L7; intervallo dichiarato `[−U, U]` e politica del fuori intervallo (L3); politica dei negativi di L3 (dominio reale completo: `g` pari e positiva, definita per ogni `I`; rifiuto: stop con conteggio dopo la lettura, eccezione dichiarata in §7; mai clipping a zero); mono come caso degenere `I = u` (L9). Jacobiano `J[c, d] = (g(I) δ_cd + u_c g'(I) w_d)/a`, `Σ' = J Σ Jᵀ` con `Σ` da piano e blocco. Portata e blocco d'uscita (L2): `rgb` con `k > 0` → `variance_scope = marginal` e blocco presente, `demosaic` tolto, bit d'uscita = unione dei bit dei tre piani del pixel (L15); `mono` (Jacobiano 1×1) e `k = 0` per ogni `s` e `a` (`J = Id/a`, con `Id` la matrice identità: diagonale) → portata invariata, `demosaic` copiato, bit per piano; `mono` senza blocco (ADR-17.b §b.4: solo `rgb`); `rgb` con `k = 0` col blocco come gli operatori diagonali (K6). `unit = dimensionless`; metadati secondo L19.
Test: T-M3K-C09-01, 02, 03 (parte `k`), 04, 05 (parte asinh), 06, 07 (parte fuori intervallo dell'asinh); T-M3K-LUM-01; T-M3K-INV-01 (parte mescolamento, `mono`, `k = 0`); T-M3C-VAR-09 (parte asinh, oracle).

### K8. Stadio di gamut e mappa di clipping — ~250 righe

ID: C-09 campo 7; §10.10.1 riga 1517 «Mapping di gamut»; ADR-10 (K1); ADR-17.b §b.7, §b.8; L4, L5, L9, L15.
Fa: operatore esplicito dopo l'asinh con politica dichiarata senza default (L4): conteggio dei pixel fuori dal cubo dichiarato. `clip_per_channel`: Jacobiano diagonale (1 o 0 per componente), portata invariata, bit per piano, rapporti alterati e dichiarati. `scale_common` (`C'' = C'/m`, `m = max(1, max_c C'_c)`): Jacobiano `J[c, d] = δ_cd/m − C'_c δ_dM/m²` dove `m = C'_M > 1` (identità dove `max_c C'_c < 1`; regola deterministica di L4, uguale in prodotto e oracle: con massimi ex aequo `M` è l'indice minimo, perché le scelte possibili danno Jacobiani con la stessa norma di Frobenius; a `m = 1` esatto il lato con norma di Frobenius maggiore, `Id − C' e_Mᵀ` se `Σ_{c≠M} C'_c² > 1` e l'identità altrimenti, estensione dichiarata della derivata unilaterale di modulo maggiore di ADR-17.b §b.7; G-NOISE-NL segna questi pixel come punti non derivabili), quindi mescolamento: portata `marginal`, blocco, ammissione `var.channel_covariance_absent` (K5), unione dei bit dei tre piani (L15); componenti negative secondo la regola dichiarata in L4. Varianza dei pixel clippati secondo L5; mappa di clipping per ruolo; ingressi `linear` e `nonlinear` secondo L9, uscita `nonlinear`; stadio registrato come trasformazione di visualizzazione, mai presentato come neutro.
Test: T-M3K-C09-07 (parte gamut), T-M3K-COL-01 (parte gamut), T-M3K-INV-01 (parte gamut).

### K9. Righe e controllo G-NOISE-NL — ~350 righe

ID: G-NOISE-NL; ADR-17.b §b.1 (righe), §b.7, §b.13 (limite del primo ordine); §8.14; §11.11 riga 1985; L10.
Dipendenze di codice (fuse col Gate M3.h): tipo «riga» di M3.d, composizione e pullback di M3.g G7 (punto 3); esito di G-NOISE-L sulla pila dal nodo `stack.stars` di M3.h (H7c, H7d, H9s; punti 23 e 27) e sul light calibrato dal nodo delle stelle di M3.e (E9, E10), con statistica e distribuzione nulla di C-04 ed E5 (punto 31). M3.k non rifà il fit né G-NOISE-L.
Fa: riga di un campione d'uscita = `J_p` composto con la riga dell'ingresso (composizione di G7), per ogni operatore, gamut compreso (K8), funzione pura del nodo; ingresso senza righe → `unsupported`, `var.marginal_input`, mai righe di sorgenti presunte indipendenti (OK2); funzione esportata del controllo G-NOISE-NL (esiti di L10: metodo `jacobian_first_order` con trasformazione nota, verifica del regime per pixel con il bound di K2 e frazione fuori regime, `transform_unknown` per un non lineare importato, `not_evaluable` con motivo: varianza assente, portata ignota, esito di G-NOISE-L assente, `not_evaluable` (anche su `marginal` prima di H7c/H9s) o non `consistent` sull'antenato lineare); il metodo è nei parametri del nodo prima dell'esecuzione, mai scelto dopo un esito; la funzione restituisce anche la mappa per pixel dei pixel fuori regime e dei punti non derivabili e la frazione fuori regime (OK4, consumate da DN6 di M3.l come maschera di esclusione).
Test: T-M3K-ROW-01, T-M3K-NNL-01, T-M3K-NNL-02.

### K10. Report, `measure`, provenance — ~300 righe

ID: C-09 campi 7, 8, 10; ADR-10 (stadio cotto); ADR-03.b §b.13; NFR-REP-01 (report per fase critica); L5, L11, L18.
Dopo K9, quindi dopo K8: il report porta i contatori del gamut.
Fa: report `astro.post_report.v1` per operatore: parametri canonici, politica dei negativi e del gamut, contatori per canale (clipping basso e alto, negativi, fuori intervallo, gamut, pixel invalidi, `result_nonfinite`, rapporti indefiniti per canale nullo), stadio dei rapporti dichiarato (tabella di §10.10.1), bande dichiarate dell'ingresso e del riferimento, `FILTER` riportato (L18), approssimazione «parametri costanti» quando vengono da una proposta (L11), metodo di G-NOISE-NL e frazione fuori regime; resa testuale; `measure = merge_measure(ingressi, {})` (nessun codice proprio: `linearity.nonlinear` è derivato); `lin`, `unit`, grandezza conservata secondo L2; provenance con la trasformazione e la versione.
Test: T-M3K-RPT-01, T-M3K-INV-01 (parte `measure`), T-M3K-COL-01.

### K11. Job, registro, memoria, conformità — ~400 righe

ID: BASE-confini §3.1-§3.3; ADR-06 (emendamento di K0); L12.
Fa: costanti `*_operator_id` (dagli identificativi di K5) e una voce del registro per operatore nella stessa unità, così `tools/check_job_types.py` resta verde; scheletro comune del job per pixel (lettura verificata dell'ingresso dal nodo a monte o da file dichiarato, residenza secondo L12, scrittura di immagine con `VARIANCE`, `ASTRVSCP`, `CHANCOV`, `COVERAGE`, mappa di clipping nel formato di L5 e report con `write_files`); costruttore del job minimo e formati dei ruoli (FITS); stop prima di ogni prenotazione se il budget non basta (minimo − 1); nessun artefatto su errore.
Test: T-M3K-JOB-01, T-M3K-MEM-01, T-M3C-VAR-09 (parte «anche dopo export e rilettura»: portata d'uscita di curva per canale e asinh, ingressi `independent` e `marginal`, FITS scritto e riletto).
Rischio: il registro cambia (18 simboli): la suite di conformità e lo strumento di completezza dei tipi si rieseguono su tutte le voci.

### K12. Determinismo, percorsi CPU, DAG — ~250 righe

ID: F-POST-02.a (undo e redo ripristinano il dato); F-PRJ-03 (invalidazione selettiva, §7.12 invarianti 1, 2, 8, 11); ADR-07.a; L13.
Fa: bit-identità di campioni, varianza, blocco, maschera, mappa e report con `tile_rows` ∈ {1, 7, 64}, worker ∈ {1, 4}, percorsi `cpu_scalar` e `cpu_avx2` (L13) e dopo riapertura del progetto; cambio di `k` invalida il solo nodo asinh e i discendenti, non il bilanciamento a monte; undo e redo del cambio ripristinano l'artefatto con lo stesso digest; per ogni operatore la funzione pura di OK3, con i parametri letti dalla descrizione congelata del nodo, riproduce bit a bit l'artefatto del job (replay di `T` di M3.n).
Test: T-M3K-DET-01, T-M3K-PRJ-01.

### K13. Monte Carlo e misura fuori regime — ~350 righe, solo test

ID: G-NOISE-NL; ADR-17.b §b.12 (MC-lin); C-09 campo 9.
Fa: MC-lin di T-M3C-VAR-09 su curva per canale e asinh cromatico con blocco fra canali non nullo, statistiche per pixel e somme, criteri (A), (B), (C), potenza contro i due `V_0`, `K`, `P`, `t` e seed dal protocollo di K3; T-M3K-NNL-03 in classe S col protocollo di K3: violazioni `|e(δ)| > R₇ + τ_E` contate nel gruppo A (punti non derivabili, con potenza) e nel gruppo B (punti lisci di curvatura forte, controllo di coerenza); `K`, `P`, seme, `α/m` e regola `V = 0` dal protocollo (ADR-17.b §b.7, ultimo punto: «soglia fissata prima della misura»).
Test: T-M3C-VAR-09 (parte MC), T-M3K-NNL-03.

### K14. E2E dall'uscita dello stacking — ~250 righe, solo test

ID: M3.k; F-POST-06.a.1; ADR-10.
Fa: pila di M3.h su `FIX-SYN-STK-01` (fixture di M3.h) → bilanciamento → asinh → gamut → FITS con `VARIANCE`, `CHANCOV`, `COVERAGE`, `ASTRVSCP` riletto e confrontato con l'oracle; rapporti pre-gamut e stadio dichiarato nel report; facoltativo lo stesso percorso su uno stack di PUB-REG-01 (mono) come classe R senza verità, fuori dal gate.
Test: T-M3K-E2E-01.

### K15. Gate e verifica della mappa

Verifica di `tests/trace/M3k.tsv` (scheletro di K0, righe di §8 aggiunte dalle unità, righe dei 44 prerequisiti fuse per ID, ADR-09.b e D-09.b sui test statistici), run completi, record `docs/evidence/M3-k.md`, e due comandi di tracciabilità, uno per preset, entrambi con uscita 0 e «0 non coperti» (punto 32): `python3 -S tools/trace.py check --stage M3.k --map tests/trace/M3k.tsv --build-dir build/dev --ctest-junit tmp/dev-full-junit.xml` e `python3 -S tools/trace.py check --stage M3.k --map tests/trace/M3k.tsv --build-dir build/release --ctest-junit tmp/release-junit.xml` (`common()` di `tools/trace.py`, righe 224-230, esce senza `--ctest-junit` e `--build-dir`; junit dei due run del punto 1 del gate). `tools/check.sh --step trace` usa solo il junit `fast` ed è informativo. Passi meccanici Haiku.

## 7. Contratto scientifico (cosa le unità rendono verificabile)

Valido per K6, K7, K8, K9. Il testo normativo sarà in C-09 e nella parte colore di ADR-10; qui solo cosa le unità rendono verificabile.

| Aspetto | Regola |
|---|---|
| Natura | Trasformazione fotografica o di display, non una misura (C-09 campo 3). L'uscita con `lin = nonlinear` porta `linearity.nonlinear` e ogni misura la blocca con `require_measure_ready` se non accettata |
| Bilanciamento | `z_c = s_c x_c`, `s_c` finito e positivo; lineare; varianza `s_c² v_c`, blocco `s_c s_d c_cd`; fattori trattati come costanti (incertezza non propagata, limite dichiarato come `N` in ADR-17.a); riferimento nella provenance (L8) |
| Livelli e curva | Formule di L1; monotone non decrescenti; `f'` dichiarata ovunque, derivata unilaterale di modulo maggiore nei punti non derivabili (ADR-17.b §b.7); clipping segnalato (L5), mai silenzioso |
| Asinh | `f(k, u) = asinh(k u)/asinh(k)` per `k > 0`, `f(0, u) = u`; normalizzazione `u_c = (x_c − s_c)/a` dichiarata; `I = Σ w_d u_d`, pesi dichiarati (L8); `C' = g(I) u`, `x = kI`, `g(I) = h(x)/h(k)` con `h(x) = asinh(x)/x`, `h(0) = 1` dal limite registrato, mai `0/0` (sequenza di operazioni di K2 e L7, che l'oracle E riesegue) |
| Monotonicità | Mappa di luminanza `I ↦ Σ w_d C'_d = f(k, I)` strettamente crescente per `k ≥ 0`; per canale sull'ortante non negativo con `w ≥ 0` (derivazione in K2, §6); con negativi in altri canali non garantita, dichiarata. In virgola mobile: uscite ordinate quando gli ingressi distano più del doppio del bound diviso la pendenza minima (criterio di K2) |
| Rapporti | Riferimento `r_c = x_c − s_c` (ingresso del nodo dopo offset e bilanciamento, §10.10.1). `C'_c/C'_d = r_c/r_d` per `r_d ≠ 0` su tutto il dominio valido pre-gamut, entro `((1+u)³(1+u_out))/((1−u)³(1−u_out)) − 1` relativo (sottrazione e divisione della normalizzazione, prodotto per lo stesso `g` arrotondato, arrotondamento d'uscita, per ciascun canale; `g` si cancella; `u_out = 2⁻²⁴` per f32, `≈ 1,19·10⁻⁷`); vale per uscite normali, sotto il minimo normale vale la regola di rappresentabilità di ADR-07.a; canale nullo: rapporto indefinito e dichiarato nel report |
| Negativi | Una delle politiche di §10.10.1 (L3), registrata; clipping a zero vietato |
| `k` | `k = 0` caso legale identità; `k < 0` o non finito → stop; `k` piccolo con approssimazione versionata e bound (L7), mai come sostituzione dopo errore |
| Gamut | Stadio separato, politica dichiarata (L4) con Jacobiano, portata e bit per politica, registrato come trasformazione di visualizzazione; i rapporti si verificano prima |
| Varianza | Jacobiano per pixel (ADR-17.b §b.7); copiare la varianza lineare vietato; `variance_scope` invariato per ogni Jacobiano diagonale (operatori per canale, asinh `mono`, asinh `k = 0`, gamut `clip_per_channel`), `marginal` per il mescolamento (asinh `rgb` con `k > 0`, gamut `scale_common`); blocco fra canali presente sull'uscita di chi mescola; varianza assente in ingresso → assente in uscita, mai inventata; portata assente con varianza presente secondo L17, mai un valore di comodo |
| Maschere | Operatori diagonali: bit per pixel e per piano invariati (unione di ADR-03.a riga 49). Mescolamento: unione dei bit dei tre piani su ogni piano d'uscita (L15). `coverage` copiata dagli operatori diagonali, regola di L15 per il mescolamento. `demosaic` copiato dai diagonali, tolto dal mescolamento (ADR-03.b §b.3) |
| G-NOISE-NL | Metodo dichiarato nel nodo prima dell'esecuzione (`jacobian_first_order` per le trasformazioni del prodotto); esiti tipizzati di L10; regime del primo ordine verificato per pixel con la soglia di C-09; G-NOISE-L letto come artefatto dell'antenato lineare (punti 23, 27) |
| Errore | Stop tipizzati con valori nel contesto prima di ogni lettura di campioni (parametri, ammissione, layout, bande, portata). Eccezione dichiarata: gli stop che dipendono dai dati (politica `reject` dei negativi e del fuori intervallo, L3) arrivano dopo la lettura dei campioni e prima di ogni scrittura, con il conteggio. «Pixel negativo» (L3): per l'asinh un pixel con almeno una componente `u_c < 0` (con `w ≥ 0` comprende `I < 0`, ed è il confine dell'ortante su cui la monotonicità per canale è dimostrata); per livelli e curva il campione del proprio canale sotto il black point. Nessun nodo, nessun percorso alternativo, nessun artefatto; un controllo fallito non passa ad altra politica |
| Riproducibilità | Valutazione con ordine fisso; bit-identità con qualsiasi `tile_rows`, worker, percorso CPU (L13) e dopo riapertura; nessun seed nel prodotto |

## 8. Test e misure

Test già in `docs/test-matrix.md` assegnati a M3.k (`grep -n "M3.k" docs/test-matrix.md`): T-M3C-VAR-09 (riga 233) → K4b (oracle), K6 e K7 (codice), K11 (portata dopo export e rilettura, ingressi `independent` e `marginal`), K13 (MC); T-M3C-VAR-11 (riga 235, parte M3.k) → K5 (ammissione) e K6 (uscita della curva per canale: `marginal` senza blocco → uscita senza blocco e nessuno zero; `independent` senza blocco → blocco presente e nullo; ADR-17.b §b.12, riga 410). Nessun'altra riga della matrice cita M3.k o C-09. ADR-03.b §b.3 e §b.13 assegnano a «C-09 in M3.k» la verifica della validità di `demosaic` e di `samples.interpolated`: coperta da T-M3K-INV-01 (gli operatori di M3.k non stimano da più posizioni, quindi non aggiungono `samples.interpolated`, e lo conservano).

**Da aggiungere alla matrice** (etichette di lavoro; criteri e classi fissati in C-09 campo 9 in K2, prima della misura):

| ID | Verifica | Classe (ADR-09.b §b.3) | Unità |
|---|---|---|---|
| T-M3K-C09-01 | Valori dell'asinh cromatico contro il riferimento indipendente di K4b, per ogni `k` della fixture, su cuneo e carta colore, con negativi nel dominio reale | E (bound del prodotto + bound del riferimento, L6) | K7 |
| T-M3K-C09-02 | `k = 0`: identità analitica; con `s = 0`, `a = 1` campioni, varianza, blocco e maschera bit-identici; per ogni `s` e `a` portata invariata e Jacobiano `Id/a`; su `mono` portata invariata e nessun blocco; linearità d'uscita secondo L2 | B | K7 |
| T-M3K-C09-03 | Parametri fuori dominio (`k < 0`, NaN, ±Inf, `0 < k < k_min`, `k > k_max`, `a ≤ 0`, pesi e fattori non validi, punti della curva non monotoni, politiche assenti): stop con 0 calcoli (contatore del `fault_injector`); T-FBK-01 parte M3.k | B | K5, K7 |
| T-M3K-C09-04 | Rapporti conservati pre-gamut su tutto il dominio valido (carta colore, stelle, `I < 0`, `I = 0` su vettore non nullo); canale nullo dichiarato indefinito; per l'asinh per canale l'oracle mostra la non conservazione e il contratto la dichiara | E, B | K7 |
| T-M3K-C09-05 | Monotonicità: mappa di luminanza; per canale sull'ortante non negativo; livelli e curva; cuneo denso col criterio di K2 | E, B | K6, K7 |
| T-M3K-C09-06 | Politiche dei negativi: dominio reale, shift dichiarato, rifiuto (stop con conteggio); nessun clipping a zero | B | K7 |
| T-M3K-C09-07 | Fuori intervallo e gamut: politiche di livelli, curva e asinh (intervallo dichiarato, `pass` e `reject` secondo L3), contatori, mappa di clipping, rapporti dopo il gamut alterati o conservati secondo la politica, componenti negative di `scale_common` secondo L4 | B, E | K6, K7, K8 |
| T-M3K-C09-08 | Livelli e curva: valori e derivata contro l'oracle; clipping a black e white point segnalato | E | K6 |
| T-M3K-C09-09 | Bilanciamento: valori contro il prodotto esatto in `__float128` (intervallo della regola I più mezzo ulp d'uscita, §8 «Tolleranze»; zero con fattori dyadic), varianza, blocco, `demosaic` copiato, unità invariata; bande (L18): `input_bands` assente → `invalid_input`, `post.param.input_bands`; fuori da `{instrument_rgb}` → `unsupported`, `post.band_unsupported`; bande del riferimento diverse da `input_bands` → `incompatible`, `post.band_mismatch`; 0 calcoli in ogni caso; `factors_source` assente o diverso da `declared` → `invalid_input`, `post.param.factors_source`, 0 calcoli; `FILTER` presente, assente o di banda stretta non cambia l'esito ed è riportato nella provenance | E, B | K5 (bande, `factors_source`), K6 |
| T-M3K-CMA-01 | `asinh`, `exp`, `sinh`, `asin` di CORE-MATH: risultato bit-identico fra la build con FMA hardware e quella con la `fma()` software, sui casi difficili dichiarati dalla libreria e su un campione con seme fisso | B | K2 |
| T-M3K-CMA-02 | Ambiente FP dopo ogni chiamata alle quattro funzioni: modo di arrotondamento e maschere di MXCSR invariati; nessuno stop `cpu.fp_mode` in una sequenza di chiamate | B | K2 |
| T-M3K-LUM-01 | Luminanza (OK5): valori contro la somma esatta dell'oracle (regola I), pesi non validi secondo L8 → stop con 0 calcoli, pixel con un piano invalido → NaN e unione dei bit; l'`I` dell'asinh coincide bit a bit con la funzione applicata a `u` | E, B | K7 |
| T-M3K-HST-01 | Proposta dell'istogram stretch (se L11 è A): black e white point = percentili dichiarati di un istogramma sintetico con verità esatta; pixel invalidi esclusi; proposta scritta nella ricetta e nodo con soli parametri dichiarati | B | K5 |
| T-M3K-INV-01 | Propagazione di bit, `coverage`, `demosaic`, `measure`, `lin`, `unit`, grandezza conservata, metadati in ADU (L19) e WCS per ogni operatore e politica; portata e blocco per Jacobiano diagonale o non diagonale (asinh `mono`, `k = 0`, gamut); portata assente in ingresso secondo L17, 0 calcoli se è uno stop | B | K5, K6, K7, K8, K10 |
| T-M3K-OPS-01 | Righe della tabella delle operazioni × fase × linearità × layout; T-M2R1-05 e T-M3A-TYP-18 rieseguiti | B | K5 |
| T-M3K-DSC-01 | Ricetta, nodo, chiave e versione per ogni operatore; parametro cambiato cambia la chiave | B | K5 |
| T-M3K-ROW-01 | Righe d'uscita = `J_p` × riga d'ingresso (composizione di M3.g G7) contro l'oracle denso, gamut compreso; pullback di un'apertura attraverso l'immagine non lineare; ingresso senza righe → `unsupported`, `var.marginal_input` | E, B | K9 |
| T-M3K-NNL-01 | Esiti di G-NOISE-NL: trasformazione del prodotto, non lineare importato, varianza assente, portata ignota, esito di G-NOISE-L assente, `not_evaluable` (ingresso `marginal` senza l'unità di M3.h) o non `consistent` sull'antenato lineare | B | K9 |
| T-M3K-NNL-02 | Regime del primo ordine: pixel segnalati contro il bound calcolato dall'oracle (ginocchio dei livelli, raccordi della curva, `k` grande); mappa per pixel e frazione fuori regime restituite dalla funzione (OK4) | E, B | K9 |
| T-M3K-NNL-03 | Errore del primo ordine sui pixel segnalati contro il resto dichiarato sul dominio `±7σ` più il margine E: violazioni contate, `α = 10⁻³` con Bonferroni su 2 gruppi, regola `V = 0`, potenza ≥ 1 − 10⁻⁶ sui punti non derivabili, controllo di coerenza sui punti lisci (protocollo di K3, L10) | S | K13 |
| T-M3K-COL-01 | Stadio cotto e riferimento dei rapporti nella provenance e nel report per ogni combinazione di bilanciamento, asinh e gamut (ADR-10) | B | K8, K10 |
| T-M3K-RPT-01 | Report completo, campo per campo, contro l'oracle; indipendente dai blocchi | B, E | K10 |
| T-M3K-JOB-01 | Suite di conformità T-M3BASE-01…23 su ogni voce nuova del registro (T-M3BASE-23: OB-20, `docs/test-matrix.md` riga 314); `tools/check_job_types.py` verde | B | K11 |
| T-M3K-MEM-01 | Piano di memoria: minimo − 1 → stop prima di ogni prenotazione; minimo → esecuzione | B | K11 |
| T-M3K-DET-01 | Bit-identità con `tile_rows`, worker, percorsi CPU e dopo riapertura; funzione pura di OK3 con i parametri congelati del nodo uguale bit a bit all'artefatto del job | B | K12 |
| T-M3K-PRJ-01 | Invalidazione selettiva dopo il cambio di `k`; undo e redo ripristinano l'artefatto (stesso digest) | B | K12 |
| T-M3K-E2E-01 | Stack sintetico → bilanciamento → asinh → gamut → FITS riletto contro l'oracle | B, E | K14 |

**Tabella ID → test → unità** (base della mappa `tests/trace/M3k.tsv`: scheletro in K0, righe alla chiusura di ogni unità, verifica in K15):

| ID | Test | Unità |
|---|---|---|
| F-POST-02.a | T-M3K-C09-05, 07, 08, T-M3K-HST-01 (se L11 è A; con L11 C rinvio in §14), T-M3K-INV-01, T-M3K-OPS-01, T-M3K-DSC-01, T-M3K-RPT-01, T-M3K-JOB-01, T-M3K-MEM-01, T-M3K-DET-01, T-M3K-PRJ-01, T-M3C-VAR-09, T-M3C-VAR-11 | K5, K6, K10, K11, K12 |
| F-POST-04.a | T-M3K-C09-09 (bande comprese), T-M3K-INV-01, T-M3K-OPS-01, T-M3K-DSC-01, T-M3K-COL-01, T-M3K-JOB-01 | K5, K6, K10, K11 |
| F-POST-06.a.1 | T-M3K-C09-01, 02, 03, 04, 05, 06, 07, T-M3K-LUM-01, T-M3K-INV-01, T-M3C-VAR-09, T-M3C-VAR-11, T-M3K-E2E-01 | K5, K7, K8, K13, K14 |
| G-NOISE-NL | T-M3K-NNL-01, 02, 03, T-M3K-ROW-01, T-M3C-VAR-09 | K9, K13 |
| C-09 | T-M3K-C09-01…09, T-M3K-CMA-01, T-M3K-CMA-02, T-M3K-LUM-01, T-M3C-VAR-09 | K2 (testo, CMA-01, CMA-02), K6, K7, K8 |
| ADR-10 | T-M3K-COL-01, T-M3K-C09-04, T-M3K-C09-07, T-M3K-C09-09 (bande), più i test della parte WCS dalla mappa di M3.g (T-M3G-WCS-01…04 nella bozza di M3.g), in una sola riga | K1, K6, K8, K10 |
| ADR-09.b | righe fuse delle mappe di M3.a…M3.h più T-M3K-CMA-01 (fonte del bound in ulp, §b.9), T-M3C-VAR-09 (MC) e T-M3-ADR09-01 (protocollo di K3) | K2, K3, K13 |
| D-09.b | righe fuse delle mappe precedenti più T-M3C-VAR-09 (MC) e T-M3-ADR09-01 | K3, K13 |
| M3.k | aggregato | K15 |
| Altri 40 ID a stadio M3 della chiusura (§2: i 44 meno ADR-09.b, D-09.b, ADR-10, C-09, che hanno la loro riga) | una riga per ID, fusa dalle righe di `tests/trace/M3a.tsv`, `M3b.tsv` e delle mappe di M3.c…M3.h | ogni unità aggiunge le proprie; K15 verifica |

- **Fixture**: `FIX-SYN-POST-01` (K4a), oracle di K4b; `FIX-SYN-STK-01` di M3.h per l'E2E (K14). Verità analitica nel test, non col codice del prodotto.
- **Tolleranze**: zero dove l'oracle verifica esatta ogni operazione (bilanciamento con fattori dyadic, `k = 0`); regola I (ADR-17.b §b.10) più l'allargamento `[1 − 2·k_ulp·u, 1 + 2·k_ulp·u]` di ADR-09.b §b.3 per `asinh`, con `k_ulp = 0,5` (CORE-MATH, correttamente arrotondata, punto 42; simbolo distinto dal parametro `k` dello stretch), più il bound del riferimento indipendente (L6); MC-lin di ADR-17.b §b.12 per la varianza; `α = 10⁻³` per test con Bonferroni; `K`, `P`, `t` e seed nel protocollo di K3.
- **Bilanciamento con uscita f32** (derivazione verificata con `python3 -S` in frazioni, `tmp/m3k-num/num.py` del worktree del piano): campione f32 per fattore f64, prodotto in f64 e poi arrotondato a f32, quindi due arrotondamenti. Il doppio arrotondamento può superare mezzo ulp f32 del prodotto esatto (esempio trovato: `x = 0x1.a779f6p+0`, `s = 0x1.3583a9aa3c37bp-1`, prodotto esatto `1 + 2⁻²⁴ + 0,99993·2⁻⁵³`, errore `0,5000000009` ulp, diverso dall'arrotondamento corretto). Tolleranza: l'uscita sta nell'intervallo `[p(1−u) − ½ulp₃₂, p(1+u) + ½ulp₃₂]` (regola I più mezzo ulp f32), con `p` prodotto esatto calcolato dall'oracle in `__float128` (24 + 53 = 77 bit di significando ≤ 113: esatto; in `long double`, 64 bit, non lo sarebbe); 0 violazioni su 2·10⁵ casi. Con uscita f64 basta la regola I.
- **Rapporti dell'asinh**: bound di §7 (`≈ 1,19·10⁻⁷` relativo con uscita f32), verificato in simulazione su 2·10⁴ casi (massimo osservato `1,10·10⁻⁷`).
- **Dati reali**: nessuno richiesto (`plans/M3.md`). La conservazione dei rapporti è un fatto matematico verificabile solo su verità nota: un dato reale non aggiunge prova.

## 9. Lacune dei contratti

Il piano non le decide. Fatti, opzioni e raccomandazione in `docs/decisions/M3k-lacune.md`; le decide il coordinatore in K0, e ciascuna blocca l'unità indicata (gli emendamenti di K0 aspettano L2, L4, L5, L6, L9, L12 e L17; di L6 resta solo il riferimento, per la deviazione R-B da ADR-09.b: l'emendamento di ADR-07.a è deciso dal coordinatore, punto 42).

- **L1** — formulazione P0 di livelli e curva (C-09 campo 1 non dà le formule; ADR-09.b riga k nomina solo l'asinh): livelli affini e curva monotona a cubiche di Hermite. Prima di K2.
- **L2** — linearità, unità, grandezza conservata e portata della varianza dell'uscita come funzione dei soli parametri (livelli senza clipping, `k = 0`, `mono`, bilanciamento). Prima di K0 (emendamento di ADR-17.b §b.7) e K2.
- **L3** — politiche dei negativi e del fuori intervallo, anche per l'asinh (intervallo dichiarato); definizione del pixel negativo; il «mascheramento» di §10.10.1 richiederebbe un bit nuovo. Prima di K2.
- **L4** — gamut in M3.k: che cosa è, chi lo applica, quali politiche, con Jacobiano, portata, bit e componenti negative per politica. Prima di K0 (emendamento di ADR-17.b §b.7-§b.8) e K2.
- **L5** — segnalazione del clipping (contatori, mappa per ruolo o bit; formato di `clip_map`) e varianza dei pixel clippati. Prima di K0 (ADR-06, `clip_map`) e K2.
- **L6** — valutazione diretta per pixel e `asinh` di CORE-MATH in `third_party/core-math/` (A1, con `exp`, `sinh`, `asin`; `pow` e `atan2` esclusi): deciso dal coordinatore, punto 42; adozione e test in K2, emendamento di ADR-07.a in K0. Resta aperto il riferimento indipendente con bound proprio (R-A in `long double` o R-B in `__float128`): prima di K0 (deviazione da ADR-09.b se R-B) e di K2.
- **L7** — `k` piccolo e grande: formulazione senza `k²`, soglia `x_s` di `h'`, `k_max` e `U_max` da tutti gli intermedi. Prima di K2.
- **L8** — pesi della luminanza, shift e scala, fattori del bilanciamento: dichiarazione, vincoli, riferimento. Prima di K2.
- **L9** — righe della tabella delle operazioni: fasi, linearità e layout ammessi (gamut anche su `linear`); ingressi importati; mono per l'asinh. Prima di K0.
- **L10** — contenuto ed esiti di G-NOISE-NL; antenato lineare e provenienza di G-NOISE-L (deciso dal coordinatore, punti 23 e 27); soglia della misura fuori regime (classe S, dominio `±7σ`, protocollo in K3); dove sta il modello empirico per trasformazione ignota. Prima di K2.
- **L11** — parametri ricavati dai dati (istogram stretch, black point dal fondo): proposta congelata con test, o rinvio registrato. Prima di K2.
- **L12** — granularità di nodi e job; residenza intera o a blocchi. Prima di K0 (ADR-06) e K5.
- **L13** — percorsi SIMD con funzioni trascendenti (ADR-07.a); la funzione chiamata per corsia è l'`asinh` di CORE-MATH (punto 42). Prima di K5.
- **L14** — parte colore di ADR-10: perimetro e forma del file con la parte WCS di M3.g. Prima di K1.
- **L15** — bit di invalidità e coverage nel mescolamento dei canali. Prima di K2.
- **L16** — riconciliazione dell'ingresso con la bozza di M3.h (fase; tipi assenti dal codice: chiusa dal punto 1 del coordinatore). Prima di K5.
- **L17** — ingresso con varianza e portata assente (import, punto 16). Prima di K0 (se B, emendamento) e K2.
- **L18** — bande dell'ingresso del bilanciamento come parametro dichiarato della ricetta, senza default; `FILTER` solo riportato (F-POST-04, ADR-10). Prima di K1 e K2.
- **L19** — metadati in ADU dopo un cambio di unità. Prima di K2.

## 10. Gate M3.k

Criterio di uscita (`plans/M3.md` riga 83; §21.5 riga 2693; C-09 campo 9 da K2; registro G-NOISE-NL): **monotonicità; `k = 0` identità; negativi, fuori range, gamut; rapporti conservati nel dominio pre-gamut; rumore non lineare col metodo scelto prima dell'esecuzione**. Verificabile così:

1. Un solo run completo, sullo stesso commit, di `ctest --preset dev-full` (sanitizer, slow compresi) e di `release`, ogni test del preset passato. Rilancio del singolo test = diagnosi, non PASS.
2. Test del gate: T-M3K-C09-05 (monotonicità); T-M3K-C09-02 (`k = 0`); T-M3K-C09-06 (negativi); T-M3K-C09-07 (fuori intervallo e gamut); T-M3K-C09-04 (rapporti pre-gamut); T-M3K-NNL-01, T-M3K-NNL-02, T-M3K-NNL-03 e T-M3C-VAR-09 (G-NOISE-NL).
3. Tutti gli altri test di §8 passati (T-M3K-CMA-01 e T-M3K-CMA-02 compresi), T-M3K-NNL-03 col protocollo preregistrato di K3 (classe S, L10); parte M3.k di T-M3C-VAR-11 verde.
4. Riesecuzioni: T-M2R1-05 e T-M3A-TYP-18 dopo le righe nuove della tabella delle operazioni; suite di conformità su tutte le voci; T-M2F-02, fuzz breve sotto ASan/UBSan e T-M2R5-05 dopo l'adozione di CORE-MATH (`plans/M3.md` riga 67, punto 42).
5. T-FBK-01 parte M3.k (T-M3K-C09-03, T-M3K-C09-06 rifiuto, ammissione di T-M3C-VAR-11): ogni guasto si inietta sul percorso del prodotto e nessun percorso alternativo parte (nessuna politica di negativi o di gamut sostitutiva, nessuna varianza diagonale al posto del blocco assente).
6. Due comandi, uno per preset, coi junit dei due run del punto 1, entrambi con uscita 0 e «0 non coperti» (punti 9 e 32): `python3 -S tools/trace.py check --stage M3.k --map tests/trace/M3k.tsv --build-dir build/dev --ctest-junit tmp/dev-full-junit.xml` e `python3 -S tools/trace.py check --stage M3.k --map tests/trace/M3k.tsv --build-dir build/release --ctest-junit tmp/release-junit.xml`; `tools/check.sh --step trace` (solo junit `fast`) è informativo; protocollo `M3k-protocollo.md` committato prima del primo record di misura (T-M3-ADR09-01).
7. Review PASS per ogni unità (tetto 2 giri); build pulita dev e release.

Nessun dato pubblico è richiesto dal gate di M3.k; la slice resta comunque dietro il Gate M3.h, che ha i suoi.

Ogni dichiarazione di chiusura cita comando, commit, passati/totali, elenco dei non passati.

## 11. Evidenza

`docs/evidence/M3k-K<n>.md` per unità e `docs/evidence/M3-k.md` per il gate: comando, commit, versioni (compilatore, versione della glibc, commit fissato di CORE-MATH, punto 42), ambiente (CPU, RAM, preset, worker, percorso SIMD), esito, limiti. `K`, `P` e seed dal protocollo preregistrato. Blocchi evidenza rigenerati con `tools/evidence.py`.

## 12. Rollback e rischi

- Rollback: ogni unità è un commit coerente. Gli operatori sono nuovi: toglierli non cambia artefatti esistenti.
- **Confini condivisi toccati** (dichiarati, da rivedere con `codegraph impact` prima del codice):
  - `operations.hpp` e `operations.cpp` (K5, dopo H3 di M3.h e prima di M3.j, M3.i, M3.l, M3.m: punti 36 e 45): valori nuovi di `operation_kind` e casi di `blocked_code` e `to_string` (switch esaustivi); 14 simboli toccati da `require_operation_allowed`; righe esistenti invariate; `process_state` invariato (il layout si controlla nella validazione della ricetta); T-M2R1-05, T-M3A-TYP-18 e i test elencati in K5 rieseguiti.
  - `tools/check.sh` (K0): una voce nel ciclo `step_trace` (riga 150), come le altre slice; nessun cambio del passo.
  - `third_party/core-math/` e il suo target (K2): componente nuovo del core, registrato in `U12-third-party.md`; consumatore anche M3.q (Q6t, OK9).
  - Registro dei tipi (K11): voci nuove; `test_conformance`, `test_conformance_gaps`, `conformance_network` e lo strumento di completezza rieseguiti; nessun tipo esistente cambia.
  - Bit di invalidità e campi di `image`: **nessun cambio** se L3 e L5 seguono le raccomandazioni. Un bit nuovo (mascheramento dei negativi o clipping come bit) cambierebbe `invalid_reason`, la regola dei bit riservati in lettura, `validate_image`, lettore e scrittore FITS: T-M2A-08 e T-M3A-TYP-* da rieseguire e versione delle chiavi dei nodi di tutti gli operatori che pubblicano immagini. È il motivo delle raccomandazioni.
  - `fits_block_source` (L12): se M3.d e M3.g non estendono la lettura a blocchi a `COVERAGE` e `CHANCOV`, M3.k non la estende (sarebbe un cambio di confine della lettura degli input): residenza intera.
- **Bound di `asinh`**: la fonte è CORE-MATH, correttamente arrotondata, `k_ulp = 0,5` (punto 42), con l'emendamento di ADR-07.a riga 14 in K0. Se T-M3K-CMA-01 o T-M3K-CMA-02 falliscono (risultato diverso fra FMA hardware e `fma()` software, ambiente FP toccato), K2 non chiude e i K5…K14 che chiamano `asinh` restano bloccati: nessun ripiego sulla `asinh` della glibc; si torna al coordinatore. Non si alza la tolleranza a posteriori.
- **Regime del primo ordine**: vicino al ginocchio dei livelli e ai raccordi della curva il Jacobiano non ha bound (ADR-17.b §b.13); G-NOISE-NL lo segnala per pixel, K13 misura l'errore contro il resto dichiarato su `±7σ` col protocollo S di K3 (L10). Un consumatore (M3.l) che ignorasse la segnalazione userebbe una varianza sbagliata: l'esito tipizzato serve a impedirlo.
- **Varianza 0 sui pixel clippati** (ADR-17.b §b.7, `f' = 0`): un denoise a valle li tratterebbe come senza rumore; L5 raccomanda di segnalarli.
- **Interfacce di M3.c, M3.d, M3.e, M3.g, M3.h non ancora scritte**: senza il blocco fra canali l'asinh cromatico su `rgb` `marginal` si ferma (`var.channel_covariance_absent`), non ripiega sulla diagonale; senza il tipo «riga» di M3.d e G7 di M3.g K9 non espone le righe e il gate resta aperto; senza H7c/H9s di M3.h G-NOISE-NL sulla pila dà `not_evaluable` (punto 23), e il ramo non lineare di M3.l non parte.
- **Metadati in ADU** (L19): copiati su un'immagine `dimensionless` diventerebbero soglie sbagliate a valle (per esempio `saturated`, ADR-03.a riga 33).
- **Ordine delle strategie**: i template T-A e T-B (righe 1737-1738) mettono il fondo comune prima del bilanciamento, ma M3.i viene dopo M3.k nella catena. M3.k si verifica senza fondo; la composizione si verifica in M3.r.
- Una funzione P0 mancante blocca la milestone: nessun operatore, nessuna politica dichiarata e nessuna parte del report si declassa a P1.

## 13. Divergenze registro e riepiloghi

Il registro (appendice D) vince.

- **ADR-09.b riga k** (riga 41) nomina come formulazione P0 della famiglia solo l'asinh cromatico; F-POST-02.a e F-POST-04.a sono nella stessa slice e C-09 campo 1 rinvia a «formule proprie» di curve e livelli, non date. Proposta in L1: le formule le scrive C-09; sono trasformazioni diverse, non metodi alternativi dello stesso stimando, quindi non violano la regola della formulazione unica (ADR-09.b §b.1).
- **LUT** (C-09 campi 6, 8, 11) contro valutazione diretta: valutazione diretta per pixel nel core (L6 A1, deciso dal coordinatore, punto 42); la LUT resta un'ottimizzazione del display (M7, §14).
- **ADR-03.b §b.13** affida a «C-09 in M3.k» la verifica che «resampling e convoluzione aggiungano `samples.interpolated`»: M3.k non ha convoluzione né resampling. Si verifica che gli operatori di M3.k conservino il codice e non lo aggiungano (T-M3K-INV-01).
- **§21.5** dice «rapporti globali nel dominio dichiarato», `plans/M3.md` «nel dominio pre-gamut»: stesso contenuto (§10.10.1, riferimento dopo offset e bilanciamento, prima del gamut). Seguito §10.10.1.
- **F-POST-04** chiede «gestione coerente dei profili colore di visualizzazione ed export»: in M3.k solo la regola (ADR-10, K1) e la dichiarazione dello stadio; il profilo incorporato è di C-10.b (M3.s), il display di F-POST-01 (M4.a). Registrato in §14.
- **G-NOISE-NL e modello empirico**: §11.11 riga 1985 mette «trasformazione ignota → modello empirico e confidenza ridotta» nella configurazione del denoise; la riga di M3.l di `plans/M3.md` la mette in M3.l. Proposta in L10: M3.k classifica, M3.l stima.
- **T-M3C-VAR-09** (matrice riga 233): «Oracle: bound di C-09». Il bound lo scrive K2; la matrice resta com'è.
- **Tipi dell'ingresso**: `variance_scope` e `ASTRVSCP` vengono da M3.c (punto 1), `demosaic`, `channel_covariance` e `CHANCOV` da M3.d; la bozza attuale di M3.h (riga 45) li dice assenti dal codice, coerente. Resta in L16 solo la fase della pila.
- **ADR-17.b §b.12** fissa il dominio di `Δ_max` a `|δFc| ≤ 7` deviazioni standard; con `C·K·P` grande la probabilità ≥ 1 − 10⁻⁶ richiede `t > 7` (K3): l'emendamento di K0, punto (2), lo chiarisce come minimo (elencato anche in §4).
- **`plans/M3.md` riga 67** dice che gli algoritmi astronomici, asinh compreso, sono scritti dal progetto, e la tabella delle dipendenze esterne non elenca CORE-MATH: l'algoritmo dello stretch resta del progetto (C-09, K7); da CORE-MATH vengono solo le funzioni elementari binary64 (punto 42). Riga della tabella da aggiungere dal coordinatore.
- **ADR-09.b riga C-09** (riga 132) chiede il riferimento in `long double`: il prodotto esatto del bilanciamento (77 bit) non vi è rappresentabile; l'oracle lo calcola in `__float128` (K4b) e il riferimento di `asinh` segue L6 (R-A in `long double`, R-B in `__float128`): deviazione dichiarata in K0, punto (2), e in §4.

## 14. Rinvii

| Cosa | Verso | ID che lo verifica |
|---|---|---|
| GUI di curve, bilanciamento, asinh | M4.f | F-POST-02.b, F-POST-04.b, F-POST-06.a.2 |
| Primitiva di display e STF | M4.a | F-POST-01 |
| GHS e stretch evoluto | M6.i | F-POST-06.b |
| Applicazione con maschera, protezione stelle, maschera di luminanza | M3.j | F-POST-08.a.1, C-11 |
| Fattori di colore da stelle e catalogo, passati al bilanciamento | M3.q | F-POST-05.a.1, C-16 |
| Sorgente `color_node` dei fattori del bilanciamento (lettura a runtime di `astro.color_factors.v1`, OK6) | M3.q (Q9b) | F-POST-05.a.1 (T-M3Q-BAL-01) |
| Modello empirico del rumore per trasformazione ignota | M3.l | F-POST-09.a.1 (P-NOISE-NL), C-12 |
| Profilo ICC nel TIFF, export fotografico cotto, quantizzazione | M3.s | NFR-EXP-01.b, C-10.b |
| Composizione con il fondo nei template T-A, T-B, T0 | M3.r | F-ANA-03.a, C-17 |
| LUT e GPU per il display | M7 | ADR-07.b |
| Asinh per canale come percorso di visualizzazione dichiarato (§10.10.1 riga 1514) | M4.a | F-POST-01 |
| Asinh con `k` diverso per canale, con motivazione e test di tinta (§10.10.1 riga 1516) | M6.i | F-POST-06.b |
| Istogram stretch con proposta dai dati, solo se L11 è C | M3.r | F-ANA-01.a |
| Bande diverse dall'RGB dello strumento (catalogo, banda stretta), secondo L18 | M3.q | F-POST-05.a.1, C-16 |

## 15. Chiusura

Stato del gate: aperto. Alternative scartate: nessuna in questo piano; le scelte aperte sono in L1…L19.

## 16. Prossimo comando

`python3 -S tools/trace.py ids --stage M3.k`; poi `git status --short --branch` e `codegraph sync`. Primo passo: K0, dopo le unità di documenti di M3.c…M3.h sugli stessi contratti (decisioni su L1…L19, a partire da L2, L4, L5, L6 per il riferimento, L9, L12 e L17 (se B) che bloccano gli emendamenti, scheletro della mappa e riga di `tools/check.sh`), poi K1 (L14, L18) e K2 in delega su Opus (contratto e adozione di CORE-MATH, punto 42); K3 e K4a dopo il PASS di K2, K4b dopo K4a. Primo test rosso, dopo K4b: T-M3K-C09-03, `k = −1` → `invalid_input`, `post.param.k`, con 0 calcoli.
