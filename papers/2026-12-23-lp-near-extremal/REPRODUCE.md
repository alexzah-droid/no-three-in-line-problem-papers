# Reproducing the English manuscript

Run these commands from `papers/2026-12-23-lp-near-extremal` in a clean checkout. Record `git rev-parse HEAD` and retain the manifest. The [input provenance](README.md#provenance) and [historical records](phase7/README.md) describe the benchmark sources.

Reference environment: macOS 26.7.3, x86-64, Intel Core i5-1038NG7, 16 GiB RAM, Python 3.9.6, Apple Clang 21.0.0, Tectonic 0.17.0. The solver and plot dependencies have different NumPy requirements. See the [environment versions](verification/environment.txt). The default checks and packaging need only the Python standard library.

## Integrity, geometry and tables

~~~sh
OUT=$(mktemp -d)
sha256sum -c MANIFEST.sha256
python3 -I -B code/verify_rle.py --exhaustive
python3 -I -B code/verify_all.py
python3 -I -B code/check_symmetry.py
~~~

On macOS use `shasum -a 256 -c MANIFEST.sha256`. Compare with [RLE output](verification/rle.txt) and [seven verification suites](verification/checks.txt). The RLE log abbreviates the local path. File hashes cover raw bytes. Table 1 hashes cover canonical coordinates as defined in the [README](README.md).

1. The ten boards must pass direction and exhaustive determinant tests. The main checker rebuilds blocking multiplicities, symmetries and rotation examples.
2. Global LP bounds are checked on 1,336,828 maximal lines for each of the three boards of side 75.
3. Support LP certificates give exact exclusions and saturation thresholds. At each threshold two primal solutions and a strict dual bound at the preceding budget suffice.
4. The graph checker verifies cliques and proper colorings, branches over color classes for budgets five and eight, tests the 286 triples of B and enumerates the example on the four-by-four grid.
5. The checker verifies 23 forest representatives and two cyclic witnesses, including an alternative optimum on C148. It recomputes all subset costs in the displayed comparison and checks the 32-point example. The latter is constructed by greedy insertion on `P4` ordered by blocking count plus 1.25 times a uniform variate (Python `Random(23)`, lexicographic input). Check a triple against every previously chosen pair before accepting a point. The search statuses are compared with the required cases, input digests and sizes.
6. Suite 6 checks the ten supplied subsets for membership and cardinality, reconstructs the propagation cores from integer-scaled greedy scores and lexicographic pruning, and recomputes all 879 final removals and 790 historical trials. Uniqueness requires the separate CP-SAT replay.
7. The checker compares all four tables, the C148 appendix and selected inline claims to the data. Numerical entries in Table 2 are compared to stored rounded values.

The original discovery scripts for the fixed CP-SAT subsets, LP certificates, cliques and colorings are unavailable. In particular, `U` gives the size of one supplied subset. There is no reproducible claim about the cost of discovering that subset, its minimality or the generation order of the stored coloring.

The [overlap check](code/check_symmetry.py) enumerates the eight square isometries, forms all 24 seeds at side 75 and compares all 276 pairs. On sides 90 and 92 it maximizes intersection with a symmetry image of the supplied padded board. Use [the recorded output](verification/overlap.txt) for comparison.

For the optional provenance check, pass the path to `data/records.json` from either catalogue checkout to `code/check_symmetry.py` as its only argument. The checker compares the coordinates rather than relying on filenames. These raw catalogue files are external.

| Catalogue commit | File SHA-256 |
|---|---|
| [5537561](https://github.com/ThomasPrellberg/ntil/tree/5537561d6a5e891808a0e0b4fa58a826c81aff73) | `d3c6a60f818841f9d6622f373416887149f7c9389b0a3211f7e861a3361cbd10` |
| [3834f5d](https://github.com/ThomasPrellberg/ntil/tree/3834f5d2da1010ee143f48594851db405c1d09c5) | `23ae903796dd5613a655d6d7c92d76571059ff288794e912e1d3ed3ee95e812e` |

## Repeat the exclusion searches

~~~sh
c++ -O3 -std=c++17 code/lemma2_solver_v2.cpp -o "$OUT/solver"
python3 -I -B code/test_solver.py "$OUT/solver"
python3 -I -B code/replay_bnb.py "$OUT/solver" "$OUT/bnb.json" --jobs 2 > "$OUT/times.txt"
cmp "$OUT/bnb.json" verification/bnb.json
"$OUT/solver" data/C148.txt 4 2 1 "$OUT/positive.json" 75
~~~

The first command builds the serial solver. The regression compares all 72 decisions on the four-by-four example with direct enumeration and validates returned witnesses. Two serial jobs run distinct exclusion cases. The final command is a positive control and must return SAT. The solver arguments are coordinate file, deletion budget, target size, maximum number of solutions, output file and grid side. No random seed is used. A greedy matching gives a lower bound before the exact cover search. The [replay records](verification/bnb.json) include input SHA-256 digests and counters. All 99 searches must return UNSAT. The [timings](verification/timings.txt) are separate, in completion order (board, k, r, status, nodes, elapsed seconds). They include graph construction. Small-support and empty-core exits have zero search nodes. Timing and execution order can vary. The following lists give budgets for successive target sizes beginning with one.

| Input in data/ | Budgets in target-size order |
|---|---|
| C148.txt | 1, 3, 4, 6, 7, 8, 10, 11 |
| F74_0_emb_0_0.txt | 1, 3, 5, 6, 8, 9, 10, 11, 12 |
| F74_1_emb_0_0.txt | 1, 3, 5, 6, 8, 9, 11, 12 |
| D90.txt, D92.txt, D96.txt | 0 through 9 |
| P90.txt, P92.txt, D94.txt, D98.txt | 0 through 10 |

Each of the 24 exact entries has a feasible witness of cost d and an exclusion at d minus one. The additional (12,9) exclusion is for F74_0. On the seven larger boards each case uses k = r + 1. Apply the radius criterion and monotonicity as in Section 6. These are lower bounds on the radius.

The executable accepts valid inputs with 2 to 192 points and side 2 to 10,000, subject to memory. Use the default serial build to reproduce counters. The historical log [k = 1 through 7](phase3/dmin_unsat_k1_to_7.txt) is retained separately.

The measured C++ source had SHA-256 `08ed1b3f22e51cdae3de7e47273dc9a07d059fd9a149a54e7d4505f3fcc3e309`. The distributed source additionally clamps budgets to the board cardinality to protect the integer sentinel. This guard changes none of the 99 inputs (maximum budget 12, minimum board size 148). We repeated the 72 small decisions and the positive control with the guard. The totals below sum individual elapsed times. With two jobs the sum exceeds wall time.

| Board | Cases | Nodes | Summed seconds |
|---|---:|---:|---:|
| C148 | 8 | 7,755,249 | 226.38 |
| F74_0 | 9 | 12,918,497 | 431.28 |
| F74_1 | 8 | 18,800,643 | 555.12 |
| D90 | 10 | 3,458,722 | 89.85 |
| P90 | 11 | 9,611,380 | 194.47 |
| D92 | 10 | 1,933,789 | 45.37 |
| P92 | 11 | 8,059,512 | 201.67 |
| D94 | 11 | 2,593,192 | 116.24 |
| D96 | 10 | 2,409,483 | 72.67 |
| D98 | 11 | 8,938,684 | 228.60 |

## Repeat the numerical LP and strong forcing tests

~~~sh
python3 -m venv "$OUT/solve"
"$OUT/solve/bin/python" -m pip install -r requirements-solvers.txt
"$OUT/solve/bin/python" -I -B code/replay_lp.py
"$OUT/solve/bin/python" -I -B code/compare_lines.py
"$OUT/solve/bin/python" -I -B code/compare_cpsat.py
"$OUT/solve/bin/python" -I -B code/replay_forcing.py --workers 1 --timeout 600
~~~

[Support LP output](verification/support-lp.txt) covers ten boards and budgets zero through ten. Each row gives the board, budget, support size and objective. Empty supports give zero. After certified saturation the objective is the row bound. Elsewhere GLOP solves the reconstructed model. The checker requires absolute agreement within 0.00001 and identical rounding to three decimals.

The [line comparison](verification/line-comparison.txt) separates omitted constraints until no positive-site line exceeds two by more than 1e-8. At P92, r = 3, it also reconstructs both primal and dual vectors using rational arithmetic and checks all lines exactly. The [generic baseline](verification/baseline.txt) independently builds binary line constraints for three smaller C148 exclusions. It uses one CP-SAT worker, seed 1 and a 30-second solve limit per case. UNKNOWN is inconclusive.

[CP-SAT output](verification/forcing.txt) must show INFEASIBLE ten times for the alternative-completion model. The runs use seed 1, linearization level 2 and a per-board time limit in seconds. Use one worker, especially on D94 where additional workers can increase the runtime. Increase the timeout if a run returns UNKNOWN. An inconclusive solve fails the replay. The tested subset sizes are upper bounds. The propagation core gives the stronger bound of 64 on F74_0.

## Figures and historical data

The following commands regenerate the figures in a temporary copy. Skip this step when building the paper from the supplied vector figures.

~~~sh
python3 -m venv "$OUT/plot"
"$OUT/plot/bin/python" -m pip install -r requirements-figures.txt
mkdir "$OUT/plots"
cp -R certificates code phase2 phase4 phase7 "$OUT/plots/"
SOURCE_DATE_EPOCH=1797984000 MPLCONFIGDIR="$OUT/mpl" "$OUT/plot/bin/python" -B "$OUT/plots/code/make_figures.py"
~~~

The plots are deterministic functions of the stored data. Font and backend versions can affect output bytes. Figure 3 uses only the forcing and propagation data. Run `python3 -I -B code/check_orbits.py` for the separate historical checks in Appendix B. See the [data dictionary](phase7/README.md#historical-search) for their scope.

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

The expected output has 15 pages, four tables, three figures and no unresolved references. The bibliography is embedded. The archive has exactly four members. The PDF of the full paper, [submission metadata](arxiv/metadata.txt), PNG previews, code and search records stay outside the source archive. Tectonic uses its default v33 bundle. After the first build, add `--only-cached` to build offline. The source also supports pdfLaTeX with the listed packages. Different engines may change pagination. The packager refuses to overwrite an existing file.
