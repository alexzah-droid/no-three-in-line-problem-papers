# T148 on the 75 × 75 grid

Thomas Prellberg sent the [RLE configuration](T148.rle) to the author by email (personal communication). [T148.txt](T148.txt) sorts its points by zero-based `(x,y)`, with x increasing to the right and y increasing downwards. Numeric cell IDs are `75*x+y`. The SHA-256 of compact JSON coordinates is `09ecc04d526c9fb3c6d6d0cf48f15de28dccdff6a54d08f9031c8cee965827b5`. The input is invariant under quarter-turns. Both the exchange search and the completion test allow asymmetric results.

## Check the supplied certificates

Run from this directory in the paper checkout. The default checks use Python 3.9 or newer and its standard library. The checker reads the three comparison boards in [data](../data/) and shares the RLE decoder, vertex-cover checker and subset joins in [code](../code/).

```sh
python3 -I -B verify.py
```

- [local.py](local.py) checks all 529,396 original triples, rotation and reflection overlaps, the blocker histogram, the witnesses in [local.json](local.json) and the [444-color certificate](colors.json). Each pair inside a color class needs more than 11 deletions. Every pair among the 444 cells with at most five blockers needs at most 11.
- [structure.py](structure.py) enumerates all minimum deletion sets for each of the 24 listed sevens and five listed eights. The [records](structure.json) give 156 and 33 exchanges respectively. The rotation-invariant eight has a unique minimum deletion set, consisting of the middle vertices of 12 disjoint two-edge paths.
- [thomas_lp.py](thomas_lp.py) checks [rational primal and dual certificates](thomas_lp.json) with integer arithmetic. Both support models have optima 0 through budget 2, then 2, 19/5, 418405/70476 and 8. The endpoint at budget 148 uses 600 sites of weight 1/4 in the budget-seven support. Interpolating from budget six gives r + 2 at every integer budget from six through 148. The global fractional cost is 1418248306496/1144149661023. Use `verify.py --exhaustive` to enumerate all 1,336,828 maximal lines of length at least three for this global witness as well.
- [core.py](core.py) recomputes the unblocking threshold 46, the first recovering prefix of length 109 and its pruned core of size 67. Cyclic pruning from index 143 gives 65. The [62-point core](core.json) forces the other 86 points in 25 rounds given the final size 148. Removing any one point from any of these three cores prevents complete propagation. The `forcing` record removes (55,46) and (74,43) from the 62-point core. Starting with the remaining 60 points, propagation adds (24,69) and (50,5) and stops. The CP-SAT replay below checks uniqueness for this smaller set. It also follows from the stronger result below.
- [force59.py](force59.py) removes (69,50) as well. A direct search and CP-SAT both show that these 59 points uniquely determine T148 at size 148, even though propagation stops at 61. Removing (4,65) as well gives a strong forcing set of size 58. Propagation stops at 60. Use the option --size 58 for this new check. See the [proof and commands](force59.md). Both minimum sizes remain open.

These checks establish feasibility of the examples, verify the LP bounds and inspect search metadata. Exclusions and counts of *all* feasible insertion sets require the following replays.

## Enumerate exchanges and subset tests

Use a fresh output directory and C++17 without OpenMP. Keep assertions enabled.

```sh
set -e
OUT=$(mktemp -d)
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
c++ -O3 -std=c++17 -I../code census.cpp -o "$OUT/census"
c++ -O3 -std=c++17 check_sets.cpp -o "$OUT/checksets"
c++ -O3 -std=c++17 quadruples.cpp -o "$OUT/quads"
"$OUT/census" T148.txt 11 4 > "$OUT/quad.txt"
"$OUT/census" T148.txt 12 8 > "$OUT/12.txt"
"$OUT/checksets" T148.txt 11 < "$OUT/quad.txt"
"$OUT/checksets" T148.txt 12 < "$OUT/12.txt"
awk '$1!="set" || NF>=6' "$OUT/quad.txt" > "$OUT/11.txt"
"$OUT/quads" < "$OUT/quad.txt" > "$OUT/quad-check.txt"
python3 -I -B local.py .. "$OUT"
```

[census.cpp](census.cpp) takes a deletion budget and a minimum size for emitting sets. It orders rotation orbits by decreasing blocker count, breaking ties by least cell ID. Every nonempty set has a rotation containing the least cell in its first occupied orbit. The search starts there and tries every later cell consistent with general position and the exact deletion budget. Every feasible set has feasible subsets, so pruning infeasible prefixes preserves completeness. The search has no solution cap.

[check_sets.cpp](check_sets.cpp) reconstructs blocking pairs by direction and independently branches on the endpoints of uncovered edges. Before expanding rotations, expect 1,379,146 fours, 130,483 fives, 2,534 sixes and six sevens at budget 11, and two eights at budget 12. The two budgets give maximum simultaneous insertion counts seven and eight.

[quadruples.cpp](quadruples.cpp) expands rotations, removes duplicates and joins by common triples. When selecting two further cells, it tests their quadruples with each pair in the prefix. For sizes four through eleven expect 5,481,917, 3,498,192, 1,539,576, 402,760, 54,716, 3,108, 60 and zero sets. The Python joins for orders five through seven start with 518,308, 10,076 and 24 distinct sets. Their SHA-256 inputs are lexicographically sorted rows of increasing decimal cell IDs separated by single spaces and terminated by LF. The five-point test retains 156 sevens. The six-point test retains exactly the 24 feasible ones.

## Replay the second search

Continue in the same shell after the census. [exclusions.json](exclusions.json) holds historical solver results for the [v4 source](https://github.com/alexzah-droid/no-three-in-line-problem-papers/blob/155c8658c07c3ecf1d8cd98222f36804f9e5f647/papers/2026-12-23-lp-near-extremal/code/lemma2_solver_v2.cpp) with elapsed times recorded separately in [timings.txt](timings.txt). Its columns give the board, target, budget, outcome, node count and elapsed seconds. The current solver queues each peeled vertex only once. The replay checks graph and core sizes as well as UNSAT status. It allows traversal counters to vary.

```sh
c++ -O3 -std=c++17 ../code/lemma2_solver_v2.cpp -o "$OUT/solver"
python3 -I -B replay.py "$OUT/solver" "$OUT"
python3 -I -B crosscheck.py .. "$OUT"
python3 -I -B local.py .. "$OUT" --cross
```

For targets one through nine, expect UNSAT at budgets 2, 3, 5, 6, 8, 9, 10, 11 and 12, without rotation pruning. The first eight witnesses cost one more. Improving on 148 would require removing at least 13 original points. [crosscheck.py](crosscheck.py) restricts roots to the first vertex among their rotated images to enumerate the optimal sevens and eights. The cap of 1,000 must remain inactive. Expanding rotations gives the same 24 and five sets. Both searches share the exact cover routine. The independent feasibility check above uses its own branching code.

## Regenerate optional witnesses

The default verification replays propagation from the supplied core and checks each single removal. Finding that core again is a separate step. Compile the core search to repeat all 148 cyclic starts and 3,000 perturbations with MT19937 seed 23. Each trial adds one to five unused points and greedily prunes in shuffled order. Accept trials that do not increase the size. Step 2,167 first reached size 62.

```sh
c++ -O3 -std=c++17 core_search.cpp -o "$OUT/core_search"
"$OUT/core_search" 3000 < T148.txt > "$OUT/core_search.log"
python3 -I -B core.py --search-log "$OUT/core_search.log" --output "$OUT/core.json"
cmp core.json "$OUT/core.json"
```

For the remaining commands set `PY` to the Python executable in the [solver environment](../REPRODUCE.md) with OR-Tools 9.15.6755.

```sh
"$PY" -I -B core.py --cp-sat --cpsat-workers 1 --cpsat-timeout 600
"$PY" -I -B thomas_lp.py --generate "$OUT/thomas_lp.json"
"$PY" -I -B thomas_lp.py --verify "$OUT/thomas_lp.json" --exhaustive
"$PY" -I -B local.py .. "$OUT" --generate
python3 -I -B structure.py --generate "$OUT/structure.json"
cmp structure.json "$OUT/structure.json"
```

The alternative-completion model uses explicit row and column deficits, each family summing to two. The sums follow from the prescribed total of 148. They strengthen propagation while preserving every feasible completion. Expect `CP-SAT 62 801 INFEASIBLE` and `CP-SAT 60 875 INFEASIBLE`. The middle number counts candidate cells. For the 60-point set, an alternative completion would have to select 88 cells, including at least one of the 787 candidates outside T148. The two exclusions certify uniqueness without assuming symmetry. The 62-point core is inclusion-minimal for propagation and contains a smaller strong forcing set. A preliminary run on the 62-point core without explicit deficit variables returned UNKNOWN at 120 seconds.

Run `"$PY" -I -B verify.py --verify-cpsat --cpsat-workers 1 --cpsat-timeout 600` to include both solves in the certificate checks. The time limit applies separately to each solve. The documented runs use one worker and seed 1, with linearization level 2 for completion and endpoint construction. GLOP selects a basis on rotation orbits. Rational elimination then recovers primal and dual vectors on the full board. The color generator uses CP-SAT for six-blocker sites and greedy extension thereafter. Bases, endpoints and colorings may vary. Each generated witness is checked before writing.
