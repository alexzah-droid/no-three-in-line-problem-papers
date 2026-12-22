"""Read the actual per-bin bounds for one stage, in a temporary M83 build."""
from fractions import Fraction as Q
import os
import subprocess


def build(work, label, stage):
    data = {"base": "base/m85_p17_cert_final_96.dat", "y77": "y77.dat", "y7": "y7.dat"}[label]
    source = {"base": "base/m83_verify_int128.cpp", "y77": "verify77.cpp", "y7": "verify7.cpp"}[label]
    exe = work / (label+str(stage)+"-bins")
    text = (work/source).read_text()
    for before, after in [
        ("int mask=F.seeds ? 3 : 2;\n            Solver solver(tn);",
         "int mask="+str(1 << stage)+";\n            Solver solver(tn);"),
        ("I cap = F.limit * F.limit;", """
        static int next=0;
        auto emit=[&](int j, I a, I b, I c) {
            cout << "bin " << next << ' ' << j << ' ' << a << ' ' << b << ' ' << c << '\\n';
        };
        emit(0,small*small,small*small,small*small);
        I cap = F.limit * F.limit;"""),
        ("result[i] += add[i];\n        }",
         "result[i] += add[i];\n            emit(j,add[0],add[1],add[2]);\n        }\n        ++next;")
    ]:
        assert text.count(before) == 1
        text = text.replace(before, after)
    cpp = exe.with_suffix(".cpp")
    cpp.write_text(text)
    subprocess.run([os.environ.get("CXX", "clang++"), "-std=c++20", "-O2",
                    "-pthread", "-ftrapv", cpp, "-o", exe], check=True)
    return exe, work/data


def observe(exe, path, stage, address, expected):
    n = address[1]
    result = subprocess.run([exe, path, "--triangle", *map(str, address)],
                            text=True, capture_output=True)
    assert result.returncode == 0, (address, result.stderr, result.stdout[-300:])
    bins, scores = {}, {}
    seen = False
    for line in result.stdout.splitlines():
        tag, *parts = line.split()
        if tag == "bin":
            call, j, a, b, c = map(int, parts)
            chart, f = divmod(call, 1+stage)
            key = chart, f+stage, j
            assert 0 <= chart < 4 and 0 <= j < n and min(a,b,c)>=0 and key not in bins
            bins[key] = (a,b,c)
        elif tag == "score":
            f, a, b, c = map(int, parts)
            assert f not in scores
            scores[f] = (a,b,c)
        elif tag == "triangle":
            assert not seen and parts[::2] == ["K0", "K1"]
            assert Q(parts[1+2*stage]) == expected
            seen = True
    assert seen and len(bins) == 4*(1+stage)*n
    for f in range(3):
        sums = tuple(sum(v[i] for (_,field,_),v in bins.items() if field==f) for i in range(3))
        assert sums == scores[f]
    if stage == 0:
        q = Q(303964*17*max(scores[0]), n*10**18)
    else:
        q = Q(303964*max(4352*b+289*c for b,c in zip(scores[1], scores[2])), 4608*n*10**18)
    assert q == expected
    return bins
