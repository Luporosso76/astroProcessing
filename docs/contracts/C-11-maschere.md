# Contratto C-11: maschere fotografiche

Stadio: C-11 (registro riga 3442, stadio `M3.entry`; `decided_by` ADR-03.b, riga 4126; testo §10.12, righe 1550-1566). Requisito: F-POST-08.a.1 (riga 3236; famiglia F-POST-08, riga 1887); controllo G-MASK (riga 3567); uscita §21.5 (riga 2692). Archi: F-POST-08.a.1 `requires_all` F-POST-02.a, C-11 (righe 3805-3806); F-POST-08.a.1 `requires_when` F-REG-01 con P-STAR-MASK (riga 4409); G-MASK `requires_all` F-POST-08.a.1 (riga 4380). Testo normativo: §7.14 (righe 866-877), §7.12 invarianti 2, 5, 8, 13, 14, §11.11 riga «Maschera derivata dopo un riordino» (riga 1988), §14.3 (riga 2293). Dipendenze fra contratti: [ADR-03.b](ADR-03-pixel-maschere.md) §b.4, §b.5, §b.7, §b.13, §b.14; [ADR-05.a](ADR-05-dag-provenance.md) (nodo, chiave, `dag.cycle`); [ADR-04](ADR-04-persistenza.md) (recovery, snapshot, `cache.rebuild`); [ADR-09.b](ADR-09-algoritmi.md) §b.2 riga j, §b.3, §b.4 riga C-11; [ADR-17.b](ADR-17-varianza.md) §b.1, §b.7, §b.8, §b.10; [BASE](BASE-confini.md) (obblighi dei job). Unità: J0 di `plans/M3j.md`.

Decisioni applicate: punto 79 di `docs/decisions/M3-interfacce.md` (L1 = D con R2; L2, L4, L5, L7, L8, L9, L10, L11 = D, L13 = A con P-B e P-D, L15 = A), punti 29, 55, 65 b, 67, 111 f; L3, L6, L12, L14 di `docs/decisions/M3j-lacune.md`. Ogni clausola è una **regola** (vincolo del prodotto, verificato dal test indicato), un **fatto** (con derivazione o fonte) o un'**ipotesi** (dichiarata, con il test o il limite che la riguarda). I fatti numerici di §6.1 e gli esempi di §6.2 li verifica `python3 -S tools/c11_conti.py`.

Fuori da C-11, ognuno con stop o motivo dichiarato: interfaccia, anteprima, tile e cache del raster per il viewer (F-POST-08.a.2, M4.e); maschere per canale, segmentazione avanzata, colore selettivo (F-POST-08.b, M6.d); trasformazioni di coordinate diverse dall'identità (`mask.transform_unsupported`); export della maschera e alpha (C-10.b, M3.s); legame relativo della sorgente nella ricetta e controllo alla pubblicazione del candidato (F-ANA-04.a, M3.r); garbage collection con lease degli asset (limite del prodotto, punto 55 a); gli operatori dei consumatori (M3.i, l, m, n, o), che usano le primitive di §11.

## 1. Problema matematico

Una maschera è un campo `m : Ω → [0, 1]` sui pixel `Ω = {0, …, W − 1} × {0, …, H − 1}` di un'immagine, rappresentato in f32, un solo piano che vale per tutti i piani dell'immagine (ADR-03.b §b.7). Pesa o seleziona l'effetto di un consumatore: fusione `y = x + m·(z − x)` fra un'immagine originale `x` e un'elaborata `z` (§11), oppure selezione `m ≥ t`. Non è una stima: è una preferenza (dipinta, importata) o una classificazione su grandezze di altri contratti (luminanza di C-09, lista stelle di C-04, piano di varianza, fondo di M3.e), senza stimatori propri (ADR-09.b §b.2 riga j).

Origini (§7.14): dipinta (`mask.paint`), importata (`mask.import`), derivata da un generatore (`mask.derive`), combinata (un evento che cita un'altra maschera). Una maschera è una **catena** di nodi (L1 = D): una radice (`mask.paint` vuota, `mask.derive`, `mask.import`, `mask.freeze`) seguita da nodi `mask.paint` con un solo evento ciascuno; la maschera alla revisione `n` è il risultato della radice più gli `n − 1` eventi, nell'ordine della catena.

## 2. Dominio, unità e prerequisiti

### 2.1 Unità e coordinate

- Regola: valori adimensionali; artefatto FITS mono f32 con `BUNIT = 'DIMENSIONLESS'`, senza HDU `INVALID`, `VARIANCE`, `COVERAGE` (L3 = A).
- Regola: coordinate degli eventi in interi a virgola fissa, `Q` unità per pixel (§6.1); il centro del pixel `(i, j)` sta in `(Q·i, Q·j)` (decisione 4, base 0); `x` lungo le colonne, `y` lungo le righe, `y` crescente verso il basso.
- Regola: raggi del brush in unità; raggi di morfologia e feather in pixel interi.

### 2.2 Nodi e ricetta

| Operatore | Ingressi | Parametri (JCS, nella chiave) |
|---|---|---|
| `mask.paint` radice | nessuno | `schema`, `revision = 1`, `rasterizer`, `geometry` `{width, height}` |
| `mask.paint` evento | `previous` (maschera precedente); `other` per `combine` e `opacity` | `schema`, `revision`, `rasterizer`, `event` (§2.3) |
| `mask.derive` | sorgenti del generatore (§5) | `schema`, `revision = 1`, `generator` con i parametri di §5 |
| `mask.import` | file (input originale) | `schema`, `revision = 1`, `declared_unit` (§8.4) |
| `mask.freeze` | `source` (maschera) | `schema`, `revision` = quella della sorgente, `source_digest` (SHA-256 dell'artefatto raster della sorgente) |
| `mask.apply` | `x`, `z`, `mask` | §11.2 |

- Regola: `schema = "astro.mask_events.v1"`; `rasterizer = "astro.mask_raster.v1"` (unica versione, §8.1).
- Regola (piano §2): i nodi delle maschere e dei consumatori si costruiscono come voci di `recipe_graph` e si risolvono con `recipe_graph::resolve`, poi entrano nello store con `apply_recipe`. Una voce cita un nodo già nello store per chiave (terza forma di `recipe_input`, P-D, unità J2r, emendamento di ADR-05.a in J0e): la ricetta di un evento contiene una sola voce nuova. La risoluzione è iterativa (P-B, J2r): nessun limite di profondità viene dallo stack.
- Regola: un consumatore cita una maschera con `mask_ref` (§11.1); l'ingresso nominato `mask` del consumatore è la chiave del nodo maschera, quindi un cambio della maschera cambia la chiave del consumatore (§7.12 invariante 2).

### 2.3 Schema degli eventi `astro.mask_events.v1`

Ogni campo è obbligatorio; nessun default. Un campo in più, mancante, di tipo sbagliato o non finito: `invalid_input`, `mask.event_invalid`, col nome del campo nel contesto. `value` e `alpha` sono numeri JSON letti in f64; `value` deve essere un f32 esatto (`fl32(value) = value`), altrimenti `mask.event_invalid`.

| `type` | Campi | Dominio |
|---|---|---|
| `brush` | `points` `[[x, y], …]`, `radius`, `value`, `mode` | 1 ≤ punti ≤ `P_max`; `|x|, |y|` ≤ `C_max`; 1 ≤ `radius` ≤ `R_max`; `value` in `[0, 1]`; `mode` ∈ {`set`, `max`, `min`} |
| `polygon` | `vertices` `[[x, y], …]`, `value`, `mode` | 3 ≤ vertici ≤ `P_max`; coordinate come sopra; `value`, `mode` come sopra |
| `morphology` | `op`, `radius` | `op` ∈ {`erode`, `dilate`, `open`, `close`}; 1 ≤ `radius` ≤ `ρ_max` |
| `feather` | `radius` | 1 ≤ `radius` ≤ `ρ_max` |
| `invert` | nessuno | |
| `combine` | `op` | `op` ∈ {`union`, `intersection`, `product`}; ingresso `other` |
| `opacity` | `alpha` | `alpha` finito in `[0, 1]`; ingresso `other` |

- Regola, revisione (L2 = A): `revision` di un evento = revisione del padre `previous` + 1, letta dai soli parametri del padre (controllo locale, nessuna visita della catena); diversa: `mask.event_invalid`; maggiore di `N`: `limit_exceeded`, `mask.event_limit`. Il costruttore controlla la voce precedente della ricetta, il job rilegge il padre dallo store (`get_node`, una lettura) e ripete il controllo.
- Regola, limiti (L13 = A, §6.1): coordinate, raggi, numero di punti, byte del JCS dei parametri del nodo oltre `B_max` e revisione oltre `N` danno `limit_exceeded`, `mask.event_limit`, con limite e valore nel contesto; un costo (§6.3) oltre `K_ev` dà `limit_exceeded`, `mask.cost_limit`. Tutti si controllano sui parametri e sulla geometria, prima di ogni lettura di raster e di ogni prenotazione.
- Regola: `other` ha la geometria di `previous`, altrimenti `invalid_input`, `mask.edit_geometry`; il nodo citato è un operatore `mask.*`, altrimenti `invalid_input`, `mask.ref_not_mask`.

### 2.4 Prerequisiti dei generatori

| Generatore | Sorgenti (ordine degli ingressi) | Fase e linearità (riga di ADR-03.b §b.14, J0t) | Prerequisito |
|---|---|---|---|
| `luminance` | `image` | `prestacked`; `linear`, `nonlinear`; `lin` assente → `op.linearity_blocked` | luminanza di C-09 (OK5 di M3.k), nessuno stretch e nessuna curva |
| `stars` | `image`, `star_list` | `prestacked` (lista della pila) e `calibrated` (lista di quel light); antenato `linear` | lista `astro.stars.v1` dell'immagine sorgente (L12, punto 29), detection e non fondo |
| `object` | `image` | `prestacked`; antenato `linear` | valore del fondo della funzione pura di M3.e (L6, punto 29), piano `VARIANCE` obbligatorio |
| `background` | `mask_1`, …, `mask_k` (k ≥ 1) | nessuna riga: non legge immagini | maschere di geometria uguale |

## 3. Ipotesi e limiti

- La maschera è una preferenza o una segmentazione, non una verità semantica; una maschera sbagliata altera il risultato del consumatore senza che il prodotto lo rilevi (§10.12 campo 3). Feather, morfologia e soglie spostano i bordi.
- La maschera non è alpha, non è invalidità, non è coverage (ADR-03.b §b.5, §b.7, §b.12); la sezione «Maschere» di ADR-10 fissa la propagazione.
- Il generatore `object` usa il fondo di M3.e, validato sui light `independent` (decisione 7), come livello di classificazione anche sulla pila (punto 29): limite dichiarato, nessuna misura di C-04 fuori dominio. Su una pila con fondo non stazionario oltre il modello di E5 la classificazione sbaglia senza stop.
- Il generatore `stars` vede solo le stelle della lista: stelle non rilevate non entrano (limite dichiarato).
- Ipotesi H-REORD: nessun operatore di P0 dopo lo stack cambia la geometria (L8; righe M3.i…o di `plans/M3.md`); per questo la sola trasformazione è l'identità.

## 4. Alternative e scelta

- Persistenza (L1): catena con un evento per nodo (D) contro log intero per nodo (A, parametri quadratici), tabella nuova (B, ADR-04.b) e file artefatto (C). Scelta D, con ricostruzione R2 (§8.3).
- Rasterizzazione (L4): virgola fissa con predicati interi esatti (A) contro f64 (B, non verificabile in modo esatto) e copertura d'area (C, servono arrotondamenti e un bound). Scelta A.
- Feather (L5): filtro a scatola ripetuto con somme intere esatte (A) contro gaussiana campionata (B, `exp`), rampa sulla distanza (C, solo maschere binarie), binomiale (D, esatta solo per ordini piccoli). Scelta A con `k = 3`.
- Combine: tre operatori esatti o con un solo arrotondamento corretto (§6.5); somma o differenza con clip escluse, perché il clip nasconderebbe un valore fuori intervallo (ADR-03.b §b.7).
- Consumo (L11): primitive più `mask.apply` con varianza per righe (D) contro limite di Cauchy–Schwarz (A), nessuna varianza (B), sole primitive (C). Scelta D.

## 5. Riferimenti indipendenti e stato

- Regola di inclusione di un punto in un poligono col numero di avvolgimento e l'intervallo semiaperto in `y`: D. Sunday, «Inclusion of a point in a polygon» (2001), e K. Hormann, A. Agathos, «The point in polygon problem for arbitrary polygons», Computational Geometry 20 (2001) 131-144; non riletti in questa unità. La regola di §6.4 è scritta qui per intero e verificata dagli esempi di §6.2.
- Morfologia a scala di grigi con elemento strutturante piatto: J. Serra, *Image Analysis and Mathematical Morphology* (1982); non riletto. La definizione di §6.5 è autosufficiente.
- Doppio arrotondamento innocuo: S. A. Figueroa, «When is double rounding innocuous?», SIGNUM Newsletter 30(3), 1995; non riletto. Il fatto usato (§6.5) è verificato su un insieme strutturato da `tools/c11_conti.py`.
- Filtro a scatola ripetuto come approssimazione della gaussiana: W. M. Wells, «Efficient synthesis of Gaussian filters by cascaded uniform filters», IEEE PAMI 8(2), 1986; non riletto. Il profilo di riferimento non dipende dalla fonte: è la funzione di ripartizione di una somma di uniformi discrete, calcolata in razionali (§6.6).
- Nessuna dipendenza dal formato di maschera di un concorrente; nessun codice di terzi letto.

## 6. Numerica, stabilità e varianza

### 6.1 Limiti e conti

| Grandezza | Valore | Derivazione |
|---|---|---|
| `Q` | 256 unità per pixel | scelta (L4 = A): passo di 1/256 di pixel |
| `L_ax` | `2^16` = 65536 px | fatto: `max_axis_length` (`fits.hpp:34`); coordinata massima di un centro `Q·(L_ax − 1)` = 16776960 < `2^24` |
| `C_max` | `2^25` = 33554432 unità | scelta: `2^17` px, due volte `L_ax`, per i tratti che escono dall'immagine |
| `R_max` | `2^24` = 16777216 unità | scelta: raggio del brush fino a `L_ax` px |
| `D_max` | `2^26` | fatto: una differenza di coordinate vale al più `C_max` + `2^24` (centro meno punto) o 2·`C_max` (punto meno punto), quindi ≤ `2^26` |
| `X_max` | `2^53` | fatto: `|orient|`, `|dot|` e `|b − a|²` ≤ 2·`D_max`² = `2^53` < `2^63` (interi a 64 bit con segno) |
| `Z_max` | `2^106` | fatto: `cross²` ≤ `X_max`² = `2^106` < `2^127` (interi a 128 bit con segno) |
| `Y_max` | `2^101` | fatto: `r²·|b − a|²` ≤ `R_max`²·`X_max` = `2^48`·`2^53` = `2^101` < `2^127` (punto 79) |
| `P_max` | `2^13` = 8192 punti | scelta: un tratto più lungo si spezza in più eventi |
| `B_max` | `2^18` = 262144 byte | fatto: un punto in JCS occupa al più 22 byte (`[-33554432,-33554432],`); `P_max`·22 = 180224; restano 81920 byte ≥ `2^16` per gli altri campi; scelta del tetto |
| `ρ_max` | `2^16` = 65536 px | scelta (punto 79): raggio di morfologia e feather fino a `L_ax` |
| `K_ev` | `2^36` unità di costo | scelta; fatto: il feather costa 6·`2^28` < `2^31` < `K_ev` su ogni immagine; una morfologia elementare su `2^28` pixel ammette `2ρ + 1` ≤ `2^8`, cioè ρ ≤ 127 |
| `K_chain` | `2^48` unità di costo | scelta: tetto della ripetizione R2 di una catena |
| `N` | `2^12` = 4096 | fatto: `N` = `K_chain`/`K_ev`; parametri di una catena ≤ `N`·`B_max` = `2^30` byte; nessun limite viene dallo stack (P-B) |
| `S_fe` | `2^165` | fatto: ogni f32 in `[0, 1]` è `X·2^−149` con `X` intero ≤ `2^149`; una finestra contiene al più `L_ax` campioni dentro l'immagine, quindi la somma vale al più `2^16`·`2^149` = `2^165` < `2^192` (tre parole da 64 bit) |
| `u_32` | `2^−24` | fatto: arrotondamento unitario di binary32; tolleranza relativa del profilo del feather `(1 + u_32)^3 − 1` sul bordo dritto e `(1 + u_32)^6 − 1` sullo spigolo (§6.6) |
| `e_op` | `2^−54` | fatto: per `α` < 1/2 l'errore di `fl(1 − α)` in f64 è al più `2^−54`, quindi la somma esatta dell'opacity vale al più 1 + `2^−54` e si arrotonda a un valore ≤ 1 (§6.5) |
| `p_dr` | 53 ≥ 50 | fatto: doppio arrotondamento f64 → f32 innocuo per `+`, `−`, `×`, `÷`, `sqrt` perché 53 ≥ 2·24 + 2 = 50 (Figueroa) |

### 6.2 Esempi verificati

| Esempio | Esito |
|---|---|
| Brush di un punto in `(512, 512)`, `radius` = 256, immagine 5×5 | 5 centri: il pixel `(2, 2)` e i quattro vicini a distanza esatta 1 px (la capsula è chiusa) |
| Poligono `(0, 0)`, `(1024, 0)`, `(1024, 1024)`, `(0, 1024)`, immagine 8×8, in entrambi i versi | 16 centri, `x` e `y` in `{0, 1, 2, 3}`: lati sinistro e superiore inclusi, destro e inferiore esclusi |
| Poligono degenere `(0, 0)`, `(512, 512)`, `(1024, 1024)` | 0 centri; avviso `mask.empty` se la maschera resta vuota |
| Feather `radius` = 1 su un gradino 0 → 1, lontano dai bordi | profilo `1/27`, `4/27`, `10/27`, `17/27`, `23/27`, `26/27`, `1` alle distanze −3…3 dal primo pixel a 1 |
| Stella satura, `f_sat` = 1, rettangoli da 1×1 a 64×64 | ogni centro del rettangolo dentro il disco (§10.3, `stars`) |

### 6.3 Costo

Regola: ogni nodo maschera ha un costo, funzione pura dei parametri e della geometria, controllato prima di ogni prenotazione contro `K_ev` (`mask.cost_limit`). `bb(·)` è il numero dei centri dell'immagine nel rettangolo che contiene la figura allargata del raggio.

| Nodo | Costo |
|---|---|
| `brush` | somma su ogni segmento (un disco se c'è un solo punto) di `bb(capsula)` |
| `polygon` | `bb(poligono)` · numero dei vertici |
| `morphology` | `W·H·(2ρ + 1)` per `erode` e `dilate`, il doppio per `open` e `close` |
| `feather` | `6·W·H` |
| `invert`, `combine`, `opacity` | `W·H` |
| `luminance` | `W·H` · piani |
| `stars` | somma su ogni stella di `bb(disco)` |
| `object` | `W·H·(piani + 2·(2ρ_open + 1) + 1)` |
| `background` | `W·H·(k + 2ρ_bg + 2)` |

La ripetizione R2 di una catena costa al più `(N − 1)·K_ev` ≤ `K_chain`, più una lettura del raster di partenza.

### 6.4 Rasterizzatore v1 (brush e poligono)

- **Capsula.** Fatto: un centro `p` dista al più `r` dal segmento `ab` se e solo se, con `t = dot(p − a, b − a)` e `L = |b − a|²`: `a = b` e `|p − a|² ≤ r²`; oppure `t ≤ 0` e `|p − a|² ≤ r²`; oppure `t ≥ L` e `|p − b|² ≤ r²`; oppure `0 < t < L` e `cross(b − a, p − a)² ≤ r²·L`. Regola: `t`, `L`, `|p − a|²`, `cross` in interi a 64 bit; `cross²` e `r²·L` in interi a 128 bit con segno (`__extension__ typedef __int128`, come `u128` in `resources.cpp:326` e `master.cpp:141`, punto 79). Le disuguaglianze di §6.1 escludono l'overflow; l'implementazione le richiama con `static_assert` sui limiti.
- **Brush.** Regione `S` = unione delle capsule chiuse dei segmenti consecutivi (il disco del solo punto se `points` ne ha uno). Per ogni centro in `S`: `set` → `value`; `max` → `max(m, value)`; `min` → `min(m, value)`. Fuori da `S` il valore resta.
- **Poligono.** Regola nonzero col numero di avvolgimento `w(p)`: per ogni lato `a → b` (l'ultimo chiude sul primo), con `orient(a, b, p) = (b.x − a.x)(p.y − a.y) − (b.y − a.y)(p.x − a.x)`, `w += 1` se `a.y ≤ p.y < b.y` e `orient > 0`, `w −= 1` se `b.y ≤ p.y < a.y` e `orient < 0`. Il centro è dentro se `w ≠ 0`. Fatto: un centro su un lato è dentro se il lato è sinistro o superiore, fuori se destro o inferiore (esempi di §6.2); lati orizzontali e vertici seguono la stessa regola senza casi speciali. Assegnazione con `mode` e `value` come il brush.
- Regola: solo i centri dentro l'immagine si valutano; la figura può uscire entro `C_max`. Nessun arrotondamento: valori e confronti esatti, raster bit-identico fra backend.

### 6.5 Edit

- **Morfologia** (J5a). Elemento strutturante piatto `D_ρ = {(dx, dy) ∈ ℤ² : dx² + dy² ≤ ρ²}`. `erode`: `m'(p) = min` di `m(p + q)` su `q ∈ D_ρ` con `p + q` nell'immagine; `dilate`: `max` sullo stesso insieme; `open` = `dilate(erode)`, `close` = `erode(dilate)`, stesso `ρ`. Bordi: i vicini fuori dall'immagine non entrano (equivale a imbottire con l'elemento neutro, 1 per `min` e 0 per `max`), quindi una costante resta costante. Esatta, valori in `[0, 1]`.
- **Invert.** `m' = fl32(1 − m)`, calcolato come `fl32(fl64(1 − m))`. Fatto: il doppio arrotondamento è innocuo (`p_dr`), quindi il risultato è l'arrotondamento corretto di `1 − m`, in `[0, 1]` per monotonia. Non è un'involuzione esatta per `m` < 1/2 (per esempio `m = 2^−30` dà 1): limite dichiarato.
- **Combine.** `union` = `max(m_a, m_b)`, `intersection` = `min(m_a, m_b)`, esatti; `product` = `fl32(m_a·m_b)` col prodotto f64 esatto (48 bit di mantissa ≤ 53), quindi un solo arrotondamento corretto. `m_a` è `previous`, `m_b` è `other`.
- **Opacity.** C-11 campo 6 scrive `m_out = clip((1 − α)·m_a + α·m_b, 0, 1)`. Regola: sequenza f64 `a₁ = fl(1 − α)`, `p₁ = fl(a₁·m_a)`, `p₂ = fl(α·m_b)`, `s = fl(p₁ + p₂)`, `m_out = fl32(s)`, senza contrazione (ADR-07.a). Fatto: `0 ≤ s ≤ 1` sempre. `p₁ ≤ a₁` e `p₂ ≤ α` per monotonia (`m_a`, `m_b` ≤ 1); con `α` ≥ 1/2, `1 − α` è esatto (Sterbenz) e `a₁ + α = 1`; con `α` < 1/2 l'errore di `a₁` è al più `e_op`, `p₁ + p₂ ≤ 1 + 2^−54` e il valore più vicino è 1, perché il primo f64 sopra 1 è `1 + 2^−52`. Quindi il clip della formula è l'identità sul dominio e non si implementa: si scrive come parte della formula e la sua inattività è un fatto dimostrato (risolve il contrasto con ADR-03.b §b.7, punto 79). Il controllo d'intervallo di `edit_mask` resta su ogni valore scritto: un valore fuori è un difetto, `mask.edit_range`, mai corretto.
- **Zeri.** Regola: ogni operatore di C-11 scrive `+0` dove il risultato vale zero; un `−0` letto vale 0 (un `−0` arriva solo da un raster importato, perché JCS scrive `0`).

### 6.6 Feather (L5 = A, punto 79)

- Regola: `k = 3` passate orizzontali, poi `k` verticali, di un filtro a scatola di semiampiezza `r` (larghezza `2r + 1`). Ogni passata: per ogni pixel, `X_q = m_q·2^149` (intero esatto) per i `n` campioni della finestra dentro l'immagine; `S = Σ X_q` in interi esatti a 192 bit (`S_fe`), con finestra scorrevole (somma e sottrazione esatte, costo `O(1)` per pixel); risultato `fl32(S / (n·2^149))`, arrotondamento corretto al più vicino, pari in caso di parità, subnormali compresi. Bordi rinormalizzati: `n` conta i soli campioni dentro l'immagine.
- Fatto: `0 ≤ S/(n·2^149) ≤ 1`, 0 e 1 rappresentabili e arrotondamento monotono, quindi ogni passata resta in `[0, 1]` senza clip; una costante resta esatta (`S = n·X`).
- Fatto, profilo di riferimento: su un gradino 0 → 1 dritto, lontano dai bordi, il valore esatto alla distanza `d` dal primo pixel a 1 è `P(U₁ + U₂ + U₃ ≤ d)` con `Uᵢ` uniformi indipendenti su `{−r, …, r}`; con `r = 1` dà i valori dell'esempio di §6.2. Sullo spigolo di un rettangolo il profilo esatto è il prodotto dei due profili di bordo (filtro separabile).
- Il feather non chiama `exp`: J5b non dipende da M3.k.

### 6.7 Varianza

Le maschere non hanno varianza. La varianza dei consumatori è in §11.3.

## 7. Maschere, metadati e bordi

- Regola: la maschera di invalidità resta separata e prevale (§10.12 campo 7, nota finale). Nella fusione `inv_y = inv_x ∪ (m > 0 ? inv_z : ∅)`: un pixel invalido di `x` resta invalido anche con `m = 1`; un `z` invalido non invalida dove `m = 0`, perché lì l'uscita è `x` per selezione.
- Regola (L7 = B): un generatore che legge un'immagine scrive, sui pixel della sorgente con almeno un piano invalido, il valore del parametro obbligatorio `invalid_value` ∈ {0, 1}, senza default (`mask.param.invalid_value` se manca); il report conta `invalid_source_pixels`. La coverage non entra nella classificazione: un pixel valido con coverage in `(0, 1)` si classifica come gli altri; coverage 0 porta `support_incomplete` (ADR-03.b §b.6) ed è un pixel invalido.
- Regola: la maschera conserva la revisione e le sorgenti con le loro revisioni in `mask_info` (§8.2); bordi del brush e del poligono in §6.4, della morfologia e del feather in §6.5 e §6.6.
- Regola: un raster letto (artefatto o import) passa dalla conversione controllata di J2: FITS mono f32, `BUNIT = 'DIMENSIONLESS'`, nessuna HDU `INVALID`, `VARIANCE`, `COVERAGE`, altrimenti `unsupported`, `mask.raster_format`; ogni valore `NaN`, ±Inf o fuori `[0, 1]`: `mask.edit_range`.

## 8. Determinismo

### 8.1 Versione del rasterizzatore

- Regola: `rasterizer` identifica il motore degli eventi (brush, poligono, morfologia, feather, invert, combine, opacity, L2 punto 79), non solo la rasterizzazione. L'unica versione è `astro.mask_raster.v1`; una versione ignota dà `unsupported`, `mask.rasterizer_version`, prima di ogni allocazione del raster; nessuna versione si sostituisce a un'altra.
- Regola (§7.14): se nasce una versione nuova, i nodi v1 restano leggibili ed eseguibili con v1 (la versione è nella chiave). La ricostruzione dichiarata con una versione nuova è una catena nuova (nodi nuovi, revisioni e provenance proprie), mai la riscrittura di un nodo.
- Fatto: stessa catena → stesso raster, bit per bit, su ogni backend: predicati interi esatti, `min`, `max`, somme intere esatte, operazioni con arrotondamento corretto in ordine fissato. Nessun seed: nessun metodo stocastico.

### 8.2 `mask_info` (L2 = A, punto 79)

| Campo | Regola |
|---|---|
| `kind` | quello della radice (`mask.paint` → `painted`, `mask.import` → `imported`, `mask.derive` → `derived`); `combined` se un evento della catena cita un'altra maschera (`combine`, `opacity`); `mask.freeze` ha il `mask_info` della sorgente |
| `revision` | 1 + numero di eventi della catena (radice = 1) |
| `rasterizer` | presente se e solo se la catena ha almeno un evento o `kind = painted` |
| `sources` | sorgenti della radice (per `derived` gli ingressi del generatore nell'ordine di §2.4, il primo è l'immagine o la lista classificata; vuote per `painted` e `imported`) più le maschere citate da `combine` e `opacity`, ciascuna con la sua revisione; per una sorgente non maschera la revisione è assente e conta la chiave del nodo. La maschera precedente della catena non è una sorgente |

`mask_info` è una funzione pura dei nodi della catena: uguale dopo la riapertura. Violazione: `invalid_input`, `mask.info`. La tabella di ADR-03.b §b.7 si emenda in J0e.

### 8.3 Persistenza e ricostruzione (L1 = D, L1-R = R2)

- Regola: l'autorità del log sono le righe immutabili di `nodes`, confermate nella transazione di `apply_recipe` (§7.14: il database conferma il record dopo la persistenza). Undo e redo spostano gli snapshot senza riscrivere `nodes` (ADR-04); la revisione segue la catena.
- Regola, ingresso mancante: artefatto `present` assente per `previous`, `other`, la sorgente di `mask.derive` o di `mask.freeze` → `io`, `mask.input_absent`, col nome dell'ingresso e la chiave del padre, prima di ogni prenotazione. Nessuna ricostruzione automatica (ADR-04: la recovery propone, nessun percorso ricostruisce da solo).
- Regola, ricostruzione R2: solo su richiesta esplicita del chiamante (opzione `rebuild_chain` della richiesta del job, fuori dalla chiave, scritta nella provenance, come `cache.rebuild`). Il job risale la catena lungo `previous` con un ciclo, al più `N − 1` passi, fino al primo antenato con artefatto presente (o alla radice `mask.paint` vuota); ripete gli eventi con le stesse funzioni del percorso incrementale in un solo raster di lavoro; pubblica solo l'artefatto del nodo richiesto; gli antenati ripetuti stanno nella provenance e i loro artefatti restano assenti. Un `other` o una sorgente non maschera senza artefatto non si ripete: `mask.input_absent` con la sua chiave; se nessuno slot ha quel nodo come target, il chiamante crea lo slot e chiede R2 su di esso. Nessuna ripetizione annidata. Fatto atteso, verificato da T-M3J-PERS-01: raster bit-identico a quello incrementale.
- Regola, asset congelato (L9 = A): con l'artefatto di `mask.freeze` mancante il job si riesegue sul suo slot (la recovery marca e non riesegue): artefatto della sorgente presente con digest uguale a `source_digest` → pubblicato bit-identico; digest diverso → `integrity`, `mask.asset_digest`; artefatto della sorgente assente → ricalcolo con R2 (stessa funzione) e pubblicazione solo con digest uguale; ricalcolo impossibile (per esempio immagine della sorgente senza artefatto, `input.missing` a monte) → `integrity`, `mask.asset_missing` con la causa nel contesto. Mai un'altra sorgente. L'asset congelato non lo rimuove la recovery (§7.12 invariante 14; nessuna garbage collection in P0, punto 55 a).

### 8.4 Import (L10 = A)

- Regola: `mask.import` legge un input originale FITS con `BITPIX = −32`, un solo piano, senza HDU `INVALID`, `VARIANCE`, `COVERAGE` (`mask.raster_format`). `BUNIT = 'DIMENSIONLESS'` accettato; `BUNIT` assente → il parametro `declared_unit` deve valere `dimensionless`, altrimenti `metadata_missing`, `mask.import_unit`; `BUNIT` diverso da `DIMENSIONLESS` (per esempio `ADU`) → `incompatible`, `mask.import_unit`. Nessuna scala implicita da interi. Valore fuori `[0, 1]` → `mask.edit_range`. Originale assente → `io`, `input.missing`.

### 8.5 Cicli e riordino (L8 = A)

- Regola: i cicli li rifiuta `recipe_graph::resolve` (`graph`, `dag.cycle`): maschera che dipende da sé, dal consumatore o da una combinazione reciproca. Nello store un ciclo non si esprime con chiavi di contenuto; un padre assente dà `graph`, `dag.missing_parent` (`put_node`, `apply_recipe`). Nessun controllo alla pubblicazione del candidato (M3.r).
- Regola, funzione di riordino (pura, offerta a M3.r): riceve la `mask_ref`, le specifiche della catena dalla radice al nodo citato e le nuove sorgenti per ruolo dal chiamante; dà uno degli esiti:
  - politica assente → `invalid_input`, `mask.policy_missing`; trasformazione diversa da `identity` → `unsupported`, `mask.transform_unsupported`;
  - `frozen_asset` → conservata: stessa chiave, stesso raster;
  - `derived_generator` → rigenerata: radice `mask.derive` con le nuove sorgenti, poi gli stessi eventi con `previous` rifatto e `other` invariati, revisioni invariate; restituisce le voci di ricetta (che citano per chiave i nodi invariati, P-D) e la provenance con vecchie e nuove sorgenti;
  - `derived_generator` su una catena con radice diversa da `mask.derive`, o con generatore `background` → `invalid_input`, `mask.policy_kind` (dipinte, importate e composizioni di maschere ammettono solo `frozen_asset`);
  - ruolo mancante o in più fra le nuove sorgenti (`image`; per `stars` anche `star_list`) → `invalid_input`, `mask.reorder_source`.
  Lo stato di validità dopo il riordino (§14.3) è l'esito, scritto nella provenance del consumatore.

## 9. Fixture, metriche, soglie e gate

### 9.1 Fixture

`FIX-SYN-MASK-01`, scritta da chi non scrive l'operatore, senza codice del prodotto: J1a (`tests/fixtures/syn_mask.hpp`) con event log sintetici, poligoni convessi, concavi, autointersecanti, degeneri, vertici e lati sui centri, figure fuori immagine, casi al confine dei limiti di §6.1 con oracle in interi a precisione arbitraria scritti nel test; morfologia per forza bruta; profilo del feather in razionali; combine, opacity, invert con valori dyadic e non dyadic; maschera vuota e tutta uno. J1b (`tests/fixtures/syn_mask_scenes.hpp`) con gradienti di luminanza mono e RGB, liste `astro.stars.v1` sintetiche (della pila, di un light, di un'altra immagine), scene con oggetto e fondo separabili per costruzione, pixel invalidi e coverage parziale, varianza assente, coppie `x`, `z` con righe note (per pixel, spaziale, ramo fratello, master comuni con `Cov(x_p, z_p)` attesa, punto 65 b), maschere con lineage nota.

### 9.2 Soglie (ADR-09.b §b.4)

Classi della riga C-11 di ADR-09.b §b.4: raster bit-esatto dopo riapertura B; profilo del feather E contro il profilo analitico; ciclo e asset mancante B. Stimando: valore della maschera per pixel (adimensionale) o esito tipizzato.

- **Rasterizzazione** (T-M3J-RAST-01): B, 0 differenze bit a bit contro l'oracle intero; derivazione: predicati esatti (§6.4).
- **Morfologia** (T-M3J-EDIT-01): B, bit-identità contro la forza bruta; derivazione: `min` e `max` esatti.
- **Invert, combine, opacity** (T-M3J-EDIT-02): E. Invert, `union`, `intersection`, `product`: tolleranza 0 contro l'arrotondamento corretto dell'oracle razionale (un solo arrotondamento corretto, §6.5). Opacity: 0 sui casi in cui l'oracle verifica ogni operazione esatta; altrimenti regola 2 di ADR-09.b §b.3 (`[1 − 2^−53, 1 + 2^−53]` per ognuna delle quattro operazioni f64, più mezzo ulp f32). Ogni valore in `[0, 1]` (B).
- **Feather** (T-M3J-FEAT-01): E. (i) Tolleranza 0, bit per bit, contro l'oracle che riesegue in razionali la sequenza di §6.6 (somme esatte e un arrotondamento corretto per passata); (ii) contro il profilo analitico di §6.6, regola 2 con `u_32`: errore relativo ≤ `(1 + u_32)^3 − 1` sul bordo dritto e ≤ `(1 + u_32)^6 − 1` sullo spigolo, più mezzo ulp f32; (iii) B: nessun valore fuori `[0, 1]` sui casi avversi (tutto 1, `nextafter(1, 0)`), costante preservata ai bordi.
- **Generatori**: `luminance` (T-M3J-GEN-01) E, tolleranza di C-09 per `I` composta con la regola 2 per la normalizzazione (§10.3), conteggi B; `stars` (T-M3J-GEN-02) B, dischi esatti; `object` e `background` (T-M3J-GEN-03) B, appartenenza esatta su scene separabili (un pixel il cui confronto ha l'intervallo dell'oracle a cavallo della soglia esce dalla fixture prima della misura, contato).
- **Fusione** (T-M3J-APPLY-01): B per selezione per copia, invalidità, codici e stop; E per la primitiva con `0 < m < 1` (regola 2 sulla sequenza di §11.2) e per varianza e blocco fra canali (regola I di ADR-17.b §b.10 sulla sequenza di §11.3).
- Tutti gli altri test di §12: B.
- **Costo**: prenotazioni entro il piano di ADR-06 «Estensione M3.j» (J0e; T-M3J-MEM-01); il tempo non ha soglia.
- Nessuna classe S, P, R o C: nessun protocollo preregistrato.

### 9.3 Gate

Gate M3.j (G-MASK; `plans/M3.md` riga 84, §21.5 riga 2692): T-M3J-PERS-01, T-M3J-CYC-01, T-M3J-ASSET-01, T-M3J-REORD-01, T-M3J-GMASK-01, T-M3J-APPLY-01; gli altri test di §12 passati; T-M3J-FBK-01 e T-M3J-JOB-01.

## 10. Failure mode, warning e provenance

### 10.1 Ordine dei controlli

Prima di ogni prenotazione e di ogni lettura di raster: (1) parametri: schema, campi, domini, versione del rasterizzatore, revisione sul padre, limiti (§2.3); (2) ingressi: operatore `mask.*` dei riferimenti, presenza degli artefatti, geometria; per i generatori fase e linearità (riga di §b.14), varianza, lineage e geometria della lista; (3) costo (§6.3); (4) piano di memoria (ADR-06, J0e). Poi la prenotazione, la lettura e il calcolo.

### 10.2 Stop

| Condizione | Categoria | Codice | Test |
|---|---|---|---|
| Campo dell'evento mancante, in più, di tipo sbagliato, non finito o fuori dominio; `value` non f32 esatto; revisione diversa da quella del padre + 1 | `invalid_input` | `mask.event_invalid` | T-M3J-EVT-01 |
| Coordinate, raggio, punti, byte dei parametri, revisione oltre i limiti di §6.1 | `limit_exceeded` | `mask.event_limit` | T-M3J-EVT-01, T-M3J-RAST-01 |
| Costo oltre `K_ev` (§6.3) | `limit_exceeded` | `mask.cost_limit` | T-M3J-EVT-01 |
| Versione del rasterizzatore ignota | `unsupported` | `mask.rasterizer_version` | T-M3J-RAST-02 |
| Maschera di geometria diversa dall'immagine o da `previous` | `invalid_input` | `mask.edit_geometry` | T-M3J-REF-01 |
| Valore della maschera `NaN`, ±Inf o fuori `[0, 1]` | `invalid_input` | `mask.edit_range` | T-M3J-TYPE-01 |
| `mask_info` incoerente | `invalid_input` | `mask.info` | T-M3A-TYP-10 |
| Raster con `BITPIX`, piani o HDU non ammessi | `unsupported` | `mask.raster_format` | T-M3J-TYPE-01, T-M3J-ASSET-01 |
| `BUNIT` assente senza `declared_unit`; `BUNIT` diverso | `metadata_missing`; `incompatible` | `mask.import_unit` | T-M3J-ASSET-01 |
| Parametro di un generatore assente o fuori dominio | `invalid_input` | `mask.param.<nome>` | T-M3J-GEN-01, 02, 03 |
| Nodo citato non `mask.*` | `invalid_input` | `mask.ref_not_mask` | T-M3J-REF-01 |
| `mask_ref` senza politica | `invalid_input` | `mask.policy_missing` | T-M3J-REF-01, T-M3J-REORD-01 |
| `derived_generator` non ammessa per la catena | `invalid_input` | `mask.policy_kind` | T-M3J-REORD-01 |
| Ruolo delle nuove sorgenti mancante o in più | `invalid_input` | `mask.reorder_source` | T-M3J-REORD-01 |
| Trasformazione diversa da `identity` | `unsupported` | `mask.transform_unsupported` | T-M3J-REF-01 |
| Lista stelle di geometria (larghezza, altezza, `roi`) diversa dalla sorgente, o stella fuori da `C_max` | `incompatible` | `mask.source_geometry` | T-M3J-GEN-02 |
| Lista stelle non dell'immagine sorgente | `incompatible` | `mask.source_lineage` | T-M3J-GEN-02 |
| `object` senza piano `VARIANCE` | `unsupported` | `mask.source_variance_absent` | T-M3J-GEN-03 |
| Artefatto di un ingresso assente | `io` | `mask.input_absent` | T-M3J-PERS-01 |
| Asset congelato: digest diverso; ricalcolo impossibile | `integrity` | `mask.asset_digest`; `mask.asset_missing` | T-M3J-ASSET-01 |
| `mask.apply`: geometria, layout, piani, `sample_type`, unità o coverage di `x` e `z` diversi | `incompatible` | `mask.apply_mismatch.<campo>` | T-M3J-APPLY-01 |
| Fase o linearità fuori riga (§b.14, J0t) | `incompatible` | `op.phase_blocked`, `op.linearity_blocked` | T-M3J-GEN-01, T-M3J-APPLY-01 |
| `mask.apply` con piano `VARIANCE` e portata assente | `metadata_missing` | `var.scope_unknown_input` (punto 111 f) | T-M3J-APPLY-01 |
| `mask.apply` con `z` spaziale o di un altro ramo su ingresso `marginal` senza riferimento (pile `median` e `winsorized` comprese, punto 77) | `unsupported` | `var.marginal_input` | T-M3J-APPLY-01 |
| `mask.apply` con mescolamento dei canali senza blocco e portata non `independent` | `unsupported` | `var.channel_covariance_absent` | T-M3J-APPLY-01 |
| Ciclo nella ricetta; padre assente | `graph` | `dag.cycle`; `dag.missing_parent` | T-M3J-CYC-01 |
| Originale importato assente | `io` | `input.missing` | T-M3J-ASSET-01 |
| Zero stelle o pila `median`/`winsorized` a monte (lista non prodotta da `stack.stars`) | come a monte | `stars.none_detected`, `var.marginal_input` propagati | T-M3J-GEN-02 |
| Budget, scratch, piano di memoria | `budget`, `invalid_input` | `sched.job_exceeds_budget`, `resources.planner_input` | T-M3J-MEM-01 |

Ogni stop porta nel contesto i valori che lo motivano (campo, limite, valore, chiave, digest) e nessun percorso alternativo parte (NFR-FBK-01, BASE): una versione ignota non usa la v1, una politica assente non diventa `frozen_asset`, un asset non si rigenera da un'altra sorgente, una varianza mancante non si stima.

### 10.3 Generatori

- **`luminance`**: `I` dalla funzione di C-09 (OK5 di M3.k) per il layout dell'immagine; un layout che C-09 non ammette si ferma col suo codice. Parametri `black` < `white` finiti (`mask.param.black`, `mask.param.white`), `invalid_value`. Valore `fl32(min(max(t, 0), 1))` con `t = fl(fl(I − black) / fl(white − black))` in f64: il clip è parte dichiarata della formula del generatore (mappa su `[0, 1]`), non la correzione di un operatore; il report conta i pixel validi con `I < black` e con `I > white`. `lin` letta dall'immagine (richiesta D1 di M3.k).
- **`stars`**: parametri `k_fwhm` > 0, `f_sat` ≥ 1, `r_fixed` > 0 px (`mask.param.<nome>`), tutti obbligatori. Lineage (L12, punto 29): la lista deve essere quella dell'immagine sorgente: il suo `node_key` è la chiave del nodo che l'ha prodotta (`stack.stars` di M3.h con ingresso la pila sorgente, oppure il nodo di detection di M3.e con ingresso il light sorgente) e il digest dell'immagine nel documento (campo `light_digest` di C-04 §7.1, che M3.h scrive anche per la pila) è quello dell'artefatto della sorgente, altrimenti `mask.source_lineage`. Geometria (`frame` `{width, height, roi}`) uguale, altrimenti `mask.source_geometry`. Dischi di valore 1 su fondo 0: stella `measured` → centro `(x, y)`, raggio `⌈fl(k_fwhm·fwhm_eq_px)·256⌉` unità; stella `saturated` → centro del rettangolo `bbox` `((x0 + x1)/2, (y0 + y1)/2)`, raggio `⌈fl(f_sat·fl(√((x1 − x0 + 1)² + (y1 − y0 + 1)²)))·128⌉` unità, che con `f_sat` ≥ 1 copre ogni centro del rettangolo (fatto: la distanza massima al quadrato dal centro è `((w − 1)² + (h − 1)²)/4` < `(w² + h²)/4`; esempio di §6.2); stelle `edge`, `fit_failed`, `undersampled` → centro `anchor`, raggio `r_fixed` px. Coordinate in unità con arrotondamento al più vicino, pari (`256·x` è esatto). Raggio oltre `R_max`: `mask.event_limit`. La lista vuota non esiste: zero stelle è lo stop di M3.e propagato.
- **`object`** (L6 = A): parametri `k_obj` finito, `rho_open` ≥ 0 px (0 = nessuna apertura), `min_area` ≥ 1 pixel, `invalid_value`. Per ogni piano `c`: `b̂_c(p)` = valore della funzione del fondo di E5 (solo il valore, nessuna covarianza), `t = fl(x_c(p) − b̂_c(p))`, pixel di oggetto se `t ≥ fl(k_obj·fl(√v_c(p)))` per almeno un piano (nessuna divisione: definito anche con varianza 0). `b̂` non finito in un pixel: il pixel prende `invalid_value` ed è contato a parte (`background_undefined_pixels`). Poi apertura con `D_{rho_open}` (§6.5) e rimozione delle componenti 8-connesse con meno di `min_area` pixel. `σ` è la radice del piano in ogni portata, assente compresa (punto 16: il generatore non propaga varianza). Varianza assente → `mask.source_variance_absent`, nessuna stima sostitutiva.
- **`background`**: parametro `rho_bg` ≥ 0 px; valore `fl32(1 − dilate_{rho_bg}(max_i m_i))` (invert e dilatazione di §6.5).

### 10.4 Report e avvisi

Report JSON `astro.mask_report.v1` per ogni nodo maschera: `mask_info` (§8.2), versione del rasterizzatore, digest dell'evento o dei parametri del generatore, frazione di copertura `Σ m / (W·H)` (somma intera esatta dei valori scalati di `2^149`, un arrotondamento a f64), numero di pixel con `m > 0` e con `m = 1`, conteggi di §7 e §10.3, per la ricostruzione R2 gli antenati ripetuti. Avvisi: `mask.empty` (ogni valore 0), `mask.full` (ogni valore 1): non sono stop. Provenance: sorgenti con revisione, rasterizzatore, eventi (digest), opzione `rebuild_chain`, esito della funzione di riordino nel consumatore.

## 11. Interfaccia di consumo e `mask.apply` (L11 = D)

### 11.1 Riferimento

`mask_ref` = (`node_key` del nodo maschera, `policy` ∈ {`frozen_asset`, `derived_generator`}, `transform` = `identity`; con `derived_generator` il ruolo della nuova sorgente, in P0 `consumer_input`). Politica obbligatoria alla costruzione del nodo consumatore (`mask.policy_missing`). `check_edit_mask(image, edit_mask)` controlla la geometria prima del calcolo (`mask.edit_geometry`).

### 11.2 Primitive

- **Fusione per campione** (`mask_blend_sample`, nome proposto): funzione pura scalare `(x, z, m, inv_x, inv_z) → (y, inv_y)`, `x`, `z` in f64 forniti dal chiamante, `m` dalla `edit_mask` convertita da f32 a f64 (esatta). `m = 0` → `y = x`, `inv_y = inv_x`, per copia; `m = 1` → `y = z` per copia, `inv_y = inv_x ∪ inv_z`; altrimenti `d = fl(z − x)`, `q = fl(m·d)`, `y = fl(x + q)` in f64, in quest'ordine, senza contrazione, `inv_y = inv_x ∪ inv_z`. Nessun arrotondamento al `sample_type` (lo fa il chiamante una volta); nessuna varianza né riga in ingresso o in uscita. La maschera entra nei campioni una sola volta, qui; il consumatore la porta nella varianza e nelle righe con i propri coefficienti, mai di nuovo sui campioni. Sui pixel invalidi il chiamante scrive campione e varianza `NaN` (ADR-03.a).
- **Selezione** `m ≥ t`, con `t` dichiarato dal consumatore; nessun effetto sull'invalidità.
- **Riga della fusione** `ρ_y = (1 − m)·ρ_x + m·ρ_z` (ADR-17.b §b.1, regola della catena), regola per chi calcola le righe.
- **Predicato delle sorgenti condivise** (`mask_shares_source`, nome proposto): vero se le lineage del nodo maschera e del nodo dati hanno almeno una sorgente comune di ADR-17.b §b.1. Sorgenti di un nodo: i digest dei file immagine fra i suoi antenati (input dei nodi che decodificano o importano un'immagine: light, frame dei master, immagini importate); un file non immagine (pack, lista, maschera importata) non è una sorgente. Visita iterativa degli ingressi con `get_node`, ogni nodo una volta, nessuna API nuova dello store. Una maschera dipinta non ha sorgenti, quindi il predicato è falso. Una sola implementazione: i consumatori la chiamano per `variance.fixed_weight_approximation` e per la selezione dipendente dai dati (M3.i, M3.m).

### 11.3 `mask.apply`

- Ingressi `x` (originale), `z` (elaborata), `mask`. Controlli (§10.2): geometria, layout, piani, `sample_type`, unità e coverage di `x` e `z` uguali (coverage entrambe assenti o identiche bit per bit), `check_edit_mask`, riga `mask_apply` di §b.14 (fase `prestacked`, `linear` e `nonlinear`; J0t).
- Campioni e invalidità: la primitiva di §11.2 per pixel e piano, un solo arrotondamento al `sample_type` d'uscita. Coverage d'uscita = quella comune.
- Linearità d'uscita (proprietà della voce del registro, punto 72 a): `linear` solo se `x` e `z` sono `linear`, altrimenti `nonlinear`.
- Varianza: `x` o `z` senza piano `VARIANCE` → uscita senza piano (`variance.absent` derivato), mai un piano parziale; piano presente con portata assente → `var.scope_unknown_input` prima di ogni calcolo. Con le righe, `m` costante:
  - **`z` funzione per pixel di `x`** (ogni operatore del cammino da `x` a `z` dichiara nella voce del registro la proprietà «per pixel», verificata dalla suite di conformità, punto 72 a): `J_y = (1 − m)·I + m·J_p`, con `J_p` il prodotto dei Jacobiani per pixel del cammino (righe esposte da M3.k, OK2); `Cov(y_p) = J_y Σ_p J_yᵀ` col solo blocco del pixel, nessun riferimento, ammesso su `marginal`. Fatto (ADR-17.b §b.7): `ρ_y = J_y·ρ_x`, quindi `Σ_s ρ_y ρ_yᵀ v_s = J_y Σ_p J_yᵀ`. In mono `Var(y_p) = ((1 − m) + m·f'(x_p))²·Var(x_p)`.
  - **Altrimenti** (`z` spaziale o di un altro ramo): `Var(y_p) = Σ_s ρ_{y_p,s}² v_s` e il blocco fra canali dalle righe di `x` e `z` composte fino alle sorgenti (G7 di M3.g, tipo «riga» di M3.d); per ingressi che discendono da una pila `Cov(x_p, z_p)` e le covarianze fra pixel dal fornitore H7c di M3.h (O6), con il termine dei master comuni (punto 65 b), mai dalle sole righe di G7; ingresso `marginal` senza riferimento → `var.marginal_input`.
  - Ordine numerico: coefficienti `a = fl(1 − m)`, `b = m` in f64; ogni termine in f64 nell'ordine di ADR-17.b §b.10, un solo arrotondamento al tipo d'uscita.
- Portata d'uscita (proprietà della voce): `independent` se `x` e `z` sono `independent` e `J_p` è diagonale (o il caso è il secondo con ingressi `independent`); altrimenti `marginal` col blocco fra canali (ADR-17.b §b.7).
- `measure` = `merge_measure(x, z)` più `variance.fixed_weight_approximation` se l'uscita ha un piano di varianza e il predicato di §11.2 è vero per (`mask`, `x`) o per (`mask`, `z`). Un codice memorizzato a monte, compreso quello di protezione dell'antenato lineare di M3.l (punto 35), passa senza regole di M3.j.
- Righe dell'uscita esposte come funzioni pure (ADR-17.b §b.1). Memoria: residenza intera di `x`, `z`, maschera e uscita; righe valutate per pixel, nessun buffer di righe; il piano è in ADR-06 «Estensione M3.j» (J0e).
- Copre l'applicazione con maschera di C-09 campo 7 (curve e stretch di M3.k, F-POST-02.a).

## 12. Test pianificati

| ID | Unità | Verifica | Classe e criterio |
|---|---|---|---|
| T-M3A-TYP-09 | J2 | Tipi distinti, `check_edit_mask` (ADR-03.b §b.10) | B |
| T-M3A-TYP-10 | J2 | `mask_info` con la tabella emendata (§8.2, J0e) | B |
| T-M3J-TYPE-01 | J2 | Conversione raster ↔ `edit_mask`: `−0`, 0, 1, `nextafter(1, 2)`, `NaN`, ±Inf; raster con HDU `INVALID`, `VARIANCE` o `COVERAGE`, `BITPIX` diverso, più piani; `mask_ref` senza politica | B |
| T-M3J-RES-01 | J2r | `recipe_graph::resolve` iterativa: uscita identica (ordine, chiavi) su tutte le ricette dei test esistenti; catena più profonda dello stack dei thread senza crash; `dag.cycle` e `dag.missing_parent` con gli stessi contesti; voce che cita per chiave un nodo dello store (P-D): chiave uguale a quella della ricetta completa, nodo assente → `dag.missing_parent` da `apply_recipe` | B |
| T-M3J-EVT-01 | J3 | Ogni campo mancante, in più, non finito, fuori dominio, uno alla volta; ogni limite di §6.1 al confine e al confine + 1 senza allocazione (contatore del pool); revisione `N` e `N + 1`; revisione diversa da padre + 1 (sulla voce precedente e sul nodo letto dallo store); costo `K_ev` e `K_ev + 1` sulla funzione pura; stessa sequenza → stessa chiave; evento in più o permutato → chiave diversa | B |
| T-M3J-RAST-01 | J4 | Brush e poligono contro l'oracle intero di J1a: 0 differenze; esempi di §6.2; centri sui lati e sui vertici; autointersezioni; figure fuori immagine; degeneri; coordinate e raggi al confine dei limiti, dove interi a 64 bit andrebbero in overflow | B |
| T-M3J-RAST-02 | J4, J8a | Versione ignota → `mask.rasterizer_version` senza raster; nodo v1 riletto dopo l'aggiunta di una versione di test; ricostruzione dichiarata = catena nuova con revisioni e provenance | B |
| T-M3J-EDIT-01 | J5a | Morfologia contro forza bruta, quattro operazioni, bordi, costante preservata | B |
| T-M3J-EDIT-02 | J5a | Invert, combine, opacity secondo §9.2; `α` ∈ {0, 1/2, 1, `2^−60`, `1 − 2^−53`}; zeri `+0` | E, B |
| T-M3J-FEAT-01 | J5b | Feather secondo §9.2 (i), (ii), (iii); `r` = 1 con il profilo di §6.2; `r` ≥ larghezza | E, B |
| T-M3J-GEN-01 | J6b | Luminanza su gradiente mono e RGB, lineare e non lineare, contro l'oracle; conteggi fuori da `[black, white]`; pixel invalidi con `invalid_value` 0 e 1; `lin` assente | E, B |
| T-M3J-GEN-02 | J6a, J9a | Dischi contro l'oracle per ogni stato della stella; geometria diversa; nel nodo: lista della pila accettata, lista di un light per la pila → `mask.source_lineage`, lista di un light per quel light accettata; zero stelle a monte propagato | B |
| T-M3J-GEN-03 | J7 | Oggetto e sfondo su scene separabili: appartenenza esatta; invalidi, coverage parziale, `b̂` non finito; varianza assente → `mask.source_variance_absent` senza raster | B |
| T-M3J-NODE-01 | J8a | Ogni parametro (evento, maschera precedente, generatore, versione, politica nei consumatori) cambia la chiave; un cambio della maschera rinnova solo i discendenti (§7.12 invarianti 1, 2) | B |
| T-M3J-PERS-01 | J8b, J9a, J9b | Riapertura: stesso digest; artefatto intermedio rimosso e recovery → `mask.input_absent` senza prenotazioni; R2 → raster bit-identico, antenati nella provenance; `other` senza slot → `mask.input_absent`, poi slot e R2; undo/redo → raster della revisione (§7.12 invarianti 5, 8) | B |
| T-M3J-ASSET-01 | J8b, J9b | §8.3 asset congelato (pubblicato, `mask.asset_digest`, ricalcolo R2, `mask.asset_missing` con causa); import: `input.missing`, `mask.import_unit`, `mask.raster_format`; mai un'altra sorgente; asset non rimosso dalla recovery | B |
| T-M3J-MEM-01 | J8a, J8b, J9a, J9b, J11 | Piano di memoria di ogni job: minimo − 1 → stop prima di ogni prenotazione; minimo → esecuzione | B |
| T-M3J-JOB-01 | J8a, J8b, J9a, J9b, J11 | Voci del registro nella suite di conformità (T-M3BASE-01…23 per voce; la 23 vale per `mask.apply`) | B |
| T-M3J-REP-01 | J8b, J9a | Report e provenance di §10.4 | B |
| T-M3J-REF-01 | J10 | Geometria diversa, nodo non maschera, politica assente, trasformazione non identità | B |
| T-M3J-CYC-01 | J10 | Auto-riferimento, maschera derivata dal consumatore, combinazione reciproca → `dag.cycle`, nessun nodo nello store; padre assente → `dag.missing_parent` da `put_node` e `apply_recipe` | B |
| T-M3J-REORD-01 | J10, J12 | `frozen_asset` → stessa chiave; `derived_generator` → catena rigenerata con revisioni invariate e provenance; dipinta, importata o `background` con `derived_generator` → `mask.policy_kind`; ruolo mancante → `mask.reorder_source`; nessuna politica → stop | B |
| T-M3J-APPLY-01 | J11 | Selezione per copia (`m = 0` con `z` invalido, `m = 1`, `−0` conservato), invalidità, primitiva contro l'oracle, nessun arrotondamento al `sample_type` nella primitiva; varianza e blocco contro l'oracle delle righe (per pixel, mescolamento, master comuni); `fixed_weight_approximation` con maschera da `x`, da `z`, da un ramo fratello, assente con maschera indipendente o dipinta; `marginal` per pixel accettato, spaziale → `var.marginal_input`; senza varianza → nessun piano; portata assente → `var.scope_unknown_input`; codice memorizzato a monte conservato; predicato vero e falso sulle lineage di J1b | B, E |
| T-M3J-GMASK-01 | J12 | G-MASK end-to-end: trasporto, lineage, riapertura, undo | B |
| T-M3J-FBK-01 | J12 | T-FBK-01 parte M3.j: guasti sul percorso del prodotto, nessun percorso alternativo (contatore del `fault_injector`) | B |

## 13. Modifiche ad altri documenti

- J0e: ADR-03.b §b.7 (tabella di `mask_info` di §8.2; frase della persistenza «C-11, ADR-04.b e M3.j» → C-11 e «Estensione M3.j» di ADR-04); ADR-03.b §b.9 o §b.16 (codici nuovi di §10.2); ADR-04 «Estensione M3.j» (catena, R2, asset congelato, recovery invariata); ADR-05.a (terza forma di `recipe_input`, P-D; risoluzione iterativa, P-B); ADR-06 «Estensione M3.j» (piano di memoria dei job); `docs/test-matrix.md` (ID di §12).
- J0t, dopo H0 e K0: ADR-03.b §b.14 (righe `mask_luminance`, `mask_stars`, `mask_object`, `mask_apply` di §2.4 e §11.3); ADR-17.b §b.8 (riga di `mask.apply`).
- Nessun codice di limitazione nuovo in ADR-03.b §b.13 (L11 = D).
- ADR-10, sezione «Maschere» (J0, dopo G0b e K1).

## 14. Limiti dichiarati

- Invert non involutivo per `m` < 1/2 (§6.5).
- Classificazione di `object` col fondo validato su light `independent` (§3).
- Stelle non rilevate assenti dalla maschera stellare (§3).
- Solo la trasformazione identità (H-REORD); il crop della mitigazione del piano master riga 2847 non serve in P0 (piano §12).
- Ripetizione R2 fino a `(N − 1)·K_ev` unità di costo (§6.3).
- Garbage collection con lease degli asset: limite del prodotto, nessuna slice (punto 55 a).

## 15. Rinvii

| Cosa | Dove | ID |
|---|---|---|
| Brush, poligono, morfologia, feather nell'interfaccia; anteprima, tile e cache del raster | M4.e | F-POST-08.a.2 |
| Maschere per canale, segmentazione avanzata, colore selettivo | M6.d | F-POST-08.b |
| Maschera nell'export, alpha da `edit_mask` | M3.s | C-10.b |
| Legame relativo della sorgente, controllo alla pubblicazione del candidato, riordino nel planner | M3.r | F-ANA-04.a (P-REORDER) |
| Uso delle maschere nei consumatori | M3.i, l, m, n, o | F-POST-03.a, 09.a.1, 10.a.1, 11.a.1, 12.a.1 |
