# Operazioni su Windows

## Percorsi

Imposta $skill sulla cartella contenente SKILL.md, $oggetto sulla radice assoluta del solo progetto, $versione sul nome effettivo. Non assumere che CWD sia corretto. Controlla disco, diritti, junction e percorsi sia di input sia di output. La copia installata può essere una junction. Non duplicare gli script sulla destinazione reale. Prima di lanciare una vecchia ricetta cerca percorsi assoluti, ../, cd, overwrite e nomi di sessione.

~~~powershell
$py = "$env:LOCALAPPDATA\siril\venv\Scripts\python.exe"
$siril = (Get-Command siril-cli.exe -ErrorAction SilentlyContinue).Source
if (!$siril) { $siril = 'C:\Program Files\Siril\bin\siril-cli.exe' }
& $siril --version
& $py "$skill/scripts/inventory.py" "$sorgente" --sha256
~~~

inventory.py legge header FITS e SER senza modifiche. Directory ricorsiva o più file espliciti, una riga JSON per file. Usa --sha256 su sorgenti e copie, confronta con i manifest esistenti, registra l'inventario nel log. Non basta leggere l'header per certificare i dati. Per SER non confondere profondità container e bit utili. Se un file fallisce l'uscita è diversa da zero. Per TIFF, XISF, filmati e RAW usa lettori adeguati, conserva CFA, WCS e precisione su copia. Evita conversioni JPEG intermedie.

Per una nuova lavorazione usa questa sequenza. Non riservare una nuova cartella per il solo export. Se serve solo leggere dati non creare revisioni.

~~~powershell
$out = & $py "$skill/scripts/pair.py" new "$oggetto"
if ($LASTEXITCODE) { throw 'Versione non riservata' }
$versione = Split-Path -Leaf $out
$work = (Resolve-Path "$oggetto/temp/$versione").Path
$recipe = (Resolve-Path "$oggetto/script/$versione").Path
$env:TEMP = $work
$env:TMP = $work
~~~

## Siril e RC-Astro

Scrivi una .ssf con requires compatibile e set32bits. Controlla help locale per link, convert, calibrate, register, seqapplyreg, stack, plate solving e colore. Nella CLI 1.4 locale la traccia per CFA è link in cartella isolata con soli light, calibrate con dark e flat compatibili e opzione CFA, register in due passaggi, valutazione della .seq, seqapplyreg con eventuale Drizzle e stack. Sul ramo nativo demosaicizza una volta. Controlla versione, percorsi e nomi generati prima della fase successiva. Non copiare comandi dalla build di sviluppo senza verifica. Un codice zero non sostituisce la verifica dei file. Non chiedere a Siril di applicare XTerminator internamente.

Esempio per cielo profondo con ricetta prepare.ssf già preparata e verificata che produce linear.fit nella directory di lavoro. Per master preesistente limita la preparazione alla copia. Esegui gli EXE direttamente da PowerShell, mai da Python. Sostituisci i parametri solo dopo controllo di --help e disponibilità. Il blocco è una traccia a stadi, esegui le verifiche di ogni stadio prima di proseguire.

~~~powershell
$rc = (Get-Command rc-astro.exe -CommandType Application -ErrorAction Stop).Source
Push-Location -LiteralPath $work
try {
    & $siril -d $work -s "$recipe/prepare.ssf" *> prepare.log
    if ($LASTEXITCODE -or !(Test-Path linear.fit)) { throw 'Verifica prepare.log' }
    & $rc --json *> models.json
    if ($LASTEXITCODE) { throw 'Inventario RC-Astro fallito' }
    Get-Content models.json
} finally { Pop-Location }
~~~

Controlla modelli e file prima di eseguire il blocco seguente. Valori ML già usati su questo PC, non garanzia delle versioni più recenti. Se manca un modello documenta l'assenza. Non sostituirlo in silenzio.

~~~powershell
Push-Location -LiteralPath $work
try {
    foreach ($job in 'bxt linear.fit sharp.fits 5','sxt sharp.fits neb.fits 11','nxt neb.fits clean.fits 3.1') {
        $key,$src,$dst,$ml = $job.Split(' ')
        if (!(Test-Path $src) -or (Test-Path $dst)) { throw "Controlla input/output $key" }
        & $rc $key $src -o $dst --ml-version $ml *> "$key.log"
        if ($LASTEXITCODE -or !(Test-Path $dst)) { throw "Controlla $key.log" }
        Select-String -Path "$key.log" -Pattern 'ML version|successfully'
    }
} finally { Pop-Location }
~~~

Controlla probabile clipping confrontando prima e dopo. Prova separatamente --sn e --ss per BlurX e --dn per NoiseX se disponibili. Evita due deconvoluzioni. Per campi stellari conserva sharp e neb nella stessa scala e spazio. Sottrai in float lineare prima del denoise. Controlla residui negativi e perdita di stelle. Ricomponi in lineare prima di un singolo stretch, oppure stira separatamente stelle e nebulosa e usa una fusione controllata, per esempio screen con canali normalizzati. Screen è estetico e non conserva il flusso. Non ripassare lo stretch sulla coppia. Se NoiseX peggiora i dettagli prova una base senza e annota l'eccezione. Mantieni sempre il controllo classico.

## Verifiche e prodotti

~~~powershell
& $py "$skill/scripts/compare.py" "$prima" "$dopo" --roi cielo=700,100,200,150 --roi nucleo=560,1170,200,150
& $py "$skill/scripts/pair.py" check "$out"
~~~

Coordinate illustrative per M42, in pixel da sinistra e dall'alto con indice iniziale zero. Adattale dopo ispezione. compare.py accetta mono o RGB float in [0,1] con ROWORDER, oppure --order TOP-DOWN o BOTTOM-UP se mancante e verificato. Non effettua registrazione. Evita percentuali quando il denominatore è prossimo a zero. pair.py in modalità standard gestisce le coppie RGB, verifica nome, forma, ordine e range, non il reale allineamento. Se ROWORDER manca assume BOTTOM-UP secondo la convenzione storica. Controlla sempre confrontando una stella asimmetrica o un riferimento. Esplicita ROWORDER nei derivati.

Solo a conferma esplicita, anche un «vai» riferito inequivocabilmente alla proposta di esportare la versione appena mostrata, lancia export. Per i soli controlli su PNG esistenti usa verify senza esportare.

~~~powershell
& $py "$skill/scripts/pair.py" export "$out" --approved
if ($LASTEXITCODE) { throw 'Esportazione fallita' }
& $py "$skill/scripts/pair.py" verify "$out"
~~~

Verifica RGB16, CRC dei chunk, blocchi DEFLATE senza compressione e pixel arrotondati da FITS. Non sovrascrivere file diversi, identifica prima la causa. Salva SHA-256 mancanti solo dopo verifica, con percorsi relativi. Per un prodotto planetario o lunare singolo usa pair.py con --single e il percorso del singolo FITS float32 normalizzato in out/vN. Accetta mono e RGB. Se ROWORDER manca, indica --order soltanto dopo aver controllato il verso originale. Non usare questa opzione per saltare la consegna della coppia deep sky.

~~~powershell
& $py "$skill/scripts/pair.py" check "$fitsPlanetario" --single
# Solo dopo approvazione
& $py "$skill/scripts/pair.py" export "$fitsPlanetario" --single --approved
& $py "$skill/scripts/pair.py" verify "$fitsPlanetario" --single
~~~

## Scelta strumenti

Siril CLI per la pipeline ripetibile. PixInsight per progetti PI e controlli manuali autorizzati. AutoStakkert 4 e PIPP rilevati sul PC in Desktop/AutoStakkert_4.0.13_x64 e Program Files/PIPP, ricontrolla prima dell'uso. AstroSurface, RegiStax, WinJUPOS, GraXpert e altri strumenti sono opzioni da verificare. Non attribuire a una GUI un'automazione non documentata. Non caricare riprese su servizi remoti per impostazione predefinita. Se un controllo resta manuale distinguilo da un test eseguito.

[Siril](https://siril.readthedocs.io/en/stable/) · [RC-Astro standalone](https://www.rc-astro.com/stand-alone-rc-astro-tools/) · [BlurXTerminator](https://www.rc-astro.com/software/bxt/)

