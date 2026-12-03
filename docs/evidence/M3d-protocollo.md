# Protocollo preregistrato M3.d: fixture, metriche e soglie del debayer

**Preregistrato: si committa prima del primo record di misura (D3) e non si modifica dopo; una modifica è un protocollo nuovo con SHA-256 nuovo (§15).**

Versione 1 (11 novembre 2026). Unità D1 di `plans/M3d.md`. Fonti: `docs/contracts/C-03-debayer.md` §4.5, §6, §9, §12 (metriche, classi, margini delle soglie, criterio di scelta, test); `docs/contracts/ADR-09-algoritmi.md` §b.1, §b.3, §b.4, T-M3-ADR09-01; `docs/contracts/ADR-17-varianza.md` §b.10 (regola I); `docs/contracts/ADR-16-stati-master.md` §b.12 (tolleranza della calibrazione); `docs/decisions/M3-interfacce.md` punti 74 e 82. Il record di ogni misura cita il commit e lo SHA-256 di questo file. Criteri, classi e margini stanno in C-03; qui ci sono fixture, seed, parametri, dominio, formule nell'ordine delle operazioni, tolleranze, la definizione e la procedura di `M_BIL` e la regola di scelta applicata.

Conti: `python3 -S tools/check_m3d_protocol.py` (uscita 0; `--elenco` stampa gli elenchi canonici dei parametri). Lo script genera i parametri di ogni realizzazione dai seed, verifica i vincoli di C-03 §9.1 e di questo protocollo, la disgiunzione fra sviluppo e gate e l'esattezza di §5.1, e calcola in aritmetica razionale i bound di §4. Non calcola alcuna risposta dei candidati sulle scene: nessuna misura precede questo protocollo. Ogni numero derivato qui sotto è stampato o verificato dallo script.

## 1. Regole comuni

**Ambito.** Il protocollo fissa: le fixture delle metriche `bl`, `zp`, `gr`, `st` di `FIX-SYN-CFA-01` (D2a), di sviluppo (D3) e del gate (D9); la verità della scena e il suo bound; le formule delle metriche di C-03 §9.2 con l'ordine delle operazioni; la tolleranza E di T-M3D-MET-01; la tolleranza della catena di T-M3D-E2E-01; la regola I dei test E del kernel; la definizione e la procedura di `M_BIL`; l'applicazione del criterio di scelta di C-03 §4.5; i seed delle fixture con estrazioni dei test E e B.

**Nessun test statistico.** M3.d non ha test di classe S: i pesi sono fissi e la varianza è esatta sotto `diagonal_independent` (C-03 §6.2). ADR-09.b e D-09.b sono mappati sui test E e P (T-M3D-KER-01, T-M3D-MET-01). Le fixture delle metriche non hanno rumore. `α`, `m`, potenza e quantili non si applicano.

**Nessun margine sul divario con RCD.** La caratterizzazione con RCD non si fa (deciso dal coordinatore, punto 74 b; C-03 §9.6).

**Margini.** I margini delle soglie P sono quelli di C-03 §9.3 (`1` sui riferimenti `M_BIL`, `m_O = 1` sul riferimento di Gibbs); questo protocollo non li cambia (C-03 §9.4).

**Insiemi di seed.** Due insiemi di misura, sviluppo e gate (§2), disgiunti e senza relazioni fra loro (§3.8), più l'insieme `tempo` della misura del tempo (§16), che non calcola metriche.

- D3 usa le realizzazioni di sviluppo per ogni candidato. Delle realizzazioni del gate D3 calcola solo l'uscita dell'oracle di `K-BIL` e le sue metriche, per `M_BIL` (§10; punto 82). L'harness di D3 rifiuta con un errore la richiesta di un candidato diverso da `K-BIL` sull'insieme del gate.
- Nessuna metrica di un candidato diverso da `K-BIL` si calcola su una realizzazione del gate prima del record di D9.
- D9 sceglie l'insieme con una costante nel sorgente del test, `sviluppo` durante lo sviluppo dei test rossi e del codice. Il passaggio a `gate` è un commit a sé, l'ultimo prima del run del record; il primo run con l'insieme del gate che valuta anche un solo criterio è la misura registrata. Un run interrotto dall'esterno (timeout, kill, memoria, build fallita) prima di valutare un criterio non è una misura e si ripete identico sullo stesso commit. Un run interrotto dopo aver valutato criteri si ripete identico sullo stesso commit, senza nessun commit in mezzo, e i criteri già valutati vanno nel record. Un commit necessario dopo il passaggio riporta la costante a `sviluppo` ed è ammesso solo prima di ogni run che ha valutato un criterio del gate. Il record di D9 cita i commit; il passaggio si controlla con `git log -G` sul sorgente del test.
- Ipotesi procedurale dichiarata, che gli strumenti non verificano: nessuno calcola metriche di candidati diversi da `K-BIL` sulle realizzazioni del gate prima del record di D9, nemmeno fuori da Git.

**Ordine dei controlli.** Ogni run di D3 e di D9 esegue due fasi, in quest'ordine; nessun criterio si valuta né si stampa prima della fine della fase 1.

1. Controlli, senza chiamare il prodotto: precisione del `long double` (§4.3); verifica di `std::mt19937_64` (§3.1); impronte degli elenchi dei parametri uguali a §3.7; generazione delle realizzazioni dell'insieme; vincoli di §3 sui campioni realizzati (ogni campione della CFA in `[2^9, 2^12)`); esattezza di §5.1 verificata dall'oracle; in D9 anche gli SHA-256 dei quattro file e della verità uguali al blocco del record di D3, l'uguaglianza bit per bit di `M_BIL` col record di D3 (§10 punto 5) e le condizioni della valutazione a intervalli (§7.3). Un controllo che fallisce ferma il run senza misura.
2. Calcolo e criteri: solo se ogni controllo della fase 1 vale.

**Esclusioni.** Un vincolo di §3 che dipende solo dai parametri è verificato qui, dallo script, su ogni realizzazione di entrambi gli insiemi: se un run lo trova violato il generatore non segue il protocollo, e il run si ferma (fase 1). Un confronto E di §7 per cui non valgono le condizioni della regola I (ADR-09.b §b.3: nessun underflow, nessun denominatore il cui intervallo contiene 0) esce prima della misura ed è contato nel record (§7.3); il confronto P sullo stesso valore resta. Nessun'altra esclusione.

## 2. Riepilogo

| Sotto-fixture | Interno (pixel) | Immagine | Immagini per realizzazione | `K_r` | Seed di sviluppo | Seed del gate | Metriche |
|---|---|---|---|---|---|---|---|
| `bl` | 128 × 128 | 146 × 146 | 1 | 8 | 202611114011 | 202611114073 | `E_c`, `E_tot`, `E_RG`, `E_BG`, `E^∞_c` |
| `zp` | 192 × 192 | 210 × 210 | 1 | 4 | 202611114012 | 202611114058 | `A_b`, `A^Y_b`, 4 bande |
| `gr` | 64 × 64 | 82 × 82 | 54 (sviluppo), 48 (gate) | 2 | 202611114013 | 202611114086 | `MTF_θ(f)`, `f50_θ`, 4 direzioni |
| `st` | 64 × 64 | 82 × 82 | 15 | 4 | 202611114014 | 202611114029 | `O`, `Z` |

Seed dell'insieme `tempo` (§16): 202611114091, 202611114092, 202611114093, 202611114094 per `bl`, `zp`, `gr`, `st`. Seed delle fixture con estrazioni dei test E e B: §13. Tutti i seed sono distinti fra loro (controllo dello script) e, per costruzione, stanno nel blocco di 12 cifre 2026111140xx, diverso dai seed di M3.b e M3.c (10 e 13 cifre); lo script li cerca anche negli altri protocolli presenti in `docs/evidence/`.

### 2.1 Dominio

`M = 9`. Un pixel `(x, y)` di un'immagine `W_x × W_y` è **interno** se `M ≤ x ≤ W_x − 1 − M` e `M ≤ y ≤ W_y − 1 − M`; ogni immagine ha lato `interno + 2M`. Coordinate in base 0, centro del pixel sulle coordinate intere (C-03 §1). Scelta: `M = 9 ≥ 6` (C-03 §9.2) perché ogni linea parallela al bordo di un gradino a 45° o 135° raggiunta dal supporto di raggio 6 sta a distanza perpendicolare `≤ 11.5/√2 < 9` dal bordo, così che lo zipper (§6) le contenga tutte; con `M = 9` il supporto di ogni candidato da un pixel interno resta nell'immagine. Stesso `M` per ogni metodo, per lo sviluppo e per il gate.

Pixel invalidi nelle sotto-fixture delle metriche: nessuno (C-03 §9.1). Campioni CFA `f32`, `layout = cfa`, `unit = adu`, fase `calibrated`, linearità `linear`, senza varianza, senza coverage, maschera tutta a 0. Per T-M3D-MET-01 gli ingressi entrano nel prodotto da file con `saturation_adu = 4096` (origine `declared`) e `unmarked_saturation_policy = stop`: ogni campione è `< 2^12 = 4096`, quindi il controllo 19 di C-03 §2 non trova campioni da fermare e nessun pixel viene marcato. Le altre dichiarazioni del preflight le sceglie D9 e non cambiano i campioni.

## 3. Fixture delle metriche: parametri

### 3.1 Generatore

Un `std::mt19937_64` per coppia (insieme, sotto-fixture), costruito con il seed di §2 (algoritmo e inizializzazione fissati dallo standard C++, [rand.predef]). Prima di generare, il test verifica che il 10000° valore di un `std::mt19937_64` costruito di default sia 9981545732273789042, valore prescritto dallo standard; se non lo è si ferma senza misura. Intero uniforme in `[lo, hi]`: `n = hi − lo + 1`, `t = 2^64 mod n`; si estrae la parola successiva `w` finché `w ≥ t`, poi `lo + (w mod n)`. Nessuna distribuzione della libreria, nessun numero in virgola mobile nel generatore: ogni parametro è un intero. **Classe dei parametri reali** (§3.8): `μ`, `A`, `a`, `ph`, `|Δ|`, `t` si estraggono dagli interi del proprio intervallo con la parità dell'insieme, pari in sviluppo e nel `tempo`, dispari nel gate: con `lo'` il primo valore della classe `≥ lo`, il valore è `lo' + 2 · draw(0, ⌊(hi − lo')/2⌋)`. Le scelte in un insieme finito (pattern, offset, indice di `m`, segno di `Δ`) e le frequenze di `bl` si estraggono come scritto in §3.2-§3.6. Le realizzazioni `k = 0, 1, …` consumano lo stesso flusso in ordine, ogni parametro nell'ordine in cui §3.2-§3.6 lo elencano.

### 3.2 Testa di ogni realizzazione

`pattern` = `RGGB`, `BGGR`, `GRBG`, `GBRG` per l'intero estratto 0, 1, 2, 3; poi `x_offset ∈ [0, 1]`, `y_offset ∈ [0, 1]`. Il canale della CFA nel pixel `q` è `χ(q)` con la regola di ADR-03.a (C-03 §1).

### 3.3 `bl`: scena a banda limitata

Parametri, in ordine: `μ_R`, `μ_G`, `μ_B` ∈ `[1600, 2400]` (classe); poi `J = 6` componenti, ciascuna con `(n_x, n_y)`, `ph`, `a_R`, `a_G`, `a_B`:

- `n_x ∈ [−63, 63]`, `n_y ∈ [0, 63]`, estratti insieme e riestratti insieme se `n_y = 0` e `n_x ≤ 0` (semipiano, un solo rappresentante di `±k`), se la classe di parità non è quella dell'insieme (sviluppo: `n_x + n_y` dispari; gate: pari) o se la coppia è già nella realizzazione;
- `ph ∈ [0, 255]` (classe); `a_R`, `a_G`, `a_B` ∈ `[0, 66]` (classe).

Scena: `s_c(x, y) = μ_c + Σ_j a_{c,j} cos(2π (n_{x,j} x + n_{y,j} y + ph_j)/256)`. Fatti (script): ogni frequenza ha `|f_x|, |f_y| ≤ 63/256 < 1/4`, quindi sta nella regione di H-BL di R e B e, a maggior ragione, di G (C-03 §3, §9.1); `A_c = Σ_j a_{c,j} ≤ 396`, quindi `s_c ∈ [1204, 2796]`; `μ_G ≥ 1600 > 1209.61 ≥ (195/64)(A_max + 1)`, che con il margine `1` ADU (maggiore dell'arrotondamento f32 dei campioni, `≤ 2⁻¹³`, più `β_s`) soddisfa il vincolo di C-03 §9.1: `ŷ_G > 0` per ogni candidato e i rapporti sono definiti.

### 3.4 `zp`: zone plate

Parametri, in ordine: `μ ∈ [1600, 2400]`, `A ∈ [256, 400]` (classe), l'indice di `m` (0, 1, 2) nell'insieme {46, 48, 50} (sviluppo e `tempo`) o {47, 49, 51} (gate), `t_x`, `t_y` ∈ `[−8, 8]` (classe: centro su coordinate semintere in sviluppo, intere nel gate).

Scena acromatica, uguale in R, G, B: `κ = m/8192`, centro `p_0 = (c_0 + t_x/2, c_0 + t_y/2)` con `c_0 = M + 191/2 = 104.5`; con `u = 2x − 209 − t_x`, `v = 2y − 209 − t_y` (interi), `|p − p_0|² = (u² + v²)/4` e

`s(x, y) = μ + A cos(π κ |p − p_0|²) = μ + A cos(2π · m (u² + v²)/65536)`.

Frequenza locale `ν = κ |p − p_0|`. Bande: `b_1 = [0, 1/8)`, `b_2 = [1/8, 1/4)`, `b_3 = [1/4, 3/8)`, `b_4 = [3/8, 1/2]`; l'appartenenza si decide in interi, confrontando `16 m² (u² + v²)` con `j² · 8192²`. I pixel con `ν > 1/2` non stanno in nessuna banda. Fatti (script): ogni pixel con `ν ≤ 1/2` è interno (il disco di raggio `1/(2κ) ≤ 89.05` attorno a `p_0` sta nell'interno), quindi le bande sono corone complete; `ν` arriva a 1/2, oltre la regione di Nyquist dei siti R e B (C-03 §9.1); pixel per banda, minimi sulle realizzazioni: sviluppo 1304, 3964, 6568, 9244; gate 1265, 3792, 6368, 8856. Valori in `[1200, 2800]`.

### 3.5 `gr`: reticoli

Parametri, in ordine: `μ ∈ [1600, 2400]`, `A ∈ [256, 400]`, `ph ∈ [0, 63]` (classe), comuni a tutti i reticoli della realizzazione. Un'immagine per ogni direzione `θ` e ogni `n` della griglia dell'insieme:

| `θ` | vettore `k` (cicli/pixel) | `f = |k|` | sviluppo: `n` | gate: `n` |
|---|---|---|---|---|
| 0° | `(n, 0)/64` | `n/64` | 1, 3, …, 31 | 2, 4, …, 30 senza 16 |
| 90° | `(0, n)/64` | `n/64` | 1, 3, …, 31 | 2, 4, …, 30 senza 16 |
| 45° | `(n, n)/64` | `n√2/64` | 1, 3, …, 21 | 2, 4, …, 22 senza 16 |
| 135° | `(−n, n)/64` | `n√2/64` | 1, 3, …, 21 | 2, 4, …, 22 senza 16 |

Scena acromatica: `s(x, y) = μ + A cos(2π (k_x' x + k_y' y + ph)/64)`, con `(k_x', k_y') = 64 k`. Finestra = interno 64 × 64. Fatti (script, aritmetica intera modulo 64): ogni `f < 1/2`; per un kernel di periodo 2 l'uscita contiene solo le componenti `±k + v`, `v ∈ {0, (1/2, 0), (0, 1/2), (1/2, 1/2)}` (somma dei pesi 1, C-03 §4.6), tutte sulla griglia di Fourier della finestra perché `64 k` e `64 v` sono interi; nessuna replica coincide con `±k` o con 0 e `2k ≢ 0` (esclusi `n = 16`: `f = 1/4` sugli assi, e `(1/4, 1/4)` in diagonale); la finestra contiene un numero intero di periodi di ogni componente. Quindi la matrice dei minimi quadrati su costante, `cos`, `sin` è `diag(n, n/2, n/2)` e la proiezione separa la componente in banda dalle repliche (C-03 §9.1).

### 3.6 `st`: gradini

Parametri, in ordine (`a`, `|Δ|`, `t` con la classe di §3.1): gradino acromatico `S_a`: `a ∈ [1536, 2048]`, `Δ` con modulo in `[256, 1024]` e segno (intero 0 → `+`, 1 → `−`), livelli `a_c = a`, `b_c = a + Δ`; gradino cromatico `S_c1`: `a_R`, `a_G`, `a_B` ∈ `[1536, 2048]`, `Δ_R`, `Δ_B` come `Δ`, `Δ_G = 0`; gradino cromatico `S_c2`: `a_R`, `a_G`, `a_B` ∈ `[1536, 2048]`, `Δ_G` come `Δ`, `Δ_R = Δ_B = 0`; infine 15 spostamenti `t ∈ [−2, 2]` (sviluppo e `tempo` {−2, 0, 2}, gate {−1, 1}: due reticoli sfalsati di posizioni del bordo), nell'ordine gradino (`S_a`, `S_c1`, `S_c2`) × orientazione (0°, 90°, 45°, 135°, obliqua).

Orientazione = direzione della normale al bordo. Il pixel `(x, y)` ha il livello `b_c` se `2(α x + β y) > c_2`, altrimenti `a_c`:

| Orientazione | `(α, β)` | `c_2` |
|---|---|---|
| 0° | (1, 0) | `81 + 2t` |
| 90° | (0, 1) | `81 + 2t` |
| 45° | (1, 1) | `163 + 2t` |
| 135° | (−1, 1) | `1 + 2t` |
| obliqua | sviluppo e `tempo` (2, 1), 26.57°; gate (3, 1), 18.43° | `80 (α + β) + 1 + 2t` |

Fatti (script): `c_2` è dispari e `2(αx + βy)` pari, quindi nessun centro di pixel sta sul bordo; il bordo attraversa l'interno; livelli in `[512, 3072] ⊂ [2^9, 2^12)`; `max_k |Δ_k| ≥ 256 > 0`; ogni gradino cromatico ha un canale con `Δ_c = 0` (C-03 §9.1). La verità è esatta: i livelli sono interi.

Linee dello zipper (orientazioni 0°, 90°, 45°, 135°): le linee `α x + β y = L`, `L` intero, con distanza perpendicolare dal bordo `≤ M`, cioè `(2L − c_2)² ≤ 4 M² (α² + β²)`. Campioni della linea: i pixel interni con `α x + β y = L`, in ordine di `y` crescente per 0°, di `x` crescente per le altre; se il loro numero è dispari si toglie l'ultimo. Fatto (script): ogni linea ha almeno 2 campioni.

### 3.7 Elenchi canonici e impronte

Elenco di una coppia (insieme, sotto-fixture): una riga ASCII per realizzazione, in ordine di `k`, campi separati da uno spazio, terminatore `\n`, interi in decimale con `-` per i negativi:

- testa comune: `<insieme> <sotto-fixture> <k> <pattern> <x_offset> <y_offset>`, con `<insieme>` = `sviluppo`, `gate` o `tempo`;
- `bl`: `μ_R μ_G μ_B`, poi per `j = 1…6`: `n_x n_y ph a_R a_G a_B`;
- `zp`: `μ A m t_x t_y`;
- `gr`: `μ A ph`;
- `st`: `a Δ` di `S_a`; `a_R a_G a_B Δ_R Δ_B` di `S_c1`; `a_R a_G a_B Δ_G` di `S_c2`; i 15 `t`.

Impronte SHA-256 (script). Il generatore di D2a le ricalcola nel proprio test e nella fase 1 di ogni run; una differenza è un generatore che non segue il protocollo.

| Insieme | `bl` | `zp` | `gr` | `st` |
|---|---|---|---|---|
| sviluppo | `8e9892fdb1a9de457d3298c6b75bc852f00ff206b1bb3d534a31d1f93f18bbdf` | `42a0129a862eb2c2533f55c5b2a5b667dfe90dfbd527a4002592a089f54ce081` | `f09dcbed3a2c82052f36a640f1c64c8ea255088dc3466f204e804f518301b68e` | `fce875f0d953da569bd85085f7c0c3246ac7afe42f995d60952c342e38a713f9` |
| gate | `31603a3875f96e1466fb30fb26ff588ef6a4784596b83b35049e8d57b094bd2e` | `8a474003078f0bb4a69a681a99b85c8c973a91e8a48fef02491f0ea0f0a8505d` | `8d7595cc58ce93bd4594c60dd6aeaadf18c940f0308f294c4552969feed933db` | `1ebe2752d305c17f8b600bb5d0f31b42769816a254ef13552091e72733e5df0e` |
| `tempo` | `6ba4b056de9a87be48d6d379a977e3d5dfd70de9035125881524f0cfedf0dacd` | `9b7d52fdd7fd7c29cd3bf8b0ef01aadfaf66fa8a809b6c2b15d3be526ec4d5ac` | `a1303df933bd45dd53b518c8366ca99444fef1dcaca6f21d2cc5932c0de582bc` | `47c6431dceceac1a044fca7b06bc091834935e0f1748f082c6a8738006e16ffa` |

### 3.8 Disgiunzione e non derivabilità

Sviluppo e gate (ADR-09.b §b.1; §13.15 punti 1 e 6) sono disgiunti per seed e, per costruzione, in ogni parametro reale e in ogni parametro di struttura, su tutte le sotto-fixture e tutte le orientazioni:

- seed distinti, senza una formula che leghi gli uni agli altri; flussi di `std::mt19937_64` indipendenti;
- parametri reali (`μ`, `A`, `a`, `ph`, `|Δ|`, `t` di `zp` e di `st`): classi di parità complementari (§3.1), quindi nessun valore comune ai due insiemi. Per `st` gli spostamenti del bordo stanno su due reticoli sfalsati, {−2, 0, 2} e {−1, 1}, in tutte e cinque le orientazioni;
- `bl`: classi di parità di `n_x + n_y` complementari, invarianti per cambio di segno e trasposizione: nessuna frequenza del gate coincide, a meno delle simmetrie del quadrato, con una di sviluppo, quindi nessuna scena del gate è una traslazione, una riflessione o una trasposizione di una scena di sviluppo;
- `zp`: insiemi di `κ` disgiunti; `gr`: griglie disgiunte (`n` dispari contro `n` pari), così che nessun `MTF_θ(f)` del gate sia un valore già misurato in sviluppo; `st`: orientazioni oblique diverse e non trasposte.

Lo script verifica la disgiunzione parametro per parametro (insiemi dei valori di ogni parametro reale) e configurazione per configurazione: nessuna configurazione d'immagine del gate (testa, parametri e, per `gr` e `st`, direzione o orientazione e spostamento) coincide con una di sviluppo, in nessuna sotto-fixture.

Non disgiungibili, per dichiarazione: i fattori a insieme finito, cioè la fase della CFA (pattern e offset, 16 casi) e il segno di `Δ`. Per un gradino campionato nei centri dei pixel conta inoltre solo la posizione del bordo rispetto al periodo 2 della CFA, quindi uno spostamento dispari del gate equivale a uno pari di sviluppo con un'altra fase: per il gradino acromatico `S_a` e per `S_c2`, che cambia un solo canale, `O` e `Z` normalizzati dipendono per un kernel lineare solo da questi fattori, quindi un valore del gate può ripetere un valore di sviluppo. Non inficia la scelta: i candidati non hanno parametri tarabili, la scelta è fra tre tabelle fisse con una regola scritta prima (§11.2), e ogni soglia è relativa a `K-BIL` sulla stessa realizzazione; un valore ripetuto ripete un fatto della tabella, non un adattamento ai dati del gate. Per `S_c1` (due canali con salti di modulo diverso fra gli insiemi) e per le altre sotto-fixture la separazione è reale: livelli, rapporti dei salti o frequenze del gate sono diversi da ogni valore di sviluppo.

### 3.9 Mosaico

Campione della CFA: `x(q) = fl32(s̃_{χ(q)}(q))`, un arrotondamento al più vicino pari del valore f64 della verità (§4). Questi valori f32 sono l'ingresso esatto dell'oracle E (D2b). Fatto: ogni `s̃` di §3.3-§3.6 sta in `[512, 3072]` (`bl` `[1204, 2796]`, `zp` e `gr` `[1200, 2800]`, `st` `[512, 3072]`), quindi ogni `x(q) ∈ [2^9, 2^12)` (§5.1); D2a lo verifica sui campioni realizzati e controlla `|x(q) − s̃(q)| ≤ ½ ulp32(s̃(q))`.

## 4. Verità della scena

### 4.1 Scelta

Verità in `long double` con un arrotondamento finale a f64 e bound derivato, non classe D. Motivo: le metriche di C-03 §9.2 confrontano l'uscita con il valore della scena nei centri dei pixel, non con un integrale sull'area del pixel; la verità è il valore puntuale della scena analitica, calcolabile con errore dimostrato, e non c'è un errore di discretizzazione del metodo da separare (ADR-09.b §b.3, D). `st` ha verità esatta (livelli interi).

### 4.2 Fasi esatte

Ogni argomento trigonometrico è `2π n/N` con `N` potenza di due (`N = 256` per `bl`, `65536` per `zp`, `64` per `gr` e per le funzioni di base di `MTF`) e `n` intero ridotto modulo `N` in aritmetica intera: nessuna fase in virgola mobile.

### 4.3 Routine trigonometrica

`cos2π(n, N)`: ottante `o = ⌊8n/N⌋`, `r = n − o N/8`. Per `o` pari: `j = o/2`, `x = 2π r/N` e angolo `j π/2 + x`; per `o` dispari: `j = (o + 1)/2`, `x = 2π (N/8 − r)/N` e angolo `j π/2 − x`; quindi `x ∈ [0, π/4]`. Il risultato è `cos x`, `∓ sin x`, `− cos x`, `± sin x` per `j mod 4` = 0, 1, 2, 3 (segno superiore per `+x`). `sin2π(n, N) = cos2π((n − N/4) mod N, N)`. In `long double`: `x = TWO_PI_L · (r'/N)`, con `r'/N` esatto e `TWO_PI_L` il `long double` più vicino a `2π`; `y = x · x`; `cos x = P_c(y)`, `sin x = x · P_s(y)`, con `P_c = Σ_{i=0}^{11} (−1)^i y^i/(2i)!` e `P_s = Σ_{i=0}^{11} (−1)^i y^i/(2i + 1)!` valutati con Horner dall'indice 11; coefficienti `1.0L / F` con `F` il fattoriale calcolato in `long double` (esatto fino a 23!: parte dispari `< 2^64`, script). Nessuna funzione della libreria matematica: la verità è riproducibile bit per bit con la toolchain del record.

Condizione verificata in fase 1: `std::numeric_limits<long double>::digits == 64` e, con operandi `volatile long double` `a = 1.0L` e `b = 0x1p-63L` letti a run time, `a + b != a` (precisione estesa attiva nel controllo x87; con costanti letterali il compilatore piegherebbe il confronto). Se non vale, il run si ferma senza misura.

Verità: `s̃ = fl64(acc)`, con `acc = μ` (intero) e, per `j = 1…J` in ordine, `acc = acc + a_j · cos2π(n_j, N)` in `long double` (`J = 6` per `bl`; `J = 1` e `a = A` per `zp` e `gr`).

### 4.4 Bound

Derivazione (fatti; numeri dello script in aritmetica razionale, `u_L = 2⁻⁶⁴`, `γ_n = n u/(1 − n u)` di Higham, `Accuracy and Stability of Numerical Algorithms`, 2ª ed., cap. 3 e §5.1):

- argomento: `|TWO_PI_L − 2π| ≤ 2⁻⁶²` (mezzo ulp in `[4, 8)`), moltiplicato per `r'/N ≤ 1/8`, più un arrotondamento: `|x̃ − x| ≤ 2⁻⁶⁵ + u_L · 0.7854`; `cos` e `sin` sono 1-lipschitziane;
- troncamento della serie alternata a termini decrescenti (`x < 1`): resto `≤ x^24/24! ≤ 4.9 · 10⁻²⁷` per `cos`, `≤ x^25/25! ≤ 1.5 · 10⁻²⁸` per `sin`;
- Horner con coefficienti arrotondati: `γ_23(u_L) Σ |c_i| y^i`; arrotondamento di `y`: `u_L y max |P'|`; per `sin` il prodotto per `x`;
- totale della routine: `β_trig ≤ 2⁻⁵⁸` (`1.74 · 10⁻¹⁸`);
- verità: `β_s ≤ A_max β_trig + γ_{2J}(u_L)(μ_max + A_max) + 2⁻⁴²` (mezzo ulp f64 sotto `2^12`) `≤ 2⁻⁴¹` ADU per `bl`, `zp`, `gr` (`2.30 · 10⁻¹³`); `β_s = 0` per `st`;
- funzioni di base di `MTF` (`c(p)`, `σ(p)` di §6), arrotondate a f64: `β_c ≤ β_trig + 2⁻⁵⁴ ≤ 2⁻⁵³`.

`|s̃ − s| ≤ β_s` in ogni pixel, `s` il valore esatto della scena.

### 4.5 Propagazione nelle metriche

A uscita fissata, la distanza fra la metrica calcolata con `s̃` e quella con la scena esatta `s` (fatti; maggiorazioni dello script sui casi peggiori dei parametri):

- `E_c`, `E_tot`, `E^∞_c`: funzioni 1-lipschitziane della verità in norma del massimo: `≤ β_s ≤ 2⁻⁴¹`;
- `E_RG`, `E_BG`: `|s̃_R/s̃_G − s_R/s_G| ≤ β_s (1/s_G + s_R/s_G²)/(1 − β_s/s_G)` con `s_G ≥ 1204`, `s_R ≤ 2796`: `≤ 2⁻⁵⁰`;
- `A_b`, `A^Y_b`: denominatore `D_b = Σ 2 (s − μ)²` di `A_b`: `|√D̃_b − √D_b| ≤ √(2 n_b) β_s`; denominatore `D_b = Σ (s − μ)²` di `A^Y_b`: `|√D̃_b − √D_b| ≤ √n_b β_s`; numeratore di `A^Y_b`: `|√Ñ_b − √N_b| ≤ √n_b β_s`; il numeratore di `A_b` non dipende dalla verità. D3 calcola la maggiorazione relativa per realizzazione e banda e la scrive nel record;
- `MTF_θ(f)`: `≤ 2√2 max|Y| β_c / A ≤ 2⁻⁴⁸`; `f50_θ` di conseguenza, con la pendenza dell'interpolazione (D3 la scrive nel record);
- `O`, `Z`: 0.

La metrica del protocollo è quella calcolata con `s̃` dallo strumento `tests/fixtures/syn_cfa_metrics.hpp`: `M_BIL` e la metrica del metodo nominato usano la stessa `s̃` (punto 82), quindi il confronto P è fra due valori dello stesso codice sugli stessi dati. La propagazione dice quanto la metrica può distare da quella della scena esatta: va nel record accanto a ogni confronto P, e se lo scarto fra metrica e soglia è minore della propagazione il record lo dichiara; l'esito resta quello del confronto definito.

### 4.6 Serializzazione

Verità di un insieme: i valori f64 `s̃` di tutti i `W_x × W_y` pixel (non solo gli interni) di tutte le immagini delle quattro sotto-fixture, in ordine sotto-fixture (`bl`, `zp`, `gr`, `st`), realizzazione `k`, immagine (`gr`: `θ` nell'ordine 0°, 90°, 45°, 135°, poi `n` crescente; `st`: gradino `S_a`, `S_c1`, `S_c2`, poi orientazione nell'ordine di §3.6), canale R, G, B, `y`, `x`; ogni valore in IEEE 754 binary64 little-endian. Lo SHA-256 della sequenza, per sviluppo e per gate, va nel record di D3 (§10).

## 5. Classe E e regola I

### 5.1 Esattezza della somma sulle fixture delle metriche

Fatto (script). I pesi di ogni candidato sono multipli di `2⁻⁹` e `Σ_d |w(d)| ≤ 195/64` (C-03 §4.6). Ogni campione della CFA delle sotto-fixture delle metriche sta in `[2^9, 2^12)` (§3.9), quindi è un multiplo di `2⁻¹⁴`. Ogni termine `w · x` e ogni somma parziale della sequenza di C-03 §6.1 è allora un multiplo di `2⁻²³` con modulo `< (195/64) · 2^12 < 2^14`: 37 bit significativi, rappresentabile in f64. Ogni operazione della sequenza è esatta, il valore f64 prima dell'arrotondamento d'uscita è il valore razionale esatto `V = Σ w x` e l'uscita del prodotto è `fl32(V)`. L'oracle lo verifica (fase 1): l'intervallo della regola I è il punto `V` (ADR-09.b §b.3, E punto 1). Conseguenze: l'uscita dell'oracle E delle sotto-fixture delle metriche è esatta in f64 e lo strumento delle metriche la riceve senza arrotondamenti.

### 5.2 Intervallo per campione

Per un campione interpolato con `n` termini nell'ordine canonico, l'oracle calcola l'intervallo della regola I (ADR-17.b §b.10): `A_0 = [0, 0]`; `T_k = {w_k x_k} · [1 − u, 1 + u]`, `A_k = (A_{k−1} + T_k) · [1 − u, 1 + u]`, `u = 2⁻⁵³`, con estremi razionali arrotondati verso l'esterno e il fattore omesso dove l'oracle verifica che l'operazione è esatta. Con `A_n = [lo, hi]` e uscita f32:

`J(p, c) = [lo − h(m), hi + h(m)]`, `m = max(|lo|, |hi|)`, `h(m) = 2^(max(e, −126) − 24)` con `2^e ≤ m < 2^(e+1)`, `h(0) = 0`;

con uscita f64, `J = [lo, hi]`. `J` contiene il valore esatto e il valore del prodotto (ADR-17.b §b.10). Sulle sotto-fixture delle metriche, per §5.1, `J = [V − h(|V|), V + h(|V|)]`, con `h ≤ 2⁻¹³` per `bl`, `zp`, `gr` e `h ≤ 2⁻¹²` per `st` (script).

### 5.3 Test di classe E

| Test | Tolleranza contro la sequenza | Tolleranza contro il valore esatto |
|---|---|---|
| T-M3D-KER-01 | 0: l'oracle riproduce in aritmetica razionale l'arrotondamento di ogni operazione di C-03 §6.1 nel tipo in cui si esegue | il valore del prodotto sta in `J(p, c)` di §5.2 |
| T-M3D-VAR-01 | 0, sequenza di C-03 §6.2 (`t_k = fl64(fl64(w_k · w_k) · v_k)`) | intervallo della regola I della stessa sequenza più `h` se f32 |
| T-M3C-VAR-05 (parte del debayer) | 0, sequenza di C-03 §6.3 | criterio di ADR-17.b §b.12 |
| T-M3D-ROW-01 | righe esatte; `Σ ρ x` 0 contro la sequenza | — |
| T-M3D-MET-01, parte E | — | §7 |
| T-M3D-E2E-01 | — | §8 |

## 6. Metriche: formule e ordine delle operazioni

Definizioni di C-03 §9.2. Ogni operazione in f64 nell'ordine scritto; somme sui pixel in ordine di riga (`y` crescente, poi `x`), accumulatore inizializzato a +0; `n` è il numero di pixel della somma, intero esatto in f64; `ŷ_c` l'uscita (oracle o prodotto) convertita esattamente in f64; `s̃` la verità di §4. Pixel: gli interni (§2.1), per `zp` quelli della banda.

| Metrica | Calcolo |
|---|---|
| `E_c` | `S = Σ (ŷ_c − s̃_c)·(ŷ_c − s̃_c)`; `E_c = sqrt(S / n)` |
| `E_tot` | `sqrt(((E_R·E_R + E_G·E_G) + E_B·E_B) / 3)` |
| `E_RG`, `E_BG` | `S = Σ d·d`, `d = (ŷ_R / ŷ_G) − (s̃_R / s̃_G)` (e con B); `sqrt(S / n)` |
| `E^∞_c` | massimo di `|ŷ_c − s̃_c|` |
| `A_b` | `N = Σ ((ŷ_R − ŷ_G)·(ŷ_R − ŷ_G) + (ŷ_B − ŷ_G)·(ŷ_B − ŷ_G))`; `D = Σ 2·(e·e)`, `e = s̃ − μ`; `A_b = N / D` |
| `A^Y_b` | `Y = ((ŷ_R + ŷ_G) + ŷ_B) / 3`; `N = Σ (Y − s̃)·(Y − s̃)`; `D = Σ e·e`; `A^Y_b = N / D` |
| `MTF_θ(f)` | `Y` come sopra; `C = Σ Y·c(p)`, `S = Σ Y·σ(p)`, con `c(p) = cos2π(k_x' x + k_y' y, 64)`, `σ(p) = sin2π(k_x' x + k_y' y, 64)` (§4.3, arrotondate a f64); `a_c = (2·C) / n`, `a_s = (2·S) / n`; `MTF = sqrt(a_c·a_c + a_s·a_s) / A`. Fatto: per §3.5 coincide con i minimi quadrati su costante, `cos`, `sin` di C-03 §9.2 |
| `f50_θ` | griglia `f_1 < … < f_q` dell'insieme (§3.5): `f_i = n_i / 64` sugli assi, `f_i = (n_i · r_2) / 64` in diagonale con `r_2 = fl64(√2)`; `i*` = il più piccolo `i` con `MTF(f_i) < 0.5`; se non esiste, `f50 = 0.5`; altrimenti, con `f_0 = 0` e `MTF(f_0) = 1`: `q = (MTF_{i*−1} − 0.5) / (MTF_{i*−1} − MTF_{i*})`, `f50 = f_{i*−1} + (f_{i*} − f_{i*−1})·q` |
| `O` | per immagine: `e = max(ŷ_c − max(a_c, b_c), min(a_c, b_c) − ŷ_c, 0)`, massimo su pixel interni e canali, diviso per `max_k |Δ_k|` del gradino; `O` = massimo sulle 15 immagini |
| `Z` | per linea (§3.6) e canale: `S = Σ_k (−1)^k ŷ_c(k)` in ordine della linea; `z = |S| / (n · max_k |Δ_k|)`, con `n · max_k |Δ_k|` intero esatto; `Z` = massimo su linee, canali e sulle 12 immagini a 0°, 90°, 45°, 135° |

Per realizzazione: `bl` dà 3 `E_c`, `E_tot`, 2 rapporti, 3 `E^∞_c`; `zp` 4 `A_b` e 4 `A^Y_b`; `gr` un `MTF_θ(f_i)` per immagine e 4 `f50_θ`; `st` un `O` e un `Z`.

## 7. Tolleranza E di T-M3D-MET-01

### 7.1 Valutazione a intervalli

Per ogni metrica di §6, con soglia o senza (comprese `E_tot` e `MTF_θ(f_i)` di ogni punto della griglia, C-03 §9.4 punto 3 e §12), e ogni realizzazione del gate, `I_M` è il risultato della formula di §6 valutata in aritmetica degli intervalli con:

- campioni d'uscita: l'intervallo `J(p, c)` di §5.2 attorno all'uscita esatta dell'oracle E del metodo nominato (intervallo per campione di T-M3D-KER-01: regola I più ½ ulp f32);
- verità `s̃`, funzioni di base, `r_2`, livelli, `μ`, `A`, `n`, griglia: punti, perché sono gli stessi numeri f64 nei due calcoli;
- ogni operazione f64 della formula: intervallo dell'operazione esatta sugli estremi, poi il fattore `[1 − u, 1 + u]` verso l'esterno (regola I, ADR-09.b §b.3 E punto 2); `sqrt` crescente; `max`, valore assoluto e confronti con la semantica esatta degli intervalli; ogni termine scritto `x·x` in §6 si valuta come quadrato (`[0, max(lo², hi²)]` se l'intervallo di `x` contiene 0, altrimenti `[min(lo², hi²), max(lo², hi²)]`), non come prodotto di due intervalli indipendenti.

Estremi razionali, oppure `long double` allargando ogni operazione di `(u + 2⁻⁶⁰)|·|` come la nota di `docs/evidence/M3b-protocollo.md` §1 versione 3: l'intervallo calcolato contiene quello razionale. Fatto (inclusione isotona, ADR-17.b §b.10): `I_M` contiene la metrica esatta dell'uscita dell'oracle, la metrica f64 dello strumento sull'uscita dell'oracle e la metrica f64 dello strumento su ogni uscita con campioni in `J`, quindi su quella del prodotto. La tolleranza è l'ampiezza di `I_M`; dipende solo dall'oracle e dalla fixture, mai dal valore del prodotto.

### 7.2 Criterio

E: la metrica dello strumento sull'uscita del prodotto sta in `I_M` (intervallo chiuso), per ogni metrica di §6 e ogni realizzazione del gate: 216 confronti sul gate (`bl` 72, `zp` 32, `gr` 104, `st` 8; script). Controllo della fase 1: la metrica dello strumento sull'uscita dell'oracle sta in `I_M`; se non sta, strumento, oracle o calcolo a intervalli sono difettosi e il run si ferma senza misura.

### 7.3 Condizioni ed esclusioni

- Denominatori: gli intervalli di `ŷ_G` (rapporti) e di `D` (bande) non contengono 0; `n`, `A`, `3` e `n · max_k |Δ_k|` sono costanti positive. Per `ŷ_G`: `ŷ_G ≥ μ_G − (195/64)(A_max + 1) > 0` (§3.3); per `D`: le bande non sono vuote (§3.4).
- `f50_θ`: `I_M` è l'inviluppo degli intervalli calcolati con ogni indice compatibile con gli intervalli `[lo_i, hi_i]` di `MTF_θ(f_i)`. L'indice `i` è compatibile se `lo_i < 0.5` e `hi_j ≥ 0.5` per ogni `j < i`; il caso «nessun indice» (`f50 = 0.5`) è compatibile se `hi_j ≥ 0.5` per ogni `j`. Con l'indice `i`, `q` sta in `[0, 1]` (con `MTF_{i−1} ≥ 0.5 > MTF_i` vale `0 ≤ MTF_{i−1} − 0.5 ≤ MTF_{i−1} − MTF_i`, numeratore e denominatore di `q` in §6, e l'arrotondamento monotono conserva le due disuguaglianze nei valori f64): il suo intervallo è quello del quoziente intersecato con `[0, 1]` se l'intervallo del denominatore esclude 0, altrimenti `[0, 1]`. L'inviluppo contiene il valore del prodotto, perché il suo indice è compatibile; `f50_θ` non ha quindi esclusioni.
- Un confronto il cui calcolo a intervalli non soddisfa le condizioni della regola I (ADR-09.b §b.3) esce prima della misura ed è contato nel record; il confronto P sullo stesso valore resta. Atteso: nessuna esclusione (ampiezze di `J` dell'ordine di `10⁻⁴` ADU su valori di migliaia).

### 7.4 Ordine di grandezza

Fatto, non soglia: `E_c`, `E_tot`, `E^∞_c` sono 1-lipschitziane in norma del massimo nei campioni, quindi la parte dell'ampiezza dovuta ai campioni è `≤ 2h ≤ 2⁻¹²` ADU; l'arrotondamento della formula aggiunge `O(n u)` in relativo (`n u ≤ 1.82 · 10⁻¹²` per `n ≤ 16384`, script). Le altre metriche hanno ampiezze dello stesso ordine relativo, calcolate dal test.

## 8. Tolleranza della catena di T-M3D-E2E-01

Oracle composto: valori esatti della calibrazione `C(q)` (oracle razionale di C-01.b, ADR-16.b §b.12) e debayer esatto `V(p, c) = Σ_d w(d) C(p + d)`. Il prodotto pubblica la CFA calibrata `X = fl_T(C_f64)` e poi il debayer di `X`. Composizione (fatto):

- calibrazione: `|X(q) − C(q)| ≤ τ_cal(q)`, con `τ_cal` di ADR-16.b §b.12 per la catena della scena (casi esatti 0; al più una sottrazione `γ_m |C|`; bound generale), più `h` di §5.2 calcolato sull'estremo superiore di `|C_f64|` (`|C|` più il bound) se f32; calcolato dall'oracle sugli ingressi esatti, mai dal valore del prodotto;
- campione misurato: `J_E2E = [C − τ_cal, C + τ_cal]`;
- campione interpolato: `J_E2E(p, c)` = intervallo della regola I di §5.2 sulla sequenza di C-03 §6.1 con ingressi gli intervalli `[C(q) − τ_cal(q), C(q) + τ_cal(q)]` al posto dei punti, più `h` se f32. Contiene `V` e il valore del prodotto; la sua ampiezza è al più `2 Σ_d |w(d)| τ_cal(p + d)` più la parte del kernel, con `Σ|w| ≤ 195/64` (`K-FS11`), `15/8` (`K-FS3`), `1` (`K-BIL`) (script);
- varianza e blocco: stessa composizione, con l'intervallo della varianza della calibrazione della regola I (ADR-17.b §b.10) al posto del punto in C-03 §6.2 e §6.3.

Criterio: ogni valore, varianza e blocco del prodotto sta nel proprio intervallo composto. Ricetta 000 (passthrough): `τ_cal = 0` e la tolleranza è quella del kernel.

## 9. Soglie P: riferimenti e margini

I sette punti di ADR-09.b §b.4, per ogni soglia di C-03 §9.3:

| Metrica (per indice) | Riferimento (fatto) | Margine (scelta di C-03) | Soglia | Fixture |
|---|---|---|---|---|
| `E_c`, `E^∞_c` (per canale), `E_RG`, `E_BG` | `M_BIL` (§10) su `bl` | 1 | `≤ M_BIL` | `bl`, 8 realizzazioni |
| `A_b`, `A^Y_b` (per banda) | `M_BIL` su `zp` | 1 | `≤ M_BIL` | `zp`, 4 |
| `f50_θ` (per direzione) | `M_BIL` su `gr` | 1 | `≥ M_BIL` | `gr`, 2 |
| `Z` | `M_BIL` su `st` | 1 | `≤ M_BIL` | `st`, 4 |
| `O` | `R_os = Si(π)/π − 1/2`, intervallo razionale `[0.089489872236084, 0.089489872236084]` (script, con `tools/check_demosaic_weights.py`) | `m_O = 1` | `≤ 89489872236083/10^15` | `st`, 4 |

1. Stimando, unità, dominio: C-03 §9.2; pixel interni con `M = 9` (§2.1), bande di §3.4, griglie di §3.5, linee di §3.6.
2. Classe P; riferimento e margine separati nella tabella.
3. Valore: il confronto è esatto fra due f64 dello stesso strumento (`M_nom ≤ M_BIL`, `≥` per `f50_θ`) e, per `O`, fra il valore f64 come razionale esatto e il razionale della soglia. Con `K-BIL` nominato ogni confronto su `M_BIL` è un'uguaglianza e `O = 0` (combinazione convessa di livelli interi, C-03 §4.5).
4. Fixture, generatore, verità: §3, §4; nessuna classe S.
5. Test e gate: T-M3D-MET-01 (D9), Gate M3.d. Confronti P per realizzazione: `bl` 8, `zp` 8, `gr` 4, `st` 2; per insieme 64 + 32 + 8 + 8 = 112. Ognuno deve valere.
6. Astensione: nessuna; esclusioni solo del confronto E secondo §7.3 (condizioni della regola I).
7. Costo: prenotazioni del pool entro il piano del job di ADR-06; il tempo non ha soglia (§16).

Contributi del budget P: come C-03 §9.3 (bias, conservazione del flusso, code, ringing, bordi, arrotondamento), con le metriche di questo protocollo.

## 10. `M_BIL`: definizione e procedura

Definizione (punto 82; C-03 §9.3 punto 3, §9.4 punto 7). Per ogni metrica di §6 con il suo indice (canale, banda, direzione) e per ogni realizzazione `k` di sviluppo e del gate, `M_BIL` è il valore f64 che lo strumento `tests/fixtures/syn_cfa_metrics.hpp` restituisce sull'uscita dell'oracle E di `K-BIL` (D2b) per quella realizzazione, con la verità `s̃` di D2a (§4). Il gate calcola la metrica del metodo nominato con lo stesso strumento e la stessa verità.

Procedura:

1. D3 scrive lo strumento con i controlli dell'harness (§11.1); lo strumento passa in review prima di ogni misura (`AGENTS.md`, ciclo, punto 6).
2. Primo passo di misura di D3, prima di calcolare un altro candidato: fase 1 (§1) su sviluppo e gate; uscita dell'oracle di `K-BIL` su ogni realizzazione dei due insiemi; controllo polifase di `K-BIL` (§11.1); `M_BIL` di ogni metrica e realizzazione.
3. Registrazione in `docs/evidence/M3d-confronto.md`, prima di ogni altro candidato: ogni valore come float esadecimale (formato `%a` di C, che rilegge lo stesso f64); l'elenco canonico, una riga `<insieme> <sotto-fixture> <k> <metrica> <indice> <valore %a>\n` per ogni metrica di §6, con il suo SHA-256. Ordine: insieme (`sviluppo`, `gate`), sotto-fixture (`bl`, `zp`, `gr`, `st`), `k`, poi le coppie di token, in quest'ordine: `bl`: `E R`, `E G`, `E B`, `Etot -`, `ERG -`, `EBG -`, `Einf R`, `Einf G`, `Einf B`; `zp`: `A 1` … `A 4`, `AY 1` … `AY 4`; `gr`: `MTF <θ>:<n>` per `θ` nell'ordine `0`, `90`, `45`, `135` e `n` crescente nella griglia, poi `f50 0`, `f50 90`, `f50 45`, `f50 135`; `st`: `O -`, `Z -`; SHA-256 di `tests/fixtures/syn_cfa_metrics.hpp`, `tests/fixtures/syn_cfa.hpp`, `tests/fixtures/syn_cfa_oracle.hpp`, `tests/fixtures/exact_rational.hpp`; SHA-256 della verità di sviluppo e del gate (§4.6); commit.
4. Da lì strumento e verità non cambiano. Una modifica dell'uno o dell'altra rifà `M_BIL` (sezione nuova del record) e il confronto di D3 sulle stesse realizzazioni di sviluppo; se D9 ha già valutato un criterio sul gate, la correzione è un protocollo nuovo con seed del gate nuovi (§15).
5. D9, fase 1: confronta gli SHA-256 dei quattro file e della verità del gate con il blocco del record di D3 (una modifica dello strumento su percorsi che `K-BIL` non usa, per esempio uscite negative o sovraelongazioni, non cambierebbe `M_BIL`), poi ricalcola `M_BIL` sul gate con lo strumento e lo confronta bit per bit con il record; una differenza ferma il run senza misura.

La soglia è fissata prima della misura perché è relativa a `K-BIL` per definizione; il numero di `M_BIL` non sta in questo protocollo.

## 11. Confronto di D3 e regola di scelta

### 11.1 Misure e controlli dell'harness

Solo realizzazioni di sviluppo per i candidati `K-FS3` e `K-FS11`; `K-BIL` su sviluppo e gate (§10). Uscita di ogni candidato: l'oracle E di D2b (esatta, §5.1). Metriche: lo strumento, §6.

Controllo polifase (controllo indipendente del valore, non definizione). Per ogni candidato e realizzazione l'harness calcola `ŷ_ref(p, c) = Σ_d w_{τ(p),c}(d) s_{χ(p+d)}(p + d)`, il kernel applicato alla scena e non al mosaico: per `bl` e `gr` in forma chiusa, `ŷ_ref = μ_c + Σ_j Re[G_{τ(p),c,j} e^{2πi (k_j·p + φ_j)}]` con la risposta per tipo di sito `G_{τ,c,j} = Σ_d w_{τ,c}(d) a_{χ_τ(d),j} e^{2πi k_j·d}` (`μ_c` esatto perché la tabella riproduce i campi costanti colorati, C-03 §4.6); per `zp` come somma diretta sulla verità; per `st` in aritmetica razionale (verità esatta). Criterio: per ogni metrica con soglia, per `E_tot` (il criterio della scelta) e per `MTF_θ(f_i)` di ogni punto della griglia al posto di `f50_θ`, la metrica dello strumento sull'uscita dell'oracle sta nell'intervallo della stessa formula valutata come in §7.1 con campioni `[ŷ_ref,lo − e(p, c), ŷ_ref,hi + e(p, c)]`, dove `[ŷ_ref,lo, ŷ_ref,hi]` è l'intervallo della regola I del calcolo di `ŷ_ref` (funzioni trigonometriche con `β_trig` o `β_c`, verità con `β_s`) e `e(p, c) = Σ_d |w_{τ(p),c}(d)| · (δ + β_s)`, con `δ = max_q |x(q) − s̃(q)|` calcolato esattamente sul mosaico realizzato (`δ ≤ 2⁻¹³`, §3.9). Un controllo che fallisce è un difetto di oracle, strumento o harness: D3 non usa nessuna metrica dei candidati finché il controllo non passa per tutti, e una correzione che tocca oracle, strumento o verità rifà `M_BIL` (§10 punto 4). Portata dichiarata: per `bl` e `gr` il controllo confronta la tabella dell'oracle con una risposta calcolata per altra via; per `st` (livelli esatti, `δ = β_s = 0`) `ŷ_ref` coincide per costruzione con l'uscita dell'oracle, e per `zp` ne differisce solo per l'arrotondamento f32 dei campioni: lì il controllo verifica l'indicizzazione dell'oracle (pixel, tipo di sito, canale), non la tabella.

### 11.2 Regola di scelta (C-03 §4.5)

1. **Ammissibilità.** Un candidato è ammissibile se ogni confronto P di §9 vale su ogni realizzazione di sviluppo (112 confronti). `K-BIL` è ammissibile per costruzione.
2. **Scelta.** Fra gli ammissibili, il minimo della media di `E_tot` sulle 8 realizzazioni di `bl`: media e confronto in aritmetica razionale esatta sui valori f64 dello strumento.
3. **Parità**: uguaglianza esatta delle medie razionali di `E_tot` (lettura di «uguaglianza esatta dei valori di `E_tot`» di C-03 §4.5, che la scelta confronta come medie); poi raggio `r` minore; poi `max_{τ,c} Σ_d w²` minore sui soli piani interpolati (C-03 §6.2: 1/2, 137/256, 49357/65536 per `K-BIL`, `K-FS3`, `K-FS11`; sui piani misurati vale 1 per tutti); poi l'ordine `K-BIL`, `K-FS3`, `K-FS11` di C-03 §4.1. Con i tre candidati attuali i raggi (1, 2, 6) sono diversi, quindi i passi dopo `r` non sono raggiungibili.
4. **Nessun ammissibile.** D3 si ferma con lo stop dichiarato nel record («nessun candidato ammissibile», con i confronti falliti), non nomina un metodo e non emenda C-03; nessuna scelta di ripiego, nessuna soglia rivista. Poiché `K-BIL` è ammissibile per costruzione, l'esito indica un difetto di oracle, strumento o contratto: è un'assunzione fallita e decide il coordinatore (`AGENTS.md`, «Fallback»).

L'emendamento di C-03 nomina un solo metodo e fissa `method`, `method_version`, `measured_preserved`, `r`, tabella dei pesi e soglie del gate (C-03 §4.5). Un metodo che fallisce il gate non si sostituisce con un altro candidato senza riaprire C-03 con review (ADR-09.b §b.1).

## 12. Gate (D9)

T-M3D-MET-01 sulle sole realizzazioni del gate, con il metodo nominato: fase 1 di §1 (con `M_BIL` bit-identico, §10 punto 5); fase 2: uscita del prodotto, criterio E di §7.2 per ogni metrica di §6 e realizzazione (216 confronti), criterio P di §9 sulla metrica dell'oracle (112 confronti). PASS se ogni confronto E non escluso e ogni confronto P vale.

## 13. Fixture con estrazioni nei test E e B

Cambiare seed o casi esclusi dopo un esito è un allentamento (ADR-09.b §b.3), quindi i seed si fissano qui. Stesso generatore e stessa mappatura di §3.1. Dimensioni, posizioni e parametri si fissano nel codice della fixture (D2a), committato prima del primo record del test. Un test che non estrae nulla non usa il seed e il record lo dichiara.

| Fixture o test | Uso | Seed |
|---|---|---|
| `ker` (T-M3D-KER-01, T-M3D-VAR-01, T-M3D-ROW-01, T-M3C-VAR-05 parte del debayer) | valori non diadici, negativi, varianze distinte per pixel | 202611114041 |
| `msk` (T-M3D-MSK-01, T-M3D-PAT-01) | posizioni di pixel invalidi e saturi, se estratte | 202611114042 |
| catena di T-M3D-E2E-01 | valori della scena calibrata, se estratti | 202611114043 |

Senza componente stocastica: T-M3D-ADM-01, JOB-01, MEM-01, BLK-01, REP-01, FBK-01, XT-01. T-M3D-REAL-01 è di classe R senza verità e non ha seed.

## 14. Contenuto dei record

- **D3** (`docs/evidence/M3d-confronto.md`): commit e SHA-256 di questo protocollo; il blocco di `M_BIL` di §10 punto 3; esito della fase 1 (impronte, intervalli dei campioni, esattezza, precisione del `long double`, `std::mt19937_64`); esito del controllo polifase per candidato, con il massimo della distanza relativa dagli estremi; metriche di ogni candidato su ogni realizzazione di sviluppo (`%a`); matrice di ammissibilità per confronto; medie di `E_tot` (razionali) e passi della scelta, parità comprese; propagazione della verità per confronto (§4.5); esclusioni («nessuna» se nessuna); toolchain; tempo, senza soglia.
- **D9** (`docs/evidence/M3d-D9.md`): commit del protocollo, dell'emendamento di C-03, del codice di fixture, oracle e strumento, del passaggio al gate; esito della fase 1 con gli SHA-256 uguali al record di D3 e `M_BIL` bit-identico; per ogni metrica di §6 (comprese `E_tot` e `MTF_θ(f_i)`) e realizzazione: metrica dell'oracle e del prodotto (`%a`), estremi di `I_M`, ampiezza, inclusione, confronto P; confronti E esclusi con il motivo; run senza verdetto con il motivo, oppure «nessuno»; PASS o FAIL per criterio.
- **D10** (`docs/evidence/M3d-D10.md`): per ricetta, massimo su campioni, varianze e blocchi di `|valore − centro| / semiampiezza` dell'intervallo composto di §8 (≤ 1).
- **Gate** (`docs/evidence/M3-d.md`): i record sopra, con il ricontrollo dei brevetti del metodo nominato (C-03 §9.7).

## 15. Emendamenti

- Una versione nuova è ammessa solo prima del primo calcolo di una metrica di un qualunque candidato, `M_BIL` compreso, su qualunque realizzazione (sviluppo, gate, `tempo` o qualunque altro seed): data, motivo, SHA-256 della versione precedente e la dichiarazione che nessun record di misura è stato registrato con quella; la decisione del coordinatore si registra in `docs/decisions/M3d-lacune.md`.
- Dopo quel calcolo il protocollo non si modifica, anche se il calcolo non è ancora registrato. Una correzione necessaria è un protocollo nuovo, con seed nuovi per le fixture toccate, quindi realizzazioni nuove; i record precedenti restano. Cambiare seed, `K_r`, fixture, formule, dominio o casi esclusi dopo un esito è un allentamento (ADR-09.b §b.3).
- Una soglia si stringe solo con una revisione di C-03, verificata su realizzazioni nuove (ADR-09.b §b.3).

## 16. Costo e punti da derivare prima della misura

Per insieme e realizzazione: `bl` 21 316 pixel; `zp` 44 100; `gr` 54 (sviluppo) o 48 (gate) immagini da 6 724; `st` 15 immagini da 6 724. Pixel per insieme, con i `K_r` di §2: 1 476 560 (sviluppo), 1 395 872 (gate). Termini dell'oracle, al più (somma di `|S(τ, c)|` sui piani interpolati, per tutti i pixel; script): sviluppo `8.86 · 10⁶`, `4.72 · 10⁷`, `2.75 · 10⁸` per `K-BIL`, `K-FS3`, `K-FS11`; gate `8.38 · 10⁶`, `4.47 · 10⁷`, `2.60 · 10⁸`. Il tempo non ha soglia. D3 e D9 lo misurano sull'insieme `tempo` (seed di §2, disgiunti da sviluppo e gate; elenchi e impronte in §3.7): il run del tempo genera le fixture e calcola le uscite (oracle in D3, oracle e prodotto in D9) senza calcolare né stampare alcuna metrica, e da lì si fissa il `TIMEOUT` ctest prima del record; nel run del record il `TIMEOUT` non si alza (un timeout è un run senza verdetto). I test hanno etichetta `slow` ed esecuzione seriale.

| Punto | Unità | Regola |
|---|---|---|
| SHA-256 dello strumento, del generatore, dell'oracle e della verità | D3 | §10 punto 3, nel record, prima di ogni altro candidato |
| `M_BIL` | D3 | §10 |
| maggiorazioni relative della verità per `A_b`, `A^Y_b`, `f50_θ` | D3 | §4.5, per realizzazione |
| dimensioni e posizioni delle fixture di §13 | D2a | nel codice della fixture, committato prima del primo record |
| `TIMEOUT` dei test delle metriche | D3, D9 | dal run sull'insieme `tempo`, senza metriche, prima del record |
