"""Pack only the self-contained English TeX file and its PDF figures."""
import argparse
import gzip
import hashlib
import io
from pathlib import Path
import re
import tarfile

ROOT = Path(__file__).resolve().parents[1]
MAIN = "ntil_tabu_en.tex"


def build(output):
    source = (ROOT / MAIN).read_text(encoding="utf-8")
    figures = re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", source)
    if len(figures) != 2 or len(set(figures)) != 2 or not all(re.fullmatch(r"fig_(?:density_improvement|gains_by_n)\.pdf", p) for p in figures):
        raise ValueError("Check the figure paths in the manuscript.")
    if re.search(r"\\(?:input|include|bibliography)\s*\{", source):
        raise ValueError("Check for new external TeX dependencies.")
    members = [MAIN] + sorted(set(figures))
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0) as stream:
        with tarfile.open(fileobj=stream, mode="w", format=tarfile.USTAR_FORMAT) as tar:
            for name in members:
                contents = (ROOT / name).read_bytes()
                info = tarfile.TarInfo(name)
                info.size = len(contents)
                info.mode = 0o644
                tar.addfile(info, io.BytesIO(contents))
    data = buf.getvalue()
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        if tar.getnames() != members or any(tar.extractfile(n).read() != (ROOT/n).read_bytes() for n in members):
            raise ValueError("Archive verification failed.")
    with output.open("xb") as f:
        f.write(data)
    print(hashlib.sha256(data).hexdigest(), output)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path, help="New .tar.gz path outside the paper directory")
    args = cli.parse_args()
    build(args.output)
