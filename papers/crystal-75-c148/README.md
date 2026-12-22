# A Found Configuration of 148 Points with No Three on a Line on a 75×75 Grid

[Russian version](README.ru.md)

**Author:** Alexander Zakharov

This folder contains the English and Russian manuscripts (LaTeX sources and compiled PDFs), the coordinate dataset, and an independent exact-integer verifier for **C148** — an irreducible pure crystal of **148 points** ($m = 2n - 2$, $T(S) = 0$) with no three points collinear on the $75 \times 75$ integer grid $\{0, \dots, 74\}^2$ (December 2026).

## Manuscripts

- **PDF (English):** [c148_en.pdf](c148_en.pdf)
- **LaTeX source (English):** [c148_en.tex](c148_en.tex)
- **PDF (Russian):** [c148_ru.pdf](c148_ru.pdf)
- **LaTeX source (Russian):** [c148_ru.tex](c148_ru.tex)

## Why C148 is a Pure Crystal (`T(S) = 0`)

A configuration $S \subseteq \{0, \dots, 74\}^2$ is a **pure crystal** when it contains zero collinear triples ($T(S) = 0$). This is certified independently by two exact integer methods (no floating-point arithmetic):

1. **GCD reduced-direction check:** For every anchor point $p_i \in S$, each difference vector $(\Delta x, \Delta y) = p_j - p_i$ ($j \neq i$) is divided by $g = \gcd(|\Delta x|, |\Delta y|)$ to obtain a coprime direction vector $(u_x, u_y)$ with $\gcd(|u_x|, |u_y|) = 1$ and opposite vectors identified ($21{,}756$ directed pairs corresponding to $\binom{148}{2} = 10{,}878$ unordered pairs). Zero repeated reduced directions at every anchor point is equivalent to $T(S) = 0$.
2. **Exhaustive triple check:** Direct verification of the integer cross-product condition $(x_2 - x_1)(y_3 - y_1) \neq (y_2 - y_1)(x_3 - x_1)$ across all $\binom{148}{3} = 529{,}396$ triples.

In addition, all 75 rows and all 75 columns are non-empty (73 of degree 2 and 2 of degree 1: rows $x \in \{36, 41\}$ and columns $y \in \{37, 42\}$), and $\{36, 41\} \times \{37, 42\} \cap C_{148} = \varnothing$, so removing any single row and column leaves at most 146 points (strict non-embeddability in any $74 \times 74$ coordinate subgrid). The configuration is completely asymmetric under $D_4$ ($|\operatorname{Aut}_{D_4}(C_{148})| = 1$).

## Files

- `c148_en.pdf` — compiled English manuscript.
- `c148_en.tex` — LaTeX source of the English manuscript.
- `c148_ru.pdf` — compiled Russian manuscript (6 pages).
- `c148_ru.tex` — LaTeX source of the Russian manuscript.
- `data/c148_coords.txt` — all 148 coordinates in plain text (`x y`, one point per line, lexicographically sorted).
- `code/verify.py` — zero-dependency Python 3 verification script with explicit checks (safe even under `python3 -O`), verifying both collinearity methods, row/column degrees, irreducibility, $D_4$ asymmetry, 180-degree invariant points, and canonical SHA-256 (`29028d00e3218bb150a45d206bac13a4ee1efdddc9387a826ee4e8fa25e2604d`).
- `README.ru.md` — Russian version of this README.

## Quick Verification

```bash
python3 -I -B code/verify.py
```
