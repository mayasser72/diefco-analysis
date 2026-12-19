#!/usr/bin/env python3
"""Post-pass: fill duplicate_of, prev and next on the frame table.

- prev / next: neighbouring frames of the same source video, ordered by timestamp_ms.
- duplicate_of: the first frame in the table whose perceptual hash is within HAMMING
  bits of this one. Near-identical screens are common in a library pulled from a
  handful of videos, and without this the same fact gets counted many times.

Rewrites frames.jsonl in place. Safe to run repeatedly.

Usage: python3 postpass.py --out DIR [--hamming 6]
"""
import argparse, json, os
from collections import defaultdict


def hamming(a, b):
    if a is None or b is None:
        return 99
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--hamming", type=int, default=6)
    a = ap.parse_args()
    fp = os.path.join(a.out, "frames.jsonl")
    rows = [json.loads(l) for l in open(fp) if l.strip()]
    by_video = defaultdict(list)
    for r in rows:
        if r.get("video") and r.get("timestamp_ms") is not None:
            by_video[r["video"]].append(r)
    for v, rs in by_video.items():
        rs.sort(key=lambda r: r["timestamp_ms"])
        for i, r in enumerate(rs):
            r["prev"] = rs[i - 1]["frame_id"] if i > 0 else None
            r["next"] = rs[i + 1]["frame_id"] if i + 1 < len(rs) else None
    seen = []
    dups = 0
    for r in sorted(rows, key=lambda r: r.get("frame", "")):
        hit = None
        for p in seen:
            if hamming(r.get("phash"), p.get("phash")) <= a.hamming:
                hit = p["frame_id"]
                break
        r["duplicate_of"] = hit
        if hit:
            dups += 1
        else:
            seen.append(r)
    with open(fp, "w") as f:
        for r in rows:
            f.write(json.dumps(r, separators=(",", ":")) + "\n")
    print(json.dumps({"frames": len(rows), "duplicates": dups, "unique": len(rows) - dups,
                      "videos": len(by_video), "hamming": a.hamming}))


if __name__ == "__main__":
    main()
