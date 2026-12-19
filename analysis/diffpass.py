#!/usr/bin/env python3
"""Temporal pass: what changed between a frame and its neighbours.

Near-duplicate frames are not duplicates. What differs between them is the animation,
the movement and the numbers changing. This pass measures exactly that.

For every frame and its predecessor in the same source video it records:
  - changed area: fraction of pixels that changed, and the bounding box of the change
  - element displacement in px, found by best-shift correlation inside each element rect
  - direction and speed in px per second
  - numeric values that changed, with before and after, from the OCR tokens
  - elements that appeared or disappeared
  - the time delta from timestamp_ms

Then it groups consecutive frames into motion runs, so an animation can be reconstructed
as a sequence rather than inferred from stills.

Usage: python3 diffpass.py --out DIR [--min-change 0.005] [--max-gap-ms 3000]
"""
import argparse, json, math, os, re
from collections import defaultdict
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None


def load(path, maxw=480):
    im = Image.open(path).convert("L")
    if im.width > maxw:
        im = im.resize((maxw, max(1, int(im.height * maxw / im.width))), Image.BILINEAR)
    return np.asarray(im, dtype=np.float32)


def shift_estimate(a, b, rect, span=12):
    """Best integer shift of rect content from frame a to frame b."""
    x0, y0, x1, y1 = rect
    h, w = a.shape
    sx = w / 1280.0
    x0, x1 = int(x0 * sx), int(x1 * sx)
    y0, y1 = int(y0 * sx), int(y1 * sx)
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(w, x1), min(h, y1)
    if x1 - x0 < 6 or y1 - y0 < 6:
        return None
    patch = a[y0:y1, x0:x1]
    best, bdx, bdy = -1e9, 0, 0
    for dy in range(-span, span + 1, 2):
        for dx in range(-span, span + 1, 2):
            yy0, yy1 = y0 + dy, y1 + dy
            xx0, xx1 = x0 + dx, x1 + dx
            if yy0 < 0 or xx0 < 0 or yy1 > h or xx1 > w:
                continue
            cand = b[yy0:yy1, xx0:xx1]
            pa = patch - patch.mean()
            pb = cand - cand.mean()
            den = math.sqrt(float((pa * pa).sum() * (pb * pb).sum())) + 1e-6
            score = float((pa * pb).sum()) / den
            if score > best:
                best, bdx, bdy = score, dx, dy
    if best < 0.5:
        return None
    scale = 1280.0 / w
    return [round(bdx * scale, 1), round(bdy * scale, 1)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--min-change", type=float, default=0.005)
    ap.add_argument("--max-gap-ms", type=int, default=3000)
    a = ap.parse_args()

    frames = [json.loads(l) for l in open(os.path.join(a.out, "frames.jsonl"))]
    facts = defaultdict(list)
    for l in open(os.path.join(a.out, "facts.jsonl")):
        f = json.loads(l)
        facts[f["frame_id"]].append(f)

    by_video = defaultdict(list)
    for f in frames:
        if f.get("video") and f.get("timestamp_ms") is not None:
            by_video[f["video"]].append(f)
    for v in by_video:
        by_video[v].sort(key=lambda r: r["timestamp_ms"])

    pairs, runs = [], []
    for v, fs in by_video.items():
        prev_img = None
        run = None
        for i, f in enumerate(fs):
            img = load(f["path"]) if os.path.exists(f["path"]) else None
            if img is None:
                continue
            if prev_img is not None and prev_img.shape == img.shape:
                dt = (f["timestamp_ms"] - fs[i - 1]["timestamp_ms"]) / 1000.0
                d = np.abs(img - prev_img)
                mask = d > 20
                frac = float(mask.mean())
                bbox = None
                if mask.any():
                    ys = np.where(mask.any(axis=1))[0]
                    xs = np.where(mask.any(axis=0))[0]
                    sx = 1280.0 / img.shape[1]
                    bbox = [int(xs[0] * sx), int(ys[0] * sx), int(xs[-1] * sx), int(ys[-1] * sx)]
                moves = []
                for fa in facts.get(f["frame_id"], []):
                    if fa.get("element_id") and fa.get("rect"):
                        sh = shift_estimate(prev_img, img, fa["rect"])
                        if sh and (abs(sh[0]) >= 2 or abs(sh[1]) >= 2):
                            moves.append({"element_id": fa["element_id"], "dx": sh[0], "dy": sh[1],
                                          "speed_px_s": round(math.hypot(*sh) / dt, 1) if dt > 0 else None,
                                          "direction_deg": round(math.degrees(math.atan2(sh[1], sh[0])), 1)})
                def nums(fid):
                    out = []
                    for fa in facts.get(fid, []):
                        if fa["key"] == "ocr_numeric_tokens" and isinstance(fa["value"], list):
                            out.extend(fa["value"])
                    return out
                before, after = nums(fs[i - 1]["frame_id"]), nums(f["frame_id"])
                changed_nums = [{"before": b, "after": af} for b, af in zip(before, after) if b != af]
                appeared = sorted(set(after) - set(before))[:10]
                disappeared = sorted(set(before) - set(after))[:10]
                pairs.append({"video": v, "frame_id": f["frame_id"], "prev_frame_id": fs[i - 1]["frame_id"],
                              "ts_ms": f["timestamp_ms"], "dt_ms": int(dt * 1000),
                              "changed_frac": round(frac, 4), "changed_bbox": bbox,
                              "moves": moves[:12], "numbers_changed": changed_nums[:10],
                              "numbers_appeared": appeared, "numbers_disappeared": disappeared})
                moving = frac >= a.min_change and dt * 1000 <= a.max_gap_ms
                if moving:
                    if run is None:
                        run = {"video": v, "start_ts_ms": fs[i - 1]["timestamp_ms"],
                               "frames": 1, "changed_sum": frac, "max_speed": 0.0}
                    run["frames"] += 1
                    run["end_ts_ms"] = f["timestamp_ms"]
                    run["changed_sum"] += frac
                    for m in moves:
                        if m["speed_px_s"]:
                            run["max_speed"] = max(run["max_speed"], m["speed_px_s"])
                else:
                    if run and run["frames"] >= 2:
                        run["duration_ms"] = run["end_ts_ms"] - run["start_ts_ms"]
                        run["mean_changed_frac"] = round(run.pop("changed_sum") / run["frames"], 4)
                        runs.append(run)
                    run = None
            prev_img = img
        if run and run.get("frames", 0) >= 2:
            run["duration_ms"] = run["end_ts_ms"] - run["start_ts_ms"]
            run["mean_changed_frac"] = round(run.pop("changed_sum") / run["frames"], 4)
            runs.append(run)

    with open(os.path.join(a.out, "temporal.jsonl"), "w") as fh:
        for p in pairs:
            fh.write(json.dumps(p, separators=(",", ":")) + "\n")
    with open(os.path.join(a.out, "runs.jsonl"), "w") as fh:
        for r in runs:
            fh.write(json.dumps(r, separators=(",", ":")) + "\n")
    lens = [r["frames"] for r in runs]
    print(json.dumps({"videos": len(by_video), "pairs": len(pairs), "motion_runs": len(runs),
                      "mean_run_frames": round(sum(lens) / len(lens), 1) if lens else 0,
                      "max_run_frames": max(lens) if lens else 0,
                      "mean_run_ms": round(sum(r["duration_ms"] for r in runs) / len(runs)) if runs else 0}))


if __name__ == "__main__":
    main()
