# Contratto C-01.b: calibrazione del light, forma completa

Stadio: C-01.b, light completo (registro riga 3428; aggregato C-01 riga 3426; testo §10.2 righe 1355-1369 del piano). Archi: C-01.b `requires_all` C-01.a e `decided_by` ADR-16.b e ADR-09.b (righe 4110-4112); F-CAL-02.b `requires_all` C-01.b (riga 3730) e `requires_when` G-OFFSET con P-OFFSET (riga 4396); G-OFFSET `requires_all` F-IO-04 (riga 4372). G-OFFSET: «Offset light noto e ledger», stadio M3.a (riga 3560); P-OFFSET: «Ricetta seleziona divisione flat: offset light richiesto» (riga 3590). Piano: §9.3 (righe 1227-1242), §9.6 (1276-1286), §9.8 (1302-1312), §9.9 (1314-1331), §10.1 (1335-1351), F-IO-04 (riga 1815).

C-01.a è la forma minima nella parte `.a` di [ADR-16](ADR-16-stati-master.md) (ricetta `dark_matched_flat_dark_flat`) e resta valida; questo file non la ripete. Dipendenze fra contratti: [ADR-16.b](ADR-16-stati-master.md#estensione-adr-16b-matrice-completa-della-calibrazione-m3) (analisi G-CAL, catene, default, P-LOST, ledger, numerica) e il verbale [D-16](../decisions/D-16-calibrazione-incompleta.md); [ADR-03.b](ADR-03-pixel-maschere.md) §b.2 (`decoder_state`), §b.5 (coverage), §b.13 (capability), §b.14 (tabella delle operazioni); [ADR-08.b](ADR-08-decoder-pack.md) §2.4, §2.6, §2.9 (nero dichiarato, ipotesi H3, record del decoder); [ADR-17.a](ADR-17-varianza.md). ADR-09.b, l'altro `decided_by`, non ha ancora un contratto: le catene sono quelle di ADR-16.b, e un ADR-09.b che le cambi riapre questo contratto. Unità che lo implementano: M3.a (G-OFFSET nell'analisi e nel ledger, dominio dell'ingresso, coverage nell'analisi), M3.c (esecuzione, residuo del percorso parziale, varianza, metriche).

Ogni clausola è una **regola** (vincolo del prodotto, verificato dal test indicato), un **fatto** (con la fonte) o un'**ipotesi** (dichiarata, con il test o l'unità che la prova). Una regola ha una sola casa: dove ADR-16.b fissa già il contenuto, qui c'è il rimando.

Fuori da C-01.b: dark scalato `L − B − α(D − B)` (F-CAL-05, P1, M6.f); bad pixel map (F-CAL-04, M3.c); regione di normalizzazione del flat (F-CAL-03.b); covarianze e master usato in due catene (ADR-17.b); scelta fra più master per ruolo (F-IO-03, ADR-15); light RGB o in elettroni (§3).

Testo emendato (L2 di M3.c, decisione del coordinatore dell'11 novembre 2026, `docs/decisions/M3c-lacune.md`): la regione di normalizzazione del flat esce da questo elenco; la regola è in ADR-16.b §b.15, e §8 la applica.

Testo emendato (C-01.b-bpm, §bpm.13 punto 1): la bad pixel map (F-CAL-04, M3.c) esce da questo elenco; la regola è nell'estensione [C-01.b-bpm](#estensione-c-01b-bpm-bad-pixel-map-f-cal-04-m3c).

## 1. Problema matematico

Regola. Stimare `S` da `L = B + t_L d + q S + eps` con una delle ricette di ADR-16.b §b.5 (catena del light × catena del flat), scelta prima dell'esecuzione secondo §b.1 e §b.6. Notazione di ADR-16.b §b.5. Per un light RAW `b_L(r, c)` è il nero dichiarato dal decoder, valutato con l'ipotesi H3 di ADR-08.b §2.4 (`b_L = black + black_per_color[FC(r, c)] + P(r, c)`, intero esatto).

**Uso del nero del decoder (G-OFFSET).** Regola: il prodotto non sottrae mai `b_L` dai campioni. Nessuna catena lo usa: campioni, varianza e maschera di uscita dipendono dai campioni, dai piani di varianza, dalle maschere, da `saturation_adu` e dai parametri della catena selezionata, mai dai campi del nero di `decoder_state` (`black`, `black_per_color`, `black_pattern`). `b_L` entra in tre punti soltanto:

1. compatibilità fra ingressi RAW, come sentinella dell'offset (ADR-16.b §b.7);
2. voce `light_offset` del ledger e residuo del percorso parziale nel report (§10);
3. codici di capability `calib.offset.known_not_removed` e `calib.assumption.decoder_black` (ADR-03.b §b.13).

Stato dell'offset del light dopo la catena: tabella di ADR-16.b §b.5. Qui si precisa che cosa significa «noto»:

- `removed`: un master (`B` o `D`) ha tolto l'offset misurato sui suoi frame;
- `known_not_removed`: il light ha `decoder_state` (ADR-03.b §b.2) e il record del decoder dichiara `black_applied_by_decoder = none` (ADR-08.b §2.4, §2.9). «Noto» vuol dire dichiarato dal decoder e non sottratto da nessuno, non misurato;
- `unknown`: ogni altro light. Un FITS con `offset_adu` (keyword `OFFSET`, ADR-03.a) resta `unknown`: il valore è un'impostazione della camera, e né l'header né lo standard FITS ne dichiarano la relazione con il livello in ADU dei campioni.

Fatto, per costruzione: nessuno stadio prima della calibrazione sottrae il nero dichiarato. Il decoder non lo sottrae (ADR-08.b §2.2, ipotesi H1, T-M3A-RAW-02). Un master da RAW `bias_included` è combinato dai campioni dei frame (C-02.a), che contengono lo stesso nero del light; un `D'` o un `DF'` ha l'offset tolto da un bias, non da `b`. Quindi `L − D` e `L − B` tolgono l'offset una volta sola, e `b_L` non si può sottrarre in aggiunta senza contarlo due volte.

Residuo del percorso parziale. Con offset `known_not_removed` e catena del flat che divide (`flat_division_offset = known_not_removed`, ADR-16.b §b.5), il report dichiara `r(r, c) = b_L(r, c) / Q(r, c)`. È il residuo dell'offset **dichiarato**: il residuo fisico è `(B + t_L d)/Q` con `light.none` e `B/Q` con `light.dark_sub_partial`, e il prodotto non lo misura (§3, H-BLK). Senza divisione il residuo dichiarato è `b_L`.

Testo emendato (L14 di M3.c, decisione del coordinatore dell'11 novembre 2026, `docs/decisions/M3c-lacune.md`): il residuo fisico è `(B + t_L d)/Q`, con `light.none`, e il prodotto non lo misura (§3, H-BLK). Il percorso parziale esiste solo con `light.none` su un light RAW: `known_not_removed` chiede `decoder_state`, e `light.dark_sub_partial` usa `D'`, che è solo un master esterno e con un light RAW è `decoder_state_mixed` (ADR-16.b §b.7, §b.14); con `D'` il light è FITS e l'offset è `unknown`. Il caso «`B/Q` con `light.dark_sub_partial`» non si raggiunge e non si ripete qui. Il resto del paragrafo resta.

## 2. Dominio, unità e prerequisiti

Stati, ruoli, unità, fasi e compatibilità dei master: ADR-16.b §b.2, §b.3, §b.7. Il light ha un dominio proprio. Regola (chiude la questione dell'ingresso fuori dalla propria riga):

- **Il light non è un candidato.** Fase, linearità, unità e layout del light fuori dalla regola fermano l'analisi, perché senza light non esiste alcuna ricetta. Si controllano in quest'ordine e il primo violato dà lo stop:
  - fase diversa da `raw`: `op.phase_blocked`, valutata prima della linearità;
  - linearità diversa da `linear`: `op.linearity_blocked`. Questi due codici e la loro precedenza sono quelli di ADR-03.b §b.14, riga `calibrate_light`;
  - unità diversa da `adu`: `unsupported`, `calib.unit`;
  - layout diverso da `mono` o `cfa`: `unsupported`, `calib.plane_layout`. Unità e layout seguono ADR-16.a §2.
- **Un master fuori dominio** è `excluded` con il motivo `phase`, `linearity`, `unit` o `layout` (ADR-16.b §b.3), il primo violato nello stesso ordine, dopo lo stato (ADR-03.b §b.14), e l'analisi prosegue.
- ADR-16.b §b.2 è allineato a questa regola.

Prerequisiti aggiunti da questo contratto:

- coverage assente su ogni ingresso (§7, regola C7.3);
- `pedestal_adu` del light presente e diverso da zero: stop come in ADR-16.a §2 (`calib.pedestal`). Il piedistallo non è un offset noto. Un master con piedistallo è `excluded` nell'analisi con motivo `pedestal` (ADR-16.b §b.3).

Verifica: T-M3A-C01-06 (dominio), T-M3A-C01-07 (coverage).

## 3. Ipotesi e limiti

- Le ipotesi di ADR-16.a §3 e di ADR-16.b §b.2 e §b.5 restano: H-D' e il limite termico di `flat.bias`.
- **H-BLK, ipotesi non verificata.** Che `b_L` approssimi l'offset fisico `B` del light. Il prodotto non la verifica, e per questo non sottrae `b_L` (§1). Fatti che la rendono non verificabile in P0:
  - l'API di LibRaw non distingue il nero letto dal file da quello delle tabelle per modello (ADR-08.b §2.4);
  - le operazioni del firmware non sono osservabili (`camera_processing = unknown`, ADR-08.b §2.9);
  - `BlackLevelDeltaH`/`V` non sono coperti;
  - i pixel mascherati del nero ottico non si importano (ADR-08.b §2.3).

  Nel percorso parziale il residuo dichiarato vale come limite proprio sotto H-BLK. La componente termica `t_L d / Q` non è stimata.
- **Linearità dell'uscita.** Fatto: ogni catena ha la forma `C = (L − X)/Q` oppure `Lc = L − X`, con `X` e `Q` che non dipendono da `L`, quindi l'uscita è affine in `L`. Con un light `linear` resta lineare nel segnale a meno di un termine additivo. La linearità si riferisce al segnale al netto del livello di buio (EMVA 1288, riferimento di §5): il residuo additivo è una limitazione di capability (`calib.offset.*`), non di linearità. L'uscita ha quindi `lin = linear` per ogni catena. Che una misura accetti il residuo lo decide il suo contratto, con `assess_measure` di ADR-03.b §b.13. C-14 (antenato lineare) e C-16 (fotometria) non sono ancora scritti: devono dichiarare il proprio insieme accettato rispetto a `calib.offset.known_not_removed`.
- **Curva di linearizzazione.** Ipotesi: con `linearization = decoder_curve` nero e campioni stanno nello stesso dominio dopo la curva. Secondo la specifica DNG, la tabella si applica prima della sottrazione del nero; la specifica non è riletta in questa unità. Le coppie RAW hanno `curve_sha256` uguale (ADR-16.b §b.7).
- **Limite: unità `electron`.** Non ammessa, light stop e master `excluded`. Il modello di varianza di ADR-17.a è in ADU.
- **Limite: light `rgb`.** Non ammesso. Il decoder produce solo CFA (ADR-08.b §2.3, `raw.not_cfa`), e un light RGB con fase `raw` non ha una catena definita in ADR-16.b. Il §10.2 del piano elenca ADU, elettroni e RGB; C-01.b copre ADU, mono e CFA.

## 4. Alternative e scelta

Catene e default: ADR-16.b §b.5 e §b.6, D-16. Per l'offset del light si sono confrontate tre alternative:

| Alternativa | Esito | Motivo |
|---|---|---|
| A. Sottrarre `b_L` in automatico quando manca un master dell'offset | Scartata | Trasforma una sentinella non verificata (H-BLK) in una correzione. Con un master presente sottrarrebbe l'offset due volte (§1) |
| B. Catena esperta `L − b_L` con limite dichiarato `|B − b_L| ≤ bound` | Scartata per P0 | Richiede un nuovo stato dell'offset, nuove voci del ledger, nuovi codici di capability e una riga nuova nelle priorità di D-16, cioè una revisione di ADR-16.b, D-16 e ADR-03.b. Il bisogno, dividere per `Q` senza master dell'offset, è già coperto dal percorso parziale esplicito con residuo dichiarato |
| C. Nessuna sottrazione; `b_L` come sentinella, voce del ledger e residuo dichiarato | **Scelta** | Afferma solo ciò che il prodotto sa: nero dichiarato e non sottratto. L'offset si toglie solo con un master |

Condizioni perché un'unità futura possa sottrarre `b_L`:

- una misura che confronti `b_L` con l'offset dello stesso light, con una tolleranza fissata prima: per esempio i pixel di nero ottico importati come geometria dichiarata, che oggi ADR-08.b §2.3 esclude;
- la revisione di ADR-16.b, D-16 e ADR-03.b descritta in B.

Un bias compatibile non basta: rende `light.bias` disponibile, e quella catena ha la priorità.

## 5. Riferimenti indipendenti e stato

Nessuna derivazione da software esistente (DEC-02, NC-15). I testi seguenti non sono stati riletti in questa unità: il contratto non dipende da un loro valore numerico, li usa per modello, definizioni e ordine delle operazioni.

- Modello del segnale con livello di buio e corrente di buio proporzionale all'esposizione; linearità definita sul segnale al netto del buio; misura del buio da immagini al buio: EMVA Standard 1288, *Standard for Characterization of Image Sensors and Cameras*, Release 4.0, European Machine Vision Association, 2021.
- Bias, dark, flat e ordine delle correzioni nella riduzione di immagini CCD; livello di bias dall'overscan e sua variazione: S. B. Howell, *Handbook of CCD Astronomy*, 2ª ed., Cambridge University Press, 2006, cap. 4.
- Offset elettronico e trasferimento dei fotoni: J. R. Janesick, *Scientific Charge-Coupled Devices*, SPIE Press, 2001.
- Tag `BlackLevel`, `BlackLevelRepeatDim`, `BlackLevelDeltaH`/`V`, `LinearizationTable` e ordine linearizzazione → sottrazione del nero → scala: Adobe, *Digital Negative (DNG) Specification*, versione 1.6.0.0, 2020 (la stessa citata in ADR-08.b §6).
- Propagazione della varianza: JCGM 100:2008 (GUM), §5.1.2 eq. (10).
- Aritmetica in virgola mobile: N. J. Higham, *Accuracy and Stability of Numerical Algorithms*, 2ª ed., SIAM, 2002, cap. 2-3 (come ADR-16.b §b.12).
- Header FITS e unità: W. D. Pence et al., «Definition of the Flexible Image Transport System (FITS), version 3.0», *A&A* 524, A42, 2010.
- Campi del nero in LibRaw: fatti letti negli header installati (ADR-03.b §b.2, ADR-08.b §2.4).

## 6. Numerica, stabilità e varianza

- **Catene.** Regola: numerica e tolleranze di ADR-16.b §b.12 (f64 dai campioni, ordine scritto, un solo arrotondamento finale).
- **Nero dichiarato.** Regola: `b_L(r, c)` si calcola in interi a 64 bit, in modo esatto (ADR-16.b §b.7), e si converte in f64 senza errore. Fatto: la somma di tre `uint32_t` è minore di `2^34 < 2^53`.
- **Residuo del percorso parziale.** Regola: si calcola come una catena con `Lc = b_L` esatto, cioè `k_L = 0` ed `E_x = 0` in ADR-16.b §b.12, con lo stesso `Q` della catena del flat selezionata. Bound per pixel:
  - `|r̂ − r| ≤ γ_m |r|`, con `m` = 1 (`flat.given_q`), 3 (`flat.normalize`), 5 (`flat.dark_flat`, `flat.bias`), nelle stesse ipotesi di §b.12;
  - `|r̂ − r| ≤ ρ_i |r|` con il bound generale (`flat.bias_dark_flat_sub`).

  Testo emendato (L14 di M3.c, decisione del coordinatore dell'11 novembre 2026, `docs/decisions/M3c-lacune.md`): il bound è `|r̂ − r| ≤ γ_5 |r|` (`m` = 5), per `flat.dark_flat` e `flat.bias`, nelle stesse ipotesi di §b.12. Sono le sole catene che dividono e si combinano con un light RAW, l'unico light con un percorso parziale (§1): `flat.given_q` e `flat.normalize` chiedono un flat preparato e `flat.bias_dark_flat_sub` un `DF'`, master esterni che con un light RAW sono `decoder_state_mixed` (ADR-16.b §b.14). Le righe con `m` = 1, `m` = 3 e col bound generale non si raggiungono.

  Il report riporta, per ciascuno dei quattro canali CFA, `G1` e `G2` separati, il minimo e il massimo di `r̂` sui pixel validi dell'uscita. Fatto: minimo e massimo sono 1-lipschitziani in norma infinito, quindi `|min r̂ − min r|` e `|max r̂ − max r|` sono al più `max_i |r̂_i − r_i|`, preso sui pixel del canale. Valori in f64, senza arrotondamento al tipo del light. Un canale senza pixel validi nell'uscita (per esempio tutti i suoi light saturi) ha minimo e massimo assenti, dichiarati con motivo `no_valid_pixels` e conteggio 0: non è uno stop, perché l'uscita resta valida, e nessun valore sostituisce quelli assenti.
- **Varianza.** Regola di ADR-16.b §b.10: ogni termine sottratto aggiunge la sua varianza. Per catena, con i master usati una volta:

  | Catena | Varianza |
  |---|---|
  | light | `Var(Lc) = Var(L) + Σ Var(termini sottratti)` |
  | `flat.dark_flat`, `flat.bias`, `flat.bias_dark_flat_sub` | `Var(Fc)` per somma analoga, `Var(Q) = Var(Fc)/N²` |
  | `flat.normalize` | `Var(Q) = Var(F)/N²` |
  | `flat.given_q` | `Var(Q)` dal piano del flat |
  | ogni catena che divide | `Var(C)` con la formula di ADR-17.a e `Cov(Lc, Q) = 0` |

  Fatto: per una combinazione lineare di ingressi indipendenti la somma delle varianze è esatta (GUM eq. 10). La divisione per `Q` è al primo ordine, come in ADR-17.a, già verificata nel regime di T-M2E-21. La tabella vale con i master usati una volta; con `B` in entrambe le catene vale il modello di ADR-17.b §b.2. T-M3A-C01-08 verifica la tabella sui casi dyadic (per `flat.bias`, i pixel di `flat_bias_exact`: premessa di §9, emendamento di C0c di M3.c); il bound non dyadic è la regola I di ADR-17.b §b.10, verificata in T-M3C-VAR-01.
- Nessun epsilon. `Q` non valido si maschera (ADR-16.a §7).

## 7. Maschere, metadati e bordi

Maschere: ADR-16.a §7 per ogni catena. Saturazione: il `saturation_adu` di ciascun ingresso (ADR-08.b §2.6). Coverage, regole che chiudono la questione aperta di §9.8:

- **C7.1, griglia del sensore.** Regola: la calibrazione è un'operazione per pixel sulla griglia del sensore. L'uscita ha la geometria del light, e il pixel `(x, y)` di uscita viene dal pixel `(x, y)` di ogni ingresso (compatibilità di dimensioni e `roi` in ADR-16.a §2). Non ha un kernel: non accende `support_incomplete` e non produce coverage.
- **C7.2, ingressi senza coverage.** Regola: l'uscita non ha coverage. La validità di ogni campione è nei bit di invalidità, unione di quelli degli ingressi più i bit propri (ADR-16.a §7). Da quei bit la coverage nasce negli operatori geometrici, come frazione dell'area coperta da campioni validi (ADR-03.b §b.5; C-06, M3.g). Lo stack la usa secondo C-07. La calibrazione propaga così la «coverage dei campioni validi» di §9.8 attraverso la validità.
- **C7.3, ingresso con coverage.** Regola: un ingresso con coverage presente è fuori dominio.
  - Fatto: la coverage di ADR-03.b §b.5 è la frazione dell'area di un pixel coperta da campioni validi. La calibrazione combina per aritmetica valori che sono medie su aree diverse, e la frazione coperta del risultato non è funzione delle frazioni degli ingressi. Con due ingressi di coverage `c1` e `c2` l'area coperta da entrambi sta fra `max(0, c1 + c2 − 1)` e `min(c1, c2)`, ed entrambi gli estremi si raggiungono: con `c1 = c2 = 1/2`, metà sinistra e metà destra coperte danno 0, la stessa metà dà 1/2.
  - Light con coverage: stop dell'analisi, `unsupported`, `calib.coverage_input`.
  - Master con coverage: `excluded` con motivo `coverage`, aggiunto alla lista chiusa di ADR-16.b §b.3. Nel preflight del nodo: `unsupported`, `calib.coverage_input`, con l'ingresso nel contesto.
  - La regola vale anche per la ricetta `.a` di ADR-16.a: in M2 non riceve coverage, perché il lettore la produce da M3.a (ADR-03.b §b.5); da M3.a in poi lo stop esclude che la coverage si perda in silenzio. Un ingresso senza coverage non cambia nessun esito di `.a`.
- **Metadati dell'uscita.** Regola: `phase = calibrated` (ADR-16.b §b.5), `lin = linear` (§3), unità `adu`, `measure` secondo ADR-03.b §b.13 (T-M3A-TYP-17), `variance_scope = independent` quando c'è varianza (ADR-03.b §b.4). `decoder_state` non si copia (ADR-03.b §b.2): lo stato consumato va nella provenance e nella voce `light_offset`.

  Testo emendato (C0c di M3.c; decisione 30 del coordinatore sulle interfacce, `docs/decisions/M3-interfacce.md`, richiesta di M3.d accolta): l'uscita `.b` porta `metadata.row_order` del light, copiato (assente nel light, assente nell'uscita); con un light RAW la provenance del nodo `.b` porta, in forma leggibile dal consumatore, i campi della riga «Crop e geometria CFA» del record del decoder del light (ADR-08.b §2.9): pattern risultante, crop con la parità dei margini, `flip` e gli altri campi di quella riga. Prove: T-M3A-C01-09 (`row_order`) e T-M3C-PROV-01 (`docs/test-matrix.md`, sezione M3.c).
- **Bordi.** Nessuno: senza kernel non c'è bordo. Le righe e le colonne dell'overscan non entrano nell'immagine (ADR-08.b §2.3).

Testo emendato (C-01.b-bpm, §bpm.13 punto 2): «Maschere» comprende, con lo slot `bad_pixel_map` della ricetta `.b`, la marcatura di §bpm.7 (bit 3 `master_invalid`, ADR-03.b §b.19); «Bordi» resta valido.

## 8. Determinismo

Regola: come ADR-16.a §8, esteso a ogni catena di ADR-16.b §b.5. `N` si calcola su tutta l'immagine prima dei blocchi (testo emendato da L2 di M3.c, decisione del coordinatore dell'11 novembre 2026, `docs/decisions/M3c-lacune.md`: `N` si calcola sui pixel validi della regione dichiarata `normalization_region`, ADR-16.b §b.15, prima dei blocchi; `full` dà il testo precedente; la ricetta `.a` resta su tutta l'immagine, ADR-16.a §8). Uscita, varianza, maschera e report sono bit-identici con 1, 2 e 4 worker e con ogni `tile_rows`. Minimo e massimo del residuo non dipendono dall'ordine di visita. Ordine canonico degli ingressi del nodo (ADR-05). Nessun seed. SIMD entro le tolleranze di ADR-07.a. T-M3A-C01-11.

## 9. Fixture, metriche, soglia e gate

Fixture, scritte da chi non scrive l'operatore, con modello analitico e senza codice del prodotto (`docs/test-matrix.md`, regole):

- **`FIX-SYN-CAL-08`** (M3.c). Light, bias, dark (`D` e `D'`), dark-flat (`DF` e `DF'`) e flat generati da `B`, `d`, `q`, `S`, `K` noti.
  - `B` per canale CFA e con motivo spaziale; offset fisico `B = b + 7`, diverso dal nero dichiarato `b` degli stati del decoder.
  - `q` con vignettatura (minimo 0,6 al bordo) e una macchia di polvere a 0,3.

    Nota (emendamento di C0c di M3.c, decisione del coordinatore dell'11 novembre 2026, unità C2a; `docs/decisions/M3c-lacune.md`, «Decisioni dell'unità C2a», decisione 1): nella variante dyadic `q` minimo al bordo vale 1/2 e la polvere 1/4, non 0,6 e 0,3. La deviazione è forzata dai casi esatti di ADR-16.b §b.12, che vogliono `Q` potenza di due: nessuna potenza di due sta in [0,6, 1). I valori 0,6 e 0,3 valgono per la variante non dyadic. Nella variante dyadic il minimo di `q` fuori dal pixel morto (`q = 0`) è 1/4: una ricetta che dichiara `q_min` su questa variante lo sceglie sapendolo. Usano la variante dyadic T-M3A-C01-04, C01-05, C01-08, C01-10, T-M3C-VAR-01 e T-M3A-CAL-03 (casi esatti).
  - Una variante senza rumore e dyadic, con le condizioni dei casi esatti di ADR-16.b §b.12; una non dyadic. Per `flat.bias` le condizioni valgono sui soli pixel di `flat_bias_exact` (premessa sotto; emendamento di C0c di M3.c).
  - Stati del decoder costruiti in memoria con nero scalare, per colore e con motivo 2×3, per ingressi RAW.
- **DNG sintetici di T-M3A-RAW-02** (M3.a). Nero scalare e per canale 2×2, origine dell'area visibile pari e dispari, scritti con libtiff.

**`flat.bias` sulla variante dyadic: insieme esatto.** Premessa comune ai criteri di T-M3A-C01-04, C01-05, C01-08 (sotto), T-M3C-VAR-01 (ADR-17.b §b.12) e T-M3A-CAL-03 (ADR-16.b §b.13), e alle soglie sulla variante dyadic della tabella delle metriche qui sotto (Bias residuo, Doppio offset, Rumore, Residuo dichiarato): per `flat.bias` quelle soglie valgono sui soli pixel di `flat_bias_exact`, e sugli altri vale il criterio emendato del test. Per Doppio offset la premessa riguarda solo gli estremi «esatti (dyadic)»: la bit-identità di campioni, varianza e maschera al variare di `b` vale su ogni pixel (chiusura dei LOW del giro 2 di review di C0c). Emendamento di C0c di M3.c (decisione del coordinatore dell'11 novembre 2026, unità C2a; `docs/decisions/M3c-lacune.md`, «Decisioni dell'unità C2a», decisione 12): su `FIX-SYN-CAL-08` dyadic con la regione di normalizzazione standard (`N` = `K_c` per canale, 4096 globale), `flat.bias` è un caso esatto di ADR-16.b §b.12 solo sui pixel con `d = 0` e `q > 0`. La fixture li espone come `flat_bias_exact(scene)` (255 pixel su 384); con un'altra regione `N` può non essere potenza di due, e la funzione si rifiuta. Sui 128 pixel con `d > 0`, `Fc = F − B = t_F d + q K` e `Q` sono esatti in f64 ma non sono potenze di due: la condizione dei casi esatti di §b.12 non è soddisfatta, quindi con `flat.bias` `C` e la sua varianza non sono esatti, per ogni catena del light. Un `Fc` potenza di due con `0 < t_F d` e `β⁺ < 1` non esiste. Con la regione standard ogni altra catena del flat è esatta su ogni pixel con `q > 0`.

Metriche del §10.2 e §9.9 del piano, con soglia fissata qui:

| Metrica | Definizione | Soglia | Test |
|---|---|---|---|
| Bias residuo | Sensibilità all'offset fisico: `s = Q · (C(Δ) − C(0)) / Δ` (`Q = 1` senza divisione), con `Δ = 64` aggiunto ai frame che contengono l'offset: light, bias, `D`, `DF`, flat `raw`; non a `D'`, `DF'` e ai flat preparati | `s = 0` esatto per offset `removed`, `s = 1` esatto per `known_not_removed` e `unknown`, sulla variante dyadic | T-M3A-C01-04 |
| Doppio offset | Uscita al variare del nero dichiarato `b → b + 16` su tutti gli ingressi RAW, campioni invariati | Campioni, varianza e maschera bit-identici; estremi per canale del residuo dichiarato uguali a `min_i (b_i + 16)/Q_i` e `max_i (b_i + 16)/Q_i` dell'oracle, esatti (dyadic) | T-M3A-C01-04, 05 |
| Rumore | Piano di varianza per catena contro la formula di §6 in aritmetica razionale | 0 sulla variante dyadic; variante non dyadic: regola I (ADR-17.b §b.10) | T-M3A-C01-08; T-M3C-VAR-01 |
| Flat residuo | `m_i = Ĉ_i·K/(N(Fc)·S_i) − 1` sui pixel validi, con `Ĉ_i` il campione di uscita e `K`, `N(Fc)`, `S_i` esatti dell'oracle, calcolata dal test in aritmetica razionale (nessun arrotondamento nella metrica); la fixture ha `S ≥ 1` ovunque, quindi `S = 0` non compare. Ricette con offset e termico rimossi e flat applicato | `\|m_i\| ≤ B_C,i · K/(N(Fc)·S_i)` pixel per pixel, con `B_C,i` il bound assoluto di ADR-16.b §b.12 per `C` (uscita f32 compresa). Fatto: in aritmetica esatta queste ricette danno `C = S·N(Fc)/K`, quindi `m_i = (Ĉ_i − C_i)·K/(N(Fc)·S_i)`. Per le ricette con un'omissione dichiarata si riporta senza soglia: l'omissione è un esito dichiarato | T-M3A-C01-10 |
| Perdita di segnale | Insieme dei pixel invalidi dell'uscita e conteggi per bit | Insieme uguale a quello dell'oracle, esatto | T-M3A-C01-09 |
| Residuo dichiarato | Minimo e massimo per canale di `b_L/Q` | 0 sulla variante dyadic; altrimenti entro `max_i` del bound di §6 sui pixel del canale; canale senza pixel validi: valori assenti con `no_valid_pixels` | T-M3A-C01-05 |

Test pianificati. Oracle scritti a mano nel test, indipendenti dall'implementazione:

| ID | Slice | Verifica | Criterio |
|---|---|---|---|
| T-M3A-C01-01 | a | Stato dell'offset per ogni catena del light × light {RAW con `decoder_state`, FITS senza `OFFSET`, FITS con `OFFSET` da header, FITS con `offset_adu` dichiarato, FITS con `pedestal_adu ≠ 0`} | Stati della tabella di ADR-16.b §b.5 con la definizione di §1, esatti: `removed` dopo `light.bias`, `light.dark`, `light.bias_dark_sub` per ogni light; dopo `light.none` e `light.dark_sub_partial` `known_not_removed` per il RAW e `unknown` per i FITS, con o senza `OFFSET`; piedistallo: `calib.pedestal` |
| T-M3A-C01-02 | a | P-OFFSET: ogni catena del flat × stato dell'offset × `flat_division_offset` presente o assente; default di ogni configurazione | `flat.none`: ammissibile con ogni stato dell'offset e dichiarazione assente; con la dichiarazione, `calib.param_not_applicable.flat_division_offset`. Catene che dividono: ammissibili solo con offset `removed` e dichiarazione assente, o `known_not_removed` con dichiarazione; altrimenti `calib.recipe_not_admissible` (offset `unknown`, o `known_not_removed` senza dichiarazione) o `calib.param_not_applicable.flat_division_offset` (dichiarazione con offset `removed`). Nessun default con divisione su offset non `removed` |
| T-M3A-C01-03 | a | Voce `light_offset` dai DNG di T-M3A-RAW-02 decodificati e da stati in memoria con motivo 2×3, 1×4 e 0×0: nero per posizione del periodo, periodo `lcm(2, rows) × lcm(2, cols)` (dimensione nulla del motivo = 1), `black_applied_by_decoder = none`, identità del decoder | Esatta contro la tabella scritta a mano; dai DNG il nero è uguale al valore scritto nel file |
| T-M3A-C01-04 | c | Su `FIX-SYN-CAL-08` dyadic, per ogni catena di ADR-16.b §b.5: sensibilità all'offset `s` con `Δ = 64`; nero dichiarato `b → b + 16` su tutti gli ingressi RAW. Testo emendato (L14 di M3.c, 11 novembre 2026, opzione A punto c): ogni catena con light FITS; con light RAW le sole catene che un light RAW raggiunge (`light.dark`, `light.bias`, `light.none` × `flat.dark_flat`, `flat.bias`, `flat.none`; ADR-16.b §b.6, emendamento L14) | `s` esatto come in tabella; campioni, varianza e maschera bit-identici al variare di `b`. Discrimina la sottrazione di `b_L` in aggiunta al master (campioni che cambiano con `b`), al posto del master (`s = 1` invece di 0) e una doppia sottrazione fra master (`s = −1`). Testo emendato (C0c di M3.c, premessa «`flat.bias` sulla variante dyadic: insieme esatto», sopra): «`s` esatto come in tabella» diventa «`s` esatto come in tabella; per le combinazioni con `flat.bias`, esatto sui pixel di `flat_bias_exact` ed entro il bound di ADR-16.b §b.12 sugli altri». Tolleranza di `s` sugli altri pixel validi, derivata (giro 1 di review di C0c): il test calcola `s` in aritmetica razionale dai campioni di uscita, con `Q` e `Δ` esatti dell'oracle, quindi `\|ŝ − s\| ≤ (Q/Δ)·(B_C(Δ) + B_C(0))`, con `B_C(Δ)` e `B_C(0)` il bound assoluto di ADR-16.b §b.12 per `C` (uscita f32 compresa) nelle due esecuzioni |
| T-M3A-C01-05 | c | Percorso parziale (`light.none` e `light.dark_sub_partial` × ogni catena del flat con `flat_division_offset`): minimo e massimo di `b_L/Q` per canale; `light.none` + `flat.none`: residuo `b_L`. Codici `calib.offset.known_not_removed` e `calib.assumption.decoder_black` nell'uscita. Un canale con tutti i light saturi e flat valido. Testo emendato (L14 di M3.c, 11 novembre 2026): su light RAW, `light.none` × {`flat.dark_flat`, `flat.bias`} con `flat_division_offset`, più `light.none` + `flat.none` (residuo `b_L`); nessun `light.dark_sub_partial`, che non ha percorso parziale (§1) | Dyadic: 0; non dyadic: entro il bound di §6; `b → b + 16`: estremi uguali a `min_i (b_i + 16)/Q_i` e `max_i (b_i + 16)/Q_i` dell'oracle, esatti (dyadic), anche con `b` e `Q` diversi fra pixel dello stesso canale; codici presenti; canale saturo: estremi assenti con `no_valid_pixels` e conteggio 0, gli altri canali riportati. Testo emendato (C0c di M3.c, premessa «`flat.bias` sulla variante dyadic: insieme esatto», sopra): «Dyadic: 0» diventa «Dyadic: 0; per le celle con `flat.bias`, il test maschera i pixel fuori da `flat_bias_exact` prima di confrontare gli estremi (li rende invalidi d'ingresso nel light, come in T-M3A-C01-09). Così gli estremi per canale riportati dal prodotto, che si calcolano sui pixel validi dell'uscita (§6), sono presi sul solo insieme esatto: 0, ed estremi `min_i (b_i + 16)/Q_i` e `max_i (b_i + 16)/Q_i` esatti. Senza maschera, gli estremi su tutti i pixel del canale stanno entro il bound di §6». Realizzabile: i pixel invalidi da ingresso in posizioni note esistono già (T-M3A-C01-09), e ogni canale conserva pixel dell'insieme (255 su 384). Mezzo (giro 1 di review di C0c): la maschera vale nella parte su light RAW decodificato in memoria (C6), dove il test accende i bit d'ingresso nella maschera del light; nella parte attraverso il job (C8, light letto da DNG) il test non maschera e vale il bound di §6 su tutti i pixel del canale |
| T-M3A-C01-06 | a | Light fuori dominio, uno alla volta: fase `calibrated` e `prestacked`; linearità `nonlinear` e assente; unità `electron` e `dimensionless`; layout `rgb` e `multi_plane`; fase e linearità entrambe fuori. Master fuori dominio: bias e `D` con fase `calibrated`; `D'` e flat `calibrated` con fase `prestacked`; `D` con linearità `nonlinear`; `D` con unità `dimensionless`, flat `raw` con unità `electron`, flat `calibrated` con unità `adu`; `D` con layout `rgb`. Controlli positivi: `D'` con fase `calibrated`, flat `calibrated` con unità `dimensionless` | Light: stop dell'analisi con `op.phase_blocked` (anche con entrambe fuori), `op.linearity_blocked`, `calib.unit`, `calib.plane_layout`, nessun esito dell'analisi. Master: `excluded` con `phase`, `linearity`, `unit`, `layout`, analisi completata. Controlli positivi: `usable` |
| T-M3A-C01-07 | a, c | Coverage presente sul light, su un master per ruolo, su un ingresso della ricetta `.a`; coverage tutta a 1; nessun ingresso con coverage | Light: `calib.coverage_input` nell'analisi; master: `excluded` (`coverage`), e nel preflight `calib.coverage_input`; `.a`: `calib.coverage_input`. Zero calcoli negli stop (contatore del `fault_injector`). Senza coverage: uscita senza coverage; il bit `support_incomplete` dell'uscita è uguale all'unione di quello degli ingressi (la calibrazione non lo genera), verificato con un ingresso che lo porta e uno che non lo porta |
| T-M3A-C01-08 | c | Piano di varianza di ogni catena con master usati una volta, variante dyadic con varianze dyadic distinte e non nulle per ogni ingresso | 0 contro la formula di §6 in aritmetica razionale. Un termine omesso cambia il valore, quindi il test lo rileva. Testo emendato (C0c di M3.c, premessa «`flat.bias` sulla variante dyadic: insieme esatto», sopra): «0 contro la formula di §6 in aritmetica razionale» diventa «0 contro la formula di §6 in aritmetica razionale; per le catene con `flat.bias`, 0 sui pixel di `flat_bias_exact` e regola I (ADR-17.b §b.10) sugli altri» |
| T-M3A-C01-09 | c | Per ogni catena: pixel invalidi da ingresso, saturazione e risultato non finito, in posizioni note; per le catene che dividono, anche i quattro bit di `Q`; `lin`, `phase`, unità, `variance_scope` dell'uscita | Insieme dei pixel invalidi e bit uguali all'oracle; conteggi per bit nel report uguali; metadati come in §7. Testo emendato (C0c di M3.c, decisione 30 del coordinatore sulle interfacce): i metadati verificati comprendono `row_order`, uguale a quello del light, con un light che lo porta e uno che non lo porta |
| T-M3A-C01-10 | c | Otto combinazioni dall'analisi all'esecuzione: per ogni riga di ADR-16.b §b.6 (con `D` e con `D'`, flat `raw`, `corrected_unnormalized`, `calibrated`) la ricetta di default su `FIX-SYN-CAL-08` dyadic e non dyadic. Testo emendato (L14 di M3.c, 11 novembre 2026): ogni riga e ogni variante con light FITS; con light RAW le sole celle che raggiunge (ADR-16.b §b.6, emendamento L14: dark `D`, flat `raw`, dark-flat INC) | Uscita entro il bound di ADR-16.b §b.12 dall'oracle razionale della ricetta; flat residuo come in tabella delle metriche; metriche nel record |
| T-M3A-C01-11 | c | Ogni catena con 1, 2 e 4 worker e `tile_rows` ∈ {1, 7, altezza} | Uscita, varianza, maschera e report bit-identici |

Gate: G-OFFSET in M3.a con T-M3A-C01-01, 02, 03, 06 e la parte di analisi di 07, insieme a T-M3A-CAL-08 e T-M3A-RAW-02 (nero non sottratto dal decoder). T-CAL-08 al gate M3 con T-M3A-C01-04, 05, la parte di esecuzione di 07, e 08…11. Dato reale: PUB-LFC-01 per le combinazioni ottenibili per omissione dichiarata (`plans/M3.md`, slice c). Senza verità indipendente vale solo per coerenza e report.

Classi delle soglie ([ADR-09.b](ADR-09-algoritmi.md#estensione-adr-09b-algoritmi-p0-di-m3) §b.3): B per T-M3A-C01-01, 02, 03, 06, 07, 09, 11; E per 04, 05, 08, 10; C per il flat residuo delle ricette con un'omissione dichiarata. PUB-LFC-01 è di classe R senza verità: sono criteri di gate solo quelli di classe B o E che non richiedono verità, e le metriche di accuratezza sono di classe C.

## 10. Failure mode, warning e provenance

- Stop, nessun ripiego (NC-21):
  - analisi: §2 e §7;
  - selezione: ADR-16.b §b.9;
  - esecuzione: P-LOST di ADR-16.b §b.8.

  Un light fuori dominio ferma l'analisi; un master fuori dominio è escluso. Nessuno dei due attiva una ricetta diversa.
- **Voce `light_offset`.** Contenuto (ADR-16.b §b.10, completato qui):
  - stato;
  - master che rimuove l'offset (ruolo e digest), assente se nessuno;
  - per un light RAW: nero per posizione del periodo, `black_applied_by_decoder`, identità del decoder (ADR-16.b §b.7);
  - per il percorso parziale: minimo e massimo per canale del residuo dichiarato (§6), assenti con `no_valid_pixels` per un canale senza pixel validi, con l'ipotesi H-BLK.
- **Report.** Riporta le ipotesi H-BLK e «nero come sentinella» per ogni ricetta con ingressi RAW. Livelli di D-16: `warning` per il percorso parziale.
- **Provenance.** Lo stato del decoder consumato e il nero effettivo del light (ADR-03.b §b.2). F-IO-04: l'export della provenance porta l'hash dell'originale e l'offset applicato dal decoder (`none`).

Testo emendato (C-01.b-bpm, §bpm.13 punto 3): con lo slot `bad_pixel_map` il report ha anche la voce `bad_pixel_map` di §bpm.10.

## 11. Ottimizzazione

Ammesse senza cambiare il contratto: blocchi di righe e streaming (ADR-06), percorso SIMD entro ADR-07.a, master in cache per digest, tabella di `b_L` sul periodo calcolata una volta per light. Nessuna ottimizzazione cambia ordine delle operazioni in f64, arrotondamento finale o insieme dei pixel validi. GPU fuori da P0 (ADR-07).

## Limiti dichiarati

- Il prodotto non sottrae il nero del decoder. Un light RAW senza master dell'offset si divide per `Q` solo nel percorso parziale, con residuo dichiarato e non misurato (H-BLK).
- Il residuo dichiarato non comprende la componente termica.
- Unità `electron` e light RGB fuori dal dominio.
- Un ingresso con coverage, anche tutta a 1, è fuori dominio.
- La tabella della varianza di §6 vale con i master usati una volta; le ricette con `B` in due catene hanno il modello di ADR-17.b §b.2.
- L'offset del modello di rumore (`noise_model.offset_adu`, ADR-17.a) resta una dichiarazione della ricetta. Il prodotto non lo ricava da `b_L`.
- I riferimenti di §5 non sono riletti in questa unità.
- C-14 e C-16 devono dichiarare l'accettazione di `calib.offset.known_not_removed`.

## Estensione C-01.b-bpm: bad pixel map (F-CAL-04, M3.c)

Stadio: C-01.b (registro riga 3428), estensione assegnata dal piano della slice (`plans/M3c.md`, unità C0b). Requisito: F-CAL-04, P0, stadio M3.c (riga 1843, voce D.4 riga 3187): «Rileva hot pixel, dead pixel e pixel anomali; usa bad-pixel map; il comportamento ai bordi è definito; la maschera si propaga a stacking e post-processing». Archi: F-CAL-04 `requires_all` F-CAL-02.b (riga 3731); F-CAL-06.b `requires_all` F-CAL-04 (riga 3733). Piano: §9.7 (righe 1288-1300, correzione cosmetica), §9.8 (1302-1312, maschere di bad pixel propagate), §10.1 (1335-1351, template), §10.2 campo 7 (riga 1365), §13.6 (riga 2115, hot pixel contro cosmico), NFR-TEST-02 (riga 2020, fixture con hot pixel). Decisione: `docs/decisions/M3c-lacune.md`, L3 (1C, 2A, 3B) e L11. Dipendenze: [ADR-03.b](ADR-03-pixel-maschere.md) §b.19 (marcatura), [ADR-06](ADR-06-budget-scheduler.md), «Estensione C-01.b-bpm» (memoria), [ADR-09.b](ADR-09-algoritmi.md#estensione-adr-09b-algoritmi-p0-di-m3) §b.2 e §b.4 (formulazione e classi), [ADR-16.b](ADR-16-stati-master.md#estensione-adr-16b-matrice-completa-della-calibrazione-m3) §b.1, §b.2, §b.7, §b.8 (ricetta, stati, decoder, P-LOST), [D-09.b](../decisions/D-09-soglie.md). Unità che la implementano: C11a (rilevazione, job della mappa, validazione della mappa esterna), C11b (slot nella ricetta `.b`, marcatura, P-LOST).

Ogni clausola è una **regola** (vincolo del prodotto, verificato dal test indicato), un **fatto** (con derivazione o fonte) o un'**ipotesi** (dichiarata, con il limite che la riguarda). Le parti di C-01.b sopra restano valide salvo i punti di §bpm.13. Notazione: `x_i` campione del pixel `i` della sorgente, `c(i)` il suo canale, `fl` l'arrotondamento al più vicino pari in f64, `u = 2^-53`.

Fuori da C-01.b-bpm, ognuno con il suo rinvio:

- **Correzione cosmetica e interpolazione** dei pixel marcati (§9.7, riga 1298: «Una tecnica cosmetica non ricostruisce con certezza il dark o il bias non acquisito»): F-CAL-07, P1, M6.f (riga 1846). Questo contratto non la consente: un pixel marcato resta invalido (ADR-03, «Un pixel invalido non riceve mai epsilon, zero o interpolazione»).
- **Rilevazione locale** (scarto da una statistica nell'intorno, opzione 2B di L3) e modelli del gradiente del dark (amp glow): F-CAL-07, P1, M6.f. Il limite che ne segue è in §bpm.3.
- **Soglie assolute** in ADU o in frazione di `Q` (opzione 2C di L3): non P0 (ADR-09.b §b.1, una sola formulazione).
- **Uso della maschera nello stack**: F-STK-02 (riga 1867) e C-07, M3.h, con un test il cui ID è da assegnare in C-07 (un pixel con `β = 1` non entra nello stack); qui si prova solo che il pixel marcato appartiene all'insieme degli invalidi (§bpm.7). **Post-processing**: ogni operatore propaga i bit per l'invariante di unione di ADR-03 (T-M2E-14), verificato nel contratto di ciascun operatore.
- **Mappa nella ricetta `.a`** (ADR-16.a): nessuno slot.
- **Advisor** (righe 2048, 2075: conteggio dei pixel anomali come metrica): C-17, C-19, M3.r. Il report di §bpm.10 ne è un ingresso.

Tracciabilità del testo del piano:

| Frase | Dove | Test |
|---|---|---|
| «Rileva hot pixel» | §bpm.1, categoria `dark_high` | T-M3C-BPM-01, 02, 04 |
| «dead pixel» | §bpm.1, categoria `flat_low` | T-M3C-BPM-01, 02, 04 |
| «e pixel anomali» | §bpm.1, categorie `dark_low`, `flat_high`, `source_invalid` | T-M3C-BPM-01 |
| «usa bad-pixel map» | §bpm.7, slot `bad_pixel_map` (mappa del prodotto o esterna), marcatura | T-M3C-BPM-05, 06, T-M3C-MEM-01 |
| «il comportamento ai bordi è definito» | §bpm.7, «Bordi» | T-M3C-BPM-03 |
| «la maschera si propaga a stacking e post-processing» | §bpm.7, «Propagazione»; rinvio a M3.h (F-STK-02, C-07) e ai contratti degli operatori di post-processing | T-M3C-BPM-05 (appartenenza agli invalidi); nello stack, ID da assegnare in C-07 (M3.h) |
| §9.7, correzione cosmetica «se il contratto lo consente» | non consentita; rinvio a F-CAL-07 | — |
| §9.8 e §10.2 campo 7, maschere di bad pixel propagate | §bpm.7 | T-M3C-BPM-05, T-M3A-C01-09 esteso |
| §13.6, hot pixel contro cosmico | §bpm.3, H-PERS e avvisi | T-M3C-BPM-04 (a) |
| NFR-TEST-02, fixture con hot pixel | §bpm.9 | T-M3C-BPM-01, 04 |

T-CAL-08 (`docs/test-matrix.md`, riga 19) cita F-CAL-04 perché `FIX-SYN-CAL-08`, di cui la fixture di §bpm.9 è un'estensione, porta difetti in posizioni note. I criteri di F-CAL-04 sono quelli di T-M3C-BPM-01…06 e T-M3C-MEM-02: T-CAL-08 non ne aggiunge e non li sostituisce.

### bpm.1 Problema matematico

**Mappa.** Una bad pixel map è un'immagine `β(x, y) ∈ {0, 1}` sulla griglia del sensore del light: `β = 1` dichiara il pixel inutilizzabile. Due sorgenti, scelte nella ricetta della calibrazione `.b` prima dell'esecuzione (L3, 1C): la mappa prodotta da un nodo di rilevazione (sotto) oppure una mappa esterna dichiarata (§bpm.2).

**Rilevazione** (regola; formulazione P0 di ADR-09.b §b.2). Ingressi: uno o due master sorgente, `dark` (per i pixel caldi) e `flat` (per i pixel morti). Per ogni sorgente `s` e ogni canale `c` (i quattro canali CFA, con G1 e G2 distinti secondo `cfa_layout` di ADR-03; un solo canale per un'immagine mono), sull'insieme `V_(s,c)` dei pixel validi del canale (nessun bit di invalidità nella sorgente), di numero `n_(s,c)`:

```
m̂_(s,c)  = med { x_i : i ∈ V_(s,c) }                        posizione
d_i      = fl(x_i − m̂_(s,c(i)))                              scarto con segno, i ∈ V_(s,c)
a_i      = |d_i|                                             scarto assoluto (|fl(y)| = fl(|y|): esatto)
M̂_(s,c)  = med { a_i : i ∈ V_(s,c) }                        scala (MAD non scalata)
alto(i)  ⇔  d_i > h_s · M̂_(s,c(i))                         confronto esatto fra reali
basso(i) ⇔  −d_i > l_s · M̂_(s,c(i))                        confronto esatto fra reali
```

`med` di un insieme ordinato `z_(1) ≤ … ≤ z_(n)` vale `z_((n+1)/2)` con `n` dispari e `fl(fl(z_(n/2) + z_(n/2+1)) / 2)` con `n` pari, come la mediana di ADR-16.a §6. I campioni f32 si convertono in f64 senza errore. I prodotti `h_s · M̂` e `l_s · M̂` non si arrotondano: il confronto è quello fra i reali, come il controllo termico di ADR-16.b §b.5 (per esempio con una trasformazione esente da errore o in aritmetica razionale; la tecnica è dell'implementazione, l'esito no).

Categorie, che rendono le tre parole del registro senza ambiguità:

| Sorgente | Coda | Categoria del report | Registro |
|---|---|---|---|
| `dark` | alta | `dark_high` | hot pixel |
| `flat` | bassa | `flat_low` | dead pixel |
| `dark` | bassa | `dark_low` | pixel anomalo |
| `flat` | alta | `flat_high` | pixel anomalo |
| ogni sorgente | — | `source_invalid`: pixel con un bit di invalidità nella sorgente | pixel anomalo |

`β(i) = 1` se e solo se per almeno una sorgente il pixel è in una delle cinque categorie. Una coda con soglia `disabled` (§bpm.2) non marca nessun pixel.

**Fatto 1 (equivarianza).** In aritmetica reale `m̂(a x + b) = a m̂(x) + b` e `M̂(a x + b) = |a| M̂(x)`, quindi per `a > 0` la classificazione non cambia sotto `x ↦ a x + b`: non dipende dall'offset del master né dalla sua scala, quindi né dal livello del bias né dal livello del flat. In f64 vale esattamente dove le operazioni sono esatte (fixture di T-M3C-BPM-02).

**Fatto 2 (punto di rottura).** Con `h_s, l_s ≥ 1` una sorgente marca come `alto` o `basso`, le due code insieme, al più `⌊n_(s,c)/2⌋` pixel validi del canale. Derivazione: `M̂` è la mediana degli `a_i`, quindi almeno `⌈n/2⌉` valori hanno `a_i ≤ M̂` (con `n` pari il valore `fl(fl(a + b)/2)` sta fra i due centrali, perché `fl` è monotona e i due centrali sono rappresentabili); un pixel marcato ha `a_i > h M̂ ≥ M̂` con `M̂ > 0` (§bpm.10 ferma `M̂ = 0`). Quindi almeno `⌈n_(s,c)/2⌉` pixel validi del canale restano non marcati come `alto` o `basso` da ogni sorgente. Con `n` pari il limite si raggiunge: campioni `{−2, 0, 0, 2}` danno `m̂ = 0`, `M̂ = 1`, e con `h = l = 1` è marcata metà del canale.

**Fatto 3 (lettura gaussiana della soglia).** Se i pixel non difettosi di un canale sono indipendenti `N(μ, σ²)`, per `n → ∞` si ha `m̂ → μ` e `M̂ → q σ` con `q = Φ⁻¹(3/4) ≈ 0.6745`, perché `P(|Z| ≤ q) = 1/2 ⇔ 2Φ(q) − 1 = 1/2` (Hampel 1974, §bpm.5). Una soglia di `k σ` corrisponde quindi a `h = k / q ≈ 1.4826 k`. Il prodotto non usa `q`: il fattore che rende la MAD «scalata» (L3) sta nella soglia dichiarata. Motivo: `q` è irrazionale, non ha un valore f64 esatto, e il confronto esatto di sopra diventerebbe un prodotto di tre fattori con una costante arrotondata scelta dall'implementazione.

### bpm.2 Dominio, unità e prerequisiti

**Nodo di rilevazione** (operatore nuovo, nome indicativo `calib.bad_pixel_map`). Regole; ogni stop è prima del nodo, salvo quelli marcati «job»:

- Sorgenti: almeno una, al più una per ruolo, ruolo `dark` o `flat`. Nessuna sorgente: `invalid_input`, `bpm.no_source`. Un altro ruolo (`bias`, `dark_flat`) o due sorgenti dello stesso ruolo: `invalid_input`, `bpm.source_role`. Motivo dell'esclusione del bias: i pixel caldi sono un difetto della corrente di buio, che il bias non contiene.
- Ogni sorgente è un master del prodotto (ingresso `from_node`, con le regole e i codici di ADR-16.a, «Aggiunte di R2»: slot `current`, descrittore derivato, artefatto `primary`) o un master esterno con descrittore dichiarato, letto in FITS. Stati ammessi: quelli `usable` del ruolo in ADR-16.b §b.2 (`dark`: `D` o `D'`; `flat`: `raw`, `corrected_unnormalized`, `calibrated` con normalizzazione dichiarata); altro stato: `metadata_missing`, `bpm.master_state_unknown` per `unknown`, `unsupported`, `bpm.source_state` per gli altri, con lo stato nel contesto. Fase, linearità e unità come ADR-16.b §b.2 per il ruolo (codici `op.phase_blocked`, `op.linearity_blocked`, `bpm.unit`); layout `mono` o `cfa`, altrimenti `unsupported`, `bpm.plane_layout`; coverage presente: `unsupported`, `bpm.coverage_input` (stesso fatto di C-01.b C7.3).
- Due sorgenti: uguaglianza esatta di larghezza, altezza, binning, CFA (pattern e offset), `camera`; `roi_x`, `roi_y`, `readout_mode`, `row_order` se presenti in entrambe (le regole L–F di ADR-16.a §2, senza `filter`, che il dark non ha). Campo richiesto assente: `metadata_missing`, `bpm.metadata.<campo>`; differenza: `incompatible`, `bpm.mismatch.<campo>`. Stato del decoder: sorgenti tutte con `frame_decoder_states` o tutte senza, altrimenti `incompatible`, `bpm.decoder_state_mixed`; campi strutturali di ADR-16.b §b.7 uguali, altrimenti `incompatible`, `bpm.decoder_state_mismatch.<campo>`. Il nero non si confronta: la classificazione è invariante per traslazione (fatto 1).
- **Parametri obbligatori, senza default** (assente, non finito o fuori dominio: `invalid_input`, `bpm.param.<nome>`): per ogni sorgente dichiarata, le due soglie della tabella di §bpm.1, `bpm_dark_high_k`, `bpm_dark_low_k`, `bpm_flat_low_k`, `bpm_flat_high_k`, ciascuna un f64 finito `≥ 1` oppure il valore esplicito `disabled`. Le due soglie di una sorgente entrambe `disabled`: `invalid_input`, `bpm.param.<ruolo>_all_disabled`. Soglie di una sorgente non dichiarata: `invalid_input`, `bpm.param_not_applicable.<nome>`. Il dominio `≥ 1` è la condizione del fatto 2.
- Chiave del nodo: sorgenti (chiave del nodo o digest, con descrittore), soglie, `bpm_algorithm_version = 1`. Stessi ingressi e soglie danno la stessa chiave; ogni soglia, sorgente o versione diversa la cambia (T-M3C-BPM-01).

**Mappa esterna** (slot della ricetta, §bpm.7). File FITS letto col confine degli ingressi (BASE §2.5), un piano, layout `mono` o `cfa`. Controlli dall'header, alla creazione del nodo di calibrazione e nel preflight: unità `dimensionless` (da `BUNIT` o dichiarata, ADR-03 `metadata_source = declared`), assente `metadata_missing`, `bpm.metadata.unit`, diversa `unsupported`, `bpm.unit`; HDU `VARIANCE`: `invalid_input`, `bpm.map_variance`; HDU `COVERAGE`: `invalid_input`, `bpm.map_coverage`; più di un piano o layout `rgb`/`multi_plane`: `unsupported`, `bpm.plane_layout`. Controlli sui campioni, nel `prepare` del job di calibrazione, prima di calcolare un pixel di uscita: ogni campione vale esattamente 0 o 1, altrimenti `invalid_input`, `bpm.value` (posizione e valore nel contesto); nessun bit di invalidità (compreso il NaN, che il lettore marca `source_nonfinite`), altrimenti `invalid_input`, `bpm.map_invalid_pixel`. Lo stesso controllo vale per l'artefatto della mappa del prodotto: per costruzione lo supera (§bpm.7), e un artefatto cambiato lo ferma prima il digest (§bpm.10).

### bpm.3 Ipotesi e limiti

- **H-PERS** (ipotesi). Un pixel anomalo nella sorgente è un difetto stabile del sensore, presente anche nel light. Un evento transitorio nei frame della sorgente (raggio cosmico) può essere marcato: «Su un singolo frame l'ambiguità resta» (§13.6, riga 2115); con più frame e un metodo con rejection la persistenza riduce l'ambiguità senza eliminarla. Il report la dichiara sempre; con `combine_count = 1` aggiunge l'avviso `bpm_single_frame`, con `combine_count` assente (master esterno) l'avviso `bpm_frame_count_unknown`.
- **H-GLOB** (ipotesi). Fuori dai difetti la distribuzione di un canale ha una sola posizione e una sola scala. **Limite**: un gradiente (amp glow nel dark, vignettatura e polvere nel flat) entra nella MAD e, se lo scarto della struttura supera la soglia, la struttura è marcata come anomala (agli angoli col glow, nelle macchie di polvere del flat). Il prodotto non separa struttura e difetto: richiede la rilevazione locale (2B), fuori (F-CAL-07). Il report dà per canale `m̂`, `M̂` e i conteggi, da cui l'utente legge l'effetto.
- **H-STAB** (ipotesi). I difetti non cambiano fra l'acquisizione delle sorgenti (o della mappa esterna) e il light. Il prodotto confronta solo la geometria (§bpm.7), non temperatura, esposizione o data.
- **Limite H-SEL.** Con una mappa rilevata dallo stesso master usato nella catena, i pixel tenuti sono quelli con `|d_i|` entro la soglia: la mappa dipende dal rumore di quel master. Il valore di ogni pixel tenuto non cambia, ma la popolazione dei pixel tenuti è condizionata alla selezione. L'effetto su statistiche di popolazione a valle non è derivato.
- **Limite «canale tutto anomalo».** La statistica è per canale: un canale uniformemente anomalo (piano di colore morto, canale con offset diverso) non si rileva, e per il fatto 2 una sorgente non marca mai come `alto` o `basso` più della metà dei pixel validi di un canale (i pixel `source_invalid` non hanno questo limite).

### bpm.4 Alternative e scelta

| Alternativa | Esito | Motivo |
|---|---|---|
| A. Mediana e MAD per canale su tutta l'immagine, soglie dichiarate (2A) | **Scelta** (L3) | Punto di rottura 50% di mediana e MAD (Hampel 1974; Rousseeuw e Croux 1993): i difetti, anche numerosi, non spostano la soglia. Nessun intorno, quindi nessun bordo proprio. Classificazione deterministica e verificabile in modo esatto (§bpm.9) |
| B. Statistica locale nell'intorno dello stesso colore, raggio dichiarato (2B) | Fuori, F-CAL-07 | Separa struttura e difetto, ma richiede una regola di bordo e un raggio; non decisa per P0 (L3) |
| C. Soglie assolute in ADU (dark) e in frazione di `Q` (flat) (2C) | Scartata | Dipende dall'offset e dal livello: viola il fatto 1 e non si trasferisce fra camere e sessioni |
| D. Media e deviazione standard con sigma clipping iterativo | Scartata | Punto di rottura nullo al primo passo e numero di iterazioni da fissare; la mediana dà la stessa posizione senza iterazioni |
| E. Scarto per pixel normalizzato col piano `VARIANCE` del master | Scartata | Il piano misura il rumore temporale della stima del master, non la dispersione spaziale fra pixel che definisce un pixel anomalo; un pixel caldo stabile ha varianza piccola e scarto spaziale grande |
| F. Mappa solo esterna (1B) o solo rilevata (1A) | Scartate (L3, 1C) | Un solo slot copre «Rileva» e «usa bad-pixel map» del registro |

### bpm.5 Riferimenti indipendenti e stato

Nessuno dei testi è stato riletto in questa unità; il contratto non usa loro valori numerici. Il fatto 3 è derivato in §bpm.1.

- MAD, funzione d'influenza e punto di rottura: F. R. Hampel, «The influence curve and its role in robust estimation», *Journal of the American Statistical Association* 69(346), 1974.
- Stimatori robusti di scala: P. J. Rousseeuw, C. Croux, «Alternatives to the median absolute deviation», *Journal of the American Statistical Association* 88(424), 1993; P. J. Huber, E. M. Ronchetti, *Robust Statistics*, 2ª ed., Wiley 2009.
- Pixel difettosi, dark e flat nella caratterizzazione del sensore: EMVA Standard 1288, release 4.0, 2021 (pixel difettosi da immagini al buio e illuminate); S. B. Howell, *Handbook of CCD Astronomy*, 2ª ed., Cambridge University Press 2006, cap. 4.
- Aritmetica in virgola mobile: come §5 (Higham; IEEE 754-2019).
- Intervallo binomiale esatto: come ADR-09.b §b.8 (Clopper e Pearson 1934).

Nessuna derivazione da software esistente (DEC-02, NC-15).

### bpm.6 Numerica, stabilità e varianza

- **Ordine delle operazioni** (regola): per sorgente e canale, nel `prepare` e sull'intera immagine prima dei task, `m̂` poi `M̂` con le definizioni di §bpm.1; nei task, per pixel, `d_i` e i due confronti esatti. Ogni passo è un'operazione IEEE in f64 con arrotondamento corretto al più vicino pari (`−`, `+`, `/2`), nell'ambiente FP di ADR-07, o un confronto esatto: dati i campioni, `m̂`, `M̂` e la mappa sono funzione dei soli ingressi.
- **Non finiti** (regola): `fl(z_(n/2) + z_(n/2+1))` o un `d_i` non finito (possibile solo con master f64 di modulo vicino a `DBL_MAX`): `numeric`, `bpm.statistic_nonfinite`, job, prima dei task, con sorgente e canale.
- **Rapporto con l'aritmetica reale.** La formulazione è quella in f64 di §bpm.1. Una definizione in aritmetica reale darebbe un esito diverso solo per pixel il cui scarto dista dalla soglia meno degli arrotondamenti di `m̂` (con `n` pari), di `d_i` e di `M̂`, ciascuno al più `u` relativo al proprio risultato (fatto: arrotondamento corretto IEEE 754; le statistiche d'ordine sono 1-lipschitziane in norma infinito). Prodotto e oracle usano la definizione in f64, quindi nessun bound su questa differenza entra in un criterio.
- **Varianza.** La mappa non ha varianza (`variance` assente). Nella calibrazione un pixel marcato ha varianza NaN (§bpm.7); la varianza dei pixel non marcati non cambia.

### bpm.7 Maschere, metadati e bordi

**Artefatto della mappa** (regola). Il nodo di rilevazione pubblica:

- `primary`: FITS con primario `BITPIX = 8`, `BZERO = 0`, `BSCALE = 1`, valori 0 e 1, letto come f32 esatto (ADR-03, tabella dei BITPIX); geometria, binning, `roi_x`, `roi_y`, `camera`, `readout_mode`, `row_order` e CFA (`BAYERPAT`, `XBAYROFF`, `YBAYROFF`) uguali a quelli delle sorgenti; `BUNIT = 'dimensionless'`; nessun HDU `INVALID`, `VARIANCE`, `COVERAGE`. In memoria è un'immagine `image` con `unit = dimensionless`, `phase` e `linearity` assenti, `variance`, `coverage` e `decoder_state` assenti, `measure` presente e vuota (i codici derivati `linearity.unknown` e `variance.absent` seguono da ADR-03.b §b.13), maschera tutta a 0;
- `report`: JSON canonico di §bpm.10;
- `provenance`: come ogni nodo (ADR-05).

Il nodo porta nei parametri i `frame_decoder_states` delle sorgenti (ADR-16.b §b.7), uguali per i campi strutturali per la regola di §bpm.2.

**Pixel già invalidi nella sorgente** (regola). Non entrano in `V_(s,c)` né nelle statistiche; nella mappa valgono 1, categoria `source_invalid`. Motivo: un pixel saturo o non finito in un master è inutilizzabile anche quando la mappa si applica con un altro master; con lo stesso master il pixel sarebbe comunque `master_invalid` (ADR-16.a §7), quindi l'uscita non cambia.

**Bordi** (regola). Nessun intorno: ogni pixel, compresi prima e ultima riga e colonna e i quattro angoli, si classifica con la stessa regola dei pixel interni, con il canale dato da `cfa_layout`; nessun bit `support_incomplete` e nessun pixel escluso per posizione. Con larghezza o altezza dispari i canali hanno numerosità diverse, e ognuno usa i propri pixel. La mappa ha la geometria delle sorgenti: nessun ritaglio, traslazione o ricampionamento, né nella rilevazione né nell'uso; l'overscan non entra nell'immagine (ADR-08.b §2.3). Nella calibrazione resta C-01.b §7: senza kernel non c'è bordo.

**Slot nella ricetta `.b`** (regola; C11b). Slot opzionale `bad_pixel_map`: assente, mappa del prodotto (ingresso `from_node` sul nodo di rilevazione, artefatto `primary`) o mappa esterna dichiarata (percorso e digest). Scelto prima dell'esecuzione come gli altri slot; uno slot assente non è un ingresso del nodo e non entra nella chiave, quindi i nodi `.b` senza mappa non cambiano chiave. Fonte: ADR-16.b §b.1 punto 2 (entrano nella chiave ingressi e parametri della ricetta) e §b.11 (gli slot non usati restano vuoti); il test è T-M3C-NODE-01 («slot non usati assenti», `plans/M3c.md` §7, unità C3), che non sta ancora in un contratto. La mappa non è un candidato dell'analisi G-CAL e non si esclude: ADR-16.b §b.1 punto 1 resta invariato. Alla creazione del nodo e nel preflight:

- coppia mappa–light: uguaglianza esatta di larghezza, altezza, binning, CFA (pattern e offset), `camera`; `roi_x`, `roi_y`, `readout_mode`, `row_order` se presenti in entrambi. Assente: `metadata_missing`, `calib.bpm_metadata.<campo>`; diverso: `incompatible`, `calib.bpm_mismatch.<campo>`. Un campo richiesto della mappa esterna si può dichiarare nella ricetta (ADR-03, `metadata_source = declared`);
- stato del decoder: la mappa del prodotto da master con `frame_decoder_states` segue le regole di ADR-16.b §b.7 per i soli campi strutturali (non è una coppia additiva: il nero non si confronta); la mappa esterna ha lo stato di un master esterno. Codici `calib.decoder_state_mixed`, `calib.decoder_state_mismatch.<campo>`, con `role = bad_pixel_map` nel contesto;
- slot nella ricetta `.a`: `invalid_input`, `calib.param_not_applicable.bad_pixel_map`.

**Marcatura nel light calibrato** (regola; ADR-03.b §b.19). Un pixel con `β = 1` è trattato come un pixel su cui un master usato ha un bit di invalidità: l'uscita ha il bit `master_invalid` (3), campione NaN e varianza NaN (ADR-03, invarianti); i bit di `Q` e `result_nonfinite` non si valutano, come per ogni ingresso invalido (ADR-16.a §7, «Aggiunte di M2.e»); i bit degli ingressi si uniscono come sempre. La mappa non entra nella selezione dei pixel validi per `N` né in altre statistiche della calibrazione. Fatto che ne segue (locale): l'uscita con la mappa è bit-identica a quella senza mappa su ogni pixel con `β = 0`, e differisce solo sui pixel con `β = 1` (T-M3C-BPM-05). Nessuna interpolazione, nessun valore sostitutivo.

**Propagazione** (fatto, con rinvio). Il pixel marcato ha un bit acceso e campione NaN, quindi per ADR-03 ogni operatore a valle ne unisce il bit; lo stack lo scarta secondo C-07 (M3.h, F-STK-02). M3.c prova appartenenza all'insieme degli invalidi, rilettura dal FITS e conteggio in `invalid_pixels` (T-M3C-BPM-05).

### bpm.8 Determinismo

`m̂` e `M̂` si calcolano sull'intera immagine prima dei task; la classificazione è per pixel e non dipende dall'ordine di visita né dalla partizione in righe. Mappa, report e chiave sono bit-identici con 1, 2 e 4 worker e con ogni `tile_rows`; i contatori sono interi, sommati in `finalize`. La marcatura nella calibrazione resta bit-identica secondo C-01.b §8. Nessun seed.

### bpm.9 Fixture, metriche, soglia e gate

Classi di ADR-09.b §b.3. Fixture e oracle scritti da chi non scrive l'operatore, senza codice del prodotto.

- **Sorgenti sintetiche con difetti in posizioni note** (estensione di `FIX-SYN-CAL-08`, scritta in C11a da chi non scrive l'operatore): dark e flat mono e CFA (ogni pattern e offset), larghezza e altezza pari e dispari, valori di base con scarti e difetti diadici scelti perché ogni operazione di §bpm.6 sia esatta; difetti caldi, freddi, morti e ad alta risposta in posizioni interne, sui quattro bordi e nei quattro angoli; pixel con bit di invalidità; una variante non diadica.
- **Fixture a statistiche fissate** (per il controllo di coerenza S). Una sola sorgente, con ruolo (`dark` o `flat`), layout (`mono` o `cfa`) e tipo del campione fissati nel protocollo. Per canale: `A = g + 1` pixel di valore `v`, `g + 1` di valore `v − s`, `g + 1` di valore `v + s`, e `g` pixel liberi: `n_D` difetti alti `v + D + σZ`, `n_D` difetti bassi `v − D + σZ` e `g − 2 n_D ≥ 1` pixel rumorosi `v + σZ`, con `n_D ≥ 1` e le `Z` normali standard indipendenti. `v` e `s` diadici, con `v`, `v − s`, `v + s` esatti nel tipo del campione e `(v ± s) − v` esatti in f64. Fatto: con `A > g` la mediana vale `v` qualunque siano i `g` valori liberi (nessuno dei due lati supera metà dei valori), e con `2(g + 1) > A + g` la mediana degli scarti vale `s`; quindi `m̂ = v` e `M̂ = s` esatti in ogni realizzazione, e le probabilità di marcatura sono note: per un pixel rumoroso `p_alto = P(σZ > h s)`, `p_basso = P(σZ < −l s)`; per un difetto alto `P(D + σZ > h s)`, per un difetto basso `P(σZ − D < −l s)`.

Metriche e soglie (campo 9, ADR-09.b §b.4):

| Metrica | Classe | Soglia | Test |
|---|---|---|---|
| Mappa, categorie e conteggi su posizioni note; `m̂`, `M̂` per sorgente e canale | E (oracle che riesegue la sequenza di §bpm.1 in aritmetica razionale con l'arrotondamento al più vicino pari di ogni operazione) e B | 0 differenze, per ADR-09.b §b.3, E punto 1 come esteso da questa unità: ogni operazione è correttamente arrotondata nell'ambiente FP di ADR-07 (§bpm.6), quindi il valore f64 è funzione degli operandi e l'oracle lo riproduce | T-M3C-BPM-01 |
| Confini delle soglie | B | Uguaglianza `d = h M̂` (coda bassa: `−d = l M̂`) non marcata, successore f64 nel verso della coda marcato; con il prodotto non rappresentabile, `d = fl(h M̂)` (coda bassa: `−d = fl(l M̂)`) marcato se e solo se `fl` ha arrotondato per eccesso, non marcato se per difetto | T-M3C-BPM-02 |
| Bordi e geometria | B | Classificazione dei pixel di bordo uguale all'oracle; stop con i codici | T-M3C-BPM-03 |
| Falsi positivi e rilevazione sotto rumore gaussiano | S, controllo di coerenza | Conteggi `U_alto`, `U_basso`, `R_alto`, `R_basso`, sommati su canali e realizzazioni, entro l'intervallo binomiale esatto bilaterale al livello `α/m`, `α = 10⁻³`, `m = 4` | T-M3C-BPM-04 |
| Marcatura nel light | B | Insieme, bit, NaN e conteggi uguali all'oracle | T-M3C-BPM-05, 06 |
| Memoria | B | Formula di ADR-06 calcolata a mano | T-M3C-MEM-02, T-M3C-MEM-01 |

Controllo di coerenza S (T-M3C-BPM-04): accompagna la prova di classe E di T-M3C-BPM-01, che verifica la classificazione esatta su ogni realizzazione; non ha potenza dichiarata e non chiude da solo il gate (ADR-09.b §b.3). Margine deterministico: i campioni della fixture sono arrotondati al loro tipo, quindi la soglia effettiva sta in `[h s − δ, h s + δ]` con `δ` l'ulp del campione più grande coinvolto; l'intervallo usa `p` calcolata agli estremi (`p_lo` per il limite inferiore, `p_hi` per il superiore). Le quattro statistiche sono somme su canali e realizzazioni; con `C` canali (1 mono, 4 CFA), pixel e realizzazioni indipendenti: `U_alto`, `U_basso` ~ `Bin(K·C·(g − 2 n_D), p)` sui pixel rumorosi, `R_alto`, `R_basso` ~ `Bin(K·C·n_D, p)` sui difetti, ciascuna con la sua `p`, quindi `m = 4`. Quantili: coda normale per bisezione su `std::erfc` con errore relativo ≤ 10⁻¹⁰ e binomiale esatta in `long double` con errore relativo ≤ 10⁻¹⁰, come C-02.b-flat §f.9. Seed, `K`, `g`, `n_D`, `σ`, `v`, `s`, `h`, `l`, `D`, ruolo, layout e tipo del campione nel protocollo preregistrato `docs/evidence/M3c-protocollo.md`, versione 2 (unità C1), committato prima della prima misura.

Stop e astensioni: classe B, nessun calcolo della classificazione e nessun artefatto (contatore del `fault_injector`). Costo: prenotazioni del pool secondo ADR-06, «Estensione C-01.b-bpm»; il tempo non ha soglia. Gate: M3.c; F-CAL-04 non si chiude senza i test di §bpm.12.

### bpm.10 Failure mode, warning e provenance

Stop (NC-21: nessuna soglia diversa, nessuna sorgente sostituita, nessuna mappa vuota al posto di una fallita):

| Condizione | Categoria | Codice | Quando |
|---|---|---|---|
| Sorgente assente, ruolo non ammesso, due dello stesso ruolo | `invalid_input` | `bpm.no_source`, `bpm.source_role` | nodo |
| Stato della sorgente `unknown`; altro stato non ammesso | `metadata_missing`; `unsupported` | `bpm.master_state_unknown`; `bpm.source_state` | nodo |
| Fase, linearità fuori dominio; unità; layout; coverage | come ADR-03.b §b.14; `unsupported` | `op.phase_blocked`, `op.linearity_blocked`; `bpm.unit`; `bpm.plane_layout`; `bpm.coverage_input` | nodo |
| Campo richiesto assente; differenza fra sorgenti | `metadata_missing`; `incompatible` | `bpm.metadata.<campo>`; `bpm.mismatch.<campo>` | nodo |
| Decoder misto; campo strutturale diverso | `incompatible` | `bpm.decoder_state_mixed`; `bpm.decoder_state_mismatch.<campo>` | nodo |
| Soglia assente, non finita, `< 1`; entrambe `disabled`; soglia di sorgente non dichiarata | `invalid_input` | `bpm.param.<nome>`; `bpm.param.<ruolo>_all_disabled`; `bpm.param_not_applicable.<nome>` | nodo |
| Canale senza pixel validi | `numeric` | `bpm.channel_empty` | job, `prepare` |
| `M̂ = 0` (per esempio più di metà dei valori validi del canale uguali alla mediana) | `numeric` | `bpm.scale_zero` | job, `prepare` |
| Somma dei centrali o scarto non finiti | `numeric` | `bpm.statistic_nonfinite` | job, `prepare` |
| Memoria | `budget` | `sched.job_exceeds_budget` (ADR-06) | piano |
| Mappa esterna: unità, layout, HDU vietati | vedi §bpm.2 | `bpm.metadata.unit`, `bpm.unit`, `bpm.plane_layout`, `bpm.map_variance`, `bpm.map_coverage` | nodo `.b` e preflight |
| Mappa: valore diverso da 0 e 1; pixel invalido | `invalid_input` | `bpm.value`; `bpm.map_invalid_pixel` | `prepare` della `.b` |
| Coppia mappa–light | `metadata_missing`; `incompatible` | `calib.bpm_metadata.<campo>`; `calib.bpm_mismatch.<campo>`, `calib.decoder_state_*` | nodo `.b` e preflight |
| P-LOST della mappa (§bpm.13, ADR-16.b §b.8): file assente; digest o dimensione diversi; slot non `current`; nodo assente; artefatto diverso | `io`; `integrity`; `invalid_input`; `graph`; `integrity` | `input.missing`; codici del confine degli ingressi di BASE §2.5: `input.digest_mismatch`, `input.size_changed`, `input.geometry_changed`, `input.header_changed`, `input.modified`, e `input.consumed_digest` nella residenza a blocchi; `calib.bpm_not_current`; `dag.missing_node`; `calib.bpm_artifact_mismatch` | preflight |

Contesto degli stop del job: sorgente, canale, `n_(s,c)`. `M̂ = 0` non si sostituisce con un'altra scala: è un dato che la formulazione non tratta (§bpm.14).

**Report del nodo di rilevazione** (JSON canonico più testo, protocollo atomico di ADR-04): per sorgente ruolo, digest o chiave del nodo, descrittore, `combine_count`; per sorgente e canale `n_(s,c)`, `m̂`, `M̂` (f64), soglie dichiarate, conteggi delle tre categorie della sorgente (le due code e `source_invalid`) e frazione marcata `(alto + basso) / n_(s,c)`, che non comprende `source_invalid` perché quei pixel non sono in `n_(s,c)`; per canale il totale dei pixel con `β = 1` e i pixel marcati da entrambe le sorgenti (testo emendato da C0c di M3.c, decisione del coordinatore dell'11 novembre 2026 su un rilievo dell'unità C11a, `docs/decisions/M3c-lacune.md`, «Decisioni del coordinatore»: è il campo `both_sources`, che conta solo i pixel trovati alti o bassi dalla rilevazione in entrambe le sorgenti; `source_invalid` è una categoria propria e non vi entra); ipotesi H-PERS, H-GLOB, H-STAB, limiti H-SEL e «canale tutto anomalo»; avvisi `bpm_single_frame`, `bpm_frame_count_unknown`. Una statistica non rappresentabile segue C-02.a, «Aggiunte di R2».

**Report della calibrazione `.b`** (C11b), voce `bad_pixel_map`: slot (`absent`, `product` con chiave del nodo e digest dell'artefatto, `external` con digest); per canale `map_pixels` (pixel con `β = 1`) e `map_only_pixels` (pixel con `β = 1` senza alcun bit degli ingressi); ipotesi H-STAB; avviso `bpm_map_majority`, senza stop, per ogni canale con `map_pixels > ⌊N_c/2⌋`, con `N_c` il numero di tutti i pixel del canale nella griglia del light, validi o no: `map_pixels` conta i pixel con `β = 1` senza guardare la validità degli ingressi, quindi il denominatore è lo stesso insieme. Motivo: il fatto 2 limita a metà dei pixel validi i soli `alto` e `basso` di una sorgente; una maggioranza viene da `source_invalid`, dall'unione di due sorgenti o da una mappa esterna, per esempio con la convenzione invertita (1 = pixel buono), che invaliderebbe quasi tutto il light senza altro segnale che i conteggi. Fatto, dichiarato nel report: `pixels_with_bit.master_invalid` comprende i pixel della mappa, e l'origine si legge solo da questa voce e dalla provenance (ADR-03.b §b.19).

**Provenance.** Del nodo di rilevazione: sorgenti, soglie, `m̂` e `M̂` per sorgente e canale. Della calibrazione: slot della mappa con chiave del nodo o digest.

### bpm.11 Ottimizzazione

Ammesse senza cambiare il contratto: selezione della mediana in tempo lineare al posto dell'ordinamento (il valore della mediana è unico); riuso del buffer della selezione fra sorgenti e canali; classificazione per blocchi di righe; nella calibrazione, lettura della mappa a blocchi e marcatura fusa nel kernel. Nessuna ottimizzazione arrotonda i prodotti delle soglie, cambia l'insieme `V_(s,c)` o l'ordine di §bpm.6.

### bpm.12 Test pianificati

Criteri fissati qui, prima di ogni misura; oracle scritti a mano nel test.

| ID | Unità | Verifica | Criterio |
|---|---|---|---|
| T-M3C-BPM-01 | C11a | Rilevazione su sorgenti sintetiche con difetti in posizioni note (§bpm.9): solo dark, solo flat, entrambi; mono e CFA, ogni pattern; soglie con una coda `disabled`; pixel invalidi nella sorgente; variante diadica e non diadica. Artefatto `primary` riletto; report; chiave con stessi ingressi, con ogni soglia, sorgente e versione cambiata una alla volta; 1, 2 e 4 worker e `tile_rows` ∈ {1, 7, altezza} | Mappa, categoria di ogni pixel, conteggi per sorgente, canale e categoria, `m̂` e `M̂` uguali all'oracle con 0 differenze; FITS con `BITPIX = 8`, valori 0 e 1, metadati di §bpm.7 e nessun HDU d'estensione; chiave uguale e diversa come atteso; mappa e report bit-identici fra worker e `tile_rows` |
| T-M3C-BPM-02 | C11a | Confini e parametri, per le quattro code (coda bassa con `−d` e `l` al posto di `d` e `h`): `d = h M̂` con prodotto rappresentabile (non marcato) e `d` successore f64 di `h M̂` (marcato); `h M̂` non rappresentabile e `d = fl(h M̂)`, con `fl` per eccesso (marcato) e per difetto (non marcato); invarianza per `x ↦ 2x` e `x ↦ x + 2^k` sui casi esatti; soglia `1` (ammessa) e predecessore f64 di 1 (stop); soglia assente, NaN, `+Inf`; entrambe `disabled`; soglia di una sorgente non dichiarata | Esiti binari esatti; mappa invariata sotto le due trasformazioni; codici di §bpm.10, nessun nodo |
| T-M3C-BPM-03 | C11a | Bordi e geometria: difetti nei quattro angoli e sui quattro bordi, larghezza e altezza dispari, offset CFA `(0,0)`, `(1,0)`, `(0,1)`, `(1,1)`; due sorgenti con larghezza, altezza, binning, CFA, `camera`, `roi_x` diversi uno alla volta; un campo richiesto assente; decoder misto e un campo strutturale diverso | Pixel di bordo classificati come l'oracle con la regola dei pixel interni, nessun `support_incomplete`, mappa della geometria delle sorgenti; `bpm.mismatch.<campo>`, `bpm.metadata.<campo>`, `bpm.decoder_state_mixed`, `bpm.decoder_state_mismatch.<campo>`, nessun nodo |
| T-M3C-BPM-04 | C11a | (a) Casi degeneri: un canale con tutti i pixel invalidi; più di metà dei pixel di un canale uguali alla mediana; due master f64: `n` pari con i due centrali `≥ 2^1023` dello stesso segno (somma non finita: `2^1023 + 2^1023 = +Inf`, mentre `DBL_MAX/2 + DBL_MAX/2 = DBL_MAX` resta finito) e `n` dispari con `m̂ ≤ −2^970` e un campione `DBL_MAX` (scarto non finito: `DBL_MAX + 2^970` sta a metà fra `DBL_MAX` e `2^1024` e l'arrotondamento al pari dà `+Inf`); sorgente `bias`, due dark, stato `unknown`, stato non ammesso, coverage; master con `combine_count` 1 e assente. (b) Fixture a statistiche fissate, `K` realizzazioni: falsi positivi alti e bassi sui `g − 2 n_D` pixel rumorosi e rilevazione degli `n_D` difetti alti e `n_D` bassi di ampiezza `D`, conteggi `U_alto`, `U_basso`, `R_alto`, `R_basso` sommati su canali e realizzazioni | (a) `bpm.channel_empty`, `bpm.scale_zero`, `bpm.statistic_nonfinite` prima dei task con 0 classificazioni e nessun artefatto; codici di nodo di §bpm.10; avvisi `bpm_single_frame`, `bpm_frame_count_unknown`. (b) `U_alto`, `U_basso` nell'intervallo binomiale esatto bilaterale di `Bin(K·C·(g − 2 n_D), p)`, `R_alto`, `R_basso` in quello di `Bin(K·C·n_D, p)`, al livello `α/m`, `m = 4`, con gli estremi `p_lo`, `p_hi` di §bpm.9; in ogni realizzazione `m̂ = v` e `M̂ = s` esatti |
| T-M3C-BPM-05 | C11b | Calibrazione `.b` con la mappa del prodotto e con una esterna, mono e CFA, per una ricetta con flat e una con `flat.none`, residenza intera e a blocchi; pixel marcati solo dalla mappa, anche dalla mappa e da un ingresso, e pixel della mappa con `Q` che senza mappa avrebbe acceso un bit di `Q`; stessa ricetta senza mappa | Maschera di uscita = unione esatta dell'oracle; sui pixel marcati bit 3, campione e varianza NaN, nessun bit di `Q` né `result_nonfinite`; su ogni pixel con `β = 0` uscita, varianza e maschera bit-identiche a quelle senza mappa, `N` invariata; FITS scritto e riletto con la stessa maschera; `map_pixels`, `map_only_pixels`, `pixels_with_bit` e `invalid_pixels` uguali all'oracle; mappa esterna con un valore 2, con un NaN, con HDU `VARIANCE`: `bpm.value`, `bpm.map_invalid_pixel`, `bpm.map_variance`, 0 pixel di uscita calcolati; mappa esterna invertita (1 sui pixel buoni): avviso `bpm_map_majority` sui canali interessati, nessuno stop; con `N_c` pari e dispari, un canale con `map_pixels = ⌊N_c/2⌋` (nessun avviso) e uno con `⌊N_c/2⌋ + 1` (avviso); negli altri casi del test nessun avviso |
| T-M3C-BPM-06 | C11b | Mappa incompatibile col light alla creazione del nodo (ogni campo della coppia uno alla volta; decoder misto e strutturale diverso; slot su ricetta `.a`); dopo la selezione, uno alla volta: file della mappa rimosso, un byte cambiato, nodo della mappa assente, slot non `current`, artefatto diverso | Prima: codici di §bpm.7, nessun nodo. Dopo: codici della riga P-LOST di §bpm.10, `predicate = P-LOST`, `prerequisite = bad_pixel_map.<oggetto>`, 0 uscite, 0 nodi nuovi, 0 calcoli, nessuna voce convertita in `omitted`. Il ruolo `bad_pixel_map` entra in T-M3BASE-11 («per ogni ruolo di input») per gli altri codici del confine |
| T-M3C-MEM-02 | C11a | Pianificatore del job della mappa sui casi della tabella di ADR-06, «Estensione C-01.b-bpm»; job reale con budget = minimo − 1, = minimo, worker esplicito oltre il budget | Valori della tabella; minimo − 1: `sched.job_exceeds_budget` con `minimum_feasible_bytes` della formula, prima di ogni prenotazione (picco del pool 0), nessun artefatto; minimo: job completato, mappa bit-identica a quella con budget ampio |

Estesi: T-M3C-MEM-01 (C11b) con lo slot della mappa nel piano della calibrazione `.b`, residenza intera e a blocchi, criterio di ADR-06; T-M3A-C01-09 (C11b) con la marcatura: i pixel della mappa entrano nell'insieme dei pixel invalidi e nei conteggi per bit dell'oracle. Riesecuzioni: T-M3C-NODE-01 (slot assente fuori dalla chiave), T-M3A-CAL-05 (righe nuove di P-LOST in T-M3C-BPM-06). La voce del registro del job della mappa entra nella suite di conformità di BASE §3 (T-M3BASE-01…22), senza un ID nuovo.

### bpm.13 Modifiche ad altri contratti

Scritte in questa unità: ADR-03.b §b.19 (origine estesa di `master_invalid`); ADR-06, «Estensione C-01.b-bpm» (piano del job della mappa e slot della mappa nel piano della calibrazione `.b`); ADR-09.b §b.2 e §b.4 (riga della formulazione e criteri) e §b.3, E punto 1 (tolleranza 0 anche dove l'oracle riproduce l'arrotondamento corretto di ogni operazione). Dichiarate qui e applicate con la fusione delle unità, come C-02.b-flat §f.13:

1. **C-01.b, elenco «Fuori da C-01.b»** (introduzione): la voce «bad pixel map (F-CAL-04, M3.c)» è sostituita da questa estensione.
2. **C-01.b §7**, «Maschere»: si aggiunge la marcatura di §bpm.7; «Bordi» resta valido.
3. **C-01.b §10**, «Report»: voce `bad_pixel_map` di §bpm.10.
4. **ADR-16.b, «Fuori da ADR-16.b»**: la voce «bad pixel map (F-CAL-04)» è sostituita da questa estensione.
5. **ADR-16.b §b.1**: la ricetta selezionata può avere lo slot `bad_pixel_map`; l'analisi non lo legge.
6. **ADR-16.b §b.8**, righe aggiunte alla tabella di P-LOST, con `prerequisite = bad_pixel_map.<oggetto>`:

   | Prerequisito | Stop |
   |---|---|
   | File della mappa assente o illeggibile | `io` (ADR-05) |
   | Digest o dimensione della mappa diversi | `integrity` (ADR-05; codici del confine degli ingressi di BASE §2.5: `input.digest_mismatch`, `input.size_changed`, `input.geometry_changed`, `input.header_changed`, `input.modified`, e `input.consumed_digest` nella residenza a blocchi) |
   | Mappa del prodotto: slot non `current`, nodo assente, artefatto diverso | `calib.bpm_not_current`, `dag.missing_node`, `calib.bpm_artifact_mismatch` |

   La coppia mappa–light non ha una riga: dopo la selezione mappa e light sono fissati dal digest e i campi dichiarati dalla chiave del nodo, quindi la coppia cambia solo con un file cambiato, che la lettura verificata ferma prima con la riga del digest (BASE §2.5), o con uno stato o un'identità del decoder del light RAW cambiati alla nuova decodifica, che ferma prima la riga `calib.decoder_state_changed` (ADR-16.b §b.8). Nel preflight il controllo della coppia (§bpm.7) legge i campi dalla lettura verificata, quindi non dà un esito diverso da quello della creazione del nodo senza uno di questi due stop.

7. **ADR-16.b §b.11**: slot `bad_pixel_map` aggiunto, opzionale; assente non entra nella chiave.
8. **ADR-16.a, «Aggiunte di R2»**: le regole dell'ingresso dal nodo del master valgono anche per le sorgenti del nodo di rilevazione.
9. **Protocollo C1**: versione 2 con i parametri di T-M3C-BPM-04 (§bpm.9): seed, `K`, `g`, `n_D`, `σ`, `v`, `s`, `h`, `l`, `D`, ruolo, layout e tipo del campione.

Non cambiano: `bit_names`, `reserved_mask`, lettori e scrittori FITS, report della calibrazione `.a` e del master, T-M3A-TYP-08, `calibration_algorithm_version` e `master_algorithm_version` (L3, 3B).

### bpm.14 Limiti dichiarati

- Soglia globale per canale (H-GLOB): un gradiente o una struttura dell'illuminazione più ampia della soglia è marcata come anomala; la rilevazione locale è fuori (F-CAL-07).
- Un evento transitorio nella sorgente può essere marcato (H-PERS, §13.6); il prodotto non distingue un pixel caldo da un raggio cosmico.
- `M̂ = 0` ferma il job: un canale in cui più di metà dei pixel validi ha lo stesso valore (dati quantizzati a basso rumore) non ha una scala per questa formulazione. È probabile sui master di C-02.b §b.1 che restano sul reticolo dei campioni interi: `single`, `median` (valori interi con `n` dispari, semi-interi con `n` pari) e `winsorized` con `n ∈ {2·winsor_g + 1, 2·winsor_g + 2}`, che coincide con la mediana.
- Un canale uniformemente anomalo non si rileva (fatto 2).
- La selezione dipendente dal master usato nella stessa catena (H-SEL) non è valutata.
- La mappa non porta l'origine nei bit: nella maschera un pixel della mappa e un pixel reso invalido da un master hanno lo stesso bit (ADR-03.b §b.19).
- Il controllo di coerenza S vale sulla fixture a statistiche fissate; sui dati reali le probabilità di §bpm.9 sono una lettura sotto ipotesi gaussiana (fatto 3), non una garanzia.
- I riferimenti di §bpm.5 non sono riletti in questa unità. Nessun test è eseguito.
