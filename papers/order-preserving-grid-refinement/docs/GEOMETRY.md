# Geometry of M83 Envelopes and Independent Interval Sampling

See also: [Verification Audit Notes](AUDIT.md) · [Verification Driver](../code/verify.py)

This note addresses two distinct questions. First, how the majorants in the pinned upstream verifier [`m83_verify_int128.cpp`](https://github.com/dualverse-ai/no-three-in-line/blob/a200c690514e8dbcd07d8a47d8d9a77e4a69cdce/lower-bound-1.5682883/m83_verify_int128.cpp) transfer from three vertices to an entire receiver triangle. Second, how the independent sampling check (`code/lib/geometry.py`, `code/lib/polygon.py`) starts directly from source polygons and bounds the integral over selected slope bins. Checking four individual addresses does not by itself prove the uniform bound over every triangle.

## 1. Transferring the Majorant to a Receiver Triangle

Directions are partitioned into four angular charts by coordinate reflection and transposition. In each chart a line has equation $y - p_y = m(x - p_x)$ with $0 \le m \le 1$. Reflections and transposition preserve Euclidean length, and both density fields and the clock are transpose-symmetric across the main diagonal. In the squared-chord integral, the factor $1 + m^2$ cancels the Jacobian $\mathrm{d}\theta = \mathrm{d}m / (1 + m^2)$, leaving the integral of the squared weighted projection onto the $x$-axis. Chart endpoints have measure zero. Slope bin $j$ corresponds to $z = Nm \in [j, j+1]$.

A receiver $p$ lies in a closed triangle $P$ with barycentric weights $\lambda_i$ at its three vertices. Every $P$ lies inside a single affine piece of the clock (even when touching a diagonal), so $p_x, p_y, T(p)$ are affine in $\lambda$. Replacing the strict prefix $T(u) < T(p)$ by $T(u) \le T(p)$ yields an upper bound; boundary ties of positive measure along a line occur only for finitely many directions because the clock is nonconstant on every source triangle.

### Source Classification

A whole source cell is included when its maximum corner clock value is at most $\min_P T$. A strict earlier contribution can have positive measure in a remaining cell only if its minimum corner clock value is strictly below $\max_P T$. In integer clock units scaled by $D$, the thresholds are $\lfloor L / D \rfloor$ and $\lfloor (H - 1) / D \rfloor$. Sorting straddlers by minimum time and tracking subtree maxima validates both pruning tests in `straddlers`. The full first-pass field $X$ in pass B bypasses both time tests.

In `chart`, with receiver-to-source coordinate differences in $[a, b] \times [f, g]$, intersection requires $bm \ge f$ and $am \le g$. Simultaneous negation of both intervals preserves the slope. For $b > 0$, the lower cutoff $fN/b$ is rounded down; for $a > 0$, the upper cutoff $gN/a$ retains its integer part. For $a < 0$, the quotient gives a lower bound; negative truncated quotients are clamped to bin $1$ on the lower side and reject all positive slopes on the upper side. Zero $a$ or $b$ is handled without division. Touching only a bin endpoint has measure zero. For the first bin ($j = 0$), reachable rows lie within $K/N$ of the vertical projection of $P$ on both sides; summing the column maxima over those rows bounds the entire chord throughout the bin.

### Whole Cells (`rect`)

After multiplying projected length by $m > 0$, a whole cell contributes the alternating sum of four positive parts $[m(x - p_x) + p_y - y]_+$ with signs $-, +, -, +$ counterclockwise from the lower-left corner. Coincident corners combine linearly. For a positive coefficient, the positive part is convex in $p$ at fixed $m$ and in $m$ at fixed $p$, so successive interpolation yields an upper bound from the six product corners. For a negative coefficient $c$ and argument $h$, both $0$ and $ch$ upper-bound $c[h]_+$; one fixed choice is applied across the entire product $P \times [j, j+1]$ (chosen at the midpoint for tightness, which requires the right-endpoint adjustments in `rect`). Including a zero at an integer root has no effect.

### Cut Cells (`cut` and `apply`)

The three triangle-edge half-planes and the clock half-plane give inequalities $D(a + bm)\Delta x \le u(p)$ with affine $u(p)$. An upper and lower bound on $\Delta x$ are used only when both denominators have strict constant sign across the closed bin; any valid pair bounds the projected length after taking the positive part, and absence of a valid pair falls back to the unit cell width. With fixed denominator signs, cross-multiplied comparisons are affine in $j$, so each selected pair (with fixed tie-breaking) occupies a contiguous run of bins. In `empty`, clearing the two positive denominators yields a function affine separately in $p$ and $z$, so nonpositivity at the six corners of the run suffices.

After sign normalization, each side yields a term proportional to $u(p)z / (aN + bz)$. At fixed $z$ this is affine in $p$, so it is expanded in barycentric weights first. Its second derivative in $z$ has the sign of $-u(p_i)ab$: concave terms ($ABu > 0$) use the midpoint tangent, convex terms use the endpoint secant, and $a=0$ or $b=0$ reduces to a constant or linear function. Both endpoints are rounded upward, and taking the positive part of the sum preserves the majorant by convexity. Falling back to the cell-width cap replaces all six entries together, yielding a single bilinearly interpolated numerator majorant over $P \times [j, j+1]$.

### Division by Slope, Integration, and Common Cap

For $j \ge 1$, dividing by $z = j + t$ ($0 \le t \le 1$) with upward-rounded nonnegative endpoint values $a, b$ gives
$$
h(t) = \frac{(1-t)ja + t(j+1)b}{j+t} = (1-t)a + tb + \frac{(b-a)t(1-t)}{j+t}.
$$
By convexity of the square, the squared barycentric combination is bounded by the barycentric combination of squares. For $b \le a$ the linear part dominates; for $b > a$ both functions lie in $[0, b]$, so the excess of $h(t)^2$ over the squared linear part is at most $2b(b-a)t(1-t)/j$. Integrating over $t \in [0, 1]$ gives
$$
\int_0^1 h(t)^2\,\mathrm{d}t \le \frac{a^2 + ab + b^2}{3} + \frac{b(b-a)_+}{3j},
$$
which is the formula in `integrate` with two upward integer roundings. When the global density cap triggers, a **single common cap** $L^2$ replaces all three vertex values together; clipping individual vertices would break the interpolation inequality.

Summing over bins and charts with the same weights $\lambda_i$, and in pass B forming the positive linear combination of the two fields at each vertex before taking the maximum, extends the bound to all of $P$. The roots cover $x \le y$ (sufficient by transposition symmetry), and midpoint subdivision partitions each triangle into four congruent children whose membership, distinctness, count, and pass masks are verified in `trace`. Soundness depends on the implementation matching these formulas; there is no machine-checked formalization.

## 2. Independent Interval Sampling

In `code/lib/geometry.py` and `code/lib/polygon.py`, for a fixed receiver $p$, chart, and slope bin $[m_0, m_1]$, each source triangle is intersected with the half-plane $T(u) \le T(p)$ in exact rational arithmetic, producing a convex polygon. A line of slope $m$ through $p$ intersects each polygon edge at an affine-rational parameter in $m$; sorting all vertex-ray event slopes partitions $[m_0, m_1]$ into elementary subintervals on which the chord length is a smooth rational function of $m$.

On each elementary subinterval, exact interval arithmetic bounds the squared chord integral from below and above; subintervals are bisected up to eight times if needed. A lower bound exceeding the M83 majorant would constitute a counterexample; unresolved overlap raises an error.

In each chart, five bins are sampled: the axis bin ($j=0$), the next bin ($j=1$), the middle bin, the last bin, and a bin containing an interior sign change of a clock-edge denominator. In each sampled bin, the three triangle vertices and the centroid (compared against the barycentric average of the three M83 vertex majorants) are tested. Analytic unit tests additionally cover grid seams, exact rational integrals, and a deliberately false zero bound. The sample is deterministic; symmetric contributions may repeat.
