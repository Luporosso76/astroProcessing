# ExecPlan M3.j: maschere, generatori ed edit serializzati (F-POST-08.a.1)

Stato: **PLANNED** (bozza per il coordinatore). Convenzione: `PLANS.md`. Piano madre: `plans/M3.md` (riga 84 della slice M3.j, «Base comune», «Questioni aperte», «Dati pubblici e blocchi»). Modello di formato: `plans/M3b.md`. Lacune e domande: `docs/decisions/M3j-lacune.md` (L1…L15; decise dal coordinatore L14, `docs/decisions/M3-interfacce.md` punti 10 e 18, L6, L12, punto 29, e L3 = A, punto 55 b; le altre aperte; le scelte marcate «da decidere prima dell'unità del contratto» bloccano J0). Interfacce riconciliate con `docs/decisions/M3-interfacce.md` (punti 1-65) e con le richieste delle altre slice: sezione «Riconciliazione delle interfacce» in fondo al file delle lacune.

## 1. Ambito

Perimetro dal registro (`python3 -S tools/trace.py ids --stage M3.j`): F-POST-08.a.1, la consegna M3.j e il controllo G-MASK. Testo di accettazione nel piano attivo `ASTRO_POSTPROCESSING_PLAN_v2.2.1.md`:

- F-POST-08 (riga 1887): maschere stella, sfondo, oggetto, luminanza; `.a` include brush, poligono, morfologia, feather, invert, combine, opacity e persistenza §7.14; «core serializzato M3, interazione M4». Foglia F-POST-08.a.1 (riga 3236): «Generatori ed edit serializzati».
- Uscita §21.5 (riga 2692): «Edit serializzati riproducibili, asset congelato, generatore derivato, riapertura; nessuna UI richiesta».
- G-MASK (riga 3567): «Trasporto maschere e lineage».
- C-11 (§10.12, righe 1550-1566): maschera f32 in `[0, 1]`, invalidità separata e prevalente, rasterizzatore versionato, eventi ordinati, ciclo rifiutato, asset mancante → nodo invalido, provenienza di sorgente, revisione, rasterizzatore ed eventi.
- §7.14 (righe 866-877): quattro origini della maschera (dipinta, importata, derivata, combinata); salvataggio come raster versionato o event log durevole con rasterizzazione deterministica; rasterizzatore cambiato → versione vecchia leggibile o ricostruzione dichiarata.
- §7.12 invarianti 2, 5, 8, 13, 14 (elenco alle righe 828-843); §11.11, riga «Maschera derivata dopo un riordino» (riga 1988); rischio «Semantica delle maschere dopo riordino» (riga 2847).

Dentro:

- contratto C-11 (non esiste in `docs/contracts/`: prima unità, J0) e parte «maschere» di ADR-10 (J0, con review; deciso dal coordinatore, punto 29, §12);
- tipi: `mask_info` e `check_edit_mask` di ADR-03.b §b.7 (oggi nel codice c'è solo `edit_mask`, `src/core/include/astro/image.hpp:121`), con l'emendamento di L2; riferimento a maschera con politica (`mask_ref`);
- event log serializzato (`astro.mask_events.v1`, nome proposto) con brush, poligono, morfologia, feather, invert, combine, opacity; rasterizzatore versionato;
- generatori: luminanza, stelle (P-STAR-MASK), sfondo, oggetto;
- nodi e job delle maschere nel registro dei tipi, con piano di memoria ADR-06 e suite di conformità;
- persistenza: raster come artefatto, eventi nei parametri dei nodi (L1: un nodo per evento, raccomandata), asset congelato (L9), riapertura e undo; «Estensione M3.j» di ADR-04 (J0e);
- politica di riordino (asset congelato o generatore derivato) come funzione pura, cicli con `dag.cycle` della risoluzione della ricetta (`recipe_graph`, da cui passano i nodi delle maschere), asset mancante;
- interfaccia di consumo per M3.i, l, m, n, o e operatore `mask.apply` (L11), che copre anche l'applicazione con maschera degli operatori di M3.k (C-09 campo 7) con varianza per righe (ADR-17.b §b.1, §b.7); trasporto della lineage (G-MASK).

Fuori: GUI e interazione (F-POST-08.a.2, M4.e); anteprima a bassa risoluzione, cache e tile del raster per il viewer (C-11 campo 11, M4.e); maschere per canale, segmentazione avanzata, colore selettivo (F-POST-08.b, M6.d; ADR-03.b §b.7); export della maschera (estensione o file proprio: la forma la sceglie M3.s, sua L8) e alpha da `edit_mask` (C-10.b, M3.s); scelta dei riordini nel planner, pubblicazione del candidato e legame relativo della sorgente nella ricetta (F-ANA-04.a, M3.r; L8); trasformazioni di coordinate diverse dall'identità, crop compreso (L8: nessun operatore del registro dopo lo stack cambia la geometria; divergenza dalla mitigazione del piano master riga 2847 dichiarata in §12); garbage collection con lease degli asset (limite dichiarato del prodotto, punto 55 a, senza slice); gli operatori dei consumatori (M3.i, l, m, n, o), che usano le primitive o `mask.apply`. Rinvii con l'ID che li verifica in §12.

## 2. Prerequisiti e dipendenze reali

- **Gate delle slice da cui dipende il codice** (deciso dal coordinatore, `docs/decisions/M3-interfacce.md` punti 10 e 18, letti per unità secondo il punto 47 a; chiude L14). D.6: `M3.j requires_all M3.k` (riga 4253) e `F-POST-08.a.1` (riga 4254); `M3.i requires_all M3.j` (riga 4255). È l'arco di consegna della slice; il vincolo sul codice è il gate della slice da cui dipende davvero il codice di ogni unità: un'unità di codice si fonde solo dopo il ff di quel gate, anche se usa una sola unità già fusa. Documenti, fixture, test rossi e codice preparato nel proprio worktree possono partire prima; «partire prima» non è «fondere prima»: i test rossi di un'unità restano nel ramo della loro unità e si fondono nel ramo comune solo insieme al codice che li rende verdi, dopo il gate indicato sotto (deciso dal coordinatore, punto 34). Il Gate M3.j resta dopo il Gate M3.k, perché J6b, J9a e J11 dipendono da M3.k. Il piano di M3.k esiste come bozza (`m3k-plan/plans/M3k.md`); le interfacce sono riconciliate in §3.

| Unità | Codice da cui dipende | Gate prima della fusione |
|---|---|---|
| J0, J0e, J1a | nessuno (documenti, fixture) | nessuno |
| J0t | nessuno (documento); dipendenza documentale: emendamenti di ADR-03.b §b.14 e di ADR-17.b §b.8 delle slice precedenti nella catena dei gate fusi (H0 di M3.h, K0 di M3.k; punti 36 e 45) | nessuno; parte dopo il ff di H0 e di K0 |
| J1b | nessuno; servono i testi di C-04 (schema `astro.stars.v1`) e di C-09 (pesi della luminanza) | nessuno |
| J2, J3, J4, J5a, J5b | tipi di ADR-03 in `image.hpp`, JSON canonico (`json.hpp`): M2, M3.a | M3.a (DONE); per i casi `COVERAGE` e `CHANCOV` di T-M3J-TYPE-01 anche M3.g (lettore di `COVERAGE`, `plans/M3g.md:24`) e M3.d (lettore di `CHANCOV`, T-M3C-VAR-05, `plans/M3d.md:19`) |
| J2r (solo con L13 P-B) | risoluzione della ricetta (`recipe_graph::resolve`, `node.cpp`): M2 | M3.a (DONE) |
| J8a, J8b, J10 | registro dei job, store, pianificatore di memoria, suite di conformità, `recipe_graph` con `dag.cycle`: M2, M3.a (BASE) | M3.a (DONE) |
| J7 | funzione pura del fondo di M3.e (E5 della bozza `M3e.md`), solo il valore (punto 29) | M3.e |
| J6a | lettore di `astro.stars.v1` (M3.e, E9) e lista della pila del job `stack.stars` (M3.h, H7d/H9s, offerta O5; punti 23 e 29) | M3.h |
| J6b | luminanza di M3.k (OK5) | M3.k |
| J9a, J9b | J6a, J6b, J7; testo di §b.14 di J0t; formato `json` nel confine degli input (M3.e, E4j); nodo `stack.stars` e lista della pila (M3.h, H7d/H9s; punto 29); fase della pila (M3.h, L9 di `M3h-lacune.md`); campo del piano di memoria nel registro dei tipi di job, aggiunto alla base da un'unità anticipata di M3.k (KM) (deciso dal coordinatore, punto 63 b) | M3.k |
| J11 | tipo «riga» (M3.d, D6) e composizione (M3.g, G7), righe dell'uscita di M3.k (OK2), `variance_scope` (M3.c, C4v); fornitore H7c di M3.h (offerta O6) per la covarianza degli ingressi che discendono da una pila (deciso dal coordinatore, punto 65 b); testo di §b.14 e §b.8 di J0t | M3.k |
| J12 | tutte | M3.k |

- **Archi del registro**: `F-POST-08.a.1 requires_all F-POST-02.a, C-11` (righe 3805-3806); `F-POST-08.a.1 requires_when F-REG-01` con P-STAR-MASK (riga 4409); `G-MASK requires_all F-POST-08.a.1` (riga 4380); `C-11 decided_by ADR-03.b` (riga 4126). Consumatori: F-POST-03.a, 09.a.1, 10.a.1, 11.a.1, 12.a.1 `requires_all F-POST-08.a.1` (righe 3782, 3810, 3816, 3825, 3830); `F-ANA-04.a requires_when G-MASK` con P-REORDER (riga 4410).
- `tools/trace.py prereqs G-MASK`: F-PRJ-03, F-POST-02.a, F-POST-08.a.1, NFR-LIC-01.a…c, ADR-03.a, ADR-03.b, ADR-05.a, ADR-10, C-09, C-11, D-02. `prereqs M3.j`: tutto M3.a…M3.h, M3.k, G-CAL e i contratti d'ingresso fino a C-11 (elenco completo dallo strumento, usato per la mappa di §7).
- **Perché F-POST-02.a**: il registro non lo motiva. Lettura di questo piano (da confermare in J0): l'arco serve all'applicazione con maschera delle curve e degli stretch di F-POST-02.a, che M3.k rinvia a M3.j (C-09 campo 7; `plans/M3k.md` §1, «Fuori», e §14, rinvii) e che `mask.apply` copre (J11). Il generatore di luminanza non usa la curva: C-11 campo 2 non la chiede, e la bozza di M3.k offre la curva come operatore su immagini con politica del fuori intervallo (`plans/M3k.md` §1 e K6), non come funzione pura `[0, 1] → [0, 1]`.
- **Contratti letti**: ADR-03.b §b.7, §b.9, §b.10, §b.13, §b.14, §b.16 (`docs/contracts/ADR-03-pixel-maschere.md` righe 350-370, 384-417, 495-555); ADR-05.a nodo, generazione, provenance (righe 45-96); ADR-04.a snapshot, undo, recovery, «Fuori da M2» (righe 85-122, 323: «asset utente e event log delle maschere dipinte» rinviati); ADR-06 struttura delle estensioni (R2.r); ADR-09.b §b.2 riga j («Nessuno stimatore numerico: rasterizzazione versionata, bit-esatta»), §b.3, §b.4 riga C-11 («Raster bit-esatto dopo riapertura B. Profilo di feather E contro il profilo analitico. Ciclo e asset mancante B»); BASE §1, §3.1-§3.3.
- **Contratti assenti, da slice precedenti**: C-09 e ADR-10 (M3.k, M3.g: nessun file in `docs/contracts/`); C-04 (M3.e). Le assunzioni sono in §3. ADR-10 è prerequisito di G-MASK; il piano master (riga 2571) gli chiede «propagare maschere … non confondere alpha e maschera». La bozza di M3.g (L6, `M3g-lacune.md`, L6) scrive la parte WCS e rinvia maschere e alpha ad ADR-03.b; la bozza di M3.k (L14, `M3k-lacune.md`, L14) scrive la parte colore e fa lo stesso rinvio. **La parte «maschere» di ADR-10 la scrive M3.j in J0, con review** (deciso dal coordinatore, punto 29: M3.g e M3.k vi rimandano): propagazione (la maschera di editing `edit_mask` non viaggia dentro `image`: è un nodo separato citato dal consumatore tramite `mask_ref`; la maschera d'invalidità `invalid_mask` invece viaggia con l'immagine del nodo padre, ADR-05.a riga 60; nessun operatore di P0 dopo lo stack cambia la geometria), alpha distinta dalla maschera (rinvio ad ADR-03.b §b.7, §b.12 e a C-10.b senza ripeterli). Va nel file `docs/contracts/ADR-10-colore-wcs.md`, che nasce in G0b di M3.g (parte WCS); K1 di M3.k (parte colore) e J0 aggiungono la propria sezione dopo, nell'ordine dei gate g → k → j (punto 45): la sezione «Maschere» di J0 entra nel file dopo il ff di G0b e di K1, mentre C-11 e lo scheletro della mappa non aspettano (deciso dal coordinatore, punto 67 c).
- **Codice esistente** (checkout principale, sola lettura): `edit_mask` con costruttore, `at`, `set` e stop `mask.edit_range`, `mask.edit_index` (`src/core/image.cpp:185-204`); `coverage_plane` (`image.hpp:143`); registro `registered_job_types()` (`job_types.cpp:177`) con `job_type_entry` (`job_types.hpp:58`); `input_formats()` (`input_format.hpp:31`); `operation_kind` (`operations.hpp:14`); `max_axis_length = 65536` (`fits.hpp:34`), `max_pixels = 2^28` (`input_format.hpp:21`); `dag.cycle` solo alla risoluzione della ricetta (`recipe_graph::resolve`, `node.cpp:266`, T-M2B-05), con una visita ricorsiva (`resolver::visit`, `node.cpp:258-283`) la cui profondità è il cammino più lungo della ricetta (catena, riferimenti di combine, antenati della sorgente); nello store nessun `dag.cycle`: `put_node` e `apply_recipe` rifiutano un padre non presente con `dag.missing_parent` (`sqlite_dag_store.cpp:141`, `434`), e con chiavi di contenuto un ciclo non si può esprimere. I job del prodotto costruiscono oggi `node_spec` direttamente (`calibration_job.cpp:126`, `import_job.cpp:43`, `master.cpp:2371`); `recipe_graph` lo usano `apply_recipe` (`dag_store.hpp:104`) e i test (`test_dag.cpp`, `test_store.cpp`, `test_job.cpp`, `test_scheduler.cpp`, `test_pack.cpp`, `test_relink_*.cpp`, `test_verify_selection.cpp`, `store_test_support.hpp`). I job partono su uno slot (`start_job`, `dag_store.hpp:79`); la recovery marca `present = 0` e propone, il resume è un comando separato (ADR-04 righe 92, 259), e per la cache «nessun percorso ricostruisce da solo» (riga 201). `descendants` dello store con CTE ricorsiva SQL (`sqlite_dag_store.cpp:191-200`); nessuna API degli antenati. Nessun `mask_info`, nessun `check_edit_mask`, nessun operatore di maschera.

`codegraph impact` (checkout principale, albero `2f4d34e`): `edit_mask` → `image.hpp`, `image.cpp`, `tests/unit/test_image.cpp` (test da rilanciare: `test_image`); `registered_job_types` → `job_types.cpp`, `tests/unit/test_conformance.cpp`, `conformance_network.cpp`, `test_raw_import.cpp`; `input_formats` → `input_format.cpp`, `sqlite_dag_store.cpp`, `batch_classification.cpp`, `test_conformance_format.cpp`, `test_hash.cpp`; `require_operation_allowed` → `calibration*.cpp`, `master.cpp`, `operations.cpp`, `test_calibration_analysis_u6.cpp`, `test_import.cpp`, `test_inventory.cpp`. `recipe_graph` → solo la dichiarazione in `node.hpp:126` (l'indice non segue gli usi nei test): i test da rilanciare sono quelli elencati da `grep -rn recipe_graph src tests` (riga «Codice esistente» sopra). Ogni unità rilancia `codegraph impact` sui propri simboli prima del codice, e su `recipe_graph` lo integra con quel `grep`.

**Confini condivisi toccati** (dichiarati, nessuno riscritto salvo J2r se L13 sceglie B):
- ordine sui file condivisi fra slice (deciso dal coordinatore, punti 36 e 45): le tabelle a righe ordinate e con switch esaustivi (`operations.hpp`, `operations.cpp`, ADR-03.b §b.14, ADR-17.b §b.8) si modificano nell'ordine dei gate lungo la catena del registro (`tools/trace.py prereqs`: M3.h e M3.k sono prerequisiti di M3.j, M3.j lo è di M3.i, e M3.i di M3.l e M3.m), cioè M3.d, M3.g, M3.h, M3.k, M3.j, M3.i, M3.l, M3.m (catena completa, deciso dal coordinatore, punto 65 a); M3.j parte dal testo lasciato da M3.k e M3.i parte da quello lasciato da M3.j. In M3.j le toccano J0t (testi) e J9a, J11 (codice), tutte dopo il ff degli emendamenti di H0 e K0 e del Gate M3.k. I punti di estensione ad aggiunta in blocco (voci di `job_types.cpp`, dichiarazioni nuove in `image.hpp`, `CMakeLists.txt`, righe di `docs/test-matrix.md` e di `tools/check.sh`, sezioni «Estensione M3.j» di ADR-04 e ADR-06) seguono la regola per unità dei punti 10 e 18 (§2, tabella), con rebase e unione dei blocchi (deciso dal coordinatore, punto 47 a: un'unità che non chiama codice delle slice precedenti si fonde senza aspettare il loro gate; il Gate M3.j resta dopo i gate che il registro gli mette come prerequisito);
- risoluzione della ricetta (`recipe_graph`, `node.cpp`): i nodi delle maschere e dei consumatori con `mask_ref` si costruiscono come voci di una `recipe_graph` con identificativi locali e si risolvono con `recipe_graph::resolve` (che dà `dag.cycle`), poi entrano nello store con `apply_recipe`; i costruttori di J8a, J9a, J9b, J10, J11 restituiscono voci `recipe_entry`, non `node_spec`. Nessuna modifica a `node.cpp` con L13 P-A; con L13 P-B la visita diventa iterativa in J2r (stessa firma, stesso ordine di `order`, stessi codici e contesti), modifica del confine dichiarata con i test di `test_dag.cpp` (T-M2B-05) e degli altri utenti di `recipe_graph` rilanciati;
- registro dei tipi di job (`job_types.cpp`): voci nuove, punto di estensione previsto da BASE §3.3; cambia l'insieme dei casi della suite (T-M3BASE-*), non il confine. Il campo del piano di memoria di ogni voce (funzione pura: geometria degli ingressi e ricetta → byte minimi fattibili, senza lettura dei pixel; forma dell'offerta OF7 di `plans/M3o.md`) sta nella base e lo aggiunge un'unità piccola e anticipata di M3.k; J9a lo riempie per i tipi dei generatori (deciso dal coordinatore, punto 63 b); il campo è facoltativo e lo riempie solo J9a: J8a, J8b, J9b e J11 non aspettano l'unità anticipata di M3.k (KM) (deciso dal coordinatore, punto 67 b); un tipo senza il campo dà uno stop tipizzato in R17a di M3.r, nessuna stima sostitutiva. Anche M3.c, M3.e, M3.k (K11) e altre slice aggiungono voci: ogni slice aggiunge solo le proprie in un blocco contiguo, rebase sul ramo aggiornato, `codegraph impact registered_job_types` e rilancio dei test elencati;
- tabella delle operazioni (`operations.hpp/.cpp`, ADR-03.b §b.14): righe nuove per i generatori e per `mask.apply` (L15), come C-02.b per `master_create`; le righe esistenti e `operation_count` delle sei righe di R1 non cambiano. Ordine degli emendamenti (punti 36 e 45, primo punto di questo elenco): M3.h emenda §b.14 in H0 (riga `stack`, L9 di `M3h-lacune.md`) e aggiunge la riga in `operations.cpp` in H3; M3.k emenda §b.14 in K0 e aggiunge righe in `operations.hpp` e `operations.cpp` in K5 (`plans/M3k.md` §5, K0 e K5). L'emendamento di §b.14 di M3.j è un'unità di documento propria, J0t, che parte dopo il ff di H0 e di K0 e scrive in un blocco proprio sul testo fuso (dipendenza documentale dichiarata in §2 e nella fase 0; il resto di J0e non aspetta); le righe di codice entrano in J9a e J11, dopo il Gate M3.k e quindi dopo H3 e K5, con i casi nuovi di `operation_kind` (`operations.hpp`) e negli switch esaustivi (`blocked_code`, `to_string`) senza toccare i casi di H3 e K5; I3 di M3.i, DN4 di M3.l e SH3 di M3.m partono dal testo lasciato da J11;
- `image.hpp`: tipi nuovi accanto a `edit_mask`, nessun campo nuovo in `image` (ADR-03.b §b.7: maschera fuori da `image`). Nessuna chiave di nodo esistente cambia;
- lettore FITS: non toccato se L3 resta A (raster come FITS mono f32 già leggibile); con L3 B serve un `input_format` nuovo (punto di estensione di BASE §2.5, T-M3BASE-20…22 lo coprono da soli);
- formato `json` nel confine degli input: **non** lo crea M3.j. Lo dichiara una sola unità di M3.e (E4j della bozza `M3e.md`, emendamento di BASE §2.5; decisione 14), con il lettore verificato e i casi T-M3BASE-20…22. J9a lo riusa per leggere la lista `astro.stars.v1` (decisione 8) prodotta da `stack.stars` di M3.h (punto 29), e dichiara la dipendenza dal codice di E4j, E9 (lettore dello schema delle stelle) e H7d/H9s di M3.h;
- schema dello store: non toccato con L1 D o A; con L1 B serve ADR-04.b (migrazione), oggi non prerequisito di M3.j nel registro. In ogni caso J0e aggiunge ad ADR-04 un'«Estensione M3.j» (eventi nei parametri, asset congelato, ingresso mancante e meccanismo di ricostruzione della catena secondo L1, comportamento della recovery) e corregge la frase di ADR-03.b §b.7 riga 370 che assegna la persistenza a «C-11, ADR-04.b e M3.j» (L1);
- ADR-17.b §b.8: riga nuova «fusione con maschera (`mask.apply`)», in J0t, dopo gli emendamenti di §b.8 delle slice precedenti nella catena (K0 di M3.k, §b.7-§b.8 per il gamut; H0 di M3.h se lo tocca) e prima di DN0 di M3.l e SH0 di M3.m (punti 36 e 45): ingresso `marginal` ammesso senza riferimento quando `z` è funzione per pixel di `x` (catena di curve per canale o mescolamenti dei canali di §b.7 applicata a `x`: Jacobiano per pixel `(1 − m)·I + m·J_p`, come la curva e il mescolamento, con il blocco fra canali dove §b.8 lo chiede), con riferimento (righe di §b.1) quando `z` è spaziale o viene da un altro ramo; le righe sono funzioni pure valutate per pixel, non buffer;
- file `docs/contracts/ADR-10-colore-wcs.md`: creato da G0b di M3.g (parte WCS) ed esteso da K1 di M3.k (parte colore); J0 aggiunge solo la sezione «Maschere», dopo il ff di G0b e di K1.

## 3. Interfacce attese dalle slice precedenti e offerte alle successive

Nessuna slice da c a k ha codice; le bozze di M3.e, f, g, h, k e i esistono nei rispettivi worktree `m3<y>-plan` e sono lette per queste righe. Regola dei campi e dei tipi condivisi: li crea la slice che per prima li scrive nel registro, le altre dichiarano la dipendenza dal suo codice. Una differenza residua cambia J1b, J6a, J6b, J7, J9a, J11.

**Attese**

| Da | Interfaccia | Assunzione |
|---|---|---|
| M3.h (O1; L9 di `M3h-lacune.md`) | Immagine della pila | `image` con campioni, `invalid`, `variance` con `variance_scope` (`marginal` dopo il resampling), `coverage` per piano, `lin = linear`, `measure`; layout `mono` o `rgb`; griglia e WCS del frame di riferimento (decisione 6); fase `prestacked` secondo L9 A di M3.h (se M3.h sceglie un altro valore, le righe di L15 lo nominano); geometria immutata da qui in avanti |
| M3.k (OK1, OK2) | Immagine stirata e righe | Uscite di curve, bilanciamento e asinh con la stessa geometria, `lin` secondo L2 di M3.k, `measure` aggiornata; righe dell'uscita come funzione pura del nodo (OK2, ADR-17.b §b.1): `mask.apply` le compone per la varianza (J11). Nessuna maschera nei loro parametri: l'applicazione con maschera è di M3.j (`plans/M3k.md` §1, «Fuori», e §14, rinvii) |
| M3.k (OK5) | Luminanza | Funzione pura `I = Σ w_d C_d` con pesi dichiarati; M3.k la dà come offerta ferma per M3.j (`plans/M3k.md` §3, OK5: funzione pura esportata, pixel con un piano invalido → NaN e unione dei bit), divergenza 2 sotto, chiusa. Il generatore di luminanza la chiama, non la riscrive; nessuna curva nel generatore; `lin` letta dall'immagine, mai presunta `nonlinear` per un'uscita di M3.k (richiesta D1 di `plans/M3k.md` §3, accolta: riga `mask_luminance` di L15, `unknown` → stop) |
| M3.h (O5, H7d/H9s; punti 23, 27, 29) | Lista stelle per P-STAR-MASK sulla pila | Artefatto `astro.stars.v1` della pila, prodotto dal job `stack.stars` di M3.h (`plans/M3h.md` §3, offerta O5: schema di M3.e, coordinate base 0, covarianza del centroide per riferimento), letto col lettore dello schema di E9 sopra il formato `json` di E4j (decisione 14). **Deciso dal coordinatore (punto 29)**. Campi di `plans/M3e.md`, artefatti di E9: geometria, digest dell'immagine e chiave del nodo; per stella `x`, `y`, FWHM, `saturated`, `fit_failed` con motivo. Zero stelle → stop senza artefatto secondo la regola di M3.e (`stars.none_detected`, L9 A di `M3e-lacune.md`) che H7d riusa con la detection di E6 (O5 e H7d di `plans/M3h.md`: `stars.none_detected` senza artefatto); pila `median` o `winsorized` → `stack.stars` si ferma con `var.marginal_input` (O5 di `plans/M3h.md`). In entrambi i casi nessuna lista: lo stop si propaga e la maschera stellare di quella pila non si genera |
| M3.e (E9, decisioni 7, 8) | Lista stelle di un light | Lista `astro.stars.v1` del nodo di detection di M3.e su un light calibrato: ammessa **solo** per maschere di quel light (punto 29) |
| M3.e (E5) | Fondo locale | Funzione pura del fondo di E5 (`plans/M3e.md`, E5) su ogni immagine lineare, `marginal` compresa (punto 29). J7 usa solo il valore per pixel, cioè la parte che non riceve la covarianza dei pixel: non passa nessuna covarianza e non legge l'incertezza `wᵀCw` (punti 27, 29). Serve al generatore di oggetto secondo L6. La riga «e → M3.j» di `plans/M3e.md` (§7.1, riga «e → M3.j») dice ancora «sul dominio `independent`» e non nomina un ingresso senza covarianza: divergenza 6, chiusa (E5 espone la funzione del solo valore su ogni immagine lineare) |
| M3.d (D6, decisione 3), M3.g (G7) | Tipo «riga» e composizione | Righe con l'identità del campione d'ingresso e ordine canonico; composizione e pullback generico: `mask.apply` li usa per la varianza dell'uscita (J11) quando gli ingressi non discendono da una pila |
| M3.h (H7c, offerta O6; punto 65 b) | Fornitore della covarianza per riferimento | Funzione pura che implementa l'interfaccia del fornitore di G7 e aggiunge il termine dei master comuni: J11 ottiene `Cov(x_p, z_p)` e le covarianze fra pixel da qui quando `x` o `z` discendono da una pila; G7 da solo vale per le catene senza pila. M3.h elenca J11 fra i consumatori di O6 |
| M3.g | Trasformazione `T_out_to_in` | Offerta per il trasferimento delle maschere dopo un riordino (`plans/M3g.md` §3, «Offerte a M3.j»): non usata in P0 (L8: solo identità) |
| M3.a…k | Mappe di tracciabilità | Righe di tutti gli ID di stadio M3.* in `tests/trace/M3a.tsv`…`M3k.tsv` ai rispettivi gate, copiate in `M3j.tsv` con gli stessi token |

**Offerte** (M3.i, l, m, n, o; M3.r; M3.s)

| A | Interfaccia | Contenuto |
|---|---|---|
| i, l, m, n, o | Artefatto raster | Nodo maschera (`mask.paint`, `mask.derive`, `mask.freeze`, `mask.import`; nomi proposti) con un artefatto raster `edit_mask` e un `mask_info` ricostruibile dal nodo (tipo, revisione, rasterizzatore, sorgenti). Con L3 A non nasce un formato nuovo in `input_formats()`: l'artefatto è un FITS mono f32 `dimensionless` del DAG, letto dalla voce FITS già registrata in `input_formats()` (come ogni artefatto letto da un job, decisione 14) e convertito con il controllo di J2 (`mask.edit_range`, raster con `INVALID` o `VARIANCE` rifiutato). Un artefatto maschera si distingue da un'immagine per il ruolo: il consumatore lo riceve nell'ingresso nominato `mask` tramite `mask_ref`, e la costruzione verifica che il nodo citato sia un operatore `mask.*` (codice in C-11). M3.i (E4) e M3.m (E5) si sono allineate; M3.l (§3, DN10) e M3.n (§3, X10, N11) si sono allineate (punto 55 b): divergenza 1 sotto, chiusa |
| i, l, m, n, o | `mask_ref` nei parametri del consumatore | Chiave del nodo maschera come ingresso del consumatore (un cambio della maschera cambia la chiave del consumatore, §7.12 invariante 2), politica `frozen_asset` o `derived_generator` (L8), trasformazione `identity`. Senza politica: stop alla costruzione del nodo consumatore |
| i, l, m, n, o | Primitive di consumo (L11) | `check_edit_mask(image, edit_mask)` (geometria, `mask.edit_geometry`; J2). Fusione per campione (J11; `mask_blend_sample`, nome proposto), funzione pura scalare di `(x, z, m, inv_x, inv_z)` → `(y, inv_y)`: `x`, `z` in f64 forniti dal chiamante, `m` dalla `edit_mask` convertita da f32 a f64 in modo esatto; selezione esplicita `m = 0` → `y = x` e `m = 1` → `y = z` per copia, senza aritmetica (`−0` e bit conservati), altrimenti `y = x + m·(z − x)` in f64 con un solo arrotondamento f64; nessun arrotondamento al `sample_type` d'uscita, che fa il chiamante una volta sola alla fine; invalidità bit a bit `inv_y = inv_x ∪ (m > 0 ? inv_z : ∅)` (nessun pixel reso valido dalla maschera, nessuno reso invalido da un `z` invalido dove `m = 0`). **La maschera `m(p)` entra nei campioni una sola volta, qui e per mano di J11**: la primitiva non riceve né restituisce varianza o righe, e non moltiplica per `m` nient'altro. Il consumatore che la usa porta `m` nella varianza e nelle righe con i propri coefficienti (per esempio `β(p)` di M3.l DN8 e M3.m SH5a/SH5b), mai di nuovo sui campioni (richiesta di M3.l e M3.m, accolta). Selezione binaria `m ≥ t` con `t` dichiarato dal consumatore, senza effetto sull'invalidità (J11). Riga della fusione `(1 − m)·ρ_x + m·ρ_z` (ADR-17.b §b.1, regola della catena) come regola di C-11 per chi calcola le righe |
| i, l, m, n, o; k | Operatore `mask.apply` (L11) | Immagine originale `x`, immagine elaborata `z` (per esempio l'uscita di una curva o di un asinh di M3.k), maschera: campioni e invalidità con la primitiva sopra (nessuna seconda implementazione), varianza e blocco fra canali dalle righe di `x` e `z` (ADR-17.b §b.1, §b.7; con `z` funzione per pixel di `x` bastano il blocco del pixel e `J_p`, nessun riferimento; per ingressi che discendono da una pila le covarianze vengono dal fornitore H7c di M3.h, offerta O6, con il termine dei master comuni, punto 65 b), righe dell'uscita esposte come funzioni pure; `variance.fixed_weight_approximation` quando il predicato sotto è vero per `x` o per `z`. `x` o `z` senza piano `VARIANCE` → uscita senza piano (condizione derivata `variance.absent`), mai un piano parziale né una varianza inventata (richiesta R4 di `plans/M3o.md` §3, accolta); piano presente con portata assente (`variance.scope_unknown`, punto 16) → stop prima di ogni calcolo, perché l'uscita di un operatore che propaga la varianza porta una portata e nessuna si deduce (codice in C-11). `measure` = `merge_measure` degli ingressi più i codici di C-11: un codice memorizzato a monte, compreso quello di protezione dell'antenato lineare di M3.l (punto 35), passa all'uscita senza regole di M3.j. Copre C-09 campo 7 («applicazione con maschera») per M3.k |
| i, l, m, n, o | Predicato delle sorgenti condivise | Funzione pura esportata da J11 (`mask_shares_source`, nome proposto): dati la chiave del nodo maschera e la chiave di un nodo dati, vero se le due lineage hanno almeno una sorgente comune di ADR-17.b §b.1 (input originali delle catene di calibrazione e immagini importate fra gli antenati, raccolti con una visita iterativa degli ingressi via `get_node`, nessuna API nuova dello store). Una sola implementazione della regola: i consumatori la chiamano per `variance.fixed_weight_approximation` e per la «selezione dipendente dai dati» invece di una propria intersezione di antenati (richiesta R3 di `plans/M3i.md` §3, accolta; vale anche per l'indicatore di E7 di `plans/M3m.md` §3) |
| i, l, m, n, o | Avvisi e stato | `mask.empty` e `mask.full` come avvisi (C-11 campo 10), frazione di copertura della maschera nel report; `variance.fixed_weight_approximation` dichiarato dal consumatore delle primitive con il predicato sopra, non riscritto dal consumatore |
| r | Politica dopo riordino | Funzione pura che, data una `mask_ref`, la specifica del nodo maschera e la nuova sorgente fornita dal chiamante (il planner di M3.r), dà l'esito: maschera conservata (stessa chiave), rigenerata (specifica del nodo con la nuova sorgente, chiave nuova, motivo nella provenance), oppure stop (`mask.policy_missing`, `mask.transform_unsupported`, `dag.cycle` da `recipe_graph::resolve` sulla ricetta del candidato costruita dal chiamante). Nessun legame relativo nella ricetta o negli slot, nessuna pubblicazione del candidato: sono di M3.r con F-ANA-04.a (L8). È la parte di G-MASK che F-ANA-04.a usa con P-REORDER |
| s | Export | `node_id` e `revision` della maschera per `alpha_info` (ADR-03.b §b.12); raster leggibile (FITS mono f32 di L3) per la maschera esportata di C-10.b, nella forma che sceglie M3.s (estensione o file proprio, L8 della sua bozza) |

**Divergenze da riconciliare** (raccomandazione di questo piano):
1. Formato della maschera. Con L3 A la maschera si legge dalla voce FITS già registrata in `input_formats()` (decisione 14), senza un formato nuovo. M3.i (§3, E4) e M3.m (§3, E5) si sono allineate. Deciso dal coordinatore (punto 55 b): vale L3 A, nessun formato della maschera in `input_formats()`; M3.l (§3, DN10) e M3.n (§3, X10, N11) si sono allineate alla voce FITS, con la conversione di J2 e il ruolo `mask` (riga «Artefatto raster» sopra). Chiusa.
2. Luminanza: OK5 di M3.k (`plans/M3k.md` §3, OK5) è un'offerta ferma, funzione pura esportata con la regola sui pixel invalidi; J6b dipende dal suo codice. Chiusa. La richiesta D1 di M3.k (leggere `lin` dall'immagine) è accolta (riga OK5 sopra).
3. M3.k L14 A (`M3k-lacune.md`, L14 A) e M3.g L6 A rinviano maschere e alpha ad ADR-03.b. **Deciso dal coordinatore (punto 29)**: la sezione «Maschere» di ADR-10 la scrive M3.j in J0; M3.g e M3.k vi rimandano. Chiusa.
4. M3.e, divergenza 2 (`plans/M3e.md` §7.1, divergenza 2): **deciso dal coordinatore (punti 23 e 29)**: le misure di C-04 sulla pila le fa M3.h (`stack.stars`); la maschera stellare della pila usa quella lista, la lista di un light solo per maschere di quel light. Chiusa.
5. Dominio del valore del fondo (L6): **deciso dal coordinatore (punto 29)**: M3.j usa il solo valore della funzione pura di M3.e, offerta su ogni immagine lineare `marginal` compresa, e C-04 scrive quel dominio. Chiusa.
6. M3.e, `plans/M3e.md` §7.1, riga «e → M3.j»: offre il fondo «sul dominio `independent`» e rinvia il fondo della pila a M3.h, e la funzione di E5 riceve la covarianza come argomento. Il punto 29 vale: M3.e allinea la riga, espone il valore del fondo senza argomento di covarianza su ogni immagine lineare e C-04 lo scrive. J7 non si fonde prima. Chiusa: M3.e espone il valore su ogni immagine lineare (`plans/M3e.md` §7.1, E5) e ha applicato la divergenza 5.
7. Lineage della maschera nei consumatori: M3.i (§3, R3; I9) e M3.m (§3, E7) la ricavano ciascuna dal DAG con una definizione propria (antenati senza padri; sorgenti della maschera antenate di `x`). Una regola ha una sola implementazione: il predicato di J11 (riga «Predicato delle sorgenti condivise» sopra), con le sorgenti di ADR-17.b §b.1. M3.i lo ha già chiesto (R3: «se M3.j preferisce esporre … M3.i la riusa»): M3.i e M3.m lo chiamano. Chiusa (punto 55 b: M3.m ha allineato la lineage al predicato di J11, E7).
8. Garbage collection con lease degli asset (§12): deciso dal coordinatore (punto 55 a): nessun ID P0 la richiede e in P0 non esiste alcuna garbage collection della cache (ADR-06, «Fuori»); è un limite dichiarato del prodotto, senza slice assegnata, non un rinvio a M3.r. L'invariante 14 non è violata da M3.j. Chiusa.

## 4. Deliverable

- Contratto: `docs/contracts/C-11-maschere.md` (undici campi di §10.1; campo 9 secondo ADR-09.b §b.4; schema degli eventi; rasterizzatore v1 con l'aritmetica di L4; generatori; politica di riordino; `mask.apply`; codici). Sezione «Maschere» di ADR-10 in `docs/contracts/ADR-10-colore-wcs.md` (J0).
- Emendamenti (J0e): ADR-03.b §b.7 (`mask_info`, L2; frase della riga 370 sulla persistenza), §b.13 solo se C-11 introduce un codice di limitazione (con L11 D nessuno); ADR-04 «Estensione M3.j» (eventi nei parametri, asset congelato, ingresso mancante e ricostruzione della catena, recovery; L1, L9); ADR-06 «Estensione M3.j: piano dei job delle maschere»; ADR-09.b §b.2 riga j solo se L6 introduce uno stimatore. Emendamenti delle tabelle condivise in J0t, dopo il ff di H0 di M3.h e di K0 di M3.k (punti 36 e 45): ADR-03.b §b.14 (righe dei generatori e di `mask.apply`, L15) e ADR-17.b §b.8 (riga di `mask.apply`).
- Decisioni L1…L15 in `docs/decisions/M3j-lacune.md`.
- Mappa `tests/trace/M3j.tsv` (scheletro in J0, prima unità di documenti, decisione 9; righe dei test aggiunte da ogni unità, verifica in J12) e la sua voce nel ciclo delle mappe di `tools/check.sh` (`step_trace`, accanto a M2, M3.a, M3.b e alle slice già registrate), scritta in J0.
- Codice (nomi indicativi, la scelta è dell'autore): `src/core/include/astro/mask.hpp`, `mask_types.cpp`, `mask_events.cpp`, `mask_raster.cpp`, `mask_morph.cpp`, `mask_feather.cpp`, `mask_gen_stars.cpp`, `mask_gen_luminance.cpp`, `mask_generators_seg.cpp`, `mask_paint_job.cpp`, `mask_import_job.cpp`, `mask_derive_job.cpp`, `mask_freeze_job.cpp`, `mask_ref.cpp`, `mask_apply.cpp`; con L13 P-B, `src/core/node.cpp` (J2r, modifica dichiarata).
- Test: fixture `FIX-SYN-MASK-01` (`tests/fixtures/syn_mask.hpp`, `syn_mask_scenes.hpp`), `tests/unit/test_mask_*.cpp`. Protocollo preregistrato: non previsto, perché ADR-09.b §b.4 assegna a C-11 solo classi B ed E; se J0 introduce un criterio S, J0e aggiunge `docs/evidence/M3j-protocollo.md` prima di ogni misura.
- Evidenza: `docs/evidence/M3j-J<n>.md` per unità, `docs/evidence/M3-j.md` per il gate; `docs/test-matrix.md` e `STATO.md` aggiornati.

## 5. Unità (ordine topologico)

### Metodo per ogni unità

Contratto letto; test scritti da un agente diverso dall'autore del codice e visti fallire; `codegraph impact` sui simboli toccati e rilancio dei test elencati; codice; `tools/check.sh` (modo a passi se oltre 600 s) e `tools/mutate.sh`; review con `tools/review.sh M3j-J<n>-roundN` (tetto 2 giri); record. Le soglie non si allentano dopo una misura. Il modello di ogni delega si legge da `tools/model-routing.tsv`. Test pesanti in esecuzione seriale, al 70% di CPU e RAM, temporanei in `tmp/`. Nessuna fusione prima del gate indicato in §2 per l'unità.

Ordine (dati): **J0 → {J0e, J1a}**; **J0t** dopo J0 e dopo il ff di H0 di M3.h e di K0 di M3.k (punti 36 e 45); **J1b** dopo J0 e dopo i testi di C-04 e C-09. Ramo base (codice su M3.a): **J2 → {J3, J5a, J5b} → J4** (J4 dopo J3) **→ J8a → J8b**; **J2r** (solo con L13 P-B) dopo J0, in parallelo con J2, prima di J8a; **J10** dopo J2 e J8a. Ramo generatori: **J7** dopo J5a e il Gate M3.e; **J6a** dopo J4 e il Gate M3.h (lista della pila, punto 29); **J6b** dopo il Gate M3.k. Giunzione: **J9a** dopo J6a, J6b, J7, J8b e J0t; **J9b** dopo J9a; **J11** dopo J9b (stesso `job_types.cpp`) e J10; **J12** dopo tutte → gate.

Parallelismo (regola del carico, deciso dal coordinatore, punto 10, e CLAUDE.md, «Modelli e parallelismo»: nessun numero fisso di unità attive, mai due sugli stessi file sorgente, un agente per worktree):

| Fase | Quando | Unità attive | File che si toccano | Test che partono prima del codice |
|---|---|---|---|---|
| 0 | subito | J0; poi J0e, J1a; J0t dopo il ff di H0 di M3.h e di K0 di M3.k; J1b quando esistono i testi di C-04 e C-09 | `docs/`, `tests/trace/M3j.tsv`, riga di `tools/check.sh`; `tests/fixtures/syn_mask*.hpp` | test rossi di J2, J3, J4, J5a, J5b, J8a appena J0 fissa tipi, schema e rasterizzatore, ciascuno nel ramo della sua unità (punto 34) |
| 1 | dopo J0e (Gate M3.a già DONE) | J2; J2r (solo con L13 P-B) | `mask.hpp`, `mask_types.cpp`, `image.hpp` (solo dichiarazioni); `node.cpp` | test di J3, J5a, J5b, J10; test di J2r (ricetta più profonda dello stack) |
| 2 | | J3, J5a, J5b | `mask_events.cpp`; `mask_morph.cpp`; `mask_feather.cpp` | test di J4 (strutture degli eventi committate da J3); test di J6a, J7 (rossi, in worktree) |
| 3 | | J4 | `mask_raster.cpp` | test di J8a |
| 4 | | J8a, poi J8b; J10 dopo J8a | `mask_paint_job.cpp`, `job_types.cpp`; `mask_import_job.cpp`, `job_types.cpp`; `mask_ref.cpp` | test di J8b, J9a, J11 (rossi, in worktree) |
| 5 | dopo il Gate M3.e | J7 | `mask_generators_seg.cpp` | test di J9a |
| 5h | dopo il Gate M3.h | J6a | `mask_gen_stars.cpp` | test di J9a |
| 6 | dopo il Gate M3.k | J6b; poi J9a, J9b, J11 | `mask_gen_luminance.cpp`; `mask_derive_job.cpp`, `job_types.cpp`, `operations.hpp`, `operations.cpp`; `mask_freeze_job.cpp`, `job_types.cpp`; `mask_apply.cpp`, `job_types.cpp`, `operations.hpp`, `operations.cpp` | test di J12 |
| 7 | | J12 | solo test e record | — |

Parallelo davvero: J3, J5a, J5b fra loro; J10 con J8b; J6a con J7 se il Gate M3.h arriva prima della fusione di J7; J6b con J6a o J7 se il Gate M3.k arriva prima della loro fusione. Codice preparato e test rossi nel proprio worktree prima del gate di §2 sono ammessi (decisione 18), la fusione no: un test rosso si fonde solo col codice che lo rende verde (punto 34). J8a, J8b, J9a, J9b, J11 condividono `job_types.cpp` e si fondono in quest'ordine; J9a e J11 condividono `operations.hpp` e `operations.cpp` (J11 dopo J9a). File condivisi da quasi ogni unità, fuori dalla regola «file distinti»: `src/core/CMakeLists.txt`, `tests/unit/CMakeLists.txt`, `docs/test-matrix.md`, `tests/trace/M3j.tsv`. Regola di fusione: ogni unità aggiunge solo le proprie righe, non riordina né modifica quelle altrui; rebase sul ramo aggiornato, conflitto risolto tenendo entrambe le aggiunte, `tools/check.sh --step build` prima del ff. La stessa regola vale con le altre slice su `job_types.cpp` e le mappe; su `operations.hpp` e `operations.cpp` vale in più l'ordine dei gate dei punti 36 e 45 (§2, «Confini condivisi»).

### Modelli per unità (si legge prima di ogni delega)

| Unità | Test (agente diverso dal codice) | Codice | Motivo |
|---|---|---|---|
| J0 | Opus | Opus | contratto scientifico nuovo (rasterizzatore esatto, bound del feather, politica di riordino, varianza di `mask.apply`), sezione «Maschere» di ADR-10, scheletro della mappa; revisione separata |
| J0e | n/d | n/d | emendamenti e decisioni: documenti del coordinatore; nessuna riga nel tsv |
| J0t | n/d | n/d | emendamenti di §b.14 e di ADR-17.b §b.8 dopo H0 e K0 (punti 36 e 45): documento del coordinatore; nessuna riga nel tsv |
| J1a | Opus | Opus | oracle geometrico in aritmetica intera e profilo del feather in razionali; oracle di J4, J5a, J5b |
| J1b | Opus | Opus | scene con segmentazione nota, liste stelle sintetiche, luminanza con verità |
| J2 | Sonnet | Sonnet | tipi, validazione, conversioni |
| J2r | Sonnet | Sonnet | visita iterativa della ricetta con uscita identica (solo con L13 P-B) |
| J3 | Sonnet | Sonnet | schema, limiti, serializzazione canonica |
| J4 | Opus | Opus | predicati geometrici esatti in interi a 64 e 128 bit, limiti senza overflow, regola dei bordi, versioni |
| J5a | Sonnet | Sonnet | morfologia a min/max, invert, combine, opacity |
| J5b | Opus | Opus | feather: profilo esatto, bound E, garanzia `[0, 1]` |
| J6a | Sonnet | Sonnet | stelle per riuso di C-04 (lettore di M3.e) e dei dischi di J4 |
| J6b | Sonnet | Sonnet | luminanza per riuso di C-09 (OK5 di M3.k), normalizzazione dichiarata |
| J7 | Opus | Opus | segmentazione su fondo e varianza (L6) |
| J8a, J8b, J9a, J9b | Sonnet | Sonnet | job, registro, memoria, persistenza (come B16) |
| J10 | Sonnet | Sonnet | riferimenti, politica, cicli |
| J11 | Opus | Opus | fusione con precedenza dell'invalidità, varianza e blocco fra canali per righe (L11 D) |
| J12 | Sonnet | Sonnet | end-to-end, solo test e record |

Nelle unità di soli test (J1a, J1b, J12) la colonna del codice vale per le correzioni dei test e il record, con lo stesso modello. Righe proposte per `tools/model-routing.tsv` (non modificato da questo piano):

```
J0	opus	opus
J1a	opus	opus
J1b	opus	opus
J2	sonnet	sonnet
J2r	sonnet	sonnet
J3	sonnet	sonnet
J4	opus	opus
J5a	sonnet	sonnet
J5b	opus	opus
J6a	sonnet	sonnet
J6b	sonnet	sonnet
J7	opus	opus
J8a	sonnet	sonnet
J8b	sonnet	sonnet
J9a	sonnet	sonnet
J9b	sonnet	sonnet
J10	sonnet	sonnet
J11	opus	opus
J12	sonnet	sonnet
```

Il prefisso `J` non collide con le righe esistenti (`U`, `B`) né con quelle proposte da M3.c (`C`). Ricognizione e passi meccanici (build, suite, mutazioni, conteggi): Haiku. Revisione: `tools/review.sh M3j-J<n>-roundN` (Argon; senza quota, Agent `oh-my-claudecode:code-reviewer` su Opus col prompt `tools/review-template.md`, artefatto in `.omc/artifacts/ask/`), tetto 2 giri.

### J0. Contratto C-11 — solo documento

Prima unità della slice, prima di ogni codice. Prerequisito: decisioni del coordinatore su L1…L15 registrate in `docs/decisions/M3j-lacune.md`. `docs/contracts/C-11-maschere.md` con gli undici campi di §10.1 e:

- modello: maschera f32 in `[0, 1]`, un piano (ADR-03.b §b.7), coordinate con origine 0 al centro del pixel (decisione 4; L4);
- schema degli eventi `astro.mask_events.v1`: tipi, parametri, unità, limiti (L13), ordine, revisione nei parametri dell'evento con la regola «revisione del padre + 1 ≤ N» (L2, L13), un evento per nodo con ingresso la maschera precedente (L1 D);
- rasterizzatore v1: regola di campionamento e dei bordi del brush e del poligono, aritmetica intera con la dimostrazione dei limiti (L4: orientamento in 64 bit, test della capsula in 128 bit, limiti di coordinata e di raggio di L13), identificatore e versione; versione ignota → stop; regola di ricostruzione dichiarata (§7.14);
- edit: morfologia (elemento strutturante, bordi), feather (metodo e profilo, L5), invert `1 − m`, combine (operatori ammessi, dichiarati), opacity `clip((1 − α) m_a + α m_b, 0, 1)` con `α` dichiarato (C-11 campo 6); nessun valore fuori intervallo prodotto da un operatore senza stop (ADR-03.b §b.7);
- generatori: definizione, ingressi, prerequisiti (luminanza senza stretch e senza curva; stelle dalla lista `astro.stars.v1` dell'immagine sorgente: della pila da `stack.stars` di M3.h, di un light solo per le maschere di quel light, L12 decisa (punto 29); oggetto con fondo dichiarato e varianza obbligatoria, L6; C-11 campo 2), valore sui pixel invalidi della sorgente (L7), parametri (L6, L12);
- persistenza (L1, L3, L9, L10) con l'ingresso mancante e il meccanismo di ricostruzione della catena scelto in L1; costruzione dei nodi delle maschere e dei consumatori come voci di `recipe_graph` e profondità della risoluzione secondo L13; politica di riordino come funzione pura (L8), cicli con `dag.cycle` di `recipe_graph::resolve`, asset mancante con gli esiti di L9; interfaccia di consumo e `mask.apply` con la varianza per righe (L11 D: riga `(1 − m)·ρ_x + m·ρ_z`; `variance_scope` dell'uscita; `z` funzione per pixel di `x` senza riferimento, `z` spaziale o di un altro ramo con riferimento, ingresso `marginal` senza il riferimento richiesto → `var.marginal_input` di ADR-17.b §b.8; condizione di `variance.fixed_weight_approximation`: la lineage della maschera condivide almeno una sorgente di ADR-17.b §b.1 con la lineage di `x` o di `z`, con la definizione delle sorgenti sul DAG);
- campo 9 secondo ADR-09.b §b.4: classi B ed E con la derivazione; ID dei test di §7 con i criteri;
- campo 10: codici (`mask.info`, `mask.edit_geometry`, `mask.edit_range` esistenti; nuovi proposti `mask.event_invalid`, `mask.event_limit`, `mask.rasterizer_version`, `mask.asset_missing`, `mask.asset_digest`, `mask.policy_missing`, `mask.transform_unsupported`, `mask.source_geometry`, `mask.source_lineage`, `mask.source_variance_absent`, `mask.ref_not_mask`, `mask.input_absent`; `dag.cycle`, `dag.missing_parent`, `input.missing`, `stars.none_detected`, `var.marginal_input` riusati), avvisi `mask.empty`, `mask.full`.

Stesso turno, stessa review: sezione «Maschere» di ADR-10 (§2, «Contratti assenti»); scheletro di `tests/trace/M3j.tsv` (§7, «Mappa di tracciabilità») e voce M3.j in `step_trace` di `tools/check.sh` (decisione 9: prima unità di documenti).

Review separata con `tools/review.sh M3j-J0-roundN`.

### J0e. Emendamenti, matrice, mappa — solo documenti

Dopo J0. Con review (`tools/review.sh M3j-J0e-roundN`). (1) ADR-03.b §b.7 secondo L2 (tabella di `mask_info`) e correzione della frase della riga 370 («Generatori, eventi, rasterizzatore, cicli di dipendenza e persistenza sono di C-11, ADR-04.b e M3.j»: la persistenza passa a C-11 e all'«Estensione M3.j» di ADR-04, la garbage collection con lease è un limite dichiarato del prodotto, punto 55 a); §b.13 solo se C-11 aggiunge un codice di limitazione. I criteri di T-M3A-TYP-10 cambiano prima di ogni misura (il test non esiste ancora: nessun allentamento). (2) ADR-04, «Estensione M3.j»: eventi nei parametri dei nodi secondo L1 (catena, un evento per nodo, limiti di L13), asset congelato come nodo con il digest della sorgente (L9), ingresso mancante (artefatto `present` del padre, di un riferimento di combine o della sorgente assente → stop `mask.input_absent` prima di ogni prenotazione), ricostruzione della catena col meccanismo scelto in L1 (esplicita, mai automatica: ADR-04 righe 201 e 259), asset congelato con gli esiti di L9 (`mask.asset_missing`, `mask.asset_digest`), recovery invariata, nessuna tabella nuova; ADR-04.a «Fuori da M2» (riga 323) resta valido per M2. (3) ADR-06, «Estensione M3.j»: per ogni job delle maschere ingresso residente, raster d'uscita `4·W·H`, buffer f64 del feather e della morfologia, elenco stelle, per `mask.apply` nessun buffer di righe (le righe di `x` e `z` sono funzioni pure valutate per pixel; si conta la memoria di lavoro per pixel dichiarata in C-11), con L1 R2 un solo raster di lavoro per la ricostruzione, minimo fattibile e stop prima di ogni prenotazione; residenza intera dichiarata (tile solo per il viewer, M4.e). (4) ID di §7 in `docs/test-matrix.md` come «PIANIFICATO — non eseguito», più la riga «T-FBK-01 (parte M3.j)». Nessun codice. Gli emendamenti di §b.14 e di ADR-17.b §b.8 non sono qui: sono J0t (punti 36 e 45).

### J0t. Emendamenti di §b.14 e di ADR-17.b §b.8 — solo documento

Dopo J0 e dopo il ff di H0 di M3.h e di K0 di M3.k, che emendano gli stessi testi prima di M3.j nella catena dei gate (dipendenza documentale, §2; punti 36 e 45). Con review (`tools/review.sh M3j-J0t-roundN`). (1) ADR-03.b §b.14 secondo L15: righe dei generatori e di `mask.apply`, in un blocco proprio sul testo fuso, senza toccare le righe di H0 e K0. (2) ADR-17.b §b.8, riga «fusione con maschera (`mask.apply`)»: ingresso `marginal` ammesso senza riferimento con `z` funzione per pixel di `x`, con riferimento altrimenti (§2, «Confini condivisi»), in un blocco proprio dopo le righe di K0. M3.i (I0), M3.l (DN0) e M3.m (SH0) partono dal testo lasciato da J0t. I criteri dei test delle righe nuove (T-M3J-GEN-*, T-M3J-APPLY-01) si fissano qui, prima di ogni misura. Prerequisito delle righe di codice di J9a e J11. Nessun codice.

### J1a. Fixture `FIX-SYN-MASK-01`, raster ed edit — ~400 righe, solo test

`tests/fixtures/syn_mask.hpp` e `tests/unit/test_syn_mask.cpp`, scritti da chi non scrive l'operatore. Event log sintetici: brush con raggio e tratti noti, poligoni convessi, concavi, autointersecanti, con vertici e lati su centri di pixel, fuori immagine, degeneri; casi al confine dei limiti di coordinata e di raggio di L13 (coordinate a ±2^25 unità di 1/256 di pixel, segmenti lunghi quanto il lato massimo, raggio massimo), dove un'aritmetica a 64 bit andrebbe in overflow; oracle in aritmetica intera esatta (interi di precisione arbitraria scritti nel test, non il tipo a 128 bit del prodotto) sulle coordinate a virgola fissa (L4), punto per punto; morfologia per forza bruta su min/max; profilo del feather calcolato in razionali (L5) su bordi dritti e sugli spigoli; combine, opacity, invert con valori dyadic e non dyadic; maschera vuota e tutta uno. Senza codice del prodotto.

### J1b. Fixture `FIX-SYN-MASK-01`, scene dei generatori — ~350 righe, solo test

`tests/fixtures/syn_mask_scenes.hpp`: gradiente di luminanza mono e RGB con pesi di C-09; liste stelle sintetiche nello schema `astro.stars.v1` (posizioni, FWHM, sature, `fit_failed`; lista della pila come la produce `stack.stars` di M3.h, lista di un light, geometria e chiave dell'immagine uguali e diverse da quelle della sorgente); scene con oggetto e fondo separabili per costruzione (fondo noto, varianza nota, oggetto con margine ≥ `k σ` più la tolleranza della soglia), pixel invalidi, coverage parziale, varianza assente; coppie `x`, `z` con righe note per J11: `z = f(x)` per pixel (curva per canale e mescolamento, anche su `x` `marginal` senza riferimento), `z` spaziale e `z` di un ramo fratello (con e senza riferimento), e un caso con ingressi che discendono dalla stessa pila e hanno master comuni, con la covarianza `Cov(x_p, z_p)` attesa scritta nel test (punto 65 b); maschere con lineage nota: derivata da `x`, da `z`, da un ramo fratello della stessa pila, da un'immagine indipendente, dipinta. Oracle delle righe e del blocco del pixel scritti nel test, senza librerie esterne né il codice di prodotto (punto 28). Dopo J0 e dopo che C-04 e C-09 fissano schema e luminanza.

### J2. Tipi delle maschere — ~250 righe

ID: ADR-03.b §b.7 (emendato da J0e), C-11 campi 2, 7, 10.
Fa: `coverage_plane` e `variance_plane` già distinti; `check_edit_mask`; `mask_info` con la tabella emendata e lo stop `mask.info`; conversione controllata fra un raster letto (FITS mono f32 `dimensionless`, senza `INVALID` e `VARIANCE`, L3) e `edit_mask`, con `mask.edit_range` su ogni valore fuori intervallo; `mask_ref` (chiave, politica, trasformazione `identity`). Nessuna API che riceva un `edit_mask` e un riferimento non costante a `image`, `invalid_mask`, `coverage_plane` o `variance_plane` (controllo della review, ADR-03.b §b.7).
Test: T-M3A-TYP-09, T-M3A-TYP-10 (criteri emendati), T-M3J-TYPE-01.

### J2r. Risoluzione iterativa della ricetta — ~120 righe, solo con L13 P-B

ID: ADR-05.a riga 69 (`dag.cycle`, `dag.missing_parent`), T-M2B-05; L13 P-B. Codice su M2: fusione dopo J0 (Gate M3.a DONE). Modifica dichiarata del confine condiviso `node.cpp` (§2).
Fa: `resolver::visit` (`node.cpp:258-283`) con una pila esplicita sullo heap al posto della ricorsione: stessa firma di `recipe_graph::resolve`, stesso ordine di `order` (padri prima dei figli, visita in ordine di identificativo e di ingresso), stessi codici e contesti (`dag.cycle` con `nodo`, `dag.missing_parent` con `padre` e `figlio`). Nessun limite di profondità nella risoluzione: il limite delle catene di maschere è di costo (L13).
Test: T-M3J-RES-01 (uscita identica su tutte le ricette dei test esistenti di `recipe_graph`; catena di profondità oltre lo stack dei thread risolta senza crash; ciclo e padre assente con gli stessi codici e contesti), più `test_dag` (T-M2B-05) e gli altri utenti di `recipe_graph` (§2) rilanciati.

### J3. Event log serializzato — ~300 righe

ID: C-11 campo 8 («eventi ordinati, nessuna dipendenza dall'ordine di UI non registrato»), §7.14.
Fa: strutture degli eventi; validazione (tipi noti, parametri finiti, coordinate e raggi entro i limiti di L13, riferimenti di combine e opacity a chiavi di nodi maschera); serializzazione JCS di un evento nei parametri del nodo, con la maschera precedente come ingresso (L1 D); revisione scritta nei parametri dell'evento (L2) e funzione pura di controllo sui soli parametri del padre: revisione = revisione del padre + 1, altrimenti `mask.event_invalid`; revisione > `N` (L13) → `mask.event_limit` (controllo locale, nessuna visita della catena); stop prima di ogni allocazione del raster. La profondità della ricorsione di `recipe_graph::resolve` non è di questa unità: L13-P (P-B: J2r).
Test: T-M3J-EVT-01.

### J4. Rasterizzatore v1 di brush e poligono — ~350 righe

ID: C-11 campi 6-8; §7.14 (versione del rasterizzatore).
Fa: brush (unione di capsule con valore e modo dichiarati) e poligono (regola di riempimento dichiarata) in aritmetica intera a virgola fissa (L4): orientamento e prodotti scalari in `int64` (differenze ≤ 2^26, prodotti ≤ 2^53), test della capsula `cross² ≤ r²·|b − a|²` in interi a 128 bit (prodotti ≤ 2^107 < 2^127), con i limiti di L13 e la dimostrazione di C-11 richiamati da `static_assert` sui limiti; regola dei centri sul bordo; clipping all'immagine; registro delle versioni con v1 e stop `mask.rasterizer_version` per una versione ignota; nessuna versione sostituita in silenzio.
Test: T-M3J-RAST-01 (con i casi al confine dei limiti), T-M3J-RAST-02 (parte funzione pura; la parte nodo e ricostruzione dichiarata è in J8a).

### J5a. Morfologia, invert, combine, opacity — ~300 righe

ID: C-11 campi 4, 6, 7.
Fa: erosione, dilatazione, apertura, chiusura a scala di grigi (min/max) con elemento strutturante a disco intero; bordi secondo J0; invert; combine con gli operatori dichiarati in J0; opacity con `α` dichiarato. Valori in `[0, 1]` per costruzione; un valore fuori intervallo è stop, mai clip silenzioso (la clip di opacity è quella della formula di C-11).
Test: T-M3J-EDIT-01, T-M3J-EDIT-02.

### J5b. Feather — ~250 righe

ID: C-11 campo 6 («il feather non deve creare valori fuori intervallo»); ADR-09.b §b.4 riga C-11 (profilo E).
Fa: il metodo di L5 in f64, un solo arrotondamento a f32 per passata; regola dei bordi dichiarata; garanzia `[0, 1]` dimostrata nel contratto (monotonia dell'arrotondamento IEEE), verificata sui casi avversi.
Test: T-M3J-FEAT-01.

### J6a. Generatore di stelle — ~200 righe

ID: F-POST-08.a.1; C-11 campo 2; P-STAR-MASK (`F-POST-08.a.1 requires_when F-REG-01`). Codice su M3.e (lettore di `astro.stars.v1`, E9) e M3.h (lista della pila, H7d/H9s; punto 29): fusione dopo il Gate M3.h.
Fa: funzione pura: dischi di J4 dalla lista `astro.stars.v1` dell'immagine sorgente (della pila, da `stack.stars` di M3.h; di un light solo per maschere di quel light; L12, punto 29), raggio `k · FWHM` con `k` dichiarato, fattore dichiarato per le sature, raggio fisso dichiarato per le stelle senza FWHM (`fit_failed`); geometria della lista (larghezza, altezza, `roi`) diversa da quella dell'immagine sorgente → `mask.source_geometry`. Maschera vuota o piena: avviso, non stop. La lista vuota non esiste: zero stelle è lo stop `stars.none_detected` di M3.e, che si propaga (nessun artefatto da leggere); lo stesso per una pila `median` o `winsorized`, su cui `stack.stars` si ferma con `var.marginal_input` (O5 di `plans/M3h.md` §3).
Test: T-M3J-GEN-02.

### J6b. Generatore di luminanza — ~150 righe

ID: F-POST-08.a.1; C-11 campo 2. Codice su M3.k (luminanza OK5): fusione dopo il Gate M3.k.
Fa: funzione pura: `I` dalla funzione di C-09 (OK5 di M3.k), normalizzazione `clip((I − b)/(w − b), 0, 1)` con `b < w` dichiarati e la clip come parte dichiarata della formula, conteggio dei pixel fuori da `[b, w]` nel report; ingressi lineari e non lineari (nessuno stretch richiesto), con `lin` letta dall'immagine e `unknown` → stop della riga di L15 (D1 di `plans/M3k.md` §3); nessuna curva (§2, «Perché F-POST-02.a»). Valore sui pixel invalidi secondo L7, conteggio nel report.
Test: T-M3J-GEN-01.

### J7. Generatori di oggetto e di sfondo — ~350 righe

ID: F-POST-08.a.1; C-11 campi 2-3. Codice su M3.e (funzione pura del fondo, E5): fusione dopo il Gate M3.e.
Fa: secondo L6: oggetto come soglia sulla significatività `(x − b̂)/σ` rispetto al fondo `b̂` (valore della funzione di E5) e a `σ` dal piano di varianza, più la morfologia di J5a; varianza assente → `mask.source_variance_absent`, nessuna stima sostitutiva; `σ` per pixel è la radice del piano in ogni portata, `variance.scope_unknown` compresa (punto 16: il piano è conservato com'è; il generatore non propaga varianza, quindi non scrive una portata); la maschera è una classificazione e non una misura di C-04, quindi il codice di protezione dell'antenato lineare di M3.l (punto 35) non la riguarda; sfondo come composizione dichiarata di maschere passate come argomenti. Nessuno stimatore nuovo se L6 resta A (ADR-09.b §b.2 riga j). Valore sui pixel invalidi secondo L7.
Test: T-M3J-GEN-03.

### J8a. Job delle maschere dipinte — ~300 righe

ID: §7.14, C-11 campi 8, 10; BASE §3.3; ADR-06 «Estensione M3.j». Codice su M3.a: fusione dopo J4.
Fa: operatore `mask.paint`: radice (raster vuoto della geometria dichiarata, revisione 1) oppure un evento applicato alla maschera precedente, che è l'ingresso del nodo (L1 D); il costruttore restituisce una voce `recipe_entry` con identificativi locali (§2, «Confini condivisi»), applica il controllo di revisione di J3 sui parametri della voce precedente, e il nodo entra nello store con `recipe_graph::resolve` e `apply_recipe`; il job ripete il controllo sul nodo padre letto dallo store (`get_node`, una lettura); `codegraph impact recipe_graph` più il `grep` di §2 e rilancio dei test elencati; voce in `registered_job_types()` con costruttore del job minimo; piano di memoria con stop prima di ogni prenotazione; artefatto raster (L3) con la scrittura atomica dello store; provenance con sorgente, revisione, rasterizzatore e digest dell'evento. Riapertura: stessa chiave, stesso raster. Artefatto `present` della maschera precedente assente → stop `mask.input_absent` prima di ogni prenotazione; ricostruzione col meccanismo di L1 (con R2: richiesta esplicita del chiamante sul job del nodo, ripetizione degli eventi dal primo antenato con artefatto presente in un solo raster di lavoro, al più `N − 1` eventi, pubblicazione del solo nodo richiesto, antenati ripetuti nella provenance; artefatto di un riferimento di combine assente → `mask.input_absent`, non ripetuto); risultato bit-identico al percorso incrementale.
Test: T-M3J-NODE-01, T-M3J-MEM-01 (parte dipinte), T-M3J-JOB-01 (parte dipinte), T-M3J-RAST-02 (parte nodo).

### J8b. Import, report, riapertura delle dipinte — ~300 righe

ID: §7.14, C-11 campi 9, 10. Codice su M3.a: fusione dopo J8a (stesso `job_types.cpp`).
Fa: operatore `mask.import` (se L10 resta A): FITS mono f32 come input originale, conversione di J2, nessuna scala implicita; voce nel registro; piano di memoria; originale mancante → `input.missing`. Report delle maschere (frazione di copertura, avvisi `mask.empty`, `mask.full`) per dipinte e importate. Riapertura del progetto e undo/redo di un evento sulle dipinte.
Test: T-M3J-PERS-01 (dipinte), T-M3J-ASSET-01 (parte importate), T-M3J-MEM-01 (parte importate), T-M3J-JOB-01 (parte importate), T-M3J-REP-01 (parte dipinte e importate).

### J9a. Job dei generatori — ~300 righe

ID: F-POST-08.a.1; BASE §3.3; ADR-03.b §b.14 (emendamento di J0t). Codice su M3.e (formato `json` di E4j, lettore di E9), M3.h (`stack.stars`, H7d/H9s; fase della pila), M3.k (J6b): fusione dopo il Gate M3.k.
Fa: operatore `mask.derive` con il generatore nei parametri, costruito come voce di `recipe_graph` (§2); gli edit dopo sono nodi della catena (L1 D, L2); immagine o lista sorgente senza artefatto `present` → `mask.input_absent` (la sorgente non si ricostruisce qui: si riesegue il job del suo slot); ingressi: immagine sorgente (FITS) e, per le stelle, la lista `astro.stars.v1` letta col confine `json` di M3.e (decisioni 8 e 14); regola di L12 (punto 29): la lista deve essere quella dell'immagine sorgente della maschera (per la pila, artefatto del nodo `stack.stars` il cui ingresso è il nodo della pila; per un light, del nodo di detection di M3.e su quel light; confronto della chiave e del digest dell'immagine nella lista), altrimenti `mask.source_lineage`; righe di L15 nella tabella delle operazioni (`operations.hpp`, `operations.cpp`: dopo H3 di M3.h e K5 di M3.k, prima di I3 di M3.i, DN4 di M3.l e SH3 di M3.m; punti 36 e 45); voce nel registro; piano di memoria: riempie il campo del piano di memoria del registro per `mask.derive` (campo aggiunto alla base da un'unità anticipata di M3.k (KM), punto 63 b; dipendenza dichiarata); provenance con la chiave della sorgente.
Test: T-M3J-PERS-01 (derivate), T-M3J-MEM-01 (parte derivate), T-M3J-JOB-01 (parte derivate), T-M3J-REP-01 (parte derivate), T-M3J-GEN-02 (parte nodo: lista di un'altra immagine, per esempio di un light usata per una pila → `mask.source_lineage`; stop di zero stelle a monte propagato).

### J9b. Asset congelato — ~250 righe

ID: §7.12 invariante 14; C-11 campo 10 («Asset mancante: nodo invalido»); L9. Codice su J9a: fusione dopo J9a.
Fa: operatore `mask.freeze` con chiave e digest del raster sorgente (un nodo `mask.derive` o una catena su di esso), costruito come voce di `recipe_graph`; voce nel registro; piano di memoria. Con l'artefatto congelato mancante il job si riesegue sul suo slot (la recovery marca, non riesegue) e, secondo L9 A e il meccanismo di L1: artefatto della sorgente presente con digest uguale → pubblicato; digest diverso → `mask.asset_digest`; artefatto della sorgente assente → con L1 R2 la sorgente si ricalcola con la stessa ripetizione di J8a (stessa funzione, nessuna copia) e si confronta il digest; ripetizione impossibile (immagine della sorgente senza artefatto, `input.missing` a monte) → `mask.asset_missing` con la causa nel dettaglio. Mai un'altra sorgente.
Test: T-M3J-ASSET-01 (parte congelate), T-M3J-PERS-01 (congelate), T-M3J-MEM-01 (parte congelate), T-M3J-JOB-01 (parte congelate).

### J10. Riferimenti, politica di riordino, cicli — ~300 righe

ID: G-MASK; §7.12 invarianti 2 e 13; §11.11 riga «Maschera derivata dopo un riordino». Codice su M2, M3.a: fusione dopo J8a.
Fa: `mask_ref` risolto in ingresso nominato `mask` del consumatore; nodo citato non `mask.*` → `mask.ref_not_mask`; politica obbligatoria, assente → `mask.policy_missing` alla costruzione del nodo consumatore; esito dopo riordino (conservata, rigenerata, stop) come funzione pura (L8) che riceve la nuova sorgente dal chiamante; cicli: i nodi delle maschere e dei consumatori sono voci di `recipe_graph` con identificativi locali (§2, «Confini condivisi»), e `recipe_graph::resolve` dà `dag.cycle` (`node.cpp:266`, T-M2B-05): maschera che dipende da sé, dal consumatore o da una combinazione reciproca; nello store un ciclo non si esprime con chiavi di contenuto (`put_node` e `apply_recipe` rifiutano un padre assente, `dag.missing_parent`); `codegraph impact recipe_graph` più il `grep` di §2; geometria diversa → `mask.edit_geometry`; trasformazione non identità → `mask.transform_unsupported`. Nessun legame relativo nella ricetta o negli slot, nessun controllo alla pubblicazione del candidato (M3.r, F-ANA-04.a; §12): slot e percorso di pubblicazione non si toccano; `recipe_graph` si usa senza modificarlo (salvo J2r).
Test: T-M3J-REF-01, T-M3J-CYC-01, T-M3J-REORD-01 (parte funzione pura).

### J11. Primitive di consumo e operatore `mask.apply` — ~350 righe

ID: G-MASK; C-11 campo 7 e nota finale di §10.12 («Un pixel con maschera di editing alta e invalidità vera resta invalido»); ADR-03.b §b.7 («La precedenza sui dati la verifica G-MASK in M3.j»); C-09 campo 7 (applicazione con maschera, rinviata da M3.k); ADR-17.b §b.1, §b.7, §b.8 (riga di J0t). Codice su M3.d (D6), M3.g (G7) (righe), M3.h (H7c, offerta O6: covarianza con master comuni), M3.k (righe dell'uscita, OK2), M3.c (`variance_scope`, C4v): fusione dopo il Gate M3.k (che segue il Gate M3.h).
Fa: `check_edit_mask` già in J2; primitiva di fusione per campione esportata (`mask_blend_sample`, nome proposto) col contratto di §3, riga «Primitive di consumo»: funzione pura scalare in f64, selezione esplicita per copia (`m = 0` → `x`, `m = 1` → `z`), `y = x + m·(z − x)` altrimenti, nessun arrotondamento al `sample_type` (lo fa il chiamante una volta), invalidità bit a bit `inv_y = inv_x ∪ (m > 0 ? inv_z : ∅)`, nessuna varianza né riga in ingresso o in uscita: la maschera entra nei campioni una sola volta, qui, e il consumatore la porta nella varianza e nelle righe coi propri coefficienti (M3.l DN8, M3.m SH4, SH5a, SH5b, M3.n); C-11 lo dichiara; selezione binaria `m ≥ t` senza effetto sull'invalidità; operatore `mask.apply` (immagine originale, immagine elaborata, maschera) con geometria, layout e coverage di `x` e `z` controllati (stop in C-11), campioni e invalidità con la primitiva sopra (campione e varianza NaN sui pixel invalidi), varianza e blocco fra canali dalla riga `(1 − m)·ρ_x + m·ρ_z` (L11 D), righe dell'uscita esposte come funzioni pure, `variance_scope` secondo C-11; `x` o `z` senza piano `VARIANCE` → uscita senza piano (`variance.absent` derivato), mai un piano parziale (R4 di `plans/M3o.md` §3); piano con portata assente (`variance.scope_unknown`, punto 16) → stop prima di ogni calcolo (codice in C-11); `z` funzione per pixel di `x` (catena di operatori per pixel di ADR-17.b §b.7 su `x`, letta dal DAG) → Jacobiano per pixel `(1 − m)·I + m·J_p` sul blocco del pixel, senza riferimento; `z` spaziale o di un altro ramo, con `x` o `z` che discendono da una pila: `Cov(x_p, z_p)` dal fornitore H7c di M3.h (offerta O6, termine dei master comuni; punto 65 b), mai dalle sole righe di G7; `z` spaziale o di un altro ramo senza riferimento su ingresso `marginal` → `var.marginal_input`; `measure` = `merge_measure` degli ingressi (un codice memorizzato a monte, compreso quello di protezione dell'antenato lineare di M3.l, punto 35, passa senza regole di M3.j) più `variance.fixed_weight_approximation` quando la lineage della maschera condivide almeno una sorgente di ADR-17.b §b.1 con la lineage di `x` o di `z` (sorgenti: input originali delle catene di calibrazione e immagini importate fra gli antenati, raccolti con una visita iterativa degli ingressi via `get_node`, nessuna API nuova dello store); predicato esportato (`mask_shares_source`, nome proposto) per i consumatori delle primitive e per la «selezione dipendente dai dati» di M3.i (una sola implementazione, divergenza 7 di §3); riga di L15 (J0t) e voce nel registro.
Test: T-M3J-APPLY-01, T-M3J-JOB-01 (parte `mask.apply`, T-M3BASE-23 compreso).

### J12. Trasporto, lineage e riordino end-to-end — ~300 righe, solo test

ID: G-MASK; T-FBK-01 parte M3.j; §11.11.
Fa: catena sintetica pila → curva (M3.k) → maschera derivata e maschera dipinta → `mask.apply` della curva con maschera (J11) → riapertura; riordino con politica `frozen_asset` e `derived_generator` attraverso la funzione pura di J10; lineage nella provenance del consumatore; undo di un evento; guasti sul percorso del prodotto (asset mancante, digest diverso, rasterizzatore ignoto, ciclo, politica assente, valore fuori intervallo da un operatore) con il contatore che prova che nessun percorso alternativo parte; T-M2F-02 rieseguito sui job delle maschere; verifica finale di `M3j.tsv` con i due comandi della decisione 32 (§9, punto 6) sui junit del run completo del gate: `python3 -S tools/trace.py check --stage M3.j --map tests/trace/M3j.tsv --build-dir build/dev --ctest-junit tmp/dev-full-junit.xml` e `python3 -S tools/trace.py check --stage M3.j --map tests/trace/M3j.tsv --build-dir build/release --ctest-junit tmp/release-junit.xml`, entrambi con uscita 0 e «0 non coperti».
Test: T-M3J-GMASK-01, T-M3J-REORD-01 (parte end-to-end), T-M3J-FBK-01.

## 6. Contratto scientifico per unità

Il testo normativo sarà C-11 (J0); qui solo cosa le unità devono rendere verificabile.

| Aspetto | Regola |
|---|---|
| Modello | Maschera `m` f32 in `[0, 1]` per pixel, un piano, preferenza o segmentazione, non verità semantica né alpha, invalidità o coverage (C-11 campi 1, 3; ADR-03.b §b.7, §b.12) |
| Unità | Adimensionale; coordinate in pixel, origine 0 al centro del pixel (L4) |
| Ipotesi | Rasterizzazione deterministica e bit-esatta per una versione del rasterizzatore; generatori come classificazione su grandezze di altri contratti (C-09, C-04, piano di varianza), senza stimatori propri (ADR-09.b §b.2 riga j; L6) |
| Casi degeneri | Maschera vuota o tutta uno: avviso; poligono degenere: nessun pixel, avviso; nessuna stella: stop di zero stelle (`stars.none_detected`, regola di M3.e riusata da `stack.stars`) propagato, nessuna maschera (L12); sorgente con pixel invalidi: valore di L7, contato |
| Errore | Stop tipizzati prima di ogni allocazione del raster (eventi, limiti, versione, geometria, politica, ciclo, ingresso mancante, asset, varianza assente); nessuna sostituzione e nessuna ricostruzione automatica: un ingresso mancante è uno stop e la ricostruzione è esplicita (L1); un asset mancante non si rigenera da un'altra sorgente (solo ricalcolo dalla stessa con digest uguale, L9), una versione ignota non usa la v1, una politica assente non diventa `frozen` |
| Invalidità | Separata e prevalente: `inv_y = inv_x ∪ (m > 0 ? inv_z : ∅)`; un pixel invalido di `x` resta invalido anche con `m = 1`; un `z` invalido non invalida dove `m = 0`, perché lì l'uscita è `x` per selezione (C-11 campo 7) |
| Varianza di `mask.apply` | Riga `(1 − m)·ρ_x + m·ρ_z` con `m` costante (ADR-17.b §b.1, regola della catena); `Var(y_p) = Σ_s ρ_{y_p,s}² v_s`; con `z` funzione per pixel di `x` la riga è `((1 − m)·I + m·J_p)` volte la riga di `x_p`, quindi `Cov(y_p) = J_y Σ_p J_yᵀ` col solo blocco del pixel; `fixed_weight_approximation` se la lineage della maschera condivide una sorgente di ADR-17.b §b.1 con quella di `x` o di `z`; nessun limite superiore e nessun codice nuovo (L11 D); ingresso senza piano → uscita senza piano (`variance.absent`), portata assente (punto 16) → stop; nella primitiva di fusione la maschera pesa solo i campioni, una volta |
| Riproducibilità | Stesso nodo → stesso raster dopo riapertura, con la cache rimossa e dopo undo/redo; nessun seed (nessun metodo stocastico in P0) |
| Quando produce scienza | Mai da sola: pesa o seleziona l'effetto di un consumatore; il consumatore dichiara l'approssimazione con la condizione delle sorgenti condivise (ADR-17.b §b.1), valutata dal predicato di J11 |

## 7. Test e misure

Nessun test di M3.j è oggi in `docs/test-matrix.md` salvo T-M3A-TYP-09 e T-M3A-TYP-10 (righe 160-161, unità M3.j); `grep -n "M3.j" docs/test-matrix.md` non dà altre righe. **Da aggiungere alla matrice** (J0e), criteri fissati in C-11 campo 9 prima della misura:

| ID | Verifica | Classe | Unità |
|---|---|---|---|
| T-M3A-TYP-09 | Tipi distinti, `check_edit_mask` (ADR-03.b §b.10) | B | J2 |
| T-M3A-TYP-10 | `mask_info` con la tabella emendata (L2) | B | J2 |
| T-M3J-TYPE-01 | Conversione raster ↔ `edit_mask`: valori `−0`, 0, 1, `nextafter(1, 2)`, `NaN`, ±Inf; raster con `INVALID` o `VARIANCE`; `mask_ref` senza politica | B | J2 |
| T-M3J-EVT-01 | Schema: ogni campo mancante, non finito, fuori limite, uno alla volta; limiti al confine e confine + 1 senza allocazione (contatore del pool), revisione `N` e `N + 1` compresa; revisione diversa da quella del padre + 1 → `mask.event_invalid` (sui parametri della voce precedente e sul nodo padre letto dallo store); stessa sequenza → stessa chiave; un evento in più o permutato → chiave diversa | B | J3 |
| T-M3J-RAST-01 | Brush e poligono contro l'oracle intero di J1a: 0 differenze bit a bit, centri sul bordo, autointersezioni, fuori immagine, degeneri, coordinate e raggi al confine dei limiti di L13 (dove 64 bit andrebbero in overflow) | B | J4 |
| T-M3J-RAST-02 | Versione ignota → `mask.rasterizer_version` senza raster; nodo v1 riletto dopo l'aggiunta di una versione di test; ricostruzione dichiarata = nodo nuovo con revisione e provenance | B | J4, J8a |
| T-M3J-EDIT-01 | Morfologia contro forza bruta, bordi | B (bit-identità) | J5a |
| T-M3J-EDIT-02 | Invert, combine, opacity: 0 sui casi dyadic, regola I altrove (ADR-17.b §b.10) più mezzo ulp f32; valori in `[0, 1]` | E | J5a |
| T-M3J-FEAT-01 | Profilo del feather contro il profilo esatto di J1a su bordi dritti e spigoli; nessun valore oltre 1 o sotto 0 sui casi avversi (tutto uno, valori `nextafter(1, 0)`); costante preservata ai bordi | E, B | J5b |
| T-M3J-GEN-01 | Luminanza su gradiente mono e RGB, lineare e non lineare: valori contro l'oracle (C-09 più normalizzazione con clip dichiarata) con la tolleranza di C-09; conteggio dei pixel fuori da `[b, w]`; pixel invalidi (L7) | E, B | J6b |
| T-M3J-GEN-02 | Stelle: dischi contro l'oracle; sature con il fattore dichiarato; `fit_failed` con il raggio fisso; geometria della lista diversa → `mask.source_geometry`; nel nodo: lista della pila da `stack.stars` accettata; lista di un light usata per la pila (o di un'altra immagine) → `mask.source_lineage`; lista di un light per una maschera di quel light accettata; stop di zero stelle a monte propagato senza maschera | B | J6a, J9a |
| T-M3J-GEN-03 | Oggetto e sfondo su scene separabili: appartenenza esatta; invalidi e coverage parziale; varianza assente → `mask.source_variance_absent` senza raster | B | J7 |
| T-M3J-NODE-01 | Ogni parametro del nodo (evento, maschera precedente, generatore, versione, politica nei consumatori) cambia la chiave; un cambio della maschera rinnova solo i discendenti (§7.12 invarianti 1, 2) | B | J8a |
| T-M3J-PERS-01 | Riapertura: stesso digest del raster; artefatto di un nodo intermedio rimosso e recovery → il job del nodo successivo si ferma con `mask.input_absent` senza prenotazioni; ricostruzione col meccanismo di L1 (con R2: richiesta esplicita, antenati ripetuti nella provenance) → raster bit-identico a quello incrementale (dipinte e derivate; per le congelate secondo L9); undo/redo di un evento → raster della revisione (§7.12 invarianti 5, 8) | B | J8b, J9a, J9b |
| T-M3J-ASSET-01 | Criterio legato a L9 A, L10 A e L1: artefatto congelato mancante con artefatto della sorgente presente e digest uguale → pubblicato bit-identico; sorgente assente e ricalcolabile col meccanismo di L1 (R2) con digest uguale → pubblicato; digest diverso → `mask.asset_digest`; sorgente non ricalcolabile (immagine senza artefatto, `input.missing` a monte) → `mask.asset_missing` con la causa nel dettaglio; originale importato mancante → `input.missing`; mai un'altra sorgente; asset congelato non rimosso dalla recovery (§7.12 invariante 14). Con L9 B: artefatto congelato mancante → sempre `mask.asset_missing`. Con L10 B: resta il solo caso del congelato | B | J8b, J9b |
| T-M3J-MEM-01 | Piano di memoria di ogni job delle maschere: minimo − 1 → stop prima di ogni prenotazione; minimo → esecuzione | B | J8a, J8b, J9a, J9b, J11 |
| T-M3J-JOB-01 | Voci del registro nella suite di conformità (T-M3BASE-01…23 per voce; la 23, OB-20, vale per `mask.apply`, che pubblica un'`image`) | B | J8a, J8b, J9a, J9b, J11 |
| T-M3J-REP-01 | Report e provenance: sorgente, revisione, rasterizzatore, digest degli eventi, frazione di copertura, avvisi `mask.empty`, `mask.full` | B | J8b, J9a |
| T-M3J-REF-01 | Consumatore: geometria diversa, nodo citato non maschera, politica assente (stop alla costruzione), trasformazione non identità | B | J10 |
| T-M3J-CYC-01 | Cicli nella ricetta con identificativi locali: auto-riferimento, maschera derivata dal consumatore, combinazione reciproca → `dag.cycle` da `recipe_graph::resolve`, nessun nodo nello store; nello store: nodo maschera con un padre non presente → `dag.missing_parent` da `put_node` e da `apply_recipe` (con chiavi di contenuto un ciclo non si esprime). Nessun controllo alla pubblicazione del candidato (M3.r, §12) | B | J10 |
| T-M3J-RES-01 | Solo con L13 P-B: `recipe_graph::resolve` iterativa con uscita identica (ordine, chiavi) su tutte le ricette dei test esistenti; catena più profonda dello stack dei thread risolta senza crash; `dag.cycle` e `dag.missing_parent` con gli stessi contesti | B | J2r |
| T-M3J-REORD-01 | Riordino: `frozen_asset` → stesso digest; `derived_generator` → rigenerata con chiave nuova e motivo nella provenance; nessuna politica → stop | B | J10, J12 |
| T-M3J-APPLY-01 | Fusione: `m = 0` → `x` bit-identico anche con `z` invalido; `m = 1` → `z` bit-identico; `x` invalido con `m = 1` → invalido; `z` invalido con `m = 1` e con `0 < m < 1` → invalido; varianza e blocco fra canali contro l'oracle delle righe di J1b (curva per canale e mescolamento), regola I di ADR-17.b §b.10; caso a master comuni (ingressi dalla stessa pila, `Cov(x_p, z_p)` dal fornitore H7c) contro l'oracle di J1b; `fixed_weight_approximation` con maschera derivata da `x`, da `z` e da un ramo fratello della stessa pila, assente con maschera da un'immagine indipendente e con maschera dipinta; `z` per pixel su `x` `marginal` senza riferimento → accettato, varianza contro l'oracle del blocco del pixel; `z` spaziale o di un altro ramo su `marginal` senza riferimento → `var.marginal_input`; `x` o `z` senza `VARIANCE` → uscita senza piano e `variance.absent`, nessun piano parziale; piano con portata assente → stop senza artefatto; codice memorizzato a monte (uno qualunque della lista) presente in `measure` d'uscita; primitiva: `m = 0` e `m = 1` per copia (`−0` conservato), `0 < m < 1` contro l'oracle razionale sui casi dyadic, nessun arrotondamento al `sample_type` dentro la primitiva, invalidità bit a bit; predicato delle sorgenti condivise vero e falso sulle lineage di J1b | B, E | J11 |
| T-M3J-GMASK-01 | G-MASK end-to-end: trasporto, lineage, riapertura, undo | B | J12 |
| T-M3J-FBK-01 | T-FBK-01 parte M3.j: guasti sul percorso del prodotto, nessun percorso alternativo (contatore del `fault_injector`) | B | J12 |

- **Fixture**: `FIX-SYN-MASK-01` (J1a, J1b). Verità scritta nel test, non col codice del prodotto (`docs/test-matrix.md`, «Regole»).
- **Classi** (ADR-09.b §b.3, §b.4 riga C-11): B per raster, riapertura, cicli, asset, stop; E per feather, opacity, combine e luminanza. Nessuna classe S, P, R o C: nessun protocollo preregistrato (§4).
- **Dato reale**: non necessario (`plans/M3.md`, tabella «Test, verità di riferimento e dati», riga j). Nessun dato pubblico blocca M3.j.
- **Riesecuzioni**: `test_image` (J2), suite di conformità e i test di `codegraph impact registered_job_types` (J8a, J8b, J9a, J9b, J11), `test_import`, `test_inventory`, `test_calibration_analysis_u6` e T-M2R1-05, T-M3A-TYP-18 quando J9a e J11 toccano `operations.cpp`; test di `test_dag.cpp` (T-M2B-05) e degli altri utenti di `recipe_graph` (§2) in J8a, J10 e J2r; T-M2F-02 (J12).

### Mappa di tracciabilità `tests/trace/M3j.tsv`

Scheletro in J0 (decisione 9, prima unità di documenti); ogni unità aggiunge i propri token; righe con lo stesso ID fuse (una riga per ID); verifica in J12.

| ID | Test (token) | Unità |
|---|---|---|
| F-POST-08.a.1 | T-M3J-TYPE-01, EVT-01, RAST-01, RAST-02, EDIT-01, EDIT-02, FEAT-01, GEN-01, GEN-02, GEN-03, NODE-01, PERS-01, ASSET-01, MEM-01, JOB-01, REP-01, REF-01, CYC-01, REORD-01, APPLY-01, GMASK-01, FBK-01; T-M3A-TYP-09, TYP-10; RES-01 solo con L13 P-B | J2…J12 |
| G-MASK | T-M3J-REF-01, CYC-01, REORD-01, APPLY-01, PERS-01, ASSET-01, GMASK-01; T-M3A-TYP-09 | J8b…J12 |
| M3.j | (aggregato) | — |
| C-11 | i test che verificano il campo 9: RAST-01, RAST-02, EDIT-01, EDIT-02, FEAT-01, GEN-01…03, PERS-01, CYC-01, ASSET-01, APPLY-01 | J0 (riga), J4…J11 |
| ADR-03.b | righe di `M3a.tsv`…`M3k.tsv` più T-M3A-TYP-09, TYP-10 | J0, J2 |
| ADR-10 | righe di `M3g.tsv` e `M3k.tsv` più T-M3J-APPLY-01, GMASK-01 (sezione «Maschere», J0) | J0, J11, J12 |
| ADR-17.b | righe di `M3a.tsv`…`M3k.tsv` più T-M3J-APPLY-01 (riga di §b.8 di J0t) | J0, J11 |
| F-POST-02.a, F-POST-04.a, F-POST-06.a.1, C-09, G-NOISE-NL, M3.k | righe di `M3k.tsv` al Gate M3.k | J0 (scheletro), J12 (righe copiate) |
| F-REG-01…03, F-STK-01…03, C-04…C-07, G-NOISE-L, G-PSF, G-WCS, M3.e…M3.h | righe di `M3e.tsv`…`M3h.tsv` | J0 (scheletro), J12 (righe copiate) |
| F-IO-*, F-CAL-*, C-01.b, C-02.b, C-03, ADR-08.b, ADR-09.b, ADR-16.b, D-09.b, D-16, D-17.b, G-CAL, G-OFFSET, G-PACK, NFR-LIC-01.d, M3.a…M3.d | righe di `M3a.tsv`…`M3d.tsv` | J0 (scheletro), J12 (righe copiate) |

L'insieme esatto si rigenera con `python3 -S tools/trace.py prereqs M3.j` e `prereqs G-MASK` in J0: lo strumento conta i prerequisiti di tutto l'universo M3 (`tools/trace.py`, `evaluate`), e un prerequisito senza riga rende non coperto chi ne dipende. ADR-09.b e D-09.b sono mappati sui test statistici delle slice che li eseguono; M3.j non ne esegue (nessuna classe S, P, R, C).

## 8. Lacune dei contratti

Il piano non le decide: fatti, opzioni e raccomandazione in `docs/decisions/M3j-lacune.md`. Le decide il coordinatore prima di J0, che le scrive nel contratto: ogni lacuna che entra in C-11 blocca J0.

- **L1** — persistenza di eventi e asset: catena con un nodo per evento (raccomandata), log intero per nodo, schema nuovo (ADR-04.b); ingresso mancante e meccanismo di ricostruzione della catena (R1 workflow, R2 ripetizione esplicita raccomandata, R3 log intero), **da decidere prima dell'unità del contratto**. Prima di J0, J0e.
- **L2** — tabella di `mask_info` (ADR-03.b §b.7) contro edit su maschere derivate, generatori a più sorgenti, definizione della revisione. Prima di J0, J0e, J2.
- **L3** — formato dell'artefatto raster: **deciso dal coordinatore** (punto 55 b): A, nessun formato della maschera in `input_formats()`.
- **L4** — rasterizzazione: campionamento, aritmetica (64 e 128 bit con limiti dimostrati), regola dei bordi, convenzione delle coordinate. Prima di J0, J1a.
- **L5** — metodo e profilo del feather. Prima di J0, J1a.
- **L6** — generatori di oggetto e di sfondo: **deciso dal coordinatore** (punto 29): A, solo il valore del fondo della funzione pura di M3.e.
- **L7** — valore della maschera derivata sui pixel invalidi della sorgente. Prima di J0.
- **L8** — politica di riordino: forma del riferimento, funzione pura, trasformazioni; legame relativo e pubblicazione del candidato rinviati a M3.r. Raccomandazione aperta. Prima di J0.
- **L9** — asset congelato: ricostruzione ammessa o no; criterio di T-M3J-ASSET-01. Prima di J0, J0e, J9b.
- **L10** — import da file (`kind = imported`): dentro M3.j o rinviato. Prima di J0.
- **L11** — interfaccia di consumo, `mask.apply` e varianza della fusione per righe, condizione delle sorgenti condivise. Raccomandazione aperta. Prima di J0, J0e, J0t, J11.
- **L12** — maschera stellare: **deciso dal coordinatore** (punto 29): lista della pila da `stack.stars` di M3.h; lista di un light solo per quel light. Regola del raggio e verifica della lineage in J0.
- **L13** — limiti degli eventi, della catena e delle coordinate; costo; profondità della ricorsione di `recipe_graph::resolve` (P-A: limite dallo stack; P-B, raccomandata: visita iterativa in J2r, modifica dichiarata del confine `node.cpp`), **da decidere prima dell'unità del contratto**. Prima di J0, J0e.
- **L14** — anticipo del codice che non dipende da M3.k: **deciso dal coordinatore** (punti 10 e 18): vincolo per unità in §2.
- **L15** — righe dei generatori e di `mask.apply` nella tabella delle operazioni (fase e linearità ammesse, con la fase della pila da L9 di M3.h). Prima di J0, J0t.

## 9. Gate M3.j (G-MASK)

Criterio di uscita (`plans/M3.md` riga 84; §21.5 riga 2692): **stesso raster dopo riapertura; ciclo di dipendenza e asset mancante → stop; nessuna UI**; edit serializzati riproducibili, asset congelato, generatore derivato. Verificabile così:

1. Un solo run completo, sullo stesso commit, di `ctest --preset dev-full` e di `release`, ogni test del preset passato (modo a passi di `tools/check.sh` se oltre 600 s). Rilancio del singolo test = diagnosi, non PASS.
2. Test del gate: T-M3J-PERS-01 (riapertura, ingresso mancante e ricostruzione secondo L1), T-M3J-CYC-01 e T-M3J-ASSET-01 (stop e ricalcolo verificato per digest secondo L9), T-M3J-REORD-01 (asset congelato e generatore derivato dopo riordino, riga di §11.11), T-M3J-GMASK-01 (trasporto e lineage), T-M3J-APPLY-01 (precedenza dell'invalidità).
3. Tutti gli altri test di §7 passati.
4. T-FBK-01 parte M3.j (T-M3J-FBK-01): ogni guasto sul percorso del prodotto, nessun percorso alternativo.
5. Suite di conformità per ogni voce nuova (T-M3J-JOB-01) e T-M2F-02 rieseguito.
6. Tracciabilità con i due comandi espliciti della decisione 32, sui junit del run del punto 1: `python3 -S tools/trace.py check --stage M3.j --map tests/trace/M3j.tsv --build-dir build/dev --ctest-junit tmp/dev-full-junit.xml` e `python3 -S tools/trace.py check --stage M3.j --map tests/trace/M3j.tsv --build-dir build/release --ctest-junit tmp/release-junit.xml`, entrambi con uscita 0 e «0 non coperti», con le righe di tutti i prerequisiti. `tools/check.sh --step trace` usa solo il junit dei test `fast` ed è informativo.
7. Review PASS per ogni unità (tetto 2 giri); build pulita dev e release; nessun file GUI nel diff.

Ogni dichiarazione di chiusura cita comando, commit, passati/totali, elenco dei non passati.

## 10. Evidenza

`docs/evidence/M3j-J<n>.md` per unità e `docs/evidence/M3-j.md` per il gate: comando, commit, versioni, ambiente (CPU, RAM, compilatore, preset, worker), esito, limiti, digest dei raster di riferimento della riapertura. Blocchi evidence rigenerati con `tools/evidence.py`.

## 11. Rollback e rischi

- Rollback: ogni unità è un commit coerente; le maschere sono operatori nuovi, nessuna chiave di nodo esistente cambia. Le righe nuove del registro e della tabella delle operazioni si tolgono senza effetti sugli altri tipi.
- **Interfacce delle slice precedenti** (§3): luminanza (OK5) e righe (OK2) di M3.k, lista stelle della pila (`stack.stars`) di M3.h, formato `json`, lettore delle stelle e fondo di M3.e, righe di M3.d e M3.g non esistono come codice. Un'interfaccia diversa cambia J1b, J6a, J6b, J7, J9a, J11; queste unità non si fondono prima del gate indicato in §2.
- **Fusione anticipata del ramo base** (J2…J5b, J8a, J8b, J10, ammessa dalla decisione 10): il codice entra nel ramo mentre le slice c…k sono aperte; un cambio successivo di un confine della base (per esempio un sito di iniezione nuovo di M3.c, decisione 20) si applica anche ai job delle maschere tramite la suite di conformità, che rigira per ogni voce.
- **Persistenza** (L1): con la catena (D) i parametri restano piccoli e la crescita è lineare negli eventi; un artefatto intermedio mancante ferma i nodi successivi (`mask.input_absent`) finché il chiamante non ricostruisce col meccanismo di L1 (scelta aperta, da decidere prima di J0). La risoluzione della ricetta visita in ricorsione il cammino più lungo (`node.cpp:258-283`): con L13 P-A il limite dipende dallo stack del thread chiamante, con L13 P-B (J2r) la ricorsione sparisce. Con A la crescita dei parametri è quadratica (stima in L1). Con L1 B serve una migrazione (ADR-04.b) e la slice diventa dipendente da M3.r per quel contratto.
- **Varianza di `mask.apply`** (L11 D): con `z` funzione per pixel di `x` basta il blocco del pixel; altrimenti dipende dalle righe di `x` e `z`, e senza righe disponibili su ingresso `marginal` il job si ferma (`var.marginal_input`), mai una stima silenziosa. Le righe vengono dal codice di M3.d, M3.g e M3.k, e per gli ingressi che discendono da una pila la covarianza dal fornitore H7c di M3.h: se una di queste slice non le espone come funzione pura, J11 resta bloccato.
- **Residenza intera** dei job delle maschere (ADR-06 di J0e): una maschera di 2^28 pixel occupa 1 GiB in f32, più l'ingresso; il minimo fattibile e lo stop prima della prenotazione proteggono il budget, il tile resta una funzione del viewer (M4.e).
- **Maschere derivate dagli stessi dati** (sorgenti di ADR-17.b §b.1 condivise): il consumatore che le usa produce un risultato a selezione congelata; il codice di limitazione lo dichiara col predicato di J11. Se un consumatore non lo usa, è un difetto del consumatore.
- **Politica di riordino senza consumatori reali**: in M3.j i consumatori sono quelli di J11 e dei test; M3.r riverifica con il planner, il legame relativo e la pubblicazione del candidato (F-ANA-04.a con P-REORDER).
- **Trasformazioni di coordinate**: solo l'identità; un operatore futuro che cambia la geometria dopo lo stack porta nel proprio contratto la trasformazione della maschera. Ogni trasformazione non identità è uno stop (`mask.transform_unsupported`, T-M3J-REF-01): la maschera non si sposta in silenzio.
- Una funzione P0 mancante blocca la milestone: nessun generatore, nessun edit, nessuna parte della persistenza si declassa a P1.

## 12. Divergenze registro e riepiloghi; rinvii

Il registro (appendice D) vince.

- **Contratti prima del codice**: `plans/M3.md` riga 84 cita «C-11, ADR-03.b». Nel registro ADR-03.b è chiuso (M3.a) ed è `decided_by` di C-11 (riga 4126); M3.j lo emenda (L2, L15) senza riaprirlo.
- **ADR-04.b**: `plans/M3.md` (tabella M3.entry) lo cita «anche per j se gli edit serializzati toccano lo schema»; il registro non lo mette fra i prerequisiti di M3.j (`trace.py prereqs M3.j` contiene ADR-04.a, non ADR-04.b). Con L1 D o A lo schema non cambia e ADR-04.b non serve a M3.j; la persistenza delle maschere va nell'«Estensione M3.j» di ADR-04 (J0e).
- **F-POST-02.a come prerequisito**: lettura del piano (§2): applicazione con maschera di curve e stretch (C-09 campo 7) tramite `mask.apply`, da fissare in C-11.
- **Import da file**: §7.14 e `mask_info` lo prevedono, la riga della slice no (L10).
- **«Policy di riordino»**: §21.5 la dà come contenuto di M3.j; il registro la lega a G-MASK tramite F-ANA-04.a con P-REORDER. M3.j consegna la politica e la sua funzione pura con `dag.cycle` di `recipe_graph::resolve`; il legame relativo della sorgente nella ricetta, il controllo alla pubblicazione del candidato e il riordino dei candidati sono di M3.r (raccomandazione L8 A, aperta).
- **Parte «maschere» di ADR-10**: il registro ADR (`docs/decisions/README.md`) e il piano master riga 2571 la mettono in ADR-10; M3.g e M3.k la rinviano ad ADR-03.b. La scrive M3.j in J0, con review; M3.g e M3.k vi rimandano (deciso dal coordinatore, punto 29); divergenza 3 di §3, chiusa.
- **Applicazione con maschera di C-09 campo 7**: M3.k la rinvia a M3.j (`plans/M3k.md` §1, «Fuori», e §14, rinvii); la copre `mask.apply` in J11 con varianza per righe (raccomandazione L11 D, aperta).
- **Mitigazione del rischio «Semantica delle maschere dopo riordino»** (piano master riga 2847: «test di riapertura e crop»): la riapertura è T-M3J-PERS-01; il crop no, perché nessun operatore del registro cambia la geometria dopo lo stack (ricerca di «crop» nel piano master: righe 552, 858, 970, 1268-1286, 2456, 2847, tutte sul decoder salvo la 2847) e L8 ammette solo l'identità. Il fine della mitigazione («maschera spostata in silenzio») lo copre lo stop `mask.transform_unsupported` (T-M3J-REF-01). Divergenza dichiarata, nessun ID di crop da verificare in P0.
- **Tile di C-11 campo 11**: campo di ottimizzazione. I job di M3.j usano la residenza intera dichiarata in ADR-06 (J0e) con minimo fattibile e stop; tile, anteprima e cache del raster vanno al viewer (rinvio sotto).

Rinvii, con l'ID che li verifica:

| Cosa | Dove | ID |
|---|---|---|
| Brush, poligono, morfologia, feather nell'interfaccia | M4.e | F-POST-08.a.2 |
| Anteprima a bassa risoluzione, cache e tile del raster per il viewer (C-11 campo 11) | M4.e | F-POST-08.a.2 |
| Maschere per canale, segmentazione avanzata, colore selettivo | M6.d | F-POST-08.b |
| Maschera nell'export (estensione o file proprio, L8 della bozza di M3.s), alpha da `edit_mask` | M3.s | NFR-EXP-01.b, C-10.b, T-M3A-TYP-13, T-M3A-TYP-14 |
| Riordino dei candidati nel planner | M3.r | F-ANA-04.a (P-REORDER) |
| Legame relativo della sorgente `derived_generator` nella ricetta o negli slot; controllo della politica e dei cicli alla pubblicazione del candidato | M3.r | F-ANA-04.a (P-REORDER, `requires_when` G-MASK, riga 4410) |
| Uso delle maschere nei consumatori | M3.i, l, m, n, o | F-POST-03.a, 09.a.1, 11.a.1, 12.a.1, 10.a.1 |
| Garbage collection con lease degli asset: limite dichiarato del prodotto (punto 55 a), nessuna slice assegnata | nessuno | nessuno |
| Roundtrip del progetto completo con maschere | M3.s | T-PRJ-01 |

## 13. Chiusura

Stato del gate: aperto. Alternative scartate in questo piano: nessuna; le scelte sono nelle lacune (L1…L15) e passano al coordinatore.

## 14. Prossimo comando

`python3 -S tools/trace.py ids --stage M3.j`; `git status --short --branch`; `codegraph sync`. Primo passo: decisioni su L1…L5, L7…L11, L13 e L15 in `docs/decisions/M3j-lacune.md` (L6, L12, L14 già decise; per prime la ricostruzione della catena di L1 e la profondità della risoluzione di L13), poi J0 (`docs/contracts/C-11-maschere.md`, sezione «Maschere» di ADR-10, scheletro di `M3j.tsv`) con review, subito. Primo test rosso dopo J0: T-M3A-TYP-09, `static_assert` di non convertibilità fra `edit_mask`, `invalid_mask`, `coverage_plane` e `variance_plane`, più `check_edit_mask` con larghezza diversa → `mask.edit_geometry`.
