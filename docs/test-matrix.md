# Matrice dei test

Stato: **seed pianificato. Le righe `PIANIFICATO` non sono state eseguite; i test M2 eseguiti sono elencati nella sezione "M2: ID di lavoro dai contratti".** Una riga `PIANIFICATO` non è una prova e non chiude un gate. Solo un record in `docs/evidence/` con comando, hash, versioni, ambiente, esito e limiti può sostenere un esito.

## Regole

- **Tolleranze da derivare.** Nessun valore numerico è inventato in questa matrice. Ogni tolleranza si ricava dal contratto scientifico, dal ground truth o dal protocollo preregistrato prima dell'esecuzione, e si annota nel record.
- **Dataset.** Prima il sintetico autogenerato, mai foto private. Un dataset pubblico si usa solo dopo verifica di licenza, provenienza e hash. Gli ID qui sotto sono etichette di lavoro, non artefatti già disponibili.
- **Metodi.** Gli ID `T-*` e `F-*` sono quelli del piano 2.2.1. Nessun ID nuovo viene presentato come approvato.
- **Nessuna sostituzione.** T-FBK-01 non verifica solo il messaggio: inietta il guasto e accerta che il percorso alternativo non venga eseguito.
- **Costi.** Solo se esposti dal runtime.

## Seed

| Test | Requisito o gate | Dataset / fixture | Metodo | Metrica preregistrata | Tolleranza | Evidenza prevista | Stato |
|---|---|---|---|---|---|---|---|
| T-FBK-01 | NFR-FBK-01, NC-21; M2 core, M3, M4, M5 | `FIX-FAULT-01` guasti sintetici: backend assente, decoder che fallisce, GPU che si stacca | Iniezione del guasto; traccia delle chiamate ai backend; exit code; provenance dell'arresto | Zero invocazioni del percorso sostitutivo; nessun output pubblicato; errore non nullo | Binaria: sostituzione assente o presente | `docs/evidence/` | PARZIALE: parte M2 ESEGUITA (decoder che fallisce, budget insufficiente, store corrotto o guasto in commit: `CalibJob.T_FBK_01_*`, `docs/evidence/M2-e.md`); parte M3.a ESEGUITA (`DngRoute.T_U13_01_*`, `Pack.T_M3A_PACK_02_*`); parte M3.b verde (T-M3B-C02-15, T-M3B-FLAT-06, T-M3A-CAL-09 parte master: frame modificato, decoder, `support_incomplete`, nessun percorso alternativo); parte M3.c PIANIFICATA (riga «T-FBK-01 (parte M3.c)»); parte M3.d PIANIFICATA (riga «T-FBK-01 (parte M3.d)»); M4, M5 PIANIFICATO |
| M2 slice calibrazione | Gate M2; F-CAL-01/02 | `FIX-SYN-FITS-01` FITS sintetico con dark e flat; ground truth; PUB-LFC-01 reale | Calibrazione `L - D`, flat `Q`, maschere, varianza, report | Errore numerico, varianza propagata, doppia sottrazione assente | Derivate prima della misura (zero per i dyadic, `gamma_6 |C|`, `gamma_36 Var(C)`, Wilson-Hilferty; vedi `docs/evidence/M2-e.md`) | `docs/evidence/M2-e.md` | ESEGUITO, PASS (T-M2E-01…32; T-M2E-26 e il flat vignettato registrati come limite) |
| T-CAL-08 | M3.c; F-CAL-02.b, F-CAL-03.b, F-CAL-04, F-CAL-06.b | `FIX-SYN-CAL-08`: otto combinazioni di master, incluso dark-flat e casi mancanti | Matrice delle ricette, omissioni pianificate, prerequisito perso | Correzioni applicate, omissioni dichiarate, stop sul prerequisito mancante | Da derivare per combinazione | `docs/evidence/` | PIANIFICATO — non eseguito; il gate M3.c esegue e registra la parte M3.c (sintetica e dato reale ottenibile), la riga si chiude in M3.s come vuole il registro (L9 di `docs/decisions/M3c-lacune.md`) |
| T-REG-02 | M3.f; F-REG-02 | `FIX-SYN-WARP-01` trasformazioni note; `PUB-REG-01` pubblico licenziato | Registrazione, residui, ambiguità | Errore di trasformazione, residuo, casi ambigui non pubblicati | Da derivare dalla trasformazione nota | `docs/evidence/` | PIANIFICATO — non eseguito |
| T-POST-09 | M3.l; F-POST-09.a.1 | `FIX-SYN-NOISE-01` rumore noto, struttura debole, stelle | Denoise lineare e non lineare, rollback | Bias, NPS, danno su struttura debole e stelle | Da derivare dal modello di rumore | `docs/evidence/` | PIANIFICATO — non eseguito |
| T-POST-10 | M3.o; F-POST-10.a.1 | `FIX-SYN-PSF-01` PSF nota; `PUB-DEEP-01` pubblico licenziato | Deconvoluzione P0, baseline no-op, sensibilità a PSF, fondo, lambda, rumore | Recupero, residuo, ringing, stabilità | Da derivare; baseline no-op obbligatoria | `docs/evidence/` | PIANIFICATO — non eseguito |
| T-POST-12 | M3.n; F-POST-12.a.1, F-POST-12.b.1 | `FIX-SYN-STARS-01` campo sintetico con stelle e segnale diffuso | Riduzione e separazione con gate separati; reintegrazione | Accuratezza del modello, danno non stellare, identità `R_T + S_T = T(I_L)` | Da derivare; identità entro tolleranza dichiarata | `docs/evidence/` | PIANIFICATO — non eseguito |
| T-AST-ASSIST01 | M3.p; F-REG-04.a | `FIX-SYN-FIELD-01` campi noti; pack assente e pack corrotto | Solver assistito, hint, validazione, falsa soluzione | Tasso di soluzione, falsa soluzione rifiutata, stop senza pack | Da derivare dal dominio dichiarato | `docs/evidence/` | PIANIFICATO — non eseguito |
| T-ANA-01, T-ANA-04 | M3.r; F-ANA-01.a…F-ANA-05.a | `FIX-ANA-CORPUS` sintetico; `PUB-CORPUS-01` accettazione separato | Advisor headless, schede, confronto, astensione | Copertura utile, astensione non sistematica, budget dell'intero batch | Da derivare dal corpus; astensione sempre non ammessa | `docs/evidence/` | PIANIFICATO — non eseguito |
| T-VAL-INDEP | M3.r; §24 | `PUB-CORPUS-01` indipendente e separato dallo sviluppo | Validazione su corpus non usato per tarare | Prestazione sul corpus indipendente | Da derivare prima dell'uso | `docs/evidence/` | PIANIFICATO — non eseguito |
| Linux L1 | M1 prove preliminari, M5; NFR-LINUX-01/02 | Ubuntu LTS supportata x86_64, kernel di distribuzione; sessione Wayland e X11 nativo; CPU-only | Installazione offline, avvio, pan/zoom, HiDPI, GNOME e KDE, recovery dopo crash, color management | Esito per combinazione esplicita; errore ICC deve fermare, nessuna sostituzione sRGB | Nessuna soglia empirica ancora fissata | `docs/evidence/` | PIANIFICATO — non eseguito |
| Linux L2 | M1 prove preliminari, M5; NFR-LINUX-01/02 | Debian stabile supportata x86_64, glibc di riferimento registrata; X11 nativo; CPU-only | Installazione offline, avvio, dipendenze conservative, recovery | Esito per configurazione | Nessuna soglia empirica ancora fissata | `docs/evidence/` | PIANIFICATO — non eseguito |
| Linux L3 | M1 prove preliminari, M5; NFR-LINUX-01/02, NFR-GPU-01 | Fedora supportata x86_64, Mesa registrata; Wayland; GPU AMD o Intel facoltativa | Installazione offline, avvio, percorso GPU opzionale, HiDPI | Esito per configurazione; CPU resta completa senza GPU | Nessuna soglia empirica ancora fissata | `docs/evidence/` | PIANIFICATO — non eseguito |
| Color management | M1/M5; §16.5 | Display profilato e profilo ICC guasto | Caricamento ICC, errore, resa colore | Errore ICC produce stop; nessun fallback sRGB automatico | Binaria: fallback assente o presente | `docs/evidence/` | PIANIFICATO — non eseguito |

## Versioni e licenze

Le tre famiglie Linux sono candidate da §16.2, non versioni fissate né misure. Prima della prova si congelano release supportata, kernel, glibc, desktop, sessione nativa, renderer e driver; ogni combinazione ha un esito distinto. La macchina di sviluppo non dimostra il supporto delle altre configurazioni. Ogni dipendenza e ogni dataset pubblico entra nell'inventario con versione, hash e licenza prima dell'adozione; nessun `LICENSE` di prodotto è emesso. Il SBOM si costruisce sui componenti realmente usati, non su un elenco previsto.

## M2: ID di lavoro dai contratti

Definiti in `docs/contracts/`; stato per unità, non per singolo test. Un ID si dichiara eseguito solo nel record di evidenza dell'unità.

| ID | Contratto | Unità | Stato |
|---|---|---|---|
| T-M2A-01…13 | ADR-03 | M2.a | ESEGUITO, PASS (`docs/evidence/M2-a.md`) |
| T-M2B-01…08, 10, 13 | ADR-05 | M2.b | ESEGUITO (T-M2B-10: record e provenance del runner; persistenza atomica e rilettura dopo riapertura in `CalibJob.T_M2B_10_provenance_is_persisted_for_success_stop_and_cancel_and_survives_reopen`, solo per `run_job_files`) |
| T-M2B-09 | ADR-05 | M2.b, M2.d | ESEGUITO: errore dell'input e confine del job (M2.b); blocco dei soli dipendenti con `run_branches` (`Branches.T_M2B_09_*`, M2.d, `docs/evidence/M2-d.md`) |
| T-M2B-11 | ADR-05 | M2.b, M2.c | ESEGUITO, PASS: chiave e forma canonica invariate dopo una migrazione dello schema SQLite (`Store.T_M2B_11`, `docs/evidence/M2-c.md`) |
| T-M2B-12 | ADR-05 | M2.b, M2.d | ESEGUITO: exit 2/3 e job marcato (M2.b); prenotazioni rilasciate su successo, stop e cancel (`Scheduler.T_M2B_12_*`, M2.d, `docs/evidence/M2-d.md`); arresti prima del lavoro registrati e propagati, registrazione fallita con `registrazione_arresto`, avvio fallito senza job (`Job.T_M2B_12_*`, `Store.T_M2B_12_*`, R5.d, `docs/evidence/M2-R5d.md`) |
| `io input.short_read` (ADR-05) | ADR-05 | M2.a | ESEGUITO, PASS: `Fits.T_M2A_short_read_with_unchanged_size_stops_as_io` (punto `input.pread` del `fault_injector`, 0 byte con dimensione invariata; che il test fallisca senza il ramo è dedotto da lettura del codice, non provato da una mutazione eseguita) |
| T-M2C-01…25 | ADR-04 | M2.c | ESEGUITO, PASS (T-M2C-11 esteso all'intera calibrazione: `CalibJob.T_M2C_11_the_four_inputs_are_untouched_by_the_whole_calibration_workflow`: digest, permessi, inode e mtime dei quattro input) (`docs/evidence/M2-c.md`); durabilità contro perdita di corrente e processo malevolo stesso UID fuori dal modello; `readdir` coperto da `Export.T_M2A_readdir_failure_while_verifying_stops_as_io_and_names_errno` (punto `dir.readdir`; che il test fallisca senza il ramo è dedotto da lettura del codice, non provato da una mutazione eseguita) |
| T-M2D-01…15 | ADR-06 | M2.d | ESEGUITO, PASS (`docs/evidence/M2-d.md`; test `Budget.T_M2D_01…03`, `Pool*.T_M2D_04/12`, `Scheduler.T_M2D_05…08/10/11/14/15`, `Resume.T_M2D_09`, `Spill.T_M2D_10`; T-M2D-13 è `test_m1d_protocol`, label `slow`). Soglie F-RES-01 dal gate M2 con carichi reali (`docs/evidence/M2-gate.md`): frazione normale 0.375 CONFERMATA (perimetro: il PC di sviluppo); pressione 0.25 e PSI 10.0 confermate (S4 quinquies); page cache dello spill fuori dal budget; TSan non nei preset |
| T-M2E-01…32 | ADR-16, ADR-17, ADR-03 | M2.e | ESEGUITO, PASS (`docs/evidence/M2-e.md`; test `T_M2E_*` nelle suite `CalibM2E`, `CalibJob`, `CalibStats`, `CalibReal`; T-M2E-20 dentro `T_M2E_02`; 28-32 nati dalle review; T-M2E-13 su PUB-LFC-01 e T-M2E-21/26 sono `slow`). Limiti: checkpoint/resume non collegato, master non combinati dal prodotto, overscan non ritagliato, stima di N non valida su flat vignettato (rapporto 8,33, nessun gate) |
| T-FBK-01 (parte M2) | NFR-FBK-01, NC-21 | M2.e | ESEGUITO, PASS (`CalibJob.T_FBK_01_*`, `docs/evidence/M2-e.md`) |
| T-M2F-01 | ADR-13 | M2.f | ESEGUITO, PASS (`docs/evidence/M2-f.md`) |
| T-M2F-02 | ADR-13 | M2.e | ESEGUITO, PASS (`tools/check_m2f02_network.sh`, ctest `T-M2F-02.m2e_network`: canarino visto da strace, 0 righe di rete sul workflow; `docs/evidence/M2-e.md`) |
| T-M2R0-01 | NFR-LIC-01.c | R0 | ESEGUITO, PASS in dev e release: `T-M2R0-01.licenses` (`tools/check_licenses.py`) e `T-M2R0-01.licenses_negative` (riga mancante, hash alterato, licenza vuota rilevati); `docs/evidence/M2-R0.md` |
| T-M2R0-02 | NFR-SEC-02 | R0 | ESEGUITO, PASS in dev e release: `T-M2R0-02.noexec` (`tools/check_noexec.sh` su `libastrocore`) e `.noexec_negative` (dieci chiamate vietate rilevate su oggetti di prova); `M2-R0.md` |
| T-M2R0-03 | C-10.a campo 10 | R0.b | ESEGUITO, PASS in dev e release: `Export.T_M2R0_03_enospc_at_every_export_write_point_*` (ENOSPC a ognuno dei punti di scrittura dell'export: stop `io` con errno 28, nessun `COMMIT`, nessun temporaneo, store invariato, export successivo riuscito); `docs/evidence/M2-R0b.md`. Limite: iniezione, non filesystem pieno |
| T-M2R0-04 | ADR-02, D-04 | R0 | ESEGUITO, PASS in dev e release: `T-M2R0-04.headless` (`tools/check_core_headless.sh`: nessun simbolo, `NEEDED` né riferimento di build Qt in `libastrocore` e `test_build_info`) e `.headless_negative`; `M2-R0.md` |
| T-M2R1-01 | F-IO-05 | R1 | ESEGUITO: `Inventory.T_M2R1_01_*`, byte letti contati dall'osservatore di `pread` del test, EIO a ogni offset di pixel; `docs/evidence/M2-R1.md` |
| T-M2R1-02 | F-IO-05 | R1 | ESEGUITO: `Inventory.T_M2R1_02_*`, prenotazione uguale alla formula, minimo nel contesto dello stop |
| T-M2R1-03 | F-IO-05 | R1 | ESEGUITO: `Inventory.T_M2R1_03_*`, anteprima contro l'oracle in long double (tolleranza derivata, zero sul dyadic) |
| T-M2R1-04 | F-IO-05, NFR-DATA-01.a | R1 | ESEGUITO: `Thumbnail.T_M2R1_04_T_M2R1_11_*`, voce alterata: `cache.corrupt`, file invariato, nessun `cache.rebuild` |
| T-M2R1-05 | F-IO-10 | R1 | ESEGUITO: `Phase.T_M2R1_05_*`, `PhaseCalib.T_M2R1_05_*`, `Import.T_M2R1_05_*` (matrice 3x3, dichiarazioni, calibrazione, import) |
| T-M2R1-06 | F-IO-10 | R1 | ESEGUITO: `Import.T_M2R1_06_*`, calibrato e prestacked senza RAW inventariati, anteprima, export, limite C-14 |
| T-M2R1-07 | F-IO-01 | R1 | ESEGUITO: `Import.T_M2R1_07_*`, `PhaseCalib.T_M2R1_07_*`, keyword nei report e nella provenance |
| T-M2R1-08 | NFR-REP-01.a | R1 | ESEGUITO: `Import.T_M2R1_08_*`, report riletto dopo la riapertura |
| T-M2R1-09 | F-IO-01 | R1 | ESEGUITO: ctest `T-M2R1-09.public_samples` (slow), PUB-LFC-01 e PUB-CFA-01 |
| T-M2R1-10 | F-IO-05, NFR-SEC-01 | R1 | ESEGUITO: `InventoryFuzz.T_M2R1_10_*` (limiti, tile compressi, fuzz di 800 file, lettura oltre la fine) |
| T-M2R1-11 | F-IO-05, NFR-DATA-01.a | R1 | ESEGUITO: `Thumbnail.T_M2R1_04_T_M2R1_11_*`, job `cache.rebuild` |
| T-M2R1-12 | F-IO-05, NFR-DATA-01.a | R1 | ESEGUITO: `Thumbnail.T_M2R1_12_*`, `computed`/`cache_hit`, quota, symlink, hardlink, cleanup confinato |
| T-M2R2-01 | F-CAL-01.a, C-02.a | R2 | ESEGUITO: `Master.T_M2R2_01_*`, dyadic con scarto 0 su media e piano (n = 2 e 4, f32 e f64), unione dei bit, saturazione, underflow e overflow `result_nonfinite`; `docs/evidence/M2-R2.md` |
| T-M2R2-02 | F-CAL-01.a, C-02.a | R2 | ESEGUITO: `Master.T_M2R2_02_*`, non dyadic con forte cancellazione, n = 5 e 6, entro i bound di C-02.a §6.3 |
| T-M2R2-03 | F-CAL-01.a, C-02.a | R2 | ESEGUITO: `Master.T_M2R2_03_*`, outlier non scartati, zero frame scartati nel report |
| T-M2R2-04 | F-CAL-01.a, C-02.a, ADR-17.a | R2 | ESEGUITO: ctest `T-M2R2-04.monte_carlo` (slow), chi-quadro esatto e Chebyshev con Bonferroni su 68 statistiche |
| T-M2R2-05 | F-CAL-01.a, C-02.a | R2 | ESEGUITO: `Master.T_M2R2_05_*`, `MasterJob.T_M2R2_05_*`, ogni campo di compatibilità, parametri, domini, stop senza master |
| T-M2R2-06 | F-CAL-01.a, C-02.a, NFR-REP-01.a | R2 | ESEGUITO: `Master.T_M2R2_06_*`, `MasterJob.T_M2R2_06_*`, nodo canonico, riapertura e ricostruzione con stessi digest |
| T-M2R2-07 | F-CAL-01.a, C-02.a | R2 | ESEGUITO: `MasterJob.T_M2R2_07_*`, pila oltre il budget a blocchi bit-identica, ordine canonico, minimo dichiarato, file cambiato |
| T-M2R2-08 | F-CAL-01.a, C-02.a, NFR-REP-01.a | R2 | ESEGUITO: `MasterJob.T_M2R2_08_*`, report, testo, metadati, statistiche per canale, provenance |
| T-M2R2-09 | F-CAL-01.a, C-02.a, F-CAL-02.a, F-CAL-03.a, F-CAL-06.a | R2 | ESEGUITO: ctest `T-M2R2-09.real_palomar_product_masters` (slow), master da PUB-LFC-01 e T-M2E-13 su quei master |
| T-M2R2R-01 | F-RES-03 | R2.r | ESEGUITO (dev e release): `Resources.T_M2R2R_01_*`, modello del master sui casi p-z di ADR-06 (estensione R2.r), piano non rappresentabile, ingressi non usati rifiutati, `compute_plan_bounds` coerente; `docs/evidence/M2-R2r.md` |
| T-M2R2R-02 | F-CAL-01.a, F-RES-03, C-02.a | R2.r | ESEGUITO (dev e release): `MasterJob.T_M2R2R_02_*`, worker e tile automatici dal pianificatore (budget ampio, budget pari al minimo con tile 1, `cpu_set` di una CPU con l'affinità letta in ogni task), master bit-identico al calcolo in memoria |
| T-M2R2R-03 | F-CAL-01.a, F-RES-03, C-02.a | R2.r | ESEGUITO (dev e release): `MasterJob.T_M2R2R_03_*`, coda dei task configurata (7) e margine nel `job_plan` e nella provenance |
| T-M2R2R-04 | F-CAL-01.a, F-RES-03, C-02.a | R2.r | ESEGUITO (dev e release): `MasterJob.T_M2R2R_04_*`, minimo − 1, worker espliciti oltre il budget, tile esplicito: stop prima di ogni prenotazione, nessun master |
| T-M2R2R-05 | F-CAL-01.a, C-02.a | R2.r | ESEGUITO (dev e release): `MasterJob.T_M2R2R_05_*`, configurazione con le origini e piano scelto nella provenance con lo snapshot; senza snapshot nessun `budget` |
| T-M2R5-01 | NFR-SIMD-01, ADR-07.a, NFR-CPU-01.a | R5 | ESEGUITO (dev e release): suite `CalibM2E`, `CalibJob`, `Master`, `MasterJob`, `MasterPipeline` scoperte con `scalar` e rieseguite con `ASTRO_TEST_SIMD=avx2` (ctest `T-M2R5-01.avx2.{test_calibration,test_calibration_job,test_master,test_calibration_r32}`), con dentro T-M2E-01, 02, 20, T-M2R2-01, 02 e la residenza a blocchi; `docs/evidence/M2-R5.md` |
| T-M2R5-02 | NFR-SIMD-01, ADR-07.a | R5 | ESEGUITO (dev e release): `Simd.T_M2R5_02_*`, 0 ulp su valori, varianza e bit di calibrazione (228 configurazioni) e master (320), `pixel_sum` coi due schemi dichiarati entro il bound congiunto in aritmetica esatta |
| T-M2R5-03 | NFR-SIMD-01, ADR-07.a | R5 | ESEGUITO (dev e release): `Simd.T_M2R5_03_*`, tabella del dispatch, capacità iniettate, `simd` assente, `avx2` senza AVX2 (`cpu.avx2_unavailable`, zero chiamate), `auto` senza AVX2 su `cpu_scalar`, `auto` risolto diversamente (`*.node_mismatch`) |
| T-M2R5-04 | NFR-SIMD-01, ADR-07.a | R5 | ESEGUITO (dev e release): `Simd.T_M2R5_04_*`, percorso in backend, chiave, parametri e `details.cpu` dei job di calibrazione e master; resume con percorso diverso `resume.recipe` senza esecuzioni |
| T-M2R5-05 | NFR-SIMD-01, ADR-07.a | R5 | ESEGUITO (dev e release): ctest `T-M2R5-05.kernel_instructions` (`tools/check_simd_binary.sh objects`) e self-test negativo |
| T-M2R5-06 | NFR-SIMD-01, ADR-07.a | R5 | ESEGUITO (dev e release): `Simd.T_M2R5_06_*`, ingressi f32 subnormali validi, quozienti e medie subnormali `result_nonfinite`, somma con segno nulla valida, conversioni attorno a `2^-150`, divisione dopo le riduzioni entro il bound |
| T-M2R5-07 | NFR-SIMD-01, ADR-07.a; NFR-FBK-01.a, G-STOP (R5.c, R5.d) | R5, R5.c, R5.d | ESEGUITO (dev e release): `Simd.T_M2R5_07_*` (FZ, DAZ, RC prima del preflight, nei job e nei worker via `fault_injector`; maschere di eccezione spente prima del preflight e all'avvio del task; contesto `mxcsr`; errno iniettato) e ctest `T-M2R5-07.no_crtfastmath` con self-test negativo. R5.c: con DM spenta `run_job`, `run_job_files`, `run_branches` e i job di calibrazione, master e import si fermano prima di leggere il nodo; ogni task nei worker si ferma prima di leggere il blocco (residenza a blocchi, master); processo figlio con gestore di SIGFPE; `docs/evidence/M2-R5c.md`. R5.d: l'arresto al confine è registrato (job `failed` numeric `cpu.fp_mode` con la chiave del nodo, sullo store durevole la sola provenance dell'arresto senza nodo), anche con FZ e con tutte le eccezioni smascherate, senza segnale; `docs/evidence/M2-R5d.md` |

## M3.entry: ID di lavoro di ADR-08.b

Definiti in `docs/contracts/ADR-08-decoder-pack.md` §6, con tolleranze e criteri fissati prima di ogni misura. Nessuno è eseguito: le righe sono piani, non prove.

| ID | Requisito o gate | Contratto | Unità | Stato |
|---|---|---|---|---|
| T-M3A-RAW-01 | F-IO-02; ADR-08.b §2.3 (H2) | ADR-08.b | M3.a | verde (U2) |
| T-M3A-RAW-02 | F-IO-02, F-IO-04; ADR-08.b §2.2, §2.4 (H1, H3) | ADR-08.b | M3.a | verde (U2) |
| T-M3A-RAW-03 | F-IO-02; ADR-08.b §2.3 (stop) | ADR-08.b | M3.a | verde (U2) |
| T-M3A-RAW-04 | F-IO-04; ADR-08.b §2.4 (H4) | ADR-08.b | M3.a | verde (U2) |
| T-M3A-RAW-05 | NFR-SEC-01, NC-21; ADR-08.b §2.1, §2.5 | ADR-08.b | M3.a | verde (U3) |
| T-M3A-RAW-06 | ADR-06; ADR-08.b §2.8 | ADR-08.b | M3.a | verde (U3) |
| T-M3A-RAW-07 | ADR-13, NFR-SEC-04; ADR-08.b §2.1, §5 | ADR-08.b | M3.a | verde (U4) |
| T-M3A-RAW-08 | ADR-06; ADR-08.b §2.7 (H6, creazioni di thread con `pthread_create` interposto) | ADR-08.b | M3.a | verde (U3) |
| T-M3A-RAW-09 | F-IO-02 (più marche); ADR-08.b §2.3, §2.6 | ADR-08.b | M3.a | verde (U4) |
| T-M3A-RAW-10 | NFR-SEC-04; ADR-08.b §2.5 (H5) | ADR-08.b | M3.a | verde (U3) |
| T-M3A-RAW-11 | F-IO-04, §9.6; ADR-08.b §2.9 | ADR-08.b | M3.a | verde (U4) |
| T-M3A-RAW-12 | ADR-05 (chiave del nodo, determinismo); ADR-08.b §2.9 | ADR-08.b | M3.a | verde (U4) |
| T-M3A-PACK-01 | G-PACK, P-PACK-MISSING, G-STOP; ADR-08.b §3 | ADR-08.b | M3.a (pack sintetico) | verde (U10) |
| T-M3A-PACK-02 | G-PACK, P-PACK-MISSING, G-STOP; ADR-08.b §3 | ADR-08.b | M3.a (pack sintetico) | verde (U10) |
| T-M3A-PACK-03 | G-PACK, P-PACK-MISSING, G-STOP; ADR-08.b §3 | ADR-08.b | M3.a (pack sintetico) | verde (U10) |
| T-M3A-PACK-04 | G-PACK, P-PACK-MISSING, G-STOP; ADR-08.b §3 | ADR-08.b | M3.a (pack sintetico) | verde (U10) |
| T-M3A-PACK-05 | G-PACK, P-PACK-MISSING, G-STOP; ADR-08.b §3 | ADR-08.b | M3.a (pack sintetico) | verde (U10) |
| T-M3A-PACK-06 | G-PACK, P-PACK-MISSING, G-STOP; ADR-08.b §3 | ADR-08.b | M3.a (pack sintetico) | verde (U11) |
| T-M3A-PACK-07 | G-PACK, P-PACK-MISSING, G-STOP; ADR-08.b §3 | ADR-08.b | M3.a (pack sintetico) | verde (U10) |
| T-M3A-PACK-08 | G-PACK, P-PACK-MISSING, G-STOP; ADR-08.b §3 | ADR-08.b | M3.a (pack sintetico) | verde (U11) |
| T-M3A-PACK-09 | G-PACK, P-PACK-MISSING, G-STOP; ADR-08.b §3 | ADR-08.b | M3.a (pack sintetico) | verde (U10, U11) |
| T-U12-01 | U12 obbligo 1 | U12-third-party | M3.a (U12) | verde (U12) |
| T-U12-02 | U12 obbligo 2 | U12-third-party | M3.a (U12) | verde (U12) |
| T-U12-03 | U12 obbligo 3 | U12-third-party | M3.a (U12) | verde (U12) |
| T-U12-04 | U12 obbligo 4 | U12-third-party | M3.a (U12) | verde (U12) |
| T-U12-05 | U12 obbligo 5 | U12-third-party | M3.a (U12) | verde (U12) |
| T-U12-06 | U12 obbligo 6 | U12-third-party | M3.a (U12) | verde (U12) |
| T-U12-07 | U12 obbligo 7 | U12-third-party | M3.a (U12) | verde (U12) |
| T-U12-08 | U12 obbligo 8 | U12-third-party | M3.a (U12) | verde (U12) |
| T-U12-09 | U12 obbligo 9 | U12-third-party | M3.a (U12) | verde (U12) |
| T-U12-10 | U12 obbligo 10 | U12-third-party | M3.a (U12) | verde (U12) |
| T-U12-11 | U12 obbligo 11 | U12-third-party | M3.a (U12) | verde (U12) |
| T-U12-12 | U12 obbligo 12 | U12-third-party | M3.a (U12) | verde (U12) |
| T-U13-01 | U13 §3 | U13-dng-decoder | M3.a (U13a) | verde (U13a) |
| T-U13-02 | U13 §3 | U13-dng-decoder | M3.a (U13a) | verde (U13a) |
| T-U13-03 | U13 §4, §5 | U13-dng-decoder | M3.a (U13b) | verde (U13b) |
| T-U13-04 | U13 §5 | U13-dng-decoder | M3.a (U13b) | verde (U13b) |
| T-U13-05 | U13 §4 | U13-dng-decoder | M3.a (U13b) | verde (U13b) |
| T-U13-06 | U13 §4, §6 | U13-dng-decoder | M3.a (U13a) | verde (U13a) |
| T-U13-07 | U13 §4 | U13-dng-decoder | M3.a (U13b) | verde (U13b) |
| T-U13-08 | U13 §7 | U13-dng-decoder | M3.a (U13b) | verde (U13b) |
| T-U13-09 | U13 §7 | U13-dng-decoder | M3.a (U13b) | verde (U13b) |
| T-U13-10 | U13 §7 | U13-dng-decoder | M3.a (U13b) | verde (U13b) |
| T-U13-11 | U13 §3-§6 | U13-dng-decoder | M3.a (U13b) | verde (U13b) |
| T-U13-12 | U13 §8 | U13-dng-decoder | M3.a (U13b; con T-M3A-RAW-11 e 12) | verde (U13b) |
| T-U13-24 | U13 §10 | U13-dng-decoder | M3.a (U13b; documentazione in M5) | verde (U13b) |
| T-M3A-LIC-01 | NFR-LIC-01.d; ADR-08.b §4 | ADR-08.b | M3.a | verde (U10) |

## M3.entry: ID di lavoro di ADR-03.b

Definiti in `docs/contracts/ADR-03-pixel-maschere.md` §b.10 (01–12) e §b.17 (13–18), con criteri fissati prima di ogni misura. Nessuno è eseguito: le righe sono piani, non prove.

| ID | Requisito o gate | Contratto | Unità | Stato |
|---|---|---|---|---|
| T-M3A-TYP-01 | F-IO-02; ADR-03.b §b.1 (origine `decoder`) | ADR-03.b | M3.a | verde (U1) |
| T-M3A-TYP-02 | F-IO-02, §9.6; ADR-03.b §b.2 (`decoder_state`) | ADR-03.b | M3.a | verde (U1) |
| T-M3A-TYP-03 | F-IO-02; ADR-03.b §b.1 (`capture_time_libraw`) | ADR-03.b | M3.a | verde (U1) |
| T-M3A-TYP-04 | F-CAL-08, C-03; ADR-03.b §b.3 (`demosaic`, `sample_kind`) | ADR-03.b | M3.d | PIANIFICATO — non eseguito |
| T-M3A-TYP-05 | F-CAL-08; ADR-03.b §b.3 (keyword `ASTRD*`) | ADR-03.b | M3.d | PIANIFICATO — non eseguito |
| T-M3A-TYP-06 (parte M3.c) | ADR-17; ADR-03.b §b.4 (`variance_scope`), ADR-17.b §b.8: calibrazione `.a` e master (C4v), calibrazione `.b` (C5) | ADR-03.b | M3.c (C4v, C5; decisione 1 del coordinatore, 11/11/2026) | PIANIFICATO — non eseguito |
| T-M3A-TYP-06 (parte M3.d) | ADR-17; ADR-03.b §b.4 (`variance_scope` del debayer) | ADR-03.b | M3.d | PIANIFICATO — non eseguito |
| T-M3A-TYP-07 | F-REG-03, §8.6.2; ADR-03.b §b.5 (coverage) | ADR-03.b | M3.g | PIANIFICATO — non eseguito |
| T-M3A-TYP-08 | ADR-03.b §b.6 (bit `support_incomplete`) | ADR-03.b | M3.b | verde (B6; anticipato da M3.d): `Image.T_M3A_TYP_08_*` (`test_image.cpp`), `Fits.T_M3A_TYP_08_*` (`test_fits.cpp`), `CalibJob.T_M3A_TYP_08_*` (`test_calibration_job.cpp`) |
| T-M3A-TYP-09 | C-11, F-POST-08.a.1; ADR-03.b §b.7 (tipi distinti) | ADR-03.b | M3.j | PIANIFICATO — non eseguito |
| T-M3A-TYP-10 | C-11, §7.14; ADR-03.b §b.7 (`mask_info`) | ADR-03.b | M3.j | PIANIFICATO — non eseguito |
| T-M3A-TYP-11 | NFR-SEC-01; ADR-03.b §b.8 (limiti con `COVERAGE`) | ADR-03.b | M3.g | PIANIFICATO — non eseguito |
| T-M3A-TYP-12 | ADR-03.b §b.8 (`equivalent_content` sui campi nuovi; coppia «solo provenienza» di §b.15) | ADR-03.b | M3.a | verde (U1) |
| T-M3A-TYP-13 | §8.6.2, C-10.b; ADR-03.b §b.12 (`alpha_plane`, tipi distinti) | ADR-03.b | M3.s | PIANIFICATO — non eseguito |
| T-M3A-TYP-14 | NFR-EXP-01.b, C-10.b; ADR-03.b §b.12 (`derive_alpha`) | ADR-03.b | M3.s | PIANIFICATO — non eseguito |
| T-M3A-TYP-15 | §9.8; ADR-03.b §b.13 (`measure`, keyword `ASTRMCAP`/`ASTRMLnn`) | ADR-03.b | M3.a | verde (U1b; parte M3.d di TYP-16 aperta, ripartita fra M3.c e M3.d nella riga T-M3A-TYP-16) |
| T-M3A-TYP-16 | §7.3, §9.8; ADR-03.b §b.13 (limitazioni, unione, idoneità per misura) | ADR-03.b | M3.a | verde (U1b; parte M3.d di TYP-16 aperta: i casi che chiedono solo `variance_scope`, `plans/M3a.md` «Parti di T-M3A-TYP-16 passate a M3.d», passano a M3.c, unità C4v; restano a M3.d quelli con `demosaic`, OB-20 casi 3-6; decisioni 1 e 17 del coordinatore, 11/11/2026) |
| T-M3A-TYP-17 | §9.8, F-CAL-02.b, F-CAL-03.b; ADR-03.b §b.13 (codici della calibrazione `.b`) | ADR-03.b, ADR-16.b | M3.c | PIANIFICATO — non eseguito |
| T-M3A-TYP-18 | G-CAL; ADR-03.b §b.14 (tabella delle operazioni, ADR-16.b §b.2) | ADR-03.b, ADR-16.b | M3.a | verde (U6) |

## M3.entry: ID di lavoro di ADR-16.b e D-16

Definiti in `docs/contracts/ADR-16-stati-master.md` §b.13, con tolleranze e criteri fissati prima di ogni misura. Nessuno è eseguito: le righe sono piani, non prove.

| ID | Requisito o gate | Contratto | Unità | Stato |
|---|---|---|---|---|
| T-M3A-CAL-01 | G-CAL, P-DFB000…111, P-DF-*, P-FLAT-*; ADR-16.b §b.1–b.6 | ADR-16.b, D-16 | M3.a | verde (U7) |
| T-M3A-CAL-02 | D-16; ADR-16.b §b.5 (controllo termico), §b.6 | ADR-16.b, D-16 | M3.a | verde (U7) |
| T-M3A-CAL-03 | F-CAL-02.b, F-CAL-03.b; ADR-16.b §b.5 (doppia sottrazione), §b.12; criterio precisato da C0c (decisione del coordinatore dell'11 novembre 2026, unità C2a): con `flat.bias` sulla variante dyadic, esatto solo sui pixel con `d = 0`, `q > 0` e con la regione standard (`flat_bias_exact`, C-01.b §9, premessa «`flat.bias` sulla variante dyadic: insieme esatto»; bound di §b.12 sugli altri) | ADR-16.b | M3.c | PIANIFICATO — non eseguito |
| T-M3A-CAL-04 | F-CAL-02.b, D-16; ADR-16.b §b.10 | ADR-16.b, D-16 | M3.c | PIANIFICATO — non eseguito |
| T-M3A-CAL-05 | G-STOP, P-LOST, NC-21; ADR-16.b §b.8 (rieseguito con le righe della mappa di §b.8 in T-M3C-BPM-06, C-01.b-bpm §bpm.12) | ADR-16.b | M3.c | PIANIFICATO — non eseguito |
| T-M3A-CAL-06 | G-STOP, P-FLAT-UNKNOWN, G-OFFSET, P-OFFSET; ADR-16.b §b.9 | ADR-16.b | M3.c | verde (U7) |
| T-M3A-CAL-07 | G-CAL, F-IO-04; ADR-16.b §b.7 (master da RAW) | ADR-16.b | M3.b | verde (B15a): `MasterB15a.T_M3A_CAL_07_*` (`test_master_b15a.cpp`: stato del decoder nel nodo e nei frame del master da RAW) |
| T-M3A-CAL-08 | G-CAL, G-OFFSET; ADR-16.b §b.7 (compatibilità del decoder) | ADR-16.b | M3.a | verde (U6) |
| T-M3A-CAL-09 | P-LOST; ADR-16.b §b.7, §b.8 | ADR-16.b | M3.a (light), M3.b (master), M3.c (preflight all'esecuzione nel job `.b`, C8) | verde, parte M3.a (U8b) e parte master (B16, job RAW); parte M3.c PIANIFICATA — non eseguita |
| T-M3A-CAL-10 | G-STOP, resume; ADR-16.b §b.8 | ADR-16.b | M3.c | PIANIFICATO — non eseguito |

## M3.entry: ID di lavoro di C-01.b

Definiti in `docs/contracts/C-01-calibrazione-light.md` §9, con soglie e criteri fissati prima di ogni misura. Nessuno è eseguito: le righe sono piani, non prove.

| ID | Requisito o gate | Contratto | Unità | Stato |
|---|---|---|---|---|
| T-M3A-C01-01 | G-OFFSET, F-IO-04; C-01.b §1 (stato dell'offset del light) | C-01.b | M3.a | verde (U5) |
| T-M3A-C01-02 | G-OFFSET, P-OFFSET; C-01.b §1, ADR-16.b §b.5 | C-01.b | M3.a | verde (U7) |
| T-M3A-C01-03 | G-OFFSET, F-IO-04; C-01.b §10 (voce `light_offset`) | C-01.b | M3.a | verde (U5) |
| T-M3A-C01-04 | G-OFFSET, F-CAL-02.b, T-CAL-08; C-01.b §1, §9 (bias residuo, nero non sottratto); criterio precisato da C0c (decisione del coordinatore dell'11 novembre 2026, unità C2a): con `flat.bias` sulla variante dyadic, esatto solo sui pixel con `d = 0`, `q > 0` e con la regione standard (`flat_bias_exact`, C-01.b §9, premessa «`flat.bias` sulla variante dyadic: insieme esatto»; bound di ADR-16.b §b.12 sugli altri) | C-01.b | M3.c | PIANIFICATO — non eseguito |
| T-M3A-C01-05 | G-OFFSET, P-OFFSET; C-01.b §6 (residuo del percorso parziale); criterio precisato da C0c (decisione del coordinatore dell'11 novembre 2026, unità C2a): con `flat.bias` sulla variante dyadic, esatto solo sui pixel con `d = 0`, `q > 0` e con la regione standard (`flat_bias_exact`, C-01.b §9, premessa «`flat.bias` sulla variante dyadic: insieme esatto»; per le celle con `flat.bias` il test maschera i pixel fuori dall'insieme esatto prima di confrontare gli estremi, nella parte su light decodificato in memoria; attraverso il job vale il bound di §6) | C-01.b | M3.c | PIANIFICATO — non eseguito |
| T-M3A-C01-06 | G-CAL; C-01.b §2 (dominio del light), ADR-16.b §b.2 | C-01.b | M3.a | verde (U6) |
| T-M3A-C01-07 | F-CAL-06.b, §9.8; C-01.b §7 (coverage) | C-01.b | M3.a (analisi), M3.c (esecuzione) | verde, parte di analisi (U6); esecuzione M3.c pianificata |
| T-M3A-C01-08 | F-CAL-06.b; C-01.b §6 (varianza delle catene); criterio precisato da C0c (decisione del coordinatore dell'11 novembre 2026, unità C2a): con `flat.bias` sulla variante dyadic, esatto solo sui pixel con `d = 0`, `q > 0` e con la regione standard (`flat_bias_exact`, C-01.b §9, premessa «`flat.bias` sulla variante dyadic: insieme esatto»; regola I sugli altri) | C-01.b | M3.c | PIANIFICATO — non eseguito |
| T-M3A-C01-09 | F-CAL-02.b, F-CAL-03.b; C-01.b §7, §9 (perdita di segnale); F-CAL-04, C-01.b-bpm §bpm.12 (esteso alla marcatura: i pixel della mappa entrano nell'insieme dei pixel invalidi e nei conteggi per bit dell'oracle; ADR-03.b §b.19); metadati dell'uscita con `row_order` copiato dal light, presente e assente (C-01.b §7, decisione 30 del coordinatore, C5; emendamento di C0c) | C-01.b | M3.c (estensione della mappa in C11b) | PIANIFICATO — non eseguito |
| T-M3A-C01-10 | F-CAL-02.b, T-CAL-08; C-01.b §9 (otto combinazioni, flat residuo) | C-01.b | M3.c | PIANIFICATO — non eseguito |
| T-M3A-C01-11 | F-CAL-02.b; C-01.b §8 (determinismo) | C-01.b | M3.c | PIANIFICATO — non eseguito |

## M3.entry: ID di lavoro di D-08 e NFR-TEST-02

Definiti in `docs/decisions/D-08-dataset.md` §6, con criteri fissati prima di ogni esecuzione. Nessuno è eseguito: le righe sono piani, non prove.

| ID | Requisito o gate | Contratto | Unità | Stato |
|---|---|---|---|---|
| T-M3A-DAT-01 | D-08, NFR-TEST-02, NFR-LIC-01.d; D-08 §3, §4 regole 1-2 (record dei dataset) | D-08 | M3.a | PIANIFICATO — non eseguito |
| T-M3A-DAT-02 | NFR-TEST-02; D-08 §4 regola 3 (una sola casa dell'hash) | D-08 | M3.a | PIANIFICATO — non eseguito |
| T-M3A-DAT-03 | NFR-TEST-02, NC-21, NC-16; D-08 §4 regole 4-7 (verifica prima dell'uso, dato assente, sola lettura, solo file registrati) | D-08 | M3.a | PIANIFICATO — non eseguito |
| T-M3A-DAT-04 | NFR-TEST-02, NC-21; D-08 §4 regola 5 (nessuno skip, guardia «0 tests») | D-08 | M3.a | PIANIFICATO — non eseguito |
| T-M3A-DAT-05 | NFR-TEST-02, F-ANA-05.a; D-08 §4 regola 9 (corpus separato) | D-08 | M3.r | PIANIFICATO — non eseguito |
| T-M3A-DAT-06 | NFR-TEST-02; D-08 §5 (copertura delle fixture sintetiche) | D-08 | Gate M3 (M3.s) | PIANIFICATO — non eseguito |

## M3.entry: ID di lavoro di ADR-17.b e D-17.b

Definiti in `docs/contracts/ADR-17-varianza.md` §b.12, con tolleranze, soglie Monte Carlo (protocollo MC-lin) e potenza fissate prima di ogni misura. Nessuno è eseguito: le righe sono piani, non prove.

| ID | Requisito o gate | Contratto | Unità | Stato |
|---|---|---|---|---|
| T-M3C-VAR-01 | F-CAL-06.b; ADR-17.b §b.2, §b.10 (regola I); criterio precisato da C0c (decisione del coordinatore dell'11 novembre 2026, unità C2a): con `flat.bias` sulla variante dyadic, esatto solo sui pixel con `d = 0`, `q > 0` e con la regione standard (`flat_bias_exact`, C-01.b §9, premessa «`flat.bias` sulla variante dyadic: insieme esatto»; regola I sugli altri) | ADR-17.b | M3.c | PIANIFICATO — non eseguito |
| T-M3C-VAR-02 | F-CAL-06.b; ADR-17.b §b.2 (bias in due catene), §b.12 (MC-lin) | ADR-17.b | M3.c | PIANIFICATO — non eseguito |
| T-M3C-VAR-03 | F-CAL-06.b; ADR-17.b §b.3 (master comuni fra light) | ADR-17.b | M3.c | PIANIFICATO — non eseguito |
| T-M3C-VAR-04 | F-CAL-06.b, G-CAL, D-16; ADR-17.b §b.3, §b.9, §b.11; ADR-16.b §b.6 (default con `shared_input` per ricetta, criterio emendato da L13 di M3.c); ADR-17.b §b.3, valutatore: risultato non finito, underflow e pixel invalido (emendamento di C0c, unità C9) | ADR-17.b, ADR-16.b | M3.c | PIANIFICATO — non eseguito |
| T-M3C-VAR-05 | F-CAL-08; ADR-17.b §b.4 (blocco fra canali); parte del debayer: criterio e casi di rappresentabilità del blocco in `docs/contracts/C-03-debayer.md` §12 | ADR-17.b, D-17.b | M3.d | PIANIFICATO — non eseguito |
| T-M3C-VAR-06 | F-REG-03; ADR-17.b §b.1, §b.4, §b.5 (pullback) | ADR-17.b, D-17.b | M3.g | PIANIFICATO — non eseguito |
| T-M3C-VAR-07 | F-REG-03; ADR-17.b §b.5 (`R C Rᵀ`) | ADR-17.b | M3.g | PIANIFICATO — non eseguito |
| T-M3C-VAR-08 | F-STK-01, F-CAL-06.b; ADR-17.b §b.6 | ADR-17.b, D-17.b | M3.h | PIANIFICATO — non eseguito |
| T-M3C-VAR-09 | F-POST-06.a.1, G-NOISE-NL; ADR-17.b §b.7 | ADR-17.b | M3.k | PIANIFICATO — non eseguito |
| T-M3C-VAR-10 | F-REG-03; ADR-17.b §b.5 (geometria non propagata) | ADR-17.b, D-17.b | M3.g | PIANIFICATO — non eseguito |
| T-M3C-VAR-11 | NC-21; ADR-17.b §b.8 (ammissione degli ingressi `marginal`) | ADR-17.b, D-17.b | M3.g, M3.h, M3.k | PIANIFICATO — non eseguito |

## M3.entry: ID di lavoro di C-02.b

Definiti in `docs/contracts/C-02-master.md` §b.12, con tolleranze, livelli statistici e criteri fissati prima di ogni misura. T-M3B-C02-06 e 07 sono caratterizzazioni senza soglia, a sostegno dei limiti dichiarati. Stato per riga: «verde» = test presenti nel codice e passati nelle verifiche d'unità dei record `docs/evidence/M3b-B*.md`; il run completo unico del gate (`docs/evidence/M3-b.md`) è l'unico PASS di gate.

| ID | Requisito o gate | Contratto | Unità | Stato |
|---|---|---|---|---|
| T-M3B-C02-01 | F-CAL-01.b; C-02.b §b.1, §b.6, regola I di ADR-17.b §b.10 (valori dei metodi) | C-02.b | M3.b | verde (B5, B6): `MasterB5.T_M3B_C02_01_*` (`test_master_b5.cpp`: casi dyadic, pareggi `−0`/`+0`), `MasterB6.T_M3B_C02_01_*` (`test_master_b6.cpp`, parte sigma) |
| T-M3B-C02-02 | F-CAL-01.b; C-02.b §b.1 (`sigma_clip`, appartenenza all'insieme rifiutato, Samuelson) | C-02.b | M3.b | verde (B6): `MasterB6.T_M3B_C02_02_*` (`test_master_b6.cpp`: appartenenza esatta, casi inerti) |
| T-M3B-C02-03 | F-CAL-01.b; C-02.b §b.6 (piano della media pesata) | C-02.b | M3.b | verde (B3, B5): `MasterB3.T_M3B_C02_03_*` (domini), `MasterB5.T_M3B_C02_03_*` e ctest `T-M3B-C02-03.weighted_mean_W1`, `T-M3B-C02-03.weighted_mean_W2` (slow, protocollo `M3b-protocollo.md`) |
| T-M3B-C02-04 | F-CAL-01.b; C-02.b §b.6 (piano `gaussian_reference` di mediana e winsorized) | C-02.b | M3.b | verde (B5): `MasterB5.T_M3B_C02_04_*` e ctest `T-M3B-C02-04.{n3,n4,n9_median,n9_winsorized_g1,n9_winsorized_g2,n9_winsorized_g4,n10,n101}` (slow, controllo di coerenza) |
| T-M3B-C02-05 | F-CAL-01.b; C-02.b §b.6 (accuratezza di `κ`) | C-02.b | M3.b | verde (B4): `MasterKappa*.T_M3B_C02_05_*` (`test_master_kappa.cpp`, oracle `kappa_oracle.hpp`) e ctest `T-M3B-C02-05.kappa_all_cells` (slow) |
| T-M3B-C02-06 | F-CAL-01.b; C-02.b §b.6, ADR-17.b §b.1 (selezione congelata, caratterizzazione) | C-02.b | M3.b | verde (B6), caratterizzazione senza soglia: `MasterB6.T_M3B_C02_06_*` e ctest `T-M3B-C02-06.<cella>` (slow, seriali); stime da registrare nel record del gate (`docs/evidence/M3-b.md`) |
| T-M3B-C02-07 | F-CAL-01.b; C-02.b §b.3 (quantizzazione della mediana, caratterizzazione) | C-02.b | M3.b | verde (B5), caratterizzazione senza soglia: `MasterB5.T_M3B_C02_07_*` (`test_master_b5.cpp`) |
| T-M3B-C02-08 | F-CAL-01.b, F-IO-03; C-02.b §b.2 (analisi, gruppi, frame incompatibile escluso prima della scelta) | C-02.b | M3.b | verde (B12, B13, B14, B15, B15a, B16): `MasterB12.T_M3B_C02_08_*` (ogni motivo di esclusione), `MasterB13.T_M3B_C02_08_*` (gruppi, un campo alla volta), `MasterB14.T_M3B_C02_08_*` (preflight dei nodi proposti), `MasterB15a.T_M3B_C02_08_*` (preflight RAW), `MasterB15.T_M3B_C02_08_*`, `MasterB16.T_M3B_C02_08_*` |
| T-M3B-C02-09 | F-CAL-01.b; C-02.b §b.2, §b.4 (proposta secondo `n`, domini) | C-02.b | M3.b | verde (B3, B14): `MasterB3.T_M3B_C02_09_*` (domini e stop), `MasterB14.T_M3B_C02_09_*` (proposta secondo `n` e ruolo) |
| T-M3B-C02-10 | F-CAL-01.b; C-02.b §b.8 (master riproducibili bit-esatti dal progetto) | C-02.b | M3.b | verde (B10, B11, B14, B16): `MasterB10.T_M3B_C02_10_*` (metodi), `MasterB11.T_M3B_C02_10_*` (report), `MasterB14.T_M3B_C02_10_*` (candidati permutati), `MasterB16.T_M3B_C02_10_*` (riapertura del progetto e nodo nello store) |
| T-M3B-C02-11 | F-CAL-01.b; C-02.b §b.7 (report di frame usati e scartati, rumore, artefatti, stato) | C-02.b | M3.b | verde (B11, B14): `MasterB11.T_M3B_C02_11_*` (report del master), `MasterB14.T_M3B_C02_11_*` (sezione «Analisi» dal parametro `analysis`) |
| T-M3B-C02-12 | F-CAL-01.b; C-02.b §b.13 punto 1, ADR-03 R1 (codici di fase e linearità) | C-02.b | M3.b | verde (B3, B12): `MasterB3.T_M3B_C02_12_*`, `MasterB12.T_M3B_C02_12_*` (parte analisi) |
| T-M3B-C02-13 | F-CAL-01.b; C-02.b §b.6 (`single`, modello di rumore) | C-02.b | M3.b | verde (B3, B5): `MasterB3.T_M3B_C02_13_*`, `MasterB5.T_M3B_C02_13_*` (`single`, modello di rumore) |
| T-M3B-C02-14 | F-CAL-01.b; C-02.b §b.6 (flat CFA per canale) | C-02.b | M3.b | verde (B7, B13): `MasterB7.T_M3B_C02_14_*` (livello fuori tolleranza per canale, mono invariato), `MasterB13.T_M3B_C02_14_*` |
| T-M3B-C02-15 | T-FBK-01, NC-21; C-02.b §b.2, §b.10 (guasti dopo la selezione) | C-02.b | M3.b | verde (B3, B4, B5, B6, B11, B12, B16): `Master{B3,B5,B11,B12}.T_M3B_C02_15_*` e `MasterKappa.T_M3B_C02_15_*` (codici di stop propri di ogni unità, contatore del `fault_injector`), `MasterB6.T_M3B_C02_15_*` e `MasterB16.T_M3B_C02_15_*` (frame modificato prima del job e dopo la lettura completa su RAW; `support_incomplete` senza cambio di metodo, job FITS). Il guasto «stato del decoder diverso» sul percorso del job è provato da `MasterB16.T_M3A_CAL_09_*` (nessun test porta il nome C02-15) |
| T-M3B-C02-16 | F-CAL-01.b, NFR-TEST-02; C-02.b §b.9 (PUB-LFC-01) | C-02.b | M3.b | ESEGUITO: ctest `T-M3B-C02-16.analysis_{bias,dark,dark_flat,flat}` e `T-M3B-C02-16.masters_{bias,dark,dark_flat,flat}` (slow, seriali), `test_master_b17`; gruppi, esclusioni, statistiche e proposta contro l'oracle dagli header e dai campioni; master proposti in f64 contro la regola I su 8 586 240 pixel. Parametri nel record `docs/datasets/PUB-LFC-01.md`; il dato non produce esclusioni (zero asserite: la prova dei motivi è nei test di B12). Limiti: N = 3 per ruolo (7 per i bias), mono, nessun test su n grande |
| T-M3B-DSC-01 | F-CAL-01.b; C-02.b §b.7, §b.13 punto 3; C-02.b-flat §f.7 (descrittore, enum e chiave del nodo per ogni metodo, `frame_normalization`, `analysis`, versione dell'algoritmo) | C-02.b | M3.b | verde (B3): `MasterB3.T_M3B_DSC_01_*` (`test_master_b3.cpp`) |
| T-M3B-DEC-01 | ADR-06 R2.r, L10; ADR-08.b §2.8 (modo con prenotazione del chiamante: `raw_decode_needed_bytes` dall'header uguale alla prenotazione del modo pool, decodifica bit a bit uguale con forniti = needed, forniti = needed − 1 → `budget`, `sched.job_exceeds_budget` prima di ogni allocazione, pool e forniti insieme → `invalid_input`, `held_bytes` senza pool → `invalid_input` `raw.decode_context`, `raw_decode_needed_bytes` con `max_pixels` sotto `w·h` → `limit_exceeded` `raw.max_pixels`) | ADR-08.b | M3.b | verde (B15a): `RawDecodeB15a.T_M3B_DEC_01_*` (`test_raw_decode_b15a.cpp`) |
| T-M3B-JOB-01 | F-CAL-01.b; C-02.b §b.2 (job `master.combine` FITS e RAW, registro dei tipi di job L1, istanze minime con tre frame per variante nella suite di conformità T-M3BASE) | C-02.b | M3.b | verde, parte B16; conformità T-M3BASE per ogni voce e variante |
| T-M3B-MEM-01 | F-CAL-01.b; C-02.b §b.11, §b.13 punto 5; C-02.b-flat §f.13 punto 11; ADR-06 R2.r (modello di memoria del master: piano non rappresentabile, minimo − 1 → stop prima di ogni prenotazione) | C-02.b | M3.b | verde (B3b, B7, B10): `Resources.T_M3B_MEM_01_*` (`test_resources.cpp`, anche piano RAW con spill), `MasterB7.T_M3B_MEM_01_*` (job CFA), `MasterB10.T_M3B_MEM_01_*` (ogni metodo e `median_ratio`) |
| T-M3B-ANA-01 | F-CAL-01.b; C-02.b §b.2, §b.4 (funzione di proposta L3: gruppi e nodi proposti uguali all'oracolo scritto a mano, indipendenti dall'ordine dei candidati) | C-02.b | M3.b | verde (B14): `MasterB14.T_M3B_ANA_01_*` (`test_master_b14.cpp`); un terzo test con lo stesso prefisso è in `MasterB16` (`test_master_b16.cpp`) |
| T-M3B-CFA-01 | F-CAL-01.b; C-02.b §b.2 «Canali CFA», §b.6 «Flat»; ADR-16.b §b.7 (master CFA per canale da DNG sintetici: `frame_decoder_states`, livelli per canale, G1 e G2 separati, nero non sottratto) | C-02.b | M3.b | verde (B15): `MasterB15.T_M3B_CFA_01_*` (`test_master_b15.cpp`) |

## M3.entry: ID di lavoro di C-02.b-flat

Definiti in `docs/contracts/C-02-master.md` §f.12, con classi, livelli statistici e criteri fissati prima di ogni misura. T-M3B-FLAT-05 è una caratterizzazione senza soglia, a sostegno di un limite dichiarato. Stato per riga come nella tabella di C-02.b: l'unico PASS di gate è il run completo di `docs/evidence/M3-b.md`.

| ID | Requisito o gate | Contratto | Unità | Stato |
|---|---|---|---|---|
| T-M3B-FLAT-01 | F-CAL-01.b; C-02.b-flat §f.1, §f.6, regola I di ADR-17.b §b.10 (valori con `median_ratio`) | C-02.b | M3.b | verde (B8, B9): `MasterB8.T_M3B_FLAT_01_*` (costanti dyadic), `MasterB9.T_M3B_FLAT_01_*` (valori) |
| T-M3B-FLAT-02 | F-CAL-01.b; C-02.b-flat §f.1 (fattore globale senza rumore, ADR-09.b §b.6) | C-02.b | M3.b | verde (B9): `MasterB9.T_M3B_FLAT_02_*` (fattore globale senza rumore, (a) e (b)) |
| T-M3B-FLAT-03 | F-CAL-01.b; C-02.b-flat §f.6 (piano e valori di `mean` + `median_ratio`, controllo di coerenza) | C-02.b | M3.b | verde (B9): ctest `T-M3B-FLAT-03` (`MasterB9Slow.T_M3B_FLAT_03_*`, slow, controllo di coerenza) |
| T-M3B-FLAT-04 | F-CAL-01.b; C-02.b-flat §f.1 (valore atteso dei metodi robusti normalizzati, controllo di coerenza) | C-02.b | M3.b | verde (B9): `MasterB9.T_M3B_FLAT_04_*` e ctest `T-M3B-FLAT-04.{n3,n9,n11,n31}` (slow, controllo di coerenza) |
| T-M3B-FLAT-05 | F-CAL-01.b; C-02.b-flat §f.6, ADR-17.b §b.1 (piano robusto eteroschedastico, caratterizzazione) | C-02.b | M3.b | verde (B9), caratterizzazione senza soglia: `MasterB9.T_M3B_FLAT_05_*` e ctest `T-M3B-FLAT-05.{n3,n9,n31}` (slow) |
| T-M3B-FLAT-06 | F-CAL-01.b, NC-21; C-02.b-flat §f.2, §f.10 (domini e stop) | C-02.b | M3.b | verde (B3, B8, B9, B16): `MasterB3.T_M3B_FLAT_06_*` (parametri), `MasterB8.T_M3B_FLAT_06_*` (stop della tabella di §f.2, preflight), `MasterB9.T_M3B_FLAT_06_*` (confini ammessi), `MasterB16.T_M3B_FLAT_06_*` (stop di ricetta, spill e RAW con FITS sul percorso del job, contatore del `fault_injector`) |
| T-M3B-FLAT-07 | F-CAL-01.b; C-02.b-flat §f.7 (descrittore, capability, report) | C-02.b | M3.b | verde (B11, B14): `MasterB11.T_M3B_FLAT_07_*` (descrittore, `measure`, report), `MasterB14.T_M3B_FLAT_07_*` (parte analisi) |
| T-M3B-FLAT-08 | F-CAL-01.b; C-02.b-flat §f.8 (determinismo) | C-02.b | M3.b | verde (B10, B11, B14, B16): `MasterB10.T_M3B_FLAT_08_*` (valori), `MasterB11.T_M3B_FLAT_08_*` (report), `MasterB14.T_M3B_FLAT_08_*` (candidati permutati), `MasterB16.T_M3B_FLAT_08_*` (riapertura del progetto e nodo nello store) |
| T-M3B-FLAT-09 | F-CAL-01.b, NFR-TEST-02; C-02.b-flat §f.9 (PUB-LFC-01) | C-02.b | M3.b | ESEGUITO: ctest `T-M3B-FLAT-09.band_{g,i}` (slow, seriali), `test_master_b17`; livelli, `r_f`, `m_H`, `rho`, master, piano e diagnostiche di `A` (massimo per pixel dei dark-flat, 6956/3 ADU in g e 8390/3 in i, dal record del dato) entro la regola I. Limiti: N = 3, un solo filtro per flat, nessun CFA |

## M3.entry: ID di lavoro di ADR-09.b e D-09.b

Definito in `docs/contracts/ADR-09-algoritmi.md` §b.7. Le soglie dei singoli operatori stanno nel campo 9 dei loro contratti, con le classi di §b.3. Nessuno è eseguito: la riga è un piano, non una prova.

| ID | Requisito o gate | Contratto | Unità | Stato |
|---|---|---|---|---|
| T-M3-ADR09-01 | D-09.b; ADR-09.b §b.3, §b.4 (classe, derivazione e precedenza di ogni soglia sulla prima misura) | ADR-09.b, D-09.b | Gate M3 | PIANIFICATO — non eseguito |

## M3 base: suite di conformità di BASE-confini

Definita in `docs/contracts/BASE-confini.md` §3; eseguita una volta sul preset `dev` (`docs/evidence/M3-base-suite.md`, log `tmp/base-suite-red.log`). Ogni caso gira per ogni voce del registro dei tipi di job (`registered_job_types`). «Rosso atteso» è un test registrato in ctest che fallisce finché l'unità di codice non paga il debito del §4: non è una regressione.

| ID | Obbligo | Test | Stato |
|---|---|---|---|
| T-M3BASE-01 | OB-01 | `Types/Conformance.T_M3BASE_01_*` | verde |
| T-M3BASE-02 | OB-02 | `Types/Conformance.T_M3BASE_02_*` | verde |
| T-M3BASE-03 | OB-03 | `ConformanceWorkflow.T_M3BASE_03_*` | verde (I4) |
| T-M3BASE-04 | OB-04 | `Types/Conformance.T_M3BASE_04_*` | verde (I1) |
| T-M3BASE-05 | OB-05 | `Types/ConformanceScheduler.T_M3BASE_05_*` | verde (I3; dall'I3 anche import, miniatura, ricostruzione) |
| T-M3BASE-06 | OB-06 | `Types/Conformance.T_M3BASE_06_*` | verde |
| T-M3BASE-07 | OB-07 | `Types/Conformance.T_M3BASE_07_*` | verde (I2) |
| T-M3BASE-08 | OB-08 | `Types/Conformance.T_M3BASE_08_*` | verde (I2) |
| T-M3BASE-09 | OB-09 | `Types/Conformance.T_M3BASE_09_*` | verde (I2) |
| T-M3BASE-10 | OB-10 | `Types/Conformance.T_M3BASE_10_*` | verde (I1) |
| T-M3BASE-11 | OB-11 | `Types/Conformance.T_M3BASE_11_*` | verde (I2 per i tipi di I/O, I3 per calibrazione e master, U4 per la variante RAW `io.raw_import`) |
| T-M3BASE-12 | OB-12 | `Types/Conformance.T_M3BASE_12_*` e verifica (e) di ogni caso | verde (variante RAW in U4) |
| T-M3BASE-13 | OB-13 | `Types/Conformance.T_M3BASE_13_*` | verde |
| T-M3BASE-14 | OB-14 | `Types/Conformance.T_M3BASE_14_*` | verde |
| T-M3BASE-15 | OB-15 | `Types/ConformanceCheckpoint.T_M3BASE_15_*` | verde |
| T-M3BASE-16 | OB-16 | `ConformanceWorkflow.T_M3BASE_16_*` | verde |
| T-M3BASE-17 | OB-17 | `Types/Conformance.T_M3BASE_17_*`, `ConformanceSource.T_M3BASE_17_*` | verde |
| T-M3BASE-18 | OB-18 | `T-M3BASE-18.network` | verde |
| T-M3BASE-19 | OB-19 | `Types/ConformanceCheckpoint.T_M3BASE_19_*` | verde (debito OB-19 non osservabile al confine, vedi il record) |
| T-M3BASE-20 | OB-11, OB-12 (L1) | `ConformanceFormat.T_M3BASE_20_*` | verde (U0) |
| T-M3BASE-21 | OB-11 (L1) | `ConformanceFormat.T_M3BASE_21_*` | verde (U0) |
| T-M3BASE-22 | OB-11, OB-12 (L1) | `ConformanceFormatRole.T_M3BASE_22_*` | verde (U0) |
| T-M3BASE-23 | OB-20, OB-21 | `Types/Conformance.T_M3BASE_23_OB_20_*`, `MeasureOutput.T_M3BASE_OB_20_*`, `CalibM2E`/`Master`/`CalibBlocks` `T_M3BASE_23_OB_20_*_exact_union_*` | verde per OB-20 (I6); voce OB-21 per tipo PIANIFICATA (D5 di M3.d) |
| Registro | §3.1 punto 3 | `T-M3BASE.job_types_registry`, `T-M3BASE.job_types_registry_negative` | verde |

## ID del piano → test (registro dell'appendice D, stadi M2.* e M2.entry)

Fonte: `ASTRO_POSTPROCESSING_PLAN_v2.2.1.md`, appendice D. Piano di lavoro: `plans/M2-residui.md` (testo di accettazione esatto di ogni ID nella sua appendice A). Stato iniziale del 29 ottobre 2026, dall'audit del registro e dalla verifica del codice. Stati durante il lavoro: `APPROVATO` (decisione con verbale e contratto passati dalla review: abilita i dipendenti); `DA RIESEGUIRE` (test eseguito prima che i prerequisiti fossero abilitati, oppure su un workflow che poi si estende); `PARZIALE`, `PIANIFICATO`; `APERTO` per le consegne. Stato finale, deciso solo al gate da un'unica esecuzione finale completa registrata in `docs/evidence/M2-gate.md`, a cui ogni riga rimanda: `CHIUSO` per ID funzionali, NFR, G e consegne; `VERIFICATO` per gli ID ADR, C e D. In entrambi i casi il test nominato deve passare nell'esecuzione finale e i prerequisiti devono essere nello stesso stato. La colonna «Unità» indica la fase di lavoro e di abilitazione (`plans/M2-residui.md`, sezione 5): le fasi `.b` sono riesecuzioni operative, prima dei dipendenti. Nessuna riga si chiude prima del gate. Stati finali assegnati il 30 ottobre 2026 dall'esecuzione finale del giro 8 di `M2-gate.md` (`tools/check_m2_trace.py`, uscita 0); vanno riconfermati dalla riesecuzione sul commit del gate. «Reg.» è la riga del registro, «Acc.» la riga di accettazione nel piano.

| ID | Stadio | Reg. | Acc. | Test eseguiti | Test pianificati | Record | Stato | Unità |
|---|---|---|---|---|---|---|---|---|
| F-IO-01 | M2.a | 3156 | 1812 | T-M2A-02, 03, 07, 13; T-M2R1-07, 09 | — | `M2-a.md`, `M2-R1.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`). Limite: RGB e multi-plane solo su fixture sintetiche (T-M2A-13): nessun FITS RGB pubblico trovato (D4) | R1 |
| F-IO-05 | M2.a | 3160 | 1816 | T-M2R1-01, 02, 03, 04, 10, 11, 12 | — | `M2-R1.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`). Limite: HDU compressi rifiutati dal lettore (`unsupported`), clausola D2 vuota in M2 | R1 |
| F-IO-10 | M2.c | 3165 | 1821, 1622 | T-M2R1-05, 06 | — | `M2-R1.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`). Perimetro: limite C-14; master del prodotto in R2 | R1 |
| F-PRJ-01 | M2.c | 3166 | 1827 | T-M2C-01 | — | `M2-c.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`) | R0.b |
| F-PRJ-02 | M2.c | 3167 | 1828 | T-M2C-11 (`CalibJob.T_M2C_11_*`, `MasterPipeline.T_M2C_11_*`) | — | `M2-c.md`, `M2-gate.md`, `M2-R2.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`) | R0.b; R2 |
| F-PRJ-03 | M2.b | 3168 | 1829 | T-M2B-03, 04, 05, 09 | — | `M2-b.md`, `M2-d.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`) | R0.b |
| F-PRJ-04 | M2.c | 3169 | 1830 | T-M2C-13…18 | — | `M2-c.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`) | R0.b |
| F-PRJ-06 | M2.c | 3175 | 1832, 2283 | T-M2C-02, 03, 10, 12; T-M2R4-01…04, anche su un workflow di passi di import di R1 più calibrazioni (T-M2R4-01, 04) | — | `M2-c.md`, `M2-R4.md`, `M2-R4b.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`). T-M2R4-01…04 sono la parte M2 del test di registro T-PRJ-01 (stadio M3.s, «incrementale da M2», arco 3715), che non ha un test ctest con quel nome | R4, R4.b |
| F-PRJ-07 | M2.c | 3176 | 1833 | T-M2B-10, T-M2C-19…21 | — | `M2-b.md`, `M2-c.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`) | R0.b |
| F-CAL-01.a | M2.e | 3179 | 1840 | T-M2R2-01…09; T-M2R2R-02…05 (piano del job) | — | `M2-R2.md`, `M2-R2r.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`). Perimetro: `median`, `sigma_clip`, `median_ratio` fermati (F-CAL-01.b) | R2, R2.r |
| F-CAL-02.a | M2.e | 3182 | 1841 | T-M2E-01…03, 08…11, 18, 19; `MasterPipeline.T_M2C_11_*`, T-M2R2-09 | — | `M2-e.md`, `M2-R2.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`) | R2 |
| F-CAL-03.a | M2.e | 3185 | 1842 | T-M2E-04, 06, 07; `CalibM2E.T_M2E_04_05_q_bits_separate_and_together`; `CalibM2E.T_M2E_04_var_q_overflow_*`; `MasterPipeline.T_M2C_11_*`, T-M2R2-09 | — | `M2-e.md`, `M2-R2.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`) | R2 |
| F-CAL-06.a | M2.e | 3190 | 1845 | T-M2E-20…26; `MasterPipeline.T_M2E_20_*`; `T-M2E-21.product_masters_monte_carlo`; T-M2R2-09; `CalibM2E.T_M2E_02_nondyadic_cancellation_even_and_odd_n` | — | `M2-e.md`, `M2-R2.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`) | R2 |
| F-RES-01 | M2.d | 3279 | 1917 | T-M2D-03; misura F-RES-01 del gate | — | `M2-d.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`) | R0.b |
| F-RES-02 | M2.d | 3280 | 1918 | T-M2D-01, 02 | — | `M2-d.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`) | R0.b |
| F-RES-03 | M2.d | 3281 | 1919 | T-M2D-04, 05, 06, 11, 13; T-M2R3-02 (pianificatore e job reale); T-M2R3-01 (blocchi di righe, working set ≥ 8 volte il budget, uscita uguale byte per byte), T-M2R3-06 (checkpoint e resume nel job); T-M2R2R-01…04 (modello e job del master) | — | `M2-d.md`, `M2-R3.md`, `M2-R32.md`, `M2-R2r.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`) | R3, R2.r |
| F-RES-04 | M2.d | 3282 | 1920 | T-M2R3-03 | — | `M2-R3.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`) | R3 |
| F-RES-05.a | M2.d | 3284 | 1921 | T-M2D-04, 10, 12; T-M2R3-03, 09 | — | `M2-d.md`, `M2-R3.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`) | R3 |
| F-RES-06.a | M2.d | 3287 | 1922 | T-M2D-09, 10; T-M2R3-06 (checkpoint, uccisione e resume nel job), T-M2R3-07 (pressione a ogni ammissione, attesa senza timeout, stop con checkpoint) | — | `M2-d.md`, `M2-R32.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`). Perimetro: confine `.a`/`.b` di D11 nel contratto (estensione R3.2) | R3 |
| F-RES-07.a | M2.d | 3290 | 1923 | T-M2D-05; T-M2R3-04; T-M2R3-01 (minimo fattibile dei blocchi), T-M2R3-05 (ENOSPC su scratch, checkpoint, artefatti) | — | `M2-d.md`, `M2-R3.md`, `M2-R32.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`). Limite: ENOSPC sulla cache delle miniature non provato (limite in `M2-R32.md`) | R3 |
| F-RES-08.a | M2.d | 3293 | 1924 | T-M2D-10, 15; T-M2R3-09 | — | `M2-d.md`, `M2-R3.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`) | R3 |
| NFR-EXP-01.a | M2.a | 3320 | 2001 | T-M2A-02, 09, 10, T-M2C-19 | — | `M2-a.md`, `M2-c.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`) | R1.b |
| NFR-REP-01.a | M2.e | 3325 | 2002 | T-M2E-12, 26 (calibrazione); T-M2R1-08 (import); T-M2R4-03 (recovery), T-M2R4-06 (export); T-M2R2-06, 08 (master) | — | `M2-e.md`, `M2-R1.md`, `M2-R4.md`, `M2-R2.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`) | R1, R4, R2; chiusura in R2.b |
| NFR-CPU-01.a | M2.e | 3338 | 2006 | T-M2E-01…04, 06…32 (`CalibM2E.T_M2E_04_05_q_bits_separate_and_together` prova il membro 05) su backend `cpu_scalar`; T-M2F-01; T-M2R5-01 (suite di calibrazione e master su `cpu_avx2`); `MasterPipeline.T_M2C_11_*`, T-M2R2-09 (master del prodotto) | — | `M2-e.md`, `M2-f.md`, `M2-R5.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`) | R5 |
| NFR-SIMD-01 | M2.e | 3343 | 2008 | T-M2R5-01…07 | — | `M2-R5.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`) | R5 |
| NFR-OFF-01.a | M2.e | 3345 | 2010 | T-M2F-01, T-M2F-02 | riesecuzione sul workflow finale | `M2-f.md`, `M2-e.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`) | R2.b |
| NFR-SEC-01 | M2.a | 3352 | 2014 | T-M2A-05, 06, 11, 12; T-M2R1-10 | — | `M2-a.md`, `M2-R1.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`) | R0.b |
| NFR-SEC-02 | M2.b | 3353 | 2015 | T-M2R0-02 (`T-M2R0-02.noexec`, con `.noexec_negative`) | — | `M2-R0.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`) | R0 |
| NFR-SEC-03 | M2.c | 3354 | 2016 | T-M2C-03, 12, 22, 24; T-M2D-10 (symlink, traversal, sovrascrittura, confinamento); T-M2R4-05 (hardlink, anche nella cache delle thumbnails di R1) | — | `M2-c.md`, `M2-d.md`, `M2-R4.md`, `M2-R4b.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`). Limite: la cache delle thumbnails non confronta gli inode degli originali (ADR-04, integrazione con R1) | R4, R4.b |
| NFR-LIC-01.c | M2.entry | 3359 | 2018 | T-M2R0-01 (`T-M2R0-01.licenses`, con `.licenses_negative`) | — | `docs/licenses.md`, `M2-R0.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`) | R0 |
| NFR-TEST-01.a | M2.f | 3363 | 2019 | T-M2F-01 | — | `M2-f.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`) | R0.b |
| NFR-PERF-01 | M2.d | 3369 | 2022 | misura delle frazioni F-RES-01; T-M2R3-08 | — | `M2-gate.md`, `M2-R3.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`). Limite: misura delle frazioni F-RES-01 su un solo PC (sezione «Misura F-RES-01» di `M2-gate.md`) | R3 |
| NFR-DATA-01.a | M2.c | 3371 | 2023 | T-M2B-07, 08, T-M2C-02, 20, 21; T-M2R1-04, 11, 12 (cache) | — | `M2-b.md`, `M2-c.md`, `M2-R1.md`, `M2-R4b.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`) | R1 (estensione), R4.b |
| NFR-FBK-01.a | M2.d | 3376 | 2009 | T-FBK-01 (parte M2), T-M2D-09; `Simd.T_M2R5_07_job_with_ftz_*`, `Simd.T_M2R5_07_denormal_mask_off_*` (R5.c: stop `cpu.fp_mode` ai confini dei job e all'avvio dei task, senza segnale); `Simd.T_M2R5_07_every_exception_unmasked_*`, `Job.T_M2B_12_*`, `Store.T_M2B_12_*`, `Thumbnail.T_M2R1_04_T_M2R1_11_*` (R5.d: arresti prima del lavoro registrati con la provenance dell'arresto) | — | `M2-d.md`, `M2-e.md`, `M2-R32.md`, `M2-R5c.md`, `M2-R5d.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`); i test di R5.c e R5.d entrano nella prossima esecuzione finale | R3.b, R5.c, R5.d |
| ADR-01 | M2.entry | 3385 | 2562 | spike M1.a; build C++20 in T-M2F-01 | verbale (scritto) | `ADR-M1-stack.md`, `M1-a.md`, `decisions/M2-entry.md`, `M2-gate.md` | VERIFICATO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`); APPROVATO in R0 (review PASS, `.omc/artifacts/ask/codex-r0-review9-20261029-1916.md`, verbale `docs/decisions/M2-entry.md`) | R0 (`APPROVATO`); gate |
| ADR-02 | M2.entry | 3386 | 2563 | viewer M1.b; T-M2R0-04 (`T-M2R0-04.headless`, con `.headless_negative`) | verbale (scritto) | `ADR-M1-stack.md`, `M1-closure-001.md`, `decisions/M2-entry.md`, `M2-gate.md` | VERIFICATO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`); APPROVATO in R0 (review PASS, `.omc/artifacts/ask/codex-r0-review9-20261029-1916.md`, verbale `docs/decisions/M2-entry.md`). Prova M1.b nel record `M1-closure-001.md` | R0 (`APPROVATO`); gate |
| ADR-03.a | M2.entry | 3388 | 2564 | T-M2A-01…13 | verbale (scritto) dopo NFR-LIC-01.c (arco 4080) | `contracts/ADR-03-pixel-maschere.md`, `M2-a.md`, `decisions/M2-entry.md`, `M2-gate.md` | VERIFICATO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`); APPROVATO in R0 (review PASS, `.omc/artifacts/ask/codex-r0-review9-20261029-1916.md`, verbale `docs/decisions/M2-entry.md`) | R0 (`APPROVATO`); gate |
| ADR-04.a | M2.entry | 3391 | 2565 | T-M2C-01…25 | verbale (scritto) | `ADR-M1-stack.md`, `contracts/ADR-04-persistenza.md`, `M2-c.md`, `decisions/M2-entry.md`, `M2-gate.md` | VERIFICATO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`); APPROVATO in R0 (review PASS, `.omc/artifacts/ask/codex-r0-review9-20261029-1916.md`, verbale `docs/decisions/M2-entry.md`) | R0 (`APPROVATO`); gate |
| ADR-05.a | M2.entry | 3394 | 2566 | T-M2B-01…13 | verbale (scritto) | `contracts/ADR-05-dag-provenance.md`, `M2-b.md`, `decisions/M2-entry.md`, `M2-gate.md` | VERIFICATO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`); APPROVATO in R0 (review PASS, `.omc/artifacts/ask/codex-r0-review9-20261029-1916.md`, verbale `docs/decisions/M2-entry.md`) | R0 (`APPROVATO`); gate |
| ADR-06.a | M2.entry | 3397 | 2567 | T-M2D-01…15 | verbale (scritto); estensione in R3 | `contracts/ADR-06-budget-scheduler.md`, `M2-d.md`, `decisions/M2-entry.md`, `M2-gate.md` | VERIFICATO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`); APPROVATO in R0 (review PASS, `.omc/artifacts/ask/codex-r0-review9-20261029-1916.md`, verbale `docs/decisions/M2-entry.md`) | R0 (`APPROVATO`); gate |
| ADR-07.a | M2.entry | 3400 | 2568 | M1.e; percorso CPU in T-M2E; T-M2R5-01…07 (R5, R5.c e R5.d, dev e release) | — | `ADR-M1-stack.md`, `decisions/M2-entry.md`, `contracts/ADR-07-cpu-simd.md` (aggiunte di R5, R5.c e R5.d), `M2-R5.md`, `M2-R5c.md`, `M2-R5d.md`, `M2-gate.md` | VERIFICATO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`); APPROVATO in R0 (review PASS, `.omc/artifacts/ask/codex-r0-review9-20261029-1916.md`, verbale `docs/decisions/M2-entry.md`) | R0 (`APPROVATO`); gate |
| ADR-08.a | M2.entry | 3403 | 2569 | T-M2A-01…13 (lettore FITS in ADR-03) | verbale (scritto) dopo NFR-LIC-01.c (arco 4087) | `M2-a.md`, `decisions/M2-entry.md`, `M2-gate.md` | VERIFICATO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`); APPROVATO in R0 (review PASS, `.omc/artifacts/ask/codex-r0-review9-20261029-1916.md`, verbale `docs/decisions/M2-entry.md`) | R0 (`APPROVATO`); gate |
| ADR-09.a | M2.entry | 3406 | 2570 | T-M2E-01…04, 06…32 (`CalibM2E.T_M2E_04_05_q_bits_separate_and_together` prova il membro 05; ricetta in ADR-16) | verbale (scritto) | `contracts/ADR-16-stati-master.md`, `M2-e.md`, `decisions/M2-entry.md`, `M2-gate.md` | VERIFICATO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`); APPROVATO in R0 (review PASS, `.omc/artifacts/ask/codex-r0-review9-20261029-1916.md`, verbale `docs/decisions/M2-entry.md`) | R0 (`APPROVATO`); gate |
| ADR-13.a | M2.entry | 3414 | 2574 | T-M2F-01, 02 | verbale (scritto) | `contracts/ADR-13-offline.md`, `M2-f.md`, `decisions/M2-entry.md`, `M2-gate.md` | VERIFICATO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`); APPROVATO in R0 (review PASS, `.omc/artifacts/ask/codex-r0-review9-20261029-1916.md`, verbale `docs/decisions/M2-entry.md`) | R0 (`APPROVATO`); gate |
| ADR-16.a | M2.entry | 3421 | 2577 | T-M2E-08…12, 18; `CalibM2E.T_M2E_04_var_q_overflow_*`, `Master.T_M2R2_06_node_is_canonical_and_descriptor_derives_from_it` | verbale (scritto); estensione in R2 | `contracts/ADR-16-stati-master.md`, `M2-e.md`, `decisions/M2-entry.md`, `M2-gate.md` | VERIFICATO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`); APPROVATO in R0 (review PASS, `.omc/artifacts/ask/codex-r0-review9-20261029-1916.md`, verbale `docs/decisions/M2-entry.md`) | R0 (`APPROVATO`); gate |
| ADR-17.a | M2.entry | 3424 | 2578 | T-M2E-20…26; `CalibM2E.T_M2E_02_nondyadic_cancellation_even_and_odd_n`, T-M2R2-04 | verbale (scritto); estensione in R2 | `contracts/ADR-17-varianza.md`, `M2-e.md`, `decisions/M2-entry.md`, `M2-gate.md` | VERIFICATO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`); APPROVATO in R0 (review PASS, `.omc/artifacts/ask/codex-r0-review9-20261029-1916.md`, verbale `docs/decisions/M2-entry.md`) | R0 (`APPROVATO`); gate |
| C-01.a | M2.entry | 3427 | 1355-1369 | T-M2E-01…04, 06…32 (`CalibM2E.T_M2E_04_05_q_bits_separate_and_together` prova il membro 05; forma minima in ADR-16); `MasterPipeline.T_M2C_11_*`, T-M2R2-09 (master del prodotto) | riesecuzione con F-CAL-02.a | `contracts/ADR-16-stati-master.md`, `M2-e.md`, `decisions/M2-entry.md`, `M2-gate.md` | VERIFICATO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`); APPROVATO in R0 (review PASS, `.omc/artifacts/ask/codex-r0-review9-20261029-1916.md`, verbale `docs/decisions/M2-entry.md`) | R0 (`APPROVATO`); gate |
| C-02.a | M2.entry | 3430 | 1371-1385 | T-M2R2-01…09, T-M2R2R-02…05 | — | `contracts/C-02-master.md`, `decisions/M2-entry.md`, `M2-R2.md`, `M2-R2r.md`, `M2-gate.md` | VERIFICATO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`); APPROVATO in R0 (review PASS, `.omc/artifacts/ask/codex-r0-review9-20261029-1916.md`, verbale `docs/decisions/M2-entry.md`) | R0 (`APPROVATO`); gate |
| C-10.a | M2.entry | 3440 | 1534-1548 | T-M2A-02, 09, 10, T-M2C-19…22; T-M2R0-03; T-M2R3-05 (disco pieno su scratch e checkpoint, R3.2) | — | `M2-a.md`, `M2-c.md`, `M2-R0b.md`, `decisions/M2-entry.md`, `M2-gate.md` | VERIFICATO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`); APPROVATO in R0 (review PASS, `.omc/artifacts/ask/codex-r0-review9-20261029-1916.md`, verbale `docs/decisions/M2-entry.md`) | R0 (`APPROVATO`); gate |
| D-03 | M2.entry | 3453 | 2869 | T-M2F-01 (build C++20 del core headless, come ADR-01, arco 4078) | verbale (scritto) | `ADR-M1-stack.md`, `decisions/M2-entry.md`, `M2-gate.md` | VERIFICATO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`); APPROVATO in R0 (review PASS, `.omc/artifacts/ask/codex-r0-review9-20261029-1916.md`, verbale `docs/decisions/M2-entry.md`) | R0 (`APPROVATO`); gate |
| D-04 | M2.entry | 3454 | 2870 | come ADR-02 (arco 4079); T-M2R0-04 (`T-M2R0-04.headless`, con `.headless_negative`) | verbale (scritto) | `ADR-M1-stack.md`, `decisions/M2-entry.md`, `M2-gate.md` | VERIFICATO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`); APPROVATO in R0 (review PASS, `.omc/artifacts/ask/codex-r0-review9-20261029-1916.md`, verbale `docs/decisions/M2-entry.md`). Prova M1.b nel record `M1-closure-001.md` | R0 (`APPROVATO`); gate |
| D-05 | M2.entry | 3455 | 2871 | come ADR-04.a (arco 4082); T-M2C-05, 06 | verbale (scritto) | `ADR-M1-stack.md`, `M2-c.md`, `decisions/M2-entry.md`, `M2-gate.md` | VERIFICATO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`); APPROVATO in R0 (review PASS, `.omc/artifacts/ask/codex-r0-review9-20261029-1916.md`, verbale `docs/decisions/M2-entry.md`) | R0 (`APPROVATO`); gate |
| D-09.a | M2.entry | 3460 | 2875 | T-M2E-01, `CalibM2E.T_M2E_02_nondyadic_cancellation_even_and_odd_n` (anche la cancellazione `L ~ D`), T-M2E-21, 26 (tolleranze di `M2-e.md`); T-M2R1-03 (R1); T-M2R2-01…04, 09 (C-02 §9); T-M2R5-01, 02, 06 (ADR-07) | verbale (scritto) | `M2-e.md`, `M2-R1.md`, `M2-R2.md`, `M2-R5.md`, `decisions/M2-entry.md`, `M2-gate.md` | VERIFICATO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`); APPROVATO in R0 (review PASS, `.omc/artifacts/ask/codex-r0-review9-20261029-1916.md`, verbale `docs/decisions/M2-entry.md`) | R0 (`APPROVATO`); gate |
| D-17.a | M2.entry | 3470 | 2883 | T-M2E-20…26 (`diagonal_independent`); `CalibM2E.T_M2E_02_nondyadic_cancellation_even_and_odd_n` | verbale (scritto) | `contracts/ADR-17-varianza.md`, `decisions/M2-entry.md`, `M2-gate.md` | VERIFICATO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`); APPROVATO in R0 (review PASS, `.omc/artifacts/ask/codex-r0-review9-20261029-1916.md`, verbale `docs/decisions/M2-entry.md`) | R0 (`APPROVATO`); gate |
| M2 | M2 | 3489 | 2675 | aggregato | — | `M2-gate.md` | CHIUSO al gate: tutti i componenti M2 del registro passano nell'esecuzione finale (`M2-gate.md`) | gate |
| M2.a | M2.a | 3490 | 2667 | aggregato: M2.f, F-IO-01, F-IO-05 (archi 4221, 4222, 4414) | — | `M2-gate.md` | CHIUSO al gate: tutti i componenti M2 del registro passano nell'esecuzione finale (`M2-gate.md`) | abilitata in R1.b, chiusa al gate |
| M2.b | M2.b | 3491 | 2668 | aggregato: M2.a, F-PRJ-03, NFR-SEC-02 (archi 4223, 4224, 4417) | — | `M2-gate.md` | CHIUSO al gate: tutti i componenti M2 del registro passano nell'esecuzione finale (`M2-gate.md`) | abilitata in R1.b, chiusa al gate |
| M2.c | M2.c | 3492 | 2669 | aggregato: M2.b, F-PRJ-06, F-IO-10, F-PRJ-02, NFR-SEC-03 (archi 4225, 4226, 4415, 4416, 4418) | — | `M2-gate.md` | CHIUSO al gate: tutti i componenti M2 del registro passano nell'esecuzione finale (`M2-gate.md`) | abilitata in R4.b, chiusa al gate |
| M2.d | M2.d | 3493 | 2670 | aggregato: M2.c, F-RES-08.a, F-RES-04, NFR-PERF-01 (archi 4227, 4228, 4419, 4420) | — | `M2-gate.md` | CHIUSO al gate: tutti i componenti M2 del registro passano nell'esecuzione finale (`M2-gate.md`) | abilitata in R3.b, chiusa al gate |
| M2.e | M2.e | 3494 | 2671 | aggregato: M2.d, F-CAL-06.a (archi 4229, 4230) | — | `M2-gate.md` | CHIUSO al gate: tutti i componenti M2 del registro passano nell'esecuzione finale (`M2-gate.md`) | abilitata in R2.b, chiusa al gate |
| M2.f | M2.f | 3495 | 2672 | aggregato: M2.g, NFR-TEST-01.a (archi 4219, 4220) | — | `M2-f.md`, `M2-gate.md` | CHIUSO al gate: tutti i componenti M2 del registro passano nell'esecuzione finale (`M2-gate.md`) | abilitata in R0.b, chiusa al gate |
| M2.g | M2.g | 3496 | 2673 | aggregato: M1, `decided_by` ADR-03.a…ADR-17.a (archi 4210-4218) | — | `M2-g.md`, `M2-gate.md` | CHIUSO al gate: tutti i componenti M2 del registro passano nell'esecuzione finale (`M2-gate.md`) | abilitata in R0.b, chiusa al gate |
| G-STOP | M2.d | 3566 | 3571 | T-FBK-01 (parte M2); `Simd.T_M2R5_07_job_with_ftz_*`, `Simd.T_M2R5_07_denormal_mask_off_*` (R5.c); `Simd.T_M2R5_07_every_exception_unmasked_*`, `Job.T_M2B_12_*`, `Store.T_M2B_12_*`, `Thumbnail.T_M2R1_04_T_M2R1_11_*` (R5.d) | — | `M2-e.md`, `M2-R32.md`, `M2-R5c.md`, `M2-R5d.md`, `M2-gate.md` | CHIUSO al gate: test nominati passati nell'esecuzione finale dev e release (`M2-gate.md`); i test di R5.c e R5.d entrano nella prossima esecuzione finale | R3.b, R5.c, R5.d |

## M3.a: test pianificati

Contiene solo gli ID di M3.a non elencati nelle sezioni M3.entry (queste ultime restano la casa degli altri ID). Definiti nei contratti di M3.a e nel piano `plans/M3a.md`, unità per unità. Le righe `PIANIFICATO` non sono eseguite; `TEST SCRITTI, codice in corso` indica test rossi scritti prima del codice e non ancora verdi.

| ID | Requisito o gate | Contratto | Unità | Stato |
|---|---|---|---|---|
| T-M3A-RAW-13 | F-IO-04 | ADR-08.b §2.6 (emendamento L4) | U4 | verde (U4) |
| T-M3A-04 | F-IO-03 | F-IO-03 §12 | U8 | verde (U8b; slot `master.combine` pubblicati dal prodotto: candidato risolto dallo store, campioni letti solo per il controllo termico e verificati contro il digest, nodo dello slot assente = stop `batch.slot_node_missing`) |
| T-M3A-05 | F-IO-03 | F-IO-03 §12 | U8 | verde (U8a, U8b) |
| T-M3A-06 | F-IO-03 | F-IO-03 §12 | U8 | verde (U8a, U8b) |
| T-M3A-07 | F-IO-08 | F-IO-08 §10 | U9 | verde (U9) |
| T-M3A-08 | F-IO-08 | F-IO-08 §10 | U9 | verde (U9) |
| T-M3A-09 | F-IO-08 | F-IO-08 §10 | U9 | verde (U9) |
| T-M3A-11 | F-IO-03 CL-11, CL-12; U13 §8 | F-IO-03, U13-dng-decoder | U8b; integrazione U8b+U13b | verde (integrazione U8b+U13b: light DNG del decoder del progetto analizzato dallo store, stato del decoder dal report, `verify_selection`) |
| T-M3A-02 | F-IO-04 | nessun contratto: plans/M3a.md U4 | U4 | verde (U4) |

## M3.c: test pianificati

Contiene gli ID nuovi di `plans/M3c.md` §7 che nessun contratto definisce (unità C0a), gli ID della bad pixel map con i criteri di C-01.b-bpm §bpm.12 e di ADR-06, «Estensione C-01.b-bpm» (unità C0b), più la quota di T-FBK-01 della slice. Gli ID `T-M3A-*` e `T-M3C-VAR-*` eseguiti in M3.c restano nelle loro sezioni M3.entry. Le righe `PIANIFICATO` non sono eseguite.

| ID | Requisito o gate | Contratto | Unità | Stato |
|---|---|---|---|---|
| T-M3C-NODE-01 | F-CAL-02.b, F-IO-03 CL-11; ADR-16.b §b.1, §b.5, §b.7, §b.9, §b.11 (nodo `.b`: stessa ricetta stessa chiave; ogni catena, parametro, slot, stato del decoder o `frame_decoder_states` del master cambiato cambia la chiave; slot non usati assenti; stop di §b.9 senza nodo) | ADR-16.b | M3.c (C3) | PIANIFICATO — non eseguito |
| T-M3C-REG-01 | F-CAL-03.b; ADR-16.b §b.15, C-01.b §8 (regione di normalizzazione: `N` dai soli pixel validi della regione; fuori immagine o non allineata → `calib.param.normalization_region`; senza pixel validi → `calib.normalization_invalid`; chiave diversa per regioni diverse; `N_c` del controllo termico dalla sola regione; regione della selezione uguale a quella del nodo; regione assente: esclusione nell'analisi, stop nel nodo e nel preflight; analisi senza regione e ricetta con una catena che calcola `N` → `calib.recipe_not_admissible` con `metadata_missing.normalization_region`; analisi con la regione e ricetta senza → `calib.param.normalization_region`; regione con `flat.given_q` o `flat.none` → `calib.param_not_applicable.normalization_region`; `full` su `W` dispari ammesso; analisi senza flat: solo controllo di forma) | ADR-16.b, C-01.b | M3.c (C4 calcolo, C9r analisi e selezione) | PIANIFICATO — non eseguito |
| T-M3C-MEM-01 | F-CAL-02.b, F-RES-03; ADR-06, «Estensione M3.c: piano della calibrazione `.b`» (slot `bias`, piani di varianza, `Cn` per catena del flat, light RAW nello spill, `calib.raw_requires_spill` prima di `calib.checkpoint_scratch`; minimo − 1 → stop prima di ogni prenotazione, minimo → termina); esteso da ADR-06, «Estensione C-01.b-bpm», «Slot della mappa nel piano della calibrazione `.b`» (residenza intera e a blocchi, incrementi del riferimento contro il calcolo a mano) | ADR-06 | M3.c (C7; parte light RAW in C8; slot della mappa in C11b) | PIANIFICATO — non eseguito |
| T-M3C-MEM-02 | F-CAL-04, F-RES-03; ADR-06, «Estensione C-01.b-bpm» (pianificatore del job della mappa sui casi ba-bi; `bpm_sources` con `frame_count` > 0, con `checkpoint`, con un campo della residenza a blocchi, con valore 3 → `resources.planner_input`; `bpm_sources` = 0 lascia invariati i casi a-o e p-z; job reale con budget = minimo − 1 → `sched.job_exceeds_budget` prima di ogni prenotazione e lettura dei campioni, picco del pool 0, nessun artefatto; = minimo → completato, mappa bit-identica a quella con budget ampio; worker esplicito oltre il budget → stop; piano nella provenance); C-01.b-bpm §bpm.12 | ADR-06, C-01.b | M3.c (C11a) | PIANIFICATO — non eseguito |
| T-M3C-JOB-01 | F-CAL-02.b, NFR-FBK-01.a; BASE §3 (voci `.b` FITS e RAW nella suite di conformità: ambiente FP, cancel, budget, input corrotto, nessun artefatto su errore; job minimo RAW con master del prodotto preparati nella factory, L8 A1) | BASE, ADR-16.b | M3.c (C7 voce FITS, C8 voce RAW) | PIANIFICATO — non eseguito |
| T-M3C-SETTLE-01 | NFR-FBK-01.a; BASE OB-01, OB-02 (emendamento L6 di M3.c: guasto al sito `job.finish`, contato per occorrenza, dentro `stopped`, `unexpected` e `stop_before_work`; arresto originale propagato invariato in `stopped` e `unexpected`, in `stop_before_work` uno `stop_error` si rilancia con la stessa categoria e lo stesso codice e il contesto `registrazione_arresto` aggiunto (`rethrow_with_record_failure`, `job.cpp:178-190`, chiamato a `:219`); nessun artefatto; limite di `docs/evidence/M2-gate.md` riga 372); emendamento L6 bis (OB-02): su tutti e quattro i percorsi di chiusura fallita (`stopped` con guasto `io` e con annullamento, `unexpected`, `stop_before_work`), su ogni tipo del registro, il job riletto dal file con una connessione nuova in sola lettura è `running` e non c'è alcun artefatto nuovo del nodo (`job_outcome` e provenance assenti sono il limite dichiarato di OB-02; il recupero alla riapertura in lettura-scrittura marca il job `interrupted`); tre casi su store in memoria (percorso generico `run_job(dag_store&)`) asseriscono `running` sul doppio di prova e non possono rilevare lo spostamento del sito dopo il commit, e lo dichiarano. Assorbe T-M3C-SETTLE-02, ritirato (rapporto di C12, correzioni del giro 1; emendamento di C0c) | BASE | M3.c (C12) | PIANIFICATO — non eseguito |
| T-M3C-SAT-01 | F-CAL-02.b, interfaccia per M3.e; ADR-16.a §7, C-01.b §7 (saturazione valutata per ruolo nel report della `.b`, letta dal nodo dell'uscita: `true` con `saturation_adu` dichiarato e bit `saturated` nelle posizioni note; `false` con `saturation_not_evaluated` nel ledger) | C-01.b, ADR-16.b | M3.c (C6; decisione 15 del coordinatore) | PIANIFICATO — non eseguito |
| T-M3C-PROV-01 | F-CAL-02.b, interfaccia per M3.d; C-01.b §7, ADR-08.b §2.9 (job `.b` con light RAW: la provenance del nodo `.b`, letta dallo store dal nodo dell'uscita come la leggerà il consumatore, porta i campi della riga «Crop e geometria CFA» del record del decoder del light, cioè pattern risultante, crop `{x0, y0, w, h}` con la parità dei margini, `flip`, `raw_inset_crops`, `raw_width`, `raw_height`, `cfa_color_index`, uguali a quelli del record della decodifica del light, con origine dell'area visibile pari e dispari; light FITS: nessun record del decoder; classe B) | C-01.b, ADR-08.b | M3.c (C8; decisione 30 del coordinatore, emendamento di C0c) | PIANIFICATO — non eseguito |
| T-M3C-BPM-01 | F-CAL-04, ADR-09.b, D-09.b; C-01.b-bpm §bpm.1, §bpm.6, §bpm.7, §bpm.8, §bpm.9 (rilevazione su sorgenti sintetiche con difetti in posizioni note: solo dark, solo flat, entrambi; mono e CFA, ogni pattern; una coda `disabled`; pixel invalidi nella sorgente; variante diadica e non diadica; artefatto `primary` FITS `BITPIX = 8` riletto, report, chiave; 1, 2, 4 worker e `tile_rows` ∈ {1, 7, altezza}; classe E con tolleranza 0 e B, criterio in §bpm.12) | C-01.b, ADR-09.b | M3.c (C11a) | PIANIFICATO — non eseguito |
| T-M3C-BPM-02 | F-CAL-04, ADR-09.b, D-09.b; C-01.b-bpm §bpm.1, §bpm.2, §bpm.9 (confini delle soglie per le quattro code: uguaglianza non marcata, successore f64 nel verso della coda marcato, `fl` per eccesso marcato e per difetto non marcato; invarianza per `x ↦ 2x` e `x ↦ x + 2^k`; soglia `1` ammessa, predecessore f64 di 1, assente, NaN, `+Inf` → stop; entrambe `disabled`; soglia di una sorgente non dichiarata; classe B, codici di §bpm.10, nessun nodo) | C-01.b, ADR-09.b | M3.c (C11a) | PIANIFICATO — non eseguito |
| T-M3C-BPM-03 | F-CAL-04; C-01.b-bpm §bpm.2, §bpm.7 (bordi e geometria: difetti negli angoli e sui bordi, larghezza e altezza dispari, quattro offset CFA; due sorgenti incompatibili campo per campo, campo richiesto assente, decoder misto e strutturale diverso → `bpm.mismatch.<campo>`, `bpm.metadata.<campo>`, `bpm.decoder_state_mixed`, `bpm.decoder_state_mismatch.<campo>`, nessun nodo; classe B) | C-01.b | M3.c (C11a) | PIANIFICATO — non eseguito |
| T-M3C-BPM-04 | F-CAL-04, ADR-09.b, D-09.b; C-01.b-bpm §bpm.2, §bpm.6, §bpm.9, §bpm.10 ((a) casi degeneri → `bpm.channel_empty`, `bpm.scale_zero`, `bpm.statistic_nonfinite` prima dei task, codici di nodo, avvisi `bpm_single_frame`, `bpm_frame_count_unknown`; (b) fixture a statistiche fissate, `K` realizzazioni: `U_alto`, `U_basso`, `R_alto`, `R_basso` nell'intervallo binomiale esatto bilaterale al livello `α/m`, `α = 10⁻³`, `m = 4`; classe S come controllo di coerenza; parametri nel protocollo C1 versione 2) | C-01.b, ADR-09.b | M3.c (C11a) | PIANIFICATO — non eseguito |
| T-M3C-BPM-05 | F-CAL-04; C-01.b-bpm §bpm.7, §bpm.10, ADR-03.b §b.19 (calibrazione `.b` con mappa del prodotto ed esterna, mono e CFA, con flat e con `flat.none`, residenza intera e a blocchi: maschera di uscita = unione esatta dell'oracle; sui pixel marcati bit 3, campione e varianza NaN; su ogni pixel con `β = 0` uscita bit-identica a quella senza mappa, `N` invariata; FITS riletto; `map_pixels`, `map_only_pixels`, `pixels_with_bit`, `invalid_pixels`; mappa esterna con valore 2, NaN, HDU `VARIANCE` → `bpm.value`, `bpm.map_invalid_pixel`, `bpm.map_variance`; avviso `bpm_map_majority` con `map_pixels > ⌊N_c/2⌋`; classe B) | C-01.b, ADR-03.b | M3.c (C11b) | PIANIFICATO — non eseguito |
| T-M3C-BPM-06 | F-CAL-04, P-LOST, NC-21; C-01.b-bpm §bpm.7, §bpm.10, ADR-16.b §b.8 (mappa incompatibile col light alla creazione del nodo, campo per campo, decoder misto e strutturale diverso, slot su ricetta `.a` → codici di §bpm.7, nessun nodo; dopo la selezione file rimosso, byte cambiato, nodo della mappa assente, slot non `current`, artefatto diverso → righe della mappa di §b.8, `predicate = P-LOST`, `prerequisite = bad_pixel_map.<oggetto>`, 0 uscite, 0 nodi nuovi, nessuna voce `omitted`; il ruolo `bad_pixel_map` entra in T-M3BASE-11; classe B) | C-01.b, ADR-16.b | M3.c (C11b) | PIANIFICATO — non eseguito |
| T-M3C-REAL-01 | F-CAL-02.b, NFR-TEST-02, T-CAL-08 (parte M3.c); PUB-LFC-01 (righe DFB ottenibili per sottoinsiemi di candidati e omissioni `user_omitted` sulla riga 111; ledger, report, `light_offset`, coerenza dei pixel invalidi, senza verità sui valori; L12 A) | C-01.b, ADR-16.b | M3.c (C13) | PIANIFICATO — non eseguito |
| T-FBK-01 (parte M3.c) | NFR-FBK-01, NC-21 (`plans/M3c.md` §9 punto 5: ogni guasto iniettato sul percorso del prodotto, nessun percorso alternativo): T-M3A-CAL-05 (righe di ADR-16.b §b.8), T-M3A-CAL-06 rieseguito sul nodo (flat `unknown` selezionato), T-M3C-BPM-06 (mappa cambiata), T-M3C-SETTLE-01 (`settle()` fallito, con la chiusura del job fallita: job `running`, nessun artefatto nuovo del nodo; controllo di T-M3C-SETTLE-02, ritirato, assorbito in SETTLE-01) | ADR-16.b, BASE | M3.c (C3, C7, C11b, C12) | PIANIFICATO — non eseguito |

## M3.d: test pianificati

Contiene gli ID nuovi di `plans/M3d.md` §7 che nessun contratto definisce (unità D0a) più la quota di T-FBK-01 della slice. Criteri, classi, oracle e margini delle soglie P: `docs/contracts/C-03-debayer.md` §9 e §12 (D0b); seed, parametri delle fixture e valori numerici delle soglie: protocollo `docs/evidence/M3d-protocollo.md` (D1). Gli ID `T-M3A-TYP-04…06`, `T-M3A-TYP-16` (casi con `demosaic`) e `T-M3C-VAR-05` restano nelle loro sezioni M3.entry. Le righe `PIANIFICATO` non sono eseguite.

| ID | Requisito o gate | Contratto | Unità | Stato |
|---|---|---|---|---|
| T-M3D-KER-01 | F-CAL-08, C-03 campo 9, ADR-09.b §b.5; valori del kernel contro l'oracle razionale (valori f32 della CFA come razionali esatti): quattro pattern × quattro offset; segnali che il metodo riproduce per costruzione (zero); offset costanti per posizione del periodo; campioni CFA negativi con uscita negativa attesa e, se il metodo ha pesi negativi, uscita negativa da ingressi positivi (mutazione «clamp a 0» rilevata); metadati d'uscita (unità, fase, linearità dell'ingresso; nessun guadagno di canale); scalare e `ASTRO_TEST_SIMD=avx2` sulle stesse attese; classe E (0 o regola I + ½ ulp f32); rappresentabilità dei campioni (subnormale in conversione, underflow con ingresso f64, overflow con `Σ|w| > 1`) → `result_nonfinite`; criterio in `docs/contracts/C-03-debayer.md` §12 | C-03, ADR-09.b | M3.d (D6) | PIANIFICATO — non eseguito |
| T-M3D-VAR-01 | F-CAL-08; ADR-03.b §b.3 (varianza dei campioni), ADR-17.b §b.1: varianza dei campioni misurati (copiata, bit-identica) e interpolati (`Σ w² v`) con varianze distinte per pixel e pesi negativi; ingresso senza varianza: uscita senza varianza, senza `variance_scope` né blocco, `variance.absent`; classe E; rappresentabilità della varianza (somma o prodotto che va a zero o subnormale) → `result_nonfinite`; varianza non finita non costruibile (`Σ w² ≤ 1`); criterio in `docs/contracts/C-03-debayer.md` §12 | C-03, ADR-03.b, ADR-17.b | M3.d (D6) | PIANIFICATO — non eseguito |
| T-M3D-MSK-01 | F-CAL-08; ADR-03.b §b.6: unione dei bit sul supporto, bit 9 sul bordo, piano misurato valido con vicini invalidi, saturi, NaN su campione e varianza; casi degeneri (larghezza o altezza minori del supporto, 1×N, N×1, dimensioni dispari); classe B; N×1 e 1×N in larghezza×altezza; criterio in `docs/contracts/C-03-debayer.md` §12 | C-03, ADR-03.b | M3.d (D6) | PIANIFICATO — non eseguito |
| T-M3D-ROW-01 | F-CAL-08; ADR-17.b §b.1 (righe): tipo «riga» con identità (sorgente nel DAG, piano, x, y) in base 0, sorgente da nodo padre e da file, ordine canonico, nessun duplicato; campione d'uscita invalido (NaN, bit 9) → `invalid_input`; righe del prodotto contro quelle ricavate dalla tabella di C-03; segnale `Σ ρ x`; mutazione delle righe a segnale invariato rilevata; classi B ed E; `source` vuota → `demosaic.row_source`, ingresso non `cfa` → `demosaic.layout`; criterio in `docs/contracts/C-03-debayer.md` §12 | C-03, ADR-17.b | M3.d (D6) | PIANIFICATO — non eseguito |
| T-M3D-MET-01 | F-CAL-08, C-03 campo 9, ADR-09.b §b.3; errore colore, aliasing, risoluzione e artefatti sulle fixture del gate: metrica sull'uscita del prodotto uguale alla stessa metrica sull'uscita dell'oracle E entro la tolleranza a intervalli di D1 ed entro la soglia P preregistrata; classi E e P; compresi il massimo dell'errore `E^∞_c` e l'aliasing di luminanza per banda `A^Y_b` su `zp`; soglie P sulla metrica dell'oracle del metodo nominato; criterio in `docs/contracts/C-03-debayer.md` §12 | C-03, ADR-09.b | M3.d (D9) | PIANIFICATO — non eseguito |
| T-M3D-ADM-01 | F-CAL-08, C-03 campo 2; ADR-03.b §b.14 (riga `demosaic`), ADR-17.b §b.8: ammissione dell'ingresso (fase `raw` e `prestacked`, linearità `nonlinear` e `unknown`, `marginal`, varianza con portata assente, coverage in ingresso, master al posto del light, limiti radiometrici), 0 calcoli del kernel in ogni stop; classe B; ordine dei controlli (coppie di condizioni false, primo codice) e contesto di `demosaic.unmarked_saturation`; criterio in `docs/contracts/C-03-debayer.md` §12 | C-03, ADR-03.b | M3.d (D7) | PIANIFICATO — non eseguito |
| T-M3D-PAT-01 | F-CAL-08, C-03 campo 2; pattern: `cfa` assente, layout `mono`, `rgb`, `multi_plane`; crop incoerente; orientamento (`ROWORDER`, `flip` del decoder); 0 calcoli negli stop; classe B; criterio in `docs/contracts/C-03-debayer.md` §12 | C-03 | M3.d (D7) | PIANIFICATO — non eseguito |
| T-M3D-JOB-01 | F-CAL-08; BASE §3 (voce del debayer nella suite di conformità: FP, cancel, budget, input corrotto, nessun artefatto su errore); light FITS con `BAYERPAT`, `XBAYROFF`, `YBAYROFF`, `saturation_adu` e parametro dei limiti radiometrici → RGB scritto e riletto senza quelle card e senza `fits.cfa_planes`; classe B; criterio in `docs/contracts/C-03-debayer.md` §12 | C-03, BASE | M3.d (D7) | PIANIFICATO — non eseguito |
| T-M3D-MEM-01 | F-CAL-08, F-RES-03; ADR-06, «Estensione M3.d» (piano del job del debayer, casi da-dk; minimo − 1 → stop prima di ogni prenotazione, minimo → termina), residenza intera e a blocchi; classe B; criterio in `docs/contracts/C-03-debayer.md` §12 | ADR-06 | M3.d (D7, D8) | PIANIFICATO — non eseguito |
| T-M3D-BLK-01 | F-CAL-08; ADR-06, «Estensione M3.d» (regola dell'alone): invarianza bit a bit a residenza, `tile_rows` e worker; riapertura con stessa chiave e artefatto; classe B; criterio in `docs/contracts/C-03-debayer.md` §12 | C-03, ADR-06 | M3.d (D8) | PIANIFICATO — non eseguito |
| T-M3D-REP-01 | F-CAL-08, NFR-REP-01; report e provenance: pattern, offset, metodo, versione, `variance_propagation`, conteggi per piano e bit, ricetta a monte; classe B; criterio in `docs/contracts/C-03-debayer.md` §12 | C-03 | M3.d (D8) | PIANIFICATO — non eseguito |
| T-M3D-E2E-01 | F-CAL-08; catena con ricetta 000 e completa, dall'analisi all'RGB, contro l'oracle con la tolleranza composta di D1; classi E e B; criterio in `docs/contracts/C-03-debayer.md` §12 | C-03, C-01.b, ADR-16.b | M3.d (D10) | PIANIFICATO — non eseguito |
| T-M3D-FBK-01 | F-CAL-08, NFR-FBK-01, NC-21; nessun passthrough dopo errore (calibrazione o debayer falliti), resume identico o rifiutato; classe B; criterio in `docs/contracts/C-03-debayer.md` §12 | C-03, ADR-16.b | M3.d (D10) | PIANIFICATO — non eseguito |
| T-M3D-REAL-01 | F-CAL-08, NFR-TEST-02; PUB-CFA-01: coerenza senza verità; classe R; criterio in `docs/contracts/C-03-debayer.md` §12 | C-03 | M3.d (D11) | PIANIFICATO — non eseguito |
| T-M3D-XT-01 | F-CAL-08; X-Trans e pattern non Bayer fermati prima del debayer, rinvio dichiarato; classe B; criterio in `docs/contracts/C-03-debayer.md` §12 | C-03 | M3.d (D11) | PIANIFICATO — non eseguito |
| T-FBK-01 (parte M3.d) | NFR-FBK-01, NC-21 (`plans/M3d.md` §9 punto 5: ogni guasto iniettato sul percorso del prodotto, nessun percorso alternativo): T-M3D-FBK-01, T-M3D-ADM-01, T-M3D-PAT-01 | C-03, BASE | M3.d (D7, D10) | PIANIFICATO — non eseguito |
