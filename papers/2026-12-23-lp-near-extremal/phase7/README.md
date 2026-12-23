# Reading the historical records

The file [step1_2a_results.json](step1_2a_results.json) retains the earlier numerical series, deletion orders and intermediate propagation subsets. Each `rle_file` is relative to the paper directory. The `rle_sha256` digest covers the exact bytes now supplied. Older file paths and digests can be inspected in [06f9f2b](https://github.com/alexzah-droid/no-three-in-line-problem-papers/blob/06f9f2b/papers/2026-12-23-lp-near-extremal/phase7/step1_2a_results.json). Their byte serialization is unknown. The canonical coordinate digests in Table 1 are independent of RLE formatting.

## Two line systems

Use [unified_support_lp_ax.json](../certificates/unified_support_lp_ax.json) for the support model of Section 4. It keeps all axes and original two-point secants. The historical `support_restricted_lp.rows[].k_LP` field is a different numerical series. At `n92_k174_pad91`, budget 3, support 57, its value 2.844828 agrees with retaining **all** maximal lines. The exact optima are 165/58 for all lines and 203/71 for the axial model. [compare_lines.py](../code/compare_lines.py) reconstructs both, checks rational feasibility and the corresponding dual bounds, and checks seven further cases numerically. The original phase 7 LP generator is unavailable. The comparison identifies the two values at this budget without assuming the generating model for every historical row.

## Index conventions

- The RLE row fixes y and the column fixes x. Board indices in deletion orders refer to the lexicographically sorted (x,y) list, starting at zero.
- For `support_lp_rational_dual_n75.json` the rows of the inequality matrix start with the budget, then fixed y and fixed x (empty constraints omitted), then active non-axial secants. Variables are deletions followed by insertions.
- For `high_n_lp_rational_duals.json` the order is fixed x, fixed y, budget, active secants. Variables are insertions followed by deletions. In `saturation_rational_certs_10boards.json` the historical names `alpha_row` and `alpha_col` index fixed x and fixed y respectively.
- The [final cores](../certificates/inclusion_minimal_prop_cores_10boards.json) are reconstructed by suite 6. The earlier series of 790 removal trials concerns other subsets. Use the final 879 trials for Table 4.

## Historical search

[green80.rle](green80.rle) is the catalogue record at side 80. [check_orbits.py](../code/check_orbits.py) transposes and centers it, uses zero-based upper-left quadrant indices `x*(n//2)+y`, and rejects an orbit when any member lies on an old secant. It checks all 54 retained sets and candidate counts and all 28 saved incumbents. It does not repeat the restricted ten-second optimization runs. The 15 separate D88 orbit trials used an eight-second cap and are unused. The 186 repair and growth attempts survive only as summaries. An UNKNOWN status does not specify the reason for termination.
