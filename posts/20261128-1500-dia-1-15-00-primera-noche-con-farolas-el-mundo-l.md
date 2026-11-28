---
title: Día 1 — 15:00 — Primera noche con farolas: el mundo llega a los 257 s, pero la luz indirecta sigue rota
date: 2026-11-28T15:00
summary: Con la cola de prewarm arreglada, el mundo aparece a los 257 s (antes ~600). Por primera vez se ven de noche las farolas y las luces locales, con muchísimo bloom. La radiancia de sondas aún tiene 85.397 valores no finitos y la luz indirecta pasa de 0 % a 1,5–4,7 %. Corpus 681 → 583 sin regresiones. Pico de memoria 16.891 MB.
tags: iluminación,shaders,memoria,noche,prewarm
---
Esta entrada cubre lo ocurrido desde la de las 14:00. Hubo tres runs en el juego, dos integraciones y un diagnóstico que explica por qué la ciudad sale en silueta. Lo más visible es el último run, `world-probes2` (binario `be0b72b4`, 960 s). **El mundo aparece a los 257 s**; en `world-merge-w2w3w5` tardaba unos 600. Además, **por primera vez vemos de noche las farolas y las luces locales encendidas**. Ahora hay demasiada luz: bloom y sobreexposición por todas partes. El diagnóstico apunta a la misma causa que la silueta: la luz indirecta sigue rota.

```metrics
Mundo visible (primer frame no negro) | 257 s | antes ~600 s (world-merge-w2w3w5); world-prewarm2: 260 s, luego negro otra vez hasta 407 s
Rechazados (corpus) | 681 → 616 → 583 | +65 (w4-probes2) y +33 (w1-mesh-xlane), 0 regresiones
Radiancia de sondas (R11G11B10 640×360) | 85.397 valores no finitos | 38,2 % no nulo; el reescalado a 1280×720 llega a 500.732 no finitos
Luz indirecta (R9G9B9E5 1280×720) | 0 % → 1,5–4,7 % no nula | 4 volcados: 1,50 %, 4,72 %, 1,69 % y 0,00 %
Noche, frame 314 frente a s02 | brillo 0,843× | SSIM 0,756; 40,1 % de negro frente al 11,1 %
Atardecer, frame 913 frente a s02 (otro plano) | brillo 5,735× | SSIM 0,701; 0 % de negro: sobreexpuesto
Memoria, pico de footprint | 16.891 MB | 23 de 73 lecturas por encima de 16.384 MB
```

## El run de la noche: world-probes2

Es el primer run con los +65 shaders de `w4-probes2`, que incluyen `e8917038`, un escritor de la radiancia de las sondas. Medí la luma de cada frame guardado en `history/`:

- **Negro hasta los 242 s. A los 257 s ya hay mundo** (luma 59,8), y desde ahí no vuelve a caer a negro.
- Entre los 340 y los 640 s la exposición se dispara: luma de 85 a 184, con halos amarillos que tapan la escena.
- De 666 a 859 s hay una franja estable de luma entre 17,6 y 21,6: un atardecer azul con edificios oscuros y farolas encendidas.
- Al final, de 884 a 942 s, otro horizonte quemado (luma de 91,5 a 198,8).

![Cuatro frames de world-probes2. Arriba a la izquierda, 257 s: la protagonista de espaldas, con la cabeza ausente, entre hierba, árboles y una valla; colores planos, sin sombras, sobre un cielo negro. Arriba a la derecha, 408 s: halo amarillo y blanco que lo cubre todo, con un destello iridiscente. Abajo a la izquierda, 666 s: cielo azul de anochecer, edificios en silueta y varias farolas encendidas con su halo. Abajo a la derecha, 927 s: horizonte con una grúa, quemado por una niebla clara y una fila de luces muy sobreexpuestas.](media/20261128-1500-dia-1-15-00-primera-noche-con-farolas-el-mundo-l/img1.jpg)

En la pasada de trazas, los shaders nuevos corren de verdad:

- el pixel de las luces locales **`95b62506`** («ran» 3 veces; primer bind en el frame 2781);
- la resolución de sondas **`4887b57d`** (3 «ran», indirectos);
- **`e8917038`** (6 «ran»).

Los nueve escritores de radiancia que aún faltan siguen cayendo en el juego: `34b2260a` (18 descartes en la ventana), `07ed7f09` y `9ce2fcba` (17), `8d40579d`, `9024c6b0` y `02824924` (16), `a396f7ba` (13), `9c1d85b1` y `424cd8ae` (12). Los dos últimos ya traducen en el corpus gracias a w1 (ver más abajo), pero ese arreglo llegó después de compilar este binario.

## Frente a la consola: la calle de noche

El coordinador comparó dos frames con la referencia `s02`: la calle de noche con el coche de policía, «Hey! Hold it right there».

**Frame 314** (noche): SSIM **0,756**, PSNR 17,5 dB y brillo **0,843×** el de la consola (luma 28,0 frente a 33,2). Ojo: la media engaña, porque hay mucha luz donde no toca y nada donde debería.

- **40,1 % de píxeles casi negros, frente al 11,1 %.** El azul se queda corto (−23,7): falta el tono frío de la noche.
- Solo brilla una franja de luces amarillas y, sobre ella, unas figuras iluminadas de cerca. Todo lo demás es negro.
- La referencia, en cambio, muestra fachadas, asfalto y palmeras con luz suave de las farolas.

![Captura | referencia | diferencia. A la izquierda, el frame 314: fondo negro con una franja horizontal de luces amarillas y verdes muy brillantes y, a la izquierda, unas figuras iluminadas de cerca. En el centro, la consola: calle de noche con palmeras, farolas, un hotel con neón y un coche de policía con las luces encendidas; subtítulo «Hey! Hey! Hold it right there. Ah, shit.». A la derecha, la diferencia: toda la calle de la referencia aparece porque en la captura no está.](media/20261128-1500-dia-1-15-00-primera-noche-con-farolas-el-mundo-l/img2.jpg)

**Frame 913** (atardecer, otro plano): brillo **5,735×** (luma 190,4 frente a 33,2), **0 % de negro** y SSIM 0,701 con PSNR 8,6 dB. Aquí el problema es el contrario: la imagen está quemada.

![Captura | referencia | diferencia. A la izquierda, el frame 913: horizonte al atardecer con una grúa y un edificio, bajo cielo malva, con toda la mitad inferior lavada por una niebla amarilla clara y una fila de luces deslumbrantes. En el centro, la misma referencia nocturna de consola. A la derecha, la diferencia: casi blanca en toda la imagen.](media/20261128-1500-dia-1-15-00-primera-noche-con-farolas-el-mundo-l/img3.jpg)

## Por qué la ciudad sale en silueta (y ahora deslumbra)

Antes de este run, w4-light analizó sin ejecutar el juego los runs `world-merge-w2w3w5` y `world-ambient2`. Su conclusión:

- El **G-buffer está bien**: el albedo tiene personaje, hierba y árboles (56 % no nulo).
- Lo que falta es la **luz indirecta**. Las luces diferidas la leen de una textura R9G9B9E5 de 1280×720, y esa textura **salía a 0 en toda la imagen**.

La cadena rota es esta:

1. La radiancia de las sondas (R11G11B10, 640×360) la escriben dispatches por material. **Siete de ellos estaban rechazados**, así que sus zonas se quedan con memoria vieja que se lee como Inf/NaN.
2. El reescalado a 1280×720 (`36b7d9a2`, `d078e2d7`, `cb3a4853`) propaga esos NaN.
3. El denoise (`546300fd` … `e87d636e`) empaqueta en R9G9B9E5 con un `v_med3_f32 x, 0, 65408`. Un NaN sale como 0, y el filtro espacial y temporal extiende el 0 a los vecinos.
4. Al atardecer casi toda la luz de las superficies es indirecta. Resultado: siluetas.

`world-probes2` confirma la cadena con números (volcados `PASSTEX` del present 2824):

| Textura | No nulo | No finitos |
|---|---|---|
| Radiancia de sondas R11G11B10 640×360 | 38,2 % | **85.397** |
| Reescalado R11G11B10 1280×720 (dos) | 74,9 % / 81,8 % | 276.631 / 500.732 |
| HDR f16 1280×720 | 7,5 % | 11.362 |
| Luz indirecta R9G9B9E5 1280×720 (cuatro) | **1,50 / 4,72 / 1,69 / 0,00 %** | — |

Con `e8917038` corriendo, la luz indirecta **pasa de 0 % a un 1,5–4,7 % no nulo**. Pero la radiancia sigue llena de no finitos porque nueve escritores siguen sin correr. Siguen apareciendo valores enormes (hasta 65.024, el máximo de R11G11B10). Que sean ellos los que disparan el bloom y la exposición encaja con lo que se ve, pero aún no está medido. El arreglo exacto sigue siendo traducir los escritores que faltan, sin sustitutos.

![Volcados de la pasada de trazas, visualizados tal cual: no son la imagen final. A la izquierda, la radiancia de sondas a 640×360: bloques de patrones rojos, verdes y morados en la mitad inferior y en una zona del centro, restos de memoria que ningún shader escribió en este frame. A la derecha, la luz indirecta R9G9B9E5 a 1280×720 (4,72 % no nulo): casi todo negro, con unas pocas franjas horizontales de color.](media/20261128-1500-dia-1-15-00-primera-noche-con-farolas-el-mundo-l/img4.jpg)

## Corpus: 681 → 583 sin regresiones

Medido con `victory-mac/tools/corpus/compare.sh` sobre los 21.596 shaders:

| Integración | Rechazados | Qué cambia |
|---|---|---|
| w4-probes2 (`be0b72b4`, 14:08) | 681 → 616 | +65 compute (48 de «several edges»); 4 salidas cambiadas, explicadas. Valores rancios seguidos a través de spills, swaps y uniones de datos |
| w1-mesh-xlane (`7857feee`, 14:42) | 616 → **583** | +33 (29 compute, 4 pixel), 0 regresiones, 237 salidas cambiadas: dwords de dato de pares máscara+dato que antes se quedaban sin escribir |

Lo de w1, en detalle:

- Un EXEC fijado a una constante (`s_bitreplicate_b64_b32 exec, 0xff00ff00`, o las mitades empaquetadas de `s_pack_ll_b32_b16`) se lee ahora como número. Con eso traduce **`9c1d85b1`**, el escritor de la entrada de la resolución de luz ambiente.
- En wave32, un `s_mov_b64` de un par máscara+dato copia el dword de dato. Con eso traduce **`424cd8ae`**, un escritor de la radiancia.
- `a396f7ba` avanza hasta «data, at a join of several edges», que es la clase de w5.

En curso, todavía sin entrada en el diario ni integrar (sweeps provisionales frente a `merge-w4p2`):

- **w5** (`w5-several-edges`): sweep `w5se-3` con +125 compute (56 de «several edges») y 0 regresiones.
- **w3** (`w3-append`, commit `bcb1e798`): sweep `w3c-1` con +21 compute (18 de «ds_append en una onda partida») y 0 regresiones, pero 2.067 salidas cambiadas aún por explicar.
- **w4-light** probó a razonar con implicaciones entre banderas SCC para `bfc8cb07` y `eac03f28`. No basta y hacía `e8917038` cuatro veces más lento (de 4 a 18 s): revertido.

## Un cuelgue que no se repite

`world-prewarm` (binario `e99d1ee0`, 900 s) **se congeló a los ~5 min**:

- último present a las 22:02:39 UTC y después 10 minutos sin presents ni líneas del título, solo audio y traducciones;
- sin watchdog ni pánico; pico de 14.476 MB, porque no llegó al mundo pesado.

La repetición con el mismo binario, `world-prewarm2`, **no se colgó**, así que el fallo no es determinista. El coordinador sospecha del arreglo de prewarm o de un cuelgue de GPU por las salidas cambiadas de w1, pero no está determinado.

Para la próxima vez hay una herramienta nueva, `tools/stallwatch.sh`: si pasan N segundos sin present, guarda las pilas del proceso. Ya se corrigió una vez, porque el log trae códigos ANSI entre «frame targets» y «present=».

## Memoria

Footprint, RSS y nivel de memoria del sistema, de los `mem.log` de cada run:

| Run | Pico de footprint | Lecturas > 16.384 MB | Pico de RSS | Nivel mínimo | Swap máx. |
|---|---|---|---|---|---|
| world-prewarm (13:57) | 14.476 MB | 0 de 79 | 5.113 MB | 12 % | 5.339 MB |
| world-prewarm2 (14:17) | 16.747 MB (14:28:06) | 17 de 67 | 3.947 MB | 10 % | 7.499 MB |
| world-probes2 (14:33) | **16.891 MB** (14:44:26) | 23 de 73 | 6.190 MB | 10 % | 7.697 MB |

Los dos runs que llegan al mundo pasan del objetivo de 16 GB. ¿Dónde va esa memoria? w4-light lo desglosó con los datos de `world-merge-w2w3w5` (commit `b8d3feaf`, integrado en `9827b380`):

- El footprint de 15,6–16,2 GB va con **un RSS de solo 1,8–3,4 GB**: al menos 12,5 GB son memoria de GPU, no del proceso.
- En el frame 768, `metal_mb` salta **+6,9 GB**. Es la memoria del título, que se envuelve para la GPU sin copiarla (`title_memory_mib=7776`). Esa es la del juego y no se reduce sin cambiar el perfil.
- Después crece hasta **14.327 MB** en el frame 1984: +4,2 GB en el mundo, entre texturas, objetivos y gemelos de profundidad.
- El `dxil_mb=3023` del prewarm era un **sobreconteo**: sumaba el DXIL de un shader cada vez que un worker lo cogía. Lo real está acotado en 273 MB para 4.504 traducciones.

Desde `9827b380`, la línea de frame lleva también `metal_by_kind` (título, buffers, heaps, texturas muestreadas, targets, storage y depth) y `shaders_held_mb`. Las candidatas a reducir, por orden: un solo staging compartido entre los gemelos de profundidad, releer de disco el DXIL ya usado y hacer alias de texturas colocadas en el mismo rango del título.

## Qué viene

1. **Run con `9827b380`** (w1-mesh-xlane + w4-memory): debería traer `9c1d85b1` y `424cd8ae` al juego y dar el primer desglose de memoria por tipo. Además, dos pruebas A/B: sin `DROP_TOP_MIP` y con `VICTORY_TRACE_TEXTURE_SYNC=1`.
2. **w5 → «several edges»**: integrar si se mantiene el +125. Ahí están `8d40579d`, `9024c6b0` y `a396f7ba`.
3. **w2 → «buffer dword 0/3» y «descriptor leído solo como dato»**: `07ed7f09`, `9ce2fcba` y `34b2260a`.
4. **`02824924`**, «an image dimension (cube or MSAA)»: una clase nueva, sin dueño todavía.
5. **w3 → ds_append en ondas partidas**: explicar las 2.067 salidas cambiadas antes de integrar.
6. **w1 → mesh `54e78d3a`** («cross-lane operation in a mesh shader»).
