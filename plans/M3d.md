# ExecPlan M3.d: debayer Bayer dopo la calibrazione CFA (F-CAL-08)

Stato: **PLANNED** (bozza per il coordinatore). Convenzione: `PLANS.md`. Piano madre: `plans/M3.md` (riga 78 della slice M3.d, «Base comune», «Questioni aperte», «Dati pubblici e blocchi», riga 104 della tabella dei test). Modello di formato: `plans/M3b.md`. Slice precedente: `plans/M3c.md` (piano riconciliato nel worktree `m3c-c0c`, sola lettura; citato per sezione e unità). Lacune e domande: `docs/decisions/M3d-lacune.md` (L1…L16, tutte decise dal coordinatore: L5, L12 e L13 con le decisioni sulle interfacce fra le slice, `docs/decisions/M3-interfacce.md`, citate qui come «punto N» o «decisione N»; le altre al punto 69 della stessa raccolta, registrate in D0a). Punti applicati: 1, 2, 3, 4, 9, 10, 15, 16, 17, 18, 19, 23, 30, 32, 34, 36, 45, 47 (a), 57 (a), 61 (e), 63 (a), 63 (d), 65 (a), 69. Riconciliazione delle interfacce con le decisioni e con le richieste delle altre slice: `docs/decisions/M3d-lacune.md`, sezione «Riconciliazione delle interfacce». Nei rimandi fuori da questo piano le unità si citano col prefisso `M3d-` (`M3d-D8`), per non confonderle con le decisioni D8, D11 e D13 di `docs/contracts/ADR-06-budget-scheduler.md` (righe 204, 249, 276, 280).

## 1. Ambito

Perimetro dal registro (`python3 -S tools/trace.py ids --stage M3.d`): **F-CAL-08** e la consegna **M3.d**. Testo di accettazione nel piano attivo `ASTRO_POSTPROCESSING_PLAN_v2.2.1.md`:

- F-CAL-08 (riga 1847): debayer Bayer dopo le correzioni CFA o il passthrough scelti a priori, senza master universalmente obbligatori; nessun passthrough dopo errore; test di aliasing, colore, risoluzione e pattern; riconosce Bayer e X-Trans senza applicare pattern errati silenziosamente; X-Trans rinviabile con dichiarazione esplicita.
- C-03 (§10.4, righe 1387-1403, undici campi): interpolazione, non misura dei canali mancanti; incertezza diversa fra canale misurato e interpolato; CFA con pattern noto, offset e rotazione dichiarati, dopo le correzioni o un passthrough esplicito; dati lineari e limiti radiometrici dichiarati (campo 2, riga 1392); mono e RGB non passano dall'operatore; scelta per errore colore, aliasing e risoluzione; f32, nessun clipping dei negativi, guadagni di canale separati; pattern ignoto → rifiuto.
- §8.4 (riga 968), §8.12 punto 2 (riga 1144), §9.5 (riga 1274): debayer dopo la calibrazione; «riconosce pattern, offset e rotazione» (riga 968); pattern ignoto → rifiuto; dopo un errore niente passthrough né altra calibrazione.
- Uscita §21.5 (riga 2686): test di aliasing, colore e pattern; rifiuto del pattern ignoto. Gate di `plans/M3.md` riga 78: aliasing, colore, risoluzione e pattern entro soglia; pattern ignoto o incoerente col crop → stop; nessun passthrough dopo errore.

Dentro, con i contratti che già lo fissano:

- contratto **C-03** (non esiste in `docs/contracts/`; nel registro ha stadio `M3.entry`, riga 3432, `decided_by ADR-09.b`, riga 4116): prima unità, documento con review;
- formulazione P0 già fissata da ADR-09.b §b.2 riga d (`docs/contracts/ADR-09-algoritmi.md` riga 36): interpolazione lineare a pesi fissi per fase CFA, un solo kernel P0 scelto in C-03 con la regola di §b.1 (righe 23-27: metriche, soglie, fixture e criterio prima del confronto, fixture di sviluppo disgiunte da quelle del gate, un solo metodo nominato); criteri del campo 9 da ADR-09.b §b.5 riga 122;
- tipi `demosaic` dell'uscita già scritti in ADR-03.b: `image.demosaic`, `sample_kind`, keyword `ASTRD*` (§b.3, §b.8, §b.9), oggi **assenti dal codice**; casi 3-6 di OB-20 (`plans/M3a.md` righe 215-224; `docs/contracts/BASE-confini.md` riga 260). Il tipo `variance_scope`, la keyword `ASTRVSCP`, la validazione e la portata nei produttori esistenti sono di **M3.c** (deciso dal coordinatore, punto 1): M3.d ne usa il codice (§2, §6.1);
- blocco fra canali `image.channel_covariance` con HDU `CHANCOV` e controllo di semidefinitezza (ADR-17.b §b.4, `docs/contracts/ADR-17-varianza.md` righe 211-226), assente dal codice; T-M3C-VAR-05 (riga 402);
- varianza dei campioni misurati e interpolati (ADR-03.b §b.3 «Varianza dei campioni»), righe del debayer per i consumatori a valle (ADR-17.b §b.1 «Righe», §b.3, §b.4 «Per riferimento»);
- ammissione dell'ingresso (fase, linearità, layout, `variance_scope` con la regola della portata assente di L16, orientamento di L14, limiti radiometrici di L15), stop del pattern ignoto o incoerente col crop, X-Trans rinviato con dichiarazione;
- job del debayer con registro, suite di conformità, modello di memoria ADR-06, report e provenance di pattern, offset e metodo (C-03 campi 7 e 10);
- catena calibrazione → debayer con la ricetta di passthrough `light.none` + `flat.none` (combinazione 000, ADR-16.b §b.6 riga 275) e con una ricetta completa; nessun passthrough dopo errore;
- dato reale PUB-CFA-01 (`docs/datasets/PUB-CFA-01.md`).

Fuori: debayer X-Trans (rinviato, §12); metodi a pesi dipendenti dai dati (edge-aware, RCD) e drizzle CFA o Bayer (ADR-09.b riga d; F-STK-06 è P1 a stadio M6.e, piano attivo riga 1871; L1); bilanciamento del bianco e colore (M3.k, M3.q); tipo `variance_scope`, keyword `ASTRVSCP` e portata `independent` sulle uscite della calibrazione `.a`, `.b` e dei master (M3.c, deciso dal coordinatore, punto 1); composizione delle righe e pullback generico (M3.g, G7, deciso dal coordinatore, punto 3); uso delle righe del debayer nel pullback, nel resampling e nello stacking (T-M3C-VAR-06, 07, 08: M3.g, M3.h); mescolamento dei canali con il blocco fra canali (T-M3C-VAR-09, M3.k); validità di `demosaic` dopo altre operazioni (ADR-03.b §b.3: C-06 in M3.g, C-09 in M3.k); coverage (T-M3A-TYP-07, M3.g); export finale e sidecar (C-10.b, M3.s); kernel AVX2 dedicato (L7); GUI (M4); GPU (M7).

## 2. Prerequisiti e dipendenze reali

- **Gate M3.c DONE**: non ancora (piano committato, codice non iniziato). D.6: `M3.d requires_all M3.c` (riga 4241) e `F-CAL-08` (riga 4242); `F-CAL-08 requires_all F-CAL-06.b, C-03` (righe 3737-3738); `C-03 decided_by ADR-09.b` (riga 4116). `trace.py prereqs M3.d` dà 91 ID; quelli nell'universo M3 (che `trace.py check` controlla) sono 26, F-CAL-08 compreso (elenco in §7, mappa).
- **Dipendenza dal codice di M3.c**: il tipo `variance_scope` (con `ASTRVSCP`, validazione, `measure_limits` dei derivati) nasce in un'unità nuova di M3.c prima di C5 (deciso dal coordinatore, punto 1). Lo usano D4a (invariante «`demosaic` ⇒ `variance_scope = marginal`», OB-20 casi 3-6), D5 (coerenza del blocco con la portata, ADR-17.b §b.4), D6 (uscita `marginal`) e D7 (stop su ingresso `marginal`, ADR-17.b §b.8; portata assente, L16). Il job (D7) usa anche l'artefatto del nodo `.b` e la voce del registro in `job_types.cpp`; la catena (D10) e il dato reale (D11) usano il nodo `.b`; L15 usa il fatto «saturazione valutata» che espone C6 di M3.c (decisione 15: voce per ruolo nel report della `.b`, T-M3C-SAT-01); L14 usa `metadata.row_order` copiato da C5 nell'uscita `.b` (T-M3A-C01-09 esteso) e L3 (1) usa il record del decoder del light RAW che C8 scrive nella provenance del nodo `.b` (T-M3C-PROV-01): richieste di M3.d accolte dal coordinatore (punto 30) e scritte nel piano M3.c riconciliato (C5, C8, «Interfacce offerte alle slice successive»). Regola del coordinatore (punti 10 e 18): nessuna unità di codice di M3.d si fonde prima del ff del Gate M3.c; documenti, protocollo, fixture e test rossi partono prima, ma i test rossi restano nel ramo della loro unità e si fondono solo insieme al codice che li rende verdi (punto 34: «partire prima» non è «fondere prima»). Lettura per unità (punto 47 a): nessuna unità di codice di M3.d è indipendente dal codice di M3.c (D4a, D5, D6 e D7 usano il tipo `variance_scope` di C4v; D7, D10, D11 il nodo `.b`), quindi la regola resta il ff del Gate M3.c per tutte. Il Gate M3.c segue il ff del Gate M3.b, quindi nessun codice di M3.d tocca l'albero prima del ramo `m3b-gate` fuso.
- **Ordine sui file e sui simboli condivisi fra slice** (punti 36, 45, 57 a): l'ordine è quello dei gate secondo `tools/trace.py prereqs`; per `operations.*` e per le tabelle ordinate dei testi condivisi (ADR-03.b §b.14, ADR-06, ADR-17.b) la catena è c → d → g → h → k → j → i → l → m (deciso dal coordinatore, punto 65 a): M3.d è la prima dopo M3.c, D0a (riga `demosaic`) e D7 (`operations.*`) si fondono prima di G0a e G11 di M3.g e di H0 e H3 di M3.h. Eccezione dichiarata dal punto 57 (a): DN3 di M3.l (codice di `measure` dell'antenato lineare, punti 35 e 48 a) tocca `image.hpp`, `validate_image` e il FITS, si fonde dopo C4v di M3.c e per il resto presto. D4a e D5 partono dal testo di `image.hpp`, `image.cpp`, `fits_header.cpp` e `fits.cpp` lasciato da C4v e, se DN3 è già fusa, anche da DN3; se DN3 arriva dopo D4a o D5, è DN3 che riparte dal loro testo. Ricalcolano `codegraph impact` su quell'albero. Emendamenti di testo: ADR-03.b (§b.8, punto «Limiti»: prima D0a di M3.d, poi G0a di M3.g; §b.14), ADR-06, `docs/contracts/BASE-confini.md` e `docs/test-matrix.md` partono dal testo lasciato da C0a, C0b e C0c di M3.c, e per ADR-03.b anche dall'emendamento di §b.13 di DN0 di M3.l (codice nuovo nella lista chiusa); `operations.hpp`/`operations.cpp` e `job_types.cpp` dal testo lasciato da M3.c. D6 chiama `merge_measure`, che DN3 estende al codice nuovo: nessun effetto sul debayer oltre la propagazione.
- **Contratti letti**: ADR-03.b §b.3, §b.4, §b.6, §b.8-§b.11, §b.13, §b.14 (`docs/contracts/ADR-03-pixel-maschere.md` righe 284-330, 340-425, 470-495, 520-555); ADR-17.b §b.1, §b.4, §b.8, §b.10, §b.12, §b.13; ADR-09.b §b.1-§b.5, §b.9; ADR-16.b §b.2, §b.5, §b.6; ADR-08.b §2.3 (crop e pattern, righe 70-81); ADR-07.a; BASE-confini §2 (OB-20), §3; `plans/M3a.md` righe 188-243 (casi spostati, emendamenti alle slice successive); `plans/M3c.md` e `docs/decisions/M3c-lacune.md` (L1, L4, L5, L14 come precedenti).
- **Già fatto**: pattern Bayer `cfa_layout` (`rggb`, `bggr`, `grbg`, `gbrg`, offset 0 o 1; `image.hpp:22-34`); lettore FITS che si ferma su `BAYERPAT` non riconosciuto (`fits.bayer_pattern`, `fits_header.cpp:202`) e su CFA con più piani; decoder RAW che si ferma su X-Trans (`raw.xtrans`, `raw_decode.cpp:188`, T-M3A-RAW-03 e 09) e su celle non Bayer (`raw.cfa_pattern`); bit 9 `support_incomplete` e `reserved_mask = 0xFC00` (B6 di M3.b); `merge_measure`, `measure_limits`, `history_limits` (U1b di M3.a).
- **Codice da estendere** (snapshot del checkout principale, albero `2f4d34e`): `src/core/include/astro/image.hpp` e `image.cpp` (`image`, `validate_image`, `equivalent_content`, `operator_output_invariants_hold`, `measure_limits`), `fits_header.cpp` (`interpret_cfa`, `missing_cards`, `is_interpreted`), `fits.cpp` (HDU di estensione), `operations.hpp`/`operations.cpp` (`operation_kind`, `require_operation_allowed`), `job_types.cpp` (registro). `calibration.cpp` e `master.cpp` non si toccano (la portata nei produttori è di M3.c, punto 1).

`codegraph impact` (checkout principale, albero `2f4d34e`, **senza** il ramo `m3b-gate` non fuso, che cambia `master.cpp` (+165), `job_types.cpp`, `test_conformance.cpp` e aggiunge `test_master_b16.cpp`: `git diff --stat 2f4d34e m3b-gate`; i numeri qui sotto sono quindi incompleti e ogni unità li ricalcola sull'albero dopo il ff del Gate M3.c, che contiene B16 e il codice di M3.c): `validate_image` 166 simboli in 10 sorgenti (`calibration_analysis.cpp`, `calibration.cpp`, `calibration_job.cpp`, `dng_decode.cpp`, `fits_blocks.cpp`, `fits.cpp`, `image.cpp`, `master.cpp`, `raw_decode.cpp`, `raw_import_job.cpp`) e 29 file di test; `equivalent_content` 27 simboli (test: `test_fits`, `test_measure`, `test_decoder_types`, `test_inventory`, `test_calibration_job`, `test_calibration_analysis_u6`, `test_import_real`, `test_master`, `m2e_workflow`); `operator_output_invariants_hold` 29 simboli (test: `test_calibration*`, `test_conformance`, `test_fits`, `test_image`, `test_master*`, `test_measure`, `m2e_workflow`); `merge_measure` (`batch_classification.cpp`, `calibration.cpp`, `master.cpp`, `raw_import_job.cpp`; test `test_master_b5`, `b6`, `b9`, `test_measure`); `require_operation_allowed` (`calibration_analysis.cpp`, `calibration.cpp`, `calibration_job.cpp`, `master.cpp`, `operations.cpp`; test `test_calibration_analysis_u6`, `test_import`, `test_inventory`). Ogni unità rilancia `codegraph impact` sui propri simboli prima del codice e i test che elenca.

## 3. Deliverable

- Contratto: `docs/contracts/C-03-debayer.md` (D0b, undici campi più §b di ADR-09.b; metodo P0 nominato in D3).
- Decisioni ed emendamenti (D0a): decisioni delle lacune registrate in `docs/decisions/M3d-lacune.md` (L1-L4, L6-L11, L14-L16: punto 69); riga `demosaic` della tabella delle operazioni (ADR-03.b §b.14); estensione ADR-06 «piano del job del debayer», con la regola della residenza a blocchi con alone scritta come regola generale di ADR-06 (offerta a M3.l e M3.m, §6.1); limite `max_file_bytes` a 26 byte per campione con `CHANCOV` (ADR-03.b §b.8, L12, deciso dal coordinatore, punto 2); emendamento di `docs/contracts/BASE-confini.md` (OB-20 casi 3-6 coi nomi dei test; obbligo nuovo «`channel_covariance` su ogni `rgb` con varianza prodotto da un operatore», forma verificata da `operator_output_invariants_hold`, presenza dalla suite di conformità dalla voce del registro, prova T-M3BASE-23 e T-M3C-VAR-05); verifica della divisione della riga T-M3A-TYP-06 della matrice (punto 1), già fatta da C0a di M3.c; righe nuove di `docs/test-matrix.md` (§7) e riga «T-FBK-01 (parte M3.d)».
- Protocollo preregistrato `docs/evidence/M3d-protocollo.md` (D1); record del confronto dei candidati `docs/evidence/M3d-confronto.md` (D3).
- Codice (nomi indicativi, la scelta è dell'autore): tipi in `image.hpp`/`image.cpp`, keyword e HDU in `fits_header.cpp`/`fits.cpp`; kernel `src/core/demosaic.cpp` con `src/core/include/astro/demosaic.hpp`; job `src/core/demosaic_job.cpp`; voce in `job_types.cpp`.
- Test: fixture `FIX-SYN-CFA-01` (`tests/fixtures/syn_cfa.hpp` generatore, D2a; `tests/fixtures/syn_cfa_oracle.hpp` oracle razionale con `tests/fixtures/exact_rational.hpp`, D2b), `tests/unit/test_demosaic_*.cpp`, test dei tipi in `test_image.cpp`, `test_fits.cpp`, `test_measure.cpp`.
- Mappa di tracciabilità `tests/trace/M3d.tsv` (scheletro in D0a, una riga per ID, righe dei test da ogni unità, §7) e la sua voce nel ciclo delle mappe di `tools/check.sh` (`step_trace`, riga 150), secondo la decisione 9 del coordinatore.
- Evidenza: `docs/evidence/M3d-D<n>.md` per unità, `docs/evidence/M3-d.md` per il gate; `docs/test-matrix.md` e `STATO.md` aggiornati.

## 4. Metodo per ogni unità

Contratto letto; test scritti da un agente diverso dall'autore del codice e visti fallire; `codegraph impact`; codice; `tools/check.sh` (a passi se oltre 600 s) e `tools/mutate.sh`; review con `tools/review.sh M3d-D<n>-roundN` (Argon; tetto 2 giri); senza quota di Argon, Agent `oh-my-claudecode:code-reviewer` su Opus in contesto separato col prompt `tools/review-template.md`, artefatto in `.omc/artifacts/ask/`; record. Deleghe come Agent sull'abbonamento col modello di `tools/model-routing.tsv` (`STATO.md`). Le soglie non si allentano dopo una misura. Ogni unità che tocca `image.cpp`, `fits_header.cpp` o `fits.cpp` rilancia i test elencati da `codegraph impact` (§2) e T-M2E-*, T-M2R2-*.

## 5. Unità (ordine topologico)

Ordine: **D0a → D0b → {D1, D2a} → D2b → D3** (testo, protocollo, fixture e oracle: anche prima del Gate M3.c e del Gate M3.b). Codice, tutto dopo il ff del Gate M3.c: ogni unità di codice consuma il codice di M3.c (`variance_scope` di C4v, nodo `.b`, `row_order`), quindi vale la regola specifica e non il punto 47 (a) (deciso dal coordinatore, punti 10, 18, 47 a, 61 e e 63 a; §2); i test rossi scritti prima restano nel ramo della loro unità e si fondono col codice (punto 34): **D4a → D5 → D6** (D6 anche dopo D3 e D2b) → **D7** → **D8** → **{D10, D11}** → gate. **D9** (solo test): test rossi scritti dopo D2b e D3, in parallelo a D6; si chiude dopo D6, in parallelo a D7 e D8. La portata della varianza nei produttori esistenti è di M3.c (punto 1).

Parallelismo (il limite è il carico della macchina, CLAUDE.md «Modelli e parallelismo», che sostituisce il limite «due slice attive» di `plans/M3.md` riga 140 per la decisione 10; mai due unità sugli stessi file sorgente; un solo agente per worktree):

| Fase | Unità attive | File che si toccano | Test che partono prima del codice |
|---|---|---|---|
| 0 (prima del Gate M3.c: documenti, fixture, test rossi) | D0a → D0b → {D1, D2a} → D2b → D3 | `docs/`, `tests/trace/M3d.tsv`, riga di `tools/check.sh`; `tests/fixtures/syn_cfa*.hpp`; harness di D3 | test rossi di D4a (T-M3A-TYP-04, 05, 06 parte debayer, OB-20 casi 3-6) e di D5 (T-M3C-VAR-05 parte dei tipi) appena C4v di M3.c (che crea `variance_scope`) è fusa (ne usano il tipo); di D6 (T-M3D-KER-01, VAR-01, MSK-01, ROW-01) appena D3 nomina il metodo; di D9 sulle fixture del gate dopo D2b e D3. Restano nel ramo della loro unità fino al codice (punto 34) |
| 1 (dopo il ff del Gate M3.c) | D4a | `image.*`, `fits_header.cpp` (dal testo di C4v e DN3, punto 57 a) | test di D5 già scritti |
| 2 | D5 | `image.*`, `fits.cpp`, `fits_header.cpp`, `fits_blocks.hpp`, `fits_blocks.cpp` | test di D7 (ADM-01, PAT-01) sull'interfaccia di D6 dichiarata in C-03 |
| 3 | D6; test rossi di D9 | `demosaic.hpp`, `demosaic.cpp`; solo test | test di D7 appena l'interfaccia di D6 è fusa |
| 4 | D7, D9 | `demosaic_job.cpp`, `job_types.cpp`; solo test | test di D8 |
| 5 | D8 | `demosaic_job.cpp`, lettura a blocchi con alone | test di D10 e D11 appena l'interfaccia del job è fusa |
| 6 | D10, D11 | solo test | — |

D4a e D5 condividono `image.cpp` e `fits_header.cpp`: restano in sequenza. Dopo il ff del Gate M3.c nessuna unità di M3.c è in corso su `job_types.cpp`, `image.cpp` o `fits*.cpp`. Parallelo davvero: D1 con D2a; test rossi di D9 con D6 (D9 si chiude dopo D6, in parallelo a D7 e D8); D10 con D11.

File condivisi da quasi ogni unità, fuori dalla regola «file distinti»: `src/core/CMakeLists.txt`, `tests/unit/CMakeLists.txt`, `docs/test-matrix.md`, `tests/trace/M3d.tsv`. Regola di fusione: ogni unità aggiunge solo le proprie righe (sorgenti, eseguibili di test, righe della matrice e token della mappa), non riordina né modifica quelle altrui; fusione per rebase sul ramo aggiornato; un conflitto su questi file si risolve tenendo entrambe le aggiunte e si rilancia `tools/check.sh --step build` prima del ff.

### Modelli per unità (si legge prima di ogni delega)

| Unità | Test (agente diverso dal codice) | Codice | Motivo |
|---|---|---|---|
| D0a, D1 | n/d | n/d | solo documenti (più lo scheletro della mappa e la riga di `tools/check.sh`); nessuna riga nel tsv |
| D0b | Opus | Opus | contratto scientifico nuovo (metriche P con riferimento analitico, varianza, blocco fra canali) |
| D2a | Opus | Opus | generatore della scena band-limited e del zone plate, verità della scena con bound derivato, mosaico, casi degeneri |
| D2b | Opus | Opus | oracle razionale dei kernel candidati sui valori f32 della CFA, varianze, blocco, risposta polifase |
| D3 | Opus | Opus | metriche deterministiche sulle immagini d'uscita, controllo con la risposta polifase, RCD nell'harness, confronto su fixture di sviluppo |
| D4a | Sonnet | Sonnet | tipi `demosaic`, invarianti, keyword |
| D5 | Opus | Opus | semidefinitezza con `ε = 2⁻²¹`, underflow del quoziente, casi al confine |
| D6 | Opus | Opus | kernel in f64 con un arrotondamento, varianza `Σ w² v`, blocco `Σ w_c w_d v`, righe |
| D7, D8 | Sonnet | Sonnet | job, preflight, registro, blocchi con alone, memoria, report (come B16, C7) |
| D9 | Opus | Opus | metriche P sul prodotto contro l'oracle analitico; solo test |
| D10, D11 | Sonnet | Sonnet | catena e dato reale; solo test e record |

Nelle unità di soli test (D9, D10, D11) la colonna del codice vale per il record e le correzioni dei test, come B10 e B17. Righe proposte per `tools/model-routing.tsv` (non modificato da questo piano):

```
D0b	opus	opus
D2a	opus	opus
D2b	opus	opus
D3	opus	opus
D4a	sonnet	sonnet
D5	opus	opus
D6	opus	opus
D7	sonnet	sonnet
D8	sonnet	sonnet
D9	opus	opus
D10	sonnet	sonnet
D11	sonnet	sonnet
```

Ricognizione e passi meccanici (build, suite, mutazioni, conteggi): Haiku.

### D0a. Decisioni ed emendamenti prima del codice — solo documenti

ID: nessuno nuovo. (1) Decisioni del coordinatore sulle lacune aperte (L1-L4, L6-L11, L14-L16; L5, L12, L13 già decise, `docs/decisions/M3d-lacune.md`). (2) Emendamenti, con review: riga `demosaic` della tabella delle operazioni di ADR-03.b §b.14 (L2); estensione ADR-06 «piano del job del debayer» con le residenze e la regola del digest consumato sulle righe d'alone (L6), quest'ultima scritta come regola generale di ADR-06 per ogni operatore con supporto spaziale letto a blocchi (alone ricavato rileggendo per intero, con `read_tile`, i blocchi di P0 che lo contengono, ogni byte verificato contro il digest del suo blocco), così M3.l (AT1, offerta f) e M3.m (SH7) la citano come regola senza riscriverla (richiesta delle loro sezioni delle interfacce); limite `max_file_bytes` in ADR-03.b §b.8: 26 byte per campione con `CHANCOV`, `2^28 · 26 + 16 MiB = 6 672 MiB`, con la frase di §b.8 («Limiti») che oggi attribuisce i 26 byte a `COVERAGE` riscritta (34 byte con `COVERAGE` li porta M3.g in G10; deciso dal coordinatore, punto 2); `docs/contracts/BASE-confini.md`: OB-20, «Prova» dei casi 3-6 coi nomi dei test di D4a, e obbligo nuovo per il blocco fra canali (testo da ADR-17.b §b.4, «Blocco fra canali», punto «Ogni immagine `rgb` con varianza prodotta da un operatore lo porta», forma verificata da `operator_output_invariants_hold`, presenza dalla suite di conformità dalla voce del registro, nasce con l'uscita dell'operatore, prova T-M3BASE-23 e T-M3C-VAR-05 in D5 e D6); per L11 solo la decisione (D0a non scrive testo normativo sul rinvio di X-Trans: la dichiarazione è nel campo 10 di C-03, D0b). (3) Righe nuove della matrice (§7) e riga «T-FBK-01 (parte M3.d)». La divisione della riga T-M3A-TYP-06 in «parte M3.c» e «parte M3.d» e la nota della riga T-M3A-TYP-16 le scrive C0a di M3.c (punti 1 e 17; piano M3.c, «Divergenze», T-M3A-TYP-06): D0a le verifica e non le riscrive. (4) Scheletro di `tests/trace/M3d.tsv` (§7, una riga per ID) e voce `M3.d:tests/trace/M3d.tsv:trace-check-m3d.txt` in `tools/check.sh` riga 150 (punto 9). Ogni emendamento parte dal testo lasciato da M3.c (C0a, C0b, C0c) e, per ADR-03.b, da DN0 di M3.l (§2, punti 36 e 45). Nessun codice.

### D0b. Contratto C-03 — solo documento, con review

Dopo le decisioni di D0a su L1, L2, L3, L4, L8, L9, L11, L14, L15, L16.

ID: C-03 (§10.4 del piano attivo); ADR-09.b §b.1, §b.2 riga d, §b.3, §b.5 riga C-03; ADR-03.b §b.3, §b.6; ADR-17.b §b.1, §b.4, §b.8.
Fa: `docs/contracts/C-03-debayer.md` con i campi 1-11 e: candidati P0 ammissibili, tutti lineari a pesi fissi per fase CFA (nearest, bilineare, Malvar-He-Cutler 2004, filtri lineari fissi nel dominio della frequenza; fonti non lette, da leggere in D0b); tabella dei pesi come dato del contratto; regola dei bordi e dei vicini invalidi (L4) e casi degeneri (immagine più stretta o più bassa del supporto del kernel, 1×N e N×1, dimensioni dispari); ammissione dell'ingresso e codici di stop (L2, L3, L9; orientamento e rotazione, L14; limiti radiometrici, L15; portata della varianza assente, L16); definizione delle metriche (errore colore, aliasing, risoluzione, artefatti), della loro classe e del riferimento con margine (L8; gli artefatti sono metrica del gate per il campo 9, quindi non classe C: ADR-09.b riga 96); criterio di scelta fissato prima del confronto; fixture di sviluppo e del gate con generatori o seed disgiunti (§b.1 punto 2); due oracle separati: quello E del kernel (ingresso = valori f32 della CFA presi come razionali esatti, pesi razionali della tabella) e la verità della scena per le metriche (f64 o `long double` con bound derivato, oppure classe D di ADR-09.b riga 67); nessun clipping dei negativi verificato con campioni CFA negativi (campo 6); varianza dei campioni misurati e interpolati, blocco fra canali, righe (tipo «riga» con l'identità della sorgente nel tipo reale del DAG, `std::string`, §6.1; riga di un campione d'uscita invalido, NaN o bit 9, secondo L4); report e provenance (pattern, offset, metodo, versione, `variance_propagation`, conteggi per piano e per bit); stop tipizzati con 0 calcoli; limiti (H-IND, nessuna misura dei canali mancanti, X-Trans rinviato); ID dei test di §7 col loro criterio. Il metodo P0 resta «da nominare in D3» (§b.1 punto 3).

### D1. Protocollo preregistrato — solo documento

Dopo D0b. ID: C-03 campo 9; ADR-09.b §b.4 e T-M3-ADR09-01. File `docs/evidence/M3d-protocollo.md`: metriche, riferimenti analitici e margini delle soglie P, seed e parametri delle fixture di sviluppo (D3) e del gate (D9), disgiunti; classi E con la regola I per i valori; bound della verità della scena (f64 o `long double`, oppure classe D) usato dalle metriche; tolleranza del confronto «metrica del prodotto = metrica dell'oracle» di T-M3D-MET-01, derivata propagando nella formula della metrica, in aritmetica a intervalli, l'intervallo per campione di T-M3D-KER-01 (regola I più ½ ulp f32); se L1 resta A, margine del divario fra RCD (caratterizzazione di D3) e il miglior candidato lineare oltre il quale il coordinatore propone l'unità P1 edge-aware; tolleranza della catena di T-M3D-E2E-01 come composizione del bound della calibrazione (C-01.b, ADR-16.b §b.12) e di quello del kernel; nessun test statistico previsto (pesi fissi: varianza esatta), da dichiarare. Committato **prima** del primo record di misura (D3); non si modifica dopo.

### D2a. Fixture `FIX-SYN-CFA-01`: generatore — ~350 righe, solo test

Dopo D0b; in parallelo a D1. Generatore e oracle insieme stimati oltre le 600 righe: due unità, come C2a e C2b di M3.c. Generatore in `tests/fixtures/syn_cfa.hpp`, scritto da chi non scrive l'operatore, senza codice di prodotto: scena RGB band-limited (somma finita di sinusoidi) e zone plate, campo costante, rampe e campi polinomiali; verità della scena in f64 o `long double` col bound derivato in D1 (i campioni di sinusoidi e chirp sono irrazionali salvo poche frequenze, quindi la scena non ha una verità razionale), oppure classe D (ADR-09.b riga 67); mosaico arrotondato a f32 per i quattro pattern × quattro coppie di offset: questi valori f32 sono l'ingresso esatto dell'oracle di D2b; crop a offset dispari (L3); varianze distinte per pixel, pixel invalidi e saturi in posizioni note; offset costanti per posizione del periodo (L2, punto c); campioni CFA negativi (dopo una sottrazione del dark con uscita negativa attesa); casi degeneri (larghezza o altezza minori del supporto del kernel, 1×N, N×1, dimensioni dispari).
Test: `test_syn_cfa.cpp` (autoverifica del generatore: mosaico contro la scena entro il bound, conteggi, posizioni dei pixel marcati).

### D2b. Fixture `FIX-SYN-CFA-01`: oracle — ~300 righe, solo test

Dopo D2a. Oracle in `tests/fixtures/syn_cfa_oracle.hpp`, su `tests/fixtures/exact_rational.hpp`: applica la tabella dei pesi di ogni candidato in aritmetica razionale ai valori f32 della CFA presi come razionali esatti (oracle E del kernel, ADR-09.b riga 59); varianza `Σ w² v` e blocco `Σ w_c w_d v` esatti; uscita negativa attesa da ingressi negativi e, per i candidati con pesi negativi, da ingressi positivi; risposta polifase analitica di ogni kernel; righe ricavate dalla tabella del contratto, non dal prodotto.
Test: `test_syn_cfa_oracle.cpp` (somme dei pesi, risposta di un kernel noto contro il calcolo a mano, varianza di un caso 3×3 a mano).

### D3. Confronto dei candidati e nomina del metodo P0 — ~550 righe (harness delle metriche ~300, RCD nell'harness ~250), solo test e documenti

Dopo D1 e D2b. ID: ADR-09.b §b.1 (regola per la scelta fra candidati); C-03 campi 4 e 9. Un harness di misura passa in review prima di misurare (`AGENTS.md`, ciclo, punto 6).
Fa: metriche di ogni candidato sulle sole fixture di sviluppo, in modo deterministico, con la definizione di L8 (immagine d'uscita contro la verità della scena di D2a, stessa formula per ogni metodo): per i candidati lineari l'immagine d'uscita è quella dell'oracle di D2b, e la risposta polifase analitica serve da controllo indipendente del valore, non da definizione; se L1 resta A, anche le metriche di RCD come riferimento di caratterizzazione (classe C, fuori da P0, solo nell'harness e sulle fixture di sviluppo, scritto da una descrizione pubblica e non da codice GPL), calcolate con la stessa definizione sull'immagine d'uscita di RCD, che non ha risposta polifase né oracle razionale: così la condizione «divario grande → unità P1» di L1 confronta grandezze calcolate allo stesso modo sui due lati; record `docs/evidence/M3d-confronto.md`; emendamento di C-03 che nomina un solo metodo P0 e fissa `method`, `method_version`, `measured_preserved`, tabella dei pesi e soglie del gate; review del record e dell'emendamento. Gli altri candidati restano fuori da P0.
Test: nessun test del prodotto; l'harness ha i suoi controlli (risposta di un kernel noto contro il calcolo a mano; per ogni candidato lineare, metrica sull'immagine d'uscita uguale a quella dalla risposta polifase entro il bound di D1; RCD su un campo costante acromatico, che ogni interpolatore deve riprodurre, contro il valore scritto a mano). Se la stima supera le 600 righe, RCD passa in un'unità di soli test D3r prima della nomina, con lo stesso modello (Opus).

### D4a. Tipi `demosaic`, keyword `ASTRD*`, invarianti — ~300 righe

Dopo il ff del Gate M3.c (deciso dal coordinatore, punti 10 e 18). Dipende dal codice di M3.c: il tipo `variance_scope` di C4v (punto 1); i test rossi si scrivono appena C4v è fusa, restano nel ramo di D4a e si fondono col codice (punto 34). Parte dal testo di `image.hpp`, `validate_image` e del FITS lasciato da C4v e da DN3 di M3.l (punto 57 a) e riesegue anche T-M3L-MSR-01 se `codegraph impact` lo elenca.

ID: ADR-03.b §b.3 (tipo, `sample_kind`, invarianti, keyword `ASTRD*`), §b.4 (con `demosaic` presente il valore `marginal`, verificato da `operator_output_invariants_hold`), §b.8 (`equivalent_content`, invarianti di `demosaic`), §b.9 (codici), §b.13 (regola dei codici `samples.interpolated` e `variance.fixed_weight_approximation` con `demosaic`).
Fa: `demosaic_info` e `image.demosaic`; `sample_kind`; `validate_image` (`image.demosaic`); keyword `ASTRD*` lette e scritte, con `fits.demosaic_incomplete`, `fits.demosaic_layout`, `fits.demosaic_value`; `equivalent_content` su `demosaic`; in `operator_output_invariants_hold` le sole regole di `demosaic` (solo `rgb`, `variance_scope = marginal` col tipo di M3.c, codici di OB-20 casi 3-6). Tipo `variance_scope`, `ASTRVSCP`, invariante di presenza della portata e `measure_limits` dei derivati `variance.scope_unknown` e `variance.marginal` sono di M3.c (punto 1).
Test: T-M3A-TYP-04; T-M3A-TYP-05; T-M3A-TYP-06 parte debayer, caso «RGB con `demosaic` e `variance_scope = independent`: invariante falso» (ADR-03.b §b.10, T-M3A-TYP-06), nome `T_M3A_TYP_06_demosaic_independent`; OB-20 casi 3-6 (`plans/M3a.md` righe 220-223) coi nomi propri `T_M3BASE_OB_20_demosaic_03`…`_06`; T-M3A-TYP-12 rieseguito con il campo nuovo (coppie che differiscono solo in `demosaic`: `false`). T-M3A-TYP-16: i casi che chiedono solo `variance_scope` sono di C4v di M3.c (decisione 17; piano M3.c, C4v); qui restano i casi con `demosaic`, cioè OB-20 casi 3-6, già elencati sopra.
Rischio: `validate_image` ha 166 simboli chiamanti (albero `2f4d34e`, da ricalcolare, §2); il controllo nuovo si applica solo con `demosaic` presente, gli altri esiti non cambiano.

### D5. Blocco fra canali `channel_covariance` — ~400 righe

Dopo D4a (stessi file). Dipende dal tipo `variance_scope` di M3.c (coerenza con la portata). Tocca anche la lettura a blocchi (`fits_block_source`, `fits_blocks.hpp:29`): **modifica di un confine condiviso** (lettura degli input), `codegraph impact fits_block_source` (albero `2f4d34e`: test `test_blocks.cpp`, `test_measure.cpp`) ricalcolato sull'albero dopo il ff del Gate M3.c, test elencati rilanciati.

ID: ADR-17.b §b.4 «Blocco fra canali» (tipo, semidefinitezza con `ε = 2⁻²¹`, coerenza con la portata, presenza su ogni `rgb` con varianza prodotto da un operatore, HDU `CHANCOV`, `equivalent_content`); ADR-03.b §b.8 (limite di `max_file_bytes` a 26 byte per campione, deciso dal coordinatore, punto 2).
Fa: `image.channel_covariance`; `validate_image` (`image.channel_covariance`) con la sequenza di operazioni del contratto (`(c / sqrt(v_c)) / sqrt(v_d)`, `det R ≥ −14ε`); HDU `CHANCOV` letto e scritto, con `fits.channel_covariance_without_variance`, `fits.channel_covariance_layout`, `fits.extension_encoding`, `fits.extension_geometry`; controlli di forma del blocco in `operator_output_invariants_hold` (indipendente dal tipo) e verifica della presenza nella suite di conformità, dalla proprietà dichiarata nella voce del registro (OB-21); `max_file_bytes = 2^28 · 26 + 16 MiB` e `CHANCOV` nel picco del preflight se l'HDU esiste; lettura dell'HDU `CHANCOV` nella residenza a blocchi (`fits_block_source`, oggi campioni, `INVALID` e `VARIANCE`) e scrittura a blocchi dello stesso HDU con estensione di `fits_stream_writer` (HDU `CHANCOV`, staging per data unit e piano, header di quattro HDU; modifica dichiarata di un confine condiviso con la calibrazione a blocchi, ADR-06 «Estensione M3.d»; `codegraph impact fits_stream_writer` e test che elenca rilanciati; caso: uscita in streaming byte per byte uguale a `encode_fits` con `CHANCOV`); `operator_output_invariants_hold` e suite di conformità (OB-21: proprietà nella voce del registro, T-M3BASE-23), offerta a M3.k (richiesta IK11 del piano M3.k) e a ogni job a blocchi a valle che legge un RGB del debayer, come G10 di M3.g fa per `COVERAGE`; il debayer non la usa per sé (il suo ingresso è una CFA senza `CHANCOV`).
Test: T-M3C-VAR-05 (parte dei tipi: tutti i casi di invarianti, semidefinitezza, varianze estreme e underflow, `independent` con blocco non nullo, FITS, `equivalent_content`; lettura a blocchi di `CHANCOV` con `fits_block_source` bit-identica alla lettura intera per ogni altezza dei blocchi, con un caso di HDU di geometria sbagliata fermato senza lettura fuori dai limiti; la parte «contro `Σ_x w_c w_d v_x`» sull'uscita del debayer è in D6); T-M2A-05 rieseguito sul confine a 26 byte con `CHANCOV` nel picco (confine passa, confine + 1 si ferma senza allocazione). T-M3A-TYP-11 (limiti con `COVERAGE`, stadio M3.g) si esegue solo in M3.g, dove nasce l'HDU `COVERAGE`; in M3.d il confine a 26 byte lo prova T-M2A-05 (deciso dal coordinatore, punto 30, che precisa il punto 2).

### D6. Kernel del debayer, varianza, blocco, tipo «riga» e righe — ~450 righe

Dopo D3 (metodo e pesi), D5 e D2b. Funzione pura su un'immagine CFA; nessun job.

ID: C-03 campi 1, 3, 6, 7, 8 (con l'emendamento di D3); ADR-03.b §b.3 (`measured`, `interpolated`, varianza, campioni invalidi), §b.6 (bit 9); ADR-17.b §b.1 (righe), §b.4 (blocco), §b.10 (rappresentabilità); ADR-07.a (percorso, L7).
Fa: ogni campione d'uscita `Σ w x` in f64 con un solo arrotondamento al `sample_type`; campione misurato copiato bit per bit se `measured_preserved`; varianza misurata copiata, interpolata `Σ w² v`; blocco `Σ_x w_c w_d v_x`; maschere secondo L4 (unione dei bit dei campioni del supporto, bit 9 sul bordo), campione e varianza NaN sui pixel invalidi del piano; casi degeneri secondo la regola di C-03 (supporto mai completo: bit 9 su ogni campione interpolato); uscita `rgb`, `cfa` assente, `demosaic` con `variance_propagation = linear_weights`, `variance_scope = marginal` (se c'è varianza), stessa unità, fase e linearità dell'ingresso; `header_cards` dell'uscita senza `BAYERPAT`, `XBAYROFF`, `YBAYROFF` (ADR-03.b riga 303: la CFA d'origine di un RGB non usa mai `BAYERPAT`; pattern e offset vivono in `ASTRDPAT`, `ASTRDXOF`, `ASTRDYOF`); `measure` = `merge_measure` dell'ingresso più `samples.interpolated`; tipo generico «riga» (deciso dal coordinatore, punto 3): coppie (identità del campione d'ingresso, `∂uscita/∂ingresso`) con identità = (sorgente dell'artefatto d'ingresso, piano, x, y), dove la sorgente è il riferimento dell'ingresso del nodo nel DAG (`node_input::ref()`: chiave del nodo padre, oppure `input:<sha256>:<size>` per un file), coordinate pixel in base 0 col centro sulle coordinate intere (punto 4), ordine canonico per (sorgente, piano, y, x); funzione delle righe del debayer su quel tipo (§6.1), che per un campione d'uscita invalido segue L4 (decisa: errore tipizzato `invalid_input`, mai riga vuota); nessun clipping dei negativi, nessun guadagno di canale.
Test: T-M3D-KER-01; T-M3D-VAR-01; T-M3D-MSK-01; T-M3D-ROW-01; T-M3A-TYP-04 sull'uscita reale; T-M3C-VAR-05 (parte del debayer: blocco contro `Σ_x w_c w_d v_x` dell'oracle, quattro pattern); OB-20 casi 3 e 6 sull'uscita reale.

### D7. Job del debayer: registro, ammissione, pattern, residenza intera — ~450 righe

Dopo D6, D0a (riga `demosaic`, ADR-06) e il ff del Gate M3.c (punto 10: `job_types.cpp`, artefatto del nodo `.b` come ingresso, fatto «saturazione valutata» di C6, `metadata.row_order` copiato da C5 e record del decoder del light RAW nella provenance del nodo `.b` scritto da C8, punto 30).

ID: C-03 campi 2, 7, 10; ADR-03.b §b.14 (riga `demosaic` di D0a); ADR-17.b §b.8 (`var.marginal_input`); BASE §2-§3; ADR-06 (estensione di D0a).
Fa: voce del registro con job minimo (ingresso FITS CFA `calibrated` dichiarato, come i master esterni dichiarati di `make_calibration`, con `saturation_adu` e la dichiarazione della ricetta sui pixel sopra soglia secondo L15) e suite di conformità; ingresso dal nodo di calibrazione (slot `current`, artefatto, chiave) o da file secondo L2; preflight prima di ogni calcolo: `require_operation_allowed(demosaic, …)` (`op.phase_blocked`, `op.linearity_blocked`), layout e `cfa` (L3), `var.marginal_input`, portata assente con varianza (L16), `ROWORDER` secondo L14 (stop; per un ingresso dal nodo `.b` letto da `metadata.row_order` copiato da C5), limiti radiometrici secondo L15 (voce «saturazione valutata» del report del nodo `.b` a `true`, oppure, per un ingresso da file, `saturation_adu` presente e dichiarazione della ricetta; altrimenti stop), coverage in ingresso (L9), crop incoerente col pattern (L3; per un light RAW contro il record del decoder che C8 scrive nella provenance del nodo `.b`); `flip` del decoder, letto dallo stesso record, registrato nel report, mai uno stop; 0 calcoli del kernel in ogni stop; pianificatore con il modello di ADR-06; residenza intera; scrittura FITS con `VARIANCE`, `CHANCOV`, `INVALID`.
Test: T-M3D-ADM-01; T-M3D-PAT-01; T-M3A-TYP-06 (parte del debayer: ingresso `marginal`, 0 calcoli, nome `T_M3A_TYP_06_demosaic_marginal_input`); T-M3D-JOB-01; T-M3D-MEM-01 (intera).

### D8. Blocchi con alone, determinismo, report — ~300 righe

Dopo D7.

ID: C-03 campi 7, 8, 10, 11; ADR-06 (residenza a blocchi con alone, digest consumato, L6); NFR-REP-01 (report del debayer).
Fa: residenza a blocchi di righe con alone del raggio del kernel; invarianza bit a bit di campioni, varianza, blocco e maschera a `tile_rows` ∈ {1, 7, 64}, worker ∈ {1, 4} e residenza; riapertura del progetto con stessa chiave e stesso artefatto; report e provenance (pattern, offset, metodo, versione, `variance_propagation`, conteggi per piano e per bit, ricetta di calibrazione a monte con la sua chiave).
Test: T-M3D-BLK-01; T-M3D-MEM-01 (blocchi: minimo − 1 → stop prima di ogni prenotazione; minimo → termina); T-M3D-REP-01; T-M3BASE-11 nella variante a blocchi (blocco cambiato dopo la passata P0, riga d'alone compresa).

### D9. Metriche sul prodotto — ~250 righe, solo test

Test rossi dopo D2b e D3, in parallelo a D6; si chiude dopo D6, in parallelo a D7 e D8.

ID: C-03 campo 9 (errore colore, aliasing, risoluzione, artefatti); ADR-09.b §b.3 classi E e P; protocollo D1.
Test: T-M3D-MET-01 sulle sole fixture del gate (generatori o seed disgiunti da D3): metriche calcolate sull'uscita del prodotto uguali a quelle calcolate sull'uscita dell'oracle E entro la tolleranza a intervalli derivata in D1, ed entro la soglia P preregistrata; artefatti secondo L8 (metrica P su fixture a gradino, A-art decisa; mai classe C, ADR-09.b riga 96).

### D10. Catena calibrazione → debayer, nessun passthrough dopo errore — ~300 righe, solo test

Dopo D8 e il ff del Gate M3.c. Non usa C13 di M3.c né i suoi artefatti: costruisce la propria catena col nodo `.b` (C8) e coi light CFA di `FIX-SYN-CAL-08` (C2a: `B` per canale CFA), con `saturation_adu` dichiarato su ogni light della catena (anche quelli costruiti da `FIX-SYN-CFA-01`), così la voce «saturazione valutata» del nodo `.b` è `true` e il debayer ammette l'ingresso (L15).

ID: F-CAL-08 («dopo le correzioni o il passthrough scelti a priori», «nessun passthrough dopo errore»); §9.5 riga 1274; T-FBK-01 parte M3.d; ADR-16.b §b.6 (000 `light.none` + `flat.none`), §b.8 (P-LOST).
Test: T-M3D-E2E-01 (dall'analisi G-CAL all'RGB: ricetta 000 scelta a priori e ricetta completa sui light CFA di `FIX-SYN-CAL-08` e su `FIX-SYN-CFA-01`; ledger della calibrazione col passthrough dichiarato; uscita contro l'oracle con la tolleranza composta di D1); T-M3D-FBK-01 (guasto nella calibrazione dopo la scelta, P-LOST: nessun job del debayer, nessuna uscita, nessuna CFA non calibrata al suo posto; guasto nel debayer: nessuna uscita, nessuna CFA pubblicata nello slot dell'RGB; resume identico ammesso, difforme rifiutato).

### D11. Dato reale PUB-CFA-01 e dichiarazione di X-Trans — ~200 righe, solo test

Dopo D8; in parallelo a D10.

ID: C-03 campo 9 classe R; F-CAL-08 («riconosce Bayer e X-Trans», «X-Trans rinviato con dichiarazione esplicita»); NFR-TEST-02.
Il test legge `data/public` col supporto comune di S2c di M3.s, che si fonde in fase 0 prima del primo test sul dato reale (deciso dal coordinatore, punto 63 d). Test: T-M3D-REAL-01 (PUB-CFA-01 con le dichiarazioni di L10, `saturation_adu` compreso, sul light prima della calibrazione 000, così il debayer lo ammette per la voce «saturazione valutata» `true` del nodo `.b` (L15); debayer: pattern GRBG dall'header, senza `ROWORDER` (L14), invarianti dell'uscita, campioni misurati bit-identici alla CFA, `sample_kind`, report; nessuna verità dei canali); T-M3D-XT-01 (X-Trans: il RAF X-E1 di PUB-RAW-01 e il DNG 6×6 di T-M3A-RAW-03 si fermano con `raw.xtrans` prima di ogni nodo del debayer; `BAYERPAT` non Bayer in un FITS si ferma con `fits.bayer_pattern`; il report di C-03 dichiara il rinvio); T-M2F-02 rieseguito sul percorso con il debayer.

## 6. Contratto scientifico per unità

Valido per D2a, D2b, D3, D5, D6, D9. Il testo normativo sarà in C-03; qui solo cosa l'unità rende verificabile.

| Aspetto | Regola |
|---|---|
| Modello | `ŷ_c(p) = Σ_i w_{c,φ(p)}(i) x_i` con pesi che dipendono solo dalla fase CFA `φ(p)` e dalla posizione relativa (ADR-09.b riga d). Interpolazione, non misura (C-03 campo 1) |
| Ingresso | CFA Bayer `calibrated`, `linear` (L2); con varianza, `variance_scope = independent` o la regola della portata assente di L16 (mai assente trattata in silenzio come `independent`: NC-21); `marginal` → `var.marginal_input`; mono, `rgb`, `multi_plane`, `cfa` assente → stop (C-03 campo 2) |
| Orientamento e limiti | Pattern e offset riferiti ai dati come memorizzati (ADR-03.a riga 63); `ROWORDER` secondo L14 (stop), `flip` del decoder registrato nel report; limiti radiometrici secondo L15: saturazione valutata a monte con esito positivo, oppure, per un FITS importato, `saturation_adu` presente e trattamento dichiarato dalla ricetta dei pixel sopra soglia senza bit `saturated`; mai ammessi in silenzio (C-03 campo 2) |
| Casi degeneri | Larghezza o altezza minori del supporto del kernel, 1×N, N×1, dimensioni dispari: regola di L4 (con l'opzione raccomandata A: supporto incompleto → bit 9, nessuno stop); geometria d'uscita uguale a quella d'ingresso; casi in T-M3D-MSK-01 |
| Varianza | Misurato: copiata. Interpolato: `Σ w² v`, esatta sotto `diagonal_independent` anche con pesi negativi (ADR-03.b §b.3). Uscita `marginal` (§b.4) |
| Blocco fra canali | `Cov(ŷ_c, ŷ_d) = Σ_x w_c(x) w_d(x) v_x`; nullo dove i supporti sono disgiunti, non nullo dove si condividono campioni (ADR-17.b §b.4) |
| Righe | Tipo «riga» creato qui (punto 3): coppie (identità del campione d'ingresso = sorgente nel DAG, piano, x, y in base 0; peso) in ordine canonico (sorgente, piano, y, x), funzione pura di ingresso e parametri del nodo; esatte (ADR-17.b §b.1); campione d'uscita invalido secondo L4 |
| Oracle | E del kernel: valori f32 della CFA come razionali esatti, pesi razionali (ADR-09.b riga 59). Verità della scena per le metriche: f64 o `long double` col bound di D1, oppure classe D (riga 67); le due parti restano separate |
| Bordi e invalidi | Secondo L4: un campione invalido non entra mai nei pesi col suo valore (ADR-03.b §b.3); supporto fuori immagine → bit 9 |
| Numerica | f64, un arrotondamento al tipo d'uscita, nessun clipping (ingressi negativi e uscite negative verificati, mutazione «clamp a 0» rilevata), regola di rappresentabilità di ADR-17.b §b.10 |
| Determinismo | Pesi e versione fissi; bit-identico a ogni residenza, `tile_rows`, worker, e fra percorsi scalare e AVX2 col codice comune (L7) |
| Errore | Stop tipizzati prima di ogni calcolo; nessun cambio di metodo, nessun passthrough, nessuna uscita su errore (NC-21) |

### 6.1 Interfacce attese dalle slice precedenti e offerte alle successive

Assunzioni da riconciliare fra i piani. Ognuna cita la fonte; dove la fonte manca, la domanda è in `docs/decisions/M3d-lacune.md`.

**Attese da M3.c** (`plans/M3c.md`, piano riconciliato nel worktree `m3c-c0c`; sezione «Interfacce offerte alle slice successive», voci «A M3.d»):

- Uscita della calibrazione `.b`: immagine `cfa` con `cfa` copiato dal light (pattern e offset), `sample_type` del light, `phase = calibrated`, `lin = linear`, `unit = adu`, `measure` con i codici `calib.*` (C5 e C6), maschera con l'unione di `support_incomplete` degli ingressi e i bit di `Q`, nessuna coverage (C5), varianza con `variance_scope = independent` (C5; voce «A M3.d» della decisione 1).
- Tipo `variance_scope` con `ASTRVSCP`, validazione, `measure_limits` dei derivati e portata `independent` sulle uscite `.a`, `.b` e dei master: unità nuova di M3.c prima di C5, con le versioni dei nodi aumentate e i nodi `stale` dichiarati; linea di base di «T-M2E con uscite `.a` bit-identiche» fissata dopo quell'unità (deciso dal coordinatore, punto 1): è C4v del piano M3.c. La `.a` cambia solo `ASTRVSCP` e versione per ADR-03.b §b.4, dentro C4v. Nessuno stop `var.marginal_input` nel master (decisione 19: il master rifiuta già ogni ingresso con varianza, `master.input_variance`). Divisione di T-M3A-TYP-06: parte `.a`/`.b`/master a M3.c, parte debayer a M3.d (D4a, D7).
- T-M3A-TYP-16 (decisione 17): i casi che chiedono solo `variance_scope` sono in C4v; i casi con `demosaic` (OB-20 casi 3-6) restano a D4a.
- Voce «saturazione valutata» per ruolo nel report della `.b`, esposta da C6 di M3.c (decisione 15; piano M3.c, C6 e T-M3C-SAT-01): booleana, `true` con `saturation_adu` dichiarato e bit `saturated` accesi, `false` con `saturation_not_evaluated` nel ledger; il report è artefatto dello stesso nodo dell'immagine calibrata e si legge dal nodo `from_node` dell'ingresso. L'ammissione del debayer la legge secondo L15: solo `true` ammette; un'immagine letta da file non ha la voce e segue il ramo «FITS importato» di L15.
- Fase `calibrated` anche per la ricetta di passthrough 000 (ADR-16.b §b.5 riga 258); il ledger dice che cosa è stato corretto e se la ricetta è il passthrough (ADR-16.b §b.10, C6). D10 legge dal ledger, non dal nome del nodo, che la ricetta era 000.
- **Richieste a M3.c, accolte dal coordinatore (punto 30)** e scritte nel piano M3.c riconciliato (aggiunte da C0c): (a) **C5** copia `metadata.row_order` dal light all'uscita `.b` (assente nel light, assente nell'uscita; T-M3A-C01-09 esteso), e il controllo di L14 sulle CFA del progetto lo legge da lì; (b) **C8** scrive nella provenance del nodo `.b`, in forma leggibile dal consumatore, il record del decoder del light RAW con i campi della riga «Crop e geometria CFA» di ADR-08.b §2.9: pattern risultante, crop `{x0, y0, w, h}` con la parità dei margini, `cfa_color_index` e `flip` (T-M3C-PROV-01, letto dallo store dal nodo dell'uscita; light FITS senza record). Lo usano il controllo «crop incoerente» di L3, opzione A, e il report del debayer per `flip` (L14). M3.d dichiara la dipendenza dal codice di C5 e C8.
- Il light RAW con `light.none` lascia il nero non sottratto (`calib.offset.known_not_removed`, ADR-16.b riga 231); il debayer lo ammette e lo propaga con `merge_measure` (L2, punto c).
- Job e nodo `.b`: slot `current` con artefatto FITS pubblicato; un nodo fermato non pubblica (BASE §3.2 (c)); il debayer prende l'ingresso con la chiave del nodo `.b` nei propri parametri. Light CFA di `FIX-SYN-CAL-08` (C2a: `B` per canale CFA) per D10.

**Offerte a M3.e e seguenti**:

- Immagine `rgb` con `demosaic` (metodo, versione, `source_cfa`, `measured_preserved`, `variance_propagation = linear_weights`), `variance` per piano `marginal`, `channel_covariance` sempre presente con la varianza, maschera per pixel e per piano, `measure` con `samples.interpolated`. La detection può usare canali o luminanza ma non deduce i canali mancanti (C-03, nota a riga 1403); `sample_kind` dice quali campioni sono misurati. Per la decisione 7 del coordinatore il dominio di C-04 (M3.e) sono i light calibrati `independent`: l'RGB del debayer, `marginal`, non è un ingresso di M3.e in P0. F-REG-01 non dipende da F-CAL-08 nel registro (riga della slice M3.e): mono e CFA non debayerizzati non passano dal debayer.
- Tipo generico «riga» e funzione delle righe del debayer (D6), deciso dal coordinatore (punto 3): M3.d li crea come primo produttore. Firma indicativa, fissata da C-03 in D0b: `struct sample_ref { std::string source; std::uint32_t plane; std::uint32_t x; std::uint32_t y; }`, dove `source` ha il tipo reale delle chiavi del DAG (`std::string`: `artifact_record::node_key`, `src/core/include/astro/dag_store.hpp:23`; chiavi col prefisso `node_key_prefix`, `node.hpp:17`; un tipo `node_key` non esiste) e vale il riferimento dell'ingresso del nodo del debayer (`node_input::ref()`, `node.hpp:21-28`: chiave del nodo padre, oppure `input:<sha256>:<size>` per un file) (coordinate pixel in base 0, centro del pixel sulle coordinate intere, punto 4); `struct row_term { sample_ref input; double weight; }`; `using row = std::vector<row_term>` in ordine canonico per (`source` in ordine dei byte, `plane`, `y`, `x`), senza duplicati; `demosaic_rows(const image& cfa_input, const std::string& source, std::uint32_t plane, std::uint32_t x, std::uint32_t y) → row`, funzione pura di ingresso e parametri del nodo; per un campione d'uscita invalido sul piano (NaN, bit 9 compreso) il risultato lo fissa C-03 secondo L4 (decisa: errore tipizzato `invalid_input`, mai una riga vuota, che dichiarerebbe varianza nulla), con un caso in T-M3D-ROW-01. Composizione e pullback generico in M3.g (G7, punto 3; G4 usa come `source` il riferimento `node_input::ref()` di questa firma); consumatori: M3.g (T-M3C-VAR-06, 07), M3.h (T-M3C-VAR-08; misure sulla pila, H7c e H7d, decisioni 23 e 27); attraverso G7 anche M3.k (IK6, K9), M3.l (O2 e AT2, che convertono le righe della trasformata nel tipo «riga») e M3.i (E0), che lo citano con questa identità e quest'ordine. Nessun consumatore in M3.e: E8g non esiste (decisione 23; piano M3.e, §7.1, riga «M3.d → e»). Tabella dei pesi come dato di C-03, così i test a valle ricavano le righe in modo indipendente.
- `max_file_bytes`: 26 byte per campione con `CHANCOV` in D5; 34 byte con `COVERAGE` in M3.g (G10), con l'emendamento della frase di ADR-03.b §b.8 («Limiti») in due passi, prima D0a di M3.d, poi G0a di M3.g (deciso dal coordinatore, punto 2). T-M3A-TYP-11 si esegue solo in M3.g (punto 30). Il piano M3.g riconciliato (G0a, G10) è allineato: 34 byte sopra i 26 di M3.d, 8 720 MiB.
- `channel_covariance` e HDU `CHANCOV` nascono in D5 di M3.d; `variance_scope` nasce in M3.c (punto 1). Il piano M3.h riconciliato (§2) dichiara la dipendenza da C4v di M3.c e da D5 di M3.d.
- Lettura a blocchi di `CHANCOV` con `fits_block_source` (D5, caso in T-M3C-VAR-05): offerta a M3.k (richiesta IK11 del piano M3.k, che senza di essa usa la residenza intera, L12 di M3.k) e a ogni job a blocchi a valle; insieme alla lettura a blocchi di `COVERAGE` di G10 di M3.g.
- Regola della residenza a blocchi con alone e del digest consumato sulle righe d'alone (D0a, L6, opzione A): scritta in ADR-06 come regola generale, verificata in D8 (T-M3BASE-11 nella variante a blocchi, riga d'alone compresa). M3.l (AT1, offerta f) e M3.m (SH7) la riusano come regola, non come codice del debayer (richiesta delle loro sezioni delle interfacce).
- Regola di validità di `demosaic` dopo altre operazioni: la verificano C-06 (M3.g) e C-09 (M3.k), non M3.d.

## 7. Test e misure

Già nella matrice (`docs/test-matrix.md`) con stadio M3.d: T-M3A-TYP-04 (riga 155), T-M3A-TYP-05 (156), T-M3A-TYP-06 (157; divisa da C0a di M3.c nelle righe «parte M3.c» e «parte M3.d»), parte M3.d di T-M3A-TYP-16 (167; 15 e 16 risultano verdi in M3.a con «parte M3.d di TYP-16 aperta»), T-M3C-VAR-05 (229). Criteri già fissati in ADR-03.b §b.10 e ADR-17.b §b.12: questo piano non li ridefinisce. Assegnazione: TYP-04 → D4a e D6; TYP-05 → D4a; TYP-06 → riga divisa (deciso dal coordinatore, punto 1): parte `.a`/`.b`/master a M3.c, parte debayer a D4a («`demosaic` con `independent`: invariante falso») e D7 (ingresso `marginal`, 0 calcoli); TYP-16 parte M3.d → divisa dalla decisione 17: casi con solo `variance_scope` a C4v di M3.c, casi con `demosaic` (OB-20 casi 3-6) a D4a e D6; VAR-05 → D5 (tipi) e D6 (debayer). Rieseguiti: T-M3A-TYP-12 (D4a), T-M2A-05 (D5, confine a 26 byte), T-M3BASE-23 (D4a, D5: voce OB-20 per tipo e blocco fra canali), T-M3BASE-11 a blocchi (D8), T-M2F-02 (D11).

**Da aggiungere alla matrice** (D0a; criteri fissati in C-03 da D0b):

| ID | Verifica | Classe | Unità |
|---|---|---|---|
| T-M3D-KER-01 | Valori del kernel contro l'oracle razionale (valori f32 della CFA come razionali esatti): quattro pattern × quattro offset; segnali che il metodo riproduce per costruzione (zero); offset costanti per posizione del periodo; campioni CFA negativi con uscita negativa attesa e, se il metodo ha pesi negativi, uscita negativa da ingressi positivi (mutazione «clamp a 0» rilevata); metadati d'uscita (unità, fase, linearità dell'ingresso; nessun guadagno di canale); scalare e `ASTRO_TEST_SIMD=avx2` sulle stesse attese | E (0 o regola I + ½ ulp f32) | D6 |
| T-M3D-VAR-01 | Varianza dei campioni misurati (copiata, bit-identica) e interpolati (`Σ w² v`) con varianze distinte per pixel e pesi negativi; ingresso senza varianza: uscita senza varianza, senza `variance_scope` né blocco, `variance.absent` (L9) | E | D6 |
| T-M3D-MSK-01 | Maschere: unione dei bit sul supporto, bit 9 sul bordo, piano misurato valido con vicini invalidi, saturi, NaN su campione e varianza; casi degeneri: larghezza o altezza minori del supporto, 1×N, N×1, dimensioni dispari | B | D6 |
| T-M3D-ROW-01 | Tipo «riga» (identità (sorgente nel DAG, piano, x, y) in base 0, sorgente da nodo padre e da file, ordine canonico, nessun duplicato); campione d'uscita invalido (NaN, bit 9) secondo L4; righe del prodotto contro quelle ricavate dalla tabella di C-03; segnale `Σ ρ x`; mutazione delle righe a segnale invariato rilevata | B ed E | D6 |
| T-M3D-MET-01 | Errore colore, aliasing, risoluzione e artefatti (secondo L8) sulle fixture del gate; metrica sull'uscita del prodotto contro la stessa metrica sull'uscita dell'oracle E, entro la tolleranza a intervalli di D1 | E (tolleranza di D1) e P (soglie di D1) | D9 |
| T-M3D-ADM-01 | Ammissione: fase `raw` e `prestacked`, linearità `nonlinear` e `unknown`, `marginal`, varianza con portata assente (L16), coverage in ingresso, master al posto del light (L2, L9); limiti radiometrici secondo L15: nodo `.b` con voce «saturazione valutata» `true` → ammesso, `false` → stop; FITS importato senza `saturation_adu` → stop; con `saturation_adu` ma senza dichiarazione della ricetta sui pixel sopra soglia senza bit `saturated` → stop; con dichiarazione «stop» e un pixel sopra soglia non marcato → stop, senza pixel di quel tipo → ammesso; con dichiarazione «marcatura a monte» e la sua origine → ammesso, dichiarazione e origine nella provenance e nel report; 0 calcoli del kernel in ogni stop | B | D7 |
| T-M3D-PAT-01 | Pattern: `cfa` assente, layout `mono`, `rgb`, `multi_plane`; crop incoerente secondo L3 (crop a offset dispari); orientamento secondo L14 (`ROWORDER = 'BOTTOM-UP'`, `ROWORDER = 'TOP-DOWN'`, `ROWORDER` assente; light RAW con `flip ≠ 0`); 0 calcoli negli stop | B | D7 |
| T-M3D-JOB-01 | Voce del debayer nella suite di conformità (FP, cancel, budget, input corrotto, nessun artefatto su errore); light FITS con `BAYERPAT`, `XBAYROFF`, `YBAYROFF`, `saturation_adu` e parametro di L15 → RGB scritto e riletto senza quelle card e senza `fits.cfa_planes` | B | D7 |
| T-M3D-MEM-01 | Piano del job (ADR-06, D0a), intera e blocchi: minimo − 1 → stop prima di ogni prenotazione; minimo → termina | B | D7, D8 |
| T-M3D-BLK-01 | Invarianza bit a bit a residenza, `tile_rows`, worker; riapertura con stessa chiave e artefatto | B | D8 |
| T-M3D-REP-01 | Report e provenance: pattern, offset, metodo, versione, `variance_propagation`, conteggi per piano e bit, ricetta a monte | B | D8 |
| T-M3D-E2E-01 | Catena con ricetta 000 e completa, dall'analisi all'RGB, contro l'oracle (tolleranza composta di D1) | E e B | D10 |
| T-M3D-FBK-01 | Nessun passthrough dopo errore (calibrazione o debayer falliti), resume identico o rifiutato | B | D10 |
| T-M3D-REAL-01 | PUB-CFA-01: coerenza senza verità | R | D11 |
| T-M3D-XT-01 | X-Trans e pattern non Bayer fermati prima del debayer; rinvio dichiarato | B | D11 |

**Mappa di tracciabilità** `tests/trace/M3d.tsv`. Deliverable. `trace.py check` (`evaluate`, righe 155-203) chiede test per ogni ID dello stadio e per ogni prerequisito nell'universo M3 (classi `Delivery` e `Milestone` aggregate). Per M3.d i prerequisiti in M3 sono 26, F-CAL-08 compreso: ADR-03.b, ADR-08.b, ADR-09.b, ADR-16.b, ADR-17.b, C-01.b, C-02.b, C-03, D-09.b, D-16, D-17.b, F-CAL-01.b, F-CAL-02.b, F-CAL-03.b, F-CAL-04, F-CAL-06.b, F-IO-02, F-IO-03, F-IO-04, F-IO-08, G-CAL, NFR-LIC-01.d, M3.a, M3.b, M3.c, F-CAL-08. D0a scrive lo scheletro: le righe di `tests/trace/M3c.tsv` (cumulativa; esiste già nel ramo di M3.c) più le righe qui sotto, **una riga per ID** con le righe dello stesso ID fuse (decisione 9); ogni unità completa i token dei propri test; la chiusura lo verifica con i due comandi espliciti del punto 32 (§9, punto 7), sui junit di `dev-full` e `release` dello stesso run; `tools/check.sh --step trace` usa solo il junit dei test `fast` ed è informativo. I token sono ID di test (`T-XXXX-NN`) o nomi ctest completi; i casi che condividono un ID già verde in un'altra slice hanno nomi propri, così `trace.py check` accerta la parte di M3.d.

| ID (una riga ciascuno) | Test (token) | Unità |
|---|---|---|
| F-CAL-08 | T-M3D-KER-01, VAR-01, MSK-01, ROW-01, MET-01, ADM-01, PAT-01, JOB-01, MEM-01, BLK-01, REP-01, E2E-01, FBK-01, REAL-01, XT-01; T-M3C-VAR-05; T-M3A-TYP-04, 05; `T_M3A_TYP_06_demosaic_independent`, `T_M3A_TYP_06_demosaic_marginal_input` | D4a…D11 |
| C-03 (classe C, non aggregata) | T-M3D-KER-01, VAR-01, MSK-01, MET-01, PAT-01, ADM-01 | D6, D7, D9 |
| ADR-03.b | righe di `M3c.tsv` più T-M3A-TYP-04, 05, `T_M3A_TYP_06_demosaic_independent`, `T_M3A_TYP_06_demosaic_marginal_input`, `T_M3BASE_OB_20_demosaic_03`…`_06` | D4a, D6, D7 |
| ADR-17.b | righe di `M3c.tsv` più T-M3C-VAR-05, T-M3D-VAR-01 | D5, D6 |
| D-17.b | righe di `M3c.tsv` più T-M3C-VAR-05, T-M3D-VAR-01 | D5, D6 |
| ADR-09.b | righe di `M3c.tsv` più T-M3D-KER-01, T-M3D-MET-01 (i test che applicano le classi E e P; M3.d non esegue test statistici, dichiarato in D1); T-M3-ADR09-01 solo se già test ctest (stadio Gate M3, matrice riga 284) | D6, D9 |
| D-09.b | come ADR-09.b | D6, D9 |
| M3.d | aggregato, nessun test; record `M3-d.md` | gate |
| Altri prerequisiti (F-IO-*, F-CAL-01.b…06.b, ADR-08.b, ADR-16.b, C-01.b, C-02.b, D-16, G-CAL, NFR-LIC-01.d, M3.a…c), una riga ciascuno | righe di `M3c.tsv` invariate | D0a |

- **Fixture**: `FIX-SYN-CFA-01` (D2a, D2b), con generatori o seed di sviluppo (D3) disgiunti da quelli del gate (D9); light CFA di `FIX-SYN-CAL-08` (M3.c, C2a) per D10. Verità scritta nel test, mai col codice del prodotto.
- **Classi delle soglie** (ADR-09.b §b.3, criteri di §b.5 riga 122): E per i valori, la varianza e il blocco (0 sui casi esatti, altrimenti regola I e ½ ulp f32) e per il confronto delle metriche fra prodotto e oracle (tolleranza a intervalli di D1); P per errore colore, aliasing e risoluzione, «calcolati in modo deterministico dalla risposta del kernel sulla fixture», con riferimento e margine di L8; artefatti secondo L8 (metrica P su fixture a gradino, A-art decisa; non C, perché il campo 9 li mette fra le metriche del gate e ADR-09.b riga 96 ammette la classe C solo fuori dai gate); B per pattern, ammissione, stop, job, determinismo, report; R per PUB-CFA-01.
- **Dati reali**: `data/public/zenodo-17843622/first_sub.fits` (PUB-CFA-01, 1080×1920, `BAYERPAT = 'GRBG'`, BITPIX 16, senza `BUNIT`, `LINEAR`, `SATURATE`, `ROWORDER`, `XBAYROFF`, `YBAYROFF`; `XORGSUBF = YORGSUBF = 0`; offset CFA: dichiarazioni dell'import, L10; limite radiometrico: L15). `data/public/raw-pixls-us/` (PUB-RAW-01): il RAF X-E1 solo come stop X-Trans; i RAW Bayer solo per pattern e geometria (`plans/M3.md` riga 104).

## 8. Lacune dei contratti

Il contratto non le decide e il piano neppure: fatti, opzioni e decisione in `docs/decisions/M3d-lacune.md`. Tutte decise: L5, L12 e L13 dalle decisioni sulle interfacce (punti 1, 2, 10, 30), le altre dal coordinatore al punto 69, registrate in D0a. Le interfacce con M3.c su cui poggiano L3 (record del decoder, C8) e L14 (`row_order`, C5) sono accolte dal punto 30. Per ogni lacuna sono indicate le unità che la decisione sblocca.

- **L1** — RCD edge-aware come default e drizzle CFA (`plans/M3a.md` riga 243) contro un solo kernel lineare a pesi fissi (ADR-09.b riga d). **DECISA: A (un solo kernel lineare a pesi fissi; RCD misurato in D3 come caratterizzazione).** Sblocca D0b, D1, D3.
- **L2** — ammissione dell'ingresso: nessuna riga per il debayer nella tabella delle operazioni (ADR-03.b §b.14); fase, origine, `prestacked`, master, nero non sottratto. **DECISA: A (riga `demosaic` in ADR-03.b §b.14, scritta in D0a).** Sblocca D0b, D7.
- **L3** — significato di «pattern incoerente col crop» e sua verifica. **DECISA: A (record del decoder per il light RAW; offset dell'header per il FITS).** Sblocca D0b, D2a, D7.
- **L4** — bordi, vicini invalidi e casi degeneri. **DECISA: A, con la riga del campione d'uscita invalido = (i) (errore tipizzato `invalid_input`).** Sblocca D0b, D2a, D6 e G7 di M3.g.
- **L5** — chi introduce `variance_scope` e quando. **Deciso dal coordinatore (punto 1)**: M3.c, unità nuova prima di C5.
- **L6** — residenza a blocchi con alone e digest consumato (ADR-06). **DECISA: A (regola generale scritta in ADR-06 in D0a).** Sblocca D7, D8, AT1 di M3.l e SH7 di M3.m.
- **L7** — percorso AVX2 del kernel. **DECISA: A (codice scalare comune ai due percorsi).** Sblocca D6.
- **L8** — metriche, riferimento e margine delle soglie P, criterio di scelta, metrica degli artefatti. **DECISA: A con A-art (artefatti metrica P su fixture a gradino).** Sblocca D0b, D1.
- **L9** — coverage in ingresso e varianza assente. **DECISA: A.** Sblocca D0b.
- **L10** — dato reale PUB-CFA-01: linearità e unità non dichiarate. **DECISA: A.** Sblocca D11.
- **L11** — forma della dichiarazione del rinvio di X-Trans. **DECISA: A (dichiarazione nel campo 10 di C-03, scritta da D0b).** Sblocca D0b.
- **L12** — `max_file_bytes` con l'HDU `CHANCOV`. **Deciso dal coordinatore (punti 2 e 30)**: 26 byte per campione in D5; T-M3A-TYP-11 solo in M3.g.
- **L13** — codice di prodotto di M3.d prima del Gate M3.c. **Deciso dal coordinatore (punto 10)**: nessuna unità di codice prima del ff del Gate M3.c.
- **L14** — rotazione e orientamento (`ROWORDER`, `flip` del decoder) contro il pattern dichiarato. **DECISA: A (`ROWORDER` diverso da `TOP-DOWN` → stop).** Sblocca D0b, D7.
- **L15** — limiti radiometrici dichiarati all'ingresso del debayer: saturazione valutata a monte con esito positivo, oppure, per un FITS importato, `saturation_adu` più il trattamento dichiarato dei pixel sopra soglia senza bit `saturated`; altrimenti stop. **DECISA: A.** Sblocca D0b, D7, D10, D11.
- **L16** — CFA con varianza e portata assente. **DECISA: B (dichiarazione `input_variance_scope` nella ricetta).** Sblocca D0b, D7.

## 9. Gate M3.d

Criterio di uscita (`plans/M3.md` riga 78; §21.5 riga 2686; F-CAL-08 riga 1847): **aliasing, colore, risoluzione e pattern entro soglia; pattern ignoto o incoerente col crop → stop; nessun passthrough dopo errore**. Verificabile così:

1. Un solo run completo, sullo stesso commit, di `ctest --preset dev-full` (sanitizer, slow compresi) e di `release`, ogni test del preset passato. Rilancio del singolo test = diagnosi, non PASS.
2. Test del gate: T-M3D-MET-01 (aliasing, colore, risoluzione e artefatti entro le soglie di D1); T-M3D-PAT-01 e T-M3D-XT-01 (pattern ignoto, crop incoerente, orientamento, X-Trans); T-M3D-FBK-01 (nessun passthrough dopo errore); T-M3D-KER-01, T-M3D-VAR-01 e T-M3C-VAR-05 (canale misurato e interpolato con incertezza distinta).
3. Tutti gli altri test di §7 passati, compresi T-M3A-TYP-04, 05, la parte debayer di 06, OB-20 casi 3-6 (parte M3.d di T-M3A-TYP-16 secondo la decisione 17).
4. Rieseguiti: T-M3A-TYP-12, T-M2A-05 (confine a 26 byte; T-M3A-TYP-11 solo in M3.g, punto 30), T-M3BASE-* (suite di conformità con la voce nuova), T-M2E-*, T-M2R2-*, test della calibrazione `.b` di M3.c che `codegraph impact` elenca per i simboli toccati da D4a e D5 (fra cui T-M3A-C01-09 esteso e T-M3C-PROV-01, su cui poggiano L14 e L3), test di `codegraph impact fits_block_source` (D5), T-M3L-MSR-01 se elencato (punto 57 a), T-M2F-02.
5. T-FBK-01 parte M3.d (riga aggiunta in D0a): T-M3D-FBK-01, T-M3D-ADM-01, T-M3D-PAT-01; ogni guasto iniettato sul percorso del prodotto, nessun percorso alternativo eseguito.
6. Dato reale PUB-CFA-01 usato (T-M3D-REAL-01); senza, il gate resta aperto (ADR-09.b riga 122, «PUB-CFA-01: R senza verità», criterio del campo 9 di C-03 per F-CAL-08; la riga di `plans/M3.md` riga 130 dice solo che nessuna slice è bloccata se manca, perché il dato è già acquisito).
7. Tracciabilità con i due comandi espliciti (punti 9 e 32), sui junit dello stesso run del punto 1, entrambi con uscita 0 e «0 non coperti»: `python3 -S tools/trace.py check --stage M3.d --map tests/trace/M3d.tsv --build-dir build/dev --ctest-junit tmp/dev-full-junit.xml` e `python3 -S tools/trace.py check --stage M3.d --map tests/trace/M3d.tsv --build-dir build/release --ctest-junit tmp/release-junit.xml`; `tools/check.sh --step trace` (solo junit `fast`) è informativo e non vale per il gate. Protocollo `M3d-protocollo.md` committato prima del primo record di misura (D3); record del confronto e nomina del metodo in C-03 prima del codice di D6.
8. Review PASS per ogni unità (tetto 2 giri); build pulita dev e release; Gate M3.c PASS e fuso (ff) prima della prima unità di codice e dei test rossi che essa rende verdi (punti 10, 18, 34).

Ogni dichiarazione di chiusura cita comando, commit, passati/totali, elenco dei non passati.

## 10. Evidenza

`docs/evidence/M3d-D<n>.md` per unità, `docs/evidence/M3d-confronto.md` per la scelta del metodo, `docs/evidence/M3-d.md` per il gate: comando, commit, hash dei dati (SHA-256 di PUB-CFA-01 `760b9aa5…dd06` e di PUB-RAW-01 dai loro record), versioni, ambiente (CPU, RAM, compilatore, preset, worker, percorso SIMD), esito, limiti. Metriche di T-M3D-MET-01 con soglie e margini dal protocollo. Blocchi evidenza rigenerati con `tools/evidence.py`.

## 11. Rollback e rischi

- Rollback: ogni unità è un commit coerente. Nessuna unità di M3.d cambia le uscite dei nodi esistenti (calibrazione, master): la portata `independent` e i nodi `stale` che ne seguono sono di M3.c (punto 1). D5 cambia `max_file_bytes`: se va tolta, si tolgono insieme HDU `CHANCOV`, limite e invariante del blocco.
- **Confini condivisi toccati** (dichiarati come tali, non rifatti): `image` e `validate_image` (D4a, D5), lettore e scrittore FITS (D4a, D5, nuovo HDU e limite a 26 byte), lettura a blocchi `fits_block_source` (D5, HDU `CHANCOV`), tabella delle operazioni (D0a, D7), `operator_output_invariants_hold` (D4a, D5), `docs/contracts/BASE-confini.md` (D0a: OB-20 e obbligo del blocco fra canali), ADR-06 (D0a: regola generale dell'alone). Impatto di §2, da ricalcolare sull'albero dopo il ff del Gate M3.c, che contiene C4v e DN3 di M3.l (punto 57 a); i test elencati si rilanciano in ogni unità. Ordine sui file condivisi secondo i punti 36 e 45 (§2).
- **Interfaccia con M3.c**: D4a, D5, D6 e D7 usano il tipo `variance_scope` di C4v (punto 1), D7 anche `row_order` di C5 e il record del decoder di C8 (punto 30); se C4v, C5 o C8 cambiano nome o firma, i test rossi di M3.d (nel loro ramo, punto 34) si adeguano prima del ff del Gate M3.c, senza codice di prodotto di M3.d in volo (punto 10).
- **Scelta del metodo** (D3): il confronto si fa solo su fixture di sviluppo; il gate usa generatori o seed disgiunti. Un metodo che fallisce il gate non si sostituisce con un altro candidato senza riaprire C-03 con review (ADR-09.b §b.1).
- **Dilatazione delle maschere**: con l'unione dei bit (L4, opzione A) un pixel invalido o saturo invalida i campioni interpolati nel raggio del kernel (3×3 per il bilineare, 5×5 per Malvar-He-Cutler); attorno alle stelle sature la perdita va misurata e riportata (C).
- **Dato reale povero**: PUB-CFA-01 è un solo sub, senza calibrazione e senza verità; linearità e unità sono dichiarazioni (L10).
- **Memoria**: tre piani di campioni, tre di varianza, tre di blocco e la maschera per pixel, più l'alone; il modello ADR-06 va esteso prima del codice (D0a).
- **Review**: con Argon senza quota, revisore Agent Opus separato (§4); tetto di 2 giri tenuto dal coordinatore.

## 12. Rinvii e divergenze registro e riepiloghi

Il registro (appendice D) vince.

**Rinvii ad altre slice o milestone**, con l'ID che li verifica:

| Cosa | Dove | ID che lo verifica |
|---|---|---|
| Debayer X-Trans | nessuna milestone nel registro (piano attivo riga 554, colonna «dopo»); dichiarazione in C-03 campo 10 | T-M3D-XT-01 (lo stop), T-M3A-RAW-03 e 09 |
| Righe del debayer nel pullback e nel resampling | M3.g | T-M3C-VAR-06, T-M3C-VAR-07 |
| Righe del debayer nella varianza della pila | M3.h | T-M3C-VAR-08 |
| Blocco fra canali nel mescolamento | M3.k | T-M3C-VAR-09, T-M3C-VAR-11 |
| Validità di `demosaic` dopo altre operazioni | M3.g (C-06), M3.k (C-09) | test dell'operatore nelle loro unità (ADR-03.b §b.3) |
| Drizzle | M6.e | F-STK-06 |
| Edge-aware (RCD) | fuori da P0 (L1) | nessuno in M3: entrerebbe solo con un emendamento di ADR-09.b e la misura dell'errore a pesi congelati |
| Coverage in ingresso | M3.g (T-M3A-TYP-07) | T-M3D-ADM-01 (stop, secondo L9) |
| Tipo `variance_scope`, `ASTRVSCP`, portata `independent` sulle uscite `.a`, `.b` e dei master, parte `.a`/`.b`/master di T-M3A-TYP-06 | M3.c, unità nuova prima di C5 (deciso dal coordinatore, punto 1) | T-M3A-TYP-06 (parte M3.c) |
| Composizione delle righe e pullback generico | M3.g, G7 (punto 3) | T-M3C-VAR-06 |
| `max_file_bytes` a 34 byte con `COVERAGE` | M3.g, G10 (punto 2) | T-M3A-TYP-11, T-M2A-05 |

**Divergenze**:

- **C-03 a stadio `M3.entry`** (registro riga 3432): doveva chiudersi prima del codice di M3.a; non esiste. Seguito il registro come prerequisito: è la prima unità (D0b) e precede ogni codice di M3.d.
- **«Risoluzione»**: §21.5 riga 2686 dice «aliasing, colore e pattern»; F-CAL-08 e `plans/M3.md` riga 78 aggiungono risoluzione. Seguito F-CAL-08: risoluzione nel gate.
- **Emendamento RCD e drizzle** di `plans/M3a.md` riga 243 contro ADR-09.b riga d (contratto approvato): L1, decisa: vale il contratto (un solo kernel lineare a pesi fissi), RCD solo come caratterizzazione in D3.
- **ID `T-M3A-TYP-04…06`** con prefisso di M3.a e stadio M3.d nella matrice: si conserva l'ID.
- **Ordine del registro**: F-CAL-08 → F-CAL-06.b, C-03. Seguito: nessuna unità di codice prima del ff del Gate M3.c (punto 10); solo documenti, protocollo, fixture e test rossi prima.
- **T-M3A-TYP-06** a stadio M3.d nella matrice (riga 157) ma con parte `.a`/`.b`/master a M3.c: riga divisa da C0a di M3.c (punto 1), verificata in D0a. **Parte M3.d di T-M3A-TYP-16** (stadio M3.a nella matrice, riga 167): divisa dalla decisione 17, casi con solo `variance_scope` a C4v di M3.c, casi con `demosaic` (OB-20 casi 3-6) qui; D0a aggiorna la nota della riga 167.
- **`max_file_bytes`**: ADR-03.b §b.8 («Limiti») attribuiva i 26 byte a `COVERAGE`; le decisioni del coordinatore (punto 2) li attribuiscono a `CHANCOV` in M3.d e portano `COVERAGE` a 34 in M3.g: emendamento scritto da D0a.
- **T-M3A-TYP-11 non rieseguito in M3.d**: non è più una divergenza. Il punto 30 precisa il punto 2: T-M3A-TYP-11 (limiti con `COVERAGE`, stadio M3.g) si esegue solo in M3.g, dove nasce l'HDU `COVERAGE`; in M3.d si riesegue T-M2A-05 sul confine a 26 byte (D5).
- **«Al massimo due slice attive»** (`plans/M3.md` riga 140): sostituito dalla regola del carico (punto 10).
- **Lettura a blocchi di `CHANCOV`**: estensione di `fits_block_source` non chiesta da F-CAL-08, aggiunta in D5 come offerta alla richiesta IK11 di M3.k (stessa forma di G10 di M3.g per `COVERAGE`); una sola implementazione, nella slice che possiede l'HDU.
- **T-M3A-TYP-08** (bit 9), annunciato in ADR-03.b per M3.d, è già stato portato nel codice da B6 di M3.b: qui solo riusato.

## 13. Chiusura

Stato del gate: aperto. Alternative scartate in questo piano: nessuna (la scelta del metodo è di C-03 in D3; le opzioni delle lacune sono in `docs/decisions/M3d-lacune.md`). La chiusura del gate cita i due comandi `trace.py check` di §9 punto 7 (punto 32), con commit, passati/totali e non passati del run completo.

## 14. Prossimo comando

`python3 -S tools/trace.py ids --stage M3.d`; poi `git status --short --branch` e `codegraph sync`. Primo passo: D0b (le lacune sono decise e registrate da D0a); i test rossi di D4a, scritti da un agente diverso dall'autore del codice, appena l'unità di M3.c che crea `variance_scope` è fusa. Primo test rosso: T-M3A-TYP-04, `sample_kind` su una griglia 4×4 × 3 piani per i quattro pattern e le quattro coppie di offset, contro la tabella scritta a mano.
