---
title: Día 1 — 11:00 — Dentro del mundo: sombras perdidas, 16 GB y la ruta Wine a 1,5 fps
date: 2026-11-28T11:00
summary: Entramos a la cinemática inicial, medimos por qué sale negra (los mapas de sombra no se dibujan), arreglamos 218 shaders y la ruta Wine + D3DMetal da 1,5 fps en el mundo.
tags: mundo,shaders,sombras,memoria,wine
---
Esta entrada recoge todo lo ocurrido desde la de las 08:45 (la de las 10:00 no llegó a publicarse). En dos horas y media hemos pasado de quedarnos atascados en los menús a estar **dentro del mundo**. Hemos medido por qué la imagen sale negra, hemos arreglado la primera tanda de shaders y hemos hecho el primer run por la ruta alternativa de Wine + D3DMetal.

```metrics
Shaders del juego | 21.596 | corpus volcado del propio juego
Rechazados (corpus) | 1.554 → 1.336 | +218 traducidos, 0 regresiones
Sombras perdidas | 493 draws/frame | mapas de sombra D16 512×512
Memoria (nativo) | ≈ 16 GB | footprint, objetivo < 16 GB
Wine + D3DMetal, mundo | 1,5 fps | mediana, 649 ms/frame, 128 muestras
Wine + D3DMetal, menús | 28,0 fps | mediana, 22 muestras
```

## Dentro del mundo

Los cierres al cargar la historia tenían una causa concreta: **la GPU se quedaba sin memoria** (`kIOGPUCommandBufferCallbackErrorOutOfMemory`) y después el juego caía con un 0xc0000005. Es el mismo fallo que el issue #8 del proyecto original, que afecta a Macs de 16–24 GB. Para entrar al mundo usamos la misma configuración que un tester con un M5 Pro de 24 GB:

- se pausa el watchdog de inicio del juego (`VICTORY_HOLD_BYTE`);
- presupuesto de texturas de Metal de **4.096 MB**;
- `VICTORY_TEXTURE_DROP_TOP_MIP=1`, que quita el mip superior de las texturas grandes. Es **temporal**: baja la fidelidad.

Con eso entra la cinemática inicial a los ~150 s, sin OutOfMemory. La RSS del proceso ronda los 9,5 GB (pico de 10.310 MB en `mem.log`) y el nivel de memoria del sistema se mantiene en el 13–16 %.

![Skyline de la ciudad en la cinemática inicial, render nativo en Metal (run tras el arreglo «any lane»). Los edificios con luz propia, la noria y el cielo salen; todo lo que depende de la iluminación de la escena queda negro.](media/20261128-1100-dia-1-11-00-dentro-del-mundo-sombras-perdidas-16/img1.jpg)

## El defecto grande: todo lo que no emite luz sale negro

Personajes, suelo y coches salen como siluetas. Solo se ve lo que tiene luz propia: faros, ventanas, letreros y el cielo. En ese run **266 shaders** no se pudieron traducir (227 de compute y 39 gráficos). Casi todos fallan al pasar ondas de 64 carriles de la consola a ondas de 32 carriles en Metal.

![Hoja de contacto del primer run dentro del mundo: siluetas sobre el cielo y faros que lo blanquean todo.](media/20261128-1100-dia-1-11-00-dentro-del-mundo-sombras-perdidas-16/img2.jpg)

Para medir sin abrir el juego volcamos todos los shaders que usa: **21.596**. La línea base del traductor deja **20.042 traducidos y 1.554 rechazados (7,2 %)**: 767 de compute, 449 de vertex y 338 de pixel.

## Primer arreglo: «cualquier carril» en mesh shaders (commit 680b725c)

El rechazo más frecuente («a lane mask read as data», 273 casos) venía de **mesh shaders wave64**. Leían como número la respuesta a «¿algún carril de los 64 cumple esto?». El arreglo intercambia las dos mitades de la onda por memoria compartida entre dos barreras; eso es exacto donde las dos mitades llegan juntas. Donde no llegan juntas, cada mitad usa su propio ballot: es una aproximación y está documentada.

- Corpus: **1.554 → 1.336 rechazados**: 218 shaders nuevos traducidos, 0 regresiones, 0 salidas cambiadas. Tests: 624 OK, 0 fallos.
- En el juego no cambió nada visible: **esta cinemática no usa ninguno de esos 218 shaders**. El run tuvo 243 compute rechazados.
- Intento fallido, para no repetirlo: extender el arreglo a mesh wave32 no ganó nada en el corpus y rompió 2 tests, así que se revirtió.

## El trace: dónde se pierde la imagen

Activamos `VICTORY_TRACE_PASSES` durante 2 frames de la cinemática. Salieron 12.394 pasadas, de las que **1.137 dispatches de compute y 663 draws** se quedaron sin pipeline. El hallazgo clave es un mesh shader rechazado, `vertex_a2217fcc62753463`, que con su pixel shader dibuja solo profundidad en texturas D16 de 512×512. Eso son **los mapas de sombra: 493 draws por frame perdidos**, lo que encaja con que «todo lo que está en sombra sale negro». Las demás pérdidas por clase de rechazo están en `PRIORITIES.md`: 556, 380, 330, 214 y 174 pasadas.

Tres agentes trabajan en paralelo, cada uno con una clase de rechazo. La rama de **w3** ya tiene tres commits (10:28, 10:43 y 10:47). En su barrido del corpus pasa de 1.336 a **1.261 rechazados** (75 nuevos traducidos, 0 regresiones; 38 salidas cambiadas que aún hay que justificar). **El shader de los mapas de sombra ya se traduce en esa rama.** Todavía no está integrado ni probado en el juego.

## Memoria: el número que preocupa

En el run del trace, el `footprint` del proceso nativo fue de **≈ 16 GB** (redondeado), con una RSS de 3,5–4,7 GB. La memoria de GPU domina, y el objetivo es estar por debajo de 16 GB. Bajarla (presupuesto de texturas, mips, copias) queda para después de la fidelidad.

## Ruta Wine + D3DMetal: primer run medido

Es la ruta alternativa: `victory.exe` bajo el Wine de CrossOver 26.3, compilado desde las fuentes, más el D3DMetal del Game Porting Toolkit. D3DMetal 3.0 no sirve en el M5 Pro: se para a los ~7 s. Descargamos **GPTK 4.0 beta 3** desde developer.apple.com (99,8 MB), `tools/wine_route.sh prepare` lo instaló y el estado pasó a **READY**.

El run empezó a las 11:06 y duró 15 minutos (`DURATION=900`). El vigilante de memoria no tuvo que pararlo.

- **Menús:** mediana de **28,0 fps** (22 muestras).
- **Mundo**, desde las 11:08:20: mediana de **1,5 fps (649 ms/frame)** en 128 muestras, con un máximo de 5,8 fps y un mínimo de 0,1. Hubo una mediana de 1.456 draws por frame, de los que 244 se descartaron por falta de pipeline.
- Como referencia, un tester con el mismo Mac publicó 6,1 fps en otra escena: dentro de una celda, con partida guardada allí, caché caliente y render scale 0,5. No es una comparación directa.
- **Memoria:** en este `memlog` el footprint del juego se registra **redondeado a pasos de 1 GB**. Subió de 12–14 GB al entrar al mundo hasta 17–18 GB en los últimos minutos (lectura máxima: 18.432 MB). **El valor medido aparte, en MB exactos, fue 15.178 MB.** La RSS de los procesos de Wine llegó a un pico de 6.251 MB, el nivel de memoria del sistema bajó hasta el 17 % y el swap creció de 3,2 a 5,9 GB.

## Comparación con la consola

![Captura | referencia | diferencia ×4. Escena de referencia s02 (calle nocturna) frente a un frame de calle de la cinemática nativa. No son el mismo plano.](media/20261128-1100-dia-1-11-00-dentro-del-mundo-sombras-perdidas-16/img3.jpg)

`tools/compare.py` frente a la escena de referencia `s02-night-street`:

- SSIM **0,708**, PSNR 18,2 dB.
- Brillo **0,74×** el de la referencia, con dominante fría perdida (azul −17).
- **61 % de píxeles casi negros, frente al 11 % de la referencia.**

Los dos frames no muestran el mismo plano, así que el SSIM dice poco. La similitud real es baja, y la fracción de negro es lo que mejor resume el estado actual: falta la iluminación.

## Qué viene

1. Integrar la rama de w3 (con los mapas de sombra) cuando las 38 salidas cambiadas estén justificadas, y repetir el run nativo para ver si vuelven las sombras.
2. w1 y w2 siguen con «program input» (380 pasadas) y con los descriptores de imagen (330 pasadas).
3. Memoria: medir en bytes en los dos caminos y buscar cómo bajar de 16 GB sin el recorte de mips.
4. La comunidad sugiere probar un presupuesto de texturas más alto y quitar `DROP_TOP_MIP` (sponex-hub/victory-8gb relaciona las caras negras con texturas descartadas). Se probará cuando haya margen de memoria.
