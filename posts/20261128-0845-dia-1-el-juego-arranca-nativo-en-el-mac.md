---
title: Día 1 — El juego arranca nativo en el Mac
date: 2026-11-28T08:45
summary: Primer arranque sin Wine: menús a 30 fps con 2,5 GB de RAM, y el primer defecto visual a la vista.
tags: arranque,metal,menús
---
Primer arranque real del juego en el Mac, sin Wine: el código x86-64 de la consola corre dentro de nuestro propio proceso bajo Rosetta 2, y todo lo que dibuja va directo a **Metal**.

```metrics
FPS en menús | 29,7 | media de 9.344 frames, 320 s
Tiempo sin cerrarse | 320 s | se paró a propósito
RAM del proceso | 2,5 GB | pico medido en menús
Shaders pre-traducidos | 2.048 | 43 MB de DXIL en 38 s
Tests del port | 623 ✓ | 0 fallos
```

## Qué es esto

La base es **Native-Victory-macOS** (un port nativo de VIctory a macOS, congelado en público el mismo día): Rust compilado para `x86_64-apple-darwin`, un sustituto propio de kernel32/ntdll sobre POSIX y un backend de Metal que traduce los shaders de la consola a DXIL y de ahí a Metal con el *Metal Shader Converter* de Apple. Lo continuamos en una rama propia, `mac-24gb`, pensada para un M5 Pro de **24 GB de memoria unificada** — la misma idea que la consola: CPU y GPU comparten memoria, sin copias.

## Lo que se ve

![Arte de arranque, dibujado por Metal](media/20261128-0845-dia-1-el-juego-arranca-nativo-en-el-mac/img1.jpg)

El arranque, los logos y el arte de carga salen bien y a 30 fps estables (el límite del propio juego).

![UI TEXT SIZE: faltan letras](media/20261128-0845-dia-1-el-juego-arranca-nativo-en-el-mac/img2.jpg)

**Primer defecto visual del bucle:** en la pantalla *UI TEXT SIZE* faltan caracteres — se lee «Te t and icons are balanced in si e» y el selector muestra «ma ID a |». Algunas letras del texto de interfaz no se dibujan. Es el primer caso para el bucle de capturar → comparar → arreglar.

![Finish Setup, con los controles explicados](media/20261128-0845-dia-1-el-juego-arranca-nativo-en-el-mac/img3.jpg)

![Términos y políticas: la pantalla donde se atasca](media/20261128-0845-dia-1-el-juego-arranca-nativo-en-el-mac/img4.jpg)

## Dónde se atasca

La primera configuración pide navegar con el mando: *Legal Notices* tiene el foco en «Copyright» y hay que bajar hasta «Next»; *Terms & Policies* necesita marcar dos casillas antes de «Confirm». La entrada automática del port (Enter cada 2 s) no basta y el tiempo de arranque varía entre ejecuciones (60–85 s), así que un guion por tiempos falla. Siguiente paso: completar esa configuración una vez (queda guardada) y llegar a la carga del modo historia.

## Números del log

- 1 shader rechazado: lee memoria del juego a través de la tabla de páginas dentro de un pipeline gráfico.
- Un mismo par de shaders (`dfafaf385b2f94e8` / `06295fb1d1aefb78`) aparece en 7.776 líneas de *draws dropped*: un draw sin pipeline que se repite en cada frame del menú.

## Qué viene

1. Terminar la configuración inicial y entrar al prólogo.
2. Calibrar las 11 escenas de referencia contra la PS5 Pro.
3. Arreglar el texto que falta en la interfaz.
