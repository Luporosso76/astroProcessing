# Lacune di M3.h: domande aperte per il coordinatore

Stato: **DECISE**: L1-L15, L18, L19 dal coordinatore (punto 77 di `docs/decisions/M3-interfacce.md`), L16, L17 e L20 prima (punti 65 d, 53 e 51 b); l'esito sta in fondo a ogni lacuna. L21, nata nella scrittura di C-07 (H0), decisa dal coordinatore al punto 100 (a), con le precisazioni del punto 100 sulle altre lacune. Le scelte che H0 ha fatto dove il punto 77 lascia margine sono in «Scelte di H0». Nessuna richiede l'utente: non toccano GUI, licenze, costi o credenziali.

Fonti dei fatti: `ASTRO_POSTPROCESSING_PLAN_v2.2.1.md` (§7.3, §8.8, §8.12-§8.13, §10.8 C-07, §11.6, appendice D); `docs/contracts/ADR-17-varianza.md`, `ADR-03-pixel-maschere.md`, `ADR-09-algoritmi.md`, `C-02-master.md`, `BASE-confini.md`, `ADR-06-budget-scheduler.md`; `docs/datasets/PUB-REG-01.md`; piano di M3.c in `.claude/worktrees/m3c-c0c/plans/M3c.md` (sola lettura); codice del checkout principale sul commit `2f4d34e` (`src/core/master.cpp`, `master_kappa.hpp`, `image.hpp`, `operations.cpp`, `job.hpp`). Ricerca di C-07: nessun file in `docs/contracts/`; le sole occorrenze normative fuori dal piano sono ADR-09.b righe 21, 40, 125 e ADR-17.b righe 113, 243, 262, 301, 376, 405, 408.

Blocco di H0: tutte le lacune il cui esito entra nel testo di C-07 o negli emendamenti di ADR-03.b, ADR-06, ADR-17.b, cioè L1, L2, L3, L4, L5, L6, L7, L8, L9, L10, L11, L13. Restano dopo H0: L12 (prima di H12), L14 (prima di H4a), L15 (prima di H9). L18 e L19 (misure di C-04 sulla pila, deciso dal coordinatore, punto 23 di `docs/decisions/M3-interfacce.md`) bloccano H0s, l'emendamento di C-04; L16, L17 e L20 sono decise (punti 65 d, 53 e 51 b).

---

## L1. Varianza, righe, `Neff` e pesi di mediana e winsorized nella pila

**Domanda.** Mediana e winsorized entrano nei metodi P0 della pila? Se sì, con quale piano di varianza, quali righe esposte a valle, quale `Neff` e quale trattamento dei pesi per frame?

**Blocca.** la ricetta di I1b di M3.i, J6a di M3.j e i consumatori per riferimento di M3.l, M3.m, M3.n, M3.o, M3.q (pila con `median` o `winsorized` senza righe, `var.marginal_input`). Da decidere prima di H0 e quindi prima di I1b e J6a.

**Fatti.**
- ADR-09.b riga h (riga 40): «Metodi e proposta a priori secondo `N` come C-02.b. Varianza di ADR-17.b §b.6». La proposta di C-02.b §b.4 (riga 336) mette `median` per `n = 3…1024`; sopra 1024 propone `mean`.
- §10.8 C-07 campo 4 (piano master riga 1462) elenca «media, media pesata, mediana, sigma clipping, winsorized»; ADR-09.b riga 21: più metodi stanno nella stessa formulazione P0 solo se il campo 4 li elenca, e C-07 li elenca. Winsorized ha dominio `2g + 1 … 1024` in C-02.b (`C-02-master.md` riga 276) e `κ_T(n, g)` in `robust_kappa` (`master_kappa.hpp:23`: winsorized con `g ≥ 1` e `2g + 1 ≤ n ≤ 1024`; median con `g = 0` e `2 ≤ n ≤ 1024`; fuori dominio `master.variance_domain`). Per `m = 1` la mediana è il campione stesso (`κ = 1` esatto); `robust_kappa` non copre `m = 1`.
- Mediana e winsorized sono funzioni d'ordine dei campioni: non usano pesi per frame. C-02.b non ha una mediana pesata e `robust_kappa` non dà la sua `κ`.
- §7.3 (riga 702): conteggio, coverage, somma dei pesi e `Neff` sono grandezze distinte. ADR-09.b riga h (riga 40) dà come regola normativa `Neff = (Σ w)² / Σ w²`; con i pesi uniformi `w_i = 1` sugli `m` campioni validi del pixel la formula dà `Neff = m`, cioè il conteggio. L'efficienza della mediana è un'altra grandezza: il numero di campioni iid la cui media ha la stessa varianza della mediana vale `1/κ(m)` (`1/κ(3) ≈ 2,23`, circa `2m/π` per `m` grande).
- ADR-17.b §b.4 e §b.8: i consumatori «per riferimento» (apertura, fondo, rumore per scala) pullbackano le righe della pila e usano le covarianze FRA pixel `Cov(y_p, y_q)`, non solo la varianza per pixel; un operatore che richiede il riferimento e non lo ha si ferma prima di ogni calcolo con `unsupported`, `var.marginal_input` (riga 308). Se piano e righe venissero da due definizioni diverse, lo stesso pixel avrebbe due varianze.
- ADR-17.b §b.6 (righe 260-281) dà la varianza solo «a pesi fissati»; rejection e pesi stimati dai dati «usano righe a pesi congelati». Per la mediana le righe congelate mettono peso 1 sul campione centrale (o 1/2 su due): sotto `iid_gaussian` la varianza vera è `κ_med(n) σ²` (C-02.b §b.6; `κ_med(3) = 1 − √3/π ≈ 0,449`, circa `π/(2n)` per `n` grande), mentre le righe congelate danno `σ²` (o `σ²/2`): una sovrastima che cresce con `n` (circa `2n/π`).
- Nei master (C-02.b §b.6) il piano della mediana è `κ s²`, stimato dalla dispersione e «non distorto solo sotto le ipotesi» (`iid_gaussian`, `continuous_samples`). Nella pila la varianza è propagata dagli ingressi, non stimata dalla dispersione (ADR-17.b §b.6), e deve contenere il termine dei master comuni.
- Un rumore additivo comune a tutti i frame nello stesso pixel (master senza registrazione) passa intero nella mediana: `median(x_i + c) = median(x_i) + c`. Con la registrazione i campioni leggono il master in posizioni diverse: al primo ordine (rappresentazione di Bahadur, `m` grande), dato il rumore dei master `d_i` sui campioni, la mediana si sposta in media di `Σ d_i / m`, cioè il termine dei master della media a pesi uguali.
- Covarianze fra pixel della mediana (derivazione, conto eseguito con `python3 -S`). Per `m` coppie iid gaussiane di varianza `σ²` e correlazione `r` dentro il frame (resampling, debayer), la rappresentazione di Bahadur con `P(X ≤ 0, Y ≤ 0) = 1/4 + arcsin(r)/(2π)` e `f(0)² = 1/(2πσ²)` dà la covarianza asintotica delle due mediane `σ²·arcsin(r)/m` (con `r = 1` torna `(π/2)σ²/m`). Righe equivalenti `b_i = √(κ(m)/m)` su ogni campione (la variante B1 della stesura precedente) danno invece `κ(m)·r·σ² ≈ (π/2m)·r·σ²`. Per un funzionale a somma nulla (rumore per scala, residui sul fondo, fit con fondo) `Var(y_p − y_q)` vale `(π/m)(1 − r)σ²` con le righe contro `(π − 2 arcsin r)σ²/m` vera: −25 % con `r = 0,5`, −51 % con `r = 0,8`, +12,5 % con `r = −0,5`. Le righe equivalenti non sono conservative e sbagliano proprio i funzionali che misurano il rumore.
- Nessun multiplo delle covarianze delle righe maggiora quelle vere: per una sola coppia di pixel `α R − arcsin∘R ⪰ 0` richiede `α ≥ arccos(r)/(1 − r)` (2,09 con `r = 0,5`; 4,51 con `r = 0,9`; 14,2 con `r = 0,99`), illimitato per `r → 1`. Un modello di covarianza dimostrabilmente conservativo per ogni funzionale lineare (maggiorante di Loewner della covarianza vera della mediana) con `m` finito, varianze diverse fra frame e termine dei master con registrazione non lo so derivare: la stessa formula `arcsin` vale solo asintoticamente, sotto gaussianità e varianze uguali.
- F-STK-01 (riga 1866) chiede «almeno un metodo robusto per rejection»: `mean` + `sigma_clip` lo soddisfa da solo. §10.8 campo 4 cita la mediana per `N = 3` («robusta ma non prova l'outlier»).
- `sigma_clip` con `κ = 3` è inerte fino a `n = 10` (Samuelson, C-02.b §b.1; `require_sigma_clip_not_inert` in `master.cpp:264`): senza mediana, con `N` fra 3 e 10 nessun metodo P0 toglie un cosmico.

**Opzioni.** Valgono per mediana e winsorized (con `κ_T(m, g)` al posto di `κ_med(m)`).
- A. Righe congelate (`fixed_weight_approximation`): peso 1 sul campione centrale (o 1/2 su due). Coerente con il testo attuale di ADR-17.b; piano sbagliato di un fattore che cresce con `n` (circa `2n/π`). Esclusa: numero sbagliato dall'aspetto giusto.
- B. Piano `κ(m) · v̄_ind(p) + V_M(p)` e **nessuna riga** per mediana e winsorized: `m` campioni validi nel pixel, `v̄_ind` media delle varianze dei termini indipendenti dei campioni, `V_M` termine dei master della media a pesi uguali sui campioni validi (esatto per un rumore comune senza registrazione, primo ordine con la registrazione). Ipotesi dichiarate in C-07 e nel report: `iid_gaussian` (con varianze diverse fra i campioni del pixel `v̄_ind` è un'approssimazione), `continuous_samples`, `m` nel dominio di `κ`; `measure` con `variance.fixed_weight_approximation`; caratterizzazione Monte Carlo (classe C, T-M3H-BIAS-01). Nessuna riga esposta (O3 assente per questi metodi): ogni consumatore per riferimento (ADR-17.b §b.8, «somma o media su più pixel con incertezza dichiarata»; misure di C-04 sulla pila di H7c, H7d, H9s) si ferma prima di ogni calcolo con lo stop già previsto, `unsupported`, `var.marginal_input` (riga 308), con il metodo della pila nel contesto. `mean`, `weighted_mean` e `mean` + `sigma_clip` (selezione congelata, `variance.fixed_weight_approximation`) espongono le righe e il loro piano è il pullback di quelle righe.
- B1. B con righe equivalenti `b_i = √(κ(m)/m)` esposte e piano definito come loro pullback: covarianze fra pixel sbagliate e non conservative (fatti sopra: −25 % e −51 % sui funzionali a somma nulla con `r = 0,5` e `0,8`). Esclusa.
- (Piano di B con righe congelate di A esposte: due varianze per lo stesso pixel, esclusa.)
- C. Nessun piano di varianza (`variance` assente). Ogni consumatore che richiede la varianza si ferma, anche quelli per pixel.
- D. Mediana e winsorized fuori da P0 per la pila (restano nei master): metodo robusto P0 = `mean` + `sigma_clip`; proposta a priori senza mediana (`N = 1` `single`, `N ≥ 2` `mean`). Richiede di emendare ADR-09.b riga h («come C-02.b» non vale per la mediana) e lascia i cosmici nelle pile con `N ≤ 10`.
- E. B con righe sostituite da un modello di covarianza dimostrabilmente conservativo per ogni funzionale lineare. Non derivato (fatto sopra: nessun multiplo delle righe basta, e il caso generale non ha una derivazione); resta un'opzione solo se il contratto C-07 ne porta una derivazione dimostrata, altrimenti non esiste.

Domande collegate, da decidere con B:
- `κ(1) = 1` per definizione nel contratto (la mediana di un campione è il campione); `κ(m)` di `robust_kappa` per `2 ≤ m ≤ 1024`; `N > 1024` con mediana o winsorized fuori dominio (stop tipizzato di C-07; la proposta a priori sopra 1024 dà `mean`, come C-02.b). Test sul confine in T-M3H-C07-02.
- `Neff` per pixel: la regola normativa di ADR-09.b riga h resta invariata; con i pesi uniformi obbligatori dà `Neff = m`. L'efficienza della mediana si riporta come grandezza separata con un nome proprio, `order_equivalent_samples = 1/κ(m)` (nome proposto), nel report di H8 (mediana, minimo e massimo sui pixel validi; per pixel si ricava dal piano del conteggio di L7 e dalla tabella di `κ` del report). Nessun emendamento di ADR-09.b serve.
- Pesi per frame: (i) mediana e winsorized solo con pesi uniformi; una ricetta con pesi non uniformi → stop tipizzato (nessun peso ignorato in silenzio); (ii) mediana pesata, che è un altro stimatore senza `κ` in C-02.b né in `robust_kappa`: non P0 senza una derivazione e un contratto.

**Raccomandazione: B (piano `κ`, nessuna riga per mediana e winsorized), `Neff = m` dalla formula di ADR-09.b, `1/κ(m)` come grandezza separata, pesi uniformi obbligatori. Da decidere prima dell'unità del contratto (H0).** È la sola via che non produce mai un numero sbagliato dall'aspetto giusto: il piano per pixel porta le sue ipotesi dichiarate e la sua misura Monte Carlo; dove servirebbero covarianze fra pixel, che per la mediana non sappiamo dare né esatte né maggiorate, il consumatore si ferma con lo stop che ADR-17.b §b.8 già prescrive. Cambia la raccomandazione della stesura precedente (B1, `Neff = 1/κ(m)`), smentita dai due fatti sulle covarianze e da ADR-09.b riga h.
Conseguenza per l'utente: su una pila con mediana o winsorized restano valore, piano di varianza per pixel, conteggio, `Neff`, coverage e il VALORE del fondo di E5 (offerto su ogni immagine lineare, decisione 29). Si fermano con `var.marginal_input`, e il motivo nomina il metodo della pila: la riduzione del rumore per riferimento (M3.l; rumore per scala e G-NOISE-NL di M3.k), l'incertezza del fondo, G-NOISE-L sulla pila e tutte le misure stellari della pila (job `stack.stars`: lista di stelle, PSF, G-PSF), quindi anche la maschera stellare di M3.j sulla pila (decisione 29), la riduzione stellare di M3.n e la deconvoluzione di M3.o. Per quei passi l'utente impila con `mean` + `sigma_clip` (rejection possibile da `N = 11` con `κ = 3`), `mean` o `weighted_mean`; con `N` fra 3 e 10 la mediana resta il solo metodo che toglie un cosmico, al prezzo di una pila che serve solo ai consumatori per pixel. Costo: emendamento di ADR-17.b §b.6 in H0 (piano della mediana e del winsorized, assenza delle righe), stop verificato in T-M3H-MSR-01 e T-M3H-SBG-01, caratterizzazione del piano in T-M3H-BIAS-01. D resta l'alternativa se il coordinatore non vuole un metodo P0 la cui uscita non serve ai consumatori per riferimento.

**Esito: DECISA: B**, coordinatore, punto 77 di `docs/decisions/M3-interfacce.md`. Piano `κ(m)·v̄_ind + V_M`, nessuna riga per `median` e `winsorized`, `Neff = m` dalla formula di ADR-09.b riga h (invariata), `order_equivalent_samples = 1/κ(m)` come grandezza separata, pesi uniformi obbligatori (in C-07 i pesi sono ammessi solo con `weighted_mean`), `κ(1) = 1`, `N > 1024` fuori dominio. Proposta a priori nella forma e nella tabella di C-02.b; quando indica `median` il motivo dichiara che la pila non avrà righe e che i consumatori per riferimento si fermeranno con `var.marginal_input`. La catena di PUB-REG-01 (H11, O8) dichiara `mean` + `sigma_clip`. Il report conta i pixel con mediana su `m ≤ 2`. Testo in C-07 §2.3, §2.4, §6.3, §6.5, §6.7 e ADR-17.b §b.6 («Metodi d'ordine»). Rettifica del punto 100 (c): con la registrazione la parte del master propria di ogni frame entra in `v̄_ind` (moltiplicata per `κ(m)`) e `V_M` è la sola parte incrociata; il fatto «`V_M` al primo ordine con la registrazione» scritto sopra vale solo per un master letto da tutti i frame nella stessa posizione. Blocco fra canali: L21 = D.

---

## L2. Rejection insieme ai pesi e a frame di rumore diverso

**Domanda.** Come si combinano `sigma_clip` e i pesi per frame? Su quale scala si decide il rifiuto?

**Fatti.**
- C-02.b §b.1 (master): `sigma_clip` solo con `mean` non pesata; `μ` e `s` dai campioni tenuti, soglie strette, controllo di inerzia di Samuelson esatto. Il codice è `clip_value` (`master.cpp:1337`).
- Nella pila i frame hanno varianze diverse (piani di varianza per frame) e pesi propri (F-STK-03). ADR-09.b riga h: pesi fissati prima della combinazione.
- ADR-17.b §b.6: rejection con righe a pesi congelati.

**Opzioni.**
- A. Selezione identica a C-02.b (`μ`, `s` non pesati sui campioni del pixel), poi media pesata dell'insieme tenuto con i pesi del frame; varianza di §b.6 sull'insieme tenuto, congelata. Riusa la procedura e il controllo di Samuelson già verificati.
- B. Selezione su residui normalizzati `(x_i − μ_w)/sqrt(v_i(p))` con `μ_w` pesata e `v_i` dal piano di varianza: più adatta a frame di rumore diverso, ma inerzia, soglie e potenza vanno derivate da capo, e il piano di varianza è marginale e stimato (plug-in).
- C. `sigma_clip` solo con pesi uguali (vietato con `weighted_mean`).

**Raccomandazione: A.** Riuso del codice e delle prove di M3.b; la differenza di rumore fra frame entra nei pesi, non nella soglia. Il limite (soglia unica con frame eteroschedastici) va nel campo 3 di C-07 e si caratterizza in H10. B resta candidata per F-STK-04 (P1, M6.f).

**Esito: DECISA: A**, coordinatore, punto 77 di `docs/decisions/M3-interfacce.md`. Testo in C-07 §1 e §6.1.

---

## L3. Campioni persi in un pixel e divieto di cambio di metodo

**Domanda.** Che cosa fa la pila in un pixel dove il numero di campioni validi `m` è minore di `N` (bordi della registrazione, bad pixel map, saturazione, `support_incomplete` del resampling)?

**Fatti.**
- F-STK-01 (riga 1866): «Una perdita di campioni dopo la selezione non autorizza il cambio di metodo». F-STK-02 (riga 1867) chiede il conteggio dei campioni per pixel: la variabilità di `m` è attesa.
- C-02.b §b.7 (master): un campione invalido rende invalido il pixel; `sigma_clip` sotto `clip_min_kept` → `support_incomplete`. Nella pila la prima regola invaliderebbe ogni pixel toccato da un cosmico marcato o da un bordo in un solo frame.
- ADR-03.b §b.6: `support_incomplete` = «vicini validi insufficienti secondo la regola dichiarata dall'operatore».
- La mediana ha dominio `3…1024` in C-02.b (`robust_kappa` copre `2…1024`, L1); winsorized `2g + 1 … 1024`; `sigma_clip` non rifiuta nulla quando `(m − 1)² ≤ κ² m` (C-02.b §b.1): con `κ = 3` nessun rifiuto è possibile fino a `m = 10`, il primo `m` non inerte è 11.
- Con `clip_min_kept` (≥ 2) come minimo per pixel, un pixel di bordo con `m` fra `clip_min_kept` e 10 è valido, viene da una pila dichiarata «con rejection», e la rejection lì non poteva avvenire. Un conteggio globale nel report non dice quali pixel.
- I bit di invalidità significano invalidità (ADR-03.a righe 46-49: un pixel con un bit acceso ha campione e varianza NaN): un bit «rejection inerte» renderebbe invalido un pixel il cui valore è una media valida di `m` campioni. Aggiungere un bit è anche un confine condiviso (`bit_names`, `reserved_mask`, report dei master e della calibrazione).

**Opzioni.**
- A. Parametro `min_samples_per_pixel` nella ricetta, maggiore o uguale al minimo del metodo (`single` 1, `mean` e `weighted_mean` 1, `median` 1 o 3 secondo L1, `winsorized` `2g + 1`, `sigma_clip` `clip_min_kept`). Sotto il minimo: `support_incomplete`, campione e varianza NaN. Sopra: stesso metodo con `m` campioni (mediana con `κ(m)`; `sigma_clip` che con `m` piccolo non può rifiutare resta lo stesso metodo). Inerzia segnalata solo da un conteggio globale nel report. Nessun default: il parametro è obbligatorio.
- A2. Minimo per pixel = dominio non inerte del metodo: per `sigma_clip` il minimo `m` con `(m − 1)² > κ² m` (11 con `κ = 3`), per gli altri come A. Nessun pixel valido senza rejection possibile; costo: bordi e zone toccate dalla bad pixel map invalidi su larghe aree con `N` poco sopra 11.
- A3. A più marcatura per pixel senza bit: due piani per ruolo (L7), campioni validi prima della rejection e campioni tenuti; con `κ` nel report ogni consumatore ricava per pixel se la rejection era possibile (`(m − 1)² > κ² m`). Report con il numero di pixel inerti. Il pixel resta valido, l'informazione è leggibile pixel per pixel.
- A4. A più un bit di invalidità dedicato: incoerente con il significato dei bit (fatto sopra) e confine condiviso; equivale ad A2 sui pixel marcati.
- B. Pixel invalido appena manca un frame selezionato (`m < N`): nessuna ambiguità, ma bordi ampi invalidi e la bad pixel map di un solo frame invalida il pixel della pila.
- C. Metodo diverso per pixel secondo `m` (per esempio `mean` dove la mediana non ha dominio): è un cambio di metodo, vietato (F-STK-01, NC-21).

**Raccomandazione: A3** (cambiata rispetto alla prima stesura, che raccomandava A). A lascia pixel validi da una pila «con rejection» in cui la rejection non poteva avvenire, segnalati solo da un conteggio globale; A3 rende l'inerzia leggibile per pixel senza invalidare valori validi e senza toccare i bit della base. A2 resta l'alternativa se il coordinatore vuole che nessun pixel valido di una pila con rejection sia privo di rejection possibile. Il parametro obbligatorio evita un default che decide per l'utente.

**Esito: DECISA: A3**, coordinatore, punto 77 di `docs/decisions/M3-interfacce.md`. Regola d'inerzia per pixel con i due `κ` di C-02.b; `min_samples_per_pixel` obbligatorio e libero in `[n_min, N]` (con 11 e `κ = 3` si ottiene A2). Testo in C-07 §2.3, §7.1.

---

## L4. Frame perso dopo la selezione

**Domanda.** Quali eventi contano come «frame perso dopo la selezione», e con quale codice ci si ferma? Prima di H0: il codice e l'elenco degli eventi entrano in C-07 campo 10.

**Fatti.**
- `plans/M3.md` riga 82: «frame perso dopo la selezione → stop, nessun cambio di metodo». F-STK-01: nessun cambio di metodo.
- BASE-confini §2.5 (OB-11): ingresso assente o cambiato dopo la verifica → stop del confine (`input.missing`, `input.digest_mismatch`), già coperto dalla suite (T-M3BASE-11).
- Altri eventi non coperti dal confine: nodo di resampling o di scoring di un frame non più valido nello store; frame interamente invalido sulla griglia (nessun campione valido); peso non calcolabile (varianza assente, metrica PSF assente).

**Opzioni.**
- A. Ogni evento ferma il job prima della combinazione con un codice proprio (proposta `stack.frame_lost`, motivo e digest nel contesto); nessuna pila con `N − 1` frame. Una nuova selezione è un nodo nuovo scelto dall'utente o dall'analisi, mai automatico.
- B. Frame interamente invalido ammesso con peso nullo e avviso: la pila userebbe `N − 1` frame con il metodo scelto per `N`, che per `N = 3 → 2` cambia il regime della rejection.

**Raccomandazione: A.** È il testo del piano; B è un cambio di regime non dichiarato prima.

**Esito: DECISA: A**, coordinatore, punto 77 di `docs/decisions/M3-interfacce.md`. `input.missing` e `input.digest_mismatch` restano i codici di BASE §2.5; `stack.frame_lost` copre solo gli eventi fuori da BASE, con il motivo nel contesto. Testo in C-07 §10.1, §10.2.

---

## L5. Peso per frame da qualità e rumore

**Domanda.** Quale formula ha il peso, chi lo calcola, e come si impedisce il doppio conteggio del rumore?

**Fatti.**
- F-STK-03 (riga 1868): «peso per frame basato su qualità e rumore, con lo stesso stimando e senza doppio conteggio del rumore».
- §8.8 (righe 1082-1084): pesi a varianza minima `∝ 1/v`; «se il fattore di qualità contiene già il rumore, moltiplicarlo per l'inverso della varianza conta due volte lo stesso rumore»; un fattore non rumoroso (FWHM, trailing, copertura) si combina se il modello dichiara l'indipendenza; «non esiste una formula universale»; PSF diverse possono dare stimandi diversi.
- ADR-09.b riga h: pesi fissati prima della combinazione; pesi stimati dai dati → varianza a pesi congelati con `variance.fixed_weight_approximation`.
- Il piano di varianza dei light viene dal modello di rumore della calibrazione con valori osservati (plug-in, ADR-17.a): un peso ricavato da esso dipende debolmente dai dati.
- F-STK-03 `requires_all F-REG-01` (riga 3764): la qualità viene dallo scoring di M3.e (FWHM, HFD, eccentricità, SNR).
- C-02.b (master): solo pesi dichiarati per frame (L5 di M3.b), nessun peso stimato.

**Opzioni.**
- A. Solo rumore: `w_i = 1/σ̂_i²`, `σ̂_i²` mediana del piano di varianza del frame sull'impronta comune valida. Non soddisfa «qualità e rumore».
- B. `w_i = q_i / σ̂_i²`, con `q_i` funzione delle sole metriche PSF di M3.e (FWHM, eccentricità), dichiarate indipendenti dal rumore; SNR e metriche che contengono il rumore vietate in `q_i` (stop della ricetta). La forma di `q_i` la deriva C-07 (campo 5, con fonte da leggere per NC-15) per uno stimando dichiarato (intensità sulla griglia con PSF non omogeneizzata, per esempio guadagno di SNR per sorgenti puntiformi limitate dal fondo). Varianza a pesi congelati con `variance.fixed_weight_approximation`, perché `σ̂_i` e `q_i` vengono dai dati.
- C. Pesi dichiarati dall'utente per frame (come C-02.b L5), legati al digest: varianza esatta a pesi fissati; nessun controllo sul contenuto del peso oltre la dichiarazione.
- D. B come peso del prodotto e C come scelta esperta, distinti nella ricetta e nel report.

**Raccomandazione: D.** B soddisfa F-STK-03 con una regola verificabile contro il doppio conteggio (lista chiusa di metriche ammesse in `q_i`); C copre la scelta esperta con varianza esatta. Il report dichiara quale dei due e le costanti.

**Esito: DECISA: D**, coordinatore, punto 77 di `docs/decisions/M3-interfacce.md`, con correzioni: `σ̂²` dal piano di varianza del light calibrato prima del resampling, convertito nella grandezza conservata, mai dal piano ricampionato; `q_i` funzione della sola FWHM o HFD, derivata in C-07 per lo stimando dichiarato con la sua fonte, non il punteggio di C-04 (che resta per il ranking); rumore e fondo esclusi da `q_i`; campo `weights_source` nel report (punto 39). Testo in C-07 §6.2.

---

## L6. Coverage della pila

**Domanda.** Come si ricava la coverage della pila dalle coverage dei frame?

**Fatti.**
- ADR-03.b §b.5 (righe 330-340): coverage = «frazione geometrica dell'area di un pixel di uscita coperta da campioni validi in ingresso»; non è somma di pesi, maschera o alpha; coverage 0 → `support_incomplete`; il numero di frame è un'altra grandezza, «la definisce C-07 e non usa questo tipo».
- §7.3 riga 702 e §8.8 riga 1094: pixel senza copertura invalido, non zero.
- Ogni frame registrato porta la sua coverage per piano (M3.g, `plans/M3.md` riga 81). Dalla sola frazione per frame l'area dell'unione non è calcolabile: senza la geometria si conoscono solo il limite inferiore (massimo) e superiore (somma troncata a 1).
- La regola `coverage` di alpha usa il minimo fra i piani, dichiarata come regola e non come misura (ADR-03.b §b.12, riga 443; limite in §b.18, riga 551).
- Dalle sole frazioni per frame l'area dell'intersezione non è calcolabile: il minimo ne è un maggiorante, non l'area. L'area dell'unione (la definizione di ADR-03.b §b.5 applicata ai campioni validi di tutti i frame) richiede la geometria delle impronte, che produce M3.g (G5 della bozza: impronta mappata in ingresso e sua area esatta).
- Se la regola si applica ai campioni «usati» dopo la rejection, la coverage dipende dalla rejection, che non è una grandezza geometrica.

**Opzioni.**
- A. Minimo delle coverage dei campioni validi del pixel, prima della rejection: copia esatta di un valore d'ingresso, nessuna aritmetica; conservativa (un frame parziale fra molti pieni abbassa il pixel). È una regola dichiarata (maggiorante dell'area coperta da tutti i contributi), non una misura d'area: limite scritto in C-07, come per alpha in ADR-03.b §b.18.
- B. Massimo: limite inferiore dell'unione; ottimista sulla qualità dei contributi.
- C. Media pesata `Σ w_i c_i / Σ w_i`: «coverage efficace»; non è una frazione d'area e si avvicina a una somma di pesi, che ADR-03.b esclude.
- D. Unione geometrica calcolata dalle impronte dei frame sulla griglia d'uscita: la sola che segue alla lettera ADR-03.b §b.5; richiede a M3.g di esporre le impronte (non solo la frazione) e un algoritmo d'unione di poligoni per pixel, con costo da misurare.

**Raccomandazione: A**, con la correzione rispetto alla prima stesura: non è «esatta» come area, è una regola dichiarata e conservativa (maggiorante dell'intersezione), calcolata sui campioni validi prima della rejection così non dipende dalla rejection, coerente con la regola di alpha; il limite va in C-07. Il conteggio per pixel (L3, L7) dice quanti contributi ci sono. Il coordinatore valuti D se M3.r deve leggere la coverage come impronta dell'unione, e B come approssimazione di D senza geometria.

**Esito: DECISA: A**, coordinatore, punto 77 di `docs/decisions/M3-interfacce.md`. Testo in C-07 §7.2.

---

## L7. Conteggio dei campioni e `Neff` per pixel

**Domanda.** Dove vivono il piano del conteggio e il piano di `Neff`?

**Blocca.** il report letto da M3.r e l'export NFR-EXP-01.b di M3.s; con un campo nuovo di `image` anche `max_file_bytes` (T-M2A-05) e i lettori FITS delle slice a valle. Da decidere prima di H0 e quindi prima di R0a di M3.r.

**Fatti.**
- F-STK-02: «produce una coverage map e il conteggio dei campioni per pixel». §8.8: `Neff` per pixel e canale; §8.12 punto 5: `Neff` e coverage «report obbligatori».
- ADR-03.b §b.5: il conteggio non usa `coverage_plane`. `image` non ha un campo per conteggio o `Neff`.
- Un campo nuovo di `image` cambia `validate_image`, `equivalent_content`, lettore e scrittore FITS (HDU nuove), `max_file_bytes` (ADR-03.b §b.8: 26 byte per campione con `CHANCOV` di M3.d, 34 con l'HDU `COVERAGE` di M3.g; deciso dal coordinatore, punto 2 di `docs/decisions/M3-interfacce.md`), `operator_output_invariants_hold`; si rieseguono T-M2A-05 sul nuovo confine, T-M3A-TYP-07, 12 e i test FITS (T-M3A-TYP-11 si esegue solo in M3.g, deciso dal coordinatore, punto 30). È un confine della base.
- I job supportano output multipli per ruolo scritti con `write_files` (`src/core/include/astro/job.hpp:77`).

**Opzioni.**
- A. Campi nuovi di `image` (`sample_count`, `neff`) con HDU FITS proprie.
- B. Artefatti del nodo con ruoli propri (`sample_count`, `neff`; con L3 A3 il conteggio è doppio, `valid_sample_count` prima della rejection e `kept_sample_count`), immagini `mono` o per piano: conteggio in f32 (interi esatti fino a 2²⁴), `Neff` in f32 o f64; nessuna modifica a `image`. L'export unito in un solo FITS è di M3.s (C-10.b).
- C. Solo statistiche nel report, nessun piano: non soddisfa F-STK-02 («conteggio per pixel»).

**Raccomandazione: B.** Soddisfa il registro senza toccare un confine condiviso; la decisione su come esportarli insieme spetta a C-10.b.

**Esito: DECISA: B**, coordinatore, punto 77 di `docs/decisions/M3-interfacce.md`. I due piani del conteggio sempre presenti, f32; `Neff` in f64 con un arrotondamento a f32. Testo in C-07 §6.3, §7.3.

---

## L8. Maschera d'uscita della pila

**Domanda.** Quali bit porta un pixel della pila?

**Fatti.**
- ADR-03.a riga 49: «la maschera di un output è l'unione dei bit degli input sullo stesso pixel più quelli dell'operatore (T-M2E-14)». Applicata alla pila, un pixel invalido in un solo frame (cosmico marcato, bpm, bordo) sarebbe invalido nella pila: contraddice F-STK-02 e il conteggio per pixel.
- `operator_output_invariants_hold` (`image.hpp:413`) vede solo l'uscita: non verifica l'unione, che è verificata nei test della calibrazione (T-M2E-14, ADR-16 riga 138).
- F-CAL-04 (riga 1843): «la maschera si propaga a stacking e post-processing»; la bozza di M3.c (C11b) rinvia la verifica a M3.h.

**Opzioni.**
- A. Emendamento di ADR-03 per gli operatori di combinazione: pixel valido della pila senza bit; pixel invalido (conteggio sotto il minimo di L3) con `support_incomplete` più l'unione dei bit dei campioni del pixel, così il motivo resta leggibile; conteggi per bit e per frame nel report. «Propagazione» della bpm = il campione marcato non entra mai nel valore e il conteggio scende.
- B. Unione di ADR-03.a anche nella pila.
- C. Pixel invalido con il solo `support_incomplete`.

**Raccomandazione: A.** B rende la pila inutile; A conserva l'informazione senza inventare validità. Emendamento solo testuale di ADR-03 (H0), nessun cambio del codice condiviso.

**Esito: DECISA: A**, coordinatore, punto 77 di `docs/decisions/M3-interfacce.md`. Regola dichiarata nella voce del registro di `stack.combine` e verificata dalla suite di conformità (punto 72 a); la riga O3 di un pixel invalido della pila dà uno stop `invalid_input` (`stack.rows_invalid_pixel`), come i punti 69 e 76. Testo in ADR-03.a (terzo invariante, testo emendato), ADR-03.b §b.14 (riga `stack`), C-07 §6.7, §7.1.

---

## L9. Riga `stack` della tabella delle operazioni e fase dell'uscita

**Domanda.** Quali fasi e linearità ammette la pila in ingresso, e quale fase porta l'uscita? Prima di H0: entra nell'emendamento di ADR-03.b.

**Blocca.** I3 ed E1/R2 di M3.i, L15 e J9a di M3.j, K0 e K5 di M3.k, DN4 di M3.l, SH3 di M3.m, E5 di M3.o, Q4b di M3.q (fase dell'uscita della pila). Da decidere prima di H0 e quindi prima di K0, J9a, I3, DN4.

**Fatti.**
- ADR-03 R1 (righe 165-171) e ADR-03.b §b.13-§b.14: «calibrazione, stacking e analisi sono righe della tabella delle operazioni (§b.14), che i contratti di stacking e di analisi estendono». Nessuna riga `stack` oggi.
- `process_phase` ∈ {`raw`, `calibrated`, `prestacked`} (riga 154), con keyword FITS `ASTRPHAS`. L'uscita della calibrazione è `calibrated`. In R1 `prestacked` indica un'immagine importata già impilata (F-IO-10): «Calibrato e prestacked importati si inventariano, si visualizzano e si esportano» (`ADR-03-pixel-maschere.md` riga 173); `prestacked` non è ammessa in nessuna delle tre righe di §b.14 (riga 507).
- Ingressi della pila: le uscite del resampling. La bozza corretta di M3.g aggiunge la riga `resample` della tabella delle operazioni con fase d'ingresso `calibrated`, linearità `linear` e fase d'uscita `calibrated` (`m3g-plan/plans/M3g.md` righe 25 e 196; `M3g-lacune.md` L15, raccomandazione A, che cita già la riga `stack` di questa lacuna): converge con l'assunzione di questo piano (I6, R1).

**Opzioni.**
- A. Riga `stack`: fase `calibrated`, linearità `linear`; uscita `prestacked`. Nessun valore nuovo; la provenienza del prodotto la dice il DAG. Con A una pila prodotta e una importata hanno la stessa fase: un consumatore che deve distinguerle legge il DAG (l'importata non ha nodi a monte).
- B. Valore nuovo `stacked`: cambia l'enum, `ASTRPHAS`, i lettori e la tabella di R1 (confine condiviso, T-M2R1-05 e T-M3A-TYP-18 da rifare).

**Raccomandazione: A**, invariata: nessun cambio di confine; il significato «importata» di R1 si estende a «impilata, importata o prodotta», scritto nell'emendamento di ADR-03.b. La condizione sulla fase delle uscite di M3.g è soddisfatta dalla sua L15 A (R1 del piano); se la decisione su L15 di M3.g cambiasse la fase, la riga `stack` ammette quella al posto di `calibrated`.

**Esito: DECISA: A**, coordinatore, punto 77 di `docs/decisions/M3-interfacce.md` (condizione soddisfatta dal punto 76, L15 di M3.g). Testo in ADR-03.b §b.14.

---

## L10. Stimando senza normalizzazione fra frame

**Domanda.** Con quali precondizioni la pila P0 dichiara «stesso stimando», visto che la normalizzazione fra frame è P1?

**Fatti.**
- F-STK-05 (riga 1870, P1, M6.f): normalizzazione fra frame, pedestal, gradienti variabili. `plans/M3.md` («Ambito»): una P1 non entra in M3 per comodità.
- §10.8 campi 2-3: stesse unità e stesso stimando; non affidabile con pesi che duplicano il rumore o correlazioni ignorate. Campo 9: fixture con «nuvole».
- PUB-REG-01: 15 light da 150 s nella stessa notte (fondo di cielo variabile atteso).

**Opzioni.**
- A. Precondizioni verificate prima della lettura dei campioni (stessa griglia, layout, unità, grandezza conservata, esposizione entro `exposure_rel_tol` obbligatoria); ipotesi `stationary_mean` (fondo e trasparenza uguali) dichiarata non verificata; diagnostica per frame del livello (mediana sull'impronta comune) nel report come caratterizzazione; bias da nuvole misurato in H10 come limite (classe C), senza correzione.
- B. A più un controllo facoltativo `level_rel_tol`: livelli fuori tolleranza → stop; assente → avviso `level_not_checked`.
- C. Anticipare F-STK-05: promozione di una P1, esclusa.

**Raccomandazione: B.** A da sola lascia passare pile con fondi molto diversi senza un segnale bloccante possibile; il controllo facoltativo non corregge nulla e non è un fallback. Il default assente produce un avviso esplicito, come `saturation_not_evaluated` nei master.

**Esito: DECISA: B**, coordinatore, punto 77 di `docs/decisions/M3-interfacce.md`, con dichiarazione obbligatoria: `level_rel_tol` con un valore, oppure `none` con l'avviso `level_not_checked`; parametro assente → stop di parametro. Testo in C-07 §2.5.

---

## L11. Ingressi ammessi

**Domanda.** La pila accetta solo uscite del nodo di resampling di M3.g, o anche frame calibrati dichiarati allineati e immagini lette da file? Prima di H0: entra in C-07 campo 2.

**Fatti.**
- F-STK-01 e F-STK-02 `requires_all F-REG-03` (righe 3758, 3761). §10.8 campo 2: «frame allineati».
- T-M3C-VAR-08 (ADR-17.b riga 405) chiede pile «senza registrazione» oltre che con spostamenti.
- ADR-17.b §b.8, tabella (riga 301): «Combinazione di frame (C-07) | sì; con riferimento se ci sono master comuni | §b.6; frame importati indipendenti fra loro per H-IND». Il contratto prevede quindi frame importati in ingresso alla pila. Senza riferimento, un operatore che lo richiede si ferma con `var.marginal_input` (riga 308).
- T-M3C-VAR-11 (ADR-17.b riga 408), parte M3.h assegnata a H7a e H7b del piano: un ingresso `marginal` **letto da file** verso la combinazione di frame → `var.marginal_input` e 0 calcoli; `rgb` letto senza `CHANCOV` con `variance_scope` `marginal` (uscita senza blocco, nessuno zero) e `independent` (blocco presente e nullo). Con la sola opzione A il test non si può eseguire come è scritto.
- La bozza di M3.g (G11) legge già i propri ingressi «da un nodo del prodotto … o da file dichiarato».
- Ogni frame ricampionato porta il WCS del frame di riferimento, identico per tutti i frame della pila; il frame di riferimento passa dal resampling con la traslazione nulla, fra i modelli P0 {traslazione ⊂ similitudine ⊂ affine} (deciso dal coordinatore, punti 5 e 6).
- Un FITS importato con `VARIANCE` senza `ASTRVSCP` ha la portata assente e `measure` con `variance.scope_unknown` (deciso dal coordinatore, punto 16): non è né `independent` né `marginal`.
- Le precondizioni di griglia su un'immagine letta da file richiedono il WCS (tipo e stato di G8 di M3.g); la provenance non viaggia con l'immagine riletta (L2 di M3.g, raccomandazione).

**Opzioni.**
- A. Solo uscite del resampling, anche per il frame di riferimento (traslazione nulla, esatta per costruzione in C-06); il caso «senza registrazione» di T-M3C-VAR-08 passa dall'identità o da spostamenti interi. T-M3C-VAR-11 parte M3.h non eseguibile come scritto.
- B. Anche frame calibrati con allineamento dichiarato: un secondo percorso d'ingresso, con metadati di griglia da verificare a parte.
- C. Anche immagini importate (`calibrated` da file): senza riferimento per la covarianza; si ferma con `var.marginal_input` se `marginal`.
- D. A, con T-M3C-VAR-11 parte M3.h verificato sulla funzione pura d'ammissione di H7a con immagini in memoria marcate «senza riferimento»: deviazione dichiarata dal testo del test («letto da file»), da registrare in ADR-17.b.
- E. Percorso del prodotto = uscite del resampling (A); in più, immagini lette da file attraverso il confine di lettura verificata con l'ammissione di §b.8 prima di ogni calcolo: `marginal` senza riferimento → `var.marginal_input`, 0 calcoli; `independent` ammessa per H-IND con `imported_independence_not_verified` nel report; griglia verificata su dimensioni e WCS (G8 di M3.g, H3g); `rgb` senza `CHANCOV` secondo la regola di §b.4.

**Raccomandazione: E** (cambiata rispetto alla prima stesura, che raccomandava A). A rende ineseguibile T-M3C-VAR-11 come è scritto e contraddice la riga di §b.8 che ammette frame importati; E è la tabella di ADR-17.b così com'è, con un solo percorso nel prodotto e l'ingresso da file limitato all'ammissione di §b.8. D resta l'alternativa se il coordinatore non vuole ingressi da file nella pila, al prezzo di una deviazione dal testo del test. La dipendenza da C-06 per il frame di riferimento è chiusa: deciso dal coordinatore (punti 5 e 6; R2 del piano). Con E, un ingresso da file con portata assente (punto 16) va trattato come un ingresso senza riferimento: stop `var.marginal_input` prima di ogni calcolo, perché l'indipendenza non è dichiarata; la regola va scritta in C-07 campo 2.

**Esito: DECISA: E**, coordinatore, punto 77 di `docs/decisions/M3-interfacce.md`. H-IND con `imported_independence_not_verified` per ogni frame la cui catena parte da un'immagine importata, anche attraverso il resampling (L10 di M3.g); il termine dei master e la disgiunzione valgono per i frame del prodotto. Testo in C-07 §2.1, §6.4.

---

## L12. Stadio di T-STK-03

**Domanda.** T-STK-03 si esegue in M3.h o in M3.s? Prima di H12.

**Blocca.** la chiusura di T-STK-03 e il carico B1 in M3.s. Da decidere prima di H12 e prima della chiusura di T-STK-03 in M3.s.

**Fatti.** Registro: T-STK-03 stadio M3.s (riga 3550); F-STK-03 stadio M3.h, `verified_by T-STK-03` (riga 3775); `plans/M3.md` riga 82 lo mette nel gate di M3.h. `tools/trace.py` non segue gli archi `verified_by` nella chiusura: la mappa di M3.h non richiede una riga per T-STK-03, ma la riga di F-STK-03 lo cita come test. Testo del test (piano master riga 2346): «Invarianza al riscalamento comune; `Neff`; copertura», tutto verificabile con dati sintetici.
Precedente: T-CAL-08 (L9 della bozza di M3.c, raccomandazione A): il gate di M3.c esegue la parte che può eseguire e la registra come tale; la riga della matrice si chiude in M3.s come vuole il registro («parte M3.c verde; chiusura M3.s»). Lì la chiusura in M3.s ha un motivo scritto: D-16 e ADR-16.b §b.13 chiedono T-CAL-08 con dati reali in M3.s. Per T-STK-03 nessun testo chiede dati reali o una parte riservata a M3.s.

**Opzioni.**
- A. Eseguito intero in M3.h (test ctest con il token `T-STK-03`); la riga della matrice, allineata al precedente, porta «eseguito in M3.h; chiusura M3.s» e M3.s lo riesegue sulla catena completa, richiamandolo da `tests/trace/M3s.tsv`.
- B. Solo in M3.s: F-STK-03 non si chiude in M3.h.

**Raccomandazione: A**, allineata al precedente di T-CAL-08 nella forma (stadio del registro rispettato, chiusura della riga in M3.s) e diversa nella sostanza solo perché qui il test è eseguibile per intero in M3.h: nessun testo lo lega a dati reali.

**Esito: DECISA: A**, coordinatore, punto 77 di `docs/decisions/M3-interfacce.md`. T-STK-03 eseguito intero in M3.h; la riga della matrice porta «eseguito in M3.h; chiusura M3.s».

---

## L13. Esposizione effettiva

**Domanda.** Che cosa riporta il report come «esposizione effettiva»? Prima di H0: la definizione entra in C-07 campo 10 (report).

**Fatti.** F-STK-03 la chiede senza definirla; nessun contratto la definisce (ricerca di «esposizione effettiva» e «effective exposure» in `docs/contracts/`: nessuna occorrenza).

**Opzioni.**
- A. `Σ t_i` sui frame integrati (almeno un campione usato e peso positivo), un valore globale.
- B. A più un piano per pixel `Σ t_i` sui campioni usati.
- C. Esposizione pesata `(Σ w_i t_i)` normalizzata, che mescola pesi ed esposizione.

**Raccomandazione: A** nel report, con definizione esplicita; il dettaglio per pixel è già nel conteggio (L7) e, a esposizione uguale per precondizione (L10), B ne è un multiplo.

**Esito: DECISA: A**, coordinatore, punto 77 di `docs/decisions/M3-interfacce.md`. Testo in C-07 §10.3.

---

## L14. Riuso dei kernel del master

**Domanda.** I kernel di valore di M3.b si estraggono da `master.cpp` in un modulo condiviso, o la pila ne scrive una copia? Prima di H4a.

**Fatti.**
- I kernel (`sample_variance`, `mean_value`, `weighted_value`, `robust_value`, `clip_value`, ordinamento su `sort_slot`) sono nel namespace anonimo di `master.cpp` e dipendono da `master_plan` (n fisso per pixel). `codegraph impact clip_value`: chiamanti `method_band`, `combine_rows`.
- La pila ha `m` variabile per pixel e una varianza diversa (propagata), quindi si riusa solo la parte del valore.
- `robust_kappa` è già pubblico (`master_kappa.hpp`).

**Opzioni.**
- A. Estrazione in `combine_kernels` di funzioni pure parametrizzate da `m`, con aritmetica e ordine identici; master bit-identici, `master_algorithm_version` invariata, test dei master rieseguiti.
- B. Copia nella pila: nessun rischio sul master, due implementazioni della stessa aritmetica da mantenere allineate.

**Raccomandazione: A.** Una sola casa per l'aritmetica già verificata (regola «valuta sempre il riuso»). Il rischio è coperto dalla bit-identità dei master su tutti i test di M3.b.

**Esito: DECISA: A**, coordinatore, punto 77 di `docs/decisions/M3-interfacce.md`. H4a si fonde dopo C4v di M3.c e parte dal suo testo, come il punto 57 (a); la bit-identità si misura sui master della versione 5.

---

## L15. Misura del costo delle covarianze per riferimento

**Domanda.** Chi misura il costo del pullback, e con quale stato? Prima di H9.

**Blocca.** il carico B1 e la chiusura di T-STK-03 in M3.s (misura del costo delle covarianze per riferimento). Da decidere prima di H9 e prima di B1 di M3.s.

**Fatti.** ADR-17.b §b.4 (riga 243) e D-17.b: «La misura spetta ai benchmark di M3.h (NFR-TEST-03, carico B1)». NFR-TEST-03 ha stadio M3.s; `plans/M3.md` («Benchmark») mette B1 (calibrazione, registrazione e stacking su PUB-REG-01) in M3.s. Un costo inaccettabile riapre ADR-17.b.

**Opzioni.**
- A. M3.h registra in H9 contatori deterministici (lunghezza delle righe attraversate, prenotazioni del pool) e il tempo come caratterizzazione senza soglia; la baseline versionata resta in B1 di M3.s.
- B. Tutto in M3.s: il rischio di un costo inaccettabile emerge solo a fine milestone, dopo k…r.

**Raccomandazione: A.** Segnale anticipato senza soglia inventata; nessuna soglia nuova fuori dal protocollo dei benchmark.

**Esito: DECISA: A**, coordinatore, punto 77 di `docs/decisions/M3-interfacce.md`. Testo in ADR-17.b §b.4 (testo emendato) e C-07 §11.

---

## L16. Stimatore del fit su un'immagine `marginal`

**Domanda.** Con quale stimatore H7d adatta il profilo e la PSF su uno stampo della pila, i cui pixel sono correlati (righe del resampling, master comuni), e con quale covarianza dei parametri? Prima di H0s.

**Blocca.** E7a di M3.e (sandwich e χ² atteso dentro E7a: una slice precedente) e la PSF con covarianza per M3.n e M3.o. Decisa con B, vedi l'esito sotto.

**Fatti.**
- Punto 23 delle decisioni del coordinatore: le misure di C-04 sulla pila le fa M3.h riusando le funzioni pure di M3.e, con la covarianza per riferimento (tipo «riga» di M3.d, pullback di G7, righe della pila).
- E7a della bozza di M3.e: minimi quadrati pesati con l'inverso della varianza, Levenberg–Marquardt col QR di EQ, covarianza dall'inversa della matrice normale; corretto solo con pixel indipendenti.
- C-04 campo 6 (piano master riga 1414, §10.5): «incertezza dai residui o dalla covarianza del fit». ADR-17.b §b.4: covarianze fra pixel «per riferimento», funzione di covarianza locale entro il supporto delle righe.
- Con covarianza nota `C` **indipendente dai parametri**, il bound di Cramér–Rao per i parametri di un modello gaussiano è `(Jᵀ C⁻¹ J)⁻¹`; lo raggiungono al primo ordine i minimi quadrati generalizzati. I pesati con la sola diagonale `W` hanno covarianza a sandwich `(JᵀWJ)⁻¹ JᵀW C W J (JᵀWJ)⁻¹ ⪰ (Jᵀ C⁻¹ J)⁻¹`. Con il rumore fotonico della stella `C` dipende dal flusso: allora il bound ha un termine in più (informazione portata da `∂C/∂θ`) e `(Jᵀ C⁻¹ J)⁻¹` non è più il bound esatto. H2c e T-M3H-SFT-01 lavorano con `C` fissata, dichiarata nella fixture.
- La covarianza di pixel ricampionati `R V Rᵀ` può essere mal condizionata (interpolanti larghi, pixel di bordo rinormalizzati).
- χ² e bontà del fit: E7a ed E8 riportano un χ² per grado di libertà (artefatto PSF di G-PSF, `m3e-plan/docs/decisions/M3e-lacune.md` L6, opzione A, riga 143). Con pesi diagonali `W` e pixel correlati il valore atteso dei residui pesati non è `n − p`: con `P = J (JᵀWJ)⁻¹ JᵀW`, `E[rᵀ W r] = tr(W (I − P) C (I − P)ᵀ)`, che vale `n − p` solo se `C = W⁻¹` (esempio eseguito in aritmetica razionale: `n = 3`, `p = 1`, `W = I`, correlazione 1/2 fra vicini: `4/3` contro `2`). Con i minimi quadrati generalizzati sui residui sbiancati il valore atteso torna `n − p`.
- Decisione 27: E7a ed E8 prendono la covarianza dei pixel come argomento; le unità di M3.h le riusano senza copie.

**Opzioni.** Per ognuna: dove si calcola la covarianza dei parametri e come si riporta il χ².
- A. Minimi quadrati generalizzati: `C` dello stampo per pullback, fattorizzazione (Cholesky o QR di EQ sul fattore), fit sui residui sbiancati; covarianza `(Jᵀ C⁻¹ J)⁻¹`; χ² sui residui sbiancati con valore atteso `n − p`. Modifica il fit di E7a in M3.e (il fit stesso cambia, non solo la covarianza in uscita): emendamento di E7a, codice in M3.e. Efficiente; costo `O(n³)` per stella in più e rischio numerico su `C` mal condizionata (esito degenere tipizzato, nessun ripiego).
- B. Minimi quadrati pesati di E7a invariati (diagonale del piano), covarianza dei parametri a sandwich con `C` per pullback, calcolata dentro E7a con la covarianza come argomento (decisione 27; E7a ha già `J` e `W`); χ² riportato con il suo valore atteso `tr(W (I − P) C (I − P)ᵀ)` calcolato nella stessa funzione, mai confrontato con `n − p`. H7d passa `C` (o le `p` righe pullbackate di `JᵀW`, vedi §12 del piano) e non ricalcola `J`. Nessuna inversione di `C`; meno efficiente (incertezza ⪰ bound, dichiarata e misurata).
- B'. Come B, ma il sandwich in H7d: richiede che E7a esponga `J` e `W` nel valore restituito; due funzioni per lo stesso fit, scartata a favore di B.
- C. E7a invariato con la covarianza di E7a: ignora le correlazioni, sottostima l'incertezza. Vietata (ADR-17.b §b.6: le correlazioni non si ignorano in silenzio).

**Raccomandazione: B.** Riusa il fit di E7a senza cambiarlo, ha una covarianza dei parametri esatta al primo ordine e non dipende dal condizionamento di `C`; il χ² non si confronta mai con `n − p` su pixel correlati. T-M3H-SFT-01 verifica la covarianza a sandwich contro la covarianza empirica, con il sandwich esatto ai parametri veri come controllo E, e misura l'efficienza rispetto al bound di Cramér–Rao con `C` fissata (caratterizzazione). A resta l'alternativa se la perdita d'efficienza misurata supera il margine che il protocollo fissa prima della misura.

**Esito: B, deciso dal coordinatore** (punto 65 d di `docs/decisions/M3-interfacce.md`), perché blocca E7a di M3.e, che la implementa già così. Piano: I9, H0s, H7d, T-M3H-SFT-01, §12. A resta scartata.
---

## L17. Statistica di G-NOISE-L con pixel correlati

**Domanda.** Come si applica il controllo G-NOISE-L di E5 a una pila, dove i residui standardizzati dei pixel di fondo non sono indipendenti? Prima di H0s.

**Fatti.**
- E5 della bozza di M3.e: residui standardizzati sul fondo contro il piano di varianza, esito `consistent`, `inconsistent`, `not_evaluable` con motivo. Statistica e distribuzione nulla stanno in C-04 (E0b, E5) e la distribuzione nulla si calcola nel prodotto; E2c è l'oracle dei test e il prodotto non lo usa (deciso dal coordinatore, punto 31). La distribuzione nulla di C-04 per il dominio di M3.e presuppone pixel indipendenti.
- Punto 23: prima di questa unità G-NOISE-L su `marginal` dà `not_evaluable` con motivo.
- ADR-17.b §b.4: `Cov(y_p, y_q)` per pullback; con righe di supporto finito e senza sorgenti comuni la covarianza è esattamente 0 al primo ordine, e il pullback lo verifica.
- Fondo stimato dai dati: E5 stima il fondo con lo stimatore robusto dichiarato (non lineare) su tutti i pixel validi della finestra (`m3e-plan/plans/M3e.md` riga 180); la distribuzione nulla di C-04 (E5; il suo oracle di test è E2c punto (3), riga 143) è derivata con il fondo stimato dagli stessi dati su pixel indipendenti. Sulla pila i residui `r_p = y_p − b̂` hanno `Cov(r_p, r_q) = Cov(y_p, y_q) − Cov(y_p, b̂) − Cov(y_q, b̂) + Var(b̂)`; con `b̂` calcolato su pixel correlati con quelli della statistica, `Cov(y_p, b̂)` non coincide col caso indipendente nemmeno dove `Cov(y_p, y_q) = 0`.
- Geometria delle correlazioni sulla pila: (1) entro il supporto del kernel di resampling (e del debayer per `rgb`), allargato dalle righe della pila; (2) attraverso i master comuni (§b.6): il pixel `p` del frame `i` legge il master in `x_p + d_i`, il pixel `q` del frame `j` in `x_q + d_j`, quindi c'è una sorgente comune quando `x_p − x_q ≈ d_j − d_i` entro il supporto, per ogni coppia di frame (fino a `K(K − 1)` separazioni, più quella nulla fra frame con lo stesso spostamento). Su PUB-REG-01 i puntamenti dell'header (record, riga 39) danno tre gruppi da 5 frame spostati di circa 8,3 pixel per asse fra gruppi vicini e 16,6 fra i due estremi (in diagonale; conto eseguito con `python3 -S`): correlazioni dei master a separazioni ≈ 0, ≈ 8 e ≈ 16,6 pixel per asse, più lo scarto dentro ogni gruppo. Gli spostamenti veri li misura M3.f.

**Opzioni.**
- A. Statistica con distribuzione nulla derivata sotto la covarianza nota. E5 riceve la covarianza `C` dei pixel della finestra (decisione 27; `C` da H7c per pullback) e calcola la covarianza dei residui `C_r = (I − 1hᵀ) C (I − 1hᵀ)ᵀ`, con `h` i pesi dello stimatore del fondo se è lineare, o la sua linearizzazione (funzione d'influenza) se è robusto; statistica di G-NOISE-L (L5 di M3.e) sui residui sbiancati col fattore di `C_r` (rango `n − 1`). Con `b̂` lineare e pixel gaussiani la distribuzione sotto H0 è esatta; con lo stimatore robusto di E5 l'errore della linearizzazione va derivato e dichiarato in C-04 come margine motivato prima della misura, come C-04 (E5) fa per il caso indipendente, con E2c come oracle dei test (punto 31). Costo cubico nel numero di pixel della finestra, a blocchi; calcolo dentro E5 in M3.e, nessuna copia in M3.h.
- B. `not_evaluable` con motivo dove la distribuzione nulla non è derivabile: stimatore del fondo senza un errore di linearizzazione derivato, `C_r` degenere oltre il rango atteso, pixel insufficienti per la soglia preregistrata. Il motivo è nel risultato e nel report.
- C. Sottoinsieme di pixel a covarianza reciproca nulla verificata per pullback (fuori dal supporto e da tutte le separazioni `d_i − d_j` più il supporto) con il fondo stimato **sullo stesso sottoinsieme**: lì si torna al caso indipendente di C-04 (E5; punto 31) al primo ordine delle righe (pixel gaussiani incorrelati, quindi indipendenti). Richiede che E5 accetti l'insieme dei pixel come argomento; con `K` frame le separazioni escluse sono molte e il sottoinsieme può essere piccolo (su PUB-REG-01 da contare sugli spostamenti di M3.f), quindi meno potenza.
- (Esclusi) un esito calcolato come se i residui fossero indipendenti, o con un fattore di correzione globale senza distribuzione derivata.

**Raccomandazione: A dove la distribuzione è derivata, B altrove. Da decidere prima dell'unità del contratto (H0s)**, con la derivazione dell'errore di linearizzazione dello stimatore del fondo di E5 sotto `C`. Mai un esito calcolato come se i residui fossero indipendenti. C resta l'alternativa se il costo di A è troppo alto, al prezzo di un argomento in più per E5. T-M3H-SNL-01 verifica il tasso di falso allarme con il fondo stimato dai dati dalla funzione di E5, non con il fondo vero della fixture. Cambia la raccomandazione della stesura precedente (B, sottoinsieme con la distribuzione nulla del caso indipendente invariata), che ignorava il fondo stimato su pixel correlati.

**Esito: A, deciso dal coordinatore** (punto 53 di `docs/decisions/M3-interfacce.md`). E5 di M3.e calcola G-NOISE-L sui residui sbiancati sotto la covarianza `C` ricevuta (da H7c per la pila); statistica e distribuzione nulla della forma sbiancata si fissano in C-04 (punto 31). `not_evaluable` resta solo dove lo sbiancamento non è definito (`C` non definita positiva o non fornita), dichiarato nel contratto. Piano: I9, H7c, T-M3H-SNL-01.

---

## L18. Casa delle misure sulla pila

**Domanda.** Le misure di C-04 sulla pila sono un nodo proprio o ruoli del nodo della pila? Prima di H0s.

**Blocca.** J9a di M3.j (regola sulla lista del nodo `stack.stars`), IK10 di M3.k, X2 di M3.n, DN4b di M3.l, O9 di M3.o, Q10 di M3.q. Da decidere prima di H0s e quindi prima di J9a, IK10, DN4b, X2, O9, Q10.

**Fatti.**
- I parametri di detection e fit (soglia, kernel, famiglia del profilo, stampo) non sono parametri della pila: se entrassero nella chiave del nodo della pila, cambiarli invaliderebbe la pila (ADR-05, chiave dai parametri).
- I job con output multipli per ruolo esistono (`job.hpp:77`); un tipo di job nuovo richiede la voce nel registro, la suite di conformità e il modello di memoria (BASE §3, ADR-06).
- I consumatori (M3.j, M3.k, M3.l, M3.n, M3.o) leggono artefatti JSON tramite l'unità `json` di M3.e (punto 14).

**Opzioni.**
- A. Nodo proprio `stack.stars` (job registrato, H9s), ingresso dal nodo della pila: chiavi separate, la pila resta valida al cambio dei parametri di detection.
- B. Ruoli in più del nodo `stack.combine`: nessun job nuovo, ma i parametri di C-04 entrano nella chiave della pila.

**Raccomandazione: A.** Tiene separate le chiavi; il costo è un'unità di job (H9s) con la suite di conformità.

**Esito: DECISA: A**, coordinatore, punto 77 di `docs/decisions/M3-interfacce.md`. Il testo è dell'emendamento di C-04 (H0s).

---

## L19. Completezza e falsi positivi della detection sulla pila

**Domanda.** Quali criteri di C-04 sulla detection si promettono sulla pila, dove il rumore è correlato e non stazionario? Prima di H0s.

**Fatti.**
- I criteri del gate di C-04 comprendono completezza e falsi positivi della detection (`m3e-plan/plans/M3e.md` riga 14; `plans/M3.md` riga 79), di classe P in ADR-09.b §b.3 (riga 83: «completezza e falsi positivi della detection»; soglia = riferimento derivato dal modello della fixture × margine).
- Il riferimento di M3.e (E2c punti 1 e 2, `M3e.md` riga 143) è la caratteristica di Eulero attesa di un campo gaussiano **stazionario**, con la covarianza del gradiente calcolata dal kernel di detection su ingresso bianco, più la probabilità di detection per stella isolata.
- Sulla pila il campo filtrato non ha quelle proprietà: rumore correlato dal resampling (e dal debayer per `rgb`), correlazione che dipende dalla fase subpixel di ogni frame; varianza e correlazione che cambiano con coverage e conteggio dei campioni (L3, L6, L7); termine dei master alle separazioni `d_i − d_j` (L17). La formula stazionaria non vale.
- Per campi gaussiani non stazionari esiste in letteratura una forma della caratteristica di Eulero attesa tramite le curvature di Lipschitz–Killing calcolate dalla covarianza del campo e del suo gradiente; questa bozza non la deriva né ne ha letto le fonti (NC-15), e non sa dire con quale errore valga sulla griglia della pila.
- ADR-09.b §b.3 (riga 96): la classe C (misura senza soglia, con metodo e incertezza) è ammessa solo per una grandezza dichiarata come limite nel contratto e non richiesta da un gate del piano. Il gate di M3.h (`plans/M3.md` riga 82) non chiede la detection sulla pila; i consumatori (M3.j, M3.n, M3.o) usano la lista, non un tasso.
- Fit, centroide, PSF e G-NOISE-L hanno invece un riferimento valido con rumore correlato: covarianza nota della fixture H2c e bound di Cramér–Rao con `C` fissata (L16), distribuzione nulla sotto `C` (L17).

**Opzioni.**
- A. Riferimento del tasso con la covarianza del filtrato per pullback (caratteristica di Eulero per campi non stazionari), classe P con le soglie di C-04: richiede una derivazione con fonti e l'errore di griglia, oggi assente; senza di essa è un numero dall'aspetto giusto non dimostrato.
- B. Caratterizzazione di classe C: completezza per SNR e falsi positivi per unità di area misurati con Monte Carlo sulla fixture H2c (stelle iniettate note; rumore generato dalla catena vera: frame indipendenti, master comuni, resampling, pila), stime con incertezza nel record, nessuna soglia; dichiarate come limite nell'emendamento di C-04 (H0s): sulla pila C-04 promette fit, centroide, PSF e G-NOISE-L, non completezza e falsi positivi. Test T-M3H-SDET-01 in H7d.
- C. Fuori: nessuna misura della detection sulla pila, rinvio registrato in §14 del piano senza ID di destinazione (nessun ID del registro lo copre: un'aggiunta passa dal registro).

**Raccomandazione: B. Da decidere prima dell'unità del contratto (H0s).** Dà all'utente e ai consumatori un numero misurato con la sua incertezza senza promettere una soglia che non ha riferimento; A resta possibile in una slice successiva, con soglia verificata su realizzazioni nuove (ADR-09.b riga 96). C toglie un'informazione che costa solo un Monte Carlo sulla fixture già prevista.

**Esito: DECISA: B**, coordinatore, punto 77 di `docs/decisions/M3-interfacce.md`. Il testo è dell'emendamento di C-04 (H0s).

---

## L20. Pila `rgb` in `stack.stars`

**Domanda.** Come misura `stack.stars` una pila `rgb`: su quale piano si rilevano le stelle, quante liste, PSF e G-NOISE-L per canale o comuni? Prima di H0s.

**Fatti.**
- O5 della prima stesura non lo diceva. Tre slice lo chiedono: M3.q, R1 (`plans/M3q.md` §13, riga «M3.h»: una lista su un piano dichiarato nella ricetta di `stack.stars` e un artefatto PSF per canale; se nasce un tipo nuovo, Q8 passa al Gate M3.h); M3.n, D3 (`plans/M3n.md` §3: una lista sola con centri comuni e una PSF per canale; detection sulla luminanza col blocco fra canali, o stop); M3.o, R1 (`plans/M3o.md` §3: una PSF per canale, ciascuna col suo G-PSF; L4 di M3.o).
- Le funzioni pure di M3.e lavorano su un piano: E5 (fondo e G-NOISE-L), E6 (detection), E7a (fit), E8 (G-PSF sulle stelle fornite dal chiamante: posizioni, flag e parametri); il dominio di M3.e è mono e CFA (`plans/M3e.md` E4). La lista `astro.stars.v1` (E9) ha una sola geometria e un solo insieme di centri per immagine.
- Mescolare i canali di una `rgb` con varianza `marginal` senza blocco fra canali è vietato: `unsupported`, `var.channel_covariance_absent` (ADR-17.b, riga 309).
- La luminanza con pesi di C-09 la definisce M3.k, che nella catena viene dopo M3.h: il codice di M3.h non può dipendere da quello di M3.k.

**Opzioni.**
- A. Piano di detection nella ricetta di `stack.stars`, senza default (parametro assente → stop di parametro): un canale (`r`, `g`, `b`) oppure una combinazione lineare a pesi fissi dichiarati (nella chiave del nodo). Detection e fit sul piano di detection; varianza del filtrato e covarianza dello stampo della combinazione dal fornitore di H7c con le coppie fra canali; combinazione senza blocco → `var.channel_covariance_absent`, 0 calcoli. Una sola lista `astro.stars.v1`. Per ogni canale: G-PSF di E8 sulle stelle della lista e fondo e G-NOISE-L di E5 sul canale, con la covarianza del canale da H7c. Un artefatto PSF per canale nel formato di M3.e (L6 di M3.e), ciascuno col proprio stato G-PSF, e un esito G-NOISE-L per canale. Nessun tipo nuovo.
- B. Detection e fit per canale, tre liste: rompe i centri comuni chiesti da M3.n e M3.q e richiede una regola di associazione fra canali che C-04 non ha.
- C. Pila `rgb` esclusa da `stack.stars` (stop per layout): M3.n, M3.o e M3.q perdono l'ingresso tipico a colori; limite dichiarato in C-04.

**Raccomandazione: A.** Riusa le funzioni di M3.e piano per piano senza cambiarle, non crea tipi (Q8 di M3.q resta al Gate M3.g), dà centri comuni a M3.n e M3.q e una PSF per canale a M3.n, M3.o, M3.q; non dipende dalla luminanza di C-09. Test T-M3H-SRGB-01 in H7d, fixture `rgb` in H2c.

**Esito: A, deciso dal coordinatore** (punto 51 b di `docs/decisions/M3-interfacce.md`). Piano: O5, H0s, H2c, H7d, T-M3H-SRGB-01.

---

## L21. Blocco fra canali di una pila `median` o `winsorized` su ingressi `rgb` `marginal`

**Domanda.** Quale blocco fra canali porta una pila `rgb` combinata con `median` o `winsorized` da frame `marginal` che hanno il blocco (uscite del resampling di un `rgb` da debayer)? Nata in H0 scrivendo C-07 §6.6. Tocca ADR-17.b §b.4 (confine condiviso, invariante di `operator_output_invariants_hold`) e i consumatori che mescolano i canali (M3.k luminanza e asinh cromatico, M3.q colore): per questo non la decide H0.

**Fatti.**
- ADR-17.b §b.4: ogni immagine `rgb` con varianza prodotta da un operatore porta il blocco; fa eccezione la combinazione di frame solo quando un ingresso `rgb` non `independent` è senza blocco.
- L1 = B (punto 77) dà il piano `κ(m)·v̄_ind + V_M` per ogni piano, non la covarianza fra i piani. Per coppie gaussiane con correlazione `r` fra i canali di un campione, la covarianza asintotica delle due mediane è `σ_c σ_d arcsin(r)/m` (rappresentazione di Bahadur, conto di L1), mentre la forma «`κ(m)` per la covarianza media» darebbe `κ(m)·r σ_c σ_d ≈ (π/2) r σ_c σ_d / m`: con `r` piccolo l'errore è un fattore `π/2`, e nessuna delle due è esatta per `m` finito o varianze diverse.
- Con ingressi `independent` (immagini importate) il blocco nullo è esatto: canali indipendenti restano indipendenti dopo una funzione per canale.

**Opzioni.**
- A. Eccezione in ADR-17.b §b.4: uscita senza blocco. Scartata: contraddice OB-21 (blocco su ogni `rgb` con varianza, rettifica del punto 94 d) e l'eccezione di §b.4, che vale solo per un ingresso senza blocco; richiede di rifare un confine della base e sposta lo stop su M3.k e M3.q (luminanza, asinh cromatico e colore fermi su ogni pila mediana OSC).
- B. Blocco dalla forma asintotica `arcsin(r)/m`. Scartata: non è semidefinita a `m` finito (con `m = 3`, `arcsin(r)/3 > κ(3)` per `r > sin(3κ(3)) ≈ 0,975`, quindi `|ρ| > 1` e `validate_image` rifiuta).
- C. Stop di dominio. Scartata come stato di P0: ferma mediana e winsorized su ogni pila OSC con varianza, il caso d'uso comune, mentre la proposta a priori indica la mediana.
- D. Covarianza esatta a `m` finito delle due statistiche d'ordine sotto `iid_gaussian`, `λ_T(m, g, r)` (`λ(·, 0) = 0`, `λ(·, 1) = κ_T`, dispari in `r`), per `√(v̄_c v̄_d)`, più la parte incrociata dei master; semidefinita per costruzione.

**Esito: DECISA: D**, coordinatore, punto 100 (a) di `docs/decisions/M3-interfacce.md`. Testo in C-07 §6.6.1 (definizione, fatti, regola, dimostrazione della semidefinitezza, errore dichiarato `ε_λ`, famiglie ammesse, tetto di costo del preflight, garanzia sul blocco consegnato) e ADR-17.b §b.6 («Metodi d'ordine»); il metodo di calcolo lo progetta H4c (unità di progetto e codice con review propria ed emendamento di C-07 §6.6.1, punto 106 c), prima di H7a; test T-M3H-LAM-01 contro un oracle indipendente fino a `m = 1024`. Lo stop transitorio di dominio su `rgb` è tolto; la proposta a priori di C-07 §2.4 resta valida anche per `rgb` con varianza (punto 100 b).

---

## Scelte di H0

Decisioni tecniche prese scrivendo C-07 dove il punto 77 lascia margine; motivi e opzioni scartate nel rapporto di H0 e nei paragrafi citati.

- Conversione di `σ̂²` nella grandezza conservata (L5): fattore `γ_i²`, `γ_i = 1` in `integrated_flux` e `1/|det J_i|` in `surface_brightness`, ricavato dalla stima del flusso del frame (C-07 §6.2).
- Pesi `quality_noise` per frame e per piano: `σ̂²` per canale dai pixel della CFA del colore, `q_i` comune (C-07 §6.2); normalizzazione `w = e_min / e`, nessuna regolarizzazione.
- `quality_metric` dichiarata, `fwhm_eq` o `hfd` (L5 «FWHM o HFD»), con l'isotropia come ipotesi in più per `hfd`.
- Livelli (L10): mediana sull'impronta comune per frame e piano, riferimento la media dei livelli; livello medio ≤ 0 → `stack.level_undefined`.
- Coverage obbligatoria su ogni ingresso (`stack.coverage_absent`), presenza della varianza uguale su tutti gli ingressi, digest duplicati vietati (`stack.duplicate_input`).
- Domini: `single` solo con `N = 1` e senza modello di rumore (copia del frame); `mean` e `weighted_mean` con `N ≥ 2`; `median` con `N` in `[3, 1024]`; limite `N ≤ 2^24` dai conteggi f32.
- Righe esposte anche per `single` (riga identità).
- Nessun checkpoint per `stack.combine` (ADR-06 «Estensione M3.h»): T-M3BASE-15 e 19 non si applicano.
- Metadati della pila: `exposure_s` assente (l'esposizione effettiva è nel report), card non interpretate dei frame non copiate.
- Dopo la review di H0 (punti 100 e 106): insieme dei campioni validi comune ai piani per i metodi d'ordine su `rgb` solo con piano di varianza, `saturated_sample_count` che conta la saturazione di un piano qualsiasi; `scale_rel_tol` obbligatorio solo con `surface_brightness`; lettura a mattonelle quadrate e finestre a monte rettangolari sulla controimmagine del tile (ADR-06), lato massimo del tile 128 e mattonelle a monte di lato 32; budget dei casi di prova 8 GiB (ratificato al punto 106 e); test del segno con `S = 0` e pareggi scartati per il bias dei metodi simmetrici; controllo con `K = 41` realizzazioni sui pixel di fondo e test di §8.8 sui flussi delle stelle che determinano i pesi, con dimensioni e soglie fissate da H1 (punto 108 b e c; C-07 §9.2); `δ_λ` misurato rispetto a `κ_T − 1/m`. Il materiale sul metodo di `λ_T` scritto in H0 è in `docs/decisions/M3h-lambda-note.md`, non normativo.


---

## Review del piano

- Giro 1: FAIL (10 MED, 16 LOW). Artefatto: `.omc/artifacts/ask/review-M3h-plan-round1-claude-20261111-1544.md`.
- Giro 2: FAIL (4 MED, 13 LOW). Artefatto: `.omc/artifacts/ask/review-M3h-plan-round2-claude-20261111.md`.
- Arbitraggio del coordinatore: MED del giro 2 accolti e corretti, nessun terzo giro; i contratti si rivedono nella loro unità.

---

## Riconciliazione delle interfacce

Fonte: `docs/decisions/M3-interfacce.md` (punti 1-46, decisi dal coordinatore) e le sezioni delle interfacce degli altri piani (sola lettura). Rapporto completo: `tmp/rapporto-riconciliazione.md`.

**Punti applicati**
- Punto 4: righe della pila (O3) in base 0 col centro sugli interi (`plans/M3h.md` §3, O3).
- Punto 10: limite «quattro unità attive» sostituito dalla regola del carico (§6, ordine).
- Punto 15: saturazione valutata letta da C6 di M3.c (I1, §2); campo della pila nel report (O4, H8, T-M3H-RPT-01); stop `stars.saturation_not_evaluated` di M3.e riusato da `stack.stars` (O5, H7d, H9s, T-M3H-SRGB-01).
- Punto 16: ingresso da file con portata assente → ingresso senza riferimento, `var.marginal_input` (H7a).
- Punto 23: riferimento al file delle decisioni corretto (§1, §2; qui l'intestazione); consumatori di O5 completati con M3.q e M3.r (§3, O5).
- Punto 24: FITS decompressi di PUB-REG-01 con SHA-256, nessuna decompressione (§2, H11, §8, §10 punto 6, T-M3H-PUB-01).
- Punto 26: E4j citata per nome (§2, H9); artefatto di registrazione assente fra i casi di frame perso (H9).
- Punto 30: T-M3A-TYP-11 solo in M3.g; con un campo nuovo di `image` (L7, opzione A) si riesegue T-M2A-05 sul nuovo confine (§12; qui L7).
- Punto 31: G-NOISE-L sulla pila con la statistica e la distribuzione nulla di C-04 (E0b, E5), mai l'oracle di test (I9, H0s, H7c; qui L17); con L17 = A, punto 53, nel passaggio finale.
- Punto 32: gate con i due comandi `trace.py check` espliciti (§10 punto 7, H12).
- Punto 34: test rossi fusi solo col codice che li rende verdi; H10 e H11 si fondono dopo il codice che provano (§6, «Fusione del codice e gate»).
- Punti 36 e 45: ordine degli emendamenti lungo la catena d → g → h → k → j → i → l → m per `operations.hpp/.cpp`, ADR-03.b §b.14, ADR-06, ADR-17.b §b.6 (§4, H0, H3; punto 65 a).
- Punto 40: la pila di PUB-REG-01 con lista, PSF, G-PSF e G-NOISE-L è il dato reale profondo del Gate M3; H11 dopo H9s, misure registrate, FAIL comunicato senza soglie allentate (§1, §2, §3 O8, §6, H11, §8, §10 punto 6, mappa C-04 e G-PSF/G-NOISE-L).
- Già applicati prima della riconciliazione, verificati: punti 1, 2, 3, 5, 6, 7, 8, 9, 11, 13, 14, 18, 27, 28, 29. Non toccano M3.h: 12, 17, 19, 20, 21, 22, 25, 33, 35, 37, 38, 39, 41, 42, 43, 44, 46.

**Richieste di altre slice accolte**
- M3.n D6 (e M3.l DN5b, M3.m SH5b, M3.q Q6b): risoluzione degli artefatti a monte esportata come funzione, usata anche da `stack.stars` (O7, H9s, T-M3H-SRES-01). Casa spostata a G11 di M3.g dal punto 52 (a): vedi «Passaggio finale».
- M3.l AT2, M3.m SH5b, M3.n N5/N6, M3.q Q6b: fornitore di covarianza di H7c esportato, forma densa e per coppie, coppie fra canali per `rgb` (O6, H7c, T-M3H-STC-01).
- M3.q R1, M3.n D3, M3.o R1: pila `rgb` in `stack.stars`, una lista dal piano dichiarato, PSF, G-PSF e G-NOISE-L per canale, nessun tipo nuovo (L20 = A, punto 51 b; O5, H0s, H2c, H7d, T-M3H-SRGB-01).
- M3.o R2: politica dei pixel con coverage in `(0, 1)` nel report della pila (O4, H8, T-M3H-RPT-01).
- M3.j (L12, casi degeneri): stop `stars.none_detected` di M3.e riusato da `stack.stars`; metadati della lista (geometria, digest, chiave del nodo) per la lineage (O5, H7d).
- M3.n N12 (e M3.i I1b, M3.o O11, M3.s S14): catena di test di PUB-REG-01 come helper riusabile (O8, H11).
- M3.e, divergenza 4 di `plans/M3e.md` §7.1: citare E5 e C-04, non E2c (coperta dal punto 31, sopra).
- Già coerenti, nessuna modifica: M3.i E1/R2, M3.j, M3.k IK2/L16, M3.q Q4b (fase `prestacked` se L9 = A); M3.f (frame con registrazione fermata ferma la pila, esclusione solo con selezione nuova: L4 A); M3.r e M3.s (report, conteggi, `Neff`, L12, L15); M3.d (la frase sui tipi «da M3.a» era già corretta).

**Richieste non accolte**
- M3.n D4: ammettere in `stack.stars` ogni immagine lineare con riferimento (per esempio l'uscita di M3.i). Cambia il dominio deciso di `stack.stars` (punto 23, L18) e lega il codice di M3.h alle righe di slice successive; posizioni in `plans/M3h.md` §3, R6. Decide il coordinatore.

**Passaggio finale (decisioni arrivate dopo la riconciliazione)**
- Punto 52 (a): la funzione di risoluzione degli artefatti a monte delle righe la possiede G11 di M3.g; O7 diventa «riuso della funzione di G11», H9s la usa e la estende alla pila senza una seconda implementazione; H9s dopo il codice di G11; T-M3H-SRES-01 prova l'estensione alla pila. Piano §2 (codice delle slice precedenti), §3 O7, §4 ordine e fusione, H9s, §8.
- Punto 52 (c): H7c (O6) dichiara di implementare l'interfaccia del fornitore di covarianza di G7, con l'insieme `D` dichiarato comprese le separazioni dei master; T-M3H-STC-01 lo verifica. Piano §2, §3 O6, §4 fusione, H7c, §8.
- Punto 53: L17 = A decisa; I9 e H7c citano E5 (residui sbiancati sotto `C`, `not_evaluable` solo dove lo sbiancamento non è definito), senza più nominare E2c; T-M3H-SNL-01 allineato. Piano intestazione, I9, H7c, §8, §9, §11; L17 qui (esito).
- Punto 51 (b): L20 = A decisa. Piano intestazione, O5, §9, §11; L20 qui (esito).
- Punto 51 (c): la richiesta D4 di M3.n resta aperta in §3 R6, da decidere prima dell'unità del contratto di M3.n. Piano §3 R6.

**Review incrociata (punti 61-65)**
- Punto 61 (a) e 64: `saturation_adu` = 65535 per PUB-REG-01, dichiarato nella ricetta della `.b` e verificato come primo controllo di H11 (piano §2, H11).
- Punto 61 (b): I2 è offerta da C9 e C6 di M3.c; H7a compone il termine dei master con quelle funzioni pure, senza riscriverle; chiama la funzione di ammissione di G7 (piano §2, I2, H7a, H7c).
- Punto 62 (d): un esito tipizzato di G-NOISE-L o G-PSF sulla pila reale tiene aperto il gate della slice del test (T-M3L-PUB-01, T-M3N-RED-PUB-01, T-M3N-SEP-PUB-01), non quello di M3.h (H11). Punto 62 (f): non tocca M3.h; O5 offre l'esito di G-NOISE-L della pila, non la ricerca dell'antenato.
- Punto 63 (a): le unità di M3.h che chiamano codice di slice prerequisito si fondono dopo il ff del loro gate (§6, «Fusione del codice e gate»). Punto 63 (d): H11 legge `data/public` col supporto di S2c di M3.s, fuso in fase 0.
- Punto 65 (a): H0 parte dal testo lasciato da C0a, D0a, G0a e si fonde dopo G0a; H3 si fonde dopo il ff del Gate M3.g; H4b, H5, H6 dopo H3; tolto «per primi» (§4, §6, H0, H3). H6 senza struttura provvisoria nel ramo comune.
- Punto 65 (b): I4 e I6b di M3.i e J11 di M3.j fra i consumatori di O6 (H7c), che contiene il termine dei master comuni.
- Punto 65 (c): H3g chiede stato del WCS e WCS identici, anche tutti `absent` o tutti `invalid`, stop solo sulla difformità, senza G-WCS (H3g, T-M3H-EST-01).
- Punto 65 (d): L16 = B.
- Riferimenti: piano corrente di M3.c (`m3c-c0c`), L3 di M3.c decisa (bit 3 `master_invalid`, nessun ramo «bit nuovo»); scoring citato da `plans/M3e.md` §7.1; N12c di M3.n.
