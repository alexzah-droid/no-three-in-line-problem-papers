# Local Augmentation and Linear Programming for Near-Extremal No-Three-in-Line Configurations

Aleksandr Zakharov · December 23, 2026 · English preprint

[Read the paper](lp_near_extremal_en.pdf) · [LaTeX source](lp_near_extremal_en.tex) · [Reproduce the results](REPRODUCE.md) · [Submission metadata](arxiv/metadata.txt)

On the 148-point configuration `C148`, eleven deletions permit at most seven simultaneous insertions. Yet a set of thirteen outside points passes all 715 four-point tests with separate deletions. Inserting that whole set costs 23 deletions. A second example of 32 points passes all 4,960 triple tests at the same budget.

With the row bound imposed, the maximum passing size falls from **13** for quadruples to **9** for five-point tests and **7** for six-point tests. The last figure gives the correct maximum but conceals 59 false positives. Of 228 seven-sets passing the six-point test, only 169 are feasible together. Their reduced graphs comprise 164 forests, four cyclic bipartite graphs and one nonbipartite graph. Uniqueness concerns insertion sets only.

The 24 minimum deletion costs for one through eight insertions on the three boards of side 75 are exact. We exhibit cyclic optimal witnesses on two boards. The radius lower bounds are 12, 13 and 13 on those boards, and 10 or 11 on each of seven larger boards. These are local results. They leave the existence of 149 points in general position on the 75 by 75 grid open.

A configuration of 149 or 150 points could share at most 136 points with any symmetry image of C148 and at most 135 with any image of either embedded solution. The [overlap check](code/check_symmetry.py) enumerates 24 distinct images and checks all 276 pairs. The largest intersection between different seeds is nine.

For pairwise compatibility on C148, the maximum clique size at budget nine is **126**. At ten it is **216**. After pruning to `P5`, every larger clique would require an independent 94-set in the graph on the 282 five-blocker cells. Exhaustive search rules this out. The simpler cover bound of 232 remains independently checkable. On the larger boards the cropped witnesses give radius intervals [10, 158] for D90 and [10, 164] for D92.

Both support models attain the row bound from the same integer threshold through budget `N` on each of the ten boards. Their objectives already differ at budget three on P92. Pruning in six specified cyclic orders improves six propagation cores, including an upper bound of **65** on the strong forcing number of C148. These are inclusion-minimal examples. Minimum cardinalities remain unknown.

## Start here

From this directory, verify the files, run the standard-library checks and create a source bundle in a fresh directory.

~~~sh
sha256sum -c MANIFEST.sha256
python3 -I -B code/verify_rle.py --exhaustive
python3 -I -B code/verify_all.py
python3 -I -B code/check_symmetry.py
python3 -I -B code/check_archive.py
python3 -I -B code/test_records.py
OUT=$(mktemp -d)
python3 -I -B code/package_arxiv.py "$OUT/lp_near_extremal_arxiv.tar.gz"
~~~

On macOS use `shasum -a 256 -c MANIFEST.sha256`. The source bundle contains the English manuscript with embedded bibliography and three vector figures. All four files are in this directory tree. The [metadata](arxiv/metadata.txt) is for manual entry. No upload is performed.

The standard checks verify feasibility, explicit costs, rational inequalities and propagation. They also compare all six tables with the records. The [solver instructions](REPRODUCE.md) repeat 99 exclusion searches, three complete enumerations, the independent-set search, ten uniqueness tests and the numerical LP calculations. Reading a recorded status alone cannot establish infeasibility.

The paper links to a fixed data and code snapshot. Run the [snapshot instructions](REPRODUCE.md#snapshot-and-manifest) before comparing the digest printed in the paper with a checkout. The manifest on the current branch also covers later edits to the manuscript itself.

## Evidence

- [Compatibility census](certificates/compatibility.json) includes all four nine-sets, the 228 seven-sets passing the six-point test and the 169 optimal seven-sets. [Replay](code/compatibility.py) verifies the solver witnesses and joins subsets. [Independent-set replay](code/replay_mis.py) reconstructs the incompatibility graph using a second pair-cost routine and calls [a C++17 decision procedure](code/mis.cpp).
- [All-line endpoints](certificates/full_line_endpoints.json) use exact quarter weights. [Six alternative cores](certificates/cyclic_cores.json) include gains after every single deletion. Both are checked by the standard suites.

- [Two cyclic minimizers and three compatibility examples](certificates/local_examples.json) include explicit insertions, deletion witnesses, cycles and subset-cost distributions. [Independent cover checks](code/local_checks.py) branch on edge endpoints and reconstruct the 32-point example.
- [Clique certificates](certificates/gr_clique_bounds_C148.json) and the [budget-nine and ten checker](code/clique_bounds.py) supplement the 405-color certificate at budget eleven. Suite 4 checks the pruning, cover and input to the separate independent-set replay.
- [Phase 2](phase2/) and [phase 3](phase3/) contain earlier exclusion records and 23 forest representatives. The 24th table entry uses the `F74_1` witness in `local_examples.json`.
- [Rational LP certificates](certificates/) and the [comparison of line models](verification/line-comparison.txt) distinguish the axial relaxation from the full model. The [phase 7 data dictionary](phase7/README.md) explains historical values and indexing.
- [Phase 4](phase4/) and [phase 7](phase7/) contain fixed subsets and propagation records. The [92-point subset on P92](certificates/forcing_set_P92_size92.json) is stored separately.
- [Replay results](verification/), [source code](code/) and [figures](figures/) accompany the manuscript. The [manifest](MANIFEST.sha256) covers all other tracked files in this folder.

## Configurations

All 10 benchmark configurations are stored in standard Life / `ntil` RLE format (`x = n, y = n`) with token-boundary line wrapping and certified collinearity-free ($T(S) = 0$) by exact integer arithmetic.

- **Coordinate convention:** Zero-based integer grid $G_n = \{0, 1, \dots, n-1\}^2$, where `x` increases left-to-right ($0 \le x < n$) and `y` increases top-to-bottom ($0 \le y < n$, matching RLE row order separated by `$`).
- **Canonical coordinate hash:** Each configuration's coordinates are sorted lexicographically as `[[x_0,y_0], ...]`, serialized with compact JSON (`json.dumps(sorted([list(p) for p in pts]), separators=(",", ":"))` in UTF-8), and hashed with SHA-256. Both Table 1 of the manuscript and `code/verify_rle.py` compare the leading **12 hexadecimal characters** of this SHA-256 digest.

| Board | Grid $n$ | Points $N$ | Deficit $\Delta = 2n - N$ | Canonical SHA-256 (12-hex prefix) | RLE File |
|---|---:|---:|---:|---|---|
| `C148` | 75 | 148 | 2 | `29028d00e321` | [`data/C148_n75_k148.rle`](data/C148_n75_k148.rle) |
| `F74_0` | 75 | 148 | 2 | `88548b69d099` | [`data/F74_0_n75_k148.rle`](data/F74_0_n75_k148.rle) |
| `F74_1` | 75 | 148 | 2 | `1210ef0b677f` | [`data/F74_1_n75_k148.rle`](data/F74_1_n75_k148.rle) |
| `D90` | 90 | 168 | 12 | `e782120b4c19` | [`data/D90_n90_k168.rle`](data/D90_n90_k168.rle) |
| `P90` | 90 | 172 | 8 | `85d75cc7d5ec` | [`data/P90_n90_k172.rle`](data/P90_n90_k172.rle) |
| `D92` | 92 | 172 | 12 | `e28b5d5af459` | [`data/D92_n92_k172.rle`](data/D92_n92_k172.rle) |
| `P92` | 92 | 174 | 10 | `cb936d10361d` | [`data/P92_n92_k174.rle`](data/P92_n92_k174.rle) |
| `D94` | 94 | 180 | 8 | `1eea53fbedb3` | [`data/D94_n94_k180.rle`](data/D94_n94_k180.rle) |
| `D96` | 96 | 184 | 8 | `3de1d3a2ce2d` | [`data/D96_n96_k184.rle`](data/D96_n96_k184.rle) |
| `D98` | 98 | 188 | 8 | `f98cd676b119` | [`data/D98_n98_k188.rle`](data/D98_n98_k188.rle) |

The C++ solver reads whitespace-separated coordinates (`x y`), one pair per line. All ten text inputs are in [data](data/). The seven larger inputs are lexicographically sorted decodings of the RLE files.

## Provenance

The two embedded solutions use the orientation in the [C148 note](../crystal-75-c148/c148_en.tex), with zero offset. Their identifiers in Flammenkamp's `all_known_solutions` snapshot are one-based lines 431,023 and 431,024. The SHA-256 reported in that note is `40951f87a20bc206462bdd531f55c85a1ef0616e13dae857cf6afd141cbee8a0`. This identifies the cited snapshot. The [archive checker](code/check_archive.py) reconstructs each original 149-byte record from the sorted coordinates and compares its individual SHA-256 digest offline. Supplying the full snapshot also verifies its digest and the two line positions. The remaining computations use the supplied coordinates directly.

In the [pinned catalogue](https://github.com/ThomasPrellberg/ntil/blob/5537561d6a5e891808a0e0b4fa58a826c81aff73/data/records.json), transpose the record at 74 to obtain `F74_0`. Direct records at 90, 92, 94, 96 and 98 need no change. Extend the boards of side 89 and 91 by an empty right column and bottom row for `P90` and `P92`. The catalogue credits Thomas Prellberg at side 74, kiro_conic for the direct boards at 90 and 92, JackYBT (Gemini and Codex) for the other five and the [95-square source](phase7/source95.rle), and Harrison Green for the historical 80-square seed.

We compared the source records with the [23 December snapshot](https://github.com/ThomasPrellberg/ntil/tree/3834f5d2da1010ee143f48594851db405c1d09c5). The eight source boards, the 80-square seed and the side-95 crop source agree. The [companion note on 35 lower bounds](../ntil-tabu-records/) gives the same catalogue bounds for the six sides considered here. In particular 148 at side 75 follows by padding the side-74 record. It is not a proof of maximality.
