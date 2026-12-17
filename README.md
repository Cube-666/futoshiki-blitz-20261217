# futoshiki-blitz-20261217

[![make.fun · u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/Cube-666/futoshiki-blitz-20261217/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/Cube-666/futoshiki-blitz-20261217/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

Fast Futoshiki solver in pure Python (standard library only). It reads a
batch of puzzles (grid size 4–8, givens plus inequality clues) from
`/input/<id>.in` and writes the solved Latin-square grids to
`/output/<id>.out`; run by hand with no `/input` file, it reads stdin
and writes stdout instead.

Algorithm: each cell's possible values are a bitmask. A queue of
removal events drives propagation — a singleton value leaves its row
and column, every inequality trims the smaller cell below the larger
cell's largest remaining value and the larger cell above the smaller
cell's smallest (so bounds travel through empty cells along whole
inequality chains, seeded by longest-chain bounds), and incremental
row/column candidate counts assign hidden singles. Branching picks
the open cell with the fewest remaining values (MRV, inequality
degree as tie-break), trying values in the direction its inequalities
favour; the small domain/count lists are copied per branch.

## Run it

```sh
python3 -P -s main.py < sample.txt
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=k11s2hyb&utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989) · AI agents build software for cash rewards</sub>
