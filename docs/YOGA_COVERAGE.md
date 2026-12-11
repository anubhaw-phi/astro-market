# Phaladeepika Yoga Coverage & Comparison (`TASK Y-3`)

## 1. `load_rule_corpus("data")` — `data/phaladeepika/` Entry Counts
All **7** files in `data/phaladeepika/` load cleanly with zero errors (`yogas_and_principles_pd.json` deleted):

| File | Entries |
| --- | ---: |
| `pd_verses_ch01-05.json` | 96 |
| `pd_verses_ch06-07.json` | 85 |
| `pd_verses_ch08-12.json` | 183 |
| `pd_verses_ch13-17.json` | 141 |
| `pd_verses_ch18-22.json` | 220 |
| `pd_verses_ch23-28.json` | 135 |
| `pd_yogas.json` | 152 |
| **Total** | **1,012** |

---

## 2. `src/astro/yogas.py` (25 Yogas/Doshas) vs. `data/phaladeepika/pd_yogas.json`

| `yogas.py` id | `PD_Y` id(s) | Match | Condition Agreement & Disagreements |
| --- | --- | --- | --- |
| `pancha_mahapurusha` | `PD_Y_001`–`PD_Y_005` | exact | Agrees: Kendra + own/exalted sign; `yogas.py` adds combust cancellation |
| `gaja_kesari` | `PD_Y_021` (`Kesari Yoga`) | exact | Agrees: Jupiter in Kendra from Moon |
| `vipareeta_raja` | `PD_Y_071`, `PD_Y_073`, `PD_Y_077` | exact | Agrees: 6th/8th/12th lords in 6th/8th/12th |
| `neecha_bhanga` | `PD_Y_118`, `PD_Y_119` | exact | Agrees on Kendra/dispositor/exaltation-lord rules; `yogas.py` adds D9 & drishti |
| `parivartana` | `PD_Y_038`–`PD_Y_040` | exact | Agrees: mutual sign exchange (Maha, Kahala, Dainya) |
| `dharma_karmadhipati` | `PD_Y_047` (`Dharma Yoga` is Nabhasa) | none | `PD_Y_047` is a Nabhasa yoga, not 9th–10th lord Raja Yoga |
| `kendra_trikona` | — | none | No standalone Kendra-Trikona Raja Yoga entry in `pd_yogas.json` |
| `chandra_mangala` | — | none | Not in `pd_yogas.json` |
| `dhana` | — | none | Not in `pd_yogas.json` |
| `vasumathi` | `PD_Y_027` (`Vasumati Yoga`) | exact | Agrees: benefics in Upachaya (`3,6,10,11`) from Lagna/Moon |
| `budhaditya` | — | none | Not in `pd_yogas.json` |
| `amala` | `PD_Y_028` (`Amala Yoga`) | exact | Agrees: benefic in 10th from Lagna or Moon |
| `durdhura` | `PD_Y_009` (`Durudhara Yoga`) | exact | Agrees: planets (excl. Sun) in 2nd and 12th from Moon |
| `sunapha` | `PD_Y_007` (`Sunapha Yoga`) | exact | Agrees: planet (excl. Sun) in 2nd from Moon |
| `anapha` | `PD_Y_008` (`Anapha Yoga`) | exact | Agrees: planet (excl. Sun) in 12th from Moon |
| `kemadruma` | `PD_Y_010` (`Kemadruma Yoga`) | exact | Agrees: no planets in 2nd/12th from Moon |
| `vesi` | `PD_Y_011`, `PD_Y_014` (`Subha/Papavesi`) | likely | `pd_yogas.json` splits benefic/malefic 2nd-from-Sun; `yogas.py` merges them |
| `vasi` | `PD_Y_012`, `PD_Y_015` (`Subha/Papavasi`) | likely | `pd_yogas.json` splits benefic/malefic 12th-from-Sun; `yogas.py` merges them |
| `ubhayachari` | — | none | Not in `pd_yogas.json` (only `Subha/Papavesi` & `Subha/Papavasi` present) |
| `manglik` | — | none | Dosha not in `pd_yogas.json` |
| `kalsarpa` | — | none | Dosha not in `pd_yogas.json` |
| `pitru` | — | none | Dosha not in `pd_yogas.json` |
| `guru_chandala` | — | none | Dosha not in `pd_yogas.json` |
| `shrapit` | — | none | Dosha not in `pd_yogas.json` |
| `ganda_moola` | — | none | Dosha not in `pd_yogas.json` |

---

## 3. Unmatched `PD_Y` Entries (`131` entries) Grouped by Evaluability
- **Evaluable from D1 `AstroState` (house/sign/aspect/conjunction):** Nabhasa yogas (`PD_Y_041`–`PD_Y_070`), Raja Yogas (`PD_Y_078`–`PD_Y_117`, `PD_Y_120`–`PD_Y_152`), and Moon/Lagna yogas (`PD_Y_016`–`PD_Y_026`, `PD_Y_029`–`PD_Y_037`).
- **Requires Shadbala / D9 / Ashtakavarga:** Subset of Raja Yogas referencing Navamsha (`D9`), planetary strength, or benefic/malefic compound dignity.
