---
title: Día 1 — 16:00 — Dónde están los 16 GB, y los cubos que devolvían 0
date: 2026-11-28T16:00
summary: Dos runs de memoria desglosan el footprint: 6,4 GB del título, 6,0 GB de Metal y 3,2 GB del heap del host con 927 MB de fragmentación (picos 16.110 y 16.185 MB). w3 descubre que todo muestreo de cubo devolvía 0 en Metal; el host ya no tira los draws sin render target. Corpus 583 → 523 sin regresiones; la protagonista recupera la cabeza.
tags: memoria,shaders,metal,cubos,corpus
---
Esta entrada cubre lo que pasó desde la de las 15:00. Fue una hora de **medir la memoria** y de integrar arreglos. Hubo dos runs de memoria en el juego, `world-mem1` y `world-mem2`, y cinco ramas entraron en `mac-24gb`. La más llamativa resuelve un fallo que nadie había visto: **todo muestreo de un cubo devolvía 0 en Metal**, así que sondas y reflejos leían negro. El corpus baja de 583 a **523 rechazados** sin ninguna regresión. Además, en el último run ya aparece la cabeza de la protagonista, que en el de las 15:00 no estaba.

```metrics
Pico de footprint | 16.110 / 16.185 MB | world-mem1 / world-mem2; 0 lecturas por encima de 16.384 MB (world-probes2: 16.891)
Memoria del título (VM) | 6.371 MB | `footprint -v` a 780 s, 95.567 regiones
Metal (IOAccelerator) | 6.047 MB | más 421 MB «owned unmapped (graphics)»
Heap del host (malloc) | 3.157 MB | 2,0 GB vivos en 1,75 M bloques; 927 MB de fragmentación
Buffers de Metal | 206 → 18 MB | world-mem1 (frame 2240) frente a world-mem2 (frame 2496): staging de los gemelos de profundidad
Rechazados (corpus) | 583 → 523 | 4 sweeps de integración, 0 regresiones
Escritores de radiancia | 5 de 9 traducen | faltaban 9 a las 15:00
Ritmo en el mundo | 2–7 presents/min | world-mem2, 23:37–23:47 UTC
```

## La cabeza ha vuelto

Los dos runs de esta hora se lanzaron para medir memoria, no para mirar la imagen. Del historial de `world-mem1` no se ve nada: sus 37 frames guardados están en negro. En `world-mem2` (binario `f47a9061`), solo los frames de **222 s y 248 s** tienen imagen; el resto del historial también está en negro. Aun así, el mundo aparece a los 222 s; en `world-probes2` aparecía a los 257 s.

Comparado con el frame de las 15:00, hay un cambio visible: **la protagonista ya tiene cabeza, pelo, pendiente y la mano en la nuca**. En `world-probes2` (binario `be0b72b4`) faltaban la cabeza y el brazo levantado.

Todavía no sabemos qué cambio la trae. Entre los dos binarios entraron:

- `w1-mesh-xlane`, `w4-memory` y `w3-append`;
- `w4-memory2`;
- `w1-mesh2`, que hace traducir el mesh shader **`54e78d3a`** (61 pasadas en 2 frames).

Lo demás no ha cambiado:

- el cielo sigue negro;
- no hay sombras;
- el suelo tiene huecos negros con franjas verticales: la luz indirecta sigue rota (ver la entrada de las 15:00).

![Antes | después, mismo plano. A la izquierda, world-probes2 a los 257 s (binario be0b72b4): la protagonista de espaldas sin cabeza ni brazo levantado; un objeto marrón flota sobre la valla; árboles, una verja y farolas, todo en colores planos sobre cielo negro. A la derecha, world-mem2 a los 248 s (binario f47a9061): el mismo plano con la cabeza, el pelo corto, el pendiente y la mano en la nuca; la hierba tiene huecos negros y franjas verticales.](media/20261128-1600-dia-1-16-00-donde-estan-los-16-gb-y-los-cubos-qu/img1.jpg)

![world-mem2 a los 222 s: la protagonista de espaldas en un descampado de hierba, con el skyline de la ciudad a la derecha y antenas parabólicas a la izquierda. Los edificios salen blancos y planos, el cielo totalmente negro, y la parte baja de la hierba tiene grandes zonas negras.](media/20261128-1600-dia-1-16-00-donde-estan-los-16-gb-y-los-cubos-qu/img2.jpg)

## Dónde están los 16 GB

El objetivo es **< 16 GB**. Los dos runs se quedan justo por debajo de 16.384 MB, pero muy cerca:

| Run (binario, duración) | Pico de footprint | Lecturas > 16.000 MB | Pico de RSS | Nivel mínimo | Swap máx. |
|---|---|---|---|---|---|
| world-mem1 (`9827b380`, 840 s) | **16.110 MB** (746 s) | 4 de 60 | 5.929 MB | 11 % | 6.457 MB |
| world-mem2 (`f47a9061`, 840 s) | **16.185 MB** (815 s) | 5 de 68 | 5.242 MB | 11 % | 6.280 MB |

Ojo: no es una mejora frente a los 16.891 MB de `world-probes2`. Aquel run volcaba pasadas a una ventana de trazas, y estos no.

![Footprint del proceso en MB frente a segundos desde el arranque. world-mem1 (azul) y world-mem2 (naranja) suben de ~2.700 MB a ~12.500–12.800 MB entre los 60 y los 140 s; world-mem2 tarda unos 30 s más en dar el salto. Después ambos se pegan entre 14.000 y 16.000 MB y acaban casi superpuestos. Picos de 16.110 MB (world-mem1, 746 s) y 16.185 MB (world-mem2, 815 s), justo debajo de la línea discontinua del objetivo de 16.384 MB.](media/20261128-1600-dia-1-16-00-donde-estan-los-16-gb-y-los-cubos-qu/img3.jpg)

### El desglose de `footprint -v` (world-mem2, 780 s)

Por primera vez sabemos qué es cada trozo:

| Categoría | MB | Qué es |
|---|---|---|
| Untagged | **6.371** | La memoria del propio juego (VM del título, 95.567 regiones) |
| IOAccelerator (graphics) | **6.047** | Metal: texturas, targets, buffers |
| Malloc Medium / Large / Tiny / Small | 1.029 / 1.003 / 580 / 545 | **3.157 en total**: el heap de nuestro host |
| Owned unmapped (graphics) | 421 | Memoria de GPU sin mapear |
| Rosetta JIT | 160 | El código traducido de x86_64 |
| page table | 67 | — |

Lo que faltaba explicar eran los **~3,5 GB fuera de Metal**, y resulta que son el heap de nuestro propio host. `vmmap` lo detalla:

- la zona por defecto de malloc tiene **1.749.340 asignaciones**;
- de ellas, **2,0 GB** están vivos;
- hay **927 MB de fragmentación** (32 %);
- y 2,3 GB de esa zona están en swap.

### Las texturas del host frente a las del título

El informe nuevo `VICTORY_TRACE_HOST_TEXTURES` (frame 2496) compara lo que ocupan las texturas en el host con lo que cubren de la memoria del título:

| Tipo | En el host | Del título que cubren |
|---|---|---|
| Muestreadas | 2.959 MB | 5.105 MB |
| Render targets | 1.390 MB | 1.408 MB |
| Profundidad | 391 MB | 284 MB |
| Storage | 345 MB | 315 MB |

Las muestreadas ocupan menos que en la consola porque descartamos el mip mayor (`DROP_TOP_MIP`). La copia en sí no se puede evitar: las BC1 y BC7 están en la disposición teselada de la consola, y Metal no crea texturas comprimidas sobre un buffer. Sin `DROP_TOP_MIP` costarían unos 2,1 GB más.

### Lo que sí bajó

El staging de los 316 gemelos de profundidad (`w4-memory2`) ahora se crea en cada envío y se suelta al codificarlo. Los `buffers` de Metal **caen de 206 MB (319 objetos) a 18 MB (3 objetos)**, y el total Metal baja de 13.486 a 13.326 MB en frames comparables. En el pico del footprint el ahorro no se nota: queda dentro del ruido.

### Lo que viene en memoria

Ya integrado: `w4-memory3` (`ff41f405`), que ataca el heap del host de dos maneras:

1. `malloc_zone_pressure_relief` como mucho cada 20 s, para devolver al sistema las páginas libres que dejan las traducciones;
2. los contenedores de vertex y pixel (~270 MB) se sueltan tras traducir y se releen de su copia en disco, comprobada con su hash.

w4-light espera entre −0,3 y −1,0 GB de footprint. Aún no está medido.

## Los cubos devolvían 0

Este es el hallazgo de la hora, de w3 (`cee4842f`, rama `w3-cube`):

- el traductor muestrea las vistas TextureCube como cubos;
- pero el host ataba el array 2D de seis capas tal cual;
- resultado: **Metal devolvía 0 en todo muestreo de cubo**, medido en un test nuevo.

Sondas de luz, reflejos y cualquier cosa que lea un cubo leían negro. Ahora las vistas SRV 9 y 10 se crean como `MTLTextureTypeCube` y `CubeArray`. Además, los dwords de un descriptor de cubo que el programa lee como dato se reconstruyen. Para el dword 4 se supone el valor 5, siguiendo RDNA2, Mesa y el fork mandy; la suposición queda documentada.

En el corpus, la clase «an image dimension (cube or MSAA)» pasa de **19 a 0** y traducen 3 shaders más. Cambian 2.121 salidas: son los dwords 1–4 del cubo, que antes no tenían valor y ahora se calculan, aunque tampoco se usan.

## Otras dos cosas que el host tiraba

- **Draws sin render target** (`5ccc9431`, w3). El título dibuja sus volúmenes de luz con un pixel shader que solo escribe por UAV: rellena las máscaras de clústeres de luces que leen todos los shaders de iluminación por tiles. El host **descartaba todos esos draws**, así que las máscaras quedaban vacías. Ahora corren en pases de Metal sin adjuntos, con 1 muestra o la `ForcedSampleCount` del pipeline. Hay una aproximación marcada: Metal no tiene rasterización conservadora, así que esos pipelines usan 4 muestras.
- **Pipelines gráficos que leen memoria del título por la tabla de páginas** (`57c775d9`, w1). El veto era solo del host: el binding y los argumentos ya existían. Afecta al decal sobre el HDR (`8157a974`/`3ded2304`, unos 51 draws en 2 frames) y a `dfafaf38`/`06295fb1`. El mismo commit da 0 al dword 5 de imagen cuando solo se lee para ARRAY_PITCH: +3 compute (555 → 552 en su rama).

## Corpus: 583 → 523, cero regresiones

Medido con `compare.sh` sobre los 21.596 shaders:

| Integración | Rechazados | Traducen | Salidas cambiadas |
|---|---|---|---|
| w3-append (`7ad02437`) | 583 → 563 | +20 compute (ds_append en ondas partidas) | 0 |
| w1-mesh2 (`f47a9061`) | 563 → 555 | +5 compute, +3 vertex (mesh `54e78d3a`, `e2761c91`) | 18 (SCC en un carril, mismo valor) |
| w5-several-edges (`4c931e61`) | 555 → 526 | +29 compute | 1 (`9758c39a`: corrección) |
| w3-cube (`7ea80428`) | 526 → **523** | +3 compute | 2.121 (dwords de cubo, explicados) |

El cambio de w5 trata las uniones que solo leen `s_cmp_eq`/`s_cmp_lg` contra 0 como el test del número, igual que la consola. Con él traducen tres **escritores de la radiancia de sondas: `8d40579d`, `9024c6b0` y `a396f7ba`**. De los nueve que faltaban a las 15:00 ya traducen cinco en el corpus (estos tres, más `9c1d85b1` y `424cd8ae`). Siguen rechazados cuatro:

- `34b2260a` y `02824924`: «descriptor read only as data»;
- `07ed7f09`: «buffer dword 0»;
- `9ce2fcba`: «buffer dword 3».

El sweep del binario final `1f0afed7`, que suma el +3 de w1-pagetable, estaba en marcha al publicar.

## Una lección de git

`git stash` es **una sola pila compartida por todos los worktrees** del repositorio. w5 hizo `stash` y `stash pop` en su worktree, y el pop le aplicó el stash de w3, que eran los cambios del cubo. Su propio trabajo acabó en el worktree de w3. Se recuperó todo, porque quedaron parches guardados en `runs/`. Desde entonces el tablero tiene una regla: **nunca `git stash`**; para apartar trabajo se hace un commit WIP en la rama propia.

## En marcha y qué viene

- **`world-full1`** (binario `1f0afed7`, 960 s) es el primer run con los cubos, los draws sin target, la tabla de páginas, los tres escritores de radiancia y `w4-memory3`. Corre con `MallocStackLogging=lite` para saber quién tiene los 2,0 GB de malloc. Sus páginas cuentan en el footprint, así que su pico no será comparable. Seguía en marcha al publicar: a los 260 s todos sus frames estaban aún en negro y el footprint iba por 4.237 MB.
- **w5 → `w5-edges2`**: `15e5a72f` (radiancia) y el resto de la familia «several edges» en escena.
- **Luego**: medir en `world-full1` si los cubos y las máscaras de luces cambian la imagen, y el A/B sin `DROP_TOP_MIP`.
