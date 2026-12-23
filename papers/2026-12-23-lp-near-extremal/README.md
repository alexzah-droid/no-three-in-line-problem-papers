# Local Augmentation and Linear Programming for Near-Extremal No-Three-in-Line Configurations

Aleksandr Zakharov · December 23, 2026 · English preprint

[Read the paper](lp_near_extremal_en.pdf) · [LaTeX source](lp_near_extremal_en.tex) · [Reproduce the results](REPRODUCE.md) · [Submission metadata](arxiv/metadata.txt)

On one 148-point configuration in a 75 by 75 grid, eleven deletions allow at most seven simultaneous insertions. Yet a set of thirteen candidates passes every triple test, with at most nine deletions per triple. Different triples can use different deletions. The three lower bounds on the number of deletions required for an improvement are 12, 13 and 13. The existence of a 149-point configuration remains undecided by these local tests.

## Start here

From this directory, verify the files, run the standard-library checks and create a source bundle in a fresh directory.

~~~sh
sha256sum -c MANIFEST.sha256
python3 -I -B code/verify_rle.py --exhaustive
python3 -I -B code/verify_all.py
OUT=$(mktemp -d)
python3 -I -B code/package_arxiv.py "$OUT/lp_near_extremal_arxiv.tar.gz"
~~~

On macOS use `shasum -a 256 -c MANIFEST.sha256`. The source bundle contains the English manuscript with embedded bibliography and three vector figures. All four files are in this directory tree. The [metadata](arxiv/metadata.txt) is for manual entry. No upload is performed.

The standard checks validate witnesses, rational inequalities, archived solver records and all four tables. Follow [the replay instructions](REPRODUCE.md) to repeat the 25 exclusion searches, ten uniqueness tests and numerical LP checks. A solver status alone cannot establish infeasibility.

## Evidence

- [Certificates](certificates/) contain rational primal and dual data, cliques, colorings, propagation cores, cascades and historical search summaries.
- [Phase 2](phase2/) and [phase 3](phase3/) contain search records and 23 witnesses, including [seven simultaneous insertions](phase3/minA_C148_k7_r11.json).
- [Phase 4](phase4/) and [phase 7](phase7/) contain subsets and propagation records. The [92-point subset on P92](certificates/forcing_set_P92_size92.json) is stored separately.
- [Replay results](verification/), [source code](code/) and [figures](figures/) accompany the manuscript. The [manifest](MANIFEST.sha256) covers every file except itself.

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

Plain whitespace-separated coordinate files (`x y`, one point per line) for the three $n = 75$ boards are also provided in `data/C148.txt`, `data/F74_0_emb_0_0.txt`, and `data/F74_1_emb_0_0.txt` for direct use with `code/lemma2_solver_v2.cpp`.
