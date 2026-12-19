# Frame Library — نداء الحرب (RedWar) original, Facebook 2012–2013

Built 2026-12-19 by the animation/clip-audit task agent, at Mohamed's order: stop answering one-off frame
questions, keep one index instead.

**The rule that makes this library worth anything:** a number is usable only if the crop that proves it sits in
the same state folder. Rows marked **UNVERIFIED** have no crop behind them — they are written-down guesses from
older spec files, and quoting them as measured is how the «قم بتدمير» and «9→6» errors got into the group.

Layout: `<state>/frames/` = native screenshots. `<state>/crops/` = the zoomed evidence behind each number.
Every frame filename carries `videoId_timestamp_resolution` so it can be re-extracted.

Where these files live: this folder is the measurement cache. The canonical public copy is being uploaded by Muse to
the `diefco-frames` repo, folder by folder, starting with `ui/`. When a state's frames land there, the numbers in this
index stay the reference and the paths move — so cite the state name and the video/timestamp, not just the path.

## The machine-readable set (`data/ui/`)

This file is the human-facing short version. The machine-facing version is one JSON per frame at
`data/ui/<frame>.json`: 123 files, same filename convention as the frames
(`attack-deploy-pO1WKBHbIBk-47s.json`). Bundled for the builder as `diefco-ui-frames-json.zip`
(123 entries, 0.25 MB), to be committed under `docs/frames/` on the game repo.

Each file carries `frame`, `path`, `resolution`, `harvested_by`, `geometry` (dark-panel regions,
saturated colour blocks, separator rows and columns), `palette` (12 colours), `cells_8x5`,
`elements[]`, `texts[]`, `unknowns[]`, `passes[]`.

`elements[]` and `texts[]` entries carry `rect` = [x1,y1,x2,y2] in the frame's own pixel space and a
`confidence` of `measured`, `inferred` or `unverified`. `passes[]` records which visual pass touched
the frame and what it added. A frame with an empty `passes[]` has had the structural pass only: its
geometry is real measurement, its `elements` are absent rather than zero.

Regenerate structure with `python3 tools/harvest.py <png>`. Merge a visual pass with
`python3 tools/merge.py data/ui/<frame>.json <patch>`; a patch with `"supersede": true` replaces
earlier texts with the same string instead of adding a duplicate.

### Visual pass log

| Pass | Order taken | Frames covered | What the pass added |
|---|---|---|---|
| structural | all | 123 of 123 `ui` frames | dark-panel regions, colour blocks, separator rows and columns, palette, 8x5 cell grid. No text, no meaning |
| visual-1 | attack, then result windows, then shop, then base HUD | 10 | first full element and text inventory for those 10 |
| visual-2 | victory window, base HUD (2 frames) | 3 | pixel-scan re-measure of the victory window and the pride bar; the two remaining base HUD frames, which resolve the six left-column labels |
| visual-2 | victory window | 1 | re-measured every rect from a pixel scan (pass 1 rects were 10 to 20 px narrow) and found the pride bar |

---

## Status of the seven states

| # | State | Best frame in library | Native res | 1280x720 source? | Numbers I measured | Crops | Open unknowns |
|---|---|---|---|---|---|---|---|
| 01 | Attack deploy HUD (شاشة النشر) | `pO1WKBHbIBk_47s` | 1280x720 | yes | 9 | 23 | 6 |
| 02 | Attack battle HUD (HUD المعركة) | `attack-formation-MlUPZrKSN9E-123.5s` + `pO1WKBHbIBk_50s/56s` | 1276x720 / 1280x720 | yes | 8 | 8 | 4 |
| 03 | Battle result window (نافذة النتيجة) | defeat: `battle-end-zw9vrULTQNI-111.5s` (1280x720) · victory: `A3WskmUIth8_365s` (900x720) | mixed | **defeat yes, victory no** | 14 | 4 | 3 |
| 04 | Spy satellite + target list (قمر التجسس / قائمة الأهداف) | `pO1WKBHbIBk_30s/36s` | 1280x720 | yes | 15 | 3 | 5 |
| 05 | Camp / barracks panel (المعسكر) | `S1H_wRb2pZU_16s` | 1280x847 crop of a **480p** video | **no** — the `ui` set has no camp frame above 480p either | 0 | 0 | 5 |
| 06 | Shop (المتجر) | `2lAdXOf7Ap4_19.37s/24s` | 1280x720 | yes | 8 | 4 | 4 |
| 07 | Base HUD (شاشة القاعدة) | `pO1WKBHbIBk_22s` · `zA_cGaxirAU_12s` | 1280x720 | yes | 26 | 8 | 2 |
| 08 | Academy stars (الأكاديمية) | `kudx-KUdxNTXJ34w-382s-native` | 1278x720 | yes | 0 (re-measure pending) | 0 | star counts UNVERIFIED |
| 09 | Animation sequences (متتابعات) | `burn-MlUPZrKSN9E-143s-*` | 1276x720 / 900x720 | yes | n/a — clip frames | 0 | clip timing not re-measured |

01, 02, 04 and 07 have a true 1280x720 source. 03 now has one for the **defeat** variant only (1280x720) and
stays at 900x720 for the victory variant. 05 has nothing above 480p anywhere found, including the `ui` set, so
"measure it on 1280x720" is impossible for 05 and any number for it carries a resolution caveat.

---

## 01 — Attack deploy HUD (شاشة النشر)

**Frames**
| file | video | t | res |
|---|---|---|---|
| `frames/pO1WKBHbIBk_47s_1280x720.jpg` | pO1WKBHbIBk | 47s | 1280x720 |
| `frames/pO1WKBHbIBk_47s_1280x720_alt.jpg` | pO1WKBHbIBk | 47s | 1280x720 (second capture, same frame) |
| `frames/attack-deploy-pO1WKBHbIBk-47s.png` | pO1WKBHbIBk | 47s | 1280x720 **native PNG from the `ui` set — prefer this one** |
| `frames/attack-targets-pO1WKBHbIBk-32s.png` | pO1WKBHbIBk | 32s | 1280x720 (from the `ui` set, pre-deploy target view) |
| `frames/pO1WKBHbIBk_40s_1280x720.jpg` | pO1WKBHbIBk | 40s | 1280x720 — **no deploy ellipse on this one** |

**Measured on the 47s frame (all rects are pixels on 1280x720)**

| Element | Rect | Colour | Text on screen | Proof crop | Status |
|---|---|---|---|---|---|
| Enemy card | x28–262, y6–95 | metal frame | «Ana Ahmed» · «مستوى 31» · a short word between the crossed-swords badge and the name | `crops/hud_top.png`, `crops/label_card.png`, `crops/enemy_card_word_10x_47s.png` | rect + name + level measured; **the short word is UNVERIFIED** (see unknowns) |
| Counter panel (hourglass + jerry-can) | x279–427, y6–82 | dark panel | both counters read «0»; no labels at all | `crops/hud_top.png` | measured |
| Timer panel | x441–651, y13–86 | dark panel | «04دقيقة53ثانية» · button «تبديل» · advisor portrait at right | `crops/hud_top.png`, `crops/timer_zoom.png`, `crops/timer_seq.png` | measured |
| Objective bar | x316–571, y112–135 | fill RGB(194,179,0) ≈ #C2B300; border RGB(156,107,30) | «قم بنشر :» then «1,300» then «1,000» in screen order (left to right) | `crops/bar_zoom.png`, `crops/bar_br.png`, `crops/label_card.png` | rect + colours measured; **which number is current is UNVERIFIED** |
| Deploy card column | 4 cards, x27–106; y 128–188, 189–247, 248–307, 308–366 | metal frames | only card 3 carries a strip: «(4+)» then «0» | `crops/left_ruler.png`, `crops/card3_zoom.png` | measured |
| Bottom-right buttons | «إنهاء» x1103–1162, y652–713 (orange flag) · «هجوم» x1179–1238, y647–713 (crossed swords, grey) | — | «إنهاء» · «هجوم» | `crops/br_ruler.png`, `crops/btn_seq.png`, `crops/btn_count.png`, `crops/btn_late.png` | measured |
| System icon buttons | x1153–1238, y2–61 (3 columns × 2 rows) | orange/grey | none | `crops/hud_top.png` | measured |
| Numbered group buttons | x1150–1245, y110–480 (five buttons, 1–5) | metal | «1»…«5» | `crops/hud_left_right.png` | measured |
| Deploy ellipse (valid placement) | centre (697,464); semi-axes 177 × 90; stroke 2px | stroke RGB(181,210,239); white fill ≈10% | none | `crops/ellipse_fit_47s_pO1WKBHbIBk.png` | measured |

**Sequence facts (frame-stepped, not sampled once a second)**
- The «إنهاء» counter counts down 9 → 1 between 49.4s and 55.8s, then disappears at 55.867s and never returns.
- It passes through every value: 9 until 49.367 · 8 at 49.400–49.500 · 7 at 49.533–49.700 · 6 at 49.733–50.767 · 5 at 50.800 onward, then 4, 3, 2, 1. `crops/countdown_frames.png` holds the eight distinct states with their timestamps.
- Early transitions are not a clean 1 Hz clock: 9→8 at 49.400, 8→7 at 49.533 (133 ms apart), 7→6 at 49.733, 6→5 at 50.800.
- Nothing else on the HUD changes when the counter reaches zero. «هجوم» never lights up in any of 39 samples.
- No «ابدأ المعركة» button exists anywhere on this frame or on the 40s/50s/56s frames.

**Unknowns (do not guess these)**
1. **What the 9→1 counter means.** Nothing visible fires when it expires.
2. **What «إنهاء» does.** Its icon is live (orange flag) the whole time.
3. **The maximum deploy count.** Only one card shows a strip, «(4+)» + «0», and what the two numbers count is open.
4. **The short word on the enemy card.** 8 px tall, JPEG-compressed. At 10× (`crops/enemy_card_word_10x_47s.png`) it is three glyph clusters with a mark above and a descender — consistent with «خصم», inconsistent with «العدو» (too narrow for five letters), but not readable as letters. pO1WKBHbIBk is hd720 only; there is no 1080p stream.
5. **Deploy ring spacing.** Not measured — no frame shows two deploy rings at once on this HUD.
6. **Which objective-bar number is current.** Screen order is «1,300» then «1,000»; the format in the spec files is «الحالي / الحد» but the pixels alone do not settle which is which.

---

## 02 — Attack battle HUD (HUD المعركة)

**Frames**
| file | video | t | res |
|---|---|---|---|
| `frames/pO1WKBHbIBk_50s_1280x720.jpg` | pO1WKBHbIBk | 50s | 1280x720 |
| `frames/pO1WKBHbIBk_56s_1280x720.jpg` | pO1WKBHbIBk | 56s | 1280x720 |
| `frames/A3WskmUIth8_10s_900x720.jpg` | A3WskmUIth8 | 10s | 900x720 (battle start, orange-era HUD) |
| `frames/A3WskmUIth8_8s_900x720.jpg` | A3WskmUIth8 | 8s | 900x720 (battle loading) |
| `frames/guFFwZYZ-Wc_24s_900x720.jpg` | guFFwZYZ-Wc | 24s | 900x720 |
| `frames/attack-formation-MlUPZrKSN9E-123.5s.png` | MlUPZrKSN9E | 123.5s | 1276x720 (from the `ui` set) |
| `frames/attack-field-units-pO1WKBHbIBk-172s.png` | pO1WKBHbIBk | 172s | 1280x720 (from the `ui` set) |
| `frames/attack-field-pO1WKBHbIBk-117s.png` | pO1WKBHbIBk | 117s | 1280x720 (from the `ui` set) |
| `frames/attack-field-zoomout-MlUPZrKSN9E-87s.png` | MlUPZrKSN9E | 87s | 1276x720 (from the `ui` set) |
| `frames/range-circle-MlUPZrKSN9E-77s.png` | MlUPZrKSN9E | 77s | 1276x720 (from the `ui` set) |
| `frames/range-indicator-MlUPZrKSN9E-32s.png` | MlUPZrKSN9E | 32s | 1276x720 (from the `ui` set) |
| `frames/range-indicator-zA_cGaxirAU-112s.png` | zA_cGaxirAU | 112s | 1280x720 (from the `ui` set) |
| `frames/troops-green-rings-4HgNPxPprqU-48s.png` | 4HgNPxPprqU | 48s | 640x480 (from the `ui` set) |

**Measured**
| Fact | Number | Proof crop | Status |
|---|---|---|---|
| Battle already running at 47s — the fight starts before the counter expires | motion at 47–49s and 51–57s | `crops/world_seq.png`, `crops/unit_move.png` | measured |
| Walking unit speed | ≈30–40 px/s on the 1280x720 frame | `crops/unit_move.png` | measured |
| Camera | static inside each shot; cuts at 45–46, 46–47, 49–50, 50–51, 57–58s | `crops/world_seq.png` | measured |
| Friendly health bars | pixel count flat 4,172 → 4,208 across 51–57s → no damage taken in that window | `crops/world_seq.png` | measured |
| Green ring marker (per deployed unit) | **thin lemon-green ellipse, ~1.5–2 px stroke**, colour mean RGB(124,163,51) at 123.5s / RGB(145,205,110) at 56s; semi-axes scale with camera zoom — three samples below | `crops/ring_form_123s_4x.png`, `crops/ring_cluster_172s_3x.png`, `crops/ring_56s_4x.png` | measured (stroke corrected — my earlier "6–7 px with glow" was wrong) |
| Ring sample A — wide zoom | `attack-formation-MlUPZrKSN9E-123.5s` (1276x720): bbox x809–889, y96–142 → 81 × 47 px (semi-axes ≈ 40 × 23), aspect ≈ 1.7 : 1 | `crops/ring_form_123s_4x.png` | measured |
| Ring sample B — wide zoom, packed cluster | `attack-field-units-pO1WKBHbIBk-172s` (1280x720): overlapping rings around a cluster centred ≈ (692,333); rings ≈ 78–84 px wide, heavy overlap — spacing is player-driven, not a constant | `crops/ring_cluster_172s_3x.png` | measured (per-ring count UNVERIFIED — the rings intersect) |
| Ring sample C — close zoom | `pO1WKBHbIBk_56s` (1280x720): left ring ≈ x815–907, y549–612 → 92 × 63 px (semi-axes ≈ 46 × 31) | `crops/ring_56s_4x.png` | measured |
| Deploy zone (pale blue ellipse) | present at 47s only; absent at 40s, 50s and 56s | `crops/ellipse_fit_47s_pO1WKBHbIBk.png` | measured |

**Unknowns**
1. **Ring spacing** between two deployed units — the 56s frame has two rings but the distance is a function of where the player dropped them, not a rule.
2. Whether the green ring marks selection or destination.
3. Whether rings are per-unit ground markers or follow the unit's body.
4. Air-unit altitude indication (none observed).
5. Maximum simultaneous rings.

---

## 03 — Battle result window (نافذة نتيجة الهجوم)

**Frames**
| file | video | t | res |
|---|---|---|---|
| `frames/A3WskmUIth8_365s_900x720.jpg` | A3WskmUIth8 | 365s | 900x720 (victory) |
| `frames/A3WskmUIth8_370s_900x720.jpg` | A3WskmUIth8 | 370s | 900x720 (buttons) |

**Measured on the 365s frame (rects are pixels on 900x720, ±3 px)**

| Element | Rect | Text on screen (verbatim) | Proof crop | Status |
|---|---|---|---|---|
| Window | x300–600, y185–500 | title bar along the top edge | `crops/ruler_grid_365s.png` | measured |
| Advisor portrait | x310–355, y365–470 (full height of the lower window) | — | `crops/result_loot_and_buttons_3x.png` | measured |
| Victory line 1 | right-aligned, y≈285–297 | «تم تدمير قاعدة العدو !» | `crops/result_loot_and_buttons_3x.png` | measured |
| Victory line 2 | right-aligned, y≈300–312 | «أحسنت أيها القائد، لقد دمرت قاعدة العدو.» | `crops/result_loot_and_buttons_3x.png` | measured |
| Loot header | right-aligned, y≈345–357 | «غنائم الموارد :» | `crops/result_loot_and_buttons_3x.png` | measured |
| Loot values | y≈355–372 | iron 386,186 · oil 232,302 | `crops/result_loot_and_buttons_3x.png` | measured |
| Pride row | y≈378–392 | «احصل على الفخر» + star icon + value «61» | `crops/result_loot_and_buttons_3x.png` | measured |
| Button 1 (left) | x394–494, y455–477 | «تظاهر» | `crops/result_loot_and_buttons_3x.png` | measured |
| Button 2 (right) | x500–597, y455–477 | «العودة للرئيسية» | `crops/result_loot_and_buttons_3x.png` | measured |

**Resolved:** the second button reads «تظاهر» — the older spec files carried it as an unresolved «تظاهر؟». It is
now read off a crop, not inferred. The window's numbers (386,186 / 232,302 / 61) are that frame's values, not a
rule.

**Unknowns**
1. The loot formula (how the HUD counters become these two numbers).
2. What the pride value 61 buys.
3. The exact victory condition.
4. Whether a defeat window uses the same geometry (the only defeat frames are 670x480).
Also: for the **victory** window there is still no 1280x720 source — A3WskmUIth8 is a 900x720 upload.
For the **defeat** window there is one: `battle-end-zw9vrULTQNI-111.5s.png` (see 03b below).

**Correction to my own earlier note.** I previously called that archive entry "wrong". It is half wrong. The frame
*file* is real and does show the defeat window at 1280x720. What does not reproduce is the timestamp: seeking that
video to 20s / 60s / 100s / 111.5s / 140s never showed this window (2026-12-19). So the frame is usable, the
timestamp in the filename is not a citation. Cite it as "defeat window, ui set" and do not cite the second.

---

### 03b — Defeat variant (NEW, native 1280x720)

Source: `frames/battle-end-zw9vrULTQNI-111.5s.png`, from the `ui` set. This is the **defeat** window and it is a different layout from the 900x720 victory window above: wide, portrait left, one button.

| Element | Rect | Text on screen (verbatim) | Proof crop | Status |
|---|---|---|---|---|
| Window | right edge x≈880 (outer metal frame to x≈888), bottom y≈515 (outer to ≈522); **left and top clipped by the frame**, so full width/height UNVERIFIED | metal frame, dark blue-grey inner panel | `crops/defeat_window_ruler.png` | partially measured |
| Title | right-aligned, ends x≈866, band y≈48–80 | «انتهى الهجوم» | `crops/defeat_text_3x.png` | measured |
| Body line | right-aligned, ends x≈866, band y≈88–118 | «لقد فشلت في تدمير قاعدة العدو، سيتم تنظيم القوات من جديد...» | `crops/defeat_text_3x.png` | measured |
| Advisor portrait | x≈40–290, y≈120–500 | — | `crops/defeat_window_ruler.png` | measured |
| Single button | x≈578–840, y≈396–438 (h 42) | «العودة للرئيسية» | `crops/defeat_window_ruler.png` | measured |
| No loot, no pride row, no «تظاهر» | — | defeat shows none of them | `crops/defeat_window_ruler.png` | measured |

The victory window (900x720) is ≈300 px wide with two buttons; this defeat window is ≥880 px wide with one. Whether that is a victory/defeat design difference or two different capture zooms is **UNVERIFIED** — the defeat frame is clipped, so its full width cannot be settled from this file.

## 04 — Spy satellite + target list (قمر التجسس / قائمة الأهداف)

**Frames**
| file | video | t | res |
|---|---|---|---|
| `frames/pO1WKBHbIBk_30s_1280x720.jpg` | pO1WKBHbIBk | 30s | 1280x720 (panel opening) |
| `frames/pO1WKBHbIBk_36s_1280x720.jpg` | pO1WKBHbIBk | 36s | 1280x720 (target list with rows) |
| `frames/QMEvVDQvKE8_20s_640x480_teal.jpg` | QMEvVDQvKE8 | 20s | 640x480 (teal 2012 version, different skin) |
| `frames/QMEvVDQvKE8_26s_640x480_teal.jpg` | QMEvVDQvKE8 | 26s | 640x480 (teal scout) |

**Measured on the 36s frame**

| Element | Rect | Colour | Text on screen | Proof crop | Status |
|---|---|---|---|---|---|
| Header band | y237–256 | dark | — | `crops/hud_top_ruler.png` | measured |
| Header label «مستوى» | x354–384, y245–254 | green, brightest RGB(65,144,123) = #41907B | «مستوى» | `crops/hud_top_ruler.png` | measured |
| Header label «اسم» | x542–556, y244–254 | green | «اسم» | `crops/hud_top_ruler.png` | measured |
| Header label «فهرس المعارك» | x580–640, y242–255 | green | «فهرس المعارك» — present only on the 31s frame, absent at 36s | `crops/hud_top_ruler.png` | measured |
| Header label «علاقات» | x728–759, y241–252 | green | «علاقات» | `crops/hud_top_ruler.png` | measured |
| Column separators | 1px orange lines at x=332, 391, 643, 767, 1047 | orange | — | `crops/hud_top_ruler.png` | measured |
| Avatar cell | x241–325 | grey silhouette on light blue | — | `crops/zoom_row.png`, `crops/zb2.png` | measured |
| Level badge | x330–390, y268–300 | dark shield, white numerals | «31» | `crops/zoom_row.png` | measured |
| Player name | x380–513, y265–285 | white bold | «Ana Ahmed» | `crops/zoom_row.png` | measured |
| Second line under the name | x380–513, y288–303 | white, smaller | «رقم المستخدم 6198015» | `crops/zoom_row.png` | measured |
| «مجهول» cell | x741–769, y278–289 | white | «مجهول» | `crops/zoom_row.png` | measured |
| Row button | x840–1012, y274–305; 172×31; radius ≈6; 2px bevel top RGB(213,180,151) / bottom RGB(160,124,88); gradient #C4822C→#89550C; label RGB(54,34,0) at x887–945 y287–297 | orange | «استكشاف / هجوم» | `crops/zb3.png`, `crops/zoom_row.png` | measured |

Alignment note (measured, not assumed): the header labels are right-aligned inside their columns while the row
text is left-aligned, so the name block does not sit under «اسم» and «مجهول» sits under «علاقات».

**Unknowns**
1. What the «فهرس المعارك» column holds (it has a header but no visible cell content on these frames).
2. Whether «مجهول» is a fixed placeholder for hidden relations or a state.
3. What the player number (6198015) is used for in-game.
4. Row height and rows-per-page — only two rows are visible on the 36s frame.
5. Whether the teal 2012 skin uses the same geometry (its frames are 640x480).

---

## 05 — Camp / barracks panel (المعسكر)

**Frames**
| file | video | t | res |
|---|---|---|---|
| `frames/S1H_wRb2pZU_16s_crop1280x847.png` | S1H_wRb2pZU | 16s | 1280x847 **upscaled crop** from a 480p video — soft, not native |
| `frames/unit-cards-closeup_1280x847.png` | (repo crop) | — | 1280x847 upscale |
| `frames/8x9mI87dupM_163s_640x480.jpg` | 8x9mI87dupM | 163s | 640x480 (unit grid, 8 stars) |
| `frames/8x9mI87dupM_174s_640x480.jpg` | 8x9mI87dupM | 174s | 640x480 (unit card selected) |
| `frames/gfMGvzoazU_72s_640x480.jpg` | _gfMGvzoazU | 72s | 640x480 (unit upgrade popup) |

**Measured: nothing yet. No 1280x720 source found.** The clearest frame of this panel comes from S1H_wRb2pZU,
which is a 480p upload, so every number for this state is soft by construction. Spec-file numbers (title
«المعسكر», 3×4 grid, unit «لواء النار», 8 stars, سرعة 1.5 / حياة 480 / مدى 110 / ضرر 733, cost 650 gold +
2,000 oil, capacity 300/640) are **UNVERIFIED** here.

**Unknowns**
1. Names of the infantry units other than «لواء النار».
2. The training time (two cells unreadable).
3. Grid 3×4 vs 4×3 — the spec files disagree with each other.
4. Whether a barracks panel and a camp panel are two different screens in the original (this folder treats «المعسكر» as one).
5. Whether any 720p video ever shows this panel open.

---

## 06 — Shop (المتجر)

**Frames** (extracted 2026-12-19 with the cloud browser, video 2lAdXOf7Ap4 = «شراء 24 ساعه حمايه بـ 2 درهم فى نداء الحرب», 2:54, 1280x720)
| file | t | res | tab open |
|---|---|---|---|
| `frames/2lAdXOf7Ap4_19.37s_1280x720_iron_tab.png` | 19.37s | 1280x720 | «الحديد» |
| `frames/2lAdXOf7Ap4_24.00s_1280x720_protection_tab.png` | 24.00s | 1280x720 | «حماية» |
| `frames/shop-dialog-2lAdXOf7Ap4-18.7s.png` | 18.7s | 1280x720 | «الحديد» — **native PNG from the `ui` set; prefer this over the two screenshots above** |
| `frames/shop-protection-2lAdXOf7Ap4-24s.png` | 24s | 1280x720 | «حماية» — **native PNG from the `ui` set** |

**Measured (pixels on 1280x720, ±4 px)**

| Element | Rect | Text on screen (verbatim) | Proof crop | Status |
|---|---|---|---|---|
| Window | outer metal frame x205–1105, y65–600; inner dark panel x225–1085, y110–585 | — | `crops/ruler_grid_19.37s.png`, `crops/ruler_grid_24.00s.png` | measured |
| Title plate | x575–710, y62–85 | «المتجر» | `crops/title_tabs_and_row1_1.6x.png` | measured |
| Close button | x1022–1057, y68–97 | red square with white X | `crops/title_tabs_and_row1_1.6x.png` | measured |
| Tab strip | y≈125–152; tabs at x292–465 · 470–640 · 650–815 · 822–990 | «الحديد» · «النفط» · «القاعدة» · «حماية»; the open tab is orange, the rest white | `crops/title_tabs_and_row1_1.6x.png` | measured |
| Rows | 3 rows per tab; y≈185–245, 270–330, 355–420 (step ≈85) | see the two tables below | `crops/protection_rows_1.5x.png` | measured |
| Row thumbnail | x≈235–305 | iron bundle (الحديد) · grey shield (حماية) | `crops/protection_rows_1.5x.png` | measured |
| Price bar + value | bar x≈865–920; value right-aligned in it | «100» / «200» / «400» on the protection tab | `crops/protection_rows_1.5x.png` | measured |
| Buy button | x≈920–1058, y≈200–232 (per row, same x) | «شراء» | `crops/protection_rows_1.5x.png` | measured |
| Balance row (bottom) | coin x878–900 · value x905–945 · «+» x1000–1030; y548–575 | «200» | `crops/ruler_grid_24.00s.png` | measured |

**Protection tab — the three rows, read off the crop**
| Row | Line 1 | Line 2 | Price | Button |
|---|---|---|---|---|
| 1 | «الحماية اليومية» | «سيتم حماية قاعدتك لمدة 6 ساعة.» + «سيتم إلغاء الحماية لحظة هجومك على أي عدو أو لاعب.» | 100 | «شراء» |
| 2 | «الحماية اليومية» | «سيتم حماية قاعدتك لمدة 12 ساعة.» + same warning | 200 | «شراء» |
| 3 | «الحماية اليومية» | «سيتم حماية قاعدتك لمدة 24 ساعة.» + same warning | 400 | «شراء» |

This settles the protection prices on the orange-era UI from a crop: **6h = 100, 12h = 200, 24h = 400** (the older spec
files had these only from the teal build).

**Iron tab — the three rows**
| Row | Line 1 | Line 2 | State |
|---|---|---|---|
| 1 | «إضافة الحديد %10» | «ليس لديك متسع لـ 10% المزيد الحديد» | «مبيع بالكامل» (teal) — the «شراء» button is dimmed |
| 2 | «إضافة الحديد %50» | «ليس لديك متسع لـ 50% المزيد الحديد» | «مبيع بالكامل», dimmed |
| 3 | «إضافة الحديد %100» | «حاليًا لديك الحد الأقصى من الحديد» | «مبيع بالكامل», dimmed |

**Unknowns**
1. **The iron/oil/base prices.** Every iron row in this capture is sold out, so the coin icon carries no number. The
   numeric prices for «الحديد», «النفط» and «القاعدة» are still unmeasured — this frame cannot answer it.
2. What «مبيع بالكامل» gates on (stock, level, or a cooldown).
3. The contents of the «القاعدة» and «النفط» tabs — not opened in this video.
4. Whether the balance is drawn from the same counter as the base HUD's gold counter (both read 200 here and 96 there,
   so they are the same field but the values are per-account state).

---

## 07 — Base HUD (شاشة القاعدة)

**Frames**
| file | video | t | res |
|---|---|---|---|
| `frames/pO1WKBHbIBk_22s_1280x720.jpg` | pO1WKBHbIBk | 22s | 1280x720 |
| `frames/MlUPZrKSN9E_170s_1276x720.jpg` | MlUPZrKSN9E | 170s | 1276x720 (zoomed-out full base) |
| `frames/J6zHRw5y1lM_110s.jpg` | J6zHRw5y1lM | 110s | 960x720 |
| `frames/base-full_854x356.png` | (repo file) | — | 854x356 |
| `frames/base-hud-pO1WKBHbIBk-22s.png` | pO1WKBHbIBk | 22s | 1280x720 **native PNG from the `ui` set — prefer this one** |
| `frames/base-hud-2lAdXOf7Ap4-12s.png` | 2lAdXOf7Ap4 | 12s | 1280x720 (from the `ui` set) |
| `frames/base-hud-zA_cGaxirAU-12s.png` | zA_cGaxirAU | 12s | 1280x720 (from the `ui` set) |
| `frames/base-selection-rings-2ipgS69ms18-21s.png` | 2ipgS69ms18 | 21s | 1280x720 (from the `ui` set, building selection rings) |
| `frames/base-unit-groups-tray-2ipgS69ms18-16s.png` | 2ipgS69ms18 | 16s | 1280x720 (from the `ui` set, unit group tray) |

**Measured on the 22s frame (pixels on 1280x720, ±3 px)**

| Element | Rect | Text on screen (verbatim) | Proof crop | Status |
|---|---|---|---|---|
| Player card | x33–260, y10–67 | base name (cut at «قاعدة احمد خت…» — not fully legible) · «مستوى 31» · «LV» badge | `crops/player_card_and_gold_3x.png` | rect + level measured; base name UNVERIFIED |
| Gold counter | x37–130, y90–110 | «96» + coin icon; «+» button at x130–150 | `crops/player_card_and_gold_3x.png` | measured |
| Buy-gold banner | from x167, y90–115 | «شراء الدراهم الذهبية» + coin stack | `crops/player_card_and_gold_3x.png` | measured |
| Main buttons (bottom right, 4) | y642–705; cells at x957–1010, 1033–1087, 1110–1167, 1183–1243 (≈53 px wide, 77 px step) | «المباني» (shovel + bricks) · «المتجر» ($) · «التقنيات» (book) · «قمر التجسس» (tank) | `crops/main_buttons_3x.png` | measured |
| Resource bar, row 1 | y≈8–38; spans ≈x300–1180 | gold cup «1,500,105» + «+» · oil drum «693,728» + «+» · lightning «24,000 / 9,233» | `crops/resource_bar_2x.png` | rects measured; **values are that frame's state, possibly cheat-modified** |
| Resource bar, row 2 | y≈42–78 | green bar «179» · barrel «2,600 / 4,150» · jet «1,300 / 540» | `crops/resource_bar_2x.png` | measured |
| System icons | grid x1152–1242, y4–54; 3×2; ≈25×23 px, step ≈33 / 27 | gear (orange) · music note · speaker · expand arrows (orange) · magnifier · dark square | `crops/system_icons_4x.png` | measured |
| Building column | 6 icons x≈10–44, y≈210–237, 243–270, 277–303, 310–337, 343–370, 377–403 (≈34 px, step ≈33) | soldier · tank · plane · light bulb · dome · fort. **Labels sit to the right of each icon and are clipped in this crop — not read** | `crops/building_column_3x.png` | rects measured; labels UNVERIFIED |
| Mission cards | 3 cards, x≈1083–1230; rows y≈200–235, 263–298, 327–362 (step ≈63) | «تمت المهمة» on all three, each with an orange thumbnail and a check mark | `crops/mission_cards_3x.png` | measured |

Note on row 2 of the resource bar: two of its counters carry a max value («2,600 / 4,150» with a barrel, «1,300 / 540»
with a jet), which makes them army-capacity counters by unit type rather than currencies. The first cell «179» has a
green bar and no visible icon in this crop.

**Unknowns**
1. The base name text in full (it is clipped by the card).
2. Whether a fifth main button (gold shield «التحالف») belongs to this version.
3. What the red system icon and the magnifier icon do.
4. The status-banner text in each state.
5. Whether the base HUD shows a numeric player level anywhere other than the card badge.
6. The six building-column labels (clipped out of the crop).

---

## Wanted frames — what would upgrade the weak states

Six frames would take this library from "four states solid, two soft" to all seven at native resolution. Each entry
says what the frame must show and what it unlocks. None of them is a measurement yet; they are a shopping list.

| # | Wanted | What it unlocks | What the frame must show |
|---|---|---|---|
| 1 | Victory result window at ≥1280x720 | replaces the 900x720 rows in state 03 with native geometry | the whole window, buttons and loot rows inside the frame |
| 2 | Defeat result window at ≥1280x720 | state 03's defeat variant, never measured at all | «انتهى الهجوم» window, full frame |
| 3 | Camp / barracks panel at ≥1280x720 | replaces state 05's 480p crop; grid, stars, stat rows become measurable | «المعسكر» open with one unit selected, at 720p or better |
| 4 | Shop with iron prices visible | closes the one unknown state 06 still has — iron/oil/base prices | «الحديد» tab with rows that are **not** sold out, price numbers visible |
| 5 | Attack HUD with more than two deployed units | ring spacing, max deploy count, group assignment | the field with 3+ friendly units deployed and their rings visible |
| 6 | Enemy card at 1080p or better | the short word before the player name | the card at native ≥1080p, not re-encoded |

The enemy card one matters least and is listed last on purpose: it is one word, and every other unknown on this page
is a mechanic.

## 08 — Academy stars (أكاديمية التدريب) — added 2026-12-19

New state, not in the original seven. Frames came in release part 001 (`frames-part-001.zip`, tag `frames-v1`).

**What is here:** 3 native frames + 7 upscaled crops, all from the archive's own `academy-stars-2026-12-17` batch.
Native: `kudx-KUdxNTXJ34w-382s-native.png` (1278x720, orange era, chosen by the archivist because the 380s frame has a
cursor covering part of the «لواء الصواريخ» stars), `qme-QMEvVDQvKE8-106s-native.png` (640x480, teal era),
`yire-145s-grid-x3.png` (a 1215x900 upscale, **not** native). The sub-INDEX copied in as `frames/_source_INDEX.md`
documents each crop and its source video.

**Read from the archivist's notes, not yet re-measured by me:** first row of the academy grid = 8 gold stars per card
(`yire-145s-stars-row1-x4.png`, 640x480 source); the `kudx` native is the academy at level 3. Until I measure these
myself, every star count in this folder is **UNVERIFIED** — the archive's descriptions have been wrong before.

**Why it matters:** this is the source for the "level is an 8-star row" fact that replaces a numeric unit level.

---

## 09 — Animation frame sequences (متتابعات الأنيميشن) — added 2026-12-19

The archive's `animation/` batch, 87 PNGs in three sequences, each with its extraction window and rate documented in
`frames/_source_INDEX.md`:

| Sequence | Video | Window | Rate | Resolution | Frames here | What it shows |
|---|---|---|---|---|---|---|
| `burn-*` | MlUPZrKSN9E | 143–160s | 1 fps | 1276x720 | 17 | command centre catching fire and collapsing into rubble |
| `darkair-*` | 6Noa_iaG7B8 | 150–165s | 2 fps | 900x720 (frames all named 150s) | 30 | dark aircraft hovering, stability |
| `fx-*` | Zz9uDxByHqY 16–20s + guFFwZYZ-Wc 44–47s | source rate 14–15 fps | — | 900x720 | 40 | line-of-fire and explosion duration counted in frames |

These are clip sequences, not screen states — they belong to the original clip-audit work, not to a HUD layout. Kept
here because the archive is being uploaded in parts and this is where the parts land.


## The `ui` set — what arrived 2026-12-19 and what it changed

Muse uploaded `ui/` to the public `diefco-frames` repo as `ui.zip.part00/01/02` (74,695,772 bytes, 3 parts).
Concatenated and unpacked: **123 PNGs**, named `screen-videoId-timecode.png`. Full inventory of resolutions:

- **34 frames at 1280x720**, 5 at 1276x720, 1 at 900x720, the rest below 720p.
- **No camp/barracks panel above 480p** — `camp-panel-*` are 670x480 and 640x480, teal-era. State 05 is **not** upgraded.
- **No victory result window above 900x720** — `battle-result-*` is 900x720. The only native-720p result window is
  the **defeat** one (`battle-end-zw9vrULTQNI-111.5s`), now in state 03.
- `troops-green-rings-4HgNPxPprqU-48s.png` is 640x480 and adds nothing measurable.
- Several frames in this set are **browser-window captures** (Facebook page visible around the game canvas:
  `factory-panel-*`, `base-fb-frame-*`, `external-*`). Their pixel coordinates are relative to the browser window,
  not the game canvas — do not mix them with fullscreen-capture numbers.

Copied into this library from `ui/`: 19 frames across states 01, 02, 03, 04, 06 and 07 (each marked "(from the `ui` set)"
in its state's frame table). The `ui` frames supersede my earlier JPEG captures for the same timestamps in states 01,
06 and 07 — those were PNG-free JPEG re-encodes of the same frames, so the numbers did not change.


## The archive index cannot be trusted for timestamps

`media/frames/FRAMES-INDEX.md` in the data repo indexes 9,967 frames with a video id, a timestamp and a description
each. Three of the entries this work has leaned on turned out wrong:

- `battle-end-zw9vrULTQNI-111.5s` — the **frame** is genuine (defeat window, 1280x720, see 03b) but the timestamp
  does not reproduce: seeking that video to 20/60/100/111.5/140s never showed it (checked 2026-12-19). Trust the
  image, not the number in the filename.
- `ui/attack-deploy-*` and the rest of the `ui/` set — the files themselves are not in the repo; only 54 of the
  9,967 are present.
- the deploy ellipse was catalogued on a frame where it does not appear.

Treat a timestamp in that index as a lead to verify, not as a citation.

## Corrections this library exists to prevent

| Wrong reading | Corrected to | How it was caught |
|---|---|---|
| «قم بتدمير : …» | «قم بنشر : …» | high-zoom re-read of the 47s frame, two independent reads |
| Counter jumps 9 → 6 | It passes 9→8→7→6→5 | frame-stepping with requestVideoFrameCallback instead of 1s sampling |
| Deploy ellipse sits on the 40s frame | Only on the 47s frame | extracting every second 38–48s |
| Header has three labels | Four («فهرس المعارك» appears only on the 31s frame) | ruler overlay on both frames |
| «ابدأ المعركة» start button | Does not exist; the battle starts by itself | full-frame sweep at 39 timestamps |

## Rules for anyone adding to this library
1. A frame goes in `frames/` only at native resolution, named `videoId_timestamp_WxH`.
2. A number goes in a table only with a crop in `crops/` named for what it proves.
3. If you cannot produce the crop, write **UNVERIFIED** next to the number, not a hedge.
4. Never infer a changing on-screen number from one sample per second.
5. Arabic screen text is copied character for character, including where it looks misspelled.
