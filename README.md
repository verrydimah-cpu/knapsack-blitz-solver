# knapsack-blitz-solver

[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313) [![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/verrydimah-cpu/knapsack-blitz-solver/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313) [![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/verrydimah-cpu/knapsack-blitz-solver/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

Exact 0/1 knapsack batch solver in pure Python 3.13 (standard library
only), built for the make.fun "0/1 Knapsack Blitz" bounty.

## How it works

The program reads one batch from `/input/<id>.in` (first line `T`, then
per case `N W` followed by `N` lines of `weight value`) and writes the
maximum total value per case, one per line, to `/output/<id>.out`.

Each case is solved by the cheapest exact method for its shape:

- **Everything fits** — if the usable items' total weight is at most
  `W`, the answer is their total value.
- **Meet in the middle** (`n <= 34` usable items) — Pareto frontier of
  each half, combined with binary search; subset enumeration as a
  fallback if a half frontier explodes.
- **Small capacity, many items** — only the best `floor(W/w)` values
  per weight can ever be taken, so the rest are pruned before a
  capacity DP.
- **Small total value** — DP over values (minimum weight per value).
- **Otherwise** — Pareto-frontier DP over nondominated
  (weight, value) pairs, heaviest items first, aborting to a capacity
  DP if the frontier grows past the point where that DP is cheaper.

Items heavier than `W` and items of value 0 are filtered out first, and
the input is parsed in one `map(int, data.split())` pass.

## Run

```sh
python3 main.py            # reads /input/<id>.in, writes /output/<id>.out
python3 main.py in.txt out.txt   # explicit paths, for local testing
```

## License

MIT — see [LICENSE](LICENSE).
