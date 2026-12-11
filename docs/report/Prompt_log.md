# Prompt Log

## TASK R-A Ground-Truth Inventory and Per-File Test Execution

- Performed read-only ground-truth inventory of the codebase (`src/`, `src/api/routes/`, `ui/src/components/`, `tests/`, `config/`, `sql/`, `data/`, `uv.lock`, `ui/package-lock.json`).
- Verified all 5 test files in `tests/` (`test_bphs_reference.py`: 8 passed, `test_comprehensive_qa.py`: 7 passed, `test_hi_localization.py`: 2 passed, `test_shadbala_and_exports.py`: 6 passed, `test_workbench_service.py`: 4 passed; 27 total) sequentially with a hard 120s timeout and temporary `APP_DB_PATH` databases without modifying `data/app.db`.
- Checked Python module imports (86 OK, 1 failed: `src.market.sweeper` missing `scripts`), FastAPI startup (`GET /` and `GET /api/v1/health` 200 OK), and UI production build (`tsc -b && vite build` succeeded in 386ms).
- Cataloged missing referenced files/directories (`data/ephe`, `scripts/*`, `data/duckdb/astro_features.duckdb`, `data/market/market.duckdb`, `data/events`, `screenshots/`, `docs/screens/`), dead/unimported Python and UI modules, and status of all 16 requested feature areas. No code files were modified.

## TASK R-A2 Verification of R-A Claims

- Inspected `app.routes` on `src.api.main:app` (both raw objects and expanded `_IncludedRouter` children + live `TestClient` `/openapi.json`): `app.routes` holds 27 top-level objects (22 `_IncludedRouter`, 4 docs/schema `Route`, 1 `/` `APIRoute`) which expand to **101** `(method, path)` pairs (**93** application method+path pairs across **84** unique paths and **81** distinct handler functions, plus **8** built-in docs/schema `GET`/`HEAD` routes); explained the R-A `71` count gap.
- Recorded `data/app.db` size and SHA-256 before and after running the full `pytest` suite (27 passed across 5 files) without `APP_DB_PATH`; verified `data/app.db` was completely unchanged and no `-wal` or `-shm` files were created.
- Conducted a paths-only privacy scan across tracked and untracked files, printed `.gitignore` and `git ls-files` coverage for `data/`, `tests/`, and `docs/`, and verified `data/*.txt` classical texts are untracked. No code files were modified and no birth data was logged.

## TASK R-A3 Remove Real Personal Data from Tracked Files

- Replaced real personal identifiers and chart coordinates in `README.md`, `tests/test_comprehensive_qa.py` (renamed the old personal test id to `chart_1_synthetic` with `"Test Native"` and a public city), and `tests/test_workbench_service.py` without modifying any test assertions or git history.
- Renamed the old personal audit file to `docs/audit_report_synthetic.md` via `git mv` and regenerated its contents using `build_full_audit_markdown` on the synthetic chart.
- Added `data/BhriguNandi_Nadi.txt` and `data/Phaldipika.txt` to `.gitignore` while keeping both files on disk.
- Re-ran the full pytest suite against a temporary `APP_DB_PATH` (`27 passed, 1 warning in 37.34s`), verified `data/app.db` SHA-256 remained unchanged, and verified zero tracked files contain real personal tokens.

## TASK R-A3b Verify Privacy Fix and Commit

- Audited all assertions in `tests/test_workbench_service.py` (63 assertions) and `tests/test_comprehensive_qa.py` (46 assertions), classifying each as a fixed value or a self-consistency rule.
- Verified `docs/audit_report_synthetic.md` had used `true_node` and regenerated it using `mean_node` (approved default), then re-ran all 27 pytest tests against a temporary `APP_DB_PATH` (`27 passed, 1 warning in 49.34s`).
- Reviewed `chart_2` through `chart_5` in `tests/test_comprehensive_qa.py` by label and place only (all invented/historical/public).
- Added `data/nadi/`, `data/phaladeepika/`, and `data/prashna/` to `.gitignore`.
- Created one local git commit (`Replace personal data with synthetic chart; ignore book texts`) without pushing and without touching `data/app.db`.

## TASK R-A4 Restore Swiss Ephemeris Data Files

- Created `scripts/download_ephemeris.py` to download `sepl_18.se1`, `semo_18.se1`, and `seas_18.se1` from official Swiss Ephemeris mirrors into `data/ephe/`, skip existing files, print sizes and SHA-256 digests, verify against `data/ephe/CHECKSUMS.txt`, and print cross-platform manual instructions if network is blocked.
- Downloaded all 3 `.se1` files into `data/ephe/` and generated `data/ephe/CHECKSUMS.txt` (trackable in git while `.se1` files remain gitignored).
- Set `ALLOW_MOSHIER=false` in `.env` (matching `.env.example` and `config/default_settings.yaml`), added startup ephemeris validation in `src/api/main.py`, and updated `src/api/routes/health.py` to report `ephemeris_mode` (`"swiss_files"` or `"moshier"`), `ephe_path`, and per-file presence in `ephe_files`.
- Verified normal startup (`swiss_files`), loud startup failure when ephemeris path is missing (`EphemerisMissingError`, exit code 3), and Moshier mode response when `ALLOW_MOSHIER=true`; computed Moshier vs Swiss arc-second differences on the synthetic chart only.
- Created `docs/SETUP.md` (linked from `README.md`) covering Windows PowerShell and macOS Terminal setup, the Two-Machines determinism rule, and export/import chart transfer without git.
- Re-ran the full test suite with a temporary `APP_DB_PATH` (`27 passed, 1 warning in 9.96s`); left `data/app.db` untouched and left changes uncommitted for review.

## TASK R-A3c Neutral Test Name and Tracked File Year Scan

- Renamed the remaining age-tagged Yogini/Chara test function in `tests/test_comprehensive_qa.py` to `test_yogini_and_chara_active_in_2026_synthetic` without changing its assertions or input data.
- Scanned all tracked files (excluding `config/reference_charts.yaml`, `uv.lock`, and `ui/package-lock.json`) for test names, IDs, labels, comments, and filenames containing a 4-digit historical/epoch year in the target range (`47` line/path hits cataloged by `file:line | kind` without editing them).
- Executed the full pytest suite against a temporary `APP_DB_PATH` (`27 passed, 1 warning in 31.28s`) with `data/app.db` untouched.
- Committed `tests/test_comprehensive_qa.py` locally with commit message `"Neutral test name"` (no push; R-A4 working-tree edits left uncommitted for review).

## TASK R-A4b Finish Ephemeris Setup and Track Prompt Log

- Created shared `src/api/dependencies.py` (`get_ephe_settings`, `get_engine`) reading `EPHE_PATH` and `ALLOW_MOSHIER` (defaulting `ALLOW_MOSHIER` to `false`), removed hardcoded `allow_moshier=True` from all 16 `get_engine()` definitions and `kundalis.py`, and shared settings with `src/api/main.py` and `src/api/routes/health.py`.
- Confirmed `test_ephe_startup.py` was only a scratch script and did not exist in `tests/`; added `tests/test_ephemeris_health.py` with 5 tests covering (a) missing ephe + `ALLOW_MOSHIER=false` startup failure, (b) missing ephe + `ALLOW_MOSHIER=true` health `"moshier"`, (c) present files health `"swiss_files"`, (d) route call failing loudly with `EphemerisMissingError` when files are missing and `ALLOW_MOSHIER=false`, and (e) verifying the normal test suite runs in Swiss files mode (`swieph` / `swiss_files`).
- Executed the full 32-test pytest suite against a temporary `APP_DB_PATH` (`32 passed, 1 warning in 10.25s`) with `data/app.db` untouched.
- Committed all R-A4 and R-A4b changes in `"Enforce Swiss ephemeris files, health check, setup guide"`, then verified `docs/SETUP.md` end-to-end on Windows PowerShell in a fresh temporary clone (macOS steps were not run on this Windows host).
- Appended this entry and committed `docs/report/Prompt_log.md` under `"Track prompt log"` (no push).

## TASK F-1 Fix Three Known Bugs and Scan Silent Swallowing

- **Bug 1 (`src/astro/compare.py`, `tests/test_compare_bugs.py`)**: Fixed `compute_charakarakas` input tuple shape and `.assignments` lookup so Chara Karakas and Arudha Padas render; fixed `SadeSatiPeriod.phase_name_en` access so active Sade Sati and transit rows render; removed the forced `+6` Ketu divisional sign override so Ketu matches `build_shodashavarga_state`; replaced silent `except Exception: pass` blocks with logging and a `warnings` list on `ChartCompareResult`. Committed separately.
- **Bug 2 (`src/api/routes/compare.py`, `tests/test_compare_route_naive_tz.py`)**: Imported `datetime.timezone` so legacy naive `datetime_utc` rows (`tzinfo is None`) do not raise `NameError`. Committed separately.
- **Bug 3 (`src/api/routes/panchang.py`, `tests/test_panchang_export.py`)**: Added `kundali_id`, `db`, and `engine` parameters to `export_panchang` and passed them to `get_panchang_day` in `mode=day`; tested `day` and `month` modes across both `csv` and `markdown` formats. Committed separately.
- Scanned `src/` for remaining silent `except Exception: pass` and unlogged fallback handlers without modifying them.
- Executed full 38-test suite against a temporary `APP_DB_PATH` (`38 passed, 1 warning in 23.02s`) with `data/app.db` untouched.

## TASK F-2 Portable UTC Offset Formatting for Dasha Comparison

- Located all 16 `strftime("%:z")` calls in `src/astro/compare.py` (lines 1806–1891).
- Added a single shared portable helper `format_utc_offset_hhmm(dt, fmt=None)` in `src/astro/time_utils.py` producing `±HH:MM` (or `strftime(fmt) ±HH:MM`) across Python 3.11 on Windows, macOS, and Linux, and replaced all 16 `"%:z"` calls in `src/astro/compare.py`.
- Added `tests/test_compare_dasha_offset.py` testing offsets `+05:30`, `-03:30`, and `+00:00`, plus asserting `res.dasha_comparison is not None` and `res.warnings == []` across all compare sections.
- Executed the full 40-test pytest suite against a temporary `APP_DB_PATH` (`40 passed, 1 warning in 14.26s`) with `data/app.db` untouched, and made one local commit (no push).

## TASK Item 7 Missing-Chromium Handling for PDF Export

- Simulated missing Chromium without uninstalling anything using a nonexistent `PLAYWRIGHT_BROWSERS_PATH` and failing Playwright browser launches; observed today's behavior (`200` fallback to Edge when `PLAYWRIGHT_BROWSERS_PATH` alone pointed to a nonexistent path on Windows, and `500` `{"detail":"PDF generation failed: BrowserType.launch: Executable doesn't exist..."}` when no fallback browser could launch).
- Added `CHROMIUM_MISSING_MESSAGE` and `ChromiumMissingError` in `src/export/pdf_service.py` (skipping system Edge/Chrome fallback when `PLAYWRIGHT_BROWSERS_PATH` explicitly points to a nonexistent path, and raising `ChromiumMissingError` whenever no Chromium browser can launch), and mapped `ChromiumMissingError` to HTTP `503` in `src/api/routes/export.py` (`POST /api/v1/export/pdf`) and `src/api/routes/compare.py` (`GET /api/v1/compare/pdf` / `/api/v1/kundalis/compare/pdf`).
- Added `tests/test_pdf_missing_chromium.py` (3 tests covering missing `PLAYWRIGHT_BROWSERS_PATH`, all-launch-failure 503, and verifying `/api/v1/health` + `POST /api/v1/export/html` keep working without Chromium); captured raw failing-before output (`2 failed, 1 passed`) and passing-after output (`3 passed`).
- Added `"PDF export on restricted networks"` heading with the exact instruction to `docs/SETUP.md`.
- Verified the full 43-test suite passes against a temporary `APP_DB_PATH` (`43 passed, 1 warning in 12.60s`) with `data/app.db` untouched.

## TASK R-B Client and Technical Review Report

- Committed pending Item 7 changes (`src/export/pdf_service.py`, `src/api/routes/export.py`, `src/api/routes/compare.py`, `tests/test_pdf_missing_chromium.py`, `docs/SETUP.md`, `docs/report/Prompt_log.md`) under commit `"Clear 503 when Chromium is missing"`.
- Re-ran verification commands cleanly: `uv run pytest --collect-only -q` (`43` tests across `11` files), full pytest suite with temporary `APP_DB_PATH` (`43 passed, 1 warning in 13.61s`), live `/openapi.json` (`84` paths, `93` HTTP operations across `22` tags + root), `/api/v1/health` (`swiss_files` active), `ui/` Vite build (`1,963` modules in `1.38s`) and `oxlint` (`26` errors, `77` warnings across `43` files), top-level folder file/LOC inventory, dependency license inspection (`AGPLv3` on `pyswisseph`/`pyjhora`, dual license on `pymupdf`), silent `except Exception: pass` scan (`24` blocks across `src/`), and Swiss vs Moshier arc-second delta on the synthetic chart only.
- Authored `docs/report/CLIENT_REPORT.md` covering all 10 required sections with zero personal data, zero path usernames, and zero `[?]` markers.
- Ran automated read-only PII/username/birth-data scan against `docs/report/CLIENT_REPORT.md` (`PASS`), left `data/app.db` untouched, and committed `docs/report/CLIENT_REPORT.md` (`"Add client report"`).

## TASK R-B2 Client Report Evidence Audit and Corrections

- Audited every `"Verified"` row in Section 3 against the actual assertions in all 11 files in `tests/`, fixed overbroad or inaccurate test citations (including Ashtottari returning applicability only and `MarketPage.tsx` `3,392 Tested | 0 Validated` being a hardcoded UI placeholder), downgraded unasserted engines (`Varshaphal`, `Sarvatobhadra and Kota`, `Muhurta`), and replaced Confidence labels with the three standardized levels (`Verified: internal consistency only`, `Verified: independent reference`, `Not verified`).
- Verified 8 calculation engine limits directly in `src/` with `file:line` citations and added a `Known limits of the calculation engine` table to Section 8 alongside the rewritten intermittent `POST /api/v1/export/pdf` HTTP `500` note.
- Updated Section 1 (noting macOS setup is unverified) and Section 9 (documenting unused `pyjhora` imports and `pymupdf` metadata licence); verified `NO MATCH` against `data/app.db` without modifying it.
- Redacted legacy personal test/audit identifiers in R-A3 lines of `docs/report/Prompt_log.md` and rescanned all git-tracked files (`PASS`).

## TASK R-C Classical Rule Engine, Yoga Citation Audit, and Google ADK Advisor

- Updated `docs/report/CLIENT_REPORT.md` to reflect the Deterministic Classical Rule Engine + Google ADK Conversational Advisor architecture and 4-phase roadmap.
- Built `src/astro/rule_engine.py` (`load_rule_corpus`, `detect_domains`, `match_rules`, `RULE_EVALUATORS` registry, structured `filters`, `direct`/`chart_context`/`classical_only` buckets with caps and pair de-duplication, `query_classical_rules`, `GEMINI_RULES_INSTRUCTIONS`) and wired `POST /api/v1/rules/match` in `src/api/routes/bphs.py`, with unit/API tests in `tests/test_rule_engine.py`.
- Audited `src/astro/yogas.py` citations (`source_status`, `source_quote = None` for unverified yogas/doshas, Neecha Bhanga `is_conjunct` vs `has_drishti`) and fixed `None` `source_quote` handling in `src/export/markdown.py` and `ui/src/components/YogasTab.tsx`, with tests in `tests/test_shadbala_and_exports.py`.
- Created `src/astro/chart_facts.py` (`get_chart_facts`, `build_rule_chart`) with `tests/test_chart_facts.py` and `src/astro/adk_advisor.py` (Google ADK `Agent` wired to `docs/adk_kundali_analysis_playbook_v0.1.md`, `chart_provider`, and structured tool-call logging) with `tests/test_adk_advisor.py`; updated `docs/SETUP.md` for `google-adk` and optional `GOOGLE_API_KEY`.
- Audited yoga citations and data usage (`docs/YOGA_IMPLEMENTATION.md`, `docs/DATA_USAGE.md`, `docs/YOGA_COVERAGE.md`); installed structured `data/phaladeepika/` (`pd_verses_ch01-05.json` through `pd_verses_ch23-28.json`, `pd_yogas.json`) and `data/nadi/` (`nadi_rules.json`, `nadi_v1_verses.json`, `nadi_v2_sutras.json`).
- Built `scripts/build_places_db.py` (GeoNames `IN.txt` + `cities500.txt` + `admin1CodesASCII.txt` + `admin2Codes.txt`, 35 km `PPLA3`/`PPLA4`/`ADM3` block/tehsil fallback), added hybrid place search (`auto` | `local` | `online` via Photon) with 10 km radius deduplication and coordinate disambiguation in `src/storage/places_db.py`, `src/api/routes/places.py`, `src/api/schemas.py`, `ui/src/components/NewKundaliDialog.tsx`, `tests/test_places.py`, and `docs/SETUP.md` (`1ed93a1`).
