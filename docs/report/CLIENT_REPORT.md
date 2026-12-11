# Client & Technical Review Report — Astro-Market Research Workbench

## 1. Overview

Astro-Market Research Workbench is a local-first desktop/web application that combines a deterministic Vedic (Parashari & Tajika) astrology calculation engine with a local trade journal and planned statistical market-research workspace. It is built for an individual researcher or astrology practitioner who wants multi-tradition chart computation, bilingual English/Hindi output, two-chart comparison, and printable A4 PDF, HTML, or Markdown reports running locally on Windows (macOS setup is documented but remains unverified) without external cloud APIs. The core astrology and export workflows run against local Swiss Ephemeris data files and local storage (`SQLite` and `DuckDB`/`Parquet`), while the quantitative market-research and Deterministic Classical Rule Engine (`src/astro/rule_engine.py` over structured BPHS, Phaladeepika, Bhrigu Nandi Nadi, and Prashnatantra JSON knowledge bases) + Google ADK Conversational Jyotisha Advisor (`google-adk`) with SQLite session memory remain planned work.

## 2. Architecture

- **Backend**: Python 3.11 + `FastAPI` (`Uvicorn`), exposing `84` API paths (`93` HTTP operations) across astrological engines, chart storage, exports, BPHS reference rules, and local trade journaling (`src/`).
- **Frontend**: `React` + `TypeScript` single-page application bundled with `Vite`, providing bilingual (`en`/`hi`) workbench tabs, North/South Indian SVG charts, and a print route (`/print/:kundaliId`) (`ui/`).
- **Storage**: `SQLite` (`data/app.db`) stores saved Kundali profiles, folders, tags, and trade journal logs; `DuckDB` + `Parquet` provide analytical storage (`sql/`, `src/storage/`). Static reference tables (`BPHS` JSONs, city gazetteer) live on local disk.
- **Ephemeris**: `pyswisseph` (`2.10.03`) configured with downloaded Swiss Ephemeris data files (`data/ephe/*.se1`) and strict startup validation (`ALLOW_MOSHIER=false`). Server-side PDF export uses `Playwright` headless Chromium + `PyMuPDF`.

```mermaid
flowchart LR
    UI["React + Vite UI (ui/)"] -->|REST JSON| API["FastAPI Backend (src/api/)"]
    API --> ENG["Astro Engines (src/astro/)"]
    API --> RULES["Classical Rule Engine (data/bphs, phaladeepika, nadi, prashna)"]
    API --> ADK["Google ADK Advisor (FunctionTools + SQLite Memory)"]
    ENG --> SWE["Swiss Ephemeris (pyswisseph + data/ephe/*.se1)"]
    API --> EXP["Export Engine (Markdown / HTML / Playwright PDF)"]
    API --> SQL["SQLite App DB (Kundalis, Tags, Trade Journal)"]
    API --> DUCK["DuckDB / Parquet Storage"]
```

### Codebase Footprint (Measured Top-Level Folders)

Counts exclude generated/dependency folders (`.git`, `.venv`, `node_modules`, `dist`, `__pycache__`, `.pytest_cache`). Text/code line counts cover `.py`, `.ts`, `.tsx`, `.js`, `.jsx`, `.css`, `.html`, `.sql`, `.md`, `.yaml`, `.yml`, and `.toml` files.

| Folder | Total Files | Text / Code Files | Lines of Code / Docs |
| --- | ---: | ---: | ---: |
| `src/` | 88 | 88 | 31,398 |
| `ui/` | 64 | 48 | 25,758 |
| `tests/` | 11 | 11 | 1,872 |
| `docs/` | 4 | 4 | 838 |
| `(root)` | 6 | 2 | 218 |
| `scripts/` | 1 | 1 | 202 |
| `sql/` | 1 | 1 | 165 |
| `config/` | 3 | 3 | 102 |
| `data/` | 15 | 0 | 0 |
| **Total** | **193** | **158** | **60,553** |

*(Note: `data/` contains binary SQLite/ephemeris/places databases and gitignored local `.txt` reference texts excluded from source line counts.)*

---

## 3. Feature Status Matrix

All sample references below use the synthetic chart **`Test Native`** (`1992-07-15 10:30:00 IST`, `Jaipur, India`, `26.9124, 75.7873`, `Lahiri Chitra Paksha`, `mean_node`).

| Feature | What it does | Status | Evidence | Confidence |
| --- | --- | --- | --- | --- |
| Charts | D1 sidereal positions, Nakshatras/Padas, Dignity, Avasthas, Sripati Bhava Chalit cusps, CRUD profiles | Partial | `test_comprehensive_qa.py` (`AstroEngine.get_state`, `compute_bhava_chalit` Sripati cusps across 5 charts); `test_workbench_service.py` (Avasthas & Nakshatra lord bounds on 1 chart); `test_ephemeris_health.py` (`POST /api/v1/chart` missing-ephe failure only; normal `POST /chart` and CRUD profile routes untested) | Verified: internal consistency only |
| Vargas | Shodashavarga (`D1`–`D60`, 16 charts x 9 planets) calculations and API | Working | `test_comprehensive_qa.py` (`D1`–`D60` sign & 9-planet structure across 5 charts); `test_compare_bugs.py` (Ketu parity across `D1`–`D30`); `test_shadbala_and_exports.py` (`calculate_varga_sign` D1 check only; `/vargas` API endpoints untested) | Verified: internal consistency only |
| Dashas | Vimshottari, Yogini, and Chara 6-level trees, CSV/Markdown/JSON export, active BPHS house insights; Ashtottari returns applicability only (no periods) | Partial | `test_comprehensive_qa.py` (Yogini 4x36y & Chara 2x12 Rashi L1–L3 in 2026); `test_bphs_reference.py` (`evaluate_active_dasha_insights` L1–L4 & insights API); `test_compare_dasha_offset.py` (`dasha_comparison` L1–L4); L5–L6, Ashtottari applicability, `/dashas` routes, and schedule export have no pytest assertions | Verified: internal consistency only |
| Shadbala | 7-planet Sthana/Dig/Kaala/Cheshta/Naisargika/Drik strengths, BPHS/Raman thresholds, Ishta/Kashta, Rahu/Ketu 4-pillar nodal strength | Working | `test_shadbala_and_exports.py` (5 direct Shadbala/Nodal tests); `test_comprehensive_qa.py` (component sums & Ishta/Kashta bounds across 5 charts); `test_hi_localization.py` (`/strength` API route not directly tested) | Verified: internal consistency only |
| Bhava Bala | House strength (`Bhavadhipati + Bhavdig + Bhavdrishti`) for all 12 houses | Working | `test_comprehensive_qa.py` (`test_modules_a_to_e_invariants` 3-component sum across 5 charts) | Verified: internal consistency only |
| Ashtakavarga | 337-bindu SAV, 8-source BAV (`0`–`8`), Prastara tables, Trikona/Ekadhipatya Shodhana, Rashi/Graha/Shodhya Pinda | Working | `test_comprehensive_qa.py` (`total_sav_bindus == 337`, `0`–`8` BAV, Pinda invariants); `test_workbench_service.py` (Jupiter BAV length; standalone `/ashtakavarga` route not tested) | Verified: internal consistency only |
| Yogas and doshas | Classical Yoga detection and Manglik/Kaal Sarp/other Dosha rules via API & UI tab | Working | Endpoints exist (`GET /api/v1/kundalis/{id}/yogas`, `/doshas`, `/bulk-yogas-doshas`) and UI builds (`YogasTab.tsx`); no dedicated pytest assertions | Not verified |
| Varshaphal | Annual Solar Return (`Tajika`), Mudda Dasha (`sun_fixed`), workbench alignment points (`0`–`15`) | Partial | `test_comprehensive_qa.py` (`varshaphal_alignment` `0`–`15` bounds) and `test_workbench_service.py` (`audit_items` sum) check workbench scoring only; standalone `calculate_varshaphal`, `/varshaphal` routes, and `Mudda Dasha` have no pytest assertions | Not verified |
| Gochar and Sade Sati | Transit evaluation (`0`–`25` pts against natal BAV), Nadi orbs, and multi-cycle Sade Sati / Dhaiya timeline | Working | `test_comprehensive_qa.py` (non-empty Sade Sati timeline, workbench Gochar `0`–`25` pts); `test_workbench_service.py` (`audit_items` sum & Jupiter/Saturn Chart B parity); `test_compare_bugs.py` (active Sade Sati row); Nadi orbs & `/transits` routes not directly tested | Verified: internal consistency only |
| Panchang | 5-limb Panchanga (Vara Sunrise-to-Sunrise, Tithi, Nakshatra, Yoga, Karana), Month Calendar, CSV/Markdown export | Working | `test_comprehensive_qa.py` (sunrise/sunset & midnight Vedic Vara rollover only); `test_panchang_export.py` (`GET /api/v1/panchang/export` day & month CSV/Markdown) | Verified: internal consistency only |
| Muhurta | Rule-based Muhurta Finder (`POST /api/v1/panchang/muhurta`) | Working | Endpoint and UI exist (`PanchangPage.tsx`); no automated pytest tests | Not verified |
| Matchmaking | Ashtakoota 36-point compatibility scoring, Avakhada tables, Manglik cross-check, Marriage Muhurta endpoint | Working | `POST /api/v1/panchang/marriage-muhurta` and `src/astro/matching.py` wired in `PanchangPage.tsx`; no automated pytest tests | Not verified |
| Sarvatobhadra and Kota | 9x9 Sarvatobhadra Chakra (28 nakshatras, 3-ray vedhas) and 4-quadrangle Kota Chakra engines & UI | Working | `test_shadbala_and_exports.py` checks only `source_citation` (`[?]` absent) and `rule_variant` defaults; 9x9 grid, vedha/stambha calculations, and all 5 routes have no mathematical assertions | Not verified |
| Compare | Side-by-side 2-chart comparison: Pancha-tattva, Chara Karakas, Arudha Padas, Vargas, Sade Sati, Dasha windows, Share anonymization, Markdown/PDF | Working | `test_compare_bugs.py` (3 tests); `test_compare_dasha_offset.py` (2 tests); `test_compare_route_naive_tz.py` (1 test); `/compare/pdf`, `/compare/markdown`, and anonymization lack pytest assertions | Verified: internal consistency only |
| PDF and Markdown export | Full Audit Markdown, Standard Markdown, standalone HTML export, and Playwright Chromium A4 PDF (HTTP `503` when Chromium is missing) | Working | `test_comprehensive_qa.py` (Audit/Markdown/PDF `%PDF` 200); `test_workbench_service.py` (sections `1`–`14`); `test_shadbala_and_exports.py`; `test_pdf_missing_chromium.py` (3 tests); `/render/{id}` endpoint untested | Verified: internal consistency only |
| Trade journal | Local CSV/JSON trade log import, journal listing, linkage to Kundalis, and empirical summary analytics (`src/market/journal.py`) | Working | 7 routes under `Trade Journal` + `TradeJournal.tsx` built; no automated pytest coverage | Not verified |
| Market research tab | Price charts with astro overlays, Forward Astro Calendar, Sarvatobhadra by Date, Hypothesis Lab & Benjamini-Hochberg FDR ledger | Planned | UI renders static card descriptions + hardcoded static placeholder badge `3,392 Tested \| 0 Validated (FDR q < 0.05)` (`MarketPage.tsx:72`, not a computed result); `src/market/sweeper.py` fails import (missing `scripts`) | Not verified |
| Hindi language | Frontend EN/HI language toggle, Devanagari chart labels, Hindi BPHS JSON overlays, Shadbala/Workbench Hindi translations | Working | `test_hi_localization.py` (2 tests covering BPHS/Shadbala/Workbench backend payloads); frontend EN/HI toggle & SVG Devanagari labels are build-checked only (`NotoSansDevanagari` in `ui/dist/`), not browser-tested | Verified: internal consistency only |
| Classical Knowledge Bases (BPHS, Phaladeepika, BNN, Prashna) | Schema v2.0 architecture separating entry-level UI reference files (`bhavas_bphs.json`, `grahas_bphs.json`) from verse-level rule files (`bphs_verses_*.json`, `data/phaladeepika/pd_verses_*.json`, `pd_yogas.json`, `data/nadi/nadi_rules.json`, `nadi_v1_verses.json`, `nadi_v2_sutras.json`, `prashna_nadi_parashari.json`, `prashnatantra_rules.json`) with canonical 16-tag domain vocabulary and conversational Hindi (`_hi`) overlays; local book texts gitignored | In Progress | `test_bphs_reference.py` (8 tests across JSON schema & API endpoints); `test_comprehensive_qa.py` (12 Bhavas / 9 Grahas count) | Verified: internal consistency only |
| Conversational Jyotisha Advisor (Google ADK) | Deterministic Python rule matching (`src/astro/rule_engine.py`) + Google ADK `FunctionTool`s with Pinned Chart DNA and `DatabaseSessionService` (`SQLite`), replacing vector-embedding RAG to prevent chart-contradicting hallucinations | Planned | Architecture finalized; `google-adk` advisor, `rule_engine.py`, and UI chat drawer not yet implemented | Not verified |

**Confidence definitions:**
- **`Verified: internal consistency only`**: Automated `pytest` checks pass against self-written invariants (sum formulas, `0`–`100%` bounds, schema structure, HTTP status/headers), without benchmarking against an external authority.
- **`Verified: independent reference`**: Output systematically cross-checked and matched against an external classical ephemeris/astrology authority (e.g., Swiss Ephemeris / Jagannatha Hora reference tables across charts). *Not used for any feature yet.*
- **`Not verified`**: Feature exists in code or UI (or is planned), but lacks automated test assertions verifying its outputs or end-to-end execution.

---

## 4. API Summary

Inspecting the live FastAPI `/openapi.json` schema returns **`84` unique URL paths** and **`93` HTTP operations** across **`22` tagged groups** plus the root `/` route (`Untagged`):

| Tag Group | Operations | Representative Scope |
| --- | ---: | --- |
| `kundalis` | 21 | Kundali CRUD, default profile, duplicate, folders, tags, DB backup/restore, JSON export/import, DST ambiguity check |
| `compare` | 8 | Two-chart comparison (`GET`/`POST`), comparison Markdown and PDF exports (both `/compare` and `/kundalis/compare` aliases) |
| `Trade Journal` | 7 | Trade CSV preview/import, journal CRUD, statistical analysis, rule testing |
| `BPHS Reference` | 6 | BPHS Bhava/Graha reference endpoints and active dasha insights (with `/api` and `/api/v1` aliases) |
| `Panchang & Muhurta` | 6 | Day/month Panchang, CSV/Markdown export, Avakhada, Muhurta finder, Marriage Muhurta & Ashtakoota matching |
| `Prediction Workbench` | 6 | Single-glance life-area scoring and Full Audit Markdown generation (with `/api` and `/api/v1` aliases) |
| `Chakra Engines (S6)` | 5 | Sarvatobhadra grid template, single/bulk vedha calculation, name-to-nakshatra lookup, Kota Chakra |
| `Dashas & Chalit` | 5 | Sripati Bhava Chalit, Vimshottari/Yogini/Chara/Ashtottari trees, bulk dashas, drill-down children, schedule export |
| `Export` | 4 | Print-ready HTML (`POST /html`), standalone render (`GET /render/{id}`), Markdown (`POST /markdown`), A4 PDF (`POST /pdf`) |
| `S5 Transits & Panchanga` | 4 | Kundali birth panchanga, Sade Sati timeline, Gochar transits, bulk transits |
| `Mundane Astrology (S6)` | 3 | Sun ingresses (Sankranti), lunar/solar eclipses, lunations |
| `varshaphal` | 3 | Annual Tajika Varshaphal chart, custom calculation, calculation methods |
| `yogas-doshas` | 3 | Single-chart yogas, doshas, and bulk yogas-doshas check |
| `places` | 2 | Offline Indian/global places gazetteer search and timezone lookup |
| `vargas` | 2 | Shodashavarga (`D1`–`D60`) for a chart and bulk calculation |
| `Ashtakavarga` | 1 | SAV, BAV, Prastara, and Shodhya Pindas |
| `Chart` | 1 | Stateless chart calculation (`POST /api/v1/chart`) |
| `Daily Features` | 1 | Daily astrological market features endpoint |
| `Events` | 1 | Astronomical events range endpoint |
| `Health` | 1 | Engine, Swiss Ephemeris mode/file presence, and DuckDB/Parquet readiness (`GET /api/v1/health`) |
| `Reference Charts` | 1 | Public historical reference chart catalog (`config/reference_charts.yaml`) |
| `strength` | 1 | Shadbala, Bhava Bala, and Nodal 4-pillar strength |
| `Untagged` | 1 | Root health/welcome endpoint (`GET /`) |
| **Total** | **93** | Across `84` unique paths |

---

## 5. User Interface

The React frontend (`ui/src/`, `42` `.ts`/`.tsx` files; Vite production build succeeds in `1.38s` across `1,963` transformed modules) organizes the workspace into four top-level navigation pages, nine primary Kundali workbench tabs (plus Export modal/print view), and sub-views:

| Level | Page / Tab | Purpose |
| --- | --- | --- |
| Top Navigation | `Astrology` (`App.tsx`) | Primary Kundali sidebar + 9 workbench tabs + Export view |
| Top Navigation | `Panchang` (`PanchangPage.tsx`) | Subtabs: `Day View`, `Month Calendar`, `Muhurta Finder`, `Marriage Matching` |
| Top Navigation | `Mundane` (`MundaneTab.tsx`) | Sun ingresses, eclipses, and lunations |
| Top Navigation | `Market` (`MarketPage.tsx`) | Subtabs: `Trade Journal (Local)` (active) and `Market Research` (planned placeholder cards) |
| Dedicated Route | `/print/:kundaliId` (`PrintPageView.tsx`) | Browser print-to-PDF formatted report route |
| Astrology Subtab | `Overview` (`AnalysisWorkbenchTab.tsx`) | Single-glance workbench, D1/D9/D10/Varga charts, 13 life-area pills, Step-6 timing, Sade Sati |
| Astrology Subtab | `Dashas` (`DashaWorkbench.tsx`) | Vimshottari, Yogini, Ashtottari, Chara trees + copy/blob export |
| Astrology Subtab | `Ashtakavarga` (`AshtakavargaWorkbench.tsx`) | SAV/BAV tables, 8x12 Prastara, Shodhya Pindas |
| Astrology Subtab | `Strength` (`StrengthTab.tsx`) | 7-planet Shadbala, Bhava Bala, Chaya Graha 4-pillar nodal cards |
| Astrology Subtab | `Yogas` (`YogasTab.tsx`) | Detected Yogas and Doshas |
| Astrology Subtab | `Varshaphal` (`VarshaphalTab.tsx`) | Annual solar return chart & Mudda Dasha |
| Astrology Subtab | `Chakras` (`SarvatobhadraChakra.tsx`, `KotaChakraView.tsx`) | Toggle between Sarvatobhadra (9x9) and Kota Chakra |
| Astrology Subtab | `Compare` (`CompareTab.tsx`) | Two-chart descriptive comparison, Share mode, Markdown/PDF export |
| Astrology Subtab | `Jyotisha Reference` (`BphsReferenceTab.tsx`) | Classical BPHS house/planet catalog and active dasha insights |
| Action Trigger | `Export` (`ExportTab.tsx`) | Preset (`Basic`/`Custom`/`All`) HTML, Markdown, and PDF export panel |

### Unused Code Inventory
- **Frontend (`6` unreferenced components in `ui/src/components/`)**: `ChartForm.tsx`, `DashaTree.tsx`, `HomeDashboard.tsx`, `PanchangCard.tsx`, `TransitTimeline.tsx`, `VargaWorkbench.tsx`.
- **Backend (`4` unimported modules in `src/`)**: `src.astro.jhora_adapter`, `src.market.ingest`, `src.market.sweeper` (fails import due to missing `scripts.run_stage_d_discovery`), `src.market.synthetic`. (`78` of `79` non-`__init__.py` Python modules under `src/` import cleanly.)

---

## 6. Data and Ephemeris

- **Ephemeris configuration**: `GET /api/v1/health` reports `ephemeris_mode: "swiss_files"`, `swisseph_version: "2.10.03"`, `ephe_path: "data/ephe"`, and all three required ephemeris files present (`sepl_18.se1`, `semo_18.se1`, `seas_18.se1`, covering years 1800–2400).
- **Startup guard**: `ALLOW_MOSHIER=false` is enforced across `.env`, `.env.example`, and `config/default_settings.yaml`; `src/api/dependencies.py` raises `EphemerisMissingError` on startup or route execution if `.se1` files are missing while Moshier fallback is disabled.
- **Checksums & setup**: SHA-256 verification and offline/restricted-network setup steps for both Windows PowerShell and macOS Terminal are documented in [SETUP.md](../SETUP.md).

### Measured Swiss Ephemeris vs Moshier Delta (`Test Native`)

Measured directly using `AstroEngine` (`ephe_path='data/ephe'`, `allow_moshier=False` vs empty temporary directory, `allow_moshier=True`) on **`Test Native`** (`1992-07-15 10:30:00 Asia/Kolkata`, `26.9124, 75.7873`, `mean_node`):

| Body | Swiss Ephemeris (`swieph`, deg) | Moshier (`moshier`, deg) | Difference (arc-seconds) |
| --- | ---: | ---: | ---: |
| Sun | 89.205021 | 89.205028 | 0.0252" |
| Moon | 273.739965 | 273.740067 | 0.3672" |
| Mars | 28.243029 | 28.243065 | 0.1296" |
| Mercury | 112.793826 | 112.793825 | 0.0036" |
| Jupiter | 138.297598 | 138.297569 | 0.1044" |
| Venus | 97.880942 | 97.880954 | 0.0432" |
| Saturn | 293.041887 | 293.041937 | 0.1800" |
| Rahu (`mean_node`) | 245.664201 | 245.664201 | 0.0000" |
| Ketu (`mean_node`) | 65.664201 | 65.664201 | 0.0000" |
| Ascendant | 150.969169 | 150.969169 | 0.0000" |

---

## 7. Quality & Test Coverage

Running `uv run pytest --collect-only -q` collects **`43` tests across `11` files**, and executing the full suite against a temporary `APP_DB_PATH` passes all **`43` tests** (`43 passed, 1 warning in 13.61s`, leaving `data/app.db` untouched):

| Test File | Tests | Scope Covered |
| --- | ---: | --- |
| `tests/test_bphs_reference.py` | 8 | BPHS JSON schema, bidirectional Sthira Karakas, API endpoints, active dasha insights (L1–L4) |
| `tests/test_comprehensive_qa.py` | 7 | 5 diverse charts (`Modules A–E` invariants), BPHS/Markdown/PDF exports, Yogini/Chara 2026 periods |
| `tests/test_shadbala_and_exports.py` | 6 | BPHS/Raman Shadbala thresholds, Moolatrikona points, Chaya Graha 4-pillar weights, Yogakaraka proxy triggers |
| `tests/test_ephemeris_health.py` | 5 | Missing-ephemeris startup failure (`ALLOW_MOSHIER=false`), Moshier health flag, `swiss_files` enforcement |
| `tests/test_workbench_service.py` | 4 | Workbench weights/crux bounds, API roundtrip, Gochar/Varshaphal audit parity, full-audit Markdown |
| `tests/test_compare_bugs.py` | 3 | Compare Chara Karakas/Arudhas/Sade Sati presence, Ketu varga parity, warning surfacing |
| `tests/test_pdf_missing_chromium.py` | 3 | HTTP `503` + instruction when Chromium is absent; `/api/v1/health` and HTML export stay `200` |
| `tests/test_compare_dasha_offset.py` | 2 | Portable UTC offset helper (`+05:30`, `-03:30`, `+00:00`) and warning-free `dasha_comparison` |
| `tests/test_hi_localization.py` | 2 | Hindi BPHS overlays, Shadbala and Workbench Hindi localization |
| `tests/test_panchang_export.py` | 2 | Panchang CSV and Markdown export in both `day` (with/without `kundali_id`) and `month` modes |
| `tests/test_compare_route_naive_tz.py` | 1 | Legacy naive `datetime_utc` handling in `/api/v1/kundalis/compare` |
| **Total** | **43** | **43 passed, 0 failed, 0 skipped** |

### What Tests Check vs What They Do NOT Check
- **Checked**: Internal mathematical self-consistency (Shadbala 6-component sum, Bhava Bala 3-component sum, SAV = `337`, Rashi+Graha Pinda = Shodhya Pinda, Sripati cusp ordering, Midnight Vedic Vara rollover), API status/schema contracts, bilingual overlays, ephemeris presence guards, and missing-Chromium fallback behavior.
- **NOT checked**:
  - **Independent external accuracy**: Output has **not** yet been systematically benchmarked against `PyJHora` (`src/astro/jhora_adapter.py` is unused) or classical software like Jagannatha Hora across reference charts. Most assertions check structural bounds (`0`–`100%`, component sums) rather than externally validated coordinates.
  - **Uncovered endpoints & engines**: `Yogas/Doshas`, standalone `Varshaphal` / `Mudda Dasha`, `Sarvatobhadra` / `Kota` calculations, `Ashtottari` applicability & Dasha schedule exports, `Muhurta`, `Ashtakoota Matchmaking`, `Trade Journal`, `Mundane`, and `GET /api/v1/compare/pdf` have no automated pytest assertions.
  - **End-to-end browser tests**: Automated Playwright browser tests for the React UI are not part of the `43`-test suite (only Vite `tsc -b && vite build` was run).

---

## 8. Known Issues and Limits

| Issue | Impact | Planned Action |
| --- | --- | --- |
| Intermittent `POST /api/v1/export/pdf` HTTP `500` | One HTTP `500` on `POST /api/v1/export/pdf` occurred in one full-suite run; not reproduced in later runs, and cause not found | Keep `POST /api/v1/export/pdf` in regression runs with traceback logging enabled to diagnose if it recurs |
| Remaining silent error handlers (`24` `except Exception: pass` blocks in `src/`) | Errors in 10 backend modules (`events/generator.py` 7, `export/markdown.py` 4, `storage/app_db.py` 3, `export/pdf_service.py` 2, `market/journal.py` 2, `time_utils.py` 2, `bphs_reference.py` 1, `jhora_adapter.py` 1, `dashas.py` 1, `panchang.py` 1) can fail without logging or surfaced warnings | Replace bare `pass` blocks with structured `logger.warning(...)` and response warnings similar to `compare.py` |
| Unused code, broken import & obsolete dependencies (`6` UI components, `4` backend modules, `pyjhora`, `lancedb`, `sentence-transformers`) | Dead UI files (`ChartForm`, `DashaTree`, `HomeDashboard`, `PanchangCard`, `TransitTimeline`, `VargaWorkbench`), dead backend modules (`jhora_adapter`, `ingest`, `synthetic`, plus `src.market.sweeper` failing import on missing `scripts`), and obsolete vector-RAG packages (`lancedb`, `sentence-transformers`) add maintenance and install overhead | Archive or remove unused components, repair or delete `src/market/sweeper.py`, and remove `pyjhora`, `lancedb`, and `sentence-transformers` from `pyproject.toml` |
| macOS setup not verified | `docs/SETUP.md` clone-to-health verification was executed on Windows PowerShell only; macOS Terminal commands and Apple Silicon wheel behavior remain unrun | Run the `docs/SETUP.md` walkthrough end-to-end on a clean macOS machine |
| Server-side PDF requires Chromium | Machines without Playwright Chromium (or system Edge/Chrome fallback) cannot download backend-rendered A4 PDFs and receive HTTP `503` | Use `POST /api/v1/export/html` or `/print/:kundaliId` browser print-to-PDF, or copy Chromium cache via `PLAYWRIGHT_BROWSERS_PATH` |
| Frontend lint errors (`26` errors, `77` warnings via `oxlint`) | `npm run lint` exits non-zero (`LINT_EXIT=1`) across `43` files (mostly React purity and `set-state-in-effect` / `exhaustive-deps` rules), though `tsc -b && vite build` succeeds | Resolve all `26` `oxlint` errors (starting with `VarshaphalTab.tsx`, `BhavaChalitSection.tsx`, `AnalysisWorkbenchTab.tsx`) |

### Known limits of the calculation engine

| Limit | Impact | Planned Action |
| --- | --- | --- |
| `yuddha_bala` fixed to `0.0` (`src/astro/shadbala.py:904`) | Planetary war (`Graha Yuddha`) strength adjustments are never applied inside `Kaala Bala`, slightly skewing `total_shadbala` when close planetary conjunctions occur | Implement classical planetary war orb/strength transfer or explicitly flag non-computed `yuddha_bala` |
| Varga dignity `"sama"` approximation (`src/astro/vargas.py:413, 425`) | Non-exalted, non-debilitated, non-own-sign placements in divisional charts always return `"sama"` instead of natural/temporal friendship (`Panchadha Maitri`) | Reuse D1/varga lord compound friendship evaluation in `evaluate_varga_dignity` |
| `Varsheshwara` without strength evaluation (`src/astro/varshaphal.py:255-257`) | `varsheshwara` unconditionally defaults to `varsha_lagna_lord.lower()` without evaluating Panchadhikari strength or aspect on Varsha Lagna | Implement Panchadhikari strength ranking and Tajika aspect check onto Varsha Lagna |
| `208` skipped Yogas (`src/astro/yogas.py:1059`) | Hardcoded `skipped_yogas_count=208` commentary/curse/medical variants are excluded from Yoga & Dosha evaluation | Audit excluded combinations and document or selectively implement cited classical rules |
| Simplified Moon nakshatra Kendra check in trade journal (`src/market/journal.py:562`) | `ASTRO-04` approximates Kendra/Dusthana via `((t["moon_nakshatra_id"] - 1) // 2 + 1) in (1,4,7,10)` rather than actual rashi/house distance from natal Moon | Replace integer division with true sign-based Kendra/Dusthana house offset |
| Moon illumination fallback `0.5` (`src/astro/adapter.py:148-149`) | Exceptions during `swe.pheno_ut` silently default `moon_illum = 0.5`, affecting `Paksha Bala` or illumination-dependent logic without warning | Log failure and raise or surface a calculation warning instead of defaulting to `0.5` |
| Silent timezone fallbacks (`src/astro/varshaphal.py:273`, `src/export/markdown.py:250-251`, `src/astro/time_utils.py:179-195`) | Unrecognized or failing `ZoneInfo` lookups silently fall back to `timezone.utc` (`varshaphal.py`), `Asia/Kolkata` (`markdown.py`), or IST/UTC `"manual"` (`time_utils.py`) | Raise explicit validation errors on unknown timezones or surface fallback warnings in responses |
| Modules outside `src/api/routes` passing `allow_moshier=True` (`src/astro/varshaphal.py:203`, `src/events/generator.py:74`, `src/export/markdown.py:1426, 2515, 2536`, `src/export/pdf_service.py:144, 1540, 1559`, `src/market/journal.py:183`) | Export, Varshaphal, event, and journal helpers can silently initialize Swiss Ephemeris with Moshier analytical fallback even when `ALLOW_MOSHIER=false` is intended globally | Route engine creation through shared settings/dependency injection so `ALLOW_MOSHIER=false` is respected everywhere |

---

## 9. Risks

- **Open-source & commercial licensing**: `pyswisseph==2.10.3.2` carries **GNU Affero GPL v3 (`AGPLv3`)**, and `pymupdf` package metadata reports `Dual Licensed - GNU AFFERO GPL 3.0 or Artifex Commercial License`. `pyjhora==4.8.7` (`AGPLv3`) is listed in `pyproject.toml` and imported only inside `src/astro/jhora_adapter.py`, which is unimported anywhere else in `src/` or `tests/` — so `pyjhora` and `src/astro/jhora_adapter.py` can be removed to drop an AGPL dependency, alongside `lancedb` and `sentence-transformers` which are superseded by deterministic JSON rule lookup. Distributing a proprietary SaaS/hosted web server using `pyswisseph` or `pymupdf` under AGPL triggers source-disclosure obligations unless commercial licenses (e.g., Astrodienst Swiss Ephemeris Professional License and Artifex Commercial License) are obtained.
- **Birth-data privacy (DPDP Act)**: Kundali profiles contain personally identifiable information paired with exact birth datetime and geolocation. Under India's Digital Personal Data Protection (DPDP) Act, hosted multi-user deployment requires explicit consent workflows, encryption at rest/in transit, data deletion controls, and access isolation — none of which exist in the current local single-user SQLite file (`data/app.db`).
- **Market predictions & SEBI compliance**: Astrological market overlays or trading hypotheses could be misconstrued as investment advice if exposed publicly. In `ui/src/components/MarketPage.tsx:72`, the displayed `3,392 Tested | 0 Validated (FDR q < 0.05)` ledger badge is a static hardcoded UI placeholder rather than a computed backtest/FDR result; any future quantitative outputs must stay strictly labeled for internal research/backtesting use only and never as buy/sell recommendations under SEBI regulations.
- **Multi-user hosting readiness**: Moving from local desktop use to a shared server requires authentication/login, replacing local `SQLite`/`DuckDB` file paths with `PostgreSQL` + row-level isolation, `HTTPS`/TLS, request rate limiting, and worker isolation for heavy Playwright PDF generation.

---

## 10. Roadmap

1. **Phase 1 — Classical Knowledge Base Extraction (Schema v2.0)**: Complete Schema v2.0 JSON rule extractions across BPHS (Ch. 24, 34, 35–42), Phaladeepika, Bhrigu Nandi Nadi, and Prashnatantra with canonical 16-tag domain vocabulary and conversational Hindi (`_hi`) overlays.
2. **Phase 2 — Deterministic Rule Engine & Calculation Hardening**: Build `src/astro/rule_engine.py` (deterministic Natal & Prashna rule matcher) and harden the calculation engine (`ALLOW_MOSHIER=false` enforcement across all modules, structured logging replacing bare `except: pass`, `yuddha_bala`, `Panchadha Maitri` varga dignity, `oxlint` fixes, missing `pytest` coverage, and dead-code/dependency cleanup including `pyjhora`, `lancedb`, and `sentence-transformers`).
3. **Phase 3 — Google ADK Conversational Jyotisha Advisor**: Build the Google ADK Conversational Jyotisha Advisor (`google-adk` + `FunctionTool`s + `SQLite` `DatabaseSessionService` with Pinned Chart DNA) and the mobile-first "Ask Jyotisha Advisor" UI chat drawer.
4. **Phase 4 — Market Research & Hosting/Licensing Hardening**: Implement preregistered FDR-controlled Market Research pipelines (replacing the static placeholder badge in `MarketPage.tsx:72`) and multi-user hosting/licensing hardening (`AGPLv3` commercial licenses, DPDP compliance, auth, `PostgreSQL`, `HTTPS`).
