# Batch frame analysis: state and next steps

## Current state (updated 2026-12-19 13:45 EET)
- 4,826 of 10,261 frames analysed (47.0%). Remaining: 5,435.
- 820 distinct content groups (hamming 6) out of 4,826 = 17.0% unique.
- 248,613 passes recorded, mean 51.5 passes per frame. 0 rejections.
- Throughput ~0.76 frames/s on 1 core. Remaining ~120 min of foreground budget chunks.
- Resume command (run from this directory, repeat until remaining hits 0):
  `python3 analyse.py --root /downloads/frames_root --out out --budget 100`
- After the last chunk: `postpass.py --out out`, `schema_v1.py --out out`, `build_db.py --out out`.
- Do NOT push. Muse uploads.

## What this is
Scripted multi-pass analysis of every frame in the `diefco-frames` library, at Mohamed's order:
minimum 20 passes per frame, no ceiling, stop on saturation rather than on a count.

## Where the frames are
All 44 release parts of tag `frames-v1` are downloaded and extracted:
`https://github.com/mayasser72/diefco-frames/releases/expanded_assets/frames-v1`
(44 parts, max index 044, 47 sha256 lines). Extracted to `/downloads/frames_root/`
= 10,261 image files (3,408 PNG under `frames/**`, 6,853 JPG).

## Pipeline
- `pass_list.json` the pass ladder, one question per pass.
- `analyse.py` the analyser. One decode per frame, 20 fixed passes, then recursive region
  deepening until saturation. Resumable: it skips any frame already in `out/frames.jsonl`.
- `out/frames.jsonl`, `out/passes.jsonl`, `out/facts.jsonl` and `out/rejections.jsonl`; the schema is `schema_v1.json`, digest abc63aaef333d4d6965c5ac24587399bd4edc55edb340756ab49a89fa42f3f21.
- After each batch run: `python3 postpass.py --out out` (fills prev, next, duplicate_of) then `python3 schema_v1.py --out out` (validates and writes rejections).
- `out/passes.jsonl` one row per frame per pass: `new_facts` plus the facts that pass wrote.

Run a chunk:
```
python3 analyse.py --root /downloads/frames_root --out out --budget 108
```
Add `--no-ocr` to skip tesseract, which costs about 0.42 s of the 1.64 s per frame.

## Stop rule as implemented
Floor 20 passes. After the ladder, region passes continue while a pass still adds fact
(key, value) pairs that the frame has not recorded. Stop when a pass adds 0, or fewer than
`max(1, 0.25 * mean(new_facts of the previous passes))`, or when the trailing 5 passes average
under 1.0 new fact. Regions below 120 px are not subdivided.

`stopped` values: `saturated`, `regions_exhausted` (no region above the 120 px floor left),
`ceiling_60` (hit the safety ceiling, treat as a defect to revisit).

## The frame set is growing, not fixed
Every run re-checks the release page first and picks up new parts before analysing.
As of 2026-12-19 11:44 EET: **frames_available 10,261** from **44 of 44** parts, 4.0 GB of zips, 3.9 GB extracted. The upload is complete.
Muse's figure is 10,297 frames; the 36-file difference is how the two sides count, not missing data. Update both
numbers at the top of every run:

    frames_available: 10261
    frames_analysed:  <rows in out/frames.jsonl>
frames_incomplete: <rows with complete false>

## Stop rule, current implementation
The rule as given: at least 20 opens per frame, and keep opening until not even a quarter of a new
fact is left. That is a statement about new facts remaining, so the stop is absolute, not relative.

- 20 fixed passes (P00 to P19), then element passes.
- An element is what a builder names: a button, a bar, a label, a panel. Elements are collected from
  the button, bar, text-line and dark-panel detectors, deduplicated by IoU 0.6.
- Each element is described in three deepening phases: phase 1 (kind, aspect, luminance, fill,
  has text), phase 2 (std, edge energy, dominant hue, size), phase 3 (border colour, border
  luminance, contrast against its surround, bright-pixel share).
- Novelty is counted over (key, value) pairs, with values bucketed so two identical elements produce
  identical values. A pass that adds no new pair is an empty pass.
- **Stop after three consecutive empty passes.** That is the novelty stop, `stop_reason: novelty_stop`.
- `complete: true` only for `novelty_stop`. `time_budget`, `pass_cap` and `no_elements` are
  incomplete and are counted separately in the numbers below.
- Safety net only: `--frame-budget` seconds per frame (default 30) and a 400-pass cap. Neither is a
  normal stop.

## Cost measured on the attack folder, 25 full-size frames
- mean 56.0 passes per frame, median 55
- mean 0.78 s per frame, median 0.75, max 1.43
- projection at that rate: 10,261 frames = about 2.6 hours of single-core compute

## Numbers at the end of the first run (2026-12-19)
- 1,367 frames extracted from 10 of 21 parts.
- 73 frames analysed, 6,081 pass rows, 9,793 facts, mean 83.3 passes per frame.
- That run used the old rule (region floor 40 px, ceiling 90). 60 of the 73 are marked
  `ceiling_90` and should be re-analysed once the pipeline is final, by deleting their rows
  from both JSONL files.
- After the fix, frames stop at 20 to 41 passes and 0.1 to 1.6 s each.

## Known gaps
- Arabic OCR is not available: tesseract here has only `eng` and `osd`. Arabic text stays a
  visual read, done by hand from crops, and recorded in `data/ui/*.json`.
- Temporal diff passes (previous and next frame of the same video) are designed but not yet
  written. They need frames ordered by video id and timestamp, which the `video` and `ts`
  fields on each frame row already provide.
- Frames whose source is an upscaled crop will carry `upscale_likely: true`; do not quote fine
  measurements from them as native.

## Deliverable shape
One structure at the end: this JSONL pair, merged with Muse's side, published to GitHub.

## Settled decisions (2026-12-19)
- **No re-extraction.** The user works with the existing 10,261-frame set. Motion work proceeds on it with
  the limits stated: temporal rows only where `dt_ms > 0`, no animation length and no speed from pairs
  whose gap is a second or more.
- **Source frame rates differ per video** (30, 24, 24, 10 and 6 fps across five sources). Re-extracting
  above a source's own rate manufactures frames and produces artefact speeds. Recorded so nobody proposes
  a 30 fps extraction later and believes the numbers.
- **Two sets, never merged:** `stills` answers what is on a screen, `motion` answers how it moves.
  `duplicate_of` is a count and a link, never a filter.
- **Battle duration, one measured sample:** `A3WskmUIth8`, 10.0 s to 365.0 s, **355.0 s**. One sample
  cannot prove the duration is fixed; it is recorded as measured, not as a law.
- **The battle HUD tracks units deployed, not damage.** Objective bar x320-650 y108-135 reads
  «قم بنشر : 1,300/1,010». No aggregate damage or progress indicator exists on the reference.

## Final merge stage (planned, not built)
After both sides finish independently: walk every key present in both analyses, resolve each conflict on
evidence, and emit one merged file in one folder. Report three numbers: conflicts found, conflicts
resolved, and conflicts remaining as unknowns, the last justified one by one. The merged file may contain
unknowns; it may not contain contradictions. `conflict_with` and the per-pass conflict count stay in the
intermediate output so this stage has something to work on.

## Stop-reason audit (2026-12-19 13:56 EET)
`complete` must mean the novelty stop was reached. Counted over the first 5,315 frame rows:
- 5,195 stopped `novelty_stop` (3 consecutive empty passes).
- 111 stopped `time_budget`: the per-frame cap `--frame-budget 2.5` fired before three empty
  passes. These are NOT complete by the agreed definition and must be re-run with a raised cap.
- 9 stopped `no_elements`: no candidate button/bar/label/panel survived filtering, so the
  deepening loop had nothing to walk. The 20-pass floor was still met. Terminal state, but it
  is not a novelty stop and must be reported as `no_elements`, never as complete.
- 0 frames below the 20-pass floor.

### Rework recipe (run once the bulk pass finishes)
```
cd /downloads/frame_library/analyse
cp out/frames.jsonl out/frames.jsonl.bak
python3 - <<'PY'
import json
keep=[]
for line in open('out/frames.jsonl'):
    r=json.loads(line)
    if (r.get('stopped') or r.get('stop')) != 'time_budget':
        keep.append(line)
open('out/frames.jsonl','w').writelines(keep)
print('kept',len(keep))
PY
python3 analyse.py --root /downloads/frames_root --out out --budget 100 --frame-budget 60
# repeat until the rework list is empty, then postpass / schema_v1 / build_db
```

## Bulk pass complete (2026-12-19 15:06 EET)
- 10,261 of 10,261 frames analysed. 10,237 `novelty_stop`, 24 `no_elements`, 0 `time_budget`.
- 1,136,392 facts, 530,229 pass rows, 0 rejections. Unique 2,026 (19.7%) at hamming 6. 677 video groups.
- Rework: the 156 frames that had stopped on the 2.5 s cap were dropped, re-run at `--frame-budget 60`
  (4.1 s/frame), and all reached `novelty_stop`. Backup of the pre-rework file: `out/frames.jsonl.bak`.
- Outputs: `out/frames.jsonl`, `out/frame_analysis.sqlite` (~620 MB), schema v1 digest unchanged.

## Explosion effect: where it comes from (answered 2026-12-19)
The orange explosion on screen is a **particle effect**, not a pre-rendered clip.
- `client.swf` embeds no PNGs (0 PNG signatures, 584 JPEG). The SWF only names the effect art.
- Effect asset names found as strings in the SWF: `effects/explosion.small.v1.png`,
  `explosion.medium.v1.png`, `explosion.large.v1.png`, `explosion.baselarge.v1.png`,
  plus `effects/smoke.png`, `smoke_half.png`, `debris_plane0/2/3.png`, `flak_01.png`,
  `mortar_land_med.png`, `muzzle_flash.png`.
- Driving AS3 identifiers: `ParticlesObject_CLIP`, `ParticleDamageItem_CLIP`, `ParticleScorch1`,
  `Effect_CLIP`, `EffectGroup`, `getParticleResData`, `Smoke.Setup`, `particleSpeed`.
- The textures download live from `https://redwar-cdn.sincetimes.com/100616028/res/20120522/effects/`.
  All four explosion tiers return 200; `explosion_02.png` is 404 at that path.
- Horizontal flipbook strips, each: spark -> orange fireball -> grey smoke fade:
  small 736x15 / 46 frames, medium 1276x27 / 44, large 2695x55 / 49, baselarge 5390x110 / 49.
- Building tier is `effects/explosion.baselarge.v1.png` — INFERRED from the name ("base"+"large")
  and from the on-screen fireball being larger than a unit's. Confirming it needs ABC decompilation.
- No frame in the 10,261 shows a red silhouette on a building. The 49 `building*hit` clips are
  wired into buildingData but were never observed firing on screen.

## Data release (2026-12-19)
- Full analysis outputs are published as GitHub release assets: https://github.com/mayasser72/diefco-analysis/releases/tag/analysis-v1 — `facts.jsonl.gz.part01` + `facts.jsonl.gz.part02` (35,329,498 bytes together; unzip to a 474,537,144-byte `facts.jsonl`, sha256 `55bcd584974e01f23cf1a841b89491d46570609e3dee330af15cdcb584394f47`) and `passes.jsonl.gz.part01` (6,869,287 bytes; unzips to sha256 `899ccf9abc3402063f1d479ea0294b2ea576252556144d714ce568f8652a10c7`).
- `frame_analysis.sqlite` (~620 MB) is **not** uploaded to the repo or the release: it is generated from `facts.jsonl` and `passes.jsonl` with `build_db.py`.
