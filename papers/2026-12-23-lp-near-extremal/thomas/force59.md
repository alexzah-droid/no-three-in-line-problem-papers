# Exact alternative-completion test for T148

The 62-point propagation core is `best.points` in `core.json`. Remove
(55,46) and (74,43) to obtain the previously tested 60-point set. Removing
(69,50) as well gives the 59-point set proposed by Astra in the review of v6.
The compact JSON encoding of the sorted pairs has SHA-256
`b2daf0464698a417da0346424a9acbce1a1c6d449fdd7ef353a652459aae7628`.
Removing (4,65) as well gives the 58-point seed independently proposed by Claude and Astra during review of v7. Its digest under the same encoding is
`c322a58f15d2656b548e4e63285ea71271820f40feb17aab9515cb805de0f083`.
The original 62-point propagation result and the 60-point CP-SAT result remain separate checks.

## Search argument

Enumerate all cells outside the seed and off its secants. Let the target be 148 minus the size of the seed. An alternative must select at least one cell outside T148. For either seed, synchronous propagation adds (24,69) and (50,5) and stops.

| Fixed | Target | Candidates | Outside T148 | Closure | DFS calls |
|---:|---:|---:|---:|---:|---:|
| 59 | 89 | 911 | 822 | 61 | 27,727 |
| 58 | 90 | 950 | 860 | 60 | 151,061 |

Each search state records selected candidates and the remaining pool.
Selecting a cell removes it and every pool cell on a line joining it
to a previously fixed or selected point. Unoriented primitive directions
identify these lines using integer arithmetic. When a direction from the new point contains only one other
candidate and no seed point, there is no further cell to remove on that line.
Thus no collinear triple can be selected, and only impossible candidates
are removed in this step.

On each axis, a line with f seed points and m initial candidates can
supply at most min(2-f,m) candidates. The column bounds sum to the target, so
every column must attain its bound. At each node, a column with too few
remaining options rules out the node. If the count is exactly sufficient,
every one of those options is forced. For rows, recompute the capacity
using the selected cells and the pool together. A sum below the target rules
out the node. With equality, every row must attain its current bound,
forcing all cells in rows with no excess. Conflicting forced choices
rule out the node as well.

When neither axis forces a cell, split on including or excluding one
available candidate. Both branches strictly reduce the pool. Discard
any state in which no outside cell is selected or available. Reaching
the target with an outside cell yields an alternative. Exhausting
the tree without one proves uniqueness at the prescribed size. The
given T148 itself is checked to contain the seed and have no collinear
triple. This proves an upper bound on the strong forcing number and
does not determine its minimum.

## Reproduction

Run from the paper directory under Python 3.9 or later. The default retains the 59-point test.

~~~sh
python3 -I -B thomas/force59.py
python3 -I -B thomas/force59.py --size 58
~~~

Both commands read `thomas/core.json` and `thomas/T148.txt` and use only the standard library. The deterministic searches have no time limit or random seed. The DFS counter includes the initial call and each exclusion branch. Inclusions and forced steps run inside the current call.

For the additional CP-SAT checks use the Python interpreter in the [solver environment](../REPRODUCE.md#repeat-the-numerical-lp-and-strong-forcing-tests).

~~~sh
python3 -I -B thomas/force59.py --cp-sat --cpsat-timeout 100
python3 -I -B thomas/force59.py --size 58 --cp-sat --cpsat-timeout 180
~~~

The model in [core.py](core.py) rebuilds the pool using directions from each candidate to the seed. With OR-Tools 9.15.6755, one worker, seed 1 and linearization level 0, the replays for [59](../verification/force59.txt) and [58](../verification/force58.txt) both return INFEASIBLE. A timeout with UNKNOWN would be inconclusive. The 59-point run at level 2 previously returned UNKNOWN after 150 seconds and INFEASIBLE with a 480-second limit. The earlier checks for 62 and 60 points use level 2.
