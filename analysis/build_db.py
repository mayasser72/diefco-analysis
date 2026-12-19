#!/usr/bin/env python3
"""Build the queryable SQLite database from the JSONL tables.

One source of truth: the JSONL files. This script is the only writer of the
database, and the database is disposable. A schema change is a rebuild:

    python3 build_db.py --out out --db frame_analysis.sqlite

Tables: frames, passes, facts, temporal, runs, rejections.
Indexes on the keys that get queried.
FTS5 over fact values and evidence.
Views for the questions that will actually be asked.
"""
import argparse, json, os, sqlite3, time

DDL = """
PRAGMA journal_mode=WAL;
DROP TABLE IF EXISTS frames;
CREATE TABLE frames(
  frame_id TEXT PRIMARY KEY, frame TEXT, source_path TEXT, sha256 TEXT, phash TEXT,
  duplicate_of TEXT, timestamp_ms INTEGER, width INTEGER, height INTEGER,
  video TEXT, ts REAL, prev TEXT, nxt TEXT, passes INTEGER, fact_count INTEGER,
  facts_total INTEGER, stop_reason TEXT, saturated INTEGER, complete INTEGER,
  status TEXT, seconds REAL
);
DROP TABLE IF EXISTS passes;
CREATE TABLE passes(
  frame_id TEXT, pass INTEGER, id TEXT, name TEXT, new_facts INTEGER, conflicts INTEGER,
  analyst TEXT, tool TEXT, tool_version TEXT, params_hash TEXT, started_at TEXT,
  duration_ms INTEGER, status TEXT, region_path TEXT
);
DROP TABLE IF EXISTS facts;
CREATE TABLE facts(
  fact_id TEXT PRIMARY KEY, frame_id TEXT, element_id TEXT, key TEXT, value TEXT,
  value_num REAL, unit TEXT, rect TEXT, source_pass TEXT, status TEXT, evidence TEXT,
  method TEXT, tool TEXT, tool_version TEXT, reviewer TEXT, conflict_with TEXT,
  region_path TEXT
);
DROP TABLE IF EXISTS temporal;
CREATE TABLE temporal(
  frame_id TEXT, prev_frame_id TEXT, video TEXT, ts_ms INTEGER, dt_ms INTEGER,
  changed_frac REAL, changed_bbox TEXT, moves TEXT, numbers_changed TEXT,
  numbers_appeared TEXT, numbers_disappeared TEXT
);
DROP TABLE IF EXISTS runs;
CREATE TABLE runs(
  run_id TEXT, video TEXT, start_ts_ms INTEGER, end_ts_ms INTEGER, frames INTEGER,
  duration_ms INTEGER, mean_changed_frac REAL, max_speed_px_s REAL
);
DROP TABLE IF EXISTS rejections;
CREATE TABLE rejections(
  tbl TEXT, row_key TEXT, constraint_name TEXT, field TEXT, offending_value TEXT, row TEXT
);
"""

INDEXES = """
CREATE INDEX IF NOT EXISTS i_facts_key ON facts(key);
CREATE INDEX IF NOT EXISTS i_facts_keyval ON facts(key, value);
CREATE INDEX IF NOT EXISTS i_facts_frame ON facts(frame_id);
CREATE INDEX IF NOT EXISTS i_facts_elem ON facts(element_id);
CREATE INDEX IF NOT EXISTS i_facts_pass ON facts(source_pass);
CREATE INDEX IF NOT EXISTS i_frames_video ON frames(video, ts);
CREATE INDEX IF NOT EXISTS i_frames_phash ON frames(phash);
CREATE INDEX IF NOT EXISTS i_passes_frame ON passes(frame_id);
CREATE INDEX IF NOT EXISTS i_temporal_elem ON temporal(frame_id);
CREATE INDEX IF NOT EXISTS i_temporal_video ON temporal(video, ts_ms);
CREATE INDEX IF NOT EXISTS i_runs_start ON runs(start_ts_ms);
CREATE VIRTUAL TABLE IF NOT EXISTS facts_fts USING fts5(
  value, evidence, key, content='facts', content_rowid='rowid'
);
"""

VIEWS = """
DROP VIEW IF EXISTS v_elements;
CREATE VIEW v_elements AS
SELECT element_id, frame_id,
       MAX(CASE WHEN key='el.kind' THEN value END) AS kind,
       MAX(CASE WHEN key='region.rect' THEN value END) AS rect,
       MAX(CASE WHEN key='el.lum' THEN value END) AS lum,
       MAX(CASE WHEN key='el.fill' THEN value END) AS fill,
       COUNT(*) AS fact_count
FROM facts WHERE element_id IS NOT NULL GROUP BY element_id, frame_id;

DROP VIEW IF EXISTS v_texts;
CREATE VIEW v_texts AS
SELECT frame_id, source_pass, value AS text, rect, status
FROM facts WHERE key='ocr_words' OR key='text_lines';

DROP VIEW IF EXISTS v_numerics;
CREATE VIEW v_numerics AS
SELECT key, value, COUNT(*) AS n, COUNT(DISTINCT frame_id) AS frames
FROM facts WHERE key IN ('ocr_numeric_tokens','peak_bin','bar_count','button_count',
                         'text_line_count','band_count','col_count','dark_frac')
GROUP BY key, value;

DROP VIEW IF EXISTS v_screens;
CREATE VIEW v_screens AS
SELECT f.frame_id, f.video, f.ts, f.width, f.height, f.passes, f.facts_total,
       f.stop_reason, f.duplicate_of,
       (SELECT value FROM facts WHERE frame_id=f.frame_id AND key='button_count') AS buttons,
       (SELECT value FROM facts WHERE frame_id=f.frame_id AND key='text_line_count') AS text_lines,
       (SELECT value FROM facts WHERE frame_id=f.frame_id AND key='bar_count') AS bars
FROM frames f;

DROP VIEW IF EXISTS v_motion;
CREATE VIEW v_motion AS
SELECT r.run_id, r.video, r.start_ts_ms, r.end_ts_ms, r.frames, r.duration_ms,
       r.mean_changed_frac, r.max_speed_px_s
FROM runs r;
"""


def rows(path):
    if not os.path.exists(path):
        return
    for line in open(path):
        line = line.strip()
        if line:
            yield json.loads(line)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--db", default=None)
    a = ap.parse_args()
    db = a.db or os.path.join(a.out, "frame_analysis.sqlite")
    if os.path.exists(db):
        os.remove(db)
    con = sqlite3.connect(db)
    con.executescript(DDL)
    t0 = time.time()
    counts = {}
    cur = con.cursor()
    for r in rows(os.path.join(a.out, "frames.jsonl")):
        cur.execute("INSERT OR REPLACE INTO frames VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (r.get("frame_id"), r.get("frame"), r.get("source_path"), r.get("sha256"),
                     r.get("phash"), r.get("duplicate_of"), r.get("timestamp_ms"), r.get("width"),
                     r.get("height"), r.get("video"), r.get("ts"), r.get("prev"), r.get("next"),
                     r.get("passes"), r.get("fact_count"), r.get("facts_total"), r.get("stop_reason"),
                     int(bool(r.get("saturated"))), int(bool(r.get("complete"))), r.get("status"),
                     r.get("seconds")))
    for r in rows(os.path.join(a.out, "passes.jsonl")):
        cur.execute("INSERT INTO passes VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (r.get("frame_id"), r.get("pass"), r.get("id"), r.get("name"),
                     r.get("new_facts"), r.get("conflicts"), r.get("analyst"), r.get("tool"),
                     r.get("tool_version"), r.get("params_hash"), r.get("started_at"),
                     r.get("duration_ms"), r.get("status"), r.get("region_path")))
    for r in rows(os.path.join(a.out, "facts.jsonl")):
        v = r.get("value")
        num = None
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            num = float(v)
        cur.execute("INSERT OR REPLACE INTO facts VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (r.get("fact_id"), r.get("frame_id"), r.get("element_id"), r.get("key"),
                     json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v,
                     num, r.get("unit"),
                     json.dumps(r.get("rect")) if r.get("rect") is not None else None,
                     r.get("source_pass"), r.get("status"), r.get("evidence"), r.get("method"),
                     r.get("tool"), r.get("tool_version"), r.get("reviewer"),
                     r.get("conflict_with"), r.get("region_path")))
    for r in rows(os.path.join(a.out, "temporal.jsonl")):
        cur.execute("INSERT INTO temporal VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    (r.get("frame_id"), r.get("prev_frame_id"), r.get("video"), r.get("ts_ms"),
                     r.get("dt_ms"), r.get("changed_frac"),
                     json.dumps(r.get("changed_bbox")), json.dumps(r.get("moves")),
                     json.dumps(r.get("numbers_changed")), json.dumps(r.get("numbers_appeared")),
                     json.dumps(r.get("numbers_disappeared"))))
    n = 0
    for i, r in enumerate(rows(os.path.join(a.out, "runs.jsonl"))):
        cur.execute("INSERT INTO runs VALUES(?,?,?,?,?,?,?,?)",
                    ("run%d" % i, r.get("video"), r.get("start_ts_ms"), r.get("end_ts_ms"),
                     r.get("frames"), r.get("duration_ms"), r.get("mean_changed_frac"),
                     r.get("max_speed")))
        n += 1
    counts["runs"] = n
    n = 0
    for r in rows(os.path.join(a.out, "rejections.jsonl")):
        cur.execute("INSERT INTO rejections VALUES(?,?,?,?,?,?)",
                    (r.get("table"), r.get("row_key"), r.get("constraint"), r.get("field"),
                     str(r.get("offending_value")), json.dumps(r.get("row"))[:4000]))
        n += 1
    counts["rejections"] = n
    con.commit()
    for _t in ("frames", "passes", "facts", "temporal", "runs", "rejections"):
        counts[_t] = con.execute("SELECT COUNT(*) FROM %s" % _t).fetchone()[0]
    con.executescript(INDEXES)
    con.executescript(VIEWS)
    con.execute("INSERT INTO facts_fts(facts_fts) VALUES('rebuild')")
    con.commit()
    con.execute("ANALYZE")
    con.commit()
    con.close()
    print(json.dumps({"db": db, "bytes": os.path.getsize(db), "counts": counts,
                      "seconds": round(time.time() - t0, 1)}))


if __name__ == "__main__":
    main()
