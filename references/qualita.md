# Diagnosi e verifica

## Protocollo prima di decidere

1. Definisci cosa migliorare e cosa preservare. Valuta una base senza correzione, una moderata e, solo se utile, una più spinta. Fissa campo, scala, esposizione visiva e campioni. Se cambi più fattori, non attribuire il risultato a uno solo.
2. Includi almeno due campioni di fondo pulito quando disponibili, una struttura debole, una ad alto contrasto, una stella forte, un gruppo di stelle piccole e un bordo. Per pianeti usa cielo, lembo e superficie. Per Luna pieno campo usa mare uniforme, cratere, terminatore e zona chiara. Registra coordinate e orientamento. Visualizza al 100%, a campo intero e con fondo temporaneamente sollevato. Usa copie con stessa curva per confrontare. Quando confronti Drizzle e nativo riduci solo la versione maggiore su copia diagnostica e verifica anche i nativi al 100%.
3. Controlla linearità e saturazione sul master e dopo ogni operazione. Conta per canale pixel al limite e aree piatte, quantili delle code, min/max, NaN, Inf e valori negativi. Non tagliare negativi validi nei lineari. Non confondere assenza di 0 e 1 nell'output con assenza di saturazione in ripresa. Per colore confronta mediane RGB, dispersione robusta, campioni stellari non saturi e segnale delle emissioni.
4. Con compare.py usa FITS omologhi già allineati e normalizzati. MAD1 è 1,4826 volte la deviazione assoluta mediana del residuo da una gaussiana sigma 1. Misura grana fine solo in zona priva di strutture. std3-12 è la deviazione standard della differenza tra sfocature sigma 3 e 12, sensibile sia al contrasto che al rumore. Entrambe dipendono da scala e stretch. Non sono SNR assoluto, risoluzione o prova di autenticità. Non sommare metriche in un voto arbitrario. Se la differenza può dipendere dagli estremi della ROI, spostala e ripeti. Confronta anche profili, FWHM, eccentricità e aloni su stelle isolate non sature, a stessa scala angolare e preferibilmente sul lineare.
5. Con abbastanza pose separa gruppi indipendenti, ad esempio dispari e pari per seeing, primo e ultimo tratto per deriva. Allinea e normalizza prima di confrontare. Un dettaglio convincente deve comparire allo stesso posto, segno e scala nel segnale originale o nei gruppi, senza dipendere da un unico filtro. Per due medie equivalenti a rumore indipendente, la semidifferenza stima il rumore della media totale. Con pesi diversi, rotazione, evoluzione o difetti fissi non usare questa scorciatoia. Con solo uno stack dichiara il limite.
6. Accetta la variante che conserva i vincoli prioritari dell'utente. Se la grana peggiora, torna all'ultimo buon passaggio. Per modifiche locali confronta la differenza fuori dalla maschera completa compresa sfumatura. Riporta quale area hai misurato e come. Se non c'è un miglioramento dichiaralo, non fabbricare una revisione cosmetica.

## Sintomi e azioni

| Sintomo | Verifica e prova |
|---|---|
| Fondo a macchie dopo stretch | Confronta lineare, modello del gradiente, starless prima e dopo NoiseX e immagine stirata. Distingui rumore cromatico, rumore correlato, residui di flat e nubi reali. Confronta meno denoise e nessun denoise a identica curva. |
| Nebulosa levigata | Verifica il contributo rimosso. Se contiene filamenti coerenti riduci intensità, preserva la luminanza locale e attenua solo crominanza incerta. Evita blur globale e recupero tramite texture sintetica. |
| Dettaglio nuovo dopo deconvoluzione | Controlla PSF, supporto sul master, doppio bordo e stelle deboli. Confronta zero intervento e iterazioni ridotte. Scarta dettagli instabili. |
| Stelle verdi o viola | Controlla ordine RGB, CFA, allineamento e clipping per canale prima di correggere i soli aloni. Non neutralizzare tutta la nebulosa. |
| Stelle cancellate o aloni larghi | Ispeziona differenza lineare sharp meno neb, residui negativi e profili fino alle stelle vicine. Evita sottrazione di grandi dischi uniformi e ricostruzioni inventate. Proteggi strutture diffuse reali. |
| Nucleo bianco | Verifica separatamente sorgente, BlurX, stretch e ricomposizione. Riparti prima del primo clipping. Se saturo in ripresa segnala il limite. |
| Starless con buchi o stelle residue | Confronta su master e separazione alternativa. Trasferisci solo il contributo stellare misurato. Se è richiesta fedeltà senza ricostruzioni evita riempimenti arbitrari, dichiara la stima implicita nella separazione e ogni ulteriore interpolazione. |
| Mosaico, banda, angoli scuri | Controlla copertura, normalization, rotazione, vignettatura, bordi e salto di sessione. Non colmare zone prive di dati per presentarle come misurate. |

## Risultato e audit

Annota sorgenti, checksum, tempi, strumento, versioni, modelli ML reali e parametri, frame e scarti, durata effettiva, ROI, crop, trasformazioni, risultati, difetti e limiti. Conserva ricette e maschere necessarie fuori dalla cache. Per astrometria o fotometria restituisci separatamente i dati calibrati lineari, mai misure scientifiche da starless, immagini AI o stretch estetici. Prima di pulire applica le regole del progetto, controlla processi, destinazioni e collegamenti. Non cancellare cache di altre sessioni.

[Principi segnale e rumore](https://siril.org/tutorials/signal-to-noise/) · [Deconvoluzione](https://siril.readthedocs.io/en/stable/processing/deconvolution.html) · [NoiseXTerminator, manuale PixInsight per i concetti](https://www.rc-astro.com/noisexterminator-2-ai3-user-manual-pixinsight/)
