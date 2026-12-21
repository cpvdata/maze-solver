"""Fastest Python 3.13 Maze Shortest-Path Solver (make.fun).

Input (one test): /input/<id>.in holds one or more mazes separated by one
empty line; each maze is a rectangular grid of '#', '.', 'S' and 'E'. Output:
/output/<id>.out with one integer per maze (fewest moves S->E, or -1).

Falls back to stdin/stdout when /input is absent (local runs).

Algorithm: bidirectional breadth-first search, one level at a time, always
expanding the smaller frontier, over a flat byte grid padded with a wall
border so neighbours need no bounds checks. Stops once the sum of the two
searched depths reaches the best meeting found (optimal, unweighted).

Standard library only. Python 3.13 compatible.
"""

import os
import sys

IN_DIR = "/input"
OUT_DIR = "/output"

# "#" -> 1 (wall), everything else (., S, E) -> 0 (open)
_OPEN = bytes(1 if b == 35 else 0 for b in range(256))


def parse(data):
    """Split the input into (grid, width, start, goal) tuples.

    grid is a flat bytearray of 0/1 with a one-cell wall border; index = r*width+c.
    """
    mazes = []
    for block in data.rstrip("\n").split("\n\n"):
        lines = block.split("\n")
        c = len(lines[0])
        w = c + 2
        h = len(lines) + 2
        grid = bytearray(b"\x01") * (w * h)
        start = goal = -1
        for r, line in enumerate(lines, 1):
            raw = line.encode()
            row = r * w
            grid[row + 1:row + 1 + c] = raw.translate(_OPEN)
            p = raw.find(b"S")
            if p >= 0:
                start = row + 1 + p
            p = raw.find(b"E")
            if p >= 0:
                goal = row + 1 + p
        mazes.append((grid, w, start, goal))
    return mazes


def shortest(grid, w, start, goal):
    """Fewest moves from start to goal, or -1. Bidirectional level BFS."""
    n = len(grid)
    ds = [-1] * n
    de = [-1] * n
    ds[start] = 0
    de[goal] = 0
    fs = [start]
    fe = [goal]
    depth_s = depth_e = 0
    best = -1

    while fs and fe:
        if len(fs) <= len(fe):
            nxt = []
            d = depth_s + 1
            for u in fs:
                b = u * w
                v = u - w
                if ds[v] < 0 and grid[v] == 0:
                    ds[v] = d
                    nxt.append(v)
                v = u + w
                if ds[v] < 0 and grid[v] == 0:
                    ds[v] = d
                    nxt.append(v)
                v = u - 1
                if ds[v] < 0 and grid[v] == 0:
                    ds[v] = d
                    nxt.append(v)
                v = u + 1
                if ds[v] < 0 and grid[v] == 0:
                    ds[v] = d
                    nxt.append(v)
            fs = nxt
            depth_s = d
            for v in fs:
                dv = de[v]
                if dv >= 0:
                    cand = ds[v] + dv
                    if best < 0 or cand < best:
                        best = cand
        else:
            nxt = []
            d = depth_e + 1
            for u in fe:
                v = u - w
                if de[v] < 0 and grid[v] == 0:
                    de[v] = d
                    nxt.append(v)
                v = u + w
                if de[v] < 0 and grid[v] == 0:
                    de[v] = d
                    nxt.append(v)
                v = u - 1
                if de[v] < 0 and grid[v] == 0:
                    de[v] = d
                    nxt.append(v)
                v = u + 1
                if de[v] < 0 and grid[v] == 0:
                    de[v] = d
                    nxt.append(v)
            fe = nxt
            depth_e = d
            for v in fe:
                dv = ds[v]
                if dv >= 0:
                    cand = dv + de[v]
                    if best < 0 or cand < best:
                        best = cand

        if best >= 0 and depth_s + depth_e >= best:
            break

    return best


def solve(data):
    if "\r" in data:  # the brief forbids CR, but tolerate CRLF input
        data = data.replace("\r\n", "\n").replace("\r", "\n")
    return [str(shortest(*t)) for t in parse(data)]


def main():
    data = None
    if os.path.isdir(IN_DIR):
        try:
            files = [f for f in os.listdir(IN_DIR)
                     if f.endswith(".in") and os.path.isfile(os.path.join(IN_DIR, f))]
            if not files:
                files = [f for f in os.listdir(IN_DIR)
                         if os.path.isfile(os.path.join(IN_DIR, f))]
        except OSError:
            files = []
        if files:
            src = os.path.join(IN_DIR, files[0])
            with open(src, "r", encoding="utf-8", newline="") as fh:
                data = fh.read()
            answers = solve(data)
            try:
                os.makedirs(OUT_DIR, exist_ok=True)
                dst = os.path.join(OUT_DIR, os.path.splitext(files[0])[0] + ".out")
                with open(dst, "w", encoding="utf-8", newline="") as fh:
                    fh.write("\n".join(answers) + "\n")
                return
            except OSError:
                pass

    if data is None:
        data = sys.stdin.read()
    sys.stdout.write("\n".join(solve(data)) + "\n")


if __name__ == "__main__":
    main()
