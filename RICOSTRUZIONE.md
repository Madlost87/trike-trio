# Trike · revisione 02

Aprire [trike_foto_02.blend](trike_foto_02.blend). Il file è autonomo.
Per vedere il profilo originale sovrapposto, attivare l'occhio della raccolta
`08  Confronto · trikefinal in filo` nell'Outliner. La raccolta è esclusa dai render.

[Prospettiva](trike_foto_02.png) · [Lato destro](trike_foto_02_lato.png) · [Retro](trike_foto_02_retro.png) · [Dall'alto](trike_foto_02_alto.png) · [Attacco del mono](trike_foto_02_mono.png)

### Seduta e fibra di carbonio

[Scocca della seduta](trike_foto_02_seduta.png) · [Guscio dello schienale](trike_foto_02_schienale.png) · [Cassettina](trike_foto_02_carbonio.png)

La scocca della seduta risale sui due lati e dietro il cuscino. I fianchi
si abbassano gradualmente verso le gambe. Il cuscino resta esposto sopra
e davanti. Altezza e andamento del bordo sono stimati. L'imbottitura di
seduta e schienale conserva la finitura opaca.

I due gusci e i sei pannelli della cassettina condividono il materiale
`Fibra di carbonio · saia 2×2 lucida`. Lo strato trasparente riflette la luce
sopra la trama scura. La texture è incorporata nel file. Per vederla nella
vista 3D usare `Z` → `Anteprima materiale`.

L'intreccio 2×2 e i fasci larghi 2,8 mm sono una stima visiva. Per cambiare
la scala su tutte le parti, selezionare un guscio e modificare il nodo
`Larghezza fascio (mm)` nello Shader Editor. La rugosità del trasparente
si regola con `Coat Roughness` nel nodo Principled BSDF. Il valore iniziale
è 0,115. Aumentarlo per attenuare i riflessi.

### Foto 04 · avantreno e vano della centralina

[Tre quarti dalla foto](trike_foto_02_foto04.png) · [Attacchi anteriori](trike_foto_02_avantreno.png) · [Vano aperto](trike_foto_02_vano.png)

La foto mostra i braccetti neri fissati ai profili bianchi. La struttura
anteriore è aperta, con due profili longitudinali per livello, staffe laterali
e un rinforzo diagonale. La piastra nera è stata rimossa. L'ingombro pieno
`Cube.041` del file originale resta soltanto nel confronto in filo.

La cassettina poggia su due traverse sopra i profili superiori. La parete
posteriore segue la discesa del telaio di `Cube.033`. Per vedere l'interno,
espandere `06  Vano centralina` nell'Outliner e disattivare l'occhio della
sottoraccolta `Coperchio · nascondi per vedere la centralina`. Il coperchio
comprende il pannello superiore e quello frontale inclinato.

Le stime dalla prospettiva della foto danno circa 252 mm di larghezza,
139 mm di profondità alla base e 84 mm di altezza. Anche sezioni dei
profili, attacchi e divisione del coperchio sono
indicativi. La centralina e i fili rappresentano gli ingombri interni.
La foto 04 servirà anche per rivedere sedile, schienale, dischi e pinze.

### Configurazione attuale

- Il trike non usa più la vasca sottosedile. Sono esclusi anche i due blocchi
  al suo interno, interpretati come parte del gruppo (`Cube.042`, `Cube.045`,
  `Cube.050`). Gli appoggi del sedile restano sul telaio.
- Sterzo, tiranti, manubrio e comandi sono rinviati. Le sospensioni sono statiche.
- L'ammortizzatore posteriore è fissato in alto al montante del telaio
  (`Cube.032`) sotto lo schienale, in basso al ponte del forcellone.
  Le due staffe superiori sono figlie di `Montante posteriore` in Blender.
  La piastra dello schienale (`Cube.048`) è indipendente dall'attacco del mono.
  La forma delle staffe e la posizione precisa del perno sono stimate.
  Il montante termina subito sopra le staffe. Il manicotto scorrevole superiore
  (`Cube.034`) e il suo raccordo sono stati rimossi. Rimangono il manicotto
  inferiore dello schienale e quello della seduta.
- Telaio, piastre, manicotti e forcellone derivano da `trikefinal` in
  [HTRIKENUOVO2.blend](HTRIKENUOVO2.blend). Gli oggetti importati indicano il
  nome originale nella proprietà `Origine`. L'origine della revisione è a
  terra sotto il mozzo posteriore, con gli stessi assi della revisione 01.
- I triangoli anteriori provengono da `totaltrike` e sono adattati ai mozzi
  e agli attacchi bianchi della foto 04. Ammortizzatori, raccordi, profilo delle imbottiture, mozzi e finiture
  sono ricostruzioni visive. Le piastre rialzate posteriori coprono i 15 mm
  tra il bordo superiore dei bracci e l'asse della ruota nel file.

### Quote ricavate dalla scena

Le quote descrivono il modello Blender. Le sole dimensioni confermate sul mezzo
sono i formati nominali 20″ anteriori e 24″ fat posteriore.

| Grandezza | Revisione 02 | Riferimento |
|---|---:|---|
| Passo | 1.251,7 mm | Distanza in X tra i centri delle gomme |
| Carreggiata | 833,6 mm | Distanza in Y fra le gomme anteriori, da centro a centro |
| Gomme anteriori, diametro esterno × larghezza | 508 × 70 mm | `Torus.001`, `Torus.002` |
| Gomma posteriore, diametro esterno × larghezza | 730 × 120 mm | `Torus` |
| Seduta, base e lato superiore sull'orizzontale | 30,1° e 33,8° | Estremi del profilo di `Cube.043` |
| Schienale dalla verticale | 43,1° | Asse della piastra `Cube.048` |

I cerchi e i mozzi sono centrati sui rispettivi pneumatici. Nel sorgente i
cerchi anteriori sono spostati verso l'esterno di circa 21 mm. Si conserva
il piccolo disassamento delle gomme anteriori, con Y a −420 e +413,6 mm.
Una foto dell'attacco della ruota posteriore e una frontale delle sospensioni
aiuterebbero a verificare le parti stimate.

### Rigenerare la revisione 02

Eseguire da questa cartella con Blender 5.2 e il file sorgente presente.
Lo script usa `trike_parts.py`, condiviso con la revisione 01, e
`carbonio.py`, che genera la texture e il materiale con Blender e NumPy.

```sh
blender -b --factory-startup --disable-autoexec -P build_foto_02.py
```

Il comando riscrive il modello 02 e le undici anteprime. Aggiungere
`-- --bozza` per ottenere solo le anteprime ridotte oppure `-- --solo-blend`
per salvare solo il modello. Conservare eventuali modifiche manuali in una copia.

## Archivio · revisione fotografica 01

Aprire [trike_foto_01.blend](trike_foto_01.blend). Il modello di partenza
rimane in [trike_blockout.blend](trike_blockout.blend).

[Prospettiva](trike_foto_01.png) · [Lato destro](trike_foto_01_lato.png) · [Retro](trike_foto_01_retro.png)

### Riferimenti della revisione 01

Il proprietario conferma due anteriori da 20″ e una posteriore da 24″ fat.
Sono formati nominali. Le quote metriche sono stime per il modello visivo.

| Foto | Dettagli ripresi | Limiti |
|---|---|---|
| 01 · Da dietro | Schienale svasato, manubrio rialzato, portatelefono a sinistra, bracci anteriori | Il primo piano ingrandisce la gomma posteriore |
| 02 · Lato destro | Forcellone bianco scatolato, seduta inclinata, ammortizzatore posteriore nero, molle anteriori rosse | Il telaio è appoggiato su un secchio e la ruota dietro è sollevata |
| 03 · Mozzo posteriore | Corpo nero, flangia con viti, raggi scuri, forcellino bianco | Il lato opposto del mozzo è parzialmente coperto |

| Quota provvisoria | Stima |
|---|---:|
| Passo | 115 cm |
| Carreggiata anteriore fra i centri delle gomme | 84 cm |
| Gomme anteriori, diametro esterno × larghezza | 51 × 5,4 cm |
| Gomma posteriore, diametro esterno × larghezza | 70 × 10,5 cm |
| Seduta rispetto all'orizzontale | 39° |
| Schienale rispetto alla verticale | 35° |

L'origine è a terra sotto il mozzo posteriore. X punta in avanti, Y a
sinistra e Z in alto. Le camere ortografiche mostrano il mezzo a terra.
Attacchi nascosti, culla anteriore, cablaggi, numero di raggi e tassellatura
sono indicativi. La pedaliera del primo modello non è visibile nelle tre foto
e rimane solo nel file originale. Sterzo e sospensioni sono statici.

### Prossimo confronto

Un profilo completo con le tre gomme a terra aiuta a stimare passo e assetto.
Una vista frontale all'altezza dei mozzi chiarisce carreggiata e attacchi.
Per la scala sono utili le sigle complete sulle spalle degli pneumatici
o una misura diretta tra i mozzi anteriori.

### Rigenerazione della revisione 01

Da questa cartella con Blender 5.2 eseguire `blender -b --factory-startup -P build_foto.py`.
Il comando rigenera il file e i tre PNG della revisione 01. Salvare le eventuali
modifiche manuali con un altro nome. Aggiungere `-- --bozza` per produrre
solo anteprime a bassa risoluzione con prefisso `bozza`.
