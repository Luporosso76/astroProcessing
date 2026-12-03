# M3.h, unità H1: protocollo preregistrato dei test statistici

Unità:            M3.h / H1 (`plans/M3h.md`, «H1. Protocollo preregistrato»)
Scopo:            fissare prima di ogni misura fixture, seed, `K`, `P`, `T`, `m`, margini, regioni e potenze dei test S di C-07, compreso il test di §8.8 del piano master (punto 108 di `docs/decisions/M3-interfacce.md`)
Comando:          `python3 -S tools/check_m3h_protocol.py`; `python3 -S tools/m3h_protocol_mut.py`; `tools/check.sh --step lint`
Input:            `docs/evidence/M3h-protocollo.md` (versione 1), SHA-256 del protocollo: `2397e868f783cc9bf392880d2fb3dea37dc982ca80173026bb534d8927cbf6e2`; `tools/check_m3h_protocol.py`, SHA-256 `5e871e30911cbfc7830fbfc522db183b8e7d4b36b12120b1cdbfca64fbbe3536`; `tools/m3h_protocol_mut.py`, SHA-256 `0c988f34fa9a4bb759688bdf100366ce6c60f0dc28ff0885e0b529ae8fc96b17`; `docs/contracts/C-07-stacking.md` e `tools/m3h_conti.py` del commit `946f98a` (H0), emendati in H1 (C-07 §9.2, §12, §14; `K = 48` con `z_(1−α/16)`); C-06 del commit `6747b6a`, solo letto
Versioni:         Python 3.14.4 (`python3 -S`), ast-grep e jq di `tools/lint.sh`; piano `ASTRO_POSTPROCESSING_PLAN_v2.2.1.md`
Ambiente:         Linux 7.0.0-43-generic, 16 CPU, 30 GiB di RAM; worktree `.claude/worktrees/m3h-h1`, ramo `m3h-h1` sopra `946f98a`
Risultato:        `check_m3h_protocol.py` uscita 0 (8 s) («tutti i valori coincidono»), con `tools/m3h_conti.py` eseguito come processo (uscita 0); `python3 -S tools/m3h_conti.py` uscita 0; `tools/m3h_protocol_mut.py` 46 mutazioni rilevate su 46 (sezione sotto); `tools/check.sh --step lint` uscita 0 («lint: ok»)
Output:           stdout dei due comandi; nessun artefatto prodotto
Ambito:           conti e coerenza del documento. Lo script ricalcola ogni numero del protocollo (quantili normali e di χ², regioni binomiali esatte, mancate rilevazioni, `V`, `V_0`, `Δ_max` e mancata discriminazione di MC-lin con le righe bilineari di C-06 per R5 e R6, parametri delle fixture, `K` del test di §8.8, deviazione standard e potenza della stima diretta del bias, valore atteso di `R̄/k`, stime e tetto di H-LOC, stima di costo, estrazioni, seed) e lo controlla nella riga o nella cella che lo dichiara; i parametri che non entrano in un conto li confronta con le proprie costanti; un censimento finale fallisce se una riga del protocollo contiene un numero che nessun controllo copre, fuori dai riferimenti e dalle costanti strutturali 0, 1 e 2, che il censimento non conta (le formule in cui contano, `ŝ_H`, `Δ_max`, `t_lo` e `t_hi` e la dimostrazione del fatto 2, hanno controlli propri); verifica lo SHA-256 di C-06 al commit `6747b6a` con `git show`. Fuori: nessuna misura, nessun test C++ e nessun codice di prodotto
Esito:            PASS per i conti, le mutazioni e il lint; giro 1 di review con rilievi corretti; giro 2 PASS con 4 LOW, corretti nella chiusura (censimento, `R'_k` nel criterio e in `U_R`, precedenza del FAIL della stima diretta, script delle mutazioni versionato)
Limiti:           il livello del criterio del test di §8.8 e il maggiorante `U_R` usano `R'_k` e non dipendono da H-LOC; H-LOC resta un tetto `3·10⁻³` del margine con il suo test in H10 (protocollo §9.4), e oltre il tetto un PASS di (b) non è un verdetto; il valore atteso di `R̄/k` è una stima; la versione di C-04 si fissa alla chiusura di E0c, prima del record (protocollo §9.10); il commit di H1 non esiste ancora, e il record di ogni misura cita il commit che contiene questo SHA-256
Autore e data:    agente executor (Claude Opus 5.5), 12 novembre 2026; correzioni dopo il giro 1 e dopo il giro 2 di review, agente Claude Opus 5.5, 3 dicembre 2026

## Prova che lo script controlla i numeri nel loro posto

`python3 -S tools/m3h_protocol_mut.py` copia il worktree in `tmp/m3h_protocol_mut/copy`, verifica che lo script esca 0 sulla copia intatta, cambia un numero o una formula del protocollo alla volta, riscrive nel record della copia lo SHA-256 del protocollo cambiato, così che l'unico errore possibile sia quello sulla mutazione, e lancia lo script; una mutazione è rilevata con uscita 1 e una diagnosi che non riguarda lo SHA-256. Alla fine cancella la copia e verifica che protocollo e record del worktree non siano cambiati. Rilevate 46 mutazioni su 46 (lanciate in tre gruppi con gli argomenti dello script: 12, 17, 17): le 12 della review del giro 1 (`M1`…`M12`), 26 sui numeri nuovi o non coperti prima (`N1`…`N26`), 6 sulle costanti 0, 1, 2 delle formule (`C1`…`C6`: `K(K − 1)` di `ŝ_H`, `2Δ_max` di `t_lo` e `t_hi`, `sqrt(K/(K − 1))` di `Δ_max` e di `sd_K`, `(n + 1)/2` del fatto 2) e 2 su `R'_k` (`R1`, `R2`). Esempi:

| Numero cambiato | Posto | Diagnosi dello script | Uscita |
|---|---|---|---|
| `δb`: 1.30·10⁻² → 1.31·10⁻² | §9.4, stime di H-LOC | «`sqrt(2·900)·σ/4096 = 1.30·10⁻²·σ`» assente; censimento | 1 |
| `κ` di `sigma_clip` in SIG-01: 3 → 2.5 | §6, fixture | «`sigma_clip` con `κ = 3`» assente; censimento | 1 |
| errore quadratico medio: +1 % → +2 % | §9.6, stima diretta | «`+1 %`» assente | 1 |
| `V` di R6: 1083/2048 → 1084/2048 | §3.2, tabella | riga di R6 attesa assente; censimento | 1 |
| `ŝ_b`: 0.0136 → 0.0137 | §9.6, stima diretta | «`ŝ_b ≈ sqrt(1.1/(k·K)) = 0.0136`» assente; censimento | 1 |
| tetto di H-LOC: 3·10⁻³ → 4·10⁻³ | §9.4 | «`3·10⁻³`» assente; censimento | 1 |
| `N_NOISE_MIN`: 80000 → 60000 | §1, stop stocastici | «`N_NOISE_MIN = 80000`» assente; censimento | 1 |
| SHA-256 di C-06, un carattere | fonti | SHA-256 citato assente | 1 |
| `K(K − 1)` → `K(K − 2)` in `ŝ_H` | §9.4, test di H-LOC | formula di `ŝ_H` attesa assente | 1 |
| `− 2Δ_max` → `− 1Δ_max` in `t_lo` | §3.2, `Δ_max` | «`− 2Δ_max)²/V`» assente | 1 |
| criterio con `R_k` al posto di `R'_k` | §9.3, criterio | «`+ Σ_k (R'_k + τ_k)`» assente | 1 |
