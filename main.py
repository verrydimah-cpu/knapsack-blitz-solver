"""Exact 0/1 knapsack batch solver.

Reads one batch file /input/<id>.in and writes /output/<id>.out, one
maximum total value per case.  Optional argv paths override the defaults
for local testing.

Method per case (chosen adaptively, always exact):
  * every usable item fits        -> sum of usable values
  * n <= 34 usable items          -> meet in the middle: Pareto frontier
                                     of each half, combined by binary
                                     search (subset enumeration fallback
                                     if a half frontier explodes)
  * small capacity, many items    -> keep only the best floor(W/w) values
                                     per weight, then capacity DP
  * total value below capacity    -> DP over values (min weight per value)
  * otherwise                     -> Pareto-frontier DP (nondominated
                                     weight/value pairs, heaviest items
                                     first); if the frontier grows so
                                     large that a capacity DP would be
                                     cheaper, abort and run that instead
"""

import os
import sys
from bisect import bisect_right


def frontier(items, capacity, alt_cost):
    """Pareto frontier of subset (weight, value) pairs within capacity.

    Returns (weights, values) with weights ascending and values strictly
    increasing, or None if the frontier grew large enough that finishing
    it would cost more than an alternative method costing alt_cost
    (roughly, in DP-cell units).
    """
    ws = [0]
    vs = [0]
    sentinel = capacity + 1
    total = len(items)
    for idx, (w, v) in enumerate(items):
        # Shifted frontier: take this item on top of earlier subsets.
        k = bisect_right(ws, capacity - w)
        sw = [x + w for x in ws[:k]]
        sv = [y + v for y in vs[:k]]
        # Sentinels (appended in place; the old lists are discarded
        # below) keep the merge loop free of bounds checks.
        sw.append(sentinel)
        sv.append(-1)
        la = len(ws)
        ws.append(sentinel)
        vs.append(-1)
        # Merge the two weight-sorted lists, keeping only pairs whose
        # value beats every lighter pair (the nondominated ones).
        nws = []
        nvs = []
        aw = nws.append
        av = nvs.append
        i = 0
        j = 0
        best = -1
        while i < la or j < k:
            a = ws[i]
            b = sw[j]
            if a < b:
                cw = a
                cv = vs[i]
                i += 1
            elif b < a:
                cw = b
                cv = sv[j]
                j += 1
            else:
                cw = a
                x = vs[i]
                y = sv[j]
                cv = x if x >= y else y
                i += 1
                j += 1
            if cv > best:
                aw(cw)
                av(cv)
                best = cv
        ws = nws
        vs = nvs
        remaining = total - idx - 1
        if remaining and 3 * len(ws) * remaining > alt_cost:
            return None
    return ws, vs


def subsets_frontier(items, capacity):
    """Frontier of one half by enumerating every subset (fallback)."""
    pairs = [(0, 0)]
    for w, v in items:
        pairs += [(pw + w, pv + v) for pw, pv in pairs if pw + w <= capacity]
    pairs.sort()
    ws = []
    vs = []
    aw = ws.append
    av = vs.append
    best = -1
    for w, v in pairs:
        if v > best:
            aw(w)
            av(v)
            best = v
    return ws, vs


def meet_in_the_middle(items, capacity):
    items = sorted(items, reverse=True)
    half = len(items) // 2
    left = items[:half]
    right = items[half:]
    fa = frontier(left, capacity, (1 << len(left)) * 16)
    if fa is None:
        fa = subsets_frontier(left, capacity)
    fb = frontier(right, capacity, (1 << len(right)) * 16)
    if fb is None:
        fb = subsets_frontier(right, capacity)
    # Iterate over the smaller frontier, binary-search the other.
    if len(fa[0]) > len(fb[0]):
        fa, fb = fb, fa
    bws, bvs = fb
    best = 0
    for w, v in zip(fa[0], fa[1]):
        cand = v + bvs[bisect_right(bws, capacity - w) - 1]
        if cand > best:
            best = cand
    return best


def dp_capacity(items, capacity):
    """DP over capacities: dp[c] = best value with weight exactly c."""
    neg = -10 ** 18
    dp = [neg] * (capacity + 1)
    dp[0] = 0
    cur = 0
    for w, v in items:  # caller sorts by weight ascending
        cur += w
        if cur > capacity:
            cur = capacity
        dp[w:cur + 1] = [a if a >= b + v else b + v
                         for a, b in zip(dp[w:cur + 1], dp)]
    return max(dp)


def dp_value(items, capacity, total_value):
    """DP over values: dp[t] = minimum weight achieving value exactly t."""
    inf = capacity + 1
    dp = [inf] * (total_value + 1)
    dp[0] = 0
    cur = 0
    # Ascending value keeps the active slice short early on; sorting
    # swapped tuples also orders equal values by ascending weight.
    for v, w in sorted((v, w) for w, v in items):
        cur += v
        dp[v:cur + 1] = [a if a <= b + w else b + w
                         for a, b in zip(dp[v:cur + 1], dp)]
    t = total_value
    while dp[t] > capacity:
        t -= 1
    return t


def prune_by_weight(items, capacity):
    """Drop items that can never be taken: for weight w at most
    floor(capacity / w) items of that weight fit, so keep only the
    highest values among them."""
    groups = [[] for _ in range(capacity + 1)]
    for w, v in items:
        groups[w].append(v)
    out = []
    extend = out.extend
    for w in range(1, capacity + 1):
        values = groups[w]
        if values:
            values.sort(reverse=True)
            extend((w, v) for v in values[:capacity // w])
    return out


def solve_case(items, capacity, total_weight, total_value):
    if total_weight <= capacity:
        return total_value
    n = len(items)
    if n <= 34:
        return meet_in_the_middle(items, capacity)
    if capacity <= 500 and n > 8 * capacity:
        pruned = prune_by_weight(items, capacity)
        if len(pruned) * capacity <= 2_000_000:
            # pruned is already in ascending weight order
            return dp_capacity(pruned, capacity)
    if total_value < capacity and n * total_value <= 4_000_000:
        return dp_value(items, capacity, total_value)
    result = frontier(sorted(items, reverse=True), capacity, n * capacity)
    if result is not None:
        return result[1][-1]
    return dp_capacity(sorted(items), capacity)


def main():
    argv = sys.argv
    if len(argv) > 1:
        in_path = argv[1]
        out_path = argv[2] if len(argv) > 2 else argv[1] + ".out"
    else:
        names = sorted(name for name in os.listdir("/input")
                       if name.endswith(".in"))
        name = names[0]
        in_path = "/input/" + name
        out_path = "/output/" + name[:-3] + ".out"
    with open(in_path, "rb") as fh:
        nums = list(map(int, fh.read().split()))
    answers = []
    append = answers.append
    if nums:
        t = nums[0]
        i = 1
        for _ in range(t):
            n = nums[i]
            capacity = nums[i + 1]
            i += 2
            end = i + 2 * n
            if n == 0 or capacity == 0:
                append(0)
                i = end
                continue
            weights = nums[i:end:2]
            values = nums[i + 1:end:2]
            i = end
            if max(weights) <= capacity:
                total_weight = sum(weights)
                if total_weight <= capacity:
                    append(sum(values))
                    continue
                items = [(w, v) for w, v in zip(weights, values) if v]
                total_value = sum(values)
            else:
                items = []
                add = items.append
                total_weight = 0
                total_value = 0
                for w, v in zip(weights, values):
                    if w <= capacity and v:
                        add((w, v))
                        total_weight += w
                        total_value += v
                if not items:
                    append(0)
                    continue
                if total_weight <= capacity:
                    append(total_value)
                    continue
            append(solve_case(items, capacity, total_weight, total_value))
    out_dir = os.path.dirname(out_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(out_path, "w") as fh:
        fh.write("\n".join(map(str, answers)))
        if answers:
            fh.write("\n")


if __name__ == "__main__":
    main()
