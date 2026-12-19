#!/usr/bin/env python3
"""Publish schema_v1.json, its canonical digest, and validate the output tables.

Canonical form, stated in the document itself:
  - keys sorted lexicographically at every level
  - no insignificant whitespace: separators are ',' and ':' with nothing else
  - UTF-8, LF line endings, one trailing LF
  - arrays are POSITIONAL and keep their declared order. No array in this schema is a
    set, so no array is sorted. A consumer that re-sorts an array will produce a
    different digest.
The digest is SHA-256 over exactly those bytes.

Usage:
  python3 schema_v1.py --out DIR [--write]
"""
import argparse, hashlib, json, os, sys

SCHEMA = {
    "schema": "diefco-frame-analysis",
    "version": 1,
    "canonical_form": {
        "keys": "sorted lexicographically at every level",
        "whitespace": "none, separators are comma and colon",
        "encoding": "UTF-8",
        "line_endings": "LF",
        "trailing": "one trailing LF after the closing brace",
        "arrays": "positional, declared order preserved, never sorted",
        "digest": "SHA-256 of the bytes described above"
    },
    "tables": {
        "frames": {
            "grain": "one row per frame",
            "key": "frame_id",
            "fields": [
                {"name": "frame_id", "type": "string", "required": True, "note": "sha1 of the relative path, first 16 hex"},
                {"name": "frame", "type": "string", "required": True},
                {"name": "source_path", "type": "string", "required": True},
                {"name": "sha256", "type": "string", "required": True, "constraint": "^[0-9a-f]{64}$"},
                {"name": "phash", "type": "string", "required": True, "constraint": "^[0-9a-f]{16}$"},
                {"name": "duplicate_of", "type": "string|null", "required": True},
                {"name": "timestamp_ms", "type": "integer|null", "required": True},
                {"name": "width", "type": "integer", "required": True, "constraint": ">0"},
                {"name": "height", "type": "integer", "required": True, "constraint": ">0"},
                {"name": "video", "type": "string|null", "required": False},
                {"name": "ts", "type": "number|null", "required": False},
                {"name": "prev", "type": "string|null", "required": True},
                {"name": "next", "type": "string|null", "required": True},
                {"name": "passes", "type": "integer", "required": True, "constraint": ">=20"},
                {"name": "new_facts_by_pass", "type": "array<integer>", "required": True},
                {"name": "fact_count", "type": "integer", "required": True},
                {"name": "facts_total", "type": "integer", "required": True},
                {"name": "stop_reason", "type": "enum", "required": True, "values": ["novelty_stop", "time_budget", "pass_cap", "no_elements", "error"]},
                {"name": "saturated", "type": "boolean", "required": True},
                {"name": "complete", "type": "boolean", "required": True, "constraint": "true only when stop_reason is novelty_stop"},
                {"name": "status", "type": "enum", "required": True, "values": ["ok", "incomplete", "error"]},
                {"name": "seconds", "type": "number", "required": True}
            ]
        },
        "passes": {
            "grain": "one row per frame per pass",
            "key": ["frame_id", "pass"],
            "fields": [
                {"name": "frame_id", "type": "string", "required": True},
                {"name": "frame", "type": "string", "required": True},
                {"name": "pass", "type": "integer", "required": True},
                {"name": "id", "type": "string", "required": True, "constraint": "^P[0-9]{2}\\+?$"},
                {"name": "name", "type": "string", "required": True},
                {"name": "new_facts", "type": "integer", "required": True, "constraint": ">=0"},
                {"name": "conflicts", "type": "integer", "required": True, "constraint": ">=0"},
                {"name": "analyst", "type": "string", "required": True},
                {"name": "tool", "type": "string", "required": True},
                {"name": "tool_version", "type": "string", "required": True},
                {"name": "params_hash", "type": "string", "required": True, "constraint": "^[0-9a-f]{12}$"},
                {"name": "started_at", "type": "string", "required": True, "constraint": "^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}Z$"},
                {"name": "duration_ms", "type": "integer", "required": True, "constraint": ">=0"},
                {"name": "status", "type": "enum", "required": True, "values": ["ok", "skipped", "error"]},
                {"name": "region_path", "type": "string", "required": True}
            ]
        },
        "facts": {
            "grain": "one row per fact",
            "key": "fact_id",
            "fields": [
                {"name": "fact_id", "type": "string", "required": True},
                {"name": "frame_id", "type": "string", "required": True},
                {"name": "element_id", "type": "string|null", "required": True},
                {"name": "key", "type": "string", "required": True, "constraint": "non-empty"},
                {"name": "value", "type": "any", "required": True},
                {"name": "unit", "type": "string", "required": True},
                {"name": "rect", "type": "array<integer>|null", "required": True, "constraint": "4 integers x0,y0,x1,y1"},
                {"name": "source_pass", "type": "string", "required": True},
                {"name": "status", "type": "enum", "required": True, "values": ["measured", "inferred", "unverified", "error"]},
                {"name": "evidence", "type": "string", "required": True, "constraint": "non-empty"},
                {"name": "method", "type": "string", "required": True},
                {"name": "tool", "type": "string", "required": True},
                {"name": "tool_version", "type": "string", "required": True},
                {"name": "reviewer", "type": "string|null", "required": True},
                {"name": "conflict_with", "type": "string|null", "required": True},
                {"name": "region_path", "type": "string", "required": True}
            ]
        }
    },
    "rejections": {
        "table": "rejections.jsonl",
        "fields": ["table", "row_key", "constraint", "field", "offending_value", "row"],
        "rule": "a row that fails a constraint is not written to its table; it is written here with the constraint that rejected it, and the run reports counts by constraint type including zeros"
    }
}


def canonical_bytes(doc):
    return (json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")


def digest(doc):
    return hashlib.sha256(canonical_bytes(doc)).hexdigest()


def check_rows(out):
    import re
    cons = {}
    def reject(table, key, constraint, field, value, row):
        cons.setdefault((table, constraint), 0)
        cons[(table, constraint)] += 1
        rec = {"table": table, "row_key": key, "constraint": constraint, "field": field,
               "offending_value": value, "row": row}
        rej.append(rec)
    rej = []
    ok = 0
    fp = os.path.join(out, "frames.jsonl")
    if os.path.exists(fp):
        for line in open(fp):
            r = json.loads(line)
            k = r.get("frame_id")
            bad = None
            if not isinstance(k, str) or not k:
                bad = ("frame_id_present", "frame_id", k)
            elif not re.match(r"^[0-9a-f]{64}$", r.get("sha256", "") or ""):
                bad = ("sha256_hex64", "sha256", (r.get("sha256") or "")[:16])
            elif not re.match(r"^[0-9a-f]{16}$", r.get("phash", "") or ""):
                bad = ("phash_hex16", "phash", r.get("phash"))
            elif not (isinstance(r.get("passes"), int) and r["passes"] >= 20):
                bad = ("passes_floor_20", "passes", r.get("passes"))
            elif r.get("stop_reason") not in ("novelty_stop", "time_budget", "pass_cap", "no_elements", "error"):
                bad = ("stop_reason_enum", "stop_reason", r.get("stop_reason"))
            elif r.get("status") not in ("ok", "incomplete", "error"):
                bad = ("frame_status_enum", "status", r.get("status"))
            elif r.get("complete") and r.get("stop_reason") != "novelty_stop":
                bad = ("complete_only_on_novelty", "complete", r.get("complete"))
            if bad:
                reject("frames", k, bad[0], bad[1], bad[2], r)
            else:
                ok += 1
    pp = os.path.join(out, "passes.jsonl")
    if os.path.exists(pp):
        for line in open(pp):
            r = json.loads(line)
            k = "%s#%s" % (r.get("frame_id"), r.get("pass"))
            bad = None
            if not re.match(r"^P[0-9]{2}\+?$", r.get("id", "") or ""):
                bad = ("pass_id_format", "id", r.get("id"))
            elif not re.match(r"^[0-9a-f]{12}$", r.get("params_hash", "") or ""):
                bad = ("params_hash_hex12", "params_hash", r.get("params_hash"))
            elif not re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$", r.get("started_at", "") or ""):
                bad = ("started_at_iso", "started_at", r.get("started_at"))
            elif r.get("status") not in ("ok", "skipped", "error"):
                bad = ("pass_status_enum", "status", r.get("status"))
            if bad:
                reject("passes", k, bad[0], bad[1], bad[2], r)
            else:
                ok += 1
    xp = os.path.join(out, "facts.jsonl")
    if os.path.exists(xp):
        for line in open(xp):
            r = json.loads(line)
            k = r.get("fact_id")
            bad = None
            if not isinstance(k, str) or not k:
                bad = ("fact_id_present", "fact_id", k)
            elif not r.get("key"):
                bad = ("fact_key_nonempty", "key", r.get("key"))
            elif r.get("status") not in ("measured", "inferred", "unverified", "error"):
                bad = ("fact_status_enum", "status", r.get("status"))
            elif not r.get("evidence"):
                bad = ("evidence_nonempty", "evidence", "")
            elif r.get("rect") is not None and (not isinstance(r["rect"], list) or len(r["rect"]) != 4):
                bad = ("rect_four_ints", "rect", r.get("rect"))
            if bad:
                reject("facts", k, bad[0], bad[1], bad[2], r)
            else:
                ok += 1
    with open(os.path.join(out, "rejections.jsonl"), "w") as f:
        for rec in rej:
            f.write(json.dumps(rec, separators=(",", ":"), ensure_ascii=False) + "\n")
    return ok, cons


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    d = digest(SCHEMA)
    if a.write:
        here = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(here, "schema_v1.json"), "wb") as f:
            f.write(canonical_bytes(SCHEMA))
        print(json.dumps({"written": os.path.join(here, "schema_v1.json"),
                          "sha256": d, "bytes": len(canonical_bytes(SCHEMA))}))
    else:
        print(json.dumps({"sha256": d}))
    ok, cons = check_rows(a.out)
    total_rej = sum(cons.values())
    print(json.dumps({"rows_accepted": ok, "rejections_total": total_rej,
                      "by_constraint": {("%s/%s" % k): v for k, v in sorted(cons.items())}}))


if __name__ == "__main__":
    main()
