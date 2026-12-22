# Thirty-Five New Lower Bounds for the No-Three-In-Line Problem

Canonical preprints (EN and RU) documenting **35 dual-verified lower bounds** (`+63` cumulative points) improving the `ntil` catalogue snapshot (`2026-12-22T19:46:12Z`) across `n ∈ [60, 200]`, closed under exact single-step lifts (`D(n+1) >= D(n)`) and border crops (`D(n-1) >= D(n) - 4`).

## Files
- `ntil_tabu_en.tex` / `ntil_tabu_en.pdf` — English arXiv-ready preprint (pdfLaTeX-compatible, no `fontspec`).
- `ntil_tabu_ru.tex` / `ntil_tabu_ru.pdf` — Russian version with full parity and Russian-labeled figures (recommended as an arXiv ancillary file alongside the EN submission).
- `fig_density_improvement.{tex,pdf}`, `fig_gains_by_n.{tex,pdf}` — English figures.
- `fig_density_improvement_ru.{tex,pdf}`, `fig_gains_by_n_ru.{tex,pdf}` — Russian-labeled figures.

## Build
```bash
# EN (pdfLaTeX or Tectonic)
pdflatex ntil_tabu_en.tex && pdflatex ntil_tabu_en.tex
# or: tectonic ntil_tabu_en.tex

# RU (XeLaTeX or Tectonic)
tectonic ntil_tabu_ru.tex
```

## Witnesses & Solver Archive
All 36 RLE witnesses (35 closed records + `n108_k196_c4.rle`), `verified_records.json`, C++ solver source code, phase scripts, run logs, and the hashed `2026-12-22T19:46:12Z` catalogue snapshot are archived in:
`https://github.com/alexzah-droid/no-3-inline-problem/tree/main/records`
