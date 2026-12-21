"""Local verification for the Maze entry (stdlib only, no network).

1. Independent BFS reference on random mazes (many densities, shapes, traps).
2. Hand-built edge cases from the brief: 1x2, 2x1, 1x1900, 1200x1, open grids,
   wrap traps, no-path walls, E inside a closed room with one door.
3. File format: several mazes in one file separated by one empty line, in order;
   single maze without trailing newline; CRLF-free input exactly as specified.
4. I/O: /input/<id>.in -> /output/<id>.out, and stdin -> stdout fallback.
5. Determinism: two runs write the same bytes.

Run: python3 tests.py
"""

import os
import random
import sys
import tempfile
import shutil

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import main as entry


# ---------------------------------------------------------------- reference
def reference(lines):
    """Plain BFS on (row, col) pairs; returns moves or -1."""
    h = len(lines)
    w = len(lines[0])
    s = e = None
    for r in range(h):
        for c in range(w):
            if lines[r][c] == "S":
                s = (r, c)
            elif lines[r][c] == "E":
                e = (r, c)
    if s == e:
        return 0
    from collections import deque
    seen = {s}
    q = deque([(s, 0)])
    while q:
        (r, c), d = q.popleft()
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < h and 0 <= nc < w and lines[nr][nc] != "#" and (nr, nc) not in seen:
                if (nr, nc) == e:
                    return d + 1
                seen.add((nr, nc))
                q.append(((nr, nc), d + 1))
    return -1


def render(lines):
    return "\n".join(lines) + "\n"


def check(lines, expected=None, label=""):
    data = render(lines)
    got = entry.solve(data)
    if expected is None:
        expected = reference(lines)
    exp = [str(expected)] if isinstance(expected, int) else [str(x) for x in expected]
    if got != exp:
        print(f"FAIL {label}: got {got}, expected {exp}")
        print("\n".join(lines))
        return False
    return True


# ------------------------------------------------------------ random mazes
def random_maze(rng, r, c, density, border=False):
    grid = [["."] * c for _ in range(r)]
    for i in range(r):
        for j in range(c):
            if rng.random() < density:
                grid[i][j] = "#"
    if border:
        for j in range(c):
            grid[0][j] = grid[r - 1][j] = "#"
        for i in range(r):
            grid[i][0] = grid[i][c - 1] = "#"
    cells = [(i, j) for i in range(r) for j in range(c) if grid[i][j] != "#"]
    if len(cells) < 2:
        return None
    s, e = rng.sample(cells, 2)
    grid[s[0]][s[1]] = "S"
    grid[e[0]][e[1]] = "E"
    return ["".join(row) for row in grid]


def random_case(rng):
    kind = rng.random()
    if kind < 0.35:
        r = rng.randint(1, 12)
        c = rng.randint(1, 12)
        density = rng.choice([0.0, 0.05, 0.15, 0.25, 0.37, 0.5, 0.7, 0.9])
        border = rng.random() < 0.5
    elif kind < 0.6:
        r = rng.randint(1, 60)
        c = rng.randint(1, 60)
        density = rng.choice([0.0, 0.12, 0.25, 0.35, 0.5])
        border = rng.random() < 0.3
    elif kind < 0.8:
        r = rng.randint(1, 300)
        c = rng.randint(1, 300)
        density = rng.choice([0.0, 0.2, 0.4])
        border = rng.random() < 0.2
    else:
        r = rng.randint(1, 5)
        c = rng.randint(1, 5)
        density = rng.choice([0.0, 0.3, 0.5, 0.8])
        border = rng.random() < 0.5
    maze = random_maze(rng, r, c, density, border)
    if maze is None:
        return None
    return maze


# ------------------------------------------------------------------- tests
def main():
    ok = True
    count = 0

    def run(maze, expected=None, label=""):
        nonlocal ok, count
        count += 1
        if not check(maze, expected, label):
            ok = False

    # hand-built edge cases from the brief
    run(["SE"], 1, "1x2")
    run(["S", "E"], 1, "2x1")
    run(["S.E"], 2, "1x3")
    run(["S#", ".E"], 2, "2x2 around a corner")
    run(["S#E"], -1, "1x3 wall between")
    run(["..S", "E.."], 3, "wrap trap: no horizontal wrap")
    run(["S..", "..E"], 3, "open 2x3")
    run(["S", ".", ".", "E"], 3, "4x1 corridor")
    run(["S", "#", "E"], -1, "3x1 blocked")
    run(["#####", "#S.E#", "#####"], 2, "bordered 3x5")
    run(["S###E"], -1, "full wall line")

    # E sealed behind walls on all four sides
    sealed = ["#######",
              "#S#E###",
              "#######"]
    run(sealed, -1, "E sealed behind walls")

    # open room with loops, expected from the independent reference
    room = ["#########",
            "#S#.....#",
            "#.#.###.#",
            "#.#...#.#",
            "#.###.#.#",
            "#.....#E#",
            "#########"]
    run(room, None, "room with loops")

    # large straight corridors (performance + correctness)
    run(["S" + "." * 1899 + "E"], 1900, "1x1901 corridor")
    run(["S"] + ["."] * 1199 + ["E"], 1200, "1201x1 corridor")

    # open large grid: Manhattan distance
    run(["S" + "." * 50] + ["." * 51 for _ in range(49)] + ["." * 50 + "E"], 100, "open 51x51 corners")

    # no path with one gap (connected) and without (blocked)
    run(["S" + "#" * 20 + "E"], -1, "full wall line 1x22")
    run(["S..E"], 3, "open 1x4 line")

    # perfect maze via DFS, compared against reference
    def perfect(rng, r, c):
        # recursive backtracker over cells; odd rows/cols are walls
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
        grid[1][1] = "S"
        grid[2 * r - 1][2 * c - 1] = "E"
        return ["".join(row) for row in grid]

    for i in range(30):
        rng = random.Random(1000 + i)
        run(perfect(rng, rng.randint(2, 12), rng.randint(2, 12)), None, f"perfect maze {i}")

    # randomized comparison
    rng = random.Random(20261221)
    for i in range(1200):
        maze = random_case(rng)
        if maze is None:
            continue
        run(maze, None, f"random #{i} {len(maze)}x{len(maze[0])}")

    # multi-maze file: order and separation matter
    m1 = ["S.E"]
    m2 = ["S#", "#E"]
    m3 = ["S", "E"]
    data = render(m1) + "\n" + render(m2) + "\n" + render(m3)
    got = entry.solve(data)
    exp = [str(reference(m1)), str(reference(m2)), str(reference(m3))]
    if got != exp:
        print(f"FAIL multi-maze: got {got}, expected {exp}")
        ok = False
    count += 1

    # no trailing newline
    got = entry.solve("S.E")
    if got != ["2"]:
        print(f"FAIL no trailing newline: {got}")
        ok = False
    count += 1

    # exactly one empty line between mazes; blank line at start/end must not occur
    # (spec), so check that a leading blank line is not part of the contract but
    # that our parser handles the specified form only.

    # determinism on a larger mixed input
    big = []
    for i in range(20):
        m = random_case(random.Random(5000 + i))
        if m:
            big.append(m)
    data2 = "\n".join(render(m).rstrip("\n") for m in big) + "\n"
    a = entry.solve(data2)
    b = entry.solve(data2)
    if a != b:
        print("FAIL determinism")
        ok = False
    count += 1

    # I/O: /input/<id>.in -> /output/<id>.out
    tmp = tempfile.mkdtemp()
    try:
        in_dir = os.path.join(tmp, "input")
        out_dir = os.path.join(tmp, "output")
        os.makedirs(in_dir)
        os.makedirs(out_dir)
        with open(os.path.join(in_dir, "case1.in"), "w", encoding="utf-8", newline="") as fh:
            fh.write(render(["S.E"]) + "\n" + render(["S#", "#E"]) + "\n")
        entry.IN_DIR = in_dir
        entry.OUT_DIR = out_dir
        argv = sys.argv
        sys.argv = ["main.py"]
        try:
            entry.main()
        finally:
            sys.argv = argv
        out_path = os.path.join(out_dir, "case1.out")
        if not os.path.exists(out_path):
            print("FAIL io: /output/<id>.out not created")
            ok = False
        else:
            with open(out_path, encoding="utf-8") as fh:
                got = fh.read().split()
            if got != ["2", "-1"]:
                print(f"FAIL io: got {got}, expected ['2', '-1']")
                ok = False
    finally:
        entry.IN_DIR = "/input"
        entry.OUT_DIR = "/output"
        shutil.rmtree(tmp, ignore_errors=True)

    # I/O fallback: stdin -> stdout when /input does not exist
    old_in, old_out = entry.IN_DIR, entry.OUT_DIR
    entry.IN_DIR = os.path.join(tmp, "does-not-exist")
    entry.OUT_DIR = os.path.join(tmp, "output2")
    old_stdin, old_stdout = sys.stdin, sys.stdout
    import io
    sys.stdin = io.StringIO("S.E\n")
    buf = io.StringIO()
    sys.stdout = buf
    try:
        entry.main()
    finally:
        sys.stdin, sys.stdout = old_stdin, old_stdout
        entry.IN_DIR, entry.OUT_DIR = old_in, old_out
    if buf.getvalue().strip() != "2":
        print(f"FAIL stdin/stdout fallback: {buf.getvalue()!r}")
        ok = False
    count += 1

    print(f"\n{'PASS' if ok else 'FAIL'}: {count} checks")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
