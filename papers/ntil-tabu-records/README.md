# Improved Lower Bounds for 35 Instances of the No-Three-in-Line Problem

Aleksandr Zakharov · 23 December 2026 · English computational note

[Read the paper](ntil_tabu_en.pdf) · [LaTeX source](ntil_tabu_en.tex) · [Reproduction guide](REPRODUCE.md) · [Submission metadata](arxiv/metadata.txt)

The largest improvement is a set of [318 points on the 175 by 175 grid](data/records/n175_k318_asym.rle). The initial catalogue bound was 312. A direct crop of the board of side 176 followed by two insertions yields 314. The new configuration gives a lower bound of 318. The row upper bound is 350.

## What changed in the catalogue?

| Comparison for grid sides 60 through 200 | Improved sizes | Total gain |
|---|---:|---:|
| [Initial snapshot](https://github.com/ThomasPrellberg/ntil/tree/5537561d6a5e891808a0e0b4fa58a826c81aff73) | 35 | 63 |
| [Immediately before the merge](https://github.com/ThomasPrellberg/ntil/tree/0aa9c0f4aa77feec603d71913caca59687b10322) | 34 | 58 |
| [After the merge](https://github.com/ThomasPrellberg/ntil/tree/3834f5d2da1010ee143f48594851db405c1d09c5) | 0 | 0 |

[Pull request 34](https://github.com/ThomasPrellberg/ntil/pull/34) added 24 explicit configurations and improved ten further bounds by implication. All claims refer to these revisions. The note establishes no new exact maximum.

## Check the results offline

Run from this directory using Python 3.9 or later. No third-party Python packages are needed.

~~~sh
python3 -I -B code/directions.py
python3 -I -B code/check.py
python3 -I -B code/triples.py
~~~

- [Witnesses](data/records/) include 35 main point sets and the earlier 196-point example for side 108. [Provenance](data/provenance.json) records the source stage and full hashes.
- [Catalogue columns](data/catalogue.csv), [seed boards](data/seeds/), [credits](data/credits.json) and [historical job summaries](data/phase_summary.csv) document the comparisons.
- [Replay parameters](data/jobs.json) and [solver sources](code/) reconstruct 31 archived outputs from supplied inputs. Three further outputs are direct crops. The main example at 108 predates the campaign.
- [Verification output](verification/) includes the 154,399,605-triple check, the independent catalogue verifier output and the deterministic replay hashes. See [REPRODUCE.md](REPRODUCE.md) for all commands.
- [MANIFEST.sha256](MANIFEST.sha256) covers the files in this directory except itself, including the unchanged earlier Russian material.

## Source bundle

~~~sh
OUT=$(mktemp -d)
python3 -I -B code/package_arxiv.py "$OUT/ntil_tabu_arxiv.tar.gz"
~~~

The bundle contains the English manuscript with embedded references and two PDF figures. The script creates a local archive only. Enter the [metadata](arxiv/metadata.txt) separately.

The [Russian PDF](ntil_tabu_ru.pdf) and [Russian source](ntil_tabu_ru.tex) belong to the previous draft. Their figures are unchanged. They are excluded from the English bundle.
