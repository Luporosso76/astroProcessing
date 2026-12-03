# Contratto C-11: maschere fotografiche

Stadio: C-11 (registro riga 3442, stadio `M3.entry`; `decided_by` ADR-03.b, riga 4126; testo §10.12, righe 1550-1566). Requisito: F-POST-08.a.1 (riga 3236; famiglia F-POST-08, riga 1887); controllo G-MASK (riga 3567); uscita §21.5 (riga 2692). Archi: F-POST-08.a.1 `requires_all` F-POST-02.a, C-11 (righe 3805-3806); F-POST-08.a.1 `requires_when` F-REG-01 con P-STAR-MASK (riga 4409); G-MASK `requires_all` F-POST-08.a.1 (riga 4380). Testo normativo: §7.14 (righe 866-877), §7.12 invarianti 2, 5, 8, 13, 14, §11.11 riga «Maschera derivata dopo un riordino» (riga 1988), §14.3 (riga 2293). Dipendenze fra contratti: [ADR-03.b](ADR-03-pixel-maschere.md) §b.4, §b.5, §b.7, §b.13, §b.14; [ADR-05.a](ADR-05-dag-provenance.md) (nodo, chiave, `dag.cycle`); [ADR-04](ADR-04-persistenza.md) (recovery, snapshot, `cache.rebuild`); [ADR-09.b](ADR-09-algoritmi.md) §b.2 riga j, §b.3, §b.4 riga C-11; [ADR-17.b](ADR-17-varianza.md) §b.1, §b.7, §b.8, §b.10; [BASE](BASE-confini.md) (obblighi dei job). Unità: J0 di `plans/M3j.md`.

Decisioni applicate: punto 79 di `docs/decisions/M3-interfacce.md` (L1 = D con R2; L2, L4, L5, L7, L8, L9, L10, L11 = D, L13 = A con P-B e P-D, L15 = A), punti 29, 55, 65 b, 67, 111 f; L3, L6, L12, L14 di `docs/decisions/M3j-lacune.md`. Ogni clausola è una **regola** (vincolo del prodotto, verificato dal test indicato), un **fatto** (con derivazione o fonte) o un'**ipotesi** (dichiarata, con il test o il limite che la riguarda). I fatti numerici di §6.1 e gli esempi di §6.2 li verifica `python3 -S tools/c11_conti.py`.

Fuori da C-11, ognuno con stop o motivo dichiarato: interfaccia, anteprima, tile e cache del raster per il viewer (F-POST-08.a.2, M4.e); maschere per canale, segmentazione avanzata, colore selettivo (F-POST-08.b, M6.d); trasformazioni di coordinate diverse dall'identità (`mask.transform_unsupported`); export della maschera e alpha (C-10.b, M3.s); legame relativo della sorgente nella ricetta e controllo alla pubblicazione del candidato (F-ANA-04.a, M3.r); garbage collection con lease degli asset (limite del prodotto, punto 55 a); gli operatori dei consumatori (M3.i, l, m, n, o), che usano le primitive di §11.

## 1. Problema matematico

Una maschera è un campo `m : Ω → [0, 1]` sui pixel `Ω = {0, …, W − 1} × {0, …, H − 1}` di un'immagine, rappresentato in f32, un solo piano che vale per tutti i piani dell'immagine (ADR-03.b §b.7). Pesa o seleziona l'effetto di un consumatore: fusione `y = x + m·(z − x)` fra un'immagine originale `x` e un'elaborata `z` (§11), oppure selezione `m ≥ t`. Non è una stima: è una preferenza (dipinta, importata) o una classificazione su grandezze di altri contratti (luminanza di C-09, lista stelle di C-04, piano di varianza, fondo di M3.e), senza stimatori propri (ADR-09.b §b.2 riga j).

Origini (§7.14): dipinta (`mask.paint`), importata (`mask.import`), derivata da un generatore (`mask.derive`), combinata (un evento che cita un'altra maschera). Una maschera è una **catena** di nodi (L1 = D): una radice (`mask.paint` vuota, `mask.derive`, `mask.import`, `mask.freeze`) seguita da nodi `mask.paint` con un solo evento ciascuno; la maschera di un nodo è il risultato della radice più gli eventi fino a quel nodo, nell'ordine della catena, e la sua revisione è quella della radice più il numero di quegli eventi (§8.2).

## 2. Dominio, unità e prerequisiti

### 2.1 Unità e coordinate

- Regola: valori adimensionali; artefatto FITS mono f32 con `BUNIT = 'dimensionless'` (il lettore FITS confronta senza distinzione di maiuscole), senza HDU di estensione (`INVALID`, `VARIANCE`, `COVERAGE`, `CHANCOV` o altre) (L3 = A).
- Regola: coordinate degli eventi in interi a virgola fissa, `Q` unità per pixel (§6.1); il centro del pixel `(i, j)` sta in `(Q·i, Q·j)` (decisione 4, base 0); `x` lungo le colonne, `y` lungo le righe, `y` crescente verso il basso.
- Regola: raggi del brush in unità; raggi di morfologia e feather in pixel interi.

### 2.2 Nodi e ricetta

| Operatore | Ingressi | Parametri (JCS, nella chiave) |
|---|---|---|
| `mask.paint` radice | nessuno | `schema`, `revision = 1`, `rasterizer`, `geometry` `{width, height}`: interi, `1 ≤ width ≤ L_ax`, `1 ≤ height ≤ L_ax`, `width·height ≤ max_pixels` (§6.1); lato 0 → `mask.event_invalid`, oltre → `limit_exceeded`, `mask.event_limit` |
| `mask.paint` evento | `previous` (maschera precedente); `other` per `combine` e `opacity` | `schema`, `revision`, `rasterizer`, `event` (§2.3) |
| `mask.derive` | sorgenti del generatore (§2.4) | `schema`, `revision = 1`, `generator` con i parametri di §10.3 |
| `mask.import` | file (input originale) | `schema`, `revision = 1`, `declared_unit` ∈ {`dimensionless`, `null`} (§8.4) |
| `mask.freeze` | `source` (maschera) | `schema`, `revision` = quella della sorgente, `source_digest` (SHA-256 dell'artefatto raster della sorgente); radice di una catena (§8.2) |
| `mask.apply` | `x`, `z`, `mask` | `policy`, `transform`, `source_role` (§11.1, §11.3) |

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
| `stars` | `image`, `star_list` | `prestacked` (lista della pila) e `calibrated` (lista di quel light); ingresso `lin = linear`, controllato come `linear_ancestor_required` (`nonlinear` o assente → `op.linear_ancestor_missing`) | lista `astro.stars.v1` dell'immagine sorgente (L12, punto 29), detection e non fondo |
| `object` | `image` | `prestacked`; ingresso `lin = linear`, come per `stars` (E5 di C-04 vuole un ingresso lineare) | valore del fondo della funzione pura di M3.e (L6, punto 29), piano `VARIANCE` obbligatorio |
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
| `max_pixels` | `2^28` = 268435456 px | fatto: `max_pixels` (`input_format.hpp:21`); tetto di `width·height` della radice `mask.paint` (§2.2) |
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

- **Morfologia** (J5a). Elemento strutturante piatto `D_ρ = {(dx, dy) ∈ ℤ² : dx² + dy² ≤ ρ²}`. `erode`: `m'(p) = min` di `m(p + q)` su `q ∈ D_ρ` con `p + q` nell'immagine; `dilate`: `max` sullo stesso insieme; `open` = `dilate(erode)`, `close` = `erode(dilate)`, stesso `ρ`. Bordi: i vicini fuori dall'immagine non entrano (equivale a imbottire con l'elemento neutro, 1 per `min` e 0 per `max`), quindi una costante resta costante. Esatta, valori in `[0, 1]`. Regola, algoritmo (rende vero il costo di §6.3): `D_ρ` è l'unione delle `2ρ + 1` corde orizzontali `dy ∈ [−ρ, ρ]` di semiampiezza `h(dy)` = massimo intero con `h² ≤ ρ² − dy²` (in interi); per ogni riga d'uscita `y` e ogni `dy` con `y + dy` nell'immagine, un filtro 1D di `min` (o `max`) sulla riga `y + dy` con finestra `[x − h(dy), x + h(dy)]` ristretta alla riga, a coda monotona (costo ammortizzato costante per pixel), combinato col valore corrente con `min` (o `max`). Lavoro per pixel proporzionale a `2ρ + 1`, memoria aggiuntiva di una riga; risultato uguale alla definizione bit per bit. `ρ = 0` è l'identità (solo per `rho_open` e `rho_bg`, §10.3).
- **Invert.** `m' = fl32(1 − m)`, calcolato come `fl32(fl64(1 − m))`. Fatto: il doppio arrotondamento è innocuo (`p_dr`), quindi il risultato è l'arrotondamento corretto di `1 − m`, in `[0, 1]` per monotonia. Non è un'involuzione esatta per `m` < 1/2 (per esempio `m = 2^−30` dà 1): limite dichiarato.
- **Combine.** `union` = `max(m_a, m_b)`, `intersection` = `min(m_a, m_b)`, esatti; `product` = `fl32(m_a·m_b)` col prodotto f64 esatto (48 bit di mantissa ≤ 53), quindi un solo arrotondamento corretto. `m_a` è `previous`, `m_b` è `other`.
- **Opacity.** C-11 campo 6 scrive `m_out = clip((1 − α)·m_a + α·m_b, 0, 1)`. Regola: sequenza f64 `a₁ = fl(1 − α)`, `p₁ = fl(a₁·m_a)`, `p₂ = fl(α·m_b)`, `s = fl(p₁ + p₂)`, `m_out = fl32(s)`, senza contrazione (ADR-07.a). Fatto: `0 ≤ s ≤ 1` sempre. `p₁ ≤ a₁` e `p₂ ≤ α` per monotonia (`m_a`, `m_b` ≤ 1); con `α` ≥ 1/2, `1 − α` è esatto (Sterbenz) e `a₁ + α = 1`; con `α` < 1/2 l'errore di `a₁` è al più `e_op`, `p₁ + p₂ ≤ 1 + 2^−54` e il valore più vicino è 1, perché il primo f64 sopra 1 è `1 + 2^−52`. Quindi il clip della formula è l'identità sul dominio e non si implementa: si scrive come parte della formula e la sua inattività è un fatto dimostrato (risolve il contrasto con ADR-03.b §b.7, punto 79). Il controllo d'intervallo di `edit_mask` resta su ogni valore scritto: un valore fuori è un difetto, `mask.edit_range`, mai corretto.
- **Zeri.** Regola: ogni operatore sulle maschere scrive `+0` dove il risultato vale zero; un `−0` letto vale 0 (un `−0` arriva solo da un raster importato, perché JCS scrive `0`).

### 6.6 Feather (L5 = A, punto 79)

- Regola: `k = 3` passate orizzontali, poi `k` verticali, di un filtro a scatola di semiampiezza `r` (larghezza `2r + 1`). Ogni passata: per ogni pixel, `X_q = m_q·2^149` (intero esatto) per i `n` campioni della finestra dentro l'immagine; `S = Σ X_q` in interi esatti a 192 bit (`S_fe`), con finestra scorrevole (somma e sottrazione esatte, costo `O(1)` per pixel); risultato `fl32(S / (n·2^149))`, arrotondamento corretto al più vicino, pari in caso di parità, subnormali compresi. Bordi rinormalizzati: `n` conta i soli campioni dentro l'immagine.
- Fatto: `0 ≤ S/(n·2^149) ≤ 1`, 0 e 1 rappresentabili e arrotondamento monotono, quindi ogni passata resta in `[0, 1]` senza clip; una costante resta esatta (`S = n·X`).
- Fatto, profilo di riferimento: su un gradino 0 → 1 dritto, lontano dai bordi, il valore esatto alla distanza `d` dal primo pixel a 1 è `P(U₁ + U₂ + U₃ ≤ d)` con `Uᵢ` uniformi indipendenti su `{−r, …, r}`; con `r = 1` dà i valori dell'esempio di §6.2. Sullo spigolo di un rettangolo il profilo esatto è il prodotto dei due profili di bordo (filtro separabile).
- Il feather non chiama `exp`: J5b non dipende da M3.k.

### 6.7 Varianza

Le maschere non hanno varianza. La varianza dei consumatori è in §11.3.

## 7. Maschere, metadati e bordi

- Regola: la maschera di invalidità resta separata e prevale (§10.12 campo 7, nota finale). Nella fusione `inv_y = inv_x ∪ (m > 0 ? inv_z : ∅)`: un pixel invalido di `x` resta invalido anche con `m = 1`; un `z` invalido non invalida dove `m = 0`, perché lì l'uscita è `x` per selezione.
- Regola (L7 = B): un generatore che legge i campioni di un'immagine (`luminance`, `object`) scrive, sui pixel della sorgente con almeno un piano invalido, il valore del parametro obbligatorio `invalid_value` ∈ {0, 1}, senza default (`mask.param.invalid_value` se manca); il report conta `invalid_source_pixels`. `stars` legge di `image` solo i metadati (digest, geometria, fase, linearità), non i campioni: non ha `invalid_value`, e le stelle sature, i cui pixel possono essere invalidi (bit `saturated`), entrano coi loro dischi (§10.3). La coverage non entra nella classificazione: un pixel valido con coverage in `(0, 1)` si classifica come gli altri; coverage 0 porta `support_incomplete` (ADR-03.b §b.6) ed è un pixel invalido.
- Regola: la maschera conserva la revisione e le sorgenti con le loro revisioni in `mask_info` (§8.2); bordi del brush e del poligono in §6.4, della morfologia e del feather in §6.5 e §6.6.
- Regola: un raster letto (artefatto o import) passa dalla conversione controllata di J2: FITS mono f32 (`layout = mono`, `BAYERPAT` assente, scala identità: `BSCALE = 1` e `BZERO = 0` o assenti), `BUNIT = 'dimensionless'`, nessuna HDU di estensione (§2.1), altrimenti `unsupported`, `mask.raster_format` (su file ben formati: HDU di estensione riconosciuto dai contratti, cioè `INVALID` e `VARIANCE` di ADR-03.a, `COVERAGE` di ADR-03.b, `ADR-03-pixel-maschere.md:345` e `385`, `CHANCOV` di ADR-17.b §b.4, `ADR-17-varianza.md:256`; `BITPIX ≠ −32`, più piani, `BAYERPAT`; conversione in memoria di un `image` con scala non identità). Sul file FITS il lettore ferma prima e i suoi stop si propagano: `BITPIX` float con scala non identità (`unsupported`, `fits.float_scaling`, `fits_scan.cpp:348-349`), `BITPIX = 64` con scala non identità (`unsupported`, `fits.int64_scaling`, `fits_scan.cpp:342-343`), HDU di estensione che non riconosce (`unsupported`, `fits.extension_kind`, `fits_scan.cpp:307-309`), estensione con geometria o codifica non ammesse (`invalid_input`, `fits.extension_geometry`, `fits.extension_encoding`, `fits_scan.cpp:314-327`). Limite del codice attuale, non regola: il lettore di oggi riconosce solo `INVALID` e `VARIANCE` (`fits_scan.cpp:307`), quindi `COVERAGE` e `CHANCOV` si fermano per ora con `fits.extension_kind`; ogni valore `NaN`, ±Inf o fuori `[0, 1]`: `mask.edit_range`.

## 8. Determinismo

### 8.1 Versione del rasterizzatore

- Regola: `rasterizer` identifica il motore degli eventi (brush, poligono, morfologia, feather, invert, combine, opacity, L2 punto 79), non solo la rasterizzazione. L'unica versione è `astro.mask_raster.v1`; una versione ignota dà `unsupported`, `mask.rasterizer_version`, prima di ogni allocazione del raster; nessuna versione si sostituisce a un'altra.
- Regola (§7.14): se nasce una versione nuova, i nodi v1 restano leggibili ed eseguibili con v1 (la versione è nella chiave). La ricostruzione dichiarata con una versione nuova è una catena nuova (nodi nuovi, revisioni e provenance proprie), mai la riscrittura di un nodo.
- Fatto: stessa catena → stesso raster, bit per bit, su ogni backend: predicati interi esatti, `min`, `max`, somme intere esatte, operazioni con arrotondamento corretto in ordine fissato. Nessun seed: nessun metodo stocastico.

### 8.2 `mask_info` (L2 = A, punto 79)

| Campo | Regola |
|---|---|
| `kind` | quello della radice (`mask.paint` → `painted`, `mask.import` → `imported`, `mask.derive` → `derived`); `combined` se un evento della catena cita un'altra maschera (`combine`, `opacity`); la radice `mask.freeze` ha il `mask_info` della sorgente e una catena sopra di essa parte da quello |
| `revision` | revisione della radice + numero di eventi della catena; radice `mask.paint`, `mask.derive`, `mask.import` = 1, radice `mask.freeze` = revisione della sorgente (§2.2); coincide con la regola locale di §2.3 |
| `rasterizer` | presente se e solo se la catena ha almeno un evento o `kind = painted` |
| `sources` | sorgenti della radice (per `derived` gli ingressi del generatore nell'ordine di §2.4: il primo è l'immagine classificata per `luminance`, `stars` e `object`, e per `background` sono maschere, ciascuna con la sua revisione; vuote per `painted` e `imported`; per `mask.freeze` quelle della sorgente) più le maschere citate da `combine` e `opacity`, ciascuna con la sua revisione; per una sorgente non maschera la revisione è assente e conta la chiave del nodo. La maschera precedente della catena non è una sorgente |

`mask_info` è una funzione pura dei nodi della catena: uguale dopo la riapertura. Violazione: `invalid_input`, `mask.info`. La tabella di ADR-03.b §b.7 si emenda in J0e.

### 8.3 Persistenza e ricostruzione (L1 = D, L1-R = R2)

- Regola: l'autorità del log sono le righe immutabili di `nodes`, confermate nella transazione di `apply_recipe` (§7.14: il database conferma il record dopo la persistenza). Undo e redo spostano gli snapshot senza riscrivere `nodes` (ADR-04); la revisione segue la catena.
- Regola, ingresso mancante: artefatto `present` assente per `previous`, `other`, la sorgente di `mask.derive` o di `mask.freeze` → `io`, `mask.input_absent`, col nome dell'ingresso e la chiave del padre, prima di ogni prenotazione. Nessuna ricostruzione automatica (ADR-04: la recovery propone, nessun percorso ricostruisce da solo).
- Regola, ricostruzione R2: solo su richiesta esplicita del chiamante (opzione `rebuild_chain` della richiesta del job, fuori dalla chiave, scritta nella provenance, come `cache.rebuild`). Il job risale la catena lungo `previous` con un ciclo, al più `N − 1` passi, fino al primo antenato con artefatto presente (o alla radice `mask.paint` vuota); una radice `mask.derive`, `mask.import` o `mask.freeze` senza artefatto non si ripete dentro R2: `mask.input_absent` con la sua chiave, e il chiamante la riesegue sul suo slot (`mask.freeze` con la regola dell'asset congelato, sotto) prima di chiedere R2; ripete gli eventi con le stesse funzioni del percorso incrementale in un solo raster di lavoro; pubblica solo l'artefatto del nodo richiesto; gli antenati ripetuti stanno nella provenance e i loro artefatti restano assenti. Un `other` o una sorgente non maschera senza artefatto non si ripete: `mask.input_absent` con la sua chiave; se nessuno slot ha quel nodo come target, il chiamante crea lo slot e chiede R2 su di esso. Nessuna ripetizione annidata. Fatto atteso, verificato da T-M3J-PERS-01: raster bit-identico a quello incrementale.
- Regola, asset congelato (L9 = A): con l'artefatto di `mask.freeze` mancante il job si riesegue sul suo slot (la recovery marca e non riesegue): artefatto della sorgente presente con digest uguale a `source_digest` → pubblicato bit-identico; digest diverso → `integrity`, `mask.asset_digest`; artefatto della sorgente assente → ricalcolo con R2 (stessa funzione) e pubblicazione solo con digest uguale; ricalcolo impossibile (per esempio immagine della sorgente senza artefatto, `input.missing` a monte) → `integrity`, `mask.asset_missing` con la causa nel contesto. Mai un'altra sorgente. L'asset congelato non lo rimuove la recovery (§7.12 invariante 14; nessuna garbage collection in P0, punto 55 a).

### 8.4 Import (L10 = A)

- Regola: `mask.import` legge un input originale FITS con `BITPIX = −32`, un solo piano con `layout = mono` (`BAYERPAT` assente), scala identità (`BSCALE = 1` e `BZERO = 0` o assenti), senza HDU di estensione (§2.1), altrimenti `unsupported`, `mask.raster_format` (su file ben formati: HDU di estensione riconosciuto dai contratti, `BITPIX ≠ −32`, più piani, `BAYERPAT`; §7). Il lettore FITS ferma prima e i suoi stop si propagano (§7): `fits.float_scaling` (`fits_scan.cpp:348-349`), `fits.int64_scaling` (`fits_scan.cpp:342-343`), `fits.extension_kind` (`fits_scan.cpp:307-309`), `fits.extension_geometry` e `fits.extension_encoding` (`fits_scan.cpp:314-327`). Il parametro obbligatorio `declared_unit` vale `dimensionless` o `null`; mancante, di tipo sbagliato o con un altro valore → `invalid_input`, `mask.param.declared_unit`. `BUNIT` presente: il lettore FITS lo interpreta prima (`fits_header.cpp:330`, confronto senza distinzione di maiuscole); un valore che non riconosce si ferma lì con `unsupported`, `fits.bunit`; `dimensionless` è accettato con entrambi i valori di `declared_unit` (nessun conflitto possibile: è l'unica unità ammessa); `ADU` o `ELECTRON` → `incompatible`, `mask.import_unit`. `BUNIT` assente: `declared_unit` deve valere `dimensionless`; `null` → `metadata_missing`, `mask.import_unit`. Nessuna scala implicita da interi. Valore fuori `[0, 1]` → `mask.edit_range`. Originale assente → `io`, `input.missing`.

### 8.5 Cicli e riordino (L8 = A)

- Regola: i cicli li rifiuta `recipe_graph::resolve` (`graph`, `dag.cycle`): maschera che dipende da sé, dal consumatore o da una combinazione reciproca. Nello store un ciclo non si esprime con chiavi di contenuto; un padre assente dà `graph`, `dag.missing_parent` (`put_node`, `apply_recipe`). Nessun controllo alla pubblicazione del candidato (M3.r).
- Regola, funzione di riordino (pura, offerta a M3.r): riceve la `mask_ref`, le specifiche della catena dalla radice al nodo citato e le nuove sorgenti per ruolo dal chiamante; dà uno degli esiti:
  - politica assente → `invalid_input`, `mask.policy_missing`; trasformazione diversa da `identity` → `unsupported`, `mask.transform_unsupported`;
  - `frozen_asset` → conservata: stessa chiave, stesso raster;
  - `derived_generator` → rigenerata: radice `mask.derive` con le nuove sorgenti, poi gli stessi eventi con `previous` rifatto e `other` invariati, revisioni invariate; restituisce le voci di ricetta (che citano per chiave i nodi invariati, P-D) e la provenance con vecchie e nuove sorgenti;
  - `derived_generator` su una catena con radice diversa da `mask.derive`, o con generatore `background` → `invalid_input`, `mask.policy_kind` (radici `mask.paint`, `mask.import`, `mask.freeze` e il generatore `background` ammettono solo `frozen_asset`; una catena `mask.derive` con eventi `combine` od `opacity` ammette `derived_generator`, con `other` invariati);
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
- **Feather** (T-M3J-FEAT-01): E. (i) Tolleranza 0, bit per bit, contro l'oracle che riesegue in razionali la sequenza di §6.6 (somme esatte e un arrotondamento corretto per passata); (ii) contro il profilo analitico `p` di §6.6, bound analitico (regola 3 di ADR-09.b §b.3): `|v − p| ≤ ((1 + u_32)^3 − 1)·p` sul bordo dritto e `|v − p| ≤ ((1 + u_32)^6 − 1)·p` sullo spigolo. Derivazione: ogni passata è una media esatta seguita da un arrotondamento corretto, errore relativo ≤ `u_32` su un risultato normale; la media di valori non negativi con errore relativo ≤ `δ` ha errore relativo ≤ `δ`; le passate lungo il bordo vedono una costante e sono esatte; per `r ≤ ρ_max` ogni valore non nullo del profilo e delle passate intermedie è ≥ `(1 − u_32)^6·(2ρ_max + 1)^−6` > `2^−126`, quindi normale, e il bound non ha termini assoluti; (iii) B: nessun valore fuori `[0, 1]` sui casi avversi (tutto 1, `nextafter(1, 0)`), costante preservata ai bordi.
- **Generatori**: `luminance` (T-M3J-GEN-01) E, tolleranza di C-09 per `I` composta con la regola 2 per la normalizzazione (§10.3), conteggi B; `stars` (T-M3J-GEN-02) B, dischi esatti; `object` e `background` (T-M3J-GEN-03) B, appartenenza esatta su scene separabili (un pixel il cui confronto ha l'intervallo dell'oracle a cavallo della soglia esce dalla fixture prima della misura, contato).
- **Fusione** (T-M3J-APPLY-01): B per selezione per copia, invalidità, codici e stop; E per la primitiva con `0 < m < 1` (regola 2 sulla sequenza di §11.2) e per varianza e blocco fra canali (regola I di ADR-17.b §b.10 sulla sequenza di §11.3).
- Tutti gli altri test di §12: B.
- **Costo**: prenotazioni entro il piano di ADR-06 «Estensione M3.j» (J0e; T-M3J-MEM-01); il tempo non ha soglia.
- Nessuna classe S, P, R o C: nessun protocollo preregistrato.

### 9.3 Gate

Gate M3.j (G-MASK; `plans/M3.md` riga 87, §21.5 riga 2692): T-M3J-PERS-01, T-M3J-CYC-01, T-M3J-ASSET-01, T-M3J-REORD-01, T-M3J-GMASK-01, T-M3J-APPLY-01; gli altri test di §12 passati; T-M3J-FBK-01 e T-M3J-JOB-01.

## 10. Failure mode, warning e provenance

### 10.1 Ordine dei controlli

Prima di ogni prenotazione e di ogni lettura di raster: (1) parametri: schema, campi, domini, versione del rasterizzatore, revisione sul padre, limiti (§2.3); (2) ingressi: operatore `mask.*` dei riferimenti, presenza degli artefatti, geometria; per i generatori fase e linearità (riga di §b.14), varianza, lineage e geometria della lista; (3) costo (§6.3); (4) piano di memoria (ADR-06, J0e). Poi la prenotazione, la lettura e il calcolo.

### 10.2 Stop

| Condizione | Categoria | Codice | Test |
|---|---|---|---|
| Campo dell'evento mancante, in più, di tipo sbagliato, non finito o fuori dominio; `value` non f32 esatto; revisione diversa da quella del padre + 1; lato 0 nella `geometry` della radice `mask.paint` | `invalid_input` | `mask.event_invalid` | T-M3J-EVT-01 |
| Coordinate, raggio, punti, byte dei parametri, revisione, `geometry` della radice (`L_ax`, `max_pixels`) oltre i limiti di §6.1; raggio di `stars` oltre `R_max` o non finito; `rho_open`, `rho_bg` oltre `ρ_max` | `limit_exceeded` | `mask.event_limit` | T-M3J-EVT-01, T-M3J-RAST-01, T-M3J-GEN-02, 03 |
| Costo oltre `K_ev` (§6.3) | `limit_exceeded` | `mask.cost_limit` | T-M3J-EVT-01 |
| Versione del rasterizzatore ignota | `unsupported` | `mask.rasterizer_version` | T-M3J-RAST-02 |
| Maschera di geometria diversa dall'immagine o da `previous` | `invalid_input` | `mask.edit_geometry` | T-M3J-REF-01 |
| Valore della maschera `NaN`, ±Inf o fuori `[0, 1]` | `invalid_input` | `mask.edit_range` | T-M3J-TYPE-01 |
| `mask_info` incoerente | `invalid_input` | `mask.info` | T-M3A-TYP-10 |
| Raster ben formato con HDU di estensione riconosciuto dai contratti (§7), `BITPIX ≠ −32`, più piani o `BAYERPAT`; `image` in memoria con scala non identità | `unsupported` | `mask.raster_format` | T-M3J-TYPE-01, T-M3J-ASSET-01 |
| File FITS con `BITPIX` float o 64 e scala non identità; HDU di estensione che il lettore non riconosce; estensione con geometria o codifica non ammesse (a monte, `fits_scan.cpp:348-349` e `307-309`, `342-343`, `314-327`) | `unsupported`; `invalid_input` | `fits.float_scaling`, `fits.int64_scaling`, `fits.extension_kind`; `fits.extension_geometry`, `fits.extension_encoding` propagati | T-M3J-TYPE-01, T-M3J-ASSET-01 |
| `BUNIT` assente senza `declared_unit`; `BUNIT` diverso | `metadata_missing`; `incompatible` | `mask.import_unit` | T-M3J-ASSET-01 |
| Parametro di un generatore, di `mask.import` o di `mask.apply` assente, in più, di tipo sbagliato o fuori dominio | `invalid_input` | `mask.param.<nome>` | T-M3J-GEN-01, 02, 03, T-M3J-ASSET-01, T-M3J-APPLY-01 |
| Nodo citato non `mask.*` | `invalid_input` | `mask.ref_not_mask` | T-M3J-REF-01 |
| `mask_ref` senza politica | `invalid_input` | `mask.policy_missing` | T-M3J-REF-01, T-M3J-REORD-01 |
| `derived_generator` non ammessa per la catena | `invalid_input` | `mask.policy_kind` | T-M3J-REORD-01 |
| Ruolo delle nuove sorgenti mancante o in più | `invalid_input` | `mask.reorder_source` | T-M3J-REORD-01 |
| Trasformazione diversa da `identity` | `unsupported` | `mask.transform_unsupported` | T-M3J-REF-01 |
| Lista stelle di geometria (larghezza, altezza, `roi`) diversa dalla sorgente, o centro di una stella non finito o fuori da `C_max` | `incompatible` | `mask.source_geometry` | T-M3J-GEN-02 |
| Lista stelle non dell'immagine sorgente | `incompatible` | `mask.source_lineage` | T-M3J-GEN-02 |
| `object` senza piano `VARIANCE` | `unsupported` | `mask.source_variance_absent` | T-M3J-GEN-03 |
| Artefatto di un ingresso assente | `io` | `mask.input_absent` | T-M3J-PERS-01 |
| Asset congelato: digest diverso; ricalcolo impossibile | `integrity` | `mask.asset_digest`; `mask.asset_missing` | T-M3J-ASSET-01 |
| `mask.apply`: geometria, layout, piani, `sample_type`, unità o coverage di `x` e `z` diversi | `incompatible` | `mask.apply_mismatch.<campo>` | T-M3J-APPLY-01 |
| Fase o linearità fuori riga (§b.14, J0t): `luminance`, `mask.apply` | `incompatible` | `op.phase_blocked`, `op.linearity_blocked` | T-M3J-GEN-01, T-M3J-APPLY-01 |
| Fase fuori riga o ingresso non `linear` (§2.4, §b.14, J0t): `stars`, `object` | `incompatible` | `op.phase_blocked`, `op.linear_ancestor_missing` | T-M3J-GEN-02, 03 |
| `mask.apply` con piano `VARIANCE` e portata assente | `metadata_missing` | `var.scope_unknown_input` (punto 111 f) | T-M3J-APPLY-01 |
| `mask.apply` con `z` spaziale o di un altro ramo su ingresso `marginal` senza riferimento (pile `median` e `winsorized` comprese, punto 77) | `unsupported` | `var.marginal_input` | T-M3J-APPLY-01 |
| `mask.apply` con `J_p` non diagonale (mescolamento dei canali), un ingresso `rgb` senza blocco e portata non `independent` (§11.3) | `unsupported` | `var.channel_covariance_absent` | T-M3J-APPLY-01 |
| Ciclo nella ricetta; padre assente | `graph` | `dag.cycle`; `dag.missing_parent` | T-M3J-CYC-01 |
| Originale importato assente | `io` | `input.missing` | T-M3J-ASSET-01 |
| Zero stelle o pila `median`/`winsorized` a monte (lista non prodotta da `stack.stars`) | come a monte | `stars.none_detected`, `var.marginal_input` propagati | T-M3J-GEN-02 |
| `object`: fondo di E5 con tutti i nodi non valutabili; somma non finita dei due centrali di una mediana (C-04 §6.1) | `incompatible`; `numeric` | `stars.background_not_evaluable`; `stars.median_sum` propagati | T-M3J-GEN-03 |
| Budget, scratch, piano di memoria | `budget`, `invalid_input` | `sched.job_exceeds_budget`, `resources.planner_input` | T-M3J-MEM-01 |

Ogni stop porta nel contesto i valori che lo motivano (campo, limite, valore, chiave, digest) e nessun percorso alternativo parte (NFR-FBK-01, BASE): una versione ignota non usa la v1, una politica assente non diventa `frozen_asset`, un asset non si rigenera da un'altra sorgente, una varianza mancante non si stima.

### 10.3 Generatori

- **`luminance`**: `I` dalla funzione di C-09 (OK5 di M3.k) per il layout dell'immagine; un layout che C-09 non ammette si ferma col suo codice. Parametri `black` < `white` finiti (`mask.param.black`, `mask.param.white`), `invalid_value`. Valore `fl32(min(max(t, 0), 1))` con `t = fl(fl(I − black) / fl(white − black))` in f64: il clip è parte dichiarata della formula del generatore (mappa su `[0, 1]`), non la correzione di un operatore; il report conta i pixel validi con `I < black` e con `I > white`. `lin` letta dall'immagine (richiesta D1 di M3.k).
- **`stars`**: parametri `k_fwhm` > 0, `f_sat` ≥ 1, `r_fixed` > 0 px, finiti (`mask.param.<nome>`), tutti obbligatori; nessun `invalid_value` (§7). Lineage (L12, punto 29): la lista deve essere quella dell'immagine sorgente: il suo `node_key` è la chiave del nodo che l'ha prodotta (`stack.stars` di M3.h con ingresso la pila sorgente, oppure il nodo di detection di M3.e con ingresso il light sorgente) e il digest dell'immagine nel documento (campo `light_digest` di C-04 §7.1, che M3.h scrive anche per la pila) è quello dell'artefatto della sorgente, altrimenti `mask.source_lineage`. Geometria (`frame` `{width, height, roi}`) uguale, altrimenti `mask.source_geometry`. Dischi di valore 1 su fondo 0: stella `measured` → centro `(x, y)`, raggio `⌈fl(k_fwhm·fwhm_eq_px)·256⌉` unità; stella `saturated` → centro del rettangolo `bbox` `((x0 + x1)/2, (y0 + y1)/2)`, raggio `⌈fl(f_sat·fl(√((x1 − x0 + 1)² + (y1 − y0 + 1)²)))·128⌉` unità, che con `f_sat` ≥ 1 copre ogni centro del rettangolo (fatto: la distanza massima al quadrato dal centro è `((w − 1)² + (h − 1)²)/4` < `(w² + h²)/4`; esempio di §6.2); stelle `edge`, `fit_failed`, `undersampled` → centro `anchor`, raggio `⌈fl(r_fixed·256)⌉` unità. Coordinate in unità con arrotondamento al più vicino, pari (`256·x` è esatto); un centro non finito o con `|256·x|` o `|256·y|` oltre `C_max`, controllato in f64 prima dell'arrotondamento, → `mask.source_geometry`. Ogni raggio si calcola in f64 come scritto e si controlla in f64 prima della conversione a intero: non finito o oltre `R_max` → `limit_exceeded`, `mask.event_limit`; sotto `R_max` = `2^24` il valore dopo `⌈·⌉` è un intero esatto in f64. La lista vuota non esiste: zero stelle è lo stop di M3.e propagato.
- **`object`** (L6 = A): parametri obbligatori `k_obj` finito, `rho_open` intero in `[0, ρ_max]` px (0 = nessuna apertura), `min_area` intero ≥ 1 pixel, `invalid_value`, e `bkg_cell_px` intero in `[32, 1024]`, il lato della cella del fondo che `background_value` di E5 richiede (C-04 §2.2, nessun default); fuori dominio `mask.param.<nome>`, `rho_open` oltre `ρ_max` `mask.event_limit`. Per ogni piano `c`: `b̂_c(p)` = `background_value` di E5 (C-04 §6.1; solo il valore, nessuna covarianza) sulla griglia dei pixel dell'immagine con cella `bkg_cell_px`, con la sola maschera d'esclusione del passo 1 (i bit d'invalidità dell'immagine, `saturated` compreso; nessuna maschera delle sorgenti, quindi nessun parametro del passo 2); i suoi stop `stars.background_not_evaluable` e `stars.median_sum` si propagano (§10.2). `t = fl(x_c(p) − b̂_c(p))`, pixel di oggetto se `t ≥ fl(k_obj·fl(√v_c(p)))` per almeno un piano (nessuna divisione: definito anche con varianza 0). Ordine: (1) per pixel, un pixel con almeno un piano invalido prende `invalid_value`; altrimenti un pixel con `b̂_c` indefinito (nodo non valutabile, C-04 §6.1) in almeno un piano prende `invalid_value` ed è contato a parte (`background_undefined_pixels`), qualunque sia il confronto negli altri piani; altrimenti il confronto; (2) apertura con `D_{rho_open}` (§6.5) della mappa binaria intera; (3) rimozione delle componenti 8-connesse di pixel a 1 con meno di `min_area` pixel; (4) i pixel del passo (1) che hanno preso `invalid_value` lo riprendono, così la regola di §7 vale sull'uscita. `σ` è la radice del piano in ogni portata, assente compresa (punto 16: il generatore non propaga varianza). Varianza assente → `mask.source_variance_absent`, nessuna stima sostitutiva.
- **`background`**: parametro `rho_bg` intero in `[0, ρ_max]` px (`mask.param.rho_bg`; oltre `ρ_max` `mask.event_limit`); valore `fl32(1 − dilate_{rho_bg}(max_i m_i))` (invert e dilatazione di §6.5).

### 10.4 Report e avvisi

Report JSON `astro.mask_report.v1` per ogni nodo maschera: `mask_info` (§8.2), versione del rasterizzatore, digest dell'evento o dei parametri del generatore, frazione di copertura `Σ m / (W·H)` (somma intera esatta dei valori scalati di `2^149`, un arrotondamento a f64), numero di pixel con `m > 0` e con `m = 1`, conteggi di §7 e §10.3, per la ricostruzione R2 gli antenati ripetuti. Avvisi: `mask.empty` (ogni valore 0), `mask.full` (ogni valore 1): non sono stop. Provenance: sorgenti con revisione, rasterizzatore, eventi (digest), opzione `rebuild_chain`, esito della funzione di riordino nel consumatore.

## 11. Interfaccia di consumo e `mask.apply` (L11 = D)

### 11.1 Riferimento

`mask_ref` = (`node_key` del nodo maschera, `policy` ∈ {`frozen_asset`, `derived_generator`}, `transform` = `identity`; con `derived_generator` il ruolo della nuova sorgente, in P0 `consumer_input`). Politica obbligatoria alla costruzione del nodo consumatore (`mask.policy_missing`). `check_edit_mask(image, edit_mask)` controlla la geometria prima del calcolo (`mask.edit_geometry`).

### 11.2 Primitive

- **Fusione per campione** (`mask_blend_sample`, nome proposto): funzione pura scalare `(x, z, m, inv_x, inv_z) → (y, inv_y)`, `x`, `z` in f64 forniti dal chiamante, `m` dalla `edit_mask` convertita da f32 a f64 (esatta). `m = 0` → `inv_y = inv_x`, `y = x` per copia; `m = 1` → `inv_y = inv_x ∪ inv_z`, `y = z` per copia; altrimenti `inv_y = inv_x ∪ inv_z`, `d = fl(z − x)`, `q = fl(m·d)`, `y = fl(x + q)` in f64, in quest'ordine, senza contrazione. In ogni caso con `inv_y ≠ 0` la primitiva restituisce `y = NaN` e non valuta `x` né `z`. Nessun arrotondamento al `sample_type` (lo fa il chiamante una volta); nessuna varianza né riga in ingresso o in uscita. La maschera entra nei campioni una sola volta, qui; il consumatore la porta nella varianza e nelle righe con i propri coefficienti, mai di nuovo sui campioni. Sui pixel invalidi il chiamante scrive anche la varianza `NaN` (ADR-03.a).
- **Selezione** `m ≥ t`, con `t` dichiarato dal consumatore; nessun effetto sull'invalidità.
- **Riga della fusione** `ρ_y = (1 − m)·ρ_x + m·ρ_z` (ADR-17.b §b.1, regola della catena), regola per chi calcola le righe, con la selezione di §11.3 per `m = 0`, `m = 1` e i pixel invalidi.
- **Predicato delle sorgenti condivise** (`mask_shares_source`, nome proposto): vero se le lineage del nodo maschera e del nodo dati hanno almeno una sorgente comune di ADR-17.b §b.1. Sorgenti di un nodo: i digest dei file immagine fra i suoi antenati (input dei nodi che decodificano o importano un'immagine: light, frame dei master, immagini importate); un file non immagine (pack, lista, maschera importata) non è una sorgente. Visita iterativa degli ingressi con `get_node`, ogni nodo una volta, nessuna API nuova dello store. Una maschera dipinta non ha sorgenti, quindi il predicato è falso. Una sola implementazione: i consumatori la chiamano per `variance.fixed_weight_approximation` e per la selezione dipendente dai dati (M3.i, M3.m).

### 11.3 `mask.apply`

- Ingressi nominati `x` (originale), `z` (elaborata), `mask` (chiave del nodo maschera, §2.2). Parametri (JCS, nella chiave), tutti obbligatori: `policy` ∈ {`frozen_asset`, `derived_generator`}, `transform` = `"identity"`, `source_role` = `"consumer_input"` con `derived_generator` e `null` con `frozen_asset` (§11.1); `policy` assente → `mask.policy_missing`; `transform` diverso → `mask.transform_unsupported`; ogni altro errore sui parametri (campo mancante, in più, di tipo sbagliato o fuori dominio) → `invalid_input`, `mask.param.<nome>`. Controlli (§10.2): geometria, layout, piani, `sample_type`, unità e coverage di `x` e `z` uguali (coverage entrambe assenti o identiche bit per bit), `check_edit_mask`, riga `mask_apply` di §b.14 (fase `prestacked`, `linear` e `nonlinear`; J0t).
- Campioni e invalidità: la primitiva di §11.2 per pixel e piano, un solo arrotondamento al `sample_type` d'uscita. Coverage d'uscita = quella comune.
- Linearità d'uscita (proprietà della voce del registro, punto 72 a): `linear` solo se `x` e `z` sono `linear`, altrimenti `nonlinear`.
- Varianza: `x` o `z` senza piano `VARIANCE` → uscita senza piano (`variance.absent` derivato), mai un piano parziale; piano presente con portata assente → `var.scope_unknown_input` prima di ogni calcolo. Selezione per pixel `p`, per piano `c` e per coppia `(c, d)` del blocco, prima di ogni formula e come per i campioni (§11.2), con `inv_y[c]` l'invalidità del piano `c` in `p` (in mono un solo piano):
  - piano con `inv_y[c] ≠ 0`: `Var(y_c)` `NaN`, nessuna riga di `y_c` (campione invalido, ADR-03.a); coppia con `inv_y[c] ≠ 0` o `inv_y[d] ≠ 0`: `NaN` (ADR-17.b §b.4); per questi elementi `J_p`, `ρ_x`, `ρ_z` e le varianze non si valutano;
  - `m = 0` (quindi `inv_y[c] = inv_x[c]`): sui piani validi `Var(y_c)` e riga di `y_c` sono quelli di `x_c`, per copia; sulle coppie valide il blocco (se l'uscita lo porta) è quello di `x`, per copia, oppure `+0` se `x` è `independent` senza blocco (letto da file senza `CHANCOV`, ADR-17.b §b.4); `J_p`, `ρ_z` e la varianza di `z` non si valutano, quindi un `z_p` invalido non dà né `NaN` né lo stop della riga di un campione invalido;
  - `m = 1` (quindi `inv_y[c] = inv_x[c] ∪ inv_z[c]`): sui piani e sulle coppie validi quelli di `z`, per copia, oppure `+0` sulle coppie valide se `z` è `independent` senza blocco; un piano invalido in `x` resta `NaN` anche se valido in `z`;
  - `0 < m < 1`: sui piani e sulle coppie validi le formule seguenti, con le righe e `m` costante. Regola di validità con `J_p` non diagonale: il piano `c` di `z` è invalido se esiste `d` con `J_p[c][d] ≠ 0` e `x_d` invalido; `mask.apply` la applica trattando `inv_z[c]` come invalido nella chiamata alla primitiva di §11.2, quindi anche `y_c` è invalido.
  - **`z` funzione per pixel di `x`** (ogni operatore del cammino da `x` a `z` ha un solo ingresso immagine, `x` o il nodo precedente del cammino, quindi nessun operatore binario con altri ingressi immagine, e dichiara nella voce del registro la proprietà «per pixel», verificata dalla suite di conformità, punto 72 a): `J_y = (1 − m)·I + m·J_p`, con `J_p` il prodotto dei Jacobiani per pixel del cammino (righe esposte da M3.k, OK2); `Cov(y_p) = J_y Σ_p J_yᵀ` col solo blocco del pixel, nessun riferimento, ammesso su `marginal`. Fatto (ADR-17.b §b.7): `ρ_y = J_y·ρ_x`, quindi `Σ_s ρ_y ρ_yᵀ v_s = J_y Σ_p J_yᵀ`. In mono `Var(y_p) = ((1 − m) + m·f'(x_p))²·Var(x_p)`.
  - **Altrimenti** (`z` spaziale o di un altro ramo): `Var(y_p) = Σ_s ρ_{y_p,s}² v_s` e il blocco fra canali dalle righe di `x` e `z` composte fino alle sorgenti (G7 di M3.g, tipo «riga» di M3.d); per ingressi che discendono da una pila `Cov(x_p, z_p)` e le covarianze fra pixel dal fornitore H7c di M3.h (O6), con il termine dei master comuni (punto 65 b), mai dalle sole righe di G7; per light `independent` con master comuni (ADR-17.b §b.3) i master sono sorgenti delle righe composte (§b.1), quindi il termine di §b.3 entra nella somma; ingresso `marginal` senza riferimento → `var.marginal_input`.
  - Ordine numerico (sequenza della regola I di ADR-17.b §b.10), tutto in f64: `a = fl(1 − m)`, `b = m`. Caso per pixel, `P` piani (`P = 1` in mono). Con `J_p` diagonale (sempre in mono), per ogni piano valido `c`: `g_c = fl(a + fl(b·J_p[c][c]))` e `Var(y_c) = fl(fl(g_c·Var(x_c))·g_c)`; se l'uscita porta il blocco, per ogni coppia valida `(c, d)`: `Cov(y_c, y_d) = +0` con `x` `independent`, `fl(fl(g_c·Cov(x_c, x_d))·g_d)` altrimenti; senza blocco d'uscita (ingresso `rgb` `marginal` senza blocco, eccezione di §b.4 sotto) le sole varianze; nessun elemento di un piano invalido entra in un prodotto. Con `J_p` non diagonale: `J_y[c][d] = fl(b·J_p[c][d])` per `c ≠ d`, `J_y[c][c] = fl(a + fl(b·J_p[c][c]))`; `T = J_y Σ_p`, poi `Cov(y_p) = T J_yᵀ`, ogni elemento come somma dei prodotti arrotondati in ordine crescente dell'indice interno, accumulata da sinistra (`fl(fl(t_0 + t_1) + t_2)`), con i soli termini il cui coefficiente di `J_y` è non nullo (somma vuota `+0`); `T[c][e]` si calcola per `c` valido in `y` ed `e` valido in `x` (per la regola di validità sopra ogni `e` con `J_y[d][e] ≠ 0` per un `d` valido in `y` è valido in `x`), `Cov(y_c, y_d)` solo per piani e coppie validi, e per la regola di validità sopra nessun elemento di un piano invalido entra in un piano valido (nessun `0·NaN`); piani e coppie invalidi valgono `NaN` per selezione; `Σ_p` dal piano di varianza e dal blocco (nullo con portata `independent`). Caso per righe: `ρ_{y,s} = fl(fl(a·ρ_{x,s}) + fl(b·ρ_{z,s}))` sull'unione delle sorgenti delle due righe nell'ordine canonico di ADR-17.b §b.1 (coefficiente 0 dove una riga non ha la sorgente); `Cov(y_c, y_d) = Σ_s fl(fl(ρ_{y_c,s}·ρ_{y_d,s})·v_s)` accumulata da sinistra nell'ordine delle sorgenti, la varianza con `c = d`. Caso H7c: `t₁ = fl(fl(a·a)·C_xx)`, `t₂ = fl(fl(a·b)·fl(C_xz + C_zx))`, `t₃ = fl(fl(b·b)·C_zz)`, risultato `fl(fl(t₁ + t₂) + t₃)`, con `C_xx = Cov(x_c, x_d)`, `C_xz = Cov(x_c, z_d)`, `C_zx = Cov(z_c, x_d)`, `C_zz = Cov(z_c, z_d)` del fornitore (varianza con `c = d`). Un solo arrotondamento al tipo d'uscita. Rappresentabilità: le regole di ADR-17.a «Aggiunte di M2.e», richiamate da ADR-17.b §b.10: un prodotto con operandi non nulli e risultato zero o subnormale, una somma di termini non negativi non tutti nulli con quel risultato (le varianze per righe), un risultato non finito e la conversione al tipo d'uscita di un valore non nullo in zero o subnormale danno il pixel `result_nonfinite`; le somme con segno (`J_y`, `T`, gli elementi di `Cov(y_p)`, `ρ_{y,s}`, `Cov(y_c, y_d)` con `c ≠ d` del caso per righe, `C_xz + C_zx`, `t₁ + t₂`, `(t₁ + t₂) + t₃`) non si controllano.
- Portata d'uscita (proprietà della voce): `independent` se `x` e `z` sono `independent` e `J_p` è diagonale, o nel secondo caso con ingressi `independent`; altrimenti `marginal`.
- Blocco fra canali d'uscita (ADR-17.b §b.4, §b.8): `mono` non ha blocco; `rgb` con varianza lo porta sempre, con valori nulli (`+0`) sulle coppie valide se la portata d'uscita è `independent`, calcolato con le sequenze sopra altrimenti; eccezione di §b.4: con `J_p` diagonale (nessun mescolamento dei canali) e un ingresso `rgb` con portata diversa da `independent` senza blocco, l'uscita non ha blocco, mai zeri, e si calcolano le sole varianze; con `J_p` non diagonale, che richiede il blocco, quello stesso ingresso → `var.channel_covariance_absent`. Nel secondo caso il blocco viene dalle righe (o dal fornitore H7c), che non richiedono il blocco degli ingressi.
- `measure` = `merge_measure(x, z)` più `variance.fixed_weight_approximation` se l'uscita ha un piano di varianza e il predicato di §11.2 è vero per (`mask`, `x`) o per (`mask`, `z`). Un codice memorizzato a monte, compreso quello di protezione dell'antenato lineare di M3.l (punto 35), passa senza regole di M3.j.
- Righe dell'uscita esposte come funzioni pure (ADR-17.b §b.1). Memoria: residenza intera di `x`, `z`, maschera e uscita; righe valutate per pixel, nessun buffer di righe; il piano è in ADR-06 «Estensione M3.j» (J0e).
- Copre l'applicazione con maschera di C-09 campo 7 (curve e stretch di M3.k, F-POST-02.a).

## 12. Test pianificati

| ID | Unità | Verifica | Classe e criterio |
|---|---|---|---|
| T-M3A-TYP-09 | J2 | Tipi distinti, `check_edit_mask` (ADR-03.b §b.10) | B |
| T-M3A-TYP-10 | J2 | `mask_info` con la tabella emendata (§8.2, J0e), catena sopra `mask.freeze` compresa; incoerente → `mask.info` | B |
| T-M3J-TYPE-01 | J2 | Conversione raster ↔ `edit_mask`: `−0`, 0, 1, `nextafter(1, 2)`, `NaN`, ±Inf (`mask.edit_range`); raster ben formato con HDU `INVALID`, `VARIANCE`, `COVERAGE` o `CHANCOV`, `BITPIX` diverso, più piani, `BAYERPAT`, `image` in memoria con `BSCALE ≠ 1` o `BZERO ≠ 0` (`mask.raster_format`); file FITS `BITPIX = −32` con `BSCALE ≠ 1` o `BZERO ≠ 0` (`fits.float_scaling`), `BITPIX = 64` con scala non identità (`fits.int64_scaling`), HDU con `EXTNAME = 'FOO'` (`fits.extension_kind`), estensione con geometria o codifica diverse (`fits.extension_geometry`, `fits.extension_encoding`), propagati; `BUNIT = 'DIMENSIONLESS'` e `'dimensionless'` accettati; `mask_ref` senza politica | B |
| T-M3J-RES-01 | J2r | `recipe_graph::resolve` iterativa: uscita identica (ordine, chiavi) su tutte le ricette dei test esistenti; catena più profonda dello stack dei thread senza crash; `dag.cycle` e `dag.missing_parent` con gli stessi contesti; voce che cita per chiave un nodo dello store (P-D): chiave uguale a quella della ricetta completa, nodo assente → `dag.missing_parent` da `apply_recipe` | B |
| T-M3J-EVT-01 | J3 | Ogni campo mancante, in più, non finito, fuori dominio, uno alla volta (`mask.event_invalid`); `geometry` della radice con lato 0 (`mask.event_invalid`), lato `L_ax` e `L_ax + 1`, `width·height` = `max_pixels` e `max_pixels + 1` (`mask.event_limit`); ogni limite di §6.1 al confine e al confine + 1 senza allocazione (contatore del pool, `mask.event_limit`); revisione `N` e `N + 1`; revisione diversa da padre + 1 (sulla voce precedente e sul nodo letto dallo store); costo `K_ev` e `K_ev + 1` sulla funzione pura (`mask.cost_limit`); stessa sequenza → stessa chiave; evento in più o permutato → chiave diversa | B |
| T-M3J-RAST-01 | J4 | Brush e poligono contro l'oracle intero di J1a: 0 differenze; esempi di §6.2; centri sui lati e sui vertici; autointersezioni; figure fuori immagine; degeneri; coordinate e raggi al confine dei limiti, dove interi a 64 bit andrebbero in overflow, e al confine + 1 (`mask.event_limit`) | B |
| T-M3J-RAST-02 | J4, J8a | Versione ignota → `mask.rasterizer_version` senza raster; nodo v1 riletto dopo l'aggiunta di una versione di test; ricostruzione dichiarata = catena nuova con revisioni e provenance | B |
| T-M3J-EDIT-01 | J5a | Morfologia con l'algoritmo a corde di §6.5 contro forza bruta su `D_ρ`, quattro operazioni, bordi, costante preservata | B |
| T-M3J-EDIT-02 | J5a | Invert, combine, opacity secondo §9.2; `α` ∈ {0, 1/2, 1, `2^−60`, `1 − 2^−53`}; zeri `+0` | E, B |
| T-M3J-FEAT-01 | J5b | Feather secondo §9.2 (i), (ii), (iii); `r` = 1 con il profilo di §6.2; `r` ≥ larghezza | E, B |
| T-M3J-GEN-01 | J6b | Luminanza su gradiente mono e RGB, lineare e non lineare, contro l'oracle; conteggi fuori da `[black, white]`; pixel invalidi con `invalid_value` 0 e 1; ogni parametro assente o fuori dominio (`mask.param.<nome>`); fase fuori riga (`op.phase_blocked`); `lin` assente (`op.linearity_blocked`) | E, B |
| T-M3J-GEN-02 | J6a, J9a | Dischi contro l'oracle per ogni stato della stella, `r_fixed` compreso; ogni parametro assente o fuori dominio (`mask.param.<nome>`); raggio oltre `R_max` (`mask.event_limit`); geometria diversa e centro fuori da `C_max` (`mask.source_geometry`); nel nodo: lista della pila accettata, lista di un light per la pila → `mask.source_lineage`, lista di un light per quel light accettata; fase fuori riga (`op.phase_blocked`), ingresso non `linear` (`op.linear_ancestor_missing`); zero stelle a monte (`stars.none_detected`) e pila `median` a monte (`var.marginal_input`) propagati | B |
| T-M3J-GEN-03 | J7 | Oggetto e sfondo su scene separabili: appartenenza esatta; invalidi, coverage parziale, `b̂` indefinito in un solo piano `rgb`, ordine dei passi di §10.3 con `invalid_value` 0 e 1; ogni parametro assente o fuori dominio, `bkg_cell_px` 31 e 1025 compresi (`mask.param.<nome>`); `rho_open`, `rho_bg` = `ρ_max + 1` (`mask.event_limit`); varianza assente → `mask.source_variance_absent` senza raster; fase fuori riga (`op.phase_blocked`), ingresso non `linear` (`op.linear_ancestor_missing`); fondo di E5 senza nodi valutabili (`stars.background_not_evaluable`) e mediana con somma non finita (`stars.median_sum`) propagati | B |
| T-M3J-NODE-01 | J8a | Ogni parametro (evento, maschera precedente, generatore, versione, politica nei consumatori) cambia la chiave; un cambio della maschera rinnova solo i discendenti (§7.12 invarianti 1, 2) | B |
| T-M3J-PERS-01 | J8b, J9a, J9b | Riapertura: stesso digest; artefatto intermedio rimosso e recovery → `mask.input_absent` senza prenotazioni; R2 → raster bit-identico, antenati nella provenance; radice `mask.freeze` senza artefatto dentro R2 → `mask.input_absent`; `other` senza slot → `mask.input_absent`, poi slot e R2; undo/redo → raster della revisione (§7.12 invarianti 5, 8) | B |
| T-M3J-ASSET-01 | J8b, J9b | §8.3 asset congelato (pubblicato, `mask.asset_digest`, ricalcolo R2, `mask.asset_missing` con causa); import: `input.missing`, `mask.import_unit`, `mask.raster_format`, `fits.float_scaling`, `fits.int64_scaling`, `fits.extension_kind`, `fits.extension_geometry` e `fits.extension_encoding` propagati, `declared_unit` mancante, di tipo sbagliato o `"adu"` (`mask.param.<nome>` con `<nome>` = `declared_unit`); mai un'altra sorgente; asset non rimosso dalla recovery | B |
| T-M3J-MEM-01 | J8a, J8b, J9a, J9b, J11 | Piano di memoria di ogni job: minimo − 1 → stop prima di ogni prenotazione (`sched.job_exceeds_budget`); ingresso del pianificatore non valido (`resources.planner_input`); minimo → esecuzione | B |
| T-M3J-JOB-01 | J8a, J8b, J9a, J9b, J11 | Voci del registro nella suite di conformità (T-M3BASE-01…23 per voce; la 23 vale per `mask.apply`) | B |
| T-M3J-REP-01 | J8b, J9a | Report e provenance di §10.4 | B |
| T-M3J-REF-01 | J10 | Geometria diversa (`mask.edit_geometry`), nodo non maschera (`mask.ref_not_mask`), politica assente (`mask.policy_missing`), trasformazione non identità (`mask.transform_unsupported`) | B |
| T-M3J-CYC-01 | J10 | Auto-riferimento, maschera derivata dal consumatore, combinazione reciproca → `dag.cycle`, nessun nodo nello store; padre assente → `dag.missing_parent` da `put_node` e `apply_recipe` | B |
| T-M3J-REORD-01 | J10, J12 | `frozen_asset` → stessa chiave; `derived_generator` → catena rigenerata con revisioni invariate e provenance; dipinta, importata, congelata o `background` con `derived_generator` → `mask.policy_kind`; catena `mask.derive` con `combine` rigenerata con `other` invariati; ruolo mancante → `mask.reorder_source`; nessuna politica → `mask.policy_missing` | B |
| T-M3J-APPLY-01 | J11 | Selezione per copia (`m = 0` con `z` invalido: campione, varianza, blocco e riga di `x` senza `NaN` né stop della riga di `z`; `m = 1`; `−0` conservato), invalidità (`y`, varianza e blocco `NaN`), `rgb` con un solo piano invalido (con `m = 1`, piano invalido in `x` e valido in `z`, e con `0 < m < 1` e `J_p` diagonale: `NaN` sul piano e sulle sue coppie, valori finiti sugli altri piani e sulla coppia valida; `J_p` non diagonale con un piano invalido in `x`: piano d'uscita la cui riga di `J_p` lo coinvolge invalido, `NaN`, piano la cui riga non lo coinvolge finito, senza `0·NaN`; `rgb` `marginal` senza blocco, `J_p` diagonale e un piano invalido: uscita senza blocco, varianza `NaN` sul piano invalido e finita sugli altri; `independent` senza `CHANCOV` con `m = 0` e `m = 1`: `+0` sulle coppie valide), primitiva contro l'oracle, nessun arrotondamento al `sample_type` nella primitiva; varianza e blocco contro l'oracle delle sequenze di §11.3 (per pixel, mescolamento, master comuni); blocco: `mono` senza, `rgb` `independent` nullo, `J_p` diagonale con ingresso senza blocco → uscita senza blocco, `J_p` non diagonale con ingresso senza blocco → `var.channel_covariance_absent`; `x` e `z` diversi (`mask.apply_mismatch.<campo>`, un campo alla volta); parametri assenti o fuori dominio (`mask.param.<nome>`); fase fuori riga (`op.phase_blocked`), `lin` assente (`op.linearity_blocked`); `fixed_weight_approximation` con maschera da `x`, da `z`, da un ramo fratello, assente con maschera indipendente o dipinta; `marginal` per pixel accettato, spaziale → `var.marginal_input`; senza varianza → nessun piano; portata assente → `var.scope_unknown_input`; codice memorizzato a monte conservato; predicato vero e falso sulle lineage di J1b | B, E |
| T-M3J-GMASK-01 | J12 | G-MASK end-to-end: trasporto, lineage, riapertura, undo | B |
| T-M3J-FBK-01 | J12 | T-FBK-01 parte M3.j: guasti sul percorso del prodotto, nessun percorso alternativo (contatore del `fault_injector`) | B |

## 13. Modifiche ad altri documenti

- J0e: ADR-03.b §b.7 (tabella di `mask_info` di §8.2; frase della persistenza «C-11, ADR-04.b e M3.j» → C-11 e «Estensione M3.j» di ADR-04); ADR-03.b §b.9 o §b.16 (codici nuovi di §10.2); ADR-04 «Estensione M3.j» (catena, R2, asset congelato, recovery invariata); ADR-05.a (terza forma di `recipe_input`, P-D; risoluzione iterativa, P-B); ADR-06 «Estensione M3.j» (piano di memoria dei job); `docs/test-matrix.md` (ID di §12).
- J0t, dopo H0 e K0: ADR-03.b §b.14 (righe `mask_luminance`, `mask_stars`, `mask_object`, `mask_apply` di §2.4 e §11.3); ADR-17.b §b.8 (riga di `mask.apply`).
- Nessun codice di limitazione nuovo in ADR-03.b §b.13 (L11 = D).
- ADR-10 (`ADR-10-colore-wcs.md`), sezione «Maschere» (J0): scritta.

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
