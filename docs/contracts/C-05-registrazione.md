# Contratto C-05: registrazione per corrispondenze di triangoli, stima robusta, modello dai residui, ambiguità

Stadio: C-05 (registro, stadio `M3.entry`, riga 3434; `decided_by` ADR-09.b, riga 4118; testo §10.6, righe 1421-1437). Requisito: F-REG-02 (riga 1854; `requires_all` F-REG-01 e C-05, righe 3743-3744; `verified_by` T-REG-02, riga 3756); consegna M3.f (`requires_all` M3.e e F-REG-02, righe 4245-4246; §21.5 riga 2688). Testi del piano usati: §8.6 (righe 1022-1028, direzione), §8.12 punti 3-4 (covarianza geometrica distinta), §10.1 (template), §10.5 (C-04). Dipendenze fra contratti: [ADR-09.b](ADR-09-algoritmi.md) §b.1-§b.4, riga f e riga C-05 di §b.4; [ADR-05](ADR-05-dag-provenance.md) («Nodo», campo `seed`); [ADR-06](ADR-06-budget-scheduler.md), «Estensione M3.f»; [ADR-07](ADR-07-cpu-simd.md) (`simd`); [ADR-17.b](ADR-17-varianza.md) §b.5 (geometria non propagata, T-M3C-VAR-10); [BASE-confini](BASE-confini.md) §2.5, emendamento J (formato `json`); C-04 (`docs/contracts/C-04-stelle.md` di M3.e, §6.6, §6.8, §7.1: lista `astro.stars.v1` e scoring). Lacune decise: `docs/decisions/M3f-lacune.md` (L1-L14, qui «L*n*»); decisioni sulle interfacce: `docs/decisions/M3-interfacce.md` (qui «DI-M3 punto *n*»), punti 4, 5, 9, 11, 14, 26, 28, 52, 66, 73, 74 a, 75, 87 f, g, 88. Unità che lo implementano: F3-F10 di `plans/M3f.md`.

Ogni clausola è una **regola** (vincolo del prodotto, verificato dal test indicato), un **fatto** (con derivazione, fonte o comando che lo ricalcola) o un'**ipotesi** (dichiarata, con il test o il limite che la riguarda). I numeri marcati «(V)» li ricalcola `python3 -S tools/m3f_conti.py`, che cerca ciascun numero nella forma scritta e fallisce se non compare esattamente una volta in questo file o se il valore calcolato cambia.

Fuori da C-05, ognuno con motivo e ID che lo verifica altrove:

- **Trasferimento di maschere, coverage, bordi e WCS** (§10.6 campo 7): la registrazione stima la mappatura e non tocca pixel; il trasferimento è di M3.g (F-REG-03, G-WCS). M3.f non legge né scrive WCS (§10.6 campo 2: WCS opzionale e non usato).
- **Propagazione dell'incertezza geometrica nei piani di varianza**: non propagata (ADR-17.b §b.5), limite quantificato da T-M3C-VAR-10 in M3.g con la covarianza di §6.4.
- **Distorsione, prospettiva, euclidea, modelli multipli** (F-REG-05, P1, M6.a; DI-M3 punto 5): una distorsione non modellata ferma il ramo con `reg.model_inadequate` (§6.6).
- **Correlazione di fase**: non P0 (ADR-09.b §b.1, riga f). **Solver assistito**: C-18, M3.p (§10.6, riga 1437). **Sessioni multiple**: F-REG-06, M6.f. **Nucleo cometario**: F-REG-07, M9.
- **Selezione dei frame per lo stack** e frame perso dopo la selezione: M3.h (F-STK-03). **Presentazione di stelle, match e residui**: GUI, M4, da progettare con l'utente.
- **Deblending**: C-04 non separa le sorgenti sovrapposte; le stelle `overlapped` non entrano (§2.1).

## 1. Problema matematico

### 1.1 Notazione e modello del dato

Due liste di stelle dello stesso campo (§2.1): il **riferimento**, posizioni `x_i ∈ ℝ²` con covarianza 2×2 `Σ_ref,i`, e il **frame**, posizioni `y_j` con covarianza `Σ_frame,j`, in coordinate pixel a base 0 con il centro del pixel sugli interi, sulla griglia dell'immagine misurata (dopo il crop dichiarato; DI-M3 punto 4). La **parità** `π` ∈ {`direct`, `mirrored`} è dichiarata (L3): `F = I` per `direct`, `F = diag(1, −1)` per `mirrored`, e `x'_i = F x_i`, `Σ'_ref,i = F Σ_ref,i F`.

Modello, per ogni corrispondenza vera `(i, j)`: `y_j = T_θ(x'_i) + e_ij`, con `T_θ(x) = A(x) θ` lineare nei parametri `θ ∈ ℝ^p`. Direzione: `x_frame = T(F x_ref)`, cioè `T_out_to_in` di §8.6 con la griglia del riferimento come uscita del resampling (DI-M3 punto 5); il consumatore applica `T∘F` (DI-M3 punto 88).

Famiglie P0 (DI-M3 punto 5; L3), con `L` la parte lineare e `t = (t_x, t_y)`:

| Modello | `p` | Parametri, nell'ordine dell'artefatto | `T_θ(x, y)` | `L` |
|---|---|---|---|---|
| `translation` | 2 | `t_x, t_y` | `(x + t_x, y + t_y)` | `I` |
| `similarity` | 4 | `a, b, t_x, t_y` | `(a x − b y + t_x, b x + a y + t_y)` | `[[a, −b], [b, a]]` |
| `affine` | 6 | `l11, l12, l21, l22, t_x, t_y` | `(l11 x + l12 y + t_x, l21 x + l22 y + t_y)` | `[[l11, l12], [l21, l22]]` |

Fatto: ogni famiglia è la successiva con vincoli lineari `Rθ = r` (similitudine: `l11 = l22`, `l12 = −l21`; traslazione: `a = 1`, `b = 0`), quindi la catena è annidata e i test di §6.5 sono test di restrizioni lineari. La parte lineare complessiva è `L_tot = L F`; la parità è rispettata se `det L > 0` (regola, §6.6).

Rumore (ipotesi H-GAUSS, §3): `e_ij` gaussiano a media nulla, indipendente fra corrispondenze, con covarianza `κ² Σ_eff,ij`, `Σ_eff,ij = Σ_frame,j + L Σ'_ref,i Lᵀ` (covarianza efficace al primo ordine, L5), `κ²` fattore comune ignoto (scala stimata, L4). Con `Σ_ref = 0` il modello è esatto; con le due liste rumorose vale al primo ordine.

### 1.2 Grandezze stimate

- L'insieme finale delle corrispondenze `S_sel` (uno a uno), le stelle escluse per motivo, le statistiche dei modelli.
- Per il modello scelto `l` (§6.5): `θ̂` dei minimi quadrati pesati su `S_sel` con pesi `W* = blkdiag(Σ*_eff,i⁻¹)` (§6.3), `s²_l = χ²_l / ν_l`, `χ²_l = Σ r_iᵀ Σ*_eff,i⁻¹ r_i`, `ν_l = 2n − p_l`, `n = |S_sel|`, e la covarianza dei parametri **`C = s²_l (A_lᵀ W* A_l)⁻¹`** (DI-M3 punto 26; ADR-09.b riga f), che con pesi uguali si riduce a `σ²(AᵀA)⁻¹`. Covarianza geometrica, distinta dalla fotometrica (§8.12 punto 3).
- Residuo RMS in pixel, percentile 0,95 della norma dei residui (§6.7), residui di Mahalanobis, frazione di outlier, condizionamento.

### 1.3 Procedura, in ordine (ogni passo è una regola di §6)

1. Lettura e controlli delle liste (§2.1); stelle ammesse e selezione delle `K_a`, `K_b` più brillanti in ordine canonico (§6.1).
2. Triangoli e **lista completa** delle coppie di triangoli entro tolleranza, senza riduzione per stella (§6.2; L7). `M` = sua lunghezza.
3. Iterazioni `N(M)` (§6.3.3) e campionamento di `N(M)` coppie con SplitMix64 e mappatura per rifiuto (§6.3.1); per ogni coppia un'ipotesi (§6.3.2) e il suo consenso (§6.3.4); migliore ipotesi `B1` (primo passaggio) e migliore distinta dalla `B1` finale, `B2` (secondo passaggio sulla stessa sequenza, §6.3.5).
4. Criterio di ambiguità (§6.3.6). Ciclo di riselezione dalla migliore fino al punto fisso (§6.4; L4).
5. Fit di ogni modello della sottolista su `S_sel` con gli stessi pesi, scelta del modello coi test annidati, adeguatezza, condizionamento, parità e scala (§6.5, §6.6). Pubblicazione (§7.1) o stop tipizzato (§10).

### 1.4 Funzioni pure esportate

Senza tipi di stelle di M3.e, riusabili senza modifiche (piano §3): invarianti e lista delle coppie di triangoli (F3; offerta a PU6 di M3.p), generatore e mappatura (F4; un solo modulo, riusato da M3.p se C-18 conserva un passo casuale), rifit pesato con covarianza e scelta del modello (F5), `register_star_lists` (F6; offerta a Q13 di M3.q, che non controlla filtro né geometria: §2.1).

## 2. Dominio, unità e prerequisiti

### 2.1 Ingresso

Due artefatti `astro.stars.v1` (C-04 §7.1), ruoli `reference` e `frame`, letti col formato `json` del confine (BASE §2.5, emendamento J; unità E4j) e col lettore di E9, che rifiuta schema o convenzione diversi con i propri codici. Limite di 2^30 byte del formato e nessun codice `json.*` oltre quelli del confine (DI-M3 punto 73 b, c; L1). Controlli di C-05 prima di ogni calcolo, numerati per riferimento; **ordine effettivo: 4, 3** (preflight del job, dai soli metadati delle liste) **poi 1, 2, 5** (funzione pura):

1. **Stelle ammesse** (L1; regola): `state` = `measured` e `overlapped` = `false`. Le altre si escludono e si contano nel report per motivo: `saturated`, `edge`, `fit_failed`, `undersampled` (lo stato vale col suo ordine di precedenza di C-04), `overlapped` (blend non separati: in un campo affollato un blend sposta il centroide).
2. **Validità** (regola): una stella ammessa senza `x`, `y` o `centroid_cov`, con `centroid_cov` non simmetrica o non definita positiva (`s_xx > 0`, `s_xx s_yy − s_xy² > 0`, confronti esatti in f64), con centroide fuori da `[−½, width − ½] × [−½, height − ½]` della propria geometria, o due stelle ammesse con coordinate identiche: `invalid_input`, `reg.list_invalid` (lista, `id`, motivo). Una lista che viola C-04 §7.1 è un ingresso corrotto, non un'esclusione scientifica.
3. **Compatibilità** (L9; regola): `cross_filter = false` e filtro diverso o assente in una delle due liste: `incompatible`, `reg.incompatible_lists` (un filtro ignoto non vale come uguale). Con `cross_filter = true` il filtro non si confronta (limite cromatico in §3). Binning e geometria non sono condizioni di compatibilità: la scala relativa la governa `scale_range` (§2.2); entrambi vanno nell'artefatto.
4. **Riferimento** (L8; regola): `light_digest` della lista `reference` diverso dal parametro `reference`: `invalid_input`, `reg.param.reference`. `self_reference = true` richiede le due liste identiche (stesso SHA-256 del file della lista, cioè lo stesso digest d'ingresso) e `parity = direct`; liste identiche con `self_reference = false`, o diverse con `true`: `invalid_input`, `reg.param.self_reference`. Con `self_reference = true` il nodo pubblica l'identità (§7.1) senza i passi 2-5 di §1.3.
5. **Stelle sufficienti**: `n_a`, `n_b` = stelle ammesse; `min(n_a, n_b) < k_min` → `incompatible`, `reg.insufficient_stars` (conteggi per motivo nel contesto).

La funzione pura `register_star_lists` riceve stelle già convertite e applica 1, 2, 5; 3 e 4 sono del preflight del job (F7). Un chiamante diretto fra filtri diversi (Q13 di M3.q) dichiara l'accoppiamento nel proprio record.

### 2.2 Ricetta

Tutti i parametri sono obbligatori, senza default (ADR-09.b §b.1 punto 3 riguarda il metodo, non un parametro omesso). Assente, di tipo errato, non finito o fuori dominio: `invalid_input`, `reg.param.<nome>`, prima di ogni lettura delle liste e senza nodo. Un parametro che il metodo scelto non usa e che è presente: stesso stop (come C-02.b §b.10). Domini legati controllati nell'ordine della tabella; il contesto porta valore e dominio.

| Parametro | Dominio | Significato |
|---|---|---|
| `models` | `[translation]`, `[translation, similarity]`, `[translation, similarity, affine]` | sottolista annidata (prefisso della catena, L3); il più grande è il **modello del ciclo** `l_c`, `p_c` = suoi parametri (L4 (i)); `H_m` = `similarity` se presente, altrimenti `translation` (modello delle ipotesi, §6.3.2) |
| `parity` | `direct`, `mirrored` | §1.1; mai provata in automatico (NC-21) |
| `scale_min`, `scale_max` | `0 < scale_min ≤ scale_max`, finiti; con `models = [translation]` anche `scale_min ≤ 1 ≤ scale_max` | intervallo della scala (similitudine: `√(a² + b²)`; affine: valori singolari di `L`) |
| `anisotropy_max` | `a ≥ 0`, finito; presente solo se `affine ∈ models` | tetto di `σ₁/σ₂ − 1` per i valori singolari `σ₁ ≥ σ₂` di `L` (§6.2, §6.6) |
| `k_stars` | intero, `3 ≤ K ≤ 2954` | stelle più brillanti selezionate per lista; il tetto è il più grande `K` con `C(K,3) ≤ 2^32 − 1` (indice u32 del triangolo nella coppia, `Q_p` di ADR-06), C(2954,3) = 4291795704 (V) |
| `k_min` | intero, `k_min ≤ K` | corrispondenze minime per pubblicare |
| `rho` | `0 < ρ ≤ 1` | rapporto di consenso dell'ambiguità; `k_ρ = ⌈ρ k_min⌉` calcolato in modo esatto sulla scomposizione di `ρ` (interi a 128 bit), con `k_ρ ≥ max(3, ⌈(p_c + 1)/2⌉)` (un triangolo, e almeno un grado di libertà nel rifit del modello del ciclo) |
| `distinct_shared_max` | `0 ≤ f_s < 1` | frazione massima di corrispondenze in comune fra due ipotesi distinte (§6.3.5) |
| `distinct_d2` | `> 0` | soglia sulla distanza di Mahalanobis al quadrato fra due ipotesi distinte (valore di R-REF dal quantile di §9.2) |
| `consensus_t` | `t > 0` | soglia nominale di Mahalanobis del consenso; quella applicata è `s2_max · t²` (§6.3.4, H-GAUSS) |
| `beta_r` | `0 < β_R < 1` | probabilità dichiarata di non campionare un'ipotesi (L6) |
| `delta` | `0 < δ < 1` | parametro dell'evento di Markov di L6 |
| `eps_t` | `0 < ε_t < 1` | ipotesi H-EPS-T (§3); fissa il quantile `q_t` di §6.2, applicato come `s2_max · q_t` |
| `eps_h` | `0 ≤ ε_h < 1` | ipotesi H-EPS-H (§3); entra solo nel bound dichiarato (§6.3.6) |
| `pairs_max` | intero `≥ 1` | `M_max`, tetto della lista delle coppie (ADR-06) |
| `cycle_max` | intero `≥ 1` | `J_max`, rifit massimi del ciclo di riselezione |
| `weight_iterations` | intero `≥ 1` | `n_w`, iterazioni dei pesi efficaci (L5) |
| `selection_alpha` | `0 < α_sel < 1` | livello dei test annidati (§6.5) |
| `adequacy_alpha` | `0 < α_ad < 1` | livello del test di adeguatezza (§6.6) |
| `s2_max` | `> 0` | fattore comune massimo tollerato sulla covarianza dei centroidi di C-04 (§6.6); scala le soglie di §6.2 e §6.3.4 (H-GAUSS) |
| `seed` | intero `0 … 2^64 − 1` | nel campo `seed` del nodo (ADR-05; L6); stop `reg.param.seed` se manca |
| `simd` | `auto`, `scalar`, `avx2` | ADR-07 riga 18; backend risolto nel nodo (L12) |
| `cross_filter` | `true`, `false` | L9 |
| `reference` | SHA-256 esadecimale del light di riferimento | L8: il riferimento è sempre esplicito |
| `analysis` | documento `astro.registration_proposal.v1` o `null` (chiave obbligatoria) | esito dell'analisi del riferimento (§6.8), `null` per un riferimento non proposto |
| `self_reference` | `true`, `false` | §2.1 punto 4 |

`N(M)` non è un parametro: lo calcola F4 (§6.3.3). La **ricetta di riferimento** dei test (R-REF) è in §9.2: è una raccomandazione per l'uso, non un default.

## 3. Ipotesi e limiti

- **H-GAUSS** (ipotesi): errori dei centroidi gaussiani, indipendenti fra stelle e fra liste, con covarianza nota a meno di un fattore comune `κ²` (§1.1). Se C-04 sbaglia la scala comune, test F e covarianza restano esatti sull'insieme fissato (L4); un `κ²` oltre `s2_max` è rilevato (§6.6). Le soglie di §6.2 e §6.3.4 sono scalate con `s2_max` (`s2_max · q_t`, `s2_max · t²`): la perdita delle coppie vere (`ε_t` al primo ordine), il termine di `E1` e quindi `π_A` valgono per ogni `κ² ≤ s2_max`, cioè su tutto il dominio in cui il nodo pubblica (§6.6); con `κ² < s2_max` sono conservativi. Correlazioni fra stelle (blend non marcati, PSF variabile) non sono modellate: limite.
- **H-FIRST** (ipotesi): propagazione al primo ordine nella tolleranza degli invarianti (§6.2) e nella covarianza efficace (L5). Esatta solo con `Σ_ref = 0`; con le due liste rumorose la variante di T-M3F-REC-01 è di classe P (L5).
- **H-EPS-T** (ipotesi, L6): con `L` il numero di coppie vere di triangoli fra `k` inlier che mancano dalla lista di §6.2, `E[L / C(k,3)] ≤ ε_t`. Verificata da T-M3F-TRI-02 (classe S), unità di prova la realizzazione, con le varianti `κ² = 1` e `κ² = s2_max`.
- **H-EPS-H** (ipotesi, L6): estratta uniformemente una coppia corretta di un'ipotesi vera `H` presente nella lista, la probabilità che non produca un'ipotesi non distinta da `H` con consenso `≥ ρ k(H)` è `≤ ε_h`. Misurata da F4 sui seed di sviluppo con `κ² = 1` e `κ² = s2_max` e si usa il massimo delle due misure; che il massimo su `κ² ∈ [1, s2_max]` sia agli estremi è un'ipotesi (monotonia in `κ²`, non dimostrata: il consenso perde inlier ai bordi della soglia scalata con `κ²` crescente, e la soglia è fissa), dichiarata qui e verificata solo alle due `κ²` (record, protocollo F1) e verificata da T-M3F-TRI-02 con le stesse varianti. Se la misura di sviluppo supera `ε_h`, F8 non parte e decide il coordinatore su questo contratto (DI-M3 punto 109 g).
- **H-FIELD** (ipotesi): campo comune con almeno `k_min` corrispondenze fra le `K` stelle più brillanti di ciascuna lista. Se non vale, l'esito è uno stop (`reg.no_solution`, `reg.insufficient_matches`), mai una soluzione scelta fra stelle diverse.
- **H-MODEL** (ipotesi): la trasformazione vera sta nella famiglia del modello del ciclo, con scala in `[scale_min, scale_max]` e, per l'affine, anisotropia `≤ a`. Rotazione qualunque. Una distorsione oltre il rumore è rilevata da §6.6 con la potenza dichiarata in T-M3F-MOD-01; sotto quella soglia il residuo entra in `s²` e nella covarianza.
- **Limite cromatico** (L9): con `cross_filter = true` la rifrazione differenziale e la PSF cromatica spostano i centroidi in modo dipendente dal colore; il modello non lo rappresenta. Il residuo entra in `s²`; l'accuratezza fra filtri è di classe C (T-M3F-REAL-02).
- **Limite del campo affollato**: blend non risolti da C-04 e non marcati `overlapped` restano come stelle con centroide spostato; aumentano i falsi allarmi di ambiguità (misurati, classe C, su PUB-REG-01), senza allentare la soglia.
- **Limite del trailing** (§10.6 campo 3): stelle allungate hanno centroidi di C-04 con errore non descritto dalla loro covarianza (profilo fuori famiglia); il residuo entra in `s²` e, oltre `s2_max`, ferma il ramo con `reg.model_inadequate`.
- **Limite delle stelle più brillanti**: con sovrapposizione parziale dei campi, le `K` più brillanti di una lista possono cadere fuori dall'altro frame; l'esito è uno stop, non un risultato sbagliato.
- **Limite della sola traslazione con `mirrored`** (L3): copre solo la specchiatura sull'asse y; un frame specchiato sull'asse x chiede almeno la similitudine e con la sola traslazione si ferma per residui.

## 4. Alternative e scelta

Formulazione P0 fissata da ADR-09.b riga f; alternative scartate con il motivo:

- **Corrispondenze**: triangoli da tutte le terne delle `K` più brillanti (Groth 1986), scelto per completezza: ogni terna di inlier dà una coppia corretta, che è ciò su cui poggia il minorante `C(k,3)` di `N(M)` (L6). Triangoli dai soli vicini (Valdes et al. 1995) o dalla triangolazione di Delaunay (Pál e Bakos 2006) riducono `M` ma non garantiscono `C(k,3)` coppie corrette fra `k` inlier; quadrilateri con hash geometrico (astrometria cieca) servono a un altro problema (C-18). Invarianti: rapporti dei lati (scala, rotazione, traslazione); con l'affine si aggiunge il bound deterministico di §6.2 invece di restringere il dominio.
- **Stima robusta**: campionamento casuale con seed (Fischler e Bolles 1981) con l'unità di campionamento «coppia di triangoli» e `N(M)` da probabilità esatta (L6). Valutazione esaustiva senza seed scartata (L6 C: altra formulazione, contro ADR-09.b riga f). Varianti con ordinamento per qualità o stime di verosimiglianza nel consenso scartate: cambiano l'evento di §6.3.3 e non hanno una probabilità di mancare un'ipotesi scritta in forma chiusa.
- **Fit**: minimi quadrati pesati con covarianza efficace (L5 A); minimi quadrati totali scartati (L5 C: cambia formulazione); rigida non lineare scartata (L3 B).
- **Scelta del modello**: test F annidati con scala stimata (L4 B); scala nota e criteri d'informazione scartati (L4 A, C).
- **Algebra lineare**: QR di Householder con pivoting del modulo condiviso EQ di M3.e (DI-M3 punto 11); Eigen ed equazioni normali scartate (L12).
- **Generatore**: SplitMix64 (Steele, Lea e Flood 2014) con mappatura per rifiuto; le distribuzioni di `<random>` non hanno uscita fissata dallo standard (L6).
- **Correlazione di fase**: non P0 (ADR-09.b §b.1).

**Ricerca di brevetti** (DI-M3 punto 74 a; regola «Uso commerciale» di `AGENTS.md`), registrata come evidenza, **non esaustiva** (due ricerche web e la lettura di un brevetto), da ricontrollare al Gate M3.f:

- Corrispondenze per triangoli e stima robusta a campionamento: i metodi usati sono pubblicati nel 1981 (Fischler e Bolles), 1986 (Groth) e 1995 (Valdes et al.); un brevetto su quei metodi di base avrebbe priorità anteriore al 2006 ed è scaduto per durata. L'argomento della priorità non copre la combinazione specifica di §6.2-§6.4 (lista completa, ellisse propagata, rettangolo affine, coppia di triangoli come unità di campionamento): la ricerca su Google Patents e sul web («star image registration triangle matching», «similar triangles side ratios») non ha trovato brevetti, ma non è esaustiva.
- SplitMix64: trovato US10922052B2 (Oracle International, inventore G. L. Steele Jr., priorità 2015-10-12, attivo fino al 2036-01-28 secondo Google Patents). La rivendicazione 1 richiede due o più generatori sussidiari con stati indipendenti combinati in modo non lineare (la famiglia LXM); SplitMix64 ha un solo generatore (sequenza di Weyl più funzione di mescolamento) e il testo del brevetto lo cita come stato dell'arte. Lettura del testo, non un parere legale: lo stato legale e le rivendicazioni si ricontrollano al gate.
- Mappatura per rifiuto a soglia `2^64 mod M`: tecnica pubblica (Lemire 2019 ne discute le varianti), nessun brevetto trovato.

## 5. Riferimenti indipendenti e stato

Nessuno è stato letto integralmente nel lavoro di questo contratto; i fatti usati sono derivati qui o in `docs/decisions/M3f-lacune.md` (L4, L6) e ricalcolati da `tools/m3f_conti.py`, non presi dalle fonti.

- E. J. Groth, «A pattern-matching algorithm for two-dimensional coordinate lists», *AJ* 91, 1244, 1986. Non letto integralmente.
- F. G. Valdes, L. E. Campusano, J. D. Velasquez, P. B. Stetson, «FOCAS automatic catalog matching algorithms», *PASP* 107, 1119, 1995. Non letto integralmente.
- M. A. Fischler, R. C. Bolles, «Random sample consensus», *CACM* 24(6), 381, 1981. Non letto integralmente.
- A. Pál, G. Á. Bakos, «Astrometry in wide-field surveys», *PASP* 118, 1474, 2006. Non letto integralmente.
- N. J. Higham, *Accuracy and Stability of Numerical Algorithms*, 2ª ed., SIAM, 2002, cap. 19-20 (QR di Householder, minimi quadrati, perturbazione). Non letto integralmente; il bound usato è quello dichiarato da EQ (§6.4).
- G. A. F. Seber, A. J. Lee, *Linear Regression Analysis*, 2ª ed., Wiley, 2003 (test F di restrizioni lineari). Non letto integralmente.
- G. L. Steele, D. Lea, C. H. Flood, «Fast splittable pseudorandom number generators», OOPSLA 2014; codice di riferimento di S. Vigna, `splitmix64.c` (pubblico dominio). Valori di riferimento ricalcolati da `tools/m3f_conti.py` (§6.3.1).
- D. Lemire, «Fast random integer generation in an interval», *ACM TOMACS* 29(1), 2019. Non letto integralmente.
- C. J. Clopper, E. S. Pearson, *Biometrika* 26, 404, 1934 (intervalli binomiali esatti, §9).

## 6. Numerica, stabilità e varianza

Ogni calcolo in f64, nell'ambiente FP di ADR-07 (nessuna FMA, `-ffp-contract=off`), in un solo thread, nell'ordine scritto qui. `exp` e `log` da CORE-MATH (correttamente arrotondate; DI-M3 punti 66, 87 g), usate da F4 e F5 dopo la loro adozione; F3 non chiama codice di altre slice e riceve `q_s` già calcolato (§6.2).

### 6.1 Selezione delle stelle (F3)

Regola. Ordine canonico delle stelle ammesse: `flux_adu` decrescente, poi `x` crescente, poi `y` crescente, poi `id` crescente (ordine totale: le coordinate sono distinte per §2.1). Si prendono le prime `K_a = min(K, n_a)` e `K_b = min(K, n_b)`. Il risultato non dipende dall'ordine d'ingresso (T-M3F-DET-01). Con `mirrored` le stelle del riferimento passano per `F` prima di ogni passo successivo (§1.1).

### 6.2 Triangoli e lista delle coppie (F3)

**Triangoli.** Tutte le terne `i < j < k` delle stelle selezionate di una lista, indicizzate in ordine lessicografico; nessuna esclusione geometrica (L6: il minorante `C(k,3)`). Lati `ℓ_uv = sqrt((x_u − x_v)² + (y_u − y_v)²)` con le operazioni in quest'ordine.

**Etichettatura del riferimento** (regola). Lati ordinati in modo decrescente, pareggi esatti per indice del vertice opposto crescente: `ℓ₁₂ ≥ ℓ₂₃ ≥ ℓ₃₁`, con `v₂` il vertice comune al lato più lungo e al medio, `v₁` comune al più lungo e al più corto, `v₃` opposto al più lungo. Invarianti `w = (ℓ₂₃/ℓ₁₂, ℓ₃₁/ℓ₁₂)`, scala `ℓ₁₂`, orientazione `α = ((v₂ − v₁) × (v₃ − v₁)) / ℓ₁₂²` (prodotto vettoriale scalare). Per un triangolo del frame e una permutazione `σ` dei suoi vertici (le sei di `S₃` in ordine lessicografico) si calcolano le stesse grandezze sui vertici etichettati `(q_σ(1), q_σ(2), q_σ(3))`, senza riordinarli.

**Covarianze al primo ordine** (H-FIRST): `Σ_w = J blkdiag(Σ_v₁, Σ_v₂, Σ_v₃) Jᵀ` con `J` lo Jacobiano analitico 2×6 di `w`; allo stesso modo `σ²_λ` del rapporto di scala `λ = ℓ'₁₂/ℓ₁₂` (dai due triangoli) e `σ²_α` di ciascuna orientazione.

**Quantile** (fatto): `q_t = 2 ln(3/ε_t)`, soglia applicata `q_s = s2_max · q_t`. Al primo ordine la differenza degli invarianti di una coppia vera è `N(0, κ²(Σ_w + Σ'_w))` con `κ² ≤ s2_max` (H-GAUSS), e `P(κ²χ²₂ > q_s) ≤ P(χ²₂ > q_t) = e^{−q_t/2} = ε_t/3`; per la scala (o per il lato con la sola traslazione) e per l'orientazione la perdita è `≤ P(χ²₂ > q_t) = ε_t/3` ciascuna; in totale `≤ ε_t` (Boole), per ogni `κ² ≤ s2_max`. Con `ε_t = 10⁻⁴`: `q_t` = 20,6179, `√q_t` = 4,5407 (V); con `s2_max = 4` (R-REF) `q_s` = 82,4716 (V). `q_t` lo calcola il costruttore del nodo (F6) con `log` di CORE-MATH nell'ordine `3/ε_t`, `log`, `×2`, poi `q_s = s2_max × q_t`; F3 riceve `q_s` e `√q_s` è calcolata da F3 con `sqrt` correttamente arrotondata.

**Predicato della coppia** `(t, t', σ)` (regola), tre condizioni:

1. **Invarianti.** Con `P = (Σ_w + Σ'_w)⁻¹` e il rettangolo `B = [w₁/(1+a) − w₁, a w₁] × [w₂/(1+a) − w₂, a w₂]` (`a = anisotropy_max` se `affine ∈ models`, altrimenti `B = {0}`): `min_{δ∈B} (w' − w − δ)ᵀ P (w' − w − δ) ≤ q_s`. Fatto: sotto una mappa lineare con `σ₁/σ₂ ≤ 1 + a` ogni rapporto di lati cambia di un fattore in `[1/(1+a), 1+a]`, quindi l'invariante senza rumore sta in `w + B`. Il minimo su un rettangolo in due dimensioni si calcola in forma chiusa: 0 se `w' − w ∈ B`; altrimenti il minimo dei quattro lati (minimo di una parabola in una variabile, ristretto all'intervallo), nell'ordine dei lati `δ₁ = inf, δ₁ = sup, δ₂ = inf, δ₂ = sup`.
2. **Scala.** `dist(λ, [scale_min, scale_max]) ≤ √q_s · σ_λ`. Con `models = [translation]` (scala 1, rotazione nulla) la condizione è invece sul vettore del lato `12`: `(u' − u)ᵀ(Σ_u + Σ'_u)⁻¹(u' − u) ≤ q_s`, `u = v₂ − v₁`, `u' = q_σ(2) − q_σ(1)`, `Σ_u`, `Σ'_u` dalle covarianze dei due vertici.
3. **Orientazione.** Un'orientazione è determinata se `|α| > √q_s · σ_α`; la coppia è esclusa solo se entrambe sono determinate e di segno opposto (con `det L > 0` l'orientazione si conserva, §1.1).

**Lista** (regola): tutte le coppie che soddisfano il predicato, in ordine (indice del triangolo del riferimento, indice del triangolo del frame, indice di `σ`). Nessun voto, nessuna scelta della candidata migliore, nessuna riduzione per stella (L7): in un campo simmetrico ogni ipotesi concorrente arriva al campionamento. La struttura di ricerca è libera purché la lista sia la stessa, bit per bit (§11). `M > M_max` → `limit_exceeded`, `reg.candidates_over_cap` (`M` contato fino a `M_max + 1`, `M_max` nel contesto), mai un troncamento: abbasserebbe senza dichiararlo la frazione di coppie corrette su cui poggia `N(M)`.

### 6.3 Stima robusta (F4)

#### 6.3.1 Generatore e mappatura

Regola. SplitMix64 a stato `s` di 64 bit, `s₀ = seed`; ogni parola: `s ← s + 0x9E3779B97F4A7C15`, `z = s`, `z ← (z ⊕ (z ≫ 30)) · 0xBF58476D1CE4E5B9`, `z ← (z ⊕ (z ≫ 27)) · 0x94D049BB133111EB`, uscita `z ⊕ (z ≫ 31)`, tutto modulo 2^64. Fatto (V): con `seed = 0` le prime tre parole sono `0xe220a8397b1dcdaf`, `0x6e789e6aa1b965f4`, `0x06c45d188009454f`. Indice in `{0, …, M − 1}`: soglia `τ = 2^64 mod M` (uguale a `(2^64 − M) mod M`); si estrae una parola `x`; se `x < τ` si scarta e se ne estrae un'altra; altrimenti l'indice è `x mod M`. Fatto: le parole accettate sono `2^64 − τ`, multiplo di `M`, quindi l'indice è uniforme se le parole lo sono. Esempi (V): `τ = 1` per `M = 3`, `τ = 0` per `M = 65536`, `τ = 616` per `M = 1000`. Nessuna distribuzione di `<random>`.

#### 6.3.2 Ipotesi da una coppia

Regola. La coppia campionata dà tre corrispondenze `(v_k ↔ q_σ(k))`. L'ipotesi è il rifit pesato di F5 (§6.4) del modello `H_m` su quelle tre, con `n_w` iterazioni dei pesi e parte lineare iniziale dal fit con pesi unitari. Ipotesi con scala fuori da `[scale_min, scale_max]` (similitudine) non entrano nella contabilità e si contano nel report (`hypotheses_out_of_scale`), nel solo primo passaggio di §6.3.5. Un esito degenere di EQ o un condizionamento oltre la soglia di §6.4 su tre stelle distinte normalizzate è un guasto: `reg.ill_conditioned`, mai un salto silenzioso del campione.

#### 6.3.3 Iterazioni `N(M)`

Fatto (L6, derivazione completa nel file delle lacune): estratte `N` coppie uniformi con reinserimento, un'ipotesi con almeno `k_ρ` inlier fra le `K` stelle non è campionata con probabilità `≤ β_R + ε_t/δ` se `N ≥ N*(M) = min{N : (1 − x)^N ≤ β_R}`, `x = (1 − δ) C(k_ρ,3)/M`. Regola:

- dominio: `M ≥ 1` e `(1 − δ) C(k_ρ,3) < M` (confronto esatto); fuori → `incompatible`, `reg.insufficient_matches` prima del ciclo, con `M` e `(1 − δ) C(k_ρ,3)` nel contesto, mai un `N` d'ufficio né la valutazione esaustiva;
- calcolo: `N = ⌈U⌉`, con `U` l'estremo superiore dell'intervallo che racchiude `ln β_R / ln(1 − x)` costruito con la regola I (ADR-09.b §b.3 E punto 2) sulla sequenza `c = (1 − δ)·C(k_ρ,3)`, `x = c/M`, `log β_R`, `log1p(−x)`, rapporto, con fattore `[1 − u, 1 + u]` per ogni operazione e per `log`, `log1p` di CORE-MATH, correttamente arrotondate. Fatto: `N ≥ N*(M)` sempre, quindi il bound vale. Fatto: `N ≤ N*(M) + 1` se l'intervallo è largo meno di 1; al primo ordine la sua semiampiezza relativa è `≤ 6u·g(x)`, `g(x) = 1 + x/((1 − x)|ln(1 − x)|)` (errori relativi `2u` di `c`, `u` di `x`, amplificati da `g(x) − 1` in `log1p`, più `log1p`, `log β_R` e il rapporto), quindi basta `12u·g(x)·R < 1` con `R = ln β_R / ln(1 − x)`. Il report porta la larghezza; T-M3F-RAN-01 usa solo punti in cui l'oracle verifica larghezza `< 1`. `N` dipende solo da `M` e dai parametri, mai dal tempo né dagli esiti dei campioni.

Esempi di L6 con `k_ρ = 6`, `δ = 1/2`, `β_R = 10⁻⁶` ricalcolati dallo script; con R-REF (§9.2) e `M = M_max = 65536`: `N*` = 90535 (V). Fatto: `N(M) ≤ ⌈M ln(1/β_R)/((1 − δ) C(k_ρ,3))⌉ + 1`, costo lineare in `M`, limitato da `M_max`. Cancel controllato ogni 1024 iterazioni (costante senza effetto sul risultato).

#### 6.3.4 Consenso (una sola funzione)

Regola. Per un'ipotesi `H` (modello, `θ_H`, parte lineare `L_H`) e le stelle selezionate: per ogni coppia `(i, j)`, `r_ij = y_j − T_{θ_H}(x'_i)`, `Σ_ij = Σ_frame,j + L_H Σ'_ref,i L_Hᵀ` (la funzione unica di F5, L5), `d²_ij = (r_x² Σ_yy − 2 r_x r_y Σ_xy + r_y² Σ_xx) / (Σ_xx Σ_yy − Σ_xy²)` in quest'ordine. Candidate: `d²_ij ≤ s2_max · t²` (H-GAUSS). Assegnazione uno a uno golosa: candidate in ordine `(d², i, j)` crescente, con `i`, `j` le posizioni nell'ordine canonico di §6.1, accettata se `i` e `j` sono liberi. `S(H)` = coppie accettate, `c(H) = |S(H)|`. La stessa funzione serve al campionamento e al ciclo (§6.4): l'evento `E` di L4 poggia su una sola implementazione. Nessuna covarianza dei parametri nella metrica: è quella delle derivazioni di `E1` ed `E2` (L4).

#### 6.3.5 Migliore ipotesi e migliore distinta (due passaggi)

Definizioni (regola). Un'ipotesi `X` è **ammissibile** se `c(X) ≥ k_ρ`. Il **rifit di confronto** di `X` è il rifit di F5 nel modello del ciclo su `S(X)`: `θ̃_X`, `C_X = s²(AᵀWA)⁻¹`. `X` è **distinta** da `B1` se `|S(X) ∩ S(B1)| ≤ f_s · min(c(X), c(B1))` (confronto esatto, valutato per primo) **e** `D² = (θ̃_X − θ̃_B1)ᵀ C_B1⁻¹ (θ̃_X − θ̃_B1) > distinct_d2`, con la covarianza della migliore (L7) e le ipotesi riportate al modello del ciclo; con `s²_B1 = 0`: `D² = +∞` se `θ̃_X ≠ θ̃_B1`, `D² = 0` se sono uguali.

1. **Primo passaggio**: le `N(M)` ipotesi nell'ordine dei campioni; `B1` = l'ammissibile di consenso massimo, pareggio per il primo campione. Fine senza `B1` o con `c(B1) < k_min` → `incompatible`, `reg.no_solution` (miglior consenso, `M`, `N` nel contesto). Poi il rifit di confronto di `B1`.
2. **Secondo passaggio**: il generatore riparte da `seed` e ripercorre la stessa sequenza (stesse coppie, stesse ipotesi, bit per bit); `B2` = l'ammissibile distinta dalla `B1` finale di consenso massimo, pareggio per il primo campione; il campione di `B1` si salta (non è distinto da sé). Il rifit di confronto si calcola solo per le ammissibili che superano la frazione comune e hanno `c(X) > c(B2)` (o `B2` assente).

Fatto, per costruzione: `B2` è la migliore distinta dalla `B1` finale fra tutte le ipotesi campionate; la non transitività di «distinta» non conta, perché la relazione si valuta sempre rispetto alla stessa `B1`. Costo: due volte il campionamento; memoria invariata (`H_n = 3`: `B1`, `B2`, corrente). Il controesempio della review del giro 1 (una contabilità a un passaggio perdeva una concorrente vera) è un caso di T-M3F-AMB-01 (B).

**Rifit di confronto non identificabile** (regola): esito degenere di EQ o condizionamento oltre `κ_max(m, p)` (§6.4) nel rifit di confronto di `B1` o di una candidata a `B2` → `incompatible`, `reg.comparison_ill_conditioned` (passaggio, campione, consenso, `κ₁`, `κ_max(m, p)`), nessun artefatto: senza il rifit la distinzione non è decidibile, e saltare l'ipotesi sarebbe un fallback.

#### 6.3.6 Ambiguità

Regola. Ambigua se `B2` esiste e `c(B2) ≥ ρ · c(B1)` (confronto esatto): `incompatible`, `reg.ambiguous`, con le due ipotesi (parametri, consensi, `D²`, frazione comune) nel contesto, nessun artefatto (F-REG-02, §10.6 campo 10).

Fatto derivato sotto H-EPS-T e H-EPS-H (L6, non una proprietà certa): la probabilità che almeno una fra la migliore ipotesi vera e una concorrente con consenso `≥ ρ` volte non arrivi alla contabilità è `≤ 2(β_R + ε_t/δ + ε_h)` per ogni `κ² ≤ s2_max`; con R-REF `= 2402/10⁶` (V). Il bound non copre lo scatto del criterio: viste entrambe, `c(B2) ≥ ρ·c(B1)` può non valere (per esempio con consensi ricevuti più bassi di quelli veri). Riferimento di T-M3F-AMB-01 (S): `π_A = 2(β_R + ε_t/δ + ε_h) + U_A`, con `U_A` limite superiore di Clopper–Pearson della probabilità per realizzazione dell'evento «viste entrambe e nessuno stop `reg.ambiguous`» (una prova per realizzazione; «viste» verificato dalla traccia delle ipotesi ricevute dalla contabilità), misurato da F4 sui seed di sviluppo con la struttura di `U_3` (L4: un limite per campo, `η = α/(2m)`, al più due versioni con `η_v = η/2`; livello di ciascun limite e `R` nel protocollo F1, §8, dove i limiti di `U_A` e quelli della misura di `ε_h` si dividono `η_v` a metà), alle due varianti `κ² = 1` e `κ² = s2_max`, con il massimo (stessa ipotesi di monotonia di H-EPS-H); soglia del conteggio a `α/(2m)`, quindi falso fallimento `≤ α/m` sotto H-EPS-T. Fixture di AMB-01 (S) con margine: due ipotesi vere con insiemi veri di frazione comune `≤ f_s/2` e consensi veri `≥ ρ·min(K_a, K_b)`, che riduce la probabilità dell'evento misurato da `U_A` senza escluderlo (un'ipotesi vista con consenso vicino a `ρ·k(H2)` può restare sotto `ρ·c(B1)` anche con la procedura corretta).

### 6.4 Rifit pesato e ciclo di riselezione (F5, F4)

**Rifit su un insieme dato** (F5; regola). Ingressi: corrispondenze (in ordine dell'indice del riferimento), modello, parte lineare iniziale `L⁰`, `n_w`. Per `k = 1 … n_w`: pesi `Σ_eff,i = Σ_frame,i + L^(k−1) Σ'_ref,i L^(k−1)ᵀ`; normalizzazione: centri = medie in ordine, scale = la potenza di due `2^e` con `e = ⌊log₂ rms⌋` (esatta in virgola mobile binaria) per ciascuna lista; sbiancamento con il fattore di Cholesky 2×2 di `Σ_eff,i` in forma chiusa; soluzione col QR di Householder con pivoting di EQ, riusato senza copia (DI-M3 punto 11); `L^(k)` dalla soluzione. Ritrasformazione `θ = G θ̃ + g` (mappa affine esatta nei reali, in f64 nell'ordine fissato) e `C = s² G (RᵀR)⁻¹ Gᵀ` con la permutazione di EQ. Unità: lo sbiancamento usa `Σ_eff,i` divisa per il quadrato della scala del frame (potenza di due, esatta); `χ²` e `s²` si calcolano nella metrica in pixel (`r_i` in pixel col `θ` pubblicato, `Σ_eff,i` in pixel²), come in §1.2. F5 non seleziona inlier né calcola consensi.

**Condizionamento** (L3, L12; regola). EQ restituisce `R`, permutazione, rango numerico e `κ₁(R) = ‖R‖₁‖R⁻¹‖₁` (sola implementazione; nessun calcolo proprio). Un modello è non identificabile se EQ dà l'esito degenere o se `p · κ₁(R) · ε_EQ(m, p) > 1/4`, con `m = 2n` righe e `ε_EQ(m, p)` il bound normativo dell'errore all'indietro relativo della soluzione dei minimi quadrati di EQ in norma 2 (`‖ΔA‖₂ ≤ ε_EQ‖A‖₂`, `‖Δb‖₂ ≤ ε_EQ‖b‖₂` sul sistema sbiancato e normalizzato), con costante esplicita (dichiarato e provato da EQ, T-M3E-QR-01; DI-M3 punto 99 a): `κ_max(m, p) = 1/(4 p ε_EQ(m, p))`. Fatto: `κ₂ ≤ p κ₁` per una matrice `p × p`, quindi la soglia garantisce `κ₂ ε_EQ ≤ 1/4` e il bound di perturbazione in avanti dei minimi quadrati (Higham 2002, cap. 20) si applica con il fattore `1/(1 − κ₂ε) ≤ 4/3`. È una condizione di validità numerica, non di precisione statistica: la precisione la dichiara `C`. Stop: `incompatible`, `reg.ill_conditioned` (modello, `κ₁`, `κ_max(m, p)`, `n` nel contesto), per ogni modello della sottolista e in ogni fit del ciclo (L3: un modello non identificabile non si scavalca; la ricetta può dichiarare a priori una sottolista più corta).

**Ciclo di riselezione** (F4; L4 (i); regola). `S₀ = S(B1)`. Per `j = 0, 1, …`: rifit del modello del ciclo su `S_j` (parte lineare iniziale dalla precedente), `S_{j+1}` = consenso (§6.3.4) dell'ipotesi così ottenuta; se `S_{j+1} = S_j` il ciclo termina con `S_sel = S_j`. `2|S_j| < p_c` → `reg.insufficient_matches`. Dopo `J_max` rifit senza punto fisso → `incompatible`, `reg.selection_not_converged` (iterazioni, dimensioni degli ultimi due insiemi, differenza simmetrica nel contesto), nessun artefatto. `|S_sel| < k_min` → `reg.insufficient_matches`. I pesi finali `W*` sono quelli dell'ultimo rifit del ciclo.

### 6.5 Scelta del modello (F5)

Regola. Ogni modello `l` della sottolista si adatta su `S_sel` con gli stessi pesi `W*` (nessuna altra iterazione dei pesi): così i modelli annidati sono confrontati sugli stessi dati con la stessa metrica e i test sono esatti sotto H-GAUSS con `Σ_ref = 0` (L4). `χ²_l`, `ν_l = 2n − p_l` (pari: `p_l` è pari). Per `l < l'`: `F_{l,l'} = ((χ²_l − χ²_{l'})/(p_{l'} − p_l)) / s²_{l'}`, che sotto il modello `l` segue `F(d₁, d₂)` con `d₁ = p_{l'} − p_l ∈ {2, 4}` e `d₂ = ν_{l'}`. Con `s²_{l'} = 0`: `F = +∞` se `χ²_l > 0`, altrimenti il confronto non rifiuta `l`. Valore p, in forma chiusa perché `d₁/2` e `d₂/2` sono interi (fatto: `P(F > f) = I_{1−x}(d₂/2, d₁/2)` con `x = d₁f/(d₂ + d₁f)`):

- `d₁ = 2`: `p = (1 − x)^{d₂/2}`;
- `d₁ = 4`: `p = (1 − x)^{d₂/2} (1 + (d₂/2) x)`;

con `1 − x = d₂/(d₂ + d₁ f)`, potenza per moltiplicazioni ripetute in ordine (`d₂/2 − 1` prodotti; un sottoflusso a 0 è ammesso e racchiuso nell'intervallo). Solo `+ − × ÷`, correttamente arrotondate: l'intervallo con la regola I è calcolabile dall'oracle. Esempio (V): il quantile 0,95 di `F(2, 20)` è `10(0,05^{−1/10} − 1)` = 3,4928.

Il modello scelto è il più piccolo `l` tale che per ogni `l' > l` della sottolista `p_{l,l'} > α_sel`. Fatto: sotto il modello vero `l*` la probabilità di scegliere un modello più grande è `≤ Σ_{l' > l*} α_sel` (Boole; test esatti sull'insieme fissato); la probabilità di sceglierne uno più piccolo dipende dalla non centralità, ed è la potenza dichiarata in F1. Decisione definita sui valori reali; il prodotto la calcola in f64 e coincide con essa fuori da una banda di larghezza pari all'intervallo della regola I attorno ad `α_sel` (T-M3F-SEL-01 non pone punti nella banda).

### 6.6 Adeguatezza, parità, scala

- **Adeguatezza** (L4 B; regola). Sul modello del ciclo: `X = ν_c s²_c / s2_max`; `Q = P(χ²_{ν_c} > X) = Σ_{k=0}^{ν_c/2 − 1} exp(−X/2 + k log(X/2) − Σ_{i≤k} log i)` (fatto: forma chiusa per `ν` pari), termini in ordine di `k`, un termine con esponente sotto −745 vale 0 e il suo contributo massimo `ν_c · 2^{−1074}` entra nell'intervallo. Con `X = 0` (`s²_c = 0`) `Q = 1` e nessuno stop. `Q ≤ α_ad` → `incompatible`, `reg.model_inadequate` (`s²_c`, `ν_c`, `s2_max`, `Q`). Fatto: se il fattore vero `κ² ≤ s2_max`, la probabilità di questo stop è `≤ α_ad` (test esatto sull'insieme fissato). Esempio (V): `P(χ²₆ > 50) = e^{−25}(1 + 25 + 312,5)` = 4,7011·10⁻⁹.
- **Parità** (L3; regola): sul modello scelto, `det L ≤ 0` → `incompatible`, `reg.parity_mismatch`, mai la prova dell'altra parità (NC-21). Traslazione e similitudine la soddisfano per costruzione (`det L = 1`, `a² + b²`).
- **Scala e anisotropia** (regola, sul modello scelto come la parità): similitudine con `√(a² + b²)` fuori da `[scale_min, scale_max]`; affine con `σ₂ < scale_min`, `σ₁ > scale_max` o `σ₁ > (1 + a) σ₂` (valori singolari di `L` in forma chiusa) → `incompatible`, `reg.scale_out_of_range` (grandezza, valore, limite).

### 6.7 Grandezze del report

Residui `r_i` in pixel col modello scelto; RMS `sqrt(Σ‖r_i‖²/n)`; percentile 0,95 della norma: statistica d'ordine di indice `⌈0,95 n⌉` (ordine crescente, pareggi indifferenti); residui di Mahalanobis `d_i`; frazione di outlier `1 − n / min(K_a, K_b)`; supporto del fit = inviluppo convesso delle stelle di `S_sel` nel riferimento (vertici in ordine antiorario dal punto con `x` minima), che M3.g può usare per «nessuna estrapolazione oltre il supporto» (§10.6 campo 7) ma non legge in P0 (DI-M3 punto 26).

### 6.8 Analisi del riferimento (F6)

Regola (L8; come C-02.b §b.2). Funzione pura sugli artefatti `astro.stars.score.v1` dei frame candidati: proposto il frame con lo score migliore di C-04 §6.8 (più basso è migliore, quindi il minimo), pareggio per `light_digest` crescente; i frame con score assente restano fuori con il motivo; senza alcuno score l'analisi non propone (`proposed: null`, motivo `no_scores`). Documento canonico `astro.registration_proposal.v1` (candidati, score, esclusi, proposto). L'esito entra nel parametro `analysis` del nodo; il riferimento resta quello del parametro `reference`, mai sostituito dalla proposta. La presentazione all'utente è GUI (M4).

## 7. Maschere, metadati e bordi

- La registrazione non legge pixel: maschere e bit d'invalidità entrano solo attraverso gli stati di C-04 (stelle sature con il loro rettangolo, ai bordi, sovrapposte: §2.1). Il trasferimento di maschere e coverage è di M3.g (§10.6 campo 7).
- Metadati letti dalle liste: `coord_convention`, `frame` (larghezza, altezza, `roi`), filtro, binning, scala, `light_digest`, `node_key`. Nessun WCS.
- La trasformazione non è un'immagine: OB-20 (`measure`) non si applica (BASE righe 254-257).

### 7.1 Documenti d'uscita (JSON canonico, BASE §2.5)

Numeri f64 con `ecmascript_number`; nessun valore non finito; un dato assente è `null` con `<nome>_absent_reason`.

- **`astro.registration.v1`** (artefatto; lettore di F6 sopra il lettore `json` di E4j, riusato da G11 di M3.g senza un lettore proprio, DI-M3 punto 52; rifiuta versione o convenzione diverse): `schema`, `operator` = `registration.match`, `operator_version`, `contract` = `C-05`, `node_key`, `coord_convention` = `base0_pixel_center_integer`, `direction` = `frame_from_reference`, `parity` (`direct` | `mirrored`) con `parity_matrix` (`[[1, 0], [0, 1]]` | `[[1, 0], [0, −1]]`) e la definizione `x_frame = T(F x_ref)`, `model`, `parameter_names` (ordine di §1.1), `params`, `covariance` (`p × p`, righe), `covariance_form` = `s2_inv_AtWA`, `weights` = `effective_first_order` con `weight_iterations`, `s2`, `dof`, `n_matches`, `self_reference`; per ciascuna delle due liste: `node_key` e digest della lista, `light_digest`, `frame` `{width, height, roi}`, filtro, binning. Nessun campo di stato (DI-M3 punto 26): con esito negativo non si pubblica nulla e l'assenza ferma i nodi dipendenti (ADR-05, `requires`). Con `self_reference = true` (L8, DI-M3 punto 102 f): `model` = `translation`, `params` = `[0, 0]` (identità), `covariance` = matrice 2×2 di zeri, `s2` = 0, `dof` = 0, `n_matches` = 0; nessun `null` e nessun caso speciale per il consumatore.
- **`astro.registration.report.v1`** e testo (NFR-REP-01): parametri e `q_t`, `q_s`, `k_ρ`, `N(M)` con la larghezza del suo intervallo, conteggi delle stelle ammesse ed escluse per motivo, `K_a`, `K_b`, `M`, `N(M)`, ipotesi fuori scala, `B1` e `B2` (parametri, consensi, `D²`, frazione comune), iterazioni del ciclo, corrispondenze con `id` delle due liste, residui e `d_i` per corrispondenza, RMS, percentile, frazione di outlier, per ogni modello `χ²`, `ν`, `s²`, valori p dei confronti, modello scelto, `Q` di adeguatezza, `κ₁` e `κ_max(m, p)` per modello, supporto del fit, seed, `simd` e backend risolto, piano di memoria. Il report porta anche il bound `2(β_R + ε_t/δ + ε_h)` di §6.3.6 come grandezza dichiarata.

## 8. Determinismo e memoria

- Nessun thread nel nodo; un nodo per coppia (riferimento, frame) (L8). Uscita bit-identica fra esecuzioni, riaperture, permutazioni dell'ordine delle stelle in ingresso (§6.1) e `worker_count` configurato 1, 2, 4 (`run_branches` su più frame) (T-M3F-DET-01). Fonti di variabilità chiuse: generatore e mappatura scritti qui (§6.3.1), stessa sequenza nei due passaggi di §6.3.5, `N(M)` deterministico (§6.3.3), pareggi dichiarati in §6.1, §6.2, §6.3.4, §6.3.5, ordine delle operazioni fissato, `exp` e `log` correttamente arrotondate.
- `simd` (L12, DI-M3 punto 71): codice scalare comune ai due percorsi; backend risolto nel nodo; uscita identica con `ASTRO_TEST_SIMD=avx2`.
- Seed nel campo `seed` del nodo (ADR-05 emendato in F0a): un seed diverso cambia la chiave (T-M3F-NODE-01).
- **Memoria**: modello di ADR-06, «Estensione M3.f» (residenza intera, `S_min`, stop prima di ogni prenotazione), **emendato da questa unità** con il termine `CAND = K²·Q_c`, `Q_c = 16` (candidate del consenso di §6.3.4: `d²` e due indici u32; al più `K_a K_b ≤ K²`), che l'assegnazione golosa richiede e che il modello di F0a non conteneva. F4 conferma `Q_c`. Fatto (V, tabella di ADR-06 ricalcolata): caso `fa` `S_min` = 136 690 896. I valori fissati qui (`K ≤ 2954`, `M_max`, `J_max`) non aggiungono altri termini: il ciclo riusa `SETS` e `FIT`, il rifit di confronto riusa `FIT` e `HYP`.

## 9. Fixture, metriche, soglia e gate

### 9.1 Fixture

`FIX-SYN-WARP-01` (F2a liste, F2c oracle, F2b immagini; scritta da chi non scrive l'operatore, senza codice del prodotto, con un generatore diverso da SplitMix64): liste di riferimento uniformi, raggruppate, affollate; trasformazioni vere per ogni modello e ogni parità, rotazioni fino a 180°, scale dentro l'intervallo e mai sul bordo, anisotropia affine sotto `a`; rumore gaussiano eteroschedastico con covarianza nota per stella, varianti con riferimento esatto (posizioni senza rumore e `centroid_cov = 2⁻¹⁰⁰·I`, protocollo F1 §4.2) e con due liste rumorose; stelle spurie e mancanti; accoppiamenti errati a distanza di Mahalanobis `≥ D` dal modello vero sulle posizioni senza rumore (L4, `E2`), con `D > √s2_max · t` (soglia applicata del consenso, §6.3.4); campi esattamente simmetrici (poligono regolare, reticolo) e quasi simmetrici; campi non correlati; distorsione radiale di ampiezza dichiarata; poche stelle; stelle quasi allineate; varianti con covarianza vera `κ²` volte la nominale, `κ² ∈ {1, s2_max}`. Su `S*` dei test con insieme vero l'oracle verifica `κ₁ ≤ κ_max(m, p)/2` per ogni modello (nessuno stop di condizionamento sull'insieme vero). Campi esattamente simmetrici di AMB-01 (B): poligoni regolari con `n ≤ 24` vertici e reticoli con al più 24 stelle, col test a `pairs_max` = 2^20; un poligono di `n` vertici dà almeno `n·C(n,3)` coppie, 48576 per `n` = 24 (V), e l'oracle verifica `M ≤ M_max` sulla lista prima della misura. Oracle razionale (F2c, indipendente da EQ, DI-M3 punto 28): soluzione esatta, covarianza, statistiche dei test, insieme vero `S*`, invarianti in intervalli razionali (regola I), variante a margine dichiarato per T-M3F-INL-01, maggioranti di `λ_max(G_ij')` per `E2`.

### 9.2 Ricetta di riferimento R-REF

Parametri dei test di gate, salvo variazioni scritte nel test: `models` completo (variazioni per sottolista), `parity` per caso, `scale_min` = 0,9, `scale_max` = 1,1, `anisotropy_max` = 1/100, `k_stars` = 30, `k_min` = 8, `rho` = 3/4 (`k_ρ` = 6, V), `distinct_shared_max` = 1/2, `distinct_d2` = 300, `consensus_t` = 5,5 (soglia applicata `s2_max · t²` = 121, V), `beta_r` = 10⁻⁶, `delta` = 1/2, `eps_t` = 10⁻⁴, `eps_h` = 10⁻³, `pairs_max` = 65536, `cycle_max` = 32, `weight_iterations` = 2, `selection_alpha` = 1/100, `adequacy_alpha` = 1/1000, `s2_max` = 4, `simd` = `scalar` (variante `avx2`), `cross_filter` = `false`; seed dal protocollo F1. Fatti (V): termine di `E1` con `n = 30`, per ogni `κ² ≤ s2_max`, `30 e^{−t²/2}` = 8,0987·10⁻⁶; `distinct_d2` dal quantile della F: per due stime della stessa soluzione su insiemi indipendenti (ipotesi: la distinzione ammette una parte comune fino a `f_s`, e con insiemi in parte comuni `s²_B1` non è indipendente da `θ̃_X` e la F non è esatta), con `s²_B1` stimato e l'ipotesi d'informazione `A_XᵀWA_X ⪰ ρ·A_B1ᵀWA_B1` (informazione almeno proporzionale al consenso), `D² ≤ (1 + 1/ρ)·p_c·F(p_c, ν)` in distribuzione, con `ν ≥ ν_min`, `ν_min = 2k_ρ − p_c` = 6, e `P(14·F(6, 6) > 300)` = 8,2811·10⁻⁴ (V) `≤ 10⁻³`; `ν_min` è conservativo, perché la covarianza usata è quella della `B1` finale, con `ν ≥ 2k_min − p_c` = 10. L'ipotesi d'informazione non è verificata: una falsa distinzione produce al più uno stop `reg.ambiguous`, mai una pubblicazione, ed entra nelle grandezze misurate `U_3` e `U_A`.

### 9.3 Soglie (ADR-09.b §b.4)

`α = 10⁻³` con Bonferroni; famiglia dei test S con insieme vero o proporzioni: `m = 6` statistiche (REC-01, AMB-01 parte S, FALSE-01, MOD-01, le due proporzioni di TRI-02; L4); `β = 10⁻³`. Criteri con `S*` nella forma per realizzazione (L4 (b), DI-M3 punti 75, 88): indicatore `I_r` per realizzazione, `P(I_r = 1) ≤ π + b`, `b` maggiorante per realizzazione di `P(E^c)` (termini di `E1`, `E2` più `U_3`, massimo sui `P` campi), conteggio dominato da `Bin(K·P, π + b_max)`, soglia `c` = coda binomiale esatta a `α/(2m)`, `U_3` limite di Clopper–Pearson per campo a livello `η_v/P`, `η = α/(2m)`, al più `V = 2` versioni del protocollo con `η_v = η/2`, `R = 6600` realizzazioni di sviluppo per campo con `P = 10`: falso fallimento `≤ α/m` incondizionato. `K·P`, `π₀`, `b_max`, seed, alternative e potenze li fissa il protocollo F1 (che non cambia criteri né margini di questo contratto); soglie `c`, potenze e limiti li calcola e li controlla nel protocollo `tools/check_m3f_protocol.py`.

| Test | Stimando, unità | Classe | Riferimento (fatto) | Criterio (margine: scelta) | Alternativa per la potenza |
|---|---|---|---|---|---|
| REC-01 | `θ̂` del modello scelto | S (riferimento esatto); P (due liste) | `F_r = (θ̂ − θ)ᵀ(AᵀW*A)(θ̂ − θ)/(p s²) ~ F(p, ν)` su `S*` col modello vero; fixture con modello vero = ultimo della sottolista del test e non centralità verso ogni modello più piccolo tale che la probabilità di sceglierne uno più piccolo sia `≤ π_u` (F1, dalla F non centrale) | `I_r = 1` se `S_sel ≠ S*` (uno stop prima della selezione finale conta così ed è coperto da `b`), o stop dopo la selezione, o modello scelto `≠` vero, o `F_r` oltre il quantile `1 − π₀`; `P(I_r = 1) ≤ π₀ + π_u + α_ad + π_s + b`, con `π_s` il maggiorante gaussiano, calcolato da F1 sulla covarianza vera, della probabilità di uno stop di parità o di scala su `S*` (scale della fixture lontane dal bordo); fixture con `κ₁ ≤ κ_max/2` su `S*` (§9.1), quindi nessuno stop di condizionamento sull'insieme vero; FAIL se `Σ I_r ≥ c`. Variante P: evento `F_r ≤ (1 + m_P)² F^{−1}_{p,ν}(0,95)`, `m_P = 0,25`; FAIL se l'estremo superiore Clopper–Pearson a `α/m'` della proporzione `< 0,95`, con `m'` il numero di statistiche del test P fissato in F1 (livello proprio, fuori dalla famiglia, L4) | covarianza non pesata, o `C` ridotta di un fattore dichiarato in F1 |
| MOD-01 | modello scelto; stop di adeguatezza | S | sotto il modello vero `l*`: scelta di un modello più grande `≤ Σ_{l'>l*} α_sel`, più piccolo `≤ π_u`; adeguatezza falsa `≤ α_ad`; su fixture con distorsione radiale dichiarata, probabilità di non fermarsi `β_D` dalla χ² non centrale su `S*` (F1); fuori da `E` il termine `b` del campo distorto, con `E1` maggiorato dallo scarto sistematico dichiarato | due conteggi, ciascuno con soglia binomiale esatta a `α/(4m)` (DI-M3 punto 109 b; falso fallimento `≤ α/m`): realizzazioni corrette, `I_r = 1` se `S_sel ≠ S*`, modello `≠` vero o stop, `p_r ≤ Σ α_sel + π_u + α_ad + π_s + b`; realizzazioni distorte, `I_r = 1` se nessuno stop `reg.model_inadequate`, `p_r ≤ β_D + b` (DI-M3 punto 109 c); campo distorto con la sola variante `κ²` = 1, perché con `κ² = s2_max` rilevazione e `E1` non stanno insieme; FAIL se un conteggio raggiunge la propria soglia; F1 fissa `β_D` e i vincoli dell'ampiezza della distorsione | `α_sel` raddoppiato effettivo; distorsione non rilevata con probabilità `2β_D` |
| AMB-01 (S) | frazione pubblicata su campi quasi simmetrici con la fixture di §6.3.6 | S | `π_A = 2(β_R + ε_t/δ + ε_h) + U_A` (§6.3.6) | FAIL se il numero di pubblicati `≥ c`, coda binomiale esatta di `Bin(K, π_A)` a `α/(2m)`, con `U_A` sostituito dal bilancio `U_A,max` fissato da F1 prima della misura (`U_A` ed `ε_h` si dividono `η_v` a metà, insieme `η` sulle versioni (protocollo F1, §8, come in §6.3.6); una misura oltre il bilancio è un FAIL della versione del protocollo, come per `U_3`; DI-M3 punto 109 g; falso fallimento `≤ α/m` sotto H-EPS-T) | frazione `5 π_A` |
| FALSE-01 | frazione pubblicata su coppie di campi non correlati | S | `π_F = 10⁻³` (scelta: nessun bound analitico chiuso sul consenso casuale) | FAIL se l'estremo inferiore Clopper–Pearson unilaterale a `α/m` `> π_F` | frazione `5 π_F` |
| TRI-02 | (a) coppia vera persa; (b) ipotesi vera non vista, una coppia per realizzazione con seed proprio | S | `ε_t`, `ε_h` (H-EPS-T, H-EPS-H) | per ciascuna FAIL se l'estremo inferiore Clopper–Pearson unilaterale a `α/m` `> ε` | `30 ε_t`; `6 ε_h` (L6) |
| IMG-01 | `θ̂` dalla catena immagine → stelle → trasformazione | P (verifica S) | `F_r` come REC-01 con la `C` pubblicata, che compone l'errore dei centroidi di C-04 con il fit | evento `F_r ≤ (1 + m_P)² F^{−1}_{p,ν}(0,95)`, `m_P = 0,25`: FAIL se l'estremo superiore a `α/m'` `< 0,95` (`m'` in F1) | `C` pubblicata ridotta di `(1 + 2m_P)²` (una sottostima comune delle covarianze dei centroidi non cambia `F_r`, perché `C = s²(AᵀWA)⁻¹` non dipende dalla scala comune di `W`; DI-M3 punto 109 d) |
| INL-01 | `S_sel` sulla variante a margine | B | variante di F2c: inlier `d² ≤ (√s2_max · t − m)²`, accoppiamenti errati `d² ≥ (√s2_max · t + m)²` col rifit razionale su `S*` (soglia applicata di §6.3.4), `m` = maggiorante dell'errore del prodotto su `d` (bound di FIT-01 più regola I sulle operazioni di §6.3.4, calcolato dall'oracle per realizzazione) | `S_sel = S*` su ogni seed fissato; rosso = difetto della procedura (`E3`), non della fixture | — |

**Termini di `b` con la soglia applicata** (regola; emenda le formule di `E1` ed `E2` di L4, scritte con la soglia nominale `t`): per una variante della fixture con covarianza vera `κ²` volte la nominale (`κ² ∈ {1, s2_max}`, §9.1), `E1`: `n e^{−t²/2}` (vale per ogni `κ² ≤ s2_max`, §3); `E2`: `Σ_{(i,j')} exp(−(D − √s2_max · t)² / (2 κ² λ_max(G_ij')))`, con `D > √s2_max · t`; `U_3` si misura per variante; `b` è il massimo sulle varianti e sui campi. Fatto: con `d ≥ D − ‖g‖` e `‖g‖² ≤ κ² λ_max(G) χ²₂` in distribuzione, un accoppiamento errato supera la soglia applicata `d² ≤ s2_max t²` con probabilità `≤ exp(−(D − √s2_max t)²/(2κ²λ_max(G)))`. I valori numerici di `D`, dei termini e di `b_max` li fissa F1 (con F2c), che calcola `c` con `tools/check_m3f_protocol.py`.

Le altre prove (§12) sono di classe B o E: tolleranza 0 dove l'oracle riproduce le operazioni nell'ordine del contratto, altrimenti la regola I o il bound di FIT-01. **Bound di FIT-01** (ADR-09.b §b.3 E punto 3): bound in avanti dei minimi quadrati di EQ (costante esplicita di T-M3E-QR-01) sul sistema sbiancato e normalizzato, con `κ₂ ≤ p κ₁`, riportato ai parametri in pixel con la mappa `G`, più la regola I sulle operazioni di normalizzazione, sbiancamento e ritrasformazione; con `Σ_ref ≠ 0` la verifica è per iterazione dei pesi, a pesi dati dall'iterazione precedente del prodotto.

### 9.4 Dati reali e gate

PUB-REG-01 (classe R; L13, DI-M3 punto 75): primo controllo «saturazione valutata» con `saturation_adu` = 65535; criteri B ed E senza verità (determinismo, bit-identità a riapertura, report completo) e il criterio B di pubblicazione: **ogni light ha la propria registrazione pubblicata** rispetto al riferimento di L8; uno stop tipizzato non fa passare T-M3F-REAL-01 e lascia aperto il Gate M3.f; caratterizzazione C di residui, inlier, modello scelto, chiusura `T_13` contro `T_23 ∘ T_12` e traslazione contro lo scarto di puntamento degli header (0,2408″/pixel, conversione di `CRPIX` da base 1 a base 0 scritta nel test; indicazione, non verità). PUB-LFC-01 g→i (L9): classe C, `cross_filter = true`. Gate: `plans/M3f.md` §12.

## 10. Failure mode, warning e provenance

Stop (nessun artefatto, provenance dell'arresto con categoria, codice e contesto; NC-21; nessun cambio di metodo, seed, tolleranza, parità o modello dopo un guasto):

| Codice | Categoria | Quando | Contesto |
|---|---|---|---|
| `reg.param.<nome>` | `invalid_input` | §2.2, §2.1 punto 4, senza nodo | parametro, valore, dominio |
| `reg.list_invalid` | `invalid_input` | §2.1 punto 2 | lista, `id`, motivo |
| `reg.incompatible_lists` | `incompatible` | §2.1 punto 3 | filtri, `cross_filter` |
| `reg.insufficient_stars` | `incompatible` | §2.1 punto 5 | conteggi per motivo, `k_min` |
| `reg.candidates_over_cap` | `limit_exceeded` | §6.2 | `M_max`, `M ≥ M_max + 1` |
| `reg.insufficient_matches` | `incompatible` | §6.3.3 (dominio), §6.4 (insieme del ciclo o finale) | `M`, `(1 − δ)C(k_ρ,3)`; dimensioni, `k_min` |
| `reg.no_solution` | `incompatible` | §6.3.5 | miglior consenso, `M`, `N` |
| `reg.ambiguous` | `incompatible` | §6.3.6 | due ipotesi, consensi, `D²`, frazione comune |
| `reg.selection_not_converged` | `incompatible` | §6.4 | iterazioni, ultimi due insiemi |
| `reg.ill_conditioned` | `incompatible` | §6.3.2, §6.4 | modello, `κ₁`, `κ_max(m, p)`, `n`, esito di EQ |
| `reg.comparison_ill_conditioned` | `incompatible` | §6.3.5 (rifit di confronto) | passaggio, campione, consenso, `κ₁`, `κ_max(m, p)`, esito di EQ |
| `reg.model_inadequate` | `incompatible` | §6.6 | `s²_c`, `ν_c`, `s2_max`, `Q` |
| `reg.parity_mismatch` | `incompatible` | §6.6 | `det L`, parità |
| `reg.scale_out_of_range` | `incompatible` | §6.6 | grandezza, valore, limite |
| `reg.output_bytes` | `limit_exceeded` | ADR-06 (`OUT` o `json_limits::max_file_bytes`), in `finalize` prima di `write_files` | documento, byte, limite |
| `sched.job_exceeds_budget`, `resources.planner_input` | `budget`, `invalid_input` | ADR-06 | come ADR-06 |
| `json.*`, `input.*`, codici del lettore di E9 | del confine | lettura verificata | del confine |
| `cancelled` | `cancelled` | cancel fra blocchi di iterazioni e fra i passi | passo |

Avvisi (nel report, il nodo pubblica): ipotesi fuori scala, stelle escluse per motivo, `cross_filter = true` (limite cromatico). Provenance: parametri, `q_t`, `q_s`, `k_ρ`, `M`, `N(M)`, seed, versione dell'operatore e del contratto, backend, piano di memoria (§10.6 campo 10).

## 11. Ottimizzazione

Riuso delle liste stelle: le liste sono artefatti di nodi a monte, riusate dalla cache del DAG. Ammesse senza emendamento solo le ottimizzazioni che non cambiano un bit dell'uscita: indici spaziali per la ricerca delle coppie di triangoli e delle candidate del consenso, purché producano lo stesso insieme valutato con lo stesso predicato in f64 e lo stesso ordine (§6.2, §6.3.4). Coarse-to-fine e cache della trasformazione fra sequenze diverse: fuori da P0. Il tempo non ha soglia (baseline di NFR-TEST-03).

## 12. Test pianificati

Righe in `docs/test-matrix.md`, sezione «M3.f: ID di lavoro di C-05»; mappa `tests/trace/M3f.tsv`. T-M3F-PAR-01 e T-M3F-LST-01 sono introdotti da questo contratto.

| ID | Clausola verificata | Classe | Unità |
|---|---|---|---|
| T-M3F-PAR-01 | §2.2: ogni parametro assente, di tipo errato, fuori dominio o presente senza uso → `reg.param.<nome>` prima di ogni lettura, senza nodo; domini legati (`k_ρ` esatto con `ρ` non diadico semplice, `k_ρ` sotto il minimo per `p_c`, `scale_min ≤ 1 ≤ scale_max` con la sola traslazione, `anisotropy_max` senza affine, `K` = 2954 e 2955); seed assente | B | F6, F7 |
| T-M3F-LST-01 | §2.1 punti 1-5 nell'ordine effettivo 4, 3, 1, 2, 5 (una lista che viola più punti dà il codice del primo): esclusioni per stato e `overlapped` contate; `reg.list_invalid` per centroide assente, covarianza non definita positiva, fuori geometria, coordinate duplicate; filtro diverso o assente con `cross_filter` falso e vero; `reference` incoerente; `self_reference` con liste uguali e diverse, con `mirrored`; `reg.insufficient_stars` | B | F7 (F6 per i punti 1, 2, 5) |
| T-M3F-TRI-01 | §6.1, §6.2: ordine canonico; invarianti, scala e orientazione racchiusi negli intervalli razionali dell'oracle (regola I) e predicato uguale all'oracle fuori dalla banda di arrotondamento; bound affine (rettangolo `B`, i quattro lati e il caso interno); soglie scalate con `s2_max` (`q_s`); condizione del lato con `models = [translation]`; `mirrored` (riflessione prima degli invarianti); lista completa nell'ordine dichiarato, campi esattamente simmetrici con tutte le permutazioni attese; `M_max` → `reg.candidates_over_cap` senza troncamento | E, B | F3 |
| T-M3F-RAN-01 | §6.3.1: parole di SplitMix64 contro i valori di riferimento (seed 0 e altri dello script); mappatura per rifiuto con `τ` (`M` = 3, 1000, 65536, `2^63 + 1`); §6.3.3: `N*(M) ≤ N ≤ N*(M) + 1` contro l'oracle in razionali con arrotondamento diretto, solo su punti in cui l'oracle verifica larghezza dell'intervallo `< 1`, lontani dai salti dell'intero; dominio → `reg.insufficient_matches` prima del ciclo; §6.3.2 ipotesi fuori scala contate; cancel fra blocchi | E, B | F4 |
| T-M3F-CYC-01 | §6.3.4 e §6.4: consenso (candidate, ordine golosa, pareggi) uguale all'oracle fuori dalla banda; punto fisso con insieme e iterazioni dell'oracle; oscillazione o più di `J_max` rifit → `reg.selection_not_converged`; insieme troppo piccolo → `reg.insufficient_matches`; stessa funzione nel campionamento e nel ciclo | B | F4 |
| T-M3F-AMB-01 | §6.3.5, §6.3.6: (B) due passaggi su sequenze di ipotesi scritte a mano contro l'oracle (pareggi, `D² = +∞` e `D² = 0` con `s² = 0`, campione di `B1` saltato), compreso il controesempio della review del giro 1 (`B1` = H1′ con 9, `B2` = H2 con 8, poi Q con 9 distinta da H1′ e non da H1, poi H1 con 10: `B2` finale = H2 e `reg.ambiguous` con `ρ` = 3/4); stessa sequenza nei due passaggi; rifit di confronto degenere od oltre `κ_max` → `reg.comparison_ill_conditioned`; campi esattamente simmetrici → `reg.ambiguous` sui seed fissati della fixture; (S) quasi simmetrici, criterio di §9.3 | B, S | F4, F8 |
| T-M3F-FIT-01 | §6.4: soluzione e covarianza contro l'oracle razionale entro il bound di §9.3 (per iterazione dei pesi con `Σ_ref ≠ 0`); normalizzazione a potenze di due; parità `mirrored` (modello composto, similitudine identificata, traslazione solo per la specchiatura sull'asse y); condizionamento: `κ₁` letto da EQ, stop a `κ_max(m, p)` con punti a un fattore 2 dal bordo, esito degenere; §6.6 `reg.parity_mismatch` (affine con `det L < 0`) e `reg.scale_out_of_range` (scala, `σ₁`, `σ₂`, anisotropia) | E, B | F5 |
| T-M3F-SEL-01 | §6.5, §6.6: valori p in forma chiusa contro l'oracle (regola I); modello scelto uguale all'oracle su residui costruiti, ai due lati di `α_sel` fuori dalla banda; `s² = 0`; adeguatezza: `Q` contro l'oracle, stop ai due lati di `α_ad`, termini sotto −745, `s²_c = 0` → `Q = 1` senza stop | E, B | F5 |
| T-M3F-ART-01 | §7.1: andata e ritorno bit-esatti; malformato, versione o convenzione ignota → stop; caso `self_reference` (identità `[0, 0]`, covarianza di zeri, `dof` e `n_matches` 0, nessun `null`); fuzz breve con seed sotto ASan/UBSan | B | F6 |
| T-M3F-NODE-01 | §2.2, §8: stessa ricetta stessa chiave; ogni parametro, seed, ingresso, `simd` risolto cambiato cambia la chiave; §6.8 analisi del riferimento (minimo, pareggi, score assenti, nessuno score) | B | F6 |
| T-M3F-REP-01 | §6.7, §7.1: report completo, valori uguali all'oracle (RMS, percentile, supporto, statistiche) | B, E | F6 |
| T-M3F-JOB-01 | voce nella suite di conformità: ambiente FP, cancel, budget, input corrotto, nessun artefatto su errore | B | F7 |
| T-M3F-MEM-01 | §8 e ADR-06 «Estensione M3.f» emendata (termine `CAND`): casi fa-fr; minimo − 1 → stop prima di ogni prenotazione e della lettura delle liste; minimo → termina con uscita bit-identica a quella con budget ampio e con `worker_count` configurato 1, 2, 4 (piano identico); verifica per buffer con la fixture che satura `N`, `M` e `CAND`; picco misurato ≤ piano sui casi `fa` e `fc` come controllo sul totale | B | F7 |
| T-M3F-OUT-01 | `reg.output_bytes` in `finalize` prima di `write_files` | B | F7 |
| T-M3F-DET-01 | §8: bit-identità fra esecuzioni, riaperture, permutazioni delle stelle, `worker_count` 1, 2, 4, `ASTRO_TEST_SIMD=avx2` | B | F3, F7 |
| T-M3F-REC-01 | §9.3 | S, P | F8 |
| T-M3F-INL-01 | §9.3 | B | F8 |
| T-M3F-FALSE-01 | §9.3 | S | F8 |
| T-M3F-MOD-01 | §9.3 | S | F8 |
| T-M3F-TRI-02 | §9.3, H-EPS-T, H-EPS-H, con `κ² = 1` e `κ² = s2_max` | S | F8 |
| T-M3F-IMG-01 | §9.3 | P (verifica S) | F9 |
| T-M3F-FBK-01 | §10: pochi match, nessuna soluzione (`reg.no_solution` su campi non correlati), ambiguità, modello inadeguato, condizionamento, lista cambiata dopo la creazione del nodo, lista del riferimento assente; traccia delle chiamate: nessun modello più piccolo fuori da §6.5, nessuna tolleranza rilassata, nessun seed diverso, nessun altro metodo; nessun artefatto, nodo a valle fermo | B | F9 |
| T-M3F-REAL-01 | §9.4 | R, C | F10 |
| T-M3F-REAL-02 | §9.4 | C | F10 |

## 13. Modifiche ad altri documenti

- ADR-06, «Estensione M3.f»: termine `CAND = K²·Q_c`, `Q_c = 16`, unità F4; tabella fa-fr ricalcolata con `tools/m3f_conti.py` (§8).
- `docs/test-matrix.md`: righe T-M3F-PAR-01 e T-M3F-LST-01; righe degli ID di F0a riferite alle clausole di questo contratto.
- `tests/trace/M3f.tsv`: i due ID nuovi sotto F-REG-02 e C-05.
- `tools/m3f_conti.py`: controllo dei numeri «(V)» di questo file e del termine `CAND`.

## 14. Limiti dichiarati

- Covarianza e test esatti solo con `Σ_ref = 0` e sull'insieme fissato; le fixture lo realizzano con `centroid_cov = 2⁻¹⁰⁰·I` nel riferimento, ammessa da §2.1 punto 2, con cui in f64 `Σ_eff = Σ_frame` bit per bit sul rifit su `S*`, per parti lineari con `‖L‖_F ≤ B_L` (`B_L` = 8, protocollo F1 §4.2; §9.1; DI-M3 punto 109 e); con due liste rumorose primo ordine (classe P); fuori dall'evento `E` il termine `b` del protocollo.
- `ε_t`, `ε_h` sono ipotesi misurate, non proprietà certe; il bound di ambiguità vale sotto di esse, e lo scatto del criterio è coperto dalla misura `U_A`, non da una derivazione.
- `distinct_d2` poggia su ipotesi non verificate (insiemi indipendenti, mentre la parte comune può arrivare a `f_s`; informazione proporzionale al consenso; §9.2); una falsa distinzione dà solo stop.
- Il secondo passaggio di §6.3.5 raddoppia il costo del campionamento.
- Anisotropia affine oltre `a` e distorsione non modellata: coppie perse o stop, mai una soluzione silenziosa.
- `κ_max(m, p)` dipende dal bound esplicito di EQ: senza quel bound F5 non è implementabile (richiesta a M3.e, `tmp/rapporto.md`).
- FALSE-01 ha una soglia scelta (`π_F`), non derivata.
- Le alternative dei test S e P sono unilaterali: nessun test rileva una `C` pubblicata sovrastimata (conservativa). L'alternativa di T-M3F-IMG-01 (DI-M3 punto 109 d) misura la scala della `C` pubblicata, non l'errore non comune dei centroidi di C-04 che il test esercita.
- Accuratezza fra filtri e sul dato reale: classe C.
