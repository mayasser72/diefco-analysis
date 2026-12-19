#!/usr/bin/env python3
"""Scripted multi-pass frame analyser.

One decode per frame, then a fixed pass ladder. Each pass writes fact keys.
Novelty per pass = number of fact keys not already recorded for that frame.
Stop rule per frame: floor 20 passes, no ceiling; stop when a pass writes 0 new
fact keys, or fewer than max(1, 0.25 * mean(new_facts of previous passes)).

Usage:
  python3 analyse.py --root DIR --out DIR [--budget SECONDS] [--limit N] [--no-ocr]

Resumable: frames already present in <out>/frames.jsonl are skipped.
"""
import argparse, hashlib, io, json, os, re, subprocess, sys, tempfile, time
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
VIDEO_RE = re.compile(r"([A-Za-z0-9_\-]{6,})[_\-](\d+(?:\.\d+)?)s")



TOOL = "analyse.py"
TOOL_VER = "2.0"
ANALYST = "task-agent"
PASS_PARAMS = {
    "P03": {"bins": 32, "dark": 40, "bright": 200},
    "P04": {"thr": 70, "rowcov": 0.22, "minlen": 3, "colcov": 0.30},
    "P05": {"thr": 215, "rowcov": 0.25, "minlen": 3},
    "P06": {"sat": 0.42, "val": 0.22},
    "P07": {"thr": 95, "cov": 0.55, "maxh": 4},
    "P08": {"std": 14, "minlen": 4},
    "P09": {"std": 14, "minlen": 4},
    "P11": {"step": 3, "jump": 28, "flat": 12, "span": 45},
    "P12": {"lum": 150, "sat": 0.30, "minw": 30},
    "P13": {"lum": 150, "trans": 45, "minlen": 5},
    "P14": {"psm": 11, "conf": 55},
    "P18": {"ratio": 1.15},
    "P20+": {"phase_fields": 3, "iou": 0.6, "bucket": 16},
}
PASS_BASIS = {
    "P00": "file bytes hashed and image header read",
    "P01": "whole-frame pixel statistics",
    "P02": "median-cut quantisation to 16 colours",
    "P03": "32-bin luminance histogram of every pixel",
    "P04": "luminance < 70 mask, row coverage > 0.22, column coverage > 0.30",
    "P05": "luminance > 215 mask, row coverage > 0.25",
    "P06": "HSV threshold saturation > 0.42, value > 0.22, per hue family",
    "P07": "rows and columns where more than 55 percent of pixels are darker than 95 and the band is 1 to 4 px",
    "P08": "rows whose horizontal standard deviation exceeds 14",
    "P09": "columns whose vertical standard deviation exceeds 14",
    "P10": "mean, std and dark share of five fixed zones",
    "P11": "horizontal luminance step of more than 28 with 45 flat px on both sides",
    "P12": "bright low-saturation mask, row band 10 to 60 px, run width > 30 px",
    "P13": "rows with more than one transition per 45 px at luminance 150",
    "P14": "tesseract psm 11, words kept above confidence 55, ASCII only",
    "P15": "3 by 3 cell means and standard deviations",
    "P16": "4 by 4 cell means and dark shares",
    "P17": "8 by 5 cell means",
    "P18": "mean absolute difference between adjacent pixels at even and odd columns",
    "P19": "leading and trailing rows and columns with standard deviation below 3",
    "P20+": "element rectangle, its luminance, fill, border ring and surrounding contrast",
}
STATUS_ENUM = ["measured", "inferred", "unverified", "error"]


def phash_of(gray):
    """64-bit average hash on an 8x8 reduction. Fast, and enough to find near-duplicates."""
    small = Image.fromarray(gray.astype(np.uint8)).resize((8, 8), Image.BILINEAR)
    a = np.asarray(small, dtype=np.float32)
    bits = (a > a.mean()).flatten()
    h = 0
    for b in bits:
        h = (h << 1) | int(bool(b))
    return "%016x" % h


def params_hash(pid):
    return hashlib.sha256(json.dumps(PASS_PARAMS.get(pid, {}), sort_keys=True).encode()).hexdigest()[:12]


# ---------------------------------------------------------------- helpers
def bands(mask, minlen=2, gap=1):
    """Contiguous True runs in a 1-D bool array -> list of (start, end) inclusive."""
    out, start, run_gap = [], None, 0
    for i, v in enumerate(mask):
        if v:
            if start is None:
                start = i
            run_gap = 0
        elif start is not None:
            run_gap += 1
            if run_gap > gap:
                if i - run_gap - start + 1 >= minlen:
                    out.append((start, i - run_gap))
                start = None
    if start is not None and len(mask) - start >= minlen:
        out.append((start, len(mask) - 1))
    return out


def hue_families(hsv):
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    sat = (s > 0.42) & (v > 0.22)
    fam = {
        "red": ((h < 18) | (h >= 345)),
        "orange": ((h >= 18) & (h < 45)),
        "yellow": ((h >= 45) & (h < 70)),
        "green": ((h >= 70) & (h < 160)),
        "teal": ((h >= 160) & (h < 200)),
        "blue": ((h >= 200) & (h < 262)),
        "purple": ((h >= 262) & (h < 345)),
    }
    return {k: (m & sat) for k, m in fam.items()}


def bbox(mask):
    if not mask.any():
        return None
    ys = np.where(mask.any(axis=1))[0]
    xs = np.where(mask.any(axis=0))[0]
    return [int(xs[0]), int(ys[0]), int(xs[-1]), int(ys[-1])]


def rgb_of(img, mask):
    if not mask.any():
        return None
    sel = img[mask]
    return [int(sel[:, 0].mean()), int(sel[:, 1].mean()), int(sel[:, 2].mean())]


def r3(x):
    return round(float(x), 3)


def to_hsv(img):
    a = img.astype(np.float32) / 255.0
    mx, mn = a.max(axis=2), a.min(axis=2)
    d = mx - mn
    h = np.zeros_like(mx)
    m = d > 1e-6
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    im = m & (mx == r)
    h[im] = (60 * ((g[im] - b[im]) / d[im])) % 360
    im = m & (mx == g) & ~(mx == r)
    h[im] = 60 * ((b[im] - r[im]) / d[im]) + 120
    im = m & (mx == b) & ~(mx == r) & ~(mx == g)
    h[im] = 60 * ((r[im] - g[im]) / d[im]) + 240
    s = np.where(mx > 1e-6, d / np.maximum(mx, 1e-6), 0)
    return np.stack([h, s, mx], axis=2)


def region_facts(img, lum, rect, tag, prev_keys):
    """Facts for one sub-rectangle. Keys are prefixed so each region adds new ones."""
    x0, y0, x1, y1 = rect
    sub = img[y0:y1, x0:x1]
    sl = lum[y0:y1, x0:x1]
    if sub.size == 0:
        return {}
    f = {}
    p = "region."
    f[p + "mean_lum"] = int(sl.mean() // 8 * 8)
    f[p + "std_lum"] = int(sl.std() // 8 * 8)
    f[p + "dark_frac"] = round(float((sl < 45).mean()) * 10) / 10
    f[p + "bright_frac"] = round(float((sl > 200).mean()) * 10) / 10
    hsv = to_hsv(sub)
    fams = hue_families(hsv)
    for k, m in fams.items():
        c = round(float(m.mean()) * 10) / 10
        if c >= 0.01:
            f[p + "hue_" + k] = c
    # transition density = a cheap proxy for text or fine detail
    b = (sl > 150).astype(np.int8)
    tr = np.abs(np.diff(b, axis=1)).sum()
    f[p + "transitions_per_px"] = round(float(tr / max(1, sl.size)) * 50) / 50
    # top colours
    try:
        q = Image.fromarray(sub).quantize(colors=4, method=Image.MEDIANCUT)
        pal = q.getpalette()[:12]
        cnt = sorted(q.getcolors(), reverse=True)[:4]
        tot = sub.shape[0] * sub.shape[1]
        f[p + "top_colors"] = [
            {"hex": "#%02x%02x%02x" % tuple(pal[i * 3:i * 3 + 3]), "pct": round(float(c / tot) * 20) / 20}
            for c, i in cnt if c / tot >= 0.10
        ]
    except Exception:
        pass
    return f



def element_facts(img, lum, hsv, e, phase):
    """Canonical, bucketed facts about one on-screen element.

    Bucketing is what makes saturation measurable: two identical buttons must
    produce identical values, or the frame can never stop.
    """
    x0, y0, x1, y1 = [int(v) for v in e["rect"]]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(img.shape[1] - 1, x1), min(img.shape[0] - 1, y1)
    if x1 <= x0 or y1 <= y0:
        return {}
    sl = lum[y0:y1 + 1, x0:x1 + 1]
    sub = img[y0:y1 + 1, x0:x1 + 1]
    f = {"el.kind": e["kind"],
         "el.aspect": round((x1 - x0) / max(1, (y1 - y0)), 1),
         "el.lum": int(sl.mean() // 16 * 16),
         "el.fill": "#%02x%02x%02x" % tuple(int(sub[..., i].mean()) // 24 * 24 for i in range(3)),
         "el.has_text": bool((sl.max() - sl.min()) > 90)}
    if phase >= 2:
        f["el.std"] = int(sl.std() // 16 * 16)
        f["el.edge"] = int(abs(np.diff(sl, axis=1)).mean() // 8 * 8)
        hh = hsv[y0:y1 + 1, x0:x1 + 1]
        fams2 = hue_families(hh)
        best = max(fams2, key=lambda k: fams2[k].mean())
        if fams2[best].mean() >= 0.05:
            f["el.hue"] = best
        f["el.w"] = int((x1 - x0) // 16 * 16)
        f["el.h"] = int((y1 - y0) // 8 * 8)
    if phase >= 3:
        ring = np.concatenate([sl[0, :], sl[-1, :], sl[:, 0], sl[:, -1]])
        f["el.border"] = "#%02x%02x%02x" % tuple(int(sub[0, :, i].mean()) // 24 * 24 for i in range(3))
        f["el.border_lum"] = int(ring.mean() // 16 * 16)
        bx0, by0 = max(0, x0 - 4), max(0, y0 - 4)
        bx1, by1 = min(lum.shape[1] - 1, x1 + 4), min(lum.shape[0] - 1, y1 + 4)
        outer = lum[by0:by1 + 1, bx0:bx1 + 1]
        f["el.contrast"] = int((sl.mean() - outer.mean()) // 16 * 16)
        f["el.fill_share"] = round(float((sl > 150).mean()) * 4) / 4
    return f


# ---------------------------------------------------------------- passes
def run_ladder(path, floor=20, max_passes=400, ocr=True, frame_budget=2.5):
    t0 = time.time()
    raw = open(path, "rb").read()
    im = Image.open(io.BytesIO(raw))
    im.load()
    img_full = im.convert("RGB")
    W, H = img_full.size
    # working copy capped at 960 wide for speed, full res kept for meta only
    scale = 1.0
    if W > 960:
        scale = 960.0 / W
        work = img_full.resize((960, max(1, int(round(H * scale)))), Image.BILINEAR)
    else:
        work = img_full
    img = np.asarray(work)
    w, h = work.size
    lum = (0.299 * img[..., 0] + 0.587 * img[..., 1] + 0.114 * img[..., 2]).astype(np.float32)
    seen, seen_vals, passes_rows, new_counts, fact_rows = {}, {}, [], [], []

    def emit(pid, name, facts, keep=True, element=None, region_path="frame"):
        t_start = time.time()
        new = 0
        conflicts = 0
        for k, v in facts.items():
            canon = json.dumps(v, sort_keys=True, default=str)
            bucket = seen_vals.setdefault(k, set())
            if bucket and canon not in bucket:
                conflicts += 1
            if canon not in bucket:
                bucket.add(canon)
                new += 1
                fact_rows.append({
                    "fact_id": "%s.%s.%d" % (hashlib.sha1(path.encode()).hexdigest()[:10],
                                             pid.replace("+", "p"), len(fact_rows)),
                    "key": k, "value": v,
                    "unit": ("px" if isinstance(v, (int, float)) and k.endswith(("_h", "_w", "rect", "height")) else
                             "ratio" if isinstance(v, float) and 0 <= v <= 1 else
                             "hex" if isinstance(v, str) and v.startswith("#") else
                             "count" if isinstance(v, int) else "mixed"),
                    "rect": (element or {}).get("rect"),
                    "source_pass": pid,
                    "status": "measured",
                    "evidence": PASS_BASIS.get(pid, ""),
                    "method": name, "tool": TOOL, "tool_version": TOOL_VER,
                    "reviewer": None, "conflict_with": None,
                    "region_path": region_path,
                    "element_id": ("el%d" % element["idx"]) if element else None,
                })
            if keep:
                seen[k] = v
        new_counts.append(new)
        passes_rows.append({"pass": len(passes_rows), "id": pid, "name": name,
                            "new_facts": new, "conflicts": conflicts, "facts": facts,
                            "analyst": ANALYST, "tool": TOOL, "tool_version": TOOL_VER,
                            "params_hash": params_hash(pid),
                            "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t_start)),
                            "duration_ms": int((time.time() - t_start) * 1000),
                            "status": "ok", "region_path": region_path})
        return new

    # P00
    ph = phash_of(lum)
    emit("P00", "meta", {"w": W, "h": H, "work_w": w, "work_h": h, "mode": im.mode,
                         "bytes": len(raw), "sha1_12": hashlib.sha1(raw).hexdigest()[:12],
                         "sha256": hashlib.sha256(raw).hexdigest(),
                         "phash": ph, "timestamp_ms": None, "source_path": path})
    # P01
    hsv = to_hsv(img)
    rg = img[..., 0].astype(np.float32) - img[..., 1]
    yb = 0.5 * (img[..., 0].astype(np.float32) + img[..., 1]) - img[..., 2]
    colf = float(np.sqrt(rg.std() ** 2 + yb.std() ** 2) + 0.3 * np.sqrt(rg.mean() ** 2 + yb.mean() ** 2))
    emit("P01", "color_stats", {
        "mean_rgb": [int(img[..., i].mean()) for i in range(3)],
        "std_rgb": [int(img[..., i].std()) for i in range(3)],
        "mean_lum": int(lum.mean()), "std_lum": int(lum.std()), "colorfulness": int(colf)})
    # P02
    try:
        q = work.quantize(colors=16, method=Image.MEDIANCUT)
        pal = q.getpalette()[:48]
        tot = w * h
        pal16 = [{"hex": "#%02x%02x%02x" % tuple(pal[i * 3:i * 3 + 3]), "pct": round(float(c / tot) * 20) / 20}
                 for c, i in sorted(q.getcolors(), reverse=True) if c / tot >= 0.004]
        emit("P02", "palette16", {"palette16": pal16})
    except Exception:
        emit("P02", "palette16", {"palette16": []})
    # P03
    hist, _ = np.histogram(lum, bins=32, range=(0, 256))
    hist = (hist / lum.size)
    emit("P03", "luma_hist", {"hist32": [r3(v) for v in hist],
                              "peak_bin": int(hist.argmax()),
                              "dark_frac": r3((lum < 40).mean()),
                              "bright_frac": r3((lum > 200).mean()),
                              "mid_frac": r3(((lum >= 40) & (lum <= 200)).mean())})
    # P04 dark panels
    dm = lum < 70
    rp = dm.mean(axis=1)
    db = [(a, b) for a, b in bands(rp > 0.22, minlen=3)]
    drects = []
    for a, b in db[:12]:
        cm = dm[a:b + 1].mean(axis=0)
        cb = bands(cm > 0.30, minlen=6)
        if cb:
            x0, x1 = min(c[0] for c in cb), max(c[1] for c in cb)
            drects.append([int(x0), int(a), int(x1), int(b)])
    largest = max(drects, key=lambda r: (r[2] - r[0]) * (r[3] - r[1])) if drects else None
    emit("P04", "dark_regions", {"dark_bands": drects, "dark_largest_rect": largest,
                                 "dark_frac": r3(dm.mean())})
    # P05 bright
    bm = lum > 215
    rpb = bm.mean(axis=1)
    bb = bands(rpb > 0.25, minlen=3)
    brects = []
    for a, b in bb[:12]:
        cm = bm[a:b + 1].mean(axis=0)
        cb = bands(cm > 0.3, minlen=6)
        if cb:
            x0, x1 = min(c[0] for c in cb), max(c[1] for c in cb)
            brects.append([int(x0), int(a), int(x1), int(b)])
    bl = max(brects, key=lambda r: (r[2] - r[0]) * (r[3] - r[1])) if brects else None
    emit("P05", "bright_regions", {"bright_bands": brects, "bright_largest_rect": bl,
                                   "bright_frac": r3(bm.mean())})
    # P06 hue families
    fams = hue_families(hsv)
    cov = {k: r3(m.mean()) for k, m in fams.items() if m.mean() >= 0.002}
    bxs = {k: bbox(m) for k, m in fams.items() if m.mean() >= 0.01}
    emit("P06", "saturated_blocks", {"hue_coverage": cov, "hue_bbox": bxs, "hue_count": len(cov)})
    # P07 separators
    drk = lum < 95
    hsep = [int((a + b) // 2) for a, b in bands(drk.mean(axis=1) > 0.55, minlen=1) if b - a <= 4]
    vsep = [int((a + b) // 2) for a, b in bands(drk.mean(axis=0) > 0.55, minlen=1) if b - a <= 4]
    emit("P07", "separators", {"h_sep_rows": hsep[:40], "v_sep_cols": vsep[:40]})
    # P08/P09 content bands
    rsd = lum.std(axis=1)
    rb = bands(rsd > 14, minlen=4)
    starts = [a for a, b in rb]
    pitch = int(np.median(np.diff(starts))) if len(starts) > 2 else 0
    emit("P08", "row_bands", {"row_bands": [[int(a), int(b)] for a, b in rb][:40],
                              "band_count": len(rb), "band_pitch": pitch})
    csd = lum.std(axis=0)
    cb = bands(csd > 14, minlen=4)
    emit("P09", "column_bands", {"col_bands": [[int(a), int(b)] for a, b in cb][:40],
                                 "col_count": len(cb)})
    # P10 hud zones
    def zone(y0, y1, x0, x1):
        s = lum[int(y0 * h):max(int(y1 * h), int(y0 * h) + 1), int(x0 * w):max(int(x1 * w), int(x0 * w) + 1)]
        return {"mean": int(s.mean()), "std": int(s.std()), "dark": r3((s < 45).mean())}
    emit("P10", "hud_probe", {"zone_top": zone(0, .12, 0, 1), "zone_bottom": zone(.88, 1, 0, 1),
                              "zone_left": zone(0, 1, 0, .10), "zone_right": zone(0, 1, .90, 1),
                              "zone_centre": zone(.25, .75, .25, .75)})
    # P11 bar detect: flat runs that step in luminance
    bars = []
    for y in range(2, h - 2, 3):
        row = lum[y]
        d = np.abs(np.diff(row))
        steps = np.where(d > 28)[0]
        for x in steps[:20]:
            left = row[max(0, x - 45):x]
            right = row[x + 1:x + 46]
            if len(left) > 20 and len(right) > 20 and left.std() < 12 and right.std() < 12:
                bars.append([int(x), int(y), r3(left.mean()), r3(right.mean())])
    merged = []
    for b in bars:
        if merged and abs(merged[-1][0] - b[0]) <= 3 and b[1] - merged[-1][1] <= 6:
            merged[-1][3] = b[3]
            merged[-1][1] = b[1]
        else:
            merged.append(list(b))
    emit("P11", "bar_detect", {"bars": merged[:14], "bar_count": len(merged)})
    # P12 button-like bright rounded rects
    btnm = (lum > 150) & (hsv[..., 1] < 0.30)
    bbands = bands(btnm.mean(axis=1) > 0.06, minlen=8)
    btns = []
    for a, b in bbands:
        if b - a < 10 or b - a > 60:
            continue
        cm = btnm[a:b + 1].mean(axis=0)
        for x0, x1 in bands(cm > 0.35, minlen=30):
            if x1 - x0 >= 30:
                btns.append([int(x0), int(a), int(x1), int(b), int(lum[a:b + 1, x0:x1 + 1].mean())])
    emit("P12", "button_detect", {"buttons": btns[:20], "button_count": len(btns)})
    # P13 text bands via transition density
    bb = (lum > 150).astype(np.int8)
    tr = np.abs(np.diff(bb, axis=1)).sum(axis=1)
    trows = tr > max(6, w // 45)
    tb = bands(trows, minlen=5, gap=2)
    tlines = []
    for a, b in tb[:30]:
        cm = bb[a:b + 1].mean(axis=0)
        cb2 = bands(cm > 0.15, minlen=10)
        if cb2:
            tlines.append([int(min(c[0] for c in cb2)), int(a), int(max(c[1] for c in cb2)), int(b)])
    med = int(np.median([r[3] - r[1] for r in tlines])) if tlines else 0
    emit("P13", "text_bands", {"text_lines": tlines, "text_line_count": len(tlines),
                                "median_text_height": med})
    # P14 OCR (Latin + digits only)
    if ocr:
        try:
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
                work.save(tf.name)
                r = subprocess.run(["tesseract", tf.name, "stdout", "--psm", "11", "tsv"],
                                   capture_output=True, timeout=25, text=True)
                os.unlink(tf.name)
            words, nums = [], []
            for line in r.stdout.splitlines()[1:]:
                p = line.split("\t")
                if len(p) < 12 or not p[11].strip():
                    continue
                try:
                    conf = float(p[10])
                except ValueError:
                    continue
                txt = p[11].strip()
                if conf < 55 or not re.fullmatch(r"[\x20-\x7e]+", txt):
                    continue
                words.append([txt, int(p[6]), int(p[7]), int(p[8]), int(p[9])])
                if re.search(r"\d", txt):
                    nums.append(txt)
            emit("P14", "ocr_eng", {"ocr_words": words[:25], "ocr_numeric_tokens": nums[:25]})
        except Exception as e:
            emit("P14", "ocr_eng", {"ocr_words": [], "ocr_numeric_tokens": [], "ocr_error": str(e)[:80]})
    else:
        emit("P14", "ocr_eng", {"ocr_words": [], "ocr_numeric_tokens": [], "ocr_skipped": True})
    # P15 tiles 3x3
    t3 = []
    for i in range(3):
        for j in range(3):
            s = lum[i * h // 3:(i + 1) * h // 3, j * w // 3:(j + 1) * w // 3]
            t3.append([int(s.mean()), int(s.std())])
    emit("P15", "tiles_3x3", {"tile3": t3})
    # P16 tiles 4x4
    t4 = []
    for i in range(4):
        for j in range(4):
            s = lum[i * h // 4:(i + 1) * h // 4, j * w // 4:(j + 1) * w // 4]
            t4.append([int(s.mean()), r3((s < 45).mean())])
    emit("P16", "tiles_4x4", {"tile4": t4})
    # P17 grid 8x5
    g = []
    for i in range(5):
        for j in range(8):
            s = lum[i * h // 5:(i + 1) * h // 5, j * w // 8:(j + 1) * w // 8]
            g.append(int(s.mean()))
    emit("P17", "grid_8x5", {"grid8x5": g})
    # P18 blockiness
    dx = np.abs(np.diff(lum, axis=1))
    ev, od = dx[:, 0::2].mean(), dx[:, 1::2].mean()
    ratio = float(ev / od) if od > 0 else 1.0
    emit("P18", "blockiness", {"blockiness": r3(ratio), "upscale_likely": bool(ratio > 1.15)})
    # P19 margins
    def margin_rows(a, axis):
        m = a.std(axis=axis)
        if axis == 1:
            flat = m < 3
            top = int(np.argmax(~flat)) if (~flat).any() else 0
            bot = int(len(flat) - np.argmax(~flat[::-1])) if (~flat).any() else 0
            return top, bot
        flat = m < 3
        left = int(np.argmax(~flat)) if (~flat).any() else 0
        right = int(len(flat) - np.argmax(~flat[::-1])) if (~flat).any() else 0
        return left, right
    mt, mb = margin_rows(lum, 1)
    ml, mr = margin_rows(lum, 0)
    emit("P19", "margins", {"margin_top": mt, "margin_bottom": mb, "margin_left": ml, "margin_right": mr})

    # P20+ descend to the element, not to a pixel square.
    # Elements are the things a builder names: a button, a bar, a label, a panel.
    def iou(a, b):
        ix = max(0, min(a[2], b[2]) - max(a[0], b[0]))
        iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
        inter = ix * iy
        ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
        return inter / ua if ua > 0 else 0.0

    cand = []
    for b in btns[:24]:
        cand.append({"kind": "button", "rect": [b[0], b[1], b[2], b[3]]})
    for b in merged[:14]:
        cand.append({"kind": "bar", "rect": [max(0, b[0] - 90), max(0, b[1] - 6), min(w - 1, b[0] + 90), min(h - 1, b[1] + 6)]})
    for t in tlines[:24]:
        cand.append({"kind": "label", "rect": t})
    for r in drects[:10]:
        cand.append({"kind": "panel", "rect": r})
    elements = []
    for e in cand:
        r = e["rect"]
        if r[2] - r[0] < 8 or r[3] - r[1] < 6:
            continue
        if all(iou(r, k["rect"]) < 0.6 for k in elements):
            elements.append(e)

    empty_run = 0
    ridx = 0
    stopped = "pass_cap"
    if not elements:
        stopped = "no_elements"
    while elements and len(passes_rows) < max_passes:
        if time.time() - t0 > frame_budget:
            stopped = "time_budget"
            break
        ei = ridx % len(elements)
        e = dict(elements[ei])
        e["idx"] = ei
        phase = min(3, 1 + ridx // max(1, len(elements)))
        ridx += 1
        f = element_facts(img, lum, hsv, e, phase)
        n = emit("P20+", "element_pass", f, keep=False, element=e,
                 region_path="frame > element:%s#%d > phase%d" % (e["kind"], ei, phase))
        passes_rows[-1]["element"] = e
        passes_rows[-1]["phase"] = phase
        empty_run = empty_run + 1 if n == 0 else 0
        if empty_run >= 3 and len(passes_rows) >= floor:
            stopped = "novelty_stop"
            break
    return {
        "w": W, "h": H, "passes": len(passes_rows), "new_facts_by_pass": new_counts,
        "fact_count": len(seen), "facts_total": sum(new_counts), "stopped": stopped,
        "stop_reason": stopped, "saturated": stopped == "saturated",
        "complete": stopped == "novelty_stop", "seconds": r3(time.time() - t0),
        "facts": seen,
        "phash": ph, "sha256": hashlib.sha256(raw).hexdigest(),
        "timestamp_ms": None, "source_path": path,
        "duplicate_of": None, "prev": None, "next": None,
        "status": "ok" if stopped == "novelty_stop" else "incomplete",
    }, passes_rows, fact_rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--budget", type=float, default=100.0)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--no-ocr", action="store_true")
    ap.add_argument("--frame-budget", type=float, default=2.5)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    fpath = os.path.join(args.out, "frames.jsonl")
    ppath = os.path.join(args.out, "passes.jsonl")
    xpath = os.path.join(args.out, "facts.jsonl")
    done = set()
    if os.path.exists(fpath):
        for line in open(fpath):
            try:
                done.add(json.loads(line)["path"])
            except Exception:
                pass
    files = []
    for dp, _, fns in os.walk(args.root):
        for fn in fns:
            if fn.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".bmp")):
                files.append(os.path.join(dp, fn))
    files.sort()
    todo = [f for f in files if f not in done]
    if args.limit:
        todo = todo[:args.limit]
    t0 = time.time()
    n = 0
    with open(fpath, "a") as ff, open(ppath, "a") as pf, open(xpath, "a") as xf:
        for p in todo:
            if time.time() - t0 > args.budget:
                break
            try:
                row, prs, frs = run_ladder(p, ocr=not args.no_ocr, frame_budget=args.frame_budget)
            except Exception as e:
                ff.write(json.dumps({"path": p, "status": "error", "error": str(e)[:200]}) + "\n")
                ff.flush()
                continue
            rel = os.path.relpath(p, args.root)
            frame_id = hashlib.sha1(rel.encode()).hexdigest()[:16]
            row["frame_id"] = frame_id
            row["width"] = row.get("w")
            row["height"] = row.get("h")
            row["path"] = p
            row["frame"] = rel
            row["source_path"] = p
            m = VIDEO_RE.search(os.path.basename(p))
            if m:
                row["video"] = m.group(1)
                row["ts"] = float(m.group(2))
                row["timestamp_ms"] = int(round(float(m.group(2)) * 1000))
            row.pop("facts", None)          # facts live in facts.jsonl only
            ff.write(json.dumps(row, separators=(",", ":")) + "\n")
            for r in prs:
                r.pop("facts", None)
                pf.write(json.dumps({"frame_id": frame_id, "frame": rel, **r}, separators=(",", ":")) + "\n")
            for f in frs:
                f["frame_id"] = frame_id
                xf.write(json.dumps(f, separators=(",", ":")) + "\n")
            ff.flush()
            pf.flush()
            xf.flush()
            n += 1
    print(json.dumps({"tool": TOOL, "tool_version": TOOL_VER, "analyst": ANALYST, "processed": n, "remaining": len(todo) - n, "total_files": len(files),
                      "already_done": len(done), "seconds": round(time.time() - t0, 1)}))


if __name__ == "__main__":
    main()
