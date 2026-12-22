"""Negative controls. No C++ geometry is run here."""
import json
import re
from pathlib import Path

import audit
import grid


def expect_rejection(name, test, reason=None):
    try:
        test()
    except AssertionError as error:
        marker = reason or name
        assert str(error).startswith(marker), (name, marker, str(error))
        print("OK rejected", name, "by", marker)
    else:
        raise ValueError("Unexpected acceptance: "+name)


def controls(work):
    good = audit.normalize(audit.ROOT / "logs/y7.log")
    raw = (audit.ROOT / "logs/y7.log").read_text().splitlines()
    for key in ("digest", "stage_digest"):
        changed = good.copy()
        changed[9] = re.sub(r"\b"+key+r" \d+", key+" 0", good[9])
        assert changed != good
        expect_rejection("wrong-"+key, lambda: audit.compare_replay(changed, good), "replay mismatch")
        changed[9] = re.sub(r"\b"+key+r" \d+", key+" "+str(2**64), good[9])
        expect_rejection("oversize-"+key, lambda: audit.tree("y7", changed), "digest outside")
    # Mutate each numeric token of a header, level, summary and each line-load format.
    cases = 0
    for i in [*range(10),len(good)-2]:
        for token in re.finditer(r"(?<!\w)\d+",good[i]):
            changed = good.copy()
            changed[i] = good[i][:token.start()]+str(int(token[0])+1)+good[i][token.end():]
            try:
                audit.compare_replay(changed,good)
            except AssertionError as err:
                assert str(err).startswith(f"replay mismatch at normalized line {i+1}:")
                cases += 1
            else:
                raise ValueError(f"accepted mutation: {changed[i]}")
    assert cases > 40
    print("OK numeric field mutations", cases)
    for name, old, new in [
        ("hidden-field", "digest ", "digest elapsed_ns 0 "),
        ("malformed-time", "elapsed_s ", "elapsed_s .."),
        ("missing-time", "elapsed_ns ", "other "),
    ]:
        variant = raw.copy()
        variant[9] = raw[9].replace(old, new, 1)
        assert variant != raw
        expect_rejection(name, lambda: audit.normalize_lines(variant),
                         "stray timing" if name=="hidden-field" else "level timing")
    bad = good.copy()
    bad[9] = bad[9].replace("K0 0/1", "K0 0/0")
    expect_rejection("zero-divisor", lambda: audit.tree("y7", bad), "level fields")
    bad = good.copy()
    bad[9] = bad[9].replace("K0 0/1", "K0 1/1")
    expect_rejection("unused-stage", lambda: audit.tree("y7", bad), "unresolved bound")
    expect_rejection("early-pass", lambda: audit.tree("y7", good[:10]+good[-2:]), "level header")
    expect_rejection("truncated", lambda: audit.tree("y7", good[:9]), "truncated level")
    expect_rejection("fake-smoke", lambda: audit.smoke_result(
        "y7", good[:10]+[good[-2], "INCOMPLETE causal"], good, 1), "inconsistent smoke")
    expect_rejection("extra-line", lambda: audit.compare_replay(good+good[-1:], good), "different replay")
    for name, rows in [
        ("open-tree", good[:-1] + ["INCOMPLETE causal"]),
        ("missing-level", good[:10] + good[12:]),
        ("wrong-root-count", good[:8] + ["D 4 N 320 count 197"] + good[9:]),
        ("wrong-accepted", good[:9] + [good[9].replace("accepted 21 ", "accepted 22 ")] + good[10:])
    ]:
        reason = {"open-tree":"final status","wrong-accepted":"balance"}.get(name,"level header")
        expect_rejection(name, lambda: audit.tree("y7", rows), reason)
    for name, patch in [
        ("duplicate", [[181, 181, 1], [181, 181, 2]]),
        ("negative", [[181, 181, -10000000]]),
        ("early", [[90, 90, 1]]),
        ("transposed", [[182, 181, 1]]),
        ("non-integer", [[181, 181, 0.5]])
    ]:
        p = Path(work) / (name+".json")
        p.write_text(json.dumps(patch))
        out = p.with_suffix(".dat")
        expect_rejection(name, lambda: grid.apply(work / "y77.dat", p, out))
        assert not out.exists()
