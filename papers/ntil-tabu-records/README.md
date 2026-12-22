# Thirty-Three New Lower Bounds for the No-Three-In-Line Problem via Two-Stage Symmetry-Breaking Tabu Search

Preprint (English and Russian) presenting **33 independently verified new lower bounds** (`+59` points total across `n = 106..198`) improving Thomas Prellberg's live [`ntil` catalogue](https://thomasprellberg.github.io/ntil/) (snapshot `2026-12-22T19:46:12Z`).

## Files

- **English (arXiv-ready `math.CO`):** [`ntil_tabu_en.pdf`](ntil_tabu_en.pdf) | [`ntil_tabu_en.tex`](ntil_tabu_en.tex)
- **Russian (Русская версия):** [`ntil_tabu_ru.pdf`](ntil_tabu_ru.pdf) | [`ntil_tabu_ru.tex`](ntil_tabu_ru.tex)
- **Vector figures (`pgfplots`):** [`fig_density_improvement.pdf`](fig_density_improvement.pdf) / [`fig_density_improvement.png`](fig_density_improvement.png), [`fig_gains_by_n.pdf`](fig_gains_by_n.pdf) / [`fig_gains_by_n.png`](fig_gains_by_n.png)

## Verified Witness Archive

All 33 verified Conway RLE witness files (`T = 0`, exact integer `O(k^3)` check + byte-exact RLE round-trip) and SHA-256 checksums are archived at:
- [https://github.com/alexzah-droid/no-3-inline-problem/tree/main/records](https://github.com/alexzah-droid/no-3-inline-problem/tree/main/records) (commit `54285ee`)

## Building from Source

```bash
tectonic fig_density_improvement.tex
tectonic fig_gains_by_n.tex
tectonic ntil_tabu_en.tex
tectonic ntil_tabu_ru.tex
```
