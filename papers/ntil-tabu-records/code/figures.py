"""Generate standalone TikZ source from the checked catalogue columns."""
from pathlib import Path
import csv
import argparse

ROOT = Path(__file__).resolve().parents[1]
rows = list(csv.DictReader((ROOT/"data/catalogue.csv").read_text().splitlines()))
A,P,L = [{int(r["n"]):int(r[key]) for r in rows} for key in ("snapshot","before","merged")]
preamble = r"""\documentclass[tikz,border=3pt]{standalone}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\definecolor{blueink}{HTML}{18557A}
\definecolor{gold}{HTML}{CE691B}
\definecolor{greyink}{HTML}{657786}
\begin{document}
\begin{tikzpicture}[x=1mm,y=1mm,font=\small]
"""
end = "\\end{tikzpicture}\n\\end{document}\n"


def gains():
    t = []
    sizes = [n for n in A if A[n]<L[n]]
    for y in range(7):
        t.append(rf"\draw[black!14] (-2,{5*y}) -- (138,{5*y});")
        t.append(rf"\node[left] at (-2,{5*y}) {{{y}}};")
    for j,n in enumerate(sizes):
        x = j*4
        low, high = 5*(L[n]-P[n]),5*(L[n]-A[n])
        if low:
            t.append(rf"\fill[blueink] ({x-1.36},0) rectangle ({x+1.36},{low});")
        if high>low:
            t.append(rf"\fill[gold] ({x-1.36},{low}) rectangle ({x+1.36},{high});")
        t.append(rf"\node[rotate=90,anchor=east,font=\footnotesize] at ({x},0) {{{n}}};")
    t.extend([r"\node[anchor=west] at (-3,35) {Gain in points};",
              r"\fill[blueink] (38,34) rectangle (41,36.3);",
              r"\node[right] at (41,35) {At merge ($+58$)};",
              r"\fill[gold] (82,34) rectangle (85,36.3);",
              r"\node[right] at (85,35) {Already incorporated ($+5$)};",
              r"\node at (68,-11) {Grid size $n$ (improved sizes only)};"])
    return preamble+'\n'.join(t)+'\n'+end


def density():
    t = []
    for z in range(176,189,2):
        y = 300*(z/100-1.76)
        t.append(rf"\draw[black!15] (0,{y:.1f}) -- (140,{y:.1f});")
        t.append(rf"\node[left] at (0,{y:.1f}) {{{z/100:.2f}}};")
    for n in range(120,201,10):
        x = (n-120)*1.75
        t.append(rf"\node[below] at ({x},0) {{{n}}};")
    for n in range(120,201):
        x = (n-120)*1.75
        y,z = [300*(b[n]/n-1.76) for b in (A,L)]
        if z>y:
            t.append(rf"\draw[blueink,thick] ({x},{y:.4f}) -- ({x},{z:.4f});")
            t.append(rf"\draw[gold,fill=white,thick] ({x},{y:.4f}) circle (.60);")
            t.append(rf"\fill[blueink] ({x},{z:.4f}) circle (.75);")
        else:
            t.append(rf"\fill[greyink] ({x},{y:.4f}) circle (.47);")
    t.extend([r"\node at (70,-8) {Grid size $n$};",
              r"\node[right] at (-2,41) {Points per unit side};",
              r"\fill[greyink] (43,41) circle (.5); \node[right] at (44,41) {Unchanged};",
              r"\draw[gold,thick] (75,41) circle (.65); \node[right] at (76,41) {Snapshot};",
              r"\fill[blueink] (106,41) circle (.75); \node[right] at (107,41) {Improved};"])
    return preamble+'\n'.join(t)+'\n'+end


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write",action="store_true")
    args=cli.parse_args()
    for name,source in [("fig_gains_by_n",gains()),("fig_density_improvement",density())]:
        p=ROOT/(name+".tex")
        if args.write:
            p.write_text(source)
        if p.read_text()!=source:
            raise ValueError(f"{name} is stale")
        print(name,"matches data/catalogue.csv")
