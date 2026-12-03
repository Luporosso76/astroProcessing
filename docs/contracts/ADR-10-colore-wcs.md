# ADR-10: colore, WCS e maschere

Registro: ADR-10 (stadio M3.entry; piano attivo `ASTRO_POSTPROCESSING_PLAN_v2.2.1.md`, tabella degli ADR e §20.1). Decide F-REG-03 (M3.g), C-09 (M3.k), C-16 (M3.q). Il file ha quattro parti con autori diversi: la parte WCS (ADR-10.w, qui sotto, unità G0b di M3.g); la parte colore, da scrivere prima di C-09 (M3.k); la sezione «Maschere», scritta da M3.j in J0 dopo G0b, con la parte colore di K1 ancora da scrivere (decisioni 29 e 67 c di `docs/decisions/M3-interfacce.md`); l'alpha, per rinvio ad ADR-03.b §b.5 e §b.12.

Decisioni che la parte WCS applica: punti 4, 5, 6, 25, 42, 46, 52 (b), 66, 76 (L6, L8), 88, 94, 101, 103, 104 di `docs/decisions/M3-interfacce.md`; L6, L7, L8 di `docs/decisions/M3g-lacune.md`. Le keyword `ASTRWCSS` e `ASTRWCSR`, il campo `image.wcs_status` e l'elenco chiuso delle card dipendenti dalla geometria sono di ADR-03.b §b.20 e qui non si ridefiniscono: ADR-10.w fissa la rappresentazione, i motivi, la regola di fiducia della keyword e il controllo G-WCS che §b.20 rinvia qui.

## Parte WCS (ADR-10.w)

Fonti primarie lette e citate per sezione: Greisen e Calabretta 2002, «Representations of world coordinates in FITS», A&A 395, 1061 (Paper I, arXiv astro-ph/0207407); Calabretta e Greisen 2002, «Representations of celestial coordinates in FITS», A&A 395, 1077 (Paper II, arXiv astro-ph/0207413); FITS Standard 4.0 (IAU FITS Working Group, `fits_standard40aa-le.pdf`). Nessun codice di terzi è stato letto per scrivere questa parte; WCSLIB entra solo come oracolo nei test (§w.11).

### w.1 Perimetro

- **Rappresentazione P0** (decisione 6): proiezione TAN (gnomonica) con matrice CD. Le forme equivalenti PC+CDELT e CROTA2 si accettano in lettura e si convertono in CD (§w.3). SIP, TPV, ogni altra proiezione, le card di distorsione riconosciute in §w.3 e i parametri `PVi_m`, `PSi_m` danno lo stato `invalid` con il motivo (§w.4), mai una correzione silenziosa.
- **Implementazione** (punto 76, L6 = D): proiezione, inversa e composizione sono scritte dal progetto dalle formule di Paper I e Paper II. Il prodotto non chiama WCSLIB (U12 riga 64 rispettata; il collegamento statico esistente non cambia in questa slice); WCSLIB 8.10 è l'oracolo indipendente dei test, insieme a un oracolo in `long double` scritto nel test e a oracoli razionali esatti (§w.11).
- **Lettura** (punto 76, L6 = E): le card WCS restano in `header_cards` e si leggono su richiesta; `interpret_header` non le interpreta. Stato del WCS e grandezza conservata sono campi dell'immagine con keyword proprie (ADR-03.b §b.20).
- **WCS dell'uscita del resampling** (decisione 6): il WCS del frame di riferimento, identico per ogni frame della pila; la griglia d'uscita P0 è la griglia del riferimento. Il WCS composto del singolo frame si calcola solo come diagnostica (§w.7), senza soglia né invalidazione. Nessun rifit in P0 (decisione 5): il ramo «rifit oltre tolleranza» di §8.6 non è raggiungibile; resta «WCS non rappresentabile» (`invalid`).
- **Unità**: G8 (tipo, lettura, controllo strutturale, conversioni, scrittura delle card, artefatto `astro.wcs.v1`; dipende da K2a per la sola conversione CROTA → CD, §w.5), G9 (WCS dell'uscita, composizione diagnostica, funzione G-WCS). Test T-M3G-WCS-01…04 (§w.11).
- Fuori: validazione su stelle e catalogo (C-18 in M3.p, C-16 in M3.q); conversione fra sistemi celesti (la decide il contratto di M3.q, punto 101 c); distorsioni (§w.12).

### w.2 Rappresentazione e dominio

**Coordinate pixel del progetto** (decisione 4). Base 0, centro del pixel sulle coordinate intere: il campione di colonna `i` e riga `j` ha centro in `(x, y) = (i, j)` e copre `[i − 0,5, i + 0,5] × [j − 0,5, j + 0,5]`. `x` corre lungo `NAXIS1` (indice più veloce), `y` lungo `NAXIS2`, nell'ordine in cui i dati stanno nel file: `ROWORDER` si registra senza trasformare i dati (ADR-03.a, «Lettore e scrittore FITS»), quindi non entra nel WCS. Coordinate FITS (Paper I §2.1.4: «integer pixel numbers refer to the center of the pixel ... the first pixel runs from pixel number 0.5 to pixel number 1.5»): `p_1 = x + 1`, `p_2 = y + 1`. La conversione avviene solo dentro il tipo WCS, una volta, nella forma `c_j = fl(CRPIX_j − 1)` (§w.5); nessun'altra funzione del progetto vede coordinate base 1.

**Tipo WCS canonico** (G8). Un WCS valido è la tupla:

| Campo | Significato | Unità |
|---|---|---|
| `lon_type`, `lat_type` | coppia celeste: `RA--`/`DEC-`, `GLON`/`GLAT`, `ELON`/`ELAT`, `HLON`/`HLAT`, `SLON`/`SLAT` | — |
| `crpix[2]` | `CRPIX1`, `CRPIX2` in base 1, come nelle card (indice = asse pixel) | pixel |
| `crval[2]` | longitudine e latitudine del punto tangente `(α0, δ0)` | grado |
| `cd[2][2]` | matrice CD; riga 0 = asse del mondo della longitudine, riga 1 = latitudine; colonna = asse pixel | grado/pixel |
| `lonpole` | `φ_p`, longitudine nativa del polo celeste, risolta | grado |
| `radesys`, `equinox` | sistema di riferimento ed equinozio, solo per `RA--`/`DEC-`, `ELON`/`ELAT`, `HLON`/`HLAT` (§w.3) | —, anno |
| `lonpole_source`, `radesys_source`, `equinox_source` | `header` oppure `standard_default` (più `EPOCH` per l'equinozio); un WCS riletto da `astro.wcs.v1` ha sorgenti `header`, perché le card canoniche sono sempre esplicite (§w.8) | — |
| `ignored_keywords` | keyword presenti che lo standard dice di ignorare (§w.3), in ordine lessicografico | — |

Forma canonica: la longitudine è sempre l'asse del mondo 1 (un header con `CTYPE1` di latitudine si legge scambiando le righe di CD e gli indici di `CRVAL`, operazione esatta); i valori `−0` si portano a `+0` (esatto); tutti e quattro gli elementi di CD sono presenti. Due WCS sono lo stesso WCS (`same_wcs`) se coincidono bit per bit `lon_type`, `lat_type`, `crpix`, `crval`, `cd`, `lonpole`, `radesys`, `equinox`; le sorgenti e `ignored_keywords` sono informative e non entrano nel confronto.

**Orientazione e parità.** Il piano intermedio ha `x` verso la longitudine crescente e `y` verso la latitudine crescente al punto tangente (Paper II §2.3, condizione del `LONPOLE` di default). La parità del WCS è il segno di `det(CD)`: negativo = orientazione del cielo visto dall'osservatore (longitudine crescente a sinistra con la latitudine crescente in alto), positivo = immagine specchiata. Entrambe sono valide; i light di PUB-REG-01 hanno `det(CD) > 0` (`CD1_1 = CD2_2 = 6,688889E-05`). La parità della registrazione (punto 88) si compone con quella del WCS in §w.7.

**Dominio.** Coordinate celesti in gradi, longitudine in `[0, 360)`, latitudine in `[−90, 90]`; ai poli la longitudine non ha significato e la metrica di ogni bound è la distanza angolare sulla sfera, non la differenza delle coordinate. Il dominio numerico dei pixel e delle soglie strutturali è in §w.6.

### w.3 Lettura delle card

Ingresso: le card dell'HDU primario in `header_cards` (ADR-03.a, «Lettore e scrittore FITS»). Si legge solo la descrizione primaria (lettera di versione vuota, Paper I §2.5); le descrizioni alternative `A`…`Z` non si usano (§w.12).

**Gruppo WCS.** In ADR-10.w il termine indica sempre l'insieme definito una sola volta nel primo punto dell'elenco chiuso di ADR-03.b §b.20, in forma primaria e alternativa `A`…`Z`, card SIP e card di distorsione della bozza di Paper IV (Calabretta et al., «Representations of distortions in FITS world coordinate systems») comprese (punto 107; elenco dall'uso corrente di HST, §w.12); qui non si elenca di nuovo. Il resampling lo toglie dall'uscita e lo sostituisce con quello del riferimento (§w.7). Il lettore interpreta la forma primaria (lettera di versione vuota); delle forme alternative guarda solo se hanno assi celesti (riga 1 di §w.4). **Riconoscimento.** Il WCS è **assente** se nessuna card della forma primaria del gruppo WCS fra `CTYPEi`, `CRVAL1`, `CRVAL2`, `CRPIX1`, `CRPIX2`, `CDELT1`, `CDELT2`, `CROTA1`, `CROTA2`, `CDi_j`, `PCi_j`, `PVi_m`, le card SIP e quelle di Paper IV è presente e nessuna descrizione alternativa ha assi celesti: `RADESYS`, `EQUINOX`, `EPOCH` da sole non fanno un WCS (sono comuni accanto alle keyword di puntamento `RA`, `DEC`, che non sono WCS). `CTYPE3 = 'RGB'` di un'immagine `rgb` è un campo interpretato (ADR-03.a, «Lettore e scrittore FITS») e non conta per il riconoscimento, con qualunque numero di piani: la regola guarda il valore, così il ricalcolo da un artefatto, che non porta il numero dei piani, dà lo stesso esito; resta una keyword del gruppo WCS per le righe 2, 3 e 15 di §w.4. Le card `HIERARCH` hanno keyword `HIERARCH` (`keyword_field`, `fits_scan.cpp:35`) e non coincidono mai con una keyword del gruppo WCS.

**Sintassi dei valori.** Reali: la grammatica di FITS 4.0 §4.2.4 (segno facoltativo, cifre con punto decimale facoltativo, esponente facoltativo `E` o `D`; un intero è un reale valido; `2000.` è valido); esadecimali, `inf`, `nan`, spazi interni e valori fuori dal binary64 non sono reali (`try_real` di `fits_scan.cpp:100` accetta gli esadecimali di `strtod`: G8 verifica la grammatica prima). Stringhe: `CTYPEi`, `CUNITi`, `RADESYS`, `RADECSYS`, confrontate esattamente (maiuscole comprese, Paper I §2.3 per `CUNIT`), spazi finali non significativi; una stringa che prosegue su `CONTINUE` non è ammessa. Intero: `WCSAXES`. Un valore di tipo diverso dà `keyword_type:<KEY>`.

**Duplicati.** Una keyword della forma primaria del gruppo WCS presente più di una volta dà `duplicate:<KEY>`, qualunque sia il valore, salvo `DPj` e `DQi` di Paper IV, a valore record, che si ripetono per costruzione (più card `DP1` con `'NAXES: 2'`, `'AXIS.1: 1'` e così via) e danno `distortion:<KEY>` alla riga 11: FITS 4.0 §4.1.2.3 («If a keyword does appear multiple times with different values, then the value is indeterminate») e Paper I §2.1.3 («The result of an improperly described WCS is simply undefined»). Non si sceglie mai una delle copie. Il lettore WCS non usa `card_index::find` (`fits_header.cpp:58`), che ferma la lettura del file sul duplicato: un WCS ambiguo rende il WCS `invalid`, non l'immagine illeggibile (L7: il WCS non serve alla registrazione relativa).

**Precedenze, dalle fonti primarie.**

| Caso | Regola | Fonte |
|---|---|---|
| `CDi_j` presenti con `CDELTi` e/o `CROTAi` | CD vale; `CDELTi` e `CROTAi` si ignorano e vanno in `ignored_keywords` (è il caso dei light di PUB-REG-01: `CDELT1 = CDELT2 = 2.0`, il fattore di binning) | Paper I §2.1.2: «CDELT i and CROTA i are allowed to coexist with CD i j as an aid to old FITS interpreters, but are to be ignored by new readers»; FITS 4.0 §8.1 |
| `CDi_j` e `PCi_j` insieme | `invalid`, `pc_cd_mixed` | Paper I §2.1.2: «We specifically prohibit mixing of the PC i j and CD i j nomenclatures»; FITS 4.0 tabella 22, nota 2 |
| Almeno un `CDi_j` | gli elementi mancanti valgono 0 | Paper I §2.1.2 |
| Nessun `CDi_j` | forma PC: `CD_ij = fl(CDELT_i · PC_ij)`, con `PC_ij` di default 1 se `i = j` e 0 altrimenti; `CDELTi` obbligatoria per i due assi celesti e non nulla | Paper I §2.1.2, eq. (3); «all CDELT i must be non-zero» |
| `CROTAi` senza CD | forma CROTA (Paper II §6.1, eq. 186): `CD = R(ρ)·diag(CDELT_lon, CDELT_lat)`, cioè `CD_lon,lon = CDELT_lon·cos ρ`, `CD_lon,lat = −CDELT_lat·sin ρ`, `CD_lat,lon = CDELT_lon·sin ρ`, `CD_lat,lat = CDELT_lat·cos ρ`, con `ρ` = `CROTA` dell'asse di latitudine e seno e coseno da `sincosd_cr` (§w.5: riduzione esatta e `cr_sin`/`cr_cos` di CORE-MATH, correttamente arrotondate, punti 101 b e 104 a: il risultato, che entra nelle card canoniche e nell'artefatto, è identico fra CPU); errore per elemento al più `abs(CDELT)·(e_cr + u)` (§w.6). Con la latitudine sull'asse 1 (assi trasposti) eq. (186) non dice a quale asse pixel si applica la rotazione: `invalid`, `crota_transposed` | Paper II §6.1 |
| `CROTAi` con `PCi_j` | `invalid`, `crota_with_pc` | FITS 4.0 tabella 22, nota 1 |
| `CROTA` sul solo asse di longitudine | `invalid`, `crota_axis` | Paper II §6.1 (la rotazione è assegnata all'asse di latitudine) |
| `CROTA` su entrambi gli assi | ammesso solo con valori uguali; diversi: `invalid`, `crota_conflict` | come sopra |
| `RADESYS` e `RADECSYS` | `RADECSYS` è la forma di otto caratteri deprecata della stessa keyword: da sola vale come `RADESYS`; con `RADESYS` e lo stesso valore va in `ignored_keywords`; con un valore diverso `invalid`, `radesys_conflict` (due valori della stessa keyword: valore indeterminato) | FITS 4.0 tabella 22, nota 4: «These eight-character keywords are deprecated; the seven-character forms ... should be used instead»; FITS 4.0 §4.1.2.3 |
| `EQUINOX` ed `EPOCH` | `EQUINOX` vale; con `EQUINOX` l'`EPOCH` va in `ignored_keywords`; `EPOCH` senza `EQUINOX` vale come equinozio (`equinox_source = EPOCH`) solo con `RADESYS` o `RADECSYS` esplicito; `EPOCH` senza `EQUINOX` e senza `RADESYS`/`RADECSYS`, con assi `RA--`/`DEC-`, `ELON`/`ELAT` o `HLON`/`HLAT`: `invalid`, `radesys_indeterminate` (nessun default FK4/FK5, punto 104 f); con i sistemi fissi `GLON`/`GLAT`, `SLON`/`SLAT` l'`EPOCH` non si applica e va in `ignored_keywords` (riga seguente) | Paper II §3.1: «The new keyword takes preference over EPOCH if both are given»; dei default di `RADESYS` dall'equinozio: «while probably true of older files using the EPOCH keyword, are not required of them»; FITS 4.0 §8.3 |
| `RADESYS` assente | con `EQUINOX`: `FK4` se `< 1984,0`, `FK5` se `≥ 1984,0`; senza `EQUINOX` né `EPOCH`: `ICRS` (`radesys_source = standard_default`); con la sola `EPOCH`: riga precedente | Paper II §3.1; FITS 4.0 §8.3 |
| Equinozio assente | `1950,0` per `FK4` e `FK4-NO-E`, `2000,0` per `FK5` (`standard_default`); per `ICRS` e `GAPPT` non si applica | Paper II §3.1; FITS 4.0 §8.3 («not applicable if the value is ICRS or GAPPT») |
| Keyword di sistema non applicabili | una sola regola: `EQUINOX` o `EPOCH` con `ICRS` o `GAPPT`, `RADESYS`, `RADECSYS`, `EQUINOX`, `EPOCH` con `GLON`/`GLAT` o `SLON`/`SLAT` (sistemi fissi) vanno in `ignored_keywords`; la fonte le dice non applicabili senza vietarle. `FK4-NO-E` con `ELON`/`ELAT` o `HLON`/`HLAT` invece non definisce un sistema: `invalid`, `radesys:<KEY>` | Paper II §3.1: «Apart from FK4-NO-E these keywords are applicable to ecliptic as well as equatorial coordinates»; FITS 4.0 §8.3 |
| `LONPOLE` assente | `0` se `δ0 ≥ θ0 = 90°` (cioè solo per `CRVAL` di latitudine uguale a 90 esatto), `180` altrimenti (`lonpole_source = standard_default`) | Paper II §2.2: «in zenithal projections the default is always 180° (unless δ0 = 90°)»; FITS 4.0 §8.3 |
| `LATPOLE` | si ignora e va in `ignored_keywords`: non serve alle zenitali | Paper II §7.3: «LATPOLE a is never required for zenithal projections»; FITS 4.0 §8.3 |

**Valori di default non ammessi.** `CRVAL1`, `CRVAL2`, `CRPIX1`, `CRPIX2` e la scala (almeno un `CDi_j`, oppure `CDELTi` per entrambi gli assi celesti) sono obbligatori: assenti danno `keyword_missing:<KEY>` o `scale_missing`. I default di Paper I §2.4 (`CRVAL = 0`, `CRPIX = 0`, `CDELT = 1`) descrivono per dichiarazione della fonte «a real axis that is not fully described» e la stessa sezione raccomanda «never to depend upon defaults»: applicati a un asse celeste sarebbero un default che maschera un dato obbligatorio. I default di `RADESYS`, dell'equinozio e di `LONPOLE` invece sono convenzioni con significato (Paper II §2.2, §3.1) e si applicano, dichiarando la sorgente.

**Tipo degli assi.** Un `CTYPEi` celeste ha la forma «4-3» di Paper I §2.1.1 (quattro caratteri del tipo, `-`, tre del codice d'algoritmo), facoltativamente seguita da `-SIP`. Tipi celesti riconosciuti: `RA--`/`DEC-`, `GLON`/`GLAT`, `ELON`/`ELAT`, `HLON`/`HLAT`, `SLON`/`SLAT` (FITS 4.0 §8.3). Paper I §2.1.1 suggerisce di trattare come lineare un asse 4-3 con codice non riconosciuto; ADR-10.w non lo fa: un asse con prefisso celeste e codice diverso da `TAN` dà `invalid` (`projection:<codice>` o `distortion:<codice>`; i codici di distorsione `TPV`, `TNX`, `ZPX` sono convenzioni del registro FITS, `fits.gsfc.nasa.gov/fits_registry.html`), perché degradarlo a lineare sarebbe una correzione silenziosa. Un WCS primario i cui `CTYPEi` non sono celesti (per esempio `PIXEL`, o `CTYPE` assenti: «Any CTYPE i not covered by convention and agreement shall be taken to be linear», Paper I §2.1.1) dà `invalid`, `not_celestial`: è un WCS, ma non celeste (le calibrazioni di PUB-REG-01 hanno `CTYPE1/2 = PIXEL`).

### w.4 Controllo strutturale, stati e motivi

**Stati** (ADR-03.b §b.20): `valid`, `invalid` con un motivo, `absent`. Il controllo strutturale è una funzione pura delle card (o dei campi di un WCS costruito da `CRVAL`, `CRPIX`, CD: offerta a M3.p PU7) e restituisce il primo motivo nell'ordine della tabella; nessun controllo successivo cambia l'esito. Dentro una riga che può fallire per più keyword, `<KEY>` è la prima nell'ordine delle card dell'header (per un WCS costruito dai campi, nell'ordine `CRVAL1`, `CRVAL2`, `CRPIX1`, `CRPIX2`, `CD1_1`, `CD1_2`, `CD2_1`, `CD2_2`, `LONPOLE`, equinozio); i motivi della riga 17 si provano nell'ordine scritto. Il motivo ha la forma `<codice>` o `<codice>:<keyword o codice d'algoritmo>`, al più 24 caratteri, sempre entro i 68 di `ASTRWCSR`. L'elenco è chiuso.

| Ordine | Motivo | Condizione |
|---|---|---|
| 1 | `celestial_alternate_only` | forma primaria del gruppo WCS senza assi celesti e almeno una forma alternativa `A`…`Z` con assi celesti |
| 2 | `duplicate:<KEY>` | keyword della forma primaria del gruppo WCS ripetuta, `DPj` e `DQi` esclusi (§w.3) |
| 3 | `keyword_type:<KEY>` | valore di tipo o sintassi non ammessi, `CONTINUE` compresa |
| 4 | `not_celestial` | forma primaria del gruppo WCS presente, nessun `CTYPEi` celeste |
| 5 | `celestial_axes` | un solo asse celeste, due assi dello stesso genere, coppia di tipi diversi (`RA--` con `GLAT`), un asse celeste su un indice diverso da 1 e 2, o più di due assi celesti |
| 6 | `celestial_type:<KEY>` | prefisso celeste fuori dall'elenco (per esempio la forma planetaria `yzLN`) |
| 7 | `ctype:<KEY>` | `CTYPEi` celeste che non rispetta la forma 4-3 con l'eventuale `-SIP` |
| 8 | `algorithm_mismatch` | codici d'algoritmo diversi sui due assi |
| 9 | `distortion:SIP` | suffisso `-SIP` o card SIP presenti |
| 10 | `distortion:<codice>` | codice di distorsione del registro FITS su TAN: `TPV`, `TNX`, `ZPX` |
| 11 | `distortion:<KEY>` | card di distorsione di Paper IV presenti (§w.3), con `<KEY>` la keyword (per esempio `distortion:CPDIS1`) |
| 12 | `projection:<codice>` | ogni altro codice diverso da `TAN` (per esempio `SIN`, `ZEA`, `ARC`, `CAR`) |
| 13 | `pv:<KEY>` | `PVi_m` presente sui due assi celesti (P0 non ha parametri di proiezione né distorsioni) |
| 14 | `ps:<KEY>` | `PSi_m` presente sui due assi celesti |
| 15 | `wcsaxes` | `WCSAXES` minore di 2, minore del più alto indice delle keyword WCS presenti, o dopo una keyword WCS (Paper I §2.2: «must precede all WCS keywords») |
| 16 | `axes_coupled` | un elemento `CDi_j` o `PCi_j` non nullo che lega un asse celeste a un asse con indice ≥ 3 |
| 17 | `pc_cd_mixed`, `crota_with_pc`, `crota_axis`, `crota_transposed`, `crota_conflict` | precedenze di §w.3 |
| 18 | `nonfinite:<KEY>` | `CRVAL1`, `CRVAL2`, `CRPIX1`, `CRPIX2`, un elemento di CD (anche dopo la conversione da PC o CROTA, per traboccamento), `LONPOLE` o l'equinozio non finiti: dalle card per traboccamento della conversione da PC o CROTA, oppure in un WCS costruito dai campi (M3.p PU7, forma chiusa di §w.7); per un elemento di CD derivato `<KEY>` è il nome dell'elemento (`CD1_1` anche se l'header è in forma PC) |
| 19 | `keyword_missing:<KEY>` | `CRVAL1`, `CRVAL2`, `CRPIX1`, `CRPIX2` assente |
| 20 | `scale_missing` | nessun `CDi_j` e `CDELTi` assente su un asse celeste |
| 21 | `cdelt_zero:<KEY>` | `CDELTi` nulla nella forma PC o CROTA |
| 22 | `cunit:<KEY>` | `CUNITi` di un asse celeste presente e diversa da `deg` (Paper II §2: unità dei celesti in gradi) |
| 23 | `crval_domain:<KEY>` | valore assoluto di `CRVAL` oltre 90 sull'asse di latitudine |
| 24 | `radesys:<KEY>` | valore fuori da `ICRS`, `FK5`, `FK4`, `FK4-NO-E`, `GAPPT` (Paper II tabella 1; FITS 4.0 tabella 24), o `FK4-NO-E` con assi eclittici (§w.3) |
| 25 | `radesys_conflict` | `RADESYS` e `RADECSYS` con valori diversi |
| 26 | `radesys_indeterminate` | `EPOCH` senza `EQUINOX` e senza `RADESYS`/`RADECSYS`, con assi `RA--`/`DEC-`, `ELON`/`ELAT` o `HLON`/`HLAT` (§w.3) |
| 27 | `equinox_domain` | equinozio negativo (FITS 4.0 §8.3: «must be non-negative») |
| 28 | `cd_singular` | `fl(abs(det)) < d_min` con `det = fl(fl(CD11·CD22) − fl(CD12·CD21))`, zero compreso, oppure `q` o `s` (righe 29, 30) non finiti |
| 29 | `cd_condition` | `q = fl(fl(CD11² + CD12² + CD21² + CD22²) / fl(abs(det))) > q_max` (somma da sinistra, ogni quadrato arrotondato) |
| 30 | `scale_domain` | `s = fl(CD11² + CD12² + CD21² + CD22²) > s_max` |
| 31 | `status_mismatch` | solo G9 con sorgente `header` (§w.7): il riferimento porta `ASTRWCSS` o `ASTRWCSR` diversi dallo stato ricalcolato dalle sue card |

Le soglie `q_max`, `s_max` e `d_min` sono in §w.6 con il loro motivo; i test non mettono punti sul valore esatto della soglia (§w.11). A meno dell'errore di arrotondamento di `q` e `s`, che la riga del dominio di §w.6 tiene, `q` maggiora `‖CD‖_F²/|det| = κ + 1/κ ≥ κ`, numero di condizione della matrice, e `s` maggiora `σ_max²`, quindi le righe 29 e 30 limitano κ e la scala massima del pixel senza calcolare valori singolari; la riga 28 esclude il sottoflusso del determinante e di `det_K` (§w.5).

**Capability** (piano attivo §7.13; ADR-03.b §b.13): `valid` concede `wcs_valid`, `invalid` e `absent` la revocano.

**Persistenza** (ADR-03.b §b.20). `ASTRWCSS` porta lo stato e `ASTRWCSR` il motivo di questa tabella, testo identico. `equivalent_content` confronta stato e motivo per uguaglianza di stringa (punto 94 e): `invalid:duplicate:CRVAL1` e `invalid:duplicate:CRVAL2` non sono contenuto equivalente. Lo stato dell'uscita del resampling è quello del WCS del riferimento (G9), ricalcolato dalle card scelte secondo la sorgente (punto 25). Con sorgente `header`, se il frame di riferimento porta `ASTRWCSS` diverso dal ricalcolo, l'uscita porta `invalid` col motivo `status_mismatch` (riga 31), mai uno dei due valori scelto. Con sorgente `artifact` lo stato è quello dell'artefatto, già confrontato col ricalcolo dal lettore (`wcs.artifact_status`, §w.8); l'`ASTRWCSS` dell'header del frame di riferimento non entra (punto 104 d): un frame `absent` risolto da M3.p dà lo stato dell'artefatto.

**Regola di fiducia della keyword.** Un `ASTRWCSS` letto da un file non è una prova (ADR-03.b §b.20). Chi ha bisogno del WCS (G-WCS, §w.9) ricalcola sempre lo stato dalle card con questa sezione e lo confronta con il campo letto: se il campo è vuoto («non valutato») vale il ricalcolo; se è presente e diverso dal ricalcolo (stato o motivo) il consumatore si ferma con `gwcs.status_mismatch`, mai sceglie fra i due. Uno scrittore del progetto scrive sempre lo stato che il ricalcolo darebbe sulle card che scrive, `invalid` compreso (§w.8: le card di un WCS `invalid` si scrivono come lette), salvo `status_mismatch`, che resta un esito `invalid` anche alla rilettura perché il consumatore si ferma su `gwcs.status_mismatch` (invariante verificato in T-M3G-WCS-01 e, per `status_mismatch`, in T-M3G-WCS-02).

### w.5 Proiezione TAN: formule normative e ordine delle operazioni

Fonti: Paper I eq. (3) (`x_i = Σ_j CD_ij (p_j − r_j)`); Paper II eq. (2) e (6) (rotazione sferica con `(α_p, δ_p) = (α0, δ0)` per le zenitali, §2.3), §5.1 eq. (12)-(13) per le zenitali (`x = R_θ sin φ`, `y = −R_θ cos φ`), eq. (54)-(55) per TAN (`R_θ = (180°/π) cot θ`). Con `ξ = x·π/180`, `η = y·π/180` e il versore nativo `(cos θ cos φ, cos θ sin φ, sin θ)`, TAN dà `cos θ sin φ = ξ sin θ` e `cos θ cos φ = −η sin θ`; sostituendo nelle eq. (6) e dividendo per `sin θ > 0`:

```text
cos δ cos(α − α0) ∝ X = cos δ0 − η' sin δ0
cos δ sin(α − α0) ∝ Y = ξ'
sin δ             ∝ Z = sin δ0 + η' cos δ0
ξ' = −cos φ_p · ξ − sin φ_p · η        η' = sin φ_p · ξ − cos φ_p · η
```

con lo stesso fattore positivo `1/sin θ` sulle tre componenti, quindi `α = α0 + arg(X, Y)` e `δ = arg(hypot(X, Y), Z)`. Con `φ_p = 180` si ha `ξ' = ξ`, `η' = η` (le formule gnomoniche classiche). La latitudine si ottiene con `atan2` e non con l'arcoseno dell'eq. (2), che al polo ha derivata infinita.

**Funzioni ammesse** (punto 52 b; punto 66). Operazioni IEEE binary64 `+ − × /`, `sqrt` (correttamente arrotondata), `fmod` (esatta), e dalla libm `sin`, `cos`, `atan2`, `hypot`. Il progetto compila con `-ffp-contract=off` (nessuna contrazione in FMA). Non si usano `asin`, `acos`, `tan`, `atan`: l'arcoseno è mal condizionato al polo e le altre non servono. Le conversioni pixel ↔ cielo e lo scarto diagnostico usano `sin` e `cos` della libm (punto 52 b). La sola conversione CROTA → CD, che entra nelle card canoniche e nell'artefatto, usa `cr_sin` e `cr_cos` di CORE-MATH (`double cr_sin(double)`, `double cr_cos(double)`, correttamente arrotondate, adottate da K2a al commit `7f0987882e2412620af1da1f9dc9b909fdc88aed`; punti 101 b, 103 b, 104 a): M3.g dipende da K2a per questa sola conversione, e CORE-MATH conta come base una volta fusa K2a (punto 66). `asin`, pure adottata, non serve: la latitudine si ottiene con `atan2`, che CORE-MATH non adotta (punto 42). Costanti: `k_rad = fl(π/180) = 0.017453292519943295`, `k_deg = fl(180/π) = 57.29577951308232`.

**`sincosd(t)`**, seno e coseno di un angolo in gradi con riduzione esatta: `r = fmod(t, 360)`; se `r > 180` allora `r = r − 360`, se `r < −180` allora `r = r + 360` (esatte per il lemma di Sterbenz); poi, con `S(v) = sin(fl(v·k_rad))` e `C(v) = cos(fl(v·k_rad))`: per `|r| ≤ 45` `(S(r), C(r))`; per `45 < r ≤ 135` con `v = r − 90` `(C(v), −S(v))`; per `r > 135` con `v = r − 180` `(−S(v), −C(v))`; per `−135 ≤ r < −45` con `v = r + 90` `(−C(v), S(v))`; per `r < −135` con `v = r + 180` `(−S(v), −C(v))`. Le sottrazioni sono esatte (Sterbenz), quindi i multipli di 90° danno valori esatti (zeri con segno compresi) e l'argomento della libm resta in `[−π/4, π/4]`. **`sincosd_cr(t)`** è la stessa funzione con `S(v) = cr_sin(fl(v·k_rad))` e `C(v) = cr_cos(fl(v·k_rad))`; si usa solo per CROTA → CD (§w.3).

**Preparazione** (una volta per WCS, funzione pura): `c_j = fl(CRPIX_j − 1)`; `(s_φ, c_φ) = sincosd(lonpole)`; `(s_0, c_0) = sincosd(crval[1])`; `G_1j = fl(fl(−c_φ·CD_1j) − fl(s_φ·CD_2j))`, `G_2j = fl(fl(s_φ·CD_1j) − fl(c_φ·CD_2j))`; `K_ij = fl(k_rad·G_ij)`; `α0n = fmod(crval[0], 360)`, più `360` se negativo; `det_K = fl(fl(K_11·K_22) − fl(K_12·K_21))`; `Ki_11 = fl(K_22/det_K)`, `Ki_12 = fl(−K_12/det_K)`, `Ki_21 = fl(−K_21/det_K)`, `Ki_22 = fl(K_11/det_K)`. Con `lonpole = 180` si ha `G = CD` esattamente.

**Pixel → cielo** `pix2sky(x, y)`, `(x, y)` base 0:

1. `|x| ≤ x_max` e `|y| ≤ x_max`, finiti; altrimenti stop `wcs.pixel_domain`.
2. `d_1 = fl(x − c_1)`, `d_2 = fl(y − c_2)`.
3. `ξ' = fl(fl(K_11·d_1) + fl(K_12·d_2))`, `η' = fl(fl(K_21·d_1) + fl(K_22·d_2))`.
4. `X = fl(c_0 − fl(η'·s_0))`, `Y = ξ'`, `Z = fl(s_0 + fl(η'·c_0))`.
5. `Δ = atan2(Y, X)`, `H = hypot(X, Y)`, `δ_r = atan2(Z, H)`.
6. `α = fl(α0n + fl(Δ·k_deg))`; se `α < 0` allora `α = fl(α + 360)`, se `α ≥ 360` allora `α = fl(α − 360)`; se dopo l'arrotondamento `α = 360` allora `α = 0`.
7. `δ = fl(δ_r·k_deg)`; se `|δ| > 90` allora `δ = ±90` col segno di `δ`. La proiezione sull'intervallo non aumenta mai l'errore, perché il valore esatto vi appartiene.

**Cielo → pixel** `sky2pix(α, δ)`, risultato in base 0:

1. `α` finito, `δ` finito in `[−90, 90]`; altrimenti stop `wcs.sky_domain`.
2. `Δ_d = fmod(fl(fmod(α, 360) − α0n), 360)`; se `Δ_d > 180` allora `Δ_d − 360`, se `Δ_d < −180` allora `Δ_d + 360` (esatte).
3. `(s_Δ, c_Δ) = sincosd(Δ_d)`, `(s_δ, c_δ) = sincosd(δ)`; `P_1 = fl(c_δ·c_Δ)`, `P_2 = fl(c_δ·s_Δ)`, `P_3 = s_δ`.
4. `D = fl(fl(c_0·P_1) + fl(s_0·P_3))`; se `D ≤ 0` stop `wcs.not_projectable` (il punto sta sull'emisfero opposto al punto tangente o sul suo bordo, dove TAN diverge). `N_η = fl(fl(c_0·P_3) − fl(s_0·P_1))`, `N_ξ = P_2`.
5. `ξ' = fl(N_ξ/D)`, `η' = fl(N_η/D)`.
6. `d_1 = fl(fl(Ki_11·ξ') + fl(Ki_12·η'))`, `d_2 = fl(fl(Ki_21·ξ') + fl(Ki_22·η'))`.
7. `x = fl(d_1 + c_1)`, `y = fl(d_2 + c_2)`; non finiti o oltre `x_max`: stop `wcs.pixel_domain`.

La correttezza della 4 segue da `X·c_0 + Z·s_0 = 1` e `Z·c_0 − X·s_0 = η'` (identità di rotazione). Le conversioni esistono solo per un WCS `valid`: il tipo che le offre si costruisce solo da un esito `valid` del controllo (G8), quindi nessuna conversione parte da un WCS `invalid` o `absent`.

### w.6 Numerica

**Modello d'errore.** Aritmetica binary64 con arrotondamento al più vicino, `u = 2^-53`, `γ_n = n·u/(1 − n·u)`, nessuna contrazione; `sincosd` con errore assoluto `e_t ≤ (2u + u²)·π/4 + 2·U_libm·u` per componente (argomento con errore relativo `2u + u²`, derivata ≤ 1, errore della libm ≤ `U_libm` ulp ≤ `2·U_libm·u·|y|`). `sincosd_cr` ha errore assoluto e_cr = 2,5708 u per componente (`(2u + u²)·π/4 + u`: le funzioni di CORE-MATH sono entro 0,5 ulp). Gli errori di primo ordine si sommano termine per termine; i termini di ordine superiore sono coperti dal fattore `(1 + 2^-20)`. Ogni termine di secondo ordine ha la forma `c·t_i·t_j`, con `t_i`, `t_j` termini delle tabelle sotto: dai prodotti di fattori `(1 + ε)` con `|c| ≤ 1`; dai resti di Taylor del secondo ordine delle mappe sulla sfera unitaria (rotazioni, normalizzazione, contrazione `1/sqrt(1 + ‖q‖²)`, seno e coseno), le cui derivate seconde nelle variabili normalizzate stimiamo al più 3 in valore assoluto (stima, non dimostrata riga per riga); le coppie si sommano con `Σ c·t_i·t_j ≤ max|c|·S²`. Il risultato non dipende dalla stima: basta `max|c| ≤ 2^-20/S`, e `tools/adr10_wcs_conti.py` calcola questo limite sul massimo delle `S` del primo ordine di tutti i totali di questa sezione e di §w.7, §w.11, c_lim = 719, e fallisce se scende sotto 16. Il passaggio dal piano alla sfera usa il fatto che la gnomonica inversa contrae le distanze: uno scarto `δq` del piano tangente nel punto `q` sposta la direzione di al più `‖δq‖/sqrt(1 + ‖q‖²)`. I sottoflussi aggiungono al più qualche `2^-1074` rad in valore assoluto, trascurabili. Ogni valore in mas si arrotonda per eccesso alla terza cifra significativa; `tools/adr10_wcs_conti.py` ricalcola ogni cella di questa sezione e fallisce se una cambia.

**Costanti.** Ogni costante non derivata è un tetto dichiarato, con l'unità che lo conferma e il test con ID.

| Costante | Valore | Significato | Unità che la conferma | Test |
|---|---|---|---|---|
| U_libm | 4 ulp | tetto dell'errore di `sin`, `cos`, `atan2`, `hypot` della libm, in binary64 e in `long double`; la tabella della glibc riporta errori massimi noti (misurati, non dimostrati) e il campionamento di T-M3G-WCS-01 (e) non prova un massimo: se G8 trova un errore oltre il tetto, il gate si ferma e il contratto si riapre | G8 (registra versione della glibc e tabella pubblicata dei suoi errori massimi, che deve stare entro il tetto) | T-M3G-WCS-01 |
| U_cr | 0,5 ulp | errore di `cr_sin`, `cr_cos` di CORE-MATH (correttamente arrotondate), sola conversione CROTA → CD | K2a | T-M3K-CMA-01, T-M3K-CMA-02 |
| q_max | 1024 | soglia di `cd_condition`: κ ≤ 1024 copre ogni pixel fisico (rapporto d'aspetto e inclinazione) con tre ordini di grandezza di margine | G8 | T-M3G-WCS-01, T-M3G-WCS-03 |
| s_max | 3282 deg²/pixel² | soglia di `scale_domain`: `σ_max ≤ sqrt(3282·(1 + γ_4))` resta sotto 1 rad per pixel (somma da sinistra di quattro quadrati arrotondati); un pixel più grande di un radiante non descrive un'immagine del cielo | G8 | T-M3G-WCS-01, T-M3G-WCS-03 |
| x_max | 2^20 pixel | dominio delle coordinate pixel base 0 delle conversioni: sedici volte `max_axis_length = 65536` (`fits.hpp:34`), margine per sorgenti fuori campo | G8 | T-M3G-WCS-01 |
| a_max | 2^21 pixel | dominio della diagnostica: `abs(A_j1·p_1) + abs(A_j2·p_2) + abs(t_j) ≤ 2^21` per componente in ogni punto della griglia (§w.7) | G9 | T-M3G-WCS-02 |
| n_g | 17 | punti per asse della griglia dello scarto diagnostico (passo di 1/16 del campo, angoli compresi) | G9 | T-M3G-WCS-02 |
| d_min | 2^-1000 deg²/pixel² | soglia inferiore di `fl(abs(det))` (riga 28 di §w.4): con `k_rad² ≥ 2^-13`, `det_K` resta normale e nessun passo della preparazione va in sottoflusso; un pixel di `2^-500` gradi non descrive un'immagine del cielo | G8 | T-M3G-WCS-01 |
| w_mult | 16 | tetto dell'errore di WCSLIB 8.10 su un caso: al più `w_mult` volte il bound del prodotto sullo stesso caso (F per `pix2sky`, S per `sky2pix`), a ingressi binary64 esatti; se G8 o G9 lo smentiscono contro l'oracolo `long double`, il gate si ferma e il contratto si riapre | G8, G9 | T-M3G-WCS-01, T-M3G-WCS-02 |

Dominio numerico D: κ ≤ 1024,0000000005 (da `q ≤ q_max`, con l'errore relativo di `q` per cancellazione nel determinante), σ_max ≤ 57,2887 deg/pixel (da `s ≤ s_max`), coordinate pixel entro `x_max`, quindi Φ = σ_max·sqrt(2)·2^20 in radianti, Φ ≤ 1482728,3 rad; poli, antimeridiano, punti fino al bordo dell'emisfero (TAN su campo largo) e ogni `lonpole` compresi. Ogni WCS `valid` sta in D per costruzione (righe 28-30 di §w.4, compresa l'assenza di sottoflusso del determinante); le conversioni fermano gli ingressi fuori da `x_max`.

**Bound di `pix2sky`** (distanza angolare fra il risultato calcolato e il valore esatto delle formule di §w.5 sui dati in binary64):

| Termine | Origine | Bound |
|---|---|---|
| F1 | piano: matrice K (`ε_K = 2√2(γ_2 + e_t) + √2·γ_2`), prodotto e scarto, `(ε_K + √2·γ_2 + 2u)·κ` | 0,000947 mas |
| F2 | arrotondamento di `c_j = fl(CRPIX_j − 1)`: `abs(δc_j) ≤ u·abs(c_j) ≤ u·(abs(d_j) + abs(x_j))`; la parte in `d_j` va in F1 per la contrazione (`‖K‖‖d‖/sqrt(1 + ‖Kd‖²) ≤ κ`), anche con `abs(CRPIX)` oltre `x_max`; resta `u·σ_max·‖x‖ ≤ u·Φ` | 0,0340 mas |
| F3 | rotazione al sistema celeste: `2(γ_2 + e_t)` | 0,000000530 mas |
| F4 | `atan2` della longitudine: `2π·U_libm·u` | 0,000000576 mas |
| F5 | `atan2` e `hypot` della latitudine: `π·U_libm·u + U_libm·u` | 0,000000380 mas |
| F6 | radianti in gradi, somma con `α0n` e riduzioni: `10π·u` | 0,000000720 mas |
| F | totale, con il fattore `(1 + 2^-20)` | 0,0350 mas |

**Bound di `sky2pix`** (distanza angolare fra il punto del cielo dato e l'immagine esatta, con le formule di §w.5, del pixel calcolato; lo scarto in pixel è al più questo valore diviso per `σ_min` in radianti e moltiplicato per `1 + ‖q‖²`):

| Termine | Origine | Bound |
|---|---|---|
| S1 | differenza di longitudine e riduzione in `[−180, 180]`: `4π·u` | 0,000000288 mas |
| S2 | vettore celeste da seno e coseno: `√2(2e_t + u) + e_t` | 0,000000872 mas |
| S3 | rotazione al sistema nativo: `√2(γ_2 + √2·e_t)` | 0,000000504 mas |
| S4 | divisioni per `D`: `u` | 0,0000000229 mas |
| S5 | inversa di K e prodotto matrice-vettore: `(γ_2·κ + u) + √2·u·κ + ε_K·κ + √2·γ_2·κ` | 0,000981 mas |
| S6 | somma `x = fl(d + c)` e arrotondamento di `c_j`, con `abs(c_j) ≤ abs(x_j) + abs(d_j)` e la contrazione come in F2: `2u·Φ + u·κ` | 0,0680 mas |
| S | totale, con il fattore `(1 + 2^-20)` | 0,0690 mas |

**Determinismo.** Le conversioni e la diagnostica sono funzioni pure senza riduzioni parallele: risultati bit-identici con 1, 2, 4 worker e ogni altezza dei blocchi, sulla stessa macchina e lo stesso binario (T-M3G-DET-01 per il report). L'uguaglianza bit a bit fra CPU diverse non si dichiara per `pix2sky`, `sky2pix` e lo scarto diagnostico, che passano dalla libm, che può scegliere varianti diverse per CPU (punto 52 b; limite di §w.12). Ciò che entra in card e artefatto è identico fra CPU (punto 101 b): la sorgente `header` copia le card del riferimento parola per parola (ADR-03.b §b.20), la scrittura canonica (§w.8) scrive valori letti o convertiti con sole operazioni IEEE, la conversione da CROTA usa `sincosd_cr` con funzioni correttamente arrotondate (con `-ffp-contract=off` e la `fma` esatta che CORE-MATH chiama, T-M3K-CMA-01), e la rilettura è esatta.

### w.7 WCS dell'uscita e composizione con la registrazione

**WCS dell'uscita** (decisione 6; G9). Ogni frame ricampionato porta il WCS del frame di riferimento, mai le card WCS del proprio ingresso: il gruppo WCS di ADR-03.b §b.20 si sostituisce con quello della sorgente dichiarata dalla ricetta (punto 25: `header`, le card del riferimento; `artifact`, le card scritte dallo scrittore di `astro.wcs.v1`, §w.8), e `ASTRWCSS`/`ASTRWCSR` portano lo stato di quel WCS (§w.4): le due keyword dell'header d'ingresso, che non sono nell'elenco chiuso di ADR-03.b §b.20 e restano in `header_cards`, si tolgono e si sostituiscono insieme al gruppo WCS, altrimenti `missing_cards` (`fits_header.cpp:391`) non aggiungerebbe quelle del campo e la rilettura di controllo fermerebbe con `fits.header_inconsistent` o porterebbe lo stato dell'ingresso. Il riferimento senza WCS dà `absent`; il riferimento con un WCS non rappresentabile dà `invalid` col motivo: il resampling non si ferma per il WCS (L7), si fermano i consumatori (§w.9).

**Composizione.** La registrazione di M3.f pubblica `x_frame = T(x_ref)` in base 0 (punto 5), con `T(x) = A x + t` nei modelli P0, e con `parity = mirrored` la trasformazione è `T∘F`, `F = diag(1, −1)` (punto 88). Si pone `M = A·F` (`M_i1 = A_i1`, `M_i2 = −A_i2` col segno, esatto) quando `parity = mirrored` e `M = A` altrimenti. Il WCS composto del frame `k` sulla griglia del riferimento è `WCS_k(T(F p))` (§8.6: `WCS_out(p) = WCS_in(T_out_to_in(p))`), esatto per i modelli P0 perché la parte pixel → piano intermedio della TAN è affine:

```text
CD' = CD_k · M          c' = M⁻¹ (c_k − t)          CRPIX' = c' + 1
CRVAL' = CRVAL_k        LONPOLE' = LONPOLE_k         sistema ed equinozio di WCS_k
```

con `c_k = CRPIX_k − 1` (base 0 del progetto). Ordine normativo della forma chiusa (funzione pura di G9, con il controllo strutturale di §w.4 sul risultato): `det_M = fl(fl(M_11·M_22) − fl(M_12·M_21))`; `e_j = fl(c_kj − t_j)`; `c'_1 = fl(fl(fl(M_22·e_1) − fl(M_12·e_2))/det_M)`, `c'_2 = fl(fl(fl(M_11·e_2) − fl(M_21·e_1))/det_M)`; `CRPIX'_j = fl(c'_j + 1)`; `CD'_ij = fl(fl(CD_k,i1·M_1j) + fl(CD_k,i2·M_2j))`. Con `det_M = 0` i `c'_j` non sono finiti e il controllo strutturale dà `nonfinite:CRPIX1` (riga 18); un `M` quasi singolare dà `cd_condition` o `cd_singular` su `CD'`. Il WCS composto non si scrive mai (decisione 6).

**Scarto diagnostico** (G9). Griglia fissa sul riferimento di larghezza `W` e altezza `H`: `p_ab = ((W − 1)·a/16, (H − 1)·b/16)`, `a, b = 0…16`, 289 punti (valori esatti: prodotti interi divisi per una potenza di 2). Per ogni punto: `x_f = fl(fl(fl(M_11·p_1) + fl(M_12·p_2)) + t_1)` e analogo per la seconda componente; `s_ref = pix2sky_ref(p)`, `s_k = pix2sky_k(x_f)`; versori `v = (c_δ c_α, c_δ s_α, s_δ)` con `sincosd`; distanza `atan2(‖v×w‖, v·w)` (prodotti e somme da sinistra, norma con `sqrt`), ben condizionata anche per angoli piccoli; in mas con `fl(dist·fl(180/π·3 600 000))`. Lo scarto è il massimo sui 289 punti, con il punto che lo realizza. Si calcola senza la forma chiusa, così l'inversa di `M` non entra nella misura. Nessuna soglia, nessuna invalidazione, nessun rifit (decisione 5).

Non si calcola, e il report porta il motivo al posto del valore: WCS del riferimento o del frame non `valid` (`reference_wcs_invalid`, `reference_wcs_absent`, `frame_wcs_invalid`, `frame_wcs_absent`); tipi celesti, `radesys` o equinozio diversi fra i due (`frame_mismatch`: la distanza fra sistemi diversi non ha senso senza una conversione, fuori da P0); un punto della griglia fuori da `a_max` o un `x_f` fuori da `x_max` (`diagnostic_domain`). La diagnostica non ferma mai il resampling.

**Parità.** `parity_consistent = (sign det(CD_k)·sign det(M) == sign det(CD_ref))`. Per `det(CD)` il segno calcolato come in §w.4 è esatto: con κ ≤ q_max l'errore relativo del determinante resta sotto `γ_2·q_max`. `M` non ha soglia di condizionamento: il segno di `det_M` vale solo se `abs(det_M) > γ_2·(abs(fl(M_11·M_22)) + abs(fl(M_12·M_21)))`, altrimenti `parity_consistent` non si calcola e il report porta il motivo `parity_indeterminate`. Un valore `false` indica una parità della registrazione incoerente con i due WCS; è diagnostica nel report, come lo scarto.

**Bound dello scarto** (valore calcolato contro il valore esatto della definizione, nel dominio D e con `a_max`):

| Termine | Origine | Bound |
|---|---|---|
| M1 | pixel del riferimento in cielo (F) | 0,0350 mas |
| M2 | pixel del frame in cielo (F con il massimo fra `x_c` e `a_c`, limitato da `x_max`) | 0,0350 mas |
| M3 | `T(F p)` in virgola mobile: `γ_3·√2·a_max·σ_max` | 0,204 mas |
| M4 | distanza fra i versori e conversione in mas | 0,00000264 mas |
| M | totale, con il fattore `(1 + 2^-20)` | 0,274 mas |

**Campi del report** (il contenitore `astro.resample_report.v1` è di G11; qui il contenuto del blocco WCS): `wcs_output` con `status`, `reason` (solo per `invalid`), `source` (`header` o `artifact`), identità del frame di riferimento; per ogni frame `wcs_diagnostic` con `max_separation_mas` e `argmax_pixel` oppure `not_computed` col motivo, `grid = 17x17`, `parity_consistent`, `geometry_uncertainty = not_propagated` (la covarianza della trasformazione non entra nello scarto).

### w.8 Scrittura canonica e artefatto `astro.wcs.v1`

**Card canoniche** (G8; sorgente `artifact` del resampling, WCS costruito da `CRVAL`, `CRPIX`, CD). Ordine fisso: `CTYPE1`, `CTYPE2` (longitudine poi latitudine, `<tipo>-TAN` nella forma 4-3), `CUNIT1 = 'deg'`, `CUNIT2 = 'deg'`, `CRPIX1`, `CRPIX2` (base 1), `CRVAL1`, `CRVAL2`, `CD1_1`, `CD1_2`, `CD2_1`, `CD2_2` (tutti, zeri compresi: nessun default, Paper I §2.4), `LONPOLE` (sempre esplicita), `RADESYS` ed `EQUINOX` dove si applicano (§w.3; `EQUINOX` solo con `FK4`, `FK4-NO-E`, `FK5`), poi `ASTRWCSS` e, per `invalid`, `ASTRWCSR`. Reali con `format_card` (`%.17G`, `fits_header.cpp:135`), stringhe con `format_card` per stringhe: la rilettura con `strtod` restituisce lo stesso binary64. Non si scrivono `WCSAXES` (il default di Paper I §2.2 è corretto anche per le immagini `rgb` con `CTYPE3`), `CDELTi`, `PCi_j`, `CROTAi`, `LATPOLE`, `RADECSYS`, `EPOCH`. Un WCS `invalid` scrive le card da cui il controllo ha ricavato il motivo, così il ricalcolo alla rilettura dà lo stesso motivo (invariante di §w.4; punto 104 c): per un WCS letto da un header, tutte le card del gruppo WCS (forma primaria e alternative) e ogni card `CONTINUE` che segue una card del gruppo WCS, così come lette, nell'ordine dell'header, che bastano a ricalcolare ogni motivo delle righe 1-30 di §w.4; per un WCS costruito dai campi, le card canoniche dei campi; un campo non finito non ha card (FITS 4.0 §4.2.4), e lo scrittore si ferma con `wcs.artifact_nonfinite`. Un WCS `absent` non scrive card WCS, solo lo stato.

**Artefatto `astro.wcs.v1`** (punto 46; decisioni 6, 25). JSON canonico (RFC 8785, come ADR-05) letto col formato d'ingresso `json` dell'unità E4j di M3.e; `input_formats()` non cambia. Campi, insieme chiuso (un campo in più o mancante è un errore di formato):

| Campo | Contenuto |
|---|---|
| `format` | `"astro.wcs.v1"` |
| `wcs_status` | `"valid"` oppure `"invalid"` (un'immagine senza WCS non ha artefatto) |
| `wcs_status_reason` | presente se e solo se `invalid`: motivo di §w.4 |
| `cards` | sempre presente: array delle immagini di card di 80 caratteri ASCII (senza `ASTRWCSS`/`ASTRWCSR`); per `valid` le card canoniche di sopra, nell'ordine fisso e nel formato di `format_card` (`CRPIX` in base 1); per `invalid` le card scritte secondo il paragrafo precedente |
| `image` | `naxis1`, `naxis2` (interi), `identity` = `{"kind": <k>, "value": <v>}` con `<k>` uguale a `"light_sha256"` oppure `"node_key"` e `<v>` di 64 cifre esadecimali minuscole |

Le immagini di card portano i reali con `%.17G`, che `strtod` rilegge nello stesso binary64, quindi scrittura e rilettura sono esatte; `−0` è già `+0` nella forma canonica. Le sorgenti dei default (`lonpole_source` e affini) non stanno nell'artefatto: le card canoniche sono sempre esplicite e un WCS riletto ha sorgenti `header`; le sorgenti d'origine restano nel report del nodo che ha scritto l'artefatto. Covarianza e residui del solver non stanno qui ma in `astro.solve.v1` di M3.p (punto 46). Lo scrittore è unico (G8): M3.p lo chiama in PU8, non ne scrive uno proprio. Il lettore (G8; usato da G11 con `wcs_reference_source = artifact` e da M3.q in QS1) verifica il formato, ricostruisce il WCS dalle `cards` con §w.3 e §w.4 e confronta stato e motivo ricalcolati con `wcs_status` e `wcs_status_reason`: diversi → stop `wcs.artifact_status`. Per `valid` le `cards` devono essere esattamente le card canoniche del WCS ricostruito, byte per byte (una card mancante, in più, fuori ordine o in un altro formato: `wcs.artifact_format`); per `invalid` si accetta l'insieme scritto, perché il motivo si ricalcola da quelle card. Lo stato scritto nell'artefatto viene sempre dal controllo di §w.4 sulle card, mai da `ASTRWCSS`: `status_mismatch` (riga 31) non entra mai in un artefatto. Un artefatto `invalid` arriva così, ricalcolato, al passo 3 di §w.9 (`gwcs.invalid`). La coerenza con l'immagine a cui si applica (identità e geometria) la verifica G-WCS (§w.9).

### w.9 Controllo G-WCS

Funzione pura di G9 che ogni consumatore chiama prima di qualsiasi calcolo che usa il WCS (in M3.g un consumatore di prova nei test; M3.p, M3.q; F-POST-05.a.1 con P-IMPORT `requires_when G-WCS`). Ingressi: l'immagine (card e `wcs_status`) oppure l'artefatto con l'immagine a cui si applica, e l'insieme dei sistemi celesti che il consumatore accetta, argomento obbligatorio senza default (punto 101 a): terne `(tipo celeste, radesys, equinozio)`, con `radesys` ed equinozio assenti per i sistemi fissi (`GLON`/`GLAT`, `SLON`/`SLAT`) e l'equinozio assente per `ICRS` e `GAPPT` (punto 104 b). Passi, nell'ordine:

1. ricalcolo dello stato dalle card (§w.3, §w.4), o dall'artefatto (§w.8);
2. confronto con il campo letto (regola di fiducia, §w.4): diverso → `gwcs.status_mismatch`;
3. stato `absent` → `gwcs.absent`; `invalid` → `gwcs.invalid` col motivo nel contesto;
4. artefatto: identità diversa da quella dell'immagine → `gwcs.artifact_identity`; `naxis1`, `naxis2` diversi da `NAXIS1`, `NAXIS2` dell'immagine (il «WCS fuori dalla geometria» dell'artefatto) → `gwcs.artifact_geometry`;
5. terna `(tipo celeste, radesys, equinozio)` del WCS fuori dall'insieme dichiarato dal consumatore → `gwcs.frame_unsupported` (un FK5 con equinozio 1950 non passa a chi accetta FK5 con equinozio 2000); nessuna conversione fra sistemi (punto 101 c);
6. altrimenti il WCS valido, già costruito, passa al consumatore.

Ogni stop avviene prima del calcolo del consumatore (contatore del `fault_injector` a zero) e non ha alternative: nessun WCS sostitutivo, nessun rifit, nessuna lettura di card diverse.

### w.10 Stop

| Stop | Categoria | Dove | Unità | Test |
|---|---|---|---|---|
| `wcs.pixel_domain` | `invalid_input` | §w.5, `pix2sky` passo 1, `sky2pix` passo 7 | G8 | T-M3G-WCS-01 |
| `wcs.sky_domain` | `invalid_input` | §w.5, `sky2pix` passo 1 | G8 | T-M3G-WCS-01 |
| `wcs.not_projectable` | `invalid_input` | §w.5, `sky2pix` passo 4 | G8 | T-M3G-WCS-01 |
| `wcs.artifact_format` | `schema` | §w.8, lettore di `astro.wcs.v1` | G8 | T-M3G-WCS-01, T-M3G-WCS-04 |
| `wcs.artifact_version` | `unsupported` | §w.8, `format` diverso da `astro.wcs.v1` | G8 | T-M3G-WCS-01 |
| `wcs.artifact_status` | `invalid_input` | §w.8, stato o motivo ricalcolati diversi da `wcs_status`, `wcs_status_reason` | G8 | T-M3G-WCS-01 |
| `wcs.artifact_nonfinite` | `invalid_input` | §w.8, WCS `invalid` costruito dai campi con un campo non finito: nessuna card lo rappresenta | G8 | T-M3G-WCS-01 |
| `gwcs.status_mismatch` | `invalid_input` | §w.9 passo 2 | G9 | T-M3G-WCS-03 |
| `gwcs.absent` | `metadata_missing` | §w.9 passo 3 | G9 | T-M3G-WCS-03 |
| `gwcs.invalid` | `invalid_input` | §w.9 passo 3 | G9 | T-M3G-WCS-03 |
| `gwcs.artifact_identity` | `incompatible` | §w.9 passo 4 | G9 | T-M3G-WCS-03 |
| `gwcs.artifact_geometry` | `incompatible` | §w.9 passo 4 | G9 | T-M3G-WCS-03 |
| `gwcs.frame_unsupported` | `unsupported` | §w.9 passo 5 | G9 | T-M3G-WCS-03 |

Ogni stop porta codice, categoria e contesto (keyword, valore, motivo, identità attese e trovate) secondo ADR-05. Gli stop `fits.wcs_status` e `fits.wcs_status_reason` sono di ADR-03.b §b.20. Gli stati `invalid` di §w.4 non sono stop: sono un esito, scritto e riletto. G11 usa gli stop `gwcs.*` per `wcs_reference_source = artifact` (casi di T-M3G-STOP-01). Questa tabella è la fonte dei codici `gwcs.*` e `wcs.artifact_*`: C-06 (G1) li riprende senza ridefinirli (punto 101 d).

### w.11 Test

Classi di ADR-09.b: B per card, stati, motivi, artefatto, stop; E per le conversioni e la composizione contro un oracolo con arrotondamento; zero di tolleranza contro gli oracoli razionali esatti. Oracoli:

- **razionale esatto**: le sequenze di sole operazioni IEEE di §w.5 e §w.7 (`c_j`, `G` e `K` con `lonpole = 180`, conversione PC → CD, forma chiusa della composizione) si ricalcolano nel test con aritmetica razionale e un arrotondamento corretto a binary64 per operazione, nell'ordine normativo: uguaglianza bit a bit;
- **`long double`**: le formule di Paper II scritte nel test per la via `(φ, θ)` (eq. 54-55 e `x = R_θ sin φ`, `y = −R_θ cos φ` invertite con `arg`, poi eq. 2 per la longitudine ed eq. 6 per la latitudine come `arg(hypot, Z)`), con la conversione a base 1 scritta nel test e la distanza al risultato del prodotto calcolata in `long double`; bound dell'oracolo nella tabella sotto;
- **WCSLIB 8.10**: solo nel codice di test (G3b), con `third_party::verify_once()` prima della prima chiamata; il suo errore su un caso, a ingressi binary64 esatti, è al più `w_mult` volte il bound del prodotto sullo stesso caso, tetto confermato contro l'oracolo in `long double` (TOL-W-LD). Nello scarto diagnostico WCSLIB valuta `WCS_ref` in `p` e `WCS_k` in `T(F p)` (calcolato nel test in `long double` e arrotondato a binary64), mai la forma chiusa, il cui arrotondamento non è nella tolleranza. I pixel di prova sono razionali diadici con al più 30 bit frazionari e `|x| ≤ x_max`, così `x + 1` passato a WCSLIB è esatto.

Valori di confronto per il gate: G8 e G9 registrano in `docs/evidence/M3g-G8.md` e `docs/evidence/M3g-G9.md`, con `tools/evidence.py`, la versione di WCSLIB (8.10, SHA-256 dell'archivio da `third_party/wcslib/SHA256SUMS`), la versione della glibc con la sua tabella pubblicata degli errori massimi e, per ogni confronto della tabella sotto, lo scarto massimo misurato accanto alla tolleranza.

**Bound dell'oracolo in `long double`** (stessi termini di F con `u = 2^-64`, più la via `(φ, θ)` e la distanza). È una stima prudente, non un'analisi riga per riga della via `(φ, θ)`: ha la stessa struttura di operazioni del prodotto con un'unità di arrotondamento `2^11` volte più piccola; `tools/adr10_wcs_conti.py` controlla che resti sotto F/100 in ogni classe di casi, così un suo errore anche di un fattore 10 non cambia nessuna tolleranza alla terza cifra:

| Termine | Origine | Bound |
|---|---|---|
| LF1 | piano | 0,000000463 mas |
| LF2 | conversione a base 1 | 0,0000166 mas |
| LF3 | rotazione | 0,000000000259 mas |
| LF4 | `atan2` della longitudine | 0,000000000282 mas |
| LF5 | `atan2` e `hypot` della latitudine | 0,000000000186 mas |
| LF6 | conversioni e riduzioni | 0,000000000352 mas |
| LV | via `(φ, θ)`: `atan2` di `φ` e `θ`, seno e coseno di `θ` e di `φ − φ_p` | 0,000000000965 mas |
| LD2 | distanza in `long double` | 0,00000000122 mas |
| LD | totale, con il fattore `(1 + 2^-20)` | 0,0000171 mas |

**Tolleranze derivate, per caso** (punto 104 h). Ogni test di classe E calcola la tolleranza del proprio caso, prima della misura, con le formule di questa sezione e di §w.6 (funzioni `bounds`, `forward_terms`, `inverse_terms`, `metric_terms`, `oracle_ld_terms` di `tools/adr10_wcs_conti.py`, ricodificate nel test), valutate sui parametri del caso: `σ_max = sqrt(s·(1 + γ_4))` con `s` del caso, κ maggiorato da `q` del caso, `Φ = σ_max·sqrt(2)·x_c` con `x_c` il massimo di `abs(x_j)` sui punti del caso (per il termine M2 dello scarto e per l'arrotondamento di `T(F p)` in TOL-M-W si usa il massimo fra `x_c` e `a_c`, limitato da `x_max`, perché i pixel del frame arrivano ad `a_c`), `a_c` il massimo di `abs(A_j1·p_1) + abs(A_j2·p_2) + abs(t_j)`. Composizione: TOL-LD-F = F + LD; TOL-LD-S = S + LD; TOL-W-F = F + w_mult·F; TOL-W-S = S + w_mult·S; TOL-W-LD = w_mult·F + LD (conferma del tetto di WCSLIB); TOL-M-LD = M + LD + LD_f + `γ_3(2^-64)·√2·a_c·σ_max` (`T(F p)` dell'oracolo); TOL-M-W = M + w_mult·F + w_mult·F_f + `u·Φ_f` (arrotondamento a binary64 di `T(F p)` passato a WCSLIB); `F_f`, `LD_f`, `Φ_f` sono calcolati con il massimo fra `x_c` e `a_c`. Il test ricalcola anche le righe di questa tabella e verifica di ritrovarle: la sua implementazione delle formule coincide con lo script. Il sup sul dominio D (riga C-SUP) resta il bound del contratto, non la tolleranza dei casi.

| Classe | σ_max per asse (deg/pixel) | q | x_c | a_c | TOL-LD-F | TOL-LD-S | TOL-W-F | TOL-W-S | TOL-W-LD | TOL-M-LD | TOL-M-W |
|---|---|---|---|---|---|---|---|---|---|---|---|
| C-PUB | 6,688889E-05 | 2 | 1030 | 2048 | 0,00000406 mas | 0,00000368 mas | 0,0000690 mas | 0,0000624 mas | 0,0000649 mas | 0,0000108 mas | 0,000141 mas |
| C-WIDE | 0,05 | 2 | 8192 | 16384 | 0,00000439 mas | 0,00000433 mas | 0,0000745 mas | 0,0000735 mas | 0,0000702 mas | 0,0000138 mas | 0,000160 mas |
| C-ANISO | 0,001 e 1E-06 | 1000,001 | 4096 | 8192 | 0,000928 mas | 0,000983 mas | 0,0158 mas | 0,0167 mas | 0,0149 mas | 0,00186 mas | 0,0316 mas |
| C-SUP | 57,2887 | 1024 | 2^20 | 2^21 | 0,0350 mas | 0,0690 mas | 0,594 mas | 1,18 mas | 0,559 mas | 0,274 mas | 1,43 mas |

C-PUB è il campo dei light di PUB-REG-01 (CD diagonale); C-WIDE un campo largo isotropo; C-ANISO il pixel più anisotropo ammesso; C-SUP il dominio D intero. Su C-PUB un `CRPIX` o una `K` in `float` (circa 0,003-0,007 mas) e l'arcoseno a un pixel dal polo (circa 0,02 mas) superano la tolleranza di più di due ordini di grandezza.

Uno scarto di un pixel su un campo reale (0,2408 arcsec per pixel su PUB-REG-01, cioè 240,8 mas) supera ogni tolleranza, anche quella di C-SUP, di due ordini di grandezza: una conversione a base 1 mancante o doppia fallisce sempre.

**Domini dei casi.** Griglie con punti mai sul bordo esatto di un dominio: latitudine del punto tangente in {−90, −89,9999, −64,903871, 0, 30, 89,9999, 90} (±90 sono valori ammessi e ramo di `LONPOLE` di default, non bordi di tolleranza); punti fino a 89° dal punto tangente (TAN su campo largo) e non projettabili a 90,5° e oltre; antimeridiano (`α0 = 359,9` con punti oltre 0); `lonpole` in {180 di default, 0 di default a `δ0 = 90`, 37,5 esplicita}; parità `det(CD) < 0` e `> 0`; κ in {1, 4, 1000} e il caso `invalid` a 1100; `s` a 3000 e il caso `invalid` a 3500; pixel fino a `0,9·x_max` e lo stop a `1,1·x_max`; `fl(abs(det))` a `2^-990` e il caso `invalid` a `2^-1010`; seed nessuno (griglie deterministiche).

| Test | Unità | Regole | Casi e criteri |
|---|---|---|---|
| T-M3G-WCS-01 | G8 | §w.2, §w.3, §w.4, §w.5, §w.6, §w.8, §w.10 | (a) Lettura: forme CD, PC+CDELT, CROTA2 (ρ multiplo di 90 con CD esatto, oracolo razionale; ρ = 30 contro il valore correttamente arrotondato di `CDELT·sin ρ` e `CDELT·cos ρ`, entro `abs(CDELT)·(e_cr + u) + u·abs(CD_rif)`, dove `u·abs(CD_rif)` è l'arrotondamento del riferimento; stessi bit con e senza FMA hardware), assi trasposti (CROTA con assi trasposti → `crota_transposed`), `CD` con `CDELT` (in `ignored_keywords`) e `RADECSYS` come nei light di PUB-REG-01 (header reale del record, CD uguale bit per bit alle card, `−0` di `CD2_1` portato a `+0`); `RADESYS` e `RADECSYS` uguali e diversi; `EPOCH` con `EQUINOX`, con `RADESYS` esplicito (equinozio da `EPOCH`, sorgente `EPOCH`) e da sola senza `RADESYS`/`RADECSYS` (→ `radesys_indeterminate`); default di `RADESYS`, equinozio e `LONPOLE` con la sorgente; keyword di sistema non applicabili in `ignored_keywords` (`EQUINOX` con `ICRS`, `RADESYS` con `GLON`/`GLAT`) e `FK4-NO-E` con `ELON`/`ELAT` → `radesys:RADESYS`; header TAN con le sole card di Paper IV (`CPDIS1`, `D2IMDIS1`) → `distortion:<KEY>`; header TAN con più card `DP1` a valore record e nessun'altra card di Paper IV → `distortion:DP1`, non `duplicate:DP1`; `EPOCH` sola con `GLON`/`GLAT` → in `ignored_keywords`, nessun `radesys_indeterminate`; `CTYPE3` celeste su un'immagine con `CTYPE1`/`CTYPE2` assenti → `celestial_axes`, non `absent`; motivo con più keyword in errore nella stessa riga → la prima nell'ordine dell'header; ogni motivo di §w.4 con un header che fa fallire solo quella riga, nell'ordine (due difetti insieme danno il primo); calibrazioni di PUB-REG-01 → `not_celestial`; WCS assente. (b) `ASTRWCSS`/`ASTRWCSR` scritte e rilette (valore ignoto `fits.wcs_status`, motivo mancante o in più `fits.wcs_status_reason`), invariante dello scrittore (§w.4). (c) Card canoniche e artefatto `astro.wcs.v1` scritti e riletti identici, `valid` e `invalid` (l'artefatto `invalid` porta le card del gruppo WCS e le `CONTINUE` come lette e il lettore ricalcola lo stesso motivo, compresi `keyword_type:CTYPE1` da una stringa che prosegue su `CONTINUE` e `celestial_alternate_only` con la sola forma alternativa celeste); artefatto malformato, con campi o card in più o in meno, card fuori ordine o in un altro formato, versione ignota, stato o motivo incoerenti → stop di §w.10; WCS `invalid` costruito con un campo non finito → `wcs.artifact_nonfinite`; un pixel base 0 noto va nelle stesse coordinate celesti dalle card e dall'artefatto (fallisce se la conversione a base 1 manca o è doppia nel percorso dell'artefatto; un difetto dentro `pix2sky` lo coglie (d)). (d) Conversioni: `sky2pix(α0, δ0) = (c_1, c_2)` bit per bit con `CRVAL1` in `[0, 360)` (oracolo razionale: `α0n = CRVAL1`, `Δ_d = 0`, `D` > 0, `N_η = 0` esatto); `pix2sky(c_1, c_2)` con `δ0 = 0` dà `(α0n, 0)` bit per bit; griglie di D contro l'oracolo `long double` (TOL-LD-F, TOL-LD-S) e contro WCSLIB (TOL-W-F, TOL-W-S), tolleranze calcolate per caso; per `sky2pix` la metrica è la distanza angolare fra il punto del cielo dato e l'immagine, calcolata dall'oracolo, del pixel restituito dal prodotto; WCSLIB contro `long double` (TOL-W-LD, conferma di `w_mult`); stop di dominio e `not_projectable`. (e) Tetto `U_libm`: `sin`, `cos`, `atan2`, `hypot` in binary64 su 2^20 argomenti deterministici del loro intervallo d'uso, contro le versioni `long double`, entro `U_libm` ulp meno l'errore della versione `long double`; versione della glibc e tabella pubblicata registrate. (f) Costruzione da `CRVAL`, `CRPIX`, CD: CD singolare o con `fl(abs(det)) < d_min`, κ e scala oltre soglia → `invalid` col motivo; `NaN` o infinito in ciascuno di `CRVAL1`, `CRVAL2`, `CRPIX1`, `CRPIX2`, degli elementi di CD, di `LONPOLE` → `nonfinite:<KEY>`, e nessuna conversione parte (il tipo che converte non esiste); `fl(CDELT·PC)` che trabocca → `nonfinite:CD1_1`. (g) Card dipendenti dalla geometria: casi di ADR-03.b §b.20 (unità G8, criterio di `plans/M3g.md` §7), compreso un frame d'ingresso con `CPDIS1`, `DP1` e `D2IMDIS1` le cui card non restano nell'uscita accanto al WCS del riferimento (punto 107). Classe E per (d), B per il resto |
| T-M3G-WCS-02 | G9 | §w.7 | Uscita con il WCS del riferimento per ogni frame della pila, identica (`same_wcs` e card bit per bit). Forma chiusa della composizione contro l'oracolo razionale, bit per bit, per traslazione, similitudine e affine, con `parity = direct` e `mirrored`. Scarto diagnostico su 289 punti contro l'oracolo `long double` (TOL-M-LD) e contro WCSLIB su `WCS_ref` in `p` e `WCS_k` in `T(F p)` (TOL-M-W), tolleranze per caso; scarto 0 esatto per il frame di riferimento (identità) e per una traslazione intera con `CRPIX_k = CRPIX_ref + t`; una sorgente a coordinate pixel base 0 note va nelle coordinate celesti attese e il caso fallisce se la conversione base 0 → base 1 manca o è applicata due volte; direzione inversa (`T⁻¹` al posto di `T`) e riflessione omessa o doppia rilevate da uno scarto oltre la tolleranza su una trasformazione asimmetrica; `parity_consistent` falso con la parità sbagliata e `parity_indeterminate` con `M` quasi singolare; forma chiusa con `det_M = 0` → `nonfinite:CRPIX1`; motivi di `not_computed` di §w.7; campi del blocco WCS del report. Con sorgente `header` e un frame di riferimento che porta `ASTRWCSS` incoerente con le sue card (per esempio `valid` su card SIP): uscita `invalid`/`status_mismatch` con le card del riferimento, e alla rilettura il consumatore di prova si ferma con `gwcs.status_mismatch`; con sorgente `artifact` e un frame di riferimento `absent` nell'header, uscita con lo stato dell'artefatto, senza `status_mismatch`. Classe E (scarto), B (stato, motivi, card) |
| T-M3G-WCS-03 | G9 | §w.4, §w.9, §w.10 | Controllo G-WCS: `valid` passa; `invalid` (SIP, TPV, proiezione non TAN, `cd_condition`, `scale_domain`, anche da un artefatto `invalid` riletto, che raggiunge `gwcs.invalid`), `absent`, stato letto diverso dal ricalcolo, importato strutturalmente errato, WCS fuori dalla geometria (asse celeste su un indice oltre `NAXIS`, `WCSAXES` incoerente, artefatto con `naxis1`/`naxis2` o identità diversi), terna di sistema non dichiarata dal consumatore (un FK5 con equinozio 1950 verso un consumatore che accetta solo FK5 con equinozio 2000; un ICRS verso chi accetta solo FK5) → stop di §w.10 prima del calcolo del consumatore di prova (`fault_injector` a zero). Classe B |
| T-M3G-WCS-04 | G8 | §w.3, §w.8 | Fuzz breve del parser delle card WCS e del lettore di `astro.wcs.v1` sotto ASan/UBSan (NFR-SEC-04): nessun crash, ogni ingresso dà uno stato di §w.4 o uno stop di §w.10. Classe B |

### w.12 Limiti dichiarati e rinvii

| Limite | Regola in P0 | Dove si supera | ID |
|---|---|---|---|
| SIP, TPV, TNX, ZPX, card di distorsione di Paper IV e ogni distorsione; parametri `PVi_m` | `invalid` col motivo (§w.4) | M6.a | F-REG-04.b, F-REG-05 |
| Proiezioni diverse da TAN | `invalid`, `projection:<codice>` | M6.a | F-REG-04.b |
| Rifit del WCS oltre tolleranza | non raggiungibile in P0 (decisione 5) | M6.a | F-REG-05 |
| Descrizioni alternative `A`…`Z` | non lette; se solo un'alternativa è celeste, `celestial_alternate_only` | nessuno: in P0 nessun consumatore le chiede | limite dichiarato senza ID (punto 101 c) |
| Sistemi planetari `yzLN`/`yzLT` | `invalid`, `celestial_type` | nessuno | limite dichiarato senza ID (punto 101 c) |
| Conversione fra sistemi celesti (FK4, FK5, ICRS, galattico) | nessuna: il consumatore dichiara le terne che accetta e fuori dall'insieme si ferma (§w.9) | la decide il contratto di M3.q, consumatore (punto 101 c) | F-POST-05.a.1 |
| `EPOCH` sola senza `RADESYS`/`RADECSYS` | `invalid`, `radesys_indeterminate`: la fonte non determina il sistema (punto 104 f); il WCS risolto da M3.p non ne dipende | nessuno | limite dichiarato |
| `GAPPT` | ammesso come sistema dichiarato, ma l'epoca dell'equatore e dell'equinozio è il tempo d'osservazione (Paper II §3.1), che né il tipo né l'artefatto né `same_wcs` portano: due WCS `GAPPT` di epoche diverse risultano lo stesso sistema; il consumatore che non lo accetta lo esclude dalle sue terne (§w.9) | nessuno | limite dichiarato |
| Validazione del WCS su stelle e catalogo | fuori da G-WCS strutturale | M3.p, M3.q | F-REG-04.a (T-AST-ASSIST01), C-16 |
| Bit-identità fra CPU diverse di `pix2sky`, `sky2pix` e scarto diagnostico, calcolati con la libm | non dichiarata (§w.6; punto 52 b); card e artefatto sono identici fra CPU (punto 101 b) | da rivalutare se un consumatore la richiede | nessun ID |
| Card strumentali fuori dall'elenco chiuso | passano invariate | ADR-03.b §b.20 | ADR-03.b |
| Elenco delle card di distorsione di Paper IV (§w.3; ADR-03.b §b.20) | ricavato dall'uso corrente (HST) e dalla lista del revisore, non dalla lettura del testo della bozza di Paper IV: una card di quella bozza fuori elenco non è riconosciuta | nessuno | limite dichiarato (punto 107) |

### w.13 Cosa cambia nel codice

- `src/core/fits_header.cpp`: `is_interpreted` (riga 298) e `interpret_header` (riga 317) riconoscono `ASTRCONS`, `ASTRWCSS`, `ASTRWCSR` (ADR-03.b §b.20, G8); le card WCS restano non interpretate, quindi `uninterpreted_keywords` non cambia per i file con WCS. `missing_cards` (riga 391) aggiunge `ASTRWCSS`/`ASTRWCSR` dal campo. Il lettore WCS non usa `card_index::find` (riga 58: duplicato → stop della lettura), ma una propria passata su `parse_card` che registra i duplicati come motivo (§w.3).
- `src/core/fits_scan.cpp`: `try_real` (riga 100) accetta i numeri esadecimali di `strtod`; il lettore WCS verifica la grammatica dei reali FITS prima di convertirli (§w.3). `keyword_field` (riga 35) dà chiave `HIERARCH` alle card `HIERARCH ESO …`, che non toccano il gruppo WCS.
- Nuovi `src/core/include/astro/wcs.hpp`, `src/core/wcs.cpp` (G8: tipo, lettura, controllo, conversioni, card canoniche, artefatto; G9: composizione, scarto, G-WCS). `sincosd_cr` chiama `cr_sin` e `cr_cos` di `third_party/core-math/` (dipendenza di G8 da K2a). Il prodotto non chiama WCSLIB; `third_party::verify_once()` non entra nel percorso del WCS.
- Impatto da verificare prima del codice (G8, `plans/M3g.md`): `codegraph impact interpret_header is_interpreted equivalent_content`, con i test che elenca rilanciati.

## Parte colore (da scrivere prima di C-09, M3.k)

Non scritta. La scrive l'unità di M3.k che precede C-09, con la sua review (L6 = A, punto 76; forma del file decisa con L14 di M3.k). ADR-10.w non anticipa decisioni sul colore: un WCS `valid` è una condizione di coordinate, non un certificato di colore (piano attivo §20.1, ADR-10).

## Maschere (sezione di M3.j, J0)

Registro: ADR-10 (piano attivo, tabella degli ADR, riga 2571: «propagare maschere … non confondere alpha e maschera»). Scritta da M3.j in J0 (punto 29); M3.g e M3.k vi rimandano. Regole di dettaglio in [C-11](C-11-maschere.md) e [ADR-03.b](ADR-03-pixel-maschere.md) §b.5, §b.7, §b.12; qui solo la propagazione e le distinzioni, senza ripeterle.

### m.1 Quattro grandezze distinte

| Grandezza | Tipo | Dove viaggia | Contratto |
|---|---|---|---|
| Invalidità | `invalid_mask`, bit per pixel e piano | con l'immagine del nodo padre (ADR-05.a: «la maschera viaggia con l'immagine del nodo padre») | ADR-03.a, ADR-03.b §b.6 |
| Coverage | `coverage_plane`, frazione geometrica | con l'immagine | ADR-03.b §b.5, C-06 |
| Maschera fotografica | `edit_mask`, f32 in `[0, 1]`, un piano | mai dentro `image`: nodo maschera separato, citato dal consumatore con `mask_ref` nell'ingresso `mask` | C-11 |
| Alpha | derivato per l'export | solo nell'export | ADR-03.b §b.12, C-10.b |

Regola: nessuna conversione fra le quattro (T-M3A-TYP-09); l'alpha non si ricava da invalidità, coverage o maschera senza una regola dichiarata in C-10.b.

### m.2 Propagazione

- Regola: invalidità e coverage le scrive ogni operatore per la propria uscita secondo il proprio contratto (il resampling di C-06 le trasforma; la pila di C-07 le combina); nessun operatore le prende da una maschera fotografica.
- Regola: la maschera fotografica entra in un consumatore solo come ingresso nominato `mask`, quindi nella chiave del consumatore: un cambio della maschera rinnova il consumatore e i suoi discendenti, non gli antenati (§7.12 invarianti 1, 2; T-M3J-NODE-01).
- Regola: l'invalidità prevale sulla maschera fotografica: un pixel invalido resta invalido qualunque sia la maschera, uno 0 della maschera non rende invalido un pixel (C-11 §7, §11; T-M3J-APPLY-01).
- Regola: nessun operatore di P0 dopo lo stack cambia la geometria, quindi la maschera si usa sulla griglia dell'immagine con cui è stata costruita, trasformazione `identity`; ogni altra trasformazione è uno stop (`mask.transform_unsupported`, C-11 §8.5). La trasformazione `T_out_to_in` di M3.g non si usa in P0. Un operatore futuro che cambia la geometria dopo lo stack porta nel proprio contratto la trasformazione della maschera.
- Regola: una maschera stellare costruita sulla lista di un light si usa solo con quel light (L12, punto 29).

### m.3 WCS e colore

- Regola: la maschera non ha WCS e non porta keyword WCS; la sua geometria è la griglia dei pixel dell'immagine sorgente, verificata con `check_edit_mask`. Un WCS `valid` dell'immagine non dice nulla della maschera (ADR-10.w).
- Regola: la maschera è un solo piano applicato a tutti i piani (ADR-03.b §b.7); non è un'operazione di colore. Il generatore di luminanza usa la luminanza di C-09 (parte colore di ADR-10) senza ridefinirne i pesi.

### m.4 Lineage

Regola: la lineage di una maschera è la sua catena di nodi nel DAG (C-11 §8.2, `mask_info`); il predicato delle sorgenti condivise di C-11 §11.2 dice se la maschera dipende dagli stessi dati di un'immagine, e un consumatore che lo trova vero dichiara `variance.fixed_weight_approximation`. G-MASK (T-M3J-GMASK-01) verifica trasporto, lineage, riapertura e undo.

### m.5 Test

T-M3J-APPLY-01 (precedenza dell'invalidità, varianza della fusione), T-M3J-GMASK-01 (trasporto e lineage), T-M3A-TYP-09 (tipi distinti).

## Alpha

Rinvio ad ADR-03.b §b.5 e §b.12: alpha derivato per l'export, distinto dalla maschera. ADR-10 non lo riscrive.
