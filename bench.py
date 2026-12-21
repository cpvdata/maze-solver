"""Performance benchmark for the Maze entry against the brief's hidden-test shapes.

Builds 10 synthetic tests of ~64 mazes total, mirroring the brief's descriptions
(edges/traps, long corridors, looped/perfect mazes, many shortest paths, many
small mazes, no-path cases, open grids, random walls), each within the stated
bounds (<=400k cells per maze, <=~320k cells per test).

For each test it runs the entry in-process (parse + solve) and checks every
answer against an independent BFS, then reports time vs the 1.9 s wall cap
(which also includes ~0.03-0.06 s of Python start-up in grading).

Run: python3 bench.py
"""

import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import main as entry
from tests import reference

SEED = 1221


def blank(r, c):
    return [["#"] * (2 * c + 1) for _ in range(2 * r + 1)]


def cells_grid(r, c, density, rng, border=False):
    g = [["."] * c for _ in range(r)]
    for i in range(r):
        for j in range(c):
            if rng.random() < density:
                g[i][j] = "#"
    if border:
        for j in range(c):
            g[0][j] = g[r - 1][j] = "#"
        for i in range(r):
            g[i][0] = g[i][c - 1] = "#"
    return g


def place(g, s, e):
    g[s[0]][s[1]] = "S"
    g[e[0]][e[1]] = "E"
    return ["".join(row) for row in g]


def ends(g):
    """Place S at the top-left and E at the bottom-right (overwriting any cell)."""
    g[0][0] = "S"
    g[-1][-1] = "E"
    return ["".join(row) for row in g]


def free_cells(g):
    return [(i, j) for i in range(len(g)) for j in range(len(g[0])) if g[i][j] == "."]


def random_maze(rng, r, c, density, border=False):
    g = cells_grid(r, c, density, rng, border)
    fc = free_cells(g)
    if len(fc) < 2:
        return None
    s, e = rng.sample(fc, 2)
    return place(g, s, e)


def perfect(rng, r, c, open_frac=0.0):
    """Perfect maze (DFS backtracker), then optionally open extra walls."""
    grid = [["#"] * (2 * c + 1) for _ in range(2 * r + 1)]
    for i in range(r):
        for j in range(c):
            grid[2 * i + 1][2 * j + 1] = "."
    visited = [[False] * c for _ in range(r)]
    visited[0][0] = True
    stack = [(0, 0)]
    while stack:
        x, y = stack[-1]
        nb = [(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
              if 0 <= x + dx < r and 0 <= y + dy < c and not visited[x + dx][y + dy]]
        if not nb:
            stack.pop()
            continue
        nx, ny = rng.choice(nb)
        grid[2 * x + 1 + (nx - x)][2 * y + 1 + (ny - y)] = "."
        grid[2 * nx + 1][2 * ny + 1] = "."
        visited[nx][ny] = True
        stack.append((nx, ny))
    if open_frac:
        for i in range(1, 2 * r, 2):
            for j in range(1, 2 * c, 2):
                if grid[i][j] == "#" and rng.random() < open_frac:
                    grid[i][j] = "."
        for i in range(2 * r + 1):
            for j in range(1, 2 * c, 2):
                if grid[i][j] == "#" and rng.random() < open_frac:
                    grid[i][j] = "."
    grid[1][1] = "S"
    grid[2 * r - 1][2 * c - 1] = "E"
    return ["".join(row) for row in grid]


def serpentine(rng, pairs, cols):
    """Single winding corridor: open even rows, wall rows with one connector."""
    rows = 2 * pairs - 1
    g = [["#"] * cols for _ in range(rows)]
    for i in range(0, rows, 2):
        g[i] = ["."] * cols
    for i in range(0, pairs - 1):
        col = 0 if i % 2 == 0 else cols - 1
        g[2 * i + 1][col] = "."
    g[0][0] = "S"
    g[rows - 1][cols - 1] = "E"
    return ["".join(row) for row in g]


def pillar_lattice(r, c, step=2):
    g = [["."] * c for _ in range(r)]
    for i in range(0, r, step):
        for j in range(0, c, step):
            g[i][j] = "#"
    return g


def rooms_with_doors(rng, rooms_r, rooms_c, door_prob=0.4):
    """Grid of small rooms with 1-3 doors in the walls between them."""
    rw, rh = 6, 6
    g = [["#"] * (rooms_c * rw) for _ in range(rooms_r * rh)]
    for i in range(rooms_r):
        for j in range(rooms_c):
            for a in range(rh):
                for b in range(rw):
                    g[i * rh + a][j * rw + b] = "."
    # doors between horizontal neighbours
    for i in range(rooms_r):
        for j in range(rooms_c - 1):
            if rng.random() < door_prob:
                x = i * rh + rng.randint(1, rh - 2)
                for b in range(rw - 1):
                    g[x][j * rw + rw - 1 + b] = "."
    # doors between vertical neighbours
    for i in range(rooms_r - 1):
        for j in range(rooms_c):
            if rng.random() < door_prob:
                y = i * rh + rh - 1 + rng.randint(0, 1)
                for a in range(rw):
                    g[y][j * rw + a] = "."
    # border walls already '#'; clear the outer ring inside rooms
    g[1][1] = "S"
    g[-2][-2] = "E"
    return ["".join(row) for row in g]


def build_tests():
    rng = random.Random(SEED)
    tests = []

    def add(name, mazes):
        mazes = [m for m in mazes if m]
        tests.append((name, mazes))

    # 1. edges and traps: no border, S/E at ends, wrap traps, cup of walls
    t = []
    for _ in range(4):
        t.append(random_maze(rng, rng.randint(2, 40), rng.randint(2, 40), rng.choice([0.15, 0.25])))
    # S at end of a row, E at start of the next row, no wrap
    g = [["."] * 12 for _ in range(3)]
    g[0][11] = "S"
    g[1][0] = "E"
    t.append(["".join(row) for row in g])
    # cup of walls around S, open away from E
    g = [["."] * 9 for _ in range(7)]
    for j in range(9):
        g[1][j] = "#"
    g[1][4] = "S"
    g[5][8] = "E"
    t.append(["".join(row) for row in g])
    add("edges and traps", t)

    # 2. long corridors: serpentine + 3-wide short
    t = [serpentine(rng, 25, 2000)]
    g = [["."] * 300 for _ in range(3)]
    for i in range(3):
        for j in range(300):
            if rng.random() < 0.05:
                g[i][j] = "#"
    g[0][0] = "S"
    g[2][299] = "E"
    t.append(["".join(row) for row in g])
    t.append(serpentine(rng, 6, 800))
    t.append(serpentine(rng, 40, 400))
    add("long corridors", t)

    # 3. looped mazes: perfect + opened walls
    t = [perfect(rng, 30, 30, 0.10) for _ in range(3)]
    t.append(perfect(rng, 120, 120, 0.05))
    t.append(perfect(rng, 40, 200, 0.08))
    add("looped mazes", t)

    # 4. many shortest paths of equal length
    t = []
    g = [["."] * 120 for _ in range(120)]
    g[0][0] = "S"
    g[-1][-1] = "E"
    t.append(["".join(row) for row in g])
    g = [["."] * 300 for _ in range(300)]
    for i in range(0, 300, 2):
        for j in range(0, 300, 2):
            g[i][j] = "#"
    g[0][0] = "S"
    g[-1][-1] = "E"
    t.append(["".join(row) for row in g])
    t.append(rooms_with_doors(rng, 8, 8))
    t.append(rooms_with_doors(rng, 20, 20, 0.3))
    g = [["."] * 80 for _ in range(80)]
    for i in range(80):
        for j in range(80):
            if rng.random() < 0.02:
                g[i][j] = "#"
    g[0][0] = "S"
    g[-1][-1] = "E"
    t.append(["".join(row) for row in g])
    add("many shortest paths", t)

    # 5. many small mazes + one or two large ~37% walls
    t = [random_maze(rng, rng.randint(1, 15), rng.randint(1, 15),
                    rng.choice([0.0, 0.1, 0.2, 0.37]), rng.random() < 0.5)
         for _ in range(12)]
    t.append(random_maze(rng, 350, 350, 0.37))
    t.append(random_maze(rng, 300, 500, 0.37))
    add("many small mazes", t)

    # 6. mixed kinds
    t = [random_maze(rng, 50, 50, 0.2),
         perfect(rng, 25, 25),
         serpentine(rng, 5, 500),
         rooms_with_doors(rng, 6, 6),
         random_maze(rng, 70, 70, 0.5),
         random_maze(rng, 300, 300, 0.3)]
    add("mixed kinds", t)

    # 7. no path or nearly none
    t = []
    g = [["."] * 60 for _ in range(30)]
    for j in range(60):
        g[15][j] = "#"
    g[0][0] = "S"
    g[-1][-1] = "E"
    t.append(["".join(row) for row in g])
    g = [["."] * 60 for _ in range(60)]
    for j in range(60):
        g[j][j] = "#"  # diagonal wall touching only at corners
    g[0][0] = "S"
    g[-1][-1] = "E"
    t.append(["".join(row) for row in g])
    g = [["#"] * 40 for _ in range(40)]
    for i in range(40):
        for j in range(40):
            if rng.random() < 0.6:
                g[i][j] = "#"
    g[0][0] = "S"
    g[-1][-1] = "E"
    t.append(["".join(row) for row in g])
    # E inside a closed rectangle with one door
    g = [["."] * 30 for _ in range(30)]
    for i in range(8, 22):
        for j in range(8, 22):
            g[i][j] = "#"
    g[12][12] = "."
    g[12][13] = "E"
    g[13][13] = "."
    g[0][0] = "S"
    t.append(["".join(row) for row in g])
    # large maze with a full wall line and one gap
    g = [["."] * 500 for _ in range(500)]
    for j in range(500):
        g[250][j] = "#"
    g[250][250] = "."
    g[0][0] = "S"
    g[-1][-1] = "E"
    t.append(["".join(row) for row in g])
    add("no path, or nearly none", t)

    # 8. open grids
    t = []
    g = [["."] * 500 for _ in range(500)]
    t.append(ends(g))
    g = [["."] * 150 for _ in range(150)]
    for i in range(150):
        for j in range(150):
            if rng.random() < 0.015:
                g[i][j] = "#"
    t.append(ends(g))
    t.append(ends([["." if (i % 2 or j % 2) else "#" for j in range(200)] for i in range(200)]))
    t.append(ends([["." if (i % 3 or j % 3) else "#" for j in range(100)] for i in range(100)]))
    add("open grids", t)

    # 9. perfect mazes: one ~315k-cell grid (>300k, <=400k) plus tiny ones
    t = [perfect(rng, 280, 280),
         perfect(rng, 10, 10),
         perfect(rng, 20, 20),
         perfect(rng, 30, 30)]
    add("perfect mazes", t)

    # 10. random walls
    t = [random_maze(rng, 300, 300, 0.12),
         random_maze(rng, 300, 300, 0.25),
         random_maze(rng, 200, 400, 0.35),
         random_maze(rng, 150, 300, 0.2),
         random_maze(rng, 20, 20, 0.3),
         random_maze(rng, 30, 50, 0.12),
         random_maze(rng, 40, 40, 0.25),
         random_maze(rng, 50, 60, 0.35)]
    add("random walls", t)

    return tests


def main():
    tests = build_tests()
    total_mazes = sum(len(m) for _, m in tests)
    print(f"tests: {len(tests)}   mazes: {total_mazes}\n")
    print(f"{'test':26} {'mazes':>5} {'cells':>9} {'time(s)':>8} {'cap 1.9s':>9}  verify")
    all_ok = True
    for name, mazes in tests:
        data = "\n\n".join("\n".join(m) for m in mazes) + "\n"
        cells = sum(len(m) * len(m[0]) for m in mazes)
        t0 = time.perf_counter()
        got = entry.solve(data)
        dt = time.perf_counter() - t0

        ok = True
        for m, g in zip(mazes, got):
            exp = str(reference(m))
            if g != exp:
                ok = False
                print(f"  MISMATCH in {name}: got {g}, expected {exp} ({len(m)}x{len(m[0])})")
                break
        all_ok &= ok
        flag = "OK" if ok else "FAIL"
        print(f"{name:26} {len(mazes):5d} {cells:9d} {dt:8.3f} {dt < 1.9!s:>9}  {flag}")

    # stress: the brief's absolute bounds (2000 rows/cols, <=400k cells)
    print("\nstress at the brief's absolute bounds (400k cells):")
    for label, maze in [
        ("200x2000 open", ["S" + "." * 1999] + ["." * 2000 for _ in range(198)] + ["." * 1999 + "E"]),
        ("200x2000, 30% walls", None),
    ]:
        if maze is None:
            r2 = random.Random(77)
            g = [["#" if r2.random() < 0.30 else "." for _ in range(2000)] for _ in range(200)]
            g[0][0] = "S"
            g[-1][-1] = "E"
            maze = ["".join(row) for row in g]
        t0 = time.perf_counter()
        got = entry.solve("\n".join(maze) + "\n")
        dt = time.perf_counter() - t0
        exp = str(reference(maze))
        print(f"  {label:24} cells={len(maze)*len(maze[0]):7d} time={dt:6.3f}s ok={got[0] == exp}")

    # end-to-end subprocess on the largest test (includes interpreter start-up)
    biggest = max(tests, key=lambda t: sum(len(m) * len(m[0]) for m in t[1]))
    data = "\n\n".join("\n".join(m) for m in biggest[1]) + "\n"
    t0 = time.perf_counter()
    import subprocess
    r = subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "main.py")],
                       input=data, capture_output=True, text=True)
    e2e = time.perf_counter() - t0
    print(f"\nlargest test: {biggest[0]} — subprocess e2e {e2e:.3f}s (rc={r.returncode})")
    if r.returncode != 0:
        print(r.stderr[-2000:])
        all_ok = False

    print("\nRESULT:", "PASS" if all_ok else "FAIL")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
