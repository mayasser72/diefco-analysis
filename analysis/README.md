# analysis — ناتج تحليل فريمات نداء الحرب

تحليل آلي لكل فريمات مكتبة `diefco-frames` (10,261 فريم) بـ multi-pass: 20 باص كحد أدنى، ووقف عند التشبّع (٣ باصات فاضية ورا بعض)، بلا سقف.

**صفر مرفوض.** كل صف في `frames.jsonl` فيه `sha256` الفريم الأصلي، فأي حد يقدر يتأكد إن المدخلات هي نفسها.

## الملفات

| الملف | سطور | بايت | إيه ده |
|---|---:|---:|---|
| `frames.jsonl` | 10,261 | 8,240,188 | صف لكل فريم: الهاش، phash، المقاس، الفيديو، الوقت، الجيران، عدد الباصات، سبب التوقف، مدة التحليل. |
| `facts.jsonl` | 1,145,900 | 474,537,144 | صف لكل حقيقة: (frame_id, element_id, key, value) مع الوحدة والمستطيل والباص المصدر والدليل. **ده الجرد نفسه.** |
| `passes.jsonl` | 530,229 | 212,627,279 | صف لكل باص لكل فريم: اسم السؤال، عدد الحقائق الجديدة، التعارضات، المدة، المنطقة. |
| `temporal.jsonl` | 415 | 150,751 | علاقات زمنية بين فريمات متجاورة (prev/next) لما يكون فيه وقت معروف. |
| `runs.jsonl` | 66 | 9,041 | سجل كل دفعة تشغيل: الباصات، الزمن، الإصدارات. |
| `rejections.jsonl` | 0 | 0 | فاضي (0 بايت) — مفيش صف اترفض في التحقق. |
| `frame_analysis.sqlite` | — | 620,077,056 | نفس الجداول في SQLite. **مقسّم ٧ أجزاء**، بيتجمع بـ `cat frame_analysis.sqlite.*.part > frame_analysis.sqlite`. |
| `schema_v1.json` / `schema_v2.json` | — | — | تعريف الأعمدة والقيود. digest v1: `abc63aaef333d4d6965c5ac24587399bd4edc55edb340756ab49a89fa42f3f21` |
| `vocabulary_v1.json` | — | — | مفردات المفاتيح والقيم المسموحة. |
| `pass_list.json` | — | — | سلّم الباصات: سؤال واحد لكل باص. |
| `analyse.py` وأخواتها | — | — | السكربتات اللي بتنتج الملفات دي. |
| `STATUS.md` | — | — | حالة الشغل والقرارات والتحذيرات. |

## الأعمدة

**frames**: `frame_id, frame, source_path, sha256, phash, duplicate_of, timestamp_ms, width, height, video, ts, prev, next, passes, new_facts_by_pass, fact_count, facts_total, stop_reason, saturated, complete, status, seconds`

**facts**: `fact_id, frame_id, element_id, key, value, unit, rect, source_pass, status, evidence, method, tool, tool_version, reviewer, conflict_with, region_path`

**passes**: `frame_id, frame, pass, id, name, new_facts, conflicts, analyst, tool, tool_version, params_hash, started_at, duration_ms, status, region_path`

## الملفات الكبيرة مقسّمة

أي ملف فوق 100 ميجا مقسّم أجزاء 90 ميجا. لإعادة التجميع:

```
cat facts.jsonl.*.part > facts.jsonl
cat passes.jsonl.*.part > passes.jsonl
cat frame_analysis.sqlite.*.part > frame_analysis.sqlite
```

التحقق: `sha256sum -c MANIFEST-sha256.tsv` على الأجزاء زي ما هي، أو قارن هاش الملف المجمّع بالموجود في `STATUS.md`.

## إعادة البناء من الريبو العلني

المدخلات: `github.com/mayasser72/diefco-frames` (tag `frames-v1`، 44 جزء). مجلد `reports/frames-manifest.sha256` فيه sha256 لكل فريم مدخل، وبيبتبني من الريبو بأمر واحد.

```
python3 analyse.py --root <frames_root> --out out --budget 100
python3 postpass.py --out out
python3 schema_v1.py --out out
python3 build_db.py --out out
```

## تحذيرات لازم تتبعت مع الأرقام

- **مش byte-identical:** كل صف في `frames.jsonl` فيه `seconds` بزمن التنفيذ الفعلي، فإعادة التشغيل بتطلع نفس المحتوى بهاش مختلف. اللي قابل للتحقق هو أعمدة `sha256` للمدخلات.

- 10,237 فريم وصلوا `novelty_stop`. 24 فريم `no_elements` — مفيش عندهم عناصر (أزرار/أشرطة/نصوص) يتعمّقوا فيها، الـ20 باص اتعملوا برضه. صفر `time_budget` بعد إعادة تشغيل 156 فريم بسقف 60 ث.

- التوقيت في `frames.jsonl` عمود `ts` مش موجود لكل فريم: 2,827 من 10,261 بس عندهم وقت. متستنتجش سرعة أو مدة أنيميشن من فريمات بينها ثواني.

- الفحص الآلي مش بديل عن العين: أي حقيقة في `facts.jsonl` معاها `evidence` و`status`. اللي `unverified` مش قياس.

