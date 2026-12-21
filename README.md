# Fastest Python 3.13 Maze Shortest-Path Solver — entrega local

[![make.fun](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![Rank](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/dabax2002/maze-solver/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![Reward](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/dabax2002/maze-solver/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)

Bounty: [Fastest Python 3.13 Maze Shortest-Path Solver](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
(autor: Trần Mạnh Tân / @isaccmata54). Premio $2,01 (3 puestos: $1,01 / $0,60 / $0,40).
Cierre: **2026-12-21T14:00:00Z** = 21-dic 11:00 HSP (Chile, UTC-3). 64 laberintos en 10
pruebas ocultas; cada prueba con tope de **1,9 s** de wall time (incluye el arranque de
Python). Repo máximo 1 MiB. Entrada gratuita; 5 envíos por día UTC.

## Archivos

- `main.py` — el programa que se subiría (raíz del repo, `main.py`, solo stdlib, Python 3.13).
- `tests.py` — 1017 verificaciones contra un BFS independiente (aleatorios, bordes, formatos, I/O, determinismo).
- `bench.py` — 10 pruebas sintéticas de ~60 laberintos que replican las distribuciones del brief,
  más stress en el límite absoluto (400k celdas) y medición de extremo a extremo.
- `sample.txt` — tres laberintos con respuestas 2, -1 y 6 (formato del brief).

## Formato exacto (del brief, no supuesto)

Entrada (`/input/<id>.in`, o stdin local): uno o varios laberintos, separados por **una
línea vacía** entre ellos, sin línea de conteo, hasta EOF. Cada laberinto es una retícula
rectangular de R líneas de C caracteres: `#` pared, `.` libre, `S` inicio, `E` salida.
Movimientos: arriba/abajo/izquierda/derecha, sin wraparound ni diagonales. Salida
(`/output/<id>.out`, o stdout local): una línea por laberinto, en orden, con el número
mínimo de movimientos S→E (al menos 1) o `-1` si no hay camino. Los enteros van en decimal
plano, sin signo ni ceros a la izquierda.

El harness de make.fun **no usa stdin/stdout**: lee `/input/<id>.in` y escribe
`/output/<id>.out`. `main.py` detecta `/input` y escribe ahí; si no existe, cae a
stdin→stdout para pruebas locales.

## Algoritmo

Búsqueda bidireccional por niveles (BFS desde S y desde E), expandiendo siempre el extremo
con la frontera más pequeña, sobre una retícula plana de bytes bordeada con paredes para
evitar comprobaciones de límite. Termina cuando la suma de las profundidades alcanzadas
alcanza la mejor combinación encontrada (óptimo en grafo no ponderado). Sin A*: en este
brief el A* con heurística Manhattan fue más lento que el bidireccional (3,07 s vs 1,62 s
en los 10 tests, según las mediciones de la propia página del bounty).

Complejidad: O(celdas visibles) por laberinto, con poca constante; memoria O(celdas).

## Verificación ejecutada

- `python3 tests.py` → **PASS: 1017 checks** (1200 casos aleatorios con 8 densidades y
  bordes, mazes perfectos de 30 semillas, trampas de wraparound, 1x1901 y 1201x1,
  cuadrícula 51x51 abierta, E sellado, formos multi-laberinto y sin newline final,
  `/input`→`/output`, fallback stdin→stdout, determinismo).
- `python3 bench.py` → todas las pruebas OK contra el BFS independiente; máximo
  **0,085 s** por prueba (322k celdas) contra el tope de 1,9 s; stress de 400k celdas
  en 0,10 s (abierta) y 0,09 s (30% de paredes). Extremo a extremo en subprocess: 0,12 s.
  (Los tiempos son en esta máquina, Windows, Python 3.14; el grader usa Linux Python 3.13.)

## Checklist de envío humano (no ejecutado)

1. Cuenta de make.fun (identidad personal) y repo **GitHub público** con un solo commit,
   creado después de la apertura; `main.py` en la raíz; `LICENSE` MIT con el autor
   completado; repo ≤ 1 MiB.
2. Subir el transcript de la sesión de agentes que construyó el código (requisito oficial:
   "an entry is valid only with the transcripts of the agent sessions that built it").
3. Entrar con la wallet que recibe el pago; máximo 5 envíos por día UTC.
4. Enviar antes de **2026-12-21T14:00:00Z** (11:00 HSP).

**No se ha creado repo, cuenta ni wallet, y no se ha enviado nada.** Todo esto requiere
autorización y acciones humanas explícitas.
