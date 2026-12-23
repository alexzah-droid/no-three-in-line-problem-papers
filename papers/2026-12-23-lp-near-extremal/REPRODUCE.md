# Reproducing the English manuscript

Use a clean checkout of this revision. Record the version with `git rev-parse HEAD`. Run the commands below from `papers/2026-12-23-lp-near-extremal` in one POSIX shell. Inputs and original results come from [revision 3a344b8](https://github.com/alexzah-droid/no-three-in-line-problem-papers/tree/3a344b86d8b513e69173f4f0cca06bb4f2e5fa46/papers/2026-12-23-lp-near-extremal). This revision adds a direct clique check for budgets five and eight, the triple test, a small counterexample, solver replays, revised figures and a source packager. All ten configurations are unchanged.

The reference runs used Python 3.9.6 on macOS, Apple Clang 21.0.0, OR-Tools 9.15.6755 and pdfLaTeX from TeX Live 2026. Solver and plotting environments are separate because their reference NumPy versions differ. The exact checks and packaging need only the Python standard library.

## Integrity, geometry and tables

~~~sh
OUT=$(mktemp -d)
sha256sum -c MANIFEST.sha256
python3 -I -B code/verify_rle.py --exhaustive
python3 -I -B code/verify_all.py
~~~

On macOS use `shasum -a 256 -c MANIFEST.sha256`. Compare with [RLE output](verification/rle.txt) and [seven verification suites](verification/checks.txt). The RLE log abbreviates the local path. File hashes cover raw bytes. Table 1 hashes cover canonical coordinates as defined in the [README](README.md).

1. The ten boards must pass direction and exhaustive determinant tests. The main checker rebuilds blocking multiplicities, symmetries and rotation examples.
2. Global LP bounds are checked on 1,336,828 maximal lines for each of the three boards of side 75.
3. Support LP certificates give exact exclusions and saturation thresholds. At each threshold two primal solutions and a strict dual bound at the preceding budget suffice.
4. The graph checker verifies cliques and proper colorings, branches over color classes for budgets five and eight, tests the 286 triples and enumerates the example on the four-by-four grid.
5. The 23 witnesses are checked for validity, deletion cost and forest structure. The stored exclusion records are checked against the required cases and coordinate file hashes.
6. The default run checks subset membership, unblocking thresholds, greedy orders, inclusion-minimal cores and all 790 earlier removal trials. The separate CP-SAT replay below tests uniqueness.
7. The checker reads the four tables, the C148 appendix and selected claims directly from the English TeX file.

## Repeat the exclusion searches

~~~sh
c++ -O3 -std=c++17 code/lemma2_solver_v2.cpp -o "$OUT/solver"
python3 -I -B code/replay_bnb.py "$OUT/solver" "$OUT/bnb.json" --jobs 2
"$OUT/solver" data/C148.txt 4 2 1 "$OUT/positive.json" 75
~~~

The first command builds the serial solver. The two jobs run distinct cases. The final command is a positive control and must return SAT. The solver arguments are coordinate file, deletion budget, target size, maximum number of solutions, output file and grid side. No random seed is used. A greedy matching gives a lower bound before the exact cover search. The [replay records](verification/bnb.json) include input SHA-256 digests and counters. All 25 searches must return UNSAT. The following lists give budgets for successive target sizes beginning with one.

| Input in data/ | Budgets in target-size order |
|---|---|
| C148.txt | 1, 3, 4, 6, 7, 8, 10, 11 |
| F74_0_emb_0_0.txt | 1, 3, 5, 6, 8, 9, 10, 11, 12 |
| F74_1_emb_0_0.txt | 1, 3, 5, 6, 8, 9, 11, 12 |

For each exact entry, the stored witness attains cost d and the search excludes d minus one. The final cases on the two embedded boards are additional exclusions. Search logs are records of execution. Checking their hashes does not repeat the search.

## Repeat the numerical LP and strong forcing tests

~~~sh
python3 -m venv "$OUT/solve"
"$OUT/solve/bin/python" -m pip install -r requirements-solvers.txt
"$OUT/solve/bin/python" -I -B code/replay_lp.py
"$OUT/solve/bin/python" -I -B code/replay_forcing.py --workers 1 --timeout 240
~~~

[Support LP output](verification/support-lp.txt) covers ten boards and budgets zero through ten. Each row gives the board, budget, support size and objective. Empty supports give zero. After certified saturation the objective is the row bound. Elsewhere GLOP solves the reconstructed model. The checker requires absolute agreement within 0.00001 and identical rounding to three decimals.

[CP-SAT output](verification/forcing.txt) must show INFEASIBLE ten times for the alternative-completion model. The runs use seed 1, linearization level 2 and a per-board time limit in seconds. Increase the timeout if a run returns UNKNOWN. A timeout is inconclusive. The tested subset sizes are upper bounds. The propagation core gives the stronger bound of 64 on F74_0.

## Figures and historical data

The following commands regenerate the figures in a temporary copy. Skip this step when building the paper from the supplied vector figures.

~~~sh
python3 -m venv "$OUT/plot"
"$OUT/plot/bin/python" -m pip install -r requirements-figures.txt
mkdir "$OUT/plots"
cp -R certificates code phase2 phase4 phase7 "$OUT/plots/"
SOURCE_DATE_EPOCH=1797984000 MPLCONFIGDIR="$OUT/mpl" "$OUT/plot/bin/python" -B "$OUT/plots/code/make_figures.py"
~~~

The plots are deterministic functions of the stored data. Font and backend versions can affect output bytes. Figure 3 uses the [historical log summary](certificates/lns_and_polishing_summary.json). The 54 trial records include seeds and the 186 repair attempts have aggregate counts. Only the recorded counts and ranges were checked. Complete inputs for a historical replay are unavailable. These searches support no exclusion or optimality result.

## Build the English PDF and source bundle

~~~sh
python3 -I -B code/package_arxiv.py "$OUT/lp_near_extremal_arxiv.tar.gz"
mkdir "$OUT/src" "$OUT/pdf"
tar -xf "$OUT/lp_near_extremal_arxiv.tar.gz" -C "$OUT/src"
(
  cd "$OUT/src" || exit 1
  export SOURCE_DATE_EPOCH=1797984000 FORCE_SOURCE_DATE=1
  for pass in 1 2 3
  do
    pdflatex -no-shell-escape -halt-on-error -file-line-error -interaction=nonstopmode -output-directory="$OUT/pdf" lp_near_extremal_en.tex || exit 1
  done
)
~~~

The expected output has 13 pages, four tables, three figures and no unresolved references. The bibliography is embedded. The archive has exactly four members. The PDF of the full paper, [submission metadata](arxiv/metadata.txt), PNG previews, code and search records stay outside the source archive. No network access or shell escape is needed during compilation. The packager refuses to overwrite an existing file.
