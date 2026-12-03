<!-- Sezione «Maschere» di ADR-10 (J0 di M3.j). Sostituisce il segnaposto omonimo di docs/contracts/ADR-10-colore-wcs.md dopo il ff di G0b (M3.g) e di K1 (M3.k), punto 67 c di docs/decisions/M3-interfacce.md; nello stesso commit questo file si toglie. -->

## Maschere (sezione di M3.j, J0)

Registro: ADR-10 (piano attivo, tabella degli ADR, riga 2571: «propagare maschere … non confondere alpha e maschera»). Scritta da M3.j in J0 (punto 29); M3.g e M3.k vi rimandano. Regole di dettaglio in [C-11](C-11-maschere.md) e [ADR-03.b](ADR-03-pixel-maschere.md) §b.5, §b.7, §b.12; qui solo la propagazione e le distinzioni, senza ripeterle.

### m.1 Quattro grandezze distinte

| Grandezza | Tipo | Dove viaggia | Contratto |
|---|---|---|---|
| Invalidità | `invalid_mask`, bit per pixel e piano | con l'immagine del nodo padre (ADR-05.a: «la maschera viaggia con l'immagine del nodo padre») | ADR-03.a, ADR-03.b §b.6 |
| Coverage | `coverage_plane`, frazione geometrica | con l'immagine | ADR-03.b §b.5, C-06 |
| Maschera fotografica | `edit_mask`, f32 in `[0, 1]`, un piano | mai dentro `image`: nodo maschera separato, citato dal consumatore con `mask_ref` nell'ingresso `mask` | C-11 |
| Alpha | derivato per l'export | solo nell'export | ADR-03.b §b.12, C-10.b |

Regola: nessuna conversione fra le quattro (T-M3A-TYP-09); l'alpha non si ricava da invalidità, coverage o maschera senza una regola dichiarata in C-10.b.

### m.2 Propagazione

- Regola: invalidità e coverage le scrive ogni operatore per la propria uscita secondo il proprio contratto (il resampling di C-06 le trasforma; la pila di C-07 le combina); nessun operatore le prende da una maschera fotografica.
- Regola: la maschera fotografica entra in un consumatore solo come ingresso nominato `mask`, quindi nella chiave del consumatore: un cambio della maschera rinnova il consumatore e i suoi discendenti, non gli antenati (§7.12 invarianti 1, 2; T-M3J-NODE-01).
- Regola: l'invalidità prevale sulla maschera fotografica: un pixel invalido resta invalido qualunque sia la maschera, uno 0 della maschera non rende invalido un pixel (C-11 §7, §11; T-M3J-APPLY-01).
- Regola: nessun operatore di P0 dopo lo stack cambia la geometria, quindi la maschera si usa sulla griglia dell'immagine con cui è stata costruita, trasformazione `identity`; ogni altra trasformazione è uno stop (`mask.transform_unsupported`, C-11 §8.5). La trasformazione `T_out_to_in` di M3.g non si usa in P0. Un operatore futuro che cambia la geometria dopo lo stack porta nel proprio contratto la trasformazione della maschera.
- Regola: una maschera stellare costruita sulla lista di un light si usa solo con quel light (L12, punto 29).

### m.3 WCS e colore

- Regola: la maschera non ha WCS e non porta keyword WCS; la sua geometria è la griglia dei pixel dell'immagine sorgente, verificata con `check_edit_mask`. Un WCS `valid` dell'immagine non dice nulla della maschera (ADR-10.w).
- Regola: la maschera è un solo piano applicato a tutti i piani (ADR-03.b §b.7); non è un'operazione di colore. Il generatore di luminanza usa la luminanza di C-09 (parte colore di ADR-10) senza ridefinirne i pesi.

### m.4 Lineage

Regola: la lineage di una maschera è la sua catena di nodi nel DAG (C-11 §8.2, `mask_info`); il predicato delle sorgenti condivise di C-11 §11.2 dice se la maschera dipende dagli stessi dati di un'immagine, e un consumatore che lo trova vero dichiara `variance.fixed_weight_approximation`. G-MASK (T-M3J-GMASK-01) verifica trasporto, lineage, riapertura e undo.

### m.5 Test

T-M3J-APPLY-01 (precedenza dell'invalidità, varianza della fusione), T-M3J-GMASK-01 (trasporto e lineage), T-M3A-TYP-09 (tipi distinti).
