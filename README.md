# Astro-Market Research Engine

A local-first Vedic Astrology Workbench & Quantitative Market Research Engine powered by Swiss Ephemeris (`pyswisseph`), PyJHora validation, FastAPI, DuckDB, SQLite, and React 19 + Vite + TypeScript.

---

## 1. Quick Start (Fresh Clone)

See the full cross-platform checklist (Windows PowerShell & macOS Terminal), checksum verification, Two-Machines rule, and chart transfer guide in [`docs/SETUP.md`](docs/SETUP.md).

### Prerequisites
- Python `>= 3.11` (see [`pyproject.toml`](pyproject.toml))
- [`uv`](https://docs.astral.sh/uv/) (`brew install uv` on macOS)
- Node.js `20+` and `npm`

### One-Time Setup
```bash
git clone https://github.com/<your-username>/astro-market.git
cd astro-market

# 1. Optional environment file (set ALLOW_MOSHIER=true if not copying .se1 ephemeris files)
cp .env.example .env

# 2. Install Python dependencies into .venv (includes FastAPI, pyswisseph, duckdb, playwright)
uv sync

# 3. Install headless Chromium (required for PDF export endpoints)
uv run playwright install chromium

# 4. Install frontend dependencies
npm --prefix ui install
```

### Start Backend & Frontend
```bash
# Terminal 1 — FastAPI backend (http://127.0.0.1:8000, Swagger UI at /docs)
uv run uvicorn src.api.main:app --reload --host 127.0.0.1 --port 8000

# Terminal 2 — React/Vite frontend (http://localhost:5173, proxies /api -> http://127.0.0.1:8000)
npm --prefix ui run dev
```

Verify the backend health endpoint:
```bash
curl -s http://127.0.0.1:8000/api/v1/health
```

---

## 2. LLM Agent & Developer Bootstrap Reference

Use this section when an agent or developer needs to understand runtime state, verification commands, and conventions without scanning the entire repository.

### Gitignored Local Data & Runtime Behavior
Binary databases, personal charts, and ephemeris `.se1` assets are intentionally excluded in `.gitignore`. On a fresh clone:

| Path | Gitignored? | Behavior on Fresh Clone | Action Needed |
| :--- | :---: | :--- | :--- |
| `data/app.db` | Yes | Auto-created with empty tables (`kundalis`, `folders`, `tags`, `settings`, `trade_journals`, `trades`) via `src/storage/app_db.py` (`APP_DB_PATH` override supported). | None to boot; create charts in UI or restore a SQLite backup via `/api/v1/kundalis/restore`. |
| `data/duckdb/astro_features.duckdb` | Yes | Auto-initialized from `sql/schema.sql` via `src/storage/duckdb_store.py`. | None to boot. |
| `data/ephe/*.se1` | Yes | API routes instantiate `AstroEngine(..., allow_moshier=True)`, falling back automatically to Swiss Ephemeris analytical Moshier mode when `.se1` files are absent. | Optional: set `ALLOW_MOSHIER=true` in `.env` for direct scripts with default constructor, or place `.se1` files into `data/ephe/`. |
| `data/places.db` | Yes | Offline GeoNames SQLite DB (`PLACES_DB_PATH` override supported). When absent, `GET /api/v1/places` returns HTTP `503`. | Copy `data/places.db` for city autocomplete, or enter latitude/longitude manually (`GET /api/v1/places/timezone` still works via `timezonefinder`). |
| `data/market/market.duckdb` | Yes | Created on demand when ingesting OHLCV series in `src/market/ingest.py`. | Optional, only needed for market backtesting routes. |
| `config/personal_default.yaml` | Yes | Optional private default chart config (template at `config/personal_default.example.yaml`). | Optional. |

### Verification Commands
```bash
# Backend import & router count check
uv run python -c "from src.api.main import app; print('routes:', len(app.routes))"

# Frontend TypeScript check + production bundle (runs tsc -b && vite build)
npm --prefix ui run build

# Optional static lint report via oxlint (exits non-zero on pre-existing React effect/hook rules)
npm --prefix ui run lint
```

### Date & Export Conventions
- **Global Date Format**: `DD-MM-YYYY` (`DD-MM-YYYY HH:MM:SS` for timestamps) is enforced across all UI screens, date/datetime inputs (`ui/src/components/DateInputs.tsx`, `ui/src/utils/timezone.ts`), rendered HTML/PDF exports (`src/export/pdf_service.py`), Markdown exports (`src/export/markdown.py`), and Mundane local timestamps (`src/astro/mundane.py`).
- **API Input Formats**: Chart calculation payloads accept ISO datetimes cleanly on `/api/v1/chart`; frontend inputs present `DD-MM-YYYY` to the user and serialize appropriately.
- **LLM-Ready Markdown Exports**: `export_chart_to_markdown` emits YAML frontmatter fields (`date_format: 'DD-MM-YYYY'`, `datetime_format: 'DD-MM-YYYY HH:MM:SS'`, `date_format_note`), and both single-chart and comparison Markdown exports include explicit `Date Format Convention` metadata notes.

---

## 3. Application Modes & Screens

The UI runs from a single top navigation bar (`ui/src/components/Header.tsx`, `ui/src/App.tsx`):

| Mode / Area | Features |
| :--- | :--- |
| **Astrology Workbench** | **Overview** (D1, D9, Gochar / Bhava Chalit switcher, planetary positions, bhavas, dignity & 5-fold maitri, Jaimini karakas, special lagnas, upagrahas, complete Ashtakavarga BAV/SAV/Prastara/Shodhana/Pinda), **Dashas** (Vimshottari 6-level, Yogini, Jaimini Chara, Ashtottari), **Vargas** (D1..D60 + Vimshopaka Bala), **Strength** (Shadbala & Bhava Bala), **Yogas** (classical yogas & doshas), **Varshaphal** (annual Tajika solar return), **Chakras** (Sarvatobhadra & Kota), **Compare** (6-view synastry comparison + Markdown/PDF), **Export / Print** (HTML/PDF & LLM Markdown profiles) |
| **Panchang** | Daily 5-limb Panchanga (Tithi, Nakshatra, Yoga, Karana, Vara), sunrise/sunset, muhurat windows, monthly calendar, CSV export |
| **Mundane** | Top-level tabbed workbench (`ui/src/components/MundaneTab.tsx` + `src/astro/mundane.py`) for **12 Sun Ingresses (Sankrantis)**, **Solar/Lunar Eclipses**, and **Lunations (New/Full)** with observer location selection, North/South Indian chart rendering, and 9-graha tables |
| **Market** | Market feature exploration, hypothesis backtesting (`src/market/`), and trade journal (`ui/src/components/TradeJournal.tsx`) |

---

## 4. API Overview

FastAPI mounts all routers under `/api/v1` in [`src/api/main.py`](src/api/main.py):

- Core calculation & charts: `chart.py`, `vargas.py`, `dashas.py`, `ashtakavarga.py`, `strength.py`, `yogas.py`, `varshaphal.py`, `chakras.py`, `transits.py`
- Time, places & mundane: `panchang.py`, `mundane.py`, `places.py`, `events.py`, `reference.py`, `health.py`
- Persistence, comparison & exports: `kundalis.py`, `compare.py`, `export.py`
- Market research: `daily_features.py`, `trades.py`

Run the backend and open `http://127.0.0.1:8000/docs` for the interactive OpenAPI schema.

---

## 5. Repository Structure

```text
├── .env.example                 # Example environment variables (EPHE_PATH, ALLOW_MOSHIER, API_HOST/PORT)
├── pyproject.toml               # Python >= 3.11 project & dependencies (managed via uv)
├── uv.lock                      # Locked Python dependency graph
├── config/
│   ├── default_settings.yaml    # Engine defaults (ayanamsa, node mode, dasha year days)
│   ├── personal_default.example.yaml
│   └── reference_charts.yaml    # Public benchmark charts (NSE, BSE, India Independence)
├── sql/
│   └── schema.sql               # Portable DuckDB feature table schema
├── src/
│   ├── api/                     # FastAPI app (`main.py`), Pydantic `schemas.py`, and `routes/`
│   ├── astro/                   # Ephemeris facade, dashas, vargas, ashtakavarga, shadbala, yogas,
│   │                            # varshaphal, panchang, mundane, compare, bhava_chalit, chakra/
│   ├── core/                    # Low-level Swiss Ephemeris helpers & base types
│   ├── events/                  # Astronomical event generator & store
│   ├── export/                  # Markdown, SVG (`chart_svg.py`), and Playwright PDF (`pdf_service.py`)
│   ├── market/                  # Quantitative DSL, ingestion, backtest engine, sweeper, journal
│   └── storage/                 # SQLite (`app_db.py`), GeoNames (`places_db.py`), DuckDB (`duckdb_store.py`)
└── ui/                          # React 19 + Vite 8 + TypeScript 6 workbench
    ├── index.html
    ├── package.json
    ├── vite.config.ts           # Proxies `/api/*` to http://127.0.0.1:8000
    └── src/
        ├── App.tsx
        ├── components/          # Overview, Dashas, Vargas, Strength, Yogas, Varshaphal, Chakras,
        │                        # Compare, Panchang, Mundane, Market, DateInputs, North/South charts
        ├── i18n/                # English & Hindi translations
        ├── services/api.ts
        ├── styles/tokens.css
        ├── types/astro.ts
        └── utils/               # chartLayout.ts, timezone.ts (DD-MM-YYYY formatters & IANA zones)
```

---

## 6. Known Calculation Notes & Scope `[?]`

Items awaiting external physical/owner validation or marked exploratory remain tagged `[?]`:
1. **Market Research (`src/market/`)**: Empirical historical backtests across 3,392 classical/technical rule combinations found **0 rules surviving FDR correction**; market analytics are strictly exploratory.
2. **Engine Variants**: Ashtottari Dasha applicability (`rahu_kendra_trikona` vs `rahu_non_kendra`), Shodhya Pinda multiplier conventions, Shadbala component baselines, and higher divisional charts (`D2..D60`) remain marked `[?]` unless verified against an external owner reference chart.

---

## 7. Credits & Licenses
- **Swiss Ephemeris**: Planetary computations powered by Swiss Ephemeris (`pyswisseph`).
- **GeoNames**: Geographical city coordinates licensed under [CC-BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- **PyJHora**: Reference cross-validation library.
