# Lacune di M3.d: decisioni del coordinatore

Stato: **DECISE**. L5, L12 e L13 sono decise dalle decisioni sulle interfacce fra le slice (`docs/decisions/M3-interfacce.md`, punti 1, 2, 10, 17, 18, 30); L1-L4, L6-L11 e L14-L16 dal coordinatore al punto 69 della stessa raccolta. Fatti e opzioni di ogni lacuna restano sotto, con la decisione in testa. Nessuna richiede l'utente: non toccano GUI, licenze, costi o credenziali.

Fonti dei fatti: `ASTRO_POSTPROCESSING_PLAN_v2.2.1.md` (registro, appendice D; §8.4, §10.4, §11.4); `docs/contracts/ADR-03-pixel-maschere.md`, `ADR-09-algoritmi.md`, `ADR-17-varianza.md`, `ADR-16-stati-master.md`, `ADR-08-decoder-pack.md`, `ADR-06-budget-scheduler.md`, `ADR-07-cpu-simd.md`, `BASE-confini.md`; `plans/M3.md`, `plans/M3a.md`; `plans/M3c.md` e `docs/decisions/M3c-lacune.md` (worktree `m3c-plan`, commit `15a7d04`, sola lettura; alla riconciliazione il piano M3.c riconciliato del worktree `m3c-c0c`); codice letto in sola lettura sul checkout principale, albero `2f4d34e`.

---

## L1. RCD edge-aware come default e drizzle CFA, contro un solo kernel lineare a pesi fissi

**DECISA: A, coordinatore, punto 69 (`docs/decisions/M3-interfacce.md`).** Un solo kernel lineare a pesi fissi scelto in D3 fra i candidati lineari; RCD misurato in D3 come riferimento di caratterizzazione (classe C, fuori da P0, solo nell'harness e sulle fixture di sviluppo, con la stessa definizione delle metriche dei candidati lineari); se il divario di RCD sul miglior candidato lineare supera il margine scritto in D1, il coordinatore propone l'unità P1 edge-aware (opzione B) con il suo contratto e lo dice all'utente. L'emendamento di `plans/M3a.md` riga 243 resta non applicato per questo motivo; il drizzle resta F-STK-06 in M6.e.

**Rettifica (deciso dal coordinatore, punto 74 b).** La caratterizzazione con RCD non si fa: non esiste una specifica di RCD fuori dal codice GPL-3.0, e nessun harness derivato da quel codice entra nel repository. D3 caratterizza solo i candidati ammessi di C-03 (§4.1); il divario con un metodo edge-aware resta non misurato, limite dichiarato in C-03 §9.6. Malvar-He-Cutler esce dai candidati per brevetto attivo (punto 74 a).

**Domanda.** Il metodo P0 del debayer è un kernel lineare a pesi fissi (ADR-09.b) o un metodo edge-aware come RCD, con il drizzle CFA per lo stacking?

**Fatti.**
- `plans/M3a.md` riga 243, «Emendamenti alle slice successive (prima del loro codice)»: «M3.d: debayer edge-aware (RCD) come default più CFA/Bayer drizzle per lo stacking; il bilineare a pesi fissi resta per la varianza esatta (ADR-09)». La sezione viene dalle «Correzioni dall'audit dei componenti (30 ottobre 2026, regola «Componenti» di AGENTS.md)» (`plans/M3a.md` riga 227). `STATO.md` riga 25: «Più avanti, non acquisiti: … emendamenti M3.d/M3.g».
- `AGENTS.md` riga 17, regola «Componenti» del proprietario: per ogni componente, «algoritmo, metodo» compresi, «si sceglie il migliore disponibile … Mai un ripiego scelto perché più comodo, più piccolo o con licenza incerta».
- C-03 campo 4 (piano attivo riga 1394): «Nearest, bilineare, edge-aware, metodi frequenziali. La scelta si basa su errore colore, aliasing e risoluzione, non su preferenza estetica»: edge-aware è fra le alternative da scegliere sulle metriche.
- ADR-09.b §b.2 riga d (`docs/contracts/ADR-09-algoritmi.md` riga 36), contratto approvato: «Interpolazione lineare a pesi fissi per fase CFA … Un solo kernel P0, scelto in C-03 secondo §b.1. Motivo: con righe fisse varianza e blocco fra canali sono esatti (ADR-17.b §b.1, §b.4); con pesi che dipendono dai dati (metodi edge-aware) sarebbero solo a pesi congelati, con errore non misurato (ADR-17.b §b.13)».
- ADR-09.b §b.1 (righe 20-21): una sola formulazione P0 per famiglia; un metodo con un altro modello è un'altra formulazione e senza contratto approvato non entra in implementazione.
- ADR-03.b §b.3 (riga 311) e §b.11 (riga 425): `fixed_weight_approximation` ha errore non misurato; C-03 lo misura, con soglia fissata prima, prima di ammettere in P0 un metodo di quella classe.
- Drizzle: F-STK-06, P1, stadio M6.e (piano attivo riga 1871, registro riga 3209); §5.5 (riga 437) lo tiene P1; ADR-17.b «Fuori» (riga 113) lo assegna a C-06.

**Opzioni.**
- A. Si segue ADR-09.b: P0 = un kernel lineare a pesi fissi scelto in D3 fra candidati lineari (nearest, bilineare, Malvar-He-Cutler, filtri lineari fissi in frequenza). RCD resta fuori da P0; il drizzle resta F-STK-06 in M6.e. L'emendamento di `plans/M3a.md` riga 243 si chiude come non applicato, con questo motivo.
- B. Si emenda ADR-09.b per una seconda formulazione P0 edge-aware: C-03 deve misurare l'errore della varianza a pesi congelati (Monte Carlo con soglia preregistrata) e il blocco fra canali diventa approssimato; il drizzle resta comunque P1.
- C. RCD come unico P0, senza varianza esatta.

**Raccomandazione: A, con RCD misurato in D3 come riferimento di caratterizzazione.** È il contratto approvato e l'unica forma in cui varianza, blocco fra canali e righe per M3.g sono esatti (T-M3C-VAR-05, 06 li assumono). La regola «Componenti» (`AGENTS.md` riga 17) e C-03 campo 4 chiedono però di scegliere il metodo sulle metriche, con l'edge-aware fra le alternative: per questo D3 misura anche RCD con la stessa definizione delle metriche dei candidati lineari (immagine d'uscita contro la verità della scena, L8 A), perché RCD non ha risposta polifase né oracle razionale (classe C, fuori da P0, solo nell'harness di test e sulle fixture di sviluppo, scritto da una descrizione pubblica e non da codice GPL; la fonte primaria di RCD va individuata e letta in D0b). Se il divario di RCD sul miglior candidato lineare supera il margine scritto in D1, il coordinatore propone l'opzione B come unità P1 con il suo contratto e lo dice all'utente; altrimenti la scelta lineare è anche la migliore sulle metriche. B costa una seconda formulazione, la misura Monte Carlo dell'errore a pesi congelati e l'emendamento di un ADR approvato. C viola ADR-09.b e ADR-03.b.

---

## L2. Ammissione dell'ingresso del debayer

**DECISA: A, coordinatore, punto 69 (`docs/decisions/M3-interfacce.md`).** Riga `demosaic` in ADR-03.b §b.14: layout `cfa`, fase `calibrated`, linearità `linear`; `raw` e `prestacked` danno `op.phase_blocked`; origine dell'ingresso nella provenance; un master è fermato con un codice di C-03; nero non sottratto ammesso e propagato da `merge_measure`. Scritta in D0a.

**Domanda.** Quali immagini il debayer accetta (fase, linearità, origine, ruolo) e con quali codici si ferma?

**Fatti.**
- La tabella delle operazioni di ADR-03.b §b.14 (`ADR-03-pixel-maschere.md`, sezione §b.14) ha `calibrate_light`, `calibrate_master_raw`, `calibrate_master_prepared`; nessuna riga per il debayer. Nel codice `operation_kind` (`src/core/include/astro/operations.hpp:14-24`) non ha un valore per il debayer.
- C-03 campo 2 (piano attivo riga 1392): «CFA con pattern noto, offset e rotazione dichiarati, dopo le correzioni disponibili o un passthrough esplicito senza master. Dati lineari e limiti radiometrici dichiarati. Mono e RGB non passano da questo operatore.»
- §9.5 riga 1274: «F-CAL-08 accetta le correzioni o il passthrough scelti prima dell'esecuzione e registrati nel ledger. Dopo un errore non passa al passthrough né a un'altra calibrazione.»
- Il passthrough è la ricetta 000 `light.none` + `flat.none` del nodo di calibrazione `.b` (ADR-16.b §b.6 riga 275), con fase d'uscita `calibrated` (§b.5 riga 258). La calibrazione `.b` accetta solo light in fase `raw` (`calibrate_light`, ADR-03.b §b.14).
- `process_phase` ∈ {`raw`, `calibrated`, `prestacked`} (`image.hpp:21`).
- ADR-17.b §b.8 (riga 299): il debayer non accetta un ingresso `marginal` (`var.marginal_input`).
- Un light RAW con `light.none` lascia il nero non sottratto: `known_not_removed` (ADR-16.b riga 231), codice `calib.offset.known_not_removed` in `measure`. Il nero può differire per posizione del periodo CFA (C-01.b §10, voce `light_offset` per posizione).

**Opzioni.**
- A. Riga nuova `demosaic` nella tabella di ADR-03.b §b.14: layout `cfa`, fase `calibrated`, linearità `linear`; `raw` → `op.phase_blocked` (il passthrough si sceglie a priori come ricetta 000 nel nodo di calibrazione, mai nel debayer); `prestacked` → `op.phase_blocked` (limite dichiarato). Origine: uscita di un nodo di calibrazione del progetto oppure FITS in fase `calibrated` dichiarata (header `ASTRPHAS` o dichiarazione), con l'origine nella provenance. Ruolo: un master (descrittore di master, o `IMAGETYP` di un ruolo di calibrazione) → stop con un codice di C-03. Nero non sottratto: ammesso, codice propagato da `merge_measure`, comportamento del kernel sugli offset per posizione verificato da T-M3D-KER-01.
- B. Come A, ma solo uscite di un nodo di calibrazione del progetto: un CFA calibrato da un altro software non si può debayerizzare (la calibrazione `.b` lo rifiuta perché non è `raw`).
- C. Il debayer accetta anche `raw`, con un parametro «passthrough» nella propria ricetta.

**Raccomandazione: A.** Mantiene la regola «calibrazione prima, passthrough scelto a priori» (un CFA `raw` passa sempre da un nodo di calibrazione, anche 000) senza chiudere la porta ai CFA calibrati altrove, che ADR-17.b §b.1 tratta già come sorgenti. C sposta il passthrough fuori dal ledger della calibrazione, contro §9.5. B è più stretto senza un motivo scientifico. Fase dell'uscita del debayer: `calibrated`, copiata (ADR-03 non ha una fase «debayerizzata»; la presenza di `demosaic` la distingue). Impatto: `operation_kind` nuovo, `require_operation_allowed` (chiamanti in `calibration_analysis.cpp`, `calibration.cpp`, `calibration_job.cpp`, `master.cpp`, `operations.cpp`; test `test_calibration_analysis_u6`, `test_import`, `test_inventory`), tabella `preflight_table` invariata (le righe di §b.14 non vi entrano, `operations.hpp:10-12`). Emendamento di ADR-03.b §b.14 in D0a. Le altre condizioni del campo 2 di C-03 hanno lacune proprie: rotazione e orientamento in L14, limiti radiometrici in L15, varianza con portata assente in L16.

---

## L3. «Pattern incoerente col crop»

**DECISA: A, coordinatore, punto 69 (`docs/decisions/M3-interfacce.md`).** Due controlli: (1) light RAW, pattern e offset di `cfa` contro il record del decoder nella provenance del nodo `.b`, differenza → stop; (2) FITS, offset riferiti al pixel (0, 0) dell'immagine, `roi_x` e `roi_y` fuori dal pattern, limite dichiarato. Non si adotta lo stop su `XORGSUBF` o `YORGSUBF` dispari (opzione D).

**Domanda.** Che cosa verifica il debayer per fermarsi su un pattern incoerente col crop, e su quali dati?

**Fatti.**
- Gate di `plans/M3.md` riga 78: «pattern ignoto o incoerente col crop → stop». Fixture di riga 104: «crop a offset dispari»; guasto iniettato: «Pattern ignoto, crop incoerente». ADR-09.b §b.5 riga 122: «Pattern ignoto e crop incoerente B».
- Nessun operatore del prodotto ritaglia un'immagine prima del debayer: il crop di M3.a è l'area visibile del decoder, dichiarata come geometria (ADR-08.b §2.3, righe 70-74); il pattern è ricavato da `filters` sulla cella all'origine dell'area visibile e LibRaw riallinea `filters` dopo l'arrotondamento dei margini dispari (H2, riga 75); la provenance registra crop `{x0, y0, w, h}` e parità dei margini.
- Lo stato del decoder non arriva al debayer: un'operazione con fase diversa da `raw` non lo copia, lo consuma e lo registra nella provenance (ADR-03.b §b.2).
- FITS: `BAYERPAT` non riconosciuto → `fits.bayer_pattern` (`fits_header.cpp:202`); offset da `XBAYROFF`/`YBAYROFF` o dichiarati, con conflitto già fermato da `resolve_offset` (`fits_header.cpp:250-251`); `XORGSUBF`/`YORGSUBF` letti come `roi_x`, `roi_y` (ADR-03.a riga 61), senza una regola che li leghi al pattern.
- `cfa_layout` rappresenta solo i quattro pattern Bayer con offset 0 o 1 (`image.hpp:22-34`): X-Trans non è rappresentabile.
- ADR-03.a riga 63: un FITS con `BAYERPAT` senza offset né nell'header né dichiarati si ferma già alla lettura (`metadata_missing`, `fits.bayer_offset_missing`); gli offset «si riferiscono ai dati come memorizzati». Ogni CFA FITS che arriva al debayer ha quindi offset espliciti, scritti o dichiarati da qualcuno: è il fatto che rende accettabile il limite dell'opzione A su `XORGSUBF`/`YORGSUBF`.

**Opzioni.**
- A. Due controlli. (1) Light RAW: il pattern e gli offset di `cfa` dell'immagine calibrata devono coincidere con quelli ricavati dal record del decoder del light (pattern dopo il crop, parità dei margini, `cfa_color_index`) nella provenance del nodo di calibrazione; differenza → stop. (2) FITS: gli offset sono quelli dell'header o della dichiarazione, riferiti al pixel (0, 0) dell'immagine; `roi_x`, `roi_y` non entrano nel pattern (limite dichiarato: nessuna convenzione standard lega `XORGSUBF` a `BAYERPAT`). Fixture del crop dispari: DNG con `ActiveArea` a origine dispari (T-M3A-RAW-01) e FITS con `XBAYROFF = 1`; guasto: provenance del decoder con pattern alterato.
- B. Solo `cfa` presente e valido; nessun controllo sul crop (il decoder lo garantisce già).
- C. Come A, più una regola che compone `roi_x`, `roi_y` con gli offset per i FITS.
- D. Come A, più uno stop per i FITS con `XORGSUBF` o `YORGSUBF` dispari (codice di C-03): un sottoquadro a origine dispari è il caso in cui un offset riferito al sensore e uno riferito ai dati divergono.

**Raccomandazione: A.** Il controllo (1) è l'unico che un dato reale del prodotto può far fallire (un pattern alterato fra decoder e calibrazione) e usa solo campi già registrati; B non verifica niente oltre il tipo e non soddisfa il gate; C inventa una convenzione per `XORGSUBF` che nessuna fonte fissa. D è più prudente di A ma ferma anche i file corretti, i cui offset sono già riferiti ai dati come memorizzati (ADR-03.a riga 63) e quindi validi qualunque sia `XORGSUBF`; resta l'alternativa se il coordinatore preferisce non fidarsi dell'offset dichiarato da chi ha scritto il file. Interfaccia con M3.c: richiesta a C8 di scrivere il record del decoder del light nella provenance del nodo `.b` in forma leggibile, **accolta dal coordinatore (punto 30)**: C8 del piano M3.c riconciliato scrive i campi della riga «Crop e geometria CFA» di ADR-08.b §2.9 (pattern risultante, crop con la parità dei margini, `cfa_color_index`, `flip`), prova T-M3C-PROV-01; il controllo (1) è quindi verificabile. (Testo della bozza; la decisione è in testa a questa lacuna.)

---

## L4. Bordi e vicini invalidi

**DECISA: A, con la riga di un campione d'uscita invalido = (i), coordinatore, punto 69 (`docs/decisions/M3-interfacce.md`).** Unione dei bit dei campioni del supporto, supporto fuori immagine → bit 9, campione e varianza NaN sui piani invalidi, nessuna rinormalizzazione; `demosaic_rows` su un campione d'uscita invalido si ferma con errore tipizzato `invalid_input` (codice di C-03), mai una riga vuota e mai `std::optional`.

**Precisazione (C-03 §7 e §15, precisazione 2; la giudica la review di C-03).** In un'immagine alta una riga (N×1 in larghezza×altezza) un supporto tutto orizzontale, come Gr → R di `K-BIL`, è completo e il campione è valido; vale la regola generale (bit 9 solo se il supporto esce dall'immagine), non «ogni campione interpolato ha il supporto incompleto».

**Domanda.** Che cosa fa il kernel quando il supporto esce dall'immagine o contiene campioni invalidi?

**Fatti.**
- ADR-03.b §b.3 (riga 312): «Un campione invalido della CFA non entra mai nei pesi con il suo valore: o il metodo lo esclude con una regola dichiarata in C-03, o il campione di uscita eredita l'unione dei bit (regola T-M2E-14 di ADR-03.a) ed è invalido.»
- ADR-03.b §b.6 (riga 346): bit 9 `support_incomplete` per «bordo dell'immagine fuori dal kernel, vicini validi insufficienti secondo la regola dichiarata dall'operatore (debayer, resampling)».
- ADR-09.b riga d: pesi che non dipendono dai dati. Pesi rinormalizzati sui vicini validi dipendono dalla maschera, non dai valori: la riga resta fissa dato la maschera, ma ogni configurazione di maschera è un kernel diverso.
- C-03 campo 3: «Non affidabile con … pixel invalidi estesi».

**Opzioni.**
- A. Unione dei bit dei campioni del supporto per ogni piano (il piano misurato dipende solo dal proprio campione se `measured_preserved`); supporto fuori immagine → bit 9 sul piano; campione e varianza NaN su ogni piano invalido. Nessuna rinormalizzazione.
- B. Riflessione ai bordi (pesi fissi diversi per le righe e colonne di bordo, dichiarati in C-03) più unione dei bit all'interno.
- C. Rinormalizzazione dei pesi sui vicini validi, con bit 9 sotto un minimo di vicini dichiarato.

**Raccomandazione: A.** È la regola già scritta in ADR-03.b, esatta per la varianza e le righe, e non introduce kernel dipendenti dalla maschera. Costo da dichiarare in C-03 e nel record: dilatazione delle maschere (raggio del kernel) attorno a saturi e invalidi, misurata come caratterizzazione. B e C si possono proporre dopo, con le loro righe e i loro test, come emendamento di C-03. Casi degeneri chiesti da `PLANS.md` (riga 18, «casi degeneri»): con A un'immagine più stretta o più bassa del supporto del kernel, 1×N o N×1 non si ferma: ogni campione interpolato ha il supporto incompleto e porta il bit 9, i campioni misurati restano validi; le dimensioni dispari non cambiano la regola. Casi in T-M3D-MSK-01.

**Riga di un campione d'uscita invalido** (tipo «riga», piano §6.1; da decidere prima dell'unità del contratto, D0b). Con A un campione interpolato con un vicino invalido o col supporto incompleto è NaN con la maschera accesa. Opzioni: (i) `demosaic_rows` si ferma con un errore tipizzato (`invalid_input`, codice di C-03); (ii) restituisce `std::optional` assente; (iii) restituisce una riga vuota. Raccomandazione: (i). Una riga vuota dichiara un campione che non dipende da nessun ingresso, cioè con varianza nulla: un dato sbagliato che sembra giusto (NC-21). (ii) è esplicita ma sposta su ogni consumatore un controllo che la maschera fa già: M3.g e M3.h leggono la maschera prima di chiedere la riga. Caso in T-M3D-ROW-01.

**Blocca** G7 di M3.g (composizione delle righe del debayer) e, tramite G7, H7a e H7c di M3.h. Da decidere prima di D0b.

---

## L5. Chi introduce `variance_scope` e quando

**DECISO DAL COORDINATORE** (`docs/decisions/M3-interfacce.md`, punti 1, 17 e 19, 11/11/2026). Tipo `variance_scope`, keyword `ASTRVSCP`, validazione e portata `independent` sulle uscite della calibrazione `.a`, `.b` e dei master (versioni dei nodi aumentate, nodi `stale` dichiarati) sono di M3.c: `.a` e master nell'unità C4v prima di C5 (piano M3.c, C4v), `.b` in C5; la linea di base di «T-M2E con uscite `.a` bit-identiche» si fissa dopo C4v. M3.d tiene i tipi `demosaic`, il blocco `channel_covariance`, l'HDU `CHANCOV` e lo stop del debayer su ingresso `marginal`, e dichiara la dipendenza dal codice di M3.c. Nessuno stop `var.marginal_input` nel master: il master rifiuta già ogni ingresso con varianza (`master.input_variance`, punto 19). T-M3A-TYP-06 si divide: parte `.a`/`.b`/master a M3.c, parte debayer a M3.d (D4a, D7). T-M3A-TYP-16 (punto 17): i casi che chiedono solo `variance_scope` a C4v, i casi con `demosaic` (OB-20 casi 3-6) a D4a.

Effetto sul piano: D4a ridotta ai tipi `demosaic` (§5, §6.1, §7).

---

## L6. Residenza a blocchi con alone e digest consumato

**DECISA: A, coordinatore, punto 69 (`docs/decisions/M3-interfacce.md`).** Residenze `intera` e `blocchi` dichiarate prima dell'esecuzione; nei blocchi il task legge le righe d'alone rileggendo per intero, con `read_tile`, i blocchi di P0 che le contengono, ogni byte verificato contro il digest del proprio blocco. Scritta in ADR-06 come regola generale per ogni operatore a blocchi con supporto a raggio fisso sulla stessa griglia (D0a; le trasformazioni geometriche scrivono la propria regola); verifica T-M3BASE-11 nella variante a blocchi (D8).

**Domanda.** Come legge il job del debayer un'immagine più grande del budget, visto che ogni riga d'uscita dipende da righe vicine dell'ingresso?

**Fatti.**
- ADR-06 «Lettura a blocchi degli ingressi» (`ADR-06-budget-scheduler.md` righe 247-256): passata P0 dell'intero file con SHA-256 di ogni blocco registrato; ogni lettura successiva di un blocco ha lo SHA-256 uguale a quello di P0, altrimenti `integrity`, `input.consumed_digest` (`fits_blocks.cpp:347`). Il testo parla di blocchi che non si sovrappongono.
- `read_fits_rows(input, layout, y0, rows, …)` (dichiarata in `src/core/include/astro/fits.hpp:173`, definita in `fits.cpp:821`) legge finestre di righe arbitrarie, senza verifica del digest. La lettura verificata contro il digest di P0 passa da `read_tile` (`src/core/include/astro/fits_blocks.hpp:61`), che legge un blocco intero di P0.
- Il kernel ha raggio 1 (bilineare) o 2 (Malvar-He-Cutler 5×5): un blocco di righe d'uscita richiede `r` righe sopra e sotto. Rettifica (punto 74 a; C-03 §4.1): i candidati sono `K-BIL` (`r` = 1), `K-FS3` (2) e `K-FS11` (6); Malvar-He-Cutler è escluso. La regola dell'alone vale per ogni `r`.
- ADR-06 ha un modello di memoria per la calibrazione a blocchi e per il master (R2.r), nessuno per un operatore con supporto spaziale.
- Base comune (`plans/M3.md` riga 39-45): una slice non modifica i confini; se serve, il difetto è della base.

**Opzioni.**
- A. Due residenze dichiarate prima dell'esecuzione, `intera` e `blocchi`. Nei blocchi, il task legge le righe del proprio blocco più l'alone leggendo per intero, con `read_tile`, i blocchi di P0 che le contengono (ogni byte verificato contro il digest del suo blocco di P0, senza cambiare la regola); il modello di memoria conta l'alone. Estensione di ADR-06 in D0a, nessun cambio del lettore.
- B. Solo residenza `intera` in P0, con il limite dichiarato (immagini oltre il budget → stop di budget).
- C. Blocchi di P0 definiti con l'alone (digest su regioni sovrapposte): cambia la passata P0 del lettore, confine condiviso con la calibrazione.

**Raccomandazione: A.** Non tocca il lettore né la regola del digest (ogni byte resta verificato contro il proprio blocco di P0); il costo è una rilettura dei blocchi vicini, misurabile nei benchmark. B introduce un limite che la calibrazione non ha. C modifica un confine della base per un solo operatore. Verifica: T-M3BASE-11 nella variante a blocchi, con un byte cambiato in una riga d'alone (D8).

**Riconciliazione delle interfacce (richiesta di M3.l e M3.m).** I piani M3.l (AT1, offerta f) e M3.m (SH7, E4) riusano «la regola del digest consumato sulle righe d'alone di ADR-06 fissata da M3.d (D8, L6)» come regola, non come codice del debayer. Con l'opzione A, D0a la scrive in ADR-06 come regola generale per ogni operatore con supporto spaziale letto a blocchi, non solo nella sezione del job del debayer; la verifica resta T-M3BASE-11 nella variante a blocchi (D8). Nessun cambio dell'opzione raccomandata.

**Blocca** AT1 (offerta f) di M3.l e SH7 di M3.m, che citano la regola. Da decidere prima di D0a.

---

## L7. Percorso AVX2 del kernel

**DECISA: A, coordinatore, punto 69 (`docs/decisions/M3-interfacce.md`).** Codice scalare comune ai due percorsi; verifica con `ASTRO_TEST_SIMD=avx2` sulle stesse attese; un kernel AVX2 dedicato è un'unità separata col suo confronto e il suo bound.

**Domanda.** Il debayer ha un kernel AVX2 proprio?

**Fatti.** ADR-07.a: due percorsi dichiarati, `simd` nella ricetta, percorso nel campo `backend` del nodo e nella chiave; ogni percorso ha il bound della propria sequenza. Precedente: decisione «Kernel dei due percorsi» di B5 (`docs/decisions/M3b-lacune.md`) e raccomandazione L5 di `docs/decisions/M3c-lacune.md`: codice scalare comune ai due percorsi, verifica con `ASTRO_TEST_SIMD=avx2` sulle stesse attese.

**Opzioni.** A. Codice scalare comune ai due percorsi, come B5. B. Kernel AVX2 dedicato con confronto fra percorsi (come T-M2R5-02).

**Raccomandazione: A.** Identità fra percorsi per costruzione; un kernel AVX2, se servirà alle prestazioni, è un'unità separata col suo confronto e il suo bound.

---

## L8. Metriche, riferimento e margine delle soglie P, criterio di scelta

**DECISA: A, con A-art, coordinatore, punto 69 (`docs/decisions/M3-interfacce.md`).** Metriche definite sull'immagine d'uscita contro la verità della scena, con la stessa formula per ogni metodo; riferimento = la stessa metrica del bilineare calcolata dall'oracle, margine in C-03; criterio di scelta fissato prima del confronto (fra i candidati entro le soglie di aliasing e risoluzione, errore colore minimo); artefatti come metrica P su fixture a gradino (A-art), non classe C. I numeri li fissa D0b e li congela D1.

**Domanda.** Come si definiscono errore colore, aliasing e risoluzione, con quale riferimento e margine, e con quale regola si nomina il metodo?

**Fatti.**
- ADR-09.b §b.5 riga 122 (criteri del campo 9 di C-03): «Implementazione E: l'oracle applica il kernel in aritmetica razionale, con 0 sui casi esatti. Errore colore, aliasing e risoluzione P, calcolati in modo deterministico dalla risposta del kernel sulla fixture.»
- Classe P (§b.3, righe 83-88): soglia = riferimento derivato dal modello della fixture (per esempio «risposta analitica», «metrica della baseline no-op») × margine scelto e scritto prima della misura.
- §b.1 (righe 23-27): metriche, soglie, fixture e criterio fissati prima del confronto; confronto su fixture di sviluppo con generatori o seed disgiunti da quelli del gate.
- Il dato è lineare e prima di ogni trasformazione di colore (C-03 campo 6: guadagni di canale separati): uno spazio colore percettivo non è applicabile in M3.d.
- Un kernel lineare periodico ha una risposta polifase calcolabile in forma chiusa. La scena band-limited non ha però valori razionali (campioni di sinusoidi e chirp irrazionali salvo poche frequenze): l'oracle E del kernel parte dai valori f32 della CFA presi come razionali esatti, mentre la verità della scena per le metriche è in f64 o `long double` con un bound derivato, oppure in classe D (ADR-09.b riga 67).
- C-03 campo 9 elenca gli artefatti fra le metriche del gate («errore colore, aliasing, risoluzione, artefatti. Gate M3»). ADR-09.b riga 96: la classe C «è ammessa solo per una grandezza dichiarata come limite nel contratto e non richiesta da un gate del piano».

**Opzioni.**
- A. Metriche definite sull'immagine d'uscita contro la verità della scena sulla fixture, con la stessa formula per ogni metodo, calcolate in modo deterministico: errore colore = RMS per canale e dei rapporti `R/G`, `B/G` contro la scena sui pixel interni; aliasing = energia cromatica spuria su zone plate acromatico, rapporto con l'energia di luminanza, per banda di frequenza; risoluzione = frequenza a cui il rapporto fra l'ampiezza della luminanza d'uscita e quella della scena scende a metà, lungo gli assi e le diagonali. Per un kernel lineare l'immagine d'uscita è quella dell'oracle E, e la risposta polifase analitica dà lo stesso valore entro il bound di D1: è il controllo indipendente, non la definizione. Per RCD (caratterizzazione di D3, L1), che non ha risposta polifase né oracle razionale, la stessa formula si applica alla sua immagine d'uscita. Riferimento = la stessa metrica del kernel bilineare calcolata dall'oracle; margine scritto in C-03. Criterio di scelta: fra i candidati entro le soglie di aliasing e risoluzione, quello con errore colore minimo. Al gate: metrica calcolata sull'uscita del prodotto uguale a quella calcolata sull'uscita dell'oracle E, entro la tolleranza a intervalli derivata in D1 (propagazione dell'intervallo per campione di T-M3D-KER-01 nella formula della metrica), ed entro la soglia P.
- B. Riferimento ideale (ricostruzione perfetta della scena band-limited, errore 0) con soglie assolute.
- C. Metriche percettive (ΔE dopo una trasformazione di colore dichiarata).

Per gli artefatti, sottoscelta:
- A-art. Metrica P degli artefatti: overshoot e zipper su fixture a gradino (bordo netto acromatico e cromatico a varie orientazioni), cioè massimo scarto oltre l'inviluppo dei due livelli e energia alternata di periodo 2 lungo il bordo, calcolati in modo deterministico sull'immagine d'uscita con la definizione di A; riferimento = la stessa metrica del bilineare, margine in C-03.
- B-art. Artefatti come limite dichiarato con motivo, fuori dal gate: divergenza da C-03 campo 9, da registrare nel piano (§12) e approvare nella review di D0b; la classe C è ammessa solo così (ADR-09.b riga 96).

**Raccomandazione: A, con A-art.** Riferimento derivato e verificabile, criterio fissato prima, metriche calcolate in modo deterministico dall'uscita sulla fixture come chiede ADR-09.b, con una sola definizione per i candidati lineari e per RCD. B dà soglie assolute senza un riferimento derivato (la classe P lo richiede). C presuppone un modello colore che arriva in M3.k e M3.q. A-art rispetta il campo 9 (gli artefatti restano nel gate) con lo stesso schema delle altre metriche; B-art toglie una metrica del gate senza una ragione scientifica. La classe C non è ammessa per una metrica del gate (ADR-09.b riga 96). I numeri (bande, margini, fixture a gradino) li fissa D0b e li congela D1.

---

## L9. Coverage in ingresso e varianza assente

**DECISA: A, coordinatore, punto 69 (`docs/decisions/M3-interfacce.md`).** Coverage in ingresso → stop con un codice di C-03 prima di ogni calcolo; varianza assente → uscita senza varianza, senza `variance_scope` e senza blocco, con `variance.absent` derivato da `measure_limits`.

**Domanda.** Cosa fa il debayer con un ingresso che porta una coverage, o che non ha varianza?

**Fatti.**
- C-03 campo 7: «Pixel CFA invalidi, saturazione, bordi e coverage.» L'uscita della calibrazione non ha coverage (bozza M3.c, C5; C-01.b C7.3: `calib.coverage_input` nel preflight). La coverage arriva con M3.g (T-M3A-TYP-07) e non è ancora nel codice.
- ADR-17.b §b.4: ogni `rgb` con varianza prodotto da un operatore porta il blocco fra canali; senza varianza non c'è blocco. ADR-03.b §b.4: `variance_scope` presente solo con `variance`.

**Opzioni.** A. Coverage in ingresso → stop con un codice di C-03 prima di ogni calcolo (come `calib.coverage_input`); varianza assente → uscita senza varianza, senza `variance_scope` e senza blocco, con `variance.absent` derivato da `measure_limits`. B. Coverage propagata con le righe del kernel.

**Raccomandazione: A.** Nel percorso P0 una CFA con coverage non esiste prima di M3.g; propagarla sarebbe codice senza un caso d'uso né un contratto (la coverage è frazione geometrica, C-06). Lo stop si verifica in T-M3D-ADM-01 con un'immagine costruita a mano.

---

## L10. Dato reale PUB-CFA-01: linearità e unità non dichiarate

**DECISA: A, coordinatore, punto 69 (`docs/decisions/M3-interfacce.md`).** Dichiarazioni esplicite nel test (`lin = linear`, `unit = adu`, origine `declared`, `saturation_adu` compreso) sul light prima della calibrazione 000, con il limite «dichiarazione, non attestazione della fonte» e «pattern dall'header, non verificato in modo indipendente» nel record di D11; nessuna verità dei canali (classe R).

**Domanda.** Come entra PUB-CFA-01 nella calibrazione 000 e nel debayer, visto che l'header non dichiara linearità e unità?

**Fatti.** `docs/datasets/PUB-CFA-01.md`: FITS BITPIX 16, `BAYERPAT = 'GRBG'`, senza `XBAYROFF`, `YBAYROFF`, `BUNIT`, `LINEAR`; l'import dichiara offset (0, 0) e fase `raw`; la linearità resta `unknown`. Header letto in sola lettura (`data/public/zenodo-17843622/first_sub.fits`, prime 2880·10 byte): anche `SATURATE` e `ROWORDER` mancano; `XORGSUBF = YORGSUBF = 0`; `BZERO = 32768`, `BSCALE = 1`; `CREATOR = 'ZWO Seestar S30'`. La calibrazione `.b` richiede `linear` e unità `adu` per il light (ADR-16.b §b.2; ADR-03.b §b.14). Il pattern GRBG è dell'header di quel dispositivo; «verifica per camera in M3.d». Il file non contiene una verità del pattern indipendente dall'header, né un orientamento dichiarato (L14), né un limite radiometrico (L15).

**Opzioni.** A. Dichiarazioni esplicite nel test (`lin = linear`, `unit = adu`, origine `declared`), con il limite «dichiarazione, non attestazione della fonte» nel record; nessuna verità dei canali (classe R). B. Uso solo per il pattern, senza calibrazione: il debayer lo rifiuta (`raw`), quindi solo un test di stop.

**Raccomandazione: A.** È l'uso previsto dal piano (`plans/M3.md`, «Dati pubblici e blocchi»: «In M3 solo l'uso per il debayer (d)») e prova la catena col passthrough su un dato reale. Le dichiarazioni del test, sul light prima della calibrazione 000, comprendono anche `saturation_adu` (per esempio il massimo rappresentabile di BITPIX 16 con `BZERO = 32768`, 65535 ADU, origine `declared`; è una dichiarazione, non la saturazione misurata del sensore, limite nel record): la calibrazione valuta la saturazione e la voce «saturazione valutata» del nodo `.b` è `true`, che ammette l'ingresso secondo L15. L'orientamento segue L14 (`ROWORDER` assente). La «verifica per camera» non è una verifica: confrontare l'header con il record del dataset, che lo copia, non prova il pattern. Si dichiara come limite nel record di D11 («pattern dall'header, non verificato in modo indipendente»); una verifica vera richiederebbe un riferimento esterno del dispositivo, che non è fra i dati acquisiti.

---

## L11. Forma della dichiarazione del rinvio di X-Trans

**DECISA: A, coordinatore, punto 69 (`docs/decisions/M3-interfacce.md`).** Il rinvio di X-Trans si dichiara nel campo 10 di C-03 e nei suoi limiti (testo scritto da D0b) e nei rinvii del piano (§12); T-M3D-XT-01 verifica gli stop esistenti (`raw.xtrans`, `fits.bayer_pattern`) sul percorso che porterebbe al debayer. Nessun codice proprio del debayer per X-Trans. Nessun testo normativo esistente da emendare in D0a.

**Domanda.** Dove e come si dichiara che il debayer X-Trans è rinviato?

**Fatti.** F-CAL-08 (riga 1847): «X-Trans può essere rinviato con dichiarazione esplicita». Il decoder si ferma già su X-Trans (`raw.xtrans`, `raw_decode.cpp:188`; ADR-08.b riga 81; T-M3A-RAW-03 e 09). `cfa_layout` non rappresenta X-Trans; un FITS con `BAYERPAT` non Bayer si ferma alla lettura (`fits.bayer_pattern`). Nessuna milestone del registro consegna il debayer X-Trans (piano attivo riga 554, colonna «dopo»).

**Opzioni.** A. Dichiarazione nel campo 10 di C-03 e nei suoi limiti, voce nei rinvii del piano, e T-M3D-XT-01 che verifica gli stop esistenti sul percorso che porterebbe al debayer. B. In più un codice proprio del debayer (`demosaic.xtrans_deferred`).

**Raccomandazione: A.** Il codice di B non è raggiungibile: un'immagine X-Trans non arriva mai al debayer perché il tipo non la rappresenta. Un codice irraggiungibile non si può provare.

---

## L12. `max_file_bytes` con l'HDU `CHANCOV`

**DECISO DAL COORDINATORE** (`docs/decisions/M3-interfacce.md`, punti 2 e 30). 26 byte per campione quando entra `CHANCOV` (M3.d, D5: `2^28 · 26 + 16 MiB = 6 672 MiB`); 34 byte quando entra l'HDU `COVERAGE` (M3.g, G10: `2^28 · 34 + 16 MiB = 8 720 MiB`).

Effetto sul piano: D0a ha emendato ADR-03.b §b.8 (i 26 byte erano attribuiti a `COVERAGE`); D5 porta il limite a 26 byte, conta `CHANCOV` nel picco del preflight se l'HDU esiste e riesegue T-M2A-05 sul nuovo confine. T-M3A-TYP-11 (limiti con `COVERAGE`, stadio M3.g) si esegue solo in M3.g, dove nasce l'HDU `COVERAGE`; in M3.d si riesegue T-M2A-05 sul confine a 26 byte (deciso dal coordinatore, punto 30, che precisa il punto 2: la deviazione segnalata dalla bozza è chiusa).

---

## L13. Codice di prodotto di M3.d prima del Gate M3.c

**DECISO DAL COORDINATORE** (`docs/decisions/M3-interfacce.md`, punti 10, 18, 34 e 47 a). Nessuna unità di codice di M3.d si fonde prima del ff del Gate M3.c; documenti, protocollo, fixture, test rossi e codice preparato nel proprio worktree partono prima. Il limite «due slice attive» di `plans/M3.md` riga 140 è sostituito dalla regola del carico. Il Gate M3.c segue il ff di `m3b-gate`, quindi D4a e D5 partono su un albero con B16. I test rossi scritti prima restano nel ramo della loro unità e si fondono col codice (punto 34). Letti per unità (punto 47 a), nessuna unità di codice di M3.d è indipendente dal codice di M3.c (tutte usano `variance_scope` di C4v o il nodo `.b`): la regola resta il ff del Gate M3.c.

Effetto sul piano: ordine e fasi di §5; impatto di §2 da ricalcolare sull'albero dopo il ff del Gate M3.c.

---

## L14. Rotazione e orientamento contro il pattern dichiarato

**DECISA: A, coordinatore, punto 69 (`docs/decisions/M3-interfacce.md`).** Pattern e offset riferiti ai dati come memorizzati (ADR-03.a riga 63, estesa per iscritto a `BAYERPAT` in C-03); `ROWORDER` presente e diverso da `TOP-DOWN` → stop prima di ogni calcolo con un codice di C-03; assente o `TOP-DOWN` → ammesso con il limite nel record e nel report; `flip` del decoder registrato nel report, mai applicato né stop.

**Domanda.** Come rispetta il debayer la condizione «offset e rotazione dichiarati» di C-03 campo 2 e «riconosce pattern, offset e rotazione» di §8.4, visto che un pattern letto con l'orientamento sbagliato cambia colore a ogni riga?

**Fatti.**
- C-03 campo 2 (piano attivo riga 1392): «CFA con pattern noto, offset e rotazione dichiarati». §8.4 (riga 968): «Il debayer Bayer riconosce pattern, offset e rotazione; se il pattern non è noto, rifiuta invece di indovinare». F-CAL-08 (riga 1847): «senza applicare pattern errati silenziosamente».
- FITS: ADR-03.a riga 63: `XBAYROFF`/`YBAYROFF` «si riferiscono ai dati come memorizzati»; «`ROWORDER` si registra senza trasformare i dati». Nel codice `frame_metadata::row_order` (`src/core/include/astro/image.hpp:181`, letto da `ROWORDER` in `fits_header.cpp:29`); nessuna regola lega oggi `ROWORDER` a `BAYERPAT`.
- Un capovolgimento verticale di un'immagine di altezza pari scambia le due righe del periodo 2×2 (`RGGB` ↔ `GBRG`, `GRBG` ↔ `BGGR`): se chi ha scritto il file ha riferito `BAYERPAT` a un orientamento diverso da quello dei dati memorizzati, ogni pixel riceve il colore della riga accanto. Nessuna fonte letta dal progetto fissa la convenzione che lega `BAYERPAT` e `ROWORDER` fra i programmi di acquisizione: limite da dichiarare, non da indovinare.
- RAW: ADR-08.b §2.3 (riga 72): «`sizes.flip` si registra come orientamento e non si applica»; il pattern si ricava da `filters` in coordinate dell'area visibile dei dati memorizzati (riga 74) e H2 (riga 75) prova che `FC` dà il colore del campione memorizzato. Il `flip` (`image.hpp:281`, `raw_decode.cpp:506`) non cambia quindi la correttezza del pattern rispetto ai dati, solo la presentazione. Lo stato del decoder è consumato dalla calibrazione e registrato nella provenance (ADR-03.b §b.2).
- PUB-CFA-01 non ha `ROWORDER` (L10).

**Opzioni.**
- A. Pattern e offset sono sempre riferiti ai dati come memorizzati (regola di ADR-03.a riga 63, estesa per iscritto a `BAYERPAT` in C-03). FITS con `ROWORDER` presente e diverso da `TOP-DOWN` (senza distinzione di maiuscole) → stop prima di ogni calcolo con un codice di C-03 (per esempio `unsupported`, `demosaic.row_order`); `ROWORDER = 'TOP-DOWN'` o assente → ammesso, con «pattern riferito ai dati memorizzati, `ROWORDER` assente» come limite nel record e nel report. RAW: `flip` registrato nel report del debayer e non applicato; l'uscita RGB resta nell'orientamento dei dati memorizzati.
- B. Come A, ma con `ROWORDER = 'BOTTOM-UP'` il debayer trasforma il pattern (scambio delle righe del periodo se l'altezza è pari) con la trasformazione dichiarata nel report.
- C. `ROWORDER` ignorato (comportamento attuale per omissione).

**Raccomandazione: A.** Non sceglie una convenzione che nessuna fonte fissa e non applica in silenzio un pattern forse sbagliato: un `ROWORDER` dichiarato diverso dai dati memorizzati ferma, l'assenza resta un limite scritto. B indovina la convenzione di chi ha scritto il file: è proprio la scelta che F-CAL-08 vieta, salvo una fonte primaria per programma che oggi manca (se emergerà, B si propone come emendamento di C-03). C viola F-CAL-08. Casi in T-M3D-PAT-01 (`BOTTOM-UP` → stop con 0 calcoli; `TOP-DOWN` e assente ammessi; light RAW con `flip ≠ 0`: pattern dei dati memorizzati, `flip` nel report). Interfaccia con M3.c: richiesta a C5 di copiare `metadata.row_order` dal light all'uscita `.b`, **accolta dal coordinatore (punto 30)**: C5 del piano M3.c riconciliato la copia (assente nel light, assente nell'uscita; T-M3A-C01-09 esteso), e il `flip` per il report viene dal record del decoder di C8 (T-M3C-PROV-01). Il controllo sulle CFA del progetto è quindi verificabile. (Testo della bozza; la decisione è in testa a questa lacuna.)

---

## L15. Limiti radiometrici dichiarati

**DECISA: A, coordinatore, punto 69 (`docs/decisions/M3-interfacce.md`).** Ammesso solo con la voce «saturazione valutata» del ruolo `light` del nodo `.b` a `true`, oppure, per un FITS importato, con `saturation_adu` presente e un parametro esplicito della ricetta del debayer (`stop` o `marked_upstream`, senza default); altrimenti stop prima di ogni calcolo del kernel; parametro su un ingresso da nodo → `incompatible`.

**Domanda.** Che cosa verifica il debayer per «limiti radiometrici dichiarati» (C-03 campo 2) e che cosa fa se mancano?

**Fatti.**
- C-03 campo 2 (riga 1392): «Dati lineari e limiti radiometrici dichiarati». Campo 7: «saturazione» fra maschere e metadati.
- Nel codice: `frame_metadata::saturation_adu` (`image.hpp:176`) da `SATURATE` (`fits_header.cpp:23`), da `color.maximum` del decoder (`raw_decode.cpp:244`) o dichiarato; la calibrazione la legge nell'analisi (`calibration_analysis.cpp:553`), il master la richiede per `saturated_fraction_max` (`master.cpp:430-437`); bit di maschera `saturated` (`image.hpp:54`).
- Decisione 15 del coordinatore, nella forma di C6 di M3.c (piano M3.c, C6; T-M3C-SAT-01): voce booleana «saturazione valutata» per ruolo nel report della `.b`, artefatto dello stesso nodo dell'immagine calibrata, letta dal nodo `from_node` dell'ingresso. `true`: `saturation_adu` dichiarato e bit `saturated` accesi nelle posizioni che lo superano (ADR-16.a §7, applicata a ogni catena da C-01.b §7); `false`: `saturation_not_evaluated` nel ledger, nessun bit acceso. Un'immagine calibrata letta da file non ha la voce.
- Il debayer con l'unione dei bit (L4, A) propaga `saturated` ai campioni interpolati nel supporto: un pixel saturo senza il bit entra nei pesi come valido. Una voce `false` e un FITS con `SATURATE` ma senza bit `saturated` sono esattamente questo caso: la sola presenza di un fatto o di `saturation_adu` non basta.
- Nessuna fonte letta fissa se il `SATURATE` di un file calibrato altrove si riferisca ai campioni memorizzati o al grezzo prima della calibrazione: il confronto si fa coi campioni memorizzati, limite dichiarato nel record e nel report.
- PUB-CFA-01 non ha `SATURATE` (L10).

**Opzioni.**
- A. Ammesso solo in due casi, altrimenti stop prima di ogni calcolo del kernel con un codice di C-03 (`metadata_missing`, per esempio `demosaic.saturation_not_evaluated`):
  1. ingresso da un nodo `.b` del progetto con la voce «saturazione valutata» del ruolo `light` a `true`;
  2. ingresso da un FITS importato (nessuna voce) con `saturation_adu` presente, con la sua origine (`header` o `declared`), **e** un parametro esplicito della ricetta del debayer che dice come trattare i campioni sopra soglia senza bit `saturated`, senza default: `stop` (il preflight confronta ogni campione valido con `saturation_adu`, con la regola di confronto di ADR-16.a §7; un campione sopra soglia senza bit → stop, `invalid_input`, per esempio `demosaic.unmarked_saturation`, con il conteggio nel contesto; il debayer non marca mai), oppure `marked_upstream` (la marcatura è stata fatta da un nodo o da un programma a monte, dichiarato per nome come origine).
  Voce `false`, nodo senza voce, file senza `saturation_adu`, file senza il parametro → stop. Il parametro su un ingresso da nodo è un conflitto (`incompatible`, codice di C-03), non un'alternativa alla voce. Soglia, origine, ramo seguito e dichiarazione vanno nella provenance e nel report.
- B. Nessun obbligo: limite assente registrato come codice di `measure` e propagato all'uscita.
- C. Il debayer valuta da sé la saturazione con `saturation_adu`, marcando i pixel prima dell'interpolazione.

**Raccomandazione: A** (indicazione del coordinatore nell'arbitraggio dell'11/11/2026; la registra come decisione in D0a). Nessun campione saturo entra nei pesi come valido senza che qualcuno l'abbia dichiarato: la voce `true` dice che la calibrazione ha marcato; per un file, il parametro rende la scelta esplicita e registrata, e il ramo `stop` verifica invece di presumere. B è un default che maschera un dato assente (NC-21). C duplica la valutazione della calibrazione con una soglia di cui, per un file calibrato, non si conosce il riferimento. Dipendenza dal codice di M3.c (C6, decisione 15). Casi in T-M3D-ADM-01: voce `true` → ammesso; voce `false` → stop; file senza `saturation_adu` → stop; file con `saturation_adu` senza parametro → stop; parametro `stop` con un campione sopra soglia non marcato → stop, senza → ammesso; parametro `marked_upstream` con origine → ammesso, provenance e report con la dichiarazione; parametro su un ingresso da nodo → `incompatible`; 0 calcoli del kernel in ogni stop. Per PUB-CFA-01 e per i light di D10 `saturation_adu` si dichiara sul light prima della calibrazione, così la voce del nodo `.b` è `true` (L10).

---

## L16. CFA con varianza e portata assente

**DECISA: B, coordinatore, punto 69 (`docs/decisions/M3-interfacce.md`).** Portata assente con varianza: stop senza dichiarazione esplicita nella ricetta (`input_variance_scope = independent`, origine `declared`); con la dichiarazione, valore e origine nella provenance e nel report; dichiarazione in conflitto con una keyword presente → `incompatible`, `metadata.declared_conflict`.

**Domanda.** Che cosa fa il debayer con una CFA che porta il piano `VARIANCE` ma non `variance_scope`?

**Fatti.**
- ADR-03.b §b.4 (`ADR-03-pixel-maschere.md` riga 327): «Un'immagine letta da file senza la keyword ha `variance_scope` assente; per la calibrazione vale, invariata, la dichiarazione `variance_source` della ricetta (ADR-17.a)». Per il debayer nessuna regola.
- ADR-17.b §b.1 (`ADR-17-varianza.md` riga 117): è sorgente «un'immagine letta da file con `variance_scope = independent`». §b.8 (riga 299): il debayer «assume la CFA `independent`»; un ingresso `marginal` → `var.marginal_input`.
- Il derivato `variance.scope_unknown` dell'ingresso sparisce in uscita: il debayer produce `marginal` e i derivati non si memorizzano (ADR-03.b §b.13), quindi un'assunzione implicita di indipendenza non resterebbe da nessuna parte.
- Dopo l'unità di M3.c che crea il tipo (decisione 1), le uscite dei nodi di calibrazione del progetto portano sempre la portata: il caso riguarda solo le CFA lette da file (L2, origine «FITS in fase `calibrated` dichiarata»).

**Opzioni.**
- A. Stop prima di ogni calcolo con un codice di C-03 (per esempio `metadata_missing`, `var.scope_unknown_input`): la CFA va riscritta con `ASTRVSCP`.
- B. Dichiarazione esplicita nella ricetta del debayer (`input_variance_scope = independent`, origine `declared`), sul modello di `variance_source` della calibrazione: senza dichiarazione, stop come in A; con la dichiarazione, valore e origine nella provenance e nel report; dichiarazione in conflitto con una keyword presente → `incompatible`, `metadata.declared_conflict` (regola di ADR-03.a).
- C. Portata assente trattata come `independent`.

**Raccomandazione: B.** Segue la regola che ADR-03.b §b.4 già applica alla calibrazione, lascia usabili le CFA calibrate altrove (L2, A) e registra l'assunzione dove resta visibile. A è corretta ma obbliga a riscrivere file validi per una dichiarazione che la ricetta può portare. C è un default che maschera un dato assente (NC-21). Casi in T-M3D-ADM-01 (varianza senza portata e senza dichiarazione → stop con 0 calcoli; con dichiarazione → ammesso, provenance con l'origine `declared`; dichiarazione in conflitto → `metadata.declared_conflict`).

---

## Review del piano

- Giro 1: FAIL, 10 MED (`.omc/artifacts/ask/review-M3d-plan-round1-claude-20261111-1545.md`).
- Giro 2: FAIL, 1 MED (`.omc/artifacts/ask/review-M3d-plan-round2-claude-20261111.md`).
- arbitraggio del coordinatore: MED del giro 2 accolti e corretti, nessun terzo giro; i contratti si rivedono nella loro unità.

---

## Riconciliazione delle interfacce

Riconciliazione con `docs/decisions/M3-interfacce.md` (punti 1-57) e con le sezioni delle interfacce delle altre bozze; i piani di M3.r e M3.s letti e citati solo per sezione (nessuna richiesta a M3.d). Nessuna scelta del piano è stata riaperta, nessuna unità aggiunta, tolta o spostata.

Punti applicati (modifiche):
- Punto 2 e punto 30: T-M3A-TYP-11 solo in M3.g; in M3.d T-M2A-05 sul confine a 26 byte. La «deviazione segnalata al coordinatore» diventa decisione. Piano D5, §6.1 (offerte), §8 L12, §9 punto 4, §12 «Divergenze»; L12 qui.
- Punto 30 (richieste di M3.d a M3.c accolte): `row_order` copiato da C5 (T-M3A-C01-09 esteso) e record del decoder del light RAW nella provenance del nodo `.b` da C8 (T-M3C-PROV-01), con `cfa_color_index` compreso nella riga «Crop e geometria CFA» di ADR-08.b §2.9. Tolta la condizione «se M3.c non le accoglie». Piano §2, D7, §6.1 (attese da M3.c), §8, §9 punto 4, §11; L3 e L14 qui (restano da decidere nel merito).
- Punto 1 e 17: divisione della riga T-M3A-TYP-06 e nota di T-M3A-TYP-16 già scritte da C0a di M3.c; D0a le verifica e non le riscrive. Piano §3, D0a, §7, §12.
- Punti 9 e 32: gate con i due comandi `trace.py check` espliciti (`build/dev` + `tmp/dev-full-junit.xml`, `build/release` + `tmp/release-junit.xml`), uscita 0 e «0 non coperti»; `--step trace` informativo. Piano §7 (mappa), §9 punto 7, §13.
- Punti 10, 18, 34: i test rossi restano nel ramo della loro unità e si fondono col codice dopo il ff del Gate M3.c. Piano §2, §5 (ordine e tabella delle fasi), D4a, §9 punto 8, §11.
- Punto 47 (a): verificato per unità; nessuna unità di codice di M3.d è indipendente dal codice di M3.c (C4v, nodo `.b`), quindi nessuna si fonde prima del Gate M3.c. Piano §2; L13 qui.
- Punti 36, 45, 57 (a): ordine sui file condivisi secondo la catena dei gate (M3.c prima, M3.e…M3.m dopo); D4a e D5 partono dal testo di `image.hpp`, `validate_image` e FITS lasciato da C4v di M3.c e DN3 di M3.l; ADR-03.b anche dal testo di DN0 di M3.l (§b.13); §b.8 («Limiti») prima D0a, poi G0a di M3.g. Piano §2, §5 (fase 1), D0a, D4a, §9 punto 4, §11.
- Punto 3: consumatori del tipo «riga» aggiornati (M3.g G4/G7, M3.h H7c/H7d, attraverso G7 M3.k, M3.l, M3.i); firma invariata (`source = node_input::ref()`, come in G4 di M3.g). Piano §6.1.
- Citazioni: `tmp/decisioni-interfacce-M3.md` sostituito da `docs/decisions/M3-interfacce.md`; rimandi ai piani M3.c, M3.e, M3.g, M3.h per numero di riga sostituiti con sezione e unità; tolta la data dall'intestazione del piano.
- Già applicati dalla bozza e verificati senza modifiche: 4, 7, 15, 16, 19, 23, 27, 28 (oracle razionale nei test, nessuna libreria esterna). Non toccano M3.d: 5, 6, 8, 11-14, 20-22, 24-26, 29, 31, 33, 35 (il codice nuovo di DN3 passa dal debayer solo per `merge_measure`), 37-44, 46, 48-56, 57 (b, c).

Richieste di altre slice accolte:
- M3.k (IK11, L12 di M3.k): lettura a blocchi dell'HDU `CHANCOV` con `fits_block_source`, in D5 (modifica di confine dichiarata, `codegraph impact fits_block_source`), caso in T-M3C-VAR-05 (bit-identica alla lettura intera per ogni altezza dei blocchi; geometria sbagliata fermata). Stessa forma dell'offerta di G10 di M3.g per `COVERAGE`. Piano D5, fase 2, §6.1, §11, §12.
- M3.l (AT1, offerta f) e M3.m (SH7, E4): regola del digest consumato sulle righe d'alone scritta in ADR-06 come regola generale in D0a, verificata in D8. Piano §3, D0a, §6.1; L6 qui.
- M3.g (G4, G7), M3.h (I3), M3.i (E0), M3.l (O2, AT2, DN4), M3.k (IK11): tipi `demosaic`, `channel_covariance`, `CHANCOV`, tipo «riga» con identità (chiave del nodo, piano, x, y) in base 0 e ordine canonico: già offerti, nessuna modifica.

Punti dalla review incrociata: 61 (e) e 63 (a) (le unità di M3.d che consumano l'uscita della `.b` o il tipo di C4v si fondono dopo il ff del Gate M3.c: la regola specifica vale; nessuna unità di M3.d ne è esente; deciso dal coordinatore); 63 (d) (D11 usa il supporto di S2c di M3.s); 65 (a) (M3.d è la prima della catena dopo M3.c per `operations.*` e per le tabelle ordinate dei testi condivisi); rilievo LOW sul punto 57 (a): DN3 si fonde dopo C4v e per il resto presto, senza promessa di precedere il Gate M3.c, e D4a e D5 ripartono da DN3 se già fusa (§2). Le lacune L4 e L6 dicono ora quali unità di altre slice bloccano e prima di quale unità vanno decise.

Richieste non accolte: nessuna. Nessun conflitto da decidere.
