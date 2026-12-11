# New Machine Setup & Multi-Machine Checklist

Follow this checklist step-by-step on any new Windows or macOS machine so that astronomical calculations match bit-for-bit across machines.

---

## 1. New Machine Checklist

### Step 1: Install `uv` and Node.js (`20+`)

**Windows (PowerShell):**
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
winget install OpenJS.NodeJS.LTS
```

**macOS (Terminal):**
```bash
brew install uv node@20
```

Verify both tools are on your `PATH`:
```bash
uv --version
node --version
```

---

### Step 2: Clone and Install Python Dependencies (`uv sync`)

**Windows (PowerShell) & macOS (Terminal):**
```bash
git clone <your-repo-url> astro-market
cd astro-market
uv sync
```
`uv sync` also installs `google-adk` for the Kundali Advisor (`src/astro/adk_advisor.py`).

*(Optional, for Playwright PDF export):*
```bash
uv run playwright install chromium
```

---

### Step 3: Install Frontend Dependencies (`npm install` in `ui/`)

**Windows (PowerShell):**
```powershell
Set-Location ui
npm install
# Note: if PowerShell blocks npm.ps1 due to ExecutionPolicy, run:
# npm.cmd install
Set-Location ..
```

**macOS (Terminal):**
```bash
cd ui && npm install && cd ..
```

---

### Step 4: Copy `.env.example` to `.env`

**Windows (PowerShell):**
```powershell
Copy-Item .env.example .env
```

**macOS (Terminal):**
```bash
cp .env.example .env
```

Confirm `.env` has `ALLOW_MOSHIER=false` and `EPHE_PATH=data/ephe` (default in `.env.example`).
*(Optional, for live Gemini calls in the Google ADK Kundali Advisor `src/astro/adk_advisor.py`):* set `GOOGLE_API_KEY=<your-gemini-api-key>` in `.env`. All deterministic calculations, exports, and `pytest` tests work offline without an API key.

---

### Step 5: Download Swiss Ephemeris Data Files (1800–2400 CE)

Downloads `sepl_18.se1`, `semo_18.se1`, and `seas_18.se1` into `data/ephe/`, skips any files already present, and checks them against `data/ephe/CHECKSUMS.txt`.

**Windows (PowerShell) & macOS (Terminal):**
```bash
uv run python scripts/download_ephemeris.py
```

If your network blocks GitHub/astro.com, the script prints the exact mirror URLs and target directory (`data/ephe/`) so you can copy the three `.se1` files manually and re-run the command to verify them.

---

### Step 5b: Build Offline Places Database (`data/places.db`, Optional)

`data/places.db` is gitignored (too large for git), so fresh clones can reproduce it locally using `scripts/build_places_db.py`. City autocomplete (`GET /api/v1/places`) supports three modes: `auto` (hybrid: local DB first, Photon online fallback when `< 3` local matches or DB missing), `local` (offline `data/places.db` only), and `online` (Photon geocoder only).

1. For full Indian + global city/town coverage, download `IN.zip`, `cities500.zip`, `admin1CodesASCII.txt`, and `admin2Codes.txt` from [GeoNames Dump](https://download.geonames.org/export/dump/) and unzip `IN.txt` and `cities500.txt`.
2. Build `data/places.db` (filters `IN.txt` to populated places `feature_class == 'P'`, resolves district via `admin2Codes.txt` or nearest `PPLA3`/`PPLA4`/`ADM3` block/tehsil within 35 km, and deduplicates by `geonameid`):
```bash
uv run python scripts/build_places_db.py --inputs IN.txt cities500.txt --admin1 admin1CodesASCII.txt --admin2 admin2Codes.txt --output data/places.db
```
3. **Deduplication & Disambiguation:** At query time, `PlacesDatabase` deduplicates entries with identical `(name, admin1, country_code)` within a **10 km** radius, and the UI displays `(lat°, lon°)` coordinates so distinct villages/towns sharing the same name remain distinguishable.

*(If `data/places.db` is omitted, `auto` and `online` modes still resolve places via Photon, and manual latitude/longitude entry + `GET /api/v1/places/timezone` work via `timezonefinder`.)*

---

### Step 6: Verify Checksums

`download_ephemeris.py` automatically verifies every `.se1` file against the git-tracked `data/ephe/CHECKSUMS.txt`. You can also verify directly with OS tools:

**Windows (PowerShell):**
```powershell
Get-Content data\ephe\CHECKSUMS.txt
Get-FileHash data\ephe\*.se1 -Algorithm SHA256 | Format-Table Hash, Path -AutoSize
```

**macOS (Terminal):**
```bash
cd data/ephe && shasum -a 256 -c CHECKSUMS.txt && cd ../..
```

---

### Step 7: Start the Backend API

**Windows (PowerShell) & macOS (Terminal):**
```bash
uv run uvicorn src.api.main:app --reload --host 127.0.0.1 --port 8000
```

> If `ALLOW_MOSHIER=false` and `data/ephe/*.se1` files are missing, the backend will refuse to start with `EphemerisMissingError`.

---

### Step 8: Start the Frontend UI

Open a second terminal:

**Windows (PowerShell):**
```powershell
Set-Location ui
npm run dev
# Or if npm.ps1 is blocked by ExecutionPolicy: npm.cmd run dev
```

**macOS (Terminal):**
```bash
cd ui && npm run dev
```

Open the UI at `http://localhost:5173`.

---

### Step 9: Verify the Health Endpoint Reports `swiss_files`

Open `http://127.0.0.1:8000/api/v1/health` in your browser, or run:

**Windows (PowerShell):**
```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health | ConvertTo-Json -Depth 4
```

**macOS (Terminal):**
```bash
curl -s http://127.0.0.1:8000/api/v1/health
```

Confirm `"ephemeris_mode": "swiss_files"`, `"ephe_path": "data/ephe"`, and all three `"ephe_files"` (`sepl_18.se1`, `semo_18.se1`, `seas_18.se1`) are `true`.

---

## 2. Two-Machines Rule (Calculation Determinism)

When running this workbench across two machines (e.g., Windows desktop + Mac laptop):
1. **Identical Ephemeris Files**: Both machines must use the exact same `.se1` files verified against the same git-tracked [`data/ephe/CHECKSUMS.txt`](../data/ephe/CHECKSUMS.txt).
2. **Identical `.env` Ephemeris Settings**: Both machines must match on:
   - `EPHE_PATH=data/ephe`
   - `ALLOW_MOSHIER=false`
   - `DEFAULT_AYANAMSA=lahiri_chitra_paksha`
   - `DEFAULT_NODE_CALC=true_node` (or your chosen shared default)
   - `DEFAULT_HOUSE_SYSTEM=whole_sign`
   - `DEFAULT_DASHA_YEAR_DAYS=365.25`

Never allow one machine to silently fall back to Moshier while the other uses Swiss Ephemeris files.

---

## 3. Moving Saved Charts Between Machines (Never via Git)

Personal Kundali databases (`data/app.db*`) and chart JSON exports (`kundali*.json`) are gitignored and **must never be committed to git**. Move saved charts between machines using the app's export/import endpoints (or UI Export tab):

1. **Export from Machine A** (saves `kundali_workbench_export.json` with all Kundalis, folders, and tags):
   - Open `http://127.0.0.1:8000/api/v1/kundalis/export` in a browser, or:
   - Windows PowerShell: `Invoke-WebRequest http://127.0.0.1:8000/api/v1/kundalis/export -OutFile kundali_workbench_export.json`
   - macOS Terminal: `curl -sL http://127.0.0.1:8000/api/v1/kundalis/export -o kundali_workbench_export.json`
2. **Transfer securely** to Machine B (AirDrop, encrypted USB, private sync — never git).
3. **Import into Machine B** (idempotent; skips/updates without silent duplicates):
   - Windows PowerShell: `Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/kundalis/import -ContentType "application/json" -InFile kundali_workbench_export.json`
   - macOS Terminal: `curl -s -X POST http://127.0.0.1:8000/api/v1/kundalis/import -H "Content-Type: application/json" --data-binary @kundali_workbench_export.json`

*(Alternatively, for a full SQLite snapshot including trade journals, use `GET /api/v1/database/backup` and `POST /api/v1/database/restore`.)*

---

## PDF export on restricted networks

PDF export needs Chromium. Run: uv run playwright install chromium. On a restricted network, install it on an unrestricted machine, or use the HTML export and print to PDF from the browser.

If copying Playwright Chromium from an unrestricted machine onto this machine, copy the Playwright browser cache directory (`ms-playwright` / Chromium folder) and point `PLAYWRIGHT_BROWSERS_PATH` to that folder before starting the backend.
