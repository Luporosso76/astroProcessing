# Lacune di M3.k: domande aperte per il coordinatore

Stato: **DECISE**: L1…L19 dal coordinatore al punto 78 di `docs/decisions/M3-interfacce.md` (citato come «punto N» = punto N di quel file), L6 anche al punto 42 per la valutazione e la fonte del bound, C2 al punto 62 (c); L10 decisa insieme a L12 di M3.l (punto 62 f). Fatti, opzioni e raccomandazioni restano scritti sotto; ogni lacuna porta in fondo la riga «Esito: DECISA» con le precisazioni del punto 78, il testo che la recepisce e le unità che la applicano, e le opzioni superate sono dichiarate tali. Le decisioni sono registrate nell'unità K0; gli emendamenti di K0 le recepiscono in ADR-03.b §b.14, ADR-06 «Estensione M3.k», ADR-17.b §b.7, §b.8, §b.12 e ADR-09.b §b.4 (riga C-09); il contratto C-09 (K2b) e la parte colore di ADR-10 (K1) recepiscono le altre. Le scelte di K0 dove il punto 78 lascia margine e le lacune nuove trovate in K0 sono in fondo («Scelte di K0», «Lacune nuove di K0»). Nessuna richiede l'utente: non toccano GUI, licenze irreversibili, costi o credenziali. I numeri del protocollo di L10 e del dominio di `Δ_max` si riproducono con `python3 -S tools/m3k_conti.py`; quelli di L7 li riproduce e li controlla nel contratto lo script dei conti di C-09 (K2b).

Fonti dei fatti: `ASTRO_POSTPROCESSING_PLAN_v2.2.1.md` (§7.13, §8.13-§8.14, §10.10 C-09, §10.10.1, §11.7 righe 1881-1885, §11.11, §18.4, §20 ADR-10, §21.5, appendice D); `docs/contracts/ADR-17-varianza.md`, `ADR-03-pixel-maschere.md`, `ADR-09-algoritmi.md`, `ADR-07-cpu-simd.md`, `BASE-confini.md`, `ADR-06-budget-scheduler.md`; bozze in sola lettura di M3.c, M3.d, M3.e, M3.g, M3.h, M3.j, M3.l (`.claude/worktrees/m3<y>-plan/`); decisioni del coordinatore sulle interfacce (`docs/decisions/M3-interfacce.md`, punti 1-46, 47 a-c, 55 c, 58, 62, 63); codice del checkout principale al commit `2f4d34e` (`image.hpp`, `image.cpp`, `operations.hpp`, `operations.cpp`, `job_types.hpp`, `fits_blocks.hpp`, `fits_header.cpp`, `calibration.cpp`, `master.cpp`; `tools/check_job_types.py`, `tools/trace.py`, `tools/check.sh`). Ricerca di testo normativo: `grep -rn "C-09\|ADR-10\|asinh\|M3\.k\|G-NOISE-NL\|bilanciamento\|gamut" docs/contracts docs/decisions` dà solo ADR-09.b righe 11, 41, 65, 132; ADR-17.b righe 109, 230, 285-290, 303, 376, 406, 408; ADR-03.b righe 301 e 490; `docs/decisions/README.md` riga 24. C-09 e ADR-10 non esistono in `docs/contracts/`.

Decise tutte prima di K0 (punto 78). Recepite dagli emendamenti di K0: L2, L3 (ADR-06 «Stop»), L4, L5, L6 (riferimento R-B: deviazione da ADR-09.b riga C-09), L9, L10 (esiti e protocollo, per il dominio di `Δ_max` in ADR-17.b §b.12), L12, L13 (perimetro di ADR-06 «Estensione M3.k»), L16; da K1: L14, L18; da K2b: L1, L2, L3, L4, L5, L6, L7, L8, L10, L11, L13 (C-09 campo 8), L15, L17, L18, L19; da K5: L13, L16. K2a (adozione di CORE-MATH, punti 42 e 103) e KM (campo del piano di memoria, firma al punto 78) non hanno lacune.

---

## L1. Formulazione P0 di livelli e curva

**Domanda.** Quali formule hanno livelli e curva di F-POST-02.a, e una curva vale per canale o per tutti i canali insieme?

**Fatti.**
- F-POST-02 (riga 1881): «curve, livelli e istogram stretch con black point e white point; il clipping è segnalato».
- C-09 campo 1 (riga 1491): «Curve, livelli e STF hanno formule proprie», non date. Campo 4: «STF, asinh, GHS, curve, livelli». STF è la primitiva di display F-POST-01 (M4.a, riga 3213).
- ADR-09.b riga k (riga 41) nomina come formulazione P0 della famiglia solo l'asinh cromatico; §b.1 (righe 13-27): una sola formulazione P0 per famiglia, più metodi solo se stimano la stessa grandezza.
- ADR-17.b §b.7 (riga 286): per una curva serve `f'` ovunque, con la derivata unilaterale di modulo maggiore nei punti non derivabili.
- §10.10.1 (riga 1514): l'asinh per canale «non è il P0 cromatico», è un percorso di visualizzazione dichiarato; riga 1516: `k` diverso per canale «non ammesso senza una motivazione e un test di tinta». Entrambi rinviati nel piano, §14.

**Opzioni.**
- A. Livelli affini `y = (x − b)/(w − b)` con `b < w` dichiarati e politica del fuori intervallo (L3); curva monotona per canale a cubiche di Hermite con le pendenze di Fritsch e Carlson (F. N. Fritsch, R. E. Carlson, «Monotone Piecewise Cubic Interpolation», SIAM J. Numer. Anal. 17(2), 1980; da leggere, NC-15), punti di controllo strettamente crescenti in `[0, 1]²` sul dominio normalizzato dai livelli; una curva per canale o la stessa su tutti, dichiarato; `f'` continua, `f''` discontinua ai nodi (dichiarato per il regime di L10). Nessun asinh per canale come operatore.
- B. Come A, ma curva lineare a tratti: derivata discontinua ai nodi, più punti fuori regime per G-NOISE-NL.
- C. Spline cubica naturale: non monotona in generale, contraria al campo 1 («trasformazione monotona»).
- D. Aggiungere i mezzitoni (funzione di trasferimento razionale) ai livelli: una terza forma con parametri propri, non richiesta dal testo.

**Raccomandazione: A.** Monotonia garantita per costruzione, derivata continua (meno pixel fuori regime), formula pubblica elementare. Le tre trasformazioni (livelli, curva, asinh) non sono metodi alternativi dello stesso stimando: la regola di ADR-09.b §b.1 non è violata, e K2 lo scrive.

**Esito: DECISA: A**, coordinatore, punto 78. Livelli affini `y = (x − b)/(w − b)` con `b < w` e politica del fuori intervallo di L3; curva monotona per canale a cubiche di Hermite con le pendenze di Fritsch e Carlson, una curva per canale o la stessa su tutti, dichiarato; nessun asinh per canale come operatore (le opzioni B, C e D sono superate). Testo: C-09 campi 1, 3, 6 (K2b), con la frase che le tre trasformazioni non sono metodi alternativi dello stesso stimando (ADR-09.b §b.1). Unità: K6 (operatori), K4b (oracle); test T-M3K-C09-05, T-M3K-C09-08.

---

## L2. Linearità, unità, grandezza conservata e portata dell'uscita

**Domanda.** Quando l'uscita di un operatore di M3.k è `linear`, che unità ha, che ne è della grandezza conservata di M3.g, e quale `variance_scope` porta con `k = 0`?

**Fatti.**
- §7.13 (righe 849-852): l'operatore dichiara capability prodotte e revocate (`linear`, `measure_ready`, `display_ready`) e i cambi di unità e linearità.
- ADR-03.a riga 12 (`pixel_unit`): «nessuna operazione la cambia in silenzio». `measure_limits` (`image.cpp:332`) aggiunge `linearity.nonlinear` da `lin`.
- C-09 campo 10 (riga 1500): `k = 0` è «il caso analitico legale identità».
- ADR-17.b §b.7 (righe 288-289): curva per canale → portata invariata, perché `J_p` è diagonale; mescolamento dei canali → `marginal`, perché un `J_p` non diagonale crea covarianze fra canali. Con `k = 0` (`g ≡ 1`, `g' ≡ 0`) il Jacobiano rispetto ai campioni è `Id/a` (`Id` matrice identità): diagonale per ogni `s` e `a`. Su `mono` il Jacobiano è 1×1, cioè una curva di un solo canale; ADR-17.b §b.4 ammette il blocco fra canali solo con `layout = rgb`.
- Livelli senza clipping sono affini: la risposta resta lineare nel flusso, con offset e scala; con clipping no. Il bilanciamento è una scala per canale.
- Bozza di M3.g, L2: grandezza conservata `flux` o `surface_brightness` dichiarata nell'immagine o nel report.

**Opzioni.**
- A. Linearità funzione del tipo, dei parametri e della linearità dichiarata dell'ingresso, mai dei dati (nessun operatore rende `linear` un ingresso `nonlinear`; gli esiti sotto valgono su ingresso `linear`): bilanciamento → `linear`; livelli con politica `keep` (nessun clipping) → `linear` con offset e scala registrati; livelli con clipping, curva e asinh con `k > 0` → `nonlinear`; asinh con `k = 0` → `linear` (affine se `s ≠ 0` o `a ≠ 1`), portata invariata per ogni `s` e `a` (Jacobiano diagonale), e con `s = 0`, `a = 1` uscita bit-identica; gamut → `nonlinear` per ogni politica. Portata e blocco: Jacobiano diagonale (bilanciamento, livelli, curva, asinh su `mono`, asinh con `k = 0`, gamut `clip_per_channel`) → portata invariata, blocco come per la curva per canale (ADR-17.b §b.4) e mai su `mono`; Jacobiano non diagonale (asinh `rgb` con `k > 0`, gamut `scale_common`) → `marginal` e blocco presente. Unità: bilanciamento invariata; livelli, curva e asinh `dimensionless`. Grandezza conservata: resta col bilanciamento (scala dichiarata per canale), decade con ogni operatore che cambia unità.
- B. Ogni operatore di M3.k produce `nonlinear`. Semplice, ma falso per `k = 0` e per i livelli affini, e blocca a valle gli operatori che richiedono un antenato lineare senza motivo.
- C. Linearità decisa dai dati (`nonlinear` solo se un pixel è stato clippato): lo stato dipenderebbe dai valori, la chiave del nodo no.

**Raccomandazione: A.** Dichiarativa, verificabile in B (T-M3K-C09-02, T-M3K-INV-01), coerente con «`k = 0` identità». Emendamento di ADR-17.b §b.7 in K0: portata invariata e nessun blocco nuovo per ogni Jacobiano diagonale (asinh con `k = 0` per ogni `s` e `a`, asinh su `mono`, gamut `clip_per_channel`); `marginal` e blocco solo per `rgb` con Jacobiano non diagonale.


**Blocca altre slice.** I3 di M3.i, J6b di M3.j, DN4 di M3.l, X9 di M3.n. Deciso al punto 78 (esito sotto).

**Esito: DECISA: A**, coordinatore, punto 78 (le opzioni B e C sono superate). Precisazioni del punto 78: la regola «linearità e portata d'uscita = f(tipo, parametri)» la verifica la suite di conformità dalla voce del registro (punto 72 a), non `operator_output_invariants_hold`; la grandezza conservata che decade è un campo assente dichiarato (punto 76, L2); X9 di M3.n si allinea (livelli `keep` e asinh con `k = 0` sono `linear` su ingresso `linear`). Precisazione di K0 (scelta 11): la linearità dell'uscita è funzione del tipo, dei parametri e della linearità dichiarata dell'ingresso, mai dei dati; nessun operatore rende `linear` un ingresso `nonlinear`, quindi i livelli `keep` su ingresso `nonlinear` danno `nonlinear` (le righe `post_balance` e `post_asinh` ammettono solo `linear`, le righe `post_levels`, `post_curve` e `post_gamut` anche `nonlinear`); l'allineamento di X9 di M3.n con questa precisazione è una richiesta ad altre slice. Testo: ADR-17.b §b.7 «Operatori di M3.k» e §b.8, ADR-03.b §b.14 «Regole delle righe di M3.k» (K0); C-09 campo 2 (K2b). Unità: K5 (voci e ammissione), K6, K7, K8, K11 (proprietà nella voce del registro); test T-M3K-C09-02, T-M3K-INV-01, T-M3K-JOB-01, T-M3K-OPS-01 (livelli `keep` su ingresso `nonlinear`).

---

## L3. Negativi e fuori intervallo

**Domanda.** Quali politiche dei negativi e del fuori intervallo offre P0, anche per l'asinh, che cosa è un «pixel negativo», e come si realizza il «mascheramento» di §10.10.1?

**Fatti.**
- §10.10.1 (righe 1522-1528): tre politiche, dominio reale completo, shift dichiarato, rifiuto del dominio («i pixel negativi sono mascherati o il job si ferma»); «il clipping silenzioso a zero non è una quarta politica».
- C-09 campo 6 (riga 1496): «se `I` cambia segno o è nullo su un vettore non nullo, il contratto dichiara la politica prima dell'applicazione». Con `g` pari e positiva (`g(I) = h(kI)/h(k)`, `h` pari, `h > 0`) l'asinh cromatico è definito per ogni `I` reale.
- C-09 campo 2 (riga 1492): l'asinh «richiede input normalizzato con shift e scala dichiarati, un intervallo definito e una politica per i negativi»; campo 6 (riga 1496): «i valori fuori intervallo sono gestiti o rifiutati, non schiacciati in silenzio».
- Bit di invalidità: ADR-03.a riga 41 dice «bit 9-15 riservati»; ADR-03.b riga 348 definisce il bit 9 (`support_incomplete`, `image.hpp:61`) e rende riservati i bit 10-15 (`reserved_mask = 0xFC00`): «un bit fra 10 e 15 resta `invalid_input`».
- Un rifiuto con conteggio dipende dai dati: arriva dopo la lettura dei campioni, prima di ogni scrittura (eccezione dichiarata nel piano, §7).
- Livelli: i valori sotto `b` e sopra `w` sono fuori intervallo per costruzione.

**Opzioni.**
- A. Asinh, negativi: `real_domain` (consigliata per l'asinh cromatico, nessun pixel perso) e `reject` (stop `incompatible`, `post.negative_domain`, con il conteggio, dopo la lettura e prima della scrittura); lo shift è il parametro `s_c` della normalizzazione, sempre dichiarato (L8). Pixel negativo per l'asinh: almeno una componente `u_c < 0` (con `w ≥ 0` comprende `I < 0`; è il confine dell'ortante su cui è dimostrata la monotonicità per canale). Asinh, intervallo: parametro `U` della ricetta, intervallo `[−U, U]` dei `u_c`, `0 < U ≤ U_max` (L7), senza default; fuori intervallo `pass` (la formula vale per ogni `I`; la sicurezza numerica è dimostrata per `|I| ≤ U_max`, oltre vale per pixel la regola di rappresentabilità di ADR-07.a: `result_nonfinite` contato) o `reject` (stop `incompatible`, `post.out_of_interval`, con il conteggio); il conteggio dei fuori intervallo va comunque nel report. Livelli e curva: `keep` (affine oltre l'intervallo per i livelli; per la curva estensione lineare con la pendenza di bordo dichiarata) oppure `clip` segnalato (L5); per loro «negativo» è il campione del proprio canale sotto il black point. Nessun mascheramento con bit.
- B. Come A più il mascheramento: bit nuovo `domain_rejected` (bit 10). Cambio di confine: `invalid_reason`, lettore e scrittore FITS, `validate_image`, chiavi di tutti gli operatori che pubblicano immagini.
- C. Solo `real_domain`.

**Raccomandazione: A.** Copre le tre politiche del testo (lo shift come parametro, il rifiuto come stop) e l'intervallo dell'asinh chiesto da C-09 campi 2 e 6, senza toccare la base. Il mascheramento resta disponibile in M3.j con una maschera fotografica, che non è invalidità (ADR-03.b §b.7).

**Esito: DECISA: A**, coordinatore, punto 78 (le opzioni B e C sono superate). Precisazione del punto 78: il rifiuto che dipende dai dati arriva dopo la lettura dei campioni e prima della pubblicazione; con la residenza a blocchi lo staging, già scritto, si scarta e nessun artefatto si pubblica. «Prima di ogni scrittura» nei fatti sopra e in `plans/M3k.md` §7 (riga «Errore») si legge così. Testo: C-09 campi 2, 6, 10 (K2b); ADR-06 «Estensione M3.k», «Stop» (K0). Unità: K6, K7, K11; test T-M3K-C09-06, T-M3K-C09-07.

---

## L4. Gamut

**Domanda.** Che cos'è il «gamut» nel gate di M3.k, chi lo applica e con quali politiche?

**Fatti.**
- `plans/M3.md` riga 83 e §21.5 riga 2693: «negativi, fuori range, gamut» nel gate; C-09 campo 9 (riga 1499): fixture con «clipping di gamut»; campo 7: «il gamut di display può alterare i rapporti: la trasformazione di visualizzazione è registrata e non viene presentata come neutra».
- §10.10.1 riga 1517: «Mapping di gamut o profilo di display: può alterare i rapporti dopo la trasformazione»; §18.4 (riga 2515): il mapping di gamut è registrato.
- Dopo l'asinh cromatico un canale può superare 1 anche con `u ∈ [0, 1]³` (esempio: `u = (1, 0, 0)`, `w = (1/3, 1/3, 1/3)`, `C'_R = 3 f(k, 1/3) > 1` per `k > 0`).
- Il profilo ICC del TIFF è di C-10.b (M3.s); nessuna matrice colorimetrica nel P0 (K1).
- `scale_common` (`C'' = C'/m`, `m = max(1, max_c C'_c)`) mescola i canali: dove `m = C'_M > 1`, `J[c, d] = δ_cd/m − C'_c δ_dM/m²`, non diagonale. Per ADR-17.b §b.7 e §b.8 servono allora portata `marginal`, blocco fra canali, l'ammissione `var.channel_covariance_absent` e l'unione dei bit sui tre piani (L15). `clip_per_channel` ha Jacobiano diagonale (1 o 0). `scale_common` non porta dentro il cubo le componenti negative (divide per `m ≥ 1`).
- Dopo l'asinh con `real_domain` le componenti negative restano negative.

**Opzioni.**
- A. Operatore `post.gamut` separato, dopo l'asinh, sul cubo `[0, 1]³` dichiarato del display, con politica senza default: `clip_per_channel` (rapporti alterati, dichiarato; Jacobiano diagonale con 0 sulle componenti clippate, portata invariata, bit per piano) o `scale_common` (`C'' = C'/max(1, max_c C'_c)`, rapporti conservati sopra, luminanza ridotta, dichiarato; Jacobiano non diagonale: portata `marginal`, blocco, ammissione di §b.8 in K5, unione dei bit; regola deterministica nei punti con massimo ex aequo e a `m = 1`, uguale per prodotto e oracle: `M` = indice minimo fra i massimi, perché le scelte possibili danno Jacobiani con la stessa norma di Frobenius `‖J‖_F² = 2/m² + Σ_{c≠M} C'_c²/m⁴`; a `m = 1` esatto il lato con norma di Frobenius maggiore, cioè `Id − C' e_Mᵀ` se `Σ_{c≠M} C'_c² > 1` (contro `‖Id‖_F² = 3`), altrimenti l'identità; è l'estensione dichiarata a un Jacobiano matriciale della derivata unilaterale di modulo maggiore che ADR-17.b §b.7 dà per una curva scalare, e G-NOISE-NL segna questi pixel come punti non derivabili). Componenti negative, per entrambe le politiche: lato basso clippato a 0 per componente, contato e segnato nella mappa (valore «basso»), con derivata 0 su quella componente; è uno stadio di visualizzazione dichiarato dopo la verifica dei rapporti, non la politica dei negativi dell'asinh che C-09 vieta (§10.10.1: «il clipping silenzioso a zero non è una quarta politica»). In alternativa `reject` sul lato basso (stop con conteggio). Conteggi e mappa (L5); stadio registrato come trasformazione di visualizzazione. Senza l'operatore il dato resta fuori dal cubo e il report lo conta.
- B. Gamut solo come conteggio nel report dell'asinh, mapping rinviato a M3.s.
- C. Gamut dentro l'asinh come parametro.

**Raccomandazione: A, con il lato basso clippato e contato.** Jacobiano, portata, bit e ammissione sono dichiarati per politica (`scale_common` è un mescolamento), con la regola per le componenti negative e quella dei punti di massimo ex aequo. Il gate lo nomina e la fixture lo richiede; tenerlo separato rende verificabile «rapporti conservati pre-gamut» (la misura si fa sull'uscita dell'asinh) e lascia a M3.s solo la quantizzazione. C mescolerebbe due stadi della tabella di §10.10.1.

**Esito: DECISA: A**, coordinatore, punto 78 (le opzioni B e C sono superate). Precisazione del punto 78: il lato basso è una politica dichiarata senza default, `clip_low` (componente a 0, contata e segnata nella mappa) oppure `reject` (stop col conteggio); l'«In alternativa `reject`» dell'opzione diventa la seconda politica, non un'alternativa citata. Testo: ADR-17.b §b.7 e §b.8 (K0: Jacobiano per politica, portata, blocco, regola dei massimi ex aequo e di `m = 1`, lato basso); ADR-10 parte colore (K1: stadio di visualizzazione registrato); C-09 campi 1 e 7 (K2b). Unità: K5 (ammissione `var.channel_covariance_absent` per `scale_common`), K8; test T-M3K-C09-07, T-M3K-COL-01, T-M3K-INV-01, T-M3C-VAR-11.

---

## L5. Segnalazione del clipping e varianza dei pixel clippati

**Domanda.** Come si segnala il clipping (F-POST-02: «il clipping è segnalato») e quale varianza porta un pixel clippato?

**Fatti.**
- C-09 campo 7: «indicatori di clipping»; campo 10: provenienza del clipping.
- ADR-17.b §b.7 (riga 286): dove `f` è costante per clipping `f' = 0` e la varianza al primo ordine è 0. §8.14 (riga 1182): con clipping «l'informazione è persa»; il contratto dichiara «il trattamento dei pixel non invertibili».
- Un pixel clippato è un valore fotografico valido, non un campione invalido (nessun bit di ADR-03.a gli corrisponde).
- ADR-03.b §b.7: maschere fotografiche, invalidità, coverage e varianza sono tipi distinti.

**Opzioni.**
- A. Contatori per canale e per lato nel report; artefatto per ruolo `clip_map` (un byte per pixel e per piano: 0 nessuno, 1 basso, 2 alto), non campo di `image`; varianza 0 come vuole §b.7, con i pixel clippati marcati «fuori regime» da G-NOISE-NL (L10), così un consumatore non li tratta come senza rumore. Formato su disco: FITS con HDU primario `BITPIX = 8`, stessa geometria dell'immagine, `NAXIS3` = numero di piani, valori 0/1/2, keyword di versione del formato; ruolo `clip_map` nei `write_files` del job; scrittore dedicato in K11, che non tocca lo scrittore di `image` né il lettore degli input (la mappa non è un ingresso di job in P0; se M3.j o M3.r la leggono, la dichiarazione del formato d'ingresso è loro). Memoria della mappa nell'emendamento di ADR-06 di K0.
- B. Bit di invalidità nuovo `clipped`: il pixel diventerebbe NaN (ADR-03.a riga 48), distruggendo l'immagine fotografica; cambio di confine.
- C. Solo contatori.

**Raccomandazione: A.** Segnala per pixel senza toccare la base e senza falsare la varianza: la marcatura fuori regime impedisce l'uso ingenuo del valore 0.


**Blocca altre slice.** DN6 di M3.l (maschera di esclusione), R7 di M3.r. Deciso al punto 78 (esito sotto).

**Esito: DECISA: A**, coordinatore, punto 78, per contatori, varianza 0 e marcatura fuori regime; il formato della mappa cambia rispetto all'opzione: `clip_map` è un FITS f32 con i piani dell'immagine, `BUNIT = 'dimensionless'`, valori 0, 1, 2, senza `INVALID` né `VARIANCE`, scritto e letto col confine FITS esistente con il controllo dei valori ammessi (come le maschere del punto 55 b), versione nei parametri e nella provenance del nodo; niente scrittore dedicato e niente formato in `input_formats()` (`BITPIX = 8` e lo scrittore dedicato dell'opzione A sono superati: lo scrittore a flusso accetta solo float). Le opzioni B e C sono superate. Testo: ADR-06 «Estensione M3.k», «Artefatto `clip_map`» e memoria della mappa, ADR-17.b §b.7 (pixel clippati) (K0); C-09 campo 7 (K2b). Unità: K6 e K8 (mappa in memoria e contatori), K9 (marcatura fuori regime), K11 (scrittura e funzione di validazione, stop `post.clip_map`); test T-M3K-C09-07, T-M3K-NNL-02, T-M3K-JOB-01, T-M3K-MEM-01.

---

## L6. Valutazione diretta o LUT; bound in ulp di `asinh`; compatibilità con ADR-07.a; riferimento indipendente

**Deciso dal coordinatore, punto 42** (valutazione, fonte del bound, ADR-07.a): A1 per `asinh`, `exp`, `sinh`, `asin` di CORE-MATH in `third_party/core-math/` a un commit fissato, con attribuzione MIT, compilati coi flag del progetto; K2a porta i test di risultato identico con FMA hardware e con `fma()` software (T-M3K-CMA-01) e di ambiente FP invariato senza stop `cpu.fp_mode` (T-M3K-CMA-02); audit portato in `docs/decisions/M3k-core-math.md` da K2a; `pow` e `atan2` non si adottano. I fatti sotto «da verificare sul sorgente» (1)-(3) sono chiusi dall'audit; (4) lo chiude T-M3K-CMA-01. Il riferimento indipendente (R-A o R-B) è deciso al punto 78: R-B (esito sotto).

**Domanda.** Gli operatori valutano la funzione per pixel o con una LUT? Da quale fonte viene il bound in ulp di `asinh` che la regola I richiede, compatibile con ADR-07.a? Con quale riferimento indipendente, con bound proprio, si verifica?

**Fatti.**
- C-09 campo 6 (riga 1496): «LUT con precisione dichiarata, monotonicità verificata, nessun banding introdotto»; campo 8: «LUT deterministica»; campo 11: «LUT, GPU per display in M7».
- ADR-09.b §b.3 (riga 65): una funzione di libreria senza arrotondamento corretto allarga l'intervallo di `[1 − 2·k_ulp·u, 1 + 2·k_ulp·u]` (nel testo il simbolo è `k`; qui `k_ulp` per non confonderlo col parametro dello stretch), «con `k` il bound in ulp dichiarato nel contratto con la sua fonte»; senza fonte la regola I non si applica. §b.9 (riga 195): «oggi nessuna fonte è scelta».
- ADR-09.b riga C-09 (riga 132): «valori E contro il riferimento in `long double`», banding P «se il contratto li usa come criterio».
- ADR-07.a riga 14: compilazione con `-fno-fast-math -ffp-contract=off`, niente `-mfma`, nessuna istruzione fusa (`vfmadd*`, `vfmsub*`, `vfnmadd*`, `vfnmsub*`); «Nessuna libreria nuova: solo i builtin di GCC (`__builtin_cpu_supports`)». T-M2R5-05 (riga 72) cerca con `objdump` le istruzioni fuse «nei kernel dei due percorsi». `CMakeLists.txt:18`: `ASTRO_FP_FLAGS -fno-fast-math -ffp-contract=off`.
- `third_party/` contiene cfitsio, googletest, libraw, libtiff, wcslib: nessuna libreria matematica. CORE-MATH, fatti letti sulla pagina ufficiale del progetto (`https://core-math.gitlabpages.inria.fr/`): «Available CORE-MATH functions (under MIT license)»; la tabella elenca il codice binary64 di `asinh` (`src/binary64/asinh/asinh.c`, senza link a una prova); «these implementations were tested on x86_64-linux, with and without the use of fma (fused multiply add)»; «seven binary64 functions are integrated into the GNU libc up from release 2.43» (acosh, asinh, atanh, erf, erfc, lgamma, tgamma). Il repository dei sorgenti (`gitlab.inria.fr`) non è leggibile da questo ambiente (pagina anti-bot): l'intestazione di licenza del file e i rami di `fma` non sono verificati. La glibc della macchina è la 2.43 (`ldd --version`).
- Da verificare sul sorgente prima di scegliere A1: (1) intestazione di licenza di `src/binary64/asinh/asinh.c`, uguale alla MIT dichiarata dalla pagina del progetto; (2) ogni uso di `__builtin_fma`, `fma(`, `__FMA__` e i rami `#if` relativi; (3) i flag di compilazione richiesti dal progetto (README); (4) se senza `-mfma` una `fma` diventa una chiamata a `fma()` della glibc installata e se quella risolve via ifunc a `vfmadd*` (da verificare sui sorgenti della glibc della macchina, non a memoria): in quel caso l'istruzione fusa entrerebbe nel prodotto in un modo che T-M2R5-05 sui soli kernel non vede, e varrebbe come violazione di ADR-07.a riga 14. Con arrotondamento corretto il risultato è unico, quindi un ramo con `fma` non cambia i bit dell'uscita; il divieto di ADR-07.a resta però testuale.
- `plans/M3.md` riga 67: ogni libreria nuova ripete T-M2F-02 e il fuzz breve sotto ASan/UBSan (NFR-SEC-04); registro dei componenti in `docs/contracts/U12-third-party.md`.
- Vincolo del progetto sui componenti: uso commerciale gratuito, licenza certa, sorgente dentro `third_party/`, nessuna dipendenza di sistema per la build. M3.k non ha algebra lineare da risolvere (l'oracle `J Σ Jᵀ` è un prodotto di matrici 3×3); dove servisse vale il QR del progetto (punto 11), e nessuna libreria nemmeno nei test (punto 28).
- Riferimento: `asinhl` della glibc non ha un bound dimostrato; la libreria del prodotto non è indipendente. Le operazioni di base in `long double` (64 bit di significando) e in `__float128` (113 bit, aritmetica di libgcc) sono arrotondate correttamente; un riferimento scritto con sole operazioni di base e serie col resto dimostrato ha quindi un bound derivabile.

**Opzioni (valutazione).**
- A1. Valutazione diretta in f64 per pixel, nessuna LUT nel core (la LUT resta un'ottimizzazione del display, M7); `asinh` binary64 di CORE-MATH (MIT, uso commerciale gratuito, dalla pagina del progetto), sorgente copiato in `third_party/` e compilato coi flag di ADR-07.a, se l'audit del sorgente conferma i quattro punti sopra: `k_ulp = 0,5` per costruzione; passi d'adozione: audit di licenza, registrazione in `U12-third-party.md`, compilazione in `third_party/` con i flag di ADR-07.a, T-M2F-02, fuzz breve sotto ASan/UBSan (NFR-SEC-04), `objdump` di T-M2R5-05 esteso alla libreria. Serve comunque un emendamento di ADR-07.a riga 14 («nessuna libreria nuova»), dichiarato in K0.
- A2. Come A1 ma con `fma` esplicita: emendamento di ADR-07.a anche sulle istruzioni fuse (con l'effetto sulla bit-identità fra percorsi e su T-M2R5-05). Sconsigliata: cambia un confine della base per una sola funzione.
- E. `asinh` scritta dal progetto, senza libreria nuova: `asinh(x) = sign(x)·log(|x| + √(x² + 1))` con riduzione dell'argomento e serie con resto dimostrato in double-double, solo operazioni di base arrotondate correttamente (nessuna `fma`, nessuna chiamata a `log`/`log1p` di libreria); bound `k_ulp` dimostrato in K2b (derivazione verificata con `python3 -S` in frazioni prima della misura); nessun emendamento di ADR-07.a. Costo: una funzione numerica in più, scritta da Opus.
- B. `asinh` della glibc installata: dalla 2.43 è il codice di CORE-MATH (pagina del progetto), quindi arrotondato correttamente; prima della 2.43 la fonte è la tabella degli errori massimi noti (`libm-test-ulps`), empirica. In entrambi i casi il bound dipende da una libreria di sistema e dalla sua versione: servirebbe uno stop nel preflight sotto la versione dichiarata, cioè una dipendenza di sistema del prodotto, contraria al vincolo del progetto. Esclusa.
- C. LUT con interpolazione: errore di discretizzazione da derivare (classe D), banding da misurare (classe P); più lavoro e più rischio, nessun guadagno nel core headless.
- D. `asinh` scritta dal progetto da `log1p` e `sqrt` di libreria: il bound dipende comunque da `log1p` di libreria.
- Riferimento R-A. Serie con resto dimostrato in `long double`, sole operazioni di base (come chiede ADR-09.b riga 132), bound derivato in K4b; tolleranza = bound del prodotto + bound del riferimento. R-B. Lo stesso in `__float128`, se il bound di R-A non resta sotto un ottavo del bound del prodotto: deviazione dal testo di ADR-09.b riga 132, dichiarata in K0 (punto 2) insieme a quella, comunque necessaria, del prodotto esatto del bilanciamento in `__float128`. R-C. MPFR: libreria nuova, esclusa.

**Raccomandazione: A1 se l'audit del sorgente conferma la licenza MIT nel file e un ramo senza `fma` compilabile coi flag di ADR-07.a; altrimenti E. Riferimento R-A, R-B se il bound non basta. Da decidere prima dell'unità del contratto (K2b) e, se A1 o R-B, prima degli emendamenti di K0.** A1 dà `k_ulp = 0,5` per costruzione con una licenza certa e gratuita anche per uso commerciale, ma richiede l'emendamento di ADR-07.a riga 14 («nessuna libreria nuova») e l'audit su `fma`; E dà un bound dimostrato senza toccare ADR-07.a, al costo di una funzione numerica scritta da Opus; B è esclusa perché lega il bound alla glibc installata. Nessuna è un fallback a runtime: è una scelta di contratto fatta prima della misura.

**Esito: DECISA: A1 e R-B**, coordinatore, punti 42 e 78. Valutazione diretta per pixel, nessuna LUT nel core; funzioni binary64 di CORE-MATH in `third_party/core-math/` (punto 42; insieme del punto 103: `asinh`, `exp`, `sinh`, `asin`, `log1p` adottate, `log`, `sin`, `cos` se passano l'audit); riferimento indipendente R-B in `__float128`, con sole operazioni di base, la radice con Newton e bound derivato, nessuna libreria nemmeno nei test (punto 28). La condizione «R-B se il bound di R-A non basta» è superata: il bound del riferimento si deriva in K4b, dopo K0, dove va dichiarata la deviazione. Le opzioni A2, E, B, C, D, R-A e R-C sono superate. Testo: ADR-09.b §b.4, riga C-09, deviazione dichiarata insieme a quella dell'oracle del bilanciamento (K0); C-09 campo 6 con `k_ulp = 0,5` (K2b); emendamento di ADR-07.a righe 14 e 60 con la `fma` esplicita ammessa nelle sole funzioni di `third_party/core-math/` (K2a, punto 78). Unità: K2a, K4b, K7; test T-M3K-CMA-01, T-M3K-CMA-02, T-M3K-C09-01, T-M3K-C09-09.

---

## L7. `k` piccolo e grande

**Domanda.** Con quale formulazione, quali soglie e quali limiti di `k` e dell'intervallo si valutano `g` e `g'` senza traboccare e senza cancellazione?

**Fatti.** (derivazioni con `python3 -S` in decimal a 80 cifre, da riprodurre e controllare nello script dei conti di C-09, K2b)
- C-09 campo 6: «`k` nullo, negativo, molto piccolo o molto grande sono casi separati»; campo 10: «per `k` piccolo un'approssimazione dell'identità è ammessa soltanto con algoritmo versionato e limite d'errore dimostrato sul dominio dichiarato, mai come switch arbitrario o sostituzione dopo errore».
- §10.10.1 riga 1530: «in pratica si sceglie un `k` minimo e si usa la formula esatta o l'identità, non una divisione per zero».
- Con `h(x) = asinh(x)/x`, `h(0) = 1`, e `x = kI`: `g(I) = h(x)/h(k)` e `g'(I) = k·h'(x)/h(k)`. La forma `g'(I) = (k²/asinh k)·h'(kI)` ha l'intermedio `k²`, che trabocca per `k > 1,34·10¹⁵⁴` (`(1,34·10¹⁵⁴)² = 1,796·10³⁰⁸`, appena sotto `DBL_MAX = 1,798·10³⁰⁸`).
- `h` non ha cancellazione: `asinh(x)/x` ha errore relativo ≤ `β + u` (`β` bound relativo di `asinh`), per ogni `x ≠ 0`; nessuna serie serve per `h`. Quindi `k` piccolo non è un regime a parte: `h(k)` è accurata per ogni `k > 0`.
- `h'(x) = (a − b)/x²` con `a = x/√(1+x²)`, `b = asinh x` ha cancellazione: errore relativo al primo ordine `R(x)·u` con `R(x) = (3|a| + β|b|)/|a − b| + 3` (`β` in unità di `u`). Valori: con `β = 1`, `R(2⁻¹⁰) = 1,26·10⁷`, `R(0,25) = 201`, `R(0,5) = 56,6`, `R(0,75) = 29,8`, `R(1) = 20,2`; con `β = 4`, `R(0,5) = 99,1`. `R` è decrescente su `[0,5; 10⁸]` (controllo con `β = 4` a passo relativo 1%). È la stessa cancellazione di `(f'I − f)/I²` che K2 vieta.
- Serie alternata `h'(x) = Σ_{n≥1} c_n x^{2n−1}`, `c_n = (−1)ⁿ·2n·(2n)!/(4ⁿ(n!)²(2n+1))`: con `x_s = 0,5` bastano 27 termini (primo termine omesso ≤ `2⁻⁵⁴|h'(x_s)|`), termini decrescenti in modulo, `Σ|termini|/|h'| = 1,58`; con `x_s = 0,75` servono 64 termini e il rapporto è 3,07. Errore di Horner su 27 termini in `t = x²`: dell'ordine di `γ₅₅·1,58 ≈ 87u`. Il bound di `h'` è quindi dell'ordine di `10²·u` in entrambi i regimi con `x_s = 0,5`; la derivazione completa (coefficienti arrotondati, divisione finale) va in K2.
- `max|h'| = 0,1743` a `x ≈ 1,03`.
- Intermedi con `k ≤ k_max`, `|u_c| ≤ U ≤ U_max`, `|I| ≤ U(1 + 4u)` (pesi di L8): `x`, `x²`, `1 + x²`, `√`, `a`, `b`, `a − b`, `h'`, `h(k)`, `g ≤ 1/h(k_max)`, `|g'| ≤ k·max|h'|/h(k)`, `|J|·a ≤ 1/h(k) + U·k·max|h'|/h(k)`, `Σ' = JΣJᵀ`. Il vincolo dei soli parametri che trabocca per primo è `x²`: `k·U ≤ 2⁵¹¹`. Ma già molto prima `(|J|·a)²` supera `FLT_MAX = 3,4·10³⁸` (piano di varianza f32): con `k_max = 2³⁰`, `U_max = 2²⁰` si ha `x_max = 2⁵⁰`, `g_max = 5,0·10⁷`, `|J|·a ≤ 9,8·10²¹`, `(|J|·a)² = 9,6·10⁴³`; con `k_max = 2²⁰`, `U_max = 2¹⁰` si ha `x_max = 2³⁰`, `x_max² = 1,15·10¹⁸`, `g_max = 7,2·10⁴`, `|J|·a ≤ 1,35·10¹³`, `(|J|·a)² = 1,8·10²⁶`, e `|h'(x_max)| ≈ 2·10⁻¹⁷`, normale.
- Regola di rappresentabilità di ADR-07.a riga 34: prodotto o quoziente con operandi non nulli e risultato zero o subnormale → pixel `result_nonfinite`. Tocca `x = k·I` con `I` piccolo (anche subnormale per cancellazione fra canali, esatto per Sterbenz) e `k < 1`, e i prodotti del Jacobiano; un trabocco della varianza dipende dai dati (`Σ`).

**Opzioni.**
- A. Formulazione `g = h(x)/h(k)`, `g' = k·h'(x)/h(k)`; `h` in forma chiusa per `x ≠ 0` e `h(0) = 1`; `h'` con la serie di 27 termini per `|x| < x_s = 0,5` e la forma chiusa sopra, bound dichiarato = massimo dei due regimi; nessun regime separato per `k` piccolo. Dominio `k ∈ {0} ∪ [k_min, k_max]` con `k_max = 2²⁰` e `U_max = 2¹⁰` (tutti gli intermedi dei soli parametri finiti e normali, `(|J|·a)² ≤ 1,8·10²⁶`); `k_min` derivato in K2b dalla regola di rappresentabilità su `x = k·I`. `k_min` e `k_max` sono limiti di parametro: `0 < k < k_min` e `k > k_max` danno lo stop `invalid_input`, `post.param.k`, con 0 calcoli (T-M3K-C09-03), e non regolano l'esito per pixel. Oltre: trabocchi o underflow che dipendono dai dati → pixel `result_nonfinite` contato nel report, mai azzerati. Soglie e limiti sono parametri del contratto, entrano nella versione dell'algoritmo, non nella ricetta.
- A'. Come A con `k_max = 2³⁰`, `U_max = 2²⁰`: più ampio, ma la varianza f32 trabocca già con `Σ_u` di ordine 1 nei pixel peggiori.
- B. Identità per `k < k_s` con bound `|f(k, u) − u|` dimostrato sul dominio dichiarato (ammessa dal campo 10): non serve, perché `h(k)` è accurata per ogni `k > 0`.
- C. Forma chiusa ovunque anche per `h'`: errore relativo `1,26·10⁷·u ≈ 1,4·10⁻⁹` già a `x = 2⁻¹⁰`, illimitato per `x → 0`.

**Raccomandazione: A.** Senza `k²` nella formula, senza un regime separato per `k` piccolo (non serve con `h(k)` in forma chiusa), con `x_s = 0,5` scelto perché entrambi i regimi di `h'` restino dell'ordine di `10²·u`, e con `k_max` e `U_max` derivati da tutti gli intermedi di valore e Jacobiano.

**Esito: DECISA: A**, coordinatore, punto 78 (le opzioni A', B e C sono superate). Precisazione del punto 78: `k_min` lo deriva K2b dagli intermedi di `g'` e del Jacobiano (`k·h'(x)`, `u_c·g'(I)·w_d`; per `kI` piccolo `g' ≈ −k²I/3`), non dal solo `x = k·I`, con una soglia dichiarata `I_floor` sotto cui un pixel può essere `result_nonfinite`, contato nel report; `k_min` resta un limite di parametro (stop `post.param.k`, 0 calcoli). Testo: C-09 campo 6 (K2b). Unità: K7, K4b; test T-M3K-C09-01, T-M3K-C09-03.

---

## L8. Pesi della luminanza, shift e scala, fattori del bilanciamento

**Domanda.** Come si dichiarano `w`, `s_c`, `a` e i fattori `s_c` del bilanciamento, con quali vincoli e quale riferimento?

**Fatti.**
- C-09 campo 1: «`I = w_R C_R + w_G C_G + w_B C_B`, con pesi dichiarati e somma uno»; campo 2: «input normalizzato con shift e scala dichiarati»; campo 6: «shift e scala sono separati da `k`».
- §10.10.1 riga 1520: il riferimento dei rapporti è il vettore dopo offset e bilanciamento. F-POST-04 (riga 1883): trasformazione cromatica «dichiarata, con riferimento».
- I pesi di uso comune (ad esempio 0.2126, 0.7152, 0.0722) non sommano esattamente a 1 in binary64.
- Monotonicità per canale (piano, §7) richiede `w ≥ 0`. I rapporti non dipendono dalla somma dei pesi.
- F-POST-05.a.1 (M3.q) `requires_all` F-POST-04.a (riga 3791): i fattori stimati arrivano da M3.q, con incertezza propria.

**Opzioni.**
- A. Tutto dichiarato nella ricetta, senza default. `w_d ≥ 0` finiti, `|Σ w − 1| ≤ 4u` verificato in aritmetica esatta sui tre double, usati come dati (nessuna rinormalizzazione). `s_c` per canale (offset, entra nel riferimento) e `a > 0` comune (una scala per canale sarebbe un bilanciamento, che ha il suo operatore). Fattori del bilanciamento `s_c > 0` finiti, con `factors_source` senza default: in M3.k solo `declared` (valori e riferimento nella ricetta); la sorgente `color_node` (chiave del nodo del colore, valori letti a runtime dall'artefatto `astro.color_factors.v1`, digest nella chiave) la aggiunge M3.q in Q9b dopo il Gate M3.k chiamando il kernel puro di K6 (riconciliazione con la richiesta R2 di `plans/M3q.md`); incertezza dei fattori non propagata, dichiarata come limite nel contratto e nel report, senza codice di `measure` proprio (divergenza D3 del piano).
- B. Pesi rinormalizzati dal prodotto: cambia un dato dichiarato in silenzio.
- C. Pesi di default (per esempio uguali): un default che maschera una scelta assente, contrario a NC-21.

**Raccomandazione: A.** Coerente con «nessun valore di comodo» (ADR-03.a riga 7) e con la separazione fra offset, bilanciamento e scala della tabella di §10.10.1.


**C2 chiusa** (deciso dal coordinatore, punto 62 c): sorgente dei fattori = `factors_source` con valori `declared` | `color_node`, come L8 A e L7 di M3.q già scrivono; non blocca più K2b né Q9b, Q12 di M3.q.

**Esito: DECISA: A**, coordinatore, punto 78 (le opzioni B e C sono superate; C2 chiusa al punto 62 c). Precisazione del punto 78: simboli distinti in C-09 per lo shift dell'asinh e per i fattori del bilanciamento; K0 fissa `o_c` per lo shift e lascia `s_c` ai fattori (ADR-17.b §b.7 li usa già così; dove `plans/M3k.md` scrive `s_c` per lo shift dell'asinh vale `o_c`). Testo: C-09 campi 1 e 2 (K2b). Unità: K5, K6, K7; test T-M3K-C09-03, T-M3K-C09-09, T-M3K-LUM-01.

---

## L9. Righe della tabella delle operazioni

**Domanda.** Quali fasi, linearità e layout ammettono bilanciamento, livelli, curva, asinh e gamut? Si ammettono le immagini importate?

**Fatti.**
- ADR-03 R1 (righe 165-171) e ADR-03.b §b.14 (righe 495-512): tabella operazione × fase × linearità, fase prima della linearità; nessuna riga per il post-processing. `process_phase` ∈ {`raw`, `calibrated`, `prestacked`} (riga 154); `linearity_class` con `unknown` mai trattato come `linear`.
- §7.13 riga 857: un operatore che richiede linearità non accetta `UNKNOWN` senza dichiarazione.
- F-POST-04 (riga 1883): «il percorso dati resta lineare». C-09 campo 2: «dato lineare o non lineare dichiarato». Il riferimento dei rapporti (§10.10.1) è definito su dati lineari dopo offset e bilanciamento.
- F-IO-10 (riga 1821): import di immagini calibrate o prestacked con fase dichiarata. Bozza di M3.h, L9: uscita della pila `prestacked`.
- Layout: `mono`, `cfa`, `rgb`, `multi_plane` (ADR-03.a riga 23). ADR-17.b §b.13: nessun blocco fra canali per `multi_plane`.
- `process_state` contiene solo fase e linearità (`operations.hpp:29`); `require_operation_allowed` ha 14 chiamanti: un controllo del layout dentro `blocked_code` cambierebbe la struttura che usano.
- L'asinh con `k = 0` dà un'uscita `linear` (L2): con il gamut ammesso solo su `nonlinear`, la catena asinh(`k = 0`) → gamut si fermerebbe con `op.linearity_blocked`.

**Opzioni.**
- A. `post_balance`: fase `calibrated` o `prestacked`, `linear`, `rgb`. `post_levels`, `post_curve`: `calibrated` o `prestacked`, `linear` o `nonlinear`, `mono` o `rgb`. `post_asinh`: `calibrated` o `prestacked`, `linear`, `mono` (caso degenere `I = u`, `w = (1)`) o `rgb`. `post_gamut`: `calibrated` o `prestacked`, `linear` o `nonlinear`, `rgb` (uscita sempre `nonlinear`, L2). `raw`, `unknown`, `cfa`, `multi_plane` → stop (`op.phase_blocked`, `op.linearity_blocked`; `post.plane_layout` dalla validazione della ricetta, fuori da `blocked_code` e da `process_state`). Immagini importate ammesse con le stesse righe.
- B. Solo uscite dei nodi del prodotto (niente import): esclude il caso d'uso «stack fatto altrove» che F-IO-10 abilita.
- C. Asinh anche su `nonlinear`: i rapporti di riferimento non sarebbero quelli di §10.10.1.

**Raccomandazione: A.** Una riga per operatore, nessun valore di fase nuovo, nessun cambio delle righe esistenti (T-M2R1-05 e T-M3A-TYP-18 invariati), `process_state` invariato. Il gamut accetta anche `linear`, perché il cubo del display ha senso anche su un dato normalizzato con `k = 0` e la linearità d'uscita resta funzione del tipo e dei parametri (su ingresso `nonlinear` l'uscita resta `nonlinear`, L2); il layout si controlla nella ricetta.

**Esito: DECISA: A**, coordinatore, punto 78 (le opzioni B e C sono superate). Testo: ADR-03.b §b.14, righe `post_balance`, `post_levels`, `post_curve`, `post_asinh`, `post_gamut` e «Regole delle righe di M3.k» (K0). Unità: K5 (`operations.*` dopo H3 e prima di J9a/J11, I3, DN4: punti 55 c e 65 a); test T-M3K-OPS-01, con T-M2R1-05 e T-M3A-TYP-18 rieseguiti.

---

## L10. Contenuto di G-NOISE-NL

**Domanda.** Che cosa controlla G-NOISE-NL, quali esiti dà, e dove sta il modello empirico per trasformazione ignota?

**Fatti.**
- Registro riga 3564: «Rumore NL con metodo scelto prima dell'esecuzione»; `requires_all` F-POST-06.a.1 e G-NOISE-L (righe 4376-4377); consumatore F-POST-09.a.1 con P-NOISE-NL (riga 4405).
- §11.11 riga 1985: trasformazione nota → `Jf`; ignota → modello empirico e confidenza ridotta; «la trasformazione dichiarata precede la stima»; fuori: «garanzia di varianza esatta». §8.14 (righe 1176-1188).
- ADR-17.b §b.7 (riga 290) e §b.13: il primo ordine non ha bound vicino ai punti non derivabili o di curvatura forte; «C-09 lo misura con soglia fissata prima della misura».
- Riga di M3.l in `plans/M3.md`: «modello lineare e non lineare (`Jf` o modello empirico con confidenza ridotta)».
- Bozza di M3.e, L5: G-NOISE-L con esiti `consistent`, `inconsistent`, `not_evaluable`; la funzione di E5 riceve dal chiamante la maschera delle sorgenti della detection (E6; bozza `M3e.md` riga 180).
- Decisione del coordinatore, punto 7: il dominio di C-04 (M3.e) sono i light calibrati `independent`. Punto 23: le misure di C-04 sulla pila `marginal` (G-NOISE-L compreso, con la detection della pila) le fa M3.h in un'unità propria; i consumatori, fra cui M3.k per G-NOISE-NL, dichiarano la dipendenza da quell'unità e non rifanno il fit; prima di essa G-NOISE-L su un ingresso `marginal` restituisce `not_evaluable` con motivo. Punto 27: le unità sono H7c e H7d, il job `stack.stars` (H9s); la bozza di M3.h (O5, riga 80) pubblica l'esito di G-NOISE-L della pila come artefatto del nodo `stack.stars`.
- ADR-17.b §b.7 ultimo punto: «C-09 lo misura con soglia fissata prima della misura»; ADR-09.b §b.3 ammette la classe C solo per una grandezza non richiesta da un gate, e G-NOISE-NL è nel gate di M3.k.

**Opzioni.**
- A. Funzione esportata di M3.k, chiamata dal preflight del consumatore. Metodo nei parametri del nodo di ogni operatore di M3.k (`jacobian_first_order`), mai scelto dopo. Antenato lineare: l'immagine più vicina a monte con un esito di G-NOISE-L nel DAG, separata dall'immagine solo da operatori di M3.k lineari (bilanciamento, livelli `keep` su ingresso `linear`, asinh con `k = 0`: varianza propagata in modo esatto, quindi l'esito di coerenza resta valido). Esito di G-NOISE-L letto come artefatto, mai ricalcolato: per la pila dal nodo `stack.stars` di M3.h (H7c, H7d, H9s), con la maschera delle sorgenti della detection della pila; per un light calibrato `independent` dal nodo delle stelle di M3.e (E9 compone, E10 è il job; sorgenti da E6); statistica e distribuzione nulla sono quelle di C-04 (E0b) e della funzione pura E5 — deciso dal coordinatore, punti 7, 23, 27 e 31. Esiti: `jacobian_valid` (ogni passo non lineare fra l'antenato lineare e l'immagine, gamut compreso, è un operatore del prodotto con Jacobiano, varianza presente con portata nota, G-NOISE-L `consistent` sull'antenato, frazione fuori regime nulla); `jacobian_regime_limited` (come sopra, con pixel fuori regime: resto del secondo ordine sul dominio `|δ_c| ≤ 7σ_c` oltre la soglia di C-09, punti non derivabili e pixel clippati entro `7σ`; mappa, frazione e resto dichiarato `R₇` per pixel); `transform_unknown` (non lineare importato); `not_evaluable` con motivo (varianza assente, portata ignota, esito di G-NOISE-L assente, `not_evaluable` — anche su `marginal` prima di H7c/H9s — o non `consistent`). Un solo dominio, `±7σ`: è la segnalazione del prodotto (costante del contratto C-09, indipendente dalla dimensione di qualsiasi test, uguale al minimo di ADR-17.b §b.12) ed è anche il criterio di T-M3K-NNL-03, che confronta l'errore misurato con lo stesso `R₇`. Il `t ≥ 7` di K3 è solo il dominio di `Δ_max` di MC-lin per T-M3C-VAR-09, non un resto dichiarato dal prodotto. T-M3K-NNL-03 è di classe S (Monte Carlo con verità nota, ADR-09.b §b.3): dentro il dominio una violazione `|e(δ)| > R₇ + τ_E` (`e(δ) = f(x+δ) − f(x) − J_p δ`, `τ_E` bound E della sua valutazione) è impossibile se `R₇` è un maggiorante corretto (resto di Lagrange; nei punti non derivabili `|f'₊ − f'₋|·|δ|`); fuori ha probabilità ≤ `C·2Q(7)` per prova, quindi il numero di violazioni è binomiale con probabilità nota, il criterio è `V = 0` e il falso rifiuto è ≤ `N·C·2Q(7)`. Protocollo preregistrato in K3: `α = 10⁻³`, Bonferroni su `m = 2` gruppi, `K = 4000`; gruppo A (punti non derivabili, `P = 32`, `N = 128 000`, falso rifiuto ≤ `3,35·10⁻⁷`, mancato rifiuto ≤ `1,6·10⁻¹³` contro un resto dichiarato metà del vero); gruppo B (punti lisci di curvatura forte, `rgb`, `P = 64`, `N = 256 000`, falso rifiuto ≤ `2,01·10⁻⁶`, controllo di coerenza senza potenza, accanto alla prova E di T-M3K-NNL-02); seme a 64 bit nel protocollo; conti riprodotti da `python3 -S tools/m3k_conti.py`. Così §b.7 («soglia fissata prima della misura») è applicata alla lettera, senza emendamento. Il modello empirico per `transform_unknown` è di M3.l (C-12), che decide fra stima empirica e astensione.
- B. G-NOISE-NL come solo controllo binario «trasformazione nota sì o no».
- C. M3.k implementa anche il modello empirico.

**Raccomandazione: A.** Mette in M3.k ciò che dipende dalle sue trasformazioni (Jacobiano e regime) e lascia a M3.l la stima che dipende dal denoise. C anticiperebbe una parte di C-12 senza il suo contratto. La provenienza di G-NOISE-L e la dipendenza di K9 da H7c/H7d/H9s sono decise dal coordinatore (punti 23, 27 e 31). La misura fuori regime non può essere di classe C, perché G-NOISE-NL è nel gate (ADR-09.b §b.3): è di classe S, col protocollo sopra. M3.l ha adottato i nomi di L10 (`plans/M3l.md`:67 e :289; divergenza D2 chiusa).


**Blocca altre slice.** DN4b e DN6 di M3.l, R8 di M3.r. Deciso dal coordinatore (punto 62 f): L10 e L12 di M3.l si decidono insieme, prima di K0, e la ricerca dell'antenato con esito di G-NOISE-L ha una sola implementazione, la stessa per K9 e per DN4b. Esiti con i nomi di L10 già adottati da M3.l.

**Esito: DECISA: A**, coordinatore, punto 78, per metodo (`jacobian_first_order` nei parametri del nodo), esiti, dominio `±7σ`, classe S e protocollo di T-M3K-NNL-03; la regola dell'antenato cambia, decisa insieme a L12 di M3.l (punto 62 f): (1) l'esito di G-NOISE-L è un ingresso dichiarato del consumatore, ruolo `noise_check` con la chiave del nodo senza default, letto col formato `json` di E4j come O9 di M3.o, mai ricalcolato; (2) una sola funzione pura di M3.k (OK4, K9), chiamata da DN4b di M3.l e da R8 di M3.r, verifica che l'immagine dell'esito si raggiunga lungo il ruolo immagine solo attraverso operatori di M3.k o trasparenti, altrimenti `not_evaluable` col nodo nel motivo; (3) i trasparenti sono un elenco chiuso in C-09: in K9 le uscite lineari di M3.k (bilanciamento, livelli `keep` su ingresso `linear`, asinh con `k = 0`; un'uscita `nonlinear` non è trasparente, L2); lo estende solo il contratto della slice proprietaria, col criterio della propagazione lineare esatta, e I0 di M3.i decide se il fondo vi entra; (4) su `rgb` serve `consistent` su ogni piano. La ricerca «nel DAG» dell'opzione A e le opzioni B e C sono superate. L12 di M3.l = A, con l'esito sempre letto come artefatto tramite questa funzione anche su `independent`: DN4b non chiama E5; ruolo `noise_check` nella voce di DN10. Valori del protocollo, maggioranti arrotondati per eccesso (minoranti per difetto), ricalcolati da `tools/m3k_conti.py` con le disuguaglianze di Mills: `Q(7) ≤ 1,305·10⁻¹²`; gruppo A `N = 128 000`, falso rifiuto ≤ `3,35·10⁻⁷`, `Q(3,5) ≥ 2,305·10⁻⁴`, mancato rifiuto ≤ `1,6·10⁻¹³`, potenza già con `N ≥ 59 932`, cioè `P ≥ 15`; gruppo B `N = 256 000`, falso rifiuto ≤ `2,01·10⁻⁶`. Il `t` di MC-lin per T-M3C-VAR-09 è in ADR-17.b §b.12 (emendamento di K0). Testo: sezione G-NOISE-NL di C-09 (K2b); protocollo di K3. Unità: K9, K13; test T-M3K-NNL-01, T-M3K-NNL-02, T-M3K-NNL-03, T-M3K-ROW-01.

---

## L11. Parametri ricavati dai dati

**Domanda.** «Istogram stretch» e black point dal fondo: i parametri si calcolano nel nodo dai dati o si propongono in un passo separato e si congelano?

**Fatti.**
- F-POST-02 (riga 1881): «istogram stretch con black point e white point».
- Il Jacobiano di ADR-17.b §b.7 tratta i parametri come costanti; parametri stimati dagli stessi pixel li renderebbero funzioni dei dati (sensibilità omesse).
- Precedente: M3.b separa analisi e proposta dalla ricetta del nodo (`docs/decisions/M3b-lacune.md`, L3 e L8).
- §13.15: la selezione su dati non si riusa in modo adattivo nella valutazione.

**Opzioni.**
- A. Funzione di proposta separata, pura (percentili dichiarati dell'istogramma dei pixel validi di un canale o della luminanza), il cui esito si scrive nella ricetta come parametri dichiarati; il nodo dello stretch usa solo parametri dichiarati. Approssimazione «parametri costanti» dichiarata nel report quando vengono da una proposta.
- B. Calcolo nel nodo: la chiave dipende dai dati attraverso i parametri impliciti; la varianza omette le sensibilità.
- C. Nessuna proposta in P0: solo parametri dell'utente.

**Raccomandazione: A.** Riproducibile, coerente con M3.b; la proposta sta in K5 come funzione pura senza job, verificata da T-M3K-HST-01 (percentili esatti di un istogramma sintetico, pixel invalidi esclusi) e mappata su F-POST-02.a. Se il coordinatore la considera non richiesta dal registro, C è accettabile: allora il rinvio a M3.r (Advisor, F-ANA-01.a) è registrato in §14 del piano e F-POST-02.a resta coperto dai livelli con black e white point dichiarati.


**Blocca altre slice.** N9 di M3.n (D5: serve A o C), R15 di M3.r (template congelabili). Deciso al punto 78 (esito sotto).

**Esito: DECISA: A**, coordinatore, punto 78 (le opzioni B e C sono superate). Funzione di proposta pura in K5, esito scritto nella ricetta, nodo con soli parametri dichiarati, approssimazione «parametri costanti» nel report; soddisfa D5 di M3.n e i template congelabili di R15 di M3.r. Testo: C-09 campo 1 (K2b). Unità: K5, K10; test T-M3K-HST-01, T-M3K-RPT-01.

---

## L12. Granularità di nodi e job; residenza

**Domanda.** Un operatore per nodo o un job composito «stretch»? Residenza intera o a blocchi?

**Fatti.**
- F-PRJ-03 (riga 1829): un cambio di parametro invalida solo il nodo e i discendenti. F-POST-02: undo e redo ripristinano il dato.
- BASE-confini §3.1: una voce del registro per tipo, con job minimo; §3.3: un operatore nuovo entra con la sua voce.
- `fits_block_source` (`fits_blocks.hpp:29`) oggi legge campioni, `INVALID`, `VARIANCE`; COVERAGE la aggiunge M3.g (bozza G10), `CHANCOV` M3.d (bozza). `codegraph impact fits_block_source`: `test_blocks.cpp`, `test_measure.cpp`.
- Gli operatori di M3.k sono per pixel, senza alone.

**Opzioni.**
- A. Un operatore per nodo (`post.balance`, `post.levels`, `post.curve`, `post.asinh`, `post.gamut`), ognuno con la sua voce, sullo scheletro comune del job per pixel scritto in K11; residenza a blocchi senza alone se M3.d e M3.g hanno esteso la lettura a blocchi a `COVERAGE` e `CHANCOV`, altrimenti residenza intera con minimo fattibile dichiarato in ADR-06; M3.k non modifica `fits_block_source`.
- B. Un solo job composito con la catena nei parametri: un cambio di `k` ricalcola anche il bilanciamento.
- C. A, con l'estensione della lettura a blocchi fatta in M3.k: cambio di un confine della lettura degli input dentro una slice (vietato da `plans/M3.md`, «Base comune», punto 3).

**Raccomandazione: A.** Invalidazione selettiva vera, conformità per operatore, nessun cambio di confine.


**Blocca altre slice.** Q9b di M3.q (job del bilanciamento, K11), R15 di M3.r (elenco dei tipi per `operator_id`). Deciso al punto 78 (esito sotto).

**Esito: DECISA: A**, coordinatore, punto 78, con la residenza a blocchi senza alone non condizionata: usa le letture a blocchi di `CHANCOV` (D5 di M3.d) e di `COVERAGE` (G10 di M3.g), che arrivano prima del Gate M3.h; se non consegnano resta aperto il loro gate, M3.k non ripiega sulla sola residenza intera (le opzioni B e C sono superate). Testo: ADR-06 «Estensione M3.k» (K0). Unità: K5 (identificativi dei nodi), K11 (voci del registro, scheletro del job, campo di KM); test T-M3K-JOB-01, T-M3K-MEM-01, T-M3K-DET-01, T-M3K-PRJ-01.

---

## L13. Percorsi SIMD con funzioni trascendenti

**Domanda.** Gli operatori di M3.k hanno i due percorsi di ADR-07.a? Come si tratta `asinh` nel percorso AVX2?

**Fatti.**
- ADR-07.a (righe 7-28): due percorsi primari dichiarati, campo `simd` senza default; `avx2` senza AVX2 → stop. La compilazione vieta FMA e istruzioni approssimate. «Nessuna libreria nuova: solo i builtin di GCC».
- ADR-07.a tolleranza (a): kernel elemento per elemento 0 ulp fra percorsi se stesso ordine e stesse operazioni IEEE. Nessun `asinh` vettoriale fra i builtin.
- ADR-07.a «Ricetta e nodo» cita solo calibrazione e master.

**Opzioni.**
- A. Due percorsi: aritmetica vettorizzata su 4 corsie f64, `asinh` (e la libreria di L6) chiamata per corsia: bit-identità fra i percorsi, tolleranza 0, campo `simd` nella ricetta come per calibrazione e master.
- B. Solo `cpu_scalar`: richiede di dire che cosa fa `simd = avx2` (codice di stop nuovo) e `auto` (risolve a scalare anche con AVX2, contro la tabella di ADR-07.a): emendamento di ADR-07.a.
- C. Funzione `asinh` vettoriale scritta dal progetto: bound nuovo da derivare per il percorso AVX2.
- D. Campo `simd` obbligatorio nella ricetta con codice scalare comune ai due percorsi di ADR-07.a: `auto` risolve come la tabella di ADR-07.a, il percorso risolto va in `backend` e nella provenance, il kernel è lo stesso; `asinh` di CORE-MATH chiamata per pixel; verifica con `ASTRO_TEST_SIMD=avx2` sulle stesse attese. È la regola delle altre slice di M3 (punti 71, 75, 76).

**Raccomandazione: A.** Nessun emendamento di ADR-07.a per i percorsi, bit-identità verificabile (T-M3K-DET-01), costo trascurabile per operatori limitati dalla memoria. La funzione chiamata per corsia è l'`asinh` di CORE-MATH (L6, deciso dal coordinatore, punto 42), con l'emendamento di ADR-07.a in K0.

**Esito: DECISA: D**, coordinatore, punto 78, al posto dell'opzione A, come i punti 71, 75 e 76: campo `simd` obbligatorio con codice scalare comune ai due percorsi; un kernel AVX2 vero entra con una sua unità solo se lo chiedono i benchmark di M3.s. Le opzioni A, B e C sono superate. Testo: C-09 campo 8 (K2b); perimetro di ADR-06 «Estensione M3.k» (K0). Unità: K5 (campo della ricetta), K12; test T-M3K-DET-01.

---

## L14. Parte colore di ADR-10

**Domanda.** Che cosa contiene la parte colore di ADR-10 scritta in M3.k, e in quale file?

**Fatti.**
- ADR-10 (riga 2571): «separare dati lineari e display, conservare o invalidare il WCS dopo warp, propagare maschere e covarianza, non confondere alpha e maschera… I rapporti RGB si dichiarano per componenti di riferimento e per stadio (sezione 10.10.1)»; nota riga 2594. Un solo nodo nel registro (riga 3408), stadio M3.entry, usato da g (WCS), k (C-09, F-POST-04.a), q (C-16), s (profilo del TIFF).
- Bozza di M3.g, L6 e G0b: il file `docs/contracts/ADR-10-colore-wcs.md` nasce con la parte WCS e una parte colore «da scrivere prima di C-09».
- `plans/M3.md`, «Dipendenze esterne»: Little CMS 2.17 (MIT) per il profilo ICC del TIFF, decisione in ADR-10.
- Maschere e alpha sono già in ADR-03.b §b.7 e §b.12; covarianza in ADR-17.b.
- Decisione del coordinatore, punto 29: la sezione «Maschere» di ADR-10 la scrive M3.j (J0); M3.g e M3.k vi rimandano.

**Opzioni.**
- A. Stesso file della parte WCS. Parte colore: separazione lineare/display; stadi e affermazioni ammesse (tabella di §10.10.1 come regola); riferimento; RGB dello strumento non caratterizzato in P0; registrazione dello stadio cotto; regole che C-10.b (profilo incorporato come dichiarazione di visualizzazione; uso di Little CMS deciso lì) e C-16 devono rispettare. Maschere per rinvio alla sezione «Maschere» di ADR-10 scritta da M3.j (J0, punto 29); alpha e covarianza per rinvio ad ADR-03.b e ADR-17.b; nessuna regola ripetuta. Se il file non esiste ancora, K1 lo crea con la sola parte colore e M3.g aggiunge la parte WCS.
- B. File separato `ADR-10-colore.md`: due case per un nodo del registro.
- C. Parte colore rinviata a M3.q: C-09 `decided_by` ADR-10 (riga 4122) la vuole prima di C-09.

**Raccomandazione: A.** Un nodo, un file, nessuna regola ripetuta.


**Blocca altre slice.** G0b di M3.g (forma del file), Q0b di M3.q. Deciso al punto 78 (esito sotto).

**Esito: DECISA: A**, coordinatore, punto 78, senza la clausola sul file assente: K1 parte dopo G0b (punto 67 c), che ha creato `docs/contracts/ADR-10-colore-wcs.md`, e aggiunge la parte colore allo stesso file (le opzioni B e C sono superate). Unità: K1; test T-M3K-COL-01.

---

## L15. Bit di invalidità nel mescolamento dei canali

**Domanda.** Se un pixel è invalido in un solo piano, o ha coverage diversa fra i piani, che cosa esce da un operatore che mescola i canali?

**Fatti.**
- ADR-03.a riga 49: la maschera di un'uscita è l'unione dei bit degli ingressi sullo stesso pixel più quelli dell'operatore; riga 48: pixel con bit acceso ha campione e varianza NaN; riga 51: un pixel invalido non riceve mai epsilon, zero o interpolazione.
- Coverage (ADR-03.b §b.5, riga 336): finita in `[0, 1]` anche sui pixel invalidi; coverage 0 implica `support_incomplete` (invariante di `operator_output_invariants_hold`, riga 382). La pila la produce per piano.
- Vale lo stesso per ogni operatore che mescola (gamut `scale_common`, L4).
- Nell'asinh cromatico ogni piano d'uscita dipende da tutti i piani dello stesso pixel (`I = Σ w_d u_d`).
- ADR-17.b §b.4 (riga 215): blocco NaN se il pixel è invalido in uno dei due piani.

**Opzioni.**
- A. Ogni piano d'uscita del pixel porta l'unione dei bit dei tre piani d'ingresso; campioni, varianze e blocco NaN su tutti i piani. Con `w_d = 0` vale lo stesso (regola dichiarativa, non dipendente dai pesi). Coverage di ogni piano d'uscita = minimo delle coverage dei tre piani d'ingresso del pixel: ogni piano d'uscita dipende da tutti, e con l'unione dei bit l'invariante «coverage 0 ⇒ `support_incomplete`» resta vero.
- A'. Come A con la coverage copiata per piano: un piano d'uscita dichiarerebbe una copertura che i piani da cui dipende non hanno.
- B. Unione dei soli piani con `w_d > 0`: la regola cambierebbe con i parametri.

**Raccomandazione: A.** È l'unione di ADR-03.a letta per «stesso pixel», senza eccezioni, con la coverage minima; verificabile in B (T-M3K-INV-01).

**Esito: DECISA: A**, coordinatore, punto 78 (le opzioni A' e B sono superate). Testo: C-09 campo 7 (K2b). Unità: K7, K8; test T-M3K-INV-01, T-M3K-LUM-01.

---

## L16. Riconciliazione dell'ingresso con la bozza di M3.h

**Domanda.** Le assunzioni di §3 del piano sull'immagine dello stack coincidono con la bozza di M3.h?

**Fatti.**
- Bozza di M3.h §3, O1: uscita con `phase` secondo la sua L9 (raccomandazione A: `prestacked`), `lin = linear`, `variance_scope` `marginal` se un ingresso è `marginal`, blocco fra canali secondo ADR-17.b §b.4, `coverage`, `measure` = `merge_measure`; O3 righe della pila; O5 artefatti del nodo `stack.stars` (G-NOISE-L della pila, L10).
- Tipi: la bozza di M3.h, riga 45, dice che `variance_scope` e `channel_covariance` non esistono nel codice. Deciso dal coordinatore, punto 1: `variance_scope` e `ASTRVSCP` li crea M3.c (unità prima di C5), `demosaic`, `channel_covariance` e `CHANCOV` M3.d (D4a, D5; bozza di M3.d righe 18 e 31). Questa parte è chiusa.
- `coverage` della pila: regola di L6 della bozza di M3.h ancora aperta.

**Opzioni.**
- A. Fase `prestacked` per la pila (se L9 di M3.h è A, le righe di L9 qui non cambiano); M3.k non dipende dalla regola di L6 di M3.h perché copia la coverage (o ne prende il minimo nel mescolamento, L15).
- B. Valore di fase nuovo per la pila (`stacked`, opzione B di L9 di M3.h): le righe di L9 qui aggiungono quel valore.

**Raccomandazione: A.** Nessun cambio di confine; M3.k tratta allo stesso modo una pila prodotta e una importata. Resta aperta solo la fase.

**Esito: DECISA: A**, coordinatore, punto 78, con L9 di M3.h = A (punto 77): l'uscita della pila ha fase `prestacked` (riga `stack` di ADR-03.b §b.14) e M3.k tratta allo stesso modo pila prodotta e importata (l'opzione B è superata). Testo: ADR-03.b §b.14, «Regole delle righe di M3.k» (K0). Unità: K5; test T-M3K-OPS-01.

---

## L17. Ingresso con varianza e portata assente

**Domanda.** Che cosa fa un operatore di M3.k su un ingresso con `VARIANCE` e senza `ASTRVSCP` (portata assente)?

**Fatti.**
- Decisione del coordinatore, punto 16: `io.import` conserva ciò che il file dichiara; la portata resta assente e `measure` porta `variance.scope_unknown` (codice derivato, ADR-03.b riga 473). La regola «portata su ogni uscita di operatore con varianza» vale per gli operatori che calcolano o propagano una varianza; il chiarimento è in C0a di M3.c.
- ADR-03.b §b.4 (riga 325): «Un'immagine prodotta da un operatore con `variance` presente ha `variance_scope` presente»; `operator_output_invariants_hold` verifica la presenza (riga 382). Gli operatori di M3.k propagano la varianza: la regola vale per loro.
- Per gli operatori a Jacobiano diagonale la portata d'uscita è quella dell'ingresso (ADR-17.b §b.7): copiata, sarebbe assente, e l'uscita violerebbe §b.4. Per quelli che mescolano, l'ammissione di §b.8 dipende dalla portata (`independent` senza blocco ammesso, altrimenti `var.channel_covariance_absent`).

**Opzioni.**
- A. Stop tipizzato prima del calcolo e prima di ogni lettura di campioni (è un metadato): `unsupported`, `var.scope_unknown`, per ogni operatore di M3.k con varianza presente e portata assente. L'utente può dichiarare la portata all'import se la conosce (se F-IO-10 lo ammette) o togliere la varianza. Nessun valore scritto.
- B. Regola dichiarata in K0 come emendamento di ADR-17.b: un ingresso con portata assente si tratta come `marginal`, la dichiarazione più debole (il piano contiene solo la diagonale), e l'uscita porta `marginal`. È una scelta di contratto, non un default nascosto, ma resta un valore che il file non dichiara.
- C. Copiare la portata assente: viola ADR-03.b §b.4.

**Raccomandazione: A.** Nessun valore di comodo e nessun emendamento; il caso è raro (un FITS esterno con varianza e senza la keyword del progetto). Test in T-M3K-INV-01 (0 calcoli, contatore del `fault_injector`).

**Esito: DECISA: A**, coordinatore, punto 78: stop prima di ogni calcolo e di ogni lettura di campioni per ogni operatore di M3.k con varianza presente e portata assente, nessun valore scritto (le opzioni B e C sono superate; ADR-17.b non si emenda). Categoria e codice dello stop: l'opzione A scrive `unsupported`, `var.scope_unknown`, ma i contratti chiusi C-03 (campo 2, riga 8) e C-04 (riga 4) usano `metadata_missing`, `var.scope_unknown_input` per la stessa condizione e M3.g `unsupported`, `variance.scope_unknown`: deciso al punto 111 (f) (lacuna N1 di K0): `metadata_missing`, `var.scope_unknown_input`, un solo nome per C-03, C-04, M3.g e M3.k; dove un contratto chiuso ne usa un altro si emenda alla prima unità che lo tocca, e M3.g (`unsupported`, `variance.scope_unknown`, `docs/decisions/M3g-lacune.md:395`) si allinea con la stessa regola. Testo: C-09 campo 2 (K2b). Unità: K5; test T-M3K-INV-01 (0 calcoli, contatore del `fault_injector`).

---

## L18. Bande dell'ingresso del bilanciamento

**Domanda.** A quali bande si riferiscono l'immagine e i fattori del bilanciamento, quale insieme di bande è supportato in P0, e da dove l'operatore sa le bande dell'immagine?

**Fatti.**
- F-POST-04 (riga 1883): «Una trasformazione cromatica è ammessa solo se dichiarata, con riferimento e bande supportate». ADR-10 (riga 2571): «servono trasformazione ammessa, riferimento, risposta e bande».
- L'immagine non ha un campo di bande: l'unica informazione è la stringa libera `frame_metadata::filter` (keyword `FILTER`, `image.hpp:173`, `fits_header.cpp:25`; ADR-03.a riga 61: stringa interpretata, nessuna coercizione). I contratti la usano solo per uguaglianza esatta fra frame (C-02 righe 32 e 307, chiave dei gruppi del flat; F-IO-03 CL-10 riga 202, coppia L–F), mai per dedurne una banda o una risposta. Per un `rgb` da debayer la banda di ogni piano è quella della CFA (R, G, B dello strumento), senza risposta spettrale.
- Precedente di bande dichiarate nella ricetta: ADR-08.b §3.3 punto 6 (riga 219), «`bands` contiene le bande che la ricetta richiede», con lo stop `incompatible`, `pack.band_missing` (riga 237).
- K1 dichiara l'RGB del prodotto come RGB dello strumento non caratterizzato (nessuna matrice colorimetrica in P0); i fattori da stelle e catalogo arrivano da M3.q (F-POST-05.a.1), con le bande del catalogo.
- Nessun testo dei contratti (`grep -rn "FILTER\|filter\|banda\|bande" docs/contracts`) chiede di ricavare le bande dall'immagine o vieta un parametro di ricetta che le dichiari; ADR-10 e C-09 non esistono ancora.

**Opzioni.**
- A. Bande dichiarate, mai dedotte. La ricetta del bilanciamento ha il parametro `input_bands`, senza default, che dichiara l'insieme di bande dei piani dell'ingresso; in P0 l'insieme supportato è uno solo, `instrument_rgb` (piani 0, 1, 2 = R, G, B dello strumento, risposta non caratterizzata). Il riferimento dei fattori dichiara le proprie bande (`instrument_rgb` per i fattori dichiarati dall'utente; quelle di M3.q per i fattori stimati). Nella validazione della ricetta, prima di ogni lettura di campioni: `input_bands` assente → `invalid_input`, `post.param.input_bands`; `input_bands` fuori dall'insieme supportato → `unsupported`, `post.band_unsupported`; bande del riferimento diverse da `input_bands` → `incompatible`, `post.band_mismatch`; 0 calcoli in ogni caso. `FILTER` non entra in nessun controllo: si riporta com'è (o assente) nella provenance e nel report, accanto alle bande dichiarate. Bande del catalogo e banda stretta rinviate a M3.q (C-16), registrato in §14 del piano. Decisione in K1 (ADR-10) e K2b (C-09 campo 2); parametro e controllo in K5; test in T-M3K-C09-09 (parte bande, K5).
- B. Bande dedotte dalla stringa `FILTER`: un'euristica su un testo libero della camera, senza insieme di bande né risposta, e un `FILTER` mancante diventerebbe un default.
- C. Nessun controllo di banda in M3.k, tutto a M3.q: F-POST-04.a resterebbe senza la parte «bande supportate».
- D. Controllo sul solo riferimento, con ogni `rgb` trattato come `instrument_rgb` e il limite dichiarato: l'ingresso non dichiara nulla, quindi l'assunzione su di lui resta un valore implicito.

**Raccomandazione: A.** È la direzione del coordinatore (banda come parametro dichiarato, assenza → stop tipizzato, nessun default, `FILTER` solo riportato), segue il precedente di ADR-08.b e rende verificabile la frase di F-POST-04 col minimo che P0 sa dire, senza inventare una risposta spettrale. Nessun testo dei contratti la contraddice.


**Blocca altre slice.** Q4b e Q9b di M3.q (regola di banda). Deciso al punto 78 (esito sotto).

**Esito: DECISA: A**, coordinatore, punto 78 (le opzioni B, C e D sono superate). Testo: ADR-10 parte colore (K1: insieme `instrument_rgb`, regola delle bande dichiarate); C-09 campo 2 (K2b). Unità: K5 (parametro `input_bands` e controllo), K10 (`FILTER` riportato); test T-M3K-C09-09, T-M3K-RPT-01; bande del catalogo e banda stretta a M3.q (§14 del piano).

---

## L19. Metadati in ADU dopo un cambio di unità

**Domanda.** Che cosa diventano `saturation_adu`, `offset_adu`, `pedestal_adu`, `conversion_gain_e_per_adu` e `gain` dopo un operatore che cambia unità (livelli, curva, asinh: `dimensionless`)?

**Fatti.**
- `frame_metadata` (ADR-03.a riga 55) porta campi in ADU letti da `SATURATE`, `OFFSET`, `PEDESTAL`, `EGAIN`, `GAIN` (`fits_header.cpp:18-24`); gli operatori esistenti copiano i metadati dell'ingresso (`calibration.cpp:746`, `master.cpp:571`).
- ADR-03.a riga 33: bit `saturated` per «valore ≥ soglia di saturazione dichiarata»; un consumatore a valle che applicasse `saturation_adu` a un'immagine `dimensionless` userebbe una soglia sbagliata dall'aspetto giusto. ADR-03.a riga 12: l'unità non cambia in silenzio.
- Il bilanciamento non cambia unità ma scala i canali in modo diverso: una soglia in ADU unica per i tre piani non vale più per piano.

**Opzioni.**
- A. Gli operatori che cambiano unità o scalano per canale tolgono dall'uscita i campi in ADU (`saturation_adu`, `offset_adu`, `pedestal_adu`, `conversion_gain_e_per_adu`), che diventano assenti (`std::nullopt`, ADR-03.a riga 7) e quindi non scritti nel FITS; i valori dell'ingresso restano nella provenance del nodo a monte. Gli altri campi (esposizione, filtro, camera, temperatura, `gain` come impostazione della camera) si copiano. Regola in K2 (C-09 campo 2), test in T-M3K-INV-01.
- B. Conservare i campi con l'unità dichiarata (per esempio la soglia trasformata con la stessa funzione): richiede un campo nuovo o una convenzione in `frame_metadata`, cioè un cambio di confine; e per la curva la soglia trasformata non è una soglia di saturazione.
- C. Copiare tutto: dati sbagliati dall'aspetto giusto.

**Raccomandazione: A.** Nessun cambio di confine, nessun valore sbagliato a valle; l'informazione resta nella provenance.

**Esito: DECISA: A**, coordinatore, punto 78 (le opzioni B e C sono superate). Testo: C-09 campo 2 (K2b). Unità: K6, K7, K8 (metadati dell'uscita); test T-M3K-INV-01.

---

## Stop e costanti introdotti da K0

Ogni costante non derivata è un tetto dichiarato con l'unità che lo conferma e il test con ID che lo verifica; ogni stop nuovo ha un test con ID. `python3 -S tools/m3k_conti.py` controlla ogni valore nel suo posto, compresi i valori di questa tabella e i numeri di K3 in `plans/M3k.md`.

| Costante | Valore | Tetto di | Unità che la conferma | Test |
|---|---|---|---|---|
| `F_t` | 16 384 | byte dei contatori del report e degli scalari di un task | K11 | T-M3K-MEM-01 |
| `R_rep` | 65 536 | byte del report JSON e testuale del nodo | K10, K11 | T-M3K-MEM-01 |
| `HB_k` | 4 831 680 | byte degli header dell'immagine (cinque HDU) e di `clip_map` (un HDU) | K11 | T-M3K-MEM-01 |
| `D` | 1 048 576 | byte del buffer di lettura dello staging nel `finalize` | K11 | T-M3K-MEM-01 |
| `TPL` | formula di ADR-06 «Estensione M3.k» | byte del modello di header di una riga | K11 | T-M3K-MEM-01 |

| Stop | Categoria | Dove | Unità | Test |
|---|---|---|---|---|
| `resources.planner_input` (campi `post_*`, selettori a coppie) | `invalid_input` | ADR-06 «Estensione M3.k», Ingresso | K11 | T-M3K-MEM-01 |
| `sched.job_exceeds_budget`, `spill.quota_exceeded` (job per pixel) | `budget` | ADR-06 «Estensione M3.k», Stop | K11 | T-M3K-MEM-01 |
| `post.clip_map` | `invalid_input` | ADR-06 «Estensione M3.k», «Artefatto `clip_map`» | K11 | T-M3K-JOB-01 |
| `post.plane_layout` | in C-09 campo 10 | ADR-03.b §b.14, «Regole delle righe di M3.k» | K5 | T-M3K-OPS-01 |
| `op.phase_blocked`, `op.linearity_blocked` (righe di M3.k) | `incompatible` | ADR-03.b §b.14 | K5 | T-M3K-OPS-01 |

## Scelte di K0

Dove il punto 78 lascia margine; ciascuna con le opzioni scartate.

1. Simbolo dello shift dell'asinh: `o_c` (L8; i fattori del bilanciamento restano `s_c`). Scartati: `s_c` per entrambi, che il punto 78 vieta; `b_c`, che si confonde col black point dei livelli.
2. Modello di memoria dei job per pixel (L12): un solo modello per i cinque tipi, nella forma del piano del debayer di «Estensione M3.d» con raggio 0, selettore `post_planes`; a blocchi il budget riduce prima il tile, poi i worker, e il minimo fattibile è il minimo su `t ∈ [1, t_a]` (`t_a` = `tile_rows` esplicito, che fissa il tile, oppure automatico di R3.1), come «Estensione M3.h» e R2.r; i digest dei blocchi dello staging (`32·T·G_o`) sono contati come in «Estensione M3.g» e «Estensione M3.h». Scartati: un modello per tipo, che ripeterebbe la stessa formula cinque volte; il minimo al solo `tile_rows` automatico, che fermerebbe un job che sta nel budget con un tile più piccolo e dichiarerebbe come minimo fattibile un valore più grande di quello vero (casi kc e kd di ADR-06).
3. Blocco fra canali dell'uscita contato per ogni `rgb` con varianza (`K_o`), anche nel caso dell'eccezione di ADR-17.b §b.4: maggiorazione di `3·E` byte per pixel solo in quel caso. Scartato: un campo `post_out_channel_block` in più, che aggiunge casi di stop senza cambiare il minimo dei casi ordinari.
4. Campo di KM per i tipi di M3.k: `shared_bytes` = `shared_b(t_min)`, `per_task_bytes` = `per_task_b(t_min)` e `minimum_feasible_bytes` = `B_min`, il minimo vero della residenza a blocchi (`t_min` è il tile che lo dà), uguale al valore del contesto dello stop; senza `scratch` il minimo vero è `W_min` e lo dice lo stop del job. Scartato: passare la configurazione delle risorse alla funzione, che cambierebbe la firma fissata al punto 78.
5. `clip_map`: valore 0 sui pixel invalidi dell'immagine (l'invalidità resta nella maschera dell'immagine); con `scale_common` il valore 2 non compare (una componente scalata ha derivata non nulla e il report la conta fuori gamut); `clip_map_version` = 1; una funzione pura di validazione scritta da K11 e chiamata da ogni lettore (DN6 di M3.l, R7 di M3.r), con lo stop `invalid_input`, `post.clip_map` (T-M3K-JOB-01). Scartati: un lettore per consumatore, contro il criterio del punto 8; il valore 2 per i pixel scalati, che li segnerebbe come persi.
6. Confine esatto dei punti clippati (livelli, curva, gamut, lato basso): la derivata unilaterale di modulo maggiore, quindi la riga non si annulla; è la regola di ADR-17.b §b.7 già scritta. Scartato: riga nulla sul confine, che darebbe varianza 0 a un pixel che non ha perso informazione.
7. Dominio di `Δ_max` (ADR-17.b §b.12): la regola è una condizione sufficiente, `t ≥ 7` con `n·2·φ(t)/t ≤ 10⁻⁶` (`n` numero delle variabili gaussiane che entrano nelle statistiche, `C·K·P` per un operatore per pixel), oppure un altro evento con probabilità di uscita ≤ 10⁻⁶ dimostrata nel protocollo della slice; il protocollo di M3.k (K3) sceglie il più piccolo multiplo di 0,01 che la soddisfa. Nessun vincolo nuovo sui protocolli già scritti di M3.c e M3.h, che usano eventi propri: un `t` più grande è solo più conservativo (allarga `Δ_max`, la potenza si verifica a parte). Scartati: il più piccolo multiplo di 0,01 come regola per ogni slice, che renderebbe difformi protocolli già scritti senza alcun guadagno; `t` reale non arrotondato nel protocollo di M3.k, che non si scrive in modo verificabile; la formula `C·K·P` per tutti, che sottostima `n` dove le sorgenti sono più dei pixel (pila con master).
8. Categoria di `post.plane_layout` rinviata a C-09 campo 10, come la riga `demosaic` rinvia a C-03. Scartata: fissarla in ADR-03.b, che non è la casa dei codici degli operatori.
9. Mappa `tests/trace/M3k.tsv`: righe di `M3h.tsv` più le righe della tabella ID → test di `plans/M3k.md` §8 con i token pianificati, come lo scheletro di H0 (il testo di K0 nel piano dice «senza test»; i token pianificati rendono la copertura controllabile dallo script e restano non coperti finché le unità non fondono i test). Aggiunte rispetto alla tabella del piano, sul precedente di M3.g e M3.h: T-M3C-VAR-09 nelle righe ADR-17.b e D-17.b, T-M3K-OPS-01 nella riga ADR-03.b, T-M3K-MEM-01 e T-M3K-MEMFN-01 nella riga ADR-06. Scartato: righe senza token, che `tools/m3k_conti.py` non potrebbe confrontare con la tabella del piano.
10. Sezione M3.k di `docs/test-matrix.md` con i 28 ID nuovi di `plans/M3k.md` §8 e la quota di T-FBK-01, come G0a di M3.g; criteri e classi li fissa C-09 (K2b).
11. Linearità dell'uscita (precisazione di L2): funzione del tipo, dei parametri e della linearità dichiarata dell'ingresso, mai dei dati; nessun operatore rende `linear` un ingresso `nonlinear` (livelli `keep` su ingresso `nonlinear` → `nonlinear`); vale anche per l'elenco dei trasparenti di L10 e per X9 di M3.n (richiesta ad altre slice); caso in T-M3K-OPS-01. Scartata: la linearità dai soli tipo e parametri, che dichiarerebbe `linear` i livelli `keep` dopo una curva o un asinh con `k > 0` e farebbe calcolare i rapporti di §10.10.1 su dati non lineari presentati come lineari (ADR-03.a riga 12).
12. Gamut a `dimensionless` anche su ingresso lineare in ADU (ADR-03.b §b.14, «Grandezza conservata»): il gamut porta i valori nel cubo del display `[0, 1]³`, che è adimensionale, quindi dopo il gamut l'unità è `dimensionless` e la grandezza conservata è assente, come dopo livelli, curva e asinh (L2 elenca questi tre). Scartata: tenere l'unità dell'ingresso, che dichiarerebbe in ADU valori clippati o scalati al cubo del display.

## Lacune nuove di K0

Decise dal coordinatore dopo K0; l'esito è in fondo a ogni lacuna.

- **N1. Codice dello stop della portata assente (L17).** Fatti: per varianza presente e `variance_scope` assente, C-03 campo 2 (riga 8 della tabella degli stop, `docs/contracts/C-03-debayer.md:53`) e C-04 (`docs/contracts/C-04-stelle.md:77`) usano `metadata_missing`, `var.scope_unknown_input`; M3.g (`docs/decisions/M3g-lacune.md:395`) `unsupported`, `variance.scope_unknown`, che è anche il nome del codice derivato di `measure` (ADR-03.b §b.13, `docs/contracts/ADR-03-pixel-maschere.md:479`); l'opzione A di L17 scrive `unsupported`, `var.scope_unknown`. Opzioni: A, tenere `var.scope_unknown` (quarta variante); B, allinearsi ai contratti chiusi C-03 e C-04 (`metadata_missing`, `var.scope_unknown_input`); C, allinearsi a M3.g (`unsupported`, `variance.scope_unknown`, stesso nome del codice di `measure`). Raccomandazione: B, perché la condizione è un metadato mancante e due contratti chiusi la chiamano già così; la variante di M3.g si allinea nel suo contratto C-06 (G1). **Esito: DECISA: B**, coordinatore, punto 111 (f): `metadata_missing`, `var.scope_unknown_input`, un solo nome per C-03, C-04, M3.g e M3.k; dove un contratto chiuso ne usa un altro si emenda alla prima unità che lo tocca. Testo: C-09 campo 2 (K2b), L17 sopra.

## Review del piano

- Giro 1: FAIL, 20 MED e 20 LOW; artefatto `.omc/artifacts/ask/review-M3k-plan-round1-claude-20261111-1604.md`.
- Giro 2, solo il delta: FAIL, 4 MED, 11 LOW e 1 rilievo fuori delta; artefatto `.omc/artifacts/ask/review-M3k-plan-round2-claude-20261111.md`.
- Arbitraggio del coordinatore: MED del giro 2 accolti e corretti, nessun terzo giro; i contratti si rivedono nella loro unità.

## Riconciliazione delle interfacce

Decisioni del coordinatore (`docs/decisions/M3-interfacce.md`, punti 1-46) e richieste delle altre slice; piani citati per sezione e unità.

Punti applicati:
- Punto 34: i test rossi di K5…K14 si fondono solo col codice che li rende verdi (§2, §6 «Fusione del codice»).
- Punti 36 e 45: ordine degli emendamenti sui file condivisi secondo la catena dei gate (`tools/trace.py prereqs`): `operations.hpp` e `operations.cpp` dopo H3 di M3.h e prima di M3.j, M3.i, M3.l, M3.m (§4 «File condivisi», §12 «Confini condivisi»); K0 parte dal testo delle unità di documenti di M3.c…M3.h sugli stessi contratti (C0a, D0a, E0a, F0a, G0a, H0) e le slice seguenti dal suo (§4, §6 ordine e «Possono partire prima», K0, §16). K5 tocca anche `operations.hpp` (§4).
- Punto 42: L6 decisa (A1, CORE-MATH `asinh`, `exp`, `sinh`, `asin`; `pow` e `atan2` esclusi); K2 diventa «contratto C-09 e adozione di CORE-MATH» con `third_party/core-math/`, riga in `U12-third-party.md`, audit in `docs/decisions/M3k-core-math.md`, test T-M3K-CMA-01 e T-M3K-CMA-02, riesecuzioni T-M2F-02, fuzz breve, T-M2R5-05 (§4, §6 K2 e tabella dei modelli, §8 tabelle e tolleranze con `k_ulp = 0,5`, §10 punti 3-4, §11, §12, §13 «LUT» e `plans/M3.md` riga 67); emendamento di ADR-07.a in K0 non più condizionato (K0, §4); offerta OK9 a M3.q (§3); L6 e L13 aggiornate qui. Il riferimento R-A/R-B di L6 è deciso al punto 78 (R-B).
- Punto 46: nessun cambio (M3.k copia il WCS nelle card, non legge `astro.wcs.v1`).
- Punto 111 (f): stop della portata assente `metadata_missing`, `var.scope_unknown_input` (L17, N1); mappa coi token pianificati confermata (scelta 9); il test dell'obbligo U12 di CORE-MATH resta `T-U12-13`, nessun ID T-M3K-CMA-03: token pianificato nella riga NFR-LIC-01.d di `tests/trace/M3k.tsv` e in K2a del piano.
- Punto 47: (a) un'unità che non chiama codice delle slice precedenti si fonde senza aspettare il loro gate (K2a, adozione di CORE-MATH; vale anche per KM); il codice di K5…K14 resta dopo il Gate M3.h; (b) il codice di `measure` dei fattori lo crea M3.q nel ramo `color_node` e K10 non ne aggiunge (D3 chiusa); (c) la riga CORE-MATH entra nella tabella delle dipendenze di `plans/M3.md` con l'emendamento del piano master.
- Punto 55 (c): catena dei gate per `operations.*`: h, k, j, i, l, m (K5 dopo H3, prima di J9a/J11, I3, DN4).
- Punto 58: la sorgente dei fattori `color_node` (C2) si decideva prima del contratto di M3.k; chiusa dal punto 62 c.
- Punto 62 (c): C2 chiusa, `factors_source` = `declared` | `color_node` (OK6, L8, K5, §14 del piano). (e): K2 si divide, K2a è l'adozione di CORE-MATH (libreria, `U12-third-party.md`, audit, emendamento di ADR-07.a, T-M3K-CMA-01 e T-M3K-CMA-02; senza lacune, fondibile presto), K2b è il contratto C-09 (bloccato da L1…L19); il «K2» dei punti 42 e 58 e dei piani di M3.m e M3.q indica K2a. (f): L10 si decide insieme a L12 di M3.l, prima di K0, con una sola implementazione della ricerca dell'antenato.
- Punto 63 (a): K5…K14 dopo il ff del Gate M3.h (`M3.k requires_all M3.h`); restano anticipate K2a e KM, che usano solo la base. (b): unità nuova KM, anticipata, aggiunge a `job_type_entry` il campo della funzione pura del piano di memoria con la forma dell'offerta OF7 di M3.o (OK10), col test T-M3K-MEMFN-01 e la riga nella mappa; K11 lo riempie per i tipi di M3.k.
- Correzioni della review incrociata: D2 chiusa (M3.l ha adottato i nomi), D3 chiusa (punti 47 b e 63 e), IK7 allineata al nome fissato da L2 di M3.g (`surface_brightness` | `integrated_flux`).
- Punti verificati già applicati, nessun cambio: 1, 2, 3, 9, 10, 13, 16, 17, 18, 23, 24, 27, 28, 29, 31, 32 (§2, §3, §6, §8, §10). Punti senza effetto su M3.k: gli altri.

Richieste accolte:
- M3.i, R1 di `plans/M3i.md` §3: le righe di OK2 servono a M3.i solo per le uscite lineari (OK2).
- M3.j, divergenza 2 di `plans/M3j.md` §3: luminanza come offerta ferma, funzione pura esportata con la regola dei pixel invalidi di L15, unica implementazione chiamata anche dall'asinh (OK5, K7, test nuovo T-M3K-LUM-01, mappa di F-POST-06.a.1 e C-09).
- M3.n, X8 di `plans/M3n.md` §3: funzione pura che applica la descrizione congelata del nodo, bit-identica all'artefatto del job (OK3, K12, T-M3K-DET-01).
- M3.l, `plans/M3l.md` §3 (riga di OK4) e DN6: mappa per pixel dei pixel fuori regime e dei punti non derivabili restituita dalla funzione di G-NOISE-NL (OK4, K9, T-M3K-NNL-02).
- M3.q, R2 di `plans/M3q.md` §13 e L7 A: `factors_source` = `declared` | `color_node`, senza default, in M3.k solo `declared`; `color_node` aggiunto da M3.q in Q9b col kernel puro di K6 (OK6, K5, T-M3K-C09-09, L8, §14). C2 chiusa: deciso dal coordinatore (punto 62 c).
- M3.q, R5: chiusa dal punto 42 (OK9).
- M3.h, L1 della bozza (pila senza righe): la funzione delle righe di M3.k su un ingresso senza righe si ferma con `var.marginal_input` (OK2, K9, T-M3K-ROW-01).

Richieste non accolte:
- M3.q, Q9b e L7 A: codice di `measure` per l'incertezza dei fattori non propagata emesso dal bilanciamento di M3.k. Chiusa, deciso dal coordinatore (punti 47 b e 63 e): il codice lo crea M3.q nel ramo `color_node`; K10 non ne aggiunge (nessun codice proprio). Divergenza D3 del piano chiusa.
- M3.l, nomi degli esiti di G-NOISE-NL nella tabella di `plans/M3l.md` §3: restano quelli di L10; M3.l li ha adottati (`plans/M3l.md`:67 e :289; divergenza D2 chiusa).
