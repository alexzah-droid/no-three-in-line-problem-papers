# New lower bounds for the no-three-in-line problem on $n \times n$ grids ($81 \le n \le 200$)

**Author:** Aleksandr Zakharov

## Manuscripts

- **English (primary, arXiv / `pdflatex`-ready):** [`ntil_tabu_en.pdf`](ntil_tabu_en.pdf) · [`ntil_tabu_en.tex`](ntil_tabu_en.tex) (10 pages)
- **Russian (ancillary):** [`ntil_tabu_ru.pdf`](ntil_tabu_ru.pdf) · [`ntil_tabu_ru.tex`](ntil_tabu_ru.tex) (11 pages)

## Summary

- **35 improved lower bounds** on $D(n)$ over $106 \le n \le 198$ relative to the [`ntil` catalogue](https://github.com/ThomasPrellberg/ntil/tree/5537561d6a5e891808a0e0b4fa58a826c81aff73) snapshot of `2026-12-22T19:46:12Z` (source revision `5537561`), with gains summing to **63 points** (largest gain: $D(175) \ge 318$, $+6$).
- **Mutually exclusive bound classification:** 7 implied lifts ($+11$), 4 implied crops ($+7$), 1 direct catalogue crop ($n=178$, $C_4$, $+2$), 1 crop plus two greedy insertions ($n=195$, $+2$), 1 earlier witness retained in Phase 2C ($n=108$, $+3$), and 21 remaining search bounds ($+38$).

## Reproducibility

The [witness archive at `a0d5d12`](https://github.com/alexzah-droid/no-3-inline-problem/tree/a0d5d12ffa97b2242887e771e5fbb1e44e1977a8/records) contains 36 final RLE witnesses, their SHA-256 manifest, the C++ solvers, phase scripts, job summaries and catalogue metadata. The extra witness is the earlier $C_4$ configuration at $n=108$, $k=196$. Three programs checked all 36 witnesses using two algorithms. Both direction tests and exhaustive enumeration found $T=0$. Re-encoding preserved all 36 point sets and 33 byte sequences.

The [supplementary Phase 2C inputs](https://github.com/alexzah-droid/no-3-inline-problem/tree/a0d5d12ffa97b2242887e771e5fbb1e44e1977a8/records/solver/inputs) at $(n,k)=(107,194)$ and $(154,273)$ are separate from the 36 final witnesses. The earlier $(142,253)$ input is in [`052bb33`](https://github.com/alexzah-droid/no-3-inline-problem/blob/052bb33937f3e4773de5161c07588fd9753f7be1/records/n142_k253_asym.rle). See [`REPRODUCE.md`](https://github.com/alexzah-droid/no-3-inline-problem/blob/a0d5d12ffa97b2242887e771e5fbb1e44e1977a8/records/solver/REPRODUCE.md) for hashes, commands and phase inputs. The individual author-reported V3/V4 trials in Table 3 are unavailable for independent verification.

## Building the papers

Run these commands in this directory. The supplied figure PDFs are sufficient to build the manuscripts. The Russian sources use PT Serif, PT Sans and DejaVu Sans Mono by filename.

```bash
for pass in 1 2 3; do pdflatex -halt-on-error ntil_tabu_en.tex; done
tectonic ntil_tabu_ru.tex
```

To regenerate all four figure PDFs and their PNG previews before building the papers, run

```bash
for figure in fig_density_improvement fig_gains_by_n; do
    pdflatex -halt-on-error "$figure.tex"
    tectonic "${figure}_ru.tex"
    for name in "$figure" "${figure}_ru"; do
        pdftoppm -r 220 -singlefile -png "$name.pdf" "$name"
    done
done
```
