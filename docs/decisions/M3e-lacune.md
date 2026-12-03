# Lacune di M3.e: domande aperte per il coordinatore

Stato: tutte le lacune sono **decise dal coordinatore**. L1, L11 (formato e coordinate), L16, L17 e la statistica di L5 con le decisioni sulle interfacce fra le slice di M3 («DI-M3 punto N», `docs/decisions/M3-interfacce.md` del checkout principale, punti 1-74); di L7 l'informazione «saturazione valutata» la espone M3.c (punto 15); le altre (L2…L14, L18, con la conseguenza e l'effetto sul gate di L5) al punto 71 della stessa raccolta, secondo le raccomandazioni scritte sotto, e registrate nell'unità E0a; L15 rettificata al punto 74 d (opzione B); limite dei candidati, limite del formato `json` e codici del lettore al punto 73. DI-M3 punti 23 e 27 applicati a L1 e L5 (misure sulla pila a M3.h; funzioni pure con la covarianza dei pixel come argomento). Dopo la review del giro 2: L5 con la statistica e la distribuzione nulla calcolabili nel prodotto (raccomandazione N1), L4 con lo spostamento del fondo (raccomandazione condizionata), L8 e L18 con i criteri resi espliciti. Fatti, opzioni e raccomandazioni restano scritti sotto; ogni lacuna porta la riga «DECISA». Nessuna richiede l'utente: non toccano GUI, licenze irreversibili, costi o credenziali.

Fonti dei fatti: `ASTRO_POSTPROCESSING_PLAN_v2.2.1.md` (§8.15, §10.5 C-04, §10.16 C-15, §11.11, §13.2, registro dell'appendice D); `docs/contracts/ADR-09-algoritmi.md`, `ADR-03-pixel-maschere.md`, `ADR-17-varianza.md`, `ADR-07-cpu-simd.md`, `BASE-confini.md`; `docs/decisions/M3b-lacune.md`; `docs/licenses.md`; codice letto con `codegraph` e `grep` sul checkout principale, albero `2f4d34e`. Ricerca di testo normativo sui temi delle lacune: `grep -rn "G-NOISE-L\|G-PSF\|F-REG-01\|C-04\|M3\.e"` e `grep -rni "scoring\|punteggio\|HFD\|eccentric\|lista stelle\|cosmic"` su `docs/contracts/` e `docs/decisions/`: solo ADR-09.b §b.1, §b.2 (famiglia e), §b.4 (riga C-04), §b.9 e F-IO-03 (punteggio dell'Advisor, altro tema).

---

## L1. Dominio d'ingresso e portata della varianza

**Stato: DECISO DAL COORDINATORE** (DI-M3 punto 7): A. «Il dominio di C-04 (M3.e) sono i light calibrati `independent`»; M3.p risolve sul light calibrato di riferimento. La raccomandazione della prima bozza (B) è superata: oltre alla decisione, i fatti nuovi sotto mostrano che B copriva solo il fit su RGB da debayer, non i consumatori reali.

**Domanda.** Su quali immagini lavora M3.e, in particolare un'immagine con `variance_scope = marginal` (RGB da debayer, pila)?

**Fatti.**
- ADR-09.b §b.2 riga e: fit ai minimi quadrati pesati «con il rumore dal piano di varianza» e incertezze dalla covarianza del fit; il riferimento della tolleranza è il limite di Cramér–Rao, che con rumore gaussiano indipendente coincide con l'efficienza dei minimi quadrati pesati.
- ADR-03.b §b.4: «un operatore che assume l'indipendenza fra campioni non accetta un ingresso `marginal` … ogni somma o media su più pixel che dichiari un'incertezza». ADR-17.b §b.8: «Somma o media su più pixel con incertezza dichiarata (apertura, fondo, rumore per scala): sì, con riferimento», pullback di §b.4; senza riferimento `unsupported`, `var.marginal_input`. Qualunque immagine `marginal` letta da file, mono o a colori (per esempio una pila importata), non ha riferimento.
- Il debayer produce sempre `marginal` (ADR-03.b §b.4); il resampling e lo stack anche (ADR-17.b §b.5, §b.6). F-REG-01 non richiede F-CAL-08 (righe 3740-3742): mono e CFA calibrati (`independent`) bastano per detection, centroidi e scoring dei frame.
- Consumatori reali su immagini impilate, registrate e ricampionate (`marginal`): M3.n (fit sull'antenato lineare, F-POST-12.a.1), M3.o (G-PSF e G-NOISE-L, F-POST-10.a.1), M3.l (G-NOISE-L, F-POST-09.a.1), M3.k (G-NOISE-L per G-NOISE-NL, riga 4377), M3.j (lista sulla pila, bozza `m3j-plan` L12). M3.p era fra questi nella sua bozza (`M3p-lacune.md`, L8, «tipicamente lo stack»), ma DI-M3 punto 7 lo porta sul light calibrato di riferimento. DI-M3 punto 23 assegna le misure sulla pila a M3.h (H7c, H7d, job `stack.stars`), che riusa le funzioni pure di M3.e con la covarianza dei pixel come argomento (punto 27); i consumatori dipendono da M3.h e non rifanno il fit.
- Il tipo «riga» lo crea M3.d con le righe del debayer; composizione e pullback generico sono di M3.g (G7) (DI-M3 punto 3). M3.g viene dopo M3.e nella catena: con DI-M3 punto 10, un'unità di M3.e che usasse il pullback generico non si fonderebbe prima del Gate M3.g.
- Su ingresso `marginal` la detection (varianza del filtrato dalle righe del kernel e dal piano, che presume l'indipendenza) e G-NOISE-L (residui standardizzati che presumono l'indipendenza) cambiano formulazione, non solo il fit.

**Opzioni**, con la copertura di detection (D), fit (F), G-NOISE-L (N), G-PSF (P) su `marginal`:
- A. Solo ingressi `independent` (mono e CFA calibrati); ogni `marginal` → `var.marginal_input`. Copre: niente su `marginal`. Misure sulla pila: rinvio unico a M3.h (H7c, H7d, H9s; DI-M3 punti 23 e 27), verificato da T-M3H-STC-01, SBG-01, SNL-01, SFT-01, SPSF-01, SLST-01 (ID della bozza di M3.h); M3.n, M3.o, M3.l, M3.k, M3.j ne consumano l'uscita.
- B. Come A, più fit su RGB da debayer con le righe di M3.d (unità E8g della prima bozza). Copre: F solo su RGB da debayer; non D, N, P, né le pile. Consumatori scoperti: tutti quelli di A.
- C. Pullback generico per righe composte (ADR-17.b §b.4-§b.6) provato in M3.e sul debayer ed esteso da M3.g e M3.h quando espongono le righe. Copre: D, F, N, P su `marginal` con riferimento. Ma la composizione è di M3.g (DI-M3 punto 3) e M3.g segue M3.e: il codice di M3.e aspetterebbe il Gate M3.g (DI-M3 punto 10), quindi non è realizzabile nell'ordine del registro.
- D. `marginal` con pesi diagonali e `variance.fixed_weight_approximation`. Incertezze sbagliate di una quantità non misurata; ADR-03.b §b.3 chiede di misurare un'approssimazione prima di ammetterla in P0.

**Decisione: A** (DI-M3 punto 7). E8g è tolta dal piano; i rinvii stanno in `plans/M3e.md` §12. La divergenza con DI-M3 punto 3 («M3.e (E8g)» fra i consumatori della riga) è risolta da DI-M3 punto 23 (deciso dal coordinatore): il consumatore è M3.h (`plans/M3e.md` §7.1, divergenza 1).

---

## L2. Percorso CFA dichiarato

**Domanda.** Come si rilevano e si misurano le stelle su un light CFA calibrato, senza debayer?

**Fatti.**
- C-04 campo 2: «CFA trattato con il percorso dichiarato». Un profilo unico sul mosaico è sbagliato: i quattro canali hanno risposte diverse a una stella colorata.
- ADR-03: G1 e G2 sono canali distinti; con `independent` la somma di campioni distinti ha varianza esatta come somma delle varianze.
- PUB-CFA-01 (Seestar) è il solo CFA astronomico pubblico adottato; i RAW di M3.a servono solo per pattern e geometria (`plans/M3.md` riga 104).
- Bias cromatico del centroide nel superpixel (fatto nuovo, dalla review): il superpixel somma quattro campioni presi in posizioni diverse della cella; per una stella colorata i quattro canali hanno pesi diversi, quindi il baricentro dei pesi non coincide col centro della cella e il centroide si sposta in funzione del colore, fino a mezzo pixel del sensore per asse. Il modello «profilo integrato sul pixel» non descrive il superpixel: la risposta è una somma di quattro integrali su pixel distinti con pesi di canale ignoti. Il limite di Cramér–Rao del modello sbagliato non è un riferimento valido per centroide e FWHM.
- Sul sottoreticolo di un solo canale il modello è esatto (profilo integrato sul pixel del sensore, campionato alle posizioni note del canale): nessun bias cromatico del centroide; costo: un quarto dei campioni (metà per il verde, ma G1 e G2 sono canali distinti per ADR-03) e campionamento a passo 2.
- La detection non usa il modello del profilo: è una soglia sul filtrato con varianza esatta, e sul superpixel la varianza è esatta (somma di campioni `independent`) qualunque sia il colore.

**Opzioni.**
- A. Un canale dichiarato come sottoreticolo (passo 2) per detection, fit e metriche; coordinate riportate ai pixel nativi dell'immagine CFA dopo il crop con trasformazione esatta. Bias cromatico: nessuno. Detection su un quarto dei fotoni.
- B. Superpixel 2×2 per detection, fit e metriche: immagine mono a metà risoluzione con varianza `independent` esatta; coordinate riportate ai pixel nativi dopo il crop (centro della cella). Bias cromatico del centroide fino a mezzo pixel nativo, modello del fit non valido per stelle colorate: le prove P di centroide e FWHM non hanno riferimento.
- C. Solo dopo debayer: escluso da L1 (DI-M3 punto 7).
- D. Superpixel per la sola detection (tutti i fotoni, varianza esatta, nessun modello), fit e metriche sul sottoreticolo del canale dichiarato con modello esatto, coordinate e FWHM in pixel nativi dell'immagine CFA dopo il crop (DI-M3 punto 4; la FWHM viene dal fit sul sottoreticolo, già in pixel nativi; il fattore 2 vale solo per la posizione iniziale dal superpixel). Bias cromatico: nessuno nel fit; nella detection la posizione del picco sul superpixel serve solo da posizione iniziale del fit.

**Raccomandazione: D** (cambiata rispetto alla prima bozza, che raccomandava B: il bias cromatico rende B inadatto al fit). Dominio di validità in C-04 per il sottocampionamento: FWHM sul sottoreticolo sotto una soglia dichiarata → astensione `stars.undersampled`, non un altro metodo. Unità: E6c, con T-M3E-CFA-01, CFA-02 e le varianti CFA a stelle colorate di T-M3E-C04-03 e 04. A resta possibile come alternativa più semplice se il coordinatore preferisce un solo reticolo.

**DECISA: D, coordinatore, punto 71.** Superpixel 2×2 per la sola detection; fit e metriche sul sottoreticolo del canale dichiarato, con coordinate e FWHM in pixel nativi dell'immagine CFA dopo il crop. Sotto la soglia di FWHM sul sottoreticolo dichiarata in C-04 la stella si astiene con `stars.undersampled`; nessun altro metodo. Unità: E6c (T-M3E-CFA-01, CFA-02), varianti CFA di T-M3E-C04-03 e 04.

---

## L3. Kernel di detection e famiglia del profilo: forma del confronto

**Domanda.** Come si fa il confronto fra candidati che ADR-09.b §b.1 impone a C-04, e quali candidati entrano?

**Fatti.**
- ADR-09.b §b.1 («Regola per la scelta fra candidati»): per C-04 la scelta dipende da «crowding e SNR»; il contratto fissa prima metriche, soglie, fixture e criterio, confronta solo su fixture di sviluppo con seed disgiunti dal gate, registra il confronto e nomina un solo metodo P0. `docs/evidence/M3-entry-ADR09b.md` riga 15: la scelta del metodo di C-04 è fuori dall'ADR.
- §8.15: Gaussiana e Moffat possono avere la stessa FWHM e ali diverse; C-15 campo 9 e `plans/M3.md` riga 115 usano fixture Gaussiane e Moffat. La Moffat tende alla Gaussiana per `β → ∞`: con `β` limitato resta un bias di modello su stelle Gaussiane, da derivare.
- `AGENTS.md`, «Perimetro»: il codice degli spike sta isolato in `tmp/` e non si integra.

**Opzioni.**
- A. Confronto in due unità di soli test (E3a per il kernel, E3b per la famiglia): prototipi dei candidati in un bersaglio di test `tests/dev/` committato (riproducibile, non collegato a `libastrocore`; aggiunto al `CMakeLists.txt` della radice, file condiviso: `tests/CMakeLists.txt` non esiste), scritti da chi non scrive E6 ed E7a. Margini P preregistrati in E1 per ogni candidato, prima dei record dei confronti. Candidati: kernel Gaussiano di larghezza dichiarata e kernel a cappello; profilo Gaussiano ellittico e Moffat ellittica con `β` libero entro limiti dichiarati.
- B. Come A, con i prototipi in `tmp/` (spike, non committati); il record cita gli hash.
- C. Nessun confronto: C-04 sceglie a priori con una motivazione. Contrario a §b.1 per C-04.

**Raccomandazione: A** (invariata; il confronto è diviso in E3a ed E3b per dimensione). Il record del confronto resta verificabile nel repository e T-M3-ADR09-01 ne trova i commit. Il criterio raccomandato per la famiglia è l'errore su FWHM e parametri rispetto a Cramér–Rao su entrambe le classi di fixture, con il bias di modello derivato; per il kernel, completezza e falsi positivi a SNR fissato.

**DECISA: A, coordinatore, punto 71.** Confronto in due unità di soli test, E3a (kernel) ed E3b (famiglia), con i prototipi in `tests/dev/`; margini P preregistrati in E1 per ogni candidato prima dei record; il metodo si nomina in C-04 dopo i confronti. Candidati: kernel Gaussiano di larghezza dichiarata e kernel a cappello; profilo Gaussiano ellittico e Moffat ellittica con `β` libero entro limiti dichiarati.

---

## L4. Modello del fondo nella detection e nel fit

**Domanda.** Come entra il fondo nella detection, nel fit di ogni stella e nella PSF di G-PSF («fondo fissato»)? E come si escludono le sorgenti dalla stima del fondo e da G-NOISE-L, se le sorgenti le trova solo la detection, che usa il fondo?

**Fatti.**
- §8.15: ampiezza e fondo appartengono al modello dell'immagine; servono stima locale del fondo e normalizzazione. C-04 campo 3: fondo liscio come ipotesi; nebulosità estesa fuori dall'affidabilità.
- G-PSF «PSF lineare e fondo fissato» (riga 3565). C-15 campo 6: «`b_V` è fissato e stimato a monte, con la sua incertezza dichiarata e propagata; il fit congiunto di `b` e `x` è P1».
- ADR-09.b riga i (C-08) usa per il fondo una base fissa con campioni deterministici; C-08 è di M3.i, non disponibile qui.
- Dipendenza circolare (dalla review): la prima bozza stimava il fondo «fuori dalle sorgenti» prima della detection, che è l'unico passo che trova le sorgenti e usa a sua volta il fondo. Il meccanismo cambia la distribuzione sotto H0 di G-NOISE-L e quindi la potenza preregistrata in E1.
- La firma della funzione di fit (E7a) dipende da questa scelta: con A il fondo è un dato fisso del chiamante, con B un valore iniziale di un parametro libero.

**Opzioni sul modello.**
- A. Mappa del fondo a griglia con stimatore robusto dichiarato e interpolazione fissata, usata come fondo fisso sia nella detection sia nel fit e in G-PSF; incertezza della mappa propagata come termine dichiarato.
- B. Mappa come in A per la detection e per G-PSF; nel fit di ogni stella un fondo locale costante libero (parametro del modello), con Cramér–Rao calcolato per quel modello.
- C. Fondo libero ovunque, anche in G-PSF. Contrario a «fondo fissato» e a C-15 campo 6.

**Opzioni sul meccanismo di esclusione delle sorgenti.**
- M1. Passo unico: fondo con stimatore robusto senza maschera (per cella della griglia, con punto di rottura dichiarato: le sorgenti contano come contaminazione entro il punto di rottura) → detection → G-NOISE-L sui pixel fuori dalla maschera delle sorgenti rilevate, dilatata di un raggio dichiarato. Nessuna iterazione. Con la statistica di L5 (N1), centrata per cella, lo spostamento del fondo non entra al primo ordine in G-NOISE-L e la contaminazione da sorgenti sotto soglia è un limite del dominio con margine derivato (E2c la verifica). Una cella con contaminazione oltre il punto di rottura → fondo `not_evaluable` per quella cella, con motivo, non un altro stimatore. Spostamento atteso del fondo: senza maschera, anche entro il punto di rottura, la stima si sposta con la frazione `ε` di pixel della cella coperti da sorgenti (eccessi positivi); per la mediana e contaminazione lontana dal fondo `Δb ≈ σ·Φ⁻¹(1/(2(1 − ε)))`, al primo ordine `≈ 1,25·ε·σ` (σ del rumore del pixel), crescente con la densità di sorgenti; per lo stimatore che C-04 dichiara la formula si deriva in E0b e si verifica in E2c.
- M2. Due passi fissati: come M1, poi il fondo si ristima con la maschera delle sorgenti del primo passo e la detection si ripete una volta. Numero di passi fissato a due, nessun percorso alternativo. Fondo meno contaminato: con la maschera del primo passo `ε` scende alla frazione dei pixel di sorgenti non rilevate e delle ali oltre il raggio di dilatazione, e `Δb` scende nella stessa proporzione; costo: una seconda detection (il fit non si ripete). Con la statistica N1 di L5 la distribuzione nulla di G-NOISE-L non cambia fra M1 e M2 al primo ordine.
- M3. G-NOISE-L prima della detection con una statistica robusta alle sorgenti (per esempio su quantili dei residui). Nessuna maschera; potenza minore e distribuzione sotto H0 dipendente dalla densità di sorgenti.

**Effetto dello spostamento su G-PSF e su T-M3E-PSF-01.** G-PSF tiene il fondo fisso (C-15 campo 6): l'«incertezza dichiarata e propagata» copre l'errore casuale della mappa, non lo spostamento sistematico `Δb`, che con fondo fisso sottostima flusso e ali della PSF (errore di flusso dell'ordine di `−Δb` per pixel del supporto). Per T-M3E-PSF-01 contro Cramér–Rao lo spostamento alla densità massima del dominio di C-04 entra nel margine P preregistrato in E1; nel fit delle singole stelle con L4 = B il fondo locale libero lo assorbe.

**Raccomandazione: B con M1, condizionata** (cambiata dopo la review del giro 2: prima M1 senza condizioni). Il fondo locale libero riduce il bias da gradienti lenti nelle metriche del frame; G-PSF rispetta «fondo fissato» e consegna a M3.o una PSF coerente con il `b` che userà; costo: un secondo fit per le sole stelle della PSF. M1 rompe il ciclo senza iterazioni: E5 non usa la detection (G-NOISE-L riceve la maschera dal chiamante), la catena del nodo è fondo → detection → G-NOISE-L, e `inconsistent` ferma il nodo prima di ogni artefatto. Effetto sul piano: ordine di §5 e firme di E5 ed E7a già scritti per M1 e per L4 condizionata. Condizione: M1 resta se lo spostamento `Δb` derivato in E0b alla densità massima del dominio sta nel margine di T-M3E-PSF-01; altrimenti M2, che riduce `Δb` a parità di formulazione e cambia solo la catena di E9 (fondo → detection → fondo con la maschera → detection → G-NOISE-L) e la funzione del fondo di E5, che riceve la maschera dal chiamante.


**Vincolo deciso dal coordinatore (DI-M3 punto 29).** Il valore del fondo è offerto come funzione pura su ogni immagine lineare, `marginal` compresa, senza argomento di covarianza (lo usa M3.j per oggetto e sfondo): qualunque modello si scelga qui, lo stimatore del valore usa solo campioni e maschera d'invalidità; l'incertezza `wᵀCw` è una funzione separata con la covarianza come argomento (`plans/M3e.md` E5).

**DECISA: B con M1 condizionata, coordinatore, punto 71.** Mappa del fondo a griglia per la detection e per G-PSF; nel fit di ogni stella un fondo locale costante libero; meccanismo di esclusione M1 (fondo senza maschera, detection, G-NOISE-L fuori dalla maschera dilatata). Condizione, da verificare in E0b prima di scrivere C-04: lo spostamento `Δb` derivato alla densità massima del dominio sta nel margine di T-M3E-PSF-01; se non ci sta, vale M2 (due passi fissati), che cambia solo la catena di E9 e la funzione del fondo di E5, e non la formulazione. Vincolo del punto 29 invariato.

---

## L5. Contenuto di G-NOISE-L e sua conseguenza

**Stato: statistica e distribuzione nulla DECISE DAL COORDINATORE** (DI-M3 punto 31): stanno in C-04 (E0b) ed E5, nella forma N1 sotto (scala robusta dei residui standardizzati centrati per cella, distribuzione nulla calcolata nel prodotto, sorgenti non rilevate come limite del dominio con margine derivato); ogni slice che usa G-NOISE-L cita E5 e C-04, mai l'oracle E2c. Restano aperti la conseguenza (opzione A) e l'effetto sul gate ((i) o (ii)).

**Domanda.** Che cosa controlla G-NOISE-L e che cosa succede se fallisce?

**Fatti.**
- Registro: «Rumore lineare» (riga 3563), `requires_all` F-REG-01; attivato per F-POST-09.a.1 da P-NOISE-L e per F-POST-10.a.1 da P-DECONV (righe 4404, 4407); `G-NOISE-NL requires_all G-NOISE-L` (riga 4377, M3.k: il controllo NL si appoggia a G-NOISE-L; bozza `m3k-plan` IK10 chiede la funzione con esito e statistiche). §11.11 riga 1984: «la stima del rumore precede lo shrinkage»; «modello lineare → rumore per scala e gain».
- C-04 campo 2: SNR e metriche radiometriche solo «con modello di fondo e rumore adeguato».
- ADR-09.b riga e (C-04): «con il rumore dal piano di varianza». Analogo per il denoise, riga l (C-12): la soglia MAD stimata dagli stessi dati non è P0.
- Il piano della calibrazione usa `shot_estimator = observed_clamped` (ADR-17 riga 28): residui standardizzati con quel piano non seguono esattamente N(0,1) anche se il modello è giusto (L18).
- Nessun contratto lo definisce (ricerca in testa); il meccanismo di esclusione delle sorgenti è in L4.

**Opzioni.**
- A. Controllo di coerenza fra piano di varianza e dati: residui standardizzati sui pixel di fondo (fuori dalla maschera delle sorgenti data dal chiamante e dagli invalidi, secondo il meccanismo di L4) rispetto al modello di L4; statistica e distribuzione nulla fissate in C-04 nella forma N1 sotto, calcolabili nel prodotto (E2c le verifica in modo indipendente; il prodotto non usa nessuna quantità dell'oracle); esiti `consistent`, `inconsistent`, `not_evaluable` con motivo; criterio S con potenza contro un piano sbagliato di un fattore dichiarato. `inconsistent` ferma il nodo (la soglia della detection e i pesi del fit dipendono dal piano); `not_evaluable` toglie l'SNR con motivo e lascia le metriche geometriche. Funzione esportata per M3.k, M3.l e M3.o che restituisce: esito, statistiche (statistica del test, valore critico, numero di pixel di fondo, rapporto stimato fra varianza osservata e piano con intervallo) e riferimento del modello (chiave del piano di varianza e del fondo), quanto serve a G-NOISE-NL per condizionarsi sull'esito lineare.
- B. Stima empirica del rumore dal fondo pubblicata come rumore del frame. Contraria ad ADR-09.b riga e e alla regola «nessun fallback».
- C. Solo controllo binario di presenza e portata della varianza. Non verifica che il modello sia «adeguato».

**Statistica e distribuzione nulla** (rilievo MED del giro 2: la stesura precedente prendeva il valore critico dalla distribuzione di E2c, che è un oracle di test e dipende dalla popolazione di sorgenti sotto soglia, ignota su un frame reale).

Fatti: il prodotto non può usare l'oracle senza perdere l'indipendenza (E2c è scritto da un altro autore, `plans/M3e.md` §4); nel prodotto non c'è seed (`plans/M3e.md` §6); con M1 lo spostamento del fondo `Δb` (L4) è costante per cella al primo ordine; le sorgenti sotto soglia aggiungono solo eccessi positivi.

- N1. Scala robusta dei residui standardizzati `r_p = (x_p − b̂_p)/√v_p` sui pixel validi fuori dalla maschera dilatata, centrati per cella con la mediana di cella (lo spostamento del fondo, costante per cella, si cancella al primo ordine); statistica `T = σ̂_MAD(r)` sull'unione delle celle. Distribuzione nulla con pixel indipendenti N(0,1): asintoticamente normale con media 1 e varianza `≈ 1,36/n`; la correzione per la centratura di cella e per `n` finito si deriva in E0b, con un `n` minimo per cella e totale sotto cui l'esito è `not_evaluable` con motivo. Il prodotto la calcola da `n` e dalla partizione in celle, nient'altro. Sorgenti non rilevate: per una frazione `ε_u` di pixel usati con eccesso positivo, la distorsione al primo ordine di `σ̂_MAD` è al più `≈ 1,17·ε_u` in valore relativo (funzione d'influenza della MAD normalizzata, `1/(4·q·φ(q))` con `q = Φ⁻¹(3/4)`); C-04 dichiara il dominio `ε_u ≤ ε_max` come limite (la popolazione non si stima dal frame) e aggiunge al valore critico superiore il margine derivato `1,17·ε_max`; la potenza preregistrata in E1 vale con questo margine e dentro il dominio. `observed_clamped` (L18): al primo ordine l'errore dei pesi è pari in `r` e finisce nella centratura; il termine di secondo ordine si deriva in E0b ed E2c(4) lo verifica; se dipende dal gain della calibrazione e il gain non è leggibile dal nodo, diventa un limite del dominio.
- N2. Somma dei quadrati dei residui standardizzati contro `χ²_n`: distribuzione esatta con fondo noto, ma non robusta: il contributo delle sorgenti sotto soglia cresce col quadrato del loro flusso e lo spostamento del fondo entra come `n·Δb²/v`; nessun margine indipendente dalla popolazione.
- N3. Distribuzione nulla calcolata dal prodotto con un Monte Carlo interno: richiede un seed nel prodotto (escluso da `plans/M3e.md` §6) e duplica il ruolo dell'oracle.
- N4. Valore critico preso da E2c: escluso, il prodotto non usa quantità dell'oracle.

**Raccomandazione sulla statistica: N1.** Calcolabile dal piano, dalla maschera dilatata e dallo stimatore del fondo; robusta alla contaminazione dentro il dominio, con un margine scritto prima della misura; indipendente al primo ordine dallo spostamento del fondo di M1. E5 implementa la formula di C-04 (E0b); E2c(3) la ricava di nuovo con un Monte Carlo del calcolo completo su seed propri, anche con popolazioni sotto soglia fino a `ε_max`, e T-M3E-NOISE-01 confronta le due. Per la pila vale la stessa formula su un sottoinsieme a covarianza nulla verificata, che il chiamante passa con covarianza diagonale (opzione C di L17 di M3.h); con covarianza non diagonale vale la forma sbiancata sotto la `C` ricevuta, calcolata in E5 (deciso dal coordinatore, punto 53); con covarianza non diagonale sui pixel usati, o con ingresso `marginal` senza covarianza, l'esito è `not_evaluable` con motivo (DI-M3 punto 23).

**Effetto sul gate (criterio da fissare prima della misura).** Se G-NOISE-L è `inconsistent` su PUB-LFC-01 e ferma il nodo: (i) T-M3E-REAL-01 verifica che lo stop sia tipizzato e riproducibile e il punto 6 del gate resta aperto, il modello di rumore torna a M3.c; oppure (ii) lo stop vale come esito registrato e il gate passa. Raccomandazione: (i), perché §21.5 chiede che il metodo funzioni su frame reali pubblici e un piano incoerente rende invalide soglia e pesi.

**Raccomandazione: A con (i).** Rischio dichiarato: su dati reali il piano della calibrazione può non descrivere il dato (rumore correlato, H-IND di ADR-17.b §b.13); lo stop è allora un esito da registrare e riapre il modello in M3.c, non si aggira. Dominio: `independent` (L1); G-NOISE-L sulla pila lo calcola M3.h (H7c) con la funzione di E5 (deciso dal coordinatore, DI-M3 punti 23 e 27; `plans/M3e.md` §12). Raccomandazione cambiata solo nella statistica (N1, sopra); A con (i) resta.

**DECISA: statistica N1 (punto 31), conseguenza A, effetto sul gate (i), coordinatore, punto 71.** `inconsistent` ferma il nodo prima di ogni artefatto; `not_evaluable` toglie l'SNR con motivo e lascia le metriche geometriche. Effetto sul gate: se G-NOISE-L è `inconsistent` su PUB-LFC-01 e ferma il nodo, T-M3E-REAL-01 verifica che lo stop sia tipizzato e riproducibile, il punto 6 del gate resta aperto e il modello di rumore torna a M3.c (scritto in `plans/M3e.md` §9, punto 6, prima della misura).

---

## L6. Contenuto di G-PSF, artefatto PSF e variabilità sul campo

**Domanda.** Che cosa consegna G-PSF e quando è valida?

**Fatti.**
- Registro: «PSF lineare e fondo fissato» (riga 3565); attivato per F-POST-10.a.1 da P-DECONV (riga 4406). §11.11 riga 1986: «PSF e fondo precedono la soluzione»; fuori: «PSF variabile sul campo».
- C-15 campo 2: PSF normalizzata e centrata con supporto ed errore noti; «la PSF non si deriva dalla sola FWHM». §8.15: modello, parametri liberi, limiti e bontà del fit dichiarati; supporto e normalizzazione dichiarati.
- C-14 (M3.n): fit della PSF solo sull'antenato lineare con detection e fit di C-04 (ADR-09.b riga n).

**Opzioni.**
- A. Artefatto PSF del frame: famiglia, parametri con covarianza dal fit congiunto delle stelle selezionate (non sature, non marcate) con fondo fisso, normalizzazione a integrale unitario, supporto, χ² per grado di libertà, numero di stelle, controllo di variabilità per zone del campo con criterio S; esito `valid` o `invalid` con motivo (poche stelle, variabilità oltre il dominio, fondo non fissato, ingresso non lineare). M3.o si astiene con `invalid`.
- B. Solo il controllo (esito), senza artefatto: M3.o rifà il fit. Duplica C-04 in C-15.
- C. PSF come mediana dei parametri delle singole stelle. Senza covarianza propria; più debole come «PSF verificata».

**Raccomandazione: A.**

**DECISA: A, coordinatore, punto 71.** Artefatto PSF del frame con parametri e covarianza dal fit congiunto delle stelle selezionate a fondo fisso, normalizzazione, supporto, χ² per grado di libertà, numero di stelle, controllo di variabilità per zone del campo; esito `valid` o `invalid` con motivo. Sblocca O5, H7d e H9s di M3.h, N11 di M3.n, O9 di M3.o, Q8 di M3.q.

---

## L7. Stelle sature nella lista e saturazione non valutata

**Domanda.** Le stelle sature compaiono nella lista? E se la saturazione non è stata valutata?

**Fatti.**
- F-REG-01: «esclude le stelle sature dal fit». C-04 campo 7: saturazione esclusa dal fit.
- ADR-03: bit `saturated` (2); un pixel con un bit acceso ha campione e varianza NaN. La calibrazione accende il bit solo con `saturation_adu` dichiarato (`kernels_scalar.cpp:61`); senza, scrive l'avviso `saturation_not_evaluated` (`calibration.cpp:695`) e `saturation_declared = false` nel report (`:463`), non nell'immagine.
- Le stelle brillanti servono spesso al matching (M3.f), ma un centroide di una stella satura non ha il riferimento di Cramér–Rao.

**Opzioni.**
- A. Satura nella lista con flag `saturated`, nessun parametro di fit né metrica, centroide assente; M3.f usa solo le stelle misurate. Saturazione non valutata → stop `stars.saturation_not_evaluated` prima del calcolo.
- B. Come A, ma con un centroide dei pixel validi del bordo della zona satura, marcato come stima senza garanzia. È un secondo metodo di centroide: da contrattualizzare con soglia propria.
- C. Satura esclusa dalla lista.

**Raccomandazione: A.** L'informazione «saturazione valutata» la espone M3.c (deciso dal coordinatore, DI-M3 punto 15: unità del report e del ledger C6, dal `measure` o dalla provenance del nodo; un campo nuovo dell'immagine sarebbe una modifica di confine dichiarata in M3.c). M3.e non crea il campo e dichiara la dipendenza dal codice di M3.c (`plans/M3e.md` §3 punto 4, §7.1). Riconciliato: M3.c la espone nella voce «saturazione valutata» per ruolo del report della `.b`, artefatto dello stesso nodo dell'immagine calibrata (unità C6, T-M3C-SAT-01); il job di E10 la legge col formato `json` di E4j e il controllo di dominio di E4 la riceve come argomento.

**DECISA: A, coordinatore, punto 71.** La stella satura resta nella lista con il flag `saturated`, senza parametri di fit né metriche, centroide assente; saturazione non valutata → stop `stars.saturation_not_evaluated` prima del calcolo. L'informazione la espone M3.c (punto 15). Sblocca F3 e L1 di M3.f, PU6 di M3.p, O5 di M3.h.

---

## L8. Cosmici e falsi positivi compatti

**Domanda.** Come si trattano i cosmici su un frame singolo, che C-04 campo 7 vuole «mascherati»?

**Fatti.**
- Nessun nodo del registro rileva cosmici su un frame singolo; la rejection è dello stack (C-07, M3.h; D-08 riga 70, «Repliche con cosmici», slice h). F-CAL-04 (M3.c) marca hot e dead pixel stabili, non eventi.
- §13.2 famiglia 2: «hot pixel scambiato per cosmico» come confusione tipica.

**Opzioni.**
- A. Regola di rigetto in C-04: candidato con profilo più stretto della PSF di campionamento (limite inferiore su FWHM o indice di nitidezza fissati prima) → `rejected_compact`, contato nel report; i cosmici hanno un criterio proprio (T-M3E-C04-05: frazione rigettata da L8 e frazione di stelle vere rigettate, classe S), fuori da T-M3E-C04-02, che misura il solo rumore stazionario.
- B. Nessuna regola: cosmici dichiarati come limite, falsi positivi misurati e dichiarati.
- C. Operatore di rilevazione dei cosmici su frame singolo. Fuori dal registro; non P0.

**Raccomandazione: A.** Limite dichiarato: un cosmico esteso o una stella molto sottocampionata cadono dalla parte sbagliata; il dominio lo fissa C-04. Unità: la regola si applica in E6 sul candidato (in E9 dopo E7b se C-04 sceglie un criterio sulla FWHM del fit); fixture dei cosmici in E2a, frazioni attese in E2c.

**DECISA: A, coordinatore, punto 71.** Regola di rigetto dei compatti in C-04 (`rejected_compact`, contati nel report), criterio proprio dei cosmici in T-M3E-C04-05, fuori da T-M3E-C04-02. Unità: E6 (E9 se C-04 sceglie un criterio sulla FWHM del fit).

---

## L9. Zero o poche stelle

**Domanda.** Che cosa produce il nodo con zero stelle, e con meno stelle del minimo che lo scoring o G-PSF richiedono?

**Fatti.**
- C-04 campo 10: «Troppe poche stelle: nessuna soluzione, warning». `plans/M3.md` riga 105: «Maschera tutta invalida, nessuna stella → errore, non lista vuota». `AGENTS.md`: un errore non diventa una lista vuota.

**Opzioni.**
- A. Zero stelle misurate o maschera tutta invalida → stop tipizzato (`stars.none_detected`, `stars.no_valid_pixels`), nessun artefatto. Da 1 al minimo dichiarato: lista pubblicata, scoring assente con motivo `too_few_stars` e avviso, G-PSF `invalid`.
- B. Lista vuota con avviso. Contraria a `plans/M3.md` e alla regola.
- C. Stop anche sotto il minimo dello scoring. Toglie a M3.f frame con poche stelle utilizzabili.

**Raccomandazione: A.**

**DECISA: A, coordinatore, punto 71.** Zero stelle misurate o maschera tutta invalida → stop tipizzato (`stars.none_detected`, `stars.no_valid_pixels`), nessun artefatto; da una stella al minimo dichiarato lista pubblicata, scoring assente con motivo `too_few_stars` e avviso, G-PSF `invalid`. Sblocca O5 di M3.h e il §3 di M3.f.

---

## L10. Definizione dello scoring per frame

**Domanda.** Che cosa è lo «scoring per frame» di F-REG-01?

**Fatti.**
- F-REG-01 lo chiede senza definirlo. §13.2 famiglia 7 (riga 2053): FWHM, HFD, SNR, conteggio stelle, copertura, flag di evento; «per frame, non causale». §13.4 riga 2080: «Scoring F-REG-01 e inclusione F-STK-03».
- F-STK-03 (riga 1868): peso per frame «basato su qualità e rumore, con lo stesso stimando e senza doppio conteggio del rumore». ADR-09.b riga h: pesi fissati prima della combinazione.
- Consumatori: M3.h (pesi e inclusione; bozza `M3h.md` I4: artefatto JSON versionato, SNR fuori dal peso) e M3.f (proposta a priori del riferimento dallo score, bozza `M3f-lacune.md` L8 A).
- I flag di evento di §13.2 famiglia 7 (nuvole, satellite, trailing) non hanno un rilevatore nel registro né in un contratto; il trailing lieve si confonde col seeing (stessa riga, «confusioni tipiche»).

**Opzioni.**
- A. Vettore di metriche per frame con incertezze (FWHM mediana e dispersione, eccentricità mediana, conteggio stelle misurate, fondo e rumore del fondo dal piano, frazione di pixel validi) e un punteggio scalare definito in C-04 come funzione dichiarata delle sole metriche di nitidezza e forma, senza rumore; il rumore entra solo nei pesi di C-07. Nessuna normalizzazione rispetto al lotto.
- B. Punteggio che combina nitidezza e rumore. Rischio di doppio conteggio con C-07.
- C. Punteggio relativo al lotto (miglior frame = 1). Dipende dagli altri frame: il nodo non è più funzione del solo frame.

**Raccomandazione: A.** Il ranking e la scelta dei frame restano di M3.h. Flag di evento fuori da P0 con motivo dichiarato in C-04: nessun rilevatore definito; l'eccentricità mediana e il conteggio delle stelle sono pubblicati e il consumatore li legge, senza che M3.e li chiami «trailing» o «nuvole». Artefatto di scoring JSON versionato, letto da M3.f e M3.h.

**DECISA: A, coordinatore, punto 71.** Vettore di metriche per frame con incertezze e punteggio scalare definito in C-04 dalle sole metriche di nitidezza e forma, senza rumore; nessuna normalizzazione rispetto al lotto; flag di evento fuori da P0. Sblocca H6 di M3.h e L8 di M3.f.

---

## L11. Formato della lista stelle e convenzione delle coordinate

**Stato: DECISO DAL COORDINATORE** per formato e coordinate: JSON canonico `astro.stars.v1` (DI-M3 punto 8); base 0, centro del pixel sulle coordinate intere, in tutti gli artefatti; conversione a base 1 solo dove si scrive o legge un WCS FITS (M3.g, ADR-10) (DI-M3 punto 4). Coincide con l'opzione A. Resta per E0b l'elenco dei campi, allineato con M3.f e M3.p (sotto).

**Domanda.** In che formato si pubblicano lista stelle e PSF, e con quale origine delle coordinate?

**Fatti.**
- Gli artefatti dei nodi includono già JSON e testo accanto al FITS (`calibration_job.cpp:321`, `master.cpp:2676`); il JSON canonico ha `number` f64 finito (`json.hpp:23`, `ecmascript_number`).
- C-05 campo 2: «liste di stelle in coordinate pixel»; C-04 campo 7: «la maschera non si perde nel passaggio alla registrazione».
- FITS usa coordinate con origine 1 al centro del primo pixel; il codice usa indici da 0.

**Opzioni.**
- A. JSON canonico con numeri f64 nella forma di `ecmascript_number` (rilettura esatta), schema versionato, coordinate da 0 con il centro del pixel `(i, j)` in `(i, j)`, dichiarate nel contratto e nel file; digest dell'immagine e chiave del nodo per non perdere il legame con maschera e varianza.
- B. FITS BINTABLE: richiede scrittura e lettura di tabelle, oggi assenti dal lettore FITS del progetto (confine condiviso).
- C. Testo tabellare. Nessuno schema verificabile.

**Raccomandazione: A** (decisa). La conversione alle coordinate FITS è di M3.s (export) e del WCS (ADR-10).

**Campi (aperti, per E0b), allineati con M3.f (`M3f.md` §3, «Attese da M3.e», L2 A) e M3.p (`M3p-lacune.md`, L8).** Sistema di riferimento: l'immagine così come entra nella detection, dopo il crop dichiarato, cioè coordinate locali della `roi` (la prima bozza diceva «pixel del sensore»: vale solo per il riporto del percorso CFA dal superpixel o dal sottoreticolo, L2). Metadati: geometria del frame (larghezza, altezza, `roi` del crop), filtro, binning, digest dell'immagine e chiave del nodo, parametri della detection, convenzione delle coordinate, versione dello schema. Per stella: identificativo stabile, `x`, `y`, covarianza 2×2 del centroide, flusso e incertezza, FWHM sugli assi, angolo, eccentricità, SNR o motivo dell'assenza (DI-M3 punto 7), flag `saturated`, `edge`, `overlapped`, `fit_failed` con motivo; la stella con fit non convergente resta nella lista senza parametri. La lettura come ingresso di un job passa dal formato `json` del confine degli input (L17).

**DECISA: A, coordinatore, punto 71** (formato e coordinate già decisi dai punti 4 e 8). L'elenco dei campi sopra è quello che E0b scrive in C-04. Sblocca F7 di M3.f, PU5 e PU6 di M3.p, Q5 di M3.q, J6a di M3.j.

---

## L12. Insiemi `measure_acceptance`

**Domanda.** Quali codici di limitazione accetta ciascuna misura di C-04?

**Fatti.**
- ADR-03.b §b.13: l'insieme accettato lo dichiara il contratto di ciascuna misura; `require_measure_ready` ferma con `measure.limit_blocked`. §b.14, «Regole»: le misure applicano `linear_ancestor_required`, poi `require_measure_ready`.
- C-04 campo 2: la detection per registrazione non richiede tutti i master; SNR e metriche radiometriche solo con modello adeguato. §13.2 famiglia 3: dato «anche parzialmente calibrato o senza master, con limiti per metrica».

**Opzioni.**
- A. Due insiemi. Geometrico (detection, centroide, FWHM, HFD, eccentricità, scoring): accetta `calib.omitted.*`, `calib.offset.*`, `calib.assumption.*`; blocca `history.unknown`, `variance.absent`, `variance.scope_unknown`, `variance.marginal`, `variance.fixed_weight_approximation` e `samples.interpolated` (gli ultimi due esistono, `image.hpp:320`, e vengono da debayer e stack: fuori dal dominio con L1 = A, DI-M3 punto 7). Radiometrico (SNR, flusso pubblicato come misura): blocca in più `calib.omitted.flat_division`, `calib.omitted.dark_subtraction`, `calib.offset.unknown`. I codici esatti li fissa C-04.
- B. Un solo insieme per tutte le metriche: o troppo stretto per la registrazione, o troppo largo per l'SNR.

**Raccomandazione: A.**

**DECISA: A, coordinatore, punto 71.** Due insiemi, geometrico e radiometrico, dichiarati dal contratto C-04 (E0b, campo 2); ADR-03.b §b.13 li cita soltanto e non enumera codici.

---

## L13. Residenza e modello di memoria del job

**Domanda.** Il job lavora a residenza intera o a blocchi di righe?

**Fatti.**
- ADR-06: ogni job ha il suo piano prima del codice, con minimo fattibile e stop prima di ogni prenotazione; la calibrazione ha varianti `intera` e `blocchi`, il master il suo modello (estensioni R3.2, R2.r, M3.b).
- Detection e componenti connesse attraversano i confini dei blocchi: a blocchi servono halo e unione delle componenti.

**Opzioni.**
- A. Solo residenza intera: campioni, varianza, maschera, filtrato, mappa delle etichette, fondo, stampi per worker; minimo = picco intero; sotto il minimo stop `sched.job_exceeds_budget`. Blocchi dichiarati come limite.
- B. Anche blocchi con halo pari al supporto del kernel più lo stampo; unione delle componenti al confine.

**Raccomandazione: A** in M3.e, con il limite nel contratto e nel report. Un sensore grande sotto budget si ferma, non degrada.

**DECISA: A, coordinatore, punto 71.** Solo residenza intera, blocchi come limite dichiarato nel contratto e nel report; modello in ADR-06, «Estensione M3.e: piano del job delle stelle».

---

## L14. Percorso AVX2

**Domanda.** Filtro e fit hanno un kernel AVX2 proprio?

**Fatti.** ADR-07: `simd` nella ricetta senza default, percorso risolto nel `backend` del nodo. Precedente: decisione «Kernel dei due percorsi» di B5 (`docs/decisions/M3b-lacune.md`) e L5 di M3.c: codice scalare comune ai due percorsi, verifica con `ASTRO_TEST_SIMD=avx2`.

**Opzioni.** A. Codice scalare comune ai due percorsi, come B5. B. Kernel AVX2 per il filtro, con confronto fra percorsi (T-M2R5-02).

**Raccomandazione: A.** Il costo del filtro è una baseline del benchmark (NFR-TEST-03), non una soglia.

**DECISA: A, coordinatore, punto 71.** Codice scalare comune ai due percorsi; il costo del filtro è una baseline (NFR-TEST-03).

---

## L15. Inizio del codice di prodotto rispetto al Gate M3.d

**Stato: DECISO DAL COORDINATORE** (DI-M3 punto 10): nessuna unità di codice si fonde prima del ff del gate della slice da cui dipende il suo codice; il limite «due slice attive» è sostituito dalla regola del carico. Per M3.e: EQ ed E4j dipendono solo dalla base; E4…E12 dal codice di M3.c (light `.b`, `variance_scope` di DI-M3 punto 1, saturazione di DI-M3 punto 15) e si fondono dopo il ff del Gate M3.c; con L1 = A nessuna unità usa codice di M3.d; il Gate M3.e resta dopo il Gate M3.d. Cambia la raccomandazione della prima bozza (A, codice dopo il Gate M3.d): la decisione coincide con B senza E8g e senza bisogno di una deviazione.

**Domanda.** Il codice di M3.e può partire dopo il Gate M3.c invece che dopo il Gate M3.d?

**Fatti.** `M3.e requires_all M3.d` (riga 4243) è l'arco della catena delle consegne; F-REG-01 dipende da F-IO-04, F-CAL-06.b, C-04 (righe 3740-3742), non da F-CAL-08. Con L1 = B, E8g usa le righe del debayer di M3.d. `plans/M3.md`, «Ordine proposto»: al massimo due slice attive insieme.

**Opzioni.**
- A. Codice dopo il Gate M3.d, come il registro; documenti e soli test prima (E0a…E3).
- B. E4…E7b dopo il Gate M3.c, E8g dopo il Gate M3.d; gate di M3.e dopo quello di M3.d. Deviazione dall'ordine del registro da dichiarare.

**Raccomandazione: A.** B solo se M3.d si blocca e il coordinatore lo registra come deviazione.

**DECISA: B, coordinatore, punto 74 d (rettifica del punto 71, che scriveva A: vale il punto 63 a).** EQ ed E4j si fondono presto; E4…E12 dopo il ff del Gate M3.c (nessuna chiama codice di M3.d); il Gate M3.e dopo il Gate M3.d. L'opzione A, «codice dopo il Gate M3.d», è superata.

---

## L16. Algebra lineare del fit

**Stato: DECISO DAL COORDINATORE** (DI-M3 punto 11): QR di Householder con pivoting scritto dal progetto, in un solo modulo condiviso creato da M3.e (prima slice che lo usa) e riusato da M3.f, M3.i, M3.p; nessuna libreria esterna. Unità EQ. La raccomandazione della prima bozza (Cholesky sulle equazioni normali) è superata: il QR evita di elevare al quadrato il condizionamento.

**Domanda.** Con che cosa si risolvono le equazioni normali del fit?

**Fatti.** Il fit ha al più otto parametri (centro, flusso, fondo locale secondo L4, due scale, angolo, `β`). Eigen 3.4.0 è elencata ma «non ancora collegata» e solo come pacchetto di sistema (`docs/licenses.md` riga 15); `plans/M3.md` riga 64 la dice invece «già adottata» per i minimi quadrati di f, i, n, o (divergenza registrata in `plans/M3e.md` §12). CLAUDE.md: niente dipendenze di sistema per la build. Ogni libreria nuova va in `third_party/` con audit (NFR-LIC-01.d) e ripete T-M2F-02. Stessa questione in M3.f L12 (raccomandazione: QR di Householder scritto dal progetto) e M3.i L12 (QR con pivoting condiviso fra M3.e, M3.f, M3.i).

**Opzioni.**
- A. Codice del progetto: Cholesky su matrice simmetrica piccola con controllo di definitezza e condizionamento, esito degenere tipizzato; oracle dei test in `long double`.
- A′. Codice del progetto: QR di Householder con pivoting di colonna, condiviso con M3.f, M3.i, M3.p.
- B. Eigen copiata in `third_party/` con audit di licenza (MPL-2.0) e T-M2F-02.

**Decisione: A′** (DI-M3 punto 11).

---

## L17. Formato in lettura degli artefatti JSON (lista stelle, scoring, PSF)

**Stato: DECISO DAL COORDINATORE** (DI-M3 punto 14). Lacuna aggiunta dalla review: la prima bozza diceva che l'unica modifica a un file condiviso era la voce del registro.

**Fatti.**
- Il confine degli input dichiara solo FITS e RAW (`input_formats()`, `input_format.cpp:18`; BASE §2.5).
- Consumatori che leggono artefatti di M3.e come ingresso di un job: M3.f (`M3f-lacune.md` L1 A: la dichiarazione la aggiunge M3.e), M3.h (`M3h.md` §3, I4: scoring JSON versionato), M3.p (`M3p.md` §13, OB-11: lista con formato dichiarato).
- `codegraph impact input_formats`: `add_input` (`sqlite_dag_store.cpp`), `import_batch` (`batch_classification.cpp`), `relink_input` (`sqlite_relink.cpp`) e i test `test_conformance_format`, `test_input_paths`, `test_hash`, `test_recovery`, `test_relink`, `test_relink_blocked`, `test_store`, `test_export`.

**Opzioni.** A. M3.e aggiunge il formato `json` (unità di base). B. Il primo consumatore (M3.f) lo aggiunge con un emendamento di BASE §2.5.

**Decisione: A.** Unità E4j: costante, voce in `input_formats()`, lettore verificato, generatore per T-M3BASE-20 e 21, fuzz, `codegraph impact input_formats`; emendamento di BASE §2.5 in E0a, con la nota che ADR-04.a non è violato (artefatti dati di nodi, non autorità di persistenza). M3.f, M3.g, M3.h, M3.p la riusano e dichiarano la dipendenza.

---

## L18. Pesi con varianza `observed_clamped` nel fit e in G-NOISE-L

**Domanda.** Come si tratta il fatto che il piano di varianza della calibrazione stima il termine di Poisson dal valore osservato?

**Fatti.**
- ADR-17 riga 28: `Var(X) = (read_noise_adu² + max(X − offset_adu, 0) / conversion_gain_e_per_adu) / n`, con il termine di Poisson dal valore osservato; il report scrive `shot_estimator = observed_clamped`.
- ADR-09.b riga e motiva il riferimento di Cramér–Rao con «rumore gaussiano indipendente di varianza nota»: con pesi `1/v_p` che dipendono dal rumore dello stesso pixel i minimi quadrati pesati non sono la massima verosimiglianza; i pixel con fluttuazione positiva pesano meno, quindi il flusso tende a essere sottostimato e la covarianza si distorce; i residui standardizzati non seguono esattamente N(0,1).
- La fixture della prima bozza usava solo un piano esatto: i test di gate non vedevano la condizione del prodotto.

**Opzioni.**
- A. Pesi dal piano così com'è; bias al primo ordine derivato in E2c (flusso, centroide, covarianza, statistica di G-NOISE-L), dichiarato in C-04 come limite; varianti `observed_clamped` di E2a in T-M3E-C04-03, 04 e NOISE-01 con margini P preregistrati in E1 da quella derivazione.
- B. Pesi da un modello di varianza calcolato sul profilo stimato (`read_noise² + modello/gain`), con riponderazione iterativa a numero di passi fissato. Richiede rumore di lettura e gain come metadati del light e cambia lo stimatore rispetto alla formulazione di ADR-09.b riga e («rumore dal piano di varianza»): emendamento di ADR-09.b.
- C. Ignorarlo e affidarsi al margine P senza derivazione. Contrario a «margine motivato» (ADR-09.b §b.3).

**Raccomandazione: A.** Rispetta la formulazione di ADR-09.b, rende visibile il bias nei test di gate e lo misura prima di fissare i margini. Criterio preregistrato in E1: `|bias| ≤ k·σ_CR` per ogni parametro su tutta la griglia di SNR e di fondo, con `k` scritto in E1. Il caso peggiore è a basso SNR o con fondo basso: nel regime dominato dalla sorgente il bias del flusso vale circa `−N_pix/g` adu e il rapporto bias/σ decresce col flusso. Se il bias derivato in E2c viola il criterio in un punto della griglia del dominio, si torna al coordinatore con B o con un dominio ristretto, senza allentare `k`.

**DECISA: A, coordinatore, punto 71.** Pesi dal piano così com'è; bias al primo ordine derivato in E2c e dichiarato in C-04 come limite; criterio `|bias| ≤ k·σ_CR` in E1.

---

## Review del piano

- Giro 1: FAIL, 8 MED (`.omc/artifacts/ask/review-M3e-plan-round1-claude-*.md`).
- Giro 2: FAIL, 3 MED e 9 LOW (`.omc/artifacts/ask/review-M3e-plan-round2-claude-20261111.md`): DI-M3 punto 23 non applicato (misure sulla pila), riferimento dei falsi positivi diverso dalla quantità misurata, distribuzione nulla di G-NOISE-L presa dall'oracle di test.
- Arbitraggio del coordinatore: i MED del giro 2 sono accolti e corretti in questa stesura, insieme ai 9 LOW; nessun terzo giro (tetto di 2 giri). Il contratto C-04 si rivede con la sua review nell'unità E0b.

---

## Riconciliazione delle interfacce

Decisioni del coordinatore (`docs/decisions/M3-interfacce.md`, punti 1-53) e richieste delle altre slice, applicate a `plans/M3e.md` senza riaprire scelte del piano. Nessuna unità aggiunta o spostata; due test nuovi (T-M3E-PRF-01 in E7a, T-M3E-NOISE-03 in E5).

**Punti applicati.**
- Punto 1: tipo `variance_scope` dall'unità C4v di M3.c (§2, E4, §7.1).
- Punti 4, 7, 8, 11, 13, 14, 23, 24, 26, 27, 28: già applicati nella stesura chiusa; verificati, nessun cambio di sostanza (§1, §2, E0b, EQ, E4j, E5…E8, E12, §7.1, §12).
- Punto 9 e punto 32: gate con i due comandi espliciti `trace.py check` su `build/dev` e `build/release`, `--step trace` informativo (§9 punto 7, E12, mappa, deliverable).
- Punto 15: saturazione valutata dalla voce del report della `.b` (C6 di M3.c, T-M3C-SAT-01), letta dal job (E10, ruolo `json`) e passata a E4 (§1, §2, §3 punto 4, E4, E10, §7.1, §8 L7; L7 qui sopra).
- Punto 16: FITS con `VARIANCE` senza `ASTRVSCP` → `variance.scope_unknown`, stop di dominio (§1, §7.1).
- Punti 10, 18, 34, 47 a: unità di codice fuse per unità dopo il gate della slice di cui chiamano il codice; EQ ed E4j presto perché non chiamano codice di slice precedenti; test rossi nei rami delle unità fino al codice verde (§2, §5).
- Punto 29: funzione del solo valore del fondo senza covarianza su ogni immagine lineare, `marginal` compresa; incertezza in funzione separata; C-04 scrive il dominio (§1, E0b, E5, T-M3E-BKG-01, riga «e → M3.j» di §7.1, §8 L4; L4 qui sopra). Chiude la divergenza 6 di M3.j.
- Punto 31: statistica e distribuzione nulla di G-NOISE-L (N1) in C-04 ed E5; divergenza 4 risolta (header, E0b, E5, §7.1, §8 L5; L5 qui sopra).
- Punti 36 e 45: ordine degli emendamenti ai file condivisi lungo la catena del registro (§3 punto 5, E0a).
- Punto 38 e punto 48 b: profilo integrato sul pixel e suo Jacobiano rispetto ai parametri come funzioni pure di E7a, header `stars_profile.hpp`; test T-M3E-PRF-01 (differenze finite a intervalli e derivate dell'oracle); oracle delle derivate in E2b (§3, E0b, E2b, E7a, E8, §7, mappa, §7.1).
- Punto 46: `astro.wcs.v1` e `astro.solve.v1` letti con la voce `json` di E4j; `input_formats()` non cambia (riga del formato `json` di §7.1).
- Punto 4 (con M3.s R2): il rinvio «conversione della lista alle coordinate FITS» diventa export byte per byte in base 0 (§12, «Rinvii»).
- Punto 53 (L17 = A di M3.h): G-NOISE-L sui residui sbiancati sotto la covarianza ricevuta, con QR di EQ (punti 11, 28); forma sbiancata in C-04; `not_evaluable` solo con covarianza non fornita o non definita positiva; test T-M3E-NOISE-03 con atteso in frazioni; divergenza 6 chiusa (E0b, E5, §7, mappa, §7.1, §9; L5 qui sopra).
- Punti 61 a e 64: `saturation_adu` = 65535 di PUB-REG-01 dichiarato nella ricetta della `.b` e verificato come primo controllo di E12 (§5 E12, §7).
- Punto 61 d: report della `.b` degli ingressi di M3.f scritto da F2b con la serializzazione di C6 (§7.1).
- Punto 63 a: M3.e resta com'è (unità E4…E12 dopo il ff del Gate M3.c). Punto 63 d: i test sul dato pubblico usano S2c di M3.s (E12).
- Punto 65 d: L16 di M3.h = B, E7a invariata; dipendenza chiusa (L16 di M3.e).
- Divergenza 4 (E2c in M3.h): M3.h non cita più E2c, chiusa (verificato con grep su `M3h.md`).
- Punti 2, 3, 5, 6, 12, 17, 19-22, 25, 30, 33, 35, 37, 39-44, 47 b-c, 48 a, 49-52: non toccano M3.e (verificato; il punto 35 riguarda immagini denoised, già fuori dal dominio di C-04).

**Richieste delle altre slice accolte (offerte nuove).**
- M3.h L16 B: valore atteso del χ² `tr(W(I − P)C(I − P)ᵀ)` calcolato in E7a; E8 usa le stesse funzioni (E0b, E7a, E8, T-M3E-FIT-02).
- M3.i L7, M3.f F5, M3.n N5, M3.p PU7: fattore `R`, permutazione e `κ_1(R)` esposti da EQ come sola implementazione del condizionamento (§3 punto 2, EQ, T-M3E-QR-01).
- M3.k IK10, M3.n X4/X5, M3.o O4/O9, M3.q Q8, M3.r: schemi JSON versionati e lettori dell'artefatto PSF e dell'esito di G-NOISE-L in E9, gli stessi che M3.h scrive per la pila (E0b, E9, T-M3E-REP-01).
- M3.n D2 e M3.o R7: profilo integrato e Jacobiano (coincide coi punti 38 e 48 b).

**Richieste non accolte.**
- Nessuna. M3.h L17 A (G-NOISE-L sui residui sbiancati sotto `C` dentro E5), lasciata prima al coordinatore, è **decisa dal coordinatore, punto 53**: applicata in E0b, E5, T-M3E-NOISE-03 e nella divergenza 6 di `plans/M3e.md` §7.1.

**Da allineare in altri piani (non in M3.e).** M3.n D3…D7 sono rivolte a M3.h, M3.k, M3.l, M3.m.
