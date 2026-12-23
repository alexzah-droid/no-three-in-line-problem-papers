# Exact alternative-completion test for T148

The 62-point propagation core is `best.points` in `core.json`. Remove
(55,46) and (74,43) to obtain the previously tested 60-point set. Removing
(69,50) as well gives the 59-point set proposed by Astra in the review of v6.
The compact JSON encoding of the sorted pairs has SHA-256
`b2daf0464698a417da0346424a9acbce1a1c6d449fdd7ef353a652459aae7628`.
The original 62-point propagation result and the 60-point CP-SAT result
remain separate checks.

## Search argument

Fix the 59 points. Enumerating all grid cells outside the seed and off
its secants gives 911 candidates, 822 outside T148. A completion of size
148 selects exactly 89 candidates. An alternative must select at least
one outside T148. Synchronous propagation selects (24,69) and (50,5)
in its first round and makes no further progress.

Each search state records selected candidates and the remaining pool.
Selecting a cell removes it and every pool cell on a line joining it
to a previously fixed or selected point. Unoriented primitive directions
identify these lines using integer arithmetic. When a direction from the new point contains only one other
candidate and no seed point, there is no further cell to remove on that line.
Thus no collinear triple can be selected, and only impossible candidates
are removed in this step.

On each axis, a line with f seed points and m initial candidates can
supply at most min(2-f,m) candidates. The column bounds sum to 89, so
every column must attain its bound. At each node, a column with too few
remaining options rules out the node. If the count is exactly sufficient,
every one of those options is forced. For rows, recompute the capacity
using the selected cells and the pool together. A sum below 89 rules
out the node. With equality, every row must attain its current bound,
forcing all cells in rows with no excess. Conflicting forced choices
rule out the node as well.

When neither axis forces a cell, split on including or excluding one
available candidate. Both branches strictly reduce the pool. Discard
any state in which no outside cell is selected or available. Reaching
89 selected cells with an outside cell yields an alternative. Exhausting
the tree without one proves uniqueness at the prescribed size. The
given T148 itself is checked to contain the seed and have no collinear
triple. This proves an upper bound on the strong forcing number and
does not determine its minimum.

## Reproduction

Run from the paper directory with Python 3.9 or later.

```sh
python3 -I -B thomas/force59.py
```

This uses only the standard library, `thomas/core.json` and
`thomas/T148.txt`. The two input files are read without modification.
The search is deterministic with no time limit or random seed. On
Python 3.9.6 the result was

```text
T148 59 SHA-256 b2daf0464698a417da0346424a9acbce1a1c6d449fdd7ef353a652459aae7628
Candidates 911, outside 822, closure 61 rounds [[(24, 69), (50, 5)]]
No alternative at size 148. DFS calls 27727
```

This count includes the initial call and each exclusion branch.
Inclusion branches and forced steps run inside the current call.

For a second, independent search on the same initial 59 points, use

```sh
python3 -I -B thomas/force59.py --cp-sat --cpsat-timeout 100
```

This additionally calls the alternative-completion model in
`thomas/core.py`, which rebuilds the pool using directions from each
candidate to the seed. OR-Tools 9.15.6755 with one worker, random seed
1 and `linearization_level=0` reported `CP-SAT 59 911 INFEASIBLE`.
The original setting `linearization_level=2` returned `UNKNOWN` for
this 59-point seed at a 150-second limit. That run alone was
inconclusive. With a 480-second limit, level 2 also gave INFEASIBLE.
Only the solver settings changed between runs. The constraints and the seed were identical. The existing
62- and 60-point CP-SAT checks retain the default level 2.
