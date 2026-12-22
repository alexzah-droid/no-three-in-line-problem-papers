# Improving 35 Lower Bounds in the `ntil` Catalogue for the No-Three-in-Line Problem

**Author:** Aleksandr Zakharov

## Manuscripts

- **English (primary, arXiv / `pdflatex`-ready):** [`ntil_tabu_en.pdf`](ntil_tabu_en.pdf) · [`ntil_tabu_en.tex`](ntil_tabu_en.tex) (9 pages)
- **Russian (ancillary):** [`ntil_tabu_ru.pdf`](ntil_tabu_ru.pdf) · [`ntil_tabu_ru.tex`](ntil_tabu_ru.tex) (10 pages)

## Summary

- **35 improved lower bounds** on $D(n)$ over $106 \le n \le 198$ relative to the [`ntil` catalogue](https://github.com/ThomasPrellberg/ntil/tree/5537561d6a5e891808a0e0b4fa58a826c81aff73) snapshot of `2026-12-22T19:46:12Z` (source revision `5537561`), with gains summing to **63 points** (largest gain: $D(175) \ge 318$, $+6$).
- **Mutually exclusive bound classification:** 7 implied lifts ($+11$), 4 implied crops ($+7$), 1 direct catalogue crop ($n=178$, $C_4$, $+2$), 1 crop plus two greedy insertions ($n=195$, $+2$), 1 earlier witness retained in Phase 2C ($n=108$, $+3$), and 21 remaining search bounds ($+38$).
- **Archive & verification:** All 36 RLE witnesses (35 bounds + earlier $C_4$ witness at $n=108, k=196$), SHA-256 manifest, C++ solvers, phase scripts, phase summaries, and catalogue metadata are archived at [`alexzah-droid/no-3-inline-problem` (commit `6d44019`)](https://github.com/alexzah-droid/no-3-inline-problem/tree/6d44019585279fd9edc60d8c59aa05ef0a07a8dc/records) and verified $T = 0$ by both `records/solver/verify_rle.py` and `ThomasPrellberg/ntil` `tools/verify.cpp`.

## Figures

- `fig_density_improvement.{tex,pdf,png}` and `fig_density_improvement_ru.{tex,pdf,png}`
- `fig_gains_by_n.{tex,pdf,png}` and `fig_gains_by_n_ru.{tex,pdf,png}`
