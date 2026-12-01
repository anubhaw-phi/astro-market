# Astro-Market Research Engine

A local-first, high-precision Vedic Astrology & Quantitative Market Research Engine running locally on macOS (Apple Silicon native). Built with Swiss Ephemeris (`pyswisseph`), PyJHora oracle validation, FastAPI backend, React + TypeScript frontend, DuckDB feature tables, SQLite application storage, and partitioned Parquet event logs.

---

## 1. Project Overview & Two Modes

The system operates on **one unified astrological engine with two specialized modes**:

| | **Human Mode** (Kundali Workbench) | **Market Mode** (Quantitative Research) |
|---|---|---|
| **Purpose** | Help read, analyze, compare, and print Vedic birth charts | Empirically study financial markets with astro + technical indicators |
| **Screens** | Kundali Workbench, Vargas (D1..D60), Dashas, Ashtakavarga, Transits/Gochar, Strength (Shadbala & Bhava Bala), Yogas & Doshas, Chakras (Sarvatobhadra & Kota), Varshaphal, Synastry/Compare (6 views), Print/PDF Export | Interactive price charts with astro overlays, forward astro calendar, Sarvatobhadra by date, mundane ingresses & eclipses, backtest hypothesis lab, trade journal |
| **Philosophy** | Classical textual fidelity (cited verses from BPHS, Phaladeepika, Saravali, Mansagari); zero invented astrology | Statistics first: preregistered hypotheses, circular permutation nulls, $N_{\text{eff}}$, cumulative Benjamini-Hochberg FDR correction. "No edge" is an accepted and verified result. |

---

## 2. What Is Implemented

### A. Core Astronomical & Natal Calculation Engine (`src/astro/`)
- **AstroEngine Facade (`src/astro/core.py`, `src/astro/core_chart.py`)**: High-precision Swiss Ephemeris calculations for all 9 classical Grahas (Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu, Ketu) plus Lagna (Ascendant).
- **Lunar Nodes**: Configurable Mean Node vs. True Node. Mean node strictly retrograde; True node tracks physical motion; neither node can be combust; Ketu is mathematically locked to Rahu + 180° with equal speed.
- **House Systems**: Whole-Sign houses as natal default; Sripati Bhava Chalit cusps, spans (Arambha, Madhya, Sandhi), and planet shift directions (`src/astro/bhava_chalit.py`).
- **5-Limb Vedic Panchanga (`src/astro/panchanga_s5.py`)**: Vara, Tithi, Nakshatra, Yoga, Karana (complete 60-part classical cycle), plus Masa, Samvatsara, Ritu, Ayana, solar sankrantis, and accurate sunrise/sunset.
- **Divisional Charts (Shodashavarga D1..D60, `src/astro/vargas.py`)**: All 16 Parashari divisional charts (D1, D2, D3, D4, D7, D9, D10, D12, D16, D20, D24, D27, D30, D40, D45, D60) with Vargottama detection, divisional dignity evaluation, and 20-point Vimshopaka Bala calculation.
- **Ashtakavarga System (`src/astro/ashtakavarga.py`)**: Complete 8-body Bhinna Ashtakavarga (BAV), Sarvashtakavarga (SAV, grand sum 337 bindus), 8x12 Prastara contributor matrices, Trikona Shodhana, Ekadhipatya Shodhana, and Shodhya Pindas.
- **Dasha Systems (`src/astro/dasha.py`, `src/astro/dasha_systems.py`)**:
  - **Vimshottari Dasha**: Full 6-level rational integer hierarchy (MD > AD > PD > SD > Pranadasha > Dehadasha) with exact parent-sum continuity and configurable year length (365.25d Solar vs. 360d Savana).
  - **Yogini Dasha**: Complete 36-year repeating 8-goddess cycle (Mangala to Sankata) with sub-periods.
  - **Jaimini Chara Dasha**: K.N. Rao method with directional rashi progression.
  - **Ashtottari Dasha**: 108-year cycle applicability evaluation.
- **Planetary Strength (`src/astro/shadbala.py`)**: Classical 6-fold Shadbala (Sthana Bala, Dik Bala, Kala Bala, Chesta Bala, Naisargika Bala, Drik Bala) in Virupas and Rupas, minimum requirements ratio, strength rankings, and 12-house Bhava Bala.
- **Classical Yogas & Doshas (`src/astro/yogas.py`)**: Evaluates canonical yogas (Gaja Kesari, Vipareeta, Neecha Bhanga, Parivartana, Raja, Dhana, etc.) cited from BPHS, Phaladeepika, and Saravali; evaluates classical doshas (Manglik, Kalasarpa, Sade Sati) with classical cancellation conditions.
- **Chakras (`src/astro/chakra/`)**:
  - **Sarvatobhadra Chakra**: 81-cell (9x9) nakshatra-rashi-vowel grid, 3-ray vedha calculations (front, left, right), and 9 sensitive star evaluations including Abhijit.
  - **Kota Chakra**: 4 concentric fortress rings (Stambha, Durgantara, Prakaara, Baahya), Kota Lord and Kota Paala calculation.
- **Varshaphal / Annual Solar Return (`src/astro/varshaphal.py`)**: Solar return epoch search via root-finding, Varsha Lagna, Varsha Moon, Muntha, Varsheshwara (Panchadhikari evaluation), Mudda Dasha, and Tajika Yogas (Ithasala, Ishrafa, Kamboola).
- **Jaimini Karakas & Arudha Padas (`src/astro/karakas.py`, `src/astro/arudhas.py`)**: 7 and 8 Chara Karakas, Sthira Karakas, and Arudha Padas (A1..A12, AL, UL) with classical rider exceptions.

### B. Synastry & Chart Comparison Workbench (`src/astro/compare.py`, `ui/src/components/CompareTab.tsx`)
- **6 Dedicated Comparison Views**:
  1. **Charts View**: Dual side-by-side North/South Indian charts (max 420px, responsive stack under 800px) with independent 16-varga selectors and planet position tables.
  2. **Placements View**: "Chart B in Chart A's houses" and "Chart A in Chart B's houses" tables with reference chart headings and zero bare "House" labels.
  3. **Aspects View**: Inter-chart Parashari Drishti table with exact angular separation and orb filters, plus mutual house placement table.
  4. **Dashas View**: Side-by-side Vimshottari MD > AD > PD > SD as-of lineage and next 2 upcoming Mahadashas.
  5. **Ashtakavarga View**: Side-by-side North Indian SAV/BAV wheels in own-Lagna frames, total bindu verification (SAV = 337), and house-by-house difference toggle.
  6. **Strength View**: Side-by-side Shadbala bars in Rupas with minimum requirement markers, virupas, ratio, rank, and Bhava Bala.
- **Compare Markdown Exporter (`src/export/markdown.py`)**:
  - **Full Profile**: Comprehensive export with 35 detailed sections per chart (>300k characters, 168 tables, 0 errors).
  - **Reading Profile**: Streamlined LLM-ready format strictly adhering to $\le 100\text{k}$ characters hard cap (96.9k synthetic, 98.5k long names) with collapsed varga sign matrices, active dasha lineage, and 0 table defects across 92 tables.
  - **Custom Profile**: Checklist selector exporting only user-selected analytical groups.
  - **SHARE Profile**: Anonymizes native names and places (0 grep leaks for private identifiers).

### C. PDF & Print Engine (`src/export/pdf_service.py`, `ui/src/components/PrintPageView.tsx`)
- Headless Chromium PDF export via Playwright.
- Three export presets: **Basic** (5 pages), **Custom** (3 pages), **All** (11–13 pages).
- Full Devanagari text shaping via HarfBuzz / Noto Sans Devanagari font.
- Print-optimized CSS with strict page-break control and zero table cell text clipping.

### D. Offline Geocoding & Local Database (`data/`)
- **Offline Place Search (`data/places.db`)**: 25 MB SQLite database derived from GeoNames with latitude, longitude, and historical timezone mappings.
- **Local Application Database (`data/app.db`)**: SQLite storage for saved kundalis, tags, custom folders, and atomic hot backup/restore.

### E. Quantitative Market Research Engine (`src/market/`, `src/events/`)
- **Partitioned Parquet Event Ledger (1900–2050)**: Pre-computed ingress, station, eclipse, and aspect events.
- **Multi-Snapshot Daily Feature Tables (DuckDB)**: 00:00 UTC, IST Noon, NSE Open (03:45 UTC), NSE Close (10:00 UTC), US Close (21:00 UTC).
- **Statistical Funnel & Preregistration (`docs/PREREGISTRATION.md`)**:
  - Look-ahead guards and circular/block permutation null baselines.
  - Cumulative Benjamini-Hochberg False Discovery Rate (BH-FDR) tracker.
  - 30% locked hold-out sample untouched during rule discovery.

---

## 3. Known Bugs, Variants, and Unverified Items `[?]`

In accordance with project principles, items lacking physical reference verification or mathematical proof remain marked `[?]`:

1. **Market Predictability Finding**:
   - **Result**: In rigorous backtests across 3,392 classical and technical rule combinations (Moon phases, tithis, ingresses, eclipses, aspect perfections on gold, silver, WTI, DXY, and Nifty from 2007 to present), **0 rules survive FDR correction**. No predictive edge exists in naive astrological market rules. Market features remain strictly exploratory.
2. **Ashtottari Dasha Applicability**:
   - Classical variant exists regarding whether Rahu must be in a Kendra/Trikona from Lagnesha (`rahu_kendra_trikona`) or not in Lagna (`rahu_non_kendra`). Flagged `[?]` pending owner review.
3. **Shodhya Pinda Multipliers**:
   - Classical texts cite two variations of rashi/graha multipliers for final Shodhya Pinda calculation. Labeled `[?]` pending owner golden chart sign-off.
4. **14 Higher Divisional Charts (D2..D60)**:
   - D1 and D9 are fully verified against AstroSage goldens. The remaining 14 vargas match PyJHora 100% across all coordinates, but await physical golden owner review.
5. **Allahabad 1889 Timezone Offset**:
   - Historical offset transition between LMT (+05:21:00) and Madras Time (+05:21:10) documented in `docs/TIMEZONES.md`.
6. **Shadbala Standards**:
   - Engine calculates classical 6-component virupas and rupas deterministically, labeled `"engine values; Shadbala unverified"` against manual classical goldens.

---

## 4. Setup & Running Locally

### Prerequisites
- macOS on Apple Silicon (`arm64`)
- Python 3.11+
- [uv](https://docs.astral.sh/uv/) (`brew install uv`)
- Node.js 20+

### One-Time Setup
```bash
# 1. Install backend dependencies in virtual environment
uv sync --all-extras

# 2. Verify environment and architecture
uv run python scripts/check_env.py

# 3. Download Swiss Ephemeris data files (.se1) to data/ephe/
uv run python scripts/download_ephemeris.py

# 4. Install frontend dependencies
npm --prefix ui install
```

### Starting the Application
```bash
# Terminal 1: Backend API (FastAPI on http://127.0.0.1:8000)
uv run uvicorn src.api.main:app --reload --host 127.0.0.1 --port 8000

# Terminal 2: Frontend Verification Dashboard (Vite on http://localhost:5173)
npm --prefix ui run dev
```

---

## 5. Running the Test Suite

The test suite consists of **285 automated tests** across unit, property, regression, and Playwright E2E suites:

```bash
# Run all tests
uv run pytest

# Run Compare & Markdown defect verification tests
uv run pytest tests/unit/test_compare_export_profiles.py tests/unit/test_compare_markdown_defects.py

# Run all Compare synastry suite tests (38 tests)
uv run pytest tests/unit/test_compare_*.py

# Run Playwright E2E layout tests (requires frontend running)
uv run pytest tests/e2e/
```

---

## 6. Project Architecture & Directory Structure

```text
├── config/             # Reference chart configurations & defaults
├── data/
│   ├── app.db          # Local SQLite database for saved kundalis & folders
│   ├── ephe/           # Swiss Ephemeris ephemeris files (*.se1)
│   ├── events/         # Partitioned Parquet event ledger (1900-2050)
│   ├── duckdb/         # Multi-snapshot daily astro feature tables
│   └── places.db       # Offline GeoNames search database (25 MB)
├── docs/               # Architecture specs, formulas, verification logs
│   ├── FORMULAS.md     # Classical astrological formulas and citations
│   ├── PROJECT_CONTEXT.md # Working rules and current project context
│   ├── PREREGISTRATION.md # Quantitative backtest preregistrations
│   ├── VERIFICATION.md # Comprehensive verification registry & table audits
│   └── roadmap.md      # Milestone log and implementation history
├── scripts/            # Verification, ingestion, and maintenance scripts
├── src/
│   ├── api/            # FastAPI routes, schemas, and REST endpoints
│   ├── astro/          # Core astrological engine, dashas, vargas, strength
│   │   └── chakra/     # Sarvatobhadra & Kota Chakra implementations
│   ├── export/         # Markdown, SVG, and Playwright PDF export services
│   ├── market/         # Quantitative market models and trade journal
│   └── storage/        # SQLite app.db and DuckDB store adapters
├── tests/              # 285 automated tests (unit, e2e, property, regression)
└── ui/                 # React 18 + Vite + TypeScript frontend workbench
```

---

## 7. Credits & Licenses
- **Swiss Ephemeris**: Planetary ephemeris computations powered by Swiss Ephemeris (`pyswisseph`).
- **GeoNames**: Geographical city data and administrative coordinates provided by [GeoNames](https://www.geonames.org/) under [CC-BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- **PyJHora**: Oracle cross-validation and benchmark comparisons.
