#!/usr/bin/env python3
"""Render one frame plus a readable table of its facts, straight from the database."""
import argparse, json, os, sqlite3, textwrap
from PIL import Image, ImageDraw, ImageFont

LAT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
LATB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
ARA = "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf"
ARAB = "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf"
for p in (ARA, ARAB):
    if not os.path.exists(p):
        ARA = ARAB = "/usr/share/fonts/truetype/noto/NotoSansArabic-Condensed.ttf"


def is_arabic(s):
    return any("\u0600" <= c <= "\u06ff" for c in s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--frame-id", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--rows", type=int, default=28)
    a = ap.parse_args()
    con = sqlite3.connect(a.db)
    f = con.execute("SELECT * FROM frames WHERE frame_id=?", (a.frame_id,)).fetchone()
    cols = [d[0] for d in con.execute("SELECT * FROM frames LIMIT 0").description]
    fr = dict(zip(cols, f))
    facts = con.execute("""SELECT key,value,unit,rect,source_pass,element_id FROM facts
                           WHERE frame_id=? ORDER BY element_id IS NULL, element_id, key""",
                        (a.frame_id,)).fetchall()

    groups = [("ELEMENTS", lambda k: k.startswith("el.") or k.startswith("region.")),
              ("TEXT", lambda k: k in ("ocr_words", "ocr_numeric_tokens", "text_lines", "median_text_height")),
              ("NUMBERS", lambda k: k in ("button_count", "bar_count", "text_line_count", "band_count",
                                          "col_count", "dark_frac", "bright_frac", "peak_bin", "hue_count")),
              ("GEOMETRY", lambda k: True)]
    picked, seen_keys = [], set()
    per = max(4, a.rows // 4)
    for name, test in groups:
        n = 0
        for k, v, u, r, sp, eid in facts:
            if test(k) and (k, eid) not in seen_keys and n < per:
                seen_keys.add((k, eid))
                picked.append((name, k, v, u, r, sp, eid))
                n += 1

    W = 2260
    rowH = 32
    headH = 96
    imgH = 560
    H = headH + max(imgH, rowH * (len(picked) + 2)) + 60
    im = Image.new("RGB", (W, H), (18, 20, 24))
    d = ImageDraw.Draw(im)
    f_title = ImageFont.truetype(LATB, 22)
    f_sub = ImageFont.truetype(LAT, 15)
    f_cell = ImageFont.truetype(LAT, 14)
    f_arab = ImageFont.truetype(ARA, 16)

    d.text((24, 18), "frame %s" % fr["frame_id"], font=f_title, fill=(240, 240, 240))
    sub = ("video %s · t=%.1f s · %dx%d · sha256 %s… · %d passes · %d facts · duplicate_of %s"
           % (fr["video"] or "?", fr["ts"] or 0, fr["width"] or 0, fr["height"] or 0,
              (fr["sha256"] or "")[:12], fr["passes"] or 0, fr["facts_total"] or 0,
              fr["duplicate_of"] or "none"))
    d.text((24, 52), sub, font=f_sub, fill=(150, 156, 166))
    d.line([(24, 84), (W - 24, 84)], fill=(60, 64, 72), width=1)

    # left: the frame
    try:
        src = Image.open(fr["source_path"]).convert("RGB")
        tw = 700
        src = src.resize((tw, int(src.height * tw / src.width)), Image.LANCZOS)
        im.paste(src, (24, headH))
        d.rectangle([24, headH, 24 + src.width, headH + src.height], outline=(70, 74, 82))
        d.text((24, headH + src.height + 8), "source frame, unannotated", font=f_sub, fill=(120, 126, 136))
    except Exception as e:
        d.text((24, headH), "frame image unavailable: %s" % e, font=f_sub, fill=(200, 90, 90))

    # right: the facts table
    x0 = 760
    cols_x = [x0, x0 + 320, x0 + 700, x0 + 1180, x0 + 1300]
    y = headH
    d.text((cols_x[0], y), "GROUP", font=f_sub, fill=(120, 200, 160))
    d.text((cols_x[1], y), "KEY", font=f_sub, fill=(120, 200, 160))
    d.text((cols_x[2], y), "VALUE", font=f_sub, fill=(120, 200, 160))
    d.text((cols_x[3], y), "UNIT", font=f_sub, fill=(120, 200, 160))
    d.text((cols_x[4], y), "RECT", font=f_sub, fill=(120, 200, 160))
    y += 26
    d.line([(cols_x[0], y - 4), (W - 24, y - 4)], fill=(60, 64, 72), width=1)
    last = None
    for g, k, v, u, r, sp, eid in picked:
        if isinstance(v, list):
            vs = "[%d items] " % len(v) + json.dumps(v[:2], ensure_ascii=False)
        elif isinstance(v, dict):
            vs = json.dumps(v, ensure_ascii=False)
        else:
            vs = str(v)
        vs = vs.replace("\n", " ")
        if len(vs) > 46:
            vs = vs[:43] + "…"
        d.text((cols_x[0], y), g if g != last else "", font=f_cell, fill=(110, 180, 230))
        last = g
        d.text((cols_x[1], y), k[:30], font=f_cell, fill=(225, 228, 232))
        font = f_arab if is_arabic(vs) else f_cell
        d.text((cols_x[2], y), vs, font=font, fill=(245, 232, 190) if is_arabic(vs) else (200, 205, 212))
        d.text((cols_x[3], y), (u or "")[:10], font=f_cell, fill=(140, 146, 156))
        d.text((cols_x[4], y), (r or "")[:22], font=f_cell, fill=(140, 146, 156))
        y += rowH
    d.text((24, H - 40), "%d of %d facts shown · %d element rows · source %s"
           % (len(picked), len(facts), sum(1 for x in facts if x[5]), os.path.basename(fr["source_path"] or "")),
           font=f_sub, fill=(150, 156, 166))
    im.save(a.out)
    print(json.dumps({"out": a.out, "size": im.size, "rows": len(picked), "facts": len(facts)}))


if __name__ == "__main__":
    main()
