# Yoga & Dosha Implementation Pipeline

## 1. Detection Architecture
- **Engine:** `evaluate_chart_yogas_and_doshas(chart_state)` in `src/astro/yogas.py:1038` evaluates **19** `YogaResult` blocks and **6** `DoshaResult` blocks (`25` total) using pure Python rules over `AstroState` (`grahas`, `ascendant_rashi`, `panchanga`, `calculate_varga_sign`).
- **Disconnection from JSON/Rule Engine:** `src/astro/yogas.py` has **zero** imports of `json`, `src/astro/rule_engine.py`, `data/bphs/*.json`, `data/phaladeepika/*.json`, or `data/nadi/*.json`. All `chapter_verse` and `source_quote` strings are hardcoded in Python.

## 2. Citation & Quote Counts (`src/astro/yogas.py`)
| Model | `verified_bphs` | `verified_bphs_text_unclear` | `unverified` | `source_quote` non-`None` | `source_quote` `None` |
| --- | ---: | ---: | ---: | ---: | ---: |
| `YogaResult` (19) | 9 | 1 | 9 | 10 | 9 |
| `DoshaResult` (6) | 0 | 0 | 6 | 0 | 6 |
| **Total (25)** | **9** | **1** | **15** | **10** | **15** |

## 3. Evidence vs. Source Citation Rendering
- **API (`GET /api/v1/kundalis/{id}/yogas`, `/doshas`):** Returns `YogaResult` / `DoshaResult` JSON directly (`explanation`, `conditions_met`, `chapter_verse`, `source_quote`, `source_status`).
- **Markdown (`src/export/markdown.py:1010-1015`):** Renders `y.chapter_verse`, `(y.source_quote or "").replace("|", "/")`, and `y.explanation`.
- **Frontend (`ui/src/components/YogasTab.tsx:563-597`):** Renders `y.source_quote` only when truthy (`L563-576`), shows a `"source not verified"` badge when `y.source_status === 'unverified'` (`L578-582`), renders `Evidence: {y.explanation}` (`L585-588`), and renders `y.chapter_verse` in the footer (`L597`).

## 4. Data Folder Book & JSON Coverage
- **BPHS:** `bhavas_bphs.json` (12), `grahas_bphs.json` (9), `bphs_verses_ch024.json` (147), `bphs_verses_ch034-037.json` (200), `bphs_verses_ch038-042.json` (143) — loaded by `rule_engine.py`, not `yogas.py`.
- **Phaladeepika:** `data/Phaldipika.txt` (raw text) + `data/phaladeepika/yogas_and_principles_pd.json` (45 KB, `core_axioms`, `yogas`, `gochar_vedha_table`, `dwigraha_conjunctions`) — not connected to `yogas.py`.
- **Nadi / Prashna:** `data/nadi/bnn.json`, `bnn_core_rules.json`, `nadi_jyotisha_volume_1_rules_v2.json`, `data/prashna/prashna_nadi_parashari.json` — not connected to `yogas.py`.

## 5. Root Cause & Fix Path
- **Why uncited:** 9 yogas + 6 doshas were originally written with unverified/commentary citations and were explicitly reset to `chapter_verse="source not verified"`, `source_quote=None`, `source_status="unverified"` so unverified quotes are never shown as BPHS facts.
- **What is needed to cite them:** Extract verified verses from `Phaldipika.txt` / BPHS into structured JSONs and look up `chapter_verse` + `source_quote` from those verified files (or `rule_engine.py`) instead of hardcoding them in `yogas.py`.
