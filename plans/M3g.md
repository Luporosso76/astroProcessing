# ExecPlan M3.g: resampling, varianza, coverage, WCS, flusso e brillanza

Stato: **PLANNED** (bozza per il coordinatore). Convenzione: `PLANS.md`. Piano madre: `plans/M3.md` (riga 81 della slice M3.g, riga 107 delle fixture, «Base comune» righe 39-45, «Questioni aperte» righe 47-52, «Dati pubblici e blocchi» righe 121-134). Modello di formato: `plans/M3b.md` e la bozza `plans/M3c.md` (worktree `m3c-plan`). Lacune e domande: `docs/decisions/M3g-lacune.md` (L1…L15; L5, L7 e L9 decise dal coordinatore con le decisioni sulle interfacce fra le slice dell'11/11/2026, `docs/decisions/M3-interfacce.md`, citate qui come «decisione N» = punto N di quel file; le altre aperte). Riconciliazione delle interfacce con le decisioni e con le richieste delle altre slice: `docs/decisions/M3g-lacune.md`, sezione «Riconciliazione delle interfacce» (comprese le correzioni della review incrociata: punti 61 (c), 63 (a), (d), 65 (a), (b), (c)).

## 1. Ambito

Perimetro dal registro (`python3 -S tools/trace.py ids --stage M3.g`): **F-REG-03**, **M3.g**, **G-WCS**. Testo normativo nel piano attivo `ASTRO_POSTPROCESSING_PLAN_v2.2.1.md`:

- F-REG-03 (riga 1855): resampling selezionabile; bordi, pixel assenti, maschere e coverage gestiti; varianza propagata con la matrice di resampling e non interpolando la mappa di varianza; correlazioni introdotte dichiarate; un test di conservazione del flusso e uno di brillanza sull'unità dichiarata.
- Uscita §21.5 (riga 2689): trasformazioni note, covarianza tra output, conservazione dichiarata.
- G-WCS (registro riga 3562): validazione del WCS importato o risolto; `G-WCS requires_all F-REG-03` (riga 4374); consumatore `F-POST-05.a.1 requires_when G-WCS` con P-IMPORT (riga 4402).
- §8.6 (righe 990-1030): `y = R x`, `C_out = R C_in Rᵀ`, direzione `WCS_out(p) = WCS_in(T_out_to_in(p))`, WCS non rappresentabile o rifit oltre tolleranza → WCS invalido (rifit non raggiungibile in P0, decisione 5, §12). §8.6.1 (righe 1032-1042): tabella degli interpolatori. §8.6.2 (righe 1044-1052): coverage geometrica, alpha distinta dalla maschera, flusso integrato e brillanza superficiale separati, nessuna rinormalizzazione universale ai bordi. §8.7 (righe 1054-1067): `R` fissata non include l'incertezza della geometria.
- C-06 (§10.7, righe 1439-1453): undici campi, da scrivere come contratto (non esiste in `docs/contracts/`).

Dentro:

- interpolatori P0 della tabella 8.6.1 secondo L1 (raccomandati: nearest, bilineare, bicubica, Lanczos), selezionabili e registrati nel nodo, con righe esatte come funzione pura (ADR-17.b §b.1);
- due modi di conservazione dichiarati, brillanza superficiale e flusso integrato con il fattore del Jacobiano, e due gate separati (L2);
- coverage come frazione geometrica dell'impronta del pixel d'uscita sui campioni validi (ADR-03.b §b.5; L4), politiche dei bordi e dei pixel invalidi dichiarate nel nodo e nella provenance (L3);
- varianza `Σ r² v` per ingressi `independent`, righe composte fino alle sorgenti per ingressi `marginal` con riferimento, blocco fra canali per `rgb`, uscita `marginal`, covarianze fra uscite per riferimento (ADR-17.b §b.4, §b.5, §b.8);
- composizione delle righe e pullback generico sul tipo «riga» creato da M3.d (decisione 3; L9);
- modelli di trasformazione P0 traslazione, similitudine e affine, `x_frame = T(x_ref)` in coordinate pixel base 0 con il centro del pixel sulle coordinate intere (decisioni 4 e 5);
- WCS: lettura dalle card, WCS dell'uscita = WCS del frame di riferimento (decisione 6), composizione del WCS del singolo frame solo come diagnostica nel report, conversione base 0 → base 1 dove si legge o si scrive un WCS FITS (decisione 4), stato `valid`/`invalid`/`absent` legato alla capability `wcs_valid`, controllo G-WCS strutturale più stato per i consumatori (ADR-10 parte WCS; L6, L7), card dipendenti dalla geometria e dal campionamento (L8);
- HDU `COVERAGE` nello scrittore e nel lettore FITS, con gli invarianti della coverage in `validate_image` e `operator_output_invariants_hold` (ADR-03.b §b.5, §b.8; T-M3A-TYP-07, T-M3A-TYP-11; limite dichiarato in `plans/M3a.md` riga 114);
- riga `resample` della tabella operazione × fase × linearità (ADR-03.b §b.14; L15);
- job `warp.resample` nel registro dei tipi, con modello di memoria in ADR-06 prima del codice (L11).

Fuori: Drizzle (tabella 8.6.1, ma P1: riga 556 «P1 o fuori MVP: Drizzle e modelli distorti avanzati», F-STK-06 riga 1871, M6); modelli di distorsione avanzati e SIP come modello di trasformazione (riga 556; M6.a); omografia, euclidea e rifit TAN del WCS oltre tolleranza (F-REG-05, P1, M6.a; decisione 5); validazione del WCS su stelle e catalogo (C-18 in M3.p, C-16 in M3.q); scelta dei pesi e combinazione dei frame, conteggio dei campioni per pixel (C-07, M3.h); maschere fotografiche `edit_mask` e riordino (C-11, P-REORDER, M3.j; L14); alpha (ADR-03.b §b.12, M3.s); export di FITS e TIFF con sidecar (C-10.b, M3.s); propagazione della covarianza dei parametri geometrici nella varianza fotometrica (limite di ADR-17.b §b.5 e §b.13, misurato da T-M3C-VAR-10); parte colore di ADR-10 (M3.k, L6); GUI (M4); GPU (M7).

## 2. Prerequisiti e dipendenze reali

- **Gate M3.f DONE**: non ancora (M3.b in chiusura secondo `STATO.md`; M3.c…M3.f senza codice). D.6: `M3.g requires_all M3.f` (riga 4247) e `F-REG-03` (riga 4248). Nessun codice di prodotto di M3.g parte prima del Gate M3.f. Possono partire prima, perché testo o solo test: G0a, G0b, G1, G2, G3a, G3b e i test rossi di G4, G5, G10 (§5). «Partire prima» non è «fondere prima» (deciso dal coordinatore, punti 18 e 34): i test rossi restano nel ramo della loro unità e si fondono solo insieme al codice che li rende verdi, dopo il ff del Gate M3.f.
- **Archi del registro**: `F-REG-03 requires_all F-REG-02` (riga 3745), `requires_all C-06` (3746), `decided_by ADR-10` (3747); `C-06 decided_by ADR-17.b` (4119); `G-WCS requires_all F-REG-03` (4374). A valle: `F-STK-01`, `F-STK-02`, `F-STK-06 requires_all F-REG-03` (3758, 3761, 3767); `M3.h requires_all M3.g` (4249); `M3.p requires_all M3.g` (4265). L'ordine del registro è F-REG-03 → G-WCS, seguito; ADR-10 e C-06 sono di stadio M3.entry e qui diventano le prime unità (G0b, G1).
- **Contratti letti**: ADR-17.b §b.1, §b.4, §b.5, §b.8, §b.10-§b.13; ADR-03.b §b.3 (validità di `demosaic` dopo il resampling, riga 301), §b.4, §b.5, §b.6, §b.8, §b.13 (riga 490: il resampling aggiunge `samples.interpolated`); ADR-09.b riga g (riga 39) e classi D, E, S (righe 55-80) con l'assegnazione di C-06 (riga 131); BASE-confini §1, §3; ADR-07 (campo `simd`, righe 18-26); U12 (riga 64: WCSLIB del prodotto non può fare da oracolo); D-08 §5 (riga 71: «Bordi», slice g); D-17.b.
- **Contratti mancanti**: `docs/contracts/C-06-*.md` e `docs/contracts/ADR-10-*.md` non esistono (`ls docs/contracts`); il registro li vuole a M3.entry. ADR-10 compare solo come riga del §17 (righe 2571, 2594) e in `docs/decisions/README.md` riga 24 («Proposto»).
- **Codice su cui poggia** (checkout principale, albero `2f4d34e`, `codegraph explore` e `grep`): `image.coverage` (`std::optional<coverage_plane>`, `image.hpp:143`, `:352`) e il bit `support_incomplete` (`image.hpp:61`) esistono; lo scrittore FITS rifiuta la coverage (`fits_detail::reject_coverage`, `fits.cpp:714`, stop `unsupported` `fits.coverage`) e il lettore non conosce l'HDU `COVERAGE` (`fits_scan.cpp:307` accetta solo `VARIANCE` oltre a `INVALID`); `image.cpp` nomina la coverage solo in `equivalent_content` (riga 222), quindi `validate_image` e `operator_output_invariants_hold` non hanno ancora gli invarianti di ADR-03.b §b.5 e §b.8; `max_file_bytes` vale 18 byte per campione più 16 MiB (`include/astro/fits.hpp:40`, 4 624 MiB, ADR-03 riga 90); lo scrittore a flusso è `fits_stream_writer` (`fits_blocks.cpp:414`). `XBINNING`/`YBINNING` sono interpretate (`fits_header.cpp:36`, campi `binning_x`/`binning_y`, `image.hpp:43-44`). Nessuna rappresentazione del WCS: le card WCS restano in `header_cards`, riscritte verbatim dallo scrittore (`fits.cpp:351-359`) e copiate dalla calibrazione nell'uscita (`calibration.cpp:750`). WCSLIB 8.10 è collegata staticamente (`src/core/CMakeLists.txt:96`) ma il core non la chiama ancora, salvo la verifica di versione (`third_party.cpp:66`). Non esistono ancora `variance_scope` (lo porta M3.c, decisione 1), `demosaic`, `channel_covariance` né il tipo «riga» (li porta M3.d, decisioni 1 e 3), né il formato `json` come ingresso di un job (lo porta M3.e, unità E4j, decisioni 14 e 26) col lettore di `astro.registration.v1` sopra di esso (M3.f, unità F6): sezione «Interfacce».
- **`codegraph impact`** sui confini che il piano tocca (albero `2f4d34e`): `reject_coverage` → `encode_fits` e 17 file di test (`test_fits`, `test_blocks`, `test_calibration_job`, `test_master`, `test_measure`, `test_phase`, `test_inventory`, `test_import_real`, `test_decoder_types`, `test_calibration_analysis_u6`, `tests/u12/test_third_party_verify`) più `calibration_blocks.cpp`, `calibration_job.cpp`, `fits_blocks.cpp`, `master.cpp`, `raw_import_job.cpp`; `equivalent_content` → `image.cpp` e 10-11 file di test (`m2e_workflow`, `test_calibration*`, `test_conformance`, `test_image`, `test_master*`, `test_measure`); `operator_output_invariants_hold` → `image.cpp` e 12 file di test (`m2e_workflow`, `test_calibration`, `test_calibration_job`, `test_calibration_real`, `test_conformance`, `test_fits`, `test_image`, `test_master`, `test_master_b5`, `b6`, `b9`, `test_measure`); `validate_image` → 10 sorgenti (`calibration*.cpp`, `dng_decode.cpp`, `fits.cpp`, `fits_blocks.cpp`, `image.cpp`, `master.cpp`, `raw_decode.cpp`, `raw_import_job.cpp`) e 30 file di test (fra cui i due fuzz dei decoder); `require_operation_allowed` → `operations.cpp`, `calibration.cpp`, `calibration_analysis.cpp`, `calibration_job.cpp`, `master.cpp` e 3 file di test (`test_calibration_analysis_u6`, `test_import`, `test_inventory`); `interpret_header` → 10 sorgenti e 27 file di test; `is_interpreted` → `fits_blocks.cpp`, `fits.cpp`, `fits_header.cpp`, `inventory.cpp`. Ogni unità rilancia `codegraph impact` sui propri simboli prima del codice.

## 3. Deliverable

- Documenti: decisioni L1…L15 in `docs/decisions/M3g-lacune.md`; `docs/contracts/ADR-10-colore-wcs.md` parte WCS (G0b); `docs/contracts/C-06-resampling.md` (G1); emendamenti di G0a: ADR-06 (piano del job di resampling, L11), ADR-03.b (grandezza conservata e stato del WCS dell'uscita secondo L2 e L6; card dipendenti dalla geometria e dal campionamento secondo L8; §b.8 `max_file_bytes` a 34 byte per campione, decisione 2; §b.14 riga `resample`, L15), ADR-09.b (riga C-06 delle classi, §7), ADR-07 solo se L12 lo richiede; protocollo preregistrato `docs/evidence/M3g-protocollo.md` (G2).
- Codice (nomi indicativi, la scelta è dell'autore): `src/core/include/astro/resample_kernel.hpp` e `src/core/resample_kernel.cpp` (G4); `resample_coverage.{hpp,cpp}` (G5); composizione e pullback sul tipo «riga» di M3.d, `rows_compose.{hpp,cpp}` (G7); `resample.{hpp,cpp}` (G6); `wcs.{hpp,cpp}` (G8, G9); modifiche a `include/astro/fits.hpp`, `fits.cpp`, `fits_scan.cpp`, `fits_blocks.cpp`, `image.cpp` (G10), `fits_header.cpp`, `fits.cpp`, `image.hpp`, `image.cpp` (G8); `resample_job.{hpp,cpp}`, voce in `job_types.cpp` e riga `resample` in `operations.cpp` (G11).
- Mappa di tracciabilità `tests/trace/M3g.tsv` (scheletro in G0a; righe dei test aggiunte da ogni unità; righe dei prerequisiti copiate dalle mappe M3a…M3f al gate; §7) e la voce M3.g nel ciclo delle mappe di `tools/check.sh` (riga 150).
- Test: fixture `FIX-SYN-WARP-01` parte g (`tests/fixtures/syn_warp_scene.hpp`, generatore; `tests/fixtures/syn_warp_scene_oracle.hpp`, oracle, col test `tests/unit/test_syn_warp_scene_oracle.cpp`; `syn_warp.hpp` e `syn_warp_oracle.hpp` restano di F2c di M3.f, deciso dal coordinatore, punto 61 (c)), `tests/unit/test_resample_*.cpp`, `tests/unit/test_wcs*.cpp`, fuzz delle card WCS.
- Evidenza: `docs/evidence/M3g-G<n>.md` per unità, `docs/evidence/M3-g.md` per il gate; `docs/test-matrix.md` e `STATO.md` aggiornati.

## 4. Metodo per ogni unità

Contratto letto; test scritti da un agente diverso dall'autore del codice e visti fallire; `codegraph impact`; codice; `tools/check.sh` (a passi se oltre 600 s) e `tools/mutate.sh`; review con `tools/review.sh M3g-G<n>-roundN` (Argon; tetto 2 giri); senza quota di Argon, Agent `oh-my-claudecode:code-reviewer` su Opus in contesto separato col prompt `tools/review-template.md`, artefatto in `.omc/artifacts/ask/`; record. Deleghe come Agent sull'abbonamento col modello di `tools/model-routing.tsv` (`STATO.md`). Test statistici in esecuzione seriale, al 70% di CPU e RAM, temporanei in `tmp/`. Le soglie non si allentano dopo una misura. Ogni unità che tocca `fits.cpp`, `fits_header.cpp` o `image.cpp` rilancia i test elencati da `codegraph impact` in §2.

## 5. Unità (ordine topologico)

Ordine: G0a emenda §b.8 (riga 381) dopo la fusione di D0a di M3.d (26 byte con `CHANCOV`); **{G0a, G0b, G1} → G3a → G3b → G2** (testo e solo test, anche prima del Gate M3.f) → dopo il Gate M3.f **{G4, G10}** → **{G5, G7, G8}** → **{G6, G9}** → **G11** → **{G12, G13}** → gate.

Dipendenze di dati, non solo di ordine: G2 usa le scene di G3a e l'oracle di G3b (bound di classe D per ogni coppia (kernel, scena) e potenza «verificata dall'oracle prima dell'esecuzione», ADR-17.b §b.12 riga 388); G4 usa il tipo «riga» di M3.d (decisione 3); G5 usa il supporto e l'ordine dei tap di G4; G7 usa le righe di G4 e la funzione delle righe del debayer di M3.d (D6), e l'oracle di G3b per T-M3G-PB-01; G6 usa G4, G5 (coverage, politica dei bordi, rinormalizzazione dentro `R`), G7 (righe composte) e G8 (campo e keyword della grandezza conservata, che G6 scrive e T-M3G-META-01 verifica); G10 parte dal limite di 26 byte e dall'HDU `CHANCOV` del codice di M3.d (D5, decisione 2); G8 viene dopo G10 perché entrambe toccano `fits.cpp` e `image.cpp`; G9 usa il WCS di G8 e la trasformazione di G4; G11 compone G6, G9 e G10, legge l'artefatto `astro.registration.v1` col lettore di M3.f (F6) sopra il formato `json` di M3.e (E4j; decisioni 14 e 26) e il WCS di riferimento dalla sorgente dichiarata nella ricetta, `header` o `artifact` (decisione 25), con le card di campionamento dal frame di riferimento (decisione 6); G12 usa G2 (protocollo), le scene di G3a e G6; G13 usa G11 e il job della registrazione di M3.f. Nessuna unità di codice si fonde prima del ff del Gate M3.f (decisione 10), che segue i gate di M3.c…M3.e. Emendamenti e codice sui file condivisi con altre slice seguono l'ordine dei gate nella catena del registro (`tools/trace.py prereqs`; deciso dal coordinatore, punti 36 e 45): M3.g parte dal testo lasciato da M3.c e M3.d per ADR-03.b (§b.4 `ASTRVSCP`, §b.8 limite a 26 byte con `CHANCOV`, §b.14 riga `demosaic`), ADR-06, ADR-09.b, `operations.cpp`, `fits.cpp`, `fits_header.cpp`, `fits_scan.cpp`, `fits_blocks.cpp`, `image.hpp`, `image.cpp`; il file `docs/contracts/ADR-10-colore-wcs.md` nasce in G0b e M3.k (parte colore) e M3.j (sezione «Maschere», punto 29) lo estendono dopo; la riga `stack` di M3.h viene dopo la riga `resample` di G0a. Catena completa per `operations.*` e per le tabelle ordinate dei testi condivisi (ADR-03.b §b.14, ADR-06, ADR-17.b): d → g → h → k → j → i → l → m (deciso dal coordinatore, punto 65 (a)); H0 di M3.h parte dal testo lasciato da C0a, D0a, G0a e si fonde dopo G0a; H3 di M3.h si fonde dopo il ff del Gate M3.g (dopo G11 e D7), nessuna eccezione per M3.h.

Parallelismo (al massimo quattro unità attive, mai due sugli stessi file sorgente; un solo agente per worktree):

| Fase | Unità attive | File che si toccano | Test che partono prima del codice |
|---|---|---|---|
| 0 (prima del Gate M3.f, anche prima del Gate M3.c) | G0a, G0b, G1; poi G3a → G3b → G2 | solo `docs/`, `tests/trace/M3g.tsv`, la riga di `tools/check.sh`, `tests/fixtures/` | test rossi di G10 (T-M3A-TYP-07, TYP-11 con il confine di 34 byte emendato in G0a) e di G4 appena G1 fissa i kernel; restano nel ramo della loro unità fino al codice (punto 34) |
| 1 | G4, G10 | `resample_kernel.*`; `include/astro/fits.hpp`, `fits.cpp`, `fits_scan.cpp`, `fits_blocks.cpp`, `image.cpp` | test di G5 e G7 appena l'interfaccia di G4 è committata; test di G8 |
| 2 | G5, G7, G8 | `resample_coverage.*`; `rows_compose.*`; `wcs.*`, `fits.cpp`, `fits_header.cpp`, `image.hpp`, `image.cpp` | test di G6 (oracle G3b); test di G9 |
| 3 | G6, G9 | `resample.*`; `wcs.*` (solo WCS del riferimento, composizione diagnostica e G-WCS) | test di G11; test di G12 (protocollo G2 congelato) |
| 4 | G11, G12 | `resample_job.*`, `job_types.cpp`, `operations.cpp`; solo test | test di G13 |
| 5 | G12, G13 | solo test e record | — |

Parallelo davvero: G4 con G10; G5, G7 e G8 fra loro; G6 con G9; G12 con G11 e G13. G8 e G9 condividono `wcs.*` e restano in sequenza; G10 e G8 condividono `fits.cpp` e `image.cpp` e restano in sequenza. G6 non tocca `image.hpp`: un campo nuovo dell'immagine (grandezza conservata, stato del WCS) sta in G8, e G6 viene dopo G8.

File condivisi da quasi ogni unità, fuori dalla regola «file distinti»: `src/core/CMakeLists.txt`, `tests/unit/CMakeLists.txt`, `docs/test-matrix.md`, `tests/trace/M3g.tsv`. Regola di fusione: ogni unità aggiunge solo le proprie righe (sorgenti, eseguibili di test, righe della matrice e dei suoi ID nella mappa), non riordina né modifica quelle altrui; fusione per rebase sul ramo aggiornato; un conflitto su questi file si risolve tenendo entrambe le aggiunte e si rilancia `tools/check.sh --step build` prima del ff.

### Modelli per unità (si legge prima di ogni delega)

| Unità | Test (agente diverso dal codice) | Codice | Motivo |
|---|---|---|---|
| G0a, G2 | n/d | n/d | solo documenti (più lo scheletro della mappa e la riga di `tools/check.sh`); nessuna riga in `tools/model-routing.tsv` |
| G0b | Opus | Opus | contratto ADR-10 parte WCS: proiezione TAN, convenzione delle coordinate, composizione diagnostica, stati e G-WCS |
| G1 | Opus | Opus | contratto C-06: bound di discretizzazione per kernel e per banda (classe D), arrotondamento (classe E) |
| G3a, G3b | Opus | Opus | scene con integrali analitici, oracle razionale del kernel e della coverage, oracle TAN in `long double` |
| G4 | Opus | Opus | kernel, fasi, normalizzazione dei tap, Jacobiano, bound numerici |
| G5 | Opus | Opus | geometria dell'impronta e ritaglio di poligoni in f64 con bound |
| G6 | Opus | Opus | `Σ r² v`, righe composte, blocco fra canali, conservazione |
| G7 | Opus | Opus | composizione delle righe e pullback (ADR-17.b §b.1, §b.4) |
| G8 | Sonnet | Sonnet | card WCS, stato, card dipendenti dalla geometria, lettura e scrittura |
| G9 | Opus | Opus | composizione `WCS_in ∘ T` con conversione base 0 → base 1, scarto angolare, G-WCS strutturale |
| G10 | Sonnet | Sonnet | HDU `COVERAGE` e limiti, come le altre estensioni |
| G11 | Sonnet | Sonnet | job, preflight, piano, blocchi, registro (come B16) |
| G12 | Opus | Opus | MC-lin con potenza verificata dall'oracle; solo test |
| G13 | Sonnet | Sonnet | end-to-end, guasti iniettati, dato reale; solo test e record |

Nelle unità di soli test (G12, G13) la colonna del codice vale per il record e le correzioni dei test, con lo stesso modello dei test. Righe proposte per `tools/model-routing.tsv` (non modificato da questo piano):

```
G0b	opus	opus
G1	opus	opus
G3a	opus	opus
G3b	opus	opus
G4	opus	opus
G5	opus	opus
G6	opus	opus
G7	opus	opus
G8	sonnet	sonnet
G9	opus	opus
G10	sonnet	sonnet
G11	sonnet	sonnet
G12	opus	opus
G13	sonnet	sonnet
```

Ricognizione e passi meccanici (build, suite, mutazioni, conteggi): Haiku.

### G0a. Decisioni ed emendamenti prima del codice — solo documenti

ID: nessuno nuovo. (1) Decisioni del coordinatore su L1…L15 in `docs/decisions/M3g-lacune.md` (L5, L7, L9 già decise: decisioni 3-6, 14). (2) Emendamenti, solo testo, con review: ADR-06, sezione «piano del job di resampling» (residenza, picco, minimo fattibile, stop prima di ogni prenotazione, checkpoint sì o no; L11); ADR-03.b, campo della grandezza conservata e keyword FITS (L2), stato del WCS dell'uscita (L6, decisione 6), regola delle card dipendenti dalla geometria e dal campionamento (L8), con i codici d'errore; ADR-03.b §b.8, `max_file_bytes` con l'HDU `COVERAGE`: 34 byte per campione, `2^28 · 34 + 16 MiB = 8 720 MiB`, sopra i 26 byte che M3.d porta con `CHANCOV` (decisione 2; ordine degli emendamenti della stessa frase di riga 381: prima M3.d D0a con i 26 byte e l'HDU `CHANCOV`, poi G0a con i 34, scritti come incremento di 8 byte della coverage sul testo di M3.d, dipendenza dichiarata nell'ordine di §5; il testo attuale di §b.8, riga 381, dice 26 byte e 6 672 MiB per la sola coverage), con T-M3A-TYP-11 e T-M2A-05 su quel confine; ADR-03.b §b.14, riga `resample` della tabella operazione × fase × linearità con fase d'uscita (L15); ADR-09.b riga C-06 (riga 131) per le classi di coverage e WCS (§7, «Classi delle soglie»); ADR-07 per il percorso SIMD del resampling solo se L12 sceglie un'opzione che lo richiede; BASE §3.1 solo se la voce del registro lo richiede. (3) ID nuovi di §7 in `docs/test-matrix.md` come «PIANIFICATO — non eseguito»; riga «T-FBK-01 (parte M3.g)». (4) Scheletro di `tests/trace/M3g.tsv` con tutte le righe di §7, «Mappa di tracciabilità», e la voce M3.g nel ciclo delle mappe di `tools/check.sh` (riga 150). Nessun codice del prodotto.

### G0b. ADR-10, parte WCS — solo documento

ID: ADR-10 (stadio M3.entry, riga 3408; testo righe 2571, 2594); G-WCS (definizione); F-REG-03 (decided_by). Forma secondo L6 (raccomandata: il file `docs/contracts/ADR-10-colore-wcs.md` nasce con la parte WCS chiusa e una parte colore dichiarata «da scrivere prima di C-09», M3.k). Contenuto: rappresentazione P0 del WCS, decisa dal coordinatore (decisione 6): TAN con matrice CD, forme equivalenti PC+CDELT e CROTA2 accettate in lettura e convertite, senza SIP né TPV (proiezioni e distorsioni non ammesse → stato `invalid` con motivo), WCS nelle card FITS con una keyword di stato; convenzione delle coordinate pixel del progetto, base 0 con il centro del pixel sulle coordinate intere, e conversione a base 1 solo dove si legge o si scrive un WCS FITS (decisione 4); WCS dell'uscita del resampling = WCS del frame di riferimento, identico per tutti i frame della pila, con la griglia d'uscita P0 uguale alla griglia del riferimento (decisione 6); WCS composto del singolo frame `WCS_in_k(T_k(p))` calcolato solo come diagnostica (esatto per i modelli P0, tutti affini, perché la parte pixel → piano intermedio della TAN è affine), con la metrica dello scarto (distanza angolare massima su una griglia di punti fissa) riportata nel report, senza soglia né invalidazione; nessun rifit in P0 (decisione 5, §12); stati `valid`, `invalid:<motivo>`, `absent` e loro persistenza, legati alla capability `wcs_valid` (piano attivo §7.13 riga 852; ADR-03.b §b.13 riga 493 la assegna ad ADR-10): `valid` la produce, `invalid` e `absent` la revocano; controllo G-WCS = controllo strutturale più stato (decisione 6): proiezione ammessa, matrice invertibile, valori finiti, sistema celeste dichiarato, assi coerenti con la geometria dell'immagine a cui il WCS è attaccato (`WCSAXES`, `NAXISn`: il «WCS fuori dalla geometria», caso di T-M3G-WCS-03), stop tipizzato dei consumatori; artefatto WCS fuori dal FITS per i consumatori che ne hanno bisogno (M3.p): la stessa rappresentazione serializzata, formato definito qui (decisione 6): JSON canonico versionato `astro.wcs.v1` (deciso dal coordinatore, punto 46) con le card della rappresentazione FITS (`CTYPEi`, `CRPIXi` in base 1 come nelle card, `CRVALi`, matrice CD, `CUNITi`, `RADESYS`, `EQUINOX` dove serve), la keyword di stato, la geometria dell'immagine a cui è attaccato (`NAXIS1`, `NAXIS2`) e l'identità di quell'immagine (digest del light o chiave del nodo); formato d'ingresso di un job = `json` dell'unità E4j di M3.e, senza voci nuove in `input_formats()` (decisioni 14, 25 e 46), lettore e scrittore in G8: M3.p scrive l'artefatto col writer di G8 (PU8), G11 lo legge con `wcs_reference_source = artifact`, M3.q lo legge in QS1; covarianza e residui del solver non stanno in `astro.wcs.v1` ma nel report `astro.solve.v1` di M3.p (punto 46); implementazione nel prodotto e oracle indipendente (L6, vincolo U12 riga 64); maschere: rinvio alla sezione «Maschere» di ADR-10, che scrive M3.j in J0 (deciso dal coordinatore, punto 29); alpha: rinvio ad ADR-03.b §b.5, §b.12, senza riscriverli. Test con ID e criteri (T-M3G-WCS-01…04). Review separata. Blocca G8, G9.

### G1. Contratto C-06 — solo documento

ID: C-06 (stadio M3.entry, riga 3435; testo §10.7); ADR-09.b riga g (formulazione di C-06) e riga 131 (classi D, E, S, B). Template §10.1 a undici campi in `docs/contracts/C-06-resampling.md`. Fissa: interpolatori P0 e parametri (L1), con definizione del kernel, fasi, ordine dei tap, normalizzazione, tabella o valutazione (campo 8); modelli di trasformazione ammessi, solo traslazione, similitudine e affine, e direzione `x_frame = T(x_ref)` (decisione 5; L5); campo 2 con la convenzione delle coordinate pixel base 0, centro del pixel sulle coordinate intere (decisione 4); verità della brillanza e del flusso e grandezza conservata per interpolatore (L2), con le righe di `R` che nel modo flusso includono il fattore `|det J(p)|` (decisione 3: senza, `Σ r² v` sbaglia di `|det J|²`); coverage (L4); politiche dei bordi e regola di validità per famiglia di kernel (L3: uscita valida solo con coverage > 0 e almeno un tap valido con peso non nullo); trasferimento dei bit d'invalidità; righe e uscita `marginal` per riferimento a ADR-17.b §b.5; ingressi ammessi e combinazioni vietate (L10): CFA, `marginal` senza riferimento, `multi_plane` con varianza secondo L10; numerica (f64 per pesi, accumuli e varianze; un arrotondamento al tipo d'uscita); campo 9 con fixture, metriche (varianza, covarianza tra uscite, flusso, brillanza, ringing, coverage) e soglie per classe, con **bound di discretizzazione** per famiglia di kernel sulla banda dichiarata della fixture e **bound di arrotondamento** separati; campo 10 con i codici di stop e i campi di provenance (kernel, versione, direzione, politica, conservazione, `geometry_uncertainty = not_propagated`, `variance_propagation = linear_weights`). Review separata. Blocca G2, G3b, G4…G6.

### G2. Protocollo preregistrato — solo documento

Dopo G3b (e quindi G1 e G3a): i bound di classe D si fissano per ogni coppia (kernel, scena) della fixture di G3a e la potenza si calcola con l'oracle di G3b prima dell'esecuzione (ADR-17.b §b.12 riga 388). ID: ADR-09.b §b.4; ADR-17.b §b.12 (MC-lin); T-M3-ADR09-01. `docs/evidence/M3g-protocollo.md`: per T-M3C-VAR-07 `K = 4000`, seed, statistiche `φ` (`y_p`, `y_p ± y_q` su coppie vicine, somme d'apertura 3×3) e loro numero `m`, `α = 10⁻³` con Bonferroni, `q_lo`, `q_hi`, `Δ_max`, i tre modelli `V_0` di ADR-17.b (riga 404) con `|V_0/V − 1| ≥ 0.25` e mancata discriminazione ≤ 10⁻⁶ calcolata dall'oracle; per T-M3C-VAR-10 scena, `K` e distribuzione dei parametri dalla covarianza di C-05 (misura senza soglia); valori numerici dei bound di classe D per ogni coppia (kernel, scena) della fixture; protocollo del dato reale (L13), con il termine di modello deterministico del confronto del flusso d'apertura (fuga di flusso al bordo dell'apertura, discretizzazione su stelle sottocampionate) dichiarato e maggiorato prima della misura, oppure dichiarato come limite del criterio. Committato prima del primo record di misura; non si modifica dopo.

### G3a. Fixture `FIX-SYN-WARP-01` parte g: generatore — ~400 righe, solo test

Dopo G1 (bande e trasformazioni del campo 9). Scritta da chi non scrive l'operatore, su `tests/fixtures/exact_rational.hpp`; la parte di M3.f (liste di stelle e immagini con trasformazione nota: `syn_warp.hpp`, `syn_warp_oracle.hpp`, `test_syn_warp_oracle.cpp` di F2c) non si tocca, salvo riuso del tipo della trasformazione (decisione 5). Coordinate pixel base 0 con il centro sulle coordinate intere (decisione 4). Scene con integrale analitico sull'area del pixel: delta, campo costante, gradiente lineare (integrali razionali esatti), sorgenti estese band-limited (somma di coseni con frequenza sotto la banda dichiarata; integrale chiuso), gaussiane (integrale con `erf` in `long double`, solo per il gate di flusso con il bound di `erf` dichiarato); trasformazioni con oracle esatto: shift dyadic e intero, rotazioni da terne pitagoriche (`cos = 4/5`, `sin = 3/5`), scale dyadic (Jacobiano ≠ 1), affini generali a coefficienti razionali (solo i modelli P0 della decisione 5, nessuna omografia); buchi di pixel invalidi in posizioni note, bordi; rumore bianco e correlato (ingresso RGB da debayer secondo l'interfaccia di M3.d) per i test di varianza. Test del generatore (`tests/unit/test_syn_warp_scene.cpp`): integrali e mappe verificati in aritmetica razionale, senza codice di prodotto.

### G3b. Fixture `FIX-SYN-WARP-01` parte g: oracle — ~400 righe, solo test

Dopo G3a e G1, stesso autore. Oracle: pesi dei kernel ricodificati dalla definizione di C-06 in aritmetica razionale dove il kernel è polinomiale (nearest, bilineare, bicubica) e in intervalli per Lanczos secondo L1; segnale `Σ r x` con intervalli (regola I estesa, ADR-09.b classe E); covarianza per riferimento esatta, `Cov(y_p^c, y_q^d)` dal pullback razionale delle righe fino alle sorgenti, e insieme degli scarti con sorgenti condivise (T-M3G-PB-01); coverage per ritaglio razionale dell'impronta (poligono) sulle celle valide; verità di brillanza e di flusso dalle scene di G3a; WCS TAN composto in `long double` dalle formule di Calabretta e Greisen 2002 scritte nel test, con la conversione base 0 → base 1 scritta nel test (oracle indipendente da WCSLIB, U12 riga 64). Se L1 sceglie la tabella di Lanczos, l'oracle non la legge: valuta il kernel in intervalli con un metodo diverso da quello del generatore della tabella. File `tests/fixtures/syn_warp_scene_oracle.hpp` (nome distinto da `syn_warp_oracle.hpp` di F2c di M3.f, che G3b non crea né modifica; deciso dal coordinatore, punto 61 (c)). Test dell'oracle `tests/unit/test_syn_warp_scene_oracle.cpp` con casi scritti a mano (shift intero, campo costante, rotazione di 90°).

### G4. Kernel, trasformazione, Jacobiano e righe — ~350 righe

Dopo G1 e il Gate M3.f (codice del tipo «riga» di M3.d).

ID: C-06 campi 1, 2, 4, 6, 8; ADR-17.b §b.1 («righe»: coppie (campione d'ingresso, peso) in ordine canonico, funzione pura); tabella 8.6.1 colonne «Segnale» e «Pesi firmati»; L1, L5 (decisioni 4, 5).
Fa: interfaccia della trasformazione `T_out_to_in` (traslazione, similitudine, affine; direzione dichiarata; coordinate base 0; Jacobiano costante in forma chiusa, `|det J|`, controllo di invertibilità e Jacobiano degenere); pesi di ogni interpolatore P0 per fase, ordine dei tap fisso, normalizzazione dei tap secondo L1; riga di un campione d'uscita come funzione pura nel tipo «riga» creato da M3.d (identità del campione d'ingresso: chiave del nodo, piano, x, y; ordine canonico; decisione 3; con la firma di D6 di M3.d, `source` = riferimento dell'ingresso del nodo di resampling, `node_input::ref()`), prima delle politiche di bordo, che G5 applica. Nessuna immagine, nessun job.
Test: T-M3G-KER-01; T-M3G-STOP-01 (parte trasformazione: direzione assente, Jacobiano assente, degenere, modello non ammesso → stop tipizzato).

### G5. Coverage, bordi, pixel invalidi e maschera — ~350 righe

Dopo G4.

ID: §8.6.2; ADR-03.b §b.5, §b.6; tabella 8.6.1 colonne «Invalidità e coverage» e «Bordi»; C-06 campo 7; L3, L4.
Fa: impronta del pixel d'uscita mappata in ingresso (parallelogramma: tutti i modelli P0 sono affini) e sua area esatta; coverage = area dell'impronta sulle celle dei campioni validi / area dell'impronta, in f64 con un arrotondamento al tipo dell'immagine; politica dei bordi dichiarata (rinormalizzare, invalidare, accettare la perdita di flusso, secondo L3 e per interpolatore) applicata alla riga, che diventa la riga finale di `R` (ADR-17.b §b.5); regola di validità per famiglia (uscita valida solo con coverage > 0 e almeno un tap valido con peso non nullo; somma dei pesi validi nulla nella rinormalizzazione → invalida) e trasferimento dei bit dei tap con peso non nullo; bit `support_incomplete` con coverage 0, nessun tap valido o supporto insufficiente; ogni campione d'uscita invalido ha campione e varianza NaN (ADR-03.a), mai uno zero di riempimento (richiesta I6 di M3.h).
Test: T-M3G-COV-01; T-M3G-EDGE-01; T-M3G-MASK-01.

### G7. Righe composte e pullback — ~300 righe

Dopo G4 e il codice di M3.d (tipo «riga» e funzione delle righe del debayer, D6). Casa decisa dal coordinatore (decisione 3, L9): il tipo «riga» lo crea M3.d; composizione e pullback generico stanno qui e li consumano M3.h (resampling, pila e misure sulla pila H7c/H7d, decisioni 23 e 27).

ID: ADR-17.b §b.1 (regola della catena, pullback), §b.4 (per riferimento, fattore d'apertura `f_A`, funzione di covarianza locale), §b.8.
Fa: composizione delle righe di `R` con quelle degli operatori a monte fino alle sorgenti (per un RGB da debayer `ρ = R·D` fino alla CFA calibrata, ADR-17.b §b.5); pullback di un funzionale lineare; `Var(φ)`, `Cov(y_p, y_q)` entro il supporto, `f_A` con denominatore nullo assente con motivo `variance_zero`; funzione di ammissione di §b.8 (riferimento disponibile o `var.marginal_input`), che G6 chiama prima di ogni calcolo. Offerta in più (richieste di M3.l AT2, M3.m SH5b, M3.n N5/N6, M3.i I4/I6b, M3.q Q6b): **fornitore della covarianza per riferimento** su una catena di righe, funzione pura con interfaccia fissata qui: `Cov(y_p^c, y_q^d)` per pixel e piani di un insieme dato (anche fra piani diversi, per `rgb` da debayer), dalle righe del nodo composte fino alle sorgenti e dai piani di varianza delle sorgenti; insieme `D` degli scarti `Δ` con covarianza possibilmente non nulla (sorgenti condivise dalle righe di `p` e `p + Δ`), simmetrico, dichiarato dal fornitore; senza riferimento `var.marginal_input`, 0 calcoli. Il fornitore della pila di H7c (M3.h) aggiunge il termine dei master sopra questa funzione con la stessa interfaccia, senza un secondo pullback; AT2 di M3.l lo riceve come argomento. G7 da solo vale per le catene senza pila: per ingressi che discendono da una pila, I4 e I6b di M3.i e J11 di M3.j ricevono la covarianza dal fornitore H7c di M3.h (offerta O6), che contiene il termine dei master comuni (deciso dal coordinatore, punto 65 (b)). H7a di M3.h chiama la funzione di ammissione di §b.8 di G7 e aggiunge solo i controlli propri della pila.
Test: T-M3C-VAR-06 (parte pullback e `f_A`); T-M3C-VAR-11 (parte funzione di ammissione di §b.8 in G7: riferimento disponibile → ammesso, assente → `var.marginal_input`, chiamata diretta senza G6); T-M3G-PB-01 (fornitore).

### G6. Resampling: segnale, varianza, conservazione, metadati — ~400 righe

Dopo G5, G7 e G8 (campo e keyword della grandezza conservata).

ID: F-REG-03; ADR-17.b §b.5, §b.8; ADR-03.b §b.3 (riga 301: `demosaic` assente in uscita), §b.4 (`marginal`), §b.13 (`samples.interpolated`); C-06 campi 1, 6, 7; L2, L10.
Fa: operatore puro su un'immagine in memoria: `y = R x` per piano, varianza `Σ r² v` per ingresso `independent` e da righe composte per `marginal` con riferimento (mai `Σ r v`, mai `Σ r² v` sui soli piani marginali); blocco fra canali per `rgb`; modo di conservazione dichiarato (brillanza superficiale; flusso con `|det J(p)|`, fattore incluso anche nelle righe di `R`, decisione 3); uscita `variance_scope = marginal`, coverage presente, `demosaic` assente, `measure` con `samples.interpolated`, fase d'uscita secondo L15, geometria della griglia d'uscita; ammissione di §b.8 prima di ogni calcolo (senza riferimento `var.marginal_input`, 0 calcoli); stop tipizzati per gli ingressi vietati (L10), compresa la varianza con portata assente di un FITS importato (`variance.scope_unknown`, deciso dal coordinatore, punto 16), mai trattata come `independent`; rappresentabilità e `result_nonfinite` come ADR-17.b §b.10.
Test: T-M3G-SIG-01; T-M3G-SIG-02; T-M3G-FLUX-01; T-M3G-SB-01; T-M3G-RING-01; T-M3G-META-01; T-M3C-VAR-06 (parte varianze, covarianze e blocco fra canali; il caso con scala ≠ 1 anche nel modo flusso); T-M3C-VAR-11 (parte resampling, ingresso senza riferimento: `var.marginal_input` e 0 calcoli dal contatore del `fault_injector` sull'operatore); T-M3G-STOP-01 (parte ingressi).

### G10. HDU `COVERAGE` nel FITS — ~200 righe

Dopo il Gate M3.f; test rossi anche prima. **Modifica di un confine condiviso** (lettura degli input e scrittura FITS, BASE §1).

ID: ADR-03.b §b.5 (FITS e invarianti), §b.8 (limiti come emendati in G0a: 34 byte per campione sopra i 26 di M3.d, `max_file_bytes` = `2^28 · 34 + 16 MiB` = 8 720 MiB, decisione 2; preflight con la coverage nel picco; invarianti di `operator_output_invariants_hold`).
Fa: toglie `reject_coverage` (`fits.cpp:714`); scrittura dell'HDU `COVERAGE` quando presente, anche nello scrittore a flusso (`fits_stream_writer`, `fits_blocks.cpp:414`); lettura in `fits_scan.cpp` e nella residenza a blocchi (`fits_block_source`, `fits_blocks.hpp:29`, oggi campioni, `INVALID` e `VARIANCE`: la lettura a blocchi di `COVERAGE` è offerta a M3.k, richiesta IK11, e a ogni job a blocchi a valle); codici `fits.coverage_range`, `fits.extension_encoding`, `fits.extension_geometry`; nuovo `max_file_bytes` in `include/astro/fits.hpp:40`; invarianti della coverage in `validate_image` (valori finiti in `[0, 1]` anche sui pixel invalidi, codice `image.coverage`) e in `operator_output_invariants_hold` (coverage finita in `[0, 1]`; coverage 0 su un piano implica `support_incomplete` su quel pixel e piano) e controllo della dimensione del buffer della coverage in `validate_image` (campioni × piani × `sample_type` come ADR-03.b §b.5 riga 334; codice `image.coverage`, come `image.variance_size` per la varianza, `image.cpp:251`; oggi `coverage_plane` è un solo `aligned_buffer`, `image.hpp:143-146`), oggi assenti (`image.cpp` nomina la coverage solo alla riga 222). Prima del codice `codegraph impact reject_coverage validate_image operator_output_invariants_hold` (§2: 10 sorgenti e 30 file di test per `validate_image`). Impatto: cambia il limite letto da `open_fits_input` per ogni job FITS; i test che si aspettano `fits.coverage` (`test_fits`) cambiano esito per contratto; nessuna immagine esistente ha coverage, quindi i nuovi invarianti non cambiano l'esito degli altri test, che si rilanciano comunque; nessuna chiave di nodo cambia.
Test: T-M3A-TYP-07 (con un caso di buffer della coverage di dimensione sbagliata: `image.coverage`, nessuna lettura fuori dai limiti; con un caso di lettura a blocchi della coverage con `fits_block_source`, bit-identica alla lettura intera per ogni altezza dei blocchi); T-M3A-TYP-11 e T-M2A-05 rieseguiti sul confine di 34 byte (decisione 2).

### G8. WCS nelle card e card dipendenti dalla geometria — ~350 righe

Dopo G0b, G0a e G10 (stessi `fits.cpp` e `image.cpp`). **Modifica di un confine condiviso** (lettore e scrittore FITS, BASE §1) in ogni caso: le card WCS si leggono su richiesta da `header_cards` (L6, opzione E), ma la grandezza conservata e lo stato del WCS sono campi dell'immagine riletti dal file con keyword proprie (L2, decisione 6), quindi `is_interpreted` e `interpret_header` le devono riconoscere (altrimenti finirebbero in `uninterpreted_keywords` e lo scrittore le emetterebbe due volte). Prima del codice `codegraph impact interpret_header is_interpreted equivalent_content` (§2: 10 sorgenti e 27 file di test per `interpret_header`; `is_interpreted` in `fits_blocks.cpp`, `fits.cpp`, `fits_header.cpp`, `inventory.cpp`), con quei test rilanciati. Cosa cambia: l'insieme delle keyword interpretate di ADR-03.a (emendamento di G0a); `uninterpreted_keywords` cambia solo per file che portano le keyword nuove, che oggi nessun artefatto ha, quindi nessun report esistente cambia e nessun nodo diventa `stale`; la versione dei nodi esistenti non cambia.

ID: ADR-10 parte WCS (rappresentazione, stati, artefatto serializzato); ADR-03.b (emendamento di G0a: stato del WCS, grandezza conservata, card dipendenti dalla geometria e dal campionamento); L6, L8; NFR-SEC-04 (fuzz breve del parser delle card e del lettore di `astro.wcs.v1`).
Fa: tipo WCS TAN e sua lettura da `header_cards` (forme CD, PC+CDELT, CROTA2), con stato `valid`, `invalid:<motivo>`, `absent`; controllo strutturale del WCS importato, compresa la coerenza con la geometria dell'immagine; scrittura delle card WCS di un WCS valido; costruzione di un WCS da `CRVAL`, `CRPIX`, CD con il controllo strutturale (offerta a M3.p PU7); conversioni pixel ↔ cielo e proiezione TAN attorno a un punto tangente come funzioni pure, in coordinate pixel base 0 con la conversione a base 1 solo dentro il tipo WCS (decisione 4; offerte a M3.p PU4, PU7 e a M3.q Q3b, Q5); scrittore e lettore dell'artefatto WCS serializzato `astro.wcs.v1` di ADR-10 (decisioni 6, 25 e 46) sopra il formato `json` di E4j, con `CRPIX` in base 1 come nelle card; lo scrittore è l'unico del progetto: M3.p (PU8) lo chiama, non ne scrive uno proprio; funzione che, per un operatore che cambia geometria, toglie dall'uscita le card dipendenti dalla geometria e dal campionamento dell'elenco chiuso di L8 (comprese `XBINNING`/`YBINNING`, campi interpretati `binning_x`/`binning_y`) e, quando la griglia d'uscita è quella di un frame di riferimento, le sostituisce con quelle del riferimento; campo e keyword della grandezza conservata e dello stato del WCS secondo G0a, con `equivalent_content` esteso (impatto di §2: `image.cpp` e i test che lo usano); se L6 sceglie WCSLIB, `third_party::verify_once()` prima della prima chiamata (U12 obbligo 5).
Test: T-M3G-WCS-01; T-M3G-WCS-04 (fuzz).

### G9. WCS dell'uscita, composizione diagnostica e controllo G-WCS — ~250 righe

Dopo G8 e G4.

ID: G-WCS; §8.6 (righe 1022-1030); ADR-10 parte WCS; L7 (decisioni 4, 5, 6).
Fa: WCS dell'uscita = WCS del frame di riferimento con il suo stato (`valid` se TAN rappresentabile e strutturalmente corretto, `invalid:<motivo>` altrimenti, `absent` se il riferimento non ha WCS), mai le card WCS dell'ingresso del frame (decisione 6); composizione diagnostica `WCS_in_k(T_k(p))` esatta per i modelli P0 (`CRPIX`, `CD` trasformati), con la conversione base 0 → base 1 delle coordinate del progetto (decisione 4); scarto angolare massimo fra WCS composto e WCS del riferimento sulla griglia di punti di ADR-10, riportato nel report come diagnostica, senza soglia né invalidazione; nessun rifit (decisione 5); funzione del controllo G-WCS per i consumatori (stop tipizzato prima di ogni calcolo con WCS `invalid` o `absent`; validazione strutturale del WCS importato con P-IMPORT, compresa la coerenza con la geometria dell'immagine).
Test: T-M3G-WCS-02; T-M3G-WCS-03.

### G11. Job `warp.resample`: preflight, piano, blocchi, registro — ~400 righe

Dopo G6, G9, G10 e l'emendamento ADR-06 di G0a.

ID: F-REG-03; BASE §2-§3 (voce del registro, job minimo, suite di conformità); ADR-03.b §b.14 (riga `resample`, L15); ADR-06 (emendamento di G0a); ADR-05 (chiave: operatore, interpolatore, parametri, politica, conservazione, versione dell'algoritmo, trasformazione); ADR-07 (`simd` secondo L12); L5, L10, L11, L15.
Fa: job che legge l'immagine da un nodo del prodotto (calibrazione, debayer) o da file dichiarato, l'artefatto `astro.registration.v1` di M3.f (trasformazione, direzione, convenzione delle coordinate, covarianza nella forma pubblicata (`s²(AᵀWA)⁻¹`, mai ricalcolata, decisione 26), geometrie e identità del frame di riferimento) attraverso il lettore di `astro.registration.v1` di M3.f (unità F6) sopra il formato `json` dell'unità E4j di M3.e (decisioni 14 e 26; nessun lettore proprio), il WCS di riferimento dalla sorgente dichiarata nella ricetta, campo `wcs_reference_source` ∈ {`header`, `artifact`}, obbligatorio e senza default (decisione 25): `header` legge le card del frame di riferimento (`peek_header`), `artifact` legge il nodo WCS risolto da M3.p, artefatto `astro.wcs.v1` col lettore di G8 (decisioni 25 e 46), e verifica che l'identità dell'immagine dell'artefatto sia il frame di riferimento della registrazione e che la sua geometria sia la griglia d'uscita (richiesta di M3.p e M3.q, QS1); le card di campionamento dell'uscita vengono dal frame di riferimento (decisione 6); per gli ingressi `marginal` con riferimento, gli artefatti a monte necessari alle righe composte (L10), risolti da una funzione pura esposta (nodo d'ingresso → artefatti a monte che le righe richiedono, con l'identità attesa, letti con `read_verified_input`, `hash.hpp`), di cui G11 è proprietaria (decisione 52 a: una sola implementazione, nessuna copia nelle slice a valle); la usano H9s di M3.h, che la estende alla pila dove serve, N11 di M3.n e SH5b di M3.m, e attraverso l'estensione di H9s M3.l (DN5b) e M3.q (Q10); preflight con ogni stop prima di ogni prenotazione: riga `resample` con `require_operation_allowed` (fase e linearità, L15; **modifica di un confine condiviso**: la tabella delle operazioni in `operations.cpp`, `codegraph impact require_operation_allowed` in §2, test rilanciati), artefatto della registrazione assente (nessun campo di stato: l'assenza ferma il nodo, decisione 26), sorgente del WCS di riferimento assente o non dichiarata, artefatto WCS assente o invalido, artefatto WCS di un'immagine diversa dal frame di riferimento o con geometria diversa dalla griglia d'uscita, direzione o convenzione assente, griglia d'uscita diversa dalla griglia del riferimento, ingresso vietato, budget sotto il minimo; piano di memoria; blocchi di righe d'uscita e worker con bit-identità; provenance dei campi di C-06 campo 10 e scarto diagnostico del WCS (G9); report JSON versionato `astro.resample_report.v1` (nome proposto; richiesta di M3.r, sezione delle interfacce: coverage per piano, stato del WCS dell'uscita e sua sorgente, scarto diagnostico, interpolatore, politica, grandezza conservata, `geometry_uncertainty`); voce nel registro con job minimo e suite di conformità.
Test: T-M3G-JOB-01; T-M3G-MEM-01; T-M3G-DET-01; T-M3G-RES-01 (funzione di risoluzione degli artefatti a monte, decisione 52 a); T-M3G-STOP-01 (parte job: preflight con fase `raw`, `prestacked`, linearità `nonlinear`, `unknown`, 0 calcoli, nessun artefatto); T-M3C-VAR-11 (parte resampling, con riferimento: lo stesso ingresso prodotto nel progetto, riferimento ricostruito dal DAG, nessuno stop).

### G12. Monte Carlo del resampling — ~300 righe, solo test

Dopo G2, G3a (scene) e G6 (le statistiche si calcolano sull'operatore puro; la parte attraverso il job la copre G13). Nessun codice di prodotto.

ID: ADR-17.b §b.12, protocollo MC-lin; §b.5 (geometria).
Test: T-M3C-VAR-07 (ingresso `independent` e RGB da debayer; criteri (A) con la tolleranza di C-06, (B), (C); mancata discriminazione ≤ 10⁻⁶ contro ogni `V_0`); T-M3C-VAR-10 (report `geometry_uncertainty = not_propagated`, binario; rapporto fra varianza empirica e varianza del piano misurato e registrato, senza soglia). Etichetta slow, esecuzione seriale.

### G13. Dalla registrazione al resampling, guasti e dato reale — ~250 righe, solo test

Dopo G11.

ID: §21.5 riga 2689; NFR-TEST-02 (D-08 §5, «Rotazioni, traslazioni subpixel» e «Bordi», riga 71); T-FBK-01 parte M3.g; T-M2F-02; PUB-REG-01 (acquisito, decisione 13; i test leggono i FITS decompressi in `data/public/eso-092.D-0449A/fits/` e ne verificano lo SHA-256 dal record, nessuna decompressione nei test né nel prodotto, deciso dal coordinatore, punto 24; ogni lettura di `data/public` passa dal supporto comune di S2c di M3.s, che si fonde in fase 0 prima di T-M3G-REAL-01, deciso dal coordinatore, punto 63 (d)).
Test: T-M3G-E2E-01 (registrazione di M3.f su `FIX-SYN-WARP-01` → nodo di resampling → FITS con `COVERAGE`, varianza, stato del WCS e grandezza conservata, riletto e confrontato con l'oracle); T-M3G-REAL-01 (L13); guasti di T-FBK-01 sul percorso del prodotto (trasformazione ambigua o assente, Jacobiano assente, WCS invalido verso un consumatore di prova, budget sotto il minimo): nessun percorso alternativo; riesecuzione di T-M2F-02 sul percorso con resampling.

## 6. Contratto scientifico per unità

Valido per G4, G5, G6, G7, G9. Il testo normativo sarà in C-06, ADR-10 e ADR-17.b; qui solo cosa l'unità rende verificabile.

| Aspetto | Regola |
|---|---|
| Modello | `y = R x`, `R` fissata da trasformazione, kernel, politica dei bordi e maschera d'ingresso (ADR-17.b §b.5); direzione `T_out_to_in` |
| Varianza | Ingresso `independent`: `Var(y_p) = Σ r_px² v_x`, `Cov(y_p, y_q) = Σ r_px r_qx v_x` (anche negativa). `marginal`: righe composte fino alle sorgenti. Vietati `Σ r v` e `Σ r² v` sui soli marginali. Uscita `marginal` |
| Geometria | Varianze condizionate a `R`; `geometry_uncertainty = not_propagated` nel report |
| Coordinate | Pixel base 0, centro del pixel sulle coordinate intere; base 1 solo dove si legge o si scrive un WCS FITS (decisione 4) |
| Coverage | Frazione geometrica dell'impronta coperta da campioni validi, in `[0, 1]`; non la somma dei pesi; 0 → `support_incomplete` |
| Conservazione | Modo dichiarato nel nodo: brillanza superficiale (media per unità di area) o flusso integrato (brillanza × `|det J|`, fattore incluso nelle righe di `R`); test separati sull'unità dichiarata |
| Bordi | Politica dichiarata per interpolatore (L3), parte di `R`, nella provenance; nessuna rinormalizzazione universale a 1; uscita valida solo con coverage > 0 e almeno un tap valido con peso non nullo, altrimenti invalida con l'unione dei bit e `support_incomplete` |
| WCS | Uscita con il WCS del frame di riferimento (decisione 6); WCS composto del frame solo diagnostico, scarto nel report; riferimento non rappresentabile → `invalid`; mai il WCS d'ingresso del frame; nessun rifit in P0 (decisione 5) |
| Errore | Stop tipizzati prima del calcolo (ingresso vietato, trasformazione invalida, Jacobiano assente o degenere, `var.marginal_input`); nessun artefatto (NC-21); nessun cambio d'interpolatore o di politica |
| Riproducibilità | Pesi e accumuli in f64, ordine dei tap fisso, un arrotondamento al tipo d'uscita; bit-identico con 1, 2, 4 worker e ogni altezza dei blocchi; nessun seed |

## 7. Test e misure

Già nella matrice con criteri fissati nei contratti (questo piano non li ridefinisce): T-M3A-TYP-07, T-M3A-TYP-11 (ADR-03.b §b.10, unità M3.g, righe 158 e 162 della matrice); T-M3C-VAR-06, 07, 10 e la parte M3.g di 11 (ADR-17.b §b.12, righe 230-235; VAR-11 diviso fra G6, senza riferimento, e G11, con riferimento dal DAG); T-M2A-05 rieseguito in G10 sul nuovo confine (decisione 2). `grep -n "M3.g" docs/test-matrix.md` non dà altre righe. **Da aggiungere alla matrice** (G0a), con criteri fissati in C-06 (G1) e ADR-10 (G0b):

| ID | Verifica | Unità |
|---|---|---|
| T-M3G-KER-01 | Pesi di ogni interpolatore per fase contro l'oracle razionale; ordine dei tap; somma dei pesi; pesi firmati dove la tabella 8.6.1 li ammette | G4 |
| T-M3G-SIG-01 | Casi esatti per costruzione (campo costante, shift intero, gradiente lineare per i kernel che lo riproducono): solo arrotondamento, discretizzazione 0 | G6 |
| T-M3G-SIG-02 | Scene band-limited, delta e gradiente con shift subpixel, rotazione e scala: errore contro la verità analitica entro bound di discretizzazione (D) + arrotondamento (E), le due parti dichiarate separate | G6 |
| T-M3G-FLUX-01 | Gate del flusso integrato: modo flusso, scala con `|det J| ≠ 1`, somma sui pixel interni contro l'integrale analitico | G6 |
| T-M3G-SB-01 | Gate della brillanza superficiale: modo brillanza, stessa scena, media per unità di area contro la verità analitica; il modo flusso fallisce il criterio del fattore atteso | G6 |
| T-M3G-RING-01 | Overshoot sul gradino per bicubica e Lanczos contro la risposta analitica del kernel; nessun overshoot per nearest e bilineare | G6 |
| T-M3G-COV-01 | Coverage contro l'oracle razionale dell'impronta: bordi, buchi invalidi, rotazione pitagorica, scala; Lanczos con somma dei pesi 1 e coverage < 1; nearest con campione valido e coverage parziale | G5 |
| T-M3G-EDGE-01 | Ogni politica ammessa per interpolatore: valori, validità, varianza cambiata dalla rinormalizzazione, politica nella provenance; combinazione non ammessa → stop; nessun tap valido con peso non nullo e coverage > 0 (nearest con il campione scelto invalido e l'impronta in parte su celle valide; rinormalizzazione con somma dei pesi validi nulla) → uscita invalida con l'unione dei bit e `support_incomplete`, mai 0 o una somma parziale marcata valida | G5 |
| T-M3G-PB-01 | Fornitore della covarianza per riferimento (G7): `Cov(y_p^c, y_q^d)` su un insieme di pixel e piani contro il pullback razionale dell'oracle di G3b, per resampling di un mono `independent` e di un `rgb` da debayer (piani diversi compresi); `D` dichiarato uguale all'insieme degli scarti con sorgenti condivise dell'oracle, simmetrico; `Cov(p, q) = Cov(q, p)`; senza riferimento `var.marginal_input`, 0 calcoli | G7 |
| T-M3G-MASK-01 | Trasferimento dei bit con la stessa mappatura delle coordinate; trasformazione asimmetrica in cui la direzione sbagliata sposta la maschera (il test fallisce sul prodotto mutato) | G5 |
| T-M3G-META-01 | Uscita: `variance_scope = marginal`, `demosaic` assente, `samples.interpolated`, coverage presente, grandezza conservata dichiarata, fase d'uscita secondo L15, provenance completa | G6 |
| T-M3G-STOP-01 | CFA, `marginal` senza riferimento, varianza con portata assente da un FITS importato (punto 16), `multi_plane` secondo L10, artefatto della registrazione assente (stop del nodo dipendente, 0 calcoli), trasformazione senza direzione o convenzione, `wcs_reference_source` assente o non dichiarata, artefatto WCS assente o invalido, artefatto WCS di un'immagine diversa dal frame di riferimento o con geometria diversa dalla griglia d'uscita, Jacobiano assente o degenere, modello non ammesso (omografia, euclidea), griglia d'uscita diversa da quella del riferimento, fase `raw` o `prestacked`, linearità `nonlinear` o `unknown` (riga `resample`, L15): stop tipizzato, 0 calcoli (`fault_injector`) | G4, G6, G11 |
| T-M3G-WCS-01 | Card WCS lette e scritte (CD, PC+CDELT, CROTA2), stati e motivi; artefatto `astro.wcs.v1` scritto e riletto identico, con un pixel base 0 noto che va nelle stesse coordinate celesti dalle card e dall'artefatto (il caso fallisce se la conversione a base 1 manca o è doppia nel percorso dell'artefatto, decisione 4); conversioni pixel ↔ cielo e proiezione TAN contro l'oracle TAN di G3b; costruzione da `CRVAL`, `CRPIX`, CD con CD singolare o valori non finiti → stato `invalid`; card dipendenti dalla geometria e dal campionamento filtrate o sostituite con quelle del riferimento nell'uscita, compresi `XBINNING`/`YBINNING` (campo interpretato), `XPIXSZ`/`YPIXSZ`, `SECPIX`/`PIXSCALE`, con un caso a scala ≠ 1 | G8 |
| T-M3G-WCS-02 | Uscita con il WCS del riferimento per ogni frame della pila (identico, decisione 6); composizione diagnostica contro l'oracle TAN in `long double` su una griglia, per traslazione, similitudine e affine; scarto angolare nel report; una sorgente a coordinate pixel base 0 note va nelle coordinate celesti attese, e il caso fallisce se la conversione base 0 → base 1 manca o è applicata due volte (decisione 4); direzione inversa rilevata | G9 |
| T-M3G-WCS-03 | Controllo G-WCS: `valid` passa; `invalid` (SIP, TPV, proiezione non TAN), `absent`, importato strutturalmente errato, WCS fuori dalla geometria dell'immagine → stop prima del calcolo del consumatore di prova | G9 |
| T-M3G-WCS-04 | Fuzz breve del parser delle card WCS e del lettore di `astro.wcs.v1` sotto ASan/UBSan (NFR-SEC-04) | G8 |
| T-M3G-DET-01 | Bit-identità con 1, 2, 4 worker e altezze dei blocchi, anche del report `astro.resample_report.v1` (campi completi, versione controllata in lettura); chiave diversa per interpolatore, parametri, politica, conservazione, trasformazione, versione | G11 |
| T-M3G-MEM-01 | Piano del job: minimo − 1 → stop prima di ogni prenotazione; minimo → termina | G11 |
| T-M3G-JOB-01 | Voce `warp.resample` nella suite di conformità (T-M3BASE-01…23; T-M3BASE-23, OB-20, `docs/test-matrix.md` riga 314, si applica a un job che produce immagini) | G11 |
| T-M3G-RES-01 | Funzione di risoluzione degli artefatti a monte (decisione 52 a): per il resampling di un `rgb` da debayer con riferimento, insieme e identità attese (chiave del nodo e digest di debayer, light calibrato, master, con i piani di varianza) contro la fixture, uguali a quelle che il job `warp.resample` usa; artefatto assente o con identità diversa → stop tipizzato prima di ogni calcolo (contatore del `fault_injector` a zero) | G11 |
| T-M3G-E2E-01 | Registrazione → resampling → FITS riletto, contro l'oracle | G13 |
| T-M3G-REAL-01 | PUB-REG-01: frame registrati e ricampionati; coerenza senza verità (classe R) secondo L13 | G13 |

- **Fixture**: `FIX-SYN-WARP-01` parte g (G3a, G3b); per gli RGB da debayer la fixture CFA di M3.d. Verità scritta nel test, mai col codice del prodotto.
- **Classi delle soglie** (ADR-09.b riga 131, riga C-06: «Coverage, bordi, WCS non rappresentabile B»): D più E con le due parti separate per segnale, flusso, brillanza (SIG-02, FLUX-01, SB-01); E per KER-01, SIG-01, RING-01; E con regola I per VAR-06 e PB-01; S (MC-lin) per VAR-07; B per EDGE-01, MASK-01, META-01, STOP-01, WCS-01, WCS-03 (WCS non rappresentabile), DET-01, MEM-01, JOB-01, VAR-10 (report), VAR-11; R per REAL-01. Due test misurano un valore numerico contro un oracle che ADR-09.b mette in classe B: COV-01 (il valore della coverage ha l'arrotondamento del ritaglio in f64: E; le proprietà `[0, 1]`, coverage 0 → `support_incomplete`, coverage diversa dalla somma dei pesi restano B) WCS-02 (composizione diagnostica e conversione delle coordinate contro l'oracle TAN: E; lo stato resta B) e WCS-01 (conversioni pixel ↔ cielo e proiezione TAN contro l'oracle: E; card, stati e artefatto restano B). Emendamento della riga C-06 di ADR-09.b in G0a, con review: «Coverage: valore E, proprietà B; bordi B; WCS non rappresentabile B; conversioni e composizione del WCS E». Divergenza registrata in §12.
- **Tolleranze**: 0 dove l'oracle verifica esatta ogni operazione; bound di C-06 (discretizzazione e arrotondamento separati) altrove; regola I per le varianze; mezzo ulp f32 se l'uscita è f32. Fissate in C-06, ADR-10 e nel protocollo prima della misura.
- **Dato reale**: PUB-REG-01, acquisito l'11/11/2026 (decisione 13): 48 file ESO EFOSC2 in `data/public/eso-092.D-0449A/`, light con WCS TAN nelle card (0,2408 arcsec/pixel), binning 2×2, 1030×1030; record `docs/datasets/PUB-REG-01.md` nel checkout principale; i test leggono i FITS decompressi in `data/public/eso-092.D-0449A/fits/`, ne verificano lo SHA-256 dal record e non riscaricano né decomprimono (punto 24).

**Mappa di tracciabilità** `tests/trace/M3g.tsv` (scheletro G0a; ogni unità aggiunge i propri test; completa al gate; una riga per ID, le righe con lo stesso ID fuse, decisione 9). `trace.py check --stage M3.g` controlla ogni ID dello stadio e ogni prerequisito con stadio `M3*` (`tools/trace.py`, `evaluate`, righe 155-198), quindi la mappa ha una riga per:

| ID | Test (questa slice) | Unità |
|---|---|---|
| F-REG-03 | KER-01, SIG-01, SIG-02, FLUX-01, SB-01, RING-01, COV-01, EDGE-01, MASK-01, PB-01, META-01, STOP-01, DET-01, MEM-01, JOB-01, RES-01, E2E-01, REAL-01; T-M3C-VAR-06, 07, 10, 11; T-M3A-TYP-07, 11 | G4…G13 |
| G-WCS | T-M3G-WCS-02, WCS-03 | G9 |
| M3.g | — (aggregato) | — |
| C-06 | KER-01, SIG-02, FLUX-01, SB-01, COV-01, EDGE-01; T-M3C-VAR-06, 07 | G1 (contratto), G4…G6 |
| ADR-10 | T-M3G-WCS-01…04 | G0b, G8, G9 |
| ADR-17.b | T-M3C-VAR-06, 07, 10, 11, T-M3G-PB-01, T-M3G-RES-01 più le righe delle slice c, d | G6, G7, G11, G12 |
| D-17.b | T-M3C-VAR-06, 10, 11 più le righe della slice c | G6, G11, G12 |
| ADR-03.b | T-M3A-TYP-07, 11, T-M2A-05 (confine di 34 byte), T-M3G-STOP-01 (riga `resample` di §b.14) più le righe di a, b, c, d | G10, G11 |
| ADR-09.b, D-09.b | T-M3C-VAR-07 (S, MC-lin), T-M3G-SIG-02, FLUX-01, SB-01 (D più E) eseguiti da questa slice, più le righe di `M3b.tsv` (decisione 9: mappati sui test statistici della slice) | G6, G12 |
| F-IO-02, F-IO-03, F-IO-04, F-IO-08, G-CAL, NFR-LIC-01.d, ADR-08.b | righe di `tests/trace/M3a.tsv` | G0a (copia), verifica al gate |
| F-CAL-01.b, C-02.b, D-16, ADR-16.b | righe di `M3b.tsv` (e `M3c.tsv` per ADR-16.b, D-16) | idem |
| F-CAL-02.b, F-CAL-03.b, F-CAL-04, F-CAL-06.b, C-01.b | righe di `M3c.tsv` | idem |
| F-CAL-08, C-03 | righe di `M3d.tsv` | idem |
| F-REG-01, C-04 | righe di `M3e.tsv` | idem |
| F-REG-02, C-05 | righe di `M3f.tsv` | idem |
| M3.a…M3.f | — (aggregati) | — |

## 8. Lacune dei contratti

Il contratto non le decide e il piano neppure: opzioni e raccomandazione in `docs/decisions/M3g-lacune.md`. Le decide il coordinatore in G0a (L6 in G0b; L1…L4, L10 in G1); L5, L7 e L9 sono già decise dal coordinatore (decisioni 3, 4, 5, 6, 14).

- **L1** — interpolatori P0, parametri dei kernel, valutazione (tabella o forma chiusa), normalizzazione dei tap. Prima di G1.
- **L2** — verità e grandezza conservata per interpolatore; modi di conservazione e loro rappresentazione sull'immagine. Prima di G0a, G1.
- **L3** — politiche dei bordi e dei pixel invalidi ammesse per interpolatore; regola di validità; bit trasferiti. Prima di G1.
- **L4** — algoritmo della coverage e trasformazioni per cui è esatta. Prima di G1.
- **L5** — modelli di trasformazione ammessi e interfaccia con M3.f. **Deciso dal coordinatore** (decisioni 4, 5, 14): traslazione, similitudine, affine; `x_frame = T(x_ref)` in base 0; artefatto `astro.registration.v1` letto col lettore di M3.f (F6) sopra il formato `json` di M3.e (E4j; decisioni 14 e 26).
- **L6** — ADR-10: perimetro (parte WCS ora), WCSLIB nel prodotto o TAN del progetto, oracle indipendente, lettura delle card WCS (la rappresentazione P0 è decisa dal coordinatore, decisione 6; nome e formato d'ingresso dell'artefatto, `astro.wcs.v1` letto col `json` di E4j, decisione 46). Prima di G0b.
- **L7** — G-WCS. **Deciso dal coordinatore** (decisioni 5, 6): controllo strutturale più stato, nessun rifit né tolleranza in P0, stop nei consumatori.
- **L8** — card dipendenti dalla geometria e dal campionamento. Prima di G0a, G8.
- **L9** — casa e interfaccia di righe e pullback generici. **Deciso dal coordinatore** (decisione 3): tipo in M3.d, composizione e pullback in G7.
- **L10** — ingressi ammessi e combinazioni vietate, compresa la varianza con portata assente di un FITS importato (decisione 16); artefatti a monte letti dal job per le righe composte. Prima di G1, G11.
- **L11** — residenza e modello di memoria del job (emendamento ADR-06). In G0a.
- **L12** — percorso SIMD (campo `simd` di ADR-07). In G0a.
- **L13** — dato reale PUB-REG-01: cosa si verifica senza verità. Prima di G2, G13.
- **L14** — maschere nel perimetro: `invalid_mask` sì, `edit_mask` e riordino in M3.j. In G0a.
- **L15** — riga `resample` della tabella operazione × fase × linearità e fase d'uscita (ADR-03.b §b.14). In G0a, prima di G1 e G11.

## 9. Gate M3.g

Criterio di uscita (§21.5 riga 2689; `plans/M3.md` riga 81): **trasformazioni note, covarianza tra output, conservazione dichiarata; due gate separati di flusso e brillanza; politica dei bordi nella provenance; coverage geometrica; discretizzazione separata dall'arrotondamento; `R C Rᵀ`; WCS non rappresentabile o rifit oltre tolleranza → WCS invalido e stop dei consumatori (G-WCS)**. Il ramo «rifit oltre tolleranza» non è raggiungibile in P0 (decisione 5, §12); resta «WCS non rappresentabile». Verificabile così:

1. Un solo run completo, sullo stesso commit, di `ctest --preset dev-full` (sanitizer, slow compresi) e di `release`, ogni test del preset passato. Rilancio del singolo test = diagnosi, non PASS.
2. Test del gate: T-M3G-FLUX-01 e T-M3G-SB-01, ciascuno per ogni interpolatore P0 (due gate separati); T-M3G-SIG-01, SIG-02 (trasformazioni note, discretizzazione e arrotondamento separati); T-M3C-VAR-06, 07 (covarianza tra output, `R C Rᵀ`); T-M3G-COV-01, EDGE-01 (coverage, bordi); T-M3G-WCS-02, 03 (G-WCS).
3. Tutti gli altri test di §7 passati, comprese le righe della matrice T-M3A-TYP-07, 11 e T-M3C-VAR-10, 11 (parte M3.g).
4. Rieseguiti: i test elencati da `codegraph impact` di §2 (FITS, `validate_image`, `equivalent_content`, `operator_output_invariants_hold`, `interpret_header`, `require_operation_allowed`), T-M2A-05 sul confine di 34 byte, T-M2F-02, suite di conformità completa.
5. T-FBK-01 parte M3.g: ogni guasto di G13 si inietta sul percorso del prodotto e nessun percorso alternativo parte (nessun cambio di interpolatore, politica o WCS).
6. Dato reale PUB-REG-01 (acquisito, decisione 13) letto dai FITS decompressi in `data/public/eso-092.D-0449A/fits/` con lo SHA-256 del record verificato dal test (punto 24; T-M3G-REAL-01).
7. Tracciabilità con i due comandi espliciti, sui junit di `dev-full` e di `release` dello stesso commit, entrambi con uscita 0 e «0 non coperti» (righe di §7, prerequisiti compresi; deciso dal coordinatore, punti 9 e 32): `python3 -S tools/trace.py check --stage M3.g --map tests/trace/M3g.tsv --build-dir build/dev --ctest-junit tmp/dev-full-junit.xml` e `python3 -S tools/trace.py check --stage M3.g --map tests/trace/M3g.tsv --build-dir build/release --ctest-junit tmp/release-junit.xml`; `tools/check.sh --step trace` usa solo il junit dei test `fast` ed è informativo (non contiene i test `slow` di G12); protocollo `M3g-protocollo.md` committato prima del primo record di misura.
8. Review PASS per ogni unità (tetto 2 giri); build pulita dev e release.

Ogni dichiarazione di chiusura cita comando, commit, passati/totali, elenco dei non passati.

## 10. Evidenza

`docs/evidence/M3g-G<n>.md` per unità e `docs/evidence/M3-g.md` per il gate: comando, commit, hash dei dati (SHA-256 di PUB-REG-01 dal suo record), versioni (WCSLIB se usata), ambiente (CPU, RAM, compilatore, preset, worker), esito, limiti. `K` e seed dal protocollo. Per ogni interpolatore: errore di discretizzazione e di arrotondamento separati, errore di flusso e di brillanza, overshoot, coverage, varianza e covarianza tra uscite; rapporto di T-M3C-VAR-10 come limite. Blocchi evidenza rigenerati con `tools/evidence.py`.

## 11. Rollback e rischi

- Rollback: ogni unità è un commit coerente; il resampling è un operatore nuovo e nessun artefatto esistente cambia chiave. G10 e G8 toccano il FITS: le immagini senza coverage e senza WCS si scrivono come prima (rilancio dei test di §2).
- **Contratti assenti**: C-06 e ADR-10 non esistono; i bound di classe D per kernel e banda sono il lavoro più rischioso (G1). Un ritardo tiene aperto il gate, non si declassa.
- **Dipendenza da M3.d e M3.c** per il tipo «riga», le righe del debayer e i campi `channel_covariance`, `demosaic` (M3.d, decisione 3) e `variance_scope` (M3.c, decisione 1): se M3.d non espone le righe, gli RGB da debayer non hanno riferimento e il resampling su di essi si ferma con `var.marginal_input` (ADR-17.b §b.8), il che lascia scoperti T-M3C-VAR-06 e 07 (RGB): il gate resta aperto (L9, L10).
- **WCS vecchio nelle card**: oggi le card WCS passano verbatim dalla calibrazione all'uscita e dallo scrittore al file; senza il filtro di G8 un'immagine ricampionata porterebbe il WCS dell'ingresso (§8.6, «Non si conserva un WCS vecchio»). L8.
- **Costo della coverage esatta** per pixel (ritaglio di poligoni) e delle righe composte per gli RGB: stimato, non misurato; un costo inaccettabile riapre C-06 (nessuna approssimazione silenziosa).
- **Memoria**: con rotazioni forti una fascia d'uscita mappa quasi tutto l'ingresso; il modello di ADR-06 va scritto prima del codice (L11).
- **Dato pubblico**: PUB-REG-01 acquisito (decisione 13); i light portano WCS TAN e binning 2×2, quindi il dato reale esercita la regola delle card di campionamento (L8) e lo scarto diagnostico del WCS. L'archivio riscrive un commento dell'header a ogni download: i test usano solo la copia locale, i FITS decompressi di `fits/` con lo SHA-256 verificato (punto 24).
- **Review**: Argon senza quota secondo `STATO.md`; revisore Opus separato, tetto di 2 giri tenuto dal coordinatore.
- Una funzione P0 mancante blocca la milestone: nessun interpolatore, gate o parte del WCS si declassa a P1.

## 12. Divergenze registro e riepiloghi

Il registro (appendice D) vince.

- **Drizzle**: nella tabella 8.6.1 e in C-06 campo 4, ma P1 (riga 556, F-STK-06 riga 1871). Fuori da M3.g.
- **«WCS invalido e stop (G-WCS)»** (`plans/M3.md` riga 81) contro §8.6 (riga 1030: «il WCS viene marcato invalido ... Le funzioni che richiedono WCS si bloccano»): il resampling non si ferma per il WCS (la registrazione relativa non lo richiede, C-05 campo 2 «WCS opzionale»); si fermano i consumatori. Deciso dal coordinatore (decisione 6; L7).
- **Rifit TAN oltre tolleranza**: `plans/M3.md` riga 107 (guasto «rifit oltre tolleranza»), riga 81 e §8.6 riga 1030 lo prevedono; con i soli modelli affini di P0 (decisione 5) la composizione è sempre esatta e il rifit non è raggiungibile. Omografia, euclidea e rifit rinviati a F-REG-05 (P1, M6.a). Deciso dal coordinatore (decisione 5).
- **WCS dell'uscita**: §8.6 (righe 1022-1030) compone `WCS_out(p) = WCS_in(T_out_to_in(p))` per il singolo frame; M3.g scrive su ogni frame il WCS del riferimento, identico per la pila (M3.h I5), e riporta lo scarto dal WCS composto come diagnostica. Deciso dal coordinatore (decisione 6).
- **Classi della riga C-06 di ADR-09.b** (riga 131: «Coverage, bordi, WCS non rappresentabile B») contro COV-01, WCS-01 (parte conversioni) e WCS-02, che misurano un valore contro un oracle con arrotondamento (E): emendamento in G0a (§7, «Classi delle soglie»).
- **ADR-10**: un solo nodo nel registro (riga 3408), usato da g (WCS), k (C-09), q (C-16), s (profilo del TIFF). Scritto in due parti nello stesso file (L6).
- **WCSLIB**: `plans/M3.md` («Dipendenze esterne», riga 63: solo oracolo, TAN del progetto «per DEC-02»; DEC-02, piano attivo riga 344: algoritmi astronomici «sviluppati o controllati dal progetto») contro `plans/M3a.md` riga 232 («WCSLIB corrente nel prodotto (M3.g, M3.p)») e U12 riga 64 (WCSLIB del prodotto non può fare da oracolo). Decide ADR-10 (L6).
- **ID `T-M3C-VAR-06/07/10/11` e `T-M3A-TYP-07/11`** eseguiti in M3.g: nati in ADR-17.b e ADR-03.b con unità M3.g; si conserva l'ID.
- **«Una sola formulazione P0 per famiglia»** (`plans/M3.md`, M3.entry) contro «resampling selezionabile»: ADR-09.b riga 39 fissa la formulazione `y = R x` con interpolatore come parametro; seguito ADR-09.b.
- **«Maschere»** (`plans/M3.md` riga 81): letto come maschera d'invalidità (ADR-03); le maschere fotografiche e il riordino sono di M3.j (L14).
- **«Al massimo due slice attive insieme»** (`plans/M3.md` riga 140): sostituito dalla regola del carico di `CLAUDE.md` («Modelli e parallelismo»), decisione 10; nessuna unità di codice si fonde prima del ff del Gate M3.f.

**Rinvii ad altre slice** (con l'ID che li verifica):

| Cosa | Dove | ID |
|---|---|---|
| Drizzle | M6 | F-STK-06 |
| Distorsione e WCS esteso | M6.a | F-REG-04.b |
| Omografia, euclidea, rifit TAN del WCS oltre tolleranza (decisione 5) | M6.a | F-REG-05 |
| Card dipendenti dalla geometria negli operatori esistenti che cambiano geometria: il crop dell'import RAW (M3.a, `plans/M3a.md` riga 69) sposta l'origine senza aggiornare `CRPIX`; la regola di L8 emendata in ADR-03.b vale per ogni operatore, ma il codice del crop non è di M3.g | coordinatore | da assegnare; proposta: caso aggiuntivo di T-M3A-RAW-02 (crop dichiarato) |
| Validazione del WCS su stelle e catalogo | M3.p, M3.q | F-REG-04.a (T-AST-ASSIST01), F-POST-05.a.1 |
| Coverage e conteggio dei campioni nello stack; pullback attraverso `R` nella pila | M3.h | F-STK-02, T-M3C-VAR-08 |
| Maschere fotografiche dopo un riordino | M3.j | F-POST-08.a.1, G-MASK |
| Export con `COVERAGE`, WCS e grandezza conservata in `BUNIT` | M3.s | NFR-EXP-01.b, C-10.b |
| Benchmark del resampling (carico B1) | M3.s | NFR-TEST-03 |
| Parte colore di ADR-10 | M3.k | C-09 |

## Interfacce attese dalle slice precedenti e offerte alle successive

Assunzioni da riconciliare fra i piani (nessuna di queste slice ha codice oggi).

**Da M3.c**: luce calibrata mono o CFA con `variance_scope = independent`, maschera con i bit di ADR-16.a più `support_incomplete`, senza coverage (C-01.b C7.2, riga 122: «da quei bit la coverage nasce negli operatori geometrici»), `header_cards` copiate dal light (`calibration.cpp:750`); tipo `variance_scope` e keyword `ASTRVSCP` (decisione 1).

**Da M3.d**: RGB `layout = rgb` con `demosaic`, `variance_scope = marginal`, piani `channel_covariance` (ADR-17.b §b.4) e HDU `CHANCOV`, con `max_file_bytes` a 26 byte per campione (D5, decisione 2: G10 lo porta a 34); tipo «riga» con l'identità del campione d'ingresso (chiave del nodo, piano, x, y) e l'ordine canonico, e funzione delle righe del debayer (D6), creati da M3.d (decisione 3). Senza righe esposte G7 non può comporre `ρ = R·D`.

**Da M3.e**: formato `json` come ingresso di un job (unità E4j, voce in `input_formats()`, emendamento di BASE §2.5, decisioni 14 e 26), base del lettore di `astro.registration.v1` di M3.f (F6) e del lettore di `astro.wcs.v1` di G8 (decisione 46).

**Da M3.f** (bozza `m3f-plan`, §3 «Offerte a M3.g»; decisioni 4, 5): artefatto `astro.registration.v1` per frame: modello in {traslazione ⊂ similitudine ⊂ affine}, parametri in f64, direzione `x_frame = T(x_ref)` (`T_out_to_in` di §8.6), convenzione delle coordinate base 0 con il centro del pixel sulle coordinate intere, covarianza dei parametri `s²(AᵀWA)⁻¹`, nessun campo di stato (con esito negativo M3.f non pubblica nulla e l'assenza ferma i nodi dipendenti, decisione 26), geometrie dei due frame, identità delle immagini sorgente (G11 ne ricava il frame di riferimento per le card di campionamento e, con `wcs_reference_source = header`, per il WCS, decisioni 6 e 25); tipo della trasformazione riusabile nella fixture `FIX-SYN-WARP-01`; lettore dell'artefatto (unità F6, sopra E4j), che G11 riusa senza scriverne uno proprio (decisioni 14 e 26). Residui, match e supporto del fit stanno nel report della registrazione di M3.f, non nell'artefatto (piano M3.f, §3 «Offerte a M3.g»): G11 non li legge.

**Offerte a M3.h** (bozza `m3h-plan`, I5…I8): tutti i frame di una pila ricampionati sulla stessa griglia d'uscita, quella del riferimento, con larghezza, altezza e WCS identici (il WCS del riferimento, decisione 6), dichiarati nella ricetta del resampling, anche per il frame di riferimento (identità); immagine ricampionata con campioni, varianza `marginal`, maschera (pixel invalidi con campione e varianza NaN, mai zeri di riempimento: I6), coverage geometrica per frame, blocco fra canali per `rgb`, `measure` con `samples.interpolated`, grandezza conservata dichiarata; righe di `R` come funzione pura per il pullback di ADR-17.b §b.6 (`b_{i,x}`), con `|det J|` nel modo flusso (decisione 3); composizione e pullback generico (G7) e fornitore della covarianza per riferimento su catene di righe, con la stessa interfaccia che H7c implementa per la pila aggiungendo il termine dei master; funzione di risoluzione degli artefatti a monte (G11, proprietaria, decisione 52 a) che H9s usa ed estende alla pila senza una seconda implementazione; fase d'uscita `calibrated` se L15 sceglie A, la raccomandata (R1 di M3.h, convergente); provenance con `geometry_uncertainty = not_propagated`. Il resampling non si ferma per il WCS e non chiama G-WCS sui frame di una pila: H3g di M3.h chiede stato del WCS e WCS identici su tutti gli ingressi (anche tutti `absent` o tutti `invalid`), si ferma solo sulla difformità e porta lo stato comune sull'uscita (deciso dal coordinatore, punto 65 (c)); la grandezza conservata ha i nomi di L2 (`surface_brightness`, `integrated_flux`), gli stessi in H3g, I7 e IK7.

**Offerte a M3.p**: tipo WCS TAN, conversione base 0 ↔ base 1, controllo G-WCS strutturale (compreso il WCS fuori dalla geometria dell'immagine) più stato, artefatto WCS serializzato `astro.wcs.v1` di ADR-10 con il suo unico scrittore (G8), che M3.p chiama in PU8 (decisioni 6 e 46); costruzione di un WCS da `CRVAL`, `CRPIX`, CD con controllo strutturale, conversioni pixel ↔ cielo e proiezione TAN attorno a un punto tangente come funzioni pure (G8; PU4, PU7); la validazione su stelle escluse resta di C-18. Decisione 25: la ricetta del resampling dichiara la sorgente del WCS di riferimento (`header` o `artifact`, senza default); M3.p offre l'artefatto e M3.g (G11) lo legge col formato di ADR-10 (con la decisione 7 M3.p risolve sul light calibrato di riferimento e il WCS arriva allo stack con la regola 6).

**Offerte a M3.q**: controllo G-WCS con P-IMPORT sul WCS importato (validazione strutturale; F-POST-05.a.1 `requires_when G-WCS`); tipo WCS con conversioni pixel ↔ cielo (G8; Q3b, Q5); lettore di `astro.wcs.v1` (G8), lo stesso di G11, per QS1 (decisioni 25 e 46: il formato d'ingresso è `json` di E4j, `input_formats()` non cambia; richiesta R3 del rapporto di M3.q); fornitore della covarianza per riferimento su catene di righe (G7; Q6b); funzioni pure di resampling e righe (G4, G6, G7) per Q13, che deve fornire una trasformazione fra i modelli P0 (decisione 5): G4 non ricava una trasformazione da una coppia di WCS.

**Offerte a M3.s**: HDU `COVERAGE` scritto e letto; card WCS di un WCS valido e stato del WCS; keyword della grandezza conservata per `BUNIT` (C-10.b); fuzz delle card WCS e del lettore di `astro.wcs.v1` (T-M3G-WCS-04) per l'inventario dei parser.

**Offerte a M3.r** (sezione delle interfacce): report `astro.resample_report.v1` (nome proposto, G11) con coverage, stato e sorgente del WCS dell'uscita, scarto diagnostico del WCS.

**Offerte a M3.i, M3.k, M3.l, M3.m, M3.n** (richieste delle loro sezioni delle interfacce): composizione delle righe, pullback e funzione di ammissione di §b.8 (G7); fornitore della covarianza per riferimento su catene di righe con l'insieme `D` dichiarato (G7, T-M3G-PB-01), su cui H7c di M3.h costruisce il fornitore della pila e da cui M3.i (I4, I6b) e M3.j (J11) ricevono la covarianza quando l'ingresso discende da una pila (punto 65 (b)); funzione di risoluzione degli artefatti a monte richiesti dalle righe (G11, proprietaria, decisione 52 a; consumatrici H9s di M3.h, che la estende alla pila, N11 di M3.n, SH5b di M3.m), senza una seconda copia; lettura a blocchi di `COVERAGE` con `fits_block_source` (G10; M3.k IK11).

**Offerte a M3.j**: funzione di mappatura delle coordinate `T_out_to_in` per il trasferimento delle maschere dopo un riordino (P-REORDER), se C-11 la usa (non usata in P0: M3.j §3, L8, solo identità); la sezione «Maschere» di ADR-10 la scrive M3.j in J0 nel file che nasce in G0b (punto 29).

**Punti riconciliati con le bozze vicine.** `max_file_bytes`: la decisione 2 fissa 26 byte in M3.d (D5, emendamento in D0a) e 34 in M3.g (G0a, G10); la bozza di M3.d è allineata (§3, «Offerte a M3.e e seguenti»); l'emendamento della frase di riga 381 di ADR-03.b si fa in due passi, prima M3.d D0a, poi M3.g G0a. T-M3A-TYP-11 si esegue solo in M3.g (punto 30). Riepilogo completo della riconciliazione: `docs/decisions/M3g-lacune.md`, «Riconciliazione delle interfacce».

## 13. Chiusura

Stato del gate: aperto. Chiusura: dopo G12 e G13, il coordinatore esegue i due comandi di tracciabilità di §9 punto 7 (`--build-dir build/dev --ctest-junit tmp/dev-full-junit.xml` e `--build-dir build/release --ctest-junit tmp/release-junit.xml`, punto 32) sullo stesso commit del run completo. Alternative scartate: nessuna in questo piano (le alternative delle lacune sono in `docs/decisions/M3g-lacune.md`).

## 14. Prossimo comando

`python3 -S tools/trace.py ids --stage M3.g`; `git status --short --branch`; `codegraph sync`. Primo passo, anche prima del Gate M3.f: G0a (decisioni L1…L15 ed emendamenti), G0b (ADR-10 parte WCS) e G1 (C-06) in parallelo; poi la fixture G3a → G3b (agente Opus) e il protocollo G2. Primo test rosso dopo il Gate M3.f: T-M3A-TYP-07, un'immagine con coverage scritta in FITS e riletta bit-esatta (oggi `fits.coverage`).
