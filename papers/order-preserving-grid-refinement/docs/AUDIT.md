# Verification Audit Notes (mod-17, Preprint v5.1)

See also: [Geometry of the Envelopes](GEOMETRY.md) · [Verification Driver](../code/verify.py) · [Archived Reference Logs](../data/logs/)

**The bound remains conditional.** All three trees (`M85`, `Y77`, `Y7`) were reproduced from their roots, preserving the two integer patches (`data/y77.json`, `data/y7.json`), the scale factor $s$, and the four generation checksums (`data/GENERATED.sha256`), yielding the strict conditional lower bound **$C > 1.568334667657704$**. This audit does not establish unconditional validity of the underlying probabilistic two-pass criterion or formal machine verification in a proof assistant.

## 1. Scope

The upstream M83 verifier (`m83_verify_int128.cpp`) and M85 table (`m85_p17_cert_final_96.dat`) are fetched and verified against pinned SHA-256 digests in [`data/UPSTREAM.sha256`](../data/UPSTREAM.sha256). Existing Clang compiler warnings in the pinned upstream M83 source are left untouched so the upstream hash remains exact.

## 2. Negative Controls (False-Success Protection)

The control suite ([`code/lib/controls.py`](../code/lib/controls.py) and [`code/lib/check_controls.py`](../code/lib/check_controls.py)) verifies:
- exit codes and error messages on invalid `--work-root` paths and when invoked with `-O` (asserts disabled);
- tree arity, duplicate children, invalid triangle orientation, pass mask, and child offsets;
- 22 expected rejections on mutated logs and patches with reason checking, 52 single-token numeric mutations across headers, levels, summaries, and line-load formats, and 9 additional CLI/subdivision checks;
- in `smoke` mode, only the expected incomplete first level is accepted after verifying headers, hashes, and the summary line.

Only the two timing lines and three timing fields per level are stripped after strict parsing; any other field change during replay causes failure. Structural log parsing alone does not recompute the angular convolutions.

## 3. Accumulator Ranges and Widened Replay

Static range checks ([`code/lib/ranges.py`](../code/lib/ranges.py)) are restricted to the exact tables and schedules used here. The maximum static bound for the `mov` array is $5\,192\,635\,606\,408\,101\,888$, while the static bound for the four-chart sum exceeds the signed 64-bit integer maximum ($2^{63}-1$).

To rule out signed 64-bit overflow in the M83 accumulators, a diagnostic widened replay accumulated all nine node components in signed 128-bit integers and checked signed 64-bit range before narrowing; every visited node passed. Simultaneously, addresses, pass masks, parent-partition completeness, and Clang undefined-behavior sanitizers (signed integer overflow, shift, integer divide-by-zero, bounds) were checked. The archived log [`data/logs/audit/wide.txt`](../data/logs/audit/wide.txt) records the SHA-256 hashes of the three instrumented C++ sources, which also matched on macOS and Linux.

For comparison, a parallel diagnostic run using the original 64-bit accumulators matched all 24 level summaries, all four peak addresses, and all four peak fractions identically. Peak addresses are recorded on the first strict increase of the accepted stage maximum (ties at other locations are not excluded).

## 4. Four Peak Addresses and Independent Sampling

[Geometry of the Envelopes](GEOMETRY.md) and [`data/logs/audit/addresses.txt`](../data/logs/audit/addresses.txt) separate the node acceptance stage from closing the full tree. Each vector holds three vertex values for one chart, field, and slope bin.

| Stage | $D$ | $N$ | $(x, y, \text{orientation})$ | M83 vectors | Comparisons | Subintervals |
|---|---:|---:|---|---:|---:|---:|
| M85 B | 32 | 960 | 796, 2548, 1 | 7680 | 160 | 398 |
| M85 A | 32 | 960 | 255, 1710, 0 | 3840 | 80 | 145 |
| Y77 B | 32 | 1472 | 2810, 2948, 1 | 11776 | 160 | 216 |
| Y7 B | 64 | 8192 | 11647, 11681, 1 | 65536 | 160 | 946 |

Across all 88,832 vectors, all four peak fractions were recovered exactly. Independent interval quadrature over exact source polygons passed 560 of 560 comparisons across 1,705 subintervals without additional subdivision after event splitting. A Linux replay confirmed byte-for-byte agreement of all four sample files. Outside this finite sample, the residual risk of a shared error in the angular verifier remains.

## 5. Full Clean Replay from the Roots

A clean full replay was executed on Ubuntu 24.04 x86-64 with Python 3.12.3, Clang 18.1.3 (`C++20`, `-O3 -ftrapv`, 4 threads), confirming a clean working tree, all local manifest entries, all five upstream input files, and all four generated artifacts.

| Tree | Nodes visited | Leaves | Unresolved |
|---|---:|---:|---:|
| Y7 | 8,662 | 6,546 | 0 |
| Y77 | 159,975 | 120,433 | 0 |
| M85 | 9,794,528 | 7,493,352 | 0 |
| **Total** | **9,963,165** | **7,620,331** | **0** |

All 24 level summaries matched the reference logs ([`data/logs/y7.log`](../data/logs/y7.log), [`data/logs/y77.log`](../data/logs/y77.log), [`data/logs/replay-y7.log`](../data/logs/replay-y7.log), and the upstream M85 replay logs) in every field except timing.

## 6. Exact Rational Slacks

The binding angular bound is M85 pass B ($q_*$). With exact $s = 1.00000073888263036$, $\gamma = 303964/10^6$, and Machin's lower bound $\pi_- = 16 A_{22}(1/5) - 4 A_9(1/239) < \pi$:
- Angular slack: $1 - \dfrac{3 s^2 q_*}{\gamma \pi_-^2} > 5.617514617991 \cdot 10^{-18}$ ($> 56 \cdot 10^{-19}$).
- Line-load slack: $2 - s \cdot \dfrac{2499}{1250} = \dfrac{24953838307668259}{31250000000000000000} > 0$.
- Mass excess over the printed 15-digit lower bound $1.568334667657704$: $\dfrac{24708082073}{92160000000000000000000000}$.

All comparisons require exact rational arithmetic. The external hypotheses remain: the two-pass reduction, Prellberg's ordered-sweep criterion (Theorem 2), and agreement of the executable M83 code with the derived triangle majorants. No Lean/Coq formalization exists for this mod-17 certificate.
