# Local Augmentation and Linear Programming for Near-Extremal No-Three-in-Line Configurations

**Author:** Alexander Zakharov ([`alexzah@gmail.com`](mailto:alexzah@gmail.com))

This folder is a self-contained preprint and verification package for **"Local Augmentation and Linear Programming for Near-Extremal No-Three-in-Line Configurations"** (December 23, 2026). It contains the English manuscript (LaTeX source, figures, and compiled PDF), all 10 benchmark configurations in standard RLE format (plus plain coordinate files for $n = 75$), exact rational and integer certificates, minimizer witnesses, strong forcing subsets, the C++/OpenMP branch-and-bound solver, verification and figure-generation scripts, and a SHA-256 manifest.

## Manuscript

- **PDF (English):** [lp_near_extremal_en.pdf](lp_near_extremal_en.pdf)
- **LaTeX source (English):** [lp_near_extremal_en.tex](lp_near_extremal_en.tex)
- **Figures:** [figures/](figures/) (regenerable from the archived JSON certificates via `python3 code/make_figures.py`)

## Configurations (`data/`)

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

## Folder Structure

- `lp_near_extremal_en.pdf` — compiled English manuscript.
- `lp_near_extremal_en.tex` — LaTeX source of the English manuscript.
- `MANIFEST.sha256` — SHA-256 integrity manifest covering all published files in this folder.
- `figures/` — manuscript figures (`fig1_lp_saturation`, `fig2_dmin_and_clique_gap`, `fig3_forcing_cliff_and_scaling`, in PDF and PNG).
- `data/` — all 10 configurations in RLE format plus $n = 75$ plain coordinate files.
- `certificates/` — exact integer/rational LP certificates, clique and 405-coloring certificates, minimizer anatomy summary, inclusion-minimal propagation cores, single-point cascades, and LNS/polishing summary JSONs.
- `phase2/`, `phase3/`, `phase4/`, `phase7/` — archived $k \ge 8$ UNSAT certificates, all 23 minimizer witnesses (`phase3/minA_*.json`), `phase3/dmin_unsat_k2_to_7.log`, and strong-forcing subset certificates.
- `code/` — standalone, relative-path scripts and solver source:
  - `verify_rle.py` — zero-dependency exact-integer verifier for all 10 RLE files in `data/`.
  - `verify_all.py` — 7-suite exact-arithmetic verifier covering all Tier I certificates, deterministic ascending-lexicographic propagation-core reconstruction, archived Tier II UNSAT status records, and cell-by-cell manuscript cross-checks against `lp_near_extremal_en.tex` (plus optional CP-SAT re-execution via `--verify-cpsat`).
  - `make_figures.py` — regenerates all three manuscript figures directly into `figures/` from the archived JSON certificates (requires `matplotlib` and `numpy`).
  - `lemma2_solver_v2.cpp` — C++17/OpenMP exact branch-and-bound local-augmentation solver.

## Verification

Run all commands from this folder (`papers/2026-12-23-lp-near-extremal/`):

1. **Archive file integrity:**
   ```bash
   sha256sum -c MANIFEST.sha256
   ```
2. **Standalone RLE verification (zero external dependencies; `--exhaustive` runs the $O(N^3)$ cross-product check over all 7,961,088 triples):**
   ```bash
   python3 -I -B code/verify_rle.py --exhaustive
   ```
3. **Full Tier I certificate & manuscript verification (pure Python standard library):**
   ```bash
   python3 -I -B code/verify_all.py
   ```
4. **Optional Tier II CP-SAT strong-forcing re-verification (requires `ortools`):**
   ```bash
   python3 -I -B code/verify_all.py --verify-cpsat --cpsat-workers 4 --cpsat-timeout 120
   ```
5. **Regenerate all figures from archived JSON certificates:**
   ```bash
   python3 code/make_figures.py
   ```

## Building and Running the C++ Branch-and-Bound Solver

`code/lemma2_solver_v2.cpp` takes a whitespace-separated coordinate file (each line `x y`, e.g., `data/C148.txt`):

```bash
g++ -std=c++17 -O3 -fopenmp -o /tmp/lemma2_solver_v2 code/lemma2_solver_v2.cpp
# Usage: <coords_file> <r> <target_k> <max_solutions> [cert_out] [grid_n]
/tmp/lemma2_solver_v2 data/C148.txt 4 2 1 /tmp/c148_r4_k2.json 75
```
