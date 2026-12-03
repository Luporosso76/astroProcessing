# Lacune di M3.g: domande aperte per il coordinatore

Stato: le lacune L1…L16 sono **decise dal coordinatore** (L16 trovata in G0a e decisa nella sua revisione): L5, L7 e L9 con le decisioni sulle interfacce fra le slice (`docs/decisions/M3-interfacce.md`, citate come «punto N» = punto N di quel file; la decisione 6 chiude anche la rappresentazione del WCS di L6), le altre al punto 76. Fatti, opzioni e raccomandazioni restano scritti sotto; ogni lacuna porta la riga «DECISA» e le opzioni superate sono dichiarate tali. Le decisioni sono registrate nell'unità G0a; i contratti le recepiscono in G0b (ADR-10 parte WCS) e G1 (C-06). Un cambio rispetto alle raccomandazioni: L6 (TAN scritta dal progetto, WCSLIB solo oracolo nei test: A + D + E al posto di A + C + E). La regola di parità del punto 88 (consumatore dell'artefatto della registrazione) è registrata in L5. Nessuna richiede l'utente: non toccano GUI, licenze irreversibili, costi o credenziali. I numeri dei conti (modello di memoria del job, limiti di `max_file_bytes`, tabelle) si riproducono con `python3 -S tools/m3g_conti.py`.

Fonti dei fatti: `ASTRO_POSTPROCESSING_PLAN_v2.2.1.md` (§8.6-§8.7 righe 990-1067, §10.6-§10.7 righe 1420-1453, F-REG-03 riga 1855, riga 556, registro); `docs/contracts/ADR-17-varianza.md`, `ADR-03-pixel-maschere.md`, `ADR-09-algoritmi.md`, `ADR-07-cpu-simd.md`, `ADR-06-budget-scheduler.md`, `BASE-confini.md`, `U12-third-party.md`, `C-01-calibrazione-light.md`; `docs/decisions/D-08-dataset.md`, `D-17-covarianza.md`; `plans/M3.md`, `plans/M3a.md`; codice letto sul checkout principale, albero `2f4d34e` (`codegraph explore`, `codegraph impact`, `grep`). Ricerche fatte per «C-06», «ADR-10», «resampl», «M3.g», «WCS» in `docs/contracts/`, `docs/decisions/`, `docs/datasets/`: risultati citati sotto; `docs/contracts/` non contiene né C-06 né ADR-10.

---

## L1. Interpolatori P0 e kernel

**Domanda.** Quali interpolatori della tabella 8.6.1 sono P0, con quali parametri, e come si calcolano i pesi?

**Fatti.**
- Tabella 8.6.1 (righe 1032-1042): nearest, bilineare, bicubica (16 tap, pesi firmati), Lanczos (lobi negativi), Drizzle. C-06 campo 4 (riga 1446): stesse cinque famiglie, «la scelta dipende da stimando, artefatti e costo».
- Drizzle è P1: riga 556 («P1 o fuori MVP: Drizzle e modelli distorti avanzati»), F-STK-06 P1 M6 (riga 1871).
- C-06 campo 8 (riga 1450): «Tabella del kernel fissa, ordine dei tap fisso, versione algoritmo nella chiave». Campo 11 (riga 1453): kernel separabili.
- ADR-09.b riga 39: formulazione `y = R x` con interpolatore selezionabile, «formulazione di C-06». Classe E (ADR-09.b righe 59-65): una funzione senza arrotondamento corretto garantito (`sin` di libreria) richiede un bound in ulp con fonte, altrimenti un altro bound derivato.
- Il parametro della bicubica (Keys, `a`) e il raggio di Lanczos (`a = 2` o `3`) non sono fissati da nessun testo letto.
- La somma dei pesi Lanczos a una fase frazionaria non è 1; il campo costante riprodotto esattamente (fixture «zero di discretizzazione solo dove il kernel è esatto per costruzione», `plans/M3.md` riga 107) richiede somma 1 sui tap interni.

**Opzioni.**
- A. Quattro famiglie P0: nearest, bilineare, bicubica di Keys con `a = −1/2` (ordine di accuratezza 3; polinomio valutato in f64 senza libm, quindi con arrotondamento: bound E con la regola I per i pesi, esatti solo per fasi diadiche a pochi bit), Lanczos-3 con pesi da una tabella fissa nel sorgente (fasi quantizzate a un passo dichiarato) e tap normalizzati a somma 1 sull'interno. La tabella la genera uno strumento del progetto in precisione estesa, una volta, e il test ne verifica l'hash; l'oracle di G3b è indipendente dal generatore (altro codice, valutazione in intervalli con un metodo diverso, non legge la tabella). La quantizzazione della fase entra nel bound di discretizzazione, separata dall'arrotondamento.
- B. Come A, ma Lanczos valutato per tap con un `sin` scritto dal progetto con bound dimostrato (niente tabella, niente quantizzazione).
- C. Solo nearest, bilineare e bicubica; Lanczos fuori. Viola «resampling selezionabile (tabella 8.6.1)» per una famiglia senza motivo di registro.

**Raccomandazione: A.** Copre la tabella senza Drizzle (P1), tiene la «tabella del kernel fissa» del campo 8, rende i pesi bit-identici fra macchine (nessuna libm), separa per costruzione quantizzazione e arrotondamento e non usa il prodotto come oracle di sé stesso. B resta l'alternativa se il bound della quantizzazione risulta troppo largo per la banda della fixture: lo si vede in G1, prima della misura.

**Blocca altre slice.** H2b di M3.h (oracle di ADR-17.b §b.6 dalle righe di C-06). Da decidere prima di H2b (in G1).

**DECISA: A, coordinatore, punto 76** (le opzioni B, Lanczos con `sin` scritto dal progetto, e C, senza Lanczos, sono superate). Nearest, bilineare, bicubica di Keys con `a = −1/2`, Lanczos-3 da tabella fissa a fasi quantizzate con tap normalizzati a somma 1 sull'interno; Drizzle fuori (P1). La tabella la genera uno script in `tools/` (`python3 -S`, solo libreria standard, aritmetica razionale o decimale con bound), scritto in G1 insieme a C-06 con l'impronta SHA-256 della tabella nel contratto; è indipendente dall'oracle di G3b: l'oracle valuta il kernel in intervalli con un metodo diverso, non legge la tabella e non condivide codice con lo script. Regola di parità del nearest (fase esattamente a metà fra due campioni) e della fase di tabella a metà fra due righe: una regola sola per caso, fissata in C-06 e nella chiave del nodo (lo shift di 0,5 pixel è un caso diadico delle fixture). La quantizzazione della fase entra nel bound di discretizzazione, separata dall'arrotondamento. Precisazione del punto 52 (b): per Lanczos vale come «nessuna dipendenza da K2a»; il prodotto non chiama `sin` per il kernel. La libm resta per la TAN di ADR-10 (`sin`, `cos`, `atan2`, `asin`), con le tolleranze dei contratti. Unità: G1 (campo 8 di C-06 e generatore), G4 (pesi), G3b (oracle). Nessun confine condiviso toccato.

---

## L2. Verità della brillanza e del flusso; grandezza conservata

**Domanda.** Che cosa conserva ogni interpolatore, come si definiscono le due verità e dove si dichiara la grandezza conservata?

**Fatti.**
- §8.6.2 (righe 1050): «Il flusso integrato si conserva quando la somma dei contributi tiene conto dell'area e del Jacobiano. La brillanza superficiale si conserva quando il valore medio per unità di area resta lo stesso. ... il contratto deve dire quale. Il test di flusso va fatto sull'unità dichiarata». F-REG-03 (riga 1855): «un test di conservazione del flusso e uno di brillanza sull'unità dichiarata passano».
- Un interpolatore che campiona il campo dei valori dei pixel in `T(p)` approssima la brillanza (valore per unità di area d'ingresso); il flusso del pixel d'uscita è quella brillanza per `|det J(p)|`, con `J` il Jacobiano di `T_out_to_in`.
- `pixel_unit` ha `adu`, `electron`, `dimensionless` (ADR-03 riga 61); nessun campo dichiara se un valore è per pixel d'ingresso o per pixel d'uscita. `BUNIT` è già interpretata come unità dei pixel (`fits_header.cpp:36`, valori ammessi `adu`, `electron`, `dimensionless`, ogni altro valore `unsupported`, `fits.bunit`): una grandezza conservata scritta dentro `BUNIT` sarebbe rifiutata dal lettore del progetto.
- La verità della brillanza «media per unità di area» sull'impronta del pixel d'uscita differisce dal valore puntuale del campo filtrato a scatola in `T(p)` quando la scala non è 1: è un termine di modello, non solo di kernel.
- Nel modo flusso le righe di `R` includono il fattore `|det J(p)|`, altrimenti `Σ r² v` sbaglia di `|det J|²` (deciso dal coordinatore, decisione 3).
- Una grandezza dichiarata come campo dell'immagine e riletta dal file richiede che `is_interpreted` e `interpret_header` (`fits_header.cpp:298`; 10 sorgenti e 27 file di test) riconoscano la sua keyword, altrimenti finisce in `uninterpreted_keywords` e lo scrittore la emette due volte: è una modifica del confine del lettore FITS, dichiarata in G8 (piano §5).

**Opzioni.**
- A. Due modi nel nodo, `surface_brightness` e `integrated_flux` (= brillanza × `|det J(p)|`), validi per ogni interpolatore P0; verità della brillanza = media della scena sull'impronta, verità del flusso = integrale sull'impronta; il bound di classe D include il termine di impronta. Grandezza conservata come campo dell'immagine d'uscita con keyword FITS (emendamento ADR-03.b in G0a), letta da M3.h e da C-10.b.
- B. Come A, ma la grandezza conservata solo nella provenance del nodo.
- C. Un solo modo per interpolatore (brillanza per gli interpolanti), flusso ricavato a valle. Lascia F-REG-03 con un solo gate sull'operatore.

**Raccomandazione: A.** I due gate restano separati e misurabili sullo stesso operatore; un frame letto da file dopo l'export conserva la dichiarazione (con B la perderebbe, perché la provenance non viaggia con l'immagine riletta), e lo stacking può rifiutare frame con grandezze diverse invece di mescolarle. Il costo di A è una modifica dichiarata del confine del lettore FITS (keyword interpretata nuova, nessun artefatto esistente cambia), non un motivo per scegliere B.

**Blocca altre slice.** H3g e I7 di M3.h, IK7 di M3.k, `BUNIT` di C-10.b in M3.s. Da decidere prima di H3g, I7, IK7 e dell'unità di M3.s che scrive `BUNIT` (in G0a).

**DECISA: A, coordinatore, punto 76** (le opzioni B, solo nella provenance, e C, un solo modo, sono superate). Nomi `surface_brightness` e `integrated_flux`, gli stessi in H3g, I7 e IK7. Keyword propria del prodotto `ASTRCONS`, fissata in ADR-03.b §b.20; **`BUNIT` resta `pixel_unit`**: M3.s allinea il suo §2 (la grandezza conservata non va in `BUNIT`) e la tabella dei rinvii di `plans/M3g.md` dice «grandezza conservata in `ASTRCONS`, unità in `BUNIT`». L'assenza del campo è uno stato dichiarato («non dichiarata»), mai un default: un'immagine mai ricampionata non lo porta, H3g confronta anche l'assenza, un passo che fa decadere la grandezza (IK7 di M3.k) la toglie e lo dichiara. Test: T-M3G-META-01 (campo e keyword, rilettura, valore ignoto), T-M3G-FLUX-01 e T-M3G-SB-01 (le due verità). Confini condivisi: ADR-03.b (campo e keyword, §b.8 e §b.20), BASE §1 (`is_interpreted` e `interpret_header` riconoscono la keyword).

---

## L3. Politiche dei bordi e dei pixel invalidi

**Domanda.** Quali politiche si ammettono per ogni interpolatore, quando un pixel con coverage in `(0, 1)` è valido, e quali bit si trasferiscono?

**Fatti.**
- §8.6.2 (riga 1052): «Non esiste una rinormalizzazione universale ... La scelta di rinormalizzare, lasciare il bordo invalido o accettare una perdita di flusso è parte del contratto ... visibile nella provenance e nei test».
- Tabella 8.6.1: nearest «nessuna extrapolazione; fuori supporto invalidi»; bilineare «rinormalizzazione ai bordi dichiarata, cambia la varianza»; bicubica «un input invalido con peso negativo non si esclude banalmente: serve rinormalizzazione o maschera di output»; Lanczos «politica esplicita; la somma dei pesi non è una misura di coverage».
- ADR-03.b §b.5 (riga 338): con coverage in `(0, 1)` la validità segue la politica dichiarata. ADR-03.b §b.6 riga 346: `support_incomplete` per bordo fuori dal kernel o vicini validi insufficienti «secondo la regola dichiarata dall'operatore».
- ADR-17.b §b.5: la rinormalizzazione fa parte di `R`.
- Bit di ADR-03 (saturazione, calibrazione, `support_incomplete`): nessun testo dice se il pixel d'uscita eredita i bit dei tap invalidi.

**Opzioni.**
- A. Tre politiche, scelte nel nodo senza default: `invalidate` (ogni tap con peso non nullo fuori supporto o invalido → uscita invalida, bit = unione dei bit dei tap più `support_incomplete`); `renormalize` (tap invalidi esclusi, pesi restanti divisi per la loro somma; ammessa per nearest e bilineare; per bicubica e Lanczos solo se la somma dei pesi validi supera una soglia dichiarata nel nodo, altrimenti uscita invalida); `accept_flux_loss` (tap invalidi a peso zero senza rinormalizzare, perdita dichiarata). Regola di validità comune alle tre politiche, dichiarata per famiglia in C-06: l'uscita è valida solo se la coverage è > 0 e almeno un tap con peso non nullo è valido; altrimenti è invalida con l'unione dei bit dei tap e `support_incomplete`. La coverage è geometrica (impronta) e i tap sono del kernel: senza questa regola un nearest col campione scelto invalido e l'impronta in parte su celle valide darebbe coverage > 0 e un valore 0 marcato valido, cioè un default che maschera un dato assente (NC-21); lo stesso vale per `renormalize` con somma dei pesi validi nulla. Coverage sempre geometrica, indipendente dalla politica.
- B. Solo `invalidate` in P0. Semplice e conservativa, ma lascia senza prova la parte «rinormalizzare» e «perdita di flusso accettata» che `plans/M3.md` riga 81 elenca.
- C. Politica per interpolatore fissata dal contratto, non scelta nel nodo.

**Raccomandazione: A**, con la regola di validità: nessun tap valido → invalida. Copre le tre scelte del §8.6.2, ciascuna con un test (T-M3G-EDGE-01, compreso il caso nearest sopra) e nella chiave; le restrizioni per i kernel firmati vengono dalla tabella 8.6.1. Il trasferimento dei bit per unione conserva il motivo (per esempio saturazione) invece di ridurlo a `support_incomplete`.

**Blocca altre slice.** H2b e O4 di M3.h; L16 di M3.o. Da decidere prima di H2b, O4 e L16 (in G1).

**DECISA: A, coordinatore, punto 76** (le opzioni B, solo `invalidate`, e C, politica fissata dal contratto, sono superate). Tre politiche scelte nel nodo senza default, regola di validità comune («nessun tap valido con peso non nullo» → uscita invalida con l'unione dei bit e `support_incomplete`), coverage sempre geometrica. Precisazione del punto 76: la riga di un campione d'uscita invalido (campione NaN) non esiste; chiederla è uno stop `invalid_input` con codice `resample.row_invalid_sample`, come il punto 69 per il debayer, così G7 e H7c non compongono mai righe di un campione assente (T-M3G-STOP-01, parte righe, G4). Il report conta i pixel validi con tap esclusi, per politica: con `renormalize` e `accept_flux_loss` su bicubica e Lanczos un tap escluso può stare fuori dall'impronta e la coverage non lo mostra; nessun bit nuovo (T-M3G-EDGE-01). Il trasferimento dei bit per unione conserva il motivo.

---

## L4. Algoritmo della coverage

**Domanda.** Come si calcola la frazione geometrica, e per quali trasformazioni è esatta?

**Fatti.**
- §8.6.2 (riga 1046): coverage = frazione geometrica dell'area del pixel d'uscita coperta da campioni validi d'ingresso; non la somma dei pesi. Tabella 8.6.1, nearest: «si calcola dal footprint, non dalla scelta nearest».
- Un'affine porta il quadrato del pixel d'uscita in un parallelogramma. I modelli P0 sono solo traslazione, similitudine e affine (decisione 5): l'impronta è sempre un parallelogramma. Omografia (quadrilatero) e distorsioni sono fuori (F-REG-05, riga 556).
- ADR-03.b §b.5: valori finiti in `[0, 1]`, definiti anche sui pixel invalidi; stesso `sample_type` dell'immagine.

**Opzioni.**
- A. Esatta: impronta poligonale ritagliata sulle celle dei campioni validi (Sutherland–Hodgman per cella), aree in f64, un arrotondamento; bound di arrotondamento in C-06; oracle razionale con rotazioni pitagoriche e scale dyadic.
- B. Campionamento dell'impronta su una griglia fissa di sotto-punti. Approssimazione dichiarata con errore misurato; più semplice.

**Raccomandazione: A.** La definizione è geometrica e per i modelli ammessi (tutti affini, decisione 5) è calcolabile esattamente: un'approssimazione non richiesta sarebbe una perdita di precisione evitabile. Il costo (celle toccate dall'impronta) è stimato, non misurato; se risultasse inaccettabile si riapre C-06, non si cambia metodo in silenzio.

**Blocca altre slice.** O4 di M3.h e L16 di M3.o (politica dei pixel con coverage in `(0, 1)`). Da decidere prima di O4 di M3.h e di L16 di M3.o (in G1).

**DECISA: A, coordinatore, punto 76** (l'opzione B, campionamento a sotto-punti, è superata). Precisazione del punto 76: «un arrotondamento» vale solo per la conversione finale al tipo dell'immagine. I vertici `T(p ± ½)`, le intersezioni del ritaglio e la formula dell'area si calcolano in f64 con arrotondamento a ogni operazione, e anche con rotazioni pitagoriche (`3/5`, `4/5`) i vertici non sono diadici: il bound di C-06 copre l'intera sequenza in f64 più la conversione finale (regola I di ADR-17.b §b.10 o bound analitico, classe E di ADR-09.b). Il valore della coverage è quindi di classe E, le proprietà (`[0, 1]`, coverage 0 → `support_incomplete`, coverage diversa dalla somma dei pesi) di classe B (emendamento della riga C-06 di ADR-09.b in G0a). Se il costo risultasse inaccettabile si riapre C-06, non si cambia metodo in silenzio.

---

## L5. Modelli di trasformazione e interfaccia con M3.f

**Domanda.** Quali modelli accetta il resampling, in che direzione, e che cosa pubblica M3.f?

**Fatti.**
- ADR-09.b riga f (riga 38): M3.f sceglie il modello «da una lista annidata dichiarata», covarianza `σ² (AᵀA)⁻¹`; lista non ancora scritta (C-05 assente).
- §8.6 (righe 1022-1028): la direzione dev'essere esplicita, `T_out_to_in`; «la mappatura inversa usata per errore sposta maschere, pesi e metadati nel posto sbagliato».
- C-06 campo 2: «Trasformazione lineare locale o non lineare con Jacobiano locale». Riga 556: «modelli distorti avanzati» fuori.
- `plans/M3.md` riga 107: guasti «Jacobiano assente».
- La bozza di M3.f esiste: `M3f-lacune.md` L2 A pubblica `x_frame = T(x_ref)` in coordinate base 0 con il centro del pixel in (i, j) e assegna a M3.g la conversione a base 1 dove si scrive un WCS; L3 A pubblica la lista {traslazione ⊂ similitudine ⊂ affine}, prospettiva ed euclidea fuori (F-REG-05, P1, M6.a). L'artefatto è `astro.registration.v1` (`plans/M3f.md` della bozza, §3, «Offerte a M3.g»).
- **Deciso dal coordinatore**: decisione 4 (coordinate base 0, centro del pixel sulle coordinate intere, conversione a base 1 solo dove si legge o si scrive un WCS FITS, con test che fallisce se manca), decisione 5 (M3.g accetta in P0 solo traslazione, similitudine e affine; omografia ed euclidea rinviate a F-REG-05; rifit del WCS non raggiungibile in P0), decisione 14 (l'artefatto si legge col formato `json` di M3.e, unità E4j) e decisione 26 (lettore di M3.f, unità F6, riusato da G11; covarianza letta nella forma dichiarata).

**Opzioni.**
- A. Il resampling accetta i modelli della lista di C-05 con Jacobiano in forma chiusa e impronta poligonale; M3.f pubblica per frame un artefatto con modello, parametri f64, direzione `out_to_in` esplicita (griglia di riferimento → frame), covarianza, residui, stato, identità e geometria della griglia di riferimento. Un modello fuori elenco o un artefatto senza direzione → stop.
- B. Il resampling riceve la trasformazione in una direzione qualsiasi e la inverte numericamente quando serve.

**Esito: A ristretta ai modelli della decisione 5**, deciso dal coordinatore (decisioni 4, 5, 14). Euclidea e omografia non sono ammesse: con la lista di M3.f la composizione del WCS è sempre esatta e il rifit non è raggiungibile in P0 (divergenza da `plans/M3.md` riga 107 registrata nel piano, §12). C-06 campo 2 (G1), ADR-10 (G0b) e T-M3G-WCS-02 portano la convenzione delle coordinate. Dell'opzione A l'artefatto pubblicato da M3.f non porta stato né residui: nessun campo di stato (decisione 26), residui, match e supporto del fit nel report della registrazione (piano M3.f, §3 «Offerte a M3.g»), che G11 non legge.

**DECISA: A ristretta ai modelli della decisione 5, coordinatore, punti 4, 5, 14 e 26** (le opzioni B, direzione qualsiasi invertita numericamente, e il resto della lista di M3.f oltre traslazione, similitudine e affine sono superate). **Parità, punto 88**: l'artefatto della registrazione porta il campo `parity` ∈ {`direct`, `mirrored`} e la definizione `x_frame = T(F x_ref)` con `F = diag(1, −1)` (riflessione `(x, y) → (x, −y)` sulle coordinate del riferimento, base 0) quando `parity = mirrored`; con `direct` `F` è l'identità e vale `x_frame = T(x_ref)`. Il consumatore applica `T∘F` e non reinterpreta: G4 espone la trasformazione composta come `T_out_to_in` (la parte lineare complessiva è `L_tot = L F`, il Jacobiano costante `|det J| = |det L_tot|`, e il segno di `det L_tot` è il segno atteso dalla parità: `direct` positivo, `mirrored` negativo); il trasferimento delle maschere e la coverage usano la stessa composizione. Il campo `parity` assente, o con un valore diverso dai due, è uno stop `invalid_input` con codice `resample.parity`, prima di ogni calcolo, mai la parità `direct` per default (NC-21). Test: T-M3G-SIG-02 (caso `mirrored` contro l'oracle razionale, con la riflessione omessa o applicata due volte che fallisce), T-M3G-STOP-01 (parità assente e valore ignoto: stop, 0 calcoli), T-M3G-E2E-01 (la registrazione di M3.f su un campo specchiato di `FIX-SYN-WARP-01`).

---

## L6. ADR-10: perimetro, rappresentazione, implementazione e oracle

**Domanda.** Che cosa scrive ADR-10 prima di M3.g, con quale rappresentazione del WCS, implementato da chi, verificato contro cosa?

**Fatti.**
- ADR-10 è un solo nodo del registro (riga 3408, stadio M3.entry), testo righe 2571, 2594: «separare dati lineari e display, conservare o invalidare il WCS dopo warp, propagare maschere e covarianza, non confondere alpha e maschera ... colore». Decide C-09 (M3.k), C-16 (M3.q), F-REG-03 (M3.g). `plans/M3.md` M3.entry: «Colore e WCS: separazione lineare/display, TAN, validazione del WCS importato, profilo colore del TIFF», prima slice che lo usa: g.
- `plans/M3.md` «Dipendenze esterne»: WCSLIB «solo oracolo indipendente nei test; la proiezione TAN del prodotto si implementa dal progetto (Calabretta e Greisen 2002). Decisione in ADR-10». `plans/M3a.md` riga 232 (audit dei componenti, 30/10): «WCSLIB corrente nel prodotto (M3.g, M3.p), non solo come oracolo». U12 riga 64: «WCSLIB nel prodotto non può fare da oracolo indipendente per i test del WCS del prodotto (M3.g, M3.p): l'oracolo si fissa nei loro contratti». WCSLIB 8.10 è collegata staticamente (`src/core/CMakeLists.txt:96`), non ancora chiamata (`docs/evidence/M3a-U12.md` riga 81), e ogni primo uso deve passare da `third_party::verify_once()` (U12 obbligo 5).
- Nessun campo WCS in `image` (`image.hpp:334-357`); le card WCS restano in `header_cards`, interpretate da nessuno (`is_interpreted`, `fits_header.cpp:298`). Renderle interpretate cambia `uninterpreted_keywords` nei report e nella provenance di ogni job su file con WCS (`interpret_header`: 10 sorgenti, 27 file di test, §2 del piano).
- Maschere e alpha sono già normati in ADR-03.b §b.5, §b.7, §b.12.
- DEC-02 (piano attivo riga 344): gli algoritmi astronomici fondamentali sono «sviluppati o controllati dal progetto»; librerie general purpose ammesse «se licenza e comportamento sono verificati». `plans/M3.md` riga 63 motiva la TAN del progetto «per DEC-02»; riga 67: gli algoritmi astronomici sono scritti dal progetto (DEC-02, NC-15).
- **Deciso dal coordinatore** (decisione 6): rappresentazione P0 TAN con matrice CD, senza SIP né TPV (stato `invalid`), WCS nelle card FITS con keyword di stato; G-WCS = controllo strutturale più stato; WCS dell'uscita = WCS del frame di riferimento; un artefatto WCS fuori dal FITS è la stessa rappresentazione serializzata, definita in ADR-10. Nome e formato d'ingresso dell'artefatto: deciso dal coordinatore, punto 46: `astro.wcs.v1`, JSON letto col formato `json` dell'unità E4j di M3.e, `input_formats()` invariato; contratto in G0b, scrittore unico in G8, che M3.p chiama; covarianza del solver nel report `astro.solve.v1` di M3.p, non nell'artefatto. Con questo l'uso della TAN nel prodotto in P0 si riduce a: controllo strutturale, conversione pixel ↔ cielo, composizione diagnostica del singolo frame (esatta per i modelli affini).

**Opzioni (perimetro).**
- A. Il file ADR-10 nasce in G0b con la parte WCS completa e una parte colore dichiarata da scrivere prima di C-09 (M3.k), con la sua review; maschere e alpha per rinvio ad ADR-03.b.
- B. ADR-10 intero in G0b, colore compreso: anticipa decisioni di k, q, s senza i loro contratti.

**Opzioni (implementazione e oracle).**
- C. TAN e composizione con WCSLIB nel prodotto (componente migliore, già adottata, regola «Componenti»); oracle indipendente nel test dalle formule di Calabretta e Greisen 2002 in `long double`, più casi razionali; fuzz del parser.
- D. TAN scritta dal progetto; WCSLIB oracolo dei test. Contraddice l'audit dei componenti di `plans/M3a.md` riga 232.

**Opzioni (lettura).**
- E. Card WCS lette su richiesta da `header_cards`: per le card WCS `interpret_header` resta invariato e i report esistenti non cambiano. Stato del WCS e grandezza conservata sono invece campi dell'immagine con keyword proprie del prodotto, rilette dal file: `is_interpreted` e `interpret_header` le devono riconoscere, quindi anche con E G8 modifica il confine del lettore FITS (keyword interpretate nuove; `uninterpreted_keywords` cambia solo per i file che le portano, oggi nessuno).
- F. Card WCS interpretate dal lettore FITS, con campo nell'immagine.

**Raccomandazione (superata per l'implementazione dal punto 76): A + C + E** (invariata nella scelta; E corretta come sopra). A tiene l'unità piccola e lascia il colore a chi ne scrive i contratti; C segue la decisione già presa dall'audit e rispetta U12 con un oracle indipendente, e rispetta DEC-02 nella forma «controllati»: WCSLIB ha licenza verificata (`docs/licenses.md` riga 115) e il suo comportamento si verifica contro un oracle scritto dal progetto dalle formule di Calabretta e Greisen 2002 (G3b), più `third_party::verify_once()`; D sarebbe la forma «sviluppati», ammessa ma non richiesta. E limita la modifica del confine alle sole keyword nuove del prodotto, invece di far interpretare tutte le card WCS (F), che cambierebbe `uninterpreted_keywords` per ogni file reale con WCS. Rappresentazione P0 decisa dal coordinatore (decisione 6), sopra.

**Blocca altre slice.** PU4, PU5, PU7 e PU8 di M3.p; Q3b, Q5 e QS1 di M3.q; H3g di M3.h; K1 di M3.k (forma del file ADR-10, con L14 di M3.k) e per K1 Q0b di M3.q. Da decidere prima di K1, PU4, PU5, PU7, PU8, Q3b, Q5, QS1 e H3g (in G0b).

**DECISA: A + D + E, coordinatore, punto 76** (cambio rispetto alla raccomandazione C, che è superata; B e F sono superate). **Perimetro A**: il file `docs/contracts/ADR-10-colore-wcs.md` nasce in G0b con la parte WCS e una parte colore dichiarata da scrivere prima di C-09; le maschere sono rinviate alla sezione «Maschere» che scrive M3.j in J0 (punti 29 e 67 c), non ad ADR-03.b; l'alpha è rinviata ad ADR-03.b §b.5 e §b.12. **Implementazione D**: la TAN e la composizione sono scritte dal progetto dalle formule di Calabretta e Greisen 2002; WCSLIB 8.10 è l'oracolo indipendente dei test, con casi razionali, e il prodotto non la chiama (U12 riga 64 è rispettata); il collegamento statico esistente non cambia in questa slice (lo scollegamento di WCSLIB da `astrocore` e la parte WCSLIB di `verify_once` sono un emendamento del confine U12, non deciso qui). `plans/M3a.md` riga 232 («WCSLIB corrente nel prodotto (M3.g, M3.p)») è superata dal punto 76 e annotata; L9 di M3.p torna libera di usare WCSLIB come controllo incrociato; il punto 52 (b) è soddisfatto alla lettera. **Lettura E**: card WCS lette su richiesta da `header_cards`, `interpret_header` invariato per esse; stato del WCS e grandezza conservata sono campi dell'immagine con keyword proprie (ADR-03.b §b.20), quindi G8 modifica il confine del lettore FITS solo per quelle keyword. **ADR-10 fissa, con la fonte primaria (Greisen e Calabretta 2002, Paper I), la regola per `CD` presenti insieme a `CDELT` e per l'alias `RADECSYS`**: i light di PUB-REG-01 portano `CD1_1…CD2_2` con `CDELT1/2 = 2.0` (il fattore di binning, non una scala) e `RADECSYS` al posto di `RADESYS` (`docs/datasets/PUB-REG-01.md`; header di `EFOSC.2014-02-24T01:30:44.457.fits`); senza la regola il controllo strutturale marcherebbe `invalid` ogni light reale o lo leggerebbe male. Unità: G0b (contratto e regola), G8 (tipo, lettura, scrittura), G9. Test: T-M3G-WCS-01…04.

---

## L7. G-WCS: cosa valida, tolleranza, dove si ferma

**Domanda.** Che cosa verifica G-WCS in M3.g, con quale tolleranza del rifit, e chi si ferma?

**Fatti.**
- Registro: G-WCS «Validazione WCS importato o risolto» (riga 3562), stadio M3.g, `requires_all F-REG-03`; F-POST-05.a.1 `requires_when G-WCS` con P-IMPORT (riga 4402).
- §8.6 (riga 1030): WCS non rappresentabile o rifit oltre tolleranza → «marcato invalido ... Le funzioni che richiedono WCS si bloccano o chiedono un rifit». `plans/M3.md` riga 81: «WCS invalido e stop (G-WCS)».
- C-05 campo 2: «WCS opzionale»; la registrazione relativa non ne ha bisogno (riga 1437: il solver non serve alla registrazione relativa fra frame).
- La validazione su stelle tenute fuori è di C-18 (riga 1750-1758) e di C-16 (riga 1688).
- Nessun testo fissa la tolleranza del rifit né la griglia di punti.

**Opzioni.**
- A. In M3.g G-WCS è una funzione di controllo con due parti: (1) validazione strutturale del WCS importato (proiezione ammessa, matrice invertibile, valori finiti, assi coerenti, sistema dichiarato); (2) stato del WCS dopo un warp (composizione esatta o rifit entro tolleranza). Il resampling non si ferma per il WCS: scrive lo stato `invalid` con motivo e residuo. Si fermano i consumatori che chiamano G-WCS (M3.p, M3.q; in M3.g un consumatore di prova nei test). Tolleranza del rifit in ADR-10, derivata prima della misura come frazione dichiarata dell'errore di centroide o del residuo di registrazione di C-05, griglia di punti fissa.
- B. Il resampling si ferma se il WCS d'ingresso esiste e non si può comporre. Blocca immagini senza bisogno di WCS (registrazione relativa) per un dato che nessuno usa: è un arresto senza causa scientifica.

**Esito: deciso dal coordinatore** (decisioni 5 e 6). G-WCS = controllo strutturale più stato; il resampling non si ferma per il WCS, scrive lo stato; si fermano i consumatori. Il WCS dell'uscita è quello del frame di riferimento e il composto del singolo frame è solo diagnostica nel report, senza soglia; con i soli modelli affini di P0 il rifit non è raggiungibile, quindi nessuna tolleranza del rifit né griglia di rifit in ADR-10 (resta la griglia fissa dei punti su cui si misura lo scarto diagnostico). La parte (1) di A comprende la coerenza del WCS con la geometria dell'immagine (`WCSAXES`, `NAXISn`); il caso resta in T-M3G-WCS-03. La parte (2) di A è sostituita dallo stato del WCS del riferimento. Divergenze registrate in §12 del piano.

**DECISA: A ristretta, coordinatore, punti 5 e 6** (l'opzione B è superata).

---

## L8. Card dipendenti dalla geometria in `header_cards`

**Domanda.** Che cosa succede alle card che descrivono la geometria dell'ingresso quando il resampling la cambia?

**Fatti.**
- Lo scrittore FITS riscrive `header_cards` verbatim (`fits.cpp:351-359`); la calibrazione copia nell'uscita le card del light salvo `ASTRPHAS` e `measure` (`calibration.cpp:750-752`). Oggi un'immagine ricampionata erediterebbe `CRPIX`, `CD`, `PC`, `CDELT`, `CROTA`, card SIP, `LTV`/`LTM`, `DATASEC`, `XORGSUBF`/`YORGSUBF` dell'ingresso.
- §8.6 (riga 1030): «Non si conserva un WCS vecchio su una geometria nuova».
- `XORGSUBF`, `YORGSUBF` sono interpretate (`roi_x`, `roi_y`, ADR-03 riga 61).
- Stessa classe di difetto, trovata dalla review: i metadati di campionamento diventano falsi con una scala ≠ 1. `XBINNING`/`YBINNING` sono interpretate (`fits_header.cpp:36`, campi `binning_x`/`binning_y`, `image.hpp:43-44`); `XPIXSZ`/`YPIXSZ` e `SECPIX`/`PIXSCALE` restano in `header_cards`. `SECPIX` è l'hint di scala che usa M3.p. I light di PUB-REG-01 hanno binning 2×2 (decisione 13).
- La griglia d'uscita P0 del resampling è la griglia del frame di riferimento, e l'uscita porta il WCS del riferimento (decisione 6).

**Opzioni.**
- A. Elenco chiuso in ADR-03.b (emendamento di G0a) delle card dipendenti dalla geometria e dal campionamento (WCS primario e alternativi `A`…`Z`, `WCSAXES`, SIP e `PV`, `LTV`/`LTM`, sezioni `DATASEC`/`TRIMSEC`/`BIASSEC`, `roi_x`/`roi_y`, `binning_x`/`binning_y`, `XPIXSZ`/`YPIXSZ`, `SECPIX`/`PIXSCALE`): tolte dall'uscita di ogni operatore che cambia geometria ed elencate nel report del nodo; quando la griglia d'uscita è quella di un frame di riferimento (il resampling P0), sostituite con quelle del riferimento (assenti se il riferimento non le ha), WCS compreso; le altre card passano invariate.
- B. Tutte le card dell'ingresso tolte dall'uscita del resampling. Perde metadati legittimi (esposizione, filtro restano campi interpretati, ma le card non interpretate andrebbero perse, contro F-IO-01).
- C. Stop se una card dipendente dalla geometria è presente. Ferma quasi ogni frame reale con WCS.

**Raccomandazione: A**, estesa ai metadati di campionamento. Toglie esattamente ciò che diventa falso, lo dichiara, scrive i valori veri dove sono noti (la griglia del riferimento) e conserva il resto; un caso a scala ≠ 1 in T-M3G-WCS-01. Fuori da M3.g: un crop che sposta l'origine a monte (crop dell'import RAW, M3.a) ha lo stesso problema con `CRPIX`; registrato come rinvio nel piano (§12, «Rinvii»), ID da assegnare dal coordinatore.

**DECISA: A, coordinatore, punto 76** (le opzioni B e C sono superate). Il testo è in ADR-03.b §b.20. Precisazioni del punto 76: (1) **sorgente del WCS**: il gruppo WCS dell'uscita viene dalla sorgente dichiarata dal punto 25, `header` (card del frame di riferimento) oppure `artifact` (artefatto `astro.wcs.v1` scritto con lo scrittore di G8), mentre le card di campionamento vengono sempre dall'header del frame di riferimento; (2) **elenco WCS completo**: `WCSAXES`, `WCSNAME`, `CTYPEi`, `CUNITi`, `CRVALi`, `CRPIXi`, `CDELTi`, `CROTAi`, `PCi_j`, `CDi_j`, `PVi_m`, `PSi_m`, `RADESYS`, `RADECSYS`, `EQUINOX`, `EPOCH`, `LONPOLE`, `LATPOLE`, `CRDERi`, `CSYERi` (con `CDELT` anche quando convive con `CD`) e le card SIP, in forma primaria e alternativa `A`…`Z`, più le sezioni IRAF `CCDSEC`, `DETSEC` e la somma `CCDSUM`; (3) **card strumentali fuori elenco** (per esempio `HIERARCH ESO DET WIN1 BINX`, `HIERARCH ESO DET CHIP1 PSZX`): non sono nell'elenco chiuso, passano invariate, e il limite è dichiarato in ADR-03.b §b.20 (nessun danno per il resampling P0 se tutti i frame vengono dallo stesso rivelatore con la stessa finestra); (4) **dato reale**: sul dato reale si verifica solo il gruppo WCS (con `CDELT` = fattore di binning e la sostituzione con il riferimento); i casi `XBINNING`, `XPIXSZ` e `SECPIX` restano sintetici in T-M3G-WCS-01, perché i light di PUB-REG-01 non portano `XBINNING`, `XPIXSZ`, `SECPIX` né `DATASEC`; (5) il crop dell'import RAW va come caso aggiuntivo di T-M3A-RAW-02 (crop dichiarato), rinvio del piano (§12).

---

## L9. Righe e pullback generici: casa e interfaccia

**Domanda.** Chi scrive il tipo «riga», la composizione e il pullback di ADR-17.b §b.1 e §b.4?

**Fatti.**
- ADR-17.b §b.1: ogni operatore ammesso su ingressi correlati espone righe come funzione pura; §b.4: covarianze fra pixel «per riferimento», pullback, `f_A`, funzione di covarianza locale. Unità che lo implementano (riga 109): M3.c (§b.2, §b.3, §b.9), M3.d (blocco fra canali), M3.g (§b.5), M3.h (§b.6), M3.k (§b.7).
- T-M3C-VAR-05 (M3.d) verifica il blocco fra canali `Σ w_c w_d v`, non il pullback; T-M3C-VAR-06 (M3.g) verifica pullback, covarianze fra uscite, somme d'apertura e `f_A`: è il primo test del pullback spaziale.
- Il valutatore per riferimento di M3.c (covarianza fra light con master comuni) è L10 della bozza M3.c (casa e interfaccia aperte).
- Nessun codice di righe esiste oggi (`grep` su `src/core`).

**Opzioni.**
- A. Tipo «riga» e funzione delle righe del debayer in M3.d (primo operatore che mescola posizioni); composizione e pullback generico in M3.g (G7), riusati da M3.h e successivi.
- B. Tutto in M3.g, comprese le righe del debayer (G7 tocca il codice di M3.d).
- C. Un'unità della base comune prima di M3.d.

**DECISA: A, coordinatore, punto 3** (le opzioni B e C sono superate).

**Esito: A, deciso dal coordinatore** (decisione 3). Il tipo «riga» lo crea M3.d, primo produttore, con l'identità del campione d'ingresso (chiave del nodo, piano, x, y) e l'ordine canonico, insieme alla funzione delle righe del debayer (la bozza M3.d offre la funzione in D6, `M3d.md`, unità D6 e §3, «Offerte a M3.e e seguenti»); composizione e pullback generico in M3.g (G7); M3.h (resampling, pila e misure sulla pila H7c/H7d, decisioni 23 e 27) li consuma. Nel modo flusso le righe del resampling includono `|det J|`. G4 costruisce le righe del resampling su quel tipo.

---

## L10. Ingressi ammessi e combinazioni vietate

**Domanda.** Quali immagini si possono ricampionare, e che cosa legge il job per le righe composte?

**Fatti.**
- ADR-17.b §b.8: resampling ammesso su `marginal` solo con riferimento; senza, `var.marginal_input` e 0 calcoli (T-M3C-VAR-11). §b.13: `multi_plane` senza blocco fra canali; un operatore che mescola i canali con varianza non è P0 (il resampling per piano non li mescola).
- ADR-03.b §b.3 riga 301: dopo il resampling `demosaic` è assente.
- CFA: ogni posizione porta un canale diverso; un kernel spaziale mescola i canali della CFA. Nessun testo ammette il resampling della CFA prima del debayer.
- ADR-17.b §b.5: per un RGB da debayer `ρ = R·D` fino alla CFA calibrata: servono piano di varianza della CFA (artefatto del nodo del debayer a monte) e righe del debayer.
- Un'immagine letta da file con `variance_scope = marginal` non ha riferimento (ADR-17.b §b.4).
- Un FITS importato con `VARIANCE` e senza `ASTRVSCP` ha la portata assente e `measure` con `variance.scope_unknown`: `io.import` conserva ciò che il file dichiara (deciso dal coordinatore, punto 16; ADR-03.b riga 327). Trattarla come `independent` con `Σ r² v` sarebbe un ripiego.

**Opzioni.**
- A. Ammessi: `mono` (`independent` o `marginal` con riferimento); `rgb` da debayer con riferimento; `rgb` e `multi_plane` `independent` per piano; senza varianza, solo segnale e coverage. Vietati con stop tipizzato prima di ogni calcolo: CFA (`resample.cfa_input`); `marginal` senza riferimento (`var.marginal_input`); varianza con portata assente (punto 16): non dichiarata `independent` e senza riferimento, quindi `unsupported`, `var.marginal_input`, 0 calcoli, caso in T-M3G-STOP-01. Il job legge dal DAG gli artefatti a monte che le righe composte richiedono (ADR-05 li ricostruisce), con la loro riverifica.
- B. Come A, ma gli RGB da debayer solo come `marginal` senza riferimento, cioè vietati. Esclude il percorso P0 a colori fino a M3.h.

**Raccomandazione: A.** È la tabella di ADR-17.b §b.8 così com'è; il costo è la lettura degli artefatti a monte, da contare nel modello di memoria (L11). Fase e linearità ammesse sono una domanda distinta (L15).

**Blocca altre slice.** La forma della funzione di risoluzione degli artefatti a monte usata da H9s di M3.h, N11 di M3.n, SH5b di M3.m, Q10 di M3.q. Da decidere prima di H9s, N11, SH5b e Q10 (in G1).

**DECISA: A, coordinatore, punto 76** (l'opzione B è superata). Precisazioni: (1) la varianza con portata assente di un FITS importato (punto 16) è uno stop `unsupported`, `variance.scope_unknown` (il codice di G6 e di M3.e), prima di ogni calcolo e con 0 calcoli, mai trattata come `independent`; il testo dell'opzione A (`var.marginal_input`) vale per il `marginal` senza riferimento; (2) con la riga `resample` di L15 la fase `prestacked` è bloccata, quindi il resampling non riceve mai una pila: il caso del punto 65 (b), covarianza da H7c, non si presenta in P0 ed è un limite dichiarato; (3) la funzione di risoluzione degli artefatti a monte è di G11 (punto 52 a), con T-M3G-RES-01; (4) un ingresso con coverage già presente (immagine già ricampionata) non è nella tabella di A: lacuna L16, decisa, sotto.

---

## L11. Residenza e modello di memoria del job

**Domanda.** Come sta in memoria il job di resampling, e qual è il minimo fattibile?

**Fatti.**
- BASE §2.4 e `plans/M3.md` («Base comune»): ogni job nuovo ha il suo modello in ADR-06 prima del codice, test minimo − 1 / minimo; il budget non cambia il risultato.
- Una fascia di righe d'uscita mappa in ingresso una fascia che cresce con la rotazione (a 90° l'intera immagine) e con l'alone del kernel.
- ADR-06 R3.2 (riga 202 e seguenti): blocchi di righe e checkpoint legati ai blocchi; spill dei RAW in B16.

**Opzioni.**
- A. Ingresso residente intero (campioni, maschera, varianza, blocco fra canali e, per le righe composte, gli artefatti a monte), uscita a blocchi di righe con scratch; minimo = ingresso + un blocco d'uscita per worker + tabelle; checkpoint per blocchi d'uscita.
- B. Ingresso letto per fasce calcolate dall'impronta del blocco d'uscita più l'alone. Memoria minore sulle traslazioni, nessun guadagno sulle rotazioni forti; piano più complesso.
- C. Residenza intera di ingresso e uscita, senza blocchi. Esclude il checkpoint.

**Raccomandazione: A.** Il picco è prevedibile dal preflight per ogni trasformazione, il checkpoint resta possibile e la lettura dell'ingresso segue il confine esistente. B si valuta solo se i benchmark di M3.s mostrano un problema.

**DECISA: A, coordinatore, punto 76** (le opzioni B e C sono superate). Il modello è scritto in ADR-06, «Estensione M3.g: piano del job del resampling»: ingresso residente intero con gli artefatti a monte e le tabelle; due residenze dell'uscita come per il debayer (`whole`, `blocks` con staging in scratch a blocchi di righe d'uscita); checkpoint sì, per blocchi d'uscita, col meccanismo di «Scratch e checkpoint del job» di R3.2 (richiede `blocks` e `scratch`); minimo fattibile = ingresso + tabelle + un blocco d'uscita per worker. Il punto 72 (c) vale: l'alone generale di ADR-06 non si applica, il resampling dichiara per ogni task l'insieme delle righe d'ingresso, che è sempre residente. Costanti non derivate (`Q_r`, `Q_c`, `T_tab`, `F_t`, `D`, `TPL`, `H_r`) come tetti con l'unità che le conferma e T-M3G-MEM-01 che le verifica; conti con `python3 -S tools/m3g_conti.py`. Il campo del piano di memoria nel registro dei tipi (punti 63 b e 67 b) è facoltativo: `warp.resample` lo riceve solo se un batch di M3.r lo contiene.

---

## L12. Percorso SIMD

**Domanda.** Il resampling ha un percorso AVX2, e come risponde al campo `simd`?

**Fatti.**
- ADR-07 righe 18-26: la ricetta contiene `simd` ∈ {`auto`, `scalar`, `avx2`}; `auto` con AVX2 presente risolve in `cpu_avx2`; `avx2` senza AVX2 → stop. Ogni percorso ha il bound della propria sequenza (ADR-09.b classe E).
- L5 della bozza M3.c (`M3c-lacune.md`, L5) pone la stessa domanda per le catene `.b` e raccomanda il precedente di B5, «Kernel dei due percorsi» (`docs/decisions/M3b-lacune.md` riga 428): codice scalare comune ai due percorsi, percorso nel campo `backend` del nodo, verifica con `ASTRO_TEST_SIMD=avx2` (T-M2R5-01) sulle stesse attese.
- Con A ogni ricetta con `simd = auto` (valore ammesso dalla ricetta di ADR-07, che contiene `simd` senza default implicito) si fermerebbe su qualunque macchina con AVX2.

**Opzioni.**
- A. Solo percorso scalare in P0; il campo `simd` del nodo accetta solo `scalar`, `auto` e `avx2` danno stop `unsupported` con codice proprio fino a un percorso AVX2 provato (emendamento ADR-07 in G0a).
- B. Percorsi scalare e AVX2 dalla prima unità, con bound separati e test per percorso.
- C. Codice scalare comune ai due percorsi, come B5 e M3c-lacune L5 A: `auto` risolve come dice ADR-07, il percorso risolto (`cpu_scalar` o `cpu_avx2`) si scrive nel campo `backend` del nodo e nella provenance, il kernel è lo stesso; verifica con `ASTRO_TEST_SIMD=avx2` sulle stesse attese. Nessun emendamento di ADR-07.
- D. `auto` risolto in `cpu_scalar` per un operatore senza percorso AVX2, scritto nella provenance (proposta della review). Cambia la regola di ADR-07 (`auto` con AVX2 presente → `cpu_avx2`): emendamento in G0a.

**DECISA: C, coordinatore, punto 76** (le opzioni A, B e D sono superate). Codice scalare comune ai due percorsi, `simd` ∈ {`auto`, `scalar`, `avx2`} obbligatorio nella ricetta senza default, percorso risolto nel campo `backend` del nodo e nella provenance, verifica con `ASTRO_TEST_SIMD=avx2` sulle stesse attese (T-M3G-DET-01). ADR-07 resta intatto. Un kernel AVX2 vero entra con la sua unità se i benchmark di M3.s lo chiedono.

**Raccomandazione: C.** A fermerebbe ogni ricetta `auto`; C non cambia metodo in silenzio, perché il kernel è lo stesso codice sui due percorsi e il percorso risolto è dichiarato, segue il precedente già in uso (B5) e si allinea a M3c-lacune L5; D richiederebbe un emendamento di ADR-07 senza guadagno. Un kernel AVX2 vero entra con la sua unità e il confronto fra percorsi se i benchmark di M3.s lo chiedono.

---

## L13. Dato reale PUB-REG-01

**Domanda.** Che cosa si verifica in M3.g sul dato pubblico, senza verità?

**Fatti.**
- `plans/M3.md` riga 107: dato reale di g «Come f (PUB-REG-01)»; riga 129: PUB-REG-01 blocca f e, a cascata, g.
- PUB-REG-01 è **acquisito** (decisione 13; il record nel worktree, `docs/datasets/PUB-REG-01.md` riga 3, dice ancora «DA ACQUISIRE», superato): 48 file ESO EFOSC2 in `data/public/eso-092.D-0449A/`, record nel checkout principale in attesa di commit; i test leggono i FITS decompressi in `data/public/eso-092.D-0449A/fits/` e ne verificano lo SHA-256 dal record, nessuna decompressione nei test né nel prodotto (deciso dal coordinatore, punto 24). I light hanno WCS TAN nelle card (0,2408 arcsec/pixel), binning 2×2, 1030×1030; gli hash identificano la copia acquisita e i test non riscaricano. I 10 bias del mattino sono di un altro programma con lettura diversa.
- ADR-09.b classe R: dato reale senza verità, ripetibilità e coerenza.
- La differenza fra il flusso d'apertura prima e dopo il resampling sulla stessa realizzazione contiene termini deterministici che la varianza propagata non contiene: fuga di flusso al bordo dell'apertura e discretizzazione del kernel su stelle sottocampionate.

**Opzioni.**
- A. Sui frame registrati da M3.f: (1) flusso d'apertura delle stelle non sature prima e dopo il resampling nel modo flusso, differenza contro l'incertezza propagata per pullback più un termine di modello deterministico (fuga al bordo dell'apertura, discretizzazione) maggiorato nel protocollo G2 prima della misura; se non si sa maggiorare, il criterio lo dichiara come limite e si restringe alle stelle con apertura e campionamento per cui il termine è trascurabile secondo il bound di C-06; (2) coverage e bordi coerenti con la trasformazione; (3) uscita con il WCS del frame di riferimento (decisione 6) e scarto diagnostico fra il WCS composto di ogni frame e quello del riferimento riportato; card di campionamento (binning 2×2) secondo L8. Criteri e statistiche nel protocollo G2, prima della misura.
- B. Solo esecuzione senza errori e metadati completi.

**Raccomandazione: A** (criterio (1) con il termine di modello, criterio (3) secondo la decisione 6). Usa il dato per ciò che può dire senza verità (coerenza fra flusso e incertezza dichiarata) e non lo presenta come verità; B non verifica nulla di scientifico.

**DECISA: A, coordinatore, punto 76** (l'opzione B è superata), con due precisazioni. (1) T-M3G-REAL-01 dichiara `saturation_adu` = 65535 dal record di PUB-REG-01 (punto 64) nella ricetta della calibrazione `.b` e verifica «saturazione valutata» come primo controllo, come il punto 61 (a); «non satura» significa che nessun pixel dell'apertura ha il bit di saturazione. (2) Il criterio (3) si riduce secondo L8: sul dato reale si verifica solo il gruppo WCS (`CDELT` = fattore di binning) e la sostituzione con il riferimento; le card di campionamento `XBINNING`, `XPIXSZ`, `SECPIX` non sono nei light di PUB-REG-01 e restano sintetiche. Lettura con il supporto comune di S2c (punto 63 d).

---

## L14. Maschere nel perimetro

**Domanda.** «Maschere» nella riga di `plans/M3.md` include le maschere fotografiche?

**Fatti.**
- `plans/M3.md` riga 81: «coverage, bordi, maschere». ADR-03.b §b.7: `invalid_mask`, `edit_mask`, `coverage_plane`, `variance_plane` tipi distinti; `edit_mask` non legge né scrive invalidità o coverage.
- M3.j (`plans/M3.md` riga 84): maschere fotografiche, generatore derivato, policy di riordino (P-REORDER, G-MASK).
- C-05 campo 7 e §8.6 (riga 1028): «Il trasferimento di una maschera usa la stessa mappatura di coordinate, ma resta un trasferimento di maschera».

**Opzioni.**
- A. M3.g trasferisce la maschera d'invalidità (bit) e offre la funzione di mappatura `T_out_to_in`; le maschere fotografiche dopo un riordino restano di M3.j (F-POST-08.a.1, G-MASK).
- B. M3.g ricampiona anche le `edit_mask` presenti nel progetto.

**Raccomandazione: A.** `image` non porta `edit_mask`; il loro ricalcolo dopo un cambio di geometria è la policy di riordino di M3.j. Rinvio registrato in §12 del piano.

**DECISA: A, coordinatore, punto 76** (l'opzione B è superata). La sezione «Maschere» di ADR-10 la scrive M3.j in J0 (punti 29 e 67 c).

---

## L15. Riga `resample` della tabella operazione × fase × linearità

**Domanda.** Quali fasi e quali linearità ammette il resampling, con quale fase d'uscita, e dove si controlla?

**Fatti.**
- ADR-03.a «Tabella di compatibilità operazione × fase × linearità» (`ADR-03-pixel-maschere.md` righe 165-171): scritta prima del codice, applicata da `require_operation_allowed` nel preflight prima di ogni lettura di campioni; operazione non ammessa → `incompatible` senza output. Oggi le righe sono `inventory`/`preview`/`export_bundle`, `master_create`/`calibrate`, `linear_ancestor_required`, più le tre righe della calibrazione `.b` di ADR-03.b §b.14 (righe 495-513). Nessuna riga `resample`.
- ADR-03.b §b.13 (riga 493): calibrazione, stacking e analisi sono righe della tabella, che i contratti di stacking e di analisi estendono.
- `linearity_class` `unknown` non è mai trattata come `linear` (ADR-03 riga 155). `process_phase` ∈ {`raw`, `calibrated`, `prestacked`}.
- Le bozze vicine aggiungono la propria riga: M3.d `demosaic` (`M3d-lacune.md` L2 A: fase `calibrated`, linearità `linear`, `raw` e `prestacked` → `op.phase_blocked`); M3.h `stack` (`M3h-lacune.md` L9 A: fase `calibrated`, linearità `linear`, uscita `prestacked`).
- `require_operation_allowed` → `operations.cpp`, `calibration.cpp`, `calibration_analysis.cpp`, `calibration_job.cpp`, `master.cpp` e 3 file di test (`codegraph impact`, albero `2f4d34e`): aggiungere una riga è una modifica di confine condiviso.

**Opzioni.**
- A. Riga `resample`: fase `calibrated`, linearità `linear`; fase d'uscita `calibrated` (il resampling non impila e non calibra); `raw` e `prestacked` → `op.phase_blocked` (limite dichiarato: un contratto successivo, per esempio C-09 di M3.k, può estendere la riga con le sue fixture); `nonlinear` e `unknown` → `op.linearity_blocked`, la fase controllata per prima. Preflight in G11, casi in T-M3G-STOP-01.
- B. Come A, con `prestacked` ammessa e fase d'uscita uguale a quella d'ingresso. Apre il resampling di immagini impilate altrove (allineamento di canali) prima che un contratto ne fissi fixture e varianza (`prestacked` importata ha di solito varianza assente o `unknown`).
- C. Nessuna riga: il resampling non controlla fase e linearità. Viola la regola di ADR-03.a (ogni operazione ha la sua riga prima del codice).

**Raccomandazione: A.** È coerente con le righe `demosaic` e `stack` delle bozze vicine, ferma prima di ogni lettura i casi che il contratto non copre (immagini non lineari, dove flusso e varianza propagata non hanno significato, e fasi senza fixture) e lascia l'estensione a chi ne scrive il contratto. Emendamento di ADR-03.b §b.14 in G0a, con review.

**Blocca altre slice.** I6 e R1 di M3.h, quindi L9 di M3.h e a cascata la riga di I3 di M3.i. Da decidere prima di I6 e R1 di M3.h (in G0a).

**DECISA: A, coordinatore, punto 76** (le opzioni B e C sono superate). La riga `resample` è scritta in ADR-03.b §b.14 (G0a, dopo la riga `demosaic` di M3.d, nella catena d → g → h del punto 65 a): fase `calibrated`, linearità `linear`, fase d'uscita `calibrated`; `raw` e `prestacked` → `op.phase_blocked`; `nonlinear` e `unknown` → `op.linearity_blocked`, la fase per prima. Q13 di M3.q, che usa G4 e G6 senza il preflight di G11, dichiara fase e linearità dei suoi ingressi (nota nelle offerte a M3.q). Test: T-M3G-STOP-01.

## L16. Ingresso con coverage già presente (trovata in G0a)

**Domanda.** Che cosa fa il resampling di un'immagine che porta già una coverage (un'immagine già ricampionata, o l'uscita di un altro operatore geometrico)?

**Fatti.**
- La tabella di L10 A non nomina l'ingresso con coverage; la riga `resample` di L15 A ammette fase `calibrated` e linearità `linear`, e l'uscita del resampling è `calibrated` e `linear`: un secondo resampling passerebbe il preflight.
- ADR-03.b §b.5: la coverage è la frazione geometrica dell'impronta di un pixel d'uscita coperta da campioni validi dell'ingresso; C-01.b C7.2: la coverage nasce negli operatori geometrici.
- La coverage dell'ingresso è una frazione per cella, non un insieme: la coverage esatta di un secondo ricampionamento richiederebbe di sapere quale parte di ogni cella d'ingresso è coperta, e la sola frazione non lo dice.
- Il modello di memoria di ADR-06 «Estensione M3.g» assume `P` del solo `frame`; con una coverage in ingresso `P` la contiene (G10 estende `fits_plan.peak_bytes`), ma il resampling non la legge.

**Opzioni.**
- A. Stop `unsupported`, `resample.input_coverage`, prima di ogni calcolo e con 0 calcoli: un doppio ricampionamento non è P0; per allineare e ricampionare più volte si compongono le trasformazioni in un solo passo.
- B. L'ingresso con coverage < 1 sulle celle si tratta come validità dei campioni (cella valida solo con coverage 1): semantica nuova, non definita da nessun testo, che scarta campioni validi.
- C. Composizione della coverage per prodotto delle frazioni: non esatta in generale, contro la definizione geometrica di §8.6.2.

**Raccomandazione: A.** È l'unica che non inventa una coverage composta né scarta dati; non richiede nulla all'ingresso `independent` o `marginal` di L10. Test: T-M3G-STOP-01 (un caso, 0 calcoli). 

**DECISA: A, coordinatore, revisione di G0a** (le opzioni B e C sono superate). Stop `unsupported`, `resample.input_coverage`, 0 calcoli, sulla **presenza** del campo `coverage` e non sui suoi valori (anche con coverage tutta 1, come `calib.coverage_input` della calibrazione), dopo fase e linearità; vale anche per la funzione pura di G6 chiamata senza preflight (Q13 di M3.q). Regola scritta nella riga `resample` di ADR-03.b §b.14. Unità: G6 (funzione pura) e G11 (preflight). Test: T-M3G-STOP-01. Nota per C-06 (G1): campo 9 con il caso, campo 10 con il codice. Limite dichiarato di M3.g, senza ID di rinvio: il ricampionamento a più passi fuori dai mosaici è elencato fra le divergenze di `plans/M3g.md` §12 e M3.s lo porta al Gate M3; F-STK-08 copre solo i mosaici.

---

## Stop e costanti introdotti da G0a

Ogni costante non derivata è un tetto dichiarato con l'unità che lo conferma e il test con ID che lo verifica; ogni stop nuovo ha un test con ID. `python3 -S tools/m3g_conti.py` controlla ogni valore nel suo posto.

| Costante | Valore | Tetto di | Unità che la conferma | Test |
|---|---|---|---|---|
| `Q_r` | 192 | byte di una voce di riga (`sample_ref`, chiave sull'heap e peso f64; da confermare sul tipo vero) | G4, G7 | T-M3G-MEM-01 |
| `Q_c` | 64 | byte di una cella dell'impronta (indice, area f64, validità) | G5 | T-M3G-MEM-01 |
| `T_tab` | 1 048 576 | byte delle tabelle dei kernel e della tabella di Lanczos | G4 | T-M3G-MEM-01 |
| `F_t` | 16 384 | byte di accumulatori e scalari di un task | G6 | T-M3G-MEM-01 |
| `H_r` | 12 800 000 | byte dell'header del frame di riferimento (`2·max_hdus·max_header_cards·80`) | G11 | T-M3G-MEM-01 |
| `D` | 1 048 576 | byte del buffer di lettura dello staging nel `finalize` | G11 | T-M3G-MEM-01 |
| `TPL` | formula di ADR-06 «Estensione M3.g» | byte del modello di header di una riga con cinque data unit | G11 | T-M3G-MEM-01 |
| `max_file_bytes` | 34 byte per campione | limite del lettore FITS con `COVERAGE` (8 720 MiB) | G10 | T-M3A-TYP-11 |

| Stop | Categoria | Dove | Unità | Test |
|---|---|---|---|---|
| `resample.parity` | `invalid_input` | L5, punto 88 | G4, G11 | T-M3G-STOP-01 |
| `resample.row_invalid_sample` | `invalid_input` | L3, punto 76 | G4 | T-M3G-STOP-01 |
| `resample.param.footprint_cells` | `invalid_input` | ADR-06 «Estensione M3.g», Ingresso | G11 | T-M3G-MEM-01 |
| `resample.footprint_over_cap` | `limit_exceeded` | ADR-06 «Estensione M3.g», Stop | G11 | T-M3G-MEM-01 |
| `resample.checkpoint_scratch` | `invalid_input` | ADR-06 «Estensione M3.g», Stop | G11 | T-M3G-MEM-01 |
| `fits.conserved_quantity` | `unsupported` | ADR-03.b §b.9, §b.20 | G8 | T-M3G-META-01 |
| `fits.wcs_status` | `unsupported` | ADR-03.b §b.9, §b.20 | G8 | T-M3G-WCS-01 |
| `fits.wcs_status_reason` | `invalid_input` | ADR-03.b §b.9, §b.20 | G8 | T-M3G-WCS-01 |
| `image.coverage` (dimensione del buffer) | `invalid_input` | ADR-03.b §b.5, §b.9 | G10 | T-M3A-TYP-07 |
| `variance.scope_unknown` (stop del resampling) | `unsupported` | L10 | G6 | T-M3G-STOP-01 |
| `resample.cfa_input` | `unsupported` | L10 | G6, G11 | T-M3G-STOP-01 |
| `resample.input_coverage` | `unsupported` | L16, ADR-03.b §b.14 | G6, G11 | T-M3G-STOP-01 |

---

## Review del piano

- Giro 1: FAIL (12 MED). Artefatto: `.omc/artifacts/ask/review-M3g-plan-round1-claude-20261111-1546.md`.
- Giro 2: PASS (8 LOW chiusi). Artefatto: `.omc/artifacts/ask/review-M3g-plan-round2-claude-20261111.md`.

## Riconciliazione delle interfacce

Riconciliazione con `docs/decisions/M3-interfacce.md` (punti 1-46) e con le sezioni delle interfacce delle altre bozze; i piani di M3.r e M3.s sono citati solo per sezione. Nessuna scelta del piano è stata riaperta.

Punti applicati (modifiche):
- Punti 9 e 32: gate con i due comandi `trace.py check` espliciti (`build/dev` + `tmp/dev-full-junit.xml`, `build/release` + `tmp/release-junit.xml`), uscita 0 e «0 non coperti»; `--step trace` informativo. Piano §9 punto 7 e §13.
- Punti 10, 18, 34: «partire prima» non è «fondere prima»; i test rossi restano nel ramo dell'unità fino al codice. Piano §2 e tabella delle fasi di §5.
- Punti 13 e 24: PUB-REG-01 letto dai FITS decompressi di `fits/` con SHA-256 verificato, nessuna decompressione. Piano G13, §7 «Dato reale», §9 punto 6, §11; L13 qui.
- Punti 14 e 26: unità E4j nominata; `astro.registration.v1` letto col lettore F6 di M3.f, nessun lettore proprio. Piano §2, §5 (dipendenze), G11, §8 L5, «Interfacce» (da M3.e, da M3.f); L5 qui.
- Punto 16: varianza con portata assente di un FITS importato mai trattata come `independent`; opzione A di L10 estesa (stop `variance.scope_unknown`, 0 calcoli; `var.marginal_input` resta per il `marginal` senza riferimento), caso in T-M3G-STOP-01. Piano G6, §7, §8 L10; L10 qui, decisa al punto 76.
- Punto 29: maschere rinviate alla sezione «Maschere» di ADR-10 scritta da M3.j (J0); alpha ad ADR-03.b. Piano G0b, offerte a M3.j.
- Punti 36 e 45: ordine degli emendamenti e del codice sui file condivisi secondo la catena dei gate (M3.c, M3.d prima; M3.h, M3.k, M3.j dopo; ADR-10 nasce in G0b). Piano §5.
- Punti 6, 25 e 46: artefatto `astro.wcs.v1` (card della rappresentazione FITS con `CRPIX` in base 1, keyword di stato, geometria, identità dell'immagine), letto col `json` di E4j, `input_formats()` invariato; contratto in G0b, scrittore unico in G8 chiamato da M3.p; G11 verifica identità e geometria dell'artefatto. Piano G0b, G8, G11, §7 (WCS-01, WCS-04, STOP-01), §8 L6, «Interfacce»; L6 qui.
- Riferimento al file delle decisioni aggiornato (`docs/decisions/M3-interfacce.md`) in testa al piano e a questo file.

Punti verificati, già applicati, senza modifiche: 1, 2 e 30 (T-M3A-TYP-11 solo in M3.g, G10), 3, 4, 5, 7, 23, 27. Non pertinenti a M3.g: 8, 11, 12 (nessun catalogo), 15, 17, 19, 20, 21, 22, 28 (gli oracle di G3b sono già scritti nei test), 31, 33, 35, 37-41, 43, 44. Punto 42: non applicato; superata da L1 per Lanczos (tabella fissa, il prodotto non chiama `sin`); M3.g usa le trigonometriche della TAN (`sin`, `cos`, `atan2`, `asin`), non fra le quattro adottate e con K2 dopo il Gate M3.g; chiuso dal punto 52 (b): libm con le tolleranze dei contratti, nessuna dipendenza da K2.

Richieste di altre slice accolte:
- M3.q (R3 del suo rapporto): formato d'ingresso dell'artefatto WCS. Chiusa dal punto 46; offerte a M3.q aggiornate (lettore di G8 per QS1, conversioni, fornitore, funzioni per Q13).
- M3.f (§3, «Offerte a M3.g», riga «Lettore»): G11 riusa il lettore di F6.
- M3.k (IK11): lettura a blocchi di `COVERAGE` in `fits_block_source`. G10, caso in T-M3A-TYP-07.
- M3.l (§3, AT2), M3.m (E2, C2, SH5b), M3.n (X3), M3.i (E0, E2, I6b), M3.q (Q6b): fornitore della covarianza per riferimento su catene di righe, con `Cov` fra piani e insieme `D` dichiarato; H7c lo estende alla pila con la stessa interfaccia. G7, test nuovo T-M3G-PB-01 (classe E, regola I), oracle in G3b, mappa (F-REG-03, ADR-17.b).
- M3.h (I6): campione e varianza NaN sui pixel d'uscita invalidi. G5, offerte a M3.h.
- M3.h (I5, I7, I8, R1, R3): già soddisfatte; R1 convergente con L15 A.
- M3.p (§13; PU4, PU7, PU8): costruzione del WCS, conversioni pixel ↔ cielo e proiezione TAN come funzioni pure; scrittore unico di `astro.wcs.v1`. G8, T-M3G-WCS-01 (parte conversioni in classe E, emendamento della riga C-06 di ADR-09.b in G0a).
- M3.p e M3.q (QS1): l'artefatto WCS è dell'immagine di riferimento e sulla sua griglia; G11 lo verifica nel preflight. G11, T-M3G-STOP-01.
- M3.r (sezione delle interfacce): report versionato `astro.resample_report.v1` (nome proposto). G11, T-M3G-DET-01.
- M3.n (D6): funzione di risoluzione degli artefatti a monte richiesti dalle righe esposta da G11 (primo job che la usa); conflitto di casa col D6 di M3.n segnalato nel rapporto.
- M3.j (§3): `T_out_to_in` non usata in P0; offerta lasciata e annotata.
- M3.s (sezioni Export e fuzz): coverage, card WCS, grandezza conservata già offerte; fuzz del lettore di `astro.wcs.v1` aggiunto a T-M3G-WCS-04.

Richieste non accolte:
- M3.q Q13 (implicita): ricampionare frame SDSS sulla griglia del frame r con G4, G6 senza dire da dove viene la trasformazione. G4 accetta solo i modelli P0 (punto 5) e non ricava una trasformazione da una coppia di WCS: M3.q deve fornire una trasformazione affine (per esempio da M3.f). Annotato nelle offerte a M3.q; nessun cambio in M3.g.

Review incrociata dei piani di M3 (punti 61, 63, 65):
- Punto 61 (c): l'oracle di G3b è `tests/fixtures/syn_warp_scene_oracle.hpp` col test `tests/unit/test_syn_warp_scene_oracle.cpp`; `syn_warp.hpp` e `syn_warp_oracle.hpp` restano di F2c di M3.f. Piano §3, G3a, G3b.
- Punto 65 (a): catena d → g → h → k → j → i → l → m per `operations.*` e le tabelle ordinate; H3 di M3.h dopo il ff del Gate M3.g. Piano §5.
- Punto 65 (b): la covarianza su ingressi che discendono da una pila viene dal fornitore H7c di M3.h; G7 vale per le catene senza pila; H7a chiama la funzione di ammissione di G7. Piano G7, offerte a M3.i…M3.n.
- Punto 65 (c): il resampling non si ferma per il WCS; la pila di M3.h chiede solo stato e WCS identici, senza G-WCS. Piano, offerte a M3.h.
- Punto 63 (d): T-M3G-REAL-01 legge `data/public` con il supporto comune di S2c di M3.s. Piano G13.
- Punto 63 (a): nessuna modifica; nessuna unità di codice di M3.g si fonde prima del ff del Gate M3.f, prerequisito di registro.
- Rinvio inesistente a M3.p P8 tolto da L7 e da G0b; ogni lacuna che blocca altre slice dice quali unità e «da decidere prima di».

Decisioni del punto 76 e del punto 88 (registrate in G0a):
- Punto 76: L1 = A, L2 = A, L3 = A, L4 = A, L6 = A + D + E, L8 = A, L10 = A, L11 = A, L12 = C, L13 = A, L14 = A, L15 = A, con le precisazioni riportate nelle righe «DECISA»; `plans/M3a.md` riga 232 annotata come superata; piano M3.g (tabella dei rinvii di §12, offerte a M3.s) allineato alla keyword propria `ASTRCONS`, con l'unità in `BUNIT`.
- Punto 88: regola di parità della registrazione (`T∘F`, `F = diag(1, −1)`, campo mancante → stop `resample.parity`) in L5, nelle unità G4 e G11 del piano e in T-M3G-SIG-02, T-M3G-STOP-01, T-M3G-E2E-01.

Passaggio finale (decisioni arrivate dopo la riconciliazione):
- Punti 8 e 26, nota del piano M3.f riconciliato (§3, «Offerte a M3.g»): «residui» tolti dal riepilogo dell'artefatto `astro.registration.v1`; residui, match e supporto del fit stanno nel report di M3.f e G11 non li legge. Piano «Interfacce», Da M3.f; L5 qui (esito).
- Punto 52 (a): G11 dichiarata proprietaria della funzione di risoluzione degli artefatti a monte delle righe; consumatrici H9s di M3.h (che la estende alla pila), N11 di M3.n, SH5b di M3.m, e attraverso H9s M3.l DN5b e M3.q Q10. Test nuovo T-M3G-RES-01 in G11, nella tabella dei test e nella mappa (F-REG-03, ADR-17.b). Piano G11, offerte a M3.h e a M3.i…M3.n.
- Punto 52 (b): nessuna dipendenza da K2; la riga del punto 42 qui sopra lo registra.
- Richiesta di M3.n D6 (sopra, «conflitto di casa»): chiusa dal punto 52 (a), casa in G11.
