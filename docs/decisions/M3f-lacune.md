# Lacune di M3.f: domande aperte per il coordinatore

Stato: tutte le lacune sono **decise dal coordinatore**, L1, L3…L10, L12, L13 al punto 75; L2, L11, L14 prima (punti 4, 5, 9, 10, 18, 34, 47 a), con le decisioni sulle interfacce fra le slice (`docs/decisions/M3-interfacce.md`, citate come «punto N»; riconciliazione in fondo al file). Fatti, opzioni e raccomandazioni restano scritti sotto; ogni lacuna porta la riga «DECISA» e le opzioni superate sono dichiarate tali. Le decisioni sono registrate nell'unità F0a; il contratto C-05 le recepisce in F0b. Tre decisioni del punto 75 cambiano la raccomandazione: L4 (forma per realizzazione con `η` dentro il bilancio), L12 (backend con `simd` obbligatorio), L13 (criterio di pubblicazione sul dato reale). Nessuna richiede l'utente: non toccano GUI, licenze irreversibili, costi o credenziali. I numeri dei conti (soglie, realizzazioni di sviluppo, iterazioni, ambiguità) si riproducono con `python3 -S tools/m3f_conti.py`.

Fonti dei fatti: `ASTRO_POSTPROCESSING_PLAN_v2.2.1.md` (§10.5, §10.6, §8.6, §8.12, registro dell'appendice D); `docs/contracts/ADR-09-algoritmi.md`, `ADR-17-varianza.md`, `ADR-05-dag-provenance.md`, `BASE-confini.md`; `docs/decisions/D-08-dataset.md`; `docs/datasets/PUB-REG-01.md`, `PUB-LFC-01.md`; `docs/licenses.md`; `tools/trace.py`, `tests/trace/M3b.tsv`; codice dell'albero `2f4d34e` letto con `codegraph explore` e `codegraph impact` dal checkout principale. Ricerca di «registraz», «triangol», «ransac», «C-05», «F-REG-02», «T-REG-02», «M3.f», «seed» in `docs/contracts/` e `docs/decisions/`: oltre ai passi citati sotto, nessun testo.

---

## L1. Formato e lettura della lista di stelle

**Domanda.** In che formato M3.e pubblica la lista di stelle, e chi aggiunge al confine di lettura la dichiarazione del formato che il job di M3.f deve usare?

**Fatti.**
- C-05 campo 2 (riga 1426): l'ingresso sono «liste di stelle in coordinate pixel». C-05 campo 11: «riuso delle liste stelle». La detection è quindi un nodo a monte con un artefatto proprio.
- BASE §2.5, emendamento L1 (`BASE-confini.md` righe 157-179): il confine legge solo formati **dichiarati**, una costante per formato, elencate da `input_formats()`; ogni ruolo di un tipo di job dichiara il proprio formato nella voce del registro (`job_type_entry::role_formats`, `job_types.hpp:63`). Oggi esistono solo FITS e RAW (`input_format.cpp:18`).
- `codegraph impact input_formats`: 24 simboli; test `test_conformance_format`, `test_hash`, `test_recovery`, `test_input_paths`; chiamanti `add_input` (`sqlite_dag_store.cpp:520`) e `import_batch` (`batch_classification.cpp:160`). T-M3BASE-20 e 21 girano per formato (BASE riga 309): un formato nuovo vuole un generatore di ingressi nella suite (`tests/fixtures/conformance_inputs.hpp`).
- I job pubblicano già artefatti JSON canonici con ruolo (`calibration_job.cpp:320-324`); nessun job legge oggi un artefatto JSON di un nodo a monte come ingresso.
- `ecmascript_number` (`json.hpp:63`) dà f64 in andata e ritorno esatti; JCS rifiuta NaN e infiniti (ADR-05).

**Opzioni.**
- A. JSON canonico `astro.stars.v1` scritto da M3.e; dichiarazione di formato `json` (prefisso dei codici, limite di dimensione, nessun piano degli header) aggiunta al confine **da M3.e**, insieme allo scrittore, al lettore, al generatore della suite e al fuzz del lettore. M3.f la usa nel proprio ruolo senza toccare il confine.
- B. Come A, ma la dichiarazione la aggiunge M3.f (primo consumatore come ingresso di job), con un emendamento di BASE §2.5 in F0a.
- C. Tabella binaria FITS (BINTABLE): nessun formato nuovo, ma il lettore FITS di oggi pianifica e decodifica solo HDU immagine (`fits_plan`); servirebbe estendere `fits_plan` e `require_planned_header`, cioè il confine di lettura FITS, con impatto su `read_verified_input` (66 simboli).

**Raccomandazione: A.** Il formato ha una sola casa, chi lo scrive, e il confine si emenda una volta sola, prima del codice di M3.e, con review. C tocca il lettore FITS condiviso da calibrazione e master per un dato che non è un'immagine. M3.f riesegue `test_conformance_format` e `test_input_paths` al gate.

**Deciso dal coordinatore (punti 8 e 14): A.** Una sola unità di base di M3.e, `E4j` (nome del punto 26), dichiara il formato `json` (costante, voce in `input_formats()`, lettore verificato, generatore per T-M3BASE-20/21, fuzz) come emendamento dichiarato di BASE §2.5; M3.f la riusa per il ruolo delle liste (F7) e per il lettore del proprio artefatto `astro.registration.v1` (F6), che M3.g riusa a sua volta. ADR-04.a (`docs/contracts/ADR-04-persistenza.md` riga 3: «SQLite autorità, JSON per manifest e report») non è violato: lista di stelle e registrazione sono artefatti dati di nodi, non autorità di persistenza; l'emendamento lo dice (punto 14). L'opzione B cade.

**Da riconciliare con M3.e, chiusi dalla riconciliazione sotto e dal punto 75** (rilievo LOW della review, verificato sulla bozza di M3.e):
- stelle sature: per M3e-lacune L7-A stanno nella lista con flag `saturated` e **senza centroide**; C-05 dichiara `x`, `y` e covarianza opzionali per le stelle con flag, e F3 le esclude;
- flag: M3.e ha satura, bordo, sovrapposta (piano M3.e, §7.1), M3.f aveva satura, bordo, fit non convergente; F3 esclude anche le sovrapposte (blend non separati, C-04 senza deblend), dichiarato e contato nel report, perché nel campo affollato di NGC 2808 un blend sposta il centroide;
- geometria del frame, filtro e binning non sono nella lista di M3.e, ma servono al preflight di F7 (L9). Raccomandazione: M3.e li aggiunge ai metadati della lista (li ha dall'immagine che misura); in alternativa F7 li legge dal nodo dell'immagine, con un secondo ruolo d'ingresso, più costoso.

**Riconciliazione delle interfacce.** Il piano M3.e riconciliato (E9 e §7.1, riga «e → M3.f, M3.p, M3.q») scrive nella lista geometria del frame (larghezza, altezza, `roi` del crop), filtro, binning, convenzione delle coordinate, digest e chiave del nodo, versione dello schema; per stella i flag `saturated` (senza centroide, M3e L7-A), `edge`, `overlapped`, `fit_failed` con motivo (stella senza parametri). I tre punti sopra sono soddisfatti dal lato di M3.e: F3 esclude le quattro categorie, F7 legge i metadati dalla lista. La raccomandazione A non cambia.

**DECISA: A, coordinatore, punto 75** (formato e confine: punti 8 e 14; le opzioni B e C sono superate). Campi della lista come nel piano M3.e riconciliato (E9, §7.1): F3 esclude e conta nel report le stelle `saturated` (senza centroide), `edge`, `overlapped` e `fit_failed`; il preflight di F7 legge geometria con `roi`, filtro e binning dai metadati della lista. Vincoli da scrivere in C-05: limite di 2^30 byte del formato `json` e lettore su `parse_json` senza altri codici `json.*` oltre `json.not_canonical` (punto 73 b, c). Unità: F3 (esclusioni), F6 (lettore dell'artefatto), F7 (preflight).

---

## L2. Convenzione delle coordinate e direzione della trasformazione

**Domanda.** In quale sistema sono `x`, `y` delle stelle, e in quale direzione la trasformazione viene pubblicata?

**Fatti.**
- §8.6 (righe 1022-1028): «La direzione della trasformazione deve essere esplicita»; `WCS_out(p) = WCS_in(T_out_to_in(p))`; «La mappatura inversa usata per errore sposta maschere, pesi e metadati nel posto sbagliato».
- Le immagini del core hanno griglia `(x, y)` con indici di colonna e riga (C-01.b C7.1); FITS e WCS usano pixel a base 1 con il centro del primo pixel in 1.0. Nessun contratto fissa il centro del pixel per i centroidi (C-04 non esiste).
- ADR-17.b §b.5 (riga 247): `R` è fissata dalla trasformazione stimata; M3.g la consuma.

**Opzioni.**
- A. Coordinate a base 0 con il centro del pixel `(i, j)` in `(i, j)`, griglia dell'immagine così come entra nella detection (dopo crop dichiarato, coordinate locali della `roi`); trasformazione pubblicata come `x_frame = T(x_ref)`, cioè `T_out_to_in` con la griglia del riferimento come uscita del resampling. La conversione a base 1 avviene solo dove si scrive un WCS (M3.g).
- B. Coordinate FITS a base 1 ovunque.
- C. Direzione `x_ref = T(x_frame)` e inversione in M3.g.

**Raccomandazione: A.** È la direzione che il resampling usa senza invertire nulla, e la convenzione degli indici del core. L'artefatto la scrive in chiaro (campi `coordinate_convention`, `direction`) e il lettore rifiuta un valore diverso. Da fissare insieme a C-04 (M3.e) e C-06 (M3.g).

**DECISA: A, coordinatore, punti 4 e 5** (già decisa prima del punto 75; le opzioni B e C sono superate). Coordinate a base 0 con il centro del pixel sugli interi in tutti gli artefatti; conversione a base 1 solo dove si legge o scrive un WCS FITS (M3.g, ADR-10). M3.f pubblica `x_frame = T(x_ref)` (`T_out_to_in`).

---

## L3. Lista annidata dei modelli P0, parità, scala, identificabilità

**Domanda.** Quali modelli contiene la lista annidata di ADR-09.b, come si trattano specchiature e scala, e che cosa succede se un modello della lista non è identificabile?

**Fatti.**
- ADR-09.b riga f (riga 39): «il modello si sceglie da una lista annidata dichiarata»; covarianza `σ² (AᵀA)⁻¹`, che è esatta per un modello lineare nei parametri.
- F-REG-05 (riga 1857, P1, M6.a): modelli multipli, distorsione, rotazione, prospettiva. C-05 campo 3: non affidabile con distorsione non modellata o rotazione estrema.
- Fatto: traslazione (2 parametri), similitudine `x' = a x − b y + t_x`, `y' = b x + a y + t_y` (4) e affine (6) sono lineari nei parametri e annidate. La rigida (rotazione senza scala) ha il vincolo `a² + b² = 1` e non è lineare. Gli invarianti dei triangoli (rapporti dei lati) sono invarianti per similitudine, non per affine generica.
- Una specchiatura (determinante negativo) è una similitudine impropria; provare entrambe le parità dopo un insuccesso sarebbe un secondo tentativo con un altro modello (NC-21).

**Opzioni.**
- A. Lista P0 {traslazione ⊂ similitudine ⊂ affine}, sottolista dichiarata nella ricetta (prefisso della catena); parità dichiarata a priori (`direct` o `mirrored`), mai provata in automatico; intervallo di scala dichiarato; affine ammessa solo come deviazione piccola dalla similitudine, entro la tolleranza degli invarianti (limite nel contratto). Un modello della sottolista non identificabile (rango o condizionamento oltre `κ_max`) ferma il ramo con `reg.ill_conditioned`; la ricetta può dichiarare a priori una sottolista più corta.
- B. Come A più la rigida, stimata con Gauss–Newton e covarianza dal Jacobiano al primo ordine.
- C. Come A, ma un modello non identificabile si esclude dal confronto e la scelta prosegue fra gli altri.

**Raccomandazione: A.** Tre modelli lineari danno covarianze e test esatti sotto il modello gaussiano (sull'insieme di inlier fissato, L4); la rigida aggiunge un caso non lineare che la similitudine contiene già (la scala stimata vicino a 1 è un risultato, non un vincolo). C sceglierebbe un modello più piccolo senza poter verificare che il più grande non fosse migliore: è un cambio di modello dopo un guasto. Prospettiva e distorsione restano a F-REG-05.

**Lista dei modelli decisa dal coordinatore (punto 5):** {traslazione ⊂ similitudine ⊂ affine}; M3.g accetta in P0 solo questi; omografia ed euclidea rinviate a F-REG-05 (P1, M6.a). La bozza di M3.g (`M3g-lacune.md` L5-A) elencava anche euclidea e omografia: il punto 5 lo chiude. Parità, intervallo di scala e modello non identificabile: raccomandazione A, decisa al punto 75 (sotto).

**Riconciliazione delle interfacce (offerta di M3.e).** Il condizionamento di «rango o condizionamento oltre `κ_max`» si misura con `κ_1(R) = ‖R‖_1 ‖R⁻¹‖_1` e col rango numerico che il modulo `EQ` di M3.e espone come sola implementazione per i consumatori (piano M3.e riconciliato, EQ, T-M3E-QR-01): F5 non ne calcola uno proprio; `κ_max` si fissa in C-05 su quella grandezza, calcolata sulla matrice pesata e normalizzata di F5.

**DECISA: A, coordinatore, punto 75** (le opzioni B, rigida non lineare, e C, esclusione del modello non identificabile, sono superate). Lista {traslazione ⊂ similitudine ⊂ affine} con sottolista dichiarata nella ricetta (prefisso della catena). Parità (`direct` o `mirrored`) e intervallo di scala sono parametri obbligatori della ricetta (assenti: stop `reg.param.<nome>`, nessun default). **Parametrizzazione della parità** (decisione del coordinatore sul rilievo della review di F0a): con `direct` il modello stimato è `x_frame = T(x_ref)`, con `T` della famiglia (traslazione `x' = x + t`; similitudine `x' = a x − b y + t_x`, `y' = b x + a y + t_y`; affine con parte lineare `L` qualsiasi). Con `mirrored` il modello stimato è `x_frame = T(F x_ref)`, con `F = diag(1, −1)` (la riflessione fissa `(x, y) → (x, −y)` sulle coordinate del riferimento, base 0) e `T` della stessa famiglia: la parte lineare complessiva è `L_tot = L F`. Il controllo vale sulla trasformazione composta: `det(L_tot) > 0` per `direct`, `det(L_tot) < 0` per `mirrored`, cioè `det(L) > 0` in entrambi i casi; traslazione e similitudine lo soddisfano per costruzione (`det(L) = 1` e `a² + b²`, con scala nell'intervallo dichiarato), quindi restano utilizzabili con `mirrored`; per l'affine un `det(L_tot)` di segno diverso dalla parità dichiarata è lo stop tipizzato (codice in C-05), mai la prova dell'altra parità (NC-21). Limite dichiarato: con `mirrored` la sola traslazione copre solo la specchiatura sull'asse y (`x_frame = F x_ref + t`); un frame specchiato sull'asse x chiede almeno la similitudine, e con la sola traslazione il job si ferma per residui (stop, non un risultato sbagliato). L'artefatto dichiara `parity = mirrored` e i parametri di `T` con `x_frame = T(F x_ref)`, `F = diag(1, −1)`, così M3.g applica `T∘F` e non reinterpreta; F3 riflette le coordinate del riferimento con `F` prima di calcolare gli invarianti quando la parità è `mirrored`, e il segno dell'orientazione dei triangoli si confronta dopo la riflessione. Test: T-M3F-TRI-01 (invarianti e segno su un campo specchiato di F2a) e T-M3F-FIT-01 (modello composto contro l'oracle razionale; affine con `det(L_tot)` di segno opposto alla parità → stop; similitudine con `mirrored` identificata). L'intervallo di scala vale per ogni modello della sottolista; nell'affine si applica ai valori singolari della parte lineare (precisazione di F0a, da confermare in C-05). `κ_max` è dichiarato in C-05 su `κ_1(R)` di `EQ`, calcolato nel modello del ciclo (L4 (i)). Un modello non identificabile (rango o `κ_1(R)` oltre `κ_max`) ferma il ramo con `reg.ill_conditioned`.

---

## L4. Criterio sui residui e covarianza dei parametri

**Domanda.** La scelta del modello e la covarianza assumono nota la scala del rumore dei centroidi o la stimano dai residui?

**Fatti.**
- ADR-09.b righe 39 e 125: covarianza `σ² (AᵀA)⁻¹`, recupero dei parametri di classe S «propagata dai centroidi della fixture». È la forma omoschedastica; C-04 campo 6 dà un'incertezza per stella («dalla covarianza del fit»), quindi i pesi naturali sono `W = blkdiag(Σ_i⁻¹)`.
- Fatto (modello lineare gaussiano, inlier fissati): con `Σ_i` noti, `θ̂ ~ N(θ, (AᵀWA)⁻¹)`, `χ² = rᵀWr ~ χ²_{2n−p}`, e per modelli annidati `Δχ² ~ χ²_{Δp}` sotto il modello più piccolo. Con `Σ_i` noti a meno di un fattore comune, `s² = rᵀWr/(2n − p)`, covarianza `s²(AᵀWA)⁻¹`, e `F = (Δχ²/Δp)/s²_grande ~ F(Δp, 2n − p_grande)`: esatti senza conoscere il fattore. Tutte queste distribuzioni valgono per un insieme di inlier **fissato e indipendente dal rumore**; nel prodotto l'insieme lo sceglie il consenso con una soglia applicata agli stessi dati (vedi «Evento di selezione» sotto).
- Rischio: se la covarianza di C-04 sottostima il rumore reale (campo affollato di PUB-REG-01), un test con scala nota rifiuta ogni modello e la registrazione si ferma sempre.
- C-05 campo 6: «residuo RMS e percentile, condizionamento».

**Opzioni.**
- A. Scala nota: test χ² di adeguatezza e `Δχ²` per l'annidamento; covarianza `(AᵀWA)⁻¹`.
- B. Scala stimata: test F per l'annidamento (si sceglie il modello più piccolo che nessun modello più grande della sottolista migliora in modo significativo al livello dichiarato); covarianza `s²(AᵀWA)⁻¹`; adeguatezza assoluta con `s²` contro un limite superiore dichiarato nella ricetta (`reg.model_inadequate` se superato), riportato sempre.
- C. Criteri d'informazione (AIC, BIC).

**Raccomandazione: B.** Resta esatta se M3.e sbaglia la scala comune delle incertezze, conserva la forma `σ²(·)⁻¹` di ADR-09.b con `σ²` stimato, e la distorsione resta rilevabile tramite il limite su `s²`. C non ha una distribuzione esatta che fissi un criterio `.b` (ADR-09.b §b.3). Emendamento in F0a: ADR-09.b riga f e riga C-05 di §b.4 da «`σ² (AᵀA)⁻¹`» a «`s² (AᵀWA)⁻¹` con `W` dalle covarianze dei centroidi, che con pesi uguali si riduce a `σ² (AᵀA)⁻¹`». Il criterio S di T-M3F-REC-01 usa allora `(θ̂ − θ)ᵀ(AᵀWA)(θ̂ − θ)/(p s²) ~ F(p, 2n − p)`, esatto sull'insieme vero `S*`.

**Deciso dal coordinatore (punto 26): forma della covarianza `s²(AᵀWA)⁻¹`.** È la forma dell'opzione B (scala stimata, criterio F per annidamento e recupero). L'artefatto la dichiara e M3.g la legge così com'è, senza ricalcolarla; l'artefatto non ha un campo di stato (con esito negativo nessun artefatto). L'emendamento di ADR-09.b è scritto in F0a, con il testo sopra.

**Ciclo di riselezione: una sola casa (rilievo MED del giro 2).** Consenso con soglia, assegnazione uno a uno e ciclo «consenso → rifit → riselezione» fino al punto fisso stanno in F4, in una sola funzione di consenso usata sia nel campionamento sia nella riselezione; F5 offre solo il rifit pesato su un insieme dato. Un consenso riscritto in F5 dovrebbe coincidere bit per bit con quello di F4 perché l'evento `E` abbia senso; con una sola casa la questione non si pone. Al tetto `J_max` senza punto fisso: stop `reg.selection_not_converged`, nessun artefatto. Test di unità del ciclo: T-M3F-CYC-01 in F4.

**Modello usato nel ciclo** (decisa al punto 75: opzione (i)). I contratti non dicono con quale modello della sottolista si calcolano i residui della riselezione.
- (i) Il modello più grande della sottolista dichiarata. L'insieme finale è uno solo, quindi i test annidati (`Δχ²`, F) confrontano i modelli sugli stessi dati, come chiede la loro distribuzione; il modello vero è contenuto nel più grande e la derivazione di E1 (`Cov(r) ⪯ Σ`) vale per ogni modello lineare che lo contiene.
- (ii) Un ciclo per modello: insiemi diversi per modelli diversi; il confronto annidato su dati diversi non ha distribuzione F, ed `E` andrebbe definito per modello.
- (iii) Il modello scelto dalla regola annidata, alternando scelta e riselezione: la scelta dipende dalla selezione e viceversa, nessuna distribuzione esatta.

Raccomandazione: (i). **Deciso (punto 75): (i)**; (ii) e (iii) sono superate.

**Evento di selezione** (rilievo MED del giro 1, corretto dopo il giro 2; derivazione). La raccomandazione B non cambia; la regola che segue va scritta in C-05, nel protocollo F1 e nelle fixture F2a ed F2c. Tutte le grandezze sono **per realizzazione** `r` (un campo, un seed, un'estrazione del rumore); il rifit è col modello del ciclo (raccomandazione (i)), nella variante col riferimento esatto (L5).
- Sia `stat*_r` la statistica del criterio calcolata col rifit sull'insieme vero `S*_r` (distribuzione esatta sopra) ed `E_r = {S_sel,r = S*_r}`. Su `E_r` la statistica del prodotto coincide con `stat*_r`. Con l'indicatore di fallimento della realizzazione `I_r = 1` se `S_sel,r ≠ S*_r` oppure statistica oltre il quantile `q` di livello `π₀`: `P(I_r = 1) ≤ P(stat*_r > q) + P(E_r^c) = π₀ + P(E_r^c)`. La disuguaglianza è esatta e non condiziona su `E_r`: condizionare troncherebbe il rumore e cambierebbe la distribuzione. Vale anche per `Δχ²` ed `F` di T-M3F-MOD-01.
- Maggiorante di `P(E_r^c)`, con `E_r ⊇ E1 ∩ E2 ∩ E3`:
  - `E1` = ogni inlier vero ha `d_i(θ̂_{S*}) ≤ t` (distanza di Mahalanobis con `Σ_i`). Col modello a scala nota e `W = Σ⁻¹`, `r = (I − A(AᵀWA)⁻¹AᵀW) e` e `Cov(r) = Σ − A(AᵀWA)⁻¹Aᵀ`; il blocco della stella `i` è `Σ_i − A_i(AᵀWA)⁻¹A_iᵀ ⪯ Σ_i`. Quindi `z = Σ_i^{−1/2} r_i ~ N(0, C)` con `C ⪯ I`, e `‖z‖² = Σ λ_j u_j²` con `λ_j ≤ 1` e `u_j` normali standard indipendenti è stocasticamente dominata da `χ²₂`. Per `χ²₂` la coda è `P(χ²₂ > x) = e^{−x/2}`; col bound di unione `P(E1^c) ≤ n e^{−t²/2}`.
  - `E2` (definizione corretta dopo il giro 2) = ogni **accoppiamento errato** che il consenso può considerare ha `d_{ij'}(θ̂_{S*}) > t`. Accoppiamento errato: una coppia `(i, j')` con `i` del riferimento e `j'` del frame diverso dal partner vero di `i`, comprese stelle spurie, stelle senza partner e vicini nei campi affollati; l'insieme è quello delle coppie fra stelle che possono entrare fra le `K` selezionate (per sicurezza, tutte). La fixture garantisce `d⁰_{ij'} = ‖Σ_{j'}^{−1/2}(x⁰_{j'} − T(x_i))‖ ≥ D > t` sulle posizioni senza rumore (`x⁰` vera per le stelle con rumore, esatta per le stelle poste senza rumore). Per la disuguaglianza triangolare `d_{ij'}(θ̂) ≥ D − ‖g_{ij'}‖`, con `g_{ij'} = Σ_{j'}^{−1/2}(e_{j'} − A_i(θ̂ − θ))` gaussiano a media nulla e covarianza `G_{ij'} = Σ_{j'}^{−1/2} Cov(e_{j'} − A_i(θ̂ − θ)) Σ_{j'}^{−1/2}`. Con `Cmat = (AᵀWA)⁻¹`: se `j'` è in `S*` (vicino che è un inlier di un'altra stella) `θ̂` dipende da `e_{j'}` e `Cov(e_{j'}, θ̂ − θ) = A_{j'} Cmat`, quindi `Cov(e_{j'} − A_i(θ̂ − θ)) = Σ_{j'} − A_{j'} Cmat A_iᵀ − A_i Cmat A_{j'}ᵀ + A_i Cmat A_iᵀ`; se `j'` non è in `S*` il rumore è indipendente e la covarianza è `Σ_{j'} + A_i Cmat A_iᵀ` (solo `A_i Cmat A_iᵀ` per una stella posta senza rumore: è il `H_j` del giro 1). `‖g‖² ≤ λ_max(G) χ²₂` in distribuzione, quindi `P(E2^c) ≤ Σ_{(i,j')} exp(−(D − t)² / (2 λ_max(G_{ij'})))`. La versione del giro 1 sommava solo sugli outlier e richiedeva l'indipendenza di `θ̂` dall'outlier, che per un vicino inlier non vale. I maggioranti razionali di `λ_max(G_{ij'})` li calcola l'oracle di F2c.
  - `E3` = la procedura del prodotto (ciclo di riselezione di F4 dall'insieme di consenso della migliore ipotesi, con tetto `J_max`) arriva a `S*`. Su `E1 ∩ E2` l'insieme `S*` è un punto fisso, ma la procedura può fermarsi su un altro. Nessun maggiorante analitico: `U_3` è il limite superiore di Clopper–Pearson della probabilità per realizzazione dell'evento `{S_sel ≠ S*} ∩ E1 ∩ E2` (evento congiunto, non condizionato: una prova di Bernoulli per realizzazione, contata con l'oracle che verifica `E1` ed `E2` esattamente), su `R` realizzazioni di sviluppo con seed disgiunti dal gate (§13.15), misurate **per campo**: `U_3` maggiora `P({S_sel ≠ S*} ∩ E1 ∩ E2)` per ciascuno dei `P` campi con `R` realizzazioni ciascuno, e ogni limite ha livello `1 − η_v/P` (Bonferroni sui campi, `η_v` della versione del protocollo, sotto), così i `P` limiti valgono insieme con probabilità `≥ 1 − η_v`, e così `p_r ≤ p` vale per ogni realizzazione come chiede la dominanza binomiale; la misura sulla sola composizione media dei campi richiederebbe l'argomento di Hoeffding (1956) per somme di Bernoulli eterogenee e non è usata. La misura la fa F4, che possiede la procedura, e la scrive nel suo record prima di ogni esecuzione sui seed del gate; il protocollo F1 ne fissa prima metodo, `R`, `η` e bilancio.
  - `b_r = n e^{−t²/2} + Σ_{(i,j')} exp(−(D − t)²/(2 λ_max(G_{ij'}))) + U_3` e `b = max_r b_r` sui `P` campi. Poiché `U_3` è un limite di confidenza, `P(E_r^c) ≤ b` (per tutti i campi insieme) vale con confidenza `1 − η` sulla misura di sviluppo, con `η = α/(2m)` (punto 75) ripartito fra le versioni del protocollo (`η_v = η/2`, sotto) e fra i `P` campi (`η/(2P)` per campo). Il bilancio è incondizionato: indicato con `B` l'evento «`P(E_r^c) ≤ b` vale», `P(falso fallimento) ≤ P(falso fallimento, B) + P(B^c) ≤ α/(2m) + η = α/m`, perché la soglia `c` della forma (b) è calcolata a `α/(2m)` (ADR-09.b §b.3 ammette una distribuzione esatta o una maggiorazione, non una garanzia «con confidenza»). `η` è dichiarato in F1 e nel record.
- **Unità del termine** (rilievo MED del giro 2). `b` è per realizzazione, mentre REC-01 e MOD-01 usano `K·P` realizzazioni. Due forme del criterio:
  - (a) Statistica aggregata (per esempio una sola statistica su tutte le realizzazioni), fallimento se una qualunque realizzazione ha `S_sel ≠ S*`: `P(falso fallimento) ≤ α/m + Σ_r P(E_r^c) ≤ α/m + K·P·b`. Conto (frazioni, `tools/m3f_conti.py`): con `α/m = 1/6000` (`m = 6`), `K·P = 1000` e `K·P·b ≤ α/(2m)`, serve `b ≤ 8,3·10⁻⁸`; con zero fallimenti, il limite di Clopper–Pearson `1 − η^{1/R} ≤ 8,3·10⁻⁸` a `η = α/(2m)` chiede `R ≥ 112 711 939` realizzazioni di sviluppo. Forma superata dal punto 75, non praticabile: la bozza, che scriveva `α/m + B_E` con `B_E` per realizzazione, sottostimava il falso fallimento di un fattore `K·P`.
  - (b) **Forma per realizzazione**: il criterio conta gli indicatori `I_r`. Fatto: una somma di Bernoulli indipendenti con `p_r ≤ p` è stocasticamente dominata da `Bin(n, p)` (accoppiamento; verificato anche in razionali su un caso piccolo nello stesso script). Quindi `Σ_r I_r ≤_st Bin(K·P, π₀ + b)`, e la soglia `c` è il più piccolo intero con `P(Bin(K·P, π₀ + b_max) ≥ c) ≤ α/(2m)`: con `b ≤ b_max` e `η = α/(2m)` il falso fallimento è `≤ α/m` incondizionato (binomiale esatta e Boole, ADR-09.b §b.3). Conti (coda binomiale esatta in razionali, `K·P = 1000`, `π₀ = 1/20`, `α/(2m) = 1/12000`, `tools/m3f_conti.py`): `b_max = 0` → `c = 79` (coda `5,87·10⁻⁵`); `b_max = 3/1000` → `c = 83` (coda `5,12·10⁻⁵`); `b_max = 1/200` → `c = 85` (coda `6,48·10⁻⁵`). Potenza con `b_max = 3/1000`: contro `π₁ = 12/100` la probabilità di non rilevare è `6,5·10⁻⁵ ≤ β`; contro `π₁ = 1/10` è `3,0·10⁻²`, sopra `β`: `K·P` e l'alternativa (`π₁` dalla F non centrale o scalata) si fissano in F1. `U_3` con zero fallimenti a livello `η/(2P)` per campo (`η = 1/12000`, `V = 2` versioni, `P = 10` campi, quindi `1/240000`): `2,47·10⁻³` con `R = 5000`, `1,88·10⁻³` con `R = 6600`, `1,24·10⁻³` con `R = 10 000`; `b_max = 3/1000` chiede `R = 6600` realizzazioni di sviluppo **per campo** (66 000 con `P = 10`; il minimo è 6515) se i termini analitici di E1 ed E2 restano sotto `1,1·10⁻³`.

  Raccomandazione: (b). **Deciso (punto 75): (b), con soglia binomiale a `α/(2m)` e `η = α/(2m)`**, quindi falso fallimento `≤ α/m` incondizionato; `R` di sviluppo 6600 per campo con `P = 10`, fissato in F1; la forma (a) è superata. `m = 6` è la famiglia di Bonferroni dei test S con insieme vero o proporzioni della classe S: REC-01, AMB-01 (parte S), FALSE-01, MOD-01 e le due proporzioni di TRI-02 (`ε_t` ed `ε_h`). I requisiti P verificati con S (variante P di REC-01, T-M3F-IMG-01) non sono nella famiglia: secondo ADR-09.b riga 88 la loro verifica usa la classe S con il proprio livello, `α` diviso fra le statistiche del loro test (§b.3), scritto in F1 prima della misura; `m` resta 6 e le soglie `c` non cambiano. Se F1 preferisce portarli nella famiglia, `m` diventa 8 e le soglie si rifanno con `tools/m3f_conti.py`. Soglia di REC-01 nel protocollo F1: `c` = 84, perché il criterio di C-05 §9.3 aggiunge `π_u`, `α_ad`, `π_s` a `π₀ + b_max` (punto 109 h); i conti sopra restano quelli con `π₀ + b_max`.
- **Se `b` supera il bilancio.** Non c'è una leva da azionare dopo la misura: `R` è fissato in F1 prima di ogni misura di sviluppo, il modello del ciclo è (i) (punto 75) e `J_max` e la regola del ciclo sono quelli di C-05; la misura di `U_3` si fa una volta. Se `U_3` non rientra nel bilancio, l'esito è uno stop dichiarato del protocollo (FAIL registrato) e F8 non parte. L'unico seguito ammesso è una versione nuova del protocollo, preregistrata prima di una nuova misura, con seed di sviluppo nuovi e disgiunti dai precedenti e dai seed del gate. Le versioni sono al più `V = 2`, dichiarato in F1 prima di ogni misura, e ciascuna usa `η_v = η/2 = α/(4m)`: la probabilità di procedere con un limite che non vale è `≤ Σ_v η_v ≤ η`, e il bilancio `α/(2m) + η = α/m` regge anche con il seguito. Dopo il FAIL della seconda versione non ce n'è una terza dentro questa slice; mai una rimisura fino al rientro, che renderebbe l'arresto opzionale.
- **Dove entra il termine.** Solo in REC-01 e MOD-01, gli unici con un insieme vero `S*`. AMB-01 (parte S), FALSE-01 e TRI-02 non hanno `S*`: falso fallimento `≤ α/m` dalla binomiale esatta, una prova per realizzazione.
- Con la scala stimata (B) la soglia usa le `Σ_i` nominali; nella fixture nominali e vere coincidono e la derivazione vale. Con i pesi efficaci di L5-A vale al primo ordine; è esatta solo nella variante col riferimento esatto.
- T-M3F-INL-01 (classe B, ADR-09.b riga 125) non è garantito dalla sola separazione degli accoppiamenti errati: con rumore gaussiano un inlier vero supera ogni soglia con probabilità maggiore di zero. Serve la variante a margine dichiarato, estratta da F2c (che possiede il rifit razionale su `S*`): inlier `≤ t − m` e accoppiamenti errati `≥ t + m` col rifit su `S*`, `m` che copre il bound E del prodotto. La variante garantisce E1 ed E2, cioè che `S*` è un punto fisso, **non E3**: INL-01 verifica che la procedura di F4 raggiunga `S*` sui seed fissati, e un esito rosso è un difetto della procedura, non della fixture.

**Interfaccia con M3.g: decisa dal coordinatore (punto 26).** M3.g legge la matrice `p×p` nella forma che l'artefatto dichiara (`s²(AᵀWA)⁻¹`, che con pesi uguali si riduce a `σ²(AᵀA)⁻¹`) per T-M3C-VAR-10, senza ricalcolarla; nessun campo di stato. La bozza di M3.g scriveva `σ² (AᵀA)⁻¹`; il piano M3.g riconciliato («Interfacce», Da M3.f; G11) scrive `s²(AᵀWA)⁻¹`, mai ricalcolata: allineato.

**Riconciliazione delle interfacce.** Nessun punto da 27 a 57 chiudeva le due scelte «da decidere prima dell'unità del contratto» (modello del ciclo di riselezione; forma per realizzazione dei criteri S con `S*`): le chiude il punto 75 con (i) e (b), la seconda con `η` dentro il bilancio.

**DECISA: modello del ciclo (i), forma (b) con soglia a `α/(2m)` e `η = α/(2m)`, coordinatore, punto 75.** Covarianza `s²(AᵀWA)⁻¹` e criterio F: punto 26. Evento di selezione `E`, ciclo di riselezione in F4 con tetto `J_max` e stop `reg.selection_not_converged`: come sopra. Opzione A (scala nota) e C (criteri d'informazione) superate.

---

## L5. Errori su entrambe le liste

**Domanda.** Come si tratta il rumore dei centroidi del riferimento, che entra nella matrice `A`?

**Fatti.**
- Il riferimento è anch'esso una lista misurata da C-04. Fatto: con errori nei regressori i minimi quadrati ordinari hanno una distorsione di ordine `σ²_ref / (dispersione delle posizioni)²` e la covarianza `(AᵀWA)⁻¹` non è più esatta.
- Al primo ordine la covarianza del residuo della stella `i` è `Σ_frame,i + M Σ_ref,i Mᵀ`, con `M` la parte lineare di `T`.
- ADR-09.b riga 125: covarianza «propagata dai centroidi della fixture», senza distinguere le due liste.

**Opzioni.**
- A. Pesi con la covarianza efficace `Σ_frame,i + M̂ Σ_ref,i M̂ᵀ` (rifit iterato un numero fissato di volte, dichiarato); distorsione residua come limite dichiarato con il suo bound. Nella fixture due varianti: riferimento esatto (criterio S esatto di T-M3F-REC-01) e due liste rumorose (criterio P con margine dichiarato, o classe C).
- B. Riferimento trattato come esatto, limite dichiarato.
- C. Stimatore a errori nelle variabili completo (minimi quadrati totali pesati).

**Raccomandazione: A.** Tiene esatto il criterio S dove la teoria lo permette e misura il caso reale senza fingere che sia esatto. C cambia formulazione rispetto ad ADR-09.b riga f, che fissa il rifit ai minimi quadrati. B nasconde un termine che con stelle deboli nel riferimento è dello stesso ordine di quello del frame.

**DECISA: A, coordinatore, punto 75** (B e C superate). La covarianza efficace `Σ_frame,i + M̂ Σ_ref,i M̂ᵀ` è calcolata da una sola funzione, in F5, e la stessa entra nella distanza di Mahalanobis del consenso di F4 e nel rifit di F5: con distanze su `Σ_frame` sole il rumore del riferimento produrrebbe falsi outlier. Il numero di iterazioni dei pesi è un parametro obbligatorio della ricetta (assente: stop `reg.param.<nome>`); l'artefatto dichiara `W` efficace al primo ordine. La variante a due liste rumorose di T-M3F-REC-01 è di classe **P** (verificata con S), non C: ADR-09.b ammette C solo per grandezze non richieste da un gate, e REC-01 è un test del gate. La variante col riferimento esatto resta di classe S.

---

## L6. Stima robusta: generatore, iterazioni, casa del seed

**Domanda.** Come si rende riproducibile la stima robusta con seed fisso, quante iterazioni fa, e dove sta il seed nel nodo?

**Fatti.**
- C-05 campo 8 (riga 1432): «Seed RANSAC fisso, tie-breaking, ordine dei match». ADR-09.b riga f: «stima robusta con seed fisso». `plans/M3.md` riga 80: «stima robusta con seed fisso».
- Fatto: lo standard C++ fissa la sequenza di `std::mt19937_64`, ma non l'algoritmo di `std::uniform_int_distribution`; due librerie standard possono dare campioni diversi dallo stesso seed.
- ADR-05 riga 58: `seed` del nodo, «`nullopt` se il risultato non dipende da rumore simulato». Il campo esiste (`node.hpp:46`) ed entra nella chiave; tutti i nodi esistenti passano `nullopt`.
- Alternativa senza seed: valutare in modo esaustivo tutte le ipotesi della lista delle coppie di triangoli (lunghezza limitata da `M_max`). Deterministica, ma diversa dal testo di ADR-09.b, del piano e di C-05.

**Correzione dopo la review del giro 1 (MED).** La bozza scriveva come fatto che la probabilità di non estrarre mai un campione tutto inlier è `(1 − w³)^N`. È sbagliato per tre motivi: (a) tre corrispondenze **distinte** estratte da `n` candidate con `k` inlier sono tutte inlier con probabilità `C(k,3)/C(n,3) = k(k−1)(k−2)/(n(n−1)(n−2)) < (k/n)³` per `k < n`, quindi `(1 − w³)^N` sottostima la probabilità di mancare e dà un `N` troppo piccolo; (b) F4 non estrae tre punti ma una coppia di triangoli, e l'unità di campionamento giusta è quella; (c) per l'ipotesi concorrente del criterio di ambiguità il supporto minimo è `ρ` volte quello della migliore, non quello della migliore. La derivazione che segue sostituisce il fatto sbagliato e va scritta in C-05 come fatto, con le ipotesi marcate come ipotesi.

**Derivazione delle iterazioni.**
- Unità di campionamento: una coppia di triangoli (riferimento, frame) dalla lista completa di F3, di lunghezza `M`, estratta uniformemente **con reinserimento**: indice da 64 bit del generatore con mappatura per rifiuto, esattamente uniforme su `{0, …, M−1}` se le parole del generatore sono uniformi. Le probabilità che seguono sono sul seed trattato come uniforme; con un seed fissato l'esito su un ingresso dato è deterministico.
- Per un'ipotesi `H`, sia `c(H)` il numero di coppie della lista i cui tre vertici sono corrispondenze inlier di `H`. Le estrazioni sono indipendenti, quindi `P(nessuna coppia di H in N estrazioni) = (1 − c(H)/M)^N`, esatta (senza reinserimento sarebbe `C(M − c, N)/C(M, N) ≤ (1 − c/M)^N`).
- Minorante di `c(H)`. Il consenso si valuta sulle `K` stelle selezionate di ogni lista; se `H` ha `k` inlier fra quelle, i triangoli formati da `k` inlier sono `C(k,3)` (oppure il minimo garantito di triangoli ammessi fra `k` stelle, se C-05 esclude i triangoli degeneri). Una coppia vera manca dalla lista solo se la differenza dei suoi invarianti esce dalla tolleranza (il tetto `M_max` non tronca: oltre il tetto F3 si ferma con `reg.candidates_over_cap`). **Ipotesi** di C-05 (riscritta dopo il giro 2): con `L` il numero di coppie vere mancanti, la frazione attesa è `E[L/C(k,3)] ≤ ε_t`. È ciò che serve a Markov e niente di più: `E[L] ≤ ε_t C(k,3)` e, per Markov (valida anche con dipendenza fra le coppie), `P(L ≥ δ C(k,3)) ≤ ε_t/δ`. Fuori da quell'evento `c(H) > (1 − δ) C(k,3)`. La tolleranza è propagata al primo ordine e non è esatta, quindi `ε_t` si verifica (T-M3F-TRI-02, classe S) con la **realizzazione** come unità di prova: una coppia vera estratta uniformemente per realizzazione, con un seed proprio, è persa con probabilità esattamente `E[L/C(k,3)]`, e le realizzazioni sono indipendenti; la binomiale esatta (Clopper–Pearson) vale su quelle prove. Contare come prove le coppie dello stesso campo non dà la copertura dichiarata: condividono i vertici, e una stella con errore grande fa perdere tutti i triangoli che la contengono. Conti (frazioni, `tools/m3f_conti.py`): con `K = 3000` realizzazioni, `ε_t = 10⁻⁴`, `α/m = 1/6000`, soglia `c = 5` (coda `1,57·10⁻⁵`); la probabilità di non rilevare `ε₁ = 3·10⁻³` è `5,5·10⁻²`, sopra `β`: `K` e l'alternativa si fissano in F1. L'alternativa di Hoeffding sulla media delle frazioni `L_r/C(k,3) ∈ [0, 1]` è valida ma debole: con `K = 3000` rileva solo scarti `ε₁ − ε_t ≥ 0,072`.
- Supporto minimo che conta. Si pubblica solo con almeno `k_min` inlier; un'ipotesi concorrente fa scattare l'ambiguità (L7) solo se il suo consenso è almeno `ρ` volte quello della migliore, quindi ha almeno `k_ρ = ⌈ρ k_min⌉` inlier (C-05 impone `k_ρ ≥ 3`, altrimenti nessun triangolo la rappresenta). Poiché `k_ρ ≤ k_min` e `C(k,3)` cresce con `k`, lo stesso minorante copre la migliore e la concorrente.
- Formula: `N(M) = ⌈ ln β_R / ln(1 − (1 − δ) C(k_ρ,3) / M) ⌉`, calcolata dopo F3 e prima del ciclo. **Dominio** (rilievo LOW del giro 2): `M ≥ 1` e `(1 − δ) C(k_ρ,3) < M`. Per `M = 0`, o per `(1 − δ) C(k_ρ,3) ≥ M`, il logaritmo non è definito; in quel caso nessuna ipotesi con almeno `k_ρ` inlier può avere `c(H) > (1 − δ) C(k_ρ,3)` (servirebbero più coppie di quante la lista ne contiene), cioè l'ingresso cade nell'evento di Markov escluso: stop `reg.insufficient_matches` prima del ciclo, con `M` e `(1 − δ) C(k_ρ,3)` nel contesto, mai un valore di `N` fissato d'ufficio né una valutazione esaustiva (cambio di metodo). Esempi (`k_ρ = 6`, `δ = 1/2`, `β_R = 10⁻⁶`, `(1 − δ) C(6,3) = 10`): `M = 10` → stop; `M = 20` → `N = 20`; `M = 100` → `N = 132`; `M = 10 000` → `N = 13 809`. Nel dominio, per ogni ipotesi con almeno `k_ρ` inlier, `P(non campionata) ≤ β_R + ε_t/δ`. `N` dipende in modo deterministico da `M` e dai parametri dichiarati, mai dal tempo né dagli esiti dei campioni (niente arresto adattivo sulla frazione osservata). Siccome `ln(1 − x) ≤ −x`, `N(M) ≤ ⌈M ln(1/β_R) / ((1 − δ) C(k_ρ,3))⌉`: il costo cresce linearmente con `M`, limitato da `M_max` nel piano di memoria e nel budget.
- **Da «campionata» a «vista»** (rilievo MED del giro 2). Un campione tutto corretto di `H` non garantisce che il criterio di ambiguità riceva `H`: la similitudine dai tre punti rumorosi (o una similitudine su un `H` vero affine) può dare un consenso più basso, o un'ipotesi non distinta da un'altra. Definizione: `H` è **vista** se F4 riceve un'ipotesi `H'` non distinta da `H` secondo L7-A e con consenso `≥ ρ·k(H)`, con `k(H)` gli inlier di `H` fra le `K` stelle. **Ipotesi** di C-05: `ε_h` maggiora la probabilità, sul rumore e su una coppia estratta uniformemente fra le coppie corrette di `H` presenti nella lista, che quella coppia non produca un'`H'` così. Si misura con Clopper–Pearson, una coppia per realizzazione, sui seed di sviluppo (record di F4, che possiede la procedura) e si verifica sui seed del gate in T-M3F-TRI-02.
  - Derivazione. Data la lista, le estrazioni sono indipendenti dal rumore e uniformi; la prima estrazione corretta per `H`, se esiste, è uniforme fra le `c(H)` coppie corrette, quindi fallisce con probabilità pari, in media sul rumore, alla frazione di coppie corrette che falliscono, cioè `≤ ε_h`. Allora `P(H non vista) ≤ P(nessuna coppia di H estratta) + P(la prima coppia corretta estratta fallisce) ≤ (β_R + ε_t/δ) + ε_h`.
  - Ambiguità mancata = almeno una fra la migliore `H_1` e la concorrente `H_2` non vista. Per l'unione: `P(ambiguità non vista) ≤ 2(β_R + ε_t/δ + ε_h)`. La bozza scriveva `β_R + ε_t/δ` (una sola ipotesi, «campionata» al posto di «vista»). La forma `2(β_R + ε_t/δ) + ε_h` proposta dalla review vale solo se `ε_h` è definito sulla coppia di ipotesi; con `ε_h` per ipotesi singola il fattore 2 va su tutti e tre i termini.
  - Esempio (frazioni, `tools/m3f_conti.py`): `β_R = 10⁻⁶`, `ε_t = 10⁻⁴`, `δ = 1/2`, `ε_h = 10⁻³` danno `1201/10⁶` per ipotesi e `2,402·10⁻³` per l'ambiguità; domina `ε_h`, non `β_R`. Verifica di `ε_h = 10⁻³` con `K = 3000`: soglia `c = 12` (coda `7,05·10⁻⁵`), probabilità di non rilevare `6·10⁻³` pari a `5,4·10⁻²` (`K` e alternativa in F1).
  - Il bound dice che entrambe le ipotesi arrivano al criterio; che il criterio scatti, dati i consensi osservati, lo verifica T-M3F-AMB-01 (B sui campi esattamente simmetrici, S sui quasi simmetrici). Fatto derivato sotto le ipotesi `ε_t` ed `ε_h`, non una proprietà certa.

**Opzioni.**
- A. RANSAC con generatore specificato nel contratto (algoritmo pubblico, per esempio SplitMix64 o PCG, e mappatura sugli interi per rifiuto, scritti dal progetto e verificati contro valori di riferimento); unità di campionamento e `N(M)` dalla derivazione sopra, con `k_min`, `ρ`, `δ`, `ε_t`, `β_R` (per esempio `10⁻⁶`) dichiarati; seed nel campo `seed` del nodo, **obbligatorio** nella ricetta (stop `reg.param.seed` se manca, come `simd` in ADR-07 riga 18; il contratto può raccomandare un valore, non sostituirlo: la proposta a priori di ADR-09.b §b.1 punto 3 vale per il metodo, non per un parametro omesso); emendamento di ADR-05 riga 58 a «`nullopt` se il risultato non dipende da un generatore pseudo-casuale».
- B. Come A, ma seed fra i parametri del nodo e campo `seed` a `nullopt`.
- C. Valutazione esaustiva senza seed, con revisione di ADR-09.b riga f e di C-05 campo 8.

**Raccomandazione: A**, modificata rispetto alla bozza: unità di campionamento = coppia di triangoli, `N(M)` dalla probabilità esatta col supporto minimo `k_ρ` della concorrente al posto della formula `(1 − w³)^N`, seed obbligatorio invece della proposta a priori. Conforme ai tre testi; il campo `seed` esiste per questo e nessuna chiave esistente cambia. Il test T-M3F-RAN-01 fissa la sequenza del generatore e verifica `N(M)` contro l'oracle, così un cambio di libreria standard non cambia il risultato. Se il coordinatore preferisce C (nessuna probabilità di mancare un'ipotesi), serve una revisione di ADR-09.b con review prima di F0b.

**DECISA: A, coordinatore, punto 75** (B e C superate). Generatore **SplitMix64** (algoritmo pubblico di Vigna, stato a 64 bit) con mappatura sugli interi per rifiuto a soglia `(2^64 − M) mod M`; un solo modulo, che M3.p riusa se C-18 conserva un passo casuale. Il generatore delle fixture di F2a è un altro (non `splitmix` di `tests/fixtures/syn_pack.hpp`). Ricerca di brevetti su corrispondenze per triangoli, stima robusta e generatore: registrata in C-05 come evidenza (punto 74 a); un metodo coperto da brevetto attivo non soddisfa la regola «Uso commerciale» di `AGENTS.md` ed esce dai candidati, con il motivo scritto. Seed obbligatorio nel campo `seed` del nodo (stop `reg.param.seed` se manca), emendamento di ADR-05 riga `seed`. Unità di campionamento (coppia di triangoli), `N(M)` col suo dominio, ipotesi `ε_t` ed `ε_h` come sopra. I conti si riproducono con `python3 -S tools/m3f_conti.py`, versionato in `tools/` (punto 74 c).

---

## L7. Criterio di ambiguità e di falsa soluzione

**Domanda.** Quando una soluzione è ambigua, e come si misura la falsa soluzione?

**Fatti.**
- F-REG-02: «una soluzione ambigua non viene pubblicata come valida». C-05 campo 10: «nessuna soluzione, ambiguità o pochi match: blocco del ramo dipendente, non pubblicazione di un allineamento dubbio». ADR-09.b riga 125: «Ambiguità e falsa soluzione S su proporzioni».
- Fatto: in un campo con simmetria esatta (reticolo, poligono regolare) due trasformazioni diverse hanno lo stesso consenso; il problema non ha soluzione unica.
- Nessun testo normativo definisce «distinta» né la soglia.
- Fatto: il criterio vede un'ipotesi concorrente solo se le sue corrispondenze arrivano alla stima robusta. In un campo simmetrico le ipotesi hanno lo stesso supporto: se F3 tenesse per ogni stella solo la candidata migliore (con spareggio deterministico), la concorrente sparirebbe prima di F4 e verrebbe pubblicata una delle soluzioni, arbitraria, contro F-REG-02.

**Opzioni.**
- A. Due ipotesi sono distinte se gli insiemi di corrispondenze differiscono per più di una frazione dichiarata **e** la distanza di Mahalanobis fra i parametri (con la covarianza della migliore, dal rifit pesato di F5 sul suo insieme di consenso) supera una soglia dichiarata. Ambiguità se il consenso della migliore distinta è almeno `ρ` volte quello della migliore. Soglie minime: inlier `k_min` per modello e frazione di inlier. F3 passa a F4 la lista completa delle coppie di triangoli entro tolleranza, senza riduzione per stella. Falsa soluzione: proporzione di soluzioni pubblicate su campi non correlati, con limite superiore di Clopper–Pearson sotto una soglia preregistrata. Campi esattamente simmetrici: `reg.ambiguous` sui seed fissati della fixture (classe B); in generale la probabilità di non vedere almeno una delle due ipotesi (migliore e concorrente) è `≤ 2(β_R + ε_t/δ + ε_h)` (L6), un fatto derivato sotto le ipotesi dichiarate e misurate `ε_t` ed `ε_h`, non una proprietà certa.
- B. Solo il rapporto di consenso, senza distanza fra parametri.
- C. Rapporto di verosimiglianza fra le due ipotesi, con soglia.

**Raccomandazione: A**, precisata dopo la review del giro 1 (nessuna riduzione delle candidate in F3; classe B solo sui seed fissati, più il bound di L6). La distanza fra parametri evita che due ipotesi quasi uguali (stessa soluzione con un inlier in più o in meno) diventino un'ambiguità. Il rapporto di consenso in sé non ha una distribuzione nota; sono binomiali i conteggi degli esiti (pubblicato, ambiguo) su `K` realizzazioni indipendenti della fixture, una prova per realizzazione, e su quelli Clopper–Pearson è esatto. I valori di `ρ`, delle frazioni e delle soglie si fissano in C-05 e nel protocollo prima di ogni misura, da fixture di sviluppo con seed disgiunti da quelli del gate (ADR-09.b §b.1, §13.15).

**DECISA: A, coordinatore, punto 75** (B e C superate). Lista completa delle coppie di triangoli da F3 a F4, nessuna riduzione per stella. La distanza fra le due ipotesi si calcola nel modello del ciclo (L4 (i)): due ipotesi di modelli diversi sono riadattate al modello più grande della sottolista, così i vettori hanno la stessa dimensione e la distanza di Mahalanobis è definita, con la covarianza della migliore dal rifit di F5 sul suo insieme di consenso.

---

## L8. Frame di riferimento e granularità del nodo

**Domanda.** Chi sceglie il frame di riferimento, come si rappresenta la sua trasformazione, e un nodo registra un frame o l'intera sequenza?

**Fatti.**
- C-05 campo 10: un insuccesso blocca il «ramo dipendente». ADR-05: l'errore ferma solo i nodi che dipendono da quell'input; i rami indipendenti proseguono (T-M2B-09).
- F-REG-01: «produce uno scoring per frame». ADR-09.b §b.1 punto 3: la regola che fissa il metodo può essere una scelta esperta o una proposta a priori scritta nel contratto.
- M3.h: «frame perso dopo la selezione → stop, nessun cambio di metodo» (`plans/M3.md` riga 82).

**Opzioni.**
- A. Un nodo per coppia (riferimento, frame). Riferimento dichiarato nella ricetta della sequenza, con proposta a priori dallo score di M3.e (massimo, pareggio per digest crescente) scritta nel contratto. Per il riferimento stesso, il nodo con ingressi uguali e parametro `self_reference = true` pubblica l'identità con covarianza nulla senza eseguire il matching; ingressi diversi con quel parametro → stop.
- B. Un nodo per l'intera sequenza, con un artefatto per frame.
- C. Il riferimento non ha nodo di registrazione; M3.g lo tratta come caso proprio.

**Raccomandazione: A.** Un frame ambiguo ferma solo il suo ramo e lo stack che lo include, come chiede C-05; la cache riusa le registrazioni dei frame invariati quando cambia la sequenza. B fermerebbe tutta la sequenza per un frame. C sposta un caso speciale in M3.g. Va riconciliata con M3.e (score) e M3.h (selezione dei frame).

**Fatto nuovo (rilievo LOW della review del giro 1).** La bozza di M3.e offre lo score per frame solo a M3.h (M3e-lacune L10-A: «Il ranking e la scelta dei frame restano di M3.h»). La proposta a priori di A richiede che M3.e elenchi M3.f fra i consumatori dello score. Se M3.e non lo fa, la raccomandazione diventa A senza proposta a priori: riferimento sempre dichiarato nella ricetta, mai scelto dal prodotto.

**Riconciliazione delle interfacce.** Il piano M3.e riconciliato (§7.1, riga «e → M3.f, M3.h»; M3e-lacune L10) elenca M3.f fra i consumatori dello scoring per frame, «per la proposta a priori del riferimento»: la condizione è soddisfatta e la raccomandazione resta A con la proposta a priori. Coerente con M3.h (I5: il frame di riferimento passa dal resampling con trasformazione nulla) e con il punto 5 (la traslazione nulla è nei modelli P0).

**DECISA: A, coordinatore, punto 75** (B e C superate), con una correzione della proposta a priori. Un nodo per coppia (riferimento, frame); il riferimento è **sempre esplicito** nel nodo (assente: stop `reg.param.reference`), mai un default. La proposta dallo score di M3.e è un passo di analisi come C-02.b §b.2 (massimo, pareggio per digest crescente), con l'esito nel parametro `analysis` del nodo (`null` per un riferimento non proposto); i frame con score assente restano fuori dalla proposta e, se nessuno ha lo score, l'analisi non propone e lo dichiara. Il riferimento stesso: nodo con ingressi uguali e `self_reference = true` pubblica l'identità con covarianza nulla senza matching; ingressi diversi con quel parametro → stop. La presentazione della proposta all'utente è GUI (M4) e non è decisa qui.

---

## L9. Compatibilità per filtro e coppia g→i di PUB-LFC-01

**Domanda.** Si registrano frame di filtri diversi?

**Fatti.**
- C-05 campo 2 (riga 1426): «Le stelle devono provenire da frame compatibili per campo e filtro».
- `plans/M3.md` riga 106: «PUB-LFC-01 g→i: una coppia reale tra filtri, spostamento atteso dal puntamento negli header di circa 60″ in declinazione, indicazione e non verità»; PUB-REG-01 per la sequenza nello stesso filtro.
- Fatto: la geometria delle corrispondenze non dipende dal filtro; cambiano la selezione delle stelle (colori diversi) e, a livello fine, rifrazione differenziale e PSF cromatica.

**Opzioni.**
- A. «Compatibile» = stesso campo, filtro diverso ammesso solo se dichiarato nella ricetta (`cross_filter = true`); limiti cromatici dichiarati nel contratto; senza dichiarazione, filtri diversi → `reg.incompatible_lists`. PUB-LFC-01 g→i diventa T-M3F-REAL-02, classe C.
- B. Solo stesso filtro: g→i diventa un test di stop.

**Raccomandazione: A.** L'allineamento fra filtri serve alla combinazione dei canali mono a valle e resta una scelta dichiarata, non un rilassamento automatico. Emendamento del campo 2 nella stesura di C-05 (F0b), con la riga del piano madre citata.

**Fatto nuovo (rilievo LOW della review del giro 1).** Il preflight di compatibilità di F7 legge filtro, binning e geometria del frame dalle due liste, ma la bozza di M3.e non li metteva nella lista (piano M3.e, §7.1: identificativo, centroide, covarianza, flusso, forma, SNR, flag, digest e chiave del nodo, parametri della detection). Va chiesto a M3.e in F0a (L1); la raccomandazione A non cambia, ma senza quei campi il preflight non è eseguibile e F7 è bloccata.

**Riconciliazione delle interfacce.** Il piano M3.e riconciliato mette geometria (con `roi`), filtro e binning nei metadati di `astro.stars.v1` (E9, §7.1): il preflight di F7 è eseguibile. La funzione pura `register_star_lists` di F6, riusata da Q13 di M3.q su frame SDSS g, r, i, non controlla il filtro: la regola di compatibilità resta una sola, nel preflight di F7, e un chiamante diretto fra filtri diversi dichiara l'accoppiamento nel proprio record (piano §3, «Offerte a M3.q»). Raccomandazione A invariata.

**DECISA: A, coordinatore, punto 75** (B superata). `cross_filter` è un parametro obbligatorio della ricetta (assente: stop `reg.param.cross_filter`). Con `false`, un filtro diverso **o assente** in una delle due liste dà `reg.incompatible_lists`: un filtro ignoto non vale come uguale. Con `true` il filtro non si confronta e il limite cromatico è dichiarato in C-05. PUB-LFC-01 g→i è T-M3F-REAL-02, classe C.

---

## L10. Stadio di T-REG-02

**Domanda.** T-REG-02 si chiude al gate M3.f o in M3.s?

**Fatti.** Registro: T-REG-02 a stadio M3.s (riga 3549); `F-REG-02 verified_by T-REG-02` (riga 3756). §21.5 (riga 2688), `plans/M3.md` (riga 80) e `docs/test-matrix.md` (riga 20) lo mettono nell'uscita di M3.f. Stesso schema di T-CAL-08 in M3.c (`docs/decisions/M3c-lacune.md`, L9, nel worktree della bozza di M3.c).

**Opzioni.**
- A. Il gate M3.f esegue la parte di T-REG-02 che M3.f può eseguire (sintetica: T-M3F-REC, INL, AMB, FALSE, MOD, IMG; pubblica: T-M3F-REAL-01) e la registra; la riga T-REG-02 della matrice si chiude in M3.s con il percorso completo.
- B. T-REG-02 si chiude intero in M3.f.

**Raccomandazione: A**, allineata alla decisione su T-CAL-08: il registro vince sullo stadio e §21.5 resta soddisfatto. In matrice: «parte M3.f verde; chiusura M3.s». Va decisa prima di F0b, non prima del gate come diceva la bozza.

**DECISA: A, coordinatore, punto 75** (come L9 di M3.c; B superata). La riga T-REG-02 della matrice è scritta in F0a nella forma «parte M3.f eseguita e registrata dal gate; chiusura in M3.s».

---

## L11. Righe ADR-09.b e D-09.b senza test nelle mappe

**Domanda.** Con quali test la mappa `tests/trace/M3f.tsv` copre ADR-09.b e D-09.b, prerequisiti di F-REG-02?

**Fatti.**
- `tools/trace.py` riga 18: sono aggregate solo le classi `Milestone` e `Delivery`; righe 193-194: un ID non aggregato senza test è «nessun test»; righe 197-201: un prerequisito non coperto rende non coperto l'ID che lo richiede.
- ADR-09.b e D-09.b sono nella chiusura dei prerequisiti di F-REG-02 dentro M3 (calcolata con le funzioni di `tools/trace.py`). In `tests/trace/M3b.tsv` le loro righe (7 e 10) sono senza test al commit `2f4d34e`, ma nei worktree `m3b-gate` e `m3b-b16` (commit `45fc9a9`) elencano già i test di classe di M3.b (T-M3B-C02-02…06, FLAT-03…05, C02-16, FLAT-09): la soluzione del gate di M3.b è in sostanza l'opzione B.
- ADR-09.b §b.7: il loro test è T-M3-ADR09-01, al gate M3.

**Opzioni.**
- A. Seguire la soluzione che adotta il gate di M3.b (in corso nel worktree `m3b-gate`) e copiarla in M3c…M3f.
- B. Elencare per ADR-09.b e D-09.b i test di classe che le slice già eseguono sulle soglie dei propri contratti (per M3.f, i T-M3F-* con soglie di C-05) e lasciare T-M3-ADR09-01 al gate M3.

**Raccomandazione della bozza: A**, perché la stessa riga compare in ogni mappa di M3 e deve avere una sola regola. Con il fatto nuovo, A e B coincidono.

**DECISA: B, coordinatore, punto 9** (già decisa prima del punto 75; A coincide con B nei fatti). ADR-09.b e D-09.b si mappano sui test statistici eseguiti dalla slice: per M3.f T-M3F-REC-01, AMB-01, FALSE-01, MOD-01, TRI-02 con le soglie di C-05 (T-M3F-INL-01 è di classe B e non è un test statistico: resta sotto F-REG-02 e C-05); righe con lo stesso ID fuse; T-M3-ADR09-01 resta al gate M3.

---

## L12. Algebra lineare e backend

**Domanda.** Con quale codice si risolvono i minimi quadrati, e con quale backend gira la registrazione?

**Fatti.**
- `plans/M3.md` riga 64: Eigen «già adottata» per i minimi quadrati di f, i, n, o. Ma `docs/licenses.md` riga 15: Eigen 3.4.0 dal pacchetto di sistema `libeigen3-dev`, «non ancora collegata; candidata per il core»; non è in `third_party/`. Regola: nessuna dipendenza di sistema per la build, componenti in `third_party/` con licenza certa e T-M2F-02 (`CLAUDE.md`, «Sempre»; `AGENTS.md`).
- Dimensioni: al più 6 parametri, `2n` righe con `n` inlier (decine o centinaia).
- NFR-SIMD-01 (riga 2008): AVX2 non è un requisito universale; percorso scalare primario. ADR-07: il backend risolto entra nella chiave.

**Opzioni.**
- A. QR di Householder scritto dal progetto (Higham 2002, cap. 19), su coordinate normalizzate, in f64, ordine delle operazioni fissato; bound analitico dell'errore per il criterio E di T-M3F-FIT-01. Solo backend `cpu_scalar`, dichiarato nella voce e nel nodo, senza parametro `simd`.
- B. Eigen 3.4.0 copiata in `third_party/` (MPL-2.0, uso commerciale ammesso), con record di licenza e T-M2F-02; usata anche da i, n, o.
- C. Equazioni normali con Cholesky.

**Raccomandazione della bozza: A.** La motivazione «problema piccolo, nessuna dipendenza nuova» era del tipo che `AGENTS.md` («Componenti») esclude (rilievo LOW della review); l'argomento valido è che il bound E di T-M3F-FIT-01 richiede un ordine delle operazioni fissato e noto, che il codice del progetto garantisce. C peggiora il condizionamento al quadrato con stelle raggruppate. La bozza non considerava M3e-lacune L16-A (Cholesky proprio per il fit di M3.e): senza un modulo unico ci sarebbero due risolutori nel progetto.

**Deciso dal coordinatore (punto 11):** QR di Householder con pivoting scritto dal progetto, in un solo modulo condiviso creato da M3.e (prima slice che lo usa), riusato da M3.f, M3.i, M3.p; nessuna libreria esterna. F5 dichiara la dipendenza dal codice di M3.e. Divergenza con `plans/M3.md` riga 64 (Eigen «già adottata» per i minimi quadrati di f) scritta nel §15 del piano. Riconciliazione: `EQ` espone anche il fattore `R`, la permutazione e `κ_1(R)` come sola implementazione del condizionamento (piano M3.e riconciliato, EQ, T-M3E-QR-01), che F5 usa senza un calcolo proprio (L3). L'oracle dei test (F2c) resta in aritmetica razionale, indipendente dal QR del prodotto e senza librerie esterne (punto 28).

**Backend.** ADR-07 riga 18 dice «la ricetta contiene `simd` ∈ {`auto`, `scalar`, `avx2`}, senza default implicito». Fatto: il job di import RAW ha un solo percorso e fissa il backend `cpu_scalar` nel nodo senza parametro `simd` (`src/core/raw_import_job.cpp:19` e `:39`); la tabella del dispatch di ADR-07 (righe 19-27) ha senso solo per un operatore con due percorsi. Opzioni: (a) backend `cpu_scalar` fisso nel nodo, come l'import RAW, e C-05 dichiara che il dispatch di ADR-07 non si applica (un solo percorso); (b) parametro `simd` obbligatorio con il solo valore `scalar` ammesso (`auto` e `avx2` → stop). **Raccomandazione della bozza: (a)**, che segue il precedente del codice e non introduce un parametro senza scelta; se il coordinatore legge la riga 18 come universale, (b).

**DECISA: backend con `simd` obbligatorio, coordinatore, punto 75** (le opzioni (a) e (b) sono superate; l'opzione C, Cholesky, e B, Eigen, lo erano già al punto 11). La ricetta contiene `simd` ∈ {`auto`, `scalar`, `avx2`} senza default (assente: stop `reg.param.simd`), con il **codice scalare comune ai due percorsi** di ADR-07, backend risolto nel nodo e verifica con `ASTRO_TEST_SIMD=avx2`, come B5 di M3.b, L5 di M3.c e L14 di M3.e (punto 71). ADR-07 resta intatto: l'import RAW fissa `cpu_scalar` perché è un nodo di I/O, non un operatore.

---

## L13. PUB-REG-01: acquisizione e misura sul dato reale

**Domanda.** Chi acquisisce PUB-REG-01 e che cosa misura M3.f su di esso?

**Fatti.**
- `docs/datasets/PUB-REG-01.md`: «Stato: DA ACQUISIRE»; 15 light da 150 s R#642 di NGC 2808, 21 bias, 12 flat; nessun dark; hash da scrivere all'acquisizione; canale di download non provato; campo affollato. D-08 riga 27: usato da e, f, g, h, s.
- `plans/M3.md` riga 129: senza PUB-REG-01 il gate di f resta aperto, con g…s a cascata.
- ADR-09.b §b.3 classe R: sul dato pubblico sono criteri di gate solo B ed E senza verità; senza riferimento indipendente l'accuratezza è classe C.

**Opzioni.**
- A. L'acquisizione (passo meccanico, Haiku, con hash nel record e review del record) si fa nel lavoro di M3.e, primo utente; M3.f usa la catena calibrazione (bias e flat, M3.c) → detection (M3.e) → registrazione. Criteri di gate di T-M3F-REAL-01: determinismo, bit-identità a riapertura, report completo, nessun artefatto per un frame fermato. Caratterizzazione C: residui, inlier, modello scelto, chiusura `T_13` contro `T_23 ∘ T_12`.
- B. Chiusura come criterio S con la covarianza dei parametri.

**Raccomandazione della bozza: A.** B presuppone un modello di rumore verificato sul dato reale, che non c'è.

**`saturation_adu` (deciso dal coordinatore, punti 61 (a) e 64).** `saturation_adu` = 65535 nelle unità del file (BITPIX 16, `BZERO` 32768, `BSCALE` 1), valore documentato del rivelatore EFOSC2 CCD#40, con la fonte nel record `docs/datasets/PUB-REG-01.md`; F10 lo dichiara nella ricetta della `.b` e verifica «saturazione valutata» come primo controllo di T-M3F-REAL-01.

**Acquisizione decisa dal coordinatore (punto 13): chiusa.** PUB-REG-01 è ACQUISITO l'11/11/2026 (48 file ESO EFOSC2 in `data/public/eso-092.D-0449A/`, record `docs/datasets/PUB-REG-01.md` nel checkout principale, in attesa di commit). Nessuna unità di acquisizione nel piano; il rilievo MED della review sull'unità mancante è superato da questa decisione. I fatti sopra, presi dal record DA ACQUISIRE, sono superati da quelli del record acquisito:
- 15 light da 150 s R#642, 1030×1030, binning 2×2, WCS TAN nelle card (0,2408″/pixel), tre puntamenti da cinque frame con dithering di circa 3″; 11 bias della sera e 10 del mattino; 6 flat a cupola e 6 di cielo R#642; nessun dark;
- i 10 bias del mattino sono di un altro programma (`59.A-9002(A)`) con lettura `normL`, gain 0,93 e RON 7,20, mentre light, flat e bias della sera usano `fastL`, 0,91, 7,80: la scelta dei bias la fa l'analisi G-CAL;
- gli hash identificano la copia acquisita, non il `dp_id` (l'archivio riscrive un commento dell'header a ogni download): i test usano la copia locale e non riscaricano;
- l'archivio consegna `.fits.Z` (compress Unix); i FITS decompressi stanno in `data/public/eso-092.D-0449A/fits/` (48 file, creati una volta all'acquisizione, SHA-256 nel record accanto a quelli dei file consegnati, record riga 43; deciso dal coordinatore, punto 24): i test leggono quelli e ne verificano lo SHA-256, nessuna decompressione nei test né nel prodotto, nessuno strumento di sistema.

**Cosa misura il dato reale** (deciso al punto 75, sotto). Raccomandazione A invariata per i criteri (B ed E di gate, C di caratterizzazione), con in più il confronto C della traslazione stimata con lo scarto di puntamento degli header (indicazione, non verità). Decisa prima di F0b, non prima di F10 come diceva la bozza, perché la classe R di PUB-REG-01 entra nel campo 9 di C-05. La preparazione dei file non è più una questione: i FITS decompressi sono in `fits/` con SHA-256 nel record (punto 24), F10 li legge e li verifica; nessun passo di decompressione e nessuno strumento da scegliere.

**DECISA: A più un criterio B, coordinatore, punto 75** (B, chiusura come criterio S con la covarianza, superata). Oltre ai criteri B ed E di gate e alla caratterizzazione C di residui, inlier, modello scelto, chiusura `T_13` contro `T_23 ∘ T_12` e traslazione contro lo scarto di puntamento degli header (indicazione, non verità; la conversione di `CRPIX` da base 1 a base 0 la scrive il test), **ogni light di PUB-REG-01 ha la sua registrazione pubblicata** rispetto al riferimento di L8. Uno stop tipizzato (ambiguo, pochi match, mal condizionato) non fa passare T-M3F-REAL-01 e lascia aperto il gate M3.f, senza allentare nulla (come i punti 51 a e 62 d); il controllo «nessun artefatto per un frame fermato» resta un controllo B del comportamento, non un esito accettabile del test. Motivo: una registrazione fermata ferma la pila, e la pila di PUB-REG-01 è il dato profondo del Gate M3.

---

## L14. Codice delle funzioni pure prima del Gate M3.e

**Domanda.** F3, F4 e F5 (funzioni pure su liste in memoria, senza leggere artefatti di M3.e) possono partire prima del Gate M3.e?

**Fatti.** D.6: `M3.f requires_all M3.e` (riga 4245). Le bozze di M3.b e M3.c non avviano codice di prodotto prima del gate della slice precedente; solo testo e test. F3…F5 dipendono dai campi della lista (L1) per il tipo d'ingresso, non dal codice di M3.e.

**Opzioni.**
- A. Nessun codice di prodotto prima del Gate M3.e; prima solo F0a, F0b, F1, F2a, F2b e i test rossi.
- B. F3…F5 subito dopo F0b, con il rischio di riscrivere il tipo d'ingresso se C-04 cambia i campi.

**Raccomandazione: A**, come nelle slice precedenti: l'arco del registro fra le consegne resta rispettato e il rischio di rifacimento sparisce. Il lavoro anticipabile (contratto, protocollo, fixture, test rossi) copre già la parte lunga.

**DECISA: A, coordinatore, punto 10, con i punti 18, 34 e 47 a** (già decisa prima del punto 75; B superata). Nessuna unità di codice di M3.f si fonde prima del ff del Gate M3.e; documenti, protocolli, fixture e test rossi possono partire prima. Il codice di M3.f dipende anche dal codice di M3.e (formato `json`, punto 14; modulo del QR, punto 11), non solo dai campi della lista.

**Riconciliazione delle interfacce (punti 18, 34 e 47 a).** Letti per unità: F3 non chiama codice delle slice precedenti (tipi propri in `registration.hpp`, nessuna lettura della lista né del QR) e si fonde dopo F0b, F2c e la propria review senza attendere il Gate M3.e; F5 (`EQ`), F4 (chiama F5), F6 e F7 (`E4j`) aspettano il ff del Gate M3.e. Il rischio di rifacimento citato nella raccomandazione non tocca F3: un cambio dei campi di C-04 cambia solo la conversione verso i tipi di `registration.hpp` (F6, F7). I test rossi restano nel ramo della loro unità fino al codice (punto 34); il Gate M3.f si chiude solo dopo il Gate M3.e.

---

## Review del piano

- Giro 1: FAIL, 6 MED (13 LOW). Artefatto `.omc/artifacts/ask/review-M3f-plan-round1-claude-20261111-1546.md`.
- Giro 2: FAIL, 5 MED (9 LOW). Artefatto `.omc/artifacts/ask/review-M3f-plan-round2-claude-20261111.md`.
- Arbitraggio del coordinatore: MED del giro 2 accolti e corretti, nessun terzo giro; i contratti si rivedono nella loro unità.

---

## Riconciliazione delle interfacce

Riconciliazione con `docs/decisions/M3-interfacce.md` (punti 1-57) e con le sezioni delle interfacce delle altre bozze; i piani di M3.r e M3.s letti e citati solo per sezione (consumano l'artefatto e il report già offerti in §3, «Offerte a M3.r e M3.s»). Nessuna scelta del piano è stata riaperta, nessuna unità aggiunta o tolta.

Punti applicati (modifiche):
- Punto 47 (a), con 10 e 18: F3 non chiama codice delle slice precedenti e si fonde dopo F0b e F2c senza attendere il Gate M3.e; F5, F4, F6, F7 dopo il ff del Gate M3.e. Ordine e fasi aggiornati (F3 in fase 0, F5 sola in fase 1). Piano §2, §6 (ordine, tabella delle fasi), F3, F5, §10 L14, §12 punto 8, §14, §17; L14 qui.
- Punto 34: i test rossi restano nel ramo della loro unità fino al codice. Piano §2, §6 (tabella), F3, §12 punto 8; L14 qui.
- Punti 9 e 32: gate con i due comandi `trace.py check` espliciti (`build/dev` + `tmp/dev-full-junit.xml`, `build/release` + `tmp/release-junit.xml`), uscita 0 e «0 non coperti»; `--step trace` informativo (sostituisce il comando unico con due junit). Piano §4, §9, §12 punto 7, §16.
- Punto 11 con l'offerta di `EQ` del piano M3.e riconciliato: `R`, permutazione, rango e `κ_1(R)` da `EQ` per il condizionamento di F5, nessun calcolo proprio; `κ_max` di L3 su `κ_1(R)`. Piano §2, §3 (codice condiviso), F5, §8 T-M3F-FIT-01, §10 L3 e L12; L3 e L12 qui.
- Punto 28: oracle di F2c indipendente dal QR del prodotto, nessuna libreria esterna nei test. Piano F2c, §8 T-M3F-FIT-01, §10 L12; L12 qui.
- Punti 36 e 45: emendamenti ad ADR-06, ADR-09.b, ADR-05, matrice e voce in `job_types.cpp` dal testo lasciato da M3.c, M3.d, M3.e (catena `prereqs M3.f`: a…e); M3.g e seguenti dopo. Piano §2, F0a.
- Punto 52: lettore F6 riusato da G11 di M3.g senza lettore proprio (accolto nel piano M3.g riconciliato). Piano §3 (lettore), F6.
- Punto 10: parallelismo fra unità secondo la regola del carico (tolto «al massimo quattro unità attive»). Piano §6, §15.
- Citazioni: `tmp/decisioni-interfacce-M3.md` sostituito da `docs/decisions/M3-interfacce.md`; rimandi ai piani M3.e e M3.g per numero di riga sostituiti con sezione e unità; tolta la data dalla riga del dato reale.
- Già applicati dalla bozza e verificati senza modifiche: 4, 5, 7, 8, 13, 14, 24, 26 (forma della covarianza, nessun campo di stato, nomi `EQ` ed `E4j`). Non toccano M3.f: 1-3, 6, 12 (nessun catalogo), 15-23, 25, 27, 29-31, 33, 35, 37-44, 46 (M3.f non legge né scrive WCS), 48-51, 53-57.
- L4: le due scelte «da decidere prima dell'unità del contratto» (modello del ciclo; forma per realizzazione dei criteri S) le chiude il punto 75: (i) e (b), la seconda con `η` dentro il bilancio.

- Punto 61 (c): `syn_warp_oracle.hpp` resta di M3.f (F2c); l'oracle di G3b di M3.g si chiama `syn_warp_scene_oracle.hpp`. Piano F2c.
- Punto 61 (d): F2b scrive accanto a ogni immagine il report della `.b` con la funzione di serializzazione di C6 di M3.c; F9 lo passa al job di M3.e. F2b dipende da C6 (dopo il ff del Gate M3.c, punto 63 (a)); piano F2b, F9, ordine e fasi di §6.
- Punti 61 (a) e 64: `saturation_adu` = 65535 per PUB-REG-01, primo controllo di F10. Piano F10, §8.
- Punto 63 (d): F10 legge `data/public` col supporto di S2c di M3.s, se già fuso. Piano F10.
- Lacune che bloccano altre slice: nessuna, tutte decise; F0b blocca le unità di M3.g che leggono C-05 (G11 e le fixture G3a), che restano dopo il contratto.

Richieste di M3.f ad altre slice, ora soddisfatte nei loro piani riconciliati:
- M3.e: geometria con `roi`, filtro, binning nei metadati di `astro.stars.v1`; flag `overlapped` e `fit_failed`; scoring per frame offerto a M3.f (L1, L8, L9). Piano §3 (attese da M3.e), §10; L1, L8, L9 qui.
- M3.g: covarianza letta nella forma dichiarata, nessun campo di stato, lettore F6 riusato (punti 26 e 52).

Richieste di altre slice accolte:
- M3.g (G3a, «Interfacce», Da M3.f): tipo della trasformazione vera di `FIX-SYN-WARP-01` riusabile nelle sue fixture, in `tests/fixtures/syn_warp.hpp` (F2a, solo codice di test), con test in `test_syn_warp.cpp`. Piano §3, F2a.
- M3.q (Q13, §13 riga «M3.f»): funzione pura `register_star_lists` di F6 per il resampling dei frame SDSS g, r, i; la compatibilità per filtro di L9 resta nel preflight di F7, il chiamante diretto dichiara l'accoppiamento fra filtri. Piano §3 (offerte a M3.q), F6; L9 qui.
- M3.r, M3.s (§ delle interfacce): artefatto `astro.registration.v1`, report con residui e stop `reg.*`: già offerti, nessuna modifica.

Richiesta di M3.f a M3.g (G0a, G11): il consumatore dell'artefatto `astro.registration.v1` applica `T∘F` quando `parity = mirrored` e si ferma se il campo `parity` manca; la registra il coordinatore nelle decisioni sulle interfacce.

Richieste non accolte: nessuna. Residui, match e supporto del fit stanno nel report e non nell'artefatto; M3.g lo dice già (G11 non li legge).

---

## Decisioni del punto 75 e unità F0a

Il punto 75 di `docs/decisions/M3-interfacce.md` decide le lacune di M3.f secondo le raccomandazioni di questo file, con le precisazioni riportate nelle righe «DECISA» e tre cambi: L4 (forma (b) con soglia a `α/(2m)` e `η = α/(2m)`, `c = 83` a `b_max = 3/1000`, che col protocollo F1 diventa `c` = 84 perché la soglia comprende anche `π_u`, `α_ad`, `π_s` di C-05 §9.3 (punto 109 h), 6600 realizzazioni di sviluppo per campo con `P = 10`), L12 (`simd` obbligatorio con codice scalare comune ai due percorsi), L13 (criterio B: ogni light di PUB-REG-01 ha la registrazione pubblicata). L2, L11, L14 erano già decise.

L'unità F0a scrive: queste righe; gli emendamenti di solo testo di ADR-09.b (riga f e riga C-05 di §b.4), ADR-05 (riga `seed`), ADR-06 («Estensione M3.f: piano del job della registrazione») e della riga 106 di `plans/M3.md`; la riga T-REG-02 e le righe degli ID nuovi in `docs/test-matrix.md`; lo scheletro di `tests/trace/M3f.tsv`; lo script dei conti `tools/m3f_conti.py`. Il punto 65 (a) è applicato: per le tabelle ordinate dei testi condivisi (ADR-06 compreso) la catena comprende M3.e e M3.f (punto 45), quindi G0a di M3.g e H0 di M3.h partono dal testo lasciato da F0a (e da F0b per gli emendamenti che esso aggiunge).

## Lacune del protocollo F1

Lacune dell'autore del protocollo `docs/evidence/M3f-protocollo.md`, con le opzioni considerate e la raccomandazione; tutte decise dal coordinatore nella forma raccomandata (punto 109 di `docs/decisions/M3-interfacce.md`, lettere a…h). Il protocollo le applica e le elenca in §16.

- **N1. «Campo» di `U_3` con due varianti `κ²`.** C-05 §9.3 vuole `U_3` per variante e `b` massimo su varianti e campi, mentre il punto 88 fissa `U_3` per campo a `η/(2P)` con `P` = 10. Opzioni: (a) campo = (design, `κ²`), `P` = 10 varianti, numeri del punto 88 invariati; (b) 10 design × 2 varianti, livello `η_v/(2P)` e realizzazioni di sviluppo doppie, con `P` diverso dal punto 88. Raccomandata e decisa (a) (109 a).
- **N2. MOD-01 senza potenza con una sola statistica.** Con le realizzazioni corrette e le distorte nella stessa soglia, un'alternativa che tocca una sola parte si diluisce nell'altra. Opzioni: (a) due conteggi a `α/(4m)` dentro MOD-01, `m` e `η` invariati; (b) due statistiche nella famiglia, `m` = 7, con tutte le soglie e `η` da rifare; (c) binomiale di Poisson con bound per realizzazione, che devia di più da C-05. Raccomandata e decisa (a) (109 b).
- **N3. MOD-01, realizzazioni distorte: bound senza termine di selezione.** `β_D` (chi quadro non centrale) vale su `S*`; fuori da `E` serve il termine `b` del campo distorto, con `E1` corretto per lo scarto sistematico; con `κ² = s2_max` rilevazione ed `E1_D` non stanno insieme. Raccomandato e deciso: `p_r ≤ β_D + b`, `U_3` misurato anche sul campo distorto, sola variante `κ²` = 1 (109 c).
- **N4. IMG-01: alternativa non rilevabile.** Una sottostima comune delle covarianze dei centroidi non cambia `C = s²(AᵀWA)⁻¹` né `F_r`. Opzioni: (a) alternativa sulla `C` pubblicata; (b) sottostima non comune (per esempio sulle sole stelle deboli), senza distribuzione chiusa. Raccomandata e decisa (a) (109 d); il limite che ne segue sta in C-05 §14.
- **N5. Riferimento esatto contro la validità della lista.** `Σ_ref = 0` è vietato da C-05 §2.1 punto 2. Opzioni: (a) `centroid_cov = 2⁻¹⁰⁰·I` con identità in f64 di `Σ_eff`; (b) `Σ_ref` piccolo ma visibile in f64, con cui i criteri S non sarebbero più esatti. Raccomandata e decisa (a) (109 e).
- **N6. Design comuni a sviluppo e gate.** `U_3` per campo deve maggiorare la probabilità sui campi del gate, quindi sviluppo e gate condividono i design e differiscono per rumore e seed del prodotto. Opzione scartata: design del gate diversi, che renderebbero `U_3` inutilizzabile (servirebbe l'argomento di Hoeffding, scartato in L4). Raccomandato e deciso: design comuni, divergenza dalla lettera di C-05 §13.15 dichiarata nel protocollo (109 f).
- **N7. `U_A,max`, livello e seguito della misura di `ε_h`.** C-05 non fissava un bilancio per `U_A` né livello e conseguenza della misura di `ε_h`. Raccomandato e deciso: `U_A,max` = 3/1000 con la regola delle versioni di `U_3`; un FAIL di `ε_h` ferma F8 e il seguito è una decisione del coordinatore su C-05 (109 g). Il livello dei limiti segue la contabilità del protocollo, §8: i limiti di `U_A` e quelli di `ε_h` si dividono `η_v` a metà.
- **Soglia di REC-01.** Il criterio di C-05 §9.3 contiene `π_u`, `α_ad`, `π_s` oltre a `π₀` e `b`: la soglia del protocollo li comprende (109 h).
