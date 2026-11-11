# ExecPlan M3.c: calibrazione flessibile, otto combinazioni, omissioni pianificate

Stato: **PLANNED** (bozza per il coordinatore, correzioni dei giri 1 e 2 di review; esito in `docs/decisions/M3c-lacune.md`, «Review del piano»; aggiunte del coordinatore dell'11/11/2026 dalle decisioni sulle interfacce fra le slice: unità C4v, punto 15 in C6, C12 con L6 decisa). Convenzione: `PLANS.md`. Piano madre: `plans/M3.md` (riga 77 della slice M3.c, «Base comune», «Questioni aperte», «Dati pubblici e blocchi», limiti ereditati a riga 19). Modello di formato: `plans/M3b.md`. Lacune e domande: `docs/decisions/M3c-lacune.md` (L1…L14, decise dal coordinatore l'11/11/2026, sezione «Decisioni del coordinatore»; C0a le traduce negli emendamenti). Dove il testo sotto dice «secondo Ln» o «se Ln sceglie», vale l'opzione di quella sezione.

## 1. Ambito

Perimetro dal registro (`python3 -S tools/trace.py ids --stage M3.c`): F-CAL-02, F-CAL-02.b, F-CAL-03, F-CAL-03.b, F-CAL-04, F-CAL-06, F-CAL-06.b e la consegna M3.c. Testo di accettazione nel piano attivo `ASTRO_POSTPROCESSING_PLAN_v2.2.1.md`:

- F-CAL-02 (riga 1841): otto combinazioni, dark-flat e master tipizzati; nessuna doppia sottrazione; omissioni e correzioni parziali scelte prima dell'esecuzione; prerequisito perso dopo la scelta → arresto senza sostituzione; T-CAL-08.
- F-CAL-03 (riga 1842): flat mono, CFA e per filtro; divisione solo nel dominio additivo ammesso; pixel quasi nulli o invalidi mascherati, mai divisi per epsilon; fattori di normalizzazione conservati; la preparazione non dipende dalla calibrazione del light.
- F-CAL-04 (riga 1843): rileva hot, dead e pixel anomali; usa una bad pixel map; comportamento ai bordi definito; la maschera si propaga a stacking e post-processing.
- F-CAL-06 (riga 1845): varianza, pesi, maschere e coverage dalla calibrazione allo stack; covarianza light/flat e master condivisi; nessuna sostituzione di un modello fallito.
- Uscita §21.5 (riga 2685): T-CAL-08; nessuna doppia sottrazione; varianza propagata; STOP se un prerequisito della ricetta selezionata viene meno.

Dentro, con i contratti che già lo fissano:

- esecuzione delle ricette di ADR-16.b §b.5 (cinque catene del light × sei del flat) scelte dall'analisi G-CAL di M3.a, con il default di D-16 e le scelte esperte (§b.6); numerica di §b.12;
- nodo della ricetta `.b` dalla selezione congelata (§b.1 punto 2; F-IO-03 CL-11), con slot `bias` (§b.11) e stato del decoder (§b.7);
- preflight con P-LOST (§b.8), resume identico o rifiutato (ADR-06, R3/R4);
- ledger, report, voce `light_offset`, residuo del percorso parziale (C-01.b §1, §6, §10; ADR-16.b §b.10);
- varianza con covarianza light/flat e bias in due catene, master comuni fra light, disgiunzione dei frame (ADR-17.b §b.2, §b.3, §b.9, §b.11);
- portata del piano di varianza (ADR-03.b §b.4, §b.8, §b.13; ADR-17.b §b.8): tipo `variance_scope`, keyword `ASTRVSCP`, validazione, `independent` sulle uscite con varianza della calibrazione `.a`, dei master e della `.b`, stop `var.marginal_input` della calibrazione (decisione 1 del coordinatore, 11/11/2026; C4v e C5);
- saturazione valutata esposta al consumatore dell'immagine calibrata (decisione 15; C6), interfaccia per M3.e;
- regione di normalizzazione del flat (limite ereditato da M2: `N(Fc)` non valida su flat vignettato; C-01.b §8 oggi fissa `N` su tutta l'immagine, emendamento in C0a, L2), nel calcolo (C4) e nell'analisi e nella selezione (C9r);
- bad pixel map (F-CAL-04; contratto da scrivere, L3);
- punto di iniezione per `settle()` (limite ereditato da M2, `docs/evidence/M2-gate.md` riga 372; L6);
- otto combinazioni dall'analisi all'esecuzione su `FIX-SYN-CAL-08` e, per le combinazioni ottenibili, su PUB-LFC-01.

Fuori: dark scalato `L − B − α(D − B)` (F-CAL-05, P1, M6.f); scelta fra più master per ruolo (F-IO-03, ADR-15); produzione di master `bias_subtracted` (`D'`, `DF'`: C-02.b «Fuori») e di flat preparati, quindi ogni catena con `D'`, `DF'`, flat `corrected_unnormalized` o `calibrated` su un light RAW (ADR-16.b §b.14, L14); pesi dello stack (la voce «pesi» di F-CAL-06: li fissa C-07, §10.8 del piano, slice M3.h; la calibrazione consegna varianza e maschere da cui nascono); sottrazione del nero del decoder (C-01.b §4, alternativa C); correzione cosmetica o interpolazione dei pixel della bad pixel map (§9.7 del piano: una tecnica cosmetica non è una correzione equivalente); light `rgb` o in `electron` (C-01.b §3); debayer e blocco fra canali (M3.d, T-M3C-VAR-05), compresi i tipi `demosaic`, il blocco `channel_covariance`, l'HDU `CHANCOV`, la regola «`marginal` con `demosaic`» di `operator_output_invariants_hold` e lo stop del debayer su ingresso `marginal` (decisione 1: restano a M3.d, che dipende dal codice di C4v); resampling e stacking (T-M3C-VAR-06…11, M3.g, M3.h, M3.k); GUI (M4); GPU (M7).

## 2. Prerequisiti e dipendenze reali

- **Gate M3.b DONE**: non ancora. `STATO.md`: B16 con review PASS (ramo `m3b-b16`, commit `bd31fc4`), poi gate M3.b. D.6: `M3.c requires_all M3.b` (riga 4239) e `F-CAL-06.b` (riga 4240). Nessuna unità di codice di M3.c si fonde prima del ff del Gate M3.b (decisione 10 del coordinatore, 11/11/2026). Possono partire prima, perché testo, fixture o test rossi: C0a, C0b, C1, C2a, C2b e i test di C12 (§5); il codice di C12 e di C4v si fonde dopo il ff.
- **Archi del registro** (righe 3726-3739): `F-CAL-03.b requires_all F-CAL-03.a, F-CAL-01.b`; `F-CAL-02.b requires_all F-CAL-02.a, F-CAL-03.b, C-01.b`; `F-CAL-04 requires_all F-CAL-02.b`; `F-CAL-06.b requires_all F-CAL-06.a, F-CAL-04`, `decided_by ADR-17.b`; `F-CAL-02.b verified_by T-CAL-08`. Archi condizionali (righe 4381-4397): F-CAL-02.b `requires_when` G-CAL con P-DFB000…111, G-OFFSET con P-OFFSET, G-STOP con P-LOST; F-CAL-03.b `requires_when` G-CAL con P-DF-ABS/INC/SUB/BAD, P-FLAT-RAW, P-FLAT-Q, G-STOP con P-FLAT-UNKNOWN. Predicati: righe 3575-3601. L'ordine del registro è F-CAL-03.b → F-CAL-02.b → F-CAL-04 → F-CAL-06.b; l'ordine delle unità ne devia, dichiarato in §12.
- **Contratti letti**: C-01.b (intero); ADR-16.b §b.1-§b.14; ADR-17.b §b.1-§b.4, §b.9-§b.14; D-16; D-17.b; ADR-09.b §b.2 riga c e §b.5; BASE-confini §2, §3.1; ADR-03.b §b.4, §b.8, §b.13 (`variance_scope`, C4v); ADR-17.b §b.8 (calibrazione e ingresso `marginal`); F-IO-03 CL-11; F-IO-08 §7; `docs/decisions/M3b-lacune.md` L1, L10 e «Kernel dei due percorsi» (B5) come precedenti.
- **Già fatto in M3.a** (test verdi in `docs/test-matrix.md`): analisi G-CAL, predicati, insieme ammissibile e default (`analyze_calibration`, `recipe_of_pair`, `require_admissible`, `verify_selection` in `src/core/calibration_analysis.cpp`; T-M3A-CAL-01, 02, 06, 08, parte light di 09; T-M3A-C01-01, 02, 03, 06, parte di analisi di 07). M3.c li riusa e non li riscrive.
- **Codice da estendere**: `src/core/calibration.cpp`, `calibration_internal.hpp`, `calibration_blocks.cpp`, `calibration_job.cpp`, `calibration_report.cpp`, `kernels_scalar.cpp` (`rows_kernel` della ricetta `.a`, solo `L − D` e `F − DF`), `job_types.cpp`. Stato di `job_types.cpp` dopo B16 (`bd31fc4`, letto in sola lettura): sette voci; la calibrazione ha una sola voce, `make_calibration`, operatore `calib.dark_matched_flat_dark_flat`, quattro ruoli FITS con master esterni dichiarati (`minimal_descriptor`), varianti `intera` e `blocchi` (checkpoint e scratch); il master ha una voce FITS (`unica`, `dark_mediana`, `flat_media`) e una voce RAW, `make_master_raw`, variante `raw_dark_mediana` (scratch sì, checkpoint no), che decodifica i tre frame nella factory, fuori dal pool e senza cancel (limite dichiarato della voce minima). Spill dei frame RAW del master (B16): per frame `S·4` byte di f32 e `S·2` di maschera uint16 in un file condiviso, quota esatta `n·S·6`, fasce lette con `read_spill_rows`, riverifica in `finalize`, senza spill `master.raw_requires_spill`. Nessuna lettura di light RAW nella calibrazione. `minimal_job` è un solo nodo più la sua esecuzione. `calibration_recipe` non ha lo slot `bias` e non porta una `chain_recipe`.

`codegraph impact` (checkout principale, albero `eef7fcf`): `prepare_calibration`, `calibrate`, `make_calibration_node`, `run_calibration_job`, `validate_calibration_recipe` toccano `calibration.cpp`, `calibration_job.cpp`, `job_types.cpp`, `operations.hpp`; test da rilanciare: `test_calibration`, `test_calibration_job`, `test_calibration_real`, `test_calibration_stats`, `test_master`, `test_master_stats`, `test_phase`, `test_recovery`, `test_relink_blocked`, `test_simd`. `analyze_calibration` e `require_admissible`: `batch_classification.cpp`, `calibration_analysis.cpp`; test `test_calibration_selection`, `test_batch_analysis`, `test_verify_selection`, `test_inventory`. Ogni unità rilancia `codegraph impact` sui propri simboli prima del codice.

Per C4v (`codegraph impact`, checkout principale, 11/11/2026; il codice da estendere si legge su `m3b-gate`, `45fc9a9`): `validate_image` 166 simboli, in `calibration_analysis.cpp`, `calibration.cpp`, `calibration_job.cpp`, `dng_decode.cpp`, `fits.cpp`, `fits_blocks.cpp`, `image.cpp`, `master.cpp`, `raw_decode.cpp`, `raw_import_job.cpp` e 30 file di test (fra cui `m2e_workflow`, `test_calibration*`, `test_master*`, `test_fits`, `test_image`, `test_measure`, `test_conformance`, `test_store`, i fuzz RAW e DNG); `operator_output_invariants_hold` 29 simboli, solo test (`m2e_workflow`, `test_calibration`, `test_calibration_job`, `test_calibration_real`, `test_conformance`, `test_fits`, `test_image`, `test_master`, `test_master_b5`, `b6`, `b9`, `test_measure`); `equivalent_content` 27 simboli (`m2e_workflow`, `test_calibration_analysis_u6`, `test_calibration_job`, `test_decoder_types`, `test_fits`, `test_import_real`, `test_inventory`, `test_master`, `test_measure`). Sul ramo `m3b-gate`: `image` non ha il campo `variance_scope` (`src/core/include/astro/image.hpp:334`); `measure_limit` ha già `variance_scope_unknown` e `variance_marginal` (`image.hpp:319-320`), ma `measure_limits` non li calcola (`src/core/image.cpp:332-338`); `operator_output_invariants_hold` (`image.cpp:273`) non controlla la portata; nessun produttore chiama `measure_limits` né `require_measure_ready`; il master rifiuta già ogni ingresso con varianza (`master.input_variance`, `master.cpp:792`); `calibration_algorithm_version = 1` (`calibration.hpp:42`), `master_algorithm_version = 4` (`master.hpp:21`).

## 3. Deliverable

- Codice (nomi indicativi, la scelta è dell'autore): ricetta e nodo `.b` (`src/core/include/astro/calibration_b.hpp`, `src/core/calibration_b_node.cpp`); preparazione del flat (`src/core/calibration_b_flat.cpp`); catene e varianza (`src/core/calibration_b_kernel.cpp`); ledger e report (`src/core/calibration_b_report.cpp`); job (`src/core/calibration_b_job.cpp`); covarianza per riferimento (`src/core/calibration_covariance.cpp`); bad pixel map (`src/core/bad_pixel_map.cpp`, se L3 la vuole come nodo proprio); portata della varianza (C4v: `src/core/include/astro/image.hpp`, `image.cpp`, `fits.cpp`, `fits_blocks.cpp`, `calibration.cpp`, `calibration_blocks.cpp`, `master.cpp`, versioni in `calibration.hpp` e `master.hpp`); sito di iniezione `job.finish` (C12: `src/core/sqlite_dag_store.cpp`, una riga).
- Documenti: decisioni L1…L14 in `docs/decisions/M3c-lacune.md`; emendamenti (C0a): ADR-16.b (regione di normalizzazione; §b.3 motivo `metadata_missing.normalization_region`; §b.6 regola del default con coppie escluse e alternativa della riga 110 tolta, L14; §b.11 ristretto alla `.b` se L1 resta A; criteri di T-M3A-CAL-04), C-01.b §1, §6, §8 e criterio di T-M3A-C01-05 (residuo del solo percorso raggiungibile; `N` sulla regione), ADR-03.b (criterio di T-M3A-TYP-17), D-16 (regola del default, L13), ADR-06 (piano della calibrazione `.b`), BASE §2.1 (sito di iniezione `job.finish`, L6); C0b: estensione C-01.b per F-CAL-04 con ADR-03.b (bit o riuso di un bit, L3), ADR-09.b (formulazione P0) e ADR-06 (piano del job della mappa; slot della mappa nel piano della calibrazione `.b`).
- Mappa di tracciabilità `tests/trace/M3c.tsv` (scheletro in C0a, righe dei test aggiunte da ogni unità, verifica alla chiusura; §7) e la sua voce nel ciclo delle mappe di `tools/check.sh` (riga 150, accanto a M2, M3.a, M3.b).
- Test: fixture `FIX-SYN-CAL-08` parte scena e catene (`tests/fixtures/syn_cal08_scene.hpp`), `tests/unit/test_calibration_b_*.cpp`, protocollo `docs/evidence/M3c-protocollo.md`.
- Evidenza: `docs/evidence/M3c-C<n>.md` per unità, `docs/evidence/M3-c.md` per il gate; `docs/test-matrix.md` e `STATO.md` aggiornati.

## 4. Metodo per ogni unità

Contratto letto; test scritti da un agente diverso dall'autore del codice e visti fallire; `codegraph impact`; codice; `tools/check.sh` (a passi se oltre 600 s) e `tools/mutate.sh`; review con `tools/review.sh M3c-C<n>-roundN` (Argon; tetto 2 giri); senza quota di Argon, Agent `oh-my-claudecode:code-reviewer` su Opus in contesto separato col prompt `tools/review-template.md`, artefatto salvato in `.omc/artifacts/ask/`; record. Le soglie non si allentano dopo una misura. Con le API sospese le deleghe partono come Agent sull'abbonamento, col modello letto da `tools/model-routing.tsv` (`STATO.md`); niente `delegate.sh` né `agent-api.sh`. Test statistici in esecuzione seriale, al 70% di CPU e RAM, temporanei in `tmp/`. Ogni unità rilancia i test M2.e della ricetta `.a` (T-M2E-*, T-M2R2-*, T-M2R3-*) quando tocca un file condiviso con `.a`.

## 5. Unità (ordine topologico)

Ordine: **{C0a, C0b, C1, C2a → C2b, test di C12}** (testo, fixture e test rossi, anche prima del Gate M3.b) → **C3 → C4 → C5 → C6 → C7 → C8 → C11b → C13 → gate**. Rami: **C4v** (portata della varianza) dopo il ff del Gate M3.b, in parallelo con C3 e C4 (file distinti), fusa prima di C5, che è la prima unità `.b` a scrivere il campo; **C12** (codice, una riga) dopo il ff del Gate M3.b; **C9r** (regione nell'analisi e nella selezione) dopo C4; **C9** dopo C4 e C9r (riusa la funzione pura di C4; stesso `calibration_analysis.cpp` di C9r), fusa dopo C6 (la parte ledger di T-M3C-VAR-04 legge le voci della `.b` che costruisce C6), prima di C7; **C11a** dopo C0b, l'emendamento ADR-06 della mappa e il Gate M3.b (operatore proprio, non usa la ricetta di C3), con la sua voce del registro fusa prima che C7 tocchi `job_types.cpp`; **C10** (solo test) dopo C1, C5 e C9.

Parallelismo (al massimo quattro unità attive, mai due sugli stessi file sorgente; un solo agente per worktree):

| Fase | Unità attive | File che si toccano | Test che partono prima del codice |
|---|---|---|---|
| 0 (prima del Gate M3.b) | C0a, C0b, C1, C2a (poi C2b); test di C12 al primo slot libero | solo `docs/`, `tests/trace/M3c.tsv`, la riga di `tools/check.sh`, `tests/fixtures/`, test di `settle()` | test di C3 (T-M3C-NODE-01) appena C0a fissa l'interfaccia; test di C4v (T-M3A-TYP-06 parte M3.c, rossi: il campo non esiste) |
| 1 | C3, C4v, C11a, C12 | `calibration_b.hpp`, `calibration_b_node.cpp`; `image.hpp`, `image.cpp`, `fits.cpp`, `fits_blocks.cpp`, `calibration.cpp`, `calibration_blocks.cpp`, `master.cpp`; `bad_pixel_map.*`, voce in `job_types.cpp`; `sqlite_dag_store.cpp` | test di C4 appena `calibration_b.hpp` è committato |
| 2 | C4, C4v (se non chiusa), C11a | `calibration_b_flat.cpp`, `calibration_internal.hpp`; file di C4v; `bad_pixel_map.*` | test di C5, C9r e C9 appena l'interfaccia della funzione pura di C4 è committata |
| 3 (C4v fusa) | C5, C9r, C11a | `calibration_b_kernel.cpp`, `calibration_internal.hpp`; `calibration_analysis.cpp`, `calibration_analysis.hpp` | test di C6; test di C10 (protocollo C1 congelato) |
| 4 | C6, C9 (C9 si fonde dopo C6: parte ledger di T-M3C-VAR-04) | `calibration_b_report.cpp`, `calibration_report.cpp`; `calibration_analysis.cpp`, `calibration_covariance.cpp` | test di C7 |
| 5 | C7, C10 | `calibration_b_job.cpp`, `job_types.cpp`, `calibration_blocks.cpp`, `resources.cpp` (dominio di `normalization_channels`); solo test | test di C8 |
| 6 | C8, C10 | job e voce RAW; solo test | test di C11b e C13 appena l'interfaccia del job è committata |
| 7 | C11b, poi C13 | kernel e nodo per la marcatura della mappa; solo test | — |

C4 e C5 condividono `calibration_internal.hpp` e restano in sequenza; C9r e C9 condividono `calibration_analysis.cpp` e restano in sequenza. C11a e C7 condividono `job_types.cpp`: C11a si fonde prima. C4v e C5 si toccano solo attraverso il tipo `image` (C5 scrive il campo che C4v crea): C4v si fonde prima; C4v tocca `calibration_blocks.cpp`, che C7 riprende dopo. Parallelo davvero, quindi: C11a con C3, C4 e C5; C4v con C3, C4 e C11a; C12 con C3; C9r con C5; C9 con C6; C10 con C7 e C8. Il resto è la catena C3 → C8.

File condivisi da quasi ogni unità, fuori dalla regola «file distinti»: `src/core/CMakeLists.txt`, `tests/unit/CMakeLists.txt`, `docs/test-matrix.md`, `tests/trace/M3c.tsv`. Regola di fusione: ogni unità aggiunge solo le proprie righe (sorgenti, eseguibili di test, righe della matrice e dei suoi ID nella mappa), non riordina né modifica quelle altrui; fusione per rebase sul ramo aggiornato, un conflitto su questi file si risolve tenendo entrambe le aggiunte e si rilancia `tools/check.sh --step build` prima del ff.

### Modelli per unità (si legge prima di ogni delega)

| Unità | Test (agente diverso dal codice) | Codice | Motivo |
|---|---|---|---|
| C0a, C1 | n/d | n/d | solo documenti (più lo scheletro della mappa e la riga di `tools/check.sh`); nessuna riga in `tools/model-routing.tsv` |
| C0b | Opus | Opus | contratto scientifico nuovo (formulazione P0, piano di memoria della mappa): la delega va su Opus, quindi ha la sua riga; revisione separata |
| C2a, C2b | Opus | Opus | fixture con verità in aritmetica razionale e oracle a intervalli (regola I), oracle di C4…C13 |
| C3 | Sonnet | Sonnet | tipi, nodo, chiave, validazione |
| C4 | Opus | Opus | `N` su regione, `Q`, `Var(Q)`, bit di `Q`, bound di §b.12 |
| C4v | Sonnet | Sonnet | tipo, keyword FITS, validazione, versioni dei nodi: lavoro ordinario su confini già scritti in ADR-03.b |
| C5 | Opus | Opus | catene in f64, formula a termini non negativi di ADR-17.b §b.2, rappresentabilità |
| C6 | Opus | Opus | residuo del percorso parziale con bound `γ_m`, `β_c`, diagnostiche di §b.9 |
| C7, C8 | Sonnet | Sonnet | job, preflight, blocchi, registro (come B16) |
| C9r | Sonnet | Sonnet | dichiarazione nell'analisi e nella selezione, riuso della funzione di C4 |
| C9 | Opus | Opus | sensibilità e covarianza per riferimento |
| C10 | Opus | Opus | MC-lin con potenza verificata dall'oracle; solo test |
| C11a | Opus | Opus | rilevazione statistica dei pixel anomali (secondo L3) |
| C11b | Sonnet | Sonnet | slot, marcatura, propagazione |
| C12 | Sonnet | Sonnet | test del ramo `settle()` fallito; codice di una riga (sito `job.finish`, L6) da un agente diverso da quello dei test |
| C13 | Sonnet | Sonnet | end-to-end e dato reale; solo test e record |

Nelle unità di soli test (C10, C13) la colonna del codice vale per il record e le correzioni dei test, con lo stesso modello dei test, come B10 e B17 nel file. Righe proposte per `tools/model-routing.tsv` (non modificato da questo piano; aggiunte al file da C0c, identiche):

```
C0b	opus	opus
C2a	opus	opus
C2b	opus	opus
C3	sonnet	sonnet
C4	opus	opus
C4v	sonnet	sonnet
C5	opus	opus
C6	opus	opus
C7	sonnet	sonnet
C8	sonnet	sonnet
C9r	sonnet	sonnet
C9	opus	opus
C10	opus	opus
C11a	opus	opus
C11b	sonnet	sonnet
C12	sonnet	sonnet
C13	sonnet	sonnet
```

Ricognizione e passi meccanici (build, suite, mutazioni, conteggi): Haiku.

### C0a. Decisioni ed emendamenti prima del codice — solo documenti

ID: nessuno nuovo. (1) Decisioni del coordinatore su L1…L14: già registrate l'11/11/2026 in `docs/decisions/M3c-lacune.md`, «Decisioni del coordinatore»; C0a le traduce negli emendamenti qui sotto, con la sua review. (2) Emendamenti, solo testo, con review: ADR-16.b, sezione nuova sulla regione di normalizzazione (L2), §b.3 con il motivo `metadata_missing.normalization_region` nella lista chiusa (regione assente: nell'analisi escluse le catene che calcolano `N`; stop solo nel nodo e nel preflight; L2, C9r), §b.6 con la regola del default quando la coppia di priorità massima non è ammissibile (L13) e con i casi che un light RAW non raggiunge (L14): l'alternativa esperta della riga DFB 110 (divisione con `flat_division_offset = known_not_removed` dopo `light.dark_sub_partial`) si toglie perché è irraggiungibile per ogni light, con rinvio a §b.14 e a C-01.b §1 (`known_not_removed` chiede un light con `decoder_state`; con `D'` il light è FITS per §b.7, quindi `unknown`), §b.11 ristretto alla ricetta `.b` se L1 resta A; C-01.b §8 («`N` si calcola su tutta l'immagine prima dei blocchi» → sulla regione dichiarata, prima dei blocchi; L2); C-01.b §1 (riga 29: tolto «e `B/Q` con `light.dark_sub_partial`», il percorso parziale esiste solo con `light.none` su light RAW) e §6 (bound del residuo ristretto a `m = 5`, `flat.dark_flat` e `flat.bias`: `flat.given_q`, `flat.normalize` e `flat.bias_dark_flat_sub` non si combinano con un light RAW); D-16, riga «Decisione», per la regola di L13; criteri di T-M3C-VAR-01 in ADR-17.b §b.12 e di T-M3A-C01-10 per le catene che un light RAW non raggiunge (L14); criterio di T-M3A-C01-05 (C-01.b riga 165): tolto `light.dark_sub_partial`, `light.none` solo con `flat.dark_flat` e `flat.bias` su light RAW, più `light.none` + `flat.none`; criteri di T-M3A-CAL-04 (ADR-16.b riga 365) e T-M3A-TYP-17 (ADR-03 riga 545): «una esperta di ogni riga di §b.6» è, per la riga 110, un'esperta raggiungibile (con `D`, o con `D'` e light FITS senza divisione), non l'alternativa tolta; ADR-06, estensione «piano della calibrazione `.b`» (slot `bias`, piani di varianza, light RAW nello spill secondo L4; lo slot della mappa lo aggiunge C0b dopo L3); BASE §3.1 solo se L8 sceglie l'emendamento (opzione A2), col testo di L8 (decisa A1: nessun emendamento di §3.1); BASE §2.1, OB-01 e OB-02, «Stato» e «Prova»: punto di iniezione `job.finish` in `sqlite_dag_store::finish_job`, prima del commit della transazione, che rende provabile il ramo `settle()` fallito (L6, T-M3C-SETTLE-01), dichiarato come modifica della base (un sito in più, nessun cambio di firma né di comportamento senza injector). (3) ID nuovi di §7 in `docs/test-matrix.md` come «PIANIFICATO — non eseguito»; riga di T-M3A-TYP-06 (oggi stadio M3.d) divisa: parte calibrazione `.a`, `.b` e master a M3.c (C4v, C5), parte debayer a M3.d (decisione 1); nota «parte M3.d di TYP-16 aperta» della riga di T-M3A-TYP-16: i casi che chiedono solo `variance_scope` passano a M3.c (C4v), quelli con `demosaic` restano a M3.d; stadio di T-M3A-CAL-09 con la parte M3.c (riga 185, oggi «M3.a (light), M3.b (master)»); riga «T-FBK-01 (parte M3.c)» con l'elenco dei test di §9 punto 5. (4) Scheletro di `tests/trace/M3c.tsv` con tutte le righe di §7, «Mappa di tracciabilità», una riga per ID: le righe con lo stesso ID si fondono in una (ADR-16.b, ADR-03.b, ADR-09.b, D-09.b, già in `M3b.tsv`; ogni ID delle righe a più ID su una riga propria), perché `tools/trace.py` (righe 102-103) rifiuta un ID duplicato; e la voce M3.c nel ciclo delle mappe di `tools/check.sh` (riga 150). Nessun codice del prodotto.

### C0b. Contratto della bad pixel map (F-CAL-04) — solo documenti

ID: F-CAL-04. Oggi nessun contratto lo copre (C-01.b e ADR-16.b lo dichiarano fuori), ADR-09.b §b.2 riga c non ha una formulazione P0 della rilevazione e ADR-03 non ha un bit di invalidità dedicato alla mappa (bit 0…9 occupati). Scrive, secondo la decisione di L3: estensione «C-01.b-bpm» del contratto C-01 con gli undici campi di §10.1; marcatura in ADR-03.b (origine estesa di un bit esistente o bit nuovo, L3); riga di ADR-09.b con la formulazione P0 e la classe delle soglie (D-09.b); ADR-06, piano di memoria del job che produce la mappa (residenza dei master letti, statistica per canale, piano della mappa in uscita; minimo fattibile e stop prima di ogni prenotazione), se L3 tiene la mappa come artefatto di un nodo, e slot della mappa nel piano della calibrazione `.b` (sull'estensione di C0a, secondo L3); test con ID e criteri, compreso T-M3C-MEM-02. Review separata. Blocca solo C11a e C11b.

### C1. Protocollo preregistrato — solo documento

ID: ADR-17.b §b.12 (MC-lin); ADR-09.b §b.4; T-M3-ADR09-01. `docs/evidence/M3c-protocollo.md`: per T-M3C-VAR-02 e 03 `K = 4000`, seed, statistiche `φ` e loro numero `m`, `α = 10⁻³` con Bonferroni, quantili `q_lo`, `q_hi`, `Δ_max`, modello ingenuo `V_0` con `|V_0/V − 1| ≥ 0.25` e mancata discriminazione ≤ 10⁻⁶ calcolata dall'oracle prima della misura. Versione 2, dopo C0b, per i test statistici della mappa se L3 ne prevede. Committato prima del primo record di misura; non si modifica dopo. Testo emendato da C0c (decisioni del coordinatore dell'11/11/2026, `docs/decisions/M3c-lacune.md`): la versione 2 è scritta per T-M3C-BPM-04 (b), con i parametri nel protocollo, §11; la versione 1 resta intatta. Uno stop per fixture sbagliata dopo che il run ha generato realizzazioni del gate chiede una versione nuova con seed del gate nuovi, solo se nessun criterio è stato valutato.

### C2a. Fixture `FIX-SYN-CAL-08`, scena e catene: generatore — ~450 righe, solo test (consegnata con circa 1200 righe, scostamento accettato: `docs/decisions/M3c-lacune.md`, «Decisioni del coordinatore»)

Generatore in `tests/fixtures/syn_cal08_scene.hpp`, scritto da chi non scrive l'operatore, su `tests/fixtures/exact_rational.hpp`; la parte dei master (`syn_cal.hpp`, B2 di M3.b) non si tocca. Generatore e oracle insieme superano le 800 righe: due unità. Stima aggiornata da C0c: il solo generatore con i suoi test è arrivato a circa 1200 righe (1228 dopo il giro 2 di review), contro le ~450 stimate; motivi in `docs/decisions/M3c-lacune.md`, «Decisioni del coordinatore». C-01.b §9: light, bias, `D`, `D'`, `DF`, `DF'`, flat `raw`, `corrected_unnormalized`, `calibrated` (con `flat_normalization_declared`) da `B`, `d`, `q`, `S`, `K`, `t_L`, `t_F` razionali; `B` per canale CFA con motivo spaziale e offset fisico `B = b + 7`; `q` con vignettatura (minimo 0,6) e polvere a 0,3 (nella variante dyadic 1/2 e 1/4: nota di C0c in C-01.b §9, decisione 1 dell'unità C2a); variante dyadic senza rumore con le condizioni dei casi esatti di ADR-16.b §b.12 (per `flat.bias` sui soli pixel di `flat_bias_exact`: premessa di C-01.b §9, emendamento di C0c); variante non dyadic; stati del decoder in memoria con nero scalare, per colore e con motivo 2×3; regione di normalizzazione secondo L2 (dopo C0a). Test del generatore (`tests/unit/test_syn_cal08_scene.cpp`): le immagini rispettano il modello di §6 in aritmetica razionale, senza codice di prodotto.

### C2b. Fixture `FIX-SYN-CAL-08`: oracle — ~450 righe, solo test

Dopo C2a, stesso autore (non scrive l'operatore). Oracle: ricodifica a mano delle tabelle di §b.5 e §b.6, controllata da una tabella scritta a mano con almeno una configurazione per riga di §b.6 e per catena (§b.13), con le celle che un light RAW non raggiunge secondo L14; `C` razionale per catena; varianza di ADR-17.b §b.2 in aritmetica degli intervalli (regola I, §b.10), con verifica che nessun denominatore contenga zero. Test dell'oracle nello stesso file di test, senza codice di prodotto.

### C3. Ricetta `.b`, nodo e chiave — ~350 righe

Dopo C0a (L1, L7, L13) e il Gate M3.b.

ID: ADR-16.b §b.1 punto 2, §b.5 (parametri delle catene non selezionate assenti), §b.7 (stato e identità del decoder del light nei parametri; `from_node` dei master con `frame_decoder_states`, rinvio di B15a in `docs/decisions/M3b-lacune.md` riga 403), §b.11 (slot `bias`, slot non usati vuoti); F-IO-03 CL-11; F-IO-08 §7 (percorsi da `inputs()`).

Fa: tipo della ricetta `.b` (catene, slot opzionali `bias`, `dark`, `dark_flat`, `flat`, light, dichiarazioni, regione di normalizzazione); costruzione del nodo dalla selezione congelata con parametri canonici, operatore e versione dell'algoritmo secondo L1; controllo strutturale riusando `require_admissible` (non riscritto): slot presente ↔ catena che usa il ruolo; codici esistenti (`calib.recipe_not_admissible`, `calib.param.<nome>`, `calib.param_not_applicable.<nome>`). Nessun calcolo, nessun job.
Test: T-M3C-NODE-01; T-M3A-CAL-06 rieseguito sul percorso del nodo (nessun nodo negli stop); T-M3A-CAL-07, parte «chiavi del master e della calibrazione diverse» per un campo di uno stato cambiato.

### C4. Preparazione del flat: sei catene, `N`, `Q`, regione — ~350 righe

Dopo C3 e C2b. Unità di F-CAL-03.b.

ID: ADR-16.b §b.5 (catene del flat), §b.2 (`corrected_unnormalized`; `flat_normalization_declared` → `N(Q)` riportato senza confronto con 1), §b.12 (parte del flat); ADR-16.a §6-§7 (bit di `Q`, nessun epsilon); ADR-17.b §b.2 (regole su `Var(Q)` e `q_unreliable` con `B` in una o in due catene); regione di L2.

Fa: funzione pura dei soli ingressi del flat (nessuna dipendenza dal light, F-CAL-03), con interfaccia esportata per C9r e C9: `Fc` secondo la catena, `N` per canale (globale o CFA) sui pixel validi della regione dichiarata, `Q`, `Var(Q)`, bit `q_nonpositive`, `q_nonfinite`, `q_below_min`, `q_unreliable`, `result_nonfinite`; fattori di normalizzazione conservati per il report; `flat.none` senza `Q`. Ordine delle operazioni di §b.12.
Resta fuori: catene del light (C5), report (C6), regione nell'analisi e nella selezione (C9r).
Test: T-M3A-CAL-03 (parte del flat: casi esatti, non dyadic con cancellazione, differenza parziale non rappresentabile, `N` a conteggio pari e dispari, centrali di segno opposto); T-M3C-VAR-01 (parte `q_unreliable` al confine, tre ricette, `Var(B)` che contata due volte porta il pixel sopra soglia); T-M3C-REG-01 (parte del calcolo); T-M3A-C01-09 (bit di `Q`).

### C4v. Portata della varianza: tipo, keyword, validazione, produttori esistenti — ~350 righe

Dopo il ff del Gate M3.b (tocca il codice del master); in parallelo con C3 e C4; si fonde prima di C5. Decisione 1 del coordinatore (11/11/2026): la parte `variance_scope` passa da M3.d a M3.c; base di partenza le unità D4a (solo `variance_scope`) e D4b della prima stesura di `plans/M3d.md`.

ID: ADR-03.b §b.4 (`variance_scope`, `ASTRVSCP`; righe 318-328 di `docs/contracts/ADR-03-pixel-maschere.md`), §b.8 (`equivalent_content` sul campo, riga 377; keyword interpretata, riga 379; presenza di `variance_scope` con `variance` in `operator_output_invariants_hold`, riga 382), §b.9 (codici, righe 392-393), §b.13 (`variance.scope_unknown`, `variance.marginal`, righe 473-474); ADR-17.b §b.8 (calibrazione: ingresso `marginal` → `var.marginal_input`, riga 298); ADR-05 (byte diversi sotto la stessa chiave vietati: versione aumentata).
Fa: enum `variance_scope` {`independent`, `marginal`} e campo `image.variance_scope` (`std::optional`); `validate_image` (portata senza piano di varianza → `invalid_input`); `equivalent_content` sul campo; `ASTRVSCP` letta e scritta da `fits.cpp` e dai percorsi a blocchi (`fits_blocks.cpp`, `calibration_blocks.cpp`), senza distinzione di maiuscole in lettura, con `fits.variance_scope` (`unsupported`) e `fits.variance_scope_without_plane` (`invalid_input`); file senza keyword → campo assente (§b.4, riga 327); `measure_limits` con i derivati `variance.scope_unknown` (varianza presente, portata assente) e `variance.marginal`; in `operator_output_invariants_hold` la sola regola di presenza (portata presente se c'è varianza; la regola «`marginal` con `demosaic`» resta a M3.d). Produttori: `variance_scope = independent` sulle uscite con varianza della calibrazione `.a` (varianti `intera` e `blocchi`) e del master (voci FITS e RAW); stop `unsupported`, `var.marginal_input` nella calibrazione `.a` con un ingresso `marginal`, prima di ogni calcolo (ADR-03.b §b.4 riga 326 e ADR-17.b §b.8 riga 298 lo prescrivono). Nessuno stop `var.marginal_input` nel master: nessun contratto lo chiede, e il master rifiuta già ogni ingresso con varianza (`master.input_variance`). Versioni aumentate, perché `ASTRVSCP` cambia i byte dell'artefatto sotto la stessa chiave: `calibration_algorithm_version` 1 → 2, `master_algorithm_version` 4 → 5 (valori di `m3b-gate`); i nodi `.a` e master già prodotti, e i nodi a valle che li usano `from_node`, diventano `stale`, dichiarato nel record `docs/evidence/M3c-C4v.md` con l'elenco delle chiavi cambiate. La ricetta `.a` conserva kernel e nodo propri (L1): cambiano solo la keyword e la versione, non campioni, varianza né maschera.
Resta fuori: la parte `.b` (uscita `independent` e stop su `marginal`, C5); tipi `demosaic`, blocco `channel_covariance`, HDU `CHANCOV`, stop del debayer (M3.d).
Test: T-M3A-TYP-06, parte M3.c `.a` e master (`ASTRVSCP` scritta e riletta coi due valori; valore ignoto; keyword senza `VARIANCE`; immagine prodotta con varianza e senza portata: invariante falso; uscita della calibrazione `.a`, intera e a blocchi, e del master, FITS e RAW, `independent` riletta dal FITS; calibrazione `.a` con un ingresso `marginal`: stop coi codici di §b.4 e zero calcoli, contatore del `fault_injector`); T-M3A-TYP-12 rieseguito con le coppie che differiscono in presenza o valore di `variance_scope` (`false`); T-M3A-TYP-16, casi che chiedono solo `variance_scope` (`plans/M3a.md` righe 196-211: `measure_limits` casi 1-8, `merge_measure` con ingresso `marginal`, `assess_measure` e `require_measure_ready` con `marginal` e sulla base completa); T-M3BASE-23 (OB-20 per ogni tipo del registro) rieseguito con la regola di presenza; T-M2E-*, T-M2R2-*, T-M2R3-*, `test_master*`, `test_calibration*`, `test_fits`, `test_image`, `test_measure` rieseguiti con le versioni attese aggiornate e con campioni, varianza e maschera delle uscite `.a` e master bit-identici a prima di C4v (cambiano solo `ASTRVSCP` e la versione; eventuali digest attesi dei file si aggiornano e si elencano nel record). Dopo la fusione di C4v si fissa la linea di base delle uscite `.a` che le unità successive confrontano bit a bit.
Rischio: `validate_image` ha 166 simboli chiamanti (§2): il controllo nuovo scatta solo con il campo presente. Caso da portare al coordinatore prima del codice, non da risolvere nell'unità: import di un FITS con `VARIANCE` senza `ASTRVSCP` (§11).

### C5. Catene del light, uscita e varianza — ~400 righe

Dopo C4 e C4v. Unità di F-CAL-02.b e di una parte di F-CAL-06.b.

ID: ADR-16.b §b.5 (catene del light; «nessuna doppia sottrazione»), §b.12 (`γ_m`, bound generale, uscita f32); ADR-17.b §b.2 (termini `a`, `b`, `c` nell'ordine scritto), §b.10 (rappresentabilità); C-01.b §1 (`b_L` mai sottratto), §6, §7 (maschere, metadati, C7.1-C7.2), §8 (determinismo in memoria).

Fa: kernel per pixel di ogni coppia (catena del light × catena del flat) in f64 da sinistra a destra, un solo arrotondamento al `sample_type` del light; maschere di ADR-16.a §7 più i bit di `Q`; metadati `phase = calibrated`, `lin = linear`, `adu`, `measure`, `variance_scope = independent` (campo e keyword di C4v), `metadata.row_order` copiato dal light (assente nel light, assente nell'uscita; decisione 30 del coordinatore sulle interfacce, `docs/decisions/M3-interfacce.md` punto 30, richiesta di M3.d; emendamento di C0c, C-01.b §7); ingresso `marginal` → `unsupported`, `var.marginal_input` prima di ogni calcolo (ADR-17.b §b.8, riga 298); nessuna coverage in uscita, `support_incomplete` come unione degli ingressi. Codice comune ai due percorsi di ADR-07 secondo L5. La ricetta `.a` resta con kernel e nodo propri (L1 A); dopo C4v le sue uscite non cambiano più.
Test: T-M3A-CAL-03 (resto: `C`, bias residuo 0 o `B/Q`, quest'ultimo solo con `light.none` su light RAW, L14); T-M3A-C01-04 (sensibilità `s` con `Δ = 64`; `b → b + 16` bit-identico); T-M3A-C01-08; T-M3A-C01-09 (con `row_order` dell'uscita uguale a quello del light, presente e assente: criterio esteso da C0c, decisione 30 del coordinatore sulle interfacce, `docs/decisions/M3-interfacce.md` punto 30, richiesta di M3.d); T-M3C-VAR-01 (resto: ogni catena con light FITS; con light RAW decodificato in memoria e `noise_model`, solo le catene che un light RAW raggiunge secondo L14; `C/N` ∈ {0, 1/2, 1, 2}); T-M3A-C01-07 (parte di esecuzione: uscita senza coverage, unione di `support_incomplete`); T-M3A-TYP-06, parte `.b` (uscita `independent` per ogni catena; ingresso `marginal`: stop e zero calcoli); T-M2E-* rieseguiti con uscite `.a` bit-identiche alla linea di base fissata dopo C4v.

### C6. Ledger, report, offset, fonti di covarianza e `measure` — ~400 righe

Dopo C5 (T-M3A-TYP-17 usa i metadati dell'uscita di C5).

ID: ADR-16.b §b.6 (livelli), §b.10; D-16 (livelli `info`/`warning`); C-01.b §1 (codici di capability), §6 (residuo), §10 (voce `light_offset`); ADR-17.b §b.9 (diagnostiche dell'offset del rumore), §b.11.

Fa: voci del ledger con `status` e motivo (lista chiusa); `light_offset` con nero per posizione del periodo; esito dell'analisi, ricetta scelta e coincidenza col default; ipotesi H-D', limite termico con `β_c`, `β⁺_c`, H-BLK, H3; residuo del percorso parziale per canale (G1 e G2 separati), assente con `no_valid_pixels`; `calib.offset.known_not_removed`, `calib.assumption.decoder_black`; `covariance_sources`, `light_flat_covariance`, `master_frames_disjoint_not_verified:<slot>`, correzione omessa `1 − Q/n_valid`; `noise_offset_black_spread_adu`, `noise_offset_var_error_estimate`; report testuale.
Fa anche: `measure` dell'uscita `.b` con `merge_measure` degli ingressi più i codici `calib.*` ricavati dal ledger e dalla ricetta del nodo (ADR-03.b §b.13, righe 484 e 490; C-01.b §7, «Metadati dell'uscita»); la ricetta `.a` non aggiunge codici.
Fa anche (decisione 15 del coordinatore, interfaccia per M3.e L7): saturazione valutata esposta al consumatore senza cambiare il tipo `image`. ADR-16.a §7 (`ADR-16-stati-master.md` riga 88), che C-01.b §7 (riga 119) applica a ogni catena, accende `saturated` solo con `saturation_adu` dichiarato e altrimenti scrive l'avviso `saturation_not_evaluated` nel ledger; la `.a` lo tiene nel report (`saturation_declared`, `calibration.cpp:463`; avviso a `:695`). Nel report della `.b` una voce per ruolo con soglia di saturazione (`light`, `flat`) che dice se la saturazione è stata valutata, con chiave stabile; il report è artefatto dello stesso nodo dell'immagine calibrata (ruolo del report, come `calibration_report` della `.a`, `calibration_job.cpp:322`), quindi il consumatore lo legge dal nodo `from_node` della sua immagine d'ingresso. Un'immagine calibrata letta da file, senza nodo, non ha la voce: per il consumatore è «non valutata». Se M3.e chiederà l'informazione anche per immagini esportate o lette da file, serve un codice memorizzato in `measure` (per esempio `calib.saturation_not_evaluated`): è una modifica di confine di ADR-03.b §b.13 (lista chiusa dei codici, enum `measure_limit`, `to_string`, ordine canonico, `merge_measure`, `test_measure`, T-M3A-TYP-16), da dichiarare in C0a con review prima del codice; questo piano non la fa.
Test: T-M3A-CAL-04 (riga 110: esperta raggiungibile, criterio emendato in C0a); T-M3A-C01-05 col criterio emendato in C0a (`light.none` × {`flat.dark_flat`, `flat.bias`} su light RAW decodificato in memoria, e `light.none` + `flat.none`; nessun `light.dark_sub_partial`); T-M3C-VAR-04 (parte del report: fonti di covarianza, `var.source.offset_adu`, invarianza a `b + 16` e diagnostiche uguali all'oracle); T-M3A-TYP-17 (criterio di ADR-03 riga 545: `measure.limits` contro l'oracle dal ledger e dalla ricetta per il default e un'esperta raggiungibile di ogni riga di §b.6 (riga 110 come in T-M3A-CAL-04), più `D'`, `flat.bias` e un light RAW decodificato in memoria; `.a` senza codici propri; ingresso `calibrated` senza `measure` → `history.unknown`; codici degli ingressi uniti ai propri senza duplicati, in ordine canonico). Sta qui perché osserva insieme i metadati di C5 e i codici dal ledger di C6. T-M3C-SAT-01 (saturazione valutata: con `saturation_adu` dichiarato sul light, voce `true` e bit `saturated` nelle posizioni note; senza, voce `false` e `saturation_not_evaluated` nel ledger; stesso per il flat; voce letta attraverso lo store dal nodo dell'uscita, come la leggerà il consumatore).

### C7. Job `.b` su FITS: preflight, P-LOST, blocchi, memoria, registro — ~400 righe

Dopo C6 e C9; dopo l'emendamento ADR-06 di C0a.

ID: ADR-16.b §b.1 punto 3, §b.8 (righe senza decoder), §b.9; C-01.b §7 (C7.3 nel preflight), §8; ADR-06 (emendamento di C0a); BASE §2-§3; F-IO-03 CL-11; F-IO-08 §7; ADR-17.b §b.3 (stop `calib.shared_input` nel preflight con la funzione di C9).

Fa: job della ricetta `.b`: lettura verificata degli ingressi FITS, master del prodotto `from_node` con i controlli di R2 (slot `current`, artefatto, descrittore); preflight che riesegue l'analisi sugli ingressi del nodo, `require_admissible` e `verify_selection`; ogni differenza è P-LOST con `predicate` e `prerequisite` nel contesto; effetti di §b.8 (0 uscite, 0 nodi, ledger non convertito, ricetta intatta nel report d'errore); pianificatore con lo slot `bias`; blocchi e worker; voce FITS della `.b` nel registro con varianti `intera` e `blocchi` e il job minimo di L8 (master esterni dichiarati, come `make_calibration` della `.a`, che resta con kernel e nodo propri, L1; la sua uscita porta `ASTRVSCP` da C4v); suite di conformità.
Test: T-M3A-CAL-05; T-M3A-C01-11; T-M3A-C01-07 (`calib.coverage_input` nel preflight, 0 calcoli); T-M3C-VAR-04 (parte del preflight: `calib.shared_input` con i digest comuni); T-M3C-MEM-01 (compreso `Cn` = 0 della `.b` con `flat.none`, rifiutato per la `.a`: dominio di `normalization_channels` in `block_bounds` esteso qui, ADR-06 «Ingressi e slot»); T-M3C-JOB-01 (voce FITS).

### C8. Light RAW nel job, checkpoint e resume — ~300 righe

Dopo C7.

ID: ADR-16.b §b.7 (stato e identità del light nei parametri; `calib.decoder_state_changed`), §b.8 (righe del decoder; decodifica fallita, ADR-08.b §2.5); ADR-08.b §2.8 (prenotazione del chiamante); L4; ADR-06 R3.2 (checkpoint), R3/R4 (resume).

Fa: light RAW letto, verificato e decodificato secondo L4 (con A, come i frame RAW del master in B16: decodifica in `prepare`, `S·4` byte di f32 e `S·2` di maschera nello spill, fasce con `read_spill_rows`), con riverifica in `finalize`; senza spill stop prima di ogni lettura; voce RAW del registro col job minimo di L8 e L14 (solo master del prodotto da RAW: un light RAW non si combina con master esterni, ADR-16.b §b.14), nella forma decisa in L8; checkpoint e resume della ricetta `.b`; nella provenance del nodo `.b`, in forma leggibile dal consumatore, i campi della riga «Crop e geometria CFA» del record del decoder del light RAW (ADR-08.b §2.9): pattern, crop con la parità dei margini, `flip` e gli altri della riga (decisione 30 del coordinatore sulle interfacce, `docs/decisions/M3-interfacce.md` punto 30, richiesta di M3.d; emendamento di C0c, C-01.b §7).
Test: T-M3C-PROV-01 (campi «Crop e geometria CFA» del record del decoder nella provenance del nodo `.b`, letti dallo store dal nodo dell'uscita); T-M3A-CAL-09 (parte M3.c: preflight all'esecuzione nel job, campo diverso nel contesto); T-M3A-CAL-10 (identica: uscita bit-identica; catena, parametro o stato del decoder diversi: `resume_mismatch`, nessun task); T-M3C-JOB-01 (voce RAW); T-M3A-C01-04 su light RAW attraverso il job (`b → b + 16`), sulle catene che un light RAW raggiunge (L14); T-M3A-C01-05 attraverso il job col criterio emendato in C0a (`light.none` × {`flat.dark_flat`, `flat.bias`}, e `light.none` + `flat.none`); T-M3C-MEM-01 (parte light RAW: `P_L` in `shared_b'`, `Z'`, stop `calib.raw_requires_spill` anche con checkpoint dichiarato, `spill.quota_exceeded`; allineamento della review di C0a).

### C9r. Regione di normalizzazione nell'analisi e nella selezione — ~200 righe

Dopo C4 (riusa la sua funzione di `N` sulla regione, non la riscrive); prima di C9, che tocca lo stesso `calibration_analysis.cpp`.

ID: L2 (emendamenti di ADR-16.b e C-01.b §8 di C0a); ADR-16.b §b.5 (controllo termico di `flat.bias`: `N_c` da `Fc = F − B` sulla regione dichiarata; «controllo termico non valutabile» per un canale senza pixel validi nella regione); F-IO-03 CL-11 (la selezione congelata porta la dichiarazione della regione); ADR-16.b §b.9 (parametro dichiarato nell'analisi uguale a quello della ricetta).
Fa: dichiarazione `normalization_region` letta dall'analisi (`analyze_calibration`) e usata per `N_c` del controllo termico; regione nella selezione congelata e nel suo controllo (`verify_selection`), e passaggio dalla selezione al campo della ricetta che C3 ha già definito (in C3 il campo si prova con ricette costruite nel test); regione assente: nell'analisi le catene che calcolano `N` escono dall'insieme ammissibile con motivo `metadata_missing.normalization_region` (lista chiusa di ADR-16.b §b.3, emendata in C0a; ADR-16.b §b.3, riga 210: un dato mancante esclude nell'analisi e ferma nel preflight), le altre restano; stop `invalid_input` (codice fissato da C0a) solo nel nodo e nel preflight; mai «tutta l'immagine» per default.
Aggiornamento dichiarato dei test M3.a (da riportare nel record dell'unità, `docs/evidence/M3c-C9r.md`): ricevono la dichiarazione `full` nei loro ingressi i test che chiamano l'analisi con un flat candidato, verificati con grep sull'albero del worktree: `test_calibration_selection` (T-M3A-CAL-01, 02, 06 e T-M3A-C01-02, chiamate dirette di `analyze_calibration`), `test_calibration_analysis_u6` (T-M3A-C01-06, 07, T-M3A-CAL-08, chiamate dirette), `test_batch_analysis` (parti di T-M3A-04, 05, 06 e 11, via `analyze_batch`; compreso il caso 04a «senza dichiarazioni del flat», dove la catena resta ammissibile solo con la regione dichiarata). Non la ricevono: `test_verify_selection` (`analyze_batch` su un progetto di soli light RAW; selezioni con `flat.none`), `test_inventory` (non chiama l'analisi), `test_master_b14` e `test_master_b3` (`analyze_batch` con soli dark). Con `full` gli esiti restano invariati; un esito che cambia va dichiarato, non adattato.
Test: T-M3C-REG-01 (parte dell'analisi e della selezione: `N_c` dalla sola regione, controllo non valutabile su regione senza pixel validi, selezione con regione diversa da quella del nodo → stop); i test elencati sopra rieseguiti con `full` (esiti invariati); casi senza regione con flat `raw` e con flat `corrected_unnormalized`: escluse con `metadata_missing.normalization_region` le sole catene che calcolano `N`, le altre restano (almeno `flat.none`), nessuno stop dell'analisi; nodo e preflight senza regione → stop.

### C9. Disgiunzione dei frame dei master e covarianza per riferimento — ~300 righe

Dopo C4 e C9r; fusa dopo C6 (parte ledger di T-M3C-VAR-04: le voci della `.b` le costruisce C6); prima di C7.

ID: ADR-17.b §b.3 (H-IND, covarianza fra light con master comuni, rappresentazione senza piani nuovi; ordine delle operazioni del valutatore, risultato non finito e underflow, paragrafi aggiunti da C0c); ADR-16.b §b.3 (`shared_input`); L10, L13.

Fa: nell'analisi, confronto degli insiemi di digest dei frame sorgente dei master del prodotto fra slot diversi e col digest del light; intersezione → le ricette che usano entrambi escono dall'insieme ammissibile con `shared_input` (per ricetta, non per candidato; `B` in due catene non è un'intersezione); funzione pura riusata dal preflight di C7; valutatore per riferimento `Cov(C_i(x), C_j(x)) = Σ ρ_i,M ρ_j,M Var(M)` dai light calibrati, dai master e dalle ricette (L10), con `Fc`, `N` e `Q` per pixel (ADR-17.b §b.2) ricalcolati dalla funzione pura di C4 sugli ingressi del flat: il light calibrato non li porta.
Test: T-M3C-VAR-04 (parte dell'analisi, compresi default e ledger con `shared_input` per ricetta, criterio emendato da L13 in C0a; la parte ledger dopo C6; valutatore: ingressi non finiti uno alla volta, `t_M` e somma in overflow → stop `var.reference_covariance_nonfinite`, prodotto in underflow → valore IEEE senza stop, `ρ_k` in overflow da ingressi finiti → stesso stop con `ρ_k` nel contesto; ingressi iniettati direttamente nella sequenza per pixel di §b.3, che C9 espone al test come funzione pura; chiamata sull'insieme di pixel con un pixel invalido in uno dei due light (per esempio `q = 0`) → nessuno stop, NaN senza calcolo sul pixel invalido e pixel validi vicini col valore atteso; emendamento di C0c in ADR-17.b §b.12); T-M3C-VAR-03 criterio (C) sul valutatore, contro l'oracle esatto della fixture; T-M3A-CAL-01 rieseguito (esiti invariati senza intersezioni).

### C10. Monte Carlo della covarianza — ~300 righe, solo test

Dopo C1, C5, C9. Test sul prodotto, nessun codice di prodotto (come B10 di M3.b).

ID: ADR-17.b §b.12, protocollo MC-lin.
Test: T-M3C-VAR-02 (`B` in entrambe le catene, quattro coppie, `C/N` ∈ {1/2, 1, 2}; controlli senza bias comune); T-M3C-VAR-03 (due light con gli stessi master; controlli con dark diversi e con `x ≠ x'`). Criteri (A), (B), (C) e potenza dal protocollo di C1. Etichetta slow, esecuzione seriale.

### C11a. Rilevazione dei pixel anomali — ~350 righe

Dopo C0b (contratto, marcatura e piano di memoria del job della mappa in ADR-06) e il Gate M3.b. Non usa la ricetta di C3: è un operatore proprio. Contenuto fissato dal contratto di C0b; qui la forma raccomandata in L3.

ID: F-CAL-04 (rilevazione, bordi); estensione C-01.b-bpm (§bpm.1…§bpm.10); ADR-09.b §b.2 (riga c) e §b.4 (riga C-01.b-bpm), D-09.b; ADR-06, «Estensione C-01.b-bpm» (piano del job della mappa).
Fa: operatore che produce la mappa come artefatto di un nodo dai master (o import di una mappa esterna dichiarata, secondo L3); soglie senza default; esito per pixel e conteggi nel report; regola dei bordi del contratto; pianificatore del job col modello di C0b; voce del registro e suite di conformità.
Test (criteri in C-01.b-bpm §bpm.12 e in ADR-06, «Estensione C-01.b-bpm»): T-M3C-BPM-01 (rilevazione su posizioni note: mappa, categorie, conteggi, `m̂` e `M̂` con 0 differenze dall'oracle, classe E con tolleranza 0; artefatto `primary` FITS `BITPIX = 8` riletto; chiave; bit-identità con 1, 2, 4 worker e `tile_rows` ∈ {1, 7, altezza}); T-M3C-BPM-02 (confini delle soglie per le quattro code, invarianza per `x ↦ 2x` e `x ↦ x + 2^k`, dominio delle soglie, classe B); T-M3C-BPM-03 (bordi e geometria: pixel di bordo con la regola dei pixel interni, stop `bpm.mismatch.<campo>`, `bpm.metadata.<campo>`, `bpm.decoder_state_*`); T-M3C-BPM-04 ((a) casi degeneri: `bpm.channel_empty`, `bpm.scale_zero`, `bpm.statistic_nonfinite` prima dei task, avvisi `bpm_single_frame`, `bpm_frame_count_unknown`; (b) fixture a statistiche fissate: `U_alto`, `U_basso`, `R_alto`, `R_basso` nell'intervallo binomiale esatto al livello `α/m`, `α = 10⁻³`, `m = 4`, classe S come controllo di coerenza, parametri nel protocollo C1 versione 2); T-M3C-MEM-02 (casi ba-bi; `bpm_sources` fuori dominio → `resources.planner_input`; job reale con minimo − 1 → stop prima di ogni prenotazione e lettura, minimo → termina con mappa bit-identica, worker esplicito oltre il budget → stop). La voce del registro del job della mappa entra nella suite di conformità di BASE §3 (T-M3BASE-01…22), senza un ID nuovo.

### C11b. Mappa nella calibrazione e propagazione della maschera — ~250 righe

Dopo C8 e C11a.

ID: F-CAL-04 (uso della mappa, propagazione); estensione C-01.b-bpm (§bpm.7, §bpm.10); ADR-03.b §b.19 (marcatura); ADR-16.b §b.1, §b.11 (slot `bad_pixel_map`) e §b.8 (righe della mappa in P-LOST); ADR-06, «Estensione C-01.b-bpm», «Slot della mappa nel piano della calibrazione `.b`».
Fa: slot opzionale della mappa nella ricetta `.b` (chiave), compatibilità di geometria, `roi` e CFA, marcatura nella maschera di uscita, conteggio dedicato nel report, P-LOST sull'artefatto, lettura nel job, maschera scritta nel FITS e riletta. Avviso `bpm_map_majority` nel report della `.b` (definito dal contratto della mappa di C0b): lavoro di C11b. Nessuna interpolazione. La propagazione allo stack la verifica M3.h (§12): qui si prova che la marcatura cade nell'insieme che lo stack scarterà (lo fissa C-07), cioè che il pixel ha un bit acceso, campione e varianza NaN (invarianti di ADR-03, T-M2A-08) e conta in `invalid_pixels`.
Test (criteri in C-01.b-bpm §bpm.12): T-M3C-BPM-05 (mappa del prodotto ed esterna, mono e CFA, con flat e con `flat.none`, residenza intera e a blocchi: maschera di uscita = unione esatta dell'oracle; sui pixel marcati bit 3, campione e varianza NaN, nessun bit di `Q` né `result_nonfinite`; sui pixel con `β = 0` uscita, varianza e maschera bit-identiche a quelle senza mappa, `N` invariata; FITS riletto; `map_pixels`, `map_only_pixels`, `pixels_with_bit`, `invalid_pixels` uguali all'oracle; mappa esterna con un valore 2, un NaN, un HDU `VARIANCE` → `bpm.value`, `bpm.map_invalid_pixel`, `bpm.map_variance`, 0 pixel calcolati; avviso `bpm_map_majority` solo con `map_pixels > ⌊N_c/2⌋`, provato con `N_c` pari e dispari), T-M3C-BPM-06 (prima della selezione: coppia incompatibile, decoder misto o strutturale diverso, slot su ricetta `.a` → codici di §bpm.7, nessun nodo; dopo: file rimosso, byte cambiato, nodo della mappa assente, slot non `current`, artefatto diverso → righe della mappa di ADR-16.b §b.8, `predicate = P-LOST`, `prerequisite = bad_pixel_map.<oggetto>`, 0 uscite, 0 nodi nuovi, 0 calcoli, nessuna voce `omitted`; il ruolo `bad_pixel_map` entra in T-M3BASE-11); estesi T-M3A-C01-09 (i pixel della mappa nell'insieme dei pixel invalidi e nei conteggi per bit dell'oracle) e T-M3C-MEM-01 (slot della mappa, residenza intera e a blocchi, incrementi del riferimento di ADR-06 contro il calcolo a mano); riesecuzioni T-M3C-NODE-01 (slot assente fuori dalla chiave), T-M3A-CAL-05 (righe della mappa di §b.8 in T-M3C-BPM-06), T-M3A-TYP-08 invariato (ADR-03.b §b.19).

### C12. Punto di iniezione per `settle()` — ~150 righe di test, una riga di codice

Test prima, anche prima del Gate M3.b: rossi, perché il sito non esiste. Codice dopo il ff del Gate M3.b e dopo l'emendamento di BASE §2.1 di C0a, scritto da un agente diverso da quello dei test. Forma decisa in L6 (coordinatore, 11/11/2026): la sottoclasse di prova di `sqlite_dag_store` non è istanziabile (costruttore privato, `src/core/include/astro/sqlite_dag_store.hpp:376`; lo store nasce solo da `create()` e `open()`, righe 266-267), e una sottoclasse di `memory_dag_store` non raggiunge i runner dei tipi registrati né `run_job_files`.

ID: BASE OB-01, OB-02 (arresto registrato; eccezione secondaria mai al posto dell'originale), con l'emendamento di C0a; limite di `docs/evidence/M2-gate.md` riga 372.
Fa: `check_fault("job.finish")` in `sqlite_dag_store::finish_job` (`src/core/sqlite_dag_store.cpp:270` su `m3b-gate`), dentro la transazione e prima di `tx.commit()`, come gli altri punti dello store (`commit.*` in `sqlite_files.cpp`, `relink.*` in `sqlite_relink.cpp`, `backup.*`, `migration.statement`, `classify.insert`). Nessun cambio di firma, nessun cambio di comportamento senza injector. Nello store SQLite `finish_job` lo chiama solo `settle()` (`job.cpp:75`): il percorso riuscito chiude il job dentro la transazione del commit (`sqlite_files.cpp:190`).
Test: T-M3C-SETTLE-01: guasto a `job.finish` dentro `stopped`, `unexpected` e `stop_before_work` (`src/core/job.cpp`); l'injector conta le occorrenze di `job.finish` e fallisce su quella della chiamata di `settle()` che il caso vuole colpire; l'eccezione originale si propaga invariata in `stopped` e `unexpected`, mentre in `stop_before_work` uno `stop_error` si rilancia con la stessa categoria e lo stesso codice e il contesto `registrazione_arresto` aggiunto (`rethrow_with_record_failure`, `job.cpp:178-190`, chiamato a `:219`); diagnosi su stderr, nessun artefatto pubblicato, job lasciato `running` nello store (la transazione non si chiude), su ogni tipo del registro. Stato persistito (L6 bis, BASE OB-02; rapporto di C12, correzioni del giro 1; emendamento di C0c): T-M3C-SETTLE-01 lo asserisce su tutti e quattro i percorsi di chiusura fallita (`stopped` con guasto `io`, `stopped` con annullamento, `unexpected`, `stop_before_work`), parametrizzati sui tipi del registro: store chiuso e riaperto da file con una connessione nuova in sola lettura, un solo job sullo slot, stato `running`, nessun artefatto nuovo del nodo. Tre casi su store in memoria (percorso generico `run_job(dag_store&)`) asseriscono `running` sul doppio di prova, che lancia prima di delegare alla base: non possono rilevare lo spostamento del sito dopo il commit, e lo dichiarano. L'ID T-M3C-SETTLE-02, che portava questo controllo, è assorbito in T-M3C-SETTLE-01 e ritirato. Mutazione con `tools/mutate.sh` sulla riga nuova (sito tolto o spostato dopo il commit: il test fallisce). `codegraph impact finish_job` prima del codice; si rilanciano i test che elenca e la suite di conformità.

### C13. Otto combinazioni dall'analisi all'esecuzione e dato reale — ~300 righe, solo test

Dopo C8 e C11b.

ID: C-01.b §9 (T-M3A-C01-10, metriche); §9.9 punti 1-10 del piano; T-CAL-08 (parte M3.c, sintetica e dato reale ottenibile, se L9 sceglie A; intero se sceglie B); NFR-TEST-02; PUB-LFC-01. T-CAL-08 cita F-CAL-04 per i difetti in posizioni note di `FIX-SYN-CAL-08`: i criteri di F-CAL-04 sono quelli di T-M3C-BPM-01…06 e T-M3C-MEM-02 (C-01.b-bpm, «Tracciabilità del testo del piano»), e T-CAL-08 non ne aggiunge e non li sostituisce.
Test: T-M3A-C01-10 (per ogni riga di §b.6 con light FITS, con `D` e `D'`, flat `raw`, `corrected_unnormalized`, `calibrated`; con light RAW le sole celle che raggiunge, L14: default dall'analisi, selezione, nodo, job; uscita entro il bound di §b.12 dall'oracle razionale; flat residuo; metriche nel record); T-M3C-REAL-01 (L12); riesecuzione T-M2F-02 sul percorso `.b`.

## 6. Contratto scientifico per unità

Valido per C4, C5, C6, C9r, C9, C11a. Il testo normativo è in C-01.b, ADR-16.b, ADR-17.b e nel contratto di C0b; qui solo cosa l'unità rende verificabile.

| Aspetto | Regola |
|---|---|
| Modello | `L = B + t_L d + q S + eps`, `D = B + t_L d`, `D' = t_L d`, `F = B_F + t_F d + q K`, `DF = B_F + t_F d`, `DF' = t_F d` (ADR-16.b §b.5) |
| Catene | Cinque del light, sei del flat; `C = Lc/Q` o `Lc`; `B` mai con `D` né con `DF`; `b_L` mai sottratto (C-01.b §1) |
| Offset | `removed`, `known_not_removed`, `unknown` dopo la catena; divisione solo con `removed` o con `flat_division_offset = known_not_removed` (G-OFFSET); il percorso parziale esiste solo con `light.none` su light RAW (C-01.b §1, ADR-16.b §b.7, §b.14; L14) |
| Varianza | Somme di termini non negativi di ADR-17.b §b.2; `N` costante; `Cov(Lc, Q) = Var(B)/N` solo con `B` in due catene; `variance_scope = independent` (tipo e keyword di C4v); ingresso `marginal` → `var.marginal_input` prima del calcolo (ADR-17.b §b.8) |
| Master comuni | Nessun piano in più; `covariance_sources` e valutatore per riferimento (§b.3); frame comuni fra slot → `shared_input` |
| `Q` non valido | Maschera (`q_nonpositive`, `q_nonfinite`, `q_below_min`, `q_unreliable`), mai epsilon |
| NaN e non finiti | Prodotto, quoziente o somma non nulla che dà zero o subnormale → `result_nonfinite`; `C − N` non controllato |
| Bad pixel | Marcatura di ADR-03.b secondo L3, nessuna correzione; formulazione e bordi dal contratto di C0b |
| Light RAW | Solo master del prodotto da RAW (ADR-16.b §b.14): niente `D'`, `DF'`, flat preparati (L14) |
| Errore | Stop tipizzati prima del calcolo; P-LOST senza ricetta diversa né omissione attivata; nessun artefatto (NC-21) |
| Riproducibilità | f64 nell'ordine scritto, un arrotondamento; bit-identico con 1, 2, 4 worker e ogni `tile_rows`; resume bit-identico; nessun seed |

### Interfacce offerte alle slice successive

- **A M3.d** (decisione 1): da C4v, enum e campo `image.variance_scope`, keyword `ASTRVSCP` letta e scritta (anche a blocchi) con i suoi codici, `validate_image` ed `equivalent_content` sul campo, regola di presenza in `operator_output_invariants_hold`, derivati `variance.scope_unknown` e `variance.marginal` di `measure_limits`; uscite `independent` di calibrazione `.a`, `.b` (C5) e master. M3.d aggiunge `demosaic`, la regola «`marginal` con `demosaic`» nello stesso invariante, `channel_covariance`, `CHANCOV`, lo stop del debayer su `marginal` e la parte debayer di T-M3A-TYP-06; dichiara la dipendenza dal codice di C4v. Con la decisione 10 letta alla lettera il codice di M3.d si fonde solo dopo il ff del gate M3.c, non dopo la sola C4v: lo stabilisce il coordinatore (segnalato, non deciso qui).
- **A M3.d** (decisione 30, richiesta di M3.d accolta; aggiunta da C0c): da C5, `metadata.row_order` del light copiato nell'uscita `.b` (C-01.b §7; T-M3A-C01-09 esteso); da C8, nella provenance del nodo `.b`, in forma leggibile dal consumatore, i campi della riga «Crop e geometria CFA» del record del decoder del light RAW (ADR-08.b §2.9): pattern, crop con la parità dei margini, `flip` e gli altri della riga (T-M3C-PROV-01). M3.d dichiara la dipendenza.
- **A M3.e** (decisione 15): da C6, voce «saturazione valutata» per ruolo nel report della `.b`, artefatto dello stesso nodo dell'immagine calibrata; T-M3C-SAT-01. M3.e dichiara la dipendenza e non crea il campo.

## 7. Test e misure

Già nella matrice con criteri fissati nei contratti (questo piano non li ridefinisce): T-M3A-CAL-03, 04, 05, 10, parte M3.c di 09; T-M3A-C01-04, 05, 08…11, parte di esecuzione di 07 (C-01.b §9, ADR-16.b §b.13); T-M3A-TYP-17 (`docs/test-matrix.md` riga 168, stadio M3.c; ADR-03.b §b.13, criterio a riga 545; C6); T-M3C-VAR-01…04 (ADR-17.b §b.12; VAR-01 col criterio emendato da L14); T-M3A-C01-05, CAL-04 e TYP-17 coi criteri emendati in C0a (riga 110 e percorso parziale, L14); T-M3A-TYP-06 (ADR-03.b §b.10, riga 409; matrice riga 157, oggi stadio M3.d), parte calibrazione `.a` e master in C4v, parte `.b` in C5, parte debayer a M3.d (decisione 1); T-M3A-TYP-16, casi con solo `variance_scope` (C4v); T-M3A-TYP-12 e T-M3BASE-23 rieseguiti (C4v); T-CAL-08 (riga 19). **Da aggiungere alla matrice** (C0a), dove il contratto non dà un ID:

| ID | Verifica | Unità |
|---|---|---|
| T-M3C-NODE-01 | Nodo `.b`: stessa ricetta stessa chiave; ogni catena, parametro, slot, stato del decoder o `frame_decoder_states` del master cambiato cambia la chiave; slot non usati assenti; stop di §b.9 senza nodo | C3 |
| T-M3C-REG-01 | Regione di normalizzazione: `N` solo dai pixel validi della regione; regione fuori immagine o non allineata al periodo CFA → stop; regione senza pixel validi → `calib.normalization_invalid`; chiave diversa per regioni diverse; nell'analisi `N_c` del controllo termico dalla sola regione e regione della selezione uguale a quella del nodo; casi della selezione e regione non applicabile di ADR-16.b §b.15 | C4 (calcolo), C9r (analisi e selezione) |
| T-M3C-MEM-01 | Piano della calibrazione `.b` con lo slot `bias` (e la mappa, dopo C11b, ADR-06, «Estensione C-01.b-bpm»): minimo − 1 → stop prima di ogni prenotazione; minimo → termina | C7, C8 (light RAW), C11b |
| T-M3C-MEM-02 | Piano del job della mappa (ADR-06, «Estensione C-01.b-bpm», casi ba-bi): minimo − 1 → stop prima di ogni prenotazione; minimo → termina | C11a |
| T-M3C-JOB-01 | Voci `.b` (FITS e RAW) nella suite di conformità: ambiente FP, cancel, budget, input corrotto, nessun artefatto su errore | C7, C8 |
| T-M3C-SETTLE-01 | `settle()` che fallisce (guasto al sito `job.finish`, contato per occorrenza): arresto originale propagato invariato (in `stop_before_work` stessa categoria e codice, contesto `registrazione_arresto` aggiunto), nessun artefatto; sui quattro percorsi job riletto con connessione nuova in sola lettura `running`, nessun artefatto nuovo del nodo (L6 bis; assorbe T-M3C-SETTLE-02, ritirato: rapporto di C12, correzioni del giro 1; emendamento di C0c) | C12 |
| T-M3C-SAT-01 | Saturazione valutata per ruolo nel report della `.b`, letta dal nodo dell'uscita: `true` con `saturation_adu` dichiarato e bit `saturated` nelle posizioni note; `false` con `saturation_not_evaluated` nel ledger | C6 |
| T-M3C-PROV-01 | Record del decoder del light RAW nella provenance del nodo `.b`, letto dallo store dal nodo dell'uscita: campi «Crop e geometria CFA» di ADR-08.b §2.9 (pattern, crop con la parità dei margini, `flip` e gli altri della riga) uguali a quelli della decodifica del light; light FITS senza record (decisione 30, richiesta di M3.d; aggiunto da C0c) | C8 |
| T-M3C-BPM-01 | Rilevazione su posizioni note, artefatto, chiave, worker e `tile_rows` (classe E, tolleranza 0; C-01.b-bpm §bpm.12) | C11a |
| T-M3C-BPM-02 | Confini delle soglie e parametri (classe B) | C11a |
| T-M3C-BPM-03 | Bordi e geometria delle sorgenti (classe B) | C11a |
| T-M3C-BPM-04 | Casi degeneri e controllo di coerenza S sulla fixture a statistiche fissate (protocollo C1 versione 2) | C11a |
| T-M3C-BPM-05 | Mappa nella calibrazione `.b`: marcatura, NaN, conteggi, rilettura dal FITS, mappa esterna non valida, avviso `bpm_map_majority` | C11b |
| T-M3C-BPM-06 | Coppia mappa–light incompatibile prima della selezione; P-LOST della mappa dopo (ADR-16.b §b.8) | C11b |
| T-M3C-REAL-01 | PUB-LFC-01: righe DFB ottenibili e omissioni dichiarate su 111; ledger, report e coerenza, senza verità | C13 |

**Mappa di tracciabilità** `tests/trace/M3c.tsv`. Deliverable. `trace.py check` (`evaluate`, righe 155-200) chiede test per ogni ID dello stadio e per ogni prerequisito nell'universo M3; `trace.py prereqs F-CAL-06.b` dà fra gli altri ADR-17.b, C-01.b, D-17.b (nessuna riga in `M3a.tsv` né in `M3b.tsv`), ADR-09.b e D-09.b (righe vuote in `M3b.tsv`). C0a scrive lo scheletro: le righe di `M3b.tsv` (la mappa è cumulativa come quella) più tutte le righe qui sotto, con i test elencati come token; ogni unità completa i token dei propri test quando li fonde; durante le unità lo verifica `tools/check.sh` (junit del preset dev, informativo per gli slow); la chiusura con i junit `dev-full` e release (§9 punto 7).

| ID | Test (token) | Unità |
|---|---|---|
| F-CAL-03, F-CAL-03.b | T-M3A-CAL-03 (flat), T-M3C-REG-01, T-M3A-C01-09, T-M3C-VAR-01 (`q_unreliable`) | C4, C9r |
| F-CAL-02, F-CAL-02.b | T-M3C-NODE-01; T-M3A-CAL-03, T-M3A-C01-04, 08; T-M3A-CAL-04, T-M3A-C01-05, T-M3A-TYP-17; T-M3A-CAL-05, T-M3A-C01-07, 11, T-M3C-MEM-01, T-M3C-JOB-01; T-M3A-CAL-09, T-M3A-CAL-10, T-M3C-PROV-01; T-M3A-C01-10, T-M3C-REAL-01 | C3, C5, C6, C7, C8, C13 |
| F-CAL-04 | T-M3C-BPM-01…06, T-M3C-MEM-02 | C11a, C11b |
| F-CAL-06, F-CAL-06.b | T-M3C-VAR-01…04, T-M3A-C01-08 | C4, C5, C6, C7, C9, C10 |
| ADR-16.b | righe di `M3b.tsv` più T-M3C-NODE-01, T-M3A-CAL-03, 04, 05, 10, e i test con ADR-16.b nella colonna «Contratto» della matrice: T-M3A-TYP-17, T-M3C-REG-01, T-M3C-SAT-01, T-M3C-JOB-01, T-M3C-REAL-01, T-M3C-VAR-04, T-M3C-BPM-06 (righe della mappa di §b.8) | C3…C9, C9r, C11b, C13 |
| D-16 | righe di `M3b.tsv` più T-M3C-VAR-04 (default con `shared_input` per ricetta, L13) | C9 |
| ADR-03.b | righe di `M3b.tsv` più T-M3A-TYP-06 (parte M3.c), T-M3A-TYP-17, T-M3C-BPM-05 e T-M3A-C01-09 esteso (§b.19) | C4v, C5, C6, C11b |
| ADR-17.b, D-17.b | T-M3C-VAR-01…04; T-M3A-TYP-06 (parte M3.c, stop su `marginal` di §b.8) | C4, C4v, C5, C6, C7, C9, C10 |
| C-01.b | T-M3A-C01-04, 05, 07…11 (parti M3.c; 09 con `row_order`, C5), T-M3C-SAT-01, T-M3C-PROV-01 (§7, C8), T-M3C-REG-01 (§8), T-M3C-REAL-01, T-M3C-BPM-01…06 e T-M3C-MEM-02 (C-01.b-bpm §bpm.12), più le righe C01 già verdi in M3.a | C4, C5…C8, C9r, C11a, C11b, C13 |
| ADR-09.b, D-09.b | righe di `M3b.tsv` più i test statistici eseguiti dalla slice: T-M3C-VAR-02, 03 (MC-lin) e i test della formulazione P0 della mappa: T-M3C-BPM-01, 02 (classi E e B), 04 (classe S) (C-01.b-bpm §bpm.9); T-M3-ADR09-01 solo se è già un test ctest (stadio Gate M3, riga 284 della matrice) | C10, C11a |
| M3.c | aggregato, nessun test; record `M3-c.md` | gate |

T-M3C-SETTLE-01 chiude un limite del gate M2, non un ID del registro (T-M3C-SETTLE-02 è assorbito in SETTLE-01 e ritirato, C12): nessuna riga nella mappa (che rifiuta ID sconosciuti; una riga di commento lo dice), record in `M3c-C12.md`.

- **Fixture**: `FIX-SYN-CAL-08` (C2a e C2b, parte scena; B2 di M3.b, parte master); DNG sintetici di T-M3A-RAW-02 per il light RAW. Verità scritta nel test, mai col codice del prodotto.
- **Classi delle soglie** (ADR-09.b §b.3, assegnazioni di C-01.b §9 e ADR-09.b §b.5): B per T-M3A-C01-07, 09, 11, CAL-04, 05, 10, VAR-04 e i test nuovi binari; E per C01-04, 05, 08, 10 e CAL-03; regola I per VAR-01 non dyadic; MC-lin per VAR-02, 03; C per il flat residuo delle ricette con omissione; R per PUB-LFC-01.
- **Tolleranze**: zero dove l'oracle verifica esatta ogni operazione; `γ_m` o bound generale di ADR-16.b §b.12 per le uscite; regola I per le varianze; mezzo ulp f32 se l'uscita è f32. Fissate dai contratti prima della misura.
- **Dati reali** (`data/public/zenodo-3254683/`, sola lettura): PUB-LFC-01, mono, bias, `D` (`bias_included`), `DF` (INC) per flat g e i, flat `raw`, un light per filtro, overscan nelle colonne 2048…2079. Non contiene `D'`, `DF'`, flat preparati, CFA o light RAW: quelle catene si provano solo sul sintetico (L12).

## 8. Lacune dei contratti

Il contratto non le decide: fatti, opzioni e raccomandazione in `docs/decisions/M3c-lacune.md`. Decise dal coordinatore l'11/11/2026 (sezione «Decisioni del coordinatore» dello stesso file); C0a le traduce negli emendamenti (C0b per L3), con review.

- **L1** — operatore della ricetta `.b` e rapporto con `.a` (ordine della varianza diverso fra `rows_kernel` e ADR-17.b §b.2; §b.11 scritto come modifica di ADR-16.a). Prima di C3. Decisa A: la `.a` resta con kernel e nodo propri, ma non «invariata»: la sua uscita acquista `ASTRVSCP` per ADR-03.b §b.4, con versione aumentata (C4v).
- **L2** — regione di normalizzazione: C-01.b §8 fissa `N` su tutta l'immagine, cioè il caso che il limite di M2 dichiara non valido. Prima di C2a (variante), C4, C9r.
- **L3** — bad pixel map: nessun contratto, nessuna formulazione P0, nessun bit dedicato (bit nuovo o riuso di `master_invalid`/`source_flagged`). Prima di C0b, C11a.
- **L4** — light RAW nel job `.b`: lettura, spill, memoria. Prima di C8 (testo in C0a).
- **L5** — percorso AVX2 delle catene `.b`. Prima di C5.
- **L6** — punto di iniezione per `settle()`. Prima di C12. Decisa: sito `job.finish` in `sqlite_dag_store::finish_job` (la sottoclasse dello store non è istanziabile), modifica dichiarata della base. L6 bis (chiusura del job fallita), decisa durante il giro di correzioni di C0a: A + C, limite dichiarato in OB-02 e stato `running` persistito, T-M3C-SETTLE-02 (testo emendato da C0c: assorbito in T-M3C-SETTLE-01 e ritirato, rapporto di C12, correzioni del giro 1; emendamento di C0c).
- **L7** — composizione del nodo dalla selezione; un light per nodo. Prima di C3.
- **L8** — voci del registro e job minimo `.b`, con la forma del job minimo della voce RAW (factory o emendamento di BASE §3.1). Prima di C7 (voce FITS) e C8 (voce RAW).
- **L9** — T-CAL-08: stadio M3.s nel registro, M3.c nella matrice e in §21.5. Prima del gate.
- **L10** — casa e interfaccia del valutatore della covarianza per riferimento. Prima di C9.
- **L11** — emendamento ADR-06 per la calibrazione `.b`. In C0a.
- **L12** — dato reale: quali combinazioni e in che forma. Prima di C13.
- **L13** — `shared_input` per ricetta e default di D-16 quando la coppia di priorità massima non è ammissibile. Prima di C3, C9.
- **L14** — light RAW e master esterni (`D'`, `DF'`, flat preparati) non combinabili (ADR-16.b §b.14): alternative di §b.6, job minimo RAW e criteri dei test. Prima di C2b, C5, C7.

## 9. Gate M3.c

Criterio di uscita (§21.5 riga 2685; `plans/M3.md` riga 77): **T-CAL-08: otto esiti dichiarati, nessuna doppia sottrazione; varianza propagata; P-LOST → stop senza sostituzione; resume identico ammesso, difforme rifiutato**. Verificabile così:

1. Un solo run completo, sullo stesso commit, di `ctest --preset dev-full` (sanitizer, slow compresi) e di `release`, ogni test del preset passato. Rilancio del singolo test = diagnosi, non PASS.
2. Test del gate: T-M3A-C01-10 e T-CAL-08 nella forma decisa in L9 (con A la parte M3.c, sintetica e dato reale ottenibile; con B intero) (otto esiti); T-M3A-CAL-03 e T-M3A-C01-04 (nessuna doppia sottrazione, nero non sottratto); T-M3C-VAR-01…04 e T-M3A-C01-08 (varianza propagata); T-M3A-CAL-05 e la parte M3.c di T-M3A-CAL-09 (P-LOST); T-M3A-CAL-10 (resume).
3. Tutti gli altri test di §7 passati, compresi T-M3A-TYP-17 (`measure` dell'uscita `.b`), T-M3A-TYP-06 parte M3.c (C4v, C5), T-M3C-SAT-01, T-M3C-BPM-01…06 e T-M3C-MEM-02 (F-CAL-04 è P0: senza, il gate resta aperto).
4. Rieseguiti: T-M2E-*, T-M2R2-*, T-M2R3-* (uscite `.a` bit-identiche alla linea di base fissata dopo C4v), T-M3A-CAL-01, 02, 06, 08, T-M3A-C01-01, 02, 03, 06, T-M3A-TYP-12, T-M3BASE-23, T-M2F-02, suite di conformità.
5. T-FBK-01 parte M3.c (riga «T-FBK-01 (parte M3.c)» aggiunta alla matrice da C0a): ogni guasto si inietta sul percorso del prodotto e nessun percorso alternativo parte. Test: T-M3A-CAL-05 (righe di §b.8), T-M3A-CAL-06 rieseguito sul nodo (flat `unknown` selezionato), T-M3C-BPM-06 (mappa cambiata), T-M3C-SETTLE-01 (`settle()` fallito; chiusura del job fallita: job `running`, nessun artefatto nuovo del nodo, L6 bis, controllo di T-M3C-SETTLE-02, ritirato, assorbito in SETTLE-01).
6. Dato reale PUB-LFC-01 usato (T-M3C-REAL-01); senza, il gate resta aperto.
7. `python3 -S tools/trace.py check --stage M3.c --map tests/trace/M3c.tsv --build-dir build/dev --ctest-junit <junit dev-full> --ctest-junit <junit release>` pulito, coi junit dei due run del punto 1 (il junit del preset dev non contiene gli slow, `tools/check.sh` riga 145), ogni ID di stadio e ogni prerequisito della mappa coperti; protocollo `M3c-protocollo.md` committato prima del primo record di misura.
8. Review PASS per ogni unità (tetto 2 giri); build pulita dev e release.

Ogni dichiarazione di chiusura cita comando, commit, passati/totali, elenco dei non passati. D-16 e D-17.b diventano `VERIFICATO` solo al gate M3 (i loro verbali), non qui.

## 10. Evidenza

`docs/evidence/M3c-C<n>.md` per unità e `docs/evidence/M3-c.md` per il gate: comando, commit, hash dei dati (SHA-256 di PUB-LFC-01 dal suo record), versioni, ambiente (CPU, RAM, compilatore, preset, worker), esito, limiti. `K` e seed dal protocollo. Metriche di C-01.b §9 (bias residuo, rumore, flat residuo, perdita di segnale, residuo dichiarato) per ogni ricetta di T-M3A-C01-10. Blocchi evidenza rigenerati con `tools/evidence.py`.

## 11. Rollback e rischi

- Rollback: ogni unità è un commit coerente. La ricetta `.a` resta registrata con kernel e nodo propri (L1 A); cambia una sola volta, in C4v (keyword `ASTRVSCP` e versione), e da lì T-M2E la riesegue a ogni unità che tocca file condivisi.
- **Catena lunga**: C3 → C8 è sequenziale e passa da file condivisi; il parallelismo vero è solo quello dichiarato in §5 (C4v, C11a, C12, C9r, C9, C10).
- **F-CAL-04 senza contratto** (L3): C0b scrive un contratto, la marcatura in ADR-03.b, una riga di ADR-09.b e il piano di memoria del job della mappa, con review. Un ritardo tiene aperto il gate (P0), non si declassa. Con un bit nuovo (L3, opzione 3A) cambiano `bit_names` e `reserved_mask` (confine condiviso con master, report e lettori FITS): impatto e versioni in L3.
- **Regressione di `.a`**: portare `.a` sul kernel nuovo cambierebbe gli ultimi bit della varianza a chiave invariata (L1). Il piano lo evita (L1 A).
- **Nodi `.a` e master `stale`** (C4v): `ASTRVSCP` cambia i byte delle uscite di calibrazione `.a` e master sotto la stessa chiave, quindi le versioni salgono (`calibration_algorithm_version` 1 → 2, `master_algorithm_version` 4 → 5) e ogni nodo `.a` e master già prodotto, con i nodi a valle `from_node`, diventa `stale` e va rieseguito. Si dichiara nel record di C4v con le chiavi cambiate; campioni, varianza e maschera restano bit-identici (provato in C4v).
- **Portata con import da file** (C4v): ADR-03.b §b.4 chiede la portata su ogni immagine prodotta da un operatore con varianza (riga 325) e la lascia assente per un file letto senza keyword (riga 327); un import (`io.import`) di un FITS con `VARIANCE` senza `ASTRVSCP` sta fra le due regole, e T-M3BASE-23 rieseguito lo espone se la suite lo costruisce. Si porta al coordinatore prima del codice di C4v, non si risolve nell'unità.
- **Sito di iniezione nella base** (C12, L6): un `check_fault` in più in `sqlite_dag_store::finish_job`; emendamento di BASE §2.1 in C0a; nessun cambio senza injector, verificato dalla suite di conformità e dai test dello store rieseguiti.
- **Analisi di M3.a toccata** da C9r (dichiarazione della regione nel controllo termico, L2) e da C9 (esclusione per ricetta, L13): T-M3A-CAL-01 e 02 si rieseguono in entrambe; un cambio di esito di quei test va dichiarato, non adattato.
- **Test statistici lunghi** (C10): `K = 4000` realizzazioni per statistica; esecuzione seriale, mai alzare il timeout.
- **Dato reale povero**: PUB-LFC-01 non copre `D'`, `DF'`, flat preparati, CFA, light RAW; le catene con due sottrazioni hanno solo il sintetico.
- **Light RAW ristretto** (L14): con light RAW solo master del prodotto da RAW, quindi sei catene su undici; le altre si provano solo con light FITS.
- **Memoria**: cinque ingressi con varianza, più la mappa e il light RAW nello spill, più il job della mappa; i modelli di ADR-06 vanno estesi prima del codice (L11 in C0a, job della mappa in C0b).
- **Review**: con Argon senza quota, revisore Agent Opus separato (§4); tetto di 2 giri tenuto dal coordinatore.
- Una funzione P0 mancante blocca la milestone: nessuna catena, nessun pezzo del report, nessuna parte della mappa si declassa a P1.

## 12. Divergenze registro e riepiloghi

Il registro (appendice D) vince.

- **T-CAL-08**: il registro lo mette a stadio M3.s (riga 3548); §21.5 (riga 2685), `plans/M3.md` (riga 77) e `docs/test-matrix.md` (riga 19) lo legano all'uscita di M3.c. Proposta in L9.
- **ID `T-M3A-*` eseguiti in M3.c**: nati nei contratti di M3.a (C-01.b, ADR-16.b) con unità «c» assegnata; si conserva l'ID.
- **Regione di normalizzazione e `settle()`**: in `plans/M3.md` (righe 19 e 77) come limiti ereditati dal gate M2; nessun nodo del registro e nessun testo normativo. Restano nel piano perché chiudono limiti dichiarati, con L2 e L6.
- **Coverage** (`plans/M3.md` riga 77, «propagazione completa di ... coverage»): C-01.b §7 stabilisce che la calibrazione non produce coverage e propaga la validità coi bit; seguito il contratto.
- **F-CAL-04**: requisito P0 del registro senza contratto, senza formulazione in ADR-09.b e senza bit dedicato in ADR-03; C-01.b e ADR-16.b lo dichiarano fuori da sé. Si colma con C0b prima del codice.
- **Propagazione della maschera allo stack e al post-processing** (F-CAL-04, «la maschera si propaga»): la verifica sullo stack è di M3.h (C-07: che lo stack scarti i pixel con un bit acceso lo fissa C-07; ADR-03, righe 46-49, dice solo che quel pixel ha campione e varianza NaN, riga 48), quella sul post-processing degli operatori che la consumano. M3.c prova solo che la marcatura cade in quell'insieme (C11b, T-M3C-BPM-05).
- **Pesi** (F-CAL-06, «propaga ... pesi»): li definisce lo stack (C-07, §10.8 del piano, slice M3.h); M3.c consegna varianza e maschere da cui nascono.
- **Ordine delle unità e ordine del registro**: il registro mette F-CAL-03.b prima di F-CAL-02.b e F-CAL-04 prima di F-CAL-06.b. Le unità seguono le dipendenze del codice: C3 (nodo `.b`, parte di F-CAL-02.b) precede C4 (F-CAL-03.b) perché C4 lavora sul tipo della ricetta; C11a parte in parallelo dalla fase 1; C9 e C10 (F-CAL-06.b) precedono C11b (F-CAL-04). Gli stati seguono comunque il registro: F-CAL-03.b chiude con C4 e C9r, F-CAL-02.b con C8 e C13, F-CAL-04 con C11b, F-CAL-06.b solo dopo F-CAL-04.
- **Limite delle slice attive** (`plans/M3.md`, «Ordine proposto»): sostituito dalla regola del carico (`CLAUDE.md`, «Modelli e parallelismo»: quattro deleghe al massimo nel 70% di CPU e RAM, file distinti, un agente per worktree; decisione 10 del coordinatore, 11/11/2026), che vale anche fra le unità di questo piano.
- **T-M3A-TYP-06**: la matrice (riga 157) lo mette a stadio M3.d; per la decisione 1 del coordinatore si divide: calibrazione `.a`, `.b` e master a M3.c (C4v, C5), debayer a M3.d. Lo stesso per i casi di T-M3A-TYP-16 che chiedono solo `variance_scope` (`plans/M3a.md` righe 192-211, «A M3.d»): passano a C4v. Riga aggiornata in C0a.

## 13. Chiusura

Stato del gate: aperto. Alternative scartate: nessuna in questo piano (le scelte di metodo sono nei contratti; le alternative delle lacune sono in `docs/decisions/M3c-lacune.md`).

## 14. Prossimo comando

`python3 -S tools/trace.py ids --stage M3.c`; `git status --short --branch`; `codegraph sync`. Primo passo, anche prima del Gate M3.b: C0a (emendamenti dalle decisioni dell'11/11/2026, scheletro di `tests/trace/M3c.tsv`) e C0b (contratto della mappa, L3 decisa 1C + 2A + 3B) in parallelo con C1 e con C2a (fixture, agente Opus); i test rossi di C12 al primo slot libero. Dopo il ff del Gate M3.b, in parallelo: C3, C4v, C11a e il codice di C12. Primo test rosso dopo il Gate M3.b: T-M3C-NODE-01, due ricette `.b` uguali danno la stessa chiave e un `frame_decoder_states` cambiato nel master `from_node` la cambia.
