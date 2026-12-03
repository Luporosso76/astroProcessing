# Lacune di M3.c: domande aperte per il coordinatore

Stato: **DECISE** dal coordinatore l'11 novembre 2026 (sezione «Decisioni del coordinatore», in fondo); fatti, opzioni e raccomandazioni restano come registro. Bozza dell'11 novembre 2026, scritta col piano `plans/M3c.md`. Correzioni dei giri 1 e 2 di review incorporate (L14 nuova al giro 1; L2, L8, L14 corrette al giro 2, vedi «Review del piano»). Le decide il coordinatore in C0a (L3 in C0b), con le regole di `AGENTS.md` (decisione tecnica dopo le evidenze, registrata qui). Nessuna richiede l'utente: non toccano GUI, licenze, costi o credenziali.

Fonti dei fatti: `ASTRO_POSTPROCESSING_PLAN_v2.2.1.md` (registro, appendice D); `docs/contracts/C-01-calibrazione-light.md`, `ADR-16-stati-master.md`, `ADR-17-varianza.md`, `ADR-03-pixel-maschere.md`, `ADR-09-algoritmi.md`, `BASE-confini.md`; `docs/decisions/M3b-lacune.md`; codice letto il 11/11 sull'albero `eef7fcf`; `job_types.cpp`, spill RAW e decisioni di B16 sul commit `bd31fc4` (ramo `m3b-b16`, review PASS), in sola lettura.

---

## L1. Operatore della ricetta `.b` e rapporto con la ricetta `.a`

**Domanda.** La calibrazione `.b` è un operatore nuovo, o la ricetta `.a` diventa un caso della `.b`?

**Fatti.**
- `calibration_operator_id = "calib.dark_matched_flat_dark_flat"` (`src/core/include/astro/calibration.hpp:41`): l'identità dell'operatore è la ricetta `.a`. `calibration_recipe` ha quattro slot (`light`, `dark`, `flat`, `dark_flat`), nessun `bias`, nessuna `chain_recipe`.
- `rows_kernel` (`src/core/kernels_scalar.cpp`) calcola `Var(C) = vlc/q² + lc²·varq/q⁴` con `varq = vfc/N²`. ADR-17.b §b.10 fissa l'ordine di §b.2: `a = S_L/(Q·Q)`, `b = S_F·((C/Fc)·(C/Fc))`, `(a + b) + c`. In aritmetica esatta coincidono; in f64 l'ultimo bit può differire.
- ADR-16.b e ADR-17.b dicono che la parte `.a` «resta valida». C-01.b: «C-01.a ... resta valida; questo file non la ripete».
- La chiave di un nodo dipende da operatore, parametri e versione: un artefatto diverso sotto la stessa chiave viola la riproducibilità (ADR-05).
- ADR-16.b §b.11 (`docs/contracts/ADR-16-stati-master.md` righe 337-343, «Modifiche ad ADR-16.a») è scritto come modifica della `.a`: slot `bias` aggiunto e slot non usati vuoti invece che obbligatori; «Un altro stato noto: `calib.master_state_m2`» sostituito dalla tabella di §b.2 e dalle ricette di §b.5; compatibilità estesa; fase degli ingressi secondo §b.2. Il codice `.a` emette ancora `calib.master_state_m2` (`src/core/calibration.cpp:95`) e ha quattro slot obbligatori.

**Opzioni.**
- A. Operatore nuovo per la `.b` (per esempio `calib.chain_recipe`) con kernel proprio nell'ordine di §b.2; la `.a` resta registrata, con nodo, kernel e test invariati. Preparazione, blocchi, checkpoint e report si condividono dove il codice lo permette senza cambiare le uscite di `.a`.
- B. La `.a` diventa `light.dark` + `flat.dark_flat` della `.b`, con il formato del suo nodo conservato. Cambiano gli ultimi bit della varianza: serve una versione dell'algoritmo nuova, e i nodi `.a` esistenti diventano `stale`.
- C. La `.a` si toglie dal registro e resta solo la `.b`. Le chiavi e i test di M2 (T-M2E, T-M2R2, T-M2R3) vanno riscritti.

**Raccomandazione: A.** Nessuna uscita già prodotta cambia, il rollback resta la `.a`, e la `.b` segue il proprio contratto senza eccezioni. Costo: due kernel per la stessa coppia `light.dark` + `flat.dark_flat`, con numeriche diverse dichiarate. T-M2E si riesegue a ogni unità che tocca file condivisi, con uscite `.a` bit-identiche a prima. Con A, §b.11 letto alla lettera chiederebbe di cambiare la `.a` (slot, stop `calib.master_state_m2`): serve un emendamento di §b.11 in C0a che ne restringa le modifiche alla ricetta `.b` (nuovo operatore), lasciando la `.a` com'è in ADR-16.a, compreso `calib.master_state_m2` per gli stati che la `.a` non accetta. Con B o C §b.11 resta com'è e si applica alla `.a`.

---

## L2. Regione di normalizzazione del flat (F-CAL-03.b)

**Domanda.** Su quali pixel si calcola `N(Fc)`, e come si dichiara?

**Fatti.**
- Limite ereditato dal gate M2: «`N(Fc)` non valida su flat vignettato (M3.c, regione di normalizzazione in F-CAL-03.b)» (`plans/M3.md` riga 19). C-01.b (riga 9) e ADR-16.b (`ADR-16-stati-master.md` riga 171) la dichiarano fuori da sé («regione di normalizzazione del flat (F-CAL-03.b)»).
- Un testo normativo però c'è, e fissa il caso che il limite dichiara non valido: C-01.b §8 (`docs/contracts/C-01-calibrazione-light.md` riga 133), «`N` si calcola su tutta l'immagine prima dei blocchi», esteso «a ogni catena di ADR-16.b §b.5»; per la `.a` lo stesso testo in ADR-16.a §8 (`ADR-16-stati-master.md` riga 97). ADR-16.a §6 (riga 81) definisce i pixel validi per `N` senza regione.
- `N` entra nel controllo termico dell'analisi (`q_min · N_c`, ADR-16.b §b.5), nella soglia `q_min` su `Q = Fc/N` e nella scala dell'uscita (`C = S·N/K` nelle ricette complete).
- Regola di progetto: nessun default che maschera un dato assente (`AGENTS.md`, «Fallback»). Una regione assente intesa come «tutta l'immagine» sarebbe un default.

**Opzioni.**
- A. Dichiarazione esplicita obbligatoria per ogni catena che calcola `N`: `normalization_region` ∈ {`full`, rettangolo `[x0, x1) × [y0, y1)`}. Coordinate: indici di colonna e riga dell'immagine del flat così come entra nella calibrazione, cioè la stessa griglia `(x, y)` di C-01.b C7.1; non coordinate del sensore pieno spostate di `roi_x`, `roi_y` (`XORGSUBF`, `YORGSUBF`, ADR-03), e per un RAW l'area visibile senza overscan (ADR-08.b §2.3). Il rettangolo è allineato al periodo CFA con `cfa_channel_median`; fuori immagine o disallineato → stop; senza pixel validi → `numeric`, `calib.normalization_invalid`. Entra nella chiave, nel report e nelle dichiarazioni dell'analisi (controllo termico).
- B. Regione radiale o anulare attorno al centro ottico dichiarato.
- C. Regione scelta dal prodotto (per esempio i pixel sopra un quantile del flat).

**Raccomandazione: A.** È verificabile in aritmetica esatta, non introduce stime nascoste, e un rettangolo copre il caso del flat vignettato. B aggiunge un parametro geometrico (centro ottico) che nessun metadato dichiara. C è una stima del prodotto che decide al posto dell'utente, e il risultato cambierebbe con i dati senza che la ricetta lo dica. Casa del testo: sezione nuova di ADR-16.b ed emendamento di C-01.b §8 («sulla regione dichiarata, prima dei blocchi»; `full` riproduce il testo attuale), con review, in C0a; ADR-16.a §6 e §8 restano per la `.a`. Conseguenza da dichiarare: l'analisi di M3.a (`analyze_calibration`) legge una dichiarazione in più per `N_c` del controllo termico (ADR-16.b §b.5) e la selezione congelata la porta (F-IO-03 CL-11); questo lavoro ha un'unità propria nel piano, C9r, dopo C4 e prima di C9 (stesso `calibration_analysis.cpp`). Regione assente (arbitraggio del coordinatore, review del piano giro 2): nell'analisi le catene che calcolano `N` escono dall'insieme ammissibile con motivo `metadata_missing.normalization_region`, aggiunto in C0a alla lista chiusa di ADR-16.b §b.3 (riga 210: una condizione che nella parte `.a` ferma, nell'analisi esclude); lo stop `invalid_input` vale solo nel nodo e nel preflight. Fatto da dichiarare nell'emendamento: oggi `normalization`, `q_min`, `q_rel_sigma_max` assenti lasciano la catena nell'insieme ammissibile e la tolgono solo dal default (`tests/unit/test_batch_analysis.cpp`, caso T-M3A-04a); la regione assente invece esclude. I test M3.a che chiamano l'analisi con un flat candidato ricevono `full` nei loro ingressi, aggiornamento dichiarato nel record di C9r (elenco verificato in `plans/M3c.md`, C9r). La ricetta `.a` resta su tutta l'immagine (L1, A).

---

## L3. Bad pixel map (F-CAL-04)

**Domanda.** Quale contratto ha F-CAL-04: da dove viene la mappa, come si rilevano i pixel, che cosa vuol dire «comportamento ai bordi», come si marca il pixel?

**Fatti.**
- Registro (riga 1843): «Rileva hot pixel, dead pixel e pixel anomali; usa bad-pixel map; il comportamento ai bordi è definito; la maschera si propaga a stacking e post-processing». P0, stadio M3.c, `requires_all F-CAL-02.b`; F-CAL-06.b lo richiede.
- Nessun contratto: C-01.b («Fuori: bad pixel map (F-CAL-04, M3.c)») e ADR-16.b lo escludono. ADR-09.b §b.2 riga c non ha una formulazione P0 della rilevazione (regola: una sola per famiglia, §b.1).
- ADR-03: bit di invalidità 0…9 occupati (`support_incomplete` è il 9); nessun bit dedicato alla mappa. Origini (`ADR-03-pixel-maschere.md` righe 32-34, 43): `source_flagged` (1) = «maschera di invalidità letta dal file», «per maschere esterne al prodotto», mai aggiunto dal lettore; `master_invalid` (3) = «pixel invalido in un master usato», acceso dal kernel quando un master ha un bit sul pixel (`kernels_scalar.cpp:60`, `kernels_avx2.cpp:193`; T-M2E-14 lo chiede come implicazione, non come equivalenza). Invarianti (righe 46-49): un campione non finito ha almeno un bit acceso; ogni pixel con un bit acceso ha campione e varianza NaN (riga 48); la maschera di uscita è l'unione dei bit degli ingressi più quelli dell'operatore. Che un consumatore scarti ogni pixel con un bit acceso, qualunque sia, ADR-03 non lo scrive: è un'inferenza dalla riga 48 (il valore è NaN), e per lo stack lo fissa C-07 (M3.h).
- Codice dei bit (`src/core/include/astro/image.hpp:51-71`): costanti, `reserved_mask = 0xFC00`, tabella `bit_names` di 10 nomi con `static_assert` di coerenza, `bit_counts` dimensionato su `bit_names`. Usi della tabella e della maschera (grep, perché `codegraph` non indicizza le due costanti: `codegraph impact bit_names` e `reserved_mask` rispondono «Symbol not found», eseguito dal checkout principale): conteggi per bit dei report della calibrazione `.a` (`calibration_report.cpp:56`, chiave `pixels_with_bit`) e del master (`master.cpp:1879`, `:2055`, chiave `invalid_counts`); lettori e scrittore FITS che rifiutano un bit riservato (`fits.cpp:216`, `:728`, `:849`; `fits_blocks.cpp:297`; `calibration_blocks.cpp:375`); `tests/unit/test_image.cpp` (due righe). `codegraph impact bit_counts` (stesso checkout): 7 simboli, `build_report` e `finish_result` (`master.cpp`), `finish_calibration` (`calibration_report.cpp`), `run_calibration_job`, `calibrate`, `run_block_calibration`. Test che leggono le chiavi per bit dei report: `test_calibration_job`, `test_master`, `test_master_b6`, `test_master_b11`. T-M3A-TYP-08 (ADR-03 righe 348, 411) chiede che un bit fra 10 e 15 sia rifiutato in lettura.
- Precedente del bit 9 (B6, `b10be73`): ha cambiato `bit_names`, `reserved_mask`, i report della `.a` e del master (chiave `support_incomplete` in più) e T-M3A-TYP-08, senza cambiare `calibration_algorithm_version` (1) né `master_algorithm_version` (4). Il modello di memoria del master conta i contatori per bit su 16 bit (ADR-06, «Modello (M3.b)», `16 · 8 · 4 = 512`): un bit in più non lo cambia.
- §9.7 del piano: una correzione cosmetica può essere proposta solo prima dell'esecuzione e non è una correzione equivalente. §13.6 riga 2115: «Hot pixel contro cosmico. Su un singolo frame l'ambiguità resta».
- La calibrazione è per pixel e senza kernel (C-01.b C7.1): non ha bordi propri. Un bordo esiste solo se la rilevazione usa un intorno.

**Sotto-domande e opzioni.**

1. Sorgente della mappa.
   - A. Prodotta dal prodotto, come artefatto di un nodo proprio, dai master (dark per hot, flat preparato per dead).
   - B. Solo mappa esterna dichiarata (FITS di maschera con geometria e `roi`).
   - C. Entrambe, scelte prima dell'esecuzione come ingresso di uno slot della ricetta.
2. Rilevazione (una sola formulazione P0).
   - A. Soglie per pixel rispetto a una statistica robusta per canale CFA su tutta l'immagine (mediana e MAD scalata), soglie dichiarate senza default; nessun intorno, quindi nessun bordo della rilevazione.
   - B. Scarto da una statistica locale nell'intorno dello stesso colore CFA, raggio dichiarato; bordo con regola esplicita (pixel con intorno incompleto non valutati e contati, o intorno riflesso).
   - C. Soglie assolute in ADU (dark) e in frazione di `Q` (flat), dichiarate dall'utente.
3. Marcatura (in ogni opzione: nessuna interpolazione, propagazione ai consumatori per le regole di invalidità esistenti, conteggio dedicato dei pixel della mappa nel report della `.b`).
   - A. Bit nuovo `bad_pixel` (10) in ADR-03.b. Pro: la maschera dice da sola l'origine del pixel. Contro, misurati sopra: cambiano `bit_names` (10 → 11) e `reserved_mask` (`0xFC00` → `0xF800`), confine condiviso della base con master, calibrazione `.a` e lettori FITS; i report della `.a` e del master acquistano la chiave `bad_pixel` (= 0), quindi un nodo `.a` o master rieseguito a chiave invariata pubblica un report diverso da quello già pubblicato, contro «uscite `.a` bit-identiche»; T-M3A-TYP-08 cambia criterio (riservati 11…15); i quattro test che leggono le chiavi per bit si aggiornano. Due modi di dichiararlo: seguire il precedente B6 (nessuna versione nuova, report diversi a chiave invariata dichiarati nell'evidenza) oppure portare `calibration_algorithm_version` a 2 e `master_algorithm_version` a 5, che rende `stale` ogni nodo `.a` e master esistente. I lettori FITS non cambiano codice: leggono la maschera.
   - B. Riuso di `master_invalid` (bit 3), con l'origine estesa in ADR-03.b a «pixel invalido in un master usato o marcato dalla bad pixel map». Pro: nessun cambio di `bit_names`, `reserved_mask`, lettori, report della `.a` e del master, T-M3A-TYP-08; la mappa (1A) nasce dai master, quindi il significato «master non utilizzabile su quel pixel» regge; il pixel ha già campione e varianza NaN per la riga 48 di ADR-03. Contro: nella maschera e in `pixels_with_bit.master_invalid` i pixel della mappa si confondono con quelli resi invalidi da un master (NaN, saturi, segnalati): l'origine si legge solo dal conteggio dedicato del report e dalla provenance; con una mappa esterna (1B) «master» è un'estensione del termine.
   - C. Riuso di `source_flagged` (bit 1). Pro: stessi vantaggi di B; per una mappa esterna (1B) l'origine scritta («maschera esterna al prodotto») è letterale. Contro: per una mappa prodotta dal prodotto (1A, 1C) l'origine è falsa; si confonde con la maschera letta dal file del light.

**Raccomandazione: 1C, 2A, 3B.** La raccomandazione sulla marcatura cambia rispetto alla bozza (era 3A) perché i fatti la spostano: il bit nuovo tocca un confine condiviso e rende diversi i report di `.a` e master a chiave invariata (o li rende `stale` con una versione nuova), mentre F-CAL-04 chiede solo che la maschera si propaghi, cosa che ogni bit fa per gli invarianti di ADR-03; il conteggio dedicato nel report dà l'origine dove serve. Se il coordinatore vuole l'origine nella maschera stessa, la scelta è 3A, dichiarata come cambio della base con uno dei due modi sopra. 1C copre «rileva» e «usa una bad-pixel map» con un solo slot nella ricetta. 2A dà falsi positivi calcolabili con l'intervallo binomiale sotto rumore gaussiano e una regola dei bordi semplice da provare: trattamento uniforme di ogni pixel, più la regola geometrica della mappa (stessa griglia del sensore e stessa `roi`, altrimenti stop). Limite da dichiarare: con un gradiente del dark (amp glow) la soglia globale sbaglia agli angoli. Se il coordinatore legge «pixel anomali» come anomalia locale, la scelta è 2B, e la regola dei bordi va scritta nel contratto. Il testo sta in un'estensione «C-01.b-bpm» del contratto C-01, con la marcatura in ADR-03.b, riga in ADR-09.b e piano di memoria del job della mappa in ADR-06 (con 1A o 1C la mappa è l'artefatto di un nodo con voce del registro, e ADR-06 non ha un modello per quel job; test T-M3C-MEM-02 in C11a), scritta in C0b e revisionata prima di C11a. La verifica della propagazione allo stack resta a M3.h; M3.c prova che il pixel marcato ha campione e varianza NaN e conta fra gli invalidi (C11b).

---

## L4. Light RAW nel job `.b`

**Domanda.** Come il job della calibrazione `.b` legge, verifica e decodifica un light RAW, e come lo conta la memoria?

**Fatti.**
- Il job `.a` legge solo FITS per fasce di righe (`fits_input_format()`); i RAW non hanno lettura per fasce.
- Precedente: L10 di M3.b, opzione C, per i frame RAW del master, realizzato in B16 (`bd31fc4`, decisioni in `docs/decisions/M3b-lacune.md`, «Decisioni successive (B16)»): lettura verificata OB-11, decodifica in `prepare` uno alla volta, per frame `S·4` byte di f32 e `S·2` di maschera uint16 in un file condiviso dello spill, fasce lette con `read_spill_rows`, riverifica in `finalize`; quota esatta `n·S·6` (ADR-06, «Modello (M3.b)»), con meno `budget` `spill.quota_exceeded` prima della prima decodifica; senza spill `invalid_input` `master.raw_requires_spill` prima di ogni lettura. La voce RAW del master nel registro (`raw_dark_mediana`) ha scratch e niente checkpoint, e la sua factory decodifica fuori dal pool e senza cancel (limite dichiarato della voce minima).
- ADR-06 R3.2, «Residenza» (riga 208): il pianificatore sceglie `blocks` se è dichiarato un checkpoint; checkpoint e residenza a blocchi sono legati.
- ADR-08.b §2.8: modo del decoder con prenotazione del chiamante (`raw_decode_needed_bytes`), introdotto in B15a.
- ADR-16.b §b.7: nuova decodifica con stato o identità diversi → `integrity`, `calib.decoder_state_changed` (P-LOST).

**Opzioni.**
- A. Come L10 C: decodifica intera del light in `prepare` nello spill dichiarato, poi fasce dallo spill. Costo: quota di spill `S·6` byte (un solo light, non `n·S·6` come il master), fuori dal pool.
- B. Light decodificato tenuto in memoria del pool per tutto il job (residenza intera obbligatoria per i RAW). Costo: `S·6` byte del pool residenti per tutto il job, più la residenza intera degli altri ingressi.
- C. Decodifica per fasce: non disponibile, LibRaw decodifica il frame intero.

**Raccomandazione: A.** Riusa un confine già rivisto e realizzato (B16) e lo stesso modello di memoria; B esclude la residenza a blocchi e quindi il checkpoint, perché R3.2 lega il checkpoint ai blocchi (riga 208). Testo in ADR-06 con L11.

---

## L5. Percorso AVX2 delle catene `.b`

**Domanda.** Le catene `.b` hanno un kernel AVX2 proprio?

**Fatti.** ADR-07, «Kernel dei due percorsi», elenca le righe della calibrazione di `.a` e le bande del master di C-02.a. Precedente: decisione «Kernel dei due percorsi» di B5 (`docs/decisions/M3b-lacune.md`): codice scalare comune ai due percorsi, percorso nel campo `backend` del nodo, `begin_kernel_task()` per banda, verifica con `ASTRO_TEST_SIMD=avx2` (T-M2R5-01) sulle stesse attese.

**Opzioni.** A. Codice scalare comune ai due percorsi, come B5. B. Kernel AVX2 per ogni catena con confronto fra percorsi (T-M2R5-02).

**Raccomandazione: A.** L'identità fra percorsi vale per costruzione; un kernel AVX2, se servirà per le prestazioni, è un'unità separata col suo confronto. Il kernel AVX2 della `.a` non cambia.

---

## L6. Punto di iniezione per `settle()`

**Domanda.** Come si prova il ramo in cui `settle()` fallisce, senza cambiare il confine del job?

**Fatti.**
- Limite del gate M2: «Nessun test per `settle()` fallito: manca un punto di iniezione» (`docs/evidence/M2-gate.md` riga 372).
- `settle()` (`src/core/job.cpp:72`) chiama `store.get_job` e `store.finish_job` su un `dag_store&`. `finish_job` è virtuale in `dag_store` e `sqlite_dag_store` lo sovrascrive senza `final`; la classe non è `final` (`sqlite_dag_store.hpp:263`, `:302`).
- `CLAUDE.md` §2.1: una correzione che chiede di rifare un confine si ferma e si dichiara.
- Il costruttore di `sqlite_dag_store` è privato (`src/core/include/astro/sqlite_dag_store.hpp:376`, sezione `private` da riga 375); lo store nasce solo da `create()` e `open()` (righe 266-267), che restituiscono lo store costruito dal prodotto: una sottoclasse di prova non si può istanziare (verificato su `m3b-gate`, `45fc9a9`).
- `sqlite_dag_store::finish_job` (`src/core/sqlite_dag_store.cpp:270-287`) apre una transazione, aggiorna `jobs` e chiama `tx.commit()`, senza punti di iniezione; lo store li ha altrove con `check_fault` (`sqlite_project.cpp:211`): `commit.begin`, `commit.row`, `commit.inserted`, `commit.before_commit`, `commit.after_commit` (`sqlite_files.cpp:136-200`), `relink.*` (`sqlite_relink.cpp:336-348`), `backup.*`, `migration.statement`, `classify.insert`. Nello store SQLite `finish_job` lo chiama solo `settle()` (`job.cpp:75`): il percorso riuscito chiude il job dentro la transazione del commit (`sqlite_files.cpp:190`).
- `run_job` riceve un `dag_store&` qualunque (`src/core/include/astro/job.hpp:69`); `memory_dag_store` non è `final` e sovrascrive `finish_job` (`dag_store.hpp:108`, `:117`). I runner dei tipi registrati invece ricevono `sqlite_dag_store&`: `job_type_env::store` (`job_types.hpp:37`), `run_calibration_job` (`calibration.hpp:248`), `run_master_job` (`master.hpp:128`), `run_import_job` e affini (`import_job.hpp`), `run_job_files` (`job.hpp:123`).

**Opzioni.**
- A. Sottoclasse di test di `sqlite_dag_store` che fa fallire `finish_job` alla chiamata scelta; nessun cambio del prodotto. Non realizzabile: costruttore privato (fatti sopra).
- A'. Sottoclasse di test di `memory_dag_store` (o di un `dag_store` qualunque) con lo stesso guasto. Pro: niente SQLite nel test. Contro: raggiunge solo `run_job`; i runner dei tipi registrati e `run_job_files` vogliono `sqlite_dag_store&`, quindi «su ogni tipo del registro» (T-M3C-SETTLE-01) non si copre.
- B. Sito del `fault_injector` in `job.cpp` (`job.settle`): cambia il confine della base, da dichiarare in BASE.
- C. Guasto reale di SQLite (database in sola lettura, file bloccato): nessun cambio, ma il punto del guasto non è determinato.
- D. Punto di iniezione `check_fault("job.finish")` in `sqlite_dag_store::finish_job`, prima del commit della transazione, come gli altri punti dello store. Un sito in più nella base, nessun cambio di firma né di comportamento senza injector; raggiunge `settle()` da ogni runner, compresi i tipi registrati e `run_job_files`.

**Raccomandazione (della bozza, superata dai fatti sopra): A.** Colpisce esattamente `settle()` dentro `stopped`, `unexpected` e `stop_before_work`, senza toccare la base; A' non arriva ai runner dei tipi registrati. Da verificare in C12, prima di scrivere il test: che ogni runner accetti la sottoclasse dove oggi riceve `sqlite_dag_store&`. Se un runner costruisce lo store da sé, si torna qui e si sceglie B, dichiarandolo come correzione della base.

---

## L7. Composizione del nodo `.b` dalla selezione

**Domanda.** Chi costruisce il nodo della ricetta `.b`, da quali dati, e quanti light per nodo?

**Fatti.**
- F-IO-03 CL-11: la selezione congelata (`calibration_selection`: ricetta, light del gruppo, candidati, dichiarazioni, stati del decoder) «in M3.c diventa il nodo»; il preflight del job `.b` chiama `verify_selection` e non la riscrive.
- F-IO-08 §7: chi compone i job dal progetto prende il percorso di un input da `inputs()`, mai da un elenco proprio.
- ADR-16.b §b.1 punto 2: catene, ingressi, parametri, dichiarazioni e stato del decoder osservato entrano nei parametri e quindi nella chiave.
- La selezione elenca più light per gruppo; il job `.a` calibra un light per nodo.

**Opzioni.**
- A. Una funzione pura `selezione + inputs() → un nodo per light`, con i master condivisi come ingressi `from_node` (o input registrati per i master esterni). La covarianza fra light passa da `covariance_sources` (ADR-17.b §b.3).
- B. Un nodo per gruppo con più light e più uscite.

**Raccomandazione: A.** Conserva il determinismo per light di C-01.b §8, il modello di job e il resume di `.a`. B moltiplica le uscite per nodo e cambia la pubblicazione (OB-14) senza un bisogno del contratto.

---

## L8. Voci del registro e job minimo `.b`

**Domanda.** Come si registra la `.b` nel registro dei tipi (BASE §3.1) e con quale job minimo?

**Fatti.**
- Precedente L1 di M3.b (emendamento di BASE §3.1, punto 1): un operatore può avere più voci quando i formati dei ruoli differiscono; varianti con nomi distinti; la voce dichiara un job minimo valido, la variabilità è coperta dai test dell'operatore. Un light RAW ha `raw_input_format()`, i master del prodotto sono FITS.
- Registro dopo B16 (`bd31fc4`): la calibrazione `.a` ha una voce FITS con master esterni dichiarati (`minimal_descriptor`), varianti `intera` e `blocchi`; il master ha una voce FITS e una RAW (`raw_dark_mediana`, scratch, niente checkpoint). `minimal_job` è un nodo solo più la sua esecuzione.
- Un light RAW si calibra solo con master del prodotto da frame RAW (ADR-16.b §b.14, §b.7: un master esterno o da FITS con un light RAW è `decoder_state_mixed`), e il prodotto non produce `D'`, `DF'` né flat preparati (C-02.b «Fuori», `C-02-master.md` righe 256-257). Il job minimo a cinque ingressi con `D'` e `DF'` quindi non esiste per la voce RAW (L14).

**Opzioni.**
- A. Due voci. Voce FITS: varianti `intera` e `blocchi`, job minimo a cinque ingressi `light.bias_dark_sub` + `flat.bias_dark_flat_sub` (light, bias, `D'`, `DF'`, flat, master esterni dichiarati): esercita ogni ruolo. Voce RAW: job minimo su master del prodotto da RAW, che esercita lo slot `bias` con le sole catene raggiungibili, per esempio `light.bias` + `flat.dark_flat` (light RAW, bias, flat, dark-flat, tutti da RAW); i master devono essere nodi del prodotto `current` prima del job, cosa che un `minimal_job` di un nodo solo (`node` più `run`, `job_types.hpp:47-50`) non fa da sé. Forma, decisa qui:
  - A1. La factory della voce RAW produce e pubblica i master RAW nell'ambiente di prova (`project_root`, che la factory già riceve) prima di costruire il nodo della calibrazione; il job minimo resta un nodo solo. Precedenti nel registro (`m3b-gate:src/core/job_types.cpp`): `make_cache_rebuild` (righe 75-92) prepara nella factory la «precondizione del tipo» nel progetto prima del nodo; `make_master_raw` di B16 (righe 181-223) decodifica i frame RAW nella factory, fuori dal pool e senza cancel, limite dichiarato della voce minima. Nessun emendamento di BASE: §3.1 punto 2 (`BASE-confini.md` riga 271) chiede un costruttore che dagli input della suite costruisca il nodo e una chiamata del job che passa da `run_job_files`, e A1 lo rispetta. Limite da dichiarare come in B16: la produzione dei master sta fuori dai casi della suite (iniezioni, cancel, budget) e la provano i test del master.
  - A2. Emendamento di BASE §3.1 punto 2: una voce dichiara nodi prerequisiti (i master) come parte del job minimo, e la suite li esegue prima del nodo della voce. Tocca il confine condiviso della base per tutte le voci (`CLAUDE.md` §2.1: rifare un confine si dichiara) e porta i casi della suite anche sui job dei master, già coperti dalle loro voci.

  Raccomandazione sulla forma: A1, perché ha due precedenti nel registro e non cambia la base. Con A2 il testo dell'emendamento lo scrive C0a. La voce RAW sta in C8.
- B. Due voci con job minimo `light.dark` + `flat.dark_flat`, uguale a quello della `.a` (sulla voce RAW con master da RAW).
- C. Una voce per ogni coppia di catene.

**Raccomandazione: A, con la forma A1 per la voce RAW.** Copre ogni ruolo con un solo job per voce e lascia ai test dell'operatore lo spazio delle ricette, come nel precedente; le catene con `D'` e `DF'` stanno solo nella voce FITS. B non prova lo slot `bias`; C moltiplica i casi della suite senza ostacoli nuovi per i confini.

---

## L9. Stadio di T-CAL-08

**Domanda.** T-CAL-08 si chiude al gate M3.c o in M3.s?

**Fatti.** Registro: T-CAL-08 a stadio M3.s (riga 3548); `F-CAL-02.b verified_by T-CAL-08` (riga 3739). §21.5 (riga 2685) mette T-CAL-08 nell'uscita di M3.c; `plans/M3.md` (riga 77) e `docs/test-matrix.md` (riga 19) pure. D-16: «T-CAL-08 con dati reali in M3.s». ADR-16.b §b.13: «T-CAL-08 (otto combinazioni e dark-flat, M3.s), con i dati pubblici reali quando acquisiti».

**Opzioni.**
- A. Il gate M3.c esegue la parte di T-CAL-08 che M3.c può eseguire: quella sintetica (T-M3A-C01-04, 05, 07, 08…11, T-M3A-CAL-03…05, 10, T-M3C-VAR-01…04) più il dato reale sulle combinazioni ottenibili (T-M3C-REAL-01), e la registra come tale; la riga T-CAL-08 della matrice si chiude in M3.s, come vuole il registro.
- B. T-CAL-08 si chiude intero in M3.c.

**Raccomandazione: A.** Il registro vince sullo stadio, e §21.5 resta soddisfatto dalla parte che M3.c può eseguire. Da registrare in `docs/test-matrix.md` come «parte M3.c (sintetica e dato reale ottenibile) verde; chiusura M3.s». Il piano scrive il gate in forma condizionale sulla scelta (§9 punto 2).

---

## L10. Valutatore della covarianza per riferimento

**Domanda.** Dove vive e che interfaccia ha il valutatore di ADR-17.b §b.3, che T-M3C-VAR-03 (criterio C) verifica già in M3.c?

**Fatti.** ADR-17.b §b.3: nessun piano e nessuna matrice in più; il consumatore che combina più light ricostruisce le sensibilità dai light calibrati, dai master e dalle ricette. T-M3C-VAR-03 (M3.c) chiede, per (C), «la covarianza ... del valutatore per riferimento». Il consumatore vero è lo stacking (M3.h, §b.6, T-M3C-VAR-08). Le sensibilità di ADR-17.b §b.2 chiedono `Fc`, `N` e `Q` per pixel, che il light calibrato non porta: il valutatore li ricalcola con la funzione pura della preparazione del flat (C4), quindi viene dopo C4.

**Opzioni.**
- A. Funzione pura nel core (`calibration_covariance.cpp`) che riceve due light calibrati con ricette, report (`covariance_sources`) e piani di varianza dei master, e dà `Cov(C_i(x), C_j(x))` per pixel o per insieme di pixel. M3.h la riusa.
- B. Solo nell'oracle del test in M3.c, e il prodotto la scrive in M3.h.

**Raccomandazione: A.** VAR-03 (C) chiede la varianza «che il prodotto riporta o calcola per riferimento»: con B il criterio non avrebbe un oggetto del prodotto da verificare.

---

## L11. Emendamento ADR-06 per la calibrazione `.b`

**Domanda.** Che cosa aggiunge al modello di memoria la calibrazione `.b`?

**Fatti.** ADR-06 R3.2 («Residenza») somma i byte per riga dei «quattro ingressi» (`R_raw = Σ_k W·(b_k + 2·I_k + E_k·V_k)`); la `.b` ha fino a cinque ingressi più la mappa (L3) e, con L4 A, lo spill del light RAW (quota `S·6`, non memoria del pool) più il buffer del decoder (`raw_decode_needed_bytes`, prenotato dal chiamante durante la decodifica, ADR-08.b §2.8), come per i frame RAW del master in B16. Il precedente è l'estensione R2.r del master (B0 di M3.b), scritta prima del codice. Il job che produce la mappa (L3, 1A o 1C) è un job a sé, con un piano proprio: non sta in questa estensione ma nel contratto della mappa (C0b).

**Opzioni.** A. Emendamento prima del codice (C0a): somma sugli slot usati dalla ricetta, quota di spill del light RAW (lo slot della mappa nel piano della calibrazione lo aggiunge C0b dopo la decisione di L3), stop prima di ogni prenotazione se lo spill manca o non basta; test T-M3C-MEM-01. B. Nessun emendamento: il pianificatore conta gli slot con la formula attuale estesa a cinque termini.

**Raccomandazione: A.** Lo spill del light RAW e la mappa non sono nella formula attuale; scriverli dopo il codice ripeterebbe il difetto che B0 ha evitato in M3.b.

---

## L12. Dato reale PUB-LFC-01

**Domanda.** Quali combinazioni si provano su PUB-LFC-01, in che forma, con quali criteri?

**Fatti.** PUB-LFC-01 (`docs/datasets/PUB-LFC-01.md`): mono, bias, dark `D` di 300 s (`bias_included`), dark-flat di 70 s e 7 s (INC), flat `raw` g e i, un light per filtro, overscan. Nessun `D'`, `DF'`, flat `corrected_unnormalized` o `calibrated`, CFA, light RAW; nessun produttore di master `bias_subtracted` (C-02.b «Fuori»). `plans/M3.md` riga 103: «PUB-LFC-01 per le combinazioni ottenibili per omissione dichiarata». C-01.b §9: classe R senza verità, criteri di gate solo B o E che non richiedono verità.

**Opzioni.**
- A. Le otto righe DFB per sottoinsiemi di candidati (l'analisi calcola la riga), più le omissioni `user_omitted` sulla riga 111; criteri: ledger, report, `light_offset`, insieme dei pixel invalidi coerente, nessuna verità sui valori.
- B. Solo le omissioni dichiarate su 111.

**Raccomandazione: A.** Esercita sia l'analisi sia la scelta esperta sullo stesso dato. Il record dichiara che le catene con `D'`, `DF'` e i flat preparati restano provate solo sul sintetico.

---

## L13. `shared_input` per ricetta e default di D-16

**Domanda.** Come si calcola il default quando una coppia di catene esce dall'insieme ammissibile per frame comuni fra due master, mentre le singole catene restano ammissibili?

**Fatti.**
- ADR-17.b §b.3: un'intersezione non vuota fra i frame sorgente di due slot «toglie dall'insieme ammissibile le ricette che li usano entrambi», con motivo `shared_input`.
- ADR-16.b §b.3 elenca `shared_input` fra i motivi di esclusione di un candidato; oggi il codice lo usa per lo stesso digest fra ingressi (`calibration_analysis.cpp:928`), cioè per candidato.
- ADR-16.b §b.6: il default prende la correzione di priorità più alta «per ciascuna delle due catene», separatamente; D-16, riga «Decisione» (`docs/decisions/D-16-calibrazione-incompleta.md` riga 13), dice lo stesso, «per la catena del light e per quella del flat». Con l'esclusione per ricetta, le due scelte separate possono dare una coppia non ammissibile (per esempio `D` e `F` con un frame comune).

**Opzioni.**
- A. Default = coppia ammissibile massima in ordine lessicografico: prima la priorità del light, poi quella del flat. Ledger: la correzione che cade ha motivo `master_excluded` con `shared_input` nel contesto. Emendamenti in C0a di ADR-16.b §b.6 e della riga «Decisione» di D-16 (verbale: emendamento datato, decisione del coordinatore).
- B. Ordine inverso (prima il flat).
- C. Esclusione per candidato anche per i frame comuni (il master con l'intersezione esce da ogni catena).

**Raccomandazione: A.** Conserva la priorità del light già scritta per le righe di §b.6 e tocca solo il caso nuovo. C esclude correzioni valide (un dark con un frame in comune col flat resta utilizzabile senza il flat). Conseguenza: T-M3A-CAL-01 e 02 si rieseguono; gli esiti non cambiano senza intersezioni.

---

## L14. Light RAW e master esterni: catene non raggiungibili

**Domanda.** Con un light RAW quali catene e quali righe di ADR-16.b §b.6 sono raggiungibili, e come si correggono i testi e i test che le danno per raggiungibili?

**Fatti.**
- ADR-16.b §b.14 (`ADR-16-stati-master.md` riga 379): «Master esterni e light RAW non si combinano: la calibrazione di un light RAW richiede master costruiti dal prodotto da frame RAW». §b.7: un light RAW con un master esterno o da FITS è `decoder_state_mixed` (escluso; nel preflight `incompatible`, `calib.decoder_state_mixed`).
- C-02.b «Fuori» (`C-02-master.md` righe 256-257): il prodotto non produce `Q`, flat `corrected_unnormalized` o `calibrated`, né master `bias_subtracted`; `D'` e `DF'` restano master esterni.
- Quindi con un light RAW le catene raggiungibili sono `light.dark`, `light.bias`, `light.none` e `flat.dark_flat`, `flat.bias`, `flat.none`: sei su undici. Non raggiungibili: `light.bias_dark_sub`, `light.dark_sub_partial` (chiedono `D'`), `flat.bias_dark_flat_sub` (`DF'`), `flat.given_q` e `flat.normalize` (flat preparati).
- ADR-16.b §b.6, riga DFB 110: alternativa esperta «con `D'` e light RAW: divisione con `flat_division_offset = known_not_removed`», irraggiungibile per ogni light, non solo per il RAW: `known_not_removed` chiede un light con `decoder_state` (C-01.b §1, righe 24-25; un FITS resta `unknown`, e con offset `unknown` la divisione non è ammissibile, §b.5), mentre con `D'`, che è solo esterno (`C-02-master.md` riga 257), il light deve essere FITS (§b.7, riga 286). Riga DFB 010: «light RAW: catena flat ammissibile con `known_not_removed` (`raw` solo con INC)», raggiungibile (flat e dark-flat INC dal prodotto). Le righe 111 e 110 con `D'` hanno senso solo col light FITS.
- Stessa classe nei testi di C-01.b: §1 (riga 29) cita il residuo fisico «`B/Q` con `light.dark_sub_partial`», irraggiungibile per la stessa ragione; §6 dà il bound del residuo anche per `flat.given_q` (`m = 1`), `flat.normalize` (`m = 3`) e `flat.bias_dark_flat_sub` (bound generale), che col solo light che ha un residuo dichiarato (RAW con `light.none`) non si combinano; T-M3A-C01-05 (riga 165) chiede `light.dark_sub_partial` × ogni catena del flat con `flat_division_offset`. T-M3A-CAL-03 (`B/Q` nel percorso parziale) resta valido con `light.none` su light RAW. T-M3A-CAL-04 (ADR-16.b riga 365) e T-M3A-TYP-17 (ADR-03 riga 545) chiedono «una esperta di ogni riga di §b.6»: per la riga 110 va presa un'esperta raggiungibile.
- Testi che oggi danno per raggiungibili le catene escluse: T-M3C-VAR-01 (ADR-17.b, riga 398 di `ADR-17-varianza.md`: «ogni catena di ADR-16.b §b.5 × light {FITS, RAW con `noise_model`}»); L8 A della bozza (job minimo a cinque ingressi con `D'` e `DF'` anche nella voce RAW); C6, C8 e C13 del piano (T-M3A-C01-04, 05 e T-M3A-C01-10 su light RAW senza restrizione). T-M3A-TYP-17 chiede un light RAW come caso a sé, non incrociato con `D'`: resta com'è.
- Ad analisi, un light RAW con `D'` esterno dà `D'` `excluded` (`decoder_state_mixed`) e la riga DFB si calcola senza di lui (§b.6, «Livelli»): nessuno stop, nessuna sostituzione. Il comportamento è già definito; mancano i testi che lo dicano dove oggi promettono altro.

**Opzioni.**
- A. Emendamento in C0a: (a) ADR-16.b §b.6, l'alternativa della riga DFB 110 si toglie perché irraggiungibile per ogni light, con rinvio a §b.14 e a C-01.b §1, e una nota dice quali celle un light RAW raggiunge; C-01.b §1 senza «e `B/Q` con `light.dark_sub_partial`» e §6 col bound del residuo per le sole `flat.dark_flat` e `flat.bias` (`m = 5`); criteri di T-M3A-CAL-04 e T-M3A-TYP-17 con un'esperta raggiungibile per la riga 110; (b) T-M3C-VAR-01 in ADR-17.b §b.12: «ogni catena × light FITS; × light RAW (decodificato, `noise_model`) per le catene raggiungibili da un light RAW», più un caso light RAW con `D'` esterno che verifica l'esclusione `decoder_state_mixed`; (c) T-M3A-C01-10 e la parte RAW di T-M3A-C01-04 ristrette alle celle raggiungibili; criterio di T-M3A-C01-05 senza `light.dark_sub_partial`, con `light.none` solo con `flat.dark_flat` e `flat.bias` su light RAW, più `light.none` + `flat.none`; (d) L8 con job minimo RAW su master del prodotto da RAW, nella forma A1 o A2 di L8.
- B. Produrre `D'` o `DF'` dal prodotto per i light RAW: escluso da C-02.b («Fuori»: un `D'` dal bias del prodotto è `light.dark` e porterebbe `shared_input`), e fuori perimetro.
- C. Ammettere master esterni con un light RAW sotto una dichiarazione dell'utente sul nero: contraddice §b.7 e §b.14 (il nero dichiarato è la sola sentinella dell'offset) e riapre una decisione già rivista.

**Raccomandazione: A.** Non cambia nessuna regola, allinea i testi al comportamento che §b.7 e §b.14 già fissano, e rende i criteri dei test eseguibili. Il limite resta dichiarato: con un light RAW le catene con due sottrazioni e i flat preparati non sono provati, né sul sintetico né sul reale.

---

## Review del piano

- Giro 1: FAIL, 9 MED; giro 2: FAIL, 2 MED e 5 LOW. Artefatti in `.omc/artifacts/ask/review-M3c-plan-round{1,2}-claude-*.md`.
- Arbitraggio del coordinatore (11 novembre 2026, tetto di 2 giri raggiunto): MED del giro 2 accolti come scritti dal revisore e corretti, insieme ai LOW; nessun terzo giro; gli emendamenti si rivedono nella review dell'unità C0a.

## Decisioni del coordinatore (11/11/2026)

Decise dal coordinatore; lo stato di ogni lacuna passa da aperta a decisa. L'unità C0a di `plans/M3c.md` le traduce negli emendamenti, con la sua review (L3 in C0b).

- **L1 — A.** Operatore nuovo per la `.b` con kernel nell'ordine di ADR-17.b §b.2; la `.a` resta con kernel e nodo propri, ma non invariata: la sua uscita acquista `ASTRVSCP = independent` per ADR-03.b §b.4, con `calibration_algorithm_version` 1 → 2 e nodi `.a` `stale` (unità C4v, decisione 1 sulle interfacce); emendamento di §b.11 ristretto alla `.b` in C0a.
- **L2 — A.** `normalization_region` obbligatoria (`full` o rettangolo allineato al periodo CFA) per ogni catena che calcola `N`; regione assente: esclusione con `metadata_missing.normalization_region` nell'analisi, stop solo nel nodo e nel preflight; emendamenti di ADR-16.b e C-01.b §8 in C0a.
- **L3 — 1C + 2A + 3B.** Mappa prodotta dai master o esterna dichiarata, in uno slot della ricetta; rilevazione per soglie su mediana e MAD scalata per canale CFA su tutta l'immagine, senza default né bordi propri; marcatura col riuso di `master_invalid` (bit 3), origine estesa in ADR-03.b, conteggio dedicato dei pixel della mappa nel report; nessun cambio di `bit_names`, `reserved_mask` né dei report di `.a` e master; contratto in C0b.
- **L4 — A.** Light RAW decodificato intero in `prepare` nello spill dichiarato (quota `S·6`), fasce lette dallo spill, riverifica in `finalize`, stop senza spill; testo in ADR-06 con L11.
- **L5 — A.** Codice scalare comune ai due percorsi per le catene `.b`, come B5; il kernel AVX2 della `.a` non cambia.
- **L6 — D** (l'opzione A non è realizzabile: costruttore privato). Sito `check_fault("job.finish")` in `sqlite_dag_store::finish_job`, prima del commit; modifica dichiarata della base con emendamento di BASE §2.1 in C0a; C12 diventa test rossi prima e una riga di codice da un agente diverso (Sonnet), con mutazione, fusa dopo il ff del gate M3.b; il test conta le occorrenze di `job.finish` per colpire la chiamata di `settle()`.
- **L7 — A.** Funzione pura `selezione + inputs() → un nodo per light`, master condivisi come ingressi `from_node`; covarianza fra light tramite `covariance_sources`.
- **L8 — A1.** Due voci del registro: FITS con varianti `intera` e `blocchi` e job minimo a cinque ingressi con master esterni; RAW con master del prodotto da RAW preparati nella factory, come `make_cache_rebuild` e `make_master_raw`; nessun emendamento di BASE §3.1.
- **L9 — A.** Il gate M3.c esegue e registra la parte di T-CAL-08 che può eseguire (sintetica e dato reale ottenibile); la riga T-CAL-08 della matrice si chiude in M3.s, come vuole il registro.
- **L10 — A.** Valutatore della covarianza per riferimento come funzione pura nel core (`calibration_covariance.cpp`), riusata da M3.h; oggetto del criterio (C) di T-M3C-VAR-03.
- **L11 — A.** Emendamento di ADR-06 prima del codice (C0a): somma sugli slot usati, quota di spill del light RAW, stop prima di ogni prenotazione; slot della mappa aggiunto da C0b; test T-M3C-MEM-01.
- **L12 — A.** PUB-LFC-01: le righe DFB ottenibili per sottoinsiemi di candidati più le omissioni `user_omitted` sulla riga 111; criteri su ledger, report, `light_offset` e coerenza dei pixel invalidi, senza verità sui valori.
- **L13 — A.** `shared_input` per ricetta; default = coppia ammissibile massima in ordine lessicografico, prima il light poi il flat; emendamenti di ADR-16.b §b.6 e della riga «Decisione» di D-16 in C0a; T-M3A-CAL-01 e 02 rieseguiti.
- **L14 — A.** Emendamenti in C0a che allineano ai casi raggiungibili da un light RAW (§b.14) i testi di ADR-16.b §b.6 (alternativa della riga 110 tolta), C-01.b §1 e §6, i criteri di T-M3A-CAL-04, T-M3A-TYP-17, T-M3A-C01-05, T-M3A-C01-10, T-M3C-VAR-01, e il job minimo RAW di L8.
- **L6 bis — A + C** (chiusura del job fallita, decisa durante il giro di correzioni di C0a). Fatti: `src/core/job.cpp:93-140` (`stopped`): se `settle` lancia, diagnosi dell'errore secondario su stderr e rilancio dell'arresto originale (righe 98-105); nessun `job_outcome`, nessuna provenance; la transazione di `finish_job` è annullata e il record del job resta `running`. `docs/contracts/BASE-confini.md` OB-02 non copriva il caso; OB-01 era già esplicito («arresto originale con contesto»). Decisione: (A) OB-02 dice ciò che il codice fa: se la chiusura del job fallisce, l'arresto originale (o l'eccezione estranea) si propaga invariato, la diagnosi dell'errore secondario va su stderr, non c'è `job_outcome` né provenance; è un limite dichiarato. (C) Lo stato persistito del record dopo un guasto sul sito `job.finish` è `running` (transazione non confermata) e lo tratta il recupero alla riapertura (`sqlite_recovery.cpp:355`: `running` → `interrupted`); T-M3C-SETTLE-02 di C12 lo asserisce (job riletto con una connessione nuova in sola lettura: `running`; nessuna provenance nuova per il nodo). Testo emendato (C0c, 11 novembre 2026; rapporto di C12, correzioni del giro 1): il test dello stato persistito è assorbito in T-M3C-SETTLE-01, che asserisce `running` (connessione nuova in sola lettura, nessun artefatto nuovo del nodo) su tutti e quattro i percorsi di chiusura fallita; l'ID T-M3C-SETTLE-02 è ritirato. Scartata B (costruire comunque un `job_outcome` con uscita 2): percorso alternativo, cambia `job_outcome`, workflow e scheduler e nasconde lo stato `running`. Emendamento L6 bis di OB-02 in BASE §2.1.
- **Regione dichiarata senza flat candidato** (rilievo 4 della review di C0a, deciso dal coordinatore l'11/11/2026): nell'analisi la dichiarazione `normalization_region` si controlla solo nella forma (`calib.param.normalization_region`), come le dichiarazioni termiche del flat; nessun confronto con `W` e `H`; una ricetta che la porta con `flat.none` si ferma con `calib.param_not_applicable.normalization_region` (ADR-16.b §b.15).
- **Incoerenze segnalate alla chiusura del piano, decise**: import di un FITS con `VARIANCE` senza `ASTRVSCP` → la portata resta assente e `measure` porta `variance.scope_unknown` (`io.import` non calcola una varianza); la regola di ADR-03.b §b.4 riga 325 si chiarisce in C0a prima del codice di C4v. T-M3A-TYP-16: i casi che chiedono solo `variance_scope` in C4v, quelli con `demosaic` a M3.d. Il codice di M3.d si fonde dopo il ff del gate M3.c (non dopo la sola C4v). Master: nessuno stop nuovo per ingressi `marginal`; la frase di ADR-03.b riga 326 si chiarisce in C0a con rinvio ad ADR-17.b §b.8.
- **Valutatore per riferimento: risultato non finito e underflow** (punto lasciato al contratto dal rapporto di correzione di C1, 11/11/2026). Un risultato non finito del valutatore di ADR-17.b §b.3 è uno stop tipizzato, senza valore sostitutivo; codice coerente con quelli già usati per la varianza non rappresentabile, o proposto nello spazio dei nomi esistente. L'underflow graduale dà il valore IEEE: dentro i margini della regola I se il protocollo li copre, altrimenti limite dichiarato. Applicata da C0c in ADR-17.b §b.3 e §b.13 (codice proposto `numeric`, `var.reference_covariance_nonfinite`, da confermare; il protocollo non copre l'underflow, quindi limite). Testo emendato (giro 1 di review di C0c, 11/11/2026): codice, categoria `numeric` ed estensione a ingressi e intermedi confermati; test: estensione di T-M3C-VAR-04 (unità C9) con i casi del non finito e dell'underflow. Dominio del valutatore (decisione del coordinatore dell'11/11/2026, chiusura dei LOW del giro 2 di C0c): pixel validi in entrambi i light; su un pixel con un bit acceso nella maschera di uno dei due light il valutatore restituisce NaN senza calcolo e senza stop (ADR-03.a, ADR-17.a, §b.4 di ADR-17.b), e la chiamata sull'insieme di pixel prosegue; lo prova il caso (iv) di T-M3C-VAR-04: NaN sul pixel invalido (per esempio `q = 0`), valore atteso sui pixel validi vicini, nessuno stop.
- **Protocollo C1, versione 2, per T-M3C-BPM-04 (b)** (11/11/2026): la parte (b) di T-M3C-BPM-04 si misura con la versione 2 di `docs/evidence/M3c-protocollo.md`; i suoi parametri stanno nel protocollo, §11. La versione 1 (T-M3C-VAR-02 e VAR-03) resta intatta.
- **Stop per fixture sbagliata dopo la generazione delle realizzazioni del gate** (11/11/2026; punto 2 del rapporto di correzione di C1): chiede una versione nuova del protocollo con seed del gate nuovi, ammessa solo se nessun criterio è stato valutato, cioè se il run non è entrato nella fase 2 (protocollo §1, «Ordine dei controlli»). Dopo un criterio valutato vale la finestra degli emendamenti chiusa (protocollo §9): un run senza verdetto si ripete solo identico.
- **Dimensione della fixture di C2a** (11/11/2026): circa 1200 righe (`syn_cal08_scene.hpp` più `test_syn_cal08_scene.cpp`: 1203 dopo il giro 1, 1228 dopo il giro 2) contro le circa 450 del piano. Scostamento accettato: la crescita viene dai rilievi della review (intestazione con la deviazione, i casi generabili e i massimi; due test nuovi; controlli per ruolo e per la scena RAW). Stima aggiornata in `plans/M3c.md`, C2a.
- **`both_sources` della mappa dei pixel anomali** (decisione del coordinatore dell'11/11/2026, rilievo dell'unità C11a): `both_sources` conta solo i pixel trovati alti o bassi dalla rilevazione in entrambe le sorgenti; `source_invalid` è una categoria propria e non vi entra. Applicata da C0c in C-01.b §bpm.10, «Report del nodo di rilevazione».
- **Review incrociata dei piani di M3, giro unico** (11/11/2026), decisioni del coordinatore che toccano M3.c:
  - punto 16 e punto 19 (61 f): i due emendamenti di ADR-03.b §b.4 entrano fra quelli di C0a e sono scritti in `docs/contracts/ADR-03-pixel-maschere.md`; la regola di presenza della portata di C4v vale per gli operatori che calcolano o propagano una varianza, `io.import` conserva ciò che il file dichiara (portata assente, `variance.scope_unknown`); caso di test in T-M3A-TYP-06, parte M3.c.
  - punto 32: il gate verifica con due comandi `trace.py check` (`build/dev` con `tmp/dev-full-junit.xml`, `build/release` con `tmp/release-junit.xml`), entrambi con uscita 0 e «0 non coperti»; il piano li cita in §9 punto 7 e in C13.
  - punto 61 b, che chiude L10 nell'interfaccia: C9 espone come funzioni pure pubbliche la sequenza per pixel di ADR-17.b §b.3 (`ρ_{i,M}(x)`), il confronto degli insiemi di digest e il valutatore; C6 espone `covariance_sources`; M3.h (I2, H7a) li compone senza riscriverli. Blocca H7a di M3.h: da decidere prima di C9, già decisa.
  - punto 61 e e punto 63 a: le unità di M3.d che consumano l’uscita della `.b` si fondono dopo il ff del Gate M3.c (la regola specifica di questo file vale); le unità di M3.d che non chiamano codice di M3.c seguono il punto 47 a; M3.c è prerequisito di registro di M3.d, vale il punto 18.
  - punto 63 d: C13 (T-M3C-REAL-01) usa il supporto comune di S2c di M3.s per leggere `data/public`.

## Decisioni dell'unità C2a

Scelte dell'autore della fixture `FIX-SYN-CAL-08` (generatore, `tests/fixtures/syn_cal08_scene.hpp`), accettate dal coordinatore l'11/11/2026. Una riga ciascuna: scelta e motivo. Fonte: rapporto di correzione di C2a, nella forma finale dopo la chiusura dei LOW del giro 2.

1. Variante dyadic con `q` minimo 1/2 e polvere 1/4 (deviazione da C-01.b §9): i casi esatti di ADR-16.b §b.12 vogliono `Q` potenza di due, e nessuna sta in [0,6, 1); la non dyadic tiene 0,6 e 0,3 (nota in C-01.b §9).
2. Entrambe le varianti senza rumore: la fixture dà la verità deterministica; le realizzazioni rumorose (C10, MC-lin) le genera chi le usa con `syn_cal::gauss_stream`, sulla stessa scena.
3. `B_F = B`, stesso offset fisico per flat, bias e light: ADR-16.b §b.5 lo ammette, e la sensibilità di C-01.b §9 aggiunge lo stesso `Δ` a tutti i frame con offset.
4. Difetti: pixel caldo (3, 9) con `d = 32` e morto (21, 2) con `q = 0`, fuori dalla regione: coprono il termico estremo e `Q = 0` senza toccare `N`.
5. Geometria 24 × 16, stelle (9, 6) e (14, 9), leggi di `d`, `S`, `K` e costanti `t_L`, `t_F`, `u_d`, `u_S`: è la scena più piccola con quattro anelli di vignettatura, termico in minoranza per canale nella regione (8 su 24) e campioni interi esatti in f32.
6. Regione standard [6, 18) × [4, 12), uguale alla zona `ρ < 1/2`, e flat `calibrated` normalizzato sulla regione: `N` sulla regione vale `K` e sull'immagine intera no, quindi un `N` calcolato sulla regione sbagliata si vede (L2).
7. Vincolo di allineamento CFA della regione solo con `cfa_channel_median`, allineato a L2 e ADR-16.b §b.15: con una regione CFA dispari esistono solo `N` globale e flat `calibrated` globale.
8. Varianze per ruolo `c · (4 + ((x + 3y) mod 4))/16`, `19 · 2⁻²⁰` per il flat `calibrated`, `plane` per gli ingressi FITS e per i master della scena RAW, `noise_model` per il light RAW: dyadic, distinte e non nulle per ruolo, così un termine omesso cambia il valore (T-M3A-C01-08).
9. Modello di rumore RAW `g = 2`, `R = 3`, `offset_adu = 600`: `R²` intero e la divisione per 2 danno una varianza esatta in f32 su ogni campione intero del light RAW.
10. Neri dichiarati 600; 512 + {80, 88, 104, 96}; motivo {1, 4, 2, 8, 5, 7}; RGGB con indici LibRaw {0, 1, 3, 2}, origine (0, 0), white 65535: valori distinti per colore e posizione e periodo 2 × 6 che rompe il 2 × 2, così un indice o un periodo letto male cambia il nero.
11. Flat `calibrated` = f32 più vicino a `q K/N_decl` (pari a metà), e la verità di `flat.given_q` è il campione: il file f32 non può portare il razionale, e il prodotto legge il campione.
12. `flat.bias` dyadic non esatto sui pixel con `d > 0`, con l'insieme esatto esposto come `flat_bias_exact(scene)`, valido solo con la regione standard (con ogni altra regione si rifiuta): un `Fc` potenza di due con `0 < t_F d` e `β⁺ < 1` non esiste (premessa in C-01.b §9).
13. Master della scena RAW interi in [0, white]: sono valori che un decoder produce, con gli stessi campioni della scena FITS.
14. Light RAW mono rifiutato: il decoder produce solo CFA.

## Decisioni dell'unità C5

1. Limite dichiarato: con `noise_model` su un membro della catena del flat, un passo non rappresentabile ferma con `var.plane_values` invece di `result_nonfinite`; la correzione tocca `prepare_flat_b` di C4 (DI-M3 115 e).
