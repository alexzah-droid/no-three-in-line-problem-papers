# Reproduction guide

Work from `papers/ntil-tabu-records` in a clean checkout. Record the version with `git rev-parse HEAD`. The reference runs used Python 3.9.6, Apple Clang 21.0.0, C++17 and pdfLaTeX from TeX Live 2026. Use a compiler with unsigned 128-bit integer support for the explicit shuffle. All Python programs use the standard library. Run shell blocks in sequence, retaining the same temporary directory.

## File integrity and exact geometry

~~~sh
OUT=$(mktemp -d)
sha256sum -c MANIFEST.sha256
python3 -I -B code/directions.py
python3 -I -B code/check.py
python3 -I -B code/triples.py
python3 -I -B code/figures.py
~~~

Use `shasum -a 256 -c MANIFEST.sha256` on macOS. Hashes of RLE files cover their original bytes, including line breaks. The table shows the first twelve hexadecimal characters. Coordinates are zero-based, with x increasing rightwards and y downwards. In a run-length encoded board, b skips empty cells, o marks occupied cells, $ advances rows and ! ends the board.

- [Direction check](verification/directions.txt) compares primitive directions up to sign at each pivot.
- [Geometry check](verification/geometry.txt) uses a separate parser and an integer key for each line. It verifies inclusion maximality on the 35 main boards, the worked examples, all 35 table rows, derived bounds and replay records. Its replay checks read stored outcomes. Run the solvers below to regenerate the files.
- [Triple check](verification/triples.txt) evaluates all 154,399,605 integer determinants across 36 boards. None of the determinants vanishes. Re-encoding preserves 36 point sets and 33 byte sequences. The three formatting differences are at 166, 174 and 194.
- The figure checker compares the two standalone TikZ sources with the catalogue columns. The English PDF can be rebuilt with the supplied vector figures.

The [original witness archive](https://github.com/alexzah-droid/no-3-inline-problem/tree/a0d5d12ffa97b2242887e771e5fbb1e44e1977a8/records) is the source of the 36 unchanged RLE files, solver implementations, historical metadata and two independent Python checks. See [the original license](code/LICENSE). The [earlier archive](https://github.com/alexzah-droid/no-3-inline-problem/tree/052bb33937f3e4773de5161c07588fd9753f7be1/records) supplies prior142.rle and contains byte-identical copies of both 108 witnesses. The 107 and 154 intermediate inputs come from [the archived solver inputs](https://github.com/alexzah-droid/no-3-inline-problem/tree/a0d5d12ffa97b2242887e771e5fbb1e44e1977a8/records/solver/inputs). Numbered seeds are from the initial catalogue revision. See [source credits](data/credits.json).

## Catalogue comparison

~~~sh
python3 -I -B code/catalogue.py
~~~

This optional network check downloads three pinned copies of `data/records.json` and verifies their SHA-256 digests before parsing. It executes no remote code. For offline use, supply the three files from the revisions linked in the [README](README.md) in chronological order.

~~~sh
python3 -I -B code/catalogue.py --local "$A/data/records.json" "$P/data/records.json" "$L/data/records.json"
~~~

Here A, P and L are paths to the initial, pre-merge and merged catalogue checkouts. The source files have 207, 211 and 235 entries. The old generated web export can lag behind the source. For each corner, a point enters a square once its side exceeds both distances from that corner. Counting these thresholds determines the whole column, including larger boards obtained by padding. All 141 rows must match [the supplied table](data/catalogue.csv). The 24 added configurations must agree as point sets with the local files. The added_file column records explicit contributions to this particular merge.

For an additional independent check using [Prellberg's C++ verifier](https://github.com/ThomasPrellberg/ntil/blob/5537561d6a5e891808a0e0b4fa58a826c81aff73/tools/verify.cpp), set A to the initial checkout as above.

~~~sh
c++ -O3 -std=c++17 -pthread "$A/tools/verify.cpp" -o "$OUT/verify"
python3 -I -B - <<'PY' | "$OUT/verify"
from pathlib import Path
import runpy
parse = runpy.run_path("code/directions.py")["parse_rle"]
for f in sorted(Path("data/records").glob("*.rle")):
    n, points = parse(f.read_text())
    print(n, len(points), *(v for p in points for v in p))
PY
~~~

Expect [36 OK lines](verification/prellberg.txt).

## Search replays

~~~sh
c++ -O3 -std=c++17 code/asym_tabu.cpp -o "$OUT/asym_tabu"
c++ -O3 -std=c++17 code/sym_tabu.cpp -o "$OUT/sym_tabu"
"$OUT/asym_tabu" data/seeds/172.rle 175 313 0 "$OUT/example" 5175 4140 318
cmp "$OUT/example_n175_k318.rle" data/records/n175_k318_asym.rle
python3 -I -B code/replay.py "$OUT" --workers 2 > "$OUT/replay.txt"
diff -u verification/replay.txt "$OUT/replay.txt"
~~~

The single example writes six feasible boards. Compare [sizes and steps](verification/steps175.txt). The full command expects [31 byte-identical files](verification/replay.txt). To repeat only one case, use `python3 -I -B code/replay.py "$OUT" --size 175`. The job list gives each seed, input, target and loop step. A zero step indicates that the initial padding or crop attained the target. For 151 the symmetric solver first constructs 268 points using half-turn symmetry and seed 2151. The next stage uses seed 3151. Each job runs in a new temporary directory.

The asymmetric command accepts an input RLE, grid side, minimum size to save, seconds, output prefix, seed, step limit and stop size. The symmetric command takes the grid side, orbit size, minimum size to save, reporting threshold, seconds, prefix, seed, step limit and stop size. Use the supplied inputs and step limits. A zero time limit disables the clock cutoff. Both solvers use the same explicit paired Fisher-Yates shuffle and mt19937_64 engine. The original implementation delegated shuffling to the standard library. Changing that implementation or the point order can change the trajectory.

The replays cover construction stages that yielded the deposited files, including transfers. Their stopping steps were recovered by rerunning the searches. They are not timing measurements. The three files for 166, 174 and 194 are upper-left windows of the boards for 167, 175 and 195. The remaining main file for 108 was retained. The [historical summary](data/phase_summary.csv) preserves selected fields from the five phase logs. Its 197 rows cover 90 target sizes. Empty fields for phase 1 reflect its separate subruns. Individual trials from the previous draft's six-size comparison were unavailable. That comparison has been removed.

## English source bundle and PDF

~~~sh
python3 -I -B code/package_arxiv.py "$OUT/ntil_tabu_arxiv.tar.gz"
mkdir "$OUT/src" "$OUT/pdf"
tar -xf "$OUT/ntil_tabu_arxiv.tar.gz" -C "$OUT/src"
(
  cd "$OUT/src" || exit 1
  export SOURCE_DATE_EPOCH=1797984000 FORCE_SOURCE_DATE=1
  for pass in 1 2 3
  do
    pdflatex -no-shell-escape -halt-on-error -file-line-error -interaction=nonstopmode -output-directory="$OUT/pdf" ntil_tabu_en.tex || exit 1
  done
)
~~~

The expected output has five pages and two figures. No external bibliography, network access or shell escape is needed. The PDF identifier can vary with the build directory. The source archive includes exactly three files. The [metadata](arxiv/metadata.txt), search files, PNG previews and earlier Russian files stay outside it.

To rebuild the figures independently, use `python3 -I -B code/figures.py --write` in a working copy, then compile each English figure source with pdfLaTeX and the standalone and TikZ packages. The PNG files are previews rendered at 220 dpi.
