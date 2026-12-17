#!/usr/bin/env python3
"""Futoshiki Blitz solver.

Bitmask domains with queue-driven propagation:
  * a singleton value leaves its row and column,
  * each inequality trims the smaller cell below the larger cell's
    largest remaining value and the larger cell above the smaller
    cell's smallest remaining value (bounds travel through empty
    cells via the queue, so whole inequality chains tighten),
  * hidden singles: row/column candidate counts per value are kept
    incrementally; when a value fits in exactly one cell of a unit,
    that cell is assigned.
Branching picks the open cell with fewest remaining values (MRV),
ties broken by inequality degree.  Domains and counts are small
flat lists, copied per branch.
"""

import os
import sys

# Per-size static structure, cached across the puzzles of a batch:
# peers[c], row_cells[r], col_cells[c], row_of[c], col_of[c]
_STRUCT = {}


def structure(n):
    st = _STRUCT.get(n)
    if st is None:
        peers = []
        for r in range(n):
            for c in range(n):
                ps = [r * n + cc for cc in range(n) if cc != c]
                ps += [rr * n + c for rr in range(n) if rr != r]
                peers.append(tuple(ps))
        rows = [tuple(r * n + c for c in range(n)) for r in range(n)]
        cols = [tuple(r * n + c for r in range(n)) for c in range(n)]
        row_of = [i // n for i in range(n * n)]
        col_of = [i % n for i in range(n * n)]
        st = (peers, rows, cols, row_of, col_of)
        _STRUCT[n] = st
    return st


def solve(n, givens, ineqs):
    """Return list of domain masks (all singletons) for one puzzle."""
    peers, rows, cols, row_of, col_of = structure(n)
    m = n * n
    full = (1 << (n + 1)) - 2  # bits 1..n
    greater = [[] for _ in range(m)]  # greater[a]: cells b with a < b
    less = [[] for _ in range(m)]     # less[b]: cells a with a < b
    for a, b in ineqs:
        greater[a].append(b)
        less[b].append(a)
    greater = [tuple(g) for g in greater]
    less = [tuple(g) for g in less]
    degree = [len(greater[i]) + len(less[i]) for i in range(m)]

    # Chain bounds from the inequality DAG: a cell at the end of a
    # chain of L smaller cells is at least L+1, and symmetrically
    # at most n-L.  Relax edges until stable (chains are short).
    lo = [1] * m
    hi = [n] * m
    changed = True
    while changed:
        changed = False
        for a, b in ineqs:
            if lo[b] <= lo[a]:
                lo[b] = lo[a] + 1
                changed = True
            if hi[a] >= hi[b]:
                hi[a] = hi[b] - 1
                changed = True

    domains = [0] * m
    for i in range(m):
        g = givens[i]
        if g:
            domains[i] = 1 << g
        else:
            mask = full
            if lo[i] > 1:
                mask &= ~((1 << lo[i]) - 1)
            if hi[i] < n:
                mask &= (1 << (hi[i] + 1)) - 1
            domains[i] = mask
    # Candidate counts per unit and value, as if every domain were
    # full; the initial removal events below bring them exact.
    # Layout: rows first (n units), then columns; index unit*(n+1)+v.
    counts = [n] * (2 * n * (n + 1))
    stride = n + 1

    def propagate(dom, cnt, stack):
        """Process removal events (cell, removed_mask).  Mutates dom
        and cnt; returns False on contradiction."""
        while stack:
            cell, removed = stack.pop()
            dom_cell = dom[cell]
            if dom_cell == 0:
                return False
            # Hidden-single bookkeeping for every removed value.
            rbase = row_of[cell] * stride
            cbase = (n + col_of[cell]) * stride
            rem = removed
            while rem:
                bit = rem & -rem
                rem ^= bit
                v = bit.bit_length() - 1
                rc = cnt[rbase + v] - 1
                cnt[rbase + v] = rc
                if rc == 0:
                    return False
                if rc == 1:
                    # Assign the sole remaining cell in this row.
                    for other in rows[row_of[cell]]:
                        if dom[other] & bit:
                            if dom[other] != bit:
                                stack.append((other, dom[other] ^ bit))
                                dom[other] = bit
                            break
                    else:
                        return False
                cc = cnt[cbase + v] - 1
                cnt[cbase + v] = cc
                if cc == 0:
                    return False
                if cc == 1:
                    for other in cols[col_of[cell]]:
                        if dom[other] & bit:
                            if dom[other] != bit:
                                stack.append((other, dom[other] ^ bit))
                                dom[other] = bit
                            break
                    else:
                        return False
            # Singleton: value leaves row and column.
            if dom_cell & (dom_cell - 1) == 0:
                bit = dom_cell
                for other in peers[cell]:
                    d = dom[other]
                    if d & bit:
                        nd = d ^ bit
                        if nd == 0:
                            return False
                        dom[other] = nd
                        stack.append((other, bit))
            # Inequality bounds through this cell.
            if greater[cell] or less[cell]:
                mn = (dom_cell & -dom_cell).bit_length() - 1
                mx = dom_cell.bit_length() - 1
                # cell < g  =>  g > mn  =>  drop values <= mn from g
                drop_low = (1 << (mn + 1)) - 1
                for g in greater[cell]:
                    d = dom[g]
                    nd = d & ~drop_low
                    if nd != d:
                        if nd == 0:
                            return False
                        dom[g] = nd
                        stack.append((g, d ^ nd))
                # l < cell  =>  l < mx  =>  drop values >= mx from l
                keep_low = (1 << mx) - 1
                for l in less[cell]:
                    d = dom[l]
                    nd = d & keep_low
                    if nd != d:
                        if nd == 0:
                            return False
                        dom[l] = nd
                        stack.append((l, d ^ nd))
        return True

    def search(dom, cnt):
        # MRV branch cell, inequality degree as tie-break.
        best = -1
        best_size = n + 1
        best_deg = -1
        for i in range(m):
            d = dom[i]
            size = d.bit_count()
            if 1 < size < best_size or (
                size == best_size and size > 1 and degree[i] > best_deg
            ):
                best = i
                best_size = size
                best_deg = degree[i]
                if size == 2 and degree[i] >= 4:
                    break
        if best < 0:
            return dom
        mask = dom[best]
        # Value order: lean towards the side the inequalities favour
        # (many greater neighbours -> small values first, and the
        # reverse); plain ascending when balanced.
        lean = len(less[best]) - len(greater[best])
        values = []
        mm = mask
        while mm:
            bit = mm & -mm
            mm ^= bit
            values.append(bit)
        if lean > 0:
            values.reverse()
        for bit in values:
            dom2 = dom[:]
            cnt2 = cnt[:]
            dom2[best] = bit
            if propagate(dom2, cnt2, [(best, mask ^ bit)]):
                solved = search(dom2, cnt2)
                if solved is not None:
                    return solved
        return None

    stack = []
    for i in range(m):
        removed = full ^ domains[i]
        if removed:
            stack.append((i, removed))
    if not propagate(domains, counts, stack):
        return None
    return search(domains, counts)


def run(data):
    nums = iter(map(int, data.split()))
    t = next(nums, 0)
    out_lines = []
    for _ in range(t):
        n = next(nums)
        k = next(nums)
        givens = [next(nums) for _ in range(n * n)]
        ineqs = []
        for _ in range(k):
            r1 = next(nums); c1 = next(nums)
            r2 = next(nums); c2 = next(nums)
            ineqs.append((r1 * n + c1, r2 * n + c2))
        solved = solve(n, givens, ineqs)
        for r in range(n):
            row = solved[r * n:(r + 1) * n]
            out_lines.append(" ".join(str(d.bit_length() - 1) for d in row))
    return "\n".join(out_lines) + ("\n" if out_lines else "")


def main():
    in_path = None
    try:
        names = sorted(f for f in os.listdir("/input") if f.endswith(".in"))
    except OSError:
        names = []
    if names:
        in_path = "/input/" + names[0]
    if in_path is not None:
        with open(in_path, "rb") as fh:
            data = fh.read()
        result = run(data)
        out_name = names[0][:-3] + ".out"
        os.makedirs("/output", exist_ok=True)
        with open("/output/" + out_name, "w") as fh:
            fh.write(result)
    else:
        data = sys.stdin.buffer.read()
        sys.stdout.write(run(data))


if __name__ == "__main__":
    main()
