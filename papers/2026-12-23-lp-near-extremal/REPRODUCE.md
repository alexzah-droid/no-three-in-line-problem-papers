# Reproducing the English manuscript

Run these commands from `papers/2026-12-23-lp-near-extremal` in a clean checkout. Record `git rev-parse HEAD` and retain the manifest. The [input provenance](README.md#provenance) and [historical records](phase7/README.md) describe the benchmark sources.

Reference environment: macOS 26.7.3, x86-64, Intel Core i5-1038NG7, 16 GiB RAM, Python 3.9.6, Apple Clang 21.0.0, Tectonic 0.17.0. Use CPython 3.9 (tested with 3.9.6) for the two pinned environments below. The solver and plot dependencies have different NumPy requirements. Newer Python releases such as 3.13 may lack compatible wheels for these pins. See the [environment versions](verification/environment.txt). The default checks and packaging need only the Python standard library. The `-I` flag hides the user site-packages directory. The wrapper thomas/verify.py also sets -I on every subprocess, even when invoked without it. A user-only installation of OR-Tools will be invisible to these subprocesses. For solver commands run the Python executable from the virtual environment where OR-Tools is installed. A review of v6 also reproduced the original checks with Python 3.13.5 and OR-Tools 9.15.6755. The pinned environment below targets 3.9.

## Snapshot and manifest

Run the integrity check in any clean checkout using its own manifest. A manuscript cannot contain the digest of a manifest that includes its own final bytes. The data and code snapshot therefore precedes the commit inserting the link and digest. The final manifest also covers the updated TeX, PDF and snapshot instructions. All calculation inputs and verification programs are identical between these two commits.

To reproduce the printed digest, run these commands from the paper directory in a separate clean clone. The checkout uses the data and code commit linked on the first page.

~~~sh
git checkout --detach c302ee66a00125b557abd48624b95030739c545b
sha256sum MANIFEST.sha256
sha256sum -c MANIFEST.sha256
~~~

The first digest must be `cabdfd45145ca8bbc9e867eea9998e520c3fb01c1a051f17bd47ffa71d906acb`. On macOS use shasum -a 256 in place of sha256sum.

## Integrity, geometry and tables

~~~sh
OUT=$(mktemp -d)
sha256sum -c MANIFEST.sha256
python3 -I -B code/verify_rle.py --exhaustive
python3 -I -B code/verify_all.py
python3 -I -B thomas/verify.py --exhaustive
python3 -I -B code/check_symmetry.py
python3 -I -B code/check_archive.py
python3 -I -B code/test_records.py
python3 -I -B code/sevens.py
python3 -I -B code/sharp.py
python3 -I -B code/double.py
python3 -I -B dense/check.py
python3 -I -B thomas/force59.py
python3 -I -B thomas/force59.py --size 58
~~~

On macOS use `shasum -a 256 -c MANIFEST.sha256`. Compare with [RLE output](verification/rle.txt) and [seven verification suites](verification/checks.txt). The RLE decoder reads the square, rule-free format of these data. Negative controls reject ten malformed records, two mutations of the LP summary, inconsistent board dimensions, altered clique and coloring bounds and an incorrect exactness flag. They also reject negative or non-integer color labels, a changed deletion index in the text, and a changed plot prefix. Twenty-four subset joins are compared with direct enumeration. On 180 small graphs (seed 23), the clique search, peeling, neighborhood coloring and maximal-clique generator are compared with direct enumeration for six thresholds each. File hashes cover raw bytes. Table 1 hashes cover canonical coordinates as defined in the [README](README.md).

1. All eleven boards must pass direction and exhaustive determinant tests. The main checker rebuilds blocking multiplicities, symmetries and rotation examples.
2. Global LP bounds are checked on 1,336,828 maximal lines for each of the four boards of side 75. The last of these full line scans is requested by the explicit `--exhaustive` command for T148.
3. Support LP certificates give exact exclusions and saturation thresholds. For both support models, check the threshold primal and the strict upper bound at the preceding budget. For the all-line endpoint with all original points deleted, each triple in [the certificate](certificates/full_line_endpoints.json) encodes `[x,y,4*weight]`. The checker groups positive sites by primitive direction, adds the mass at the first site, and uses integer arithmetic throughout. The older endpoints at budget N apply only to the axial and secant model.
4. The graph checker verifies cliques and proper colorings, branches over color classes for budgets five, eight and nine, checks the cover and graph digest at ten, tests the 286 triples of B and enumerates the example on the four-by-four grid.
5. The checker verifies 23 forest representatives and two cyclic witnesses, including an alternative optimum on C148. It recomputes all subset costs in the displayed comparison and checks the 32-point example. The latter is constructed by greedy insertion on `P4` ordered by blocking count plus 1.25 times a uniform variate (Python `Random(23)`, lexicographic input). Check a triple against every previously chosen pair before accepting a point. The search statuses are compared with the required cases, input digests and sizes. The suite also checks all four nine-set witnesses, all 228 seven-sets passing the six-point test, the costs and graph types of the 169 feasible seven-sets, and the absence of an eight-set made from those seven-sets. Completeness requires the replays below.
6. On the original ten boards suite 6 checks the supplied subsets for membership and cardinality, reconstructs the propagation cores from integer-scaled greedy scores and lexicographic pruning, and recomputes all 879 prefix-core removals and 790 historical trials. It separately prunes the full boards in six cyclic orders, checks every point of the resulting cores for necessity and compares all gains in lexicographic point order. For T148 the [dedicated verifier](thomas/verify.py) reconstructs the prefix, cyclic and perturbed cores and tests the 67, 65 and 62 single deletions, respectively. The 60-point set is obtained from the 62-point core by two specified removals. Check that propagation then stops at 62. The original CP-SAT replays independently test uniqueness at both sizes. Removing (69,50) as well gives the 59-point seed. Removing (4,65) next gives the 58-point seed. Both have separate replays below.
7. The checker compares all six numbered tables, the C148 appendix and selected inline claims to the data. For Table 2 we use the stored numerical series for the original boards and round the certified rational optima for T148. Table 6 uses the bounds proved in suite 3, the subset and propagation statistics from suite 6 and the corresponding T148 certificates. Table 1 checks numbers, symmetry and coordinate digests. Provenance is checked separately.

For the budget-nine upper bound, [the clique checker](code/clique_bounds.py) peels a supergraph using the matching lower bound before calculating exact adjacency on the surviving vertices. A 127-clique cannot lose any of its members at either stage. The recursive search allows at most two skipped classes among 129. At budget ten, the same method starts at minimum degree 216. Two rounds of greedy neighborhood coloring leave exactly the 405 points of P5. For the cover, number the 282 five-blocker cells in lexicographic order from zero. Enumerate the 955 maximal cliques of the incompatibility graph as increasing tuples, sort the tuples lexicographically and take the 109 indices indicated by `cover_hex` (least significant bit first). The field `chi_ub` refers only to the original whole-graph coloring. The field `cover_ub` is 232. The field `omega_ub` is 216 and requires the independent-set exclusion below. The old search counters in this certificate are historical.

For the original ten boards the discovery scripts for the fixed CP-SAT subsets, initial LP certificates, cliques and colorings are unavailable. For T148 we provide the [generation commands](thomas/README.md#regenerate-optional-witnesses). In particular, `U` gives the size of one supplied subset. There is no reproducible claim about the cost of discovering that subset, its minimality or the generation order of the stored coloring.

The [overlap check](code/check_symmetry.py) enumerates the eight square isometries, forms all 26 seeds at side 75 and compares all 325 pairs. On sides 90 and 92 it maximizes intersection with a symmetry image of the supplied padded board. It also validates two improved cropped witnesses from P90 and the supplied side-95 record. Use [the recorded output](verification/overlap.txt) for comparison.

For the optional provenance check, pass the path to `data/records.json` from either catalogue checkout to `code/check_symmetry.py` as its only argument. The checker compares the coordinates rather than relying on filenames. The side-95 board and the historical side-80 seed are also checked. These raw catalogue files are external.

Without an external input, `check_archive.py` reproduces both original records byte for byte from the stored points. The bytes are the symmetry character followed by the two sorted y symbols for each ascending x, with no trailing newline. The individual digests come from the full historical snapshot. This verifies the encoding and round trip without certifying the positions or the rest of the archive.

For the archive provenance check, use the uncompressed [all_known_solutions](https://wwwhomes.uni-bielefeld.de/achim/no3in/download/all_known_solutions) snapshot identified in [README.md](README.md#provenance). The online archive can change. Run `python3 -I -B code/check_archive.py /path/to/all_known_solutions`. After authenticating the exact bytes, the script skips the initial symmetry character on lines 431023 and 431024. Each subsequent pair of symbols gives the two y values in the next column, starting with x = 0. Both records must match all 148 points. See [the recorded checks](verification/provenance.txt).

| Catalogue commit | File SHA-256 |
|---|---|
| [5537561](https://github.com/ThomasPrellberg/ntil/tree/5537561d6a5e891808a0e0b4fa58a826c81aff73) | `d3c6a60f818841f9d6622f373416887149f7c9389b0a3211f7e861a3361cbd10` |
| [3834f5d](https://github.com/ThomasPrellberg/ntil/tree/3834f5d2da1010ee143f48594851db405c1d09c5) | `23ae903796dd5613a655d6d7c92d76571059ff288794e912e1d3ed3ee95e812e` |

## Scope of the replays

The main exclusion and numerical LP replays cover the original ten inputs. The forcing replay covers all eleven boards. In addition, follow the [T148 instructions](thomas/README.md) for the eleventh input. Its nine exclusions use budgets 2, 3, 5, 6, 8, 9, 10, 11 and 12 for targets one through nine. The two groups together give 109 exclusions. For the 32 exact costs at side 75, check the witness at cost d and exclude the target at d minus one. The three additional exclusions at side 75 rule out nine insertions at budget 12 on C148, F74_0 and T148.

For T148 the same instructions give a second traversal, an independent feasibility check, counts of optimal deletion sets, subset joins, rational LP reconstruction and the two T148 CP-SAT uniqueness tests. Run these commands from `thomas/` with their own fresh output directory. Set `PY` to the absolute path of the [solver environment](#repeat-the-numerical-lp-and-strong-forcing-tests) before switching directories.

## Repeat the exclusion searches

~~~sh
c++ -O3 -std=c++17 code/lemma2_solver_v2.cpp -o "$OUT/solver"
python3 -I -B code/test_solver.py "$OUT/solver"
python3 -I -B code/replay_bnb.py "$OUT/solver" "$OUT/bnb.json" --jobs 2 > "$OUT/times.txt"
cmp "$OUT/bnb.json" verification/bnb.json
"$OUT/solver" data/C148.txt 4 2 1 "$OUT/positive.json" 75
~~~

The first command builds the serial solver. CLI parameters and coordinate tokens must be whole decimal integers in the signed 32-bit range. The regression compares all 72 decisions on the four-by-four example with direct enumeration and validates returned witnesses. On a five-by-five grid the regression checks that all 23 peeled vertices enter the queue exactly once. The [additional controls](verification/regression.txt) exercise all three 64-bit words on C148, using five shuffles from Python Random(23). At budget four, an independent direction grouping and edge-endpoint search enumerates the feasible pairs and checks every candidate triple whose pairs passed. It gives SAT for two and UNSAT for three. The final permutation also tests the three larger exclusions (6,4), (7,5) and (8,6). These are regression checks. A path containing both a quote and a backslash must yield valid JSON even on the early empty-support exit. Eight malformed coordinate inputs and five malformed arguments must be rejected. Two serial jobs run distinct exclusion cases. The final command is a positive control and must return SAT. The solver arguments are coordinate file, deletion budget, target size, maximum number of solutions, output file and grid side. No random seed is used. A greedy matching gives a lower bound before the exact cover search. The [replay records](verification/bnb.json) include input SHA-256 digests and counters. All 100 searches must return UNSAT. The [timings](verification/timings.txt) for these 100 runs are separate, with the new C148 case appended (board, k, r, status, nodes, elapsed seconds). They include graph construction. Small-support and empty-core exits have zero search nodes. Timing and execution order can vary. The following lists give budgets for successive target sizes beginning with one.

| Input in data/ | Budgets in target-size order |
|---|---|
| C148.txt | 1, 3, 4, 6, 7, 8, 10, 11, 12 |
| F74_0_emb_0_0.txt | 1, 3, 5, 6, 8, 9, 10, 11, 12 |
| F74_1_emb_0_0.txt | 1, 3, 5, 6, 8, 9, 11, 12 |
| D90.txt, D92.txt, D96.txt | 0 through 9 |
| P90.txt, P92.txt, D94.txt, D98.txt | 0 through 10 |

On the seven larger boards each case uses k = r + 1. Apply the radius criterion and monotonicity as in Section 6. These are lower bounds on the radius.

The executable accepts valid inputs with 2 to 192 points and side 2 to 10,000, subject to memory. Use the default serial build to reproduce counters. The historical log [k = 1 through 7](phase3/dmin_unsat_k1_to_7.txt) is retained separately.

The current C++ source has SHA-256 `fe59bcf229d015b13dd67666f3a82d573bb60e05ca0b96a8d66f382cc8013768`. It queues each peeled vertex only once. The [new C148 case](phase3/dmin_C148_k9_r12.json) used the current source, 12 deletions, target 9, solution cap 1 and grid side 75. Its wall time was 497.455 seconds. The other 99 timings here and the nine T148 timings were obtained with [this source](https://github.com/alexzah-droid/no-three-in-line-problem-papers/blob/155c8658c07c3ecf1d8cd98222f36804f9e5f647/papers/2026-12-23-lp-near-extremal/code/lemma2_solver_v2.cpp) of SHA-256 `9f0edf57410c7136d9c00f52d485588a4bc41ecf55ce9c4c2c4f5a743fba497b`. Nodes count roots surviving the forward-degree test and attempted extensions. Lookahead checks and cover recursion are excluded. The totals below sum individual elapsed times. With two jobs the sum exceeds wall time.

| Board | Cases | Nodes | Summed seconds |
|---|---:|---:|---:|
| C148 | 9 | 41,095,318 | 652.47 |
| F74_0 | 9 | 12,918,497 | 299.06 |
| F74_1 | 8 | 18,800,643 | 387.73 |
| D90 | 10 | 3,458,722 | 64.90 |
| P90 | 11 | 9,611,380 | 159.80 |
| D92 | 10 | 1,933,789 | 42.07 |
| P92 | 11 | 8,059,512 | 153.10 |
| D94 | 11 | 2,593,192 | 67.55 |
| D96 | 10 | 2,409,483 | 43.27 |
| D98 | 11 | 8,938,684 | 153.19 |

## Repeat the largest compatibility tests

Use the serial solver from the preceding section. Reserve about 60 MiB of temporary disk and allow for Python memory when parsing the five-point list. Use a fresh output directory for each replay.

~~~sh
for k in 7 6 5; do
  "$OUT/solver" data/C148.txt 11 "$k" 400000 "$OUT/$k.json" 75 || exit 1
done
python3 -I -B code/compatibility.py "$OUT" "$OUT/compatibility.json"
cmp "$OUT/compatibility.json" certificates/compatibility.json
c++ -O3 -std=c++17 code/mis.cpp -o "$OUT/mis"
python3 -I -B code/replay_mis.py "$OUT/mis" > "$OUT/mis.txt"
cmp "$OUT/mis.txt" verification/mis.txt
~~~

Each serial run explores every surviving branch until exhaustion or 400,000 solutions. The respective totals 169, 13,309 and 368,955 stay below that cap. The checker verifies every deletion set by grouping old points along primitive directions through each insertion and testing every new pair and triple. It rejects duplicate insertion sets. Each initial family is hashed as sorted rows of sorted decimal cell IDs `75*x+y`, with single spaces and a terminating LF on each row. For each order t, `counts` runs from size t through the first empty level. The [replay output](verification/compatibility.txt) gives the counts and digests. The 169 seven-sets are minimizers by the separate (10,7) exclusion.

For the independent-set replay, number five-blocker cells lexicographically from zero. The hashed ASCII input starts with `282 1246 94`, then one incompatible pair `i j` per line in sorted order with i < j, each line LF-terminated. Suite 4 and the replay reconstruct these edges independently. The executable uses single-threaded branching with no timeout or randomization. Before testing this graph, the driver checks both sides of the optimum on 1,440 small random graphs (seed 23) and on paths and cycles spanning word boundaries. The driver also tests five valid input endings and rejects twelve truncated or malformed records. The required result is UNSAT for 94. The supplied 216-clique exhibits 93 independent vertices.

## Independent enumeration

The [independent C++17 program](code/independent.cpp) uses no solver headers or rotation reduction. It orders the initially empty cells by decreasing blocking count, precomputes pair constraints and evaluates joint cost by branching on a vertex or all its neighbors. The old endpoints of constraints already imposed on the prefix bound how many new blocking pairs can be covered without fresh deletions. This pruning applies to joint cost only. Once the prefix has size six, an over-budget extension is retained if all its six-subsets pass. Only subsets involving the last two cells need a new test, as both cells separately passed with the previous prefix. In this way the same traversal counts feasible sets and all six-test survivors. The two original T148 traversals share cover code. The separate representative checker can only verify the sets they returned.

Use the 148-point inputs on side 75. Keep assertions enabled. The following commands need about 85 MiB of temporary disk and use deterministic serial searches.

~~~sh
set -e
c++ -O3 -march=native -std=c++17 -Wall -Wextra code/independent.cpp -o "$OUT/independent"
c++ -O3 -march=native -std=c++17 -Wall -Wextra thomas/quadruples.cpp -o "$OUT/quadruples"
"$OUT/independent" data/C148.txt 11 4 > "$OUT/fours.txt"
"$OUT/quadruples" --asymmetric < "$OUT/fours.txt" > "$OUT/independent.txt"
for board in data/C148 thomas/T148; do
  for r in 11 12; do
    "$OUT/independent" "$board.txt" "$r" 6 >> "$OUT/independent.txt"
  done
done
cmp "$OUT/independent.txt" verification/independent.txt
~~~

Compare the [reference output](verification/independent.txt). Order four emits C148 quadruples for a separate join. The flag disables rotation expansion in that join. There are 3,290,022 feasible quadruples, three passing sets of size thirteen and none of size fourteen. This empty level rules out all larger sizes without any row bound. Order six reports size, passing count, joint count and minimum cost among joint solutions (−1 if none). Below size six both counts mean joint feasibility. At budget twelve the C148 counts at sizes seven, eight and nine are 11,125/8,158, 369/105 and 4/0. For T148 they are 4,900/4,680, 5/5 and 0/0.

The [seven-point checker](code/sevens.py) recomputes all 228 costs for C148 at budget eleven, including the displayed false positive. Of the 59 false positives, it verifies that precisely 39 have no forced points and finds twelve disjoint blocking pairs for each of those 39. It also checks the two counterexamples to a universal one-deletion margin. On side seven it stops at the first feasible retained triple for each six-subset and exhausts all retained quadruples. It checks the supplied list on C148. Completeness requires the enumeration above. On the sparse side-75 example it verifies all collinear triples and their disjoint old parts. Appendix B proves that fifteen always suffice.

For the other two boards compare the [embedded-board counts](verification/embedded.txt) in input order. At eleven the passing and joint counts for seven points are 1/1 and 0/0. At twelve they are 138/128 and 599/508.

~~~sh
for board in data/F74_0_emb_0_0 data/F74_1_emb_0_0; do
  for r in 11 12; do
    "$OUT/independent" "$board.txt" "$r" 6
  done
done > "$OUT/embedded.txt"
cmp "$OUT/embedded.txt" verification/embedded.txt
~~~

## Sharp seven-point bound

[sharp.py](code/sharp.py) enumerates the necessary integer conditions in Appendix B and prints [the tuple count and three profiles](verification/sharp.txt). It also reports how many tuples and profiles remain if the additional bound at s = 6 is omitted. The proof excludes the remaining profiles by hand. [double.py](code/double.py) applies the modified budget for the common-old-point lemma and prints [seven tuples](verification/double.txt). Both programs use exact arithmetic, no external input and no random seed. An optional [CP-SAT cross-check](code/crosscheck.py) independently models the first calculation, compares all 175 tuples with multiplicities against the direct loop and enumerates all deletion masks on the 17-point example. Use the solver environment below, one worker and seed 1. See the [output](verification/sharp-crosscheck.txt).

## Dense boards

[check.py](dense/check.py) verifies the examples by integer determinants. Compare its [seven output rows](dense/check.txt) in the order side, old size, costs for the seven omissions, cost for the full insertion. It reads [full_small.txt](dense/full_small.txt) and [near8.txt](dense/near8.txt). For each full example the old coordinates come first. The almost full side-eight search prints the new coordinates first.

The following commands rerun Appendix C in a fresh output directory. Use Clang or GCC with C++17 and unsigned 128-bit integers. Each process runs serially. Only near8 uses randomness (MT19937 seed 913, limit two million trials). The negative searches have no time limit or sampling. The full-board calls with extra arguments skip 41 and 97 old-set orbits respectively, then examine one orbit to recover a lower-bound witness. All exclusion runs start at the first orbit and exhaust every orbit. Use several minutes per larger run.

~~~sh
set -e
for name in near8 strict1 residual full_small; do
  c++ -O3 -march=native -std=c++17 -Wall -Wextra "dense/$name.cpp" -o "$OUT/$name"
done
"$OUT/near8" > "$OUT/near8.txt"
cmp "$OUT/near8.txt" dense/near8.txt
"$OUT/strict1" > "$OUT/strict1.txt"
cmp "$OUT/strict1.txt" dense/strict1.txt
"$OUT/residual" 2 5 > "$OUT/residual.txt" 2> "$OUT/progress.txt"
cmp "$OUT/residual.txt" dense/residual.txt
{
  "$OUT/full_small" 7 14
  "$OUT/full_small" 7 13
  "$OUT/full_small" 8 15
  "$OUT/full_small" 8 14
  "$OUT/full_small" 9 15
  "$OUT/full_small" 9 14 41 1
  "$OUT/full_small" 10 15
  "$OUT/full_small" 10 14 97 1
} > "$OUT/full_small.txt"
cmp "$OUT/full_small.txt" dense/full_small.txt
~~~

The four `complete` lines exclude the indicated costs. The `found` runs give witnesses. On the almost full nine-square grid, [strict1](dense/strict1.txt) exhausts the case of one unforced old point. [residual](dense/residual.txt) exhausts two through five. Their final candidate counts, with possible repetitions, are 6,510 and 87. The reduction in Appendix C shows that these cases suffice. None of these small-board searches establishes the exact bound over all grid sizes.

## Repeat the numerical LP and strong forcing tests

~~~sh
python3.9 -m venv "$OUT/solve"
"$OUT/solve/bin/python" -m pip install -r requirements-solvers.txt -c constraints-solvers.txt
"$OUT/solve/bin/python" -I -B code/crosscheck.py > "$OUT/sharp-crosscheck.txt"
cmp "$OUT/sharp-crosscheck.txt" verification/sharp-crosscheck.txt
"$OUT/solve/bin/python" -I -B thomas/force59.py --cp-sat --cpsat-timeout 100 > "$OUT/force59.txt"
cmp "$OUT/force59.txt" verification/force59.txt
"$OUT/solve/bin/python" -I -B thomas/force59.py --size 58 --cp-sat --cpsat-timeout 180 > "$OUT/force58.txt"
cmp "$OUT/force58.txt" verification/force58.txt
"$OUT/solve/bin/python" -I -B code/full_lines.py "$OUT/endpoints.json"
"$OUT/solve/bin/python" -I -B code/replay_lp.py
"$OUT/solve/bin/python" -I -B code/compare_lines.py
"$OUT/solve/bin/python" -I -B code/compare_cpsat.py
"$OUT/solve/bin/python" -I -B code/replay_forcing.py --cpsat-workers 1 --cpsat-timeout 600
~~~

The optional endpoint generator uses one CP-SAT worker, seed 1 and linearization level 2. At side 75 allow support through the threshold plus one and elsewhere use the threshold itself. Each axial line must sum to eight quarter units. Cells have cap one, except on F74_0 where cells on an axis with fewer than eight available positions have cap two. A nonaxial line can violate the bound only if its total cap exceeds eight. The generator and the independent integer check of the stored vectors require feasibility only. Different feasible vectors may be returned.

[Support LP output](verification/support-lp.txt) covers ten boards and budgets zero through ten. Each row gives the board, budget, support size and objective. The replay first recomputes the exact certificates and requires agreement on both the LP radius lower bound and saturation threshold before using the shortcut. Empty supports give zero. After certified saturation the objective is the row bound. Elsewhere GLOP solves the reconstructed model. The checker requires absolute agreement within 0.00001 and identical rounding to three decimals.

The [line comparison](verification/line-comparison.txt) separates omitted constraints until no positive-site line exceeds two by more than 1e-8. It includes every positive insertion weight and reports the maximum reconstructed excess in the final solution. At P92, r = 3, it also reconstructs both primal and dual vectors using rational arithmetic and checks all lines exactly. The [generic baseline](verification/baseline.txt) independently builds binary line constraints for three smaller C148 exclusions. It uses one CP-SAT worker, seed 1 and a 30-second solve limit per case. Times are solver time and total time including setup, in seconds. UNKNOWN is inconclusive.

The [two smaller seeds](thomas/force59.md) have separate commands. Each runs a deterministic depth-first search and then CP-SAT with one worker, seed 1 and linearization level 0. The [59-point run](verification/force59.txt) has 911 candidates and 27,727 calls. The [58-point run](verification/force58.txt) has 950 candidates and 151,061 calls. The pools are formed before propagation. Both methods exclude alternatives among completions of size 148. Each axis has total deficit two by cardinality, so explicit deficit sums in the model preserve feasibility. Checking the stored 62-point propagation core does not repeat the search that found it. See [the core search commands](thomas/README.md) to repeat the cyclic starts and perturbations.

For `replay_forcing.py` the original [CP-SAT output](verification/forcing.txt) must show twelve INFEASIBLE outcomes on eleven boards. This includes T148 with 801 candidates at size 62 and 875 candidates at size 60. The original ten models use seed 1 and linearization level 2. Both the replay and `code/verify_all.py --verify-cpsat` pass the worker count and the per-solve time limit in seconds to both T148 checks. Use one worker, especially on D94 where additional workers can increase the runtime. Increase the timeout if a run returns UNKNOWN. An inconclusive solve fails the replay. The tested subset sizes are upper bounds. The prefix core gives the stronger bound of 64 on F74_0. For the alternative orders, run `python3 -I -B code/cyclic_cores.py "$OUT/cyclic.json"` and compare against `certificates/cyclic_cores.json`. Indices start at zero in sorted coordinates and wrap once. These six orders are fixed examples, without a claim of optimality.

## Figures and historical data

The following commands regenerate the figures in a temporary copy. Skip this step when building the paper from the supplied vector figures.

~~~sh
python3.9 -m venv "$OUT/plot"
"$OUT/plot/bin/python" -m pip install -r requirements-figures.txt -c constraints-figures.txt
mkdir "$OUT/plots"
cp -R certificates code phase2 phase4 phase7 thomas "$OUT/plots/"
SOURCE_DATE_EPOCH=1797984000 MPLCONFIGDIR="$OUT/mpl" "$OUT/plot/bin/python" -B "$OUT/plots/code/make_figures.py"
~~~

The two constraints files pin transitive packages from the reference macOS environments. The reproduction targets are numerical and visual agreement. Byte comparisons apply to the supplied files and deterministic serial replay records. Font and backend versions can affect output bytes. Figure 3 reads prefix lengths from the same `c_pref` fields verified against the reconstructed order. Table 6 distinguishes the prefix-derived core from seven cyclic examples. The additional 62-point propagation core is reported separately. Figure 3 and the U column of Table 6 use the original 60-point forcing set for T148. Computational Result 7.4 improves this to 58. Run `python3 -I -B code/check_orbits.py` for the separate historical checks described in the data dictionary. See the [data dictionary](phase7/README.md#historical-search) for their scope.

## Build the English PDF and source bundle

~~~sh
python3 -I -B code/package_arxiv.py "$OUT/lp_near_extremal_arxiv.tar.gz"
mkdir "$OUT/src" "$OUT/pdf"
tar -xf "$OUT/lp_near_extremal_arxiv.tar.gz" -C "$OUT/src"
(
  cd "$OUT/src" || exit 1
  tectonic --keep-logs --outdir "$OUT/pdf" lp_near_extremal_en.tex
)
~~~

The expected output has 28 pages, six numbered tables, three figures and no unresolved references. The bibliography is embedded. The archive has exactly four members. The PDF of the full paper, [submission metadata](arxiv/metadata.txt), PNG previews, code and search records stay outside the source archive. Tectonic uses its default v33 bundle. After the first build, add `--only-cached` to build offline. The source also supports pdfLaTeX with the listed packages. Different engines may change pagination. The packager refuses to overwrite an existing file.
