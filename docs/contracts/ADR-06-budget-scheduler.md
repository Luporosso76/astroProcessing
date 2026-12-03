# Contratto ADR-06.a: budget, pool e scheduler

Stadio: ADR-06.a (registro riga 3397). Vincoli fissati in [ADR-M1-stack](../decisions/ADR-M1-stack.md). Piano §20 ADR-06, F-RES-01, F-RES-02, F-RES-03, NFR-FBK-01. Unità: M2.d. Errori: [modello comune](ADR-05-dag-provenance.md#modello-derrore-comune).

Il pool limita le prenotazioni, non l'RSS. L'RSS si misura e si riporta; non è garantito.

## Budget

`astro::budget_mode`: `automatic`, `manual`. Il budget si calcola nel preflight e resta fisso per tutto il job. Il risultato è `budget_snapshot`, registrato nella provenance.

| Campo di `budget_snapshot` | Tipo | Note |
|---|---|---|
| `mode` | `budget_mode` | |
| `budget_bytes` | `uint64_t` | Multiplo di 1 MiB, arrotondato per difetto. |
| `mem_total_bytes`, `mem_available_bytes` | `uint64_t` | Da `/proc/meminfo`. |
| `cgroup_max_bytes`, `cgroup_current_bytes` | `std::optional<uint64_t>` | cgroup v2; `nullopt` se assente o `max`. |
| `psi_some_avg10` | `std::optional<double>` | `/proc/pressure/memory`; `nullopt` se assente. |
| `fraction` | `double` | Solo in `automatic`. |
| `manual` | `std::optional<manual_budget>` | Solo in `manual`. |

I percorsi `/proc` e `/sys/fs/cgroup` sono iniettabili per i test.

### Automatico (F-RES-01)

```
avail  = min(mem_available, cgroup_max − cgroup_current se cgroup_max presente)
f      = 0.375 se psi_some_avg10 assente o < 10.0, altrimenti 0.25
budget = floor_MiB(avail · f)
```

Requisito della frazione normale: dopo il preflight un altro processo può crescere fino a 0.40·`avail` con al massimo 16 MiB di swap oltre il fondo, memory full avg10 < 1 e almeno 3 GiB di MemAvailable. Il gate M2 l'ha misurato sul PC di sviluppo (16 core, 31 GiB, swappiness 120: il perimetro è quello) (`docs/evidence/M2-gate.md`): 0.50 regge 0.25·`avail` in 2 prove su 3 (la terza a 16,5 MiB di swap contro 16) e non regge 0.40 (swap +73 MiB a PSI 0); 0.375 e 0.25 reggono 0.40·`avail` in 3 prove su 3 ciascuna. La frazione normale è 0.375, il valore più alto fra quelli provati che rispetta il requisito. La frazione sotto pressione resta 0.25 e la soglia PSI resta 10.0: il ramo scatta sui file iniettati e sul segnale reale, e con il budget 0.25 un job avviato dopo una pressione reale rispetta tutti i criteri (S4 quinquies: `psi_some_avg10` 17,6, swap 0, full avg10 max 0,83); il valore 10.0 non è confermato come ottimo, perché sul PC misurato lo swap arriva prima che la PSI salga (0.50 con crescita 0.40·`avail`: +73 MiB di swap a PSI 0), quindi è la frazione normale a proteggere il sistema. Il calcolo usa rapporti interi esatti (floor di `avail·3/8` e `avail/4`), senza overflow. La formula non cambia durante il job.

`/proc/meminfo` illeggibile o senza `MemAvailable`: `io`, `budget.meminfo`. cgroup e PSI assenti non sono errori: compaiono `nullopt` nello snapshot. `cgroup_current ≥ cgroup_max`: `budget`, `budget.cgroup_over_limit`, con i due valori nel contesto; la sottrazione non si esegue mai in `uint64_t` senza questo controllo. File cgroup o PSI presenti ma non interpretabili: `invalid_input`, `budget.cgroup_parse` o `budget.psi_parse`.

### Manuale (F-RES-02)

Grammatica esatta, senza spazi: `<intero>MiB`, `<intero>GiB`, `<intero>%:<denominatore>` con denominatore ∈ {`mem_total`, `mem_available`, `cgroup_max`}.

- MiB = 2^20 byte, GiB = 2^30 byte. `MB`, `GB`, `M`, `G`, decimali e unità assenti: `invalid_input`, `budget.syntax`.
- Percentuale fra 1 e 100; denominatore obbligatorio, letto come snapshot nel preflight.
- `cgroup_max` senza limite cgroup: `metadata_missing`, `budget.no_cgroup_limit`.
- Valore zero o maggiore di `mem_total`: `invalid_input`, `budget.out_of_range`.
- Persistito in `settings` come JSON canonico; rivalidato a ogni lettura.

## Pool e prenotazioni

`astro::memory_pool` con `budget_bytes`. `reserve(bytes, label)` restituisce una `reservation` RAII, tutto o niente.

- Somma delle prenotazioni sempre ≤ budget, anche sotto concorrenza (T-M2D-04).
- `pool_buffer` si alloca solo dentro una prenotazione. Superarla: `budget`, `pool.reservation_exceeded`. Indica un picco dichiarato male dall'operatore: si corregge l'operatore.
- Il buffer di lettura degli input (ADR-05) è prenotato come gli altri.

## Job

`astro::job_plan`, dichiarato prima dell'esecuzione:

| Campo | Note |
|---|---|
| `shared_bytes` | Master, buffer comuni, tutto il batch di frame o candidati. |
| `per_task_bytes` | Picco di un task. |
| `worker_count` | Fra 1 e `cpu_count`, numero di CPU in `sched_getaffinity`; fuori intervallo: `invalid_input`, `sched.worker_count`. `sched_getaffinity` fallita o con zero CPU: `io`, `sched.cpu_count`. `std::thread::hardware_concurrency()` non si usa. |
| `queue_capacity` | ≥ 1. |
| `tile_rows` | Altezza del blocco di righe per task. |
| `spill` | `none`, oppure `scratch_dir` e `quota_bytes`. |
| `checkpoint_every` | Numero di task fra due checkpoint; `0` nessun checkpoint. |

Picco = `shared_bytes + worker_count · per_task_bytes`. Il preflight lo prenota per intero.

- Picco > budget: `budget`, `sched.job_exceeds_budget`, con picco e budget nel contesto. Nessun task avviato (T-M2D-05, parte M2 di T-FBK-01).
- Lo scheduler non cambia mai `tile_rows`, `worker_count`, `spill` né il numero di candidati (T-M2D-06).
- Picco ≤ budget ma pool occupato da un altro job: il job attende nella coda FIFO dei job, di capacità `job_queue_capacity` (default 16, configurabile: estensione R3.1). Una sottomissione con `job_queue_capacity` job già in attesa (16 con il default): `budget`, `sched.queue_full`, il job non entra (T-M2D-14).
- Ogni task usa una sotto-prenotazione presa all'avvio, mai in modo incrementale: nessun hold-and-wait.
- Coda dei task bounded: il produttore si blocca quando è piena; nessun task scartato (T-M2D-11).

### Guasto e cancel

- Primo `stop_error` di un worker: registrato; stop interno impostato, visto da `check_cancel` dei task attivi (distinto dal cancel dell'utente); join di tutti i worker; nessuna pubblicazione; job `failed` con quell'errore (T-M2D-07).
- Cancel dell'utente: `cancel_token` controllato a ogni task, a ogni blocco di righe, dopo `finalize` e al confine di pubblicazione (`run_job` riceve il `cancel_token`: richiesto al ritorno del lavoro, nulla si pubblica). Nessuna pubblicazione, temporanei rimossi, job `cancelled`, categoria `cancelled`, `sched.cancelled`, uscita 3 (T-M2D-08).
- Prenotazioni e file di spill rilasciati in ogni caso.

### Checkpoint e resume

`checkpoint_record`: `node_key`, `recipe_digest` (SHA-256 del JCS di `node_spec` più `tile_rows`, `worker_count`, `spill`, `checkpoint_every`), `backend`, indici dei task completati, digest dei risultati parziali. Scritto col protocollo atomico di ADR-04.

A job riuscito il checkpoint lo rimuove il chiamante con `remove_checkpoint`, solo dopo pubblicazione riuscita; dopo stop, cancel o pubblicazione fallita resta. Dimensione massima 64 MiB, applicata da writer e reader (file più grande in lettura incluso): oltre, `limit_exceeded`, `sched.checkpoint_size`, checkpoint precedente invariato.

Resume ammesso solo con `recipe_digest` e `backend` identici: altrimenti `resume_mismatch`, `sched.resume_recipe`. Digest di un parziale diverso: `integrity`, `sched.checkpoint_digest`. Un resume rifiutato non riparte da zero in automatico: una nuova esecuzione è un nuovo job (T-M2D-09).

### Spill

Solo se dichiarato. `scratch_dir` deve esistere, essere una directory non symlink e accettare un file `O_TMPFILE`; altrimenti `io`, `spill.scratch_unusable`. Quota superata: `budget`, `spill.quota_exceeded` (T-M2D-10). Senza spill dichiarato non si scrive mai su disco per mancanza di memoria.

## Test

| ID | Clausola |
|---|---|
| T-M2D-01 | Grammatica manuale: casi validi; `MB`, `GB`, decimali, 0, 101 %, oltre `mem_total` rifiutati. |
| T-M2D-02 | Budget manuale persistito e rivalidato alla riapertura. |
| T-M2D-03 | Automatico su `/proc` e cgroup sintetici: formula, `nullopt` per sorgenti assenti, stop senza `MemAvailable`, con `cgroup_current ≥ cgroup_max` e con file non interpretabili. |
| T-M2D-04 | Prenotazioni concorrenti (property test, 1/2/4 thread): somma mai oltre il budget. |
| T-M2D-05 | Job impossibile rifiutato prima di ogni task. |
| T-M2D-06 | Budget stretto: stop, mai tile o worker ridotti. |
| T-M2D-07 | Eccezione iniettata in un worker: nessuna pubblicazione, prenotazioni rilasciate. |
| T-M2D-08 | Cancel a metà: nessun output, temporanei rimossi, stato `cancelled`, exit 3. |
| T-M2D-09 | Resume identico riprende; ogni differenza di ricetta o backend: `resume_mismatch`. |
| T-M2D-10 | Scratch non scrivibile, symlink, quota superata: stop. |
| T-M2D-11 | Backpressure: produttore bloccato, nessun task perso. |
| T-M2D-12 | Allocazione oltre la prenotazione: stop. |
| T-M2D-13 | Protocollo M1.d completo sul prodotto: pool 32 MiB, tile 2 MiB, 1/2/4 worker, 40 GiB logici, spill fisico; RSS e page cache dello spill misurati. |
| T-M2D-14 | Coda dei job piena: stop `sched.queue_full`. |
| T-M2D-15 | `worker_count` 0 o oltre `cpu_count`, `sched_getaffinity` iniettata con errore o zero CPU: stop. |

## Interfaccia e codici aggiunti in M2.d

API in `src/core/include/astro/`: `budget.hpp`, `memory_pool.hpp`, `spill.hpp`, `checkpoint.hpp`, `scheduler.hpp`, `job_plan.hpp`, `cancel.hpp`. Il budget manuale è in `settings` alla chiave `budget.manual` come `{"spec":"<grammatica>"}`.

- `/proc/self/cgroup` si valida per intero, riga per riga: `<id>:<controller>:<percorso assoluto>`; v1 con id > 0 senza zeri iniziali e controller non vuoti; v2 con id `0`, controller vuoti e al più una riga. Altrimenti `invalid_input`, `budget.cgroup_parse`; assenza di una riga v2 = nessun cgroup.
- Il cgroup considerato è il livello v2, dal processo verso la radice, con meno margine (`limite − uso`) fra quelli con `memory.max` numerico. `cgroup_current ≥ cgroup_max` su uno qualunque dei livelli finiti: `budget.cgroup_over_limit`.
- Il checkpoint di un job sta in `checkpoint_dir/<checkpoint_name>.ckpt.json`; il nome lo sceglie il chiamante. Dopo un arresto o un annullamento il checkpoint resta; a job riuscito si rimuove.
- Il `budget_snapshot` entra nella provenance (`budget`) quando il chiamante lo passa a `run_job`.
- `run_branches` esegue un job per slot in ordine di dipendenza, passando il `cancel_token` a ogni `run_job`; un arresto blocca (`blocked`) i soli slot discendenti, un annullamento lascia `not_started` quelli non partiti.
- Codici non elencati sopra: `pool.exceeds_budget` (richiesta oltre il budget del pool), `spill.not_declared`, `spill.read`, `spill.write`, `spill.short_read`, `spill.offset_overflow`, `sched.queue_capacity`, `sched.tile_rows`, `sched.checkpoint_dir`, `sched.checkpoint_name`, `sched.checkpoint_missing`, `sched.checkpoint_malformed`, `sched.checkpoint_size`, `sched.resume_verifier`, `sched.task_digest`, `budget.cgroup_read`, `budget.setting_malformed`, `store.setting_not_canonical`.
- La quota dello spill conta l'estensione logica massima raggiunta. Dopo una scrittura fallita estensione e quota restano quelle dei byte scritti davvero (estensione R3.2, ENOSPC). La page cache dello spill non è nel budget del pool: `spill_file::resident_bytes()` la misura, `drop_cache()` la restituisce al kernel su richiesta esplicita.
- T-M2D-13 è l'eseguibile `test_m1d_protocol` (ctest label `slow`); gli altri test hanno label `fast`.

## Estensione R3.1: configurazione, pianificatore, monitor, cache su disco

Perimetro dichiarato prima del codice. Questa estensione copre F-RES-04, F-RES-05.a, F-RES-08.a, NFR-PERF-01 e la parte «minimo fattibile» di F-RES-07.a; di F-RES-03 copre il pianificatore con residenza intera dei frame (`frame_residency = whole`). **Non copre**: elaborazione a blocchi di righe oltre il budget (T-M2R3-01), checkpoint e spill collegati al job di prodotto, pressione PSI durante l'esecuzione, ENOSPC (R3.2). Fino a R3.2 un job il cui minimo supera il budget si ferma; non passa ai blocchi.

### Configurazione delle risorse (`resources.hpp`)

`resource_config`, persistita in `settings` alla chiave `resources.config` come JSON canonico, rivalidata a ogni lettura. Classificazione degli errori. In lettura (`load_resource_config`, `parse_resource_config`): una chiave sconosciuta o mancante, un tipo errato, un intero negativo, un intero oltre 32 bit dove il campo è a 32 bit e un numero oltre 2^53 (il parser JSON legge come intero fino a 2^53 incluso e oltre come numero non intero: limite del parser) danno `invalid_input`, `resources.setting_malformed`; un intero di tipo corretto ma fuori dominio (per esempio 0, oppure esattamente 2^53, che il parser legge ancora come intero ma supera il limite configurativo 2^53 − 1) dà `invalid_input`, `resources.<campo>`; `psi_threshold` è un numero reale, quindi un valore fuori da (0, 100], negativo compreso, dà `resources.psi_threshold`. In scrittura (`save_resource_config`, `validate_resource_config`) ogni valore fuori dominio dà `resources.<campo>`, compresi quelli oltre 2^53 − 1 (limite del JSON canonico) e CPU ≥ `CPU_SETSIZE` (1024); `worker_count` e `tile_rows` sono a 32 bit. `save_resource_config` non scrive mai un valore che la lettura rifiuterebbe.

| Campo | Default | Dominio |
|---|---|---|
| `rss_target_bytes` | assente | > 0; obiettivo best effort, mai un limite hard |
| `scratch` (`dir`, `quota_bytes`) | assente | `dir` assoluta, quota > 0 |
| `disk_cache` (`dir`, `quota_bytes`) | assente | `dir` assoluta, quota > 0 |
| `cpu_set` | assente (tutte le CPU dell'affinità) | non vuoto, crescente, senza duplicati |
| `worker_count` | `auto` | `auto` o intero ≥ 1 |
| `tile_rows` | `auto` | `auto` o intero ≥ 1 |
| `job_queue_capacity` | 16 | ≥ 1 |
| `task_queue_capacity` | 4 | ≥ 1 |
| `report_margin_bytes` | 1 MiB | ≥ 1 |
| `fraction_normal` | 3/8 | rapporto `num/den`, 0 < num ≤ den ≤ 1000 |
| `fraction_pressure` | 1/4 | come sopra, ≤ `fraction_normal` |
| `psi_threshold` | 10.0 | finito, 0 < x ≤ 100 |

Ogni parametro di `job_queue_capacity`, `task_queue_capacity`, `report_margin_bytes`, `fraction_normal`, `fraction_pressure`, `psi_threshold` porta una `origin` (testo non vuoto) persistita. Origini dei default: `fraction_normal`, `fraction_pressure`, `psi_threshold`: «default: misurato sul PC di sviluppo, docs/evidence/M2-gate.md» (la soglia 10.0 è dichiarata non confermata come ottimo, vedi sopra); `job_queue_capacity`, `task_queue_capacity`, `report_margin_bytes`: «default dichiarato, non misurato». Un valore impostato dall'utente ha origine «configurato». VRAM: non è un campo configurabile; vale `null` con motivo «nessun backend GPU nel prodotto fino a M7».

`validate_cpu_set(config, affinity)`: una CPU fuori da `sched_getaffinity` porta a `invalid_input`, `sched.cpu_set`. Con `cpu_set`, `worker_count` ≤ numero di CPU dell'insieme (`sched.worker_count`). L'insieme si applica con `pthread_setaffinity_np` ai soli thread worker del job (`scheduler_tuning::cpu_set`); fallimento: `io`, `sched.cpu_set_apply`. Il thread chiamante non cambia affinità.

`budget_tuning` (frazioni e soglia) entra in `compute_automatic_budget`; senza argomento valgono i default. `job_scheduler` riceve `scheduler_tuning { max_queued_jobs, cpu_set }`; senza argomento `max_queued_jobs = job_queue_capacity`.

### Pianificatore (`plan_resources`)

Deterministico, nel preflight; il piano non cambia durante l'esecuzione e i valori espliciti non si toccano. Ingresso: `budget_bytes` B, CPU utilizzabili C (dimensione di `cpu_set`, altrimenti `cpu_count`), larghezza W, altezza H, campioni S = W·H, byte per campione di uscita E, somma dei picchi di lettura dei quattro file P, limite dell'header di uscita HB, margine M (`report_margin_bytes`).

```
out_buffers = S·(2E + 2)
shared      = P + out_buffers + (out_buffers + HB) + 8·S + M
per_task    = 18·W                       (2 double + 1 uint16 per colonna)
tile_rows   = esplicito, oppure min(64, max(1, ceil(H / (4·C))))
T (task)    = ceil(H / tile_rows)
minimum_feasible_bytes = shared + per_task            (un worker)
workers     = esplicito n, oppure min(C, T, floor((B − shared) / per_task))
peak        = shared + workers·per_task
working_set = shared + min(C, T)·per_task
```

Stop `budget`, `sched.job_exceeds_budget` con `minimum_feasible_bytes`, `budget_bytes` e `picco` nel contesto quando: `B < minimum_feasible_bytes` (anche in automatico), oppure `workers` esplicito con `peak > B`. Il piano riporta `frame_residency = whole`, `master_residency = whole`, `budget_below_working_set = (B < working_set)`. I campi esplicitati dall'utente sono elencati in `user_fixed`.

Tabella di riferimento (calcolata a mano; W = 1000, H = 1000, E = 4, P = 4 000 000, HB = 100 000, M = 1 048 576): S = 1 000 000, `out_buffers` = 10 000 000, `shared` = 4 000 000 + 10 000 000 + 10 100 000 + 8 000 000 + 1 048 576 = 33 148 576, `per_task` = 18 000, `minimum_feasible_bytes` = 33 166 576.

| Caso | B | C | esplicito | Atteso |
|---|---|---|---|---|
| a | 104 857 600 | 4 | — | tile 63, T 16, workers 4, `working_set` 33 220 576, sotto working set: no |
| b | 33 220 575 | 16 | — | tile 16, T 63, workers 3, `working_set` 33 436 576, sotto working set: sì |
| c | 33 220 575 | 16 | workers 8 | stop, `peak` 33 292 576, `minimum_feasible_bytes` 33 166 576 |
| d | 104 857 600 | 2 | tile 10 | tile 10, T 100, workers 2 |
| e | 33 166 576 | 16 | — | workers 1 |
| f | 33 166 575 | 16 | — | stop, `minimum_feasible_bytes` 33 166 576 |

### Monitor (`sample_resources`)

Fotografia, a richiesta, di: pool gestito (`budget_bytes`, `reserved_bytes`, `peak_reserved_bytes`, `waiting_count`), picco stimato del piano, RSS (`VmRSS`) e picco RSS (`VmHWM`) del proprio processo da `<proc_root>/self/status` (illeggibile o senza i due campi: `io`, `monitor.status`), cache residente (valore passato dal chiamante; il core non ha ancora una cache residente, quindi il campo riporta quel valore e non è verificato contro voci proprie), scratch (`used_bytes`, `peak_bytes`, `quota_bytes` dello `spill_area`, o `null`), cache su disco (byte misurati con `measure_disk_cache`, quota, o `null`), VRAM (`null` con motivo), limite scelto (`budget_bytes` e modo `automatic`/`manual`). Segnali: `rss_over_target` (solo evento riportato, nessuna azione), `disk_cache_over_quota`, `budget_below_working_set`, `budget_below_minimum` (B < `minimum_feasible_bytes`: distinto dal rifiuto, che è l'errore del preflight). L'RSS non è un gate.

### Cache su disco

`measure_disk_cache(dir)`: somma delle dimensioni dei file regolari direttamente in `dir`, con `O_NOFOLLOW`. Una voce non regolare, un symlink o un file con `st_nlink ≠ 1`: `security`, `cache.entry_unsafe`; directory mancante o symlink: `io`, `cache.dir`. `enforce_disk_cache_quota(dir, quota)`: oltre la quota `budget`, `cache.quota_exceeded`. `remove_disk_cache_entries(dir, names)`: ogni nome `[A-Za-z0-9._-]{1,128}` e diverso da `.` e `..` (altrimenti `invalid_input`, `cache.entry_name`); rimozione con `unlinkat` sul descrittore della directory, solo di file regolari con `st_nlink = 1` (`security`, `cache.entry_unsafe`); voce assente: `metadata_missing`, `cache.entry_missing`. Nessun file fuori da `dir` viene toccato.

### Test R3.1

| ID | Clausola |
|---|---|
| T-M2R3-02 | Pianificatore sui casi a-f della tabella; valori espliciti intatti o stop. |
| T-M2R3-03 | Monitor: pool e picco coincidono con i contatori del test; RSS ≤ `VmHWM` letto dopo; scratch e cache su disco coincidono con le misure del test; VRAM `null` col motivo; i quattro segnali `rss_over_target`, `disk_cache_over_quota`, `budget_below_working_set`, `budget_below_minimum`, ciascuno acceso e spento da un caso; `rss_over_target` solo come evento. |
| T-M2R3-04 | `minimum_feasible_bytes` uguale alla formula; B = minimo passa, minimo − 1 si ferma; il job di calibrazione reale con budget pari al minimo del piano termina e con minimo − 1 si ferma prima di ogni task. |
| T-M2R3-08 | Ogni parametro di tuning cambia il comportamento come da formula (frazioni e soglia nel budget automatico, capacità della coda dei job, capacità della coda dei task, margine nel piano; frazioni e soglia validate anche all'ingresso di `compute_automatic_budget`: `invalid_input`, `budget.tuning`); il `job_plan` passato allo scheduler dal job reale porta capacità della coda dei task, tile, worker e margine configurati (`calibration_job_options::on_job_plan`); default e origine nella provenance del job quando il chiamante passa lo snapshot del budget (senza snapshot nulla viene registrato: limite dichiarato in `calibration.hpp`); persistenza e rivalidazione; domini e limiti di rappresentazione rifiutati con la classificazione sopra, compresi negativi, interi oltre 32 bit e oltre 2^53 − 1. |
| T-M2R3-09 | `cpu_set` applicato ai soli worker (affinità letta dentro il task, thread chiamante invariato); CPU fuori affinità: stop; fallimento reale di `pthread_setaffinity_np` (CPU inesistente dichiarata dall'affinità iniettata): `io`, `sched.cpu_set_apply` con l'errno nel contesto, nessun task e nessun `finalize`, pool rilasciato; quota e cleanup della cache su disco confinati (symlink, hardlink, nome con `/`); configurazione persistita e rivalidata alla riapertura. |

## Estensione R3.2: blocchi di righe, scratch, checkpoint nel job, ENOSPC, pressione

Perimetro dichiarato prima del codice. Copre F-RES-03 (elaborazione a blocchi oltre il budget), F-RES-06.a (pressione durante l'esecuzione, checkpoint e resume nel job, stop con checkpoint; confine `.a`/`.b` di D11), F-RES-07.a (minimo fattibile dei blocchi, ENOSPC) e C-10.a per il disco pieno su scratch e checkpoint. Non copre: ENOSPC sulla cache delle miniature; SIMD (R5); master di calibrazione (R2). L'RSS si misura e si riporta, non è un gate.

### Residenza (pianificatore)

`resource_plan.frame_residency` e `master_residency` valgono entrambi `whole` o entrambi `blocks`. Il pianificatore sceglie `blocks` se è dichiarato un checkpoint oppure `B < W_min`, con `W_min` il `minimum_feasible_bytes` della residenza intera (estensione R3.1, formule invariate); altrimenti `whole`, con il piano di R3.1 invariato. La scelta avviene nel preflight, entra nella ricetta del job (`job_plan.spill` presente se e solo se `blocks`, quindi nel `recipe_digest`) e non cambia durante l'esecuzione. Il risultato non dipende dalla residenza (sezione «Equivalenza»).

- `blocks` richiede `scratch` nella configurazione. Senza `scratch`: con checkpoint dichiarato, `invalid_input`, `calib.checkpoint_scratch`; altrimenti lo stop di R3.1 (`budget`, `sched.job_exceeds_budget`, `minimum_feasible_bytes` = `W_min`), con `residenza_blocchi` = «scratch non dichiarato» nel contesto.
- Byte di staging `Z = S·(2E + 2)` oltre `scratch.quota_bytes`: `budget`, `spill.quota_exceeded` nel preflight, prima della prenotazione.
- `tile_rows` e `worker_count` espliciti restano intatti; il `tile_rows` automatico è quello di R3.1.

Simboli per ingresso `k` (light, dark, flat, dark_flat): `b_k` = |BITPIX| / 8 del primario, `E_k` = byte del tipo decodificato (4 per f32, 8 per f64), `I_k` = 1 se c'è l'HDU INVALID, `V_k` = 1 se la sorgente di varianza è `plane` (HDU VARIANCE letto); `t` = `tile_rows`, `T = ceil(H / t)`, `Cn` = canali di normalizzazione (1 o 4), `HB` = limite dell'header di uscita di R3.1, `M` = `report_margin_bytes`.

```
R_raw   = Σ_k W·(b_k + 2·I_k + E_k·V_k)         byte grezzi per riga dei quattro ingressi
R_band  = Σ_k W·(E_k + 2 + E_k·V_k)             byte decodificati per riga (campioni, maschera, varianza)
G       = Σ_k (1 + I_k + V_k)                   data unit letti
in_band = t·(R_raw + R_band)
per_task_b = in_band + t·W·(2E + 2) + 18·W
TPL     = 2^20 + 2880 + 2·(HB + 3·2880·ceil(8·W / 2880)) + 18·W
shared_b   = in_band + 32·T·G + Cn·4·256·8 + TPL + M
B_min   = shared_b + per_task_b                 (minimum_feasible_bytes con residenza blocks)
workers = esplicito, oppure min(C, T, floor((B − shared_b) / per_task_b))
```

`B < B_min`: `budget`, `sched.job_exceeds_budget`, con `minimum_feasible_bytes` = `B_min`, `budget_bytes` e `residenza` = `blocks`. Worker esplicito con picco > B: stesso stop. `in_band` ospita le passate del prepare e i buffer del finalize; `32·T·G` sono i digest dei blocchi; `Cn·4·256·8` gli istogrammi della selezione; `TPL` maggiora la codifica del modello di header (sotto). `TPL` è un limite ricavato leggendo `encode_fits` (memfile CFITSIO con incremento di 1 MiB, vettore di uscita, immagine di una riga), non misurato. Il pool impone solo i `pool_buffer`: i buffer dei blocchi, delle passate e del kernel sono `pool_buffer` dentro le prenotazioni; `TPL`, i digest, gli istogrammi e il report sono allocazioni contabilizzate nella prenotazione ma non imposte, come le immagini della residenza intera.

Tabella di riferimento (calcolata a mano; ingressi del pianificatore dati come numeri, come in R3.1): W = 1000, H = 1000, S = 10^6, E = 4, C = 4, HB = 2 417 280, M = 1 048 576, P = 50 000 000, quattro ingressi f32 (`b_k` = `E_k` = 4) senza INVALID e con `V_k` = 1, `Cn` = 1, `scratch` dichiarato con quota 10 000 000 salvo dove indicato.

- Residenza intera (R3.1): `W_min` = 50 000 000 + 10 000 000 + (10 000 000 + 2 417 280) + 8 000 000 + 1 048 576 + 18 000 = 81 483 856.
- Blocchi: t = min(64, max(1, ceil(1000 / 16))) = 63, T = 16; `R_raw` = 4·1000·8 = 32 000; `R_band` = 4·1000·10 = 40 000; `G` = 8; `in_band` = 63·72 000 = 4 536 000; `per_task_b` = 4 536 000 + 63·1000·10 + 18 000 = 5 184 000; digest 32·16·8 = 4 096; istogrammi 4·256·8 = 8 192; `TPL` = 1 048 576 + 2 880 + 2·(2 417 280 + 3·2880·3) + 18 000 = 5 955 856; `shared_b` = 4 536 000 + 4 096 + 8 192 + 5 955 856 + 1 048 576 = 11 552 720; `B_min` = 16 736 720; `Z` = 10^6·10 = 10 000 000.

| Caso | B | Variante | Atteso |
|---|---|---|---|
| g | 81 483 856 | — | `whole`, piano di R3.1 |
| h | 81 483 855 | — | `blocks`, t 63, T 16, workers min(4, 16, floor(69 931 135 / 5 184 000) = 13) = 4 |
| i | 16 736 720 | — | `blocks`, workers 1 |
| j | 16 736 719 | — | stop, `minimum_feasible_bytes` 16 736 720 |
| k | 81 483 856 | checkpoint dichiarato | `blocks`, workers 4 |
| l | 81 483 855 | senza `scratch` | stop, `minimum_feasible_bytes` 81 483 856 |
| m | 16 736 720 | quota 9 999 999 | stop `spill.quota_exceeded` |
| n | 16 736 720 | workers 2 espliciti | stop, picco 11 552 720 + 2·5 184 000 = 21 920 720 |
| o | 16 736 720 | checkpoint senza `scratch` | stop `calib.checkpoint_scratch` |

### Lettura a blocchi degli ingressi (`fits_blocks.hpp`)

Solo HDU non compressi (D8; M2 non legge HDU compressi). Per ogni ingresso, nel `prepare` e nell'ordine light, dark, flat, dark_flat:

1. Apertura e analisi degli header con `pread` (stessi limiti e stessi errori di `plan_fits`); i blocchi di header letti sono sottoposti a SHA-256 nell'ordine di lettura.
2. Passata P0: l'intero file letto in ordine, una volta. SHA-256 e dimensione uguali alla ricetta, altrimenti `integrity`, `input.digest_mismatch` (contesto come `read_verified_fits`). SHA-256 di ogni regione di header uguale a quello dei byte analizzati, altrimenti `integrity`, `input.modified`. CHECKSUM e DATASUM, se presenti, verificati con la somma in complemento a uno a 32 bit della convenzione FITS Checksum, con l'accettazione di `fits_verify_chksum`: DATASUM uguale alla somma dei dati, CHECKSUM valido se la somma dell'HDU vale 0 o 0xFFFFFFFF; altrimenti `integrity`, `fits.checksum`, con `hdu`. Ogni campione è validato come in `decode_fits`, con gli stessi codici e lo stesso contesto: `fits.scaling_not_exact` sul primario e `fits.invalid_reserved_bits` su INVALID con l'`indice` globale, `fits.int64_range` sul primario senza contesto. Precedenza degli arresti alla fine di P0, la stessa di `read_verified_fits` più `decode_fits`: digest, header, checksum (primo HDU), primo errore di campione nell'ordine del file. Per ogni data unit letto si registra lo SHA-256 dei byte di ogni blocco di `t` righe.
3. Lettura di un blocco (passate e task): `pread` dei byte del blocco di ciascun data unit letto, SHA-256 uguale a quello registrato in P0, altrimenti `integrity`, `input.consumed_digest`, con `input`, `blocco` e `regione`. Ogni byte che entra nel calcolo è quindi verificato prima dell'uso (D8: digest sui byte consumati, confrontato prima della pubblicazione). Decodifica identica a `decode_fits`: interi `r·BSCALE + BZERO` in doppia precisione convertiti al tipo decodificato; float copiati bit per bit; maschera `raw ^ 0x8000`; campione non finito con maschera nulla marcato `source_nonfinite`.
4. Prima della pubblicazione: il percorso indica ancora lo stesso `(st_dev, st_ino)` e `check_unchanged` passa. File rimosso: `io`, `input.missing`; percorso che indica un altro file, oppure mtime o ctime cambiati: `integrity`, `input.modified`; dimensione cambiata: `integrity`, `input.size_changed`.

L'immagine di soli header (geometria, tipo, layout, CFA, unità, linearità, fase, metadati, card) è quella di `decode_fits` senza campioni.

### Calibrazione a blocchi

- Stessa ricetta, stesso nodo, stessi controlli. I controlli sui metadati sono lo stesso codice della residenza intera, eseguito sulle immagini di soli header. Il controllo dei piani di varianza (`var.plane_values`) scorre i blocchi di ogni ingresso nell'ordine light, dark, flat, dark_flat: stesso primo indice. Limite dichiarato: con più difetti in ingressi diversi l'ordine può differire fra le residenze solo fra `var.plane_values` di un ingresso e un errore dei metadati di varianza di un ingresso successivo (la residenza intera controlla i valori di ciascun ingresso subito dopo i suoi metadati, quella a blocchi dopo i metadati di tutti); in entrambi i casi il job si ferma senza uscita. `calib.nonfinite_unflagged` non può scattare in nessuna delle due residenze sui file decodificati, perché la decodifica marca ogni non finito.
- Normalizzazione: conteggi, `fc_nonpositive` e media e varianza di Welford nella prima passata sui blocchi di flat e dark_flat, in ordine raster: stesse operazioni nello stesso ordine della residenza intera. Mediane di `Fc` e dei termini di varianza per canale con selezione esatta: chiave monotona a 64 bit del double, cifre di 8 bit dalla più significativa, 8 passate; valore k-esimo di `<` sui double finiti, uguale a quello di `median_of`. `+0` e `−0` sono equivalenti per `<`: in entrambe le residenze una mediana nulla vale `+0`. Stessi arresti nello stesso ordine (`calib.normalization_invalid`, `calib.variance_overflow`).
- Kernel: lo stesso `rows_kernel` della residenza intera, su viste dei blocchi con origine di riga.
- Uscita: ogni task scrive nello staging (sotto) i byte FITS big-endian delle proprie righe: campioni, maschera `bits ^ 0x8000`, varianza. Il finalize conta i bit della maschera dallo staging (bit riservati: `invalid_input`, `image.mask_reserved_bits`, come `encode_fits`), compone il report con lo stesso codice e scrive il FITS in streaming: header presi da `encode_fits` di un modello di una riga con gli stessi metadati e la stessa presenza di INVALID, con `NAXIS2` = H; dati dallo staging; riempimento a zero fino al blocco di 2880 byte. L'header composto è riletto con lo stesso parser e confrontato come in `encode_fits`. Lo staging contiene campioni in virgola mobile del tipo dell'uscita: il writer ammette solo l'encoding identità di quel tipo, o nessuno (l'uscita della calibrazione non ne ha); altrimenti `invalid_input`, `fits.encoding`.
- Pubblicazione: lo store accetta un contenuto in streaming (`artifact_content::source`) con digest atteso calcolato da una passata precedente sullo stesso flusso; protocollo atomico e regola hardlink invariati. Senza digest atteso: `invalid_input`, `store.stream_digest`, nessuna scrittura; digest o dimensione diversi: `integrity`, `store.expected_digest_mismatch`; errore della sorgente: propagato invariato. In ogni caso nessun file pubblicato e temporaneo rimosso.

### Equivalenza

I tre artefatti pubblicati (immagine, report JSON, report testuale) sono byte per byte uguali fra residenza `whole` e `blocks`, per ogni `tile_rows` e numero di worker. Argomento: ogni operazione aritmetica è lo stesso codice nello stesso ordine; le parti diverse sono la lettura dei campioni, la selezione delle mediane e la scrittura del FITS, ciascuna confrontata con `decode_fits`, `median_of` ed `encode_fits` nei test. È una prova sulle fixture dei test, non una dimostrazione per ogni ingresso.

### Scratch e checkpoint del job

- Con `blocks` il `job_plan` dichiara `spill = {scratch.dir, scratch.quota_bytes}`. Lo staging (`Z` byte) è un file dell'area di spill: anonimo (`O_TMPFILE`) senza checkpoint; con checkpoint, il file `<nome>.stage` nella directory di scratch, creato o troncato all'avvio e riaperto al resume, con `O_NOFOLLOW`, regolare e `st_nlink = 1` (altrimenti `security`, `spill.staging_unsafe`; assente al resume: `metadata_missing`, `sched.checkpoint_missing`). La quota conta l'estensione dello staging; al resume si addebita l'estensione esistente.
- `calibration_job_options::checkpoint {name, every, resume}`: checkpoint ogni `every` task in `scratch.dir/<nome>.ckpt.json`. Resume: stessi controlli di M2.d (`sched.resume_recipe`, `sched.checkpoint_missing`); il digest parziale di un task è lo SHA-256 dei suoi byte nello staging, riletti e riverificati al resume (`integrity`, `sched.checkpoint_digest`). La verifica dei parziali avviene una volta, dopo `prepare` (che apre lo staging) e prima del primo task.
- A job pubblicato, `run_calibration_job` rimuove checkpoint e staging; dopo stop, annullamento o uccisione del processo restano entrambi. Un'esecuzione nuova con lo stesso nome li sostituisce. Dopo un'uccisione la recovery dello store marca il job `interrupted` (R4); il resume è un job nuovo sullo stesso slot.

### ENOSPC (D13)

Iniezione nelle chiamate di scrittura del prodotto: `spill_area::set_fault_injector` (punto `spill.write`, prima di ogni `pwrite`), `write_checkpoint` con iniettore (punti `checkpoint.<passo>` del protocollo atomico, passato da `job_spec::fault`), iniettore dello store per gli artefatti (esistente). Esito: `io` con `errno` nel contesto, nessuna pubblicazione (solo la provenance dell'arresto), temporanei rimossi (staging anonimo, temporaneo del protocollo atomico), quota rilasciata. Una scrittura che estende il file è esclusiva fino all'esito; se fallisce, l'estensione dichiarata e la quota restano quelle dei byte scritti davvero, anche dopo una scrittura corta, e una scrittura concorrente nel tratto incerto attende l'esito e conserva i suoi byte: il limite di M2.d («un `pwrite` fallito lascia addebitata l'estensione») è chiuso. Con checkpoint, lo staging nominato resta come stato del resume. Un guasto prima del `rename` del protocollo atomico (`checkpoint.create`, `.write`, `.fsync_file`, `.rename`) lascia il checkpoint precedente; un guasto dopo il `rename` riuscito (`checkpoint.fsync_dir`) lascia quello nuovo, già completo. In entrambi i casi il checkpoint presente elenca solo task completati, con i loro byte già scritti nello staging, e il resume identico riprende da lì. Limite del modello: è un arresto del processo, non una perdita di energia (il `rename` non sincronizzato non è trattato qui).

### Pressione durante l'esecuzione (D11, D12)

`pressure_gate` (`scheduler.hpp`): sorgente PSI (`some avg10` da `<proc_root>/pressure/memory`, `nullopt` se il file manca; iniettabile), soglia `psi_threshold` (10.0, soglia inclusa come nel budget) e intervallo di campionamento `pressure_poll_ms` (nuovo parametro di `resource_config`: default 1000, origine «default dichiarato, non misurato», dominio 1…2^53 − 1). Lo scheduler campiona prima della prenotazione del pool e di nuovo appena la prenotazione è concessa (ammissione effettiva): se la pressione è salita durante l'attesa della memoria, la prenotazione si restituisce e l'attesa riprende. In M2 è l'unica prenotazione del pool di un job: il job prenota l'intero picco all'ammissione e i task la suddividono (`carve`). Sopra soglia l'ammissione attende senza timeout, ricampionando a ogni intervallo; l'attesa finisce quando la pressione scende sotto soglia oppure con un annullamento (`cancelled`, `sched.cancelled`, nulla prenotato), controllato almeno ogni 10 ms anche dentro un intervallo lungo (granularità del controllo, non un timeout). Errore della sorgente: `invalid_input`, `budget.psi_parse`. I job già ammessi proseguono con il loro piano. `pressure_gate::waiting_jobs` conta i job in attesa; il monitor lo espone (`pressure`: `waiting_jobs`, `threshold`). Il report del job conserva la prima lettura e, se diversa, quella dell'ammissione (`job_report::admission`, voci `{psi, admitted}`), e conta le letture sopra soglia (`pressure_wait_samples`): la memoria non cresce con la durata dell'attesa. Per la calibrazione le stesse informazioni entrano nei `details` della provenance (`admission`: `samples`, `pressure_wait_samples`). Una prenotazione impossibile durante l'esecuzione (sotto-prenotazione oltre il residuo: `budget`, `pool.reservation_exceeded`) ferma il job; l'ultimo checkpoint resta e il resume con ricetta identica riprende (cancel sicuro). Nessuno spill né cambio di piano a caldo: quello è `.b` (M6).

### Test R3.2

| ID | Clausola |
|---|---|
| T-M2R3-01 | Lettore a blocchi uguale bit per bit a `decode_fits` (BITPIX 8, 16, 32, 64, −32, −64, scale, NaN, INVALID, VARIANCE, `t` = 1, 3, H) e stessi arresti con stesso contesto; digest dei byte consumati (file alterato fra P0 e blocco: `input.consumed_digest`; P0: `input.digest_mismatch`; CHECKSUM e DATASUM validi accettati e alterati rifiutati come `decode_fits`); FITS in streaming uguale byte per byte a `encode_fits`; selezione uguale a `median_of`; pianificatore sui casi g-l; job reale con working set ≥ 8 volte un budget manuale: residenza `blocks`, tre artefatti uguali byte per byte a quelli del budget ampio, picco del pool ≤ budget, uscita entro le tolleranze di T-M2E-02 rispetto all'oracolo su un sottoinsieme di pixel, RSS riportato; CFA con mediane per canale, piani di varianza, INVALID e saturazione uguali fra residenze per più `tile_rows` e worker; stessi arresti fra residenze (`var.plane_values`, `calib.normalization_invalid`); `B_min` passa e `B_min − 1` si ferma; staging oltre quota e assenza di `scratch` fermano il preflight. |
| T-M2R3-05 | ENOSPC su spill, su ogni passo del checkpoint (precedente o nuovo, mai parziale, resume che completa) e sull'artefatto in streaming nel job a blocchi, e sugli artefatti nel job a residenza intera: `io` con errno 28, nessuna pubblicazione, temporanei rimossi, quota rilasciata; quota restituita dopo un `pwrite` fallito che aveva esteso il file, scrittura corta reale (RLIMIT_FSIZE) con estensione e quota dei byte scritti, scrittura concorrente nel tratto incerto conservata; contenuto in streaming senza digest, con digest diverso o con sorgente che fallisce: arresto, nessun file. |
| T-M2R3-06 | Processo ucciso dopo un checkpoint, resume identico: artefatti uguali all'esecuzione continua, task ripresi > 0; resume con worker diversi: `resume_mismatch`; staging alterato su un task completato: `sched.checkpoint_digest`; checkpoint e staging rimossi dopo la pubblicazione e conservati dopo stop e annullamento; checkpoint senza scratch: `calib.checkpoint_scratch`. |
| T-M2R3-07 | Con sorgente PSI sintetica: il job in coda non è ammesso sopra soglia (soglia inclusa) e lo è quando la pressione cala; pressione salita durante l'attesa della memoria ricampionata all'ammissione effettiva; annullamento che interrompe un intervallo di 30 s; il job in corso conserva piano e `recipe_digest`; letture nel report e nella provenance; monitor con i job in attesa; annullamento durante l'attesa; sorgente non interpretabile; prenotazione impossibile durante l'esecuzione: stop con checkpoint e resume che completa; `pressure_poll_ms` persistito con origine e validato. |

## Estensione R2.r: piano del job del master

Perimetro dichiarato prima del codice. Copre F-RES-03 per il job del master di C-02.a e la parte «piano del job» di F-CAL-01.a: worker, tile e coda dei task del master li sceglie il pianificatore dalla `resource_config` e dal budget del pool. Non copre: checkpoint, spill e resume del job del master; pressione PSI durante l'esecuzione del master; un master il cui minimo supera il budget si ferma (D8: la pila non è mai residente, quindi non c'è una residenza più piccola da scegliere).

### Ingresso

`planner_input.frame_count` = numero `n` di frame del gruppo. Con `frame_count` > 0 `plan_resources` e `compute_plan_bounds` usano il modello del master qui sotto; con 0 il modello della calibrazione (estensioni R3.1 e R3.2), invariato. Nel modello del master `input_peak_bytes` è il picco di lettura del frame più grande (`P`, un frame letto per intero alla volta), non la somma. `checkpoint` dichiarato o un campo della residenza a blocchi diverso dal valore iniziale (`block_*` non nulli, `normalization_channels` ≠ 1) con `frame_count` > 0: `invalid_input`, `resources.planner_input` (il master non li usa, e un campo ignorato sarebbe una scelta nascosta). `out_sample_bytes` oltre 16: `invalid_input`, `resources.planner_input` (i tipi di uscita hanno 4 o 8 byte; il limite tiene i prodotti dentro 128 bit).

### Modello

Simboli: `n`, `W`, `H`, `S = W·H`, `E` = byte per campione di uscita, `P`, `HB` = limite dell'header di uscita, `M` = `report_margin_bytes` della configurazione, `D` = 2^20 (blocco della riverifica del digest, `master_digest_chunk_bytes`), `K` = 32 (statistiche per pixel del report, `master_stats_bytes_per_pixel`), `C` = CPU utilizzabili (dimensione di `cpu_set`, altrimenti `cpu_count`), `B` = budget del pool.

```
out      = S·(2E + 2)                                  uscita (campioni, varianza, maschera)
shared   = P + 8·S + out + K·S + (out + HB) + D + M    frame letto, accumulatori f64, uscita, statistiche, codifica
task(t)  = 16·n + t·W·(10·n + 8)                       master_task_bytes(n, t, W): puntatori, righe f64 e bit
                                                       degli n frame, appoggio della lettura
t0       = tile esplicito, oppure min(64, max(1, ceil(H / (4·C))))      (lo stesso di R3.1)
t_min    = tile esplicito, oppure 1
minimum_feasible_bytes = shared + task(t_min)          (un worker)
k        = worker esplicito, oppure 1
tile     = tile esplicito, oppure min(t0, floor((floor((B − shared) / k) − 16·n) / (W·(10·n + 8))))
T        = ceil(H / tile)
workers  = worker esplicito, oppure min(C, T, floor((B − shared) / task(tile)))
peak     = shared + workers·task(tile)
working_set = shared + min(C, ceil(H / t0))·task(t0)
```

Il tile automatico è il più grande `t ≤ t0` per cui `k` task entrano nel budget: il budget riduce prima il tile, poi i worker. Con `tile < t0` i worker automatici valgono 1, perché `2·task(t) ≤ B − shared < task(t + 1)` è impossibile per `t ≥ 1`. Il piano riporta `frame_residency = blocks` (i task leggono i frame a blocchi di righe con `pread`; la pila non è mai residente), `master_residency = whole`, nessuno spill, `staging_bytes` = 0, `whole_minimum_bytes` = `minimum_feasible_bytes` (il modello ha una sola residenza), `budget_below_working_set = (B < working_set)`, `task_queue_capacity` dalla configurazione, `user_fixed` come in R3.1. Il piano entra nella provenance del job (`details.resource_plan`) e non cambia durante l'esecuzione.

### Stop

Tutti prima di ogni prenotazione, con `budget`, `sched.job_exceeds_budget` e nel contesto `picco`, `budget_bytes`, `minimum_feasible_bytes`, `shared_bytes`, `per_task_bytes` (del tile del caso), `working_set_bytes`, `residenza` = `master`:

- `B < minimum_feasible_bytes` (anche in automatico), con `picco` = `minimum_feasible_bytes`;
- worker esplicito `k` e tile automatico senza alcun `t ≥ 1` che entri, con `picco` = `shared + k·task(1)`;
- worker esplicito con `peak > B`.

Ogni grandezza del modello si calcola con prodotti e somme controllati; `task` è `master_task_bytes`. `shared`, `minimum_feasible_bytes`, `working_set` o il `picco` oltre 2^64 − 1 danno lo stesso stop con `non rappresentabile` al posto del valore nel contesto: è un piano oltre ogni budget. Vale anche per `compute_plan_bounds`, che col modello del master non ha altri stop per budget. Limite dichiarato: un `working_set` non rappresentabile (possibile solo con `C·task(t0)` oltre 2^64, cioè con un tile o un numero di frame fuori da ogni memoria reale) ferma anche un piano che entrerebbe con meno worker.

Tabella di riferimento (calcolata a mano; ingressi del pianificatore dati come numeri): `n` = 10, W = 1000, H = 1000, S = 10^6, E = 4, P = 4 000 000, HB = 100 000, M = D = 1 048 576, K = 32. `out` = 10 000 000; `shared` = 4 000 000 + 8 000 000 + 10 000 000 + 32 000 000 + 10 100 000 + 1 048 576 + 1 048 576 = 66 197 152; `task(t)` = 160 + 108 000·t, `task(1)` = 108 160; `minimum_feasible_bytes` automatico = 66 305 312. Con C = 4: `t0` = 63, `task(63)` = 6 804 160, `working_set` = 66 197 152 + 4·6 804 160 = 93 413 792.

| Caso | B | C | esplicito | Atteso |
|---|---|---|---|---|
| p | 104 857 600 | 4 | — | tile 63, T 16, workers 4, picco 93 413 792, sotto working set: no |
| q | 93 413 791 | 4 | — | tile 63, workers 3, picco 86 609 632, sotto working set: sì |
| r | 70 000 000 | 4 | — | tile 35 (floor(3 802 688 / 108 000)), T 29, workers 1, picco 69 977 312 |
| s | 66 305 312 | 4 | — | tile 1, T 1000, workers 1, picco 66 305 312 |
| t | 66 305 311 | 4 | — | stop, `minimum_feasible_bytes` 66 305 312 |
| u | 104 857 600 | 4 | workers 2 | tile 63, workers 2, picco 79 805 472 |
| v | 70 000 000 | 4 | workers 2 | tile 17 (floor(1 901 264 / 108 000)), T 59, picco 69 869 472 |
| w | 66 305 312 | 4 | workers 2 | stop, picco 66 413 472, `minimum_feasible_bytes` 66 305 312 |
| x | 104 857 600 | 2 | tile 10 | tile 10, T 100, workers 2, picco 68 357 472, `minimum_feasible_bytes` 67 277 312 |
| y | 104 857 600 | 4 | tile 400 | stop, `minimum_feasible_bytes` 109 397 312 |
| z | 2^64 − 1 | 4 | tile 2^32 − 1, `n` 13 106, W 65 536 | stop, `per_task_bytes` e `minimum_feasible_bytes` `non rappresentabile` |

### Estensione M3.b del piano del master

Decisione `docs/decisions/M3b-lacune.md` (C-02.b §b.11, §b.13 punto 5; C-02.b-flat §f.13 punto 11). I termini di questo paragrafo si aggiungono al modello di R2.r e lo sostituiscono dove lo dicono; la tabella di riferimento p-z sopra vale per `n` frame con `F(n) = 16·n`, `R = CS = Cn = 0`, e si ricalcola in B3b con i termini nuovi. Il modello di R2.r non usava lo spill: per i frame RAW lo usa, come dice «Frame RAW tramite spill».

#### Ingresso (M3.b)

Nuovi campi di `planner_input`, validi con `frame_count` > 0 (nomi indicativi): `master_row_channels` ∈ {1, 2} (canali presenti in una riga del frame: 1 per un master mono, 2 per un master CFA, perché una riga CFA contiene due delle quattro posizioni del motivo) e `master_raw_frames` (booleano: i frame del gruppo sono RAW). Un valore fuori da {1, 2}: `invalid_input`, `resources.planner_input`. Il metodo di combinazione non è un ingresso: i buffer dei metodi si contano tutti, per la quota massima di ogni metodo (limite dichiarato sotto). Con `master_raw_frames` il pianificatore legge `scratch` e la sua quota dalla `resource_config`.

#### Modello (M3.b)

Simboli nuovi: `Cr` = `master_row_channels`; `q(n) = 8·⌈n/8⌉`.

```
buffer per task (indipendenti dal tile, uno per task, un pixel alla volta):
  puntatori           16·n                        (già in R2.r)
  ordinamento         16·n    coppie (valore f64, indice canonico) di median e winsorized (C-02.b §b.8)
  indicatori          q(n)    uno per frame, per sigma_clip (C-02.b §b.1, §b.11)
  contatori           24·n + 544    parziali del task, sommati in finalize nei totali persistenti Cn
                              rifiutati, saturi e invalidi per frame (3 · 8 · n) più, per canale
                              (bound a 4): conteggi per bit (16 · 8 · 4 = 512) e pixel con rejection (4 · 8 = 32)
  F(n) = 16·n + 16·n + q(n) + 24·n + 544 = 56·n + q(n) + 544

task(t)   = F(n) + t·W·(10·n + 8)                 (sostituisce 16·n + t·W·(10·n + 8))

termini condivisi nuovi:
  righe     R = 16·Cr·H·n
              accumulatori in virgola mobile del report per riga: Σr e Σr² (2 · 8 byte) per frame, per canale di
              riga e per riga (C-02.b §b.7, §b.11); il flat non ha somme di riga (mediana e massimo si calcolano
              sui piani contati in K·S)
  costanti  CS = 120·n + 168
              pesi w, a, c (24·n); W e T (16); per frame e canale m, 1/m, r (3 · 8 · 4 · n = 96·n); κ (8);
              per canale Σ(1/m), m_H e ρ (3 · 8 · 4 = 96); A (8) e budget (8); norm_level_bias_bound per canale
              (4 · 8 = 32) (C-02.b §b.6, C-02.b-flat §f.2, §f.6, §f.13 punto 11)
  contatori persistenti  Cn = 24·n + 544
              totali interi (rifiutati, saturi, invalidi per frame; conteggi per bit e pixel con rejection per
              canale), somma dei parziali dei task in finalize

shared'   = shared + R + CS + Cn
spill     Z = n·S·6 se master_raw_frames, altrimenti 0: quota di spill richiesta, non memoria del pool
            (vedi «Frame RAW tramite spill»)
task(t)   = F(n) + t·W·(10·n + 8)
minimum_feasible_bytes = shared' + task(t_min)
tile      = tile esplicito, oppure min(t0, floor((floor((B − shared') / k) − F(n)) / (W·(10·n + 8))))
peak      = shared' + workers·task(tile)
working_set = shared' + min(C, ceil(H / t0))·task(t0)
```

Byte per task in funzione di `n`, `w` (cioè `W`) e `tile_rows` (`t`): `task(t) = 56·n + 8·⌈n/8⌉ + 544 + t·W·(10·n + 8)`. Il confronto con R2.r attuale: `master_task_bytes(n, t, W)` in `master.cpp` calcola `16·n + t·W·(10·n + 8)` (puntatori `n·(8 + 8)`, `t·W` per frame `n·(8 + 2)`, appoggio `8·t·W`); la proposta aggiunge solo `40·n + q(n) + 544` per task, indipendente da `t`. I termini `P`, `8·S`, `out`, `K·S`, `(out + HB)`, `D`, `M` di `shared` non cambiano. `K` = 32 resta valido finché i dati per pixel del report sono quelli attuali: `lbe` (8 byte), `ratio` (8), `nonpositive` (1), copia del piano della varianza per la mediana (8) = 25 byte (`master_plan` e `channel_report` in `master.cpp`). Con `median_ratio` `norm_level_bias_bound` è una costante per canale (C-02.b-flat §f.6, §f.7), contata in `CS`; l'unico dato per pixel è il suo rapporto col piano, già contato in `ratio` (8 byte); `level_bias_estimate` è `null` (C-02.b-flat §f.13 punto 3). Se B11 aggiunge un array per pixel oltre questi quattro, `K` cresce di 8 e il test lo mostra.

Limite dichiarato: il modello riserva i buffer di ogni metodo anche se il metodo scelto non li usa. L'eccesso massimo per task è `40·n + q(n) + 544` byte (ordinamento, indicatori, contatori già allocati comunque) e `CS` non dipende dal metodo; per `n` = 1024 sono circa 42 KB per task. Un kernel che ordina più pixel insieme (corsie SIMD) moltiplicherebbe il termine di ordinamento per il numero di corsie: oggi l'ordinamento è per pixel (C-02.b §b.11) e il modello non lo prevede.

#### Stop (M3.b)

Invariato nella forma. Con `shared'` e `task` nuovi: `B < minimum_feasible_bytes` (anche in automatico); worker esplicito e tile automatico senza alcun `t ≥ 1` che entri, con `picco = shared' + k·task(1)`; worker esplicito con `peak > B`. Ogni grandezza di memoria nuova (`R`, `CS`, `Cn`, `F`, e `P` per i RAW) si calcola con prodotti e somme controllati, come `shared` e `task`; oltre 2^64 − 1 dà lo stesso stop con `non rappresentabile`. `Z` non è memoria del pool: i suoi stop sono quelli di «Frame RAW tramite spill». `Cr` fuori da {1, 2}: `invalid_input`, `resources.planner_input`.

#### Frame RAW tramite spill

Per `master_raw_frames` il job decodifica ogni frame per intero in `prepare` (uno alla volta, dopo la lettura verificata), lo scrive nello spill dichiarato del job (`f32` più maschera `uint16`, righe in ordine) e libera la memoria del frame prima del successivo. D8 resta valido anche per i RAW: la pila non è mai residente; i task leggono le fasce dallo spill (`frame_residency = blocks`).

Memoria. `P` (`input_peak_bytes`) è il massimo fra il picco FITS e, per ogni frame RAW, la dimensione del file più `needed` del decoder (`raw_image_bytes + 6·W·H`; per il decoder DNG `6·W·H + seg.buffer_bytes + zlib_cap`), con `S·6` contato una volta sola. Entra in `shared'` e in `minimum_feasible_bytes`. In `prepare` la decodifica usa la memoria già prenotata dal job in `jc.shared`, come `decode_fits` nel job FITS, senza una seconda `pool->reserve` (ADR-08.b §2.8, modo con prenotazione del chiamante). `needed` si calcola prima del piano, dal solo header e senza campioni, con una funzione pura del decoder (nome indicativo `raw_decode_needed_bytes`, B15a). Il piano si chiude prima di ogni prenotazione: OB-08 vale. La prenotazione interna del decoder non è esclusa dal pianificatore: è dentro `P`.

Spill. Quota richiesta `Z = n·S·6`, con prodotto controllato. Con `master_raw_frames` `resource_plan.spill` è valorizzato da `config.scratch`. Stop, nessun percorso residente alternativo:

- `config.scratch` assente: `invalid_input`, `master.raw_requires_spill`, contesto `frame` (il primo frame RAW in ordine canonico) e `n`; è del job, prima del pianificatore e di ogni lettura.
- `Z` oltre `scratch.quota_bytes` o oltre 2^64 − 1: `budget`, `spill.quota_exceeded`, contesto `richiesti` (o `non rappresentabile`) e `quota`; è del pianificatore, prima di ogni prenotazione.

### Job del master

`master_job_options.resources` (una `resource_config`, nessuna opzione esplicita di worker, tile o coda fuori da essa) entra nel pianificatore con `frame_count` = `n`, `C` dalla configurazione e `B` = budget del pool; lo scheduler riceve `scheduler_tuning_of(resources)` (capacità della coda dei job e `cpu_set` dei worker). Con lo snapshot del budget la configurazione con le origini entra nella provenance (`budget.resources`), come per la calibrazione; senza snapshot non viene registrato nulla (limite dichiarato in `master.hpp`).

### Test R2.r

| ID | Clausola |
|---|---|
| T-M2R2R-01 | Pianificatore sui casi p-z, con `compute_plan_bounds` coerente col piano; `checkpoint` o residenza a blocchi con `frame_count` > 0 e `out_sample_bytes` > 16: `resources.planner_input`; `frame_count` = 0 lascia invariati i casi a-o. |
| T-M2R2R-02 | Job reale con worker e tile automatici: il `job_plan` passato allo scheduler è quello di `plan_resources` sugli ingressi del job; col budget pari al minimo tile 1 e un worker; `cpu_set` di una CPU dà un worker e ogni task del master, letto nel thread del worker, ha l'affinità di quella sola CPU; master bit-identico al calcolo in memoria in ogni caso. |
| T-M2R2R-03 | Coda: `task_queue_capacity` configurata diversa dal default arriva nel `job_plan` e nella provenance; il margine configurato cresce `shared_bytes` della differenza. |
| T-M2R2R-04 | Stop per budget nel job: budget = minimo − 1 (automatico), worker esplicito oltre il budget, tile esplicito il cui piano supera il budget: `sched.job_exceeds_budget` con `minimum_feasible_bytes` della formula, nessuna prenotazione (picco del pool 0), nessun master. Piano non rappresentabile: caso z. |
| T-M2R2R-05 | Provenance: con lo snapshot, `budget.resources` uguale a `resource_config_json` della configurazione (origini comprese) e `details.resource_plan` uguale al piano; senza snapshot nessun `budget`. |
| T-M3B-MEM-01 | Pianificatore con i termini nuovi: caso di riferimento di R2.r ricalcolato a mano con `Cr` = 1 e `Cr` = 2 e con `n` = 10 (`F(10)` = 560 + 16 + 544 = 1120; `R` = 16·Cr·1000·10 = 160 000·Cr; `CS` = 1368; `Cn` = 784) e con `n` = 3 (dove `q(n)` = 8); caso con `master_raw_frames`: `P` = file + `needed`, `resource_plan.spill` valorizzato, `Z` = n·S·6; stop `master.raw_requires_spill` senza `scratch`, stop `spill.quota_exceeded` con quota minore di `Z` e con `Z` non rappresentabile, entrambi prima di ogni lettura e prenotazione; piano non rappresentabile con `n` o `H` enormi; `minimum_feasible_bytes` − 1, anche per un master RAW, → stop prima di ogni prenotazione (picco del pool 0); tile automatico a confine (`tile` = 1 contro 0); `Cr` fuori da {1, 2} → `resources.planner_input`; T-M2R2R-01…05 rieseguiti con i valori ricalcolati. |

## Estensione M3.c: piano della calibrazione `.b`

Emendamento L11 e L4 di M3.c (decisioni del coordinatore dell'11 novembre 2026, `docs/decisions/M3c-lacune.md`), scritto prima del codice come l'estensione R2.r del master. Copre il piano del job della ricetta `.b` di ADR-16.b: slot `bias`, piani di varianza degli slot usati, light RAW nello spill. Non copre: lo slot della bad pixel map (lo aggiunge il contratto della mappa, unità C0b, dopo L3) e il job che produce la mappa (piano proprio, nel contratto della mappa). La ricetta `.a` resta col modello delle estensioni R3.1 e R3.2, invariato.

### Ingressi e slot

Gli slot della ricetta `.b` sono `light`, `bias`, `dark`, `dark_flat`, `flat`; uno slot non usato dalla ricetta è vuoto (ADR-16.b §b.11) e non entra nel piano. Nelle formule di R3.1 e R3.2 «i quattro ingressi» diventano gli slot usati dalla ricetta: `P` (residenza intera) è la somma dei picchi di lettura dei file degli slot usati; `R_raw`, `R_band` e `G` (residenza `blocks`) sommano su `k` negli slot usati. Ordine di lettura e di controllo dei piani di varianza: quello di `.a` (light, dark, flat, dark_flat) con `bias` dopo il light. `V_k` = 1 se lo slot ha `variance_source = plane` (HDU `VARIANCE` letto, compreso il piano di `Var(Q)` del flat con `flat.given_q`, ADR-16.b §b.10), 0 con `noise_model`. Gli altri termini (`out_buffers`, `8·S`, `per_task`, `TPL`, digest, istogrammi, `M`) restano quelli di R3.1 e R3.2. `Cn` (canali delle mediane, termine `Cn·4·256·8` degli istogrammi) dipende dalla catena del flat: con una catena che calcola `N` (ADR-16.b §b.15) è 1 o 4 secondo `normalization`, come in R3.2; con `flat.given_q` è 1 o 4 secondo `flat_normalization_declared` del descrittore, perché il job calcola e riporta `N(Q)` con quella modalità (ADR-16.b §b.2; senza il campo un flat `calibrated` è `state_incomplete` e la catena non esiste); con `flat.none` è 0, perché nessuna mediana si calcola e `normalization` deve essere assente (ADR-16.b §b.5, `calib.param_not_applicable`). `Cn` = 0 vale solo per la ricetta `.b` con `flat.none`: per la `.a` (e per R3.2 in generale) il dominio resta {1, 4}, e il pianificatore condiviso lo rifiuta oggi per ogni ricetta (`block_bounds`, `src/core/resources.cpp:531-535`: `invalid_input`, `resources.planner_input`). La `.b` passa dallo stesso `block_bounds` (`plan_resources`, `resources.cpp:568`): l'unità C7 di `plans/M3c.md` estende il dominio di `normalization_channels` a {0, 1, 4} per la sola `.b`, dopo `codegraph impact block_bounds`, lasciando per la `.a` lo stop su 0; test T-M3C-MEM-01. Un'unità che ha bisogno di buffer in più per task o condivisi li aggiunge a questo testo prima del codice.

### Light RAW tramite spill

Regola (L4, opzione A; precedente: «Frame RAW tramite spill» del master, B16). Un light RAW si legge con la lettura verificata (OB-11) e si decodifica per intero in `prepare`, una volta, nel modo con prenotazione del chiamante (ADR-08.b §2.8). Campioni `f32` e maschera `uint16`, righe in ordine, vanno nello spill dichiarato del job (`S·4` + `S·2` byte), e la memoria del frame decodificato si libera prima delle passate sugli altri ingressi. I task leggono le fasce del light dallo spill. Prima della pubblicazione il light si riverifica nel `finalize` (`reverify_input`). Con un light RAW la residenza è `blocks` (`frame_residency` e `master_residency`), come per i frame RAW del master: nessuna residenza intera alternativa.

Simboli: `P_L` = dimensione del file del light più `needed` del decoder (`raw_decode_needed_bytes`, dal solo header, prima del piano), con prodotti e somme controllati; `S·6` del frame decodificato è dentro `needed` e si conta una volta sola.

```
contributo del light RAW a R_raw  = W·(4 + 2)        campioni f32 e maschera uint16 letti dallo spill
contributo del light RAW a R_band = W·(4 + 2)        E = 4, maschera, nessun piano di varianza (noise_model)
contributo del light RAW a G      = 0                le fasce dello spill non hanno digest per blocco:
                                                     il light è verificato prima della decodifica e nel finalize
shared_b' = shared_b + P_L
B_min     = shared_b' + per_task_b
spill  Z' = S·(2E + 2) + S·6                        staging dell'uscita più spill del light
```

Il piano si chiude prima di ogni prenotazione (OB-08). Stop, nessun percorso residente alternativo:

- `config.scratch` assente con un light RAW: `invalid_input`, `calib.raw_requires_spill`, contesto `light`; è del job, prima del pianificatore e di ogni lettura. Con checkpoint dichiarato e `scratch` assente vale questo stop, che precede quello del pianificatore di R3.2 (`calib.checkpoint_scratch`).
- `Z'` oltre `scratch.quota_bytes`, o oltre 2^64 − 1: `budget`, `spill.quota_exceeded`, contesto `richiesti` (o `non rappresentabile`) e `quota`; è del pianificatore, prima di ogni prenotazione.
- `B < B_min` (anche in automatico), worker esplicito con picco oltre `B`, grandezza non rappresentabile: `budget`, `sched.job_exceeds_budget` come in R3.2, con `minimum_feasible_bytes` = `B_min`.

Con checkpoint il light RAW si decodifica di nuovo al resume: stato o identità del decoder diversi danno `integrity`, `calib.decoder_state_changed` (ADR-16.b §b.7, P-LOST), prima di ogni task.

### Tabella di riferimento

Calcolata a mano con gli ingressi della tabella di R3.2 (W = 1000, H = 1000, S = 10^6, E = 4, C = 4, HB = 2 417 280, M = 1 048 576), `Cn` = 1, `t` = 63, `T` = 16, ingressi FITS f32 (`b_k` = `E_k` = 4) senza INVALID e con `V_k` = 1.

- Cinque slot, `light.bias_dark_sub` + `flat.bias_dark_flat_sub`, residenza `blocks`: `R_raw` = 5·1000·8 = 40 000; `R_band` = 5·1000·10 = 50 000; `G` = 10; `in_band` = 63·90 000 = 5 670 000; `per_task_b` = 5 670 000 + 630 000 + 18 000 = 6 318 000; digest 32·16·10 = 5 120; istogrammi 8 192; `TPL` = 5 955 856; `shared_b` = 5 670 000 + 5 120 + 8 192 + 5 955 856 + 1 048 576 = 12 687 744; `B_min` = 19 005 744; `Z` = 10 000 000.
- Light RAW con `light.bias` + `flat.dark_flat` (bias, flat, dark-flat FITS come sopra), `P_L` = 30 000 000 dato come numero: `R_raw` = 6 000 + 3·8 000 = 30 000; `R_band` = 6 000 + 3·10 000 = 36 000; `G` = 6; `in_band` = 63·66 000 = 4 158 000; `per_task_b` = 4 158 000 + 630 000 + 18 000 = 4 806 000; digest 32·16·6 = 3 072; `shared_b'` = 4 158 000 + 3 072 + 8 192 + 5 955 856 + 1 048 576 + 30 000 000 = 41 173 696; `B_min` = 45 979 696; `Z'` = 10 000 000 + 6 000 000 = 16 000 000.
- Due slot, `light.dark` + `flat.none`, `Cn` = 0 (rilievo della review di C0a): `R_raw` = 2·1000·8 = 16 000; `R_band` = 2·1000·10 = 20 000; `G` = 4; `in_band` = 63·36 000 = 2 268 000; `per_task_b` = 2 268 000 + 630 000 + 18 000 = 2 916 000; digest 32·16·4 = 2 048; istogrammi 0; `shared_b` = 2 268 000 + 2 048 + 0 + 5 955 856 + 1 048 576 = 9 274 480; `B_min` = 12 190 480; `Z` = 10 000 000.
- Tre slot, `light.dark` + `flat.given_q` (`V_k` = 1 sul flat: piano di `Var(Q)`), `flat_normalization_declared = global_median`, quindi `Cn` = 1: `R_raw` = 3·1000·8 = 24 000; `R_band` = 3·1000·10 = 30 000; `G` = 6; `in_band` = 63·54 000 = 3 402 000; `per_task_b` = 3 402 000 + 630 000 + 18 000 = 4 050 000; digest 32·16·6 = 3 072; istogrammi 8 192; `shared_b` = 3 402 000 + 3 072 + 8 192 + 5 955 856 + 1 048 576 = 10 417 696; `B_min` = 14 467 696; `Z` = 10 000 000.

### Test M3.c

| ID | Clausola |
|---|---|
| T-M3C-MEM-01 | Pianificatore della `.b` sui due casi della tabella, più una ricetta a due slot (`light.dark` + `flat.none`, `Cn` = 0) e una con `flat.given_q` (`V_k` = 1 sul flat, `Cn` da `flat_normalization_declared`), coi valori della tabella; `Cn` = 0 accettato per la `.b` con `flat.none` e rifiutato per la `.a` con `resources.planner_input`; slot non usati fuori da ogni termine; light RAW: `P_L` dentro `shared_b'`, residenza `blocks`, `Z'`; stop `calib.raw_requires_spill` senza `scratch`, anche con checkpoint dichiarato (nessun `calib.checkpoint_scratch`), e `spill.quota_exceeded` con quota `Z'` − 1 e con `Z'` non rappresentabile, prima di ogni lettura e prenotazione; job reale con budget `B_min` − 1 → stop prima di ogni prenotazione (picco del pool 0), con `B_min` → termina; esteso allo slot della mappa da C11b |

## Fuori da M2

Budget del viewer; eviction della cache; batch di ricerca dell'Advisor (ADR-06.b); prevenzione deadlock fra job diversi oltre la coda FIFO; GPU e VRAM.

## Estensione C-01.b-bpm: piano del job della mappa e slot della mappa nella calibrazione `.b` (M3.c)

Perimetro dichiarato prima del codice (decisioni L3 e L11 di `docs/decisions/M3c-lacune.md`; contratto [C-01.b-bpm](C-01-calibrazione-light.md#estensione-c-01b-bpm-bad-pixel-map-f-cal-04-m3c)). Copre F-RES-03 per il job del nodo di rilevazione della bad pixel map (unità C11a) e lo slot della mappa nel piano della calibrazione `.b` (unità C11b). Non copre: checkpoint, spill e resume del job della mappa (un job fermato si rilancia come job nuovo); pressione PSI durante il job della mappa.

### Ingresso

Campo nuovo di `planner_input` che seleziona il modello della mappa (nome indicativo `bpm_sources` = numero `n_s` ∈ {1, 2} di sorgenti; 0 lascia invariati i modelli esistenti). Con `n_s` > 0: `frame_count` > 0, `checkpoint` dichiarato o un campo della residenza a blocchi diverso dal valore iniziale danno `invalid_input`, `resources.planner_input` (il job della mappa non li usa, e un campo ignorato sarebbe una scelta nascosta); `n_s` > 2 lo stesso. `input_peak_bytes` è la somma `P` dei picchi di lettura delle sorgenti, ciascuno secondo ADR-03.a, «Limiti», punto 3 (file più campioni decodificati, maschera e varianza se l'HDU esiste): le sorgenti restano residenti per tutto il job, perché la classificazione di un pixel le legge entrambe.

### Modello

Simboli: `n_s`, `W`, `H`, `S = W·H`, `S_c` = numero di pixel del canale più grande (`S` per un'immagine mono, `⌈W/2⌉·⌈H/2⌉` per una CFA), `P`, `HB` = limite dell'header di uscita, `M` = `report_margin_bytes`, `D` = 2^20 (`master_digest_chunk_bytes`, blocco della riverifica dei digest in `finalize`), `C` = CPU utilizzabili (dimensione di `cpu_set`, altrimenti `cpu_count`), `B` = budget del pool.

```
out      = 6·S                        mappa in memoria: campioni f32 e maschera uint16
enc      = out + HB                   codifica FITS della mappa (maggiorazione di R3.1)
sel      = 8·S_c                      buffer f64 della selezione: valori validi di un canale, poi scarti
                                      assoluti; riusato fra sorgenti e canali
K_b      = 160·n_s + 64               per sorgente e canale (bound a 4): m̂, M̂ (2 · 8) e tre contatori
                                      interi (alto, basso, source_invalid; 3 · 8), cioè 4 · 5 · 8 = 160;
                                      per canale pixel con β = 1 e pixel marcati da entrambe (2 · 4 · 8 = 64)
shared   = P + sel + out + enc + K_b + D + M
task     = 96·n_s + 64                contatori parziali del task (4 · 3 · 8 per sorgente, più 64),
                                      sommati in finalize; i task leggono le righe delle sorgenti residenti
                                      e scrivono righe disgiunte della mappa
t0       = tile esplicito, oppure min(64, max(1, ceil(H / (4·C))))        (lo stesso di R3.1)
T        = ceil(H / t0)
minimum_feasible_bytes = shared + task                                    (un worker)
workers  = worker esplicito, oppure min(C, T, floor((B − shared) / task))
peak     = shared + workers·task
working_set = shared + min(C, T)·task
```

Il piano riporta `frame_residency = whole`, `master_residency = whole`, nessuno spill, `staging_bytes` = 0, `whole_minimum_bytes` = `minimum_feasible_bytes` (una sola residenza), `budget_below_working_set = (B < working_set)`, `task_queue_capacity` dalla configurazione, `user_fixed` come in R3.1. Il piano entra nella provenance del job (`details.resource_plan`) e non cambia durante l'esecuzione. Il tile non cambia la memoria (`task` non dipende da `t`): cambia solo `T`. `TPL` di R3.2 non serve: la mappa si codifica una volta, dall'immagine residente, come l'uscita della residenza intera di R3.1.

### Stop

Tutti prima di ogni prenotazione e di ogni lettura dei campioni, con `budget`, `sched.job_exceeds_budget` e nel contesto `picco`, `budget_bytes`, `minimum_feasible_bytes`, `shared_bytes`, `per_task_bytes`, `working_set_bytes`, `residenza` = `bpm`:

- `B < minimum_feasible_bytes` (anche in automatico), con `picco` = `minimum_feasible_bytes`;
- worker esplicito con `peak > B`.

Ogni grandezza si calcola con prodotti e somme controllati; oltre 2^64 − 1 dà lo stesso stop con `non rappresentabile` al posto del valore. Il budget si controlla due volte come in ADR-03.a (dopo il piano dagli header e sul buffer letto).

Tabella di riferimento (calcolata a mano; ingressi del pianificatore dati come numeri): W = 1000, H = 1000, S = 10^6, HB = 100 000, M = D = 1 048 576. Due sorgenti CFA: `P` = 36 000 000, `S_c` = 500·500 = 250 000; `out` = 6 000 000; `enc` = 6 100 000; `sel` = 2 000 000; `K_b` = 384; `shared` = 36 000 000 + 2 000 000 + 6 000 000 + 6 100 000 + 384 + 1 048 576 + 1 048 576 = 52 197 536; `task` = 256; `minimum_feasible_bytes` = 52 197 792. Con C = 4: `t0` = 63, T = 16, `working_set` = 52 197 536 + 4·256 = 52 198 560.

| Caso | B | C | Variante | Atteso |
|---|---|---|---|---|
| ba | 104 857 600 | 4 | — | tile 63, T 16, workers 4, picco 52 198 560, sotto working set: no |
| bb | 52 198 559 | 4 | — | workers 3 (floor(1023 / 256)), picco 52 198 304, sotto working set: sì |
| bc | 52 197 792 | 4 | — | workers 1, picco 52 197 792 |
| bd | 52 197 791 | 4 | — | stop, `minimum_feasible_bytes` 52 197 792 |
| be | 52 197 792 | 4 | workers 2 | stop, picco 52 198 048 |
| bf | 104 857 600 | 2 | tile 10 | tile 10, T 100, workers 2, picco 52 198 048 |
| bg | 58 197 791 | 4 | due sorgenti mono (`S_c` = S, `sel` = 8 000 000) | stop, `minimum_feasible_bytes` 58 197 792 (`shared` 58 197 536) |
| bh | 34 197 536 | 4 | una sorgente CFA, `P` = 18 000 000 (`K_b` 224, `task` 160, `shared` 34 197 376) | workers 1, picco 34 197 536 |
| bi | 2^64 − 1 | 4 | W = H = 65 536, `P` = 2^64 − 1 | stop, `shared_bytes` e `minimum_feasible_bytes` `non rappresentabile` |

### Job della mappa

`resources` della configurazione entra nel pianificatore con `bpm_sources` = `n_s`, come per il job del master; lo scheduler riceve `scheduler_tuning_of(resources)`. Ordine: piano dagli header delle sorgenti, prenotazione di `peak`, lettura verificata delle sorgenti (OB-11), statistiche di C-01.b-bpm §bpm.6 nel `prepare` sull'intera immagine (stop `bpm.channel_empty`, `bpm.scale_zero`, `bpm.statistic_nonfinite` prima dei task), task di classificazione per blocchi di `tile` righe, `finalize` con somma dei contatori, riverifica dei digest e pubblicazione di mappa e report. Nessuna prenotazione dopo quella del piano.

### Slot della mappa nel piano della calibrazione `.b`

Si aggiunge all'estensione «piano della calibrazione `.b`» (unità C0a, L11), che somma i termini degli slot usati dalla ricetta. Lo slot `bad_pixel_map`, quando presente, è un ingresso in più nella somma, con i simboli di R3.1 e R3.2:

- **Residenza intera.** `P` comprende il picco di lettura della mappa, `P_map` = file + `S·E_map` + `2·S` (nessun HDU `VARIANCE`, che C-01.b-bpm §bpm.2 ferma dall'header); la mappa resta residente come gli altri ingressi.
- **Residenza a blocchi.** Termini di R3.2 per `k = map`: `b_map` = |BITPIX| / 8 (1 per la mappa del prodotto), `I_map` = 1 se c'è l'HDU `INVALID`, `E_map` = 4 per BITPIX 8, 16 e −32 e 8 per gli altri (ADR-03.a), `V_map` = 0. Quindi `R_raw` cresce di `W·(b_map + 2·I_map)`, `R_band` di `W·(E_map + 2)`, `G` di `1 + I_map`. La passata di validazione dei campioni della mappa nel `prepare` (C-01.b-bpm §bpm.2) usa `in_band`, già contato.
- **Contatori.** Per canale (bound a 4) `map_pixels` e `map_only_pixels`: 64 byte condivisi (totali) e 64 byte per task (parziali, sommati in `finalize`).
- Stop: quelli dell'estensione di C0a, prima di ogni prenotazione; la mappa non usa lo spill.

Riferimento (calcolato a mano sul caso della tabella di R3.2: W = H = 1000, `t` = 63, T = 16), mappa del prodotto con `BITPIX = 8` e senza `INVALID`: residenza a blocchi `R_raw` + 1000 e `R_band` + 1000·(4 + 2) = 6000, quindi `in_band` + 63·7000 = 441 000, `per_task_b` + 441 064, `shared_b` + 441 000 + 32·16·1 + 64 = 441 576, `B_min` + 882 640; residenza intera, file di 2880 + 348·2880 = 1 005 120 byte, `P_map` = 1 005 120 + 6 000 000 = 7 005 120, `W_min` + 7 005 120 + 64 + 64 = 7 005 248.

### Test

| ID | Clausola |
|---|---|
| T-M3C-MEM-02 | Pianificatore sui casi ba-bi; `bpm_sources` con `frame_count` > 0, con `checkpoint`, con un campo della residenza a blocchi, con valore 3: `resources.planner_input`; `bpm_sources` = 0 lascia invariati i casi a-o e p-z. Job reale con budget = minimo − 1 (stop prima di ogni prenotazione e lettura dei campioni, picco del pool 0, nessun artefatto), = minimo (completato, mappa bit-identica a quella con budget ampio), worker esplicito oltre il budget (stop). Piano nella provenance |
| T-M3C-MEM-01 (esteso, C11b) | Piano della calibrazione `.b` con lo slot della mappa, residenza intera e a blocchi: incrementi del riferimento sopra contro il calcolo a mano; minimo − 1 → stop prima di ogni prenotazione; minimo → completato |

## Estensione M3.d: alone a blocchi e piano del job del debayer

Perimetro dichiarato prima del codice (decisione L6 di `docs/decisions/M3d-lacune.md`, opzione A). Copre F-RES-03 per il job del debayer (F-CAL-08, C-03) e fissa la regola generale della lettura a blocchi con alone per gli operatori con supporto a raggio fisso sulla stessa griglia. Non copre: checkpoint e resume a metà job (il job del debayer non li dichiara; un checkpoint richiesto è uno stop, sotto «Ingresso»; un job fermato si rilancia come job nuovo); pressione PSI oltre quella già gestita dallo scheduler per ogni job; il kernel AVX2 dedicato.

### Regola generale: supporto a raggio fisso sulla stessa griglia

Si applica a ogni operatore che legge gli ingressi a blocchi e il cui campione d'uscita in una riga dipende dalle righe d'ingresso entro un raggio fisso di `r` righe, con ingresso e uscita sulla stessa griglia di righe (debayer, convoluzioni, filtri; M3.l e M3.m la citano come regola). Un operatore la cui trasformazione cambia la griglia (resampling, M3.g) non la usa: scrive la propria regola, che dichiara per ogni task l'insieme delle righe d'ingresso. I blocchi di P0 non cambiano: non si sovrappongono, e ogni blocco ha il proprio SHA-256 registrato nella passata P0 («Lettura a blocchi degli ingressi», punti 2 e 3).

- Il task legge per intero, con `read_tile`, ogni blocco di P0 che interseca l'insieme di righe d'ingresso che l'operatore dichiara per quel task. Ogni byte che entra nel calcolo è quindi verificato contro il digest del proprio blocco di P0, senza eccezioni per le righe d'alone: blocco diverso da P0, `integrity`, `input.consumed_digest`, con `input`, `blocco` e `regione`.
- Le righe d'alone non si leggono con una lettura di finestre di righe (`read_fits_rows`): quella non verifica il digest, e un byte non verificato non può entrare nel calcolo.
- Un blocco letto per intero e verificato vale anche se le sue righe fuori dall'alone non servono: la verifica copre il blocco, non la finestra usata.
- Raggio fisso: un task che produce le righe d'uscita `[y0, y1)` richiede le righe d'ingresso `[max(0, y0 − r), min(H, y1 + r))`. Con blocchi di `t` righe, il task `k` (righe d'uscita `[k·t, (k + 1)·t)`) legge i blocchi da `k − ceil(r / t)` a `k + ceil(r / t)`, limitati a `[0, T − 1]`: al più `n_b = min(T, 1 + 2·ceil(r / t))` blocchi.
- Il modello di memoria conta la banda d'ingresso di `n_b` blocchi per ogni task in volo. Una rilettura dei blocchi vicini fra task diversi è prevista e non si memorizza fra task.
- Equivalenza: tutte le grandezze dell'uscita dell'operatore (campioni, maschera, varianza e ogni altro piano che produce) sono bit-identiche fra residenza `whole` e `blocks`, per ogni `tile_rows` e numero di worker (argomento e limite di «Equivalenza» di R3.2).
- Prova: ogni operatore che usa la regola esegue T-M3BASE-11 nella variante a blocchi sul proprio job, con un byte cambiato dopo la passata P0 in una riga d'alone (cioè in un blocco vicino a quello delle righe d'uscita del task): `integrity`, `input.consumed_digest`, nessuna pubblicazione.

### Piano del job del debayer

Ingresso: un solo file FITS con immagine `cfa` (ADR-03.b §b.14, riga `demosaic`); uscita `rgb` a tre piani con lo stesso tipo di campione. Il piano si chiude dai soli header (`peek_header`) prima di ogni prenotazione e di ogni lettura di campioni, come per la calibrazione. Il debayer non ha slot di master né di mappa.

#### Ingresso

Campo nuovo di `planner_input` che seleziona il modello del debayer (nome indicativo `debayer_radius` = raggio `r` ≥ 1 del kernel P0, da C-03; 0 lascia invariati i modelli esistenti). Con `debayer_radius` > 0 il pianificatore usa il modello qui sotto, con questi ingressi: `r`; `V` e `I` (nomi indicativi `debayer_variance`, `debayer_invalid_hdu`, valori 0 o 1); `b` (byte per campione grezzo del primario); `input_peak_bytes` = `P`, picco di lettura del file secondo ADR-03.a, «Limiti», punto 3; `out_sample_bytes` = `E` (4 o 8). Stop `invalid_input`, `resources.planner_input` (il job del debayer non usa i campi seguenti, e un campo ignorato sarebbe una scelta nascosta): `frame_count` > 0; `bpm_sources` > 0; `checkpoint` dichiarato; un campo della residenza a blocchi della calibrazione diverso dal valore iniziale (`block_*` non nulli, `normalization_channels` ≠ 1); `debayer_variance` o `debayer_invalid_hdu` fuori da {0, 1}; `out_sample_bytes` diverso da 4 e 8. Viceversa `frame_count` > 0 o `bpm_sources` > 0 con `debayer_radius` > 0 è lo stesso stop, da qualunque dei tre campi selettori lo si guardi.

#### Modello

Simboli: `W`, `H`, `S = W·H`; `b` = |BITPIX| / 8 del primario; `E` = byte del tipo decodificato (4 per f32, 8 per f64), uguale a quello del tipo d'uscita; `I` = 1 se c'è l'HDU `INVALID`; `V` = 1 se c'è l'HDU `VARIANCE` (l'uscita porta allora `VARIANCE` e `CHANCOV`, ADR-17.b §b.4), 0 altrimenti (nessuna varianza né blocco, C-03 campo 7); `r` = raggio in righe del supporto del kernel P0 (C-03, nominato da D3); `P` = picco di lettura del file; `C`, `B`, `M` come in R3.1; `HB_d = 4·(max_header_cards·80 + 2·2880) = 3 223 040`, limite dell'header di uscita con quattro HDU (primario, `INVALID`, `VARIANCE`, `CHANCOV`; la calibrazione ne ha al più tre); `D = 2^20` (buffer di lettura dello staging nel `finalize`); `t` = `tile_rows` (automatico come in R3.1), `T = ceil(H / t)`.

Residenza `whole` (immagine e uscita residenti):

```
A_out    = 3·S·(E + 2 + 2·E·V)           campioni, maschera, varianza e blocco fra canali dell'uscita (3 piani)
enc      = A_out + HB_d                  codifica FITS (maggiorazione di R3.1)
shared_w = P + A_out + enc + M
per_task_w = 8·W·3·(1 + 2·V)             accumulatori f64 di una riga: campione, varianza e covarianze per piano
W_min    = shared_w + per_task_w         (minimum_feasible_bytes con residenza whole, un worker)
workers  = esplicito, oppure min(C, T, floor((B − shared_w) / per_task_w))
peak     = shared_w + workers·per_task_w
working_set = shared_w + min(C, T)·per_task_w
```

Residenza `blocks` (righe d'ingresso a blocchi con alone, uscita nello staging):

```
R_raw    = W·(b + 2·I + E·V)             byte grezzi per riga dei data unit letti
R_band   = W·(E + 2 + E·V)               byte decodificati per riga (campioni, maschera, varianza)
G        = 1 + I + V                     data unit letti
in_band  = t·(R_raw + R_band)            banda di un blocco
n_b      = min(T, 1 + 2·ceil(r / t))     blocchi letti da un task (regola generale)
out_band = t·W·3·(E + 2 + 2·E·V)         banda d'uscita di un task, 3 piani
per_task_b = n_b·in_band + out_band + per_task_w
TPL      = 2^20 + 2880 + 2·(HB_d + 4·2880·ceil(24·W / 2880)) + 78·W
shared_b = in_band + 32·T·G + TPL + M + D
B_min    = shared_b + per_task_b         (minimum_feasible_bytes con residenza blocks)
Z        = A_out                          staging dell'uscita (byte FITS di tutti i piani)
workers  = esplicito, oppure min(C, T, floor((B − shared_b) / per_task_b))
```

`in_band` ospita le passate del `prepare` (P0 e controlli dei metadati); `32·T·G` sono i digest dei blocchi; `D` è il buffer con cui il `finalize` legge lo staging a pezzi di `D` byte per contare i bit della maschera e comporre il file (non legge più di `D` byte per volta, quindi non usa `in_band` né `out_band`). `TPL` maggiora la codifica del modello di header di una riga con tre piani e quattro data unit, per estensione di quella di R3.2: è un limite, non una misura, e D8 lo conferma leggendo `encode_fits` prima del codice. Il pool impone solo i `pool_buffer`; `TPL`, i digest e il report sono allocazioni contabilizzate nella prenotazione ma non imposte, come in R3.2.

Staging e pubblicazione. Lo staging è indicizzato per data unit e piano: ogni task scrive i byte delle proprie righe nell'offset di ciascun piano, e il `finalize` li legge nell'ordine del FITS. `fits_stream_writer` (`fits_blocks.hpp`) ha oggi uno staging fisso di campioni, maschera e varianza di un solo piano e nessun HDU `CHANCOV`: la sua estensione (HDU `CHANCOV`, staging per data unit e piano, header di quattro HDU) è una modifica dichiarata di un confine condiviso con la calibrazione a blocchi, che porta l'unità D5 di M3.d con `codegraph impact fits_stream_writer` e il rilancio dei test che elenca; il caso di prova è l'uscita in streaming byte per byte uguale a `encode_fits` con `CHANCOV` (T-M3C-VAR-05, parte a blocchi). La pubblicazione in streaming resta quella di R3.2 («Calibrazione a blocchi», punto «Pubblicazione»).

Scelta della residenza (nel preflight, entra nella ricetta del job): `whole` se `B ≥ W_min`, altrimenti `blocks`. `job_plan.spill` è presente se e solo se la residenza è `blocks`, quindi entra nel `recipe_digest`; la scelta non cambia durante l'esecuzione. Il piano riporta `frame_residency` e `master_residency` con lo stesso valore (il debayer non ha master).

#### Stop

Tutti prima di ogni prenotazione e di ogni lettura dei campioni, oltre a quelli di «Ingresso»:

- `B < W_min` con `blocks` che richiede `scratch` non dichiarato: `budget`, `sched.job_exceeds_budget`, con `minimum_feasible_bytes` = `W_min` e `residenza_blocchi` = «scratch non dichiarato» nel contesto.
- `Z` oltre `scratch.quota_bytes`: `budget`, `spill.quota_exceeded`.
- `B < B_min` (anche in automatico): `budget`, `sched.job_exceeds_budget`, con `minimum_feasible_bytes` = `B_min`, `budget_bytes` e `residenza` = `blocks`.
- Worker esplicito con `peak > B`: lo stesso stop.

Ogni grandezza si calcola con prodotti e somme controllati; oltre 2^64 − 1 lo stop è lo stesso con `non rappresentabile` al posto del valore. Il budget si controlla due volte come in ADR-03.a (dopo il piano dagli header e sul buffer effettivamente letto).

#### Tabella di riferimento

Calcolata con uno script `python3 -S` e controllata a mano; ingressi del pianificatore dati come numeri. `W` = `H` = 1000, `S` = 10^6, `E` = 4, `b` = 4, `I` = 0, `V` = 1, `C` = 4, `HB_d` = 3 223 040, `M` = 1 048 576, `D` = 1 048 576, `P` = 18 000 000, `r` = 2 (valore di prova, non il raggio del metodo), `scratch` con quota 50 000 000 salvo dove indicato.

- Whole: `A_out` = 3·10^6·(4 + 2 + 8) = 42 000 000; `enc` = 45 223 040; `shared_w` = 18 000 000 + 42 000 000 + 45 223 040 + 1 048 576 = 106 271 616; `per_task_w` = 8·1000·3·3 = 72 000; `W_min` = 106 343 616. Con `t` = 63 e `T` = 16: `working_set` = 106 271 616 + 4·72 000 = 106 559 616.
- Blocks: `R_raw` = 8 000; `R_band` = 10 000; `G` = 2; `in_band` = 63·18 000 = 1 134 000; `n_b` = min(16, 1 + 2·ceil(2 / 63)) = 3; `out_band` = 63·1000·3·14 = 2 646 000; `per_task_b` = 3·1 134 000 + 2 646 000 + 72 000 = 6 120 000; `TPL` = 1 048 576 + 2 880 + 2·(3 223 040 + 4·2880·9) + 78 000 = 7 782 896; `shared_b` = 1 134 000 + 32·16·2 + 7 782 896 + 1 048 576 + 1 048 576 = 11 015 072; `B_min` = 17 135 072; `Z` = 42 000 000.
- Blocks con `t` = 1 (`T` = 1000): `in_band` = 18 000; `n_b` = min(1000, 1 + 2·2) = 5; `out_band` = 42 000; `per_task_b` = 5·18 000 + 42 000 + 72 000 = 204 000; `shared_b` = 18 000 + 32·1000·2 + 7 782 896 + 1 048 576 + 1 048 576 = 9 962 048; `B_min` = 10 166 048.
- Senza varianza (`V` = 0, `P` = 10 000 000 dato come numero): `A_out` = 3·10^6·6 = 18 000 000; `shared_w` = 50 271 616; `per_task_w` = 24 000; `W_min` = 50 295 616. Blocks: `R_raw` = 4 000; `R_band` = 6 000; `G` = 1; `in_band` = 630 000; `n_b` = 3; `out_band` = 1 134 000; `per_task_b` = 3·630 000 + 1 134 000 + 24 000 = 3 048 000; `shared_b` = 10 510 560; `B_min` = 13 558 560; `Z` = 18 000 000.

| Caso | B | Variante | Atteso |
|---|---|---|---|
| da | 106 343 616 | — | `whole`, `t` 63, `T` 16, workers min(4, 16, floor(72 000 / 72 000) = 1) = 1, `peak` 106 343 616, sotto working set: sì |
| db | 106 343 615 | — | `blocks`, `t` 63, workers min(4, 16, floor(95 328 543 / 6 120 000) = 15) = 4, `peak` 11 015 072 + 4·6 120 000 = 35 495 072 |
| dc | 17 135 072 | — | `blocks`, workers 1, `peak` 17 135 072 |
| dd | 17 135 071 | — | stop, `minimum_feasible_bytes` 17 135 072 |
| de | 106 343 615 | senza `scratch` | stop, `minimum_feasible_bytes` 106 343 616, «scratch non dichiarato» |
| df | 17 135 072 | quota 41 999 999 | stop `spill.quota_exceeded` |
| dg | 17 135 072 | workers 2 espliciti | stop, `peak` 11 015 072 + 2·6 120 000 = 23 255 072 |
| dh | 209 715 200 | — | `whole`, workers min(4, 16, floor(103 443 584 / 72 000) = 1436) = 4, `peak` = `working_set` = 106 559 616, sotto working set: no |
| di | 17 135 072 | `tile_rows` 1 | `blocks`, `n_b` 5, `T` 1000, workers min(4, 1000, floor(7 173 024 / 204 000) = 35) = 4, `peak` 9 962 048 + 4·204 000 = 10 778 048 |
| dj | 100 000 000 | `debayer_radius` 2, `frame_count` 1 | stop `invalid_input`, `resources.planner_input` |
| dk | 100 000 000 | `debayer_radius` 2, `checkpoint` dichiarato | stop `invalid_input`, `resources.planner_input` |

#### Test M3.d

| ID | Clausola |
|---|---|
| T-M3D-MEM-01 | Pianificatore sui casi da-dk; `debayer_radius` = 0 lascia invariati i casi a-f (R3.1), g-o (R3.2), p-z (R2.r) e ba-bi (C-01.b-bpm, M3.c); `debayer_radius` > 0 con `bpm_sources` > 0, con un campo della residenza a blocchi della calibrazione, con `debayer_variance` = 2 e con `out_sample_bytes` = 16: `resources.planner_input`; job reale a residenza intera con budget `W_min` (termina) e `W_min` − 1 (passa a `blocks`, termina); a blocchi con budget `B_min` − 1 → stop prima di ogni prenotazione (picco del pool 0, nessun artefatto), `B_min` → termina con uscita bit-identica a quella con budget ampio; senza `scratch` e con quota `Z` − 1: stop; ingresso senza varianza (`V` = 0): `W_min` e `B_min` della riga «Senza varianza» |
| T-M3BASE-11 (variante a blocchi del debayer) | Byte cambiato dopo P0 in una riga d'alone: `integrity`, `input.consumed_digest`; (a)-(e) di BASE §3.2 |

## Estensione M3.e: piano del job delle stelle

Perimetro dichiarato prima del codice (decisione L13 di `docs/decisions/M3e-lacune.md`, opzione A). Copre F-RES-03 per il job che esegue C-04 su un light calibrato (F-REG-01; unità E10 di M3.e): residenza intera, minimo fattibile e stop prima di ogni prenotazione. Non copre: residenza a blocchi (un sensore il cui minimo supera il budget si ferma, non degrada; il limite è dichiarato nel contratto C-04 e nel report); checkpoint e resume (il lavoro è per frame e si ricalcola: un checkpoint richiesto è uno stop, sotto «Ingresso»); il kernel AVX2 dedicato (L14: codice scalare comune ai due percorsi); la memoria della forma sbiancata di G-NOISE-L e delle funzioni pure sulla pila (covarianza non diagonale, finestra densa): sono del job che le chiama (`stack.stars` di M3.h), che scrive il proprio piano; il job delle stelle ha covarianza diagonale dal piano di varianza. La pressione PSI resta quella già gestita dallo scheduler per ogni job.

### Ingresso

Due ruoli, aperti con la dichiarazione del loro formato (BASE §2.5):

- `light`: un solo FITS `.b` (mono o CFA, `variance_scope = independent`). Tre data unit letti: primario (campioni), `INVALID` e `VARIANCE`; nessun HDU `CHANCOV` (solo per `rgb`, ADR-03.b §b.8). `decode_fits` costruisce un'immagine con i campioni, la maschera a 2 byte per campione (`invalid_mask`, sempre allocata da `make_image`) e la varianza (stesso tipo dei campioni) mentre il buffer del file è ancora vivo: il picco di lettura è `fits_plan.peak_bytes` = file + campioni + maschera + varianza (ADR-03.a, «Limiti», punto 3).
- `report`: un file `json` (formato dichiarato da BASE §2.5, emendamento J): il report della `.b` con la voce «saturazione valutata» per ruolo. Nessun piano degli header: la sola grandezza nota prima della lettura è la dimensione da `fstat`.

Uscita: nessun HDU FITS e nessuna immagine. Gli artefatti sono documenti JSON canonici e testo (lista stelle, scoring, artefatto PSF, esito di G-NOISE-L, report JSON e report testuale), tenuti ciascuno in un solo buffer di byte fino a `write_files`. Nessun artefatto ha il tipo `image`: i controlli sull'immagine d'uscita (OB-20, OB-21; T-M3BASE-23 considera i soli artefatti `image`) non si applicano a questo tipo. Le regole d'uscita che dipendono dal tipo non passano da `operator_output_invariants_hold(const image&)` (punto 72 a di `docs/decisions/M3-interfacce.md`): «nessun artefatto su errore» lo verifica T-M3BASE-14 dalla voce del registro, per ogni tipo; «nessuna lista vuota con zero stelle» lo verifica T-M3E-ZERO-01 nell'unità dell'operatore (E9). La voce ha una sola variante, con `checkpoint` e `scratch` falsi (`job_type_variant`), quindi T-M3BASE-15 e T-M3BASE-19 non girano su di essa.

Campo nuovo di `planner_input` che seleziona il modello delle stelle: `stars_candidates` (nome indicativo) = tetto `N_c` ≥ 1 dei candidati, parametro di ricetta obbligatorio senza default (assente: `stars.param.max_candidates`, E4; fissato in C-04, E0b; deciso dal coordinatore, punto 73); 0 lascia invariati i modelli esistenti. Con `stars_candidates` > 0 il pianificatore usa il modello qui sotto, con questi ingressi, tutti nomi indicativi: `stars_cfa` ∈ {0, 1} (immagine CFA: detection sul superpixel, L2 = D); `stars_stamp_side` = lato `m` ≥ 1 dello stampo di fit; `stars_bkg_cell` = lato `c` ≥ 1 della cella del fondo (L4); `stars_kernel_radius` = raggio `r_k` ≥ 0 del kernel di detection; `stars_report_bytes` = `R` ≥ 1, dimensione del file `report` letta con `fstat`; `input_peak_bytes` = `P`, picco di lettura del file `light` secondo ADR-03.a, «Limiti», punto 3 (`fits_plan.peak_bytes`; la coverage la aggiunge al picco l'unità di M3.g, ADR-03.b §b.8); `out_sample_bytes` = `E` (4 o 8), byte del tipo decodificato: non entra nelle formule (`P` lo contiene già) ed è validato perché `check_planner_input` richiede `out_sample_bytes` > 0 per ogni modello.

Stop `invalid_input`, `resources.planner_input` (il job non usa i campi seguenti, e un campo ignorato sarebbe una scelta nascosta):

- `frame_count` > 0, `bpm_sources` > 0 o `debayer_radius` > 0: i campi selettori (quattro, cinque con `registration_k` di M3.f, sei con `resample_out_width` di M3.g) si escludono a vicenda, e lo stop è lo stesso da qualunque lo si guardi;
- `checkpoint` dichiarato (il job non ha checkpoint né resume);
- un campo della residenza a blocchi diverso dal valore iniziale (`block_raw_bytes_per_row`, `block_band_bytes_per_row`, `block_regions` non nulli, `normalization_channels` ≠ 1);
- `master_row_channels` ≠ 0 o `master_raw_frames` vero; `debayer_variance` o `debayer_invalid_hdu` ≠ 0;
- `header_bound_bytes` ≠ 0 (nessun header di uscita);
- `stars_cfa` fuori da {0, 1}; `stars_stamp_side`, `stars_bkg_cell` o `stars_report_bytes` uguali a 0; `out_sample_bytes` diverso da 4 e 8;
- un campo `stars_*` diverso da 0 con `stars_candidates` = 0.

### Modello

Simboli: `cfa` = `stars_cfa`; `W`, `H`, `S = W·H`; `S_q = ceil(W/2)·ceil(H/2)` (superpixel 2×2 per `stars_cfa` = 1); `S_d = S` se `stars_cfa` = 0, altrimenti `S_q` (pixel della griglia di detection); `N_c`, `m`, `c`, `r_k`, `R`, `P` come sopra; `C`, `B`, `M` come in R3.1; `t` = `tile_rows` (automatico come in R3.1), `T_b = ceil(H / t)`. Costanti del modello, limiti e non misure: `Q_c = 64` (record di un candidato, compresi centro, estensione, incertezza del centro e livello di soglia per l'isolamento di G-PSF; C-04 §6.2), `Q_b = 64` (record di una cella del fondo), `Q_o = 2048` (byte di JSON canonico per stella), `O_0 = 2^20` (documenti fissi e albero `json` di una stella), `p_max = 8` (parametri del fit: centro, flusso, fondo locale, due scale, angolo, `β`; L16 di `docs/decisions/M3e-lacune.md`), `F_t = 2^14` (matrici `p×p`, parametri e covarianze di un task), `Q_f = 2048` (risultati di una stella fra fit e serializzazione: parametri `p_max` double, covarianza 36 double, metriche con incertezze, flag, più il contributo della stella alle riduzioni di G-PSF, al più `p_max² + p_max` = 72 double: complemento di Schur e gradiente ridotto sulla forma, 20 double; matrice della sostituzione all'indietro e suo termine noto, 20; parametri di disturbo dei due fit, 8; covarianza dei disturbi, 10; termine del bias, 4; livello delle ali e somma dei pesi, 2; statistica d'eleggibilità e incertezze del margine, 4; C-04 §6.7), `Q_s = 512` (record JSON canonico di una stella in `astro.psf.v1`: identificativo, posizione, fondo locale e flusso con le incertezze, livello delle ali; 9 campi, al più 344 byte: 128 di chiavi e separatori, 8 numeri f64 di al più 25 caratteri, identificativo di al più 16 cifre; C-04 §7.1). Il modello vale per M2 di L4, scelto da C-04 (§4.5): due passi di fondo e detection che si susseguono sugli stessi piani (la mappa del passo 2 sovrascrive quella del passo 1, la seconda detection riusa `A_d`, la maschera delle sorgenti del passo 1 sta nel piano di `S` byte di `G_n`), quindi nessun termine in più; con CFA due mappe del fondo, sulla griglia superpixel e sul sottoreticolo del canale del fit (C-04 §6.9), nel termine `BKG`. Ogni costante la conferma l'unità che la usa leggendo il proprio codice prima di scriverlo (E6: `Q_c`, filtrati ed etichette; E5: `Q_b` e il termine `G_n`, con il vincolo sotto; E7a, E7b, E8, E9: `Q_f`; E7a: `p_max`, `F_t`; E8 ed E9: `Q_s`; E9: `Q_o`, `O_0`); un valore che non basta si emenda qui, non si aggira.

```
A_d      = S_d·(8 + 8 + 4) + 4·ceil(S_d / 2) + 18·S_q·cfa
           filtrato f64, varianza del filtrato f64, etichette u32, genitori dell'unione (al più ceil(S_d/2) etichette
           provvisorie con connettività 4 o 8), superpixel f64 + f64 + 2 byte (campione, varianza, maschera) se CFA
CAND     = N_c·Q_c                                      record dei candidati
RES      = N_c·Q_f                                      risultati per stella, dimensionati sul tetto N_c
G_n      = 9·S                                          G-NOISE-L: residui centrati per cella (f64, 8·S) per la MAD globale
                                                        sull'unione delle celle, più la maschera dilatata (1 byte per pixel)
BKG      = Q_b·(ceil(W_d/c)·ceil(H_d/c) + cfa·ceil(ceil(W/2)/c)·ceil(ceil(H/2)/c))
           mappe del fondo a griglia (L4); `W_d × H_d` griglia di detection (`W × H`, o `ceil(W/2) × ceil(H/2)`
           con CFA); il secondo termine è la mappa del canale del fit; il fondo per pixel si interpola
KT       = 16·(2·r_k + 1)²                              tabelle del kernel e del suo quadrato
R_in     = 160·R                                        file del report (R) + albero json (104 byte per nodo più 32
                                                        per la chiave, al più R nodi, con la crescita dei vettori di
                                                        `parse_json`, fino a 3× in riallocazione) + forma canonica (3·R)
OUT      = N_c·(Q_o + Q_s) + O_0                        byte dei documenti di uscita: lista (`Q_o` per stella), record
                                                        per stella di `astro.psf.v1` (`Q_s`), documenti fissi (`O_0`)
shared_s = P + R_in + A_d + CAND + RES + BKG + G_n + KT + OUT + M
T_flt    = 16·W                                         accumulatori di riga del filtro (valore e varianza)
T_bkg    = 16·c²                                        copia dei campioni di una cella e copia di lavoro per mediana e MAD
T_fit    = 8·m²·(5 + 2·p_max)                           stampo: campioni, varianza, pesi, modello, residui, jacobiano e sua copia di lavoro
T_psf    = 8·m²·(9 + 2·p_max)                           stampo di una stella nei fit di G-PSF: lo stesso stampo e gli stessi piani
                                                        di T_fit, più le tre derivate seconde del profilo rispetto al centro e
                                                        il vettore del bias (C-04 §6.7)
per_task_s = max(T_flt, T_bkg, T_fit, T_psf) + F_t      le fasi dei task si susseguono, non si sovrappongono
T_s      = max(T_b, ceil(W/c)·ceil(H/c), N_c)           limite superiore dei task di una fase
S_min    = shared_s + per_task_s                        (minimum_feasible_bytes, un worker)
workers  = esplicito, oppure min(C, T_s, floor((B − shared_s) / per_task_s))
peak     = shared_s + workers·per_task_s
working_set = shared_s + min(C, T_s)·per_task_s
```

Conteggio dei buffer e degli HDU, uno per uno. Ingresso `light`: il buffer del file (in `P`), i campioni (`S·E`), la maschera (`2·S`) e la varianza (`S·E`) dell'immagine decodificata (in `P`); G-NOISE-L e la detection leggono questi piani e non ne fanno copie. Ingresso `report`: `R_in`. Uscita: zero HDU FITS e zero immagini; `OUT` sono i byte dei documenti. Aggiunti dal job: i piani di `A_d` (la detection li costruisce una volta e li tiene per tutto il job), `CAND`, `BKG`, `KT`. Il fondo per pixel non ha un piano: si interpola dalla mappa a griglia. Vincolo su E5: G-NOISE-L (forma N1) calcola la mediana per cella con le celle del fondo (in `T_bkg`), poi la MAD globale sull'unione delle celle sui residui centrati, tenuti in `G_n` (copia di `8·S` byte, non altro); la maschera dilatata delle sorgenti è un piano di `S` byte in `G_n`, calcolato dalle etichette di `A_d`. Aggiunti anche `RES`: ogni stella scrive i propri risultati nella posizione fissata dall'ordine deterministico della lista. La PSF del frame (G-PSF) non ha una matrice densa di tutte le stelle, né una mappa del fondo, né uno stampo proprio: a ogni valutazione dei due fit di G-PSF ogni stella ricalcola il proprio stampo (`T_psf`) e scrive il suo contributo in `RES`; le riduzioni (somma dei complementi di Schur, sistema ridotto di al più `6·p_s ≤ 24` incognite, in `F_t` del thread che riduce) le esegue un solo thread nell'ordine della lista, quindi il risultato è bit-identico per ogni numero di worker (vincolo su E8). Le fasi del filtro, del fondo, di G-NOISE-L e dei fit si susseguono: nessun buffer di una fase è riusato da un'altra, e tutto ciò che sta in `shared_s` è prenotato prima della prima lettura. I documenti d'uscita si costruiscono in buffer riservati alla dimensione massima, senza crescita per raddoppio.

Scelta della residenza: sempre `whole`. `job_plan.spill` è assente; il piano riporta `frame_residency` = `master_residency` = `whole`. Un `scratch` presente nella configurazione non è usato.

Limiti dichiarati: `T_s` è un limite superiore dei task di una fase, non il loro numero, e serve solo a non pianificare più worker dei task possibili. I buffer allineati a 64 byte (`aligned_buffer`) sprecano al più 63 byte ciascuno, assorbiti da `M`. Il pool impone solo i `pool_buffer`; quali piani lo siano lo dichiara E10 leggendo l'allocatore, e gli altri sono allocazioni contabilizzate nella prenotazione e non imposte, come `TPL` in R3.2. Le dimensioni dei documenti di uscita sono un limite (`Q_o`, `Q_s`, `O_0`; la somma dei documenti non supera `OUT`): il limite superato è uno stop del job in `finalize`, prima di `write_files`, con `limit_exceeded` `stars.output_bytes`; lo stesso stop vale per un documento oltre `json_limits::max_file_bytes` (BASE §2.5, emendamento J).

Equivalenza: l'uscita è bit-identica per ogni `tile_rows` e numero di worker (T-M3E-DET-02); le riduzioni sono in ordine fisso (argomento di «Equivalenza» in R3.2).

### Stop

Tutti prima di ogni prenotazione e di ogni lettura dei campioni e del report, oltre a quelli di «Ingresso»:

- `B < S_min` (anche in automatico): `budget`, `sched.job_exceeds_budget`, con `minimum_feasible_bytes` = `S_min`, `budget_bytes` e `residenza` = `whole`, e `residenza_blocchi` = «non prevista» nel contesto.
- Worker esplicito con `peak > B`: lo stesso stop.

Ogni grandezza si calcola con prodotti e somme controllati; oltre 2^64 − 1 lo stop è lo stesso con `non rappresentabile` al posto del valore. Il budget si controlla due volte come in ADR-03.a (dopo il piano dagli header e sul buffer effettivamente letto). Ordine nel preflight: prima i controlli di dominio di C-04 che si leggono dagli header del `light` (E4: linearità, varianza e portata, layout, `measure`); poi questo piano, con `R` da `fstat`, e la prenotazione; poi la lettura verificata del `report` e il controllo di «saturazione valutata», comunque prima di ogni calcolo; nessuna lettura del `report` precede il piano; il tetto `N_c` superato durante la detection è `limit_exceeded`, `stars.max_candidates`, e ferma il job senza artefatti, mai con una lista troncata (punto 73).

### Tabella di riferimento

Calcolata con uno script `python3 -S` (aritmetica intera; termini e casi ea-ej ricalcolati e confrontati col testo da `python3 -S tools/c04_numerics.py memory`) e controllata a mano per `shared_s`; ingressi del pianificatore dati come numeri. `W` = `H` = 1000, `S` = 10^6, `S_q` = 250 000, `E` = 4, `C` = 4, `M` = 1 048 576, `N_c` = 10 000, `m` = 15, `c` = 64, `r_k` = 4, `R` = 4096. `P` = `fits_plan.peak_bytes` di un file `.b` con tre data unit e header di 2880 byte ciascuno: file = 3·2880 + 4 000 320 + 2 001 600 + 4 000 320 = 10 010 880 (ogni data unit arrotondato a 2880 byte), più `S·(4 + 2 + 4)` = 10 000 000, cioè `P` = 20 010 880.

- Mono (`stars_cfa` = 0): `A_d` = 10^6·20 + 4·500 000 = 22 000 000; `CAND` = 640 000; `RES` = 10 000·2048 = 20 480 000; `G_n` = 9 000 000; `BKG` = 64·16·16 = 16 384; `KT` = 16·81 = 1296; `R_in` = 160·4096 = 655 360; `OUT` = 10 000·(2048 + 512) + 1 048 576 = 26 648 576; `shared_s` = 20 010 880 + 655 360 + 22 000 000 + 640 000 + 20 480 000 + 16 384 + 9 000 000 + 1296 + 26 648 576 + 1 048 576, cioè `shared_s` = 100 501 072; `T_flt` = 16 000, `T_bkg` = 16·64² = 65 536, `T_fit` = 8·225·21 = 37 800, `T_psf` = 8·225·25 = 45 000; `per_task_s` = 65 536 + 16 384 = 81 920; con `t` = min(64, max(1, ceil(1000/16))) = 63: `T_b` = 16, celle 256, `T_s` = max(16, 256, 10 000) = 10 000; `S_min` = 100 582 992.
- CFA (`stars_cfa` = 1): `A_d` = 250 000·20 + 4·125 000 + 18·250 000 = 10 000 000; `BKG` = 64·(8·8 + 8·8) = 8192; `shared_s` = 88 492 880; `per_task_s` = 81 920; `S_min` = 88 574 800 (`G_n` resta 9·`S`, limite superiore: G-NOISE-L lavora sui superpixel).
- `c` = 16: `BKG` = 64·63·63 = 254 016, `T_bkg` = 16·16² = 4096, `T_psf` domina: `per_task_s` = 45 000 + 16 384 = 61 384; `shared_s` = 100 738 704 (cella 16: ceil(1000/16) = 63).
- `c` = 16, `m` = 3: `T_fit` = 8·9·21 = 1512, `T_psf` = 8·9·25 = 1800, `T_bkg` = 16·16² = 4096, `T_flt` domina: `per_task_s` = 16 000 + 16 384 = 32 384.

| Caso | B | Variante | Atteso |
|---|---|---|---|
| ea | 100 582 992 | — | `whole`, workers 1, `peak` 100 582 992, sotto working set: sì |
| eb | 100 582 991 | — | stop, `minimum_feasible_bytes` 100 582 992 |
| ec | 209 715 200 | — | workers min(4, 10 000, floor(109 214 128 / 81 920) = 1333) = 4, `peak` = `working_set` = 100 828 752, sotto working set: no |
| ed | 100 664 912 | — | workers min(4, 10 000, floor(163 840 / 81 920) = 2) = 2, `peak` 100 664 912, sotto working set: sì |
| ee | 100 582 992 | workers 2 espliciti | stop, `peak` 100 664 912 |
| ef | 88 574 800 | CFA | `whole`, workers 1, `peak` 88 574 800 |
| eg | 88 574 799 | CFA | stop, `minimum_feasible_bytes` 88 574 800 |
| eh | 209 715 200 | `c` = 16 | workers 4, `per_task_s` 61 384, `peak` 100 984 240 |
| ei | 209 715 200 | `c` = 16, `m` = 3 | workers 4, `per_task_s` 32 384, `peak` 100 868 240 |
| ej | 209 715 200 | `tile_rows` 10 | `T_b` = 100, `T_s` 10 000, workers 4, `peak` 100 828 752 |
| ek | 100 000 000 | `frame_count` 1 | stop `invalid_input`, `resources.planner_input` |
| el | 100 000 000 | `bpm_sources` 1 | stop `invalid_input`, `resources.planner_input` |
| em | 100 000 000 | `debayer_radius` 2 | stop `invalid_input`, `resources.planner_input` |
| en | 100 000 000 | `checkpoint` dichiarato | stop `invalid_input`, `resources.planner_input` |
| eo | 100 000 000 | `block_regions` 1 | stop `invalid_input`, `resources.planner_input` |
| ep | 100 000 000 | `header_bound_bytes` 1 | stop `invalid_input`, `resources.planner_input` |
| eq | 100 000 000 | `out_sample_bytes` 16 | stop `invalid_input`, `resources.planner_input` |
| er | 100 000 000 | `stars_cfa` 2 | stop `invalid_input`, `resources.planner_input` |
| es | 100 000 000 | `stars_candidates` 0 e `stars_cfa` 1 | stop `invalid_input`, `resources.planner_input` |

#### Test M3.e

| ID | Clausola |
|---|---|
| T-M3E-MEM-01 | Pianificatore sui casi ea-es; `stars_candidates` = 0 lascia invariati i casi a-f (R3.1), g-o (R3.2), p-z (R2.r), ba-bi (C-01.b-bpm, M3.c) e da-dk (M3.d); i quattro campi selettori a coppie: stop `resources.planner_input` da ciascun lato; job reale con budget = `S_min` − 1 → stop prima di ogni prenotazione e prima della lettura dei campioni e del report (picco del pool 0, nessun artefatto), = `S_min` → termina con uscita bit-identica a quella con budget ampio, 1, 2 e 4 worker; tetto `N_c` superato → `limit_exceeded`, `stars.max_candidates`, nessun artefatto; piano nella provenance |

## Estensione M3.f: piano del job della registrazione

Perimetro dichiarato prima del codice (unità F0a di M3.f; emendato da F0b con il termine `CAND`, che l'assegnazione uno a uno del consenso di C-05 §6.3.4 richiede). Copre F-RES-03 per il job che esegue C-05 su due liste di stelle (F-REG-02; unità F7): residenza intera, minimo fattibile e stop prima di ogni prenotazione. Non copre: residenza a blocchi (il job non legge pixel); checkpoint e resume (il lavoro è per coppia di frame, breve, e si ricalcola: un checkpoint richiesto è uno stop, sotto «Ingresso»); il kernel AVX2 dedicato (codice scalare comune ai due percorsi, L12 di `docs/decisions/M3f-lacune.md`); il trasferimento di maschere, coverage e WCS (M3.g). Il job ha un solo task: `worker_count` e `tile_rows` della configurazione non si applicano (come `run_single_task` in `src/core/import_job.cpp`: un solo task non si divide fra worker), il piano riporta `workers` = 1 e non si ferma su quelle impostazioni.

### Ingresso

Due ruoli, aperti con la dichiarazione del loro formato (BASE §2.5):

- `reference` e `frame`: un file `json` ciascuno, la lista di stelle `astro.stars.v1` del riferimento e del frame (formato dichiarato dall'unità E4j di M3.e). Nessun piano degli header: la sola grandezza nota prima della lettura è la dimensione da `fstat`, `R_a` per il riferimento e `R_b` per il frame.

Uscita: nessun HDU FITS e nessuna immagine. Gli artefatti sono documenti JSON canonici e testo (`astro.registration.v1`, report JSON e testuale), tenuti ciascuno in un solo buffer di byte fino a `write_files`. Nessun artefatto ha il tipo `image`: OB-20 e OB-21 non si applicano, e «nessun artefatto su errore» lo verifica T-M3BASE-14 dalla voce del registro (punto 72 a di `docs/decisions/M3-interfacce.md`). La voce ha una sola variante, con `checkpoint` e `scratch` falsi (`job_type_variant`).

Campo nuovo di `planner_input` che seleziona il modello della registrazione: `registration_k` (nome indicativo) = `K` ≥ 3, numero delle stelle più brillanti selezionate per lista, parametro di ricetta obbligatorio senza default; 0 lascia invariati i modelli esistenti. Con `registration_k` > 0 il pianificatore usa il modello qui sotto, con questi ingressi, tutti nomi indicativi: `registration_pairs_max` = `M_max` ≥ 1, tetto delle coppie di triangoli, parametro obbligatorio (oltre il tetto F3 si ferma con `reg.candidates_over_cap`, mai un troncamento); `registration_model_params` = `p` ∈ {2, 4, 6}, parametri del modello più grande della sottolista dichiarata (traslazione 2, similitudine 4, affine 6); `registration_list_bytes_ref` = `R_a` ≥ 1 e `registration_list_bytes_frame` = `R_b` ≥ 1, dimensioni dei due file da `fstat`; `out_sample_bytes` (4 o 8) validato come nel job delle stelle e fuori dalle formule, perché `check_planner_input` richiede `out_sample_bytes` > 0 per ogni modello.

Stop `invalid_input`, `resources.planner_input` (il job non usa i campi seguenti, e un campo ignorato sarebbe una scelta nascosta):

- `frame_count` > 0, `bpm_sources` > 0, `debayer_radius` > 0 o `stars_candidates` > 0: i selettori (cinque, con `registration_k`; sei con `resample_out_width` di M3.g) si escludono a vicenda e lo stop è lo stesso da qualunque lo si guardi;
- `checkpoint` dichiarato (il job non ha checkpoint né resume);
- un campo della residenza a blocchi diverso dal valore iniziale (`block_raw_bytes_per_row`, `block_band_bytes_per_row`, `block_regions` non nulli, `normalization_channels` ≠ 1);
- `master_row_channels` ≠ 0 o `master_raw_frames` vero; `debayer_variance` o `debayer_invalid_hdu` ≠ 0; `header_bound_bytes` ≠ 0;
- `registration_k` uguale a 1 o 2 (con `registration_k` > 0 il minimo è 3, un triangolo); `registration_pairs_max`, `registration_list_bytes_ref` o `registration_list_bytes_frame` uguali a 0; `registration_model_params` fuori da {2, 4, 6}; `out_sample_bytes` diverso da 4 e 8;
- un campo `registration_*` diverso da 0 con `registration_k` = 0.

### Modello

Simboli: `K`, `M_max`, `p`, `R_a`, `R_b` come sopra; `M` = margine come in R3.1. Costanti del modello, limiti e non misure: `Q_min = 16` (byte minimi di una stella nel documento canonico: `N_a = ⌊R_a / Q_min⌋` e `N_b = ⌊R_b / Q_min⌋` maggiorano il numero di stelle di ogni lista), `Q_s = 80` (stella di registrazione in memoria), `Q_k = 96` (stella selezionata: coordinate, covarianza, flusso, identificativo, flag), `Q_t = 96` (triangolo: indici dei vertici, invarianti, segno, tolleranze e indice di ricerca), `Q_p = 16` (coppia di triangoli: due indici e la permutazione dei vertici), `H_n = 3` (ipotesi tenute: migliore, migliore distinta, corrente), `Q_m = 8` (corrispondenza: due indici u32), `Q_c = 16` (candidata del consenso: `d²` in f64 e due indici u32), `Q_o = 512` (byte di JSON canonico di report per corrispondenza), `O_0 = 2^20` (documenti fissi). Ogni costante è un tetto dichiarato, mai una misura, e ha un'unità che la conferma leggendo il proprio codice prima di scriverlo e un test che la verifica. Criterio per buffer: ogni buffer contabilizzato ha nel codice un controllo della propria dimensione contro la costante del piano (invariante con `ASTRO_ASSERT`, o stop tipizzato dove il contratto lo chiede, come `reg.candidates_over_cap` per `PAIR`), e T-M3F-MEM-01 usa una fixture che satura `N` (liste con `N = R/Q_min` stelle) e `M` (`M_max` coppie), così `STARS` e `PAIR` raggiungono i massimi dichiarati; il picco misurato ≤ piano sui casi `fa` e `fc` è solo un controllo sul totale; un valore che non basta si emenda qui, non si aggira. F6: `Q_min` (legato ai byte minimi di una stella valida dello schema `astro.stars.v1` di E4j), `Q_s`, `Q_o`, `O_0`; F3: `Q_k`, `Q_t`, `Q_p`; F4: `H_n`, `Q_m` e `Q_c` (le candidate dell'assegnazione uno a uno del consenso, `CAND`; il resto del consenso lavora dentro `HYP` e `SETS`); F5: `FIT` e il suo coefficiente 10; F7: quali piani sono `pool_buffer` (il pool impone solo quelli; gli altri sono allocazioni contabilizzate nella prenotazione e non imposte, come `TPL` in R3.2).

```
C3       = K·(K − 1)·(K − 2) / 6                        triangoli di una lista (K stelle selezionate)
R_in     = 160·(R_a + R_b)                              i due file (R) + albero json (104 byte per nodo più 32 per la chiave, al più R nodi,
                                                        con la crescita dei vettori di `parse_json`, fino a 3× in riallocazione) + forma canonica (3·R)
STARS    = Q_s·(N_a + N_b)                              liste lette e convertite nei tipi di registrazione
SEL      = 2·K·Q_k                                      stelle selezionate, ordine canonico
TRI      = 2·C3·Q_t                                     tabelle dei triangoli delle due liste
PAIR     = M_max·Q_p                                    lista completa delle coppie di triangoli entro tolleranza
HYP      = H_n·(8·(p + p²) + Q_m·K)                     parametri, covarianza e insieme di consenso di ciascuna ipotesi
SETS     = 2·K·Q_m                                      i due insiemi di inlier del ciclo di riselezione
FIT      = 8·K·(4·p + 10)                               matrice 2K × p, sua copia di lavoro del QR, vettori dei residui e pesi 2×2
CAND     = K²·Q_c                                       candidate del consenso (C-05 §6.3.4: al più K_a·K_b ≤ K² coppie con d² ≤ s2_max·t²)
OUT      = K·Q_o + O_0                                  byte dei documenti di uscita
shared_s = R_in + STARS + SEL + TRI + PAIR + HYP + SETS + FIT + CAND + OUT + M
S_min    = shared_s                                     (minimum_feasible_bytes, un solo worker)
workers  = 1
peak     = shared_s
working_set = shared_s
```

Conteggio dei buffer: ingresso, i due file e i loro alberi (`R_in`); le stelle convertite (`STARS`) e le `K` selezionate per lista (`SEL`) sono tenute per tutto il job; `TRI` e `PAIR` sono costruiti da F3 e restano vivi fino al termine della stima robusta; `HYP`, `SETS`, `CAND` e `FIT` sono i buffer di F4 e F5, riusati a ogni iterazione e a ogni passo del ciclo di riselezione, mai riallocati con una dimensione maggiore; `OUT` sono i documenti. Nessuna matrice densa oltre `FIT`: la covarianza dei parametri è `p × p`.

Scelta della residenza: sempre `whole`. `job_plan.spill` è assente; il piano riporta `frame_residency` = `master_residency` = `whole`. Un `scratch` presente nella configurazione non è usato.

Limiti dichiarati: le coppie oltre `M_max` non entrano nel piano, perché fermano il job con `reg.candidates_over_cap` prima di allocare `PAIR` oltre il tetto; lo stop del tetto è di dominio (C-05), non di budget. Un documento di uscita oltre `Q_o`, `O_0` o oltre `json_limits::max_file_bytes` (BASE §2.5, emendamento J; 2^30 byte, punto 73 b) è uno stop del job in `finalize`, prima di `write_files`, con `limit_exceeded` `reg.output_bytes` (T-M3F-OUT-01). I buffer allineati a 64 byte sprecano al più 63 byte ciascuno, assorbiti da `M`. Il caso del riferimento stesso (`self_reference`, identità senza matching) usa lo stesso piano, per semplicità e prudenza: il minimo fattibile è unico.

Equivalenza: l'uscita è bit-identica per ogni `worker_count` configurato, per riapertura e per permutazione dell'ordine delle stelle in ingresso (T-M3F-DET-01).

### Stop

Tutti prima di ogni prenotazione e di ogni lettura delle liste, oltre a quelli di «Ingresso»:

- `B < S_min`: `budget`, `sched.job_exceeds_budget`, con `minimum_feasible_bytes` = `S_min`, `budget_bytes` e `residenza` = `whole`, e `residenza_blocchi` = «non prevista» nel contesto.

Ogni grandezza si calcola con prodotti e somme controllati; oltre 2^64 − 1 lo stop è lo stesso con `non rappresentabile` al posto del valore. Il budget si controlla due volte come in ADR-03.a (dopo il piano dalle dimensioni di `fstat` e sui buffer effettivamente letti). Ordine nel preflight: prima i controlli di dominio di C-05 che si leggono dai parametri (seed, modelli, parità, intervallo di scala, `cross_filter`, riferimento, `simd`); poi questo piano, con `R_a` ed `R_b` da `fstat`, e la prenotazione; poi la lettura verificata delle due liste e il controllo di compatibilità (geometria, filtro, versione); nessuna lettura precede il piano.

### Tabella di riferimento

Calcolata con `python3 -S tools/m3f_conti.py` (aritmetica intera; lo script controlla che ogni termine e ogni `S_min` scritti qui coincidano con il calcolato, e che la somma dei termini scritti per `fa` dia `S_min`) e controllata a mano per `shared_s`; ingressi del pianificatore dati come numeri. Caso base: `K` = 100, `M_max` = 2^20 = 1 048 576, `p` = 6, `R_a` = `R_b` = 2^18 = 262 144, `M` = 1 048 576. `N_a` = `N_b` = 16 384; `C3` = 161 700; `R_in` = 83 886 080; `STARS` = 2 621 440; `SEL` = 19 200; `TRI` = 31 046 400; `PAIR` = 16 777 216; `HYP` = 3·(8·42 + 800) = 3408; `SETS` = 1600; `FIT` = 27 200; `CAND` = 160 000; `OUT` = 51 200 + 1 048 576 = 1 099 776; `shared_s` = `S_min` = 136 690 896.

- `K` = 200: `C3` = 1 313 400, `TRI` = 252 172 800, `SEL` = 38 400, `HYP` = 5808, `SETS` = 3200, `FIT` = 54 400, `CAND` = 640 000, `OUT` = 1 150 976; `S_min` = 358 398 896.
- `p` = 2 (traslazione), `K` = 100: `HYP` = 2544, `FIT` = 14 400; `S_min` = 136 677 232.
- `K` = 30, `M_max` = 2^16, `p` = 4, `R_a` = `R_b` = 2^16: `R_in` = 20 971 520; `STARS` = 655 360; `C3` = 4060; `TRI` = 779 520; `PAIR` = 1 048 576; `CAND` = 14 400; `S_min` = 25 595 568.

| Caso | B | Variante | Atteso |
|---|---|---|---|
| fa | 136 690 896 | — | `whole`, workers 1, `peak` 136 690 896 = working set |
| fb | 136 690 895 | — | stop, `minimum_feasible_bytes` 136 690 896 |
| fc | 358 398 896 | `K` = 200 | `whole`, workers 1, `peak` 358 398 896 |
| fd | 358 398 895 | `K` = 200 | stop, `minimum_feasible_bytes` 358 398 896 |
| fe | 136 677 232 | `p` = 2 | `whole`, workers 1, `peak` 136 677 232 |
| ff | 136 677 231 | `p` = 2 | stop, `minimum_feasible_bytes` 136 677 232 |
| fg | 25 595 568 | `K` = 30, `M_max` = 2^16, `p` = 4, liste da 2^16 | `whole`, workers 1, `peak` 25 595 568 |
| fh | 25 595 567 | come fg | stop, `minimum_feasible_bytes` 25 595 568 |
| fi | 209 715 200 | `worker_count` configurato 4 | come `fa` con budget ampio: `whole`, workers 1, `peak` 136 690 896, nessuno stop |
| fj | 209 715 200 | `registration_k` = 2 | stop `invalid_input`, `resources.planner_input` |
| fk | 209 715 200 | `registration_model_params` = 3 | stop `invalid_input`, `resources.planner_input` |
| fl | 209 715 200 | `registration_pairs_max` = 0 | stop `invalid_input`, `resources.planner_input` |
| fm | 209 715 200 | `frame_count` 1 | stop `invalid_input`, `resources.planner_input` |
| fn | 209 715 200 | `stars_candidates` 1 | stop `invalid_input`, `resources.planner_input` |
| fo | 209 715 200 | `checkpoint` dichiarato | stop `invalid_input`, `resources.planner_input` |
| fp | 209 715 200 | `header_bound_bytes` 1 | stop `invalid_input`, `resources.planner_input` |
| fq | 209 715 200 | `out_sample_bytes` 16 | stop `invalid_input`, `resources.planner_input` |
| fr | 209 715 200 | `registration_k` = 0 e `registration_pairs_max` = 1 | stop `invalid_input`, `resources.planner_input` |

#### Test M3.f

| ID | Clausola |
|---|---|
| T-M3F-MEM-01 | Pianificatore sui casi fa-fr; `registration_k` = 0 lascia invariati i casi a-f (R3.1), g-o (R3.2), p-z (R2.r), ba-bi (C-01.b-bpm, M3.c), da-dk (M3.d) ed ea-es (M3.e); i selettori a coppie: stop `resources.planner_input` da ciascun lato; job reale con budget = `S_min` − 1 → stop prima di ogni prenotazione e prima della lettura delle liste (picco del pool 0, nessun artefatto), = `S_min` → termina con uscita bit-identica a quella con budget ampio e con `worker_count` configurato 1, 2 e 4 (piano identico); verifica per buffer con la fixture che satura `N`, `M` e `CAND` (criterio e unità nominate sopra); picco misurato ≤ piano sui casi `fa` e `fc` come controllo sul totale; piano nella provenance |

## Estensione M3.g: piano del job del resampling

Perimetro dichiarato prima del codice (decisione L11 di `docs/decisions/M3g-lacune.md`, opzione A, punto 76; unità G0a di M3.g). Copre F-RES-03 per il job `warp.resample` (F-REG-03, C-06; unità G11): ingresso residente intero, uscita a blocchi di righe con staging in scratch, checkpoint per blocchi d'uscita, minimo fattibile e stop prima di ogni prenotazione. Non copre: lettura a blocchi dell'ingresso (il resampling dichiara per ogni task l'insieme delle righe d'ingresso e con rotazioni forti è tutta l'immagine: la regola generale dell'alone di M3.d non si applica, punto 72 c); il kernel AVX2 dedicato (L12: codice scalare comune ai due percorsi, `simd` obbligatorio e `backend` nel nodo); pressione PSI oltre quella già gestita dallo scheduler. G10 e G11 confermano o emendano questo testo prima del codice se C-06 cambia un parametro del modello. Il campo del piano di memoria nel registro dei tipi (punti 63 b e 67 b) è facoltativo: `warp.resample` lo riceve solo se un batch di M3.r lo contiene.

### Ingresso

Cinque ruoli, aperti con la dichiarazione del loro formato (BASE §2.5):

- `frame`: un file FITS calibrato (mono, CFA vietato, `rgb` o `multi_plane`) con i data unit `INVALID` e `VARIANCE` se presenti e `CHANCOV` per ogni `rgb` con varianza, anche `independent` (a zeri, OB-21); un `multi_plane`, qualunque numero di piani abbia, non ha il blocco fra canali. `decode_fits` lo costruisce residente per intero e il picco di lettura è `fits_plan.peak_bytes` = `P` (ADR-03.a, «Limiti», punto 3), che l'unità G10 estende con `COVERAGE` se l'HDU esiste (ADR-03.b §b.8); l'immagine decodificata resta viva per tutto il job e sta in `P`.
- `reference`: il frame di riferimento, di cui si legge solo l'header (`peek_header`, formato dichiarato come per `frame`): da lì vengono le card di campionamento dell'uscita e, con `wcs_reference_source = header`, il gruppo WCS (ADR-03.b §b.20). Nessun campione. L'header letto occupa al più `H_r` (sotto) e il suo piano si chiude prima della prenotazione.
- `registration`: l'artefatto `astro.registration.v1` di M3.f, un file `json`; la sola grandezza nota prima della lettura è la dimensione da `fstat`, `R_r`.
- `wcs`: l'artefatto `astro.wcs.v1`, un file `json`, solo se la ricetta dichiara `wcs_reference_source = artifact`; dimensione `R_w` (0 con `header`).
- `upstream`: gli artefatti a monte che le righe composte richiedono per un ingresso `marginal` con riferimento (piano di varianza della CFA calibrata e quanto altro la funzione di risoluzione di G11 elenca); dimensione complessiva dei loro picchi di lettura `U` (0 per un ingresso `independent`).

Uscita: un FITS con al più cinque data unit (primario, `INVALID`, `COVERAGE`, e se c'è varianza `VARIANCE` e, per un `rgb`, `CHANCOV`), più il report JSON `astro.resample_report.v1` e il report testuale. Griglia d'uscita = griglia del frame di riferimento (punto 6), dichiarata dalla ricetta come `W_o × H_o`; il preflight verifica dopo la lettura che sia quella dell'artefatto della registrazione.

Campo nuovo di `planner_input` che seleziona il modello del resampling: `resample_out_width` (nome indicativo) = `W_o` ≥ 1; 0 lascia invariati i modelli esistenti. Con `resample_out_width` > 0 il pianificatore usa il modello qui sotto, con questi ingressi, tutti nomi indicativi: `resample_out_height` = `H_o` ≥ 1; `resample_planes` = `n_p` ∈ [1, 16] (`max_planes`: `mono`, `rgb` o `multi_plane`); `resample_variance` = `V` ∈ {0, 1} (l'ingresso porta il piano di varianza); `resample_channel_block` = `K` ∈ {0, 1} (1 per ogni `rgb` con varianza, anche `independent`, cioè `n_p` = 3 e `V` = 1: blocco fra canali `CHANCOV`, OB-21; 0 per `mono` e `multi_plane`); `resample_taps` = `q` ∈ {1, 4, 16, 36}, tap massimi dell'interpolatore (nearest, bilineare, bicubica, Lanczos-3); `resample_upstream_radius` = `r_u` ≥ 0, raggio in pixel del supporto delle righe a monte (il raggio `r` del debayer di C-03; 0 se non c'è composizione); `resample_upstream_bytes` = `U`; `resample_footprint_cells` = `n_f` ≥ 1, tetto delle celle d'ingresso intersecate dall'impronta di un pixel d'uscita, parametro di ricetta obbligatorio senza default (assente: stop `resample.param.footprint_cells`); `resample_registration_bytes` = `R_r` ≥ 1 e `resample_wcs_bytes` = `R_w` ≥ 0; `input_peak_bytes` = `P`; `out_sample_bytes` = `E` (4 o 8), tipo decodificato, uguale a quello dell'uscita. `K` non è dedotto da `n_p`: un `multi_plane` a tre piani `independent` ha `K` = 0.

Stop `invalid_input`, `resources.planner_input` (il job non usa i campi seguenti, e un campo ignorato sarebbe una scelta nascosta). La regola dei selettori a coppie vale per ogni modello di questo file, anche per quelli scritti prima dei selettori più recenti: due selettori diversi da 0 fermano il pianificatore, da qualunque lato lo si guardi.

- `frame_count` > 0, `bpm_sources` > 0, `debayer_radius` > 0, `stars_candidates` > 0 o `registration_k` > 0: i selettori (sei, con `resample_out_width`) si escludono a vicenda e lo stop è lo stesso da qualunque lo si guardi;
- un campo della residenza a blocchi della calibrazione diverso dal valore iniziale (`block_raw_bytes_per_row`, `block_band_bytes_per_row`, `block_regions` non nulli, `normalization_channels` ≠ 1); `master_row_channels` ≠ 0 o `master_raw_frames` vero; `debayer_variance` o `debayer_invalid_hdu` ≠ 0; `header_bound_bytes` ≠ 0 (l'header d'uscita è il termine `H_g`);
- `resample_planes` fuori da [1, 16]; `resample_channel_block` fuori da {0, 1}, oppure 1 con `resample_planes` ≠ 3 o con `resample_variance` = 0; `resample_variance` fuori da {0, 1}; `resample_taps` fuori da {1, 4, 16, 36}; `resample_out_height`, `resample_footprint_cells` o `resample_registration_bytes` uguali a 0; `resample_upstream_radius` > 0 con `resample_upstream_bytes` = 0 o viceversa; `out_sample_bytes` diverso da 4 e 8;
- un campo `resample_*` diverso da 0 con `resample_out_width` = 0.

Il `checkpoint` dichiarato è ammesso (a differenza del debayer), con le regole di «Scratch e checkpoint del job» di R3.2 sui blocchi di righe d'uscita; richiede la residenza `blocks` e `scratch`.

### Modello

Simboli: `W_o`, `H_o`, `S_o = W_o·H_o`; `n_p`, `V`, `K`, `q`, `r_u`, `U`, `n_f`, `R_r`, `R_w`, `P`, `E` come sopra; `C`, `B`, `M` come in R3.1; `t` = `tile_rows` (automatico come in R3.1), `T = ceil(H_o / t)`; `D = 2^20` (buffer di lettura dello staging nel `finalize`); `H_r = 2·max_hdus·max_header_cards·80 = 12 800 000`, tetto dell'header del frame di riferimento (i byte letti, al più `max_hdus·max_header_cards·80`, più le card analizzate); `H_g = 5·(max_header_cards·80 + 2·2880) = 4 028 800`, limite dell'header di uscita con cinque HDU. Costanti del modello, limiti e non misure: `Q_r = 192` (voce di una riga del tipo «riga» di M3.d: `sample_ref`, chiave del nodo sull'heap e peso f64; tetto da confermare in G4 e G7 sul tipo vero), `Q_c = 64` (cella dell'impronta: indice, area f64, validità), `T_tab = 2^20` (tabelle dei kernel e tabella di Lanczos), `F_t = 2^14` (accumulatori e scalari di un task). Ogni costante è un tetto dichiarato, mai una misura, e ha un'unità che la conferma leggendo il proprio codice prima di scriverlo e un test che la verifica: `Q_r` G4 e G7 (tipo «riga» di M3.d), `Q_c` G5, `T_tab` G4, `F_t` G6, `TPL`, `D` e `H_r` G11 (legge `encode_fits` e il `finalize`), tutte verificate da T-M3G-MEM-01. Criterio per buffer: ogni buffer contabilizzato ha nel codice un controllo della propria dimensione contro il termine del piano (invariante con `ASTRO_ASSERT`, o stop tipizzato dove il contratto lo chiede, come `resample.footprint_over_cap` per le celle dell'impronta); T-M3G-MEM-01 usa una fixture che satura `n_f` e le righe composte (`q·(2·r_u + 1)²` voci per piano), così il termine `per_task` raggiunge il massimo dichiarato, e con un header del frame di riferimento al massimo dei limiti (`H_r`); il picco misurato ≤ piano sul caso `ga` è solo un controllo sul totale; un valore che non basta si emenda qui, non si aggira.

```
per_sample = n_p·(2E + 2 + E·V) + 3·E·K                campioni, INVALID, COVERAGE (E per piano), VARIANCE e CHANCOV, per pixel d'uscita
A_out      = S_o·per_sample                           uscita (piani, maschera, coverage, varianza, blocco fra canali)
enc        = A_out + H_g                              codifica FITS (maggiorazione di R3.1)
R_in       = 160·(R_r + R_w)                          due file json (R) + albero json (104 byte per nodo più 32 per la chiave, al più R nodi,
                                                      con la crescita dei vettori di `parse_json`, fino a 3× in riallocazione) + forma canonica (3·R)
q_eff      = q·(2·r_u + 1)²                           voci massime di una riga composta per piano
per_task_w = n_p·q_eff·Q_r + n_f·Q_c + F_t            righe composte dei piani, celle dell'impronta, scalari: una sola riga d'uscita per volta

Residenza whole (ingresso e uscita residenti):
shared_w   = P + U + R_in + H_r + T_tab + A_out + enc + M
W_min      = shared_w + per_task_w                    (minimum_feasible_bytes con residenza whole, un worker)
workers    = esplicito, oppure min(C, T, floor((B − shared_w) / per_task_w))
peak       = shared_w + workers·per_task_w
working_set = shared_w + min(C, T)·per_task_w

Residenza blocks (ingresso residente, uscita nello staging):
out_band   = t·W_o·per_sample                         banda d'uscita di un task
per_task_b = out_band + per_task_w
TPL        = 2^20 + 2880 + 2·(H_g + 5·2880·ceil(8·n_p·W_o / 2880)) + 34·n_p·W_o      modello di header di una riga con cinque data unit
G_o        = 3 + V + K                                data unit d'uscita
shared_b   = P + U + R_in + H_r + T_tab + TPL + 32·T·G_o + M + D
B_min      = shared_b + per_task_b                    (minimum_feasible_bytes con residenza blocks)
Z          = A_out                                    staging dell'uscita (byte FITS di tutti i piani)
workers    = esplicito, oppure min(C, T, floor((B − shared_b) / per_task_b))
peak       = shared_b + workers·per_task_b
```

Conteggio dei buffer: `P` contiene file e immagine decodificata (campioni, maschera, varianza, `CHANCOV`), tenuta viva per tutto il job; `U` gli artefatti a monte; `R_in` le due liste `json` e i loro alberi; `H_r` l'header del frame di riferimento; `T_tab` le tabelle dei kernel, costruite una volta; in `whole` `A_out` è l'uscita e `enc` la sua codifica; in `blocks` l'uscita non è residente: ogni task scrive i byte FITS delle proprie righe nello staging (`Z` byte in scratch) e `32·T·G_o` sono i digest dei blocchi d'uscita per data unit, riverificati al resume. `TPL` maggiora la codifica del modello di header di una riga con cinque data unit, per estensione di quella del debayer (quattro): è un limite, non una misura, e G11 lo conferma leggendo `encode_fits` prima del codice. Il pool impone solo i `pool_buffer`; `TPL`, i digest e il report sono allocazioni contabilizzate nella prenotazione ma non imposte, come in R3.2. L'impronta e le righe composte di un task sono buffer di dimensione massima nota (`n_f`, `q_eff`), mai ridimensionati.

Scelta della residenza (nel preflight, entra nella ricetta del job): `whole` se `B ≥ W_min` e nessun checkpoint dichiarato, altrimenti `blocks`. `job_plan.spill` è presente se e solo se la residenza è `blocks`, quindi entra nel `recipe_digest`; la scelta non cambia durante l'esecuzione. Il piano riporta `frame_residency` e `master_residency` con lo stesso valore (il resampling non ha master). L'uscita è bit-identica fra `whole` e `blocks`, per ogni `tile_rows` e numero di worker (argomento di «Equivalenza» in R3.2: ogni operazione aritmetica è lo stesso codice nello stesso ordine, le sole parti diverse sono la scrittura dei byte e la codifica del FITS).

### Stop

Tutti prima di ogni prenotazione e di ogni lettura dei campioni, delle liste e degli artefatti, oltre a quelli di «Ingresso»:

- `B < W_min` con `blocks` che richiede `scratch` non dichiarato: `budget`, `sched.job_exceeds_budget`, con `minimum_feasible_bytes` = `W_min` e `residenza_blocchi` = «scratch non dichiarato» nel contesto.
- `checkpoint` dichiarato senza `scratch`: `invalid_input`, `resample.checkpoint_scratch`, che precede `B < W_min` come in R3.2.
- `Z` oltre `scratch.quota_bytes`: `budget`, `spill.quota_exceeded`.
- `B < B_min` (anche in automatico): `budget`, `sched.job_exceeds_budget`, con `minimum_feasible_bytes` = `B_min`, `budget_bytes` e `residenza` = `blocks`.
- Worker esplicito con `peak > B`: lo stesso stop.

Dopo la prenotazione, prima di ogni calcolo e senza artefatti: l'impronta di un pixel d'uscita che interseca più di `n_f` celle d'ingresso, dedotta dal Jacobiano della trasformazione letta dall'artefatto della registrazione, è `limit_exceeded`, `resample.footprint_over_cap` (mai un troncamento dell'impronta, che falserebbe la coverage).

Ogni grandezza si calcola con prodotti e somme controllati; oltre 2^64 − 1 lo stop è lo stesso con `non rappresentabile` al posto del valore. Il budget si controlla due volte come in ADR-03.a (dopo il piano dagli header e sul buffer effettivamente letto). Ordine nel preflight: prima i controlli di dominio di C-06 che si leggono dai parametri e dagli header (riga `resample` di ADR-03.b §b.14, interpolatore, politica, conservazione, `simd`, `wcs_reference_source`, `n_f`); poi la lettura dell'header del frame di riferimento (solo header, entro `H_r`, prima di ogni lettura di campioni); poi questo piano, con `R_r` e `R_w` da `fstat` e `P` e `U` dai piani degli header; poi la prenotazione; poi la lettura verificata dei file e i controlli sul loro contenuto (parità, direzione, convenzione, griglia, identità, impronta); nessuna lettura precede il piano.

### Tabella di riferimento

Calcolata con `python3 -S tools/m3g_conti.py` (aritmetica intera; lo script controlla che ogni termine e ogni cella della tabella scritti qui coincidano con il calcolato) e controllata a mano per `shared_w` e `shared_b`; ingressi del pianificatore dati come numeri. Caso base (`rgb` da debayer con varianza e riferimento, bicubica): `W_o` = `H_o` = 1000, `S_o` = 10^6, `n_p` = 3, `V` = 1, `K` = 1, `q` = 16, `r_u` = 2 (valore di prova, non il raggio del metodo), `U` = 8 000 000, `n_f` = 16, `R_r` = `R_w` = 65 536, `P` = 84 000 000, `E` = 4, `C` = 4, `M` = 1 048 576, `D` = 1 048 576; `scratch` con quota 80 000 000 salvo dove indicato.

- Whole, caso base: `per_sample` = 3·(8 + 2 + 4) + 12 = 54; `A_out` = 54 000 000; `enc` = 58 028 800; `R_in` = 20 971 520; `q_eff` = 400; `per_task_w` = 247 808; `shared_w` = 239 897 472; `W_min` = 240 145 280.
- Blocks, caso base: `t` = min(64, max(1, ceil(1000 / 16))) = 63, `T` = 16; `out_band` = 3 402 000; `per_task_b` = 3 649 808; `TPL` = 9 470 256; `G_o` = 5; `shared_b` = 138 390 064; `B_min` = 142 039 872; `Z` = 54 000 000.
- Mono `independent` (Lanczos-3), `W_o` = `H_o` = 1000, `n_p` = 1, `V` = 1, `K` = 0, `q` = 36, `r_u` = 0, `U` = 0, `n_f` = 16, `R_r` = 65 536, `R_w` = 0, `P` = 20 000 000: `per_sample` = 14; `A_out` = 14 000 000; `enc` = 18 028 800; `R_in` = 10 485 760; `per_task_w` = 24 320; `shared_w` = 77 411 712; `W_min` = 77 436 032; `out_band` = 882 000; `per_task_b` = 906 320; `TPL` = 9 229 456; `G_o` = 4; `shared_b` = 55 662 992; `B_min` = 56 569 312; `Z` = 14 000 000.
- Multi_plane `independent` (bilineare), `W_o` = `H_o` = 1000, `n_p` = 3, `V` = 1, `K` = 0, `q` = 4, `r_u` = 0, `U` = 0, `n_f` = 16, `R_r` = 65 536, `R_w` = 0, `P` = 60 000 000: `per_sample` = 42; `A_out` = 42 000 000; `per_task_w` = 19 712; `shared_w` = 173 411 712; `W_min` = 173 431 424; `G_o` = 4; `shared_b` = 95 903 792; `B_min` = 98 569 504.
- Header del frame di riferimento: `H_r` = 12 800 000 in tutti i casi, già compreso in `shared_w` e `shared_b`.

| Caso | B | Variante | Atteso |
|---|---|---|---|
| ga | 240 145 280 | — | `whole`, workers 1, `peak` 240 145 280 |
| gb | 240 145 279 | — | `blocks`, `t` 63, `T` 16, workers 4, `peak` 152 989 296 |
| gc | 142 039 872 | — | `blocks`, workers 1, `peak` 142 039 872 |
| gd | 142 039 871 | — | stop, `minimum_feasible_bytes` 142 039 872 |
| ge | 240 145 279 | senza `scratch` | stop, `minimum_feasible_bytes` 240 145 280, «scratch non dichiarato» |
| gf | 142 039 872 | quota 53 999 999 | stop `spill.quota_exceeded` |
| gg | 240 145 280 | `checkpoint` dichiarato | `blocks`, workers 4, `peak` 152 989 296 |
| gh | 240 145 280 | `checkpoint` senza `scratch` | stop `invalid_input`, `resample.checkpoint_scratch` |
| gi | 142 039 872 | workers 2 espliciti | stop, `peak` 145 689 680 |
| gj | 536 870 912 | — | `whole`, workers 4, `peak` 240 888 704 |
| gk | 77 436 032 | mono | `whole`, workers 1, `peak` 77 436 032 |
| gl | 77 436 031 | mono | `blocks`, workers 4, `peak` 59 288 272 |
| gm | 56 569 312 | mono | `blocks`, workers 1, `peak` 56 569 312 |
| gn | 56 569 311 | mono | stop, `minimum_feasible_bytes` 56 569 312 |
| go | 536 870 912 | `registration_k` = 3 | stop `invalid_input`, `resources.planner_input` |
| gp | 536 870 912 | `frame_count` 1 | stop `invalid_input`, `resources.planner_input` |
| gq | 536 870 912 | `resample_planes` = 17 | stop `invalid_input`, `resources.planner_input` |
| gr | 536 870 912 | `resample_taps` = 9 | stop `invalid_input`, `resources.planner_input` |
| gs | 536 870 912 | `resample_footprint_cells` = 0 | stop `invalid_input`, `resources.planner_input` |
| gt | 536 870 912 | `resample_upstream_radius` = 2, `resample_upstream_bytes` = 0 | stop `invalid_input`, `resources.planner_input` |
| gu | 536 870 912 | `resample_registration_bytes` = 0 | stop `invalid_input`, `resources.planner_input` |
| gv | 536 870 912 | `out_sample_bytes` = 16 | stop `invalid_input`, `resources.planner_input` |
| gw | 536 870 912 | `resample_variance` = 2 | stop `invalid_input`, `resources.planner_input` |
| gx | 536 870 912 | `resample_out_width` = 0 e `resample_taps` = 16 | stop `invalid_input`, `resources.planner_input` |
| gy | 173 431 424 | `multi_plane`, 3 piani, `resample_channel_block` = 0 | `whole`, workers 1, `peak` 173 431 424 |
| gz | 240 145 279 | `checkpoint` senza `scratch` | stop `invalid_input`, `resample.checkpoint_scratch` |
| gba | 536 870 912 | `resample_channel_block` = 1 e `resample_planes` = 1 | stop `invalid_input`, `resources.planner_input` |
| gbb | 536 870 912 | `resample_channel_block` = 1 e `resample_variance` = 0 | stop `invalid_input`, `resources.planner_input` |

#### Test M3.g

| ID | Clausola |
|---|---|
| T-M3G-MEM-01 | Pianificatore sui casi ga-gbb; `resample_out_width` = 0 lascia invariati i casi a-f (R3.1), g-o (R3.2), p-z (R2.r), ba-bi (C-01.b-bpm, M3.c), da-dk (M3.d), ea-es (M3.e) e fa-fr (M3.f); i selettori a coppie: stop `resources.planner_input` da ciascun lato; job reale con budget = `W_min` (termina, `whole`) e `W_min` − 1 (passa a `blocks`, termina); a blocchi con budget `B_min` − 1 → stop prima di ogni prenotazione e prima della lettura dei file (picco del pool 0, nessun artefatto), `B_min` → termina con uscita bit-identica a quella con budget ampio, per 1, 2 e 4 worker e per ogni `tile_rows`; senza `scratch` e con quota `Z` − 1: stop; checkpoint senza `scratch`: `resample.checkpoint_scratch`, anche con `B < W_min` (precedenza come R3.2); processo ucciso dopo un checkpoint e resume identico: artefatti uguali all'esecuzione continua; `multi_plane` a tre piani senza blocco fra canali (caso `gy`: nessun `CHANCOV`, nessun data unit in più) e `rgb` con varianza `independent` con blocco a zeri (caso base); header del frame di riferimento al massimo dei limiti (termine `H_r`) letto prima di ogni lettura di campioni; ricetta senza `footprint_cells`: `resample.param.footprint_cells`, nessuna prenotazione; trasformazione la cui impronta supera `n_f`: `limit_exceeded`, `resample.footprint_over_cap`, 0 calcoli, nessun artefatto; verifica per buffer con la fixture che satura `n_f` e le righe composte (criterio e unità nominate sopra); picco misurato ≤ piano sul caso `ga` come controllo sul totale; piano nella provenance |

## Estensione M3.h: piano del job della pila

Perimetro dichiarato prima del codice (H0 di M3.h; decisioni L5, L7, L10 di `docs/decisions/M3h-lacune.md`, punti 77, 100 g e 106 a; contratto [C-07](C-07-stacking.md) §11). Copre F-RES-03 per il job `stack.combine` (F-STK-01…03; unità H9): ingressi letti a mattonelle quadrate del tile d'uscita, artefatti a monte letti per finestre rettangolari che contengono la controimmagine del tile nel light, uscita residente o nello staging, tile ridotto sotto budget prima dei worker come in R2.r, passate del `prepare` (P0 con i digest delle mattonelle e l'impronta di validità, livelli, pesi `quality_noise`), minimo fattibile e stop prima di ogni prenotazione. Nessun termine per task cresce con la larghezza del frame né con l'angolo della trasformazione oltre il fattore del rettangolo circoscritto (al più 2 volte l'area del tile ruotato, più i margini); nessun termine residente cresce come `N·S`. Non copre: checkpoint e resume (il job non li dichiara: un checkpoint richiesto è uno stop, sotto «Ingresso»; T-M3BASE-15 e 19 non si applicano a `stack.combine`); il job `stack.stars` (emendamento di H0s); il kernel AVX2 dedicato (codice scalare comune ai due percorsi); pressione PSI oltre quella già gestita dallo scheduler. H4c, H7a e H9 confermano o emendano questo testo prima del codice se C-07 o le interfacce di G7 e G11 cambiano un termine del modello.

**Confine toccato.** La lettura per mattonelle con digest per mattonella (frame e artefatti a monte) estende la lettura a blocchi di righe di R3.2 («Lettura a blocchi degli ingressi», `fits_blocks.hpp`): è una modifica dichiarata del confine condiviso, che porta H9 con `codegraph impact` sulle funzioni di lettura a blocchi e il rilancio dei test che elenca, come D5 di M3.d per `fits_stream_writer`. Restano invariati i passi di R3.2 sull'intero file: la passata P0 verifica ancora header, digest SHA-256 e dimensione di tutto il file e il CHECKSUM, e prima della pubblicazione resta la riverifica degli ingressi (BASE §2.5); la mattonella aggiunge solo il digest con cui ogni task riverifica i byte che legge. Digest di una mattonella, che nel file non è contigua: SHA-256 della concatenazione, per ogni data unit nell'ordine del file e per ogni riga della mattonella in ordine crescente, dei byte grezzi del segmento di quella riga che copre le colonne della mattonella, così come stanno nel file prima della decodifica; P0 lo calcola nella stessa lettura sequenziale che dà il digest del file. Ogni byte che entra nel calcolo è verificato contro il digest della sua mattonella registrato nella passata P0; prova: T-M3BASE-11 nella variante a mattonelle (byte cambiato dopo P0 in una mattonella di un frame e in una di un artefatto a monte: `integrity`, `input.consumed_digest`).

### Ingresso

Ruoli, aperti con la dichiarazione del loro formato (BASE §2.5):

- `frame`: `N` file FITS sulla stessa griglia `W × H` (uscite di `warp.resample` o file ammessi da C-07 §2.1), `n_p` piani, data unit `INVALID`, `COVERAGE`, `VARIANCE` se presente e `CHANCOV` per ogni `rgb` con varianza; nella passata P0 si registra il digest di ogni mattonella `t × t`, e ogni task rilegge la mattonella del proprio tile in ogni frame.
- `upstream`: gli artefatti che le righe della varianza (C-07 §6.4-§6.6) richiedono, elencati dalla funzione di risoluzione di G11 di M3.g estesa alla pila (O7): piani di varianza e maschere dei light calibrati, master, artefatti della registrazione. Nella passata P0 si registra il digest di ogni mattonella `u × u` (`u = 32`); ogni task legge, per ogni frame, le mattonelle che coprono il rettangolo della controimmagine del suo tile nel light, allargato del supporto delle righe composte; `b_u` byte per pixel della catena di un frame (master compresi, contati per frame), 0 senza varianza.
- `score` e `light`, solo con `weights_source = quality_noise`: lo scoring `astro.stars.score.v1` di ogni frame (`json`, dimensione massima `R_j` da `fstat`) e il light calibrato di ogni frame (picco di lettura massimo `P_L`, campioni massimi `S_L`), letti uno per volta nella passata dei pesi.

Uscita: la pila (FITS con al più cinque data unit: primario, `INVALID`, `COVERAGE`, `VARIANCE`, `CHANCOV`), i quattro artefatti per ruolo `valid_sample_count`, `kept_sample_count`, `saturated_sample_count`, `neff` (un FITS ciascuno, `n_p` piani f32), il report `astro.stack_report.v1` e il report testuale.

Campo nuovo di `planner_input` che seleziona il modello della pila: `stack_frames` (nome indicativo) = `N` ≥ 1; 0 lascia invariati i modelli esistenti. Con `stack_frames` > 0 il pianificatore usa il modello qui sotto, con questi ingressi, tutti nomi indicativi: larghezza e altezza `W`, `H` dagli header (griglia d'uscita; i light hanno la stessa griglia nominale); `stack_planes` = `n_p` ∈ [1, 16]; `stack_variance` = `V` ∈ {0, 1}; `stack_channel_block` = `K_c` ∈ {0, 1} (1 solo con `n_p` = 3 e `V` = 1); `stack_row_taps` = `q_r`, voci massime della riga composta di un campione d'ingresso per piano (il `q_eff` del resampling di «Estensione M3.g»), ≥ 1 con `V` = 1 e 0 con `V` = 0; `stack_upstream_pixel_bytes` = `b_u`, ≥ 1 con `V` = 1 e 0 con `V` = 0; `stack_upstream_radius` = `r_u` ≥ 0, raggio in pixel delle righe composte; `stack_preimage_jacobian` = (`J_yy`, `J_yx`, `J_xx`, `J_xy`), interi in unità di 2⁻¹⁶: maggioranti su tutti i frame di `|∂y_L/∂y_o|`, `|∂y_L/∂x_o|`, `|∂x_L/∂x_o|`, `|∂x_L/∂y_o|` della trasformazione `x_L = T(F x_o)` dell'artefatto della registrazione (punto 88), che G11 fornisce insieme alla controimmagine di ogni tile; `stack_quality` = `Q` ∈ {0, 1} (1 con `quality_noise`); `stack_score_bytes` = `R_j`, `stack_light_peak` = `P_L`, `stack_light_samples` = `S_L`, tutti ≥ 1 con `Q` = 1 e 0 con `Q` = 0; `out_sample_bytes` = `E` (4 o 8); tile e worker espliciti facoltativi.

Stop `invalid_input`, `resources.planner_input`: un altro selettore diverso da 0 (`frame_count`, `bpm_sources`, `debayer_radius`, `stars_candidates`, `registration_k`, `resample_out_width`; i selettori, sette con `stack_frames`, si escludono a vicenda da qualunque lato lo si guardi); un campo della residenza a blocchi della calibrazione diverso dal valore iniziale; `checkpoint` dichiarato; un campo fuori dal suo dominio o in contraddizione con un altro (sopra); un campo `stack_*` diverso da 0 con `stack_frames` = 0; `out_sample_bytes` diverso da 4 e 8.

### Modello

Simboli: `N`, `W`, `H`, `S = W·H`, `n_p`, `V`, `K_c`, `q_r`, `b_u`, `r_u`, `J_yy`, `J_yx`, `J_xx`, `J_xy`, `Q`, `R_j`, `P_L`, `S_L`, `E` come sopra; `C`, `B`, `M` come in R3.1; `t` = lato del tile quadrato d'uscita, `tiles(t) = ceil(H / t)·ceil(W / t)`, `t0 = min(128, max(1, ceil(H / 16)))`; `D = 2^20` (buffer di lettura dello staging nel `finalize`); `HB_s = 5·(max_header_cards·80 + 2·2880) + 4·(max_header_cards·80 + 2880) = 7 240 320`, limite degli header della pila (cinque HDU) e dei quattro artefatti per ruolo; costanti del modello, limiti e non misure: `Q_r = 192` (voce di una riga o di un accumulatore per sorgente: identità della sorgente e coefficiente f64; tetto di «Estensione M3.g»), `F_t = 2^14` (accumulatori e scalari di un task), `C_n = 2^16 + 64·N·n_p + 2^24` (costanti del nodo: pesi, `e`, mediane dei piani, livelli, tabella di `κ`, e il tetto di 16 MiB delle tabelle di `λ_T`), `u = 32` (lato delle mattonelle con digest degli artefatti a monte), 41 byte per frame e per task (ordinamento 16, indicatore del tenuto 1, tre contatori f64), 5 voci per campione d'ingresso (la sorgente del light più i quattro master con varianza di una catena di ADR-16.b §b.2: `B`, `D` o `D'`, `F`, `DF` o `DF'`; 4 master distinti nei digest). Ogni costante ha un'unità che la conferma leggendo il proprio codice prima di scriverlo e un test che la verifica: `Q_r`, le 5 voci, `b_u`, `u` e `F_t` conferma H7a (accumulatori del pullback sul tipo «riga» di M3.d e sull'interfaccia di G7), il tetto delle tabelle di `λ_T` conferma H4c, `C_n`, i 41 byte, `TPL`, `D` e `HB_s` conferma H9 (legge `encode_fits`, il `finalize` e le strutture del task); tutte verificate da T-M3H-MEM-01 con una fixture che satura `q_r`, `N` e la finestra a monte, così il termine per task raggiunge il massimo dichiarato. Un valore che non basta si emenda qui, non si aggira.

```
per_sample = n_p·(2E + 2 + E·V) + 3·E·K_c                campioni, INVALID, COVERAGE, VARIANCE, CHANCOV per pixel (ingresso e pila)
h_w        = ceil((J_yy·t + J_yx·t) / 2^16) + 2·r_u + 2  righe del rettangolo della controimmagine di un tile t × t, più il supporto
w_w        = ceil((J_xx·t + J_xy·t) / 2^16) + 2·r_u + 2  colonne dello stesso rettangolo
R_u        = min((ceil(h_w / u) + 1)·u, ceil(H / u)·u)   righe delle mattonelle a monte lette (0 con b_u = 0)
C_u        = min((ceil(w_w / u) + 1)·u, ceil(W / u)·u)   colonne delle mattonelle a monte lette (0 con b_u = 0)
L_buf      = ceil(S / 8) + S·E                           impronta comune di validità più i campioni di un piano di un frame (livelli)
prep       = max(2·t·W·per_sample + ceil(S / 8), 2·t·W·per_sample + L_buf, u·W·b_u, Q·(P_L + S_L·E + 160·R_j))    buffer che vivono insieme in ogni passata
dig_up     = 32·ceil(H / u)·ceil(W / u)·(N + 4)          digest delle mattonelle a monte (0 con b_u = 0)
A_out      = S·(per_sample + 16·n_p)                     pila e quattro artefatti per ruolo f32
enc        = A_out + HB_s                                codifica FITS (maggiorazione di R3.1)
task       = N·(2·t²·per_sample + R_u·C_u·b_u) + 41·N + 5·n_p·N·q_r·Q_r + F_t    mattonelle dei frame, finestre a monte, ordinamento e contatori, accumulatori
G_in       = 3 + V + K_c                                 data unit letti per frame
G_out      = G_in + 4                                    data unit scritti

Residenza whole (uscita residente, tile t0):
shared_w   = prep + C_n + 32·tiles·G_in·N + dig_up + A_out + enc + M
W_full     = shared_w(t0) + task(t0)                     residenza whole ammessa se B ≥ W_full
workers    = esplicito, oppure min(C, tiles(t0), floor((B − shared_w(t0)) / task(t0)))
peak       = shared_w(t0) + workers·task(t0)

Residenza blocks (uscita nello staging, tile ridotto sotto budget):
task_b     = task + t²·(per_sample + 16·n_p)
TPL        = 2^20 + 2880 + 2·(HB_s + G_out·2880·ceil(8·n_p·W / 2880)) + 50·n_p·W    modello di header di una riga
shared_b   = prep + C_n + 32·tiles·G_in·N + dig_up + 32·tiles·G_out + TPL + M + D
B_min      = min su t ∈ [1, t0] di shared_b(t) + task_b(t)   (minimum_feasible_bytes)
tile       = esplicito, oppure il più grande t ≤ t0 con shared_b(t) + k·task_b(t) ≤ B, k = worker esplicito oppure 1
workers    = esplicito, oppure min(C, tiles(tile), floor((B − shared_b(tile)) / task_b(tile)))
peak       = shared_b(tile) + workers·task_b(tile)
Z          = A_out                                       staging dell'uscita
```

Fatti: per una trasformazione affine la controimmagine di un tile `t × t` è un parallelogramma, e il rettangolo che lo contiene ha lati `(|∂y_L/∂y_o| + |∂y_L/∂x_o|)·t` e `(|∂x_L/∂x_o| + |∂x_L/∂y_o|)·t`; con una rotazione di angolo `θ` e scala 1 la sua area è `(|cos θ| + |sin θ|)²·t² ≤ 2t²`, quindi `R_u·C_u` non dipende da `W` e cresce con l'angolo al più di un fattore 2 più i margini. Il fattore di rilettura degli artefatti a monte, `R_u·C_u / t0²`, vale 2,25 a 1° e 90° e 3,06 a 45° nei casi `osc` (script); le mattonelle dei frame si leggono una volta.

Conteggio dei buffer: `32·tiles·G_in·N` sono i digest delle mattonelle dei frame della passata P0, riverificati a ogni lettura; `32·tiles·G_out` i digest delle mattonelle dello staging; `dig_up` i digest delle mattonelle a monte; le passate del `prepare` sono sequenziali e il buffer di ciascuna somma ciò che vive insieme (P0 dei frame: una fascia di mattonelle e l'impronta; P0 a monte: una fascia di mattonelle di un artefatto; livelli: una fascia, l'impronta e i campioni di un piano; pesi: un light, la copia dei suoi valori per la mediana e uno scoring). Il pool impone solo i `pool_buffer`; `TPL`, i digest e il report sono allocazioni contabilizzate nella prenotazione ma non imposte, come in R3.2.

Scelta della residenza e del tile (nel preflight, entrano nella ricetta del job): `whole` con tile `t0` se `B ≥ W_full`; altrimenti `blocks`, che richiede `scratch`, con il tile più grande che entra: il budget riduce prima il tile, poi i worker (come R2.r). `job_plan.spill` è presente se e solo se la residenza è `blocks`, quindi entra nel `recipe_digest`; la scelta non cambia durante l'esecuzione. L'uscita è bit-identica fra `whole` e `blocks`, per ogni tile e numero di worker (C-07 §8).

**`N` massimo per budget.** `B_min` è affine in `N` per ogni `t`: `shared_b(t) + task_b(t) = c_0(t) + N·c_1(t)`, quindi `N_max(B) = max su t ∈ [1, t0] di floor((B − c_0(t)) / c_1(t))`, limitato da `2^24` (C-07 §2.3). Tabella in C-07 §14, calcolata dallo script con gli ingressi dei casi.

**Budget dei casi di prova**: `B_ref` = 8 GiB = 8 589 934 592 byte, ratificato dal coordinatore (punto 106 e) come budget dei CASI di questa tabella, sotto il budget automatico del PC di sviluppo del gate M2; non è un limite del prodotto, che usa il budget di F-RES-01 o F-RES-02. La pila `osc` (100 frame `rgb` 6000×4000 con varianza) entra in `B_ref` a 1°, 45° e 90° (casi `so`, `sp`, `sq`).

### Stop

Tutti prima di ogni prenotazione e di ogni lettura di campioni, oltre a quelli di «Ingresso» e a quelli di C-07 §10.1:

- `B < W_full` con `blocks` che richiede `scratch` non dichiarato: `budget`, `sched.job_exceeds_budget`, con `minimum_feasible_bytes` = `W_full` e `residenza_blocchi` = «scratch non dichiarato».
- `Z` oltre `scratch.quota_bytes`: `budget`, `spill.quota_exceeded`.
- `B < B_min` (anche in automatico): `budget`, `sched.job_exceeds_budget`, con `minimum_feasible_bytes` = `B_min`, `budget_bytes` e `residenza` = `blocks`.
- Worker esplicito `k` senza alcun tile che entri, o con `peak > B`: lo stesso stop, con `picco` = il minimo su `t` di `shared_b(t) + k·task_b(t)`.

Ogni grandezza si calcola con prodotti e somme controllati; oltre 2^64 − 1 lo stop è lo stesso con `non rappresentabile` al posto del valore. Il budget si controlla due volte come in ADR-03.a (dopo il piano dagli header e sui buffer effettivamente letti).

### Tabella di riferimento

Calcolata con `python3 -S tools/m3h_conti.py` (aritmetica intera; lo script controlla che ogni termine e ogni cella scritti qui coincidano con il calcolato); ingressi del pianificatore dati come numeri (ipotesi: C-07 §14), `C` = 4, `E` = 4, `scratch` con quota 4 000 000 000 salvo dove indicato; i termini che dipendono da `t` sono scritti per `t0`.

- Caso `pub`: `N` = 15, `W` = `H` = 1030, `n_p` = 1, `V` = 1, `K_c` = 0, `q_r` = 16, `b_u` = 26, `r_u` = 2, rotazione 0°, `Q` = 1, `R_j` = 65 536, `P_L` = 20 000 000, `S_L` = 1 060 900; `t0` = 65; `tiles(t0)` = 256; `per_sample` = 14; `R_u(t0)` = 128; `C_u(t0)` = 128; `L_buf` = 4 376 213; `prep(t0)` = 34 729 360; `C_n` = 16 843 712; `dig_up` = 662 112; `A_out` = 31 827 000; `enc` = 39 067 320; `task(t0)` = 8 411 659; `shared_w(t0)` = 124 669 600; `W_full` = 133 081 259; `TPL` = 15 721 836; `B_min` = 75 684 811; `Z` = 31 827 000.
- Caso `rgb`: `N` = 8, `W` = `H` = 1000, `n_p` = 3, `V` = 1, `K_c` = 1, `q_r` = 400, `b_u` = 26, `r_u` = 4, rotazione 0°, `Q` = 0; `t0` = 63; `tiles(t0)` = 256; `per_sample` = 54; `R_u(t0)` = 128; `C_u(t0)` = 128; `L_buf` = 4 125 000; `prep(t0)` = 10 929 000; `C_n` = 16 844 288; `dig_up` = 393 216; `A_out` = 102 000 000; `enc` = 109 240 320; `task(t0)` = 16 069 800; `shared_w(t0)` = 240 783 080; `W_full` = 256 852 880; `TPL` = 16 148 656; `B_min` = 55 854 424; `Z` = 102 000 000.
- Caso senza varianza: `N` = 3, `W` = `H` = 1000, `n_p` = 1, `V` = 0, `K_c` = 0, `q_r` = 0, `b_u` = 0, `Q` = 0; `t0` = 63; `tiles(t0)` = 256; `per_sample` = 10; `R_u(t0)` = 0; `C_u(t0)` = 0; `L_buf` = 4 125 000; `prep(t0)` = 5 385 000; `C_n` = 16 842 944; `dig_up` = 0; `A_out` = 26 000 000; `enc` = 33 240 320; `task(t0)` = 254 647; `shared_w(t0)` = 82 590 568; `W_full` = 82 845 215; `TPL` = 15 703 056; `B_min` = 40 017 523; `Z` = 26 000 000.
- Caso `osc`, 1°: `N` = 100, `W` = 6000, `H` = 4000, `n_p` = 3, `V` = 1, `K_c` = 1, `q_r` = 400, `b_u` = 26, `r_u` = 4, Jacobiano di una rotazione di 1°, `Q` = 1, `R_j` = 65 536, `P_L` = 480 000 000, `S_L` = 24 000 000; `t0` = 128; `tiles(t0)` = 1504; `per_sample` = 54; `R_u(t0)` = 192; `C_u(t0)` = 192; `L_buf` = 99 000 000; `prep(t0)` = 586 485 760; `C_n` = 16 861 952; `dig_up` = 78 208 000; `A_out` = 2 448 000 000; `enc` = 2 455 240 320; `task(t0)` = 388 014 084; `shared_w(t0)` = 5 609 908 608; `W_full` = 5 997 922 692; `TPL` = 19 024 096; `B_min` = 991 197 930; `Z` = 2 448 000 000.
- Caso `osc`, 45°: come il caso `osc`, rotazione di 45°; `t0` = 128; `tiles(t0)` = 1504; `per_sample` = 54; `R_u(t0)` = 224; `C_u(t0)` = 224; `L_buf` = 99 000 000; `prep(t0)` = 586 485 760; `C_n` = 16 861 952; `dig_up` = 78 208 000; `A_out` = 2 448 000 000; `enc` = 2 455 240 320; `task(t0)` = 422 625 284; `shared_w(t0)` = 5 609 908 608; `W_full` = 6 032 533 892; `TPL` = 19 024 096; `B_min` = 1 008 872 644; `Z` = 2 448 000 000.
- Caso `osc`, 90°: come il caso `osc`, rotazione di 90°; `t0` = 128; `tiles(t0)` = 1504; `per_sample` = 54; `R_u(t0)` = 192; `C_u(t0)` = 192; `L_buf` = 99 000 000; `prep(t0)` = 586 485 760; `C_n` = 16 861 952; `dig_up` = 78 208 000; `A_out` = 2 448 000 000; `enc` = 2 455 240 320; `task(t0)` = 388 014 084; `shared_w(t0)` = 5 609 908 608; `W_full` = 5 997 922 692; `TPL` = 19 024 096; `B_min` = 991 197 930; `Z` = 2 448 000 000.

| Caso | B | Variante | Atteso |
|---|---|---|---|
| sa | 133 081 259 | — | `whole`, tile 65, workers 1, `peak` 133 081 259 |
| sb | 133 081 258 | — | `blocks`, tile 65, workers 4, `peak` 104 764 864 |
| sc | 75 684 811 | — | `blocks`, tile 26, workers 1, `peak` 75 684 811 |
| sd | 75 684 810 | — | stop, `minimum_feasible_bytes` 75 684 811 |
| se | 133 081 258 | senza `scratch` | stop, `minimum_feasible_bytes` 133 081 259, «scratch non dichiarato» |
| sf | 75 684 811 | quota 31 826 999 | stop `spill.quota_exceeded` |
| sg | 79 106 245 | — | `blocks`, tile 63, workers 1, `peak` 79 106 245 |
| sh | 75 684 811 | workers 2 espliciti | stop, `peak` 77 833 850 |
| si | 536 870 912 | — | `whole`, tile 65, workers 4, `peak` 158 316 236 |
| sj | 256 852 880 | `rgb` | `whole`, tile 63, workers 1, `peak` 256 852 880 |
| sk | 55 854 424 | `rgb` | `blocks`, tile 22, workers 1, `peak` 55 854 424 |
| sl | 55 854 423 | `rgb` | stop, `minimum_feasible_bytes` 55 854 424 |
| sm | 82 845 215 | senza varianza | `whole`, tile 63, workers 1, `peak` 82 845 215 |
| sn | 40 017 522 | senza varianza | stop, `minimum_feasible_bytes` 40 017 523 |
| so | 8 589 934 592 | `osc`, 1° | `whole`, tile 128, workers 4, `peak` 7 161 964 944 |
| sp | 8 589 934 592 | `osc`, 45° | `whole`, tile 128, workers 4, `peak` 7 300 409 744 |
| sq | 8 589 934 592 | `osc`, 90° | `whole`, tile 128, workers 4, `peak` 7 161 964 944 |
| sr | 1 008 872 643 | `osc`, 45° | stop, `minimum_feasible_bytes` 1 008 872 644 |
| ss | 536 870 912 | `checkpoint` dichiarato | stop `invalid_input`, `resources.planner_input` |
| st | 536 870 912 | `frame_count` 1 | stop `invalid_input`, `resources.planner_input` |
| su | 536 870 912 | `stack_channel_block` 1 e `stack_planes` 1 | stop `invalid_input`, `resources.planner_input` |
| sv | 536 870 912 | `stack_row_taps` 0 e `stack_variance` 1 | stop `invalid_input`, `resources.planner_input` |
| sw | 536 870 912 | `stack_quality` 1 e `stack_score_bytes` 0 | stop `invalid_input`, `resources.planner_input` |
| sx | 536 870 912 | `out_sample_bytes` 16 | stop `invalid_input`, `resources.planner_input` |
| sy | 536 870 912 | `stack_frames` 0 e `stack_planes` 1 | stop `invalid_input`, `resources.planner_input` |
| sz | 536 870 912 | `stack_upstream_pixel_bytes` 0 e `stack_variance` 1 | stop `invalid_input`, `resources.planner_input` |

#### Test M3.h

| ID | Clausola |
|---|---|
| T-M3H-MEM-01 | Pianificatore sui casi sa-sz; `stack_frames` = 0 lascia invariati i casi a-f (R3.1), g-o (R3.2), p-z (R2.r), ba-bi (C-01.b-bpm, M3.c), da-dk (M3.d), ea-es (M3.e), fa-fr (M3.f) e ga-gbb (M3.g); i selettori a coppie: stop `resources.planner_input` da ciascun lato; job reale con budget = `W_full` (termina, `whole`) e `W_full` − 1 (passa a `blocks`, termina); a blocchi con budget `B_min` − 1 → stop prima di ogni prenotazione e prima della lettura dei file (picco del pool 0, nessun artefatto), `B_min` → termina con uscita bit-identica a quella con budget ampio, per 1, 2 e 4 worker e per ogni tile; tile ridotto (caso `sg`) bit-identico; trasformazioni con rotazione di 1°, 45° e 90°: finestre a monte entro `R_u·C_u` (osservatore delle letture: nessuna lettura fuori dalle mattonelle della finestra, nessun artefatto a monte residente per intero); senza `scratch` e con quota `Z` − 1: stop; `checkpoint` dichiarato: stop; verifica per buffer con la fixture che satura `q_r`, `N` e la finestra a monte; piano nella provenance |

## Estensione M3.k: piano dei job per pixel

Perimetro dichiarato prima del codice (K0 di M3.k; decisioni L5, L12 e L13 di `docs/decisions/M3k-lacune.md`, punto 78 di `docs/decisions/M3-interfacce.md`; contratto C-09, scritto in K2b). Copre F-RES-03 per i cinque job per pixel di M3.k (`post.balance`, `post.levels`, `post.curve`, `post.asinh`, `post.gamut`; F-POST-02.a, F-POST-04.a, F-POST-06.a.1; unità K11), che hanno lo stesso scheletro: un solo ingresso immagine, un'uscita con la stessa geometria e lo stesso tipo di campione, l'artefatto `clip_map` per gli operatori che clippano, il report del nodo. Residenza intera oppure a blocchi di righe senza alone: il campione d'uscita di un pixel dipende solo dai piani dello stesso pixel, quindi la regola generale dell'alone di «Estensione M3.d» vale con raggio `r = 0` (un blocco per task). La residenza a blocchi non dipende da altre condizioni: usa la lettura a blocchi di `CHANCOV` (D5 di M3.d) e di `COVERAGE` (G10 di M3.g), e `fits_stream_writer` esteso da D5. Il piano si chiude dai soli header (`peek_header`) e dalla ricetta, prima di ogni prenotazione e di ogni lettura di campioni. Non copre: checkpoint e resume (i job non li dichiarano: un checkpoint richiesto è uno stop, sotto «Ingresso»; un job fermato si rilancia come job nuovo); il kernel AVX2 dedicato (codice scalare comune ai due percorsi di ADR-07.a, L13); la funzione di controllo di G-NOISE-NL (funzione pura senza job, C-09); pressione PSI oltre quella già gestita dallo scheduler. K11 conferma o emenda questo testo prima del codice se C-09 cambia un termine del modello.

### Ingresso

Un solo ruolo immagine: un file FITS (uscita di un nodo del progetto o file ammesso dalle righe di M3.k di ADR-03.b §b.14) con layout `mono` o `rgb`, `n_p` piani, data unit `INVALID`, `COVERAGE` e `VARIANCE` se presenti e `CHANCOV` se presente (per `rgb` con varianza, salvo l'eccezione di ADR-17.b §b.4). Uscita: l'immagine trasformata (FITS con al più cinque data unit: primario, `INVALID`, `COVERAGE`, `VARIANCE`, `CHANCOV`), l'artefatto `clip_map` (sotto) per i job che hanno una politica di clipping, il report JSON e il report testuale.

Campo nuovo di `planner_input` che seleziona il modello dei job per pixel: `post_planes` (nome indicativo) = `n_p` ∈ {1, 3}; 0 lascia invariati i modelli esistenti. Con `post_planes` > 0 il pianificatore usa il modello qui sotto, con questi ingressi, tutti nomi indicativi: larghezza e altezza `W`, `H` dall'header; `post_invalid_hdu` = `I` ∈ {0, 1}; `post_variance` = `V` ∈ {0, 1}; `post_coverage` = `Cv` ∈ {0, 1}; `post_channel_block` = `K_c` ∈ {0, 1} (1 solo con `n_p` = 3 e `V` = 1: `CHANCOV` presente nell'ingresso); `post_clip_map` = `Q_m` ∈ {0, 1} (1 per livelli e curva con politica `clip` e per il gamut, dalla ricetta); `b` = |BITPIX| / 8 del primario; `input_peak_bytes` = `P`, picco di lettura del file secondo ADR-03.a, «Limiti», punto 3; `out_sample_bytes` = `E` (4 o 8), uguale al tipo decodificato dell'ingresso; `tile_rows` e worker espliciti facoltativi.

Stop `invalid_input`, `resources.planner_input`: un altro selettore diverso da 0 (`frame_count`, `bpm_sources`, `debayer_radius`, `stars_candidates`, `registration_k`, `resample_out_width`, `stack_frames`; i selettori, otto con `post_planes`, si escludono a vicenda da qualunque lato lo si guardi); un campo della residenza a blocchi della calibrazione diverso dal valore iniziale; `checkpoint` dichiarato; `post_planes` fuori da {0, 1, 3}; un campo `post_*` fuori dal suo dominio o in contraddizione con un altro (sopra); un campo `post_*` diverso da 0 con `post_planes` = 0; `out_sample_bytes` diverso da 4 e 8.

La funzione pura del piano di memoria del registro dei tipi (KM, punto 78: `memory_plan(const recipe_entry&, const std::map<std::string, input_shape>&)`) la riempie K11 per i cinque tipi con lo stesso calcolo che il job usa: ricava questi ingressi dalla ricetta e dall'header, senza leggere i pixel, e restituisce `shared_bytes` = `shared_b(t_min)`, `per_task_bytes` = `per_task_b(t_min)` e `minimum_feasible_bytes` = `B_min`, il minimo fattibile vero della residenza a blocchi (sotto), uguale al valore che lo stop del job scrive nel contesto. Senza `scratch` il minimo vero è `W_min`: lo stop del job lo dice nel contesto (sotto), e il preventivo di M3.r legge dalla configurazione se lo `scratch` c'è.

### Modello

Simboli: `W`, `H`, `S = W·H`, `n_p`, `I`, `V`, `Cv`, `K_c`, `Q_m`, `b`, `P`, `E` come sopra; `C`, `B`, `M` come in R3.1; `t_a` = `tile_rows` esplicito, oppure automatico come in R3.1: `min(64, max(1, ceil(H / (4·C))))`; `t` = righe di un blocco, `T = ceil(H / t)` (in residenza intera `t = t_a`); `D = 2^20` (buffer di lettura dello staging nel `finalize`); `HB_k = 5·(max_header_cards·80 + 2·2880) + (max_header_cards·80 + 2880) = 4 831 680`, limite degli header dell'immagine (cinque HDU) e di `clip_map` (un HDU); costanti del modello, limiti e non misure: `F_t = 2^14` (contatori del report e scalari di un task), `R_rep = 2^16` (report JSON e testuale del nodo). Ogni costante ha un'unità che la conferma leggendo il proprio codice prima di scriverlo e un test che la verifica: `F_t`, `R_rep`, `HB_k`, `D` e `TPL` conferma K11 (strutture del task, report di K10, `encode_fits`, `finalize`); tutte verificate da T-M3K-MEM-01. Un valore che non basta si emenda qui, non si aggira.

```
K_o        = 1 se n_p = 3 e V = 1, altrimenti 0                    blocco fra canali dell'uscita (ADR-17.b §b.4, §b.7)
px_in      = n_p·(E + 2 + E·(V + Cv)) + 3·E·K_c                    byte decodificati per pixel dell'ingresso
px_out     = n_p·(E + 2 + E·(V + Cv)) + 3·E·K_o                    byte per pixel dell'uscita
A_out      = S·(px_out + 4·n_p·Q_m)                                uscita e clip_map f32

Residenza whole (ingresso e uscita residenti):
enc        = A_out + HB_k                                          codifica FITS (maggiorazione di R3.1)
shared_w   = P + A_out + enc + R_rep + M
W_min      = shared_w + F_t                                        (minimum_feasible_bytes con residenza whole, un worker)
workers    = esplicito, oppure min(C, T, floor((B − shared_w) / F_t))
peak       = shared_w + workers·F_t

Residenza blocks (righe d'ingresso a blocchi senza alone, uscita nello staging, tile ridotto sotto budget):
R_raw      = W·(n_p·(b + 2·I + E·(V + Cv)) + 3·E·K_c)              byte grezzi per riga dei data unit letti
R_band     = W·px_in                                               byte decodificati per riga
G          = 1 + I + V + Cv + K_c                                  data unit letti
G_o        = 2 + V + Cv + K_o + Q_m                                data unit scritti (primario e INVALID sempre)
in_band    = t·(R_raw + R_band)                                    banda di un blocco
out_band   = t·W·(px_out + 4·n_p·Q_m)                              banda d'uscita di un task, clip_map compresa
per_task_b = in_band + out_band + F_t
TPL        = 2^20 + 2880 + 2·(HB_k + G_o·2880·ceil(8·n_p·W / 2880)) + 50·n_p·W    modello di header di una riga
shared_b   = in_band + 32·T·(G + G_o) + TPL + R_rep + M + D
B_min      = min su t ∈ [1, t_a] di shared_b(t) + per_task_b(t)    (minimum_feasible_bytes con residenza blocks; con tile_rows esplicito solo t = t_a)
t_min      = il più grande t che dà B_min
tile       = tile_rows esplicito, oppure il più grande t ≤ t_a con shared_b(t) + k·per_task_b(t) ≤ B, k = worker esplicito oppure 1
workers    = esplicito, oppure min(C, T(tile), floor((B − shared_b(tile)) / per_task_b(tile)))
peak       = shared_b(tile) + workers·per_task_b(tile)
Z          = A_out                                                 staging dell'uscita e di clip_map
```

Conteggio dei buffer che vivono insieme. Residenza intera: l'ingresso decodificato con il picco di lettura (`P`), l'uscita e la mappa (`A_out`), la loro codifica (`enc`), il report e il margine; ogni task tiene solo contatori e scalari. Residenza a blocchi: per ogni task in volo un blocco d'ingresso grezzo e decodificato (`in_band`, un blocco perché `r = 0`), la sua banda d'uscita con la mappa (`out_band`) e i contatori; in comune la banda delle passate del `prepare` (P0 e controlli dei metadati, `in_band`), i digest dei blocchi letti (`32·T·G`) e quelli dei blocchi dello staging (`32·T·G_o`), come in «Estensione M3.g» e «Estensione M3.h», il modello di header, il report, il margine e il buffer del `finalize`. `TPL` conta insieme il modello di header dell'immagine e quello di `clip_map`, che è un file separato: `HB_k` somma i loro header (sei HDU) e `G_o` i loro data unit, nella forma con cui «Estensione M3.h» conta la pila e gli artefatti per ruolo; K11 conferma il termine leggendo `encode_fits` e `fits_stream_writer`. `K_o` conta il blocco d'uscita per ogni `rgb` con varianza: nel solo caso dell'eccezione di ADR-17.b §b.4 (operatore diagonale, ingresso `rgb` non `independent` senza blocco) l'uscita non lo porta e il modello maggiora di `3·E` byte per pixel. Nessun termine cresce con il numero di ingressi (ce n'è uno); il minimo a blocchi cresce con `W` attraverso la banda di una riga e con `H` attraverso i digest: la tabella dà i valori per 1000×1000 e 6000×4000. Il pool impone solo i `pool_buffer`; `TPL`, i digest e il report sono allocazioni contabilizzate nella prenotazione ma non imposte, come in R3.2.

Contatori del report. Ogni task conta, per piano, i casi che il report di C-09 elenca (clipping basso e alto, negativi, fuori intervallo, gamut, pixel invalidi, `result_nonfinite`, rapporti indefiniti) in interi a 64 bit; il report somma i contatori dei task. Fatto: un contatore vale al più `S·n_p < 2^63` e la somma di interi è esatta e indipendente dall'ordine, quindi il report non dipende da `tile_rows`, worker né residenza.

Scelta della residenza e del tile (nel preflight, entrano nella ricetta del job): `whole` con tile `t_a` se `B ≥ W_min`, altrimenti `blocks`, che richiede `scratch`, con il tile più grande che entra: il budget riduce prima il tile, poi i worker (come «Estensione M3.h» e R2.r); un `tile_rows` esplicito fissa il tile. `job_plan.spill` è presente se e solo se la residenza è `blocks`, quindi entra nel `recipe_digest`; la scelta non cambia durante l'esecuzione. Equivalenza: campioni, maschera, coverage, varianza, blocco fra canali, `clip_map` e report sono bit-identici fra `whole` e `blocks`, per ogni `tile_rows` e numero di worker (argomento e limite di «Equivalenza» di R3.2; operatori per pixel con ordine di valutazione fisso, C-09).

### Artefatto `clip_map`

Formato e ruolo (L5 = A, punto 78). Un FITS con il solo HDU primario, `BITPIX = -32`, geometria dell'immagine d'uscita, `NAXIS3` = `n_p` per `rgb` (un piano per piano dell'immagine, stesso ordine), `BUNIT = 'dimensionless'`, valori esattamente 0 (nessun clipping), 1 (componente clippata al limite basso) e 2 (componente clippata al limite alto), nessun HDU `INVALID` né `VARIANCE`. Si scrive con il confine FITS esistente (`encode_fits` in residenza intera, `fits_stream_writer` a blocchi) e si legge con il lettore FITS esistente, come le maschere del punto 55 (b): nessuno scrittore dedicato e nessun formato nuovo in `input_formats()`. Versione del formato (`clip_map_version` = 1) e significato dei valori stanno nei parametri e nella provenance del nodo. Ruolo `clip_map` nei `write_files` del job; lo producono livelli e curva con politica `clip` e il gamut (con `scale_common` il valore 2 non compare: una componente scalata non è clippata, ha derivata non nulla e il report la conta come fuori gamut). Su un pixel invalido dell'immagine il valore è 0: l'invalidità resta nella maschera dell'immagine. Una funzione pura di validazione, scritta da K11 e chiamata da ogni lettore (DN6 di M3.l, R7 di M3.r), controlla layout, geometria uguale a quella dell'immagine di riferimento, `BUNIT`, nessun HDU oltre il primario (quindi nessun `INVALID`, `VARIANCE` né `COVERAGE`) e valori in {0, 1, 2}: un'altra condizione dà `invalid_input`, `post.clip_map`, con il primo motivo nel contesto (T-M3K-JOB-01).

### Stop

Tutti prima di ogni prenotazione e di ogni lettura dei campioni, oltre a quelli di «Ingresso» e a quelli di C-09 campo 10:

- `B < W_min` con `blocks` che richiede `scratch` non dichiarato: `budget`, `sched.job_exceeds_budget`, con `minimum_feasible_bytes` = `W_min` e `residenza_blocchi` = «scratch non dichiarato» nel contesto.
- `Z` oltre `scratch.quota_bytes`: `budget`, `spill.quota_exceeded`.
- `B < B_min` (anche in automatico): `budget`, `sched.job_exceeds_budget`, con `minimum_feasible_bytes` = `B_min`, `budget_bytes` e `residenza` = `blocks`.
- Worker esplicito `k` senza alcun tile che entri (in residenza intera: con `peak > B`): lo stesso stop, con `picco` = il minimo su `t` di `shared_b(t) + k·per_task_b(t)` (in residenza intera `peak`).

Ogni grandezza si calcola con prodotti e somme controllati; oltre 2^64 − 1 lo stop è lo stesso con `non rappresentabile` al posto del valore. Il budget si controlla due volte come in ADR-03.a (dopo il piano dagli header e sul buffer effettivamente letto). Gli stop che dipendono dai dati (politiche `reject` di C-09) arrivano dopo la lettura dei campioni e prima della pubblicazione: lo staging si scarta e nessun artefatto si pubblica (L3 = A).

### Tabella di riferimento

Calcolata con `python3 -S tools/m3k_conti.py` (aritmetica intera; lo script controlla che ogni termine e ogni cella scritti qui coincidano con il calcolato); ingressi del pianificatore dati come numeri, `C` = 4, `E` = 4, `b` = 4, `M` = 1 048 576, `D` = 1 048 576.

- Caso `rgb`: `W` = `H` = 1000, `n_p` = 3, `I` = 1, `V` = 1, `Cv` = 1, `K_c` = 1, `Q_m` = 1, `P` = 110 000 000, `scratch` con quota 100 000 000 salvo dove indicato; `K_o` = 1; `px_in` = 54; `px_out` = 54; `A_out` = 66 000 000; `enc` = 70 831 680; `shared_w` = 247 945 792; `W_min` = 247 962 176; `t` = 63; `T` = 16; `R_raw` = 54 000; `R_band` = 54 000; `G` = 5; `G_o` = 6; `in_band` = 6 804 000; `out_band` = 4 158 000; `per_task_b` = 10 978 384; `TPL` = 11 175 856; `shared_b` = 20 148 176; `t_min` = 1; `B_min` = 13 988 928; `Z` = 66 000 000.
- Caso `rgb`, `tile_rows` 1: come il caso `rgb`; `K_o` = 1; `px_in` = 54; `px_out` = 54; `A_out` = 66 000 000; `enc` = 70 831 680; `shared_w` = 247 945 792; `W_min` = 247 962 176; `t` = 1; `T` = 1000; `R_raw` = 54 000; `R_band` = 54 000; `G` = 5; `G_o` = 6; `in_band` = 108 000; `out_band` = 66 000; `per_task_b` = 190 384; `TPL` = 11 175 856; `shared_b` = 13 798 544; `t_min` = 1; `B_min` = 13 988 928; `Z` = 66 000 000.
- Caso `mono` senza varianza: `W` = `H` = 1000, `n_p` = 1, `I` = 1, `V` = 0, `Cv` = 0, `K_c` = 0, `Q_m` = 0, `P` = 10 000 000, `scratch` con quota 100 000 000; `K_o` = 0; `px_in` = 6; `px_out` = 6; `A_out` = 6 000 000; `enc` = 10 831 680; `shared_w` = 27 945 792; `W_min` = 27 962 176; `t` = 63; `T` = 16; `R_raw` = 6000; `R_band` = 6000; `G` = 2; `G_o` = 2; `in_band` = 756 000; `out_band` = 378 000; `per_task_b` = 1 150 384; `TPL` = 10 799 376; `shared_b` = 13 720 112; `t_min` = 2; `B_min` = 13 102 448; `Z` = 6 000 000.
- Caso `osc`: pila `rgb` 6000×4000 con varianza, coverage e blocco (l'uscita di M3.h del caso `osc` di «Estensione M3.h»), `n_p` = 3, `I` = 1, `V` = 1, `Cv` = 1, `K_c` = 1, `Q_m` = 1, `P` = 2 600 000 000, `scratch` con quota 4 000 000 000; `K_o` = 1; `px_in` = 54; `px_out` = 54; `A_out` = 1 584 000 000; `enc` = 1 588 831 680; `shared_w` = 5 773 945 792; `W_min` = 5 773 962 176; `t` = 64; `T` = 63; `R_raw` = 324 000; `R_band` = 324 000; `G` = 5; `G_o` = 6; `in_band` = 41 472 000; `out_band` = 25 344 000; `per_task_b` = 66 832 384; `TPL` = 13 342 816; `shared_b` = 56 999 680; `t_min` = 1; `B_min` = 18 621 888; `Z` = 1 584 000 000.
- Caso `osc`, `tile_rows` 1: come il caso `osc`; `K_o` = 1; `px_in` = 54; `px_out` = 54; `A_out` = 1 584 000 000; `enc` = 1 588 831 680; `shared_w` = 5 773 945 792; `W_min` = 5 773 962 176; `t` = 1; `T` = 4000; `R_raw` = 324 000; `R_band` = 324 000; `G` = 5; `G_o` = 6; `in_band` = 648 000; `out_band` = 396 000; `per_task_b` = 1 060 384; `TPL` = 13 342 816; `shared_b` = 17 561 504; `t_min` = 1; `B_min` = 18 621 888; `Z` = 1 584 000 000.

Budget dei casi di prova: `B_ref` = 8 GiB = 8 589 934 592 byte, lo stesso di «Estensione M3.h» (budget dei casi, non limite del prodotto). La pila `osc` sta in residenza intera in `B_ref` (caso `km`).

| Caso | B | Variante | Atteso |
|---|---|---|---|
| ka | 247 962 176 | — | `whole`, `t` 63, `T` 16, workers 1, `peak` 247 962 176 |
| kb | 247 962 175 | — | `blocks`, `t` 63, `T` 16, workers 4, `peak` 64 061 712 |
| kc | 13 988 928 | — | `blocks`, `t` 1, `T` 1000, workers 1, `peak` 13 988 928 |
| kd | 13 988 927 | — | stop, `minimum_feasible_bytes` 13 988 928 |
| ke | 247 962 175 | senza `scratch` | stop, `minimum_feasible_bytes` 247 962 176, «scratch non dichiarato» |
| kf | 13 988 928 | quota 65 999 999 | stop `spill.quota_exceeded` |
| kg | 13 988 928 | workers 2 espliciti | stop, `peak` 14 179 312 |
| kh | 536 870 912 | — | `whole`, `t` 63, `T` 16, workers 4, `peak` 248 011 328 |
| ki | 31 126 560 | `tile_rows` 1 | `blocks`, `t` 1, `T` 1000, workers 4, `peak` 14 560 080 |
| kj | 31 126 559 | — | `blocks`, `t` 62, `T` 17, workers 1, `peak` 30 844 912 |
| kk | 27 962 176 | `mono` senza varianza | `whole`, `t` 63, `T` 16, workers 1, `peak` 27 962 176 |
| kl | 13 102 447 | `mono` senza varianza | stop, `minimum_feasible_bytes` 13 102 448 |
| km | 8 589 934 592 | `osc` | `whole`, `t` 64, `T` 63, workers 4, `peak` 5 774 011 328 |
| kn | 5 773 962 175 | `osc` | `blocks`, `t` 64, `T` 63, workers 4, `peak` 324 329 216 |
| ko | 18 621 887 | `osc`, `tile_rows` 1 | stop, `minimum_feasible_bytes` 18 621 888 |
| kp | 536 870 912 | `checkpoint` dichiarato | stop `invalid_input`, `resources.planner_input` |
| kq | 536 870 912 | `frame_count` 1 | stop `invalid_input`, `resources.planner_input` |
| kr | 536 870 912 | `stack_frames` 8 | stop `invalid_input`, `resources.planner_input` |
| ks | 536 870 912 | `post_planes` 2 | stop `invalid_input`, `resources.planner_input` |
| kt | 536 870 912 | `post_channel_block` 1 e `post_planes` 1 | stop `invalid_input`, `resources.planner_input` |
| ku | 536 870 912 | `post_channel_block` 1 e `post_variance` 0 | stop `invalid_input`, `resources.planner_input` |
| kv | 536 870 912 | `post_planes` 0 e `post_variance` 1 | stop `invalid_input`, `resources.planner_input` |
| kw | 536 870 912 | `out_sample_bytes` 16 | stop `invalid_input`, `resources.planner_input` |

#### Test M3.k

| ID | Clausola |
|---|---|
| T-M3K-MEM-01 | Pianificatore sui casi ka-kw; `post_planes` = 0 lascia invariati i casi a-f (R3.1), g-o (R3.2), p-z (R2.r), ba-bi (C-01.b-bpm, M3.c), da-dk (M3.d), ea-es (M3.e), fa-fr (M3.f), ga-gbb (M3.g) e sa-sz (M3.h); i selettori a coppie: stop `resources.planner_input` da ciascun lato; per ognuno dei cinque tipi, job reale con budget `W_min` (termina, `whole`) e `W_min` − 1 (passa a `blocks`, termina); a blocchi il tile scelto dal budget (il più grande che entra, casi kc e kj), e con budget `B_min` − 1 → stop prima di ogni prenotazione e prima della lettura del file (picco del pool 0, nessun artefatto), `B_min` → termina con uscita, `clip_map` e report bit-identici a quelli con budget ampio, per 1, 2 e 4 worker e `tile_rows` ∈ {1, 7, 64}; senza `scratch` e con quota `Z` − 1: stop; `checkpoint` dichiarato: stop; il minimo restituito dalla funzione pura del campo di KM, senza leggere i pixel, coincide con il `minimum_feasible_bytes` del contesto dello stop; ingresso `mono` senza varianza: valori della riga «`mono` senza varianza»; piano nella provenance |
