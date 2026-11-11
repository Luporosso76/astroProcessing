# Contratto C-03: debayer Bayer

Stadio: C-03 (registro riga 3432, stadio `M3.entry`; `decided_by` ADR-09.b, riga 4116; testo §10.4, righe 1387-1403). Requisito: F-CAL-08 (riga 1847; §21.5 riga 2686). Archi: F-CAL-08 `requires_all` F-CAL-06.b, C-03 (righe 3737-3738); M3.d `requires_all` M3.c e F-CAL-08 (righe 4241-4242). Dipendenze fra contratti: [ADR-09.b](ADR-09-algoritmi.md) §b.1-§b.5; [ADR-03.b](ADR-03-pixel-maschere.md) §b.3, §b.4, §b.6, §b.8, §b.13, §b.14 (riga `demosaic`); [ADR-17.b](ADR-17-varianza.md) §b.1, §b.4, §b.8, §b.10; [ADR-06](ADR-06-budget-scheduler.md), «Estensione M3.d»; [BASE-confini](BASE-confini.md), OB-20 e OB-21; [ADR-07](ADR-07-cpu-simd.md) (ADR-07.a); [ADR-08.b](ADR-08-decoder-pack.md) §2.3, §2.9. Dipendenze dal codice di M3.c: C4v (`variance_scope`), C5 (`metadata.row_order` copiato nell'uscita `.b`), C6 (voce «saturazione valutata» del report della `.b`), C8 (record del decoder del light RAW nella provenance del nodo `.b`, e la dichiarazione che il light era RAW, usate dai controlli 12 e 13 di §2; T-M3C-PROV-01). Lacune decise: `docs/decisions/M3d-lacune.md` (L1-L16). Decisioni del coordinatore sui punti aperti di questo contratto: punto 74 (a)-(c) di `docs/decisions/M3-interfacce.md`. Unità che lo implementano: M3.d, D1-D11 di `plans/M3d.md`.

Ogni clausola è una **regola** (vincolo del prodotto, verificato dal test indicato), un **fatto** (con derivazione o fonte) o un'**ipotesi** (dichiarata, con il test o il limite che la riguarda).

Stato della scelta: §4 elenca i candidati ammessi con le loro tabelle dei pesi e fissa il criterio di scelta prima del confronto. Il metodo P0 è uno solo e lo nomina l'unità D3 con un emendamento di questo contratto (ADR-09.b §b.1, punto 3), che fissa `method`, `method_version`, `measured_preserved`, il raggio `r`, la tabella effettiva del metodo nominato e i valori numerici delle soglie calcolati dal protocollo `docs/evidence/M3d-protocollo.md` (D1). Fino a quell'emendamento nessun codice di prodotto implementa un kernel.

Fuori da C-03, ognuno con stop o motivo dichiarato:

- **X-Trans e ogni CFA non Bayer**: rinviati (§10, «Rinvio di X-Trans»).
- **Metodi a pesi che dipendono dai dati** (edge-aware, RCD, AHD, LMMSE direzionale) e drizzle CFA: fuori dalla formulazione P0 (ADR-09.b §b.2 riga d; L1). La caratterizzazione con RCD prevista da L1 non si fa (deciso dal coordinatore, punto 74 b; limite in §9.6).
- **Bilanciamento del bianco, guadagni di canale, trasformazioni di colore**: C-09 e C-16 (M3.k, M3.q). Il debayer non applica guadagni (§6).
- **Propagazione della coverage**: un ingresso con coverage si ferma (§2, L9).
- **Composizione delle righe e pullback**: M3.g (G7). Qui la funzione delle righe del solo debayer (§6.4).
- **Validità di `demosaic` dopo altre operazioni**: C-06 e C-09 (ADR-03.b §b.3).
- **Malvar-He-Cutler**: escluso per brevetto attivo (§4.1, §4.3; deciso dal coordinatore, punto 74 a).
- **Kernel AVX2 dedicato**: unità separata col suo confronto e il suo bound (L7); qui un solo codice scalare comune ai due percorsi.

## 1. Problema matematico

Notazione. Coordinate pixel in base 0, centro del pixel sulle coordinate intere (decisione 4 del coordinatore); `q = (q_x, q_y)` con `q_x` colonna e `q_y` riga. `x(q)` è il campione della CFA calibrata, `v(q)` la sua varianza quando il piano `VARIANCE` c'è. Il canale della CFA nel pixel `q` è `χ(q) ∈ {R, G, B}`, dato da `cfa` con la regola di ADR-03.a (`pattern` traslato di `(q_x + x_offset, q_y + y_offset)`). Il **tipo di sito** `τ(q) ∈ {R, Gr, Gb, B}` è `χ(q)` per R e B; per un verde è `Gr` se il pixel a destra, `(q_x + 1, q_y)`, è R, altrimenti `Gb`. L'uscita ha i piani `c ∈ {R, G, B}` = 0, 1, 2 (ADR-03.b §b.3).

Stimando: `s_c(p)`, il valore che il canale `c` della scena avrebbe dato nel pixel `p`, nell'unità dell'ingresso. La CFA misura solo `s_{χ(q)}(q)`; gli altri due canali di ogni pixel si **interpolano**, non si misurano (§10.4, campo 1).

Regola (modello P0, ADR-09.b §b.2 riga d):

```
ŷ_c(p) = Σ_{d ∈ S(τ(p), c)} w_{τ(p),c}(d) · x(p + d)
```

con pesi `w_{τ,c}(d)` razionali, fissati dalla tabella del metodo (§4), che dipendono solo dal tipo di sito, dal canale d'uscita e dallo spostamento `d = (d_x, d_y)`, mai dai valori. `S(τ, c) = {d : w_{τ,c}(d) ≠ 0}` è il supporto; il raggio del metodo è `r = max |d_x|, |d_y|` su tutti i supporti. L'**ordine canonico** degli spostamenti è per `d_y` crescente, poi `d_x` crescente: è l'ordine della somma (§6.1) e delle righe (§6.4).

Fatto (verificato, §4.6): i quattro pattern Bayer con le quattro coppie di offset sono traslazioni di `RGGB` con offset (0, 0), e per ogni candidato la tabella per tipo di sito ricavata dalla definizione della fonte su `RGGB` coincide, posizione per posizione, con quella ricavata sugli altri quindici casi (griglia 4×4). Una sola tabella per tipo di sito vale quindi per ogni `cfa` rappresentabile.

Il campione d'uscita è `interpolated` o `measured` secondo `sample_kind` di ADR-03.b §b.3. Per ogni candidato ammesso `w_{τ(p),χ(p)} = δ_0` (peso 1 in `d = 0`, nessun altro termine; §4.6): con il metodo nominato `measured_preserved = true` e il campione misurato si copia bit per bit (§6.1).

## 2. Dominio, unità e prerequisiti

Ingresso: un'immagine `cfa` calibrata, dall'uscita di un nodo di calibrazione del progetto (slot `current` del nodo, artefatto e chiave nei parametri del nodo del debayer) oppure da un FITS con fase `calibrated` dichiarata (riga `demosaic` di ADR-03.b §b.14, L2). L'origine (`node:<chiave>` o `input:<sha256>:<size>`, cioè `node_input::ref()`) va nella provenance.

Regola: il preflight esegue i controlli seguenti, in quest'ordine, prima di ogni calcolo del kernel (i controlli 1-18 non leggono i campioni; il 19, l'unico che li legge, viene per ultimo); il primo che fallisce ferma il job con il suo codice e nessun calcolo del kernel (contatore del `fault_injector` a 0, T-M3D-ADM-01, T-M3D-PAT-01). Nessun controllo ripiega su un altro ramo o su un default.

| # | Condizione | Categoria | Codice | Fonte |
|---|---|---|---|---|
| 1 | `layout` diverso da `cfa` (mono, `rgb`, `multi_plane`) o `cfa` assente | `invalid_input` | `demosaic.layout` | ADR-03.b §b.14 |
| 2 | Ruolo di master: descrittore di master, o `IMAGETYP` di un ruolo di calibrazione | `invalid_input` | `demosaic.master_input` | ADR-03.b §b.14, L2 |
| 3 | Fase assente (FITS senza `ASTRPHAS` e senza dichiarazione) | `metadata_missing` | `demosaic.metadata.phase` | ADR-03.b §b.14 |
| 4 | Fase `raw` o `prestacked`; poi linearità `nonlinear` o assente | `incompatible` | `op.phase_blocked`; `op.linearity_blocked` | `require_operation_allowed(demosaic, …)`, ADR-03.b §b.14 |
| 5 | Unità assente | `metadata_missing` | `demosaic.metadata.unit` | §10.4 campo 2 |
| 6 | Coverage presente | `unsupported` | `demosaic.coverage_input` | L9 |
| 7 | `variance_scope = marginal` | `unsupported` | `var.marginal_input` | ADR-17.b §b.8 |
| 8 | Varianza presente, `variance_scope` assente, nessuna dichiarazione `input_variance_scope` | `metadata_missing` | `var.scope_unknown_input` | L16 |
| 9 | `input_variance_scope` dichiarata con `variance_scope` presente e diverso; dichiarata senza piano `VARIANCE`; valore diverso da `independent` | `incompatible`; `invalid_input`; `invalid_input` | `metadata.declared_conflict`; `demosaic.param.input_variance_scope_unused`; `demosaic.param.input_variance_scope` | L16, ADR-03.a |
| 10 | `ROWORDER` presente e diverso da `TOP-DOWN` (senza distinzione di maiuscole) | `unsupported` | `demosaic.row_order` | L14 |
| 11 | `method` della ricetta diverso dal metodo P0 nominato in D3 | `unsupported` | `demosaic.method` | ADR-09.b §b.1 |
| 12 | Ingresso da nodo il cui light è RAW: `cfa` dell'ingresso diverso dal `cfa_layout` determinato dal record del decoder nella provenance del nodo `.b` (ADR-08.b §2.3, §2.9) | `incompatible` | `demosaic.cfa_decoder_mismatch` | L3 (1) |
| 13 | Ingresso da nodo il cui light è RAW, record del decoder assente dalla provenance | `metadata_missing` | `demosaic.decoder_record_missing` | L3 (1) |
| 14 | Limiti radiometrici (L15), ingresso da nodo: voce «saturazione valutata» del ruolo `light` assente o `false` | `metadata_missing` | `demosaic.saturation_not_evaluated` | L15 |
| 15 | L15, ingresso da nodo con il parametro `unmarked_saturation_policy` dichiarato | `incompatible` | `demosaic.param.unmarked_saturation_policy_conflict` | L15 |
| 16 | L15, ingresso da file: `saturation_adu` assente | `metadata_missing` | `demosaic.saturation_not_evaluated` | L15 |
| 17 | L15, ingresso da file: `unmarked_saturation_policy` assente; valore diverso da `stop` e `marked_upstream`; `marked_upstream` senza `marked_upstream_origin` non vuota | `metadata_missing`; `invalid_input`; `metadata_missing` | `demosaic.param.unmarked_saturation_policy`; `demosaic.param.unmarked_saturation_policy`; `demosaic.param.marked_upstream_origin` | L15 |
| 18 | L15, ingresso da file con `stop`: unità diversa da `adu` | `incompatible` | `demosaic.saturation_unit` | §2, «Limiti radiometrici»; precisazione del contratto (§15) |
| 19 | L15, ingresso da file con `stop`: almeno un campione valido `≥ saturation_adu` senza bit `saturated` | `invalid_input` | `demosaic.unmarked_saturation` (nel contesto il conteggio e il primo pixel in ordine di riga `(y, x)`) | L15, ADR-16.a §7 |

Gli stop di integrità e di risorse della base (OB-11, budget di ADR-06, ambiente FP di ADR-07) restano quelli della base, nella loro posizione.

- **Fase e linearità.** Il passthrough non è del debayer: si sceglie a priori come ricetta 000 del nodo di calibrazione (ADR-16.b §b.6), che dà fase `calibrated`. Un CFA `raw` non entra mai nel debayer (ADR-03.b §b.14).
- **Nero non sottratto.** `calib.offset.known_not_removed` e `calib.offset.unknown` sono ammessi e si propagano con `merge_measure`. Con offset costanti per posizione del periodo il kernel è lineare: l'uscita è quella del segnale più quella degli offset, entrambe calcolate dalla stessa tabella (T-M3D-KER-01).
- **Pattern e orientamento** (L14). Pattern e offset si riferiscono ai dati come memorizzati; la regola di ADR-03.a riga 63 per `XBAYROFF` e `YBAYROFF` vale anche per `BAYERPAT`. `ROWORDER = 'TOP-DOWN'` o assente: ammesso, con il limite «pattern riferito ai dati memorizzati» nel report (con `ROWORDER` assente, anche «`ROWORDER` assente»). Il `flip` del decoder si legge dal record del decoder e va nel report; non si applica e non ferma (ADR-08.b §2.3). L'uscita resta nell'orientamento dei dati memorizzati.
- **Crop** (L3). Per un FITS gli offset sono quelli dell'header o della dichiarazione, riferiti al pixel (0, 0) dell'immagine; `roi_x` e `roi_y` (`XORGSUBF`, `YORGSUBF`) non entrano nel pattern (limite, §14). Per un light RAW i controlli 12 e 13 leggono il record che C8 di M3.c scrive nella provenance del nodo `.b`; un light FITS non ha record e salta 12 e 13. Come il nodo dichiari che il suo light era RAW lo fissa C8 di M3.c (dipendenza, §15 precisazione 5).
- **Limiti radiometrici** (L15). Ammesso solo: (1) da nodo, con la voce «saturazione valutata» del ruolo `light` a `true` (C6 di M3.c, decisione 15); (2) da file, con `saturation_adu` (origine `header` o `declared`) e il parametro `unmarked_saturation_policy` senza default: `stop` (il preflight legge ogni campione valido e lo confronta con `saturation_adu` con la regola `≥` di ADR-16.a §7; il debayer non marca mai) oppure `marked_upstream` (la marcatura l'ha fatta un nodo o un programma a monte, nominato in `marked_upstream_origin`). Il confronto di `stop` è nelle unità dei campioni memorizzati e richiede `unit = adu`, perché `saturation_adu` è in ADU (controllo 18). Soglia, origine, ramo, parametro e conteggio vanno in provenance e report. Il confronto avviene sui campioni memorizzati: se il `SATURATE` di un file calibrato altrove si riferisca al grezzo non è noto (limite, §14).
- **Portata della varianza** (L16). Con la dichiarazione `input_variance_scope = independent` (origine `declared`) l'ingresso è trattato come `independent`; valore e origine vanno in provenance e report, con l'ipotesi `imported_independence_not_verified` (ADR-17.b §b.1).
- **Varianza assente** (L9). Ammesso; l'uscita non ha varianza, né `variance_scope`, né blocco fra canali; `measure_limits` ne ricava `variance.absent`.
- **Unità.** Qualunque unità lineare dichiarata (`adu`, `electron`, `dimensionless`); l'uscita la copia (ADR-03.b §b.3).
- **Mono e RGB** non passano dall'operatore (controllo 1).

## 3. Ipotesi e limiti

- **H-BL (scena a banda limitata).** Ogni canale della scena ha spettro entro la regione di Nyquist del reticolo dei suoi siti: `|f_x|, |f_y| < 1/4` cicli per pixel per R e B (siti ogni 2 pixel lungo ogni asse), `|f_x| + |f_y| < 1/2` per G (reticolo a quinconce). Fatto, dalla geometria dei reticoli (Alleysson, Süsstrunk, Hérault 2005, §III-C, descrive lo stesso campionamento). Oltre, il debayer produce aliasing di luminanza e di crominanza, che le metriche di §9 misurano senza correggerlo.
- **H-PAT.** Pattern e offset dichiarati sono quelli dei dati memorizzati (§2). Un pattern dichiarato sbagliato non è rilevabile dal debayer: la CFA non contiene una verità del pattern (L10).
- **H-LIN.** Dati lineari (controllo 4). Su dati non lineari la combinazione lineare non stima il canale.
- **H-IND.** La varianza di §6 è esatta sotto il modello `diagonal_independent` dell'ingresso (ADR-17.b §b.1). Il rumore correlato del sensore la viola e non è modellato.
- **Taratura dei pesi.** Il filtro di luminanza di Fig. 4-b di Alleysson et al. è ottimizzato su quattro fotografie della stessa fonte, non su immagini astronomiche: il campo 4 sceglie sulle metriche di §9, non sull'ottimalità dichiarata dalle fonti.
- **Non affidabile** con: pattern ignoto o errato; bordi netti e sorgenti puntiformi sottocampionate (stelle con FWHM di pochi pixel: aliasing e frange di colore, misurati dalla metrica degli artefatti su gradino e dall'aliasing sul zone plate); pixel invalidi o saturi estesi (ogni campione invalido invalida i campioni interpolati entro il raggio `r`, §7); campionamento insufficiente rispetto a H-BL.
- **Interpolazione, non misura.** Un campione `interpolated` non è un'osservazione del canale: la detection può usare canali o luminanza ma non deduce i canali mancanti (§10.4, nota).

## 4. Alternative e scelta

### 4.1 Candidati

Ammessi nel confronto di D3 solo metodi lineari a pesi fissi per fase CFA (L1 = A), con i pesi letti alla fonte e verificati in aritmetica razionale (§4.6).

| ID | Metodo | Fonte dei pesi | `r` | Termini massimi per campione | `measured_preserved` | Pesi negativi |
|---|---|---|---|---|---|---|
| `K-BIL` | Bilineare: ogni canale interpolato separatamente, canali riempiti di zeri convoluti con `F_RB` e `F_G` | Alleysson et al. 2005, eq. (1)-(2); concorde con Malvar et al. 2004, eq. (1) | 1 | 4 | sì | no |
| `K-FS3` | Selezione in frequenza: luminanza con il kernel 3×3 di eq. (9), crominanza demultiplata e interpolata con `F_RB`, `F_G` | Alleysson et al. 2005, eq. (2), (9), (10)-(11), §III-D passi 1-5 | 2 | 25 | sì | sì |
| `K-FS11` | Selezione in frequenza: luminanza con il filtro 11×11 di Fig. 4-b, crominanza come `K-FS3` | Alleysson et al. 2005, Fig. 4-b, eq. (2), (10)-(11), §III-D passi 1-5 | 6 | 101 | sì | sì |

Esclusi, con il motivo:

- **Malvar-He-Cutler 2004** (bilineare con correzione del gradiente, filtri 5×5): metodo coperto dal brevetto US 7,502,505 B2, attivo (§5); un metodo coperto da brevetto attivo non soddisfa la regola «Uso commerciale» di `AGENTS.md` (deciso dal coordinatore, punto 74 a). Escluso anche dal confronto di D3. Si può riproporre con un emendamento di C-03 dopo la scadenza del brevetto, con la verifica dello stato alla fonte (§4.3).
- **Nearest (replica del vicino)**: nessuna fonte letta fissa quale vicino si copia, quindi i pesi non sono verificabili alla fonte. Una convenzione scelta dal contratto è possibile solo come decisione del coordinatore (§15, precisazione 4).
- **Pei e Tam 2000** (lineare 5×5, citato da Malvar et al. come riferimento [4]): testo primario non accessibile senza abbonamento, pesi non verificabili.
- **Dubois 2005** (demosaicing nel dominio della frequenza, IEEE Signal Processing Letters 12): testo primario non letto (non accessibile senza abbonamento); pesi non verificabili.
- **Leung, Jeon, Dubois 2011** (LSLCD, filtri ai minimi quadrati): la variante `TO` ha filtri fissati da un addestramento; i coefficienti sono solo nel pacchetto software della pagina degli autori, che non dichiara una licenza, e il testo primario non è stato letto: pesi non verificabili e licenza incerta (AGENTS.md, «Componenti»). La variante `ST` si addestra sull'immagine stessa: pesi che dipendono dai dati, fuori da ADR-09.b riga d.
- **Edge-aware** (RCD e simili): fuori dalla formulazione P0 (L1); nessuna caratterizzazione con RCD (§9.6).

### 4.2 `K-BIL`

Fonte: Alleysson et al. 2005, eq. (2): `F_RB = [1 2 1; 2 4 2; 1 2 1]/4`, `F_G = [0 1 0; 1 4 1; 0 1 0]/4`, applicati ai canali R, G, B della CFA «riempiti di zeri» nei siti degli altri colori. Eq. (1) della stessa fonte (R a G in riga R, R a B) ed eq. (1) di Malvar et al. 2004 (G a R, G a B) danno gli stessi valori, confrontati con valori scritti a mano; gli altri casi seguono per le simmetrie verificate (§4.6). Tabella effettiva (spostamenti `(d_x, d_y)` in ordine canonico):

| Sito | → R | → G | → B |
|---|---|---|---|
| R | `(0,0) 1` | `(0,−1) 1/4; (−1,0) 1/4; (1,0) 1/4; (0,1) 1/4` | `(−1,−1) 1/4; (1,−1) 1/4; (−1,1) 1/4; (1,1) 1/4` |
| Gr | `(−1,0) 1/2; (1,0) 1/2` | `(0,0) 1` | `(0,−1) 1/2; (0,1) 1/2` |
| Gb | `(0,−1) 1/2; (0,1) 1/2` | `(0,0) 1` | `(−1,0) 1/2; (1,0) 1/2` |
| B | `(−1,−1) 1/4; (1,−1) 1/4; (−1,1) 1/4; (1,1) 1/4` | `(0,−1) 1/4; (−1,0) 1/4; (1,0) 1/4; (0,1) 1/4` | `(0,0) 1` |

### 4.3 Malvar-He-Cutler: escluso

Fuori dai candidati e dal confronto (§4.1; punto 74 a). Fatti che restano utili a un emendamento futuro: i pesi della fonte (Fig. 2, coefficienti scalati di 8; fattore 1/8 dalle eq. (1)-(3) con `α = 1/2`, guadagni `β = 5/8`, `γ = 3/4`) sono stati letti e verificati in aritmetica razionale nella stesura di questo contratto, e Getreuer 2011 ne conferma la scala. Un emendamento che li riproponga riporta la tabella, la verifica con `tools/check_demosaic_weights.py` e lo stato del brevetto letto alla fonte a quella data.

### 4.4 `K-FS3` e `K-FS11`

Fonte: Alleysson, Süsstrunk, Hérault 2005, §III-B e §III-D. Il metodo è una composizione di passi lineari a pesi fissi, quindi un kernel lineare a pesi fissi per fase (fatto). Regola, nell'aritmetica esatta della definizione:

1. luminanza `Φ(p) = Σ_e L(e) x(p + e)`, con `L` il kernel di luminanza del candidato;
2. crominanza multiplata `Ψ(q) = x(q) − Φ(q)` (passo 2: filtro passa-alto ortogonale, «obtained by subtracting the estimated luminance from the CFA image»);
3. demultiplazione per canale `Ψ_c(q) = m_c(q) Ψ(q)`, con `m_c(q) = 1` se `χ(q) = c`, 0 altrimenti (eq. (6)-(7), (10)-(11));
4. interpolazione `Ψ̂_c(p) = Σ_e K_c(e) Ψ_c(p + e)`, con `K_R = K_B = F_RB` e `K_G = F_G` di eq. (2);
5. `ŷ_c(p) = Φ(p) + Ψ̂_c(p)`.

Kernel di luminanza: `K-FS3` usa eq. (9), `L = [1 2 1; 2 4 2; 1 2 1]/16` (`a = 1/16`, `b = 1/8`, `c = 1/4`); `K-FS11` usa il filtro di Fig. 4-b, 11×11 diviso 128, con righe, dall'alto:

```
0  0  0  0  1   0  1  0  0  0  0
0  0  0 -1  0  -2  0 -1  0  0  0
0  0  1  1  2   1  2  1  1  0  0
0 -1  1 -5  3  -9  3 -5  1 -1  0
1  0  2  3  1   7  1  3  2  0  1
0 -2  1 -9  7 104  7 -9  1 -2  0
1  0  2  3  1   7  1  3  2  0  1
0 -1  1 -5  3  -9  3 -5  1 -1  0
0  0  1  1  2   1  2  1  1  0  0
0  0  0 -1  0  -2  0 -1  0  0  0
0  0  0  0  1   0  1  0  0  0  0
```

Fatto (verificato, §4.6): entrambi i kernel di luminanza soddisfano le tre condizioni di eq. (9) in ogni tipo di sito, cioè pesi totali di R, G, B uguali a 1/4, 1/2, 1/4. È un controllo parziale della trascrizione di Fig. 4-b: rileva un errore isolato, non due errori che si compensano nella stessa classe di colore. Regola: l'autore di D2b trascrive Fig. 4-b una seconda volta, in modo indipendente, dalla copia della fonte con lo SHA-256 registrato in §5, e confronta la propria trascrizione con questa prima di ricavare la tabella; una differenza ferma D2b e torna a questo contratto.

Scelta del contratto, dichiarata: la fonte scrive per il passo 4 «using for example filters similar to the ones defined in eq. 2» e «a simple bilinear interpolation is sufficiently accurate»; il contratto fissa i filtri di eq. (2), unici con pesi stampati nella fonte.

Tabella effettiva: la composizione dei passi 1-5 dà, per ogni (sito, canale), l'unica tabella `w_{τ,c}(d) = L(d) + Σ_e K_c(e) m_c(p + e) [δ(d − e) − L(d − e)]`, con i termini nulli tolti. È un dato del contratto nella forma generatrice; l'oracle di D2b la ricava dalla definizione e la confronta con le impronte di §4.6. Se D3 nomina uno di questi due metodi, il suo emendamento scrive la tabella effettiva per esteso.

### 4.5 Criterio di scelta

Regola, fissata prima del confronto (ADR-09.b §b.1). Su ogni realizzazione delle fixture di sviluppo (§9.1), con le metriche di §9.2 calcolate dall'uscita dell'oracle E di D2b:

1. **Ammissibilità.** Un candidato è ammissibile se, su ogni realizzazione, soddisfa ogni soglia di §9.3: errore per canale, massimo e dei rapporti, aliasing di crominanza e di luminanza per banda, risoluzione per direzione, zipper e overshoot. `K-BIL` è ammissibile per costruzione sulle soglie con riferimento bilineare (uguaglianza); l'overshoot di `K-BIL` è 0 perché i suoi pesi sono non negativi a somma 1 (combinazione convessa, fatto).
2. **Scelta.** Fra gli ammissibili, quello con il minimo di `E_tot` (§9.2) medio sulle realizzazioni della scena a banda limitata.
3. **Parità** (uguaglianza esatta dei valori di `E_tot` calcolati dall'oracle): raggio `r` minore; poi `max_τ,c Σ_d w²` minore (fattore di varianza, §6.2); poi ordine degli ID della tabella di §4.1.

D3 registra metriche, ammissibilità e scelta in `docs/evidence/M3d-confronto.md`; il suo emendamento nomina un solo metodo. Gli altri restano fuori da P0. Un metodo che fallisce il gate non si sostituisce con un altro candidato senza riaprire C-03 con review (ADR-09.b §b.1).

### 4.6 Controllo dei pesi

Comando: `python3 -S tools/check_demosaic_weights.py` (aritmetica razionale, `fractions`; `--tabelle` stampa anche le tabelle effettive per esteso); uscita 0 se ogni controllo passa, altrimenti la diagnosi. Rigenera le impronte SHA-256 e l'intervallo di `R_os` (§9.3). Fatti verificati per ogni candidato, su tutte le dodici coppie (sito, canale):

- somma dei pesi 1: campo costante acromatico riprodotto esattamente;
- somma dei pesi sui siti di ogni colore d'ingresso `k` uguale a `[k = c]`: campo costante colorato riprodotto esattamente (ogni canale costante con valore proprio);
- momenti del primo ordine nulli per ogni colore d'ingresso: rampe lineari, anche diverse per canale, riprodotte esattamente;
- simmetria per specchio orizzontale e verticale attorno al sito, per trasposizione nei siti R e B; tabella di Gr uguale alla trasposta di Gb; tabella invariata sotto lo scambio R ↔ B (con Gr ↔ Gb);
- `w_{χ,χ} = δ_0` (`measured_preserved`);
- pesi diadici con numeratore `< 2^53`: rappresentabili esattamente in f64; peso non nullo minimo in modulo 1/4, 1/64, 1/512 per `K-BIL`, `K-FS3`, `K-FS11` (quindi `|w| ≥ 2⁻⁹`);
- invarianza della tabella per tipo di sito sui quattro pattern × quattro offset;
- per `K-FS3` e `K-FS11`: i kernel di luminanza soddisfano le condizioni di eq. (9) in ogni sito.

Impronte SHA-256 della tabella effettiva in forma canonica (una riga `sito canale d_x d_y num/den` per peso non nullo, nell'ordine sito R, Gr, Gb, B; canale R, G, B; ordine canonico degli spostamenti; terminatore `\n`; ASCII):

| ID | SHA-256 |
|---|---|
| `K-BIL` | `7fd425e2bcfe6133981da4da79c59a9471ea77e6b43e4cfd04bfaaed93f7d8a2` |
| `K-FS3` | `f27cfb57ec3534aad07e01e1006cfac2eaa25efb216a84fc32a70768f201abbc` |
| `K-FS11` | `fbfc57fb0d33347ecfce478b72a6e53d8c0be9f71f7f4b05755a07f7efc82e9b` |

Lo strumento verifica il contratto, non è un oracle dei test: l'oracle di D2b è scritto da chi non scrive l'operatore e ricava le tabelle dalle definizioni di §4.2 e §4.4.

## 5. Riferimenti indipendenti e stato

| Riferimento | Dove | Stato | Che cosa se ne prende |
|---|---|---|---|
| H. S. Malvar, L.-w. He, R. Cutler, «High-quality linear interpolation for demosaicing of Bayer-patterned color images», Proc. IEEE ICASSP 2004, pp. 485-488, doi 10.1109/ICASSP.2004.1326587 | copia dell'editore dell'autore: `https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/Demosaicing_ICASSP04.pdf` (SHA-256 della copia letta `3ff72638c049336f2fd0471810498e38de7c3ab88b3299f099033eb6ea7de24a`) | letto integralmente (4 pagine) | eq. (1), concorde con il bilineare di §4.2; trattamento dei bordi della fonte (riscalatura del bilineare) non adottato (§7); Fig. 2 ed eq. (2)-(5) solo per §4.3 |
| P. Getreuer, «Malvar-He-Cutler Linear Image Demosaicking», Image Processing On Line 1 (2011), pp. 83-89, doi 10.5201/ipol.2011.g_mhcd | `https://www.ipol.im/pub/art/2011/g_mhcd/article.pdf` (SHA-256 `e5d80b13743e3fe1813e41670c8e1b58c7742890501302e076c5b37ca1b01a60`) | letti §1-§2 e Fig. 3 | solo per §4.3 (conferma della scala dei pesi); nessun testo né codice copiato (articolo CC BY-NC-SA, codice con licenze miste) |
| D. Alleysson, S. Süsstrunk, J. Hérault, «Linear demosaicing inspired by the human visual system», IEEE Transactions on Image Processing 14(4), pp. 439-449, 2005, doi 10.1109/TIP.2004.841200 | copia d'autore ad accesso aperto, EPFL Infoscience, record 50200, file `ASH05.pdf` (SHA-256 `8758f084ec28100decdeda551ef717f10f35945511f96669c3688d2df8643495`) | letti §I-§III, i passi dell'algoritmo e Fig. 4; §IV-§V non letti per intero | eq. (1)-(2) (bilineare), eq. (5)-(11) (modello luminanza-crominanza), Fig. 4-b (filtro 11×11), passi 1-5 |
| JCGM 100:2008 (GUM) §5.1.2 eq. (10) | — | non riletto (come ADR-03.b §b.3) | identità della varianza di una combinazione lineare (§6.2) |
| Aritmetica degli intervalli e regola I | ADR-17.b §b.10, ADR-09.b §b.3 | come nei contratti citati | tolleranze di §9 e §12 |
| US 7,502,505 B2, «High-quality gradient-corrected linear interpolation for demosaicing of color images» | `https://patents.google.com/patent/US7502505B2/en` | letti stato, date e rivendicazioni indipendenti (1, 7, 19, 23, 30) | motivo dell'esclusione di Malvar-He-Cutler (sotto) |
| EP 1 577 833 A1, stessa famiglia | `https://patents.google.com/patent/EP1577833A1/en` | letto lo stato | stato di brevetto di Malvar-He-Cutler in Europa |
| US 8,165,389 B2, «Adaptive interpolation with artifact reduction of images», continuazione | `https://patents.google.com/patent/US8165389B2/en` | letto lo stato | metodo adattivo, fuori da P0 |
| RCD, descrizione nel README del repository dell'autore | `https://github.com/LuisSR/RCD-Demosaicing` (licenza GPL-3.0) | letta la descrizione in quattro passi | motivo del limite di §9.6 |

Stato di brevetto e licenza dei metodi (fatti dalle fonti indicate; lo stato legale riportato da Google Patents è una sua deduzione, non un parere legale):

- `K-BIL`: interpolazione bilineare per canale, descritta come metodo di base da entrambe le fonti; nessun brevetto individuato. Pesi pubblicati in letteratura.
- Malvar-He-Cutler (escluso): US 7,502,505 B2, concesso, stato «Active» con la data di scadenza corretta riportata nella pagina citata (titolare indicato nella stessa pagina). Le rivendicazioni indipendenti descrivono l'interpolazione con correzione del gradiente e un guadagno determinato minimizzando l'errore quadratico (1, 7), regolato sulle caratteristiche del sensore (19) o variato su statistiche globali dell'immagine (23), e un sistema (30). EP 1 577 833 A1: stato «Withdrawn». Domande della famiglia in JP, KR, CN: stato non verificato. Esclusione decisa dal coordinatore (punto 74 a).
- `K-FS3`, `K-FS11`: nessun brevetto individuato. Evidenza della ricerca fatta: due ricerche con un motore di ricerca generale sul web (non una banca dati dei brevetti), con i termini «patent demosaicing luminance chrominance frequency selection» più i nomi degli autori dell'articolo e l'ente, e «patent "demosaicing" "frequency selection" luminance chrominance color filter array linear filter»; esito: solo pubblicazioni scientifiche (l'articolo, la pagina del laboratorio con il materiale supplementare, lavori successivi degli stessi autori), nessun brevetto. Limite: la ricerca non copre le banche dati dei brevetti. Regola: lo stato si ricontrolla al Gate M3.d su una banca dati dei brevetti (Google Patents o Espacenet) per termini tecnici e per inventori, con l'esito nel record del gate (punto 74 a).
- Nessuna derivazione da software esistente (DEC-02, NC-15): i pesi vengono dai testi.

## 6. Numerica, stabilità e varianza

### 6.1 Campioni

Regola (sequenza fissata, ADR-09.b §b.3, E punto 1):

- campione `measured` (`measured_preserved = true`): copia bit per bit di `x(p)`, senza operazioni;
- campione `interpolated` valido (§7): `a_0 = 0`; per i termini di `S(τ(p), c)` nell'ordine canonico, `t_k = fl64(w_k · x(p + d_k))` e `a_k = fl64(a_{k−1} + t_k)`; il campione è `fl_T(a_n)`, con `T` il `sample_type` dell'ingresso, arrotondamento al più vicino pari. I pesi sono esatti in f64 (§4.6); `x` si converte esattamente in f64. Nessuna FMA, ambiente FP di ADR-07 (`-ffp-contract=off`, MXCSR al più vicino senza FTZ né DAZ, altrimenti `numeric`, `cpu.fp_mode`). Divergenza dichiarata da §10.4 campo 6 («f32»): l'uscita ha il `sample_type` dell'ingresso, f32 o f64, come ADR-06, «Piano del job del debayer» («con lo stesso tipo di campione», `out_sample_bytes` 4 o 8); ADR-03.b §b.3 fissa la stessa geometria e la stessa unità.
- Nessun clipping: un'uscita negativa resta negativa, da ingressi negativi e, con pesi negativi, da ingressi positivi (T-M3D-KER-01, mutazione «clamp a 0» rilevata). Nessun guadagno di canale: i pesi sono quelli della tabella, l'uscita ha l'unità dell'ingresso (§10.4, campo 6).
- Rappresentabilità (ADR-17.b §b.10, stesse regole di ADR-17.a): danno il bit `result_nonfinite` sul piano, con campione e varianza NaN, un prodotto `w · x` con operandi non nulli e risultato zero o subnormale, un risultato non finito, una conversione al tipo d'uscita di un valore non nullo che diventa zero o subnormale. La somma a segni misti non si controlla; uno zero esatto è valido.

Fatto: `|ŷ_c(p)| ≤ Σ_d |w(d)| · max |x|`, con `Σ|w| ≤ 195/64` su tutti i candidati (§4.6, `K-FS11`). Un ingresso f32 vicino al massimo rappresentabile può dare un'uscita non finita, che diventa `result_nonfinite`, solo con `Σ|w| > 1`: con pesi non negativi (`K-BIL`) l'uscita è una combinazione convessa e resta entro i valori d'ingresso (fatto). Con ingresso f32 il prodotto `w · x` in f64 non va in underflow (fatto: `|x| ≥ 2⁻¹⁴⁹` per un f32 non nullo e `|w| ≥ 2⁻⁹` per ogni peso non nullo dei candidati (§4.6), prodotto `≥ 2⁻¹⁵⁸`, normale in f64); può andarci con ingresso f64.

Fatto: con la sequenza fissata ogni operazione è fra quelle che IEEE 754 arrotonda correttamente, quindi un oracle che riproduce in aritmetica razionale l'arrotondamento di ciascuna nell'ordine canonico dà lo stesso valore del prodotto (tolleranza 0, ADR-09.b §b.3 E punto 1). Rispetto al valore esatto `V = Σ w x` (razionale), il valore del prodotto sta nell'intervallo della regola I (fattore `[1 − u, 1 + u]`, `u = 2⁻⁵³`, per ogni prodotto e somma) più ½ ulp del tipo d'uscita se f32: è la tolleranza per campione che D1 propaga nelle metriche (§9.4).

### 6.2 Varianza dei campioni

Regola (ADR-03.b §b.3, «Varianza dei campioni»):

- campione `measured`: varianza copiata bit per bit da `v(p)`;
- campione `interpolated` valido: `Var(ŷ_c(p)) = Σ_d w(d)² v(p + d)`, con la sequenza di §6.1 (`t_k = fl64(fl64(w_k · w_k) · v_k)`, `w_k · w_k` esatto, somma nell'ordine canonico, un arrotondamento al tipo d'uscita). Esatta rispetto al modello `diagonal_independent` dell'ingresso anche con pesi negativi (identità della varianza di una combinazione lineare, GUM §5.1.2 eq. (10); fatto). Rappresentabilità: ADR-17.b §b.10, con la somma di termini non negativi controllata.
- uscita con varianza: `variance_scope = marginal` (ADR-03.b §b.4); `variance_propagation = linear_weights`.

Fattori di varianza per varianza d'ingresso unitaria, `Σ_d w(d)²` (fatti, §4.6; i valori per i siti verdi valgono per Gr e Gb):

| ID | Sito R: R, G, B | Siti Gr e Gb: R, G, B | Sito B: R, G, B |
|---|---|---|---|
| `K-BIL` | 1, 1/4, 1/4 | 1/2, 1, 1/2 | 1/4, 1/4, 1 |
| `K-FS3` | 1, 173/512, 321/1024 | 137/256, 1, 137/256 | 321/1024, 173/512, 1 |
| `K-FS11` | 1, 46121/65536, 49357/65536 | 24213/32768, 1, 24213/32768 | 49357/65536, 46121/65536, 1 |

### 6.3 Blocco fra canali

Regola (ADR-17.b §b.4): per ogni pixel con varianza, i tre piani `channel_covariance` nell'ordine (R,G), (R,B), (G,B):

```
Cov(ŷ_c(p), ŷ_e(p)) = Σ_{d ∈ S(τ,c) ∩ S(τ,e)} w_{τ,c}(d) · w_{τ,e}(d) · v(p + d)
```

con la sequenza di §6.1 sugli spostamenti dell'intersezione in ordine canonico (`t_k = fl64(fl64(w_{c,k} · w_{e,k}) · v_k)`, `w_c · w_e` esatto, `a_k = fl64(a_{k−1} + t_k)`) e un arrotondamento al tipo d'uscita. Nullo dove i supporti sono disgiunti (sempre per `K-BIL`), non nullo dove si condividono campioni (gli altri candidati, compreso il campione misurato: per esempio `K-FS3` nel sito R dà `Cov(R, G) = (1/8) v(p)`). NaN se il pixel è invalido nel piano `c` o nel piano `e`. Rappresentabilità: ADR-17.b §b.10 senza eccezioni. Un prodotto `t_k` con operandi non nulli e risultato zero o subnormale, un risultato non finito, una conversione al tipo d'uscita di un valore non nullo che diventa zero o subnormale accendono `result_nonfinite` su entrambi i piani `c` ed `e`, con campioni e varianze NaN e i blocchi delle coppie che li contengono NaN. La somma a segni misti non si controlla; uno zero esatto è valido. Blocchi per varianza unitaria `Σ w_c w_e` (fatti, §4.6): `K-BIL` 0 ovunque; `K-FS3` sito R (RG, RB, GB) = 1/8, 3/16, 13/128, siti verdi 1/8, 9/64, 1/8; `K-FS11` sito R 97/128, 103/128, 10715/16384, siti verdi 97/128, 5477/8192, 97/128; sito B per scambio R ↔ B.

Fatto: le righe hanno al più 101 termini, molto meno di `2²⁷`: il margine `ε = 2⁻²¹` della semidefinitezza di ADR-17.b §b.4 vale per il debayer senza un `ε` proprio. Le somme del blocco hanno termini di segno misto, dove l'errore relativo di `c` non è limitato; vale però il limite assoluto per Cauchy–Schwarz, `|ĉ − c| ≤ γ_n Σ_d |w_c(d) w_e(d)| v(p + d) ≤ γ_n sqrt(Σ w_c² v · Σ w_e² v) = γ_n sqrt(v_c v_e)`, quindi l'errore su `ρ = c / sqrt(v_c v_e)` resta `≤ γ_n` più gli arrotondamenti di `v_c`, `v_e` e di uscita, come nella derivazione di ADR-17.b §b.4. Il blocco è presente su ogni uscita con varianza (OB-21).

### 6.4 Righe

Regola (ADR-17.b §b.1, «Righe»; decisione 3 del coordinatore). Tipo generico «riga», creato da M3.d:

```
struct sample_ref { std::string source; std::uint32_t plane; std::uint32_t x; std::uint32_t y; };
struct row_term   { sample_ref input; double weight; };
using  row = std::vector<row_term>;
row demosaic_rows(const image& cfa_input, const std::string& source,
                  std::uint32_t plane, std::uint32_t x, std::uint32_t y);
```

- `source` ha il tipo delle chiavi del DAG e vale il riferimento dell'ingresso del nodo del debayer, `node_input::ref()` (chiave del nodo padre, oppure `input:<sha256>:<size>` per un file); coordinate in base 0, centro del pixel sulle coordinate intere (decisione 4).
- Funzione pura dell'ingresso e dei parametri del nodo. La firma non riceve metodo e versione: il metodo è l'unico P0 nominato in D3 e la sua versione è una costante del prodotto (`method_version`), scritta in `demosaic` dell'uscita.
- Ordine canonico per (`source` in ordine dei byte, `plane`, `y`, `x`), senza duplicati. Per il debayer `source` e `plane` (0, l'unico piano della CFA) sono comuni a tutti i termini, quindi l'ordine è quello canonico degli spostamenti di §1.
- Campione `measured` valido: un solo termine `{source, 0, x, y}` con peso 1. Campione `interpolated` valido: un termine per ogni `d ∈ S(τ(p), c)`, `{source, 0, x + d_x, y + d_y}`, peso `w(d)` (esatto in `double`). La riga è esatta (pesi fissati).
- Campione d'uscita invalido sul piano (NaN, qualunque bit, compreso il bit 9, secondo §7): errore `invalid_input`, `demosaic.row_invalid_sample`, mai una riga vuota né un `std::optional` (L4 (i)). Una riga vuota dichiarerebbe una varianza nulla.
- `plane ≥ 3`, `x ≥ width`, `y ≥ height`: `invalid_input`, `demosaic.row_coordinates`; ingresso che non passa il controllo 1 di §2: `invalid_input`, `demosaic.layout` (gli altri controlli di §2 sono del job: leggono la ricetta e la provenance, che la funzione delle righe non riceve); `source` vuota: `invalid_input`, `demosaic.row_source`.
- Fatto: con le righe, `Σ ρ x` riesegue la somma di §6.1 e dà il campione del prodotto (T-M3D-ROW-01); `Σ ρ² v` e `Σ ρ_c ρ_e v` danno varianza e blocco di §6.2 e §6.3.

## 7. Maschere, metadati e bordi

Regola dei bordi e dei vicini invalidi (L4, opzione A; ADR-03.b §b.3 e §b.6):

- **Piano misurato** (`measured_preserved`): dipende solo dal proprio campione; bit, valore e varianza copiati.
- **Piano interpolato**: se ogni `p + d`, `d ∈ S(τ(p), c)`, cade nell'immagine, il campione è valido solo se tutti quei campioni sono validi; i bit d'uscita sono l'unione dei bit di quei campioni (T-M2E-14). Se almeno un `p + d` cade fuori, il piano ha il bit 9 `support_incomplete` più l'unione dei bit dei campioni interni. Ogni piano con un bit acceso ha campione e varianza NaN. Nessuna rinormalizzazione dei pesi, nessuna riflessione: un campione invalido non entra mai nei pesi con il suo valore.
- **Supporto** = spostamenti con peso non nullo nella tabella effettiva (§1). Un campione con peso nullo non entra nell'unione.
- **Casi degeneri** (dimensioni scritte larghezza×altezza): larghezza o altezza minori di `2r + 1`, immagini alte una riga (N×1) e larghe una colonna (1×N), dimensioni dispari seguono la stessa regola, senza casi speciali e senza stop; la geometria d'uscita è quella d'ingresso. Fatto: un campione interpolato ha il bit 9 quando il suo supporto esce dall'immagine; un supporto tutto orizzontale (per esempio Gr → R di `K-BIL`) resta completo in un'immagine alta una riga (N×1), e il campione è valido; in un'immagine larga una colonna (1×N) lo stesso supporto esce e il campione ha il bit 9 (T-M3D-MSK-01 ha i due casi). Precisazione del contratto (§15).
- **Saturazione**: il bit `saturated` si propaga per unione: ogni pixel saturo invalida i campioni interpolati il cui supporto lo contiene, entro il raggio `r` (dilatazione, caratterizzata nel record di D11 e nel benchmark).
- **Coverage**: in ingresso si ferma (§2, controllo 6); l'uscita non ha coverage.

Metadati d'uscita (T-M3D-KER-01, T-M3D-JOB-01): `layout = rgb`, `planes = 3`, `cfa` assente, stessa geometria, `sample_type`, unità, fase (`calibrated`, copiata) e linearità dell'ingresso; `demosaic` con `source_cfa` = `cfa` dell'ingresso, `method`, `method_version`, `measured_preserved`, `variance_propagation = linear_weights`; `variance_scope = marginal` e `channel_covariance` se c'è varianza; `frame_metadata` copiati; `header_cards` senza `BAYERPAT`, `XBAYROFF`, `YBAYROFF` (ADR-03.b §b.3: pattern e offset vivono in `ASTRDPAT`, `ASTRDXOF`, `ASTRDYOF`); `measure = merge_measure(ingresso, {samples.interpolated})` (ADR-03.b §b.13, OB-20). Pattern, offset e metodo restano nella provenance (§10).

## 8. Determinismo

- Tabella dei pesi, `method` e `method_version` fissi; nessuna scelta casuale, nessun seed nel prodotto.
- Ordine canonico delle somme (§6.1); ogni campione d'uscita è funzione dei soli campioni del suo supporto, quindi l'uscita è bit-identica a ogni residenza, `tile_rows`, numero di worker (ADR-06, «Estensione M3.d»; T-M3D-BLK-01).
- Percorsi `cpu_scalar` e `cpu_avx2` con lo stesso codice scalare (L7): uscite bit-identiche, verificate con `ASTRO_TEST_SIMD=avx2` sulle stesse attese (T-M3D-KER-01).
- Report e provenance deterministici: conteggi interi, campi in ordine fisso.

## 9. Fixture, metriche, soglia e gate

### 9.1 Fixture

`FIX-SYN-CFA-01` (generatore D2a, oracle D2b; scritti da chi non scrive l'operatore, senza codice di prodotto). Ingresso esatto dell'oracle E: i valori f32 della CFA, presi come razionali esatti. Verità della scena: in f64 o `long double` con un bound derivato in D1, oppure classe D di ADR-09.b; le due parti (oracle E del kernel e verità della scena) restano separate.

| Sotto-fixture | Contenuto | Uso |
|---|---|---|
| `bl` | scena RGB a banda limitata, somma finita di sinusoidi per canale, media `μ_k` e ampiezza totale `A_k` per canale | `E_c`, `E^∞_c`, `E_RG`, `E_BG`, `E_tot` |
| `zp` | zone plate acromatico `s(p) = μ + A cos(π κ |p − p_0|²)`, frequenza locale `ν(p) = κ |p − p_0|` cicli/pixel | aliasing di crominanza e di luminanza per banda |
| `gr` | reticoli acromatici `μ + A cos(2π f (p_x cos θ + p_y sin θ) + φ)` per `θ ∈ {0°, 90°, 45°, 135°}` e `f` su una griglia | risoluzione |
| `st` | gradini netti fra due livelli, acromatici e cromatici (rapporti `Δ_R : Δ_G : Δ_B` non tutti uguali, un canale può non cambiare), con orientazione 0°, 90°, 45°, 135° e una obliqua | overshoot e zipper |
| `ker` | campo costante, rampe, campi polinomiali, offset costanti per posizione del periodo, campioni CFA negativi, quattro pattern × quattro offset, varianze distinte per pixel | T-M3D-KER-01, T-M3D-VAR-01 |
| `msk` | pixel invalidi e saturi in posizioni note, bordi, casi degeneri (larghezza o altezza `< 2r + 1`, N×1 e 1×N in larghezza×altezza, dispari), crop a offset dispari | T-M3D-MSK-01, T-M3D-PAT-01 |

Fixture di sviluppo (D3) e del gate (D9) con generatori o seed disgiunti (ADR-09.b §b.1, §13.15 punti 1 e 6). Vincoli che D1 rispetta nel fissare i parametri:

- `bl`: `μ_G > (195/64) · max_k A_k` più il margine d'arrotondamento che D1 deriva. Fatto: `ŷ_c − μ_c = Σ w (x − μ)` perché la tabella riproduce i campi costanti colorati (§4.6), quindi `|ŷ_c − μ_c| ≤ Σ|w| · max_k A_k` e, con `Σ|w| ≤ 195/64`, `ŷ_G > 0` su ogni candidato lineare: i rapporti sono sempre definiti. Anche `s_G > 0`. Regola: le frequenze delle sinusoidi di `bl` stanno dentro le regioni di H-BL di ogni canale, così che `E_c` misuri l'errore d'interpolazione e non l'aliasing, che si misura su `zp`.
- `zp`: `ν` fino a 1/2 ciclo/pixel nel dominio interno, oltre la regione di Nyquist dei siti R e B (H-BL), così che l'aliasing sia misurato.
- `gr`: griglia di `f` e finestra scelte in modo che la proiezione su `cos`/`sin` alla frequenza nota separi la componente in banda dalle sue repliche spettrali (per un kernel di periodo 2 le repliche stanno a `f` più i vettori `(1/2, 0)`, `(0, 1/2)`, `(1/2, 1/2)`); in particolare si escludono le `f` in cui una replica ha lo stesso modulo (per esempio `f = 1/4` lungo gli assi), e la finestra contiene un numero intero di periodi di ogni componente.
- `st`: `max_k |Δ_k| > 0`, che definisce la normalizzazione di `O` e `Z` (§9.2); almeno un gradino cromatico ha un canale con `Δ_c = 0`, così che il travaso del gradino degli altri canali in quel canale sia misurato.
- Nessun pixel invalido nelle sotto-fixture delle metriche.

### 9.2 Metriche

Regola: ogni metrica si calcola in modo deterministico sull'immagine d'uscita, contro la verità della scena, con la stessa formula per ogni metodo (L8, A). Dominio: i pixel **interni**, a distanza `≥ M` dal bordo, con `M ≥ 6` (il raggio massimo dei candidati lineari, §4.1) fissato da D1 e uguale per tutti i metodi e per il gate. Luminanza d'uscita `Y = (ŷ_R + ŷ_G + ŷ_B)/3` sulle scene acromatiche.

| Metrica | Definizione | Unità |
|---|---|---|
| `E_c` | RMS di `ŷ_c − s_c` sui pixel interni di `bl`, per canale | unità dell'ingresso |
| `E_tot` | `sqrt((E_R² + E_G² + E_B²)/3)` | unità dell'ingresso |
| `E_RG`, `E_BG` | RMS di `ŷ_R/ŷ_G − s_R/s_G` e di `ŷ_B/ŷ_G − s_B/s_G` su `bl` | adimensionale |
| `E^∞_c` | massimo di `|ŷ_c − s_c|` sui pixel interni di `bl`, per canale (code dell'errore) | unità dell'ingresso |
| `A_b` | aliasing cromatico nella banda `b` di `ν` su `zp`: `Σ_{p ∈ b} ((ŷ_R − ŷ_G)² + (ŷ_B − ŷ_G)²) / Σ_{p ∈ b} 2 (s(p) − μ)²` (la verità ha crominanza nulla) | adimensionale |
| `A^Y_b` | errore di luminanza nella banda `b` di `ν` su `zp`: `Σ_{p ∈ b} (Y(p) − s(p))² / Σ_{p ∈ b} (s(p) − μ)²`, stessi pixel interni e stesse bande di `A_b`. Su una scena acromatica `Y − s` contiene l'aliasing di luminanza (moiré) e l'attenuazione in banda (misurata da sola da `MTF`); la soglia limita la somma dei due contributi | adimensionale |
| `MTF_θ(f)` | ampiezza della componente di `Y` alla frequenza `f` del reticolo `gr` (minimi quadrati su costante, `cos`, `sin`, pixel interni) divisa per `A` | adimensionale |
| `f50_θ` | la più piccola `f` della griglia con `MTF_θ(f) < 1/2`, interpolata linearmente fra quella e la precedente; se è la prima della griglia, l'interpolazione parte da `MTF_θ(0) = 1` (fatto: somma dei pesi 1, §4.6); 1/2 se la soglia non è mai attraversata | cicli/pixel |
| `O` | overshoot su `st`: massimo sui pixel interni, sui canali e sulle orientazioni di `max(ŷ_c − max(a_c, b_c), min(a_c, b_c) − ŷ_c, 0) / max_k |Δ_k|`, con `a_c`, `b_c` i due livelli del canale `c` e `Δ_k = b_k − a_k`: una sola scala, fissata dal contratto, per tutti i canali, anche per quelli con `Δ_c = 0` | adimensionale |
| `Z` | zipper su `st` a 0°, 90°, 45°, 135°: per ogni linea parallela al bordo a distanza `≤ M` dal bordo (con `n` pari campioni interni), `|Σ_k (−1)^k ŷ_c(k)| / (n · max_k |Δ_k|)`; massimo su linee, canali, orientazioni (la verità, costante lungo la linea, dà 0) | adimensionale |

### 9.3 Soglie (ADR-09.b §b.4)

Classe P per ogni soglia: riferimento = fatto derivato dal modello della fixture, margine = scelta del contratto. Il riferimento `M_BIL` è la stessa metrica calcolata sull'uscita dell'oracle E di `K-BIL` sulla stessa realizzazione (risposta analitica di un kernel noto sulla fixture, ADR-09.b §b.3, P).

| Metrica | Soglia | Riferimento (fatto) | Margine (scelta) e motivo |
|---|---|---|---|
| `E_RG`, `E_BG` | `≤ 1 · M_BIL` | `K-BIL` su `bl` | 1: un metodo P0 non peggiora l'errore dei rapporti del metodo lineare più semplice documentato |
| `E_c` (per canale) | `≤ 1 · M_BIL` | `K-BIL` su `bl` | 1, stesso motivo |
| `E^∞_c` (per canale) | `≤ 1 · M_BIL` | `K-BIL` su `bl` | 1, stesso motivo, sul massimo |
| `A_b` (per banda) | `≤ 1 · M_BIL` | `K-BIL` su `zp` | 1, stesso motivo, banda per banda |
| `A^Y_b` (per banda) | `≤ 1 · M_BIL` | `K-BIL` su `zp` | 1: nessuna banda con più errore di luminanza del bilineare |
| `f50_θ` (per direzione) | `≥ 1 · M_BIL` | `K-BIL` su `gr` | 1: non meno risoluzione del bilineare in nessuna direzione |
| `Z` | `≤ 1 · M_BIL` | `K-BIL` su `st` | 1, stesso motivo |
| `O` | `≤ m_O · R_os` | `R_os = Si(π)/π − 1/2`, sovraelongazione della risposta al gradino del passa-basso ideale: con taglio `ω_c` la risposta è `1/2 + Si(ω_c t)/π`, massima in `ω_c t = π`, quindi indipendente da `ω_c` (fatto; intervallo razionale calcolato da `tools/check_demosaic_weights.py`: `R_os ∈ [0.089489872236084, 0.089489872236084]`, ampiezza `< 10⁻⁴³`). Valore della soglia: l'estremo inferiore razionale dello strumento troncato a 15 decimali, `0.089489872236083` (`≤ R_os`, scelta prudente) | `m_O = 1`: nessuna oscillazione oltre quella di un ricostruttore ideale a banda limitata. Il riferimento bilineare darebbe 0 (combinazione convessa) ed escluderebbe ogni filtro con pesi negativi senza un motivo di prestazione |

Per ogni soglia, i sette punti di ADR-09.b §b.4: (1) stimando, unità, metrica e dominio: tabella di §9.2, pixel interni; (2) classe P, riferimento e margine separati: tabella sopra; (3) valore: formula sopra. Il protocollo D1 fissa la definizione di `M_BIL` (metrica dello strumento sotto applicato a `K-BIL` sulla verità di D2a) e la procedura, non il numero. Il numero lo registra D3 come primo passo, nel proprio record, in forma esatta (razionale; dove la metrica non è razionale, per esempio dopo una `sqrt` o con la verità in f64, float esadecimale che rilegge lo stesso valore), per ogni realizzazione delle fixture di sviluppo e del gate, con lo SHA-256 dello strumento e della verità, prima di misurare gli altri candidati; da lì strumento e verità non cambiano senza rifare `M_BIL` (deciso dal coordinatore, punto 82). La soglia è fissata prima della misura perché è relativa a `K-BIL` per definizione. Regola: `M_BIL` e la metrica dell'oracle del metodo nominato al gate si calcolano con lo stesso strumento versionato, `tests/fixtures/syn_cfa_metrics.hpp` (scritto in D3, rivisto prima di misurare), e con la stessa verità della scena di D2a; con `K-BIL` nominato la soglia `≤ 1 · M_BIL` (o `≥` per `f50_θ`) è un'uguaglianza esatta fra due valori calcolati dallo stesso codice sugli stessi dati e non dipende da arrotondamenti di stampa; (4) fixture, generatore e verità: §9.1, D2a, D2b, D1 (seed, parametri, bande di `ν`, griglia di `f`, `M`, numero di realizzazioni `K_r`); nessuna classe S; (5) test e gate: T-M3D-MET-01, Gate M3.d; (6) astensione: nessuna; un rapporto non definito o una realizzazione che viola i vincoli di §9.1 è un errore della fixture, che esce prima della misura ed è contato nel record (ADR-09.b §b.3); (7) costo: prenotazioni del pool entro il piano del job di ADR-06; il tempo non ha soglia.

Regola: al gate le soglie si verificano sulla metrica calcolata dall'uscita dell'oracle E del metodo nominato, su ogni realizzazione delle fixture del gate (classe P). Il prodotto è legato a quella metrica dal confronto di classe E: la stessa metrica calcolata sull'uscita del prodotto coincide con quella dell'oracle entro la tolleranza di §9.4 punto 3. Così l'arrotondamento f32 del prodotto non decide l'esito di una soglia (per esempio di un'uguaglianza col riferimento quando il metodo nominato è `K-BIL`).

Contributi del budget P (ADR-09.b §b.3, classe P; piano §8.11), ciascuno con la metrica o il test che lo copre:

- **bias**: `E_c` e `E^∞_c` su `bl` contro la verità; sui campi costanti e sulle rampe il bias è zero per costruzione (§4.6) e T-M3D-KER-01 lo verifica;
- **conservazione del flusso**: per ogni canale la somma dei pesi sui siti di quel colore è 1 e sugli altri 0 (§4.6), quindi il livello medio di un campo costante colorato si conserva esattamente; T-M3D-KER-01 (campo costante, offset per posizione del periodo). Il debayer non cambia la geometria: non c'è un flusso per area da conservare;
- **code**: `E^∞_c` (massimo su `bl`), `O` e `Z` (massimi su `st`);
- **ringing**: `O`, contro il riferimento di Gibbs;
- **bordi**: non si applica come errore numerico: un campione il cui supporto esce dall'immagine non si stima, ha il bit 9 e valore NaN (§7), e le metriche usano i pixel interni a distanza `≥ M`; la regola dei bordi la verifica T-M3D-MSK-01 (classe B);
- **arrotondamento senza rumore**: le fixture delle metriche non hanno rumore; l'arrotondamento del prodotto lo coprono T-M3D-KER-01 (tolleranza 0 contro la sequenza di §6.1) e il confronto E di T-M3D-MET-01 (§9.4 punto 3); le soglie si verificano sull'oracle (sopra).

### 9.4 Che cosa fissa il protocollo D1

`docs/evidence/M3d-protocollo.md`, committato prima del primo record di misura (D3) e non modificato dopo (ADR-09.b §b.3, «Regole comuni»; T-M3-ADR09-01):

1. seed, parametri e numero di realizzazioni `K_r` delle fixture di sviluppo e del gate, disgiunti; bande di `ν` per `A_b` e `A^Y_b`; griglia di `f` e finestre di `gr` con i vincoli di §9.1; orientazione obliqua di `st`; `M ≥ 6`;
2. bound della verità della scena (f64 o `long double`, oppure classe D) e sua propagazione nelle metriche;
3. tolleranza del confronto «metrica del prodotto = metrica dell'oracle» di T-M3D-MET-01: propagazione, in aritmetica a intervalli, dell'intervallo per campione di §6.1 (regola I più ½ ulp f32) nella formula di ogni metrica;
4. nessun margine sul divario con RCD: la caratterizzazione con RCD non si fa (§9.6, punto 74 b);
5. tolleranza della catena di T-M3D-E2E-01 come composizione del bound della calibrazione (C-01.b, ADR-16.b §b.12) e di quello del kernel;
6. la dichiarazione che M3.d non ha test statistici (pesi fissi, varianza esatta): ADR-09.b e D-09.b sono mappati sui test E e P (T-M3D-KER-01, T-M3D-MET-01);
7. la definizione e la procedura di `M_BIL`, non il numero: metrica di `tests/fixtures/syn_cfa_metrics.hpp` applicato all'oracle di `K-BIL` sulla verità di D2a, gli stessi con cui il gate calcola la metrica del metodo nominato; il numero, in forma esatta, lo registra D3 come primo passo nel proprio record (§9.3, punto 3; punto 82). Il protocollo resta immutabile.

I margini di §9.3 li fissa questo contratto; D1 non li cambia.

### 9.5 Classi dei test

E per valori, varianza, blocco e righe (tolleranza 0 contro l'oracle che riproduce la sequenza di §6.1; regola I più ½ ulp f32 contro il valore razionale esatto) e per il confronto delle metriche (tolleranza di §9.4, punto 3); P per le soglie di §9.3; B per pattern, ammissione, stop con 0 calcoli, maschere, job, determinismo, report; R per PUB-CFA-01 (senza verità: invarianti, campioni misurati bit-identici alla CFA, `sample_kind`, report; nessuna accuratezza dei canali). Gli artefatti sono una metrica del gate (§10.4, campo 9), quindi non sono di classe C (ADR-09.b §b.3, C).

### 9.6 Nessuna caratterizzazione con RCD

Limite dichiarato (deciso dal coordinatore, punto 74 b): L1 prevedeva in D3 le metriche di §9.2 anche sull'uscita di RCD, come riferimento di caratterizzazione. Fatto: l'unica descrizione pubblica di RCD trovata è il README del repository dell'autore, in quattro passi qualitativi senza costanti né formule (§5); il resto è codice GPL-3.0, da cui nessun harness entra nel repository. D3 caratterizza solo i candidati ammessi di §4.1. Non si misura quindi il divario fra il miglior candidato lineare e un metodo edge-aware, e la condizione di L1 per proporre l'unità P1 edge-aware resta senza misura: se si vuole, entra con una fonte primaria che specifichi un metodo edge-aware per intero.

### 9.7 Gate

Gate M3.d (`plans/M3d.md` §9): T-M3D-MET-01 entro le soglie; T-M3D-PAT-01 e T-M3D-XT-01; T-M3D-FBK-01; T-M3D-KER-01, T-M3D-VAR-01, T-M3C-VAR-05; dato reale PUB-CFA-01 (T-M3D-REAL-01); ricontrollo dei brevetti del metodo nominato (§5): ricerca su Google Patents o Espacenet per termini tecnici e per inventori, con termini, data della ricerca ed esito nel record del gate; se la ricerca trova un brevetto attivo che copre il metodo, la nomina si riapre con un emendamento di C-03 e il gate resta aperto.

## 10. Failure mode, warning e provenance

- **Stop.** Ogni condizione di §2 è uno stop tipizzato prima di ogni calcolo del kernel, con il codice della tabella; nessuna uscita, nessun cambio di metodo, nessun passthrough, nessuna CFA pubblicata nello slot dell'RGB (NC-21; BASE §3.2). Un guasto durante il calcolo (I/O, integrità, budget, cancel) ferma il job senza pubblicare (BASE §3). Il job del debayer non dichiara checkpoint (ADR-06, «Estensione M3.d»): un job fermato si rilancia come job nuovo, e la riesecuzione del nodo con la stessa chiave (ricetta, metodo, versione e parametri identici) è l'unica ammessa.
- **Pattern ignoto**: rifiuto, mai una scelta silenziosa. Un pattern non Bayer non è rappresentabile in `cfa_layout` e si ferma alla lettura (`fits.bayer_pattern`) o alla decodifica (`raw.xtrans`, `raw.cfa_pattern`), prima di ogni nodo del debayer.
- **Rinvio di X-Trans** (L11; F-CAL-08). Il debayer X-Trans è rinviato: nessuna milestone del registro lo consegna (piano attivo, riga 554). Un'immagine X-Trans si ferma con `raw.xtrans` nel decoder (ADR-08.b §2.3) e un `BAYERPAT` non Bayer con `fits.bayer_pattern` nel lettore FITS, prima di ogni nodo del debayer. Il debayer non ha un codice proprio per X-Trans: sarebbe irraggiungibile. Il report di ogni job del debayer porta `unsupported_cfa_families = ["xtrans"]` con il motivo «rinviato, C-03 §10». Prova: T-M3D-XT-01.
- **Righe**: `demosaic.row_invalid_sample`, `demosaic.row_coordinates`, `demosaic.row_source` (§6.4).
- **Warning e limiti nel report**: «pattern riferito ai dati memorizzati»; «`ROWORDER` assente» quando manca; `flip` del decoder; per un ingresso da file `imported_independence_not_verified` (con varianza) e il ramo di L15 seguito.
- **Provenance e report** (`demosaic_report`, artefatto del nodo; T-M3D-REP-01): origine dell'ingresso (`node_input::ref()`); ricetta di calibrazione a monte con la sua chiave e l'indicazione del passthrough letta dal ledger; `source_cfa` (pattern, `x_offset`, `y_offset`); `method`, `method_version`, raggio `r`, `measured_preserved`; `variance_propagation`; presenza della varianza; `input_variance_scope` dichiarata con origine; `ROWORDER` (valore o assente); `flip` e campi del record del decoder usati da L3; ramo di L15, `saturation_adu` con origine, `unmarked_saturation_policy`, `marked_upstream_origin`, conteggio del confronto; conteggi per piano dei campioni `measured`, `interpolated` validi e invalidi; conteggi per piano e per bit della maschera d'uscita (`bit_names` di ADR-03.a, bit 9 compreso); `unsupported_cfa_families`; `measure` dell'uscita.

## 11. Ottimizzazione

Ammesse senza cambiare il contratto, purché l'uscita resti bit-identica alla sequenza di §6.1: parallelismo per righe o blocchi con alone (ADR-06), vettorizzazione su pixel diversi con la stessa sequenza per campione, calcolo dei soli termini non nulli. Non ammesse: riordinare o raggruppare la somma di un campione (forme separabili, somme parziali condivise fra pixel), FMA, precisione ridotta. Divergenza dichiarata da §10.4 campo 11 («implementazioni separabili»): una forma separabile cambia l'ordine delle operazioni e quindi il risultato; entra solo con un emendamento di C-03 che ne derivi il bound (ADR-09.b §b.3, «ogni percorso ha il bound della propria sequenza»). GPU: M7, con il proprio bound.

## 12. Test pianificati

Oracle scritti a mano nei test o in `tests/fixtures/syn_cfa_oracle.hpp` (D2b), indipendenti dal prodotto: le tabelle si ricavano da §4.2 e §4.4, mai dal codice del prodotto. Criteri fissati qui, numeri delle soglie P in D1.

| ID | Classe | Verifica | Oracle | Criterio |
|---|---|---|---|---|
| T-M3D-KER-01 | E | Fixture `ker`: quattro pattern × quattro offset; campo costante, rampe (riprodotti per costruzione: zero errore nel valore razionale); offset costanti per posizione del periodo; campioni negativi con uscita negativa attesa; con pesi negativi, uscita negativa da ingressi positivi (mutazione «clamp a 0» rilevata); campioni misurati bit-identici; metadati d'uscita (§7); rappresentabilità di §6.1: somma interpolata la cui conversione a f32 va a subnormale, prodotto `w · x` in underflow con ingresso f64, e, se il metodo nominato ha `Σ|w| > 1`, ingressi f32 vicini al massimo con uscita non finita → `result_nonfinite` con campione e varianza NaN sul piano; scalare e `ASTRO_TEST_SIMD=avx2` | riproduzione razionale della sequenza di §6.1 sui valori f32 della CFA, più il valore razionale esatto | 0 differenze contro la sequenza; valore entro l'intervallo della regola I più ½ ulp f32 attorno al valore esatto; bit e NaN esatti nei casi di rappresentabilità; percorsi bit-identici |
| T-M3D-VAR-01 | E | Varianze distinte per pixel, pesi negativi; varianza misurata copiata; interpolata `Σ w² v`; ingresso senza varianza: uscita senza varianza, senza `variance_scope` né blocco, `variance.absent`; rappresentabilità di §6.2: somma di termini non negativi che va a zero o subnormale, prodotto in underflow con ingresso f64 → `result_nonfinite`. Fatto, al posto del caso «varianza non finita»: per ogni candidato `Σ w² ≤ 1` sui piani interpolati (massimo 49357/65536, §6.2) e il piano misurato è copiato, quindi `Σ w² v ≤ max v`, anche nelle somme parziali, e la varianza non trabocca: il caso non è costruibile | sequenza di §6.2 in aritmetica razionale | 0 contro la sequenza; misurata bit-identica; assenze esatte; bit e NaN esatti nei casi di rappresentabilità |
| T-M3D-MSK-01 | B | Fixture `msk`: unione dei bit sul supporto; bit 9 sul bordo; piano misurato valido con vicini invalidi; saturi; NaN su campione e varianza; casi degeneri `< 2r + 1`, N×1 in larghezza×altezza (alta una riga: supporto orizzontale completo, valido), 1×N (larga una colonna: lo stesso supporto esce, bit 9), dispari; nessuno stop | maschere calcolate a mano dalla regola di §7 | uguaglianza bit per bit della maschera; NaN dove atteso |
| T-M3D-ROW-01 | B ed E | Tipo «riga»: identità `(source, 0, x, y)` in base 0, `source` da nodo padre e da file, ordine canonico, nessun duplicato; campione misurato (un termine, peso 1); campione invalido (NaN, bit 9) → `demosaic.row_invalid_sample`; coordinate fuori → `demosaic.row_coordinates`; `source` vuota → `demosaic.row_source`; ingresso non `cfa` → `demosaic.layout`; righe del prodotto contro quelle ricavate dalla tabella; `Σ ρ x` uguale al campione del prodotto; mutazione delle righe a segnale invariato rilevata | righe dalla tabella di §4 | uguaglianza esatta delle righe; `Σ ρ x` con tolleranza 0 contro la sequenza; codici esatti |
| T-M3C-VAR-05 (parte del debayer) | E | Blocco sull'uscita reale, quattro pattern, contro `Σ w_c w_e v`; rappresentabilità di §6.3: prodotto `t_k` in underflow con ingresso f64, conversione a subnormale → `result_nonfinite` su entrambi i piani, blocchi delle coppie che li contengono NaN. Fatto, al posto del caso «blocco non finito»: per Cauchy–Schwarz (§6.3) `|Σ w_c w_e v| ≤ Σ |w_c w_e| v ≤ sqrt(v_c v_e) ≤ max v`, e lo stesso vale per ogni somma parziale, quindi il blocco non trabocca: il caso non è costruibile. Se D3 nomina `K-BIL`, il blocco dell'uscita reale è identicamente 0 e non distingue una formula sbagliata: restano discriminanti le righe sintetiche con campioni condivisi di ADR-17.b §b.12 | sequenza di §6.3 | criterio di ADR-17.b §b.12; bit e NaN esatti nei casi di rappresentabilità |
| T-M3D-MET-01 | E e P | Metriche di §9.2 (compresi `E^∞_c` e l'aliasing di luminanza `A^Y_b`) sulle fixture del gate; metrica del prodotto contro metrica dell'oracle E del metodo nominato; soglie di §9.3 sulla metrica dell'oracle | oracle E di D2b; verità della scena di D2a; oracle di `K-BIL` per i riferimenti | E: metrica del prodotto entro la tolleranza di §9.4 punto 3 da quella dell'oracle; P: metrica dell'oracle del metodo nominato entro le soglie di §9.3 su ogni realizzazione |
| T-M3D-ADM-01 | B | Controlli 2-9, 11 e 14-19 di §2, uno alla volta, con l'ingresso ammesso accanto (voce `true` → ammesso; `stop` senza pixel sopra soglia non marcati → ammesso; `marked_upstream` con origine → ammesso, con dichiarazione e origine in provenance e report); ordine: almeno tre coppie di condizioni false insieme (per esempio 4 con 7, 8 con 10, 11 con 19), ciascuna con il codice del controllo di numero minore; contesto di `demosaic.unmarked_saturation` con due pixel non marcati | codici scritti nel test | categoria e codice esatti; nelle coppie, il codice del controllo che viene prima; contesto con conteggio 2 e primo pixel in ordine di riga; 0 calcoli del kernel in ogni stop |
| T-M3D-PAT-01 | B | Controlli 1, 10, 12, 13: `cfa` assente, `mono`, `rgb`, `multi_plane`; `ROWORDER` `BOTTOM-UP` (stop), `TOP-DOWN` e assente (ammessi, limite nel report); light RAW con `flip ≠ 0` (ammesso, `flip` nel report); record del decoder con pattern alterato; crop a offset dispari | codici scritti nel test | categoria e codice esatti; 0 calcoli negli stop |
| T-M3D-JOB-01 | B | Voce nella suite di conformità (BASE §3); light FITS con `BAYERPAT`, `XBAYROFF`, `YBAYROFF`, `saturation_adu`, parametro di L15 → RGB scritto e riletto senza quelle card e senza `fits.cfa_planes` | lettore FITS | criteri della suite; rilettura senza le card |
| T-M3D-MEM-01 | B | Piano del job di ADR-06, «Estensione M3.d» (casi da-dk, residenze intera e a blocchi) con `debayer_radius = r` del metodo nominato | casi della tabella di ADR-06 | criteri di ADR-06 |
| T-M3D-BLK-01 | B | Invarianza bit a bit di campioni, varianza, blocco e maschera a `tile_rows` ∈ {1, 7, 64}, worker ∈ {1, 4}, residenza; riapertura con stessa chiave e artefatto | uscita a residenza intera | bit-identità |
| T-M3D-REP-01 | B | Campi di §10, «Provenance e report» | valori scritti nel test | uguaglianza campo per campo |
| T-M3D-E2E-01 | E e B | Catena calibrazione → debayer con ricetta 000 e completa | oracle composto | tolleranza di §9.4 punto 5; ledger col passthrough dichiarato |
| T-M3D-FBK-01 | B | Guasto nella calibrazione dopo la scelta e nel debayer: nessuna uscita, nessuna CFA nello slot dell'RGB; riesecuzione del nodo con la stessa chiave ammessa, con ricetta difforme rifiutata come ripresa | iniezione del guasto | nessun percorso alternativo eseguito |
| T-M3D-REAL-01 | R | PUB-CFA-01 con le dichiarazioni di L10: pattern GRBG dall'header, senza `ROWORDER`; invarianti dell'uscita; campioni misurati bit-identici alla CFA; `sample_kind`; report | header e CFA del file | uguaglianze esatte; nessuna verità dei canali |
| T-M3D-XT-01 | B | RAF X-Trans e DNG 6×6 → `raw.xtrans`; `BAYERPAT` non Bayer → `fits.bayer_pattern`, prima di ogni nodo del debayer; `unsupported_cfa_families` nel report | codici scritti nel test | codici esatti; nessun nodo del debayer creato |

Restano con i loro criteri: T-M3A-TYP-04, 05 e 06 (ADR-03.b §b.10), T-M3C-VAR-05 (ADR-17.b §b.12), OB-20 casi 3-6 (BASE-confini), T-M3D-MEM-01 (ADR-06).

## 13. Modifiche ad altri documenti

- `docs/test-matrix.md`, sezione «M3.d: test pianificati»: le righe T-M3D-* rimandano ai criteri di §12 di questo contratto; riga T-M3C-VAR-05 con il rimando alla parte del debayer.
- `tests/trace/M3d.tsv`, riga C-03: i test di §12.
- `docs/contracts/README.md`: voce di C-03.
- `plans/M3d.md`: stato di D0b; D1 (nessun margine su RCD), D2b (seconda trascrizione di Fig. 4-b), D3 (caratterizza solo i candidati ammessi; candidati senza Malvar-He-Cutler), §8 L1, §9 (ricontrollo dei brevetti), §11 (dilatazione delle maschere), §12 (rinvii) secondo il punto 74.
- `docs/decisions/M3d-lacune.md`: L1 (la caratterizzazione con RCD non si fa, punto 74 b), L4 (precisazione sui casi degeneri), L6 (raggi dei candidati).
- `tools/check_demosaic_weights.py`: strumento nuovo (§4.6).
- ADR-09.b §b.4, riga C-03: nessuna modifica. La riga elenca i criteri minimi («almeno questi criteri»); questo contratto aggiunge gli artefatti (P) e l'errore dei rapporti (P) secondo L8.

## 14. Limiti dichiarati

- Il metodo P0 non è ancora nominato: lo nomina D3 con un emendamento (§4.5).
- Il margine di una soglia P è una scelta (ADR-09.b §b.9); il riferimento bilineare dice che P0 non è peggiore del metodo più semplice documentato, non che sia il migliore possibile.
- Pattern dall'header o dalla dichiarazione, non verificabile dal debayer (H-PAT); `roi_x`, `roi_y` non entrano nel pattern di un FITS (L3).
- `ROWORDER` assente è ammesso con il limite «pattern riferito ai dati memorizzati» (L14); nessuna fonte fissa la convenzione fra `BAYERPAT` e `ROWORDER`.
- Il confronto di saturazione del ramo `stop` usa i campioni memorizzati (L15).
- Nessuna misura dei canali mancanti; H-IND non verificata per gli ingressi da file.
- Dilatazione delle maschere di raggio `r` attorno a ogni campione invalido o saturo (L4).
- X-Trans rinviato (§10).
- Coverage in ingresso non propagata (L9).
- Nessuna caratterizzazione con un metodo edge-aware (§9.6): il divario fra il miglior candidato lineare e un metodo edge-aware non è misurato.
- Malvar-He-Cutler escluso per brevetto (§4.3); lo stato dei brevetti della selezione in frequenza è verificato solo con una ricerca sul web, da ricontrollare al Gate M3.d (§5).
- Tarature delle fonti fatte su fotografie, non su immagini astronomiche (§3).

## 15. Precisazioni del contratto e decisioni

Decise dal coordinatore (punto 74 di `docs/decisions/M3-interfacce.md`): esclusione di Malvar-He-Cutler (§4.1, §4.3); nessuna caratterizzazione con RCD (§9.6); strumento dei pesi versionato in `tools/` (§4.6); ricerca di brevetti della selezione in frequenza registrata e da ricontrollare al Gate M3.d (§5).

Precisazioni introdotte dal contratto, da giudicare nella review:

1. **Margine dell'overshoot** `m_O = 1` sul riferimento di Gibbs `R_os` (§9.3, con la derivazione): il riferimento bilineare (0) escluderebbe ogni filtro con pesi negativi.
2. **Casi degeneri di L4**: la decisione dice che in 1×N «ogni campione interpolato ha il supporto incompleto»; in un'immagine alta una riga (N×1 in larghezza×altezza) un supporto tutto orizzontale (Gr → R di `K-BIL`) è completo. Il contratto applica la regola generale: bit 9 solo se il supporto esce dall'immagine (§7).
3. **Unità e ramo `stop` di L15** (controllo 18 di §2): il confronto con `saturation_adu`, che è in ADU, richiede `unit = adu`.
4. **Nearest escluso** (§4.1): nessuna fonte fissa il vicino da copiare; una convenzione del contratto non sarebbe un peso letto alla fonte.
5. **Dipendenza da C8 di M3.c** (intestazione e controlli 12-13 di §2): il controllo del crop legge il record del decoder e la dichiarazione che il light era RAW, che C8 deve scrivere esplicitamente, così il controllo non deduce l'origine dall'assenza del record.
