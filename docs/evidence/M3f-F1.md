# M3.f, unità F1: protocollo preregistrato dei test statistici della registrazione

Stato: **scritta e corretta dopo il giro 1 della review**, in attesa del giro 2. Solo documento, più lo script dei conti e gli emendamenti di C-05 decisi al punto 109 di `docs/decisions/M3-interfacce.md` (§16 del protocollo).

| Campo | Valore |
|---|---|
| Unità | M3.f / F1 (solo documento, più lo script dei conti) |
| Scopo | Campi, varianti, seed, dimensioni, soglie di conteggio, alternative e potenze dei test S e P di C-05 §9.3; vincoli dei design di `FIX-SYN-WARP-01`; metodo e bilancio delle misure di sviluppo di `U_3`, `U_A`, `ε_h`; regola delle versioni; contenuto dei record |
| ID | C-05 campo 9; ADR-09.b §b.3, §b.4 punto 4; T-M3-ADR09-01 |
| Comando | `python3 -S tools/check_m3f_protocol.py` (uscita 0); `sha256sum docs/evidence/M3f-protocollo.md` |
| Commit | quello che introduce questo record (versione 1) |
| Versioni | non applicabile (documento) |
| Ambiente | non applicabile (documento) |
| Autore e revisore | Autore: agente separato (Opus). Revisore: giro 1 in contesto separato (FAIL, correzioni applicate); giro 2 da `tools/review.sh F1-round2`. Chiusura: coordinatore |

## Protocollo

`docs/evidence/M3f-protocollo.md`, preregistrato prima di ogni misura di sviluppo (F4) e di gate (F8, F9).

| Versione | SHA-256 | Cambio |
|---|---|---|
| 1 | `3170d22daa23d0c5e2fc63766c18383a0a0d7df615cabb1112f0b8cc13ee92dc` | testo di F1 |

Una versione nuova è ammessa senza vincoli solo prima del primo calcolo di una prova di sviluppo o di gate; dopo, solo le versioni di §5.4 del protocollo (FAIL di `U_3` o `U_A`, modifica del prodotto dopo una misura, nuova misura di `ε_h` dopo un cambio di C-05), al più due in tutto (§15 del protocollo). Lo script fallisce se lo SHA-256 della tabella non è quello del file.

## Limiti

- Nessuna misura è stata eseguita: lo script calcola soglie, potenze e vincoli, non chiama il prodotto né genera fixture.
- Il vincolo V4 (`κ₁ ≤ κ_max/2`) dipende dalla costante `ε_EQ` di EQ (DI-M3 punto 99 a), non ancora dichiarata: fino ad allora F2a non genera i design (§4.2 del protocollo).
- Le sette lacune dell'autore sono decise dal coordinatore (punto 109 a…h); gli emendamenti di C-05 §3, §9.1, §9.3 e §14 che ne seguono passano dalla review di F1 insieme al protocollo.
