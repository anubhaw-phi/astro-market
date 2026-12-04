# Comprehensive QA & Edge-Case Audit Report

**Audit Date:** `2026-12-04`  
**Branch:** `main`  
**Scope:** Backend Mathematical & Astrological Engines (Modules A–F across 5 diverse charts) + Full Frontend E2E Browser Audit (Headless Microsoft Edge via Playwright).

---

## 1. Executive Summary

| Metric | Result |
| :--- | :--- |
| **Test Charts Audited** | 5 (`Standard Indian 1995`, `Pre-1970 Historical 1955`, `Southern Hemisphere Sydney 1990`, `High-Latitude DST London 1988`, `Zero-Hour Midnight Mumbai 2000`) |
| **Backend Automated Tests** | **24 / 24 Passed** (`tests/test_comprehensive_qa.py`, `tests/test_workbench_service.py`, `tests/test_shadbala_and_exports.py`, `tests/test_bphs_reference.py`) |
| **Frontend Build (`tsc -b && vite build`)** | **Passed** (`0` TypeScript errors) |
| **Headless Edge E2E Audit** | **Passed** (`page_errors=0`, `console_errors=0`, `api_failures=0`, zero `NaN`/`undefined` DOM leaks) |
| **Bugs Discovered & Fixed** | **3** (`BUG-001`, `BUG-002`, `BUG-003`) — all fixed and verified |

---

## 2. Module-by-Module Test Matrix

| Module | Coverage & Invariants Verified | Status |
| :--- | :--- | :---: |
| **A. Kundali, Vargas (`D1–D60`) & Sripati Chalit** | All 16 Vargas (`D1`–`D60`) valid signs & 9 planets; Sripati cusps strictly increasing mod 360°; Chalit shifts match cusp arcs across Northern & Southern hemispheres and DST transitions | **PASS** |
| **B. Shadbala, Ishta/Kashta & Chaya Grahas** | `Sthana + Dig + Kaala + Cheshta + Naisargika + Drik == Total Virupas` (`≤ 0.15`); `0 ≤ Ishta, Kashta ≤ 60`; Rahu/Ketu 4-pillar composite `0–100%` & `Ishta/Kashta == None` | **PASS** |
| **C. Bhava Bala & Ashtakavarga** | `Bhavadhipati + Bhavdig + Bhavdrishti == Total Virupas`; `Total SAV == 337`; every BAV cell in `0..8`; `Rashi Pinda + Graha Pinda == Shodhya Pinda` | **PASS** |
| **D. Panchanga, Dashas, Sade Sati, Varshaphal & Gochar** | Sunrise/Sunset local calendar date accuracy; Vedic Vara Sunrise-to-Sunrise rule; non-overlapping Dasha trees; `Varshaphal` (`0–15 pts`), `Gochar` (`0–25 pts`), Nadi `±3°` orbs | **FIXED & PASS** |
| **E. Single-Glance Workbench & BPHS Reference** | All 13 Life-Area pills (`Overview`, `H1–H12`), Chart A/B toggles & mutual exclusions, 5 Step-6 modals, Location modal, Sade Sati `Prev/Active/Next`, `BphsReference` (`12 Bhavas`, `9 Grahas`) | **PASS** |
| **F. Full Audit (`.md`), Standard Markdown & PDF Exports** | `GET /api/charts/{id}/full-audit-markdown`, `POST /api/v1/export/markdown`, `POST /api/v1/export/pdf` (including pre-1970 charts & Windows Edge/Chrome fallback) | **FIXED & PASS** |
| **G. Secondary Top-Level Tabs** | `Dashas`, `Ashtakavarga`, `Strength`, `Yogas`, `Varshaphal`, `Chakras` (`Kota` & `Sarvatobhadra`), `Compare`, `Jyotisha Reference` | **PASS** |
| **H. E2E Browser Stability** | `pageerror`, `console.error`, HTTP `>= 400` responses, and `NaN` / `undefined` DOM text checks across all tabs and modals | **PASS** |

---

## 3. Detailed Bug Log

### `BUG-001` — Sunrise/Sunset & Vedic Vara Midnight UTC Boundary Mismatch
- **Severity:** High
- **Module:** `src/astro/panchanga_s5.py` (`calculate_solar_times`, `calculate_comprehensive_panchanga`)
- **Reproduction Steps:**
  1. Compute Panchanga for `2000-01-01 00:01:00 Asia/Kolkata` (`1999-12-31 18:31:00 UTC`, Mumbai `19.0760, 72.8777`).
  2. Observe `solar_times.sunrise_local` returned `1999-12-31 07:11:14` (previous day's sunrise) and `vara.name_en` returned `Saturday` (civil weekday) instead of `Friday` (Vedic Sunrise-to-Sunrise weekday).
- **Root Cause:** `calculate_solar_times` computed `jd_0h = swe.julday(dt_utc.year, dt_utc.month, dt_utc.day, 0.0)` using `dt_utc` instead of the local calendar date's midnight converted to UTC, and `vara_idx` used `dt_local.weekday()` without checking whether `dt_utc < sunrise_utc`.
- **Fix Applied:**
  - Updated `calculate_solar_times` to derive `jd_0h` from `local_midnight_utc = datetime(dt_local.year, dt_local.month, dt_local.day, 0, 0, 0, tzinfo=tz).astimezone(timezone.utc)`.
  - Updated `calculate_comprehensive_panchanga` to roll `vedic_dt` back 1 day when `dt_utc < sunrise_dt` so Vedic Vara follows Sunrise-to-Sunrise.
- **Verification:** `test_modules_a_to_e_invariants[chart_5_midnight]` in `tests/test_comprehensive_qa.py` asserts `sunrise_local.startswith("2000-01-01 07:")` and `vara.name_en == "Friday"` — **Passed**.

### `BUG-002` — PDF Export Crash (`500`) on Pre-1970 Births When Yogini/Chara Cycle Is `None`
- **Severity:** High
- **Module:** `src/export/pdf_service.py` (`build_print_document_html`)
- **Reproduction Steps:**
  1. Create a chart with birth date `1955-08-15 08:30 IST` and call `POST /api/v1/export/pdf` with `preset="basic"`.
  2. Observe HTTP `500`: `'NoneType' object has no attribute 'start_utc'`.
- **Root Cause:** When `cur_y_md` (36-year Yogini cycle) or `cur_c_md` (Chara cycle) was `None` at the evaluation date (`2026`, age 71), `pdf_service.py` guarded `cur_y_md.end_utc` with `if cur_y_md else ''` but accessed `cur_y_md.start_utc` unguarded.
- **Fix Applied:** Added explicit `if cur_y_md else "—"` and `if cur_c_md else "—"` guards via `y_span_str` and `c_span_str`.
- **Verification:** `test_bphs_reference_and_exports_module_f` in `tests/test_comprehensive_qa.py` generates a valid `%PDF` for `1955-08-15` with HTTP `200` — **Passed**.

### `BUG-003` — PDF Export Crash (`500`) on Windows When Playwright Bundled Shell Is Absent
- **Severity:** Medium
- **Module:** `src/export/pdf_service.py` (`generate_pdf_from_html`)
- **Reproduction Steps:**
  1. Call `POST /api/v1/export/pdf` on a Windows host where Microsoft Edge is installed but Playwright's `chrome-headless-shell.exe` was not separately downloaded.
  2. Observe HTTP `500`: `Executable doesn't exist at .../chrome-headless-shell.exe`.
- **Root Cause:** `generate_pdf_from_html` called `p.chromium.launch(headless=True)` without falling back to system `channel="msedge"` or `channel="chrome"`.
- **Fix Applied:** Added a clean launch fallback sequence (`default` → `channel="msedge"` → `channel="chrome"`) in `generate_pdf_from_html`.
- **Verification:** `test_bphs_reference_and_exports_module_f` in `tests/test_comprehensive_qa.py` completes PDF rendering via Edge and returns HTTP `200` (`%PDF`) — **Passed**.
