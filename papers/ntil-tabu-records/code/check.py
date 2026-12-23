"""Offline integer checks for the English note. Only the Python standard library is needed."""
import csv
from collections import Counter
import hashlib
from itertools import combinations, product
import json
from math import gcd, comb
from pathlib import Path
import re
import runpy

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
common = runpy.run_path(str(ROOT/"code/catalogue.py"))
decode, require = common["decode"], common["require"]


def read(name):
    return json.loads((DATA/name).read_text())


def secants(n, points):
    """Enumerate every grid cell on each unoriented line through a pair."""
    lines = set()
    counts = [0]*(n*n)
    for (x,y),(a,b) in combinations(sorted(points),2):
        div = gcd(a-x,b-y)
        u,v = (a-x)//div, (b-y)//div
        key = (u,v,x*v-y*u)
        require(key not in lines, ("Repeated secant", n, key))
        lines.add(key)
        while x-u >= 0 and 0 <= y-v < n:
            x,y = x-u,y-v
        while x < n and 0 <= y < n:
            counts[y*n+x] += 1
            x,y = x+u,y+v
    return {(x,y):counts[y*n+x] for x,y in product(range(n),repeat=2) if (x,y) not in points}


def window(p,n,a,b):
    return {(x-a,y-b) for x,y in p if a<=x<a+n and b<=y<b+n}


def controls(boards):
    seeds = {}
    for p in (DATA/"seeds").glob("*.rle"):
        m, points = decode(p.read_text())
        secants(m,points)
        seeds[m] = points
    for target,src,a,b,k,free in [(175,172,-1,-1,312,0),
            *((175,176,i,j,312,2) for i,j in product(range(2),repeat=2)),
            (178,180,1,1,320,0),(186,188,1,1,332,0),(195,196,0,0,348,2)]:
        initial = window(seeds[src],target,a,b)
        avail = {p for p,v in secants(target,initial).items() if v==0}
        require((len(initial),len(avail)) == (k,free), (target,a,b,avail))
        secants(target,initial | avail)
        if target in (178,195):
            require(initial | avail == boards[target], target)
        if target==195:
            require(avail == {(17,177),(177,178)}, avail)
        if target==186:
            require((len(initial-boards[target]),len(boards[target]-initial)) == (20,22), "186 exchange")
        print(f"Seed {src} -> {target} at ({a},{b}) retains {k}, insertable {sorted(avail)}")
    for n,m,shift in [(177,176,0),(182,181,0),(183,181,1),(166,167,0),(174,175,0),(194,195,0)]:
        require(window(boards[m],n,-shift,-shift)==boards[n],("Transfer",n))
    for n in (134,151,162,170):
        require(all(window(boards[n-1],n,-i,-j)!=boards[n] for i,j in product(range(2),repeat=2)), n)
    require(all(window(boards[186],185,i,j)!=boards[185] for i,j in product(range(2),repeat=2)),185)


def verify():
    rows = list(csv.DictReader((DATA/"catalogue.csv").read_text().splitlines()))
    require([int(r["n"]) for r in rows]==list(range(60,201)), "Catalogue range")
    A,P,L,F = [{int(r["n"]):int(r[key]) for r in rows} for key in ("snapshot","before","merged","added_file")]
    files = read("provenance.json")
    require(len(files)==36 and {r["witness"] for r in files} == {str(p.relative_to(DATA)) for p in (DATA/"records").glob("*.rle")}, "Witness list")
    boards, minima, symbols, classes, phases = {},{},{},{},{}
    total = 0
    for row in files:
        p = DATA/row["witness"]
        require(hashlib.sha256(p.read_bytes()).hexdigest()==row["sha256"], p)
        n,s = decode(p.read_text())
        k = len(s)
        require((n,k)==(row["n"],row["k_new"]) and p.name.startswith(f"n{n}_k{k}_"), p)
        vals = secants(n,s)
        sym = "rot4" if all((n-1-y,x) in s for x,y in s) else "rot2" if all((n-1-x,n-1-y) in s for x,y in s) else "none"
        require(sym==row["sym"],p)
        total += comb(k,3)
        if (n,k)==(108,196):
            continue
        require(n not in boards and min(vals.values()) >= 1, ("Non-maximal or duplicate",n))
        boards[n], minima[n], symbols[n] = s,min(vals.values()),sym
        classes[n],phases[n] = row["bound_class"],row["phase"].split()[0]
    require(total==154399605 and len(boards)==35,"Triples")
    require(all(L[n]==max(A[n],len(boards.get(n,()))) and A[n]<=P[n]<=L[n] for n in A), "Envelope")
    require({n for n in A if L[n]>A[n]}==boards.keys(), "Improvement set")
    require({n for n in A if P[n]!=A[n]}=={107,108,142}, "Intermediate changes")
    require({n for n in A if F[n]}==set(boards)-{108,134,151,162,166,170,174,177,182,183,194}, "New files")
    for label,B,count,gain in [("snapshot",A,35,63),("pre-merge",P,34,58),("post-merge",L,0,0)]:
        delta = [L[n]-B[n] for n in A if L[n]>B[n]]
        require((len(delta),sum(delta))==(count,gain),label)
        print(label,len(delta),sum(delta),dict(sorted(Counter(delta).items())))
    require(Counter(L[n+1]-L[n] for n in range(60,200))=={0:46,1:16,2:38,3:10,4:30}, "Consecutive differences")
    groups = {}
    for n in sorted(boards):
        if L[n]==L[n-1]:
            group = "implied_lift"
        elif L[n]==L[n+1]-4:
            group = "implied_crop"
        else:
            group = {108:"pre_existing_witness",178:"direct_catalogue_crop",195:"crop_plus_greedy"}.get(n,"other_search_bounds")
        require(group==classes[n], (n,group,classes[n]))
        groups.setdefault(group,[]).append(n)
    for group,ns in groups.items():
        print(group, len(ns),sum(L[n]-A[n] for n in ns),ns)
    print("Minimum blocking multiplicities",sorted(minima.items()))
    print("Verified 36 point sets and 35 maximality checks. Triples in scope", total)
    controls(boards)
    hist = list(csv.DictReader((DATA/"phase_summary.csv").read_text().splitlines()))
    require(Counter(r["phase"] for r in hist)=={"1":50,"2A":84,"2B":39,"2C":15,"2D":9}, "Job counts")
    require(all(A[int(r["n"])]==int(r["base"]) for r in hist),"Campaign baseline")
    require(all(any(r["phase"]==phases[n] and int(r["n"])==n and int(r["clean"])==L[n] for r in hist)
                for n in boards if phases[n]!="Closure"), "Historical summary")
    print("Target sizes",len({r["n"] for r in hist}),min(int(r["n"]) for r in hist),max(int(r["n"]) for r in hist))
    require(minima=={n:(2 if n in (178,186) else 1) for n in boards},"Secant minima")
    require(len({r['n'] for r in hist})==90 and min(int(r['n']) for r in hist)==81 and max(int(r['n']) for r in hist)==199, "Target range")
    require(min(A,key=lambda n:A[n]/n)==154 and A[154]==272 and min(L,key=lambda n:L[n]/n)==190 and L[190]==337,"Minimum ratios")
    require(Counter(L[n]-A[n] for n in boards)=={1:19,2:9,3:4,4:2,6:1}, "Gain counts")
    require([(n,P[n]-A[n]) for n in A if P[n]!=A[n]]==[(107,1),(108,3),(142,1)],"Early changes")
    jobs = read("jobs.json")
    require(len(jobs)==31 and {j["n"] for j in jobs}==set(boards)-{108,166,174,194},"Replay coverage")
    digests = {r["n"]:r["sha256"] for r in files if r.get("bound_class")}
    replay = (ROOT/"verification/replay.txt").read_text().splitlines()[1:-1]
    require(replay==[f"{j['n']} {j['k']} {j['seed']} {j['step']} {digests[j['n']]}" for j in jobs],"Step log")
    for j in jobs:
        n = j["n"]
        require(j["phase"]==phases[n] and j["k"]==L[n], n)
        require(n==151 or (ROOT/j["input"]).is_file(),n)
    tex = (ROOT/"ntil_tabu_en.tex").read_text()
    table = re.findall(r"^(\d+) & (\d+) & (\d+) & \\textbf\{(\d+)\} & (\d+) & (\d+) & ([A-Z]) & \\texttt\{([a-f0-9]{12})\}",tex,re.M)
    codes = dict(implied_lift="L",implied_crop="C",pre_existing_witness="E",direct_catalogue_crop="W",crop_plus_greedy="G",other_search_bounds="S")
    require(table==[tuple(map(str,(n,A[n],P[n],L[n],L[n]-A[n],L[n]-P[n],codes[classes[n]],digests[n][:12]))) for n in sorted(boards)],"Manuscript table")
    example = (ROOT/"verification/steps175.txt").read_text().splitlines()
    hits = [list(map(int,line.split())) for line in example[1:]]
    require(hits==[[313,2],[314,12],[315,653],[316,3487],[317,4139],[318,4140]],"n=175 trajectory")
    for i,header in enumerate(["Size","Step"]):
        require(header+" & "+" & ".join(str(h[i]) for h in hits)+r"\\" in tex,header)
    for r in files:
        p = DATA/r["witness"]
        digest = hashlib.sha256(p.read_bytes()).hexdigest()
        require(digest in (ROOT/"verification/triples.txt").read_text(), p)
    print("All 35 manuscript rows, 31 stored replay records, source paths and n=175 milestones agree.")
    return A,P,L,F,classes,symbols,minima


if __name__=="__main__":
    verify()
