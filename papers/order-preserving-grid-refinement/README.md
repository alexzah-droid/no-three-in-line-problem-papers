# Order-Preserving Local Grid Refinement for Two-Pass Lower Bounds in the No-Three-in-Line Problem

*Application to the mod-17 ($p = 17$) wavefront construction*

- **Author:** Alexander Zakharov
- **Version:** Preprint v5.1 (21 December 2026) — [release tag `opgr-v5.1`](https://github.com/alexzah-droid/no-three-in-line-problem-papers/tree/opgr-v5.1/papers/order-preserving-grid-refinement)
- **Construction parameter:** mod-17 ($p = 17$)
- **Status:** ready for submission to Thomas Prellberg
- **Repository folder:** [papers/order-preserving-grid-refinement](https://github.com/alexzah-droid/no-three-in-line-problem-papers/tree/opgr-v5.1/papers/order-preserving-grid-refinement)

## Abstract / Overview

Changing the second-pass density late in a two-pass sweep preserves the blocking costs of earlier receivers. We present an integer grid refinement that preserves the sweep order, including ties. Applied to the mod-17 ($p = 17$) construction of `radon_spectrist`, this allows reusing a coarse certificate and checking a seven-cell correction (`Y7`) at twice the resolution, starting from 198 receiver triangles.

Under the ordered-sweep criterion of Prellberg and four normalized angular bounds of at most 1, we obtain the conditional lower bound
$$\liminf_{n\to\infty} \frac{D(n)}{n} > 1.568334666$$
with angular slack above $1.39 \cdot 10^{-9}$ (and a strict bound of $1.568334667657704$ under sharper angular bounds). Separately, we solve a linear extremal problem: fixing the inner $92 \times 92$ square of `Y77` up to scale, the largest mass allowed by the line tests is $361423861 / 230299656$, even with arbitrary densities outside, and we solve the axis problem for arbitrary rectangular interiors.

## Files

- `mod17.tex` — self-contained LaTeX source (Preprint v5.1)
- `mod17.pdf` — compiled PDF (built with Tectonic)
- `docs/` — verification notes referenced in the bibliography (`AUDIT.md`, `GEOMETRY.md`)
- `data/` — patch definitions (`y7.json`, `y77.json`), SHA-256 manifests (`SHA256SUMS`, `UPSTREAM.sha256`, `GENERATED.sha256`), and reference replay logs (`logs/`)
- `code/` — verification entry point (`verify.py`), supporting library modules (`lib/`), and paper-level check scripts (`paper_checks/`, including `check.py`, `check_optimum.py`, `check_axis.py`, `check_axis_lp.py`, `check_boxes.py`, `check_source.py`, `independent.py`, `strip_kernel.cpp`)
- `README.ru.md` — Russian version of this document

## How to Compile

```bash
tectonic mod17.tex
```

(Standard `pdflatex mod17.tex` run twice also produces the PDF.)

## How to Verify

From `papers/order-preserving-grid-refinement/`:

```bash
sha256sum -c data/SHA256SUMS
python3 -B code/verify.py quick
# Replace WORK with the temporary directory printed by verify.py quick:
python3 -B code/paper_checks/check.py WORK
python3 -B code/paper_checks/check_optimum.py WORK/base/m85_p17_cert_final_96.dat data
python3 -B code/paper_checks/check_axis.py
python3 -B code/paper_checks/check_axis_lp.py
python3 -B code/paper_checks/check_source.py
python3 -B code/paper_checks/test_independent.py
```

To recompute the angular bounds from the roots (requires Clang with C++20 and `__int128`):

```bash
python3 -B code/verify.py strict --threads 1
```
