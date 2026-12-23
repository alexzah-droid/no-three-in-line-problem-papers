# Local Augmentation and Linear Programming for Near-Extremal No-Three-in-Line Configurations

**Author:** Alexander Zakharov

This folder contains the English preprint (LaTeX source, figures, and compiled PDF), the 10 near-extremal no-three-in-line configurations in standard RLE format, solver source code, and verification scripts for **"Local Augmentation and Linear Programming for Near-Extremal No-Three-in-Line Configurations"** (December 23, 2026).

## Manuscript

- **PDF (English):** [lp_near_extremal_en.pdf](lp_near_extremal_en.pdf)
- **LaTeX source (English):** [lp_near_extremal_en.tex](lp_near_extremal_en.tex)
- **Figures:** [figures/](figures/)

## Configurations (`data/`)

All 10 configurations are stored in standard Life / `ntil` RLE format (`x = n, y = n`) and certified collinearity-free ($T(S) = 0$) by exact integer arithmetic:

| Board | Grid $n$ | Points $N$ | Deficit $\Delta = 2n - N$ | Canonical SHA-256 (prefix) | RLE File |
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

## Folder Structure

- `lp_near_extremal_en.pdf` — compiled English manuscript.
- `lp_near_extremal_en.tex` — LaTeX source of the English manuscript.
- `figures/` — manuscript figures (`fig1_lp_saturation`, `fig2_dmin_and_clique_gap`, `fig3_forcing_cliff_and_scaling`, in PDF and PNG).
- `data/` — all 10 near-extremal configurations in standard RLE format.
- `code/` — solver source files and verification/analysis scripts:
  - `verify_rle.py` — standalone zero-dependency exact-integer verifier for all 10 RLE files in `data/`.
  - `lemma2_solver.cpp`, `lemma2_solver_v2.cpp` — C++ exact branch-and-bound local-augmentation solvers.
  - `step1_prepare_data.py`, `step2_profiles_and_r01.py`, `step5_geometric_analysis.py` — blocking-profile and geometric analysis scripts.
  - `verify_certificates.py`, `verify_all.py`, `generate_aux_certificates.py`, `make_figures.py` — certificate generation, full-archive verification, and figure generation scripts.

## Quick Verification

Verify all 10 RLE configurations ($n$, $N$, $\Delta$, $T(S) = 0$, and canonical SHA-256) with zero external dependencies:

```bash
python3 -I -B code/verify_rle.py
```

To also run an exhaustive $O(N^3)$ cross-product collinearity check across all triples:

```bash
python3 -I -B code/verify_rle.py --exhaustive
```
