"""Instrument separate M83 copies. Do not change any original witness or generated source."""
from fractions import Fraction
from pathlib import Path
import argparse
import hashlib
import os
import subprocess
import tempfile

import audit
import prepare

if not __debug__:
    raise SystemExit("Run without -O")

# Observe the serial reduction, outside all worker threads. A stage can close
# on a parent even when the other stage continues into its four children.
CHILDREN = r"""
                require(state.next.size()==before+4, "wrong arity");
                unsigned seen = 0;
                for(size_t h=before;h<state.next.size();++h) {
                    const auto child=state.next[h];
                    int dx=child.x-2*x, dy=child.y-2*y;
                    require(child.mask==active && (child.u==0 || child.u==1), "child mask");
                    require((dx==0 || dx==1) && (dy==0 || dy==1), "child position");
                    // Local coordinates on the double grid. Both vertices of the
                    // diagonal and the third corner must belong to this half.
                    int diff=dx-dy;
                    require(u ? max(diff,diff+1-2*child.u)<=0 :
                                min(diff,diff+1-2*child.u)>=0, "child outside parent");
                    unsigned bit=1u<<(4*dx+2*dy+child.u);
                    require(!(seen & bit), "duplicate child");
                    seen|=bit;
                }
"""
ROOT = r"""
                if (state.jobs.size()!=old_size) {
                    auto node=state.jobs.back();
                    require(state.jobs.size()==old_size+1 && node.x==x && node.y==y
                            && node.u==u && node.mask==mask, "root address");
                }
"""
PEAK = r"""
                    if (pass && less_ratio(bound,r)) {
                        location[f]={state.d,state.n,x,y,u};
                    }
"""
OUTPUT = r"""
    if (state.complete) for (int f=0; f<2; ++f) if (state.worst[f].num) {
        cerr << "MAX " << f;
        for(int i:location[f]) cerr << ' ' << i;
        cerr << ' ' << state.worst[f] << endl;
    }
"""


def instrument(text):
    def edit(old, new):
        nonlocal text
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    anchor = "int causal(int nt,"
    assert anchor in text
    edit("Refinement state(d,n);", "array<array<int,5>,2> location{};\n    Refinement state(d,n);")
    edit("if (!sample_count || index==sample_index*total_roots/sample_count) {",
         "size_t old_size=state.jobs.size();\n                "
         "if (!sample_count || index==sample_index*total_roots/sample_count) {")
    edit("                ++index;", ROOT + "                ++index;")
    edit("if (less_ratio(bound,r)) bound=r;", PEAK + "if (less_ratio(bound,r)) bound=r;")
    first = "state.next.push_back({2*x,2*y,u,active});"
    last = "for (int a:{0,1}) state.next.push_back({2*x+1-u,2*y+u,a,active});"
    edit(first, "size_t before=state.next.size();\n                "+first)
    edit(last, last+CHILDREN)
    edit("return state.complete ? 0 : 1;", OUTPUT + "return state.complete ? 0 : 1;")
    # Accumulate all three scores at all three vertices in signed 128-bit.
    # Summands are nonnegative. Check before ANY conversion or use in a ratio.
    edit("using Scores = array<Triple,3>;",
         "using WideTriple = array<W,3>; using Scores = array<WideTriple,3>;")
    edit("Triple& result) const {", "WideTriple& result) const {")
    edit("for (I& value : result)", "for (W& value : result)")
    edit("W maximum(const Triple&", "template<class T> W maximum(const array<T,3>&")
    edit("for (I v:field)", "for (W v:field)")
    edit("for (I v : res[f])", "for (W v : res[f])")
    edit("for (W v : res[f]) cout << ' ' << v;", "for (W v : res[f]) cout << ' ' << decimal(v);")
    edit("        return res;", """
        for (const auto& field:res) for (W v:field)
            require(v>=0 && v<=numeric_limits<I>::max(), "score exceeds int64");
        return res;""")
    edit("Ratio r=res.bounds[f];", """Ratio r=res.bounds[f];
                    require(r.num>=0 && r.den>0 && r.num<2*r.den, "ratio range");""")
    return text


def run(work, label, threads, sample=False):
    data = {"base": "base/m85_p17_cert_final_96.dat", "y77": "y77.dat", "y7": "y7.dat"}[label]
    source = {"base": "base/m83_verify_int128.cpp", "y77": "verify77.cpp", "y7": "verify7.cpp"}[label]
    reference = (work / "base/replays/cert_full_replay.log" if label == "base"
                 else audit.ROOT / "logs" / (label+".log"))
    cpp = work / (label+"-trace.cpp")
    cpp.write_text(instrument((work/source).read_text()))
    digest = hashlib.sha256(cpp.read_bytes()).hexdigest()
    print("SOURCE", label, digest, flush=True)
    records = (audit.ROOT / "logs/audit/wide.txt").read_text().splitlines()
    if records.count(f"SOURCE {label} {digest}") != 1:
        raise ValueError(f"Unrecognized instrumented source for {label}")
    exe = work / (label+"-trace")
    subprocess.run([os.environ.get("CXX", "clang++"), "-std=c++20", "-O3", "-pthread",
                    "-fsanitize=signed-integer-overflow,shift,integer-divide-by-zero,bounds",
                    "-fsanitize-trap=all", str(cpp), "-o", str(exe)], check=True)
    addresses = (audit.ROOT / "logs/audit/addresses.txt").read_text().splitlines()
    expected = [line.split() for line in addresses if line.split()[1] == label]
    assert len(expected) == (2 if label == "base" else 1)
    if sample:
        for tag, name, stage, *rest in expected:
            assert tag == "ADDRESS" and stage in ("0", "1")
            args, peak = rest[:-1], rest[-1]
            proc = subprocess.run([str(exe), data, "--triangle", *args], cwd=work,
                                  capture_output=True, text=True)
            if proc.returncode not in (0, 1) or proc.stderr:
                raise RuntimeError(proc.stderr or proc.returncode)
            row, = [line.split() for line in proc.stdout.splitlines()
                    if line.startswith("triangle K0 ")]
            assert row[3] == "K1" and Fraction(row[2+2*int(stage)]) == Fraction(peak)
            print("PASS single triangle", label, stage, peak)
        return
    d, ns, *_ = audit.SPECS[label]
    if label == "base":
        ns = ns[:-1]
    command = [str(exe), data, str(threads), str(d), str(ns[0]),
               str(audit.SPECS[label][5]),
               "--schedule", ",".join(map(str, ns))]
    log = work / (label+".log")
    peaks = work / (label+".max")
    print("RUN", *command, flush=True)
    with log.open("x") as out, peaks.open("x") as err:
        rc = subprocess.run(command, cwd=work, stdout=out, stderr=err).returncode
    print(log.read_text(), peaks.read_text(), flush=True)
    assert rc == 0 and audit.normalize(log) == audit.normalize(reference)
    bounds = audit.tree(label, audit.normalize(log))
    wanted = {i: x for i, x in enumerate(bounds) if x}
    for line in peaks.read_text().splitlines():
        tag, stage, depth, bins, x, y, orient, q = line.split()
        assert tag == "MAX" and wanted.pop(int(stage)) == Fraction(q)
        record = ["ADDRESS", label, stage, depth, bins, x, y, orient, q]
        assert record in expected
        print(*record, flush=True)
    assert not wanted


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("label", choices=["base", "y77", "y7", "all"])
    parser.add_argument("--threads", type=int, default=2, choices=range(1,5))
    parser.add_argument("--source", type=Path)
    parser.add_argument("--work-root", type=Path)
    options = parser.parse_args()
    work = Path(tempfile.mkdtemp(prefix="trace-", dir=options.work_root)).resolve()
    print("WORK", work, flush=True)
    prepare.prepare(options.source, work)
    for label in (["y7", "y77", "base"] if options.label=="all" else [options.label]):
        run(work, label, options.threads)
    print("DONE trace", options.label)


if __name__ == "__main__":
    main()
