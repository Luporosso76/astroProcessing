# ExecPlan M3.f: registrazione per triangoli, stima robusta, modello dai residui, ambiguità

Stato: **PLANNED** (bozza per il coordinatore). Convenzione: `PLANS.md`. Piano madre: `plans/M3.md` (riga 80 della slice M3.f, riga 106 per fixture e dati, riga 129 per PUB-REG-01, «Base comune» righe 39-45, «Questioni aperte» righe 47-52). Modello di formato: `plans/M3b.md` e la bozza di M3.c. Lacune e domande: `docs/decisions/M3f-lacune.md` (L1…L14, tutte decise dal coordinatore: L2, L11, L14 prima, le altre al punto 75 di `docs/decisions/M3-interfacce.md`, citate qui come «punto N»; registrate in F0a). Punti applicati: 4, 5, 7, 8, 9, 10, 11, 13, 14, 18, 24, 26, 28, 32, 34, 36, 45, 47 (a), 52, 61 (a), (c), (d), 63 (a), (d), 64, 65 (a), 72, 73, 74, 75. Unità F0a scritta (solo documenti), in attesa di review. Riconciliazione delle interfacce con le decisioni e con le richieste delle altre slice: `docs/decisions/M3f-lacune.md`, sezione «Riconciliazione delle interfacce».

## 1. Ambito

Perimetro dal registro (`python3 -S tools/trace.py ids --stage M3.f`): **F-REG-02** e la consegna **M3.f**. Contratto della slice: **C-05** (stadio M3.entry, registro riga 3434; `C-05 decided_by ADR-09.b`, riga 4118), che non esiste in `docs/contracts/` ed è quindi la prima unità, prima di ogni codice (F0b). Testo normativo nel piano attivo `ASTRO_POSTPROCESSING_PLAN_v2.2.1.md`:

- F-REG-02 (riga 1854): registra con stelle corrispondenti, outlier rejection, fit della trasformazione ed errori residui; trasformazioni sintetiche note recuperate entro tolleranza; il report mostra match e residui; una soluzione ambigua non viene pubblicata come valida.
- C-05, §10.6 (righe 1421-1437), undici campi: trasformazione `T` che minimizza un residuo robusto; liste di stelle in coordinate pixel, frame compatibili per campo e filtro; alternative «triangoli, RANSAC, correlazione di fase», modello scelto con i residui e non con la complessità; fit in f64, RMS e percentile, condizionamento, covarianza geometrica distinta da quella fotometrica; seed RANSAC fisso, tie-breaking, ordine dei match; fixture con trasformazioni note, outlier, rumore e distorsione; nessuna soluzione, ambiguità o pochi match → blocco del ramo dipendente.
- ADR-09.b §b.2, riga f (`docs/contracts/ADR-09-algoritmi.md` riga 39): formulazione P0 fissata (testo prima di F0a; la riga e la riga C-05 di §b.4 sono emendate in F0a con `s²(AᵀWA)⁻¹`, SplitMix64 e il criterio per realizzazione), «corrispondenze per triangoli e stima robusta con seed fisso, poi rifit ai minimi quadrati in f64 sugli inlier, con covarianza dei parametri `σ² (AᵀA)⁻¹`; modello da una lista annidata dichiarata con un criterio sui residui fissato in C-05; soluzione ambigua non pubblicata». §b.4, riga C-05 (riga 125): classi delle soglie.
- T-REG-02 (riga 2345; `docs/test-matrix.md` riga 20): parametri recuperati entro tolleranza; ambiguità rifiutata.
- Uscita §21.5 (riga 2688): T-REG-02; soluzione ambigua non pubblicata.

Dentro: contratto C-05; selezione deterministica delle stelle e corrispondenze per invarianti dei triangoli; stima robusta con seed e generatore specificato nel contratto; rifit ai minimi quadrati pesati con covarianza dei parametri; scelta del modello da una lista annidata con test sui residui; criteri e stop di ambiguità, falsa soluzione, pochi match, condizionamento, modello inadeguato; artefatto della trasformazione con covarianza, suo lettore, e report; nodo e job registrati nella suite di conformità; fixture `FIX-SYN-WARP-01` (liste, oracle, immagini); dato reale PUB-REG-01 (acquisito, punto 13 delle decisioni del coordinatore). Non dentro: la dichiarazione del formato `json` nel confine degli input, che fa una sola unità di base di M3.e, `E4j` (deciso dal coordinatore, punti 14 e 26); M3.f la riusa.

Fuori: trasferimento di maschere, coverage, bordi e WCS (M3.g, F-REG-03, G-WCS); propagazione dell'incertezza geometrica nei piani di varianza (non propagata per ADR-17.b §b.5 riga 258, limite quantificato da T-M3C-VAR-10 in M3.g); modelli con distorsione, prospettiva, modelli multipli (F-REG-05, P1, M6.a); correlazione di fase (non P0, ADR-09.b §b.1); solver assistito (C-18, M3.p); registrazione su nucleo cometario (F-REG-07, M9); sessioni multiple (F-REG-06, M6.f); selezione dei frame per lo stack (M3.h); presentazione di stelle e match (GUI, M4); GPU (M7). Elenco con gli ID che li verificano in §11.

## 2. Prerequisiti e dipendenze reali

- **Gate M3.e DONE**: non ancora (M3.b in chiusura e M3.c in bozza secondo `STATO.md`; M3.d ed M3.e senza piano committato). D.6: `M3.f requires_all M3.e` (riga 4245), `M3.f requires_all F-REG-02` (riga 4246); `F-REG-02 requires_all F-REG-01` e `C-05` (righe 3743, 3744); `F-REG-02 verified_by T-REG-02` (riga 3756). Nessuna unità di codice di prodotto di M3.f che chiama codice di M3.e si fonde prima del ff del Gate M3.e (deciso dal coordinatore, punti 10 e 18): F5 (modulo `EQ`), F4 (chiama F5), F6 e F7 (formato `json` di `E4j`), quindi F8, F9, F10. Letta per unità (punto 47 a), F3 non chiama codice delle slice precedenti (tipi propri in `registration.hpp`, nessuna lettura della lista né del QR) e si fonde dopo F0b, F2c e la propria review, senza attendere il Gate M3.e; il Gate M3.f si chiude comunque solo dopo il Gate M3.e. Possono partire prima, perché testo, strumenti o solo test: F0a, F0b, F0c, F1, F2a, F2c, F2b (dopo la fixture di M3.e), e i test rossi di F4, F5 (§6); i test rossi restano nel ramo della loro unità e si fondono solo insieme al codice che li rende verdi (punto 34).
- **Codice di M3.e da cui dipende il codice di M3.f** (oltre alla lista di stelle): l'unità **`E4j`** di M3.e, che dichiara il formato `json` nel confine degli input con il suo lettore verificato, il generatore della suite T-M3BASE-20/21 e il fuzz (punto 14), e serve a F7 per il ruolo delle liste e a F6 per il lettore di `astro.registration.v1`; l'unità **`EQ`** di M3.e, modulo condiviso del QR di Householder con pivoting (punto 11), che serve a F5 anche per il condizionamento: `EQ` espone il fattore `R`, la permutazione e `κ_1(R) = ‖R‖_1 ‖R⁻¹‖_1` come sola implementazione per i consumatori che si fermano per condizionamento (offerta del piano M3.e riconciliato, EQ e §7.1, prova T-M3E-QR-01). Nomi delle unità fissati dal coordinatore (punto 26).
- **Ordine sui file condivisi fra slice** (punti 36 e 45): l'ordine dei gate secondo `tools/trace.py prereqs` (`prereqs M3.f`: M3.a…M3.e). Gli emendamenti di M3.f ad ADR-06 (estensione «piano del job della registrazione»), ADR-09.b (riga f, riga C-05 di §b.4), ADR-05 (riga `seed`), `plans/M3.md` (riga 106) e `docs/test-matrix.md`, e la voce in `job_types.cpp`, partono dal testo lasciato da M3.c, M3.d ed M3.e (E0a); M3.g e le slice seguenti partono dal testo di M3.f. Per le tabelle ordinate dei testi condivisi (ADR-06 compreso) la catena comprende M3.e e M3.f (punto 65 a): G0a di M3.g e H0 di M3.h partono dal testo lasciato da F0a (estensione di ADR-06) e da quello di F0b per ciò che esso aggiunge.
- **Prerequisiti nel registro dentro M3** (chiusura di `prereqs M3.f` intersecata con lo stadio M3, calcolata con le funzioni di `tools/trace.py`): F-IO-02, 03, 04, 08; F-CAL-01.b, 02.b, 03.b, 04, 06.b, 08; F-REG-01; NFR-LIC-01.d; ADR-03.b, 08.b, 09.b, 16.b, 17.b; C-01.b, 02.b, 03, 04, 05; D-09.b, D-16, D-17.b; G-CAL; M3.a…M3.e. Sono le righe della mappa `tests/trace/M3f.tsv` (§9).
- **Contratti letti**: §10.5 (C-04) e §10.6 (C-05) del piano; ADR-09.b §b.1-§b.4, §b.7-§b.9; ADR-17.b §b.5 e T-M3C-VAR-10 (`ADR-17-varianza.md` righe 246-258, 407); ADR-05 «Nodo» (riga 58: `seed`); BASE-confini §1, §2.5 (emendamento L1, righe 157-179), §3.1-§3.3, OB-20 (righe 254-257); D-08 §2 (riga 27) e §4; `docs/datasets/PUB-REG-01.md`; `docs/licenses.md` riga 15 (Eigen). Ricerca dei termini «registraz», «triangol», «ransac», «C-05», «F-REG-02», «T-REG-02», «M3.f», «seed» in `docs/contracts/` e `docs/decisions/`: nessun testo oltre a quelli citati.
- **Codice su cui poggia** (albero `2f4d34e`, `codegraph explore` e `codegraph impact` dal checkout principale): nessun simbolo di stelle o registrazione in `src/core`. Esistono: `node_spec` con campo `seed` (`node.hpp:40-75`); registro dei tipi `registered_job_types` (`job_types.cpp:177`, voce `job_type_entry` in `job_types.hpp:58-72`, con `role_formats` per ruolo); dichiarazioni di formato `input_formats()` (`input_format.cpp:18`: solo FITS e RAW); artefatti JSON canonici con ruolo pubblicati da `write_files` (es. `calibration_job.cpp:320-324`); `ecmascript_number` (`json.hpp:63`) per f64 in andata e ritorno esatti. Eigen non è in `third_party/` né collegata (`docs/licenses.md` riga 15: «non ancora collegata»).
- **`codegraph impact`** (checkout principale): `registered_job_types` → 18 simboli, test `test_conformance`, `test_conformance_gaps`, `test_conformance_format`, `conformance_network`, `test_raw_import`, `raw_import_run`, `test_raw_import_record`; `input_formats` → 24 simboli, test `test_conformance_format`, `test_hash`, `test_recovery`, `test_input_paths`, più `add_input` (`sqlite_dag_store.cpp:520`) e `import_batch` (`batch_classification.cpp:160`); `read_verified_input` → 66 simboli (calibrazione, master, RAW, `test_simd`, `test_recovery`). F7 tocca il primo; il secondo non lo tocca M3.f, perché il formato `json` lo dichiara M3.e (punto 14), ma `test_conformance_format` e `test_input_paths` si rieseguono al gate. Ogni unità rilancia `codegraph impact` sui propri simboli prima del codice.

## 3. Interfacce attese dalle slice precedenti e offerte alle successive

Le slice c, d, e non hanno codice: le interfacce sotto sono assunzioni da riconciliare fra i piani. Ognuna rimanda alla lacuna che la chiude.

**Attese da M3.e (F-REG-01, C-04).**

| Oggetto | Assunzione | Lacuna |
|---|---|---|
| Lista di stelle | Un artefatto per frame, pubblicato da un nodo di detection, con: per stella identificativo stabile, flusso, flag; per le stelle misurate `x`, `y` in f64 e covarianza 2×2 del centroide dal fit (C-04 campo 6); `x`, `y` e covarianza **assenti** per le stelle con flag `saturated` (M3e-lacune L7-A, nel worktree `m3e-plan`); SNR che può mancare con motivo (punto 7: M3.f non lo usa); ordine deterministico (C-04 campo 8). Flag di M3.e: `saturated`, `edge`, `overlapped`, `fit_failed` con motivo (la stella con fit non convergente resta nella lista senza parametri; piano M3.e riconciliato, E9 e §7.1, riga «e → M3.f, M3.p, M3.q»); F3 esclude tutte e quattro, e dichiara l'esclusione delle sovrapposte (blend non separati, C-04 senza deblend; rilevante per NGC 2808) | L1 |
| Metadati della lista | Digest e chiave del nodo dell'immagine sorgente, convenzione delle coordinate (base 0, centro del pixel sugli interi, immagine dopo il crop, punto 4), versione dello schema, parametri della detection; geometria del frame (larghezza, altezza, `roi` del crop), filtro e binning, che servono al preflight di F7 (L9): offerti dal piano M3.e riconciliato (E9, §7.1), richiesta di L1 e L9 accolta | L1, L9 |
| Lista vuota | Mai pubblicata: «nessuna stella → errore, non lista vuota» (`plans/M3.md` riga 105) | — |
| Formato su disco | JSON canonico `astro.stars.v1`; la dichiarazione di formato `json` nel confine (BASE §2.5, `input_formats()`) la aggiunge M3.e (deciso dal coordinatore, punti 8 e 14) | — |
| Score per frame | Serve all'analisi che propone il frame di riferimento (massimo, pareggio per digest crescente; esito nel parametro `analysis`, mai un default: L8 decisa); il piano M3.e riconciliato (§7.1, riga «e → M3.f, M3.h») elenca M3.f fra i consumatori dello scoring per frame; un frame con score assente resta fuori dalla proposta | L8 |
| Fixture | `FIX-SYN-STARS-01` (Gaussiana e Moffat integrate sul pixel) riusabile da F2b senza codice del prodotto; immagini che soddisfano le precondizioni d'ingresso della detection di M3.e: fase `calibrated`, `lin = linear`, `variance` presente con `variance_scope = independent`, maschera, `measure`, saturazione valutata (punto 15), passaggio `linear_ancestor_required` → `require_measure_ready` (piano M3.e, §2 «Confini condivisi» ed E4) | — |
| Dato reale | PUB-REG-01 acquisito (punto 13; record `docs/datasets/PUB-REG-01.md` nel checkout principale) | L13 |
| Codice condiviso | Unità `E4j` (formato `json`, punto 14) ed `EQ` (modulo del QR, punto 11) di M3.e, nomi del punto 26; da `EQ` anche fattore `R`, permutazione e `κ_1(R)` per il condizionamento di F5 | L3, L12 |

**Attese da M3.c e M3.d.** Il codice del prodotto non le chiama; l'unica dipendenza diretta è F2b (solo test), che usa la funzione di serializzazione del report della `.b` di C6 di M3.c (punto 61 (d)). Per F9 e F10 la catena immagine → detection passa da calibrazione (`.b`, M3.c) e, per CFA, dal percorso che C-04 dichiara; la geometria del frame (griglia `(x, y)` di C-01.b C7.1, crop dichiarato in M3.a) è quella su cui M3.e misura i centroidi.

**Offerte a M3.g (F-REG-03, C-06, G-WCS).**

| Oggetto | Contenuto offerto | Lacuna |
|---|---|---|
| Artefatto della trasformazione | JSON canonico `astro.registration.v1`: modello scelto fra {traslazione ⊂ similitudine ⊂ affine} (punto 5), `parity` (`direct` o `mirrored`) con la definizione `x_frame = T(F x_ref)`, `F = diag(1, −1)` per `mirrored` e identità per `direct` (il consumatore applica `T∘F`, base 0), parametri f64 di `T`, covarianza `p×p` nella forma `s²(AᵀWA)⁻¹` che l'artefatto dichiara (punto 26), nessun campo di stato (punto 26), direzione `x_frame = T(x_ref)` (cioè `T_out_to_in` di §8.6 con la griglia del riferimento come uscita, punto 5), convenzione delle coordinate (base 0, punto 4), geometrie dei due frame, identità (chiavi) delle due liste e delle immagini sorgente. Il supporto del fit (inviluppo degli inlier) va nel report, non nell'artefatto: nessun consumatore in M3.g | L2 (deciso, punti 4 e 5) |
| Lettore | Funzione di lettura di F6 con verifica di formato e versione, `ecmascript_number` per i f64, sopra il lettore `json` verificato dell'unità `E4j` di M3.e (punti 14 e 26); M3.g la riusa per l'ingresso del job di warp (G11) senza scriverne una propria e dichiara la dipendenza: richiesta accolta nel piano M3.g riconciliato (punto 52) | — |
| Tipo della trasformazione nella fixture | Il tipo della trasformazione vera di `FIX-SYN-WARP-01` (modello della lista P0, parametri, direzione `x_frame = T(x_ref)`, base 0), in `tests/fixtures/syn_warp.hpp` di F2a, solo codice di test e senza codice del prodotto, riusabile dalle fixture di M3.g (G3a; richiesta del piano M3.g riconciliato, «Interfacce», Da M3.f) | — |
| Covarianza geometrica | Per T-M3C-VAR-10 (parametri estratti dalla covarianza di C-05) | L4, L5 |
| Esito negativo | Nessun artefatto: il nodo di warp a valle si ferma come dipendente (ADR-05, `requires`), mai un'identità sostitutiva | — |

Punti con il piano M3.g (riconciliato: «Interfacce attese dalle slice precedenti», Da M3.f, G11 e L5 di `M3g-lacune.md`), decisi dal coordinatore: (1) M3.g legge la covarianza pubblicata nella forma che l'artefatto dichiara, `s²(AᵀWA)⁻¹`, senza ricalcolarla (punto 26); (2) modelli: punto 5 (euclidea e omografia rinviate a F-REG-05); (3) l'artefatto non ha un campo di stato: con esito negativo M3.f non pubblica nulla e l'assenza dell'artefatto ferma i nodi dipendenti (punto 26, ADR-05); (4) supporto del fit senza consumatore in M3.g: resta nel report. Il piano M3.g riconciliato è allineato su (1)-(3); M3.g dice che residui, match e supporto del fit stanno nel report e non nell'artefatto, e che G11 non li legge.

**Offerte a M3.h.** Un frame con registrazione fermata ferma il nodo di stack che lo include; l'esclusione del frame avviene solo con una selezione nuova dichiarata, mai in automatico (coerente con «frame perso dopo la selezione → stop», `plans/M3.md` riga 82). Il frame di riferimento ha la sua trasformazione identità secondo L8.

**Offerte a M3.p (C-18).** Le funzioni pure di F3, F4, F5 (invarianti, stima robusta, rifit con covarianza, scelta del modello) sono riusabili senza modifiche; se C-18 le usa lo decide il suo contratto (§10.6, riga 1437: il solver non è una variante di C-05). Il piano M3.p (§13, riga «M3.f (C-05)») non ne fa un'interfaccia obbligatoria. Gli invarianti dei triangoli (F3) sono offerti in particolare a PU6 di M3.p: se L4 di M3.p sceglie i triangoli, riusa la funzione pura di F3 invece di una seconda implementazione.

**Offerte a M3.q.** La funzione pura `register_star_lists` di F6 (modelli P0 del punto 5, `x_frame = T(x_ref)`, base 0), riusata da Q13 del piano M3.q per il resampling dei frame SDSS g, r, i del test sul dato reale (richiesta del piano M3.q, §13, riga «M3.f»). La funzione lavora sulle liste in memoria e non controlla filtro né geometria: la compatibilità di L9 (filtri diversi solo con `cross_filter = true` dichiarato) è del preflight del job di F7; un chiamante diretto fra filtri diversi, come Q13, dichiara l'accoppiamento fra filtri nel proprio record.

**Offerte a M3.r e M3.s.** Report della registrazione (NFR-REP-01, riga 2002) per l'Advisor («Advisor confronta residui», riga 556) e per il manifest dell'export.

## 4. Deliverable

- Codice (nomi indicativi, la scelta è dell'autore): tipi e funzioni pure `src/core/include/astro/registration.hpp`, `src/core/registration_triangles.cpp` (F3), `src/core/registration_robust.cpp` (F4: stima robusta, ambiguità e ciclo di riselezione), `src/core/include/astro/registration_fit.hpp` (con tipi d'ingresso propri: array di punti e di covarianze), `src/core/registration_fit.cpp` (F5), `src/core/registration.cpp`, `src/core/registration_artifact.cpp`, `src/core/registration_report.cpp` (F6), `src/core/registration_job.cpp` e la voce in `src/core/job_types.cpp` (F7).
- Documenti: decisioni L1…L14 in `docs/decisions/M3f-lacune.md`; contratto `docs/contracts/C-05-registrazione.md`; estensione «piano del job della registrazione» di ADR-06 (scritta in F0a); emendamenti di ADR-09.b (riga f e riga C-05 di §b.4, secondo L4 e L6), di ADR-05 (riga `seed`, secondo L6) e di `plans/M3.md` (riga 106); script dei conti `tools/m3f_conti.py`; nessun emendamento di BASE §2.5 (il formato `json` lo dichiara M3.e, punto 14); protocollo `docs/evidence/M3f-protocollo.md`.
- Mappa di tracciabilità `tests/trace/M3f.tsv` (scheletro in F0a, prima unità di documenti, con tutte le righe di §9; righe dei test aggiunte da ogni unità; verifica al gate con i due comandi del punto 32, §12 punto 7) e la voce `M3.f` nel ciclo delle mappe di `tools/check.sh` (riga 150), passo meccanico separato F0c (punto 9).
- Test: fixture `tests/fixtures/syn_warp.hpp` (liste, F2a), `tests/fixtures/syn_warp_oracle.hpp` (oracle razionale e variante a margine dichiarato, F2c) e `tests/fixtures/syn_warp_images.hpp` (immagini, F2b), `tests/unit/test_registration_*.cpp`.
- Evidenza: `docs/evidence/M3f-F<n>.md` per unità, `docs/evidence/M3-f.md` per il gate; `docs/test-matrix.md` (ID nuovi, riga «T-FBK-01 (parte M3.f)», riga T-REG-02 secondo L10) e `STATO.md` aggiornati.

## 5. Metodo per ogni unità

Contratto letto; test scritti da un agente diverso dall'autore del codice e visti fallire; `codegraph impact`; codice; `tools/check.sh` (a passi se oltre 600 s) e `tools/mutate.sh`; review con `tools/review.sh M3f-F<n>-roundN` (Argon; tetto 2 giri); senza quota di Argon, Agent `oh-my-claudecode:code-reviewer` su Opus in contesto separato col prompt `tools/review-template.md`, artefatto in `.omc/artifacts/ask/`; record. Deleghe come Agent sull'abbonamento col modello di `tools/model-routing.tsv` (`STATO.md`). Le soglie non si allentano dopo una misura. Test statistici in esecuzione seriale, al 70% di CPU e RAM, temporanei in `tmp/`.

## 6. Unità (ordine topologico)

Ordine: **F0a → {F0b, F0c} → {F1, F2a} → {F2c, F2b}** (testo, strumenti e solo test, anche prima del Gate M3.e; F2b dopo che M3.e ha committato `FIX-SYN-STARS-01` e dopo il ff del Gate M3.c, per C6: punto 63 (a)); **F3** dopo F0b e F2c, codice che non chiama codice di M3.e e si fonde anche prima del Gate M3.e (punto 47 a, §2) → Gate M3.e → **F5 → F4** (dopo F3 e F5) **→ F6 → {F7 ∥ F8} → {F9 ∥ F10} → gate**. Dipendenze di dati: F2b scrive il report della `.b` con la funzione di serializzazione di C6 di M3.c (punto 61 (d)) e lo legge con `E4j`; F2c (oracle) verifica le liste di F2a e ne estrae la variante a margine dichiarato, perché possiede il rifit razionale su `S*` che la definisce; F2b rende le posizioni di F2a; i test di F3, F4, F5 usano l'oracle di F2c. F3 e F5 non si scambiano dati: F5 lavora su tipi d'ingresso propri (array di punti e covarianze in `registration_fit.hpp`) e non include `registration.hpp`. F4 dipende da F3 (lista delle coppie di triangoli) **e da F5**: l'ipotesi del campione, il rifit dentro il ciclo di riselezione e la covarianza della migliore ipotesi, che entra nella distanza di Mahalanobis del criterio di ambiguità (L7-A), vengono dal rifit pesato di F5 su un insieme dato; F4 non ha un risolutore proprio e F5 non seleziona inlier. Consenso con soglia, assegnazione uno a uno e ciclo «consenso → rifit di F5 → riselezione» fino al punto fisso hanno una sola casa, F4 (una sola implementazione della regola su cui poggia l'evento `E` di L4). F6 compone F3, F4, F5; F7 usa F6 e il formato `json` di M3.e (`E4j`, punto 14); F8 lavora sulla pipeline pura di F6 e non ha bisogno del job; F9 passa dal job (F7), dalla detection di M3.e e riesegue casi di F8 (quindi dopo F8); F10 passa dal job e dalla detection.

Parallelismo (il limite è il carico della macchina, CLAUDE.md «Modelli e parallelismo», che sostituisce il limite «due slice attive» per il punto 10; mai due unità sugli stessi file sorgente, un agente per worktree). I test rossi scritti prima del codice restano nel ramo della loro unità e si fondono solo insieme al codice che li rende verdi (punto 34):

| Fase | Unità attive | File che si toccano | Test che partono prima del codice |
|---|---|---|---|
| 0 (prima del Gate M3.e) | F0a; poi F0b e F0c; poi F1, F2a; poi F2c; F3 dopo F0b e F2c (punto 47 a); F2b dopo il ff del Gate M3.c (C6, punto 63 (a)) e dopo `FIX-SYN-STARS-01` | `docs/`, `tests/trace/M3f.tsv` (F0a), riga di `tools/check.sh` (F0c); `tests/fixtures/syn_warp*.hpp`; `registration.hpp`, `registration_triangles.cpp` (F3) | test rossi di F3 e F5 sulle interfacce di C-05 (`registration.hpp` per F3, `registration_fit.hpp` con i suoi tipi propri per F5), contro l'oracle di F2c |
| 1 (dopo il ff del Gate M3.e) | F5 | `registration_fit.hpp`, `registration_fit.cpp` | test di F4 appena `registration.hpp` e `registration_fit.hpp` sono committati |
| 2 | F4 (dopo F3 e F5) | `registration_robust.cpp` | test di F6 (interfacce di F3, F4, F5 committate) |
| 3 | F6 | `registration.cpp`, `registration_artifact.cpp`, `registration_report.cpp` | test di F7 e F8 |
| 4 | F7, F8 | `registration_job.cpp`, `job_types.cpp`; solo test (`test_registration_mc.cpp`) | test di F9 e F10 appena l'interfaccia del job è committata |
| 5 | F9 (dopo F7 e F8), F10 | solo test (`test_registration_e2e.cpp`, `test_registration_real.cpp`) e record | — |

Regola dell'intestazione: `registration.hpp` (tipi comuni) lo scrive F3; F5 dichiara funzioni e tipi d'ingresso propri in `registration_fit.hpp`, che non include `registration.hpp`, così F3 e F5 restano su file distinti e senza dati scambiati; la conversione fra i tipi di F3 e quelli di F5 la fa F4. File condivisi da quasi ogni unità, fuori dalla regola «file distinti»: `src/core/CMakeLists.txt`, `tests/unit/CMakeLists.txt`, `docs/test-matrix.md`, `tests/trace/M3f.tsv`; condiviso con altre slice: `src/core/job_types.cpp` (voci di M3.e e M3.g). Regola di fusione: ogni unità aggiunge solo le proprie righe (sorgenti, eseguibili di test, righe della matrice e dei suoi ID nella mappa, la propria voce del registro), non riordina né modifica quelle altrui; rebase sul ramo aggiornato, conflitto risolto tenendo entrambe le aggiunte, `tools/check.sh --step build` prima del ff.

### Modelli per unità (si legge prima di ogni delega)

| Unità | Test (agente diverso dal codice) | Codice | Motivo |
|---|---|---|---|
| F0a | n/d | n/d | decisioni, emendamenti di solo testo e scheletro della mappa; nessuna riga nel tsv |
| F0b | Opus | Opus | contratto scientifico nuovo (formulazione, campo 9 con classi, test di modello, ambiguità, piano di memoria); revisione separata |
| F0c | n/d | Haiku | passo meccanico: una voce nel ciclo delle mappe di `tools/check.sh` |
| F1 | Opus | Opus | protocollo con potenza da χ² e F non centrali, Clopper–Pearson, Bonferroni, termine dell'evento di selezione |
| F2a | Opus | Opus | generatore delle liste con rumore eteroschedastico, outlier e accoppiamenti errati separati, campi simmetrici |
| F2c | Opus | Opus | oracle in aritmetica razionale (soluzione esatta dei minimi quadrati, covarianza, statistiche dei test annidati, invarianti per intervalli), variante a margine dichiarato, oracle di F3…F8 |
| F2b | Sonnet | Sonnet | rendering con il generatore di M3.e a posizioni trasformate note |
| F3 | Opus | Opus | invarianti, tolleranza propagata dalla covarianza dei centroidi, corrispondenze deterministiche |
| F4 | Opus | Opus | generatore specificato, numero di iterazioni da un bound di probabilità, criterio di ambiguità, ciclo di riselezione fino al punto fisso |
| F5 | Opus | Opus | minimi quadrati pesati, covarianza, test annidati, condizionamento |
| F6 | Sonnet | Sonnet | composizione, artefatto, report, nodo |
| F7 | Sonnet | Sonnet | job, registro, memoria, conformità (come B16) |
| F8 | Opus | Opus | Monte Carlo con criteri S esatti e potenza; solo test |
| F9 | Sonnet | Sonnet | end-to-end e guasti iniettati; solo test |
| F10 | Sonnet | Sonnet | dato reale e record; solo test |

Nelle unità di soli test (F8, F9, F10) la colonna del codice vale per il record e le correzioni dei test. Righe proposte per `tools/model-routing.tsv` (non modificato da questo piano):

```
F0b	opus	opus
F0c	haiku	haiku
F1	opus	opus
F2a	opus	opus
F2c	opus	opus
F2b	sonnet	sonnet
F3	opus	opus
F4	opus	opus
F5	opus	opus
F6	sonnet	sonnet
F7	sonnet	sonnet
F8	opus	opus
F9	sonnet	sonnet
F10	sonnet	sonnet
```

Ricognizione e passi meccanici (build, suite, mutazioni, conteggi): Haiku. I FITS decompressi di PUB-REG-01 esistono già in `data/public/eso-092.D-0449A/fits/` (punto 24): nessuna decompressione. Nessuna acquisizione: PUB-REG-01 è acquisito (deciso dal coordinatore, punto 13).

### F0a. Decisioni ed emendamenti — solo documenti

Stato: scritta, in attesa di review. ID: nessuno nuovo. (1) Decisioni del coordinatore sulle lacune registrate in `docs/decisions/M3f-lacune.md` (righe «DECISA», punto 75; L2, L11, L14 già decise), comprese le due scelte di L4 (modello del ciclo di riselezione (i); forma per realizzazione (b) con soglia a `α/(2m)` e `η = α/(2m)`), con i campi della lista e lo scoring offerti dal piano M3.e riconciliato (L1, L8, L9); i testi con M3.g sono allineati sui quattro punti di §3 (punti 5, 26 e 52). (2) Emendamenti, solo testo, con review: ADR-09.b §b.2 riga f e §b.4 riga C-05 (covarianza pesata e criterio sui residui, L4; unità di campionamento, generatore e iterazioni, L6); ADR-05 riga `seed` («rumore simulato» → «generatore pseudo-casuale», L6); `plans/M3.md` riga 106 (`s²(AᵀWA)⁻¹`, punto 75); ADR-06 «Estensione M3.f: piano del job della registrazione» (modello di memoria con costanti dichiarate e conti riproducibili, casi `fa`…`fr`, T-M3F-MEM-01), che F0b conferma o emenda se C-05 cambia un parametro del modello; righe di `docs/test-matrix.md` (T-REG-02 secondo L10, ID di §8, «T-FBK-01 (parte M3.f)»). Nessun emendamento di BASE §2.5 (punto 14). (3) Scheletro di `tests/trace/M3f.tsv` con tutte le righe di §9 (si carica con `tools/trace.py`), e lo script `tools/m3f_conti.py` (`python3 -S`, uscita non nulla se un valore non coincide) che riproduce le soglie dei criteri S, le iterazioni `N(M)`, il bound di ambiguità e il piano di memoria; lo cita il testo di L4, di L6 e di ADR-06 (punto 74 c). Ogni emendamento parte dal testo lasciato da M3.c, M3.d ed M3.e (punti 36, 45 e 65 a, §2). Nessun codice di prodotto.

### F0c. Voce M3.f nel ciclo delle mappe — passo meccanico

Dopo F0a. Una voce `M3.f:tests/trace/M3f.tsv:trace-check-m3f.txt` nel ciclo di `step_trace` di `tools/check.sh` (riga 150), separata dal contratto (`AGENTS.md`: niente pacchetti di contratti, codice e strumenti insieme). Verifica: `tools/check.sh --step trace` emette il riepilogo dello stadio M3.f (informativo finché `TRACE_STRICT` non è attivo). Diff di una riga, controllato dal coordinatore.

### F0b. Contratto C-05 — solo documenti

Stato: scritta (`docs/contracts/C-05-registrazione.md`), review giro 1 FAIL, correzioni del giro 1 applicate (DI-M3 punti 99, 102), in attesa del giro 2. Emenda ADR-06 «Estensione M3.f» col termine `CAND` (C-05 §8) e aggiunge T-M3F-PAR-01 e T-M3F-LST-01 (C-05 §12); numeri «(V)» controllati da `tools/m3f_conti.py`.

ID: C-05; F-REG-02 (criteri); ADR-09.b §b.4. Scrive `docs/contracts/C-05-registrazione.md`, con clausole marcate regola, fatto o ipotesi come C-02.b:

- i campi 1-11 di §10.1 con la formulazione di ADR-09.b riga f (già emendata in F0a) e le decisioni L1…L13 del punto 75 (L10 per la riga T-REG-02, L13 per la classe R di PUB-REG-01 nel campo 9 con il criterio B di pubblicazione di ogni light; la ricerca di brevetti su corrispondenze per triangoli, stima robusta e generatore SplitMix64 come evidenza, punto 74 a); unità di campionamento della stima robusta, formula delle iterazioni con la sua derivazione, il suo dominio (stop `reg.insufficient_matches` per `M = 0` o `(1 − δ) C(k_ρ,3) ≥ M`) e le ipotesi `ε_t` ed `ε_h` (L6); regola di selezione finale degli inlier (ciclo di riselezione di F4, con tetto) ed evento di selezione `E` dei criteri S (L4); riferimenti indipendenti (campo 5: Groth 1986, *AJ* 91; Valdes et al. 1995, *PASP* 107; Fischler e Bolles 1981, *CACM* 24; Pál e Bakos 2006, *PASP* 118; Higham 2002, cap. 19-20 per QR e minimi quadrati; testo di regressione lineare per i test annidati), con lo stato «letto» o «non letto integralmente» dichiarato;
- parametri del nodo (lista dei modelli, parità, intervallo di scala, `K` stelle, tolleranze, `k_min`, `ρ`, `β_R`, `δ`, `ε_t`, `ε_h`, tetto `M_max`, tetto `J_max` del ciclo di riselezione, seed, `simd`, `cross_filter`, `reference` e `analysis`, `self_reference`, numero di iterazioni dei pesi), tutti obbligatori nella ricetta: nessun default che maschera (assenti: stop `reg.param.<nome>`). Il seed è obbligatorio (stop `reg.param.seed` se manca), come `simd` in ADR-07 riga 18; il contratto può raccomandare un valore, non sostituirlo. La proposta a priori di ADR-09.b §b.1 punto 3 riguarda il metodo, non un parametro omesso. Il numero di iterazioni non è un parametro: lo calcola F4 dalla formula di L6;
- codici `reg.*` (almeno `reg.insufficient_stars`, `reg.insufficient_matches`, `reg.ambiguous`, `reg.no_solution`, `reg.ill_conditioned`, `reg.model_inadequate`, `reg.incompatible_lists`, `reg.candidates_over_cap`, `reg.selection_not_converged`, `reg.output_bytes`, `reg.param.<nome>`), con contesto per la provenance dello stop (ipotesi concorrenti, conteggi, statistiche);
- artefatto `astro.registration.v1` e report (campi di §3, «Offerte a M3.g»);
- campo 9 secondo §b.4 per ogni ID di §8, con classe, derivazione e margine separati;
- estensione di ADR-06 «piano del job della registrazione»: già scritta in F0a (prenotazioni: liste lette, tabelle dei triangoli `C(K, 3)` per lista, lista delle coppie di triangoli fino a `M_max`, buffer delle ipotesi, due insiemi di inlier del ciclo di riselezione, matrice `2n × p`; minimo fattibile = piano intero; stop prima di ogni prenotazione); F0b la conferma o la emenda con i valori che C-05 fissa (`K`, `M_max`, `J_max`), rieseguendo `tools/m3f_conti.py`;
- ID nuovi di §8 in `docs/test-matrix.md` (già in F0a) con i criteri numerici di C-05. La mappa e la matrice le scrive F0a, la voce di `tools/check.sh` F0c.

Solo documenti (contratto, conferma dell'estensione di ADR-06). Review separata. Blocca ogni unità di codice e F1, F2a, F2c.

### F1. Protocollo preregistrato — solo documento

Stato: scritta e corretta dopo il giro 1 della review (`docs/evidence/M3f-protocollo.md`, versione 1; conti in `tools/check_m3f_protocol.py`; record `docs/evidence/M3f-F1.md` con lo SHA-256), in attesa del giro 2. Decisioni del coordinatore sulle lacune di F1: punto 109 (a…h); emendamenti di C-05 §9.3 (MOD-01, AMB-01, IMG-01), §3 (H-EPS-H), §9.1 e §14 (riferimento esatto) scritti in F1.

ID: ADR-09.b §b.3 (classe S), §b.4 punto 4; T-M3-ADR09-01. `docs/evidence/M3f-protocollo.md`. Per T-M3F-REC-01, AMB-01 (parte S), FALSE-01, MOD-01, TRI-02: seed della fixture (distinti da quelli di sviluppo, §13.15), `K` realizzazioni, `P` campi, `α = 10⁻³` con Bonferroni sulle `m` statistiche, distribuzione esatta o maggiorazione di ADR-09.b §b.3, alternativa da rifiutare e potenza con `β = 10⁻³`, margine deterministico dall'errore E del prodotto. Unità di prova: la realizzazione (prove indipendenti), mai la coppia di triangoli né la stella, che dentro un campo condividono i vertici.
- **REC-01 e MOD-01** (i soli test con insieme vero `S*`): forma per realizzazione di L4 (decisa, punto 75). Indicatore `I_r = 1` se `S_sel ≠ S*` oppure se la statistica della realizzazione (F di Mahalanobis per REC-01; F dei test annidati per MOD-01, L4) supera il quantile di livello `π₀`; `P(I_r = 1) ≤ π₀ + π_u + α_ad + π_s + b` (C-05 §9.3), con `b` maggiorante **per realizzazione** di `P(E^c)` (termini analitici di E1 ed E2 più `U_3`, massimo sui `P` campi); il conteggio `Σ_r I_r` sulle `K·P` realizzazioni è stocasticamente dominato da `Bin(K·P, π₀ + b)` e la soglia `c` è la coda binomiale esatta a `α/(2m)` (`c` = 84 nel protocollo, con `π₀ + π_u + α_ad + π_s + b_max` come chiede C-05 §9.3: DI-M3 punto 109 h; con il solo `π₀ + b_max` sarebbe 83, `tools/m3f_conti.py`). Potenza dalla coda di `Bin(K·P, π₁)`, con `π₁` dalla F non centrale o scalata dell'alternativa (covarianza non pesata o ridotta di un fattore dichiarato; scostamento minimo dei parametri; distorsione radiale di ampiezza dichiarata). `U_3` è un limite superiore di Clopper–Pearson di livello `1 − η`, con `η = α/(2m)` (punto 75): falso fallimento `≤ α/(2m) + η = α/m` incondizionato, e il record lo dichiara. Le realizzazioni di sviluppo sono `R` = 6600 per campo con `P` = 10 (zero eventi: `U_3 = 1,88·10⁻³` a livello `η/(2P)`), da fissare nel protocollo.
- **AMB-01 (parte S)**: nessun `S*`, ma un termine misurato (C-05 §6.3.6): riferimento `π_A = 2(β_R + ε_t/δ + ε_h) + U_A`, `U_A` limite di Clopper–Pearson per campo (`η = α/(2m)`, al più `V` = 2 versioni con `η_v = η/2`; livello per limite nel protocollo, §8, con `η_v` diviso a metà fra i limiti di `U_A` e quelli di `ε_h`), alle due `κ² ∈ {1, s2_max}`, con `R` di sviluppo fissato qui; soglia del conteggio a `α/(2m)`, falso fallimento `≤ α/m` sotto H-EPS-T.
- **FALSE-01, TRI-02**: nessun `S*`, nessun termine `b`; falso fallimento `≤ α/m` dalla binomiale esatta su una prova per realizzazione (TRI-02 alle due `κ²`). TRI-02: una coppia di triangoli vera estratta per realizzazione con un seed proprio, due proporzioni (coppia persa per tolleranza contro `ε_t`; ipotesi non vista contro `ε_h`, L6).
- **Misure di sviluppo**: il protocollo fissa il bilancio `b_max` (la soglia `c` si calcola con `b_max`) e il metodo di misura di `U_3`, di `U_A` e di `ε_h` sui seed di sviluppo, alle due `κ² ∈ {1, s2_max}` (C-05 §3, §6.3.6, §9.3). Le misure le fa F4, che possiede la procedura, e le scrive nel suo record prima di ogni esecuzione sui seed del gate (F8): il protocollo non dipende da codice successivo. `R` è fissato qui prima di ogni misura e `U_3` si misura per campo, una volta (L4). Se `U_3` supera il bilancio, F8 non parte: esito FAIL registrato del protocollo, e l'unico seguito ammesso è una versione nuova del protocollo, preregistrata, con seed di sviluppo nuovi e disgiunti; al più `V` = 2 versioni, dichiarato qui prima di ogni misura, con `η_v = η/2` ciascuna (`Σ η_v ≤ η`, il bilancio `α/m` regge), e dopo il FAIL della seconda non ce n'è una terza nella slice; ogni limite di `U_3` è a livello `η_v/P` (un limite per campo, Bonferroni); mai una rimisura fino al rientro né un cambio del modello del ciclo.

Committato prima del primo record di misura; non si modifica dopo.

### F2a. Fixture `FIX-SYN-WARP-01`, generatore delle liste — ~300 righe, solo test

Dopo F0b. Generatore in `tests/fixtures/syn_warp.hpp`, scritto da chi non scrive l'operatore, con un generatore pseudo-casuale diverso da quello del prodotto (SplitMix64, F4): non `splitmix` di `tests/fixtures/syn_pack.hpp`. Liste di riferimento (uniformi, raggruppate, affollate); trasformazioni vere per ogni modello della lista di L3 (rotazioni fino a 180°, scala nell'intervallo dichiarato, taglio piccolo entro la tolleranza degli invarianti); rumore gaussiano dei centroidi con covarianza 2×2 nota per stella, eteroschedastica col flusso, nelle varianti di L5; stelle spurie e mancanti; ogni accoppiamento errato fra le stelle delle due liste (outlier, stelle spurie, vicini nei campi affollati: ogni coppia `(i, j')` con `j'` diverso dal partner vero di `i`) a distanza di Mahalanobis `≥ D` dal modello vero, sulle posizioni senza rumore e nella metrica di L4 (E2), con `D > √s2_max · t` (soglia applicata del consenso, C-05 §9.1); seed per realizzazione dichiarati, così F2c ne estrae la variante a margine dichiarato senza che F2a dipenda dall'oracle; campi esattamente simmetrici (poligono regolare, reticolo quadrato) e quasi simmetrici col rumore; campi non correlati; distorsione radiale; poche stelle; stelle quasi allineate; frame specchiato (trasformazioni vere con `mirrored`, composte con `F = diag(1, −1)`, per ogni modello della lista). Il tipo della trasformazione vera (modello della lista P0, parametri, direzione `x_frame = T(x_ref)`, base 0) è dichiarato in `syn_warp.hpp` in modo riusabile dalle fixture di M3.g (G3a; offerta di §3). Test del generatore (`tests/unit/test_syn_warp.cpp`) senza codice del prodotto, compresa l'applicazione del tipo della trasformazione a punti scritti a mano per ogni modello.

### F2c. Fixture `FIX-SYN-WARP-01`, oracle razionale — ~250 righe, solo test

Dopo F2a. Oracle in `tests/fixtures/syn_warp_oracle.hpp`, su `tests/fixtures/exact_rational.hpp`, scritto da chi non scrive l'operatore, indipendente dal modulo QR del prodotto e senza librerie esterne (punto 28): soluzione esatta in razionali delle equazioni normali per insieme di inlier e modello dati, covarianza, statistiche dei test annidati, insieme vero degli inlier; **variante a margine dichiarato** per T-M3F-INL-01, estratta qui perché richiede il rifit razionale su `S*`: realizzazioni di F2a in cui, col rifit sull'insieme vero (modello di L4 per il ciclo), ogni inlier ha `d² ≤ (√s2_max · t − m)²` e ogni accoppiamento errato `d² ≥ (√s2_max · t + m)²` (soglia applicata di C-05 §6.3.4; confronti esatti in razionali), con `m` che copre il bound E del prodotto; le realizzazioni senza margine si scartano e il test dell'oracle ne conta gli scarti; la variante non serve ai criteri S, perché lo scarto altera la distribuzione del rumore; maggioranti razionali di `λ_max` per i termini di E2 (L4); invarianti dei triangoli racchiusi in intervalli razionali con la regola I (ADR-09.b §b.3, E punto 2, riga 62: `sqrt` e divisione non sono esatti su coordinate dyadic); numero delle coppie di triangoli corrette per ipotesi (per l'ipotesi sul dominio di L6). Test dell'oracle (`tests/unit/test_syn_warp_oracle.cpp`) su casi calcolati a mano. Il file `syn_warp_oracle.hpp` resta di M3.f; l'oracle di G3b di M3.g si chiama `tests/fixtures/syn_warp_scene_oracle.hpp`, col suo test (deciso dal coordinatore, punto 61 (c)).

### F2b. Fixture `FIX-SYN-WARP-01`, immagini — ~250 righe, solo test

Dopo F2a, dopo che M3.e ha committato `FIX-SYN-STARS-01` e dopo il ff del Gate M3.c: chiama la funzione di serializzazione del report della `.b` di C6 di M3.c (punti 61 (d) e 63 (a); i suoi test rossi restano nel ramo, punto 34). Immagini di riferimento e trasformate rese col generatore di M3.e alle posizioni di F2a, rumore noto, maschere; verità: trasformazione e posizioni. Le immagini soddisfano le precondizioni d'ingresso della detection di M3.e (piano M3.e, §2 «Confini condivisi» ed E4): fase `calibrated`, `lin = linear`, `variance` presente con `variance_scope = independent`, maschera, `measure`, saturazione valutata (punto 15), passaggio `linear_ancestor_required` → `require_measure_ready`; un'immagine che non le soddisfa fermerebbe T-M3F-IMG-01 nel preflight di M3.e. La saturazione valutata la porta il report della `.b`, non l'immagine (C6 di M3.c): F2b scrive accanto a ogni immagine il report della `.b` con la voce per ruolo `true` e `saturation_adu` dichiarato, serializzato con la funzione di C6 e non con JSON scritto a mano (deciso dal coordinatore, punto 61 (d)). Test del generatore senza codice del prodotto; il report scritto si rilegge col lettore `json` verificato di M3.e e si confronta con lo schema di C6.

### F3. Selezione delle stelle e corrispondenze per triangoli — ~350 righe

Dopo F0b e F2c. Non chiama codice di M3.c, M3.d né M3.e (tipi propri in `registration.hpp`; la lista `astro.stars.v1` la legge F7 e la converte F6): si fonde dopo la propria review senza attendere il Gate M3.e (punto 47 a); i suoi test rossi si fondono con il codice (punto 34).

ID: C-05 campi 1, 4, 7, 8; L2, L3 (parità), L5, L6 (unità di campionamento), L7.
Fa: tipi comuni in `registration.hpp` (stella di registrazione, coppia di triangoli, parametri); ordine canonico delle stelle (flusso decrescente, poi coordinate, poi identificativo) che rende il risultato indipendente dall'ordine d'ingresso; esclusione contata nel report delle stelle con stato `saturated`, `edge`, `fit_failed`, `undersampled` e di quelle `overlapped` (blend non separato); una stella ammessa (`measured`, non `overlapped`) senza centroide o covarianza, con covarianza non definita positiva, fuori geometria o con coordinate duplicate ferma il ramo con `reg.list_invalid` (C-05 §2.1 punto 2; DI-M3 punto 99 d), mai un'esclusione; `K` più brillanti; invarianti dei triangoli (rapporti dei lati ordinati, segno dell'orientazione secondo la parità dichiarata; con `mirrored` le coordinate del riferimento sono riflesse da `F = diag(1, −1)` prima degli invarianti, L3); tolleranza propagata al primo ordine dalla covarianza dei centroidi, al livello `ε_t` dichiarato; accoppiamento deterministico nello spazio degli invarianti. Uscita verso F4: la **lista completa** delle coppie di triangoli entro tolleranza, in ordine canonico, senza riduzione per stella (nessun voto o scelta della candidata migliore che scarti le alternative: in un campo simmetrico ogni ipotesi concorrente deve arrivare a F4, L7); numero di coppie oltre il tetto `M_max` del piano di memoria → stop `reg.candidates_over_cap`, mai troncamento (un troncamento abbasserebbe senza dichiararlo la frazione di coppie corrette su cui poggia L6). Nessun numero casuale. Lo stop `reg.insufficient_stars` (C-05 §2.1 punto 5) è della funzione pura di F6 e del job di F7, non di F3.
Test: T-M3F-TRI-01 (compreso: su un campo esattamente simmetrico le coppie di triangoli coerenti con ciascuna delle ipotesi simmetriche sono tutte nella lista che arriva a F4); T-M3F-DET-01 (parte delle permutazioni).

### F4. Stima robusta con seed, ambiguità e ciclo di riselezione — ~400 righe

Dopo F3 e F5 (usa la lista delle coppie di triangoli di F3 e il rifit pesato con covarianza di F5).

ID: C-05 campi 1, 8, 10; ADR-09.b riga f; L4 (selezione finale degli inlier, evento `E`), L6, L7.
Fa: generatore pseudo-casuale specificato in C-05 (SplitMix64 e mappatura sugli interi per rifiuto a soglia `(2^64 − M) mod M`, scritti dal progetto, un solo modulo che M3.p riusa se C-18 conserva un passo casuale, senza le distribuzioni della libreria standard, la cui uscita non è fissata dallo standard); campionamento uniforme con reinserimento di **una coppia di triangoli** dalla lista di F3 (unità di campionamento di L6); ipotesi di similitudine dai tre punti della coppia col rifit pesato di F5 (nessun risolutore proprio); consenso con soglia di Mahalanobis sulle `K` stelle selezionate di ogni lista, assegnazione uno a uno con spareggio dichiarato, in **una sola funzione** usata sia nel campionamento sia nella riselezione; numero di iterazioni `N(M)` calcolato dalla formula di L6 dopo F3 e prima del ciclo, funzione deterministica del numero `M` di coppie e dei parametri dichiarati, mai adattiva al tempo né agli esiti dei campioni; fuori dal dominio della formula (`M = 0` oppure `(1 − δ) C(k_ρ,3) ≥ M`) stop `reg.insufficient_matches` prima del ciclo, con `M` e `(1 − δ) C(k_ρ,3)` nel contesto; controllo del cancel a ogni blocco di iterazioni; migliore ipotesi e migliore distinta in due passaggi sulla stessa sequenza del generatore (C-05 §6.3.5: `B1` nel primo, `B2` = migliore distinta dalla `B1` finale nel secondo), criterio di ambiguità di L7 con la covarianza della migliore dal rifit di F5 sul suo insieme di consenso; rifit di confronto degenere od oltre `κ_max` → stop `reg.comparison_ill_conditioned`; **ciclo di riselezione** (regola di selezione finale di L4): dall'insieme di consenso della migliore, rifit di F5 sull'insieme corrente col modello di L4, poi riselezione con la stessa funzione di consenso, fino a `S_{j+1} = S_j`; al tetto `J_max` senza punto fisso stop `reg.selection_not_converged` con iterazioni e dimensioni degli ultimi due insiemi nel contesto, nessun artefatto; stop `reg.ambiguous`, `reg.no_solution`, `reg.insufficient_matches` con le ipotesi nel contesto. Record: misure di sviluppo di `U_3`, di `U_A` e di `ε_h`, ciascuna alle due `κ² ∈ {1, s2_max}` (seed di sviluppo, Clopper–Pearson per realizzazione, livello del protocollo F1), prima di ogni esecuzione sui seed del gate.
Test: T-M3F-RAN-01 (compreso il dominio di `N(M)`); T-M3F-CYC-01 (ciclo di riselezione); T-M3F-AMB-01 (parte B: campi esattamente simmetrici → `reg.ambiguous` sui seed fissati della fixture; fuori da quei seed la probabilità di non vedere almeno una delle due ipotesi è maggiorata da `2(β_R + ε_t/δ + ε_h)`, con `ε_t` ed `ε_h` ipotesi dichiarate e misurate (L6), non una proprietà certa).

### F5. Rifit ai minimi quadrati, covarianza e scelta del modello — ~350 righe

Dopo F0b, F2c e il ff del Gate M3.e (codice dell'unità `EQ`, punti 11 e 18); prima di F4.

ID: C-05 campi 1, 4, 6, 10; ADR-09.b riga f; L3, L4, L5, L12.
Fa: tipi d'ingresso propri in `registration_fit.hpp` (array di punti e di covarianze 2×2), senza `registration.hpp`; rifit pesato su un insieme di corrispondenze **dato** dal chiamante, per ogni modello della lista annidata (F5 non calcola consenso né seleziona inlier: il ciclo di riselezione è di F4), su coordinate normalizzate con ritrasformazione di parametri e covarianza alle coordinate pixel (in f64 non esatta: il suo errore entra nel bound analitico di T-M3F-FIT-01); QR di Householder con pivoting dell'unità `EQ` di M3.e (punti 11 e 26), riusato senza copia; covarianza `s²(AᵀWA)⁻¹` (punto 26, L4); pesi dalla covarianza efficace `Σ_frame,i + M̂ Σ_ref,i M̂ᵀ` (L5, punto 75), calcolata da una sola funzione di F5 che F4 chiama nella distanza di Mahalanobis del consenso, con il numero di iterazioni dei pesi dichiarato nella ricetta; codice scalare comune ai due percorsi di `simd` (L12); statistiche dei test annidati e scelta del modello con la regola di L4; numero di condizionamento `κ_1(R)` e rango numerico presi dal valore restituito da `EQ` (fattore `R`, permutazione, `κ_1(R)` esposti come sola implementazione, offerta del piano M3.e riconciliato), senza un calcolo proprio, per l'identificabilità e lo stop `reg.ill_conditioned` secondo L3 (soglia `κ_max` dichiarata in C-05 su `κ_1(R)` della matrice pesata e normalizzata); adeguatezza (stop `reg.model_inadequate`); RMS, percentile dichiarato, residui di Mahalanobis, frazione di outlier.
Test: T-M3F-FIT-01; T-M3F-SEL-01.

### F6. Pipeline, artefatto, report e nodo — ~350 righe

Dopo F4 e F5.

ID: C-05 campi 6, 7, 10; NFR-REP-01; ADR-05 «Nodo»; L1, L2, L6, L8.
Fa: funzione pura `register_star_lists` (F3 → F4, con il ciclo di riselezione che chiama il rifit di F5 → F5 per la scelta del modello sull'insieme finale), offerta anche a Q13 di M3.q (§3); scrittore e lettore dell'artefatto `astro.registration.v1` (JSON canonico, `ecmascript_number`, versione controllata in lettura, covarianza nella forma dichiarata `s²(AᵀWA)⁻¹`, nessun campo di stato: punto 26), il lettore sopra il lettore `json` verificato dell'unità `E4j` di M3.e (punto 14) e riusato da G11 di M3.g senza un lettore proprio (punto 52); report JSON e testo (match con identificativi, residui per inlier, RMS, percentile, frazione di outlier, statistiche di ogni modello, modello scelto, condizionamento, misura di ambiguità, seed, `M` e iterazioni `N(M)`, stelle usate ed escluse per motivo, supporto del fit); costruttore del nodo con parametri canonici, campo `seed` secondo L6, versione dell'algoritmo; caso del riferimento secondo L8. La trasformazione non è un'immagine: OB-20 (`measure`) non si applica (BASE righe 254-257; T-M3BASE-23 salta gli artefatti non `image`).
Test: T-M3F-ART-01 (andata e ritorno bit-esatti, documento malformato o versione ignota → stop, fuzz breve con seed sotto ASan/UBSan come T-M3A-PACK-09); T-M3F-NODE-01; T-M3F-REP-01.

### F7. Job della registrazione — ~350 righe

Dopo F6, l'estensione di ADR-06 di F0a, confermata da F0b e l'unità `E4j` di M3.e (formato `json`, punti 14 e 26), fusa col Gate M3.e.

ID: BASE §2-§3 (OB-10, OB-11, OB-12, suite di conformità); ADR-06 (estensione di F0a); C-05 campo 2; L1, L8, L9.
Fa: costante dell'operatore e voce in `job_types.cpp` con i due ruoli (riferimento, frame) e il loro formato, la costante `json` dichiarata da M3.e (nessuna modifica a `input_formats()`); parametri obbligatori della ricetta (`simd`, `cross_filter`, `reference` con `analysis`, `self_reference`, seed: assenti → stop `reg.param.<nome>`); job minimo con liste esterne dichiarate (ingressi file, come i master esterni della calibrazione); percorso del prodotto con liste `from_node`; lettura verificata dal confine (nessuna apertura propria); preflight: compatibilità delle liste (geometria, filtro secondo L9, versione), parametri, piano di memoria e stop prima di ogni prenotazione; cancel; riverifica in `finalize`; pubblicazione di artefatto e report con un solo `commit_job`. Nessun checkpoint (calcolo breve; dichiarato nella voce).
Test: T-M3F-JOB-01; T-M3F-MEM-01; T-M3F-OUT-01; T-M3F-DET-01 (parte del job: rieseguito, riaperto, `run_branches` con `worker_count` configurato 1, 2, 4 su più frame: artefatti bit-identici).

### F8. T-REG-02 sintetico sulle liste — ~350 righe, solo test

Dopo F1, F2a, F2c, F6 e il record di F4 con le misure di sviluppo (`U_3`, `ε_h`). Solo sulla pipeline pura; il sottoinsieme ripetuto attraverso il job sta in F9, dopo F7 e F8.

ID: T-REG-02 (parte sintetica); C-05 campo 9; ADR-09.b §b.4 riga C-05.
Test: T-M3F-REC-01, T-M3F-INL-01 (sulla variante a margine dichiarato di F2c), T-M3F-AMB-01 (parte S), T-M3F-FALSE-01, T-M3F-MOD-01, T-M3F-TRI-02, con i criteri e la potenza del protocollo F1 (REC-01 e MOD-01: soglia binomiale a `α/(2m)`, punto 75; la variante a due liste rumorose di REC-01 è di classe P). Nei criteri S di REC-01 e MOD-01 una realizzazione con insieme selezionato diverso dal vero conta come fallimento di quella realizzazione (L4, evento `E`, forma per realizzazione); il termine `b` (maggiorante per realizzazione di `P(E^c)`) entra solo in questi due. INL-01 verifica che la procedura di F4 raggiunga `S*` sui seed fissati della variante a margine (evento E3: la variante garantisce E1 ed E2, cioè che `S*` è un punto fisso, non che sia quello raggiunto); un esito rosso è un difetto della procedura, non della fixture. Parte solo dopo il record di F4 con `U_3` entro il bilancio di F1. Etichetta slow, esecuzione seriale.

### F9. Immagini end-to-end e guasti iniettati — ~300 righe, solo test

Dopo F2b, F7 e F8 (il sottoinsieme rieseguito attraverso il job prende da F8 i casi e gli artefatti attesi della pipeline pura); usa il job di detection di M3.e. Alle immagini di F2b passa anche il report della `.b` scritto accanto, come nodo/ruolo «report della `.b`» letto col formato `json` (punto 61 (d)): la scelta del job minimo `.b` di C7 non si applica.

ID: T-REG-02 (catena immagine → stelle → trasformazione); T-FBK-01 parte M3.f; NFR-FBK-01.
Test: T-M3F-IMG-01 (recupero entro la tolleranza P di C-05, che compone l'errore di centroide di C-04 con la covarianza del fit); un sottoinsieme dichiarato dei casi di F8 rieseguito attraverso il job di F7, con artefatti bit-identici a quelli della pipeline pura; T-M3F-FBK-01: pochi match, ambiguità, modello inadeguato, condizionamento, lista cambiata dopo la creazione del nodo, lista del riferimento assente; con traccia delle chiamate: nessun modello più piccolo tentato fuori dalla regola di selezione, nessuna tolleranza rilassata, nessun seed diverso, nessun altro metodo; nessun artefatto, nodo a valle fermo. T-M2F-02 (nessuna syscall di rete) coperto dal caso di rete della suite di conformità, che legge il registro (`conformance_network.cpp`).

### F10. Dato reale — ~250 righe, solo test

Dopo F7, con le catene di M3.c ed M3.e disponibili. Legge `data/public` col supporto comune di S2c di M3.s, se già fuso (punto 63 (d)). PUB-REG-01 è acquisito (deciso dal coordinatore, punto 13): copia locale `data/public/eso-092.D-0449A/`, nessun nuovo download (l'archivio riscrive un commento dell'header a ogni richiesta, quindi gli hash del record identificano solo la copia acquisita).

ID: T-REG-02 (parte pubblica); NFR-TEST-02; D-08 §4; ADR-09.b §b.3 classe R.
Dati che servono davvero: l'archivio consegna `.fits.Z`, ma i FITS decompressi esistono già in `data/public/eso-092.D-0449A/fits/` (punto 24; record `docs/datasets/PUB-REG-01.md` riga 43, SHA-256 accanto a quelli dei file consegnati): F10 legge i 15 light e le calibrazioni scelte da `fits/` e ne verifica lo SHA-256 contro il blocco del record; nessuna decompressione nei test né nel prodotto, nessuno strumento di sistema. Calibrazione con master di bias e flat R#642 della stessa notte (M3.b) e calibrazione `.b` (M3.c), secondo l'esito dell'analisi G-CAL sui file: il record avverte che i 10 bias del mattino sono di un altro programma con lettura `normL` diversa da quella dei light (`fastL`); se G-CAL blocca la ricetta, F10 è bloccata e lo si dichiara.
`saturation_adu` di PUB-REG-01 = 65535 nelle unità del file (BITPIX 16, `BZERO` 32768, `BSCALE` 1), valore documentato del rivelatore EFOSC2 CCD#40 (fonte nel record `docs/datasets/PUB-REG-01.md`, punti 61 (a) e 64): F10 lo dichiara nella ricetta della calibrazione `.b` e verifica «saturazione valutata» come primo controllo del test; senza saturazione valutata il test non parte.
Test: T-M3F-REAL-01 su PUB-REG-01 (15 light R#642 da 150 s, 1030×1030, binning 2×2, tre puntamenti da cinque frame con dithering di circa 3″, contro il riferimento di L8): criteri di gate solo B ed E senza verità (determinismo, bit-identità a riapertura, report completo, nessun artefatto per un frame fermato) più il criterio B di pubblicazione (punto 75): ogni light ha la sua registrazione pubblicata; uno stop tipizzato non fa passare il test e lascia aperto il gate M3.f; caratterizzazione C di residui, inlier, modello scelto, chiusura `T_13` contro `T_23 ∘ T_12` e traslazione stimata contro lo scarto di puntamento degli header (0,2408″/pixel; indicazione, non verità: M3.f non legge il WCS). T-M3F-REAL-02 su PUB-LFC-01 g→i secondo L9 (classe C: spostamento contro il puntamento degli header, circa 60″, indicazione e non verità). Record con hash dal record del dataset.

## 7. Contratto scientifico per unità

Valido per F3, F4, F5, F6. Il testo normativo sarà C-05 (F0b); qui solo cosa l'unità rende verificabile.

| Aspetto | Regola |
|---|---|
| Modello | `x_frame = T_θ(x_ref) + e`, `e ~ N(0, Σ_i)` con `Σ_i` dalla covarianza dei centroidi (L5 per il termine del riferimento); `T_θ` lineare nei parametri per ogni modello della lista (L3) |
| Stima | Corrispondenze per invarianti dei triangoli, tutte le coppie entro tolleranza; consenso robusto con seed, campionando coppie di triangoli, `N(M)` iterazioni da L6; rifit pesato in f64 sull'insieme finale del ciclo di riselezione (F4); covarianza `s²(AᵀWA)⁻¹` (punto 26, L4); criteri S esatti solo sull'evento `E` (insieme selezionato = vero), con `P(E^c)` maggiorata per realizzazione (L4) |
| Modello scelto | Regola annidata sui residui fissata prima dell'esecuzione (L4); un modello non identificabile non viene scavalcato in silenzio (L3) |
| Ambiguità | Migliore ipotesi distinta oltre la soglia di L7 → stop, nessuna pubblicazione |
| Errore | Stop tipizzati con contesto; nessun artefatto (NC-21); nessun cambio di metodo, seed, tolleranza o modello dopo un guasto |
| Riproducibilità | Ordine canonico delle stelle; generatore e mappatura specificati; iterazioni fissate; un nodo per coppia, a thread singolo; bit-identico fra esecuzioni, riaperture, permutazioni dell'ingresso e numero di worker del DAG |
| Varianza | Covarianza dei parametri geometrici separata dalla fotometrica (C-05 campo 6, §8.12 punto 3); nessuna propagazione nei piani (ADR-17.b §b.5) |

## 8. Test e misure

Già in matrice: T-REG-02 (riga 20). **Aggiunti alla matrice in F0a**, etichette di lavoro da confermare nel contratto:

| ID | Verifica | Classe (§b.3) | Unità |
|---|---|---|---|
| T-M3F-TRI-01 | Invarianti racchiusi negli intervalli razionali dell'oracle (regola I); campo specchiato con `mirrored` (riflessione `F` del riferimento prima degli invarianti, segno dell'orientazione dopo la riflessione); coppie di triangoli attese, tutte presenti anche nei campi simmetrici; esclusione per flag (blend compresi); oltre `M_max` → `reg.candidates_over_cap`; stop sotto il minimo | E, B | F3 |
| T-M3F-TRI-02 | Ipotesi di L6, unità di prova = realizzazione: una coppia di triangoli vera estratta per realizzazione con seed proprio; proporzione delle coppie perse per tolleranza contro `ε_t` e proporzione delle ipotesi non viste (L6) contro `ε_h`, binomiale esatta a `α/m` | S | F8 |
| T-M3F-RAN-01 | Sequenza del generatore contro i valori di riferimento della specifica; mappatura sugli interi per rifiuto; `N(M)` uguale alla formula di L6 calcolata dall'oracle; `M = 0` e `(1 − δ) C(k_ρ,3) ≥ M` → `reg.insufficient_matches` prima del ciclo; cancel fra blocchi | B | F4 |
| T-M3F-CYC-01 | Ciclo di riselezione: su ingressi costruiti con l'oracle, punto fisso raggiunto con l'insieme e il numero di iterazioni dell'oracle; ingresso che richiede più di `J_max` passi (o che oscilla fra due insiemi) → `reg.selection_not_converged`, nessun artefatto; consenso del campionamento e della riselezione dalla stessa funzione | B | F4 |
| T-M3F-AMB-01 | Campi esattamente simmetrici → `reg.ambiguous` sui seed fissati della fixture (B; fuori da quei seed vale il bound `2(β_R + ε_t/δ + ε_h)` di L6); quasi simmetrici → proporzione pubblicata entro la soglia (S, Clopper–Pearson, una prova per realizzazione) | B, S | F4, F8 |
| T-M3F-FIT-01 | Parità `mirrored` (modello composto `T(F x_ref)` contro l'oracle; affine con `det(L_tot)` di segno opposto alla parità → stop; similitudine identificata; sola traslazione solo per la specchiatura sull'asse y); soluzione e covarianza contro l'oracle razionale (indipendente dal QR del prodotto, punto 28), tolleranza da bound analitico (§b.3 punto 3) che comprende normalizzazione, QR e ritrasformazione alle coordinate pixel; condizionamento → stop, con `κ_1(R)` letto da `EQ` (nessun calcolo proprio) | E, B | F5 |
| T-M3F-SEL-01 | Su residui costruiti senza rumore, modello scelto uguale a quello dell'oracle; ai confini della soglia | B | F5 |
| T-M3F-ART-01 | Artefatto: andata e ritorno bit-esatti; malformato, versione ignota → stop; fuzz breve | B | F6 |
| T-M3F-NODE-01 | Stessa ricetta stessa chiave; ogni parametro, seed, ingresso cambiato cambia la chiave | B | F6 |
| T-M3F-REP-01 | Report completo, valori uguali all'oracle | B, E | F6 |
| T-M3F-JOB-01 | Voce nella suite di conformità: ambiente FP, cancel, budget, input corrotto, nessun artefatto su errore | B | F7 |
| T-M3F-MEM-01 | Piano della registrazione: minimo − 1 → stop prima di ogni prenotazione; minimo → termina con `worker_count` configurato 1, 2, 4 (non si applica, piano e uscita identici); verifica per buffer: la dimensione di ogni buffer contabilizzato è controllata nel codice contro la costante del piano e la fixture satura `N` e `M` (`STARS` e `PAIR` ai massimi dichiarati); picco misurato ≤ piano sui casi `fa` e `fc` come controllo sul totale | B | F7 |
| T-M3F-OUT-01 | Documento di uscita oltre `Q_o`·`K` + `O_0` o oltre `json_limits::max_file_bytes` → `limit_exceeded`, `reg.output_bytes`, in `finalize` prima di `write_files`, nessun artefatto | B | F7 |
| T-M3F-DET-01 | Bit-identità fra esecuzioni, riaperture, permutazioni dell'ordine delle stelle, `worker_count` configurato (1, 2, 4) | B | F3, F7 |
| T-M3F-REC-01 | Recupero dei parametri: statistica F di Mahalanobis (L4) per realizzazione; indicatore = insieme selezionato diverso dal vero oppure statistica oltre il quantile `π₀`; conteggio sulle `K·P` realizzazioni contro `Bin(K·P, π₀ + b_max)` con soglia a `α/(2m)` e `η = α/(2m)`, `b` maggiorante per realizzazione di `P(E^c)` (forma per realizzazione di L4); potenza contro la covarianza errata; variante a due liste rumorose di classe P | S, P | F8 |
| T-M3F-INL-01 | Insieme degli inlier uguale al vero sulla variante a margine dichiarato di F2c (inlier `≤ √s2_max · t − m`, accoppiamenti errati `≥ √s2_max · t + m` col rifit sull'insieme vero), sui seed fissati: verifica E3 (la procedura raggiunge `S*`); rosso = difetto della procedura | B | F8 |
| T-M3F-FALSE-01 | Campi non correlati: proporzione di soluzioni pubblicate entro la soglia (Clopper–Pearson) | S | F8 |
| T-M3F-MOD-01 | Modello vero scelto, in forma per realizzazione di L4 (non condizionata su `E`; stessa forma di REC-01, con lo stesso `b`); distorsione → `reg.model_inadequate` con potenza dichiarata | S | F8 |
| T-M3F-IMG-01 | Catena immagine → stelle → trasformazione, recupero entro la tolleranza P | P (verifica S) | F9 |
| T-M3F-FBK-01 | Guasti iniettati sul percorso del prodotto, nessun percorso alternativo (parte M3.f di T-FBK-01) | B | F9 |
| T-M3F-REAL-01 | PUB-REG-01: primo controllo «saturazione valutata» con `saturation_adu` = 65535 (punto 64); determinismo e report (B, E); ogni light con la registrazione pubblicata, uno stop tipizzato non passa (B, punto 75); residui e chiusura (C) | R, C | F10 |
| T-M3F-REAL-02 | PUB-LFC-01 g→i (secondo L9) | C | F10 |

- **Fixture**: `FIX-SYN-WARP-01` (F2a liste, F2c oracle, F2b immagini); verità scritta nel test, mai col codice del prodotto.
- **Tolleranze**: invarianti dei triangoli con la regola I (ADR-09.b §b.3, E punto 2): intervalli razionali, perché rapporti dei lati, `sqrt` e divisione non sono esatti su coordinate dyadic; consenso e selezione verificati solo su fixture con margine dichiarato dalla soglia (variante di F2c), perché un confronto con soglia si ribalta vicino al bordo; bound analitico di normalizzazione, QR e ritrasformazione per la soluzione dei minimi quadrati; distribuzioni esatte per i criteri S; riferimento P (limite di Cramér–Rao di C-04 composto con la covarianza del fit) con margine dichiarato per F9. Tutte fissate in C-05 e nel protocollo prima della misura.
- **Dati reali** (`data/public/`, sola lettura, test solo nella copia principale per D-08 §4 regola 10): PUB-REG-01, acquisito (punto 13), 15 light da 150 s R#642 di NGC 2808 con bias e flat della stessa notte, FITS decompressi già in `data/public/eso-092.D-0449A/fits/` con SHA-256 verificato contro il record (punto 24; campo affollato e bias del mattino con lettura diversa, dichiarati nel record); PUB-LFC-01 g e i (un light per filtro, campi sovrapposti con puntamento diverso).

## 9. Mappa di tracciabilità (ID → test → unità)

`tests/trace/M3f.tsv`: scheletro in F0a, righe dei test aggiunte da ogni unità (una riga per ID, righe con lo stesso ID fuse: punto 9), verificata al gate con i due comandi espliciti del punto 32 (§12, punto 7) sui junit di `dev-full` e `release`; la voce nuova nel ciclo di `tools/check.sh` (riga 150, passo F0c) usa solo il junit dei test `fast` ed è informativa. Il controllo esige un test passato per ogni ID non aggregato dello stadio e per ogni suo prerequisito nella milestone (`tools/trace.py` righe 18 e 155-204: solo le classi `Milestone` e `Delivery` sono aggregate).

| ID | Test | Unità |
|---|---|---|
| F-REG-02 | T-REG-02 (token dei test di F8, F9, F10) e tutti i T-M3F-* (TRI-01, TRI-02, RAN-01, CYC-01, AMB-01, FIT-01, SEL-01, ART-01, NODE-01, REP-01, JOB-01, MEM-01, OUT-01, DET-01, REC-01, INL-01, FALSE-01, MOD-01, IMG-01, FBK-01, REAL-01, REAL-02) | F3…F10 |
| C-05 | tutti i T-M3F-* | F3…F10 |
| M3.f | aggregato (Delivery): prerequisiti coperti | gate |
| F-REG-01, C-04 | righe copiate da `tests/trace/M3e.tsv` | F0a (scheletro), gate |
| F-CAL-02.b, 03.b, 04, 06.b; C-01.b; ADR-17.b; D-17.b | righe copiate da `tests/trace/M3c.tsv` | F0a, gate |
| F-CAL-08; C-03 | righe copiate da `tests/trace/M3d.tsv` | F0a, gate |
| F-CAL-01.b; C-02.b | righe di `tests/trace/M3b.tsv` | F0a, gate |
| F-IO-02, 03, 04, 08; G-CAL; ADR-03.b, 08.b, 16.b; D-16; NFR-LIC-01.d | righe di `tests/trace/M3a.tsv` | F0a, gate |
| ADR-09.b, D-09.b | i test statistici (classe S) eseguiti da M3.f con le soglie di C-05: T-M3F-REC-01, AMB-01, FALSE-01, MOD-01, TRI-02 (INL-01 è di classe B e resta solo sotto F-REG-02 e C-05), più le righe delle mappe a monte (deciso dal coordinatore, punto 9; L11) | F0a, F8, gate |
| M3.a…M3.e | aggregati | — |

## 10. Lacune dei contratti

Opzioni e raccomandazione in `docs/decisions/M3f-lacune.md`; tutte decise dal coordinatore (L2, L11, L14 prima, le altre al punto 75) e registrate in F0a con la riga «DECISA». Le decisioni entrano nel contratto in F0b.

- **L1** — formato e lettura della lista di stelle: A; formato e confine ai punti 8 e 14; F3 esclude e conta `saturated`, `edge`, `overlapped`, `fit_failed`; geometria con `roi`, filtro e binning dai metadati della lista.
- **L2** — convenzione delle coordinate e direzione: base 0, `x_frame = T(x_ref)` (punti 4 e 5).
- **L3** — A: lista {traslazione ⊂ similitudine ⊂ affine}; parità e intervallo di scala obbligatori; il segno del determinante deve coincidere con la parità dichiarata (altrimenti stop, mai l'altra parità); `κ_max` su `κ_1(R)` di `EQ` nel modello del ciclo.
- **L4** — covarianza `s²(AᵀWA)⁻¹` e criterio F (punto 26); modello del ciclo (i), il più grande della sottolista; criteri S con `S*` in forma per realizzazione (b), soglia binomiale a `α/(2m)` e `η = α/(2m)`, falso fallimento `≤ α/m` incondizionato; 6600 realizzazioni di sviluppo per campo con `P` = 10.
- **L5** — A: stessa covarianza efficace nel consenso di F4 e nel rifit di F5, iterazioni dei pesi obbligatorie; variante a due liste rumorose di classe P.
- **L6** — A: coppia di triangoli, `N(M)` esatto col suo dominio, SplitMix64 con mappatura per rifiuto, seed obbligatorio nel campo `seed`; ricerca di brevetti in C-05; conti in `tools/m3f_conti.py`.
- **L7** — A: lista completa da F3 a F4; distanza fra ipotesi nel modello del ciclo.
- **L8** — A: riferimento sempre esplicito (`reg.param.reference`); la proposta dallo score è un'analisi (parametro `analysis`), mai un default; frame con score assente fuori dalla proposta.
- **L9** — A: `cross_filter` obbligatorio; con `false` un filtro diverso o assente dà `reg.incompatible_lists`; g→i di PUB-LFC-01 in classe C.
- **L10** — A: parte M3.f eseguita al gate, chiusura di T-REG-02 in M3.s.
- **L11** — righe ADR-09.b e D-09.b: punto 9.
- **L12** — algebra lineare: QR condiviso di `EQ` (punto 11); backend: `simd` obbligatorio con codice scalare comune ai due percorsi di ADR-07 (punto 75).
- **L13** — PUB-REG-01: acquisizione chiusa (punto 13); criteri B ed E, caratterizzazione C e criterio B di pubblicazione di ogni light (punto 75).
- **L14** — codice prima del Gate M3.e: punti 10, 18, 34 e 47 a.

## 11. Rinvii ad altre slice

| Rinvio | Slice | ID che lo verifica |
|---|---|---|
| Maschere trasferite con la mappatura di coordinate, bordi, pixel assenti (C-05 campo 7) | M3.g | F-REG-03, T-M3A-TYP-07, T-M3C-VAR-06 |
| WCS rifittato o invalido | M3.g | G-WCS (gate di M3.g) |
| Incertezza geometrica nei piani: non propagata, limite quantificato | M3.g | T-M3C-VAR-10 |
| Esclusione o inclusione dei frame nello stack; frame perso dopo la selezione | M3.h | F-STK-03, T-STK-03 |
| Distorsione, prospettiva (omografia), euclidea, modelli multipli (punto 5) | M6.a | F-REG-05 |
| Solver assistito e uso eventuale delle funzioni pure | M3.p | F-REG-04.a, T-AST-ASSIST01 |
| Chiusura della riga T-REG-02 nel percorso completo | M3.s | T-REG-02 (stadio del registro, L10) |
| Report della registrazione nel manifest dell'export | M3.s | NFR-REP-01.b |
| Presentazione di stelle, match e residui | M4 | GUI, progettata con l'utente |

## 12. Gate M3.f

Criterio di uscita (§21.5 riga 2688; `plans/M3.md` riga 80): **T-REG-02; soluzione ambigua non pubblicata**. Verificabile così:

1. Un solo run completo, sullo stesso commit, di `ctest --preset dev-full` (sanitizer, slow compresi) e di `release`, ogni test del preset passato. Rilancio del singolo test = diagnosi, non PASS.
2. Test del gate: T-M3F-REC-01, INL-01, MOD-01 (parametri recuperati, modello dai residui); T-M3F-AMB-01, FALSE-01 e la parte di ambiguità di FBK-01 (nessuna pubblicazione); T-M3F-IMG-01 (catena dalle immagini); T-M3F-REAL-01 su PUB-REG-01. La riga T-REG-02 si registra secondo L10.
3. Tutti gli altri test di §8 passati.
4. Rieseguiti: suite di conformità (con la voce nuova), T-M2F-02 tramite la suite, i test di M3.e che leggono le liste di stelle, `test_conformance_format` e `test_input_paths` (formato `json` di M3.e usato dal ruolo nuovo).
5. T-FBK-01 parte M3.f: ogni guasto di F9 iniettato sul percorso del prodotto, nessun percorso alternativo.
6. Dato reale PUB-REG-01 (acquisito, punto 13) usato dalla copia locale con hash verificati; se la catena di calibrazione su quel dato è bloccata (G-CAL), il gate resta aperto e la slice è BLOCKED sul gate (`plans/M3.md` riga 129), con g…s a cascata.
7. Tracciabilità con i due comandi espliciti (punti 9 e 32), sui junit dello stesso run del punto 1, entrambi con uscita 0 e «0 non coperti»: `python3 -S tools/trace.py check --stage M3.f --map tests/trace/M3f.tsv --build-dir build/dev --ctest-junit tmp/dev-full-junit.xml` e `python3 -S tools/trace.py check --stage M3.f --map tests/trace/M3f.tsv --build-dir build/release --ctest-junit tmp/release-junit.xml`. Lo `step_trace` di `tools/check.sh` (`--step trace`) usa solo il junit dei test `fast`, dove i test `slow` di F8 risultano mancanti: è informativo e non vale per il gate. Protocollo `M3f-protocollo.md` committato prima del primo record di misura.
8. Review PASS per ogni unità (tetto 2 giri); build pulita dev e release; Gate M3.e PASS e fuso (ff) prima di ogni unità di codice che chiama codice di M3.e e dei test rossi che essa rende verdi (punti 10, 18, 34; F3 esclusa per il punto 47 a); il Gate M3.f si chiude solo dopo il Gate M3.e.

Ogni dichiarazione di chiusura cita comando, commit, passati/totali, elenco dei non passati.

## 13. Evidenza

`docs/evidence/M3f-F<n>.md` per unità e `docs/evidence/M3-f.md` per il gate: comando, commit, hash dei dati (SHA-256 dai record PUB-REG-01 e PUB-LFC-01), versioni, ambiente (CPU, RAM, compilatore, preset, worker), esito, limiti. Seed, `K`, `P` dal protocollo. Per T-M3F-REAL-01 le grandezze C (residui, inlier, modello scelto, chiusura) con metodo e incertezza. Blocchi evidenza rigenerati con `tools/evidence.py`.

## 14. Rollback e rischi

- Rollback: ogni unità è un commit coerente; F3…F6 sono funzioni nuove senza chiamanti esterni fino a F7; la voce del registro (F7) si toglie con un solo commit. Nessun nodo esistente cambia chiave.
- **Dato pubblico**: PUB-REG-01 è acquisito (punto 13). Rischi residui: hash non riproducibili da un nuovo download (si usa solo la copia locale); bias del mattino con lettura diversa (decide G-CAL). I FITS decompressi sono già in `fits/` con SHA-256 nel record (punto 24). La riserva Zenodo 3989223 non serve più; se un giorno servisse, compare anche in PUB-CORPUS-01 (`plans/M3.md` riga 137, corpus «su campi e frame disgiunti dalle fixture», §13.15) e andrebbe usata solo su frame disgiunti da quelli del corpus.
- **Rumore dei centroidi mal calibrato sul dato reale**: con la scala del rumore assunta nota, ogni modello verrebbe rifiutato su PUB-REG-01 se la covarianza di M3.e è sottostimata, e la slice si fermerebbe sempre. L4 lo affronta prima del codice.
- **Campo affollato** (NGC 2808, record PUB-REG-01, «Limiti»): molti triangoli simili, blend non risolti da C-04, rischio di falsi allarmi di ambiguità; la selezione delle `K` stelle più brillanti e la tolleranza propagata lo limitano; la frequenza si misura (C) senza allentare la soglia.
- **Determinismo fra compilatori**: le distribuzioni di `<random>` non hanno uscita fissata dallo standard; il generatore e la mappatura scritti nel contratto (L6) lo evitano.
- **Deriva delle interfacce di M3.e** (formato, campi, convenzione): §3 elenca le assunzioni; la riconciliazione avviene in F0a prima del contratto.
- **Confine condiviso**: la dichiarazione del formato `json` cambia `input_formats()` e richiede il suo generatore nella suite (T-M3BASE-20, 21 girano per formato); la fa una sola unità di base di M3.e, `E4j`, come emendamento dichiarato di BASE §2.5 (punti 14 e 26), non un'unità di scienza di M3.f; `E4j` ed `EQ` sono nel piano M3.e riconciliato.
- **F3 fusa prima del Gate M3.e** (punto 47 a): se C-04 cambiasse i campi della lista dopo la fusione di F3, cambia solo la conversione verso i tipi di `registration.hpp` (F6, F7), non F3.
- **Test statistici lunghi** (F8): esecuzione seriale, mai alzare il timeout.
- Una funzione P0 mancante blocca la milestone: nessun criterio di ambiguità, modello o stop si declassa a P1.

## 15. Divergenze registro e riepiloghi

Il registro (appendice D) vince.

- **T-REG-02**: stadio M3.s nel registro (riga 3549); §21.5 (riga 2688), `plans/M3.md` (riga 80) e la matrice (riga 20) lo legano a M3.f. Deciso in L10 (punto 75): parte M3.f al gate, chiusura in M3.s; riga della matrice scritta in F0a.
- **Covarianza `σ² (AᵀA)⁻¹`** (ADR-09.b righe 39 e 125): forma omoschedastica; i centroidi di C-04 hanno covarianza per stella. Emendamento a `s²(AᵀWA)⁻¹`, forma decisa dal coordinatore (punto 26, L4), scritto in F0a in ADR-09.b e in `plans/M3.md` riga 106.
- **«Frame compatibili per campo e filtro»** (C-05 campo 2) contro «PUB-LFC-01 g→i: una coppia reale tra filtri» (`plans/M3.md` riga 106). Deciso in L9 (punto 75): `cross_filter` obbligatorio.
- **«Maschere trasferite con la mappatura di coordinate»** (C-05 campo 7): la registrazione stima la mappatura e non tocca pixel; il trasferimento è di M3.g (§8.12 punto 4). Rinvio in §11.
- **«WCS opzionale»** (C-05 campo 2) e «Match e WCS» (riga 2786): la registrazione P0 non legge né scrive WCS; il WCS è di M3.g (G-WCS) e M3.p.
- **`seed` del nodo** (ADR-05 riga 58: «`nullopt` se il risultato non dipende da rumore simulato»): un seed di campionamento non è rumore simulato. Riga emendata in F0a («generatore pseudo-casuale», L6).
- **«Al massimo due slice attive insieme»** (`plans/M3.md`, «Ordine proposto»): sostituito dalla regola del carico di CLAUDE.md (deciso dal coordinatore, punto 10), che vale anche per il parallelismo fra unità, su file distinti.
- **Eigen «già adottata» per i minimi quadrati di f** (`plans/M3.md` riga 64) contro `docs/licenses.md` riga 15 («non ancora collegata») e la decisione del coordinatore (punto 11: QR di Householder con pivoting scritto dal progetto, un modulo condiviso creato da M3.e, nessuna libreria esterna). Vale il punto 11; la riga 64 va corretta dal coordinatore.
- **Rifit TAN del WCS oltre tolleranza** (`plans/M3.md` riga 107): non raggiungibile in P0 con i soli modelli {traslazione ⊂ similitudine ⊂ affine} (punto 5); divergenza registrata e rinviata, non di M3.f.

## 16. Chiusura

Stato del gate: aperto. La chiusura del gate cita i due comandi `trace.py check` di §12 punto 7 (punto 32), con commit, passati/totali e non passati del run completo. Alternative scartate: correlazione di fase e stima esaustiva senza seed come formulazioni P0 (ADR-09.b riga f fissa triangoli e stima robusta con seed; l'esaustiva è discussa in L6); le altre alternative sono nelle lacune.

## 17. Prossimo comando

`python3 -S tools/trace.py ids --stage M3.f`; `git status --short --branch`; `codegraph sync`; `python3 -S tools/m3f_conti.py`. F0a è scritta: dopo la sua review, F0b (contratto C-05, agente Opus, review) e il passo F0c, poi F1 e F2a in parallelo, poi F2c e F2b. Primo test rosso, dopo F0b e F2c (F3 non attende il Gate M3.e, punto 47 a): T-M3F-TRI-01, due permutazioni della stessa lista danno la stessa lista delle coppie di triangoli nello stesso ordine.

## 18. Richieste ad altre slice

- G0a di M3.g: il consumatore applica `T∘F` quando `parity = mirrored`; stop se il campo `parity` manca (la registra il coordinatore nelle decisioni sulle interfacce).
