# Irreducible Pure Crystal C148 on the 75×75 Grid

**Author:** Александр Захаров (Alexander Zakharov)

This folder contains the coordinate dataset and independent exact-integer verifier for **C148** — an irreducible pure crystal of **148 points** (\(m = 2n - 2\), \(T = 0\)) with no three points collinear on the \(75 \times 75\) integer grid \(\{0, \dots, 74\}^2\) (discovered December 2026).

> **Note:** The manuscript is currently in preparation and will be added here once finalized.

## Why C148 is a Pure Crystal (`T = 0`)

A configuration \(S \subseteq \{0, \dots, 74\}^2\) is a **pure crystal** when it contains zero collinear triples (\(T(S) = 0\)). This is certified independently by two exact integer methods (no floating-point arithmetic):

1. **GCD reduced-direction check:** For every anchor point \(p_i \in S\), each difference vector \((\Delta x, \Delta y) = p_j - p_i\) is divided by \(g = \gcd(|\Delta x|, |\Delta y|)\) to obtain a coprime direction vector \((u_x, u_y)\) with \(\gcd(|u_x|, |u_y|) = 1\) (sign-normalized). Zero repeated reduced directions across all \(10{,}878\) pairs certifies that no line through \(p_i\) contains a third point of \(S\).
2. **Exhaustive triple check:** Direct verification of the integer cross-product condition \((x_2 - x_1)(y_3 - y_1) \neq (y_2 - y_1)(x_3 - x_1)\) across all \(\binom{148}{3} = 529{,}396\) triples.

In addition, every one of the 75 rows and 75 columns is non-empty (73 of degree 2 and 2 of degree 1: rows \(\{36, 41\}\) and columns \(\{37, 42\}\)), and \(\{36, 41\} \times \{37, 42\} \cap C_{148} = \varnothing\), so removing any single row and column leaves at most 146 points (strict non-embeddability in \(74 \times 74\)).

## Files

- `data/c148_coords.txt` — all 148 coordinates in plain text (`x y`, one point per line, lexicographically sorted).
- `code/verify.py` — zero-dependency Python 3 verification script checking both methods, row/column degrees, irreducibility, \(D_4\) asymmetry, and canonical SHA-256 (`29028d00e3218bb150a45d206bac13a4ee1efdddc9387a826ee4e8fa25e2604d`).
- `README.ru.md` — Russian version of this README.

## Quick Verification

```bash
python3 code/verify.py
```
