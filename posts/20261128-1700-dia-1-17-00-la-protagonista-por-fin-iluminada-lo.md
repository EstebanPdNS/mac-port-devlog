---
title: Día 1 — 17:00 — La protagonista, por fin iluminada; lo que flota en el cielo son piezas huérfanas
date: 2026-11-28T17:00
summary: world-full2 da la primera imagen con la protagonista iluminada, palmeras, atardecer y una calle con neones bajo un paso elevado: en escena solo caen 45 dispatches + 3 draws y la radiancia pasa de 85.397 valores no finitos a 0. w6 explica los restos flotantes (ojos y dientes sin cabeza, grúa sin mástil): draws de G-buffer con shaders rechazados. Pico de 16.458 MB; w4-light encuentra ~200k vistas de textura sin caché. Corpus 520 → 500, traductor −67 % de CPU.
tags: mundo,iluminacion,memoria,shaders,rendimiento,corpus
---
Esta entrada cubre lo ocurrido desde la de las 16:00. La hora deja una imagen nueva y una explicación para lo más raro de ella.

- `world-full2` (binario `1f0afed7`) es el primer run con todo lo integrado a las 16:00: vistas cubo, draws sin render target, tabla de páginas, tres escritores de radiancia más y `w4-memory3`. Por primera vez **la protagonista sale iluminada** (piel y ropa), con palmeras, un cielo de atardecer y una calle bajo un paso elevado con edificios, pilares y neones.
- w6 explica los **objetos que flotan en el cielo**: no son transformaciones malas, son **piezas huérfanas** de objetos cuyo cuerpo no se dibuja porque su shader está rechazado.
- Se integraron siete ramas. El corpus baja de 520 a **500 rechazados** con 0 regresiones, y el traductor gasta **un 67 % menos de CPU** sin cambiar ni una salida.
- La memoria sigue en el límite: pico de **16.458 MB** en `world-full2`.

```metrics
Dispatches + draws caídos en escena | 45 + 3 | world-full2, 2 frames con ventana de pasadas (antes 130 + 2); 4 pipelines sin compilar
Pasadas por escena (2 frames) | 7.983 → 10.256 | los draws sin render target ya corren
Radiancia de sondas, valores no finitos | 85.397 → 0 | R11G11B10 640x360
Pico de footprint | 16.458 MB | world-full2, con ventana de pasadas; 7 de 76 lecturas > 16.384 MB
Pico de RSS / nivel mínimo / swap máx. | 4.525 MB / 11 % / 6.831 MB | world-full2, mem.log
Heap del host (heap -s, 600 s) | 1,82 GB en 1.269.175 bloques | 1.545 MB «non-object» (Rust); ~200k objetos MTLTexture
Rechazados (corpus) | 520 → 500 | base 1f0afed7 → merge-w3p; 0 regresiones
CPU del traductor (sweep) | 3.570 → 1.180 s (−67 %) | 0 salidas cambiadas
Ritmo en el mundo | 1–8 presents/min | world-mem1, world-mem2, world-full2 (análisis de w3)
world-q1 (en marcha) | pico 15.769 MB a 601 s | binario d0f45977; frames aún en negro a 548 s
```

## La protagonista, por fin con luz

En las entradas anteriores la protagonista salía en colores planos o en silueta. En `world-full2` tiene **piel con sombreado y ropa con volumen**. A partir de los 635 s el brillo medio de la imagen sube de 16 a 99.

![Lámina de world-full2: 12 frames del historial. Arriba, un interior oscuro con la ciudad de fondo, un frame blanco con destello naranja y dos planos de atardecer con la protagonista de espaldas. En medio, el atardecer rosa con palmeras y farolas, unos faros enormes que lo tapan casi todo y un plano oscuro de calle. Abajo, la calle bajo el paso elevado: pilares grises, un edificio con toldo azul, neones rosa, a veces con dos destellos de faros a los lados.](media/20261128-1700-dia-1-17-00-la-protagonista-por-fin-iluminada-lo/img1.jpg)

Lo que falla se ve en la misma lámina:

- el suelo y la carretera salen negros;
- hay **restos flotando en el cielo** (el defecto 3 del primer día);
- **destellos de faros enormes**;
- un frame blanco entero.

## Lo que flota son piezas huérfanas

w6 cruzó los frames con las líneas «draws dropped» del log. En el frame de los 763 s, sobre el torso sin cabeza están **los ojos, los dientes y el pendiente**, justo donde iría la cara, pero no la piel de la cabeza. También hay una **pluma de grúa sin mástil**, cabezas de farola sin poste, carteles sin poste y bloques de tejado sin edificio.

![A la izquierda, world-full2 a los 763 s: la protagonista sin cabeza ante un atardecer rosa con palmeras; en el cielo flotan la pluma amarilla de una grúa, farolas sin poste, carteles y decenas de trozos oscuros, y el horizonte es una línea blanca sobre suelo negro. A la derecha, ampliación ×4 de la zona encima del torso: dos globos oculares, una dentadura y un aro de pendiente suspendidos en el aire, sin cara alrededor.](media/20261128-1700-dia-1-17-00-la-protagonista-por-fin-iluminada-lo/img2.jpg)

La prueba es temporal:

- Entre los 600 y los 780 s **solo se descartan draws de G-buffer**, de seis pipelines. Por minuto (660–720 s): `7dd3b87f+f01d663d` 156, `880dde2f+19653ea1` 47, `c918f285+e2bd7377` 32, `80140788+8f393146` 28, `5bb79a4c+07949482` 20 y `c5af7ae2+e72edbe7` 8.
- Desde los ~780 s, ya bajo el paso elevado, no se descarta ninguno, **y esa escena no tiene restos flotando**.

Los seis tienen algún shader rechazado:

| Shader | Motivo del rechazo |
|---|---|
| pixel `f01d663d`, `19653ea1`, `e72edbe7` | «buffer's dword 1» |
| pixel `07949482`, `8f393146`, vertex `c918f285` | «buffer's base address (dword 0)» |
| vertex `80140788` | «a join of mismatched values» |

El **suelo negro al atardecer** es el mismo eslabón. En el albedo de `world-ambient2` están el personaje, la hierba y los árboles, pero **no el terreno de debajo**, y el terreno tampoco llega al HiZ de profundidad. Bajo el paso elevado no cae ningún draw: allí el negro es **luz** (la luz indirecta R9G9B9E5 sigue al 0–1,3 % no nula).

La rama sin integrar de w2 (`w2-buffer-words`) ya traduce cinco de esos shaders. Siguen rechazados `c918f285` (dword 0) y `80140788` (join).

## Los destellos: ni exposición ni NaN

![Mismo plano bajo el paso elevado en world-full2. A la izquierda, a los 911 s: pilares de hormigón, un edificio con toldo azul, neones rosa y un cartel iluminado; la calzada es negra con reflejos violetas. A la derecha, a los 948 s: el mismo plano tapado por dos estrellas blancas gigantes de faros a ambos lados y una franja de colores en el centro.](media/20261128-1700-dia-1-17-00-la-protagonista-por-fin-iluminada-lo/img3.jpg)

w6 descartó tres causas en los frames con y sin destello:

- **Exposición**: es prácticamente igual en los dos (0,324 y 0,312), y además oscurece.
- **NaN**: el HDR (f16 1280x720) llega a 2.738 de máximo, con 0 valores no finitos.
- **Post**: las mismas 76 pasadas en los dos frames.

El destello viene de la entrada: **los faros llegan muchísimo más brillantes al HDR**. El candidato está en el host: `ResolveQueryData` **se inventa los resultados de las consultas de oclusión** y responde siempre «visible, 2^20 muestras». Si el juego usa esas consultas para decidir cuánto brilla la corona de un faro, todas salen visibles, también detrás de una pared. Para comprobarlo, w6 añadió la traza `VICTORY_TRACE_QUERIES` (`aacd1b9e`).

El run **`world-q1`** (binario `d0f45977`) seguía en marcha al publicar y es el primero con esa traza. Su primer resumen, a los ~4 min y con la imagen aún en negro:

- **162** consultas de oclusión marcadas y **2** resolves de **57** consultas;
- el slot 142 lleva otros valores además de «todo a unos» (`0xffff…ffff`, 3.483 veces), por ejemplo `0x0000ffffffff0000` (86 veces) y `0xffff00000000ffff` (82).

Todavía no hay conclusión: falta llegar al mundo.

## Memoria: 16.458 MB, y quién tiene el heap

![Footprint del proceso en MB frente a segundos desde el arranque en tres runs. world-mem2 (azul), world-full2 (naranja) y world-q1 (verde, en marcha) suben de ~2.700 MB a ~12.500 MB entre los 60 y los 160 s y se pegan entre 14.000 y 16.500 MB. Picos: world-mem2 16.185 MB (815 s), world-full2 16.458 MB (934 s, por encima de la línea discontinua del objetivo de 16.384 MB) y world-q1 15.769 MB a los 601 s. Las tres curvas van casi superpuestas.](media/20261128-1700-dia-1-17-00-la-protagonista-por-fin-iluminada-lo/img4.jpg)

`world-full2` llega a **16.458 MB**, con **7 de 76 lecturas por encima de 16.384 MB**, pero no es comparable con `world-mem2` (16.185 MB): `world-full2` tenía abierta la ventana de pasadas, que vuelca texturas. El RSS no pasa de **4.525 MB** y el nivel de memoria libre del sistema baja al **11 %**. A los 600 s, `footprint` reparte así:

| Categoría | MB |
|---|---|
| IOAccelerator (Metal) | 6.069 |
| Untagged (memoria del título) | 5.903 |
| Malloc (Medium + Large + Tiny + Small) | 1.235 + 951 + 664 + 484 = **3.334** |
| Rosetta JIT | 158 |

`heap -s` (sin pilas: con `MallocStackLogging` el juego no arranca, ver abajo) cuenta **1.269.175 bloques y 1,82 GB**. w4-light los identificó:

- **~200.000 objetos `MTLTexture`, unos 255 MB del driver.** `NativeHost::mirror` creaba una vista de textura nueva cada vez que el título reescribía los mismos descriptores en otro rango del heap: 200.460 vistas para 128.564 entradas. Los bloques de 656 y 608 bytes del histograma (200.374 y 200.471) son exactamente los dos objetos de cada vista. Ahora hay **una vista por (textura, formato, mips, slices, cubo)** (`f1fbba99`).
- **Los «800k nodos pequeños» no son el problema**: los 787.000 bloques de menos de 512 B suman 91 MB. Pesan los 13 bloques de ≥8 MB (660 MB: 257, 117, 70, 42 MB…), aún sin nombre. Para identificarlos llega `VICTORY_TRACE_BIG_ALLOCS=1`.
- **Contenedores de shader: 242 MB.** Ahora se sueltan al registrarse y se releen de disco, comprobando el hash.
- `malloc_relief` valía 0 en todas las líneas y se ha retirado.

Esperado: −200 MB por las vistas y −242 MB por los contenedores. **No está medido**: `world-q1` lleva estos cambios, pero a los 601 s su curva aún va pegada a las otras dos.

## Un experimento fallido: MallocStackLogging

`world-full1` (el mismo `1f0afed7`, con `MallocStackLogging=lite`) estuvo **16 minutos en negro**, con 27.761 presents a 30 fps y solo 7 binds de pipeline: el título no pasó del arranque. Repetido sin MSL (`world-full2`), a los 3 minutos ya llevaba 1.741 binds y 12,8 GB. Conclusión: **no usar MallocStackLogging con el juego**; para el heap se usa `heap -s` sin pilas.

## Rendimiento: el traductor, la caché y la sospecha de la memoria

w3 midió a dónde va el tiempo (rama `w3-perf`):

- **Traductor −67 % de CPU** (`1c59c436`). Las preguntas que la bajada repetía sobre todo el programa ahora se responden con tablas construidas una vez. El sweep pasa de 3.570 a **1.180 s**, y el shader más lento de 21,2 a 6,0 s. **0 salidas cambiadas**.
- **Caché Metal heredada entre builds** (`eaa5448e`). Cada build arrancaba en frío: entre 881 y 1.199 traducciones y miles de segundos de compilación Metal en los primeros 4 minutos. Del 70 al 88 % de las librerías ya estaban en la caché del build anterior. Ahora un build nuevo las toma de allí. Es exacto porque la clave nombra todo lo que hace la librería. El efecto en el juego no está medido.
- **La sospecha principal: presión de memoria.** En el mundo van 1–8 presents/min **aun cuando ya casi no se compila**. Hay un footprint de 13–16 GB pero solo 1,1–3,6 GB residentes, con 10–11 GB comprimidos o en swap. Otro freno es propio: `VICTORY_DUMP_TARGETS` hace ~100 lecturas de GPU por minuto bajo el lock del título, así que no se usará en runs de rendimiento.

## Corpus: 520 → 500, cero regresiones

| Integración | Rechazados | Qué traduce ahora | Salidas cambiadas |
|---|---|---|---|
| base `1f0afed7` | 520 | — | — |
| w5-edges2 (`09beace1`) | 520 → **503** | +17 compute, entre ellos el escritor de radiancia **`15e5a72f`** | 14 (correcciones: todas las lanes ven «valor ≠ 0» como el SCC de la consola) |
| w1-subdword (`463d779a`) | = | cargas de byte/media palabra desde un CBV que devolvían el dword entero (aviso de trustno1 `b8a10fc9`) | 0: ningún shader del corpus las usa |
| w1-desc2 (`246104e7`) | 503 → **500** | +3 compute: una carga de dos descriptores reconstruye cada uno por su uso | 17 (dwords del 2.º descriptor, ahora construidos y no usados) |
| w3-perf + w3-wincfg | 500 | — | 0 |

Además traducen ahora **`bfc8cb07` y `eac03f28`**, los dos de «banderas correlacionadas» que w4-light había dejado sin resolver. Medido con `compare.sh` sobre los 21.596 shaders (base `base-1f0afed7-w1` frente a `merge-w3p`): +20 compute, 31 salidas cambiadas y explicadas, **0 regresiones**. Rechazados por etapa: 168 compute, 194 pixel y 138 vertex.

## Qué viene

- **`world-q1`** sigue en marcha. Dirá si el título usa consultas de oclusión en el mundo (entonces tocará implementarlas con `MTLVisibilityResultModeCounting`) y si el slot 142 importa. También es el primer run con las vistas en caché.
- **w2 → integrar `w2-buffer-words`** y repetir el atardecer: la cara, el mástil de la grúa y el terreno deberían aparecer. Si quedan piezas, mirar `c918f285` y `80140788`.
- **Plan de captura de rendimiento** de w3: máquina sin otros agentes compilando, cachés calientes, sin `VICTORY_DUMP_TARGETS`, y `vm_stat`/`top` para confirmar si la presión de memoria es lo que frena el frame.
