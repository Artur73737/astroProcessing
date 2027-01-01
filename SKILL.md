---
name: astro-processing
description: "Elabora e confronta astrofoto deep sky, Seestar, planetarie, lunari e solari da FITS, SER, video o stack. Usa per calibrazione, Siril CLI, Drizzle, AutoStakkert, WinJUPOS, PixInsight, RC-Astro XTerminator, colore, HDR, rumore, dettagli e consegna FITS o PNG16."
---

# Elaborazione astronomica

Rispondi in italiano. Individua archivio e sorgente esatti in ~/Desktop/astrophoto o nel percorso indicato. Leggi AGENTS.md, README.md, sezione pertinente di work.md e istruzioni del soggetto prima di scrivere. Seestar/M42 e un altro M42 non sono intercambiabili. Distingui una domanda da una richiesta di elaborazione. Le preferenze esplicite della sessione prevalgono sui predefiniti. Non trasformare una prova precedente in regola universale.

## Scegli il percorso

- Per qualsiasi lavoro pratico leggi [strumenti e controlli](references/operazioni.md). Verifica installazioni e versioni effettive.
- Per cielo profondo, Seestar, mosaici, comete, HDR e colore leggi [deep sky](references/deepsky.md).
- Per SER, AVI, Luna, pianeti e Sole leggi [alta risoluzione](references/planetario.md). Il formato FITS da solo non identifica un soggetto deep sky.
- Per rumore, dominanti, aloni, dettagli, confronto e consegna leggi [diagnosi e verifica](references/qualita.md).
- Se manca un'informazione controlla prima file, log, ricette e manuali collegati. Non dichiarare eseguito un passaggio suggerito o una funzione di cui hai solo trovato il nome.

## Prima di partire

1. Distingui originali, master, immagini già stirate e anteprime. Controlla manifest SHA-256, spazio, header e registri. Non dedurre linearità dal formato. Un FITS RGB con STACKCNT può essere uno stack completo anche se IMAGETYP è Light e resta BAYERPAT. Se ci sono solo un singolo light e nessuno stack richiedi la sequenza. Non rigenerare un master esistente salvo nuova integrazione richiesta.
2. Mantieni originali e manifest. Segnala differenze, cerca una copia verificata. Se la sorgente incerta è indispensabile fermati su quel ramo. Non modificare la provenienza per far tornare gli hash. Usa raw/ per gli originali, oppure riferimenti relativi alle librerie esistenti, temp/vN/ per cache, log e prove, script/vN/ per ricette effettive, out/vN/ per risultati. Riserva la prima versione libera senza riutilizzare directory occupate. Imposta TEMP e TMP per il solo processo. Mai pulire senza OK esplicito a lavoro finito.
3. Per revisione locale parti dalla versione indicata, proteggi il resto e misura differenze fuori maschera. Per una nuova resa torna al lineare. Per un'esportazione già approvata usa esattamente i FITS scelti. Non rifare lo stretch.
4. Mantieni out/catalog_linear_raw_stack.fits lineare. Se già occupato da un altro ramo, conserva il nuovo in out/<ramo>/catalog_linear_raw_stack.fits. Usa float32 nei passaggi. Per HD e Full HD applica Drizzle 2× durante la registrazione come da progetto, salvo richiesta nativa o impossibilità documentata. Non ingrandire uno stack già fatto. Confronta il beneficio a parità di scala. Distingui ritaglio da variazione di campionamento.
5. Prepara una base di controllo a bassa elaborazione. Per scelte dubbie confronta varianti sulla stessa zona cambiando un fattore alla volta. Un guadagno di contrasto non dimostra nuova risoluzione. Non introdurre strutture generative. Dichiara stime, interpolazioni, fusioni e limiti. Se il segnale non consente di migliorare, conserva la versione migliore e spiega il vincolo.

## Consegna

Per campi stellari produci la coppia RGB FITS float32 normalizzata, stessa geometria e nebulosità, suffissi _con_stelle.fits e _senza_stelle.fits. Per corpi isolati segui il prodotto richiesto e la convenzione locale, non rimuovere satelliti né creare un falso starless. Se il progetto impone due varianti e manca un campo stellare, chiarisci la seconda variante prima della consegna. Mantieni il colore di una sorgente a colori. Nessuna colorizzazione di dati mono senza richiesta.

Riapri i FITS in Siril in visualizzazione lineare, controlla il risultato numericamente e al 100%. JPEG temporanei per anteprime. Solo dopo approvazione esplicita esporta i PNG 16 bit per canale, compressione 0, e verifica i pixel. Conserva FITS e revisioni. Aggiorna work.md, README.md e out.sha256 con voci relative aggiuntive, senza sostituire le precedenti. Riporta link diretti ai prodotti, scelte, limiti e cosa è stato realmente verificato.
