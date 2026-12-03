# Lacune di M3.j: domande aperte per il coordinatore

Stato: **DECISE**. L1, L1-R, L2, L4, L5, L7, L8, L9, L10, L11, L13, L13-P e L15 dal coordinatore al `docs/decisions/M3-interfacce.md` punto 79, registrate in J0 con l'esito in testa a ciascuna e scritte in [C-11](../contracts/C-11-maschere.md); L14 ai punti 10 e 18, L6 e L12 al punto 29, L3 al punto 55 b. Per ognuna restano sotto fatti, opzioni e raccomandazione che hanno motivato la scelta. Nessuna richiede l'utente: non toccano GUI, licenze, costi o credenziali. Interfacce riconciliate con `docs/decisions/M3-interfacce.md` e con le richieste delle altre slice: sezione «Riconciliazione delle interfacce» in fondo.

Fonti dei fatti: `ASTRO_POSTPROCESSING_PLAN_v2.2.1.md` (§7.12, §7.13, §7.14, §10.12, §11.11, §14.3, registro dell'appendice D); `docs/contracts/ADR-03-pixel-maschere.md`, `ADR-04-persistenza.md`, `ADR-05-dag-provenance.md`, `ADR-06-budget-scheduler.md`, `ADR-09-algoritmi.md`, `ADR-17-varianza.md`, `BASE-confini.md`; bozze `plans/M3e.md`, `M3f.md`, `M3g.md`, `M3h.md`, `M3i.md`, `M3k.md` e i rispettivi file di lacune nei worktree `m3<y>-plan` (sola lettura); decisioni del coordinatore `docs/decisions/M3-interfacce.md`; codice del checkout principale all'albero `2f4d34e`, sola lettura. Nessun file `C-11`, `C-09`, `C-04`, `ADR-10` esiste in `docs/contracts/` (cercato con `ls docs/contracts/`).

---

## L1. Persistenza di eventi e asset

**Stato: DECISA dal coordinatore** (`docs/decisions/M3-interfacce.md` punto 79): opzione D (catena, un evento per nodo, costo `O(1)` per evento con P-D); scritta in C-11 §2.2, §8.3.

**Domanda.** Dove vivono l'event log di una maschera dipinta e i dati degli asset: nei parametri del nodo, con lo schema attuale, o in tabelle nuove (ADR-04.b)?

**Fatti.**
- §7.14 (riga 877): «raster versionato o event log durevole con rasterizzazione deterministica. Il database conferma il record solo dopo la persistenza». ADR-04.a, «Fuori da M2» (riga 323): «asset utente e event log delle maschere dipinte» rinviati, insieme a ADR-04.b. ADR-03.b §b.7 (riga 370): «Generatori, eventi, rasterizzatore, cicli di dipendenza e persistenza sono di C-11, ADR-04.b e M3.j».
- `plans/M3.md` (tabella M3.entry): ADR-04.b «anche per j se gli edit serializzati toccano lo schema». `tools/trace.py prereqs M3.j` contiene ADR-04.a, non ADR-04.b: il registro non lo richiede.
- ADR-05.a: `params` è JSON canonico (JCS) e entra nella chiave; `inputs` è un vettore ordinato di (`input_name`, `node_key` o `content_digest`) (righe 45-62); la riga di `nodes` non si aggiorna mai dopo l'inserimento (ADR-04.a, tabella `nodes`); undo e redo spostano gli snapshot senza riscrivere `nodes` (ADR-04.a righe 104-122).
- Un precedente di estensione dello schema 1 senza ADR-04.b esiste: F-IO-08 (ADR-04.a righe 318-319).
- Codice: i nodi entrano nello store da `recipe_graph::resolve` e `apply_recipe` (`dag_store.hpp:104`), e i nodi delle maschere passano da lì (piano §2, «Confini condivisi»). La risoluzione visita gli ingressi in ricorsione (`resolver::visit`, `node.cpp:258-283`): la profondità di ricorsione è il cammino più lungo della ricetta (catena, riferimenti di combine, antenati della sorgente), L13. `descendants` dello store usa una CTE ricorsiva SQL (`sqlite_dag_store.cpp:191-200`), senza ricorsione C++; non esiste un'API degli antenati.
- Esecuzione e ricostruzione oggi: un job parte su uno slot (`start_job`, `dag_store.hpp:79`); la recovery marca `present = 0` («nodo da ricostruire», ADR-04 riga 92), propone e non riesegue (riga 259); il resume è `resume_workflow` (righe 261-270), che richiede una definizione registrata da `run_workflow` con un passo `(slot, nodo)` per slot distinto e target uguale al nodo del passo; `run_workflow` esegue tutti i passi, `resume_workflow` riusa le fasi sicure ed esegue le altre. Per la cache: «nessun percorso ricostruisce da solo» (riga 201). Un job che trova assente l'artefatto di un ingresso si ferma (precedente: `calib.master_artifact_mismatch`, `calibration_job.cpp:169-177`).
- Ogni evento aggiunto produce un nodo nuovo in A e in D; se il nodo si esegue, pubblica un raster di `4·W·H` byte. Il costo su disco dei raster è quindi lo stesso nelle due opzioni; cambiano i parametri e il calcolo.

**Opzioni.**
- A. Log intero nei parametri di ogni nodo maschera (JCS, chiave del nodo): il nodo dopo `n` eventi contiene tutti gli `n` eventi; raster ricalcolato da zero; ogni evento aggiunto è un nodo nuovo e uno snapshot nuovo (undo e redo già funzionanti). Nessuna tabella nuova.
- B. Tabella `mask_events` append-only con migrazione dello schema; il nodo cita l'identità del log. Richiede ADR-04.b e una migrazione reale.
- C. Event log come file artefatto con il proprio digest, citato dal nodo.
- D. **Catena, un nodo per evento**: i parametri del nodo contengono un solo evento; l'ingresso `previous` è la chiave della maschera precedente (la radice è `mask.paint` vuota della geometria dichiarata, `mask.derive` o `mask.import`); un evento `combine` o `opacity` aggiunge la chiave dell'altra maschera fra gli ingressi. Revisione = profondità (radice = 1), scritta nei parametri dell'evento e controllata sul padre (L2). Undo e redo spostano lo slot sul nodo precedente o successivo come oggi. Nessuna tabella nuova.

**Costi a confronto** (`e` = byte medi di un evento in JCS; `n` = eventi della maschera; `R = 4·W·H` byte del raster):

| | A, log intero | D, catena |
|---|---|---|
| Parametri del nodo `n` | `n·e` | `e` |
| Parametri nello store dopo `n` eventi | `e·n(n + 1)/2`, quadratica | `n·e`, lineare |
| Esempio: `e` = 16 kB (tratto di 1000 punti a ~16 B), `n` = 1000 | nodo finale 16 MB; totale ~8 GB | totale 16 MB |
| Raster su disco, se ogni nodo si esegue | `n·R` | `n·R` |
| Calcolo per un evento nuovo | rasterizzazione completa: `n` eventi più l'inizializzazione `O(R)` | lettura del raster precedente `O(R)` più un evento |
| Ricostruzione di un artefatto mancante | rieseguire il job dello slot del nodo: `n` eventi | secondo il meccanismo sotto (R2: richiesta esplicita, fino a `n − 1` eventi ripetuti in un raster di lavoro, pubblica il solo nodo richiesto) |
| Profondità del cammino nella ricetta | 1 più gli antenati della sorgente | `n` più gli antenati della sorgente e dei riferimenti di combine; ricorsione di `node.cpp:258-283` secondo L13 |

Con i limiti di L13 su `A` (massimo `N` eventi, `B` byte per nodo) la somma dei parametri vale circa `N·B/2`: L13 limita il singolo nodo, non la somma.

**Raccomandazione: D.** Crescita lineare dei parametri e calcolo incrementale dichiarato (il raster precedente è un ingresso del nodo, non una dipendenza nascosta); undo, redo e riapertura restano quelli già provati (T-M2C-*); l'autorità del log è la catena di righe immutabili di `nodes`, confermata nella transazione dello store. Regge a due condizioni scritte in C-11 e verificate: la profondità della risoluzione secondo L13 (con test), e un meccanismo di ricostruzione della catena scelto qui sotto (T-M3J-PERS-01). Se il coordinatore non accetta nessuno dei meccanismi R1 e R2, la raccomandazione è A (R3). A resta corretta ma ha crescita quadratica (esempio sopra). B porta una migrazione e un contratto (ADR-04.b) che il registro assegna a M3.r. C sposta l'autorità su un file che la recovery tratta come cache. In ogni caso J0e aggiunge ad ADR-04 un'«Estensione M3.j» (eventi nei parametri, asset congelato, ingresso mancante e ricostruzione, recovery) e corregge la frase di ADR-03.b §b.7 riga 370, con review.

### L1-R. Ingresso mancante e ricostruzione della catena — da decidere prima dell'unità del contratto (J0, J0e)

**Stato: DECISA dal coordinatore** (`docs/decisions/M3-interfacce.md` punto 79): R2: ingresso senza artefatto → `mask.input_absent`; ricostruzione solo con l'opzione esplicita `rebuild_chain`, fuori dalla chiave e nella provenance; nessuna ripetizione annidata; scritta in C-11 §8.3.

Con D il job del nodo `n` legge l'artefatto del nodo `n − 1`; se manca (recovery, `present = 0`), nessun percorso del prodotto lo ricostruisce da solo, e i contratti non dicono chi lo ricostruisce. In tutte le opzioni l'ingresso mancante è uno stop tipizzato prima di ogni prenotazione: `mask.input_absent` (codice proposto, categoria in C-11), con il nome dell'ingresso e la chiave del padre; vale per la maschera precedente, per i riferimenti di combine e opacity e per la sorgente di `mask.derive` e di `mask.freeze`.

- R1. Workflow della catena: ogni nodo della catena è target di uno slot proprio (creato con l'evento, nella stessa `apply_recipe`) e la ricostruzione è `run_workflow` (o `resume_workflow` se la definizione è registrata) sui nodi dal primo con artefatto assente al nodo voluto, ≤ `N` passi. Usa solo meccanismi esistenti, ma ogni snapshot contiene tutte le coppie degli slot attaccati (ADR-04 riga 106): con uno slot per nodo le coppie crescono come `n(n + 1)/2` (500 500 per `n` = 1000), e `run_workflow` riesegue tutti i passi.
- R2. Ripetizione esplicita nel job: dopo lo stop, il chiamante chiede la ricostruzione sul job del nodo voluto (opzione della richiesta, fuori dalla chiave, registrata nella provenance; precedente: il job esplicito `cache.rebuild`, ADR-04 riga 201). Il job cerca all'indietro, con un ciclo e non in ricorsione, il primo antenato della catena con artefatto presente (≤ `N − 1` passi), ripete gli eventi con le stesse funzioni del percorso incrementale in un solo raster di lavoro e pubblica solo l'artefatto del nodo voluto; gli antenati ripetuti stanno nella provenance e i loro artefatti restano assenti. Un riferimento di combine o una sorgente non maschera senza artefatto non si ripete: `mask.input_absent` con la sua chiave, e il chiamante riesegue prima il job di quello slot. Bit-identità col percorso incrementale verificata (T-M3J-PERS-01). Nessuno slot e nessuna tabella nuovi.
- R3. L1 = A: il nodo contiene tutti gli eventi e la ricostruzione è la riesecuzione del job del suo slot; costo dei parametri quadratico (tabella sopra).

**Raccomandazione: R2.** Ricostruzione esplicita come chiede ADR-04 (la recovery propone, il comando è separato), costo lineare in `N`, una sola implementazione degli eventi (la ripetizione chiama le stesse funzioni), nessuna crescita degli snapshot. R1 porta una crescita quadratica degli snapshot e una riesecuzione completa; R3 una crescita quadratica dei parametri. Con R2 il congelato (L9 A) usa la stessa ripetizione per ricalcolare una sorgente assente.

---

## L2. Tabella di `mask_info` e definizione della revisione

**Stato: DECISA dal coordinatore** (`docs/decisions/M3-interfacce.md` punto 79): opzione A (`kind` della radice, `combined` se un evento cita un'altra maschera, `rasterizer` = versione del motore degli eventi, `mask.freeze` col `mask_info` della sorgente); scritta in C-11 §8.2; emendamento di ADR-03.b §b.7 in J0e.

**Domanda.** La tabella di `mask_info` (ADR-03.b §b.7) va emendata per gli edit sulle maschere derivate e per i generatori con più ingressi? Che cos'è la revisione?

**Fatti.**
- ADR-03.b §b.7 (righe 361-368): `kind` ∈ {`painted`, `imported`, `derived`, `combined`}; `rasterizer` presente se e solo se `kind` è `painted` o `combined`; `sources` vuoto per `painted` e `imported`, un elemento per `derived`, almeno due per `combined`; `revision` ≥ 1.
- La riga di `plans/M3.md` chiede edit (morfologia, feather, invert, combine, opacity) come eventi: un feather applicato a una maschera di luminanza dà una maschera derivata con eventi, quindi con un rasterizzatore, che la tabella vieta.
- Il generatore di stelle legge la lista stelle e la geometria dell'immagine di riferimento; quello di oggetto, secondo L6, l'immagine e il fondo: più di una sorgente, che la tabella vieta per `derived`.
- `sources` porta coppie (`node_id`, `revision`): per un nodo immagine la revisione non è definita in nessun contratto (ADR-05.a non ha revisioni, solo chiavi e generazioni).
- T-M3A-TYP-10 (ADR-03.b §b.10) è assegnato a M3.j e non è eseguito: i suoi criteri si possono cambiare prima della misura.

**Opzioni.**
- A. Emendamento di §b.7: `rasterizer` presente se e solo se il nodo ha almeno un evento nella sua catena o `kind = painted`; `derived` con una o più sorgenti, la prima è l'immagine o la lista che il generatore classifica; revisione = 1 + numero di eventi (con L1 D: profondità nella catena, radice = 1), scritta nei parametri dell'evento e controllata all'aggiunta come «revisione del padre + 1 ≤ N» sui soli parametri del padre (controllo locale, nessuna visita della catena; L13), quindi funzione pura del nodo; la maschera precedente della catena non è una «sorgente» (`sources` resta quello della radice, più le maschere citate da `combine`); per una sorgente non maschera la revisione è assente e conta la chiave del nodo (`node_id`).
- B. Tabella invariata; una maschera derivata con edit diventa un nodo `combined` artificiale, e i generatori multi-sorgente si spezzano in nodi intermedi.
- C. Revisione come contatore per slot nello store (cambia con ogni modifica, anche senza eventi).

**Raccomandazione: A.** Rende ricostruibile `mask_info` dal solo nodo, quindi uguale dopo la riapertura; B fa mentire `kind`; C mette nello store uno stato che la chiave non vede e rompe «stessa maschera e stessa revisione, stesso raster» (C-11 campo 8). Emendamento in J0e, con review.

---

## L3. Formato dell'artefatto raster

**Stato: DECISA dal coordinatore** (`docs/decisions/M3-interfacce.md` punto 55 b): opzione A, nessun formato della maschera registrato in `input_formats()`; M3.i, M3.l, M3.m e M3.n si allineano.

**Domanda.** Come si scrive il raster della maschera fra un nodo e l'altro?

**Fatti.**
- ADR-03.b §b.7, ultima riga: «il formato su disco della maschera non è deciso qui».
- Il lettore FITS legge e riscrive f32 mono con `BUNIT = dimensionless` e roundtrip bit-esatto (ADR-03.a); `edit_mask` rifiuta valori fuori intervallo (`image.cpp:199-203`).
- Aggiungere un formato ha un punto di estensione previsto: dichiarazione `input_format` ed elenco `input_formats()` (BASE §2.5, emendamento L1; `input_format.hpp:31`), coperto da T-M3BASE-20…22 per formato.
- C-10.b (M3.s) scrive le maschere come estensioni nell'export; non serve allo scambio interno.

**Opzioni.**
- A. FITS mono f32, `BUNIT = dimensionless`, senza HDU `INVALID` né `VARIANCE`, letto dal confine FITS esistente e convertito in `edit_mask` con controllo di intervallo; `mask_info` nei parametri e nella provenance del nodo, non nel file.
- B. Formato proprio (`astro.mask.v1`: intestazione JSON più f32 little-endian) con un `input_format` nuovo.
- C. FITS con keyword nuove per `mask_info` (modifica del lettore FITS, confine condiviso).

**Raccomandazione: A.** Nessun confine toccato e nessun lettore nuovo da proteggere (NFR-SEC-01); un raster con bit di invalidità o varianza è uno stop di J2. C cambia il lettore condiviso senza bisogno; B aggiunge un lettore.

Conseguenza per i consumatori: la bozza di M3.i (E5, `plans/M3i.md` §3, E5) si aspetta il formato della maschera registrato in `input_formats()`. Con A non nasce un formato nuovo: la maschera si legge dalla voce FITS già registrata in `input_formats()`, come ogni artefatto letto da un job (decisione 14), con la conversione controllata di J2; un artefatto maschera si distingue da un'immagine per il ruolo (ingresso nominato `mask` del consumatore, citato da `mask_ref`) e per l'operatore del nodo citato (`mask.*`, altrimenti `mask.ref_not_mask`). Divergenza 1 di §3 del piano, chiusa.

---

## L4. Rasterizzazione di brush e poligono

**Stato: DECISA dal coordinatore** (`docs/decisions/M3-interfacce.md` punto 79): opzione A (virgola fissa, `Q` = 256, interi a 128 bit, `r²·|b − a|²` ≤ `2^101`); scritta in C-11 §6.1, §6.4.

**Domanda.** Con quale campionamento, aritmetica e regola dei bordi si rasterizzano brush e poligono, perché il raster sia bit-esatto e verificabile da un oracle indipendente?

**Fatti.**
- C-11 campo 7: «I bordi del brush e del poligono sono definiti»; campo 8: rasterizzatore versionato, stesso raster per la stessa revisione. ADR-09.b §b.4: «Raster bit-esatto dopo riapertura B».
- Coordinate base 0 con il centro del pixel `(i, j)` in `(i, j)` in tutti gli artefatti (decisione 4 del coordinatore).
- In f64 i predicati di orientamento su coordinate arbitrarie sono deterministici ma non esatti: un oracle in razionali può dare un pixel diverso sui casi al limite.
- Lato massimo di un'immagine: `max_axis_length = 65536 = 2^16` (`fits.hpp:34`); `max_pixels = 2^28` (`input_format.hpp:21`).
- Test della capsula (distanza di un centro dal segmento `ab` ≤ `r`): nella zona interna del segmento serve `cross² ≤ r²·|b − a|²`. Con coordinate a 1/256 di pixel entro `[−2^17, 2^17]` pixel (cioè `|c| ≤ 2^25` unità) le differenze sono ≤ 2^26, `cross` e i prodotti scalari ≤ 2^53, `cross²` e `r²·|b − a|²` fino a circa 2^106-2^107: oltre `int64` (2^63): predicati tutti in interi a 64 bit non reggono per la capsula.

**Opzioni.**
- A. Coordinate a virgola fissa nello schema degli eventi (passo 1/256 di pixel, `|c| ≤ 2^25` unità, raggio ≤ 2^24 unità, limiti di L13), campionamento al centro del pixel; orientamento e prodotti scalari in `int64` (≤ 2^53, dimostrato); test della capsula in interi a 128 bit (`__int128` di GCC e Clang sulla piattaforma Linux del progetto, ≤ 2^107 < 2^127, dimostrato in C-11 e richiamato da `static_assert` sui limiti); brush = unione di capsule chiuse (centro alla distanza ≤ raggio); poligono con regola nonzero e regola dei centri sul lato (lato sinistro e superiore inclusi, destro e inferiore esclusi); valore f32 dichiarato per evento. Test al confine dei limiti in J1a e J4 (T-M3J-RAST-01), con oracle in interi a precisione arbitraria scritti nel test.
- A'. Come A, ma tutto in `int64` restringendo i limiti: coordinate entro `[−2^13, 2^13]` pixel a passo 1/16 (`|c| ≤ 2^17`), prodotti ≤ 2^74: ancora oltre `int64`, quindi servirebbero limiti più stretti del lato massimo dell'immagine. Scartata.
- B. Coordinate f64 libere, predicati in f64, campionamento al centro.
- C. Copertura d'area analitica (anti-aliasing) per pixel.

**Raccomandazione: A (64 bit per l'orientamento, 128 bit per la capsula, limiti con dimostrazione).** Oracle indipendente in interi esatti, nessuna differenza fra backend, nessun caso al limite ambiguo, nessun overflow per costruzione. A' non copre il lato massimo di 2^16 pixel; B è riproducibile ma non verificabile in modo esatto; C richiede aritmetica d'area con arrotondamenti e un bound, e i bordi morbidi li dà già il feather (L5).

---

## L5. Metodo e profilo del feather

**Stato: DECISA dal coordinatore** (`docs/decisions/M3-interfacce.md` punto 79): opzione A come filtro a scatola, `k` = 3, bordi rinormalizzati, somme intere esatte e un arrotondamento corretto per passata; oracle razionale bit-esatto e profilo analitico con la regola 2; nessuna `exp`; scritta in C-11 §6.6, §9.2.

**Domanda.** Quale feather, con quale profilo esatto contro cui verificarlo (classe E di ADR-09.b §b.4), e come si garantisce `[0, 1]` senza clip?

**Fatti.**
- C-11 campo 6: «Il feather non deve creare valori fuori intervallo»; ADR-03.b §b.7: un valore fuori intervallo prodotto da un operatore è uno stop, non un clip.
- ADR-09.b §b.3, classe E: senza arrotondamento corretto garantito (per esempio `exp`) serve un bound in ulp con fonte.
- Fatto da dimostrare nel contratto: con pesi non negativi e `x_i ≤ 1`, la monotonia dell'arrotondamento IEEE dà `fl(Σ w_i x_i) ≤ fl(Σ w_i)` nello stesso ordine di somma, e quindi un quoziente ≤ 1.
- `plans/M3.md` (tabella dei test, riga j): «maschere con profilo di feather analitico».

**Opzioni.**
- A. Filtro a scatola separabile ripetuto `k` volte (larghezza `2r + 1`, `k` fisso nel contratto), somma in f64 e divisione per il numero dei campioni dentro l'immagine (bordi rinormalizzati). Profilo su un bordo dritto: funzione di ripartizione della somma di `k` uniformi discrete, razionale esatta; costante preservata esattamente.
- B. Gaussiana campionata e normalizzata: richiede `exp`. Con il punto 42 (deciso dal coordinatore) `exp` correttamente arrotondata entra da CORE-MATH in K2a di M3.k, quindi il bound in ulp della libreria non serve più; resta la dipendenza dal codice di K2a, che col punto 66 conta come base: J5b si fonderebbe dopo K2a, senza aspettare il Gate M3.k (oggi J5b si fonde dopo M3.a). A resta la scelta perché evita `exp` ed è bit-esatta (punto 79).
- C. Rampa sulla distanza euclidea esatta dal bordo: profilo esatto con la sola `sqrt`, ma definita solo per maschere binarie.
- D. Binomiale separabile (pesi dyadic): esatta in f64 solo fino a ordini piccoli.

**Raccomandazione: A.** Profilo razionale esatto per l'oracle di J1a, solo operazioni con arrotondamento corretto, garanzia `[0, 1]` dalla monotonia, vale anche su maschere morbide. C è più semplice ma lascia fuori le maschere derivate continue; B introduce una dipendenza dalla libreria matematica.

---

## L6. Generatori di oggetto e di sfondo

**Stato: DECISA dal coordinatore** (`docs/decisions/M3-interfacce.md` punto 29): opzione A. Oggetto e sfondo usano il solo VALORE del fondo della funzione pura di M3.e, offerta su ogni immagine lineare `marginal` compresa; l'incertezza del fondo non entra nella maschera; C-04 scrive quel dominio. Sotto, fatti e opzioni che la motivano.

**Domanda.** Come si definiscono le maschere di oggetto e di sfondo, e con quali grandezze, senza un fondo di F-POST-03.a (M3.i viene dopo M3.j)?

**Fatti.**
- C-11 campo 2: «La maschera oggetto può richiedere una stima di fondo»; §7.14 (riga 875): lo dichiara il contratto.
- `M3.i requires_all M3.j` (riga 4255): la protezione del fondo di M3.i usa le maschere; un generatore di M3.j che usasse il fondo di M3.i farebbe un ciclo fra slice.
- ADR-09.b §b.2 riga j: «Nessuno stimatore numerico». Il fondo locale della detection è di C-04 (bozza M3.e, L4 di `M3e-lacune.md`); la pila porta un piano di varianza (bozza M3.h, O1) con `variance_scope = marginal` dopo il resampling.
- Decisione 7 del coordinatore: il dominio di C-04 (misure di M3.e) sono i light calibrati `independent`. La pila è `marginal`: le **misure** di C-04 non si fanno sulla pila.
- La funzione pura del fondo di E5 dà il valore per pixel e l'incertezza `wᵀCw` con la covarianza dei pixel come argomento (`plans/M3e.md`, E5; punto 27). Il punto 29 la offre a M3.j per il **solo valore** su ogni immagine lineare, `marginal` compresa; l'incertezza di una somma su più pixel senza riferimento resta vietata (ADR-03.b §b.4 riga 326) e la maschera non la usa. La riga «e → M3.j» di `plans/M3e.md` (§7.1, riga «e → M3.j») dice ancora «sul dominio `independent`»: divergenza 6 del piano, da allineare in M3.e. Il divieto riguarda le misure di C-04 sulla pila, non questo valore.
- `marginal` significa che il piano contiene la diagonale della covarianza (ADR-03.b §b.4 riga 321): la varianza per pixel resta valida, quindi `(x − b̂)/σ` per pixel non richiede il riferimento.
- Un'immagine importata può non avere `VARIANCE` (ADR-03.b §b.4; decisione 16): senza piano `σ` non esiste.

**Opzioni.**
- A. Oggetto: pixel con `(x − b̂)/σ ≥ k_obj`, `b̂` = valore della funzione di fondo di E5 sulla pila (offerta di M3.e, senza incertezza, nessuna misura di C-04) e `σ` dal piano di varianza per pixel, poi apertura e area minima dichiarate (componenti connesse in ordine di scansione, esatte); sfondo: composizione dichiarata `1 − dilate(oggetto ∪ stelle)`; varianza assente → stop `mask.source_variance_absent`, nessuna stima sostitutiva. Nessuno stimatore nuovo; il limite (stimatore validato da M3.e su light `independent`, usato qui solo come livello di classificazione) è dichiarato in C-11 campo 3.
- B. Stima di fondo propria di M3.j (mediana su griglia): nuovo stimatore, emendamento di ADR-09.b §b.2 riga j con soglie di classe S o P e protocollo preregistrato.
- C. Oggetto e sfondo come maschere dipinte o combinate dall'utente, senza generatore automatico.
- D. `b̂` dichiarato come costante nei parametri del generatore (livello del fondo scritto nella ricetta), `σ` dal piano di varianza: nessuna dipendenza da M3.e, ma nessun fondo locale.

**Raccomandazione: A, senza C-04 sulla pila.** Usa il valore che M3.e offre per ogni immagine lineare (punto 29) e nessuna misura di C-04 fuori dal suo dominio; classificazione esatta su scene separabili (B); nessuna soglia statistica nuova; varianza obbligatoria. J7 chiama la parte della funzione di E5 che dà il valore senza ricevere covarianza e non legge l'incertezza. D resta un ripiego dichiarato solo per scene a fondo piatto, non raccomandato. C non soddisfa la riga del registro («generatori … sfondo, oggetto»).

---

## L7. Valore della maschera derivata sui pixel invalidi della sorgente

**Stato: DECISA dal coordinatore** (`docs/decisions/M3-interfacce.md` punto 79): opzione B (parametro obbligatorio `invalid_value`, nessun default); scritta in C-11 §7.

**Domanda.** Che valore ha una maschera derivata dove la sorgente è invalida?

**Fatti.**
- `edit_mask` non ammette `NaN` (`mask.edit_range`); la maschera non porta invalidità (ADR-03.b §b.7).
- Nel consumatore l'invalidità prevale comunque (C-11 campo 7); il valore conta solo per gli edit successivi, che lo propagano ai vicini (feather, morfologia).

**Opzioni.**
- A. Valore 0, dichiarato, contato nel report (`invalid_source_pixels`).
- B. Valore dichiarato nei parametri del generatore (0 o 1).
- C. Stop se la sorgente ha pixel invalidi.

**Raccomandazione: B con default assente**: il parametro è obbligatorio, nessun valore implicito. A sarebbe un default che decide al posto della ricetta; C ferma ogni pila con bordi invalidi, che sono la norma dopo il resampling.

---

## L8. Politica di riordino

**Stato: DECISA dal coordinatore** (`docs/decisions/M3-interfacce.md` punto 79): opzione A: `derived_generator` restituisce la catena rigenerata, solo con radice `mask.derive`; dipinte e importate (in C-11 §8.5 anche congelate e `background`) ammettono solo `frozen_asset` (`mask.policy_kind`); lo stato di validità è l'esito della funzione, scritto nella provenance; scritta in C-11 §8.5.

**Blocca** F-ANA-04.a di M3.r (sua L18, riordino con P-REORDER: legame relativo e controllo alla pubblicazione del candidato); da decidere prima di R0a di M3.r e di J10 di M3.j.

**Domanda.** Come si rappresenta la politica di una maschera nel consumatore e che cosa succede dopo un riordino?

**Fatti.**
- §11.11 (riga 1988): «riordino ammesso → politica di trasformazione della selezione; asset congelato → selezione conservata; la policy precede la pubblicazione del candidato; fuori: riordino senza policy dichiarata». §14.3 (riga 2293): politica, sorgente, revisione, trasformazioni applicate e stato di validità dopo un riordino; senza politica il candidato non è valido.
- P-REORDER: «Riordino con maschera dipendente da geometria o dati»; `F-ANA-04.a requires_when G-MASK` (riga 4410).
- Nessun operatore di M3 dopo lo stack cambia la geometria (righe M3.i…o di `plans/M3.md`).
- Le chiavi dei nodi sono hash del contenuto: un ciclo fra chiavi non si può costruire; i cicli nascono nei riferimenti simbolici (slot, sorgente «l'ingresso del consumatore»).
- ADR-05.a (righe 45-62): negli `inputs` di un nodo ci sono solo `node_key` o `content_digest`. Un legame relativo («l'ingresso del consumatore», uno slot nominato) non sta nel nodo: vivrebbe nella ricetta o negli slot (ADR-04), confini condivisi, e il controllo alla pubblicazione del candidato è del planner di M3.r (F-ANA-04.a con P-REORDER). ADR-05.a riga 69 chiede `dag.cycle` «alla costruzione e alla pubblicazione»; nel codice `dag.cycle` esiste solo in `recipe_graph::resolve` (`node.cpp:266`, T-M2B-05), con identificativi locali. Nello store `put_node` e `apply_recipe` rifiutano un padre assente (`dag.missing_parent`, `sqlite_dag_store.cpp:141`, `434`): con chiavi di contenuto un ciclo non si esprime. I job del prodotto costruiscono `node_spec` direttamente (`calibration_job.cpp:126`, `import_job.cpp:43`, `master.cpp:2371`): i casi di ciclo di M3.j si verificano solo se i nodi delle maschere e dei consumatori passano da `recipe_graph` (piano §2).
- Il controllo alla pubblicazione del candidato è del planner di M3.r (F-ANA-04.a con P-REORDER, rinvio nel piano §12).

**Opzioni.**
- A. `mask_ref` = chiave del nodo maschera, politica ∈ {`frozen_asset`, `derived_generator`}, trasformazione `identity`; per `derived_generator` la politica dichiara il ruolo della nuova sorgente (in P0 solo `consumer_input`); la funzione pura riceve dal chiamante la nuova sorgente (chiave del nodo che, nel grafo del candidato, è l'ingresso del consumatore) e dà l'esito: `frozen_asset` conserva chiave e raster, `derived_generator` dà la specifica del nodo rigenerato con la nuova sorgente e la provenance che dichiara vecchia e nuova sorgente; politica assente → `mask.policy_missing`; trasformazione diversa → `mask.transform_unsupported`; i nodi delle maschere e dei consumatori sono voci di `recipe_graph` e i cicli li rifiuta `recipe_graph::resolve` (`dag.cycle`). Nessuna modifica a slot o percorso di pubblicazione; `recipe_graph` si usa senza modificarlo (salvo J2r, L13 B).
- A2. Come A, più il legame relativo salvato nella ricetta o negli slot e risolto a ogni costruzione, con il controllo alla pubblicazione del candidato: tocca ricetta, slot e pubblicazione (confini condivisi, `codegraph impact` su `recipe_graph` e sul percorso di pubblicazione) e anticipa il planner di M3.r.
- B. Come A, con traslazioni intere (crop) e ribaltamenti esatti ammessi come trasformazioni.
- C. Politica globale del progetto invece che per riferimento.

**Raccomandazione: A (funzione pura più `dag.cycle` di `recipe_graph::resolve`; il legame relativo e il controllo alla pubblicazione del candidato sono di M3.r, rinvio con F-ANA-04.a nel piano §12). Superata dal punto 79 (stato in testa a L8).** Copre la riga di §11.11 per la parte di M3.j senza toccare confini condivisi; A2 è il lavoro di M3.r; B aggiunge una trasformazione che nessun operatore del registro richiede (si aggiunge quando un operatore che cambia la geometria la porterà nel proprio contratto; il crop della mitigazione del piano master riga 2847 è una divergenza dichiarata nel piano §12); C nasconde la politica al singolo candidato, contro §14.3.

---

## L9. Asset congelato

**Stato: DECISA dal coordinatore** (`docs/decisions/M3-interfacce.md` punto 79): opzione A con R2; scritta in C-11 §8.3.

**Domanda.** Un asset congelato il cui artefatto manca si può ricostruire?

**Fatti.**
- §7.12 invariante 14: «Un asset utente non viene eliminato dalla garbage collection della cache». C-11 campo 10: «Asset mancante: nodo invalido».
- Recovery (ADR-04.a righe 85-94): file senza riga eliminati; riga con file mancante → `present = 0`, «nodo da ricostruire». Nessuna garbage collection della cache esiste oggi (ADR-06, «Fuori»); la garbage collection con lease degli asset è un limite dichiarato del prodotto, senza slice assegnata (deciso dal coordinatore, punto 55 a).
- Il raster derivato è bit-esatto: ricalcolato dallo stesso nodo sorgente dà lo stesso digest (G-MASK, T-M3J-PERS-01).

**Opzioni.**
- A. `mask.freeze` registra chiave e digest del raster sorgente; con l'artefatto congelato mancante il job si riesegue sul suo slot (la recovery marca, non riesegue): artefatto della sorgente presente con digest uguale → pubblicato; digest diverso → `mask.asset_digest`; artefatto della sorgente assente → ricalcolo col meccanismo di L1-R (con R2, la stessa ripetizione degli eventi) e pubblicazione solo se il digest coincide; ricalcolo impossibile → `mask.asset_missing` con la causa nel dettaglio. Mai un'altra sorgente.
- B. Nessuna ricostruzione: artefatto mancante → `mask.asset_missing` sempre.
- C. Copia dell'asset fuori da `artifacts/` (directory propria, fuori dalla recovery).

**Raccomandazione: A** (con il meccanismo di L1-R). Il ricalcolo verificato per digest dà lo stesso raster, quindi non è una sostituzione; B rende irrecuperabile un asset per la perdita di un file di cache; C crea un'area del progetto che nessun contratto protegge.

Conseguenze nel piano: il criterio di T-M3J-ASSET-01 (test del gate) è legato a questa decisione e a L1-R. Con A: artefatto mancante e sorgente presente o ricalcolabile con digest uguale → pubblicato bit-identico; digest diverso → `mask.asset_digest`; sorgente non ricalcolabile → `mask.asset_missing` con la causa nel dettaglio. Con B: artefatto congelato mancante → sempre `mask.asset_missing`. Con L10 B il caso «asset mancante» resta solo quello del congelato. `mask.freeze` richiede un nodo sorgente derivato eseguibile (`mask.derive`): sta in J9b, dopo J9a.

---

## L10. Import da file

**Stato: DECISA dal coordinatore** (`docs/decisions/M3-interfacce.md` punto 79): opzione A (solo `BITPIX = −32`, mono, senza HDU `INVALID`, `VARIANCE`, `COVERAGE`; con `BUNIT` assente l'unità si dichiara nella richiesta, nessuna scala implicita); scritta in C-11 §8.4.

**Domanda.** La maschera importata da un file (`kind = imported`) entra in M3.j?

**Fatti.**
- §7.14 (riga 870) e ADR-03.b §b.7 la prevedono; la riga di `plans/M3.md` e F-POST-08.a.1 («Generatori ed edit serializzati») non la nominano; F-POST-08.a.2 è solo interfaccia.
- Un input originale ha già identità, sola lettura, ricollegamento (F-IO-08) e `input.missing` (ADR-05.a).
- Il caso «asset mancante» di C-11 campo 9 ha la sua forma più naturale proprio nell'import (originale assente).

**Opzioni.**
- A. `mask.import` minimo in J8b: FITS mono f32 come input originale, controllo di intervallo, nessuna scala implicita; un valore fuori `[0, 1]` è stop.
- B. Rinvio a M4.e, dichiarato nei rinvii del piano.
- C. Nessuna slice: `imported` resta un tipo senza produttore.

**Raccomandazione: A.** Costa poco (riusa input e lettore esistenti), chiude il tipo previsto da §7.14 e dà il caso di asset mancante. B lo lega a una slice di interfaccia; C fa sparire una funzione in silenzio.

---

## L11. Interfaccia di consumo e varianza della fusione

**Stato: DECISA dal coordinatore** (`docs/decisions/M3-interfacce.md` punto 79): opzione D (primitive più `mask.apply` con varianza per righe; «z per pixel di x», linearità e portata d'uscita dichiarate nella voce del registro e verificate dalla suite, punto 72 a; pile `median` e `winsorized` senza righe → `var.marginal_input`); scritta in C-11 §11.

**Blocca** C-09 campo 7 di M3.k (K0), DN8 di M3.l, SH4 e SH5a/SH5b di M3.m, R4 ed E7 di M3.o; da decidere prima di J0 di M3.j e, per le altre slice, prima di K0 (M3.k), DN0 (M3.l), SH0 (M3.m) e O0a (M3.o).

**Domanda.** Che cosa offre M3.j ai consumatori (i, l, m, n, o): solo primitive, un operatore di fusione, o entrambi? Che varianza ha la fusione?

**Fatti.**
- C-11 campo 1: la maschera pesa un effetto fotografico. Gli usi dei consumatori differiscono: selezione dei campioni fuori dalle maschere (C-08, ADR-09.b §b.2 riga i), contrasto locale con maschera di protezione (riga m), maschere nella deconvoluzione (§11.11, riga «Deconvoluzione selezionata»).
- **Applicazione con maschera degli operatori di M3.k** (C-09 campo 7: «applicazione con maschera, protezione stelle, maschera di luminanza»): la bozza di M3.k la esclude e la rinvia a M3.j (`plans/M3k.md` §1, «Fuori», e §14, rinvii). Senza un operatore in M3.j, stretch e curve con maschera non stanno in nessuna slice.
- ADR-17.b §b.1 (righe 115-135): righe esatte con pesi fissati, `fixed_weight_approximation` con pesi dipendenti dai dati, regola della catena per le righe di una catena. §b.7: per un passo per pixel, riga di `z_p` = `f'(y_p)` volte la riga di `y_p`. M3.k offre le righe della propria uscita (OK2, `plans/M3k.md` §3, OK2).
- Fusione `y = x + m (z − x)` con `m` fissata: è lineare in `(x, z)`, quindi la sua riga è esatta, `ρ_y = (1 − m)·ρ_x + m·ρ_z`, e `Var(y_p) = Σ_s ρ_{y_p,s}² v_s` contiene già la covarianza fra `x` e `z` attraverso le sorgenti comuni. Per `z = f(x)` per pixel e per canale: `Var(y) = ((1 − m) + m f'(x))² Var(x)`. Un limite superiore (Cauchy–Schwarz) non serve quando le righe ci sono. Per ingressi che discendono da una pila la covarianza `Cov(x_p, z_p)` e quelle fra pixel vengono dal fornitore H7c di M3.h (offerta O6), che contiene il termine dei master comuni; G7 da solo vale per le catene senza pila (deciso dal coordinatore, punto 65 b).
- ADR-17.b §b.1 definisce le sorgenti (campioni dei light e dei master della calibrazione, immagini importate `independent`) e chiede `variance.fixed_weight_approximation` quando i pesi dipendono dai dati. Una maschera la cui lineage condivide almeno una sorgente con quella di `x` o di `z` dipende dagli stessi dati: derivata da `x`, da `z` (per esempio luminanza dell'uscita stirata) o da un ramo fratello della stessa pila. Allora `m` non è costante: riga a pesi congelati e codice (ADR-03.b §b.13). Una maschera dipinta o derivata da un'immagine indipendente non condivide sorgenti: riga esatta, nessun codice.
- Con `z` funzione per pixel di `x` (curve per canale e mescolamenti di §b.7): `y_p = (1 − m)·x_p + m·f(x_p)`, Jacobiano `J_y = (1 − m)·I + m·J_p`, `Cov(y_p) = J_y Σ_p J_yᵀ` col solo blocco del pixel; la riga di `y_p` è `J_y` volte la riga di `x_p`: la riga di `z_p` è `J_p` volte quella di `x_p` (§b.7), quindi `ρ_y = (1 − m)·ρ_x + m·J_p·ρ_x = J_y·ρ_x` e `Σ_s ρ_y ρ_yᵀ v_s = J_y (Σ_s ρ_x ρ_xᵀ v_s) J_yᵀ = J_y Σ_p J_yᵀ`. Serve il riferimento solo con `z` spaziale o di un altro ramo, dove entrano le covarianze fra pixel o fra rami.
- ADR-17.b §b.8: un operatore che richiede il riferimento e non lo ha si ferma con `unsupported`, `var.marginal_input`.
- ADR-03.b §b.13: i codici di limitazione sono quelli dei contratti; `variance.absent` esiste come condizione.
- Richieste delle altre slice, accolte in ogni opzione con primitive (riconciliazione delle interfacce, in fondo): M3.l (DN8) e M3.m (SH4, SH5a, SH5b) usano la fusione per campione di J11 e portano `m` nella varianza e nelle righe coi propri coefficienti `β(p)`, quindi la primitiva applica `m` ai soli campioni, una volta, in f64 senza arrotondare al `sample_type`, e non tocca varianza né righe; M3.o (R4) chiede che `mask.apply` con un ingresso senza varianza dia un'uscita senza varianza dichiarata (`variance.absent`), come M3.k per i propri operatori; M3.i (R3) riusa un predicato delle sorgenti condivise se M3.j lo espone. Il punto 16 (portata assente con piano presente) vale per `mask.apply`, che propaga la varianza: senza portata d'ingresso non scrive una portata d'uscita, quindi si ferma.

**Opzioni.**
- A. Primitive (`check_edit_mask`, fusione per campione, selezione `m ≥ t`) più un operatore `mask.apply` con varianza al limite di Cauchy–Schwarz e un codice di limitazione nuovo (`variance.upper_bound`, emendamento di §b.13).
- B. Primitive più `mask.apply` senza varianza d'uscita (`variance.absent`): le misure a valle si fermano.
- C. Solo primitive; ogni consumatore calcola la varianza con le proprie righe e porta la maschera nel proprio contratto. Lascia C-09 campo 7 senza slice.
- D. Primitive più `mask.apply` con **varianza per righe secondo ADR-17.b §b.1 e §b.7**: riga dell'uscita `(1 − m)·ρ_x + m·ρ_z`, varianza e blocco fra canali dalle righe di `x` e `z`, righe dell'uscita esposte (regola di §b.1 per gli operatori ammessi su ingressi correlati), `variance.fixed_weight_approximation` quando la lineage della maschera condivide almeno una sorgente di §b.1 con quella di `x` o di `z` (predicato esportato da J11 per i consumatori delle primitive), `z` per pixel di `x` senza riferimento, `z` spaziale o di un altro ramo su ingresso `marginal` senza riferimento → `var.marginal_input`; riga di `mask.apply` in ADR-17.b §b.8 (J0t, nell'ordine dei punti 36 e 45). Nessun codice nuovo.

**Raccomandazione: D. Superata dal punto 79 (stato in testa a L11).** Varianza esatta con `m` fissata, approssimazione dichiarata altrimenti; nessun codice nuovo; copre C-09 campo 7 e gli usi «protezione» dei consumatori. A dà un dato meno informativo e un codice in più; B ferma le misure a valle; C lascia scoperta l'applicazione con maschera di M3.k. Dipendenze di codice: tipo «riga» (M3.d, decisione 3), composizione (M3.g, G7), righe di M3.k (OK2); J11 si fonde dopo il Gate M3.k.

---

## L12. Maschera stellare

**Stato: DECISA dal coordinatore** (`docs/decisions/M3-interfacce.md` punti 23, 27, 29). La maschera stellare di un'immagine impilata usa la lista `astro.stars.v1` della pila prodotta da M3.h (job `stack.stars`, unità H7d/H9s, offerta O5 di `plans/M3h.md` §3, O5), non la lista di un singolo light; la lista del light di riferimento resta ammessa solo per maschere di quel light. La raccomandazione A1 sotto è **superata**: niente verifica tramite `astro.registration.v1` né fattore `k` per la differenza di FWHM fra frame e pila. Regola che resta da scrivere in C-11 (J0): la lista deve essere quella dell'immagine sorgente della maschera (chiave e digest dell'immagine nella lista; per la pila, il nodo `stack.stars` ha come ingresso il nodo della pila), altrimenti `mask.source_lineage`; geometria diversa → `mask.source_geometry`; raggio `k · FWHM` con `k` dichiarato, fattore per le sature, raggio fisso per `fit_failed`; zero stelle → stop a monte propagato (regola di M3.e riusata da H7d, da confermare nella bozza di M3.h). Dipendenza di codice: H7d/H9s di M3.h, quindi J6a si fonde dopo il Gate M3.h e J9a dopo il Gate M3.k. Sotto, fatti e opzioni con l'opzione decisa (A2).

**Domanda.** Su quale immagine gira la detection per P-STAR-MASK, con quale regola del raggio, e che cosa succede se il dominio di M3.e non copre l'immagine?

**Fatti.**
- `F-POST-08.a.1 requires_when F-REG-01` con P-STAR-MASK (riga 4409); C-11 campo 2: «La maschera stelle richiede detection, non background».
- Decisione 7 del coordinatore: il dominio di C-04 sono i light calibrati `independent`; M3.p risolve sul light calibrato di riferimento. Decisione 6: ogni frame ricampionato sta sulla griglia del frame di riferimento, e la pila con loro. La pila è `marginal`: una detection di C-04 sulla pila è fuori dal dominio di M3.e; le misure di C-04 sulla pila le fa M3.h (punto 23).
- La divergenza 2 di `plans/M3e.md` (§7.1, divergenza 2) è risolta dal punto 23: la lista della pila la produce M3.h (H7d, job `stack.stars` H9s, offerta O5 di `plans/M3h.md` §3, O5). La lista `astro.stars.v1` porta geometria del frame (larghezza, altezza, `roi`), digest dell'immagine e chiave del nodo, per stella FWHM e `fit_failed` (`plans/M3e.md`, artefatti di E9); zero stelle → stop `stars.none_detected` senza artefatto (L9 A di `M3e-lacune.md`, L9 A).
- L'artefatto `astro.registration.v1` di M3.f porta le chiavi delle due liste e delle immagini sorgente (`plans/M3f.md` §3, riga «Artefatto della trasformazione»): negli antenati della pila si legge quale lista è quella del riferimento.
- La FWHM di una stella nella pila differisce da quella del frame singolo (seeing medio, errori di registrazione, kernel del resampling).
- La pila può essere `rgb` (bozza M3.h, O1).

**Opzioni.**
- A. Detection di M3.e sull'antenato lineare della catena, cioè sulla pila: fuori dal dominio di C-04 per la decisione 7. Scartata.
- A1. Il generatore legge la lista `astro.stars.v1` del **light calibrato di riferimento** della registrazione della pila: stessa griglia per la decisione 6; geometria della lista diversa da quella della pila → `mask.source_geometry`; lista non del riferimento (chiave diversa da quella nell'artefatto `astro.registration.v1` negli antenati della pila) → `mask.source_lineage`; raggio per stella `k · FWHM` con `k` dichiarato, che comprende la differenza di FWHM fra frame singolo e pila (dichiarata in C-11 campo 3); fattore dichiarato per le sature; raggio fisso dichiarato per le stelle con `fit_failed`; zero stelle → lo stop `stars.none_detected` di M3.e si propaga (nessuna maschera vuota). Stelle presenti nella pila ma non nel frame di riferimento (per esempio più deboli) non entrano: limite dichiarato.
- A2 (decisa, punto 29). Lista `astro.stars.v1` dell'immagine sorgente della maschera: per la pila l'artefatto del job `stack.stars` di M3.h (il cui ingresso è il nodo della pila), per un light quella del nodo di detection di M3.e su quel light; lineage verificata con chiave e digest dell'immagine nella lista (`mask.source_lineage`); geometria diversa → `mask.source_geometry`; raggio `k · FWHM` con `k` dichiarato, fattore dichiarato per le sature, raggio fisso dichiarato per `fit_failed`; zero stelle → stop a monte propagato.
- B. Detection eseguita dentro il generatore, sull'immagine corrente (anche non lineare).
- C. Raggio unico per tutte le stelle.

**Decisione: A2 (punto 29); A1 è superata.** Usa le stelle misurate sull'immagine che la maschera copre, senza la differenza di FWHM fra frame singolo e pila e senza `astro.registration.v1`; la verifica della lineage impedisce in modo tipizzato l'uso della lista di un'altra immagine. B fa una detection su dati non lineari fuori dal contratto di C-04; C ignora le dimensioni misurate. Dipendenze di codice: lettore di `astro.stars.v1` (E9) sopra il formato `json` (E4j) di M3.e; job `stack.stars` (H7d, H9s) di M3.h.

---

## L13. Limiti degli eventi e costo

**Stato: DECISA dal coordinatore** (`docs/decisions/M3-interfacce.md` punto 79): opzione A (`N` derivato dal costo; raggi di feather e morfologia nei limiti); valori in C-11 §6.1 e §6.3.

**Domanda.** Quali limiti hanno eventi, punti, raggi e parametri, e da dove si derivano?

**Fatti.**
- ADR-03.a: `max_pixels` e i limiti di lettura (NFR-SEC-01); `max_axis_length = 2^16` (`fits.hpp:34`), `max_pixels = 2^28` (`input_format.hpp:21`); ADR-06: ogni prenotazione entro il budget, minimo fattibile e stop prima di ogni prenotazione.
- Con L1 D o A gli eventi stanno nei parametri dei nodi (testo JCS in SQLite); nessun contratto fissa oggi una dimensione massima dei parametri.
- I nodi delle maschere passano da `recipe_graph::resolve` (piano §2), che visita in ricorsione (`node.cpp:258-283`): la profondità è il cammino più lungo della ricetta, cioè la catena più i riferimenti di combine e gli antenati della sorgente, non la revisione. Nessun limite di profondità esiste oggi nella risoluzione; una ricetta troppo profonda esaurisce lo stack, che è un crash e non uno stop tipizzato.
- Lo stack disponibile non è una proprietà del progetto: il thread che chiama `apply_recipe` è del chiamante; i worker sono `std::thread` con lo stack di default (`scheduler.cpp:188-193`), che dipende da `RLIMIT_STACK` (8192 KiB su questa macchina, `ulimit -s`); i byte per frame di `visit` dipendono da compilatore, ottimizzazione e sanitizzatori.
- La revisione nei parametri e il controllo «revisione del padre + 1 ≤ N» (L2) limitano la catena con un controllo locale, ma non il cammino attraverso combine e sorgenti.
- L'aritmetica del rasterizzatore (L4) è senza overflow solo entro limiti di coordinata e di raggio dichiarati.

**Opzioni.**
- A. Limiti fissati in C-11 con la derivazione: numero di eventi per maschera (profondità della catena con L1 D), punti per evento, coordinate entro `[−2^17, 2^17]` pixel a passo 1/256 (`|c| ≤ 2^25` unità, due volte il lato massimo per i tratti che escono dall'immagine), raggio ≤ 2^16 pixel, byte dei parametri per evento; ogni limite con caso al confine e confine + 1 (T-M3J-EVT-01, T-M3J-RAST-01); la dimostrazione dell'assenza di overflow di L4 usa questi valori; costo del rasterizzatore e del feather nel piano ADR-06 di J0e.
- B. Nessun limite esplicito, solo il budget di memoria.

**Raccomandazione: A.** Un log non limitato è un ingresso non fidato senza confine (stessa regola dei lettori); B lascia il tempo e i parametri senza tetto.

### L13-P. Profondità della ricorsione di `recipe_graph::resolve` — da decidere prima dell'unità del contratto (J0)

**Stato: DECISA dal coordinatore** (`docs/decisions/M3-interfacce.md` punto 79): P-B più P-D in J2r (visita iterativa; terza forma di `recipe_input` che cita per chiave un nodo dello store, controllata da `apply_recipe`); emendamento di ADR-05.a in J0e; C-11 §2.2, test T-M3J-RES-01.

- P-A. Limite derivato dallo stack: un campo «profondità» nei parametri di ogni voce maschera (1 + massimo delle profondità degli ingressi maschera, controllo locale) con `N_d · F + D_s ≤ S`, dove `F` sono i byte per frame di `visit` misurati per ogni preset (sanitizzatori compresi), `D_s` la profondità degli antenati non maschera e `S` lo stack minimo dei thread che risolvono, con margine. `F` è una misura, `S` dipende dall'ambiente e `D_s` non ha oggi un limite in nessun contratto: il limite non si deriva senza fissare anche questi due.
- P-B. Visita iterativa: `resolver::visit` con una pila esplicita sullo heap (unità J2r), stessa firma, stesso ordine di `order`, stessi codici e contesti (`dag.cycle`, `dag.missing_parent`). Modifica dichiarata del confine condiviso `node.cpp`, con i test di `test_dag.cpp` (T-M2B-05) e degli altri utenti di `recipe_graph` rilanciati (`codegraph impact recipe_graph` dà solo la dichiarazione: gli usi si leggono con `grep -rn recipe_graph src tests`). Nessun crash per profondità in nessuna ricetta; `N` di L13 si deriva solo dal costo (ricostruzione ≤ `N` eventi, parametri ≤ `N · B`).
- P-C. Nessun cambiamento e `N` piccolo senza derivazione: scartata, perché il limite non sarebbe derivato e il crash resterebbe per le ricette profonde non maschera.

**Raccomandazione: P-B.** Toglie dalla base un crash latente (la ricorsione vale per ogni ricetta, non solo per le maschere) con una modifica locale che non cambia firma né uscita, e rende il limite delle maschere indipendente da stack, compilatore e ambiente. È una modifica di un confine della base: la decide il coordinatore (CLAUDE.md, «Prima di toccare il codice», punto 1). P-A regge solo con `S` e `D_s` fissati da un contratto e `F` misurato per preset.

---

## L14. Anticipo del codice che non dipende da M3.k

**Stato: DECISA dal coordinatore** (`docs/decisions/M3-interfacce.md` punti 10 e 18, letti per unità secondo il punto 47 a). Nessuna unità di codice si fonde prima del ff del gate della slice da cui dipende il suo codice, anche se ne usa una sola unità già fusa; documenti, protocolli, fixture, test rossi e codice preparato nel proprio worktree possono partire prima.

**Applicazione al piano** (§2, tabella per unità): J2, J2r (solo con L13 P-B), J3, J4, J5a, J5b, J8a, J8b, J10 usano solo codice di M2 e M3.a (Gate M3.a DONE) e si fondono appena chiusi; J7 dopo il Gate M3.e (funzione del fondo); J6a dopo il Gate M3.h (lista della pila di `stack.stars`, punto 29); J6b, J9a, J9b, J11, J12 dopo il Gate M3.k (luminanza, righe, catena dei gate c…k). Il Gate M3.j resta dopo il Gate M3.k.

---

## L15. Righe dei generatori nella tabella delle operazioni

**Stato: DECISA dal coordinatore** (`docs/decisions/M3-interfacce.md` punto 79): opzione A con fase `prestacked`; C-11 §2.4; righe scritte in J0t.

**Domanda.** Quali fasi e linearità ammette ogni generatore (ADR-03.b §b.14)?

**Fatti.**
- C-11 campo 2: la luminanza non richiede lo stretch; le stelle richiedono detection (lineare: sulla pila la lista di `stack.stars` di M3.h, su un light quella del suo nodo di detection di M3.e; L12, punto 29); l'oggetto può richiedere un fondo (L6, lineare).
- `operation_kind` ha oggi nove valori (`operations.hpp:14-24`); le righe nuove si aggiungono come per la calibrazione `.b`, senza cambiare le sei righe di R1.
- `process_phase` vale oggi {`raw`, `calibrated`, `prestacked`} (`image.hpp:21`). La fase dell'uscita della pila la decide L9 di `M3h-lacune.md` (raccomandazione A: `prestacked`, nessun valore nuovo); gli operatori di M3.k conservano la fase. «Ogni fase dopo lo stack» non si può esprimere come tale.
- Anche M3.k (K0, K5) e M3.h (riga `stack`) aggiungono righe: ordine degli emendamenti e fusione nel piano §2, «Confini condivisi».

**Opzioni.**
- A. `mask_luminance`: fase `prestacked` (o il valore che sceglierà L9 di M3.h), `linear` e `nonlinear` (`unknown` → stop); `mask_stars`: fasi `prestacked` (lista della pila) e `calibrated` (lista di quel light, punto 29), antenato `linear` richiesto (`linear_ancestor_required`); `mask_object`: fase `prestacked`, antenato `linear` richiesto; `mask_apply`: fase `prestacked`, `linear` e `nonlinear`. Nessuna riga per `mask_paint` e `mask_import`: non leggono immagini (il controllo della geometria è `check_edit_mask`).
- B. Nessuna riga: i generatori controllano da sé fase e linearità.

**Raccomandazione: A (fasi nominate con la dipendenza da L9 di M3.h, nessuna riga per paint e import, riga di `mask_apply`).** Usa il confine esistente (`require_operation_allowed`) invece di un controllo per operatore (BASE, «Base comune»). Emendamento di §b.14 in J0t, dopo il ff di H0 di M3.h e di K0 di M3.k (punti 36 e 45); righe di codice in J9a e J11; test della tabella (T-M3A-TYP-18 per le righe esistenti, T-M3J-GEN-* e T-M3J-APPLY-01 per le nuove).

---

## Review del piano

- Giro 1: FAIL, 15 MED e 11 LOW (nessun HIGH). Artefatto `.omc/artifacts/ask/review-M3j-plan-round1-claude-20261111-1600.md`.
- Giro 2: FAIL, 4 MED e 9 LOW (nessun HIGH): cicli e `recipe_graph`, profondità della risoluzione e revisione, ricostruzione della catena, condizione di `variance.fixed_weight_approximation`. Artefatto `.omc/artifacts/ask/review-M3j-plan-round2-claude-20261111.md`.
- Arbitraggio del coordinatore: MED del giro 2 accolti e corretti, nessun terzo giro; i contratti si rivedono nella loro unità.

---

## Riconciliazione delle interfacce

Fonti: `docs/decisions/M3-interfacce.md` (punti 1-65) e le sezioni delle interfacce dei piani delle altre slice (worktree `m3<y>-plan`, sola lettura; M3.r e M3.s citate per sezione e unità). Si toccano solo le interfacce; nessuna scelta delle lacune è riaperta. Le citazioni degli altri piani per numero di riga sono sostituite da sezione e unità (piano e lacune).

**Punti applicati**

- Punto 3: il tipo «riga» si cita con l'unità D6 di M3.d accanto a G7 di M3.g (piano §2, tabella; §3, «Attese»; J11).
- Punto 1 e 17: `variance_scope` si cita con l'unità C4v di M3.c (piano §2, tabella; J11).
- Punto 10: tolto il tetto fisso di quattro unità attive; vale la regola del carico (piano §5, «Parallelismo»).
- Punto 16: `mask.apply` con piano presente e portata assente si ferma prima di ogni calcolo (propaga la varianza, quindi deve scrivere una portata); il generatore di oggetto usa `σ` per pixel in ogni portata, assente compresa, perché non propaga varianza (piano §3, «Offerte»; §6, riga «Varianza di `mask.apply`»; J7; J11; T-M3J-APPLY-01; L11, fatti).
- Punto 23 e 29: già applicati (J6a, J9a, L12); aggiunto il caso della pila `median` o `winsorized`, su cui `stack.stars` si ferma con `var.marginal_input` (O5 di M3.h) e la maschera stellare non si genera (piano §3, riga «M3.h (O5…)»; J6a).
- Punto 27 e 29: J7 usa il solo valore del fondo di E5 su ogni immagine lineare, già applicato; la divergenza 6 è chiusa in `plans/M3e.md` §7.1 (E5, piano §3).
- Punto 28: oracle delle righe e del blocco del pixel scritti nel test, senza librerie esterne (piano J1b).
- Punto 32: i due comandi `trace.py check` scritti per esteso anche nell'unità di chiusura J12 (già nel §9, punto 6).
- Punto 34: test rossi nel ramo della loro unità, fusi solo col codice che li rende verdi (piano §2; §5, fase 0, fase 4 e «Parallelo davvero»).
- Punto 35: nessuna unità cambia. Uscite prodotte: `mask.apply` porta i codici memorizzati a monte con `merge_measure`, compreso quello di protezione dell'antenato lineare di M3.l (DN0, DN8), senza regole proprie; i raster delle maschere non hanno `measure`. Uscite consumate: la lista stelle viene da `stack.stars` della pila o dal nodo di detection di un light, mai da un'immagine denoised o sharpened; il generatore di oggetto è una classificazione, non una misura di C-04, quindi il codice non lo riguarda (piano §3, «Offerte»; J7; J11).
- Punti 36 e 45: ordine dei gate lungo la catena del registro (M3.h, M3.k, M3.j, M3.i, M3.l, M3.m) su `operations.hpp`, `operations.cpp`, ADR-03.b §b.14 e ADR-17.b §b.8. La riga di `mask.apply` in ADR-17.b §b.8 passa da J0e a J0t, che parte dopo il ff di H0 di M3.h e di K0 di M3.k (prima solo di K0); le righe di codice di J9a e J11 entrano dopo H3 e K5, e I3 di M3.i, DN4 di M3.l, SH3 di M3.m partono dal loro testo; `operations.hpp` aggiunto ai file di J9a e J11 (piano §2, tabella e «Confini condivisi»; §4; §5, ordine, fasi, modelli; J0e; J0t; J9a; J11; §7, mappa, riga ADR-17.b; §8, L11 e L15; qui L11 e L15).
- Punto 42: in L5 l'opzione B non ha più bisogno di un bound in ulp di `exp` (CORE-MATH da K2a di M3.k), ma legherebbe J5b al Gate M3.k; la raccomandazione A resta (qui, L5).
- Punto 47 a: i punti 10 e 18 si leggono per unità; conferma la tabella del piano §2 (J2…J5b, J8a, J8b, J10 dopo M3.a; J7 dopo M3.e; J6a dopo M3.h; il resto dopo M3.k) e la regola sui punti di estensione ad aggiunta in blocco (`job_types.cpp`, dichiarazioni in `image.hpp`, `CMakeLists.txt`, matrice, `tools/check.sh`, sezioni «Estensione M3.j» di ADR-04 e ADR-06), mentre le tabelle ordinate seguono i punti 36 e 45 (piano §2, «Confini condivisi», primo punto; L14).
- Punto 48 a: il codice di protezione dell'antenato lineare nasce in un'unità piccola di M3.l fusa presto; per M3.j non cambia nulla, perché `mask.apply` lo propaga con `merge_measure` senza nominarlo.
- Punto 51 b: `stack.stars` accetta anche la pila `rgb`; la maschera stellare resta un piano solo (ADR-03.b §b.7), nessuna modifica.
- Punto 55 a: garbage collection con lease degli asset = limite dichiarato del prodotto, senza slice assegnata (piano §3, divergenza 8; §12, rinvii; qui L9). Punto 55 b: L3 = A (piano §3, divergenza 1; §8, L3; qui L3).
- Punto 63 b: il campo del piano di memoria nella voce del registro lo aggiunge alla base un'unità anticipata di M3.k (KM); J9a lo riempie per `mask.derive` (piano §2, tabella e «Confini condivisi»; J9a).
- Punto 65 a: catena `operations.*` d → g → h → k → j → i → l → m (piano §2, «Confini condivisi»). Punto 65 b: J11 ottiene la covarianza da H7c di M3.h (O6) per gli ingressi che discendono da una pila, caso a master comuni in J1b e T-M3J-APPLY-01 (piano §2 e §3; J1b; J11; qui L11).
- Punti 4, 8, 9, 14, 46, 49, 50, 52, 53: verificati, nessuna modifica (coordinate in base 0 in J0; lista `astro.stars.v1` letta col confine `json` di E4j; scheletro della mappa e voce in `tools/check.sh` in J0; l'artefatto WCS non riguarda M3.j).

**Richieste delle altre slice accolte**

- M3.l (DN8) e M3.m (§3, E7; SH4): primitiva di fusione per campione con contratto esplicito: funzione pura scalare in f64, selezione per copia con `m = 0` e `m = 1`, nessun arrotondamento al `sample_type`, invalidità bit a bit, nessuna varianza né riga; la maschera entra nei campioni una sola volta, per mano di J11, e il consumatore la porta nella varianza e nelle righe coi propri coefficienti (piano §3, «Offerte», riga «Primitive di consumo»; J11; T-M3J-APPLY-01).
- M3.o (§3, R4): `mask.apply` con `x` o `z` senza piano `VARIANCE` dà un'uscita senza piano (`variance.absent` derivato), mai un piano parziale (piano §3, «Offerte»; §6; J11; T-M3J-APPLY-01).
- M3.i (§3, R3) e M3.m (§3, E7): predicato delle sorgenti condivise esportato da J11 come funzione pura, una sola implementazione per `variance.fixed_weight_approximation` e per la «selezione dipendente dai dati» (piano §3, «Offerte» e divergenza 7; J11; T-M3J-APPLY-01).
- M3.k (§3, D1): `lin` letta dall'immagine, `unknown` → stop della riga di L15 (piano §3, riga OK5; J6b).
- M3.s (§3, R1; L8 della sua bozza): l'offerta del raster non presuppone più un'estensione nello stesso file; la forma della maschera esportata la sceglie M3.s (piano §1, «Fuori»; §3, riga «s»; §12, rinvii).
- M3.r (§12, «Rinvii in ingresso»; L18 A della sua bozza): funzione pura di riordino chiamata alla costruzione del candidato e dal verificatore prima della pubblicazione; già coperta dall'offerta «r», nessuna modifica.

**Richieste non accolte o da decidere**

- Chiuse dal coordinatore: formato della maschera (punto 55 b, L3 A; M3.l e M3.n si sono allineate; divergenza 1 del piano §3) e garbage collection con lease degli asset (punto 55 a, limite dichiarato, nessun rinvio a M3.r; divergenza 8 del piano §3).
- M3.l e M3.m scrivono «raccomandazione C di L11» (varianza della fusione calcolata dal consumatore); M3.i scrive che L11 D è decisa dal coordinatore. C è contenuta in D (le primitive restano), quindi nessuna modifica; L11 è decisa = D dal punto 79 e non blocca più J0.
- Verso M3.h (H7d, H9s): zero stelle sulla pila dà lo stop `stars.none_detected` di M3.e senza artefatto (O5 e H7d di `plans/M3h.md`); nessuna riserva.
