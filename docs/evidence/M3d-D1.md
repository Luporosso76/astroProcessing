# M3.d, unità D1: protocollo preregistrato del debayer

Stato: **chiusa**. Solo documento. Review `M3d-D1` giro 1 FAIL (4 MED, 14 LOW), giro 2 PASS con 3 LOW, corretti prima del commit.

| Campo | Valore |
|---|---|
| Unità | M3.d / D1 (solo documento, più lo script dei conti) |
| Scopo | Metriche, riferimenti e margini delle soglie P; seed e parametri delle fixture di sviluppo (D3) e del gate (D9), disgiunti; classi E con la regola I; bound della verità della scena; tolleranze del confronto fra metrica del prodotto e metrica dell'oracle; regola di scelta fra `K-BIL`, `K-FS3`, `K-FS11`; definizione e procedura di `M_BIL` |
| ID | C-03 campo 9; ADR-09.b §b.3, §b.4; T-M3-ADR09-01 |
| Comando | `python3 -S tools/check_m3d_protocol.py` (uscita 0); `sha256sum docs/evidence/M3d-protocollo.md` |
| Commit | quello che introduce questo record (versione 1) |
| Versioni | non applicabile (documento) |
| Ambiente | non applicabile (documento) |
| Autore e revisore | Autore: agente separato (Opus). Revisore: Claude Opus in contesto separato dall'autore (Argon senza quota). Chiusura: coordinatore |

## Protocollo

`docs/evidence/M3d-protocollo.md`, preregistrato prima di ogni calcolo di una metrica di un candidato.

| Versione | SHA-256 | Cambio |
|---|---|---|
| 1 | `4b4b373e8c5da29079cead7a8c3d75643d41d836d66ec1ae8e76d2018cfd5a1c` | testo di D1 |

Una versione nuova è ammessa solo prima del primo calcolo di una metrica di un qualunque candidato su qualunque realizzazione, `M_BIL` compreso (§15 del protocollo). Il numero di `M_BIL` lo registra D3 come primo passo, in forma esatta, con lo SHA-256 dello strumento e della verità (`docs/decisions/M3-interfacce.md`, punto 82).

## Limiti

- Per i gradini `S_a` e `S_c2` di `st` la separazione fra sviluppo e gate è solo di seed: la posizione del bordo equivale a un cambio della fase CFA, che ha un insieme finito di valori (dichiarato in §3.8 con il motivo per cui non inficia la scelta: i candidati sono tabelle fisse senza parametri tarabili).
- Nessuna misura è stata eseguita: lo script non calcola risposte dei candidati.
- Ambiguità di C-03 reali ma non bloccanti, elencate nel rapporto dell'unità: le prendono D2a, D2b e D3 secondo l'elenco dei paragrafi scritto in `plans/M3d.md`.

## Review

- Giro 1 FAIL: `.omc/artifacts/ask/review-M3d-D1-round1-claude-20261111.md`.
- Giro 2 PASS: `.omc/artifacts/ask/review-M3d-D1-round2-claude-20261111.md`.

## Blocco generato

Assente. Hash dei file, conteggi dei junit ed esito di `trace.py check` li scrive `tools/evidence.py` al run completo del gate di M3.d.
