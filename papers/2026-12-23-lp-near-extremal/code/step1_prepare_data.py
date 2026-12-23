#!/usr/bin/env python3
"""Step 1: Data acquisition, SHA-256 verification, symmetry analysis, and corner embeddings."""
import hashlib
import json
import os
import shutil
from collections import Counter

BASE = "/workspace/c148-structural-research"
SRC_C148 = "/workspace/no-three-in-line-problem-papers/papers/crystal-75-c148/data/c148_coords.txt"
SRC_FLAM = "/workspace/r007_lns149_work/03_RESEARCH/R001_flammenkamp/workspace/.tools/all_known_solutions"

EXPECTED_C148_SHA256 = "29028d00e3218bb150a45d206bac13a4ee1efdddc9387a826ee4e8fa25e2604d"
EXPECTED_FLAM_SHA256 = "40951f87a20bc206462bdd531f55c85a1ef0616e13dae857cf6afd141cbee8a0"

ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz#$%&@?!()[]<>{=}*+"
CHAR_TO_VAL = {ch: i for i, ch in enumerate(ALPHABET)}


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical_json_sha256(pts) -> str:
    s = json.dumps(sorted([list(p) for p in pts]), separators=(",", ":"))
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def count_collinear_triples(pts) -> int:
    # Exact integer check over all O(m^3) triples using slope map per anchor (also exact & O(m^2))
    # For 148 points, let's do BOTH exact O(m^2) gcd-line check AND direct O(m^3) cross-product check!
    pts = list(pts)
    m = len(pts)
    bad = 0
    for i in range(m):
        x1, y1 = pts[i]
        for j in range(i + 1, m):
            dx = pts[j][0] - x1
            dy = pts[j][1] - y1
            for k in range(j + 1, m):
                if dx * (pts[k][1] - y1) == dy * (pts[k][0] - x1):
                    bad += 1
    return bad


def d4_transforms(n: int):
    """Return list of (name, fn) for all 8 symmetries of {0,...,n-1}^2."""
    m = n - 1
    return [
        ("id",       lambda x, y: (x, y)),
        ("rot90",    lambda x, y: (m - y, x)),
        ("rot180",   lambda x, y: (m - x, m - y)),
        ("rot270",   lambda x, y: (y, m - x)),
        ("flip_x",   lambda x, y: (m - x, y)),
        ("flip_y",   lambda x, y: (x, m - y)),
        ("flip_d1",  lambda x, y: (y, x)),
        ("flip_d2",  lambda x, y: (m - y, m - x)),
    ]


def apply_d4(pts, fn):
    return sorted((fn(x, y) for x, y in pts))


def d4_stabilizer(pts, n: int):
    base = sorted(pts)
    stab = []
    for name, fn in d4_transforms(n):
        if apply_d4(base, fn) == base:
            stab.append(name)
    return stab


def decode_flammenkamp_line(line: str, n: int):
    sym = line[0]
    body = line[1:]
    assert len(body) == 2 * n, f"Expected {2*n} chars, got {len(body)}"
    pts = []
    for x in range(n):
        y1 = CHAR_TO_VAL[body[2 * x]]
        y2 = CHAR_TO_VAL[body[2 * x + 1]]
        assert 0 <= y1 < n and 0 <= y2 < n and y1 != y2
        pts.append((x, y1))
        pts.append((x, y2))
    return sym, sorted(pts)


def main():
    os.makedirs(f"{BASE}/data", exist_ok=True)
    os.makedirs(f"{BASE}/results", exist_ok=True)

    # 1. Copy and verify C148
    dst_c148 = f"{BASE}/data/c148_coords.txt"
    shutil.copy2(SRC_C148, dst_c148)
    c148 = []
    with open(dst_c148) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            x, y = map(int, line.split())
            c148.append((x, y))
    c148 = sorted(c148)
    c148_sha = canonical_json_sha256(c148)
    assert c148_sha == EXPECTED_C148_SHA256, f"C148 SHA mismatch: {c148_sha}"
    assert len(c148) == 148 and len(set(c148)) == 148
    assert all(0 <= x < 75 and 0 <= y < 75 for x, y in c148)
    c148_triples = count_collinear_triples(c148)
    assert c148_triples == 0, f"C148 has {c148_triples} collinear triples!"

    row_counts = Counter(x for x, y in c148)
    col_counts = Counter(y for x, y in c148)
    def_rows = sorted(r for r in range(75) if row_counts[r] != 2)
    def_cols = sorted(c for c in range(75) if col_counts[c] != 2)
    assert def_rows == [36, 41] and all(row_counts[r] == 1 for r in def_rows)
    assert def_cols == [37, 42] and all(col_counts[c] == 1 for c in def_cols)
    c148_set = set(c148)
    for r in def_rows:
        for c in def_cols:
            assert (r, c) not in c148_set
    c148_stab = d4_stabilizer(c148, 75)
    assert c148_stab == ["id"], f"Unexpected C148 stabilizer: {c148_stab}"

    print(f"[OK] C148 verified: SHA256={c148_sha}, |S|=148, T(S)=0, def_rows={def_rows}, def_cols={def_cols}, stab={c148_stab}")

    # 2. Verify Flammenkamp all_known_solutions and extract lines 431023, 431024
    flam_sha = sha256_file(SRC_FLAM)
    assert flam_sha == EXPECTED_FLAM_SHA256, f"Flammenkamp SHA mismatch: {flam_sha}"
    print(f"[OK] all_known_solutions verified: SHA256={flam_sha}")

    extracted = {}
    with open(SRC_FLAM) as f:
        for idx, line in enumerate(f, 1):
            if idx in (431023, 431024):
                extracted[idx] = line.rstrip("\n")
            if idx > 431024:
                break

    with open(f"{BASE}/data/flammenkamp_74_lines.txt", "w") as f:
        for idx in (431023, 431024):
            f.write(f"{idx}:{extracted[idx]}\n")

    controls_info = {}
    canonical_configs = {
        "C148": {
            "name": "C148",
            "source": "c148_coords.txt",
            "n": 75,
            "sha256": c148_sha,
            "stabilizer_75": c148_stab,
            "def_rows": {str(r): 2 - row_counts[r] for r in def_rows},
            "def_cols": {str(c): 2 - col_counts[c] for c in def_cols},
            "points": [list(p) for p in c148],
        }
    }

    for label, line_no in [("F74_0", 431023), ("F74_1", 431024)]:
        sym_char, pts74 = decode_flammenkamp_line(extracted[line_no], 74)
        assert len(pts74) == 148 and len(set(pts74)) == 148
        t74 = count_collinear_triples(pts74)
        assert t74 == 0, f"{label} has {t74} collinear triples!"
        rc74 = Counter(x for x, y in pts74)
        cc74 = Counter(y for x, y in pts74)
        assert all(rc74[r] == 2 for r in range(74)) and all(cc74[c] == 2 for c in range(74))
        stab74 = d4_stabilizer(pts74, 74)
        sha74 = canonical_json_sha256(pts74)
        print(f"[OK] {label} (line {line_no}, sym={sym_char!r}): SHA256={sha74}, |S|=148, T(S)=0, stab_74={stab74}")

        # 4 corner embeddings into 75x75
        reps = []  # list of (rep_name, rep_pts)
        embedding_map = {}
        for dx in (0, 1):
            for dy in (0, 1):
                emb_key = f"({dx},{dy})"
                emb_pts = sorted((x + dx, y + dy) for x, y in pts74)
                assert count_collinear_triples(emb_pts) == 0
                found = None
                for rep_name, rep_pts in reps:
                    for tname, tfn in d4_transforms(75):
                        if apply_d4(emb_pts, tfn) == rep_pts:
                            found = (rep_name, tname)
                            break
                    if found:
                        break
                if found:
                    embedding_map[emb_key] = {"representative": found[0], "d4_to_rep": found[1]}
                else:
                    rep_name = f"{label}_emb_{dx}_{dy}"
                    reps.append((rep_name, emb_pts))
                    embedding_map[emb_key] = {"representative": rep_name, "d4_to_rep": "id"}
                    rc75 = Counter(x for x, y in emb_pts)
                    cc75 = Counter(y for x, y in emb_pts)
                    dr = [r for r in range(75) if rc75[r] != 2]
                    dc = [c for c in range(75) if cc75[c] != 2]
                    canonical_configs[rep_name] = {
                        "name": rep_name,
                        "source": f"all_known_solutions:line_{line_no}+shift({dx},{dy})",
                        "n": 75,
                        "sha256": canonical_json_sha256(emb_pts),
                        "stabilizer_75": d4_stabilizer(emb_pts, 75),
                        "def_rows": {str(r): 2 - rc75[r] for r in dr},
                        "def_cols": {str(c): 2 - cc75[c] for c in dc},
                        "points": [list(p) for p in emb_pts],
                    }

        controls_info[label] = {
            "line_no": line_no,
            "sym_char": sym_char,
            "sha256_74": sha74,
            "stabilizer_74": stab74,
            "num_distinct_embeddings_75": len(reps),
            "representatives": [r[0] for r in reps],
            "corner_embeddings": embedding_map,
        }
        print(f"     {label} -> {len(reps)} distinct 75x75 embedding(s): {embedding_map}")

    with open(f"{BASE}/data/configs.json", "w") as f:
        json.dump(canonical_configs, f, indent=2)

    summary = {
        "c148_sha256": c148_sha,
        "c148_stabilizer_75": c148_stab,
        "flammenkamp_sha256": flam_sha,
        "controls": controls_info,
        "canonical_config_names": list(canonical_configs.keys()),
    }
    with open(f"{BASE}/results/step1_verification.json", "w") as f:
        json.dump(summary, f, indent=2)
    print(f"[DONE] Saved {len(canonical_configs)} canonical configs to {BASE}/data/configs.json")


if __name__ == "__main__":
    main()
