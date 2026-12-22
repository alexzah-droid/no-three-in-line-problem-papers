# No-Three-in-Line Problem — Papers & Preprints

Russian version: [README.ru.md](README.ru.md)

This repository hosts preprints, research articles, compiled PDFs, configuration datasets, and verification code related to the **No-Three-in-Line problem** (placing points on an $n \times n$ grid with no three collinear).

## Preprints

| Paper | Version | Description | Status |
|---|---|---|---|
| [Order-Preserving Local Grid Refinement for Two-Pass Lower Bounds in the No-Three-in-Line Problem](papers/order-preserving-grid-refinement/) | Preprint v5.1 (21 Dec 2026) | Integer grid refinement preserving sweep order and ties, applied to the mod-17 ($p=17$) construction; conditional lower bound $\liminf D(n)/n > 1.568334666$ via seven-cell correction `Y7` plus linear extremal results ([PDF](papers/order-preserving-grid-refinement/mod17.pdf), [TeX](papers/order-preserving-grid-refinement/mod17.tex)) | ready for submission to Thomas Prellberg |
| [148 Points on a 75×75 Grid with No Three Collinear (C148)](papers/crystal-75-c148/) | [Release `v6`](https://github.com/alexzah-droid/no-three-in-line-problem-papers/tree/v6/papers/crystal-75-c148) (EN / RU) | Independent irreducible pure crystal $C_{148}$ of $148 = 2n - 2$ points ($T = 0$) on $75 \times 75$ — EN ([PDF](papers/crystal-75-c148/c148_en.pdf), [TeX](papers/crystal-75-c148/c148_en.tex)), RU ([PDF](papers/crystal-75-c148/c148_ru.pdf), [TeX](papers/crystal-75-c148/c148_ru.tex)), [data](papers/crystal-75-c148/data/c148_coords.txt), [`verify.py`](papers/crystal-75-c148/code/verify.py) | ready for submission |

## Repository Layout

- `papers/` — LaTeX sources, compiled PDFs, datasets, and verification code (one directory per paper)
- `pdf/` — shared compiled PDF preprints directory
- `data/` — shared point-configuration datasets and invariants
- `code/` — shared independent verification scripts and helper tools

## License

Released under the [MIT License](LICENSE).
