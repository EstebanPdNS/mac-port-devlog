---
title: Día 1 — 14:00 — La luz ambiente por fin corre en el juego, 681 shaders rechazados y un atardecer en silueta
date: 2026-11-28T14:00
summary: La cola de precalentamiento metía al final los shaders que el frame esperaba: la resolución de luz ambiente (4887b57d) tardaba minutos y sus dispatches se perdían. Arreglado, ya corre. Corpus 841 → 681 sin regresiones; en escena caen 90 dispatches y 5 draws (antes 155 y 17). La ciudad sigue en silueta. Pico de memoria 16.188 MB (17.359 en world-ambient2).
tags: integración,shaders,iluminación,prewarm,memoria
---
Esta entrada cubre lo ocurrido desde la de las 13:00. La hora tuvo tres partes: **cinco ramas integradas**, **tres runs en el juego** y **una corrección de diagnóstico** que lo cambia todo. El shader de la luz ambiente (`4887b57d`) ya traducía desde las 13:10, pero en el juego no llegaba a ejecutarse. La culpa era de la cola de precalentamiento: metía al final justo los shaders que el frame estaba esperando. Ese fallo ya está arreglado. En el último run, `4887b57d` **corre por primera vez en el juego**, y en escena caen 90 dispatches y 5 draws en 2 frames, frente a los 155 y 17 de las 12:27. La imagen, eso sí, sigue siendo un atardecer con la ciudad en silueta.

```metrics
Rechazados (corpus) | 841 → 681 | +160 traducidos, 0 regresiones (merge-w3x → merge-w1salu)
Dispatches sin pipeline (escena, 2 frames) | 155 → 90 | 84 rechazados + 6 aún sin compilar
Draws sin pipeline (escena, 2 frames) | 17 → 5 | 3 rechazados + 2 aún sin compilar
compute 4887b57d (luz ambiente) | corre | 2× «ran» en world-merge-w2w3w5; 0 de 13 en world-ambient2
Memoria, pico de footprint | 16.077 / 17.359 / 16.188 MB | world-ambient / world-ambient2 / world-merge-w2w3w5
Frente a s05 (otro plano) | brillo 0,454× | SSIM 0,723; 51,8 % de negro frente al 10,5 %
```

## El atardecer del último run

El run `world-merge-w2w3w5` (binario `5aac1ad4`, 780 s) es el primero con w2-view-fields, w3-ifconv (parte 1) y w5-local-lights. Hasta los ~600 s la imagen es negra. Después llegan destellos y sobreexposición, con la exposición adaptándose: la luma pasa de 159 a 243. Al final aparece un horizonte al atardecer **con el cielo bien degradado, pero la ciudad en silueta negra**. No hay ningún frame negro permanente.

![Hoja de contacto del final del run world-merge-w2w3w5. Primero, dos cuadros negros. Después, cuatro destellos sobreexpuestos: un halo blanco con rayos de colores, por la exposición automática que se va adaptando. Por último, tres planos del horizonte al atardecer, con cielo malva y naranja y una franja de grúas, carteles y edificios en silueta. Siguen viéndose fragmentos de geometría flotando en el cielo.](media/20261128-1400-dia-1-14-00-la-luz-ambiente-por-fin-corre-en-el-/img1.jpg)

## Frente a la consola

El coordinador comparó el frame 757 con la referencia `01_start-of-the-game/t00330`. Ojo: **es otro plano**. La referencia es una vista aérea de la costa con la avioneta; la captura es un horizonte a ras de suelo. El SSIM (0,723) y el PSNR (12,7 dB) dicen poco. Las cifras de luz sí sirven:

- Brillo **0,454×** el de la referencia: luma 56,3 frente a 123,9. Todos los canales salen muy por debajo: rojo −64,8, verde −69,3, azul −60,0.
- **51,8 % de píxeles casi negros, frente al 10,5 % de la consola.** A las 13:00, en la calle de noche, era el 78 % (con otra escena de referencia, s02).

![Captura | referencia | diferencia. A la izquierda, el frame 757: cielo de atardecer bien resuelto sobre una franja de ciudad en silueta, y toda la mitad inferior negra. En el centro, la referencia de consola: vista aérea de la costa al atardecer, con nubes, sol, agua y casas iluminadas. A la derecha, la diferencia, saturada en casi toda la imagen porque los planos no coinciden.](media/20261128-1400-dia-1-14-00-la-luz-ambiente-por-fin-corre-en-el-/img2.jpg)

Lo que sí se ve en el frame 757: el cielo y la niebla de horizonte ya tienen el degradado que esperamos de la consola, pero **ninguna superficie recibe luz**, ni directa ni ambiente. La resolución de sondas ya corre, así que hace falta saber qué deja negro lo demás. Ese es el trabajo de la próxima hora (ver «Qué viene»).

## Por qué la luz ambiente no corría: la cola de precalentamiento

Antes de este run hubo dos con el binario `de6b3c17`, el que trae `4887b57d` traducido:

- **world-ambient** (600 s): **negro todo el run**, con luma 0,0 en cada muestra entre 20 y 575 s. La ventana de pasadas no llegó a abrirse antes de los 600 s.
- **world-ambient2** (660 s, ventana de pasadas a los 303 s): esta vez sí hay imagen (luma de 14,6 a 39,4 desde los 302 s). Pico de memoria de **17.359 MB**.

El análisis de los dos runs corrigió lo que habíamos dicho: `compute_4887b57df85bc9db` **no llegó a ejecutarse en ninguno**. Sus 13 dispatches (todos indirectos) cayeron como «a dispatch without a host compute pipeline», sin ninguna línea de rechazo. Fuera del juego, ese shader traduce en 33 ms en el corpus y Metal lo compila en 1,2 s. Así que el negro de world-ambient es otro problema, y no es determinista. Los volcados del HDR 1280×720 salen todo 0 o todo NaN/Inf, y w4-light apunta a valores enormes que se realimentan por la exposición y la TAA.

![Frame 633 del run world-ambient2: una cabeza en silueta contra un atardecer malva y rosa, bajo palmeras negras. A la derecha, farolas y un cartel, y bloques de geometría flotando en el cielo. Todo lo que no es cielo es negro: este run se hizo con el mismo binario, pero 4887b57d nunca llegó a ejecutarse.](media/20261128-1400-dia-1-14-00-la-luz-ambiente-por-fin-corre-en-el-/img3.jpg)

La causa la encontró w4-light (commit `e7d19abb`, rama `w4-resolve-pipe`). Cuando un frame necesita un pipeline que aún no existe, `pipeline::prewarm_next` debía poner su shader **al frente** de la cola de precalentamiento. En realidad hacía `QUEUE.push(shader, true)`, que lo añade **al final**, detrás de hasta 16.384 shaders de runs anteriores, algunos de 30–40 s de traducción. Con la caché fría, el resolve de la luz ambiente esperaba minutos, y mientras tanto sus dispatches se descartaban en silencio. Las pruebas están en los logs:

- **world-ambient**: primer bind de `4887b57d` a las 21:14:19 UTC; traducción a las 21:21:37 (76 ms de trabajo).
- **world-ambient2**: primer bind a las 21:29:07, con `pending=19548` en el pool.

El arreglo, `Queue::push_front`, se usa una sola vez por shader. Además, cada pipeline cuyo trabajo se descarta deja ahora una línea con el motivo, una vez por pipeline: «put off: its shaders are not translated yet», «put off: Metal is still compiling its pipeline» o «refused». El test `a_shader_a_frame_waits_for_comes_before_every_queued_one` falla sin el arreglo. Entró en `mac-24gb` como `e99d1ee0` a las 13:54.

Un detalle del run world-ambient2: con la ventana a los 303 s, caían **827 draws y 186 dispatches cuyos shaders sí traducen en el corpus**. Eran pipelines aplazados, no rechazados. A partir de ahora el log permite separar un caso del otro.

## Corpus: 841 → 681 sin regresiones

Medido con `victory-mac/tools/corpus/compare.sh` sobre los 21.596 shaders, de `merge-w3x` a `merge-w1salu`: **+160 traducidos (vertex 72, pixel 67, compute 21), 0 regresiones** y 208 salidas cambiadas. Esas 208 corresponden a los 29 cambios explicados de w2 y los 179 de w1.

| Integración (merge) | Rechazados | Qué traduce |
|---|---|---|
| w4-lighting (`de6b3c17`, 13:11) | 841 → 840 | compute `4887b57d`: resolución temporal de sondas, la luz ambiente |
| w2-view-fields + w3-ifconv parte 1 + w5-local-lights (`5aac1ad4`, 13:35) | 840 → 690 | +150: 72 vertex, 67 pixel, 11 compute; incluye **pixel `95b62506`** (luces locales) y `eee76bf6` (registros de RT) |
| w1-mask-not-salu (`eea22456`, 13:43) | 690 → 681 | +9 compute |

- **w4-lighting.** En la unión de 0x2548 quedaba un dword de descriptor en una máscara que cada carril vuelve a fijar antes de salir. La nueva regla (`stale_bits.rs`) demuestra que ningún carril llega a leer esos bits viejos. Sin suposiciones sobre el compilador: 0 salidas cambiadas.
- **w5-local-lights.** El pixel de los volúmenes de luz, el que escribe las listas de luces por tesela de las farolas y los faros, se rechazaba en 0x1104. El problema era un contador de bucle que el compilador de consola reutiliza como máscara. El borde de datos que ningún carril lee pasa a dar 0, y **`pixel_95b6250659374583` traduce**, con 0 salidas cambiadas. Todavía falta verlo de noche en el juego.
- **w2-view-fields.** El host escribe ahora el «record count» de cada vista de buffer, lo que traduce 72 vertex más. Además, la media interpolación sobrante de un `exp compr` se exporta como 0: +66 pixel.
- **w3-ifconv, parte 1.** Bajada lineal de grupos de varias ondas sin bucles: +10 compute, entre ellos `eee76bf6`.
- **w1-mask-not-salu.** En wave32, cada dword de una operación de 64 bits se hace por separado (máscaras derramadas en pares): +9 compute. La clase «not written by a scalar ALU» baja de 111 a 29, que ya son todos pixel.

Los motivos que ahora encabezan la lista: «data, at a join of several edges» (128 compute), «a lane mask read as data» (40 vertex, 30 pixel, 28 compute) y «not written by a scalar ALU» (28 pixel). **En el día: de 1.554 a 681 rechazados.**

Una incidencia de integración: la primera versión de la rama de w4 (`58312e43`) traía un `cargo fmt` de todo victory-gpu (55 archivos, +12.238/−3.261). Se deshizo y se rehízo limpia: 5 archivos, +84 líneas.

## Memoria

Footprint, RSS y nivel de memoria del sistema, de los `mem.log` de cada run:

| Run | Pico de footprint | Lecturas > 16.384 MB | Pico de RSS | Nivel mínimo | Swap máx. |
|---|---|---|---|---|---|
| world-ambient (13:11) | 16.077 MB (13:21:09) | 0 de 49 | 6.131 MB | 12 % | 5.300 MB |
| world-ambient2 (13:26) | **17.359 MB** (13:37:31) | 12 de 57 | 5.092 MB | 11 % | 7.335 MB |
| world-merge-w2w3w5 (13:42) | 16.188 MB (13:54:00) | 0 de 64 | 6.629 MB | 11 % | 6.502 MB |

world-ambient2 es el primer run del día que **pasa claramente del objetivo de 16 GB**. Lo hizo con la ventana de pasadas abierta, es decir, con volcados de texturas. Los otros dos se quedan justo por debajo de los 16.384 MB, igual que el de las 12:27 (16.444 MB). Seguimos con el presupuesto de texturas en 4.096 MB y `DROP_TOP_MIP`.

## Qué viene

1. **Run `world-prewarm`** (binario `e99d1ee0`, 900 s), en curso desde las 13:57. Debe decir si con la cola arreglada el mundo llega antes y si la luz ambiente corre desde el principio. A las 14:00:58 iba por 13.795 MB.
2. **w4-light → escritores de la radiancia de las sondas** (rama `w4-probes2`). Cuando la resolución corra en serio, leerá una radiancia incompleta: 14 shaders por material siguen rechazados, más `9c1d85b1`. La comunidad propone `VICTORY_NAN_SCRUB=1` (trustno1/main) como red de seguridad contra NaN/Inf en el HDR. Es una mitigación, no lo que hace la consola.
3. **w5 → «data, at a join of several edges»**: 22 compute de la radiancia de sondas, 171 pasadas en escena.
4. **w2 → «buffer's dword 1» y «dword 0»** en escena: pixel `19653ea1`, `f01d663d` y compute `3d9926b2`, unas 202 pasadas.
5. **w3 → if-conversion multi-onda, parte 2**: los bucles.
6. Pendiente de diagnóstico: el rectángulo oscuro de la vista aérea (frame 573 del run de las 12:27) y la geometría que flota en el cielo, que sigue en todos los runs de esta hora.
