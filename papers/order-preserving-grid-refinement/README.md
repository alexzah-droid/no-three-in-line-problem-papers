# Order-Preserving Local Grid Refinement for Two-Pass Lower Bounds in the No-Three-in-Line Problem

*Application to the mod-17 ($p = 17$) wavefront construction*

- **Author:** Alexander Zakharov (Alex Zah)
- **Version:** Preprint v5.1 (21 December 2026)
- **Construction parameter:** mod-17 ($p = 17$)
- **Status:** ready for submission to Thomas Prellberg
- **Repository folder:** [papers/order-preserving-grid-refinement](https://github.com/alexzah-droid/no-three-in-line-problem-papers/tree/main/papers/order-preserving-grid-refinement)

## Abstract / Overview

Changing the second-pass density late in a two-pass sweep preserves the blocking costs of earlier receivers. We present an integer grid refinement that preserves the sweep order, including ties. Applied to the mod-17 ($p = 17$) construction of `radon_spectrist`, this allows reusing a coarse certificate and checking a seven-cell correction (`Y7`) at twice the resolution, starting from 198 receiver triangles.

Under the ordered-sweep criterion of Prellberg and four normalized angular bounds of at most 1, we obtain the conditional lower bound
$$\liminf_{n\to\infty} \frac{D(n)}{n} > 1.568334666$$
with angular slack above $1.39 \cdot 10^{-9}$ (and a strict bound of $1.568334667657704$ under sharper angular bounds). Separately, we solve a linear extremal problem: fixing the inner $92 \times 92$ square of `Y77` up to scale, the largest mass allowed by the line tests is $361423861 / 230299656$, even with arbitrary densities outside, and we solve the axis problem for arbitrary rectangular interiors.

## Files

- `mod17.tex` — self-contained LaTeX source (Preprint v5.1)
- `mod17.pdf` — compiled PDF (built with Tectonic)
- `docs/` — verification notes referenced in the bibliography (`AUDIT.md`, `GEOMETRY.md`)
- `data/` — patch definitions (`y7.json`, `y77.json`) and SHA-256 manifests (`SHA256SUMS`, `UPSTREAM.sha256`, `GENERATED.sha256`)
- `code/` — verification entry point (`verify.py`), supporting library modules (`lib/`), and paper-level check scripts (`paper_checks/`, including `check_optimum.py`, `check_axis.py`, `check_axis_lp.py`, `check_boxes.py`, `independent.py`, `strip_kernel.cpp`)
- `README.ru.md` — Russian version of this document

## How to Compile

```bash
tectonic mod17.tex
```

(Standard `pdflatex mod17.tex` run twice also produces the PDF.)

## How to Verify

Standalone algebraic and LP checks from the paper are archived in `code/paper_checks/` (for example `check_optimum.py`, `check_axis.py`, `check_axis_lp.py`, `check_boxes.py`, and `test_independent.py`), and the full verification driver and modules are archived in `code/verify.py` and `code/lib/` alongside the manifests in `data/`.
