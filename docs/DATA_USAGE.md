# Data Files Usage Inventory

| File (`data/...`) | Size (bytes) | Schema Type | Loaded By (`src/`, `ui/`, `tests/`) | Status |
| --- | ---: | --- | --- | --- |
| `bphs/bhavas_bphs.json` | 58,474 | entry-level | `src/astro/bphs_reference.py`, `src/astro/rule_engine.py` | USED |
| `bphs/bphs_verses_ch024.json` | 162,789 | verse-level | `src/astro/rule_engine.py` (via `bphs/*.json` glob) | USED |
| `bphs/bphs_verses_ch034-037.json` | 193,725 | verse-level | `src/astro/rule_engine.py` (via `bphs/*.json` glob) | USED |
| `bphs/bphs_verses_ch038-042.json` | 139,003 | verse-level | `src/astro/rule_engine.py` (via `bphs/*.json` glob) | USED |
| `bphs/grahas_bphs.json` | 37,361 | entry-level | `src/astro/bphs_reference.py`, `src/astro/rule_engine.py` | USED |
| `nadi/bnn.json` | 83,972 | other | `src/astro/rule_engine.py` (globbed, 0 `entries` loaded) | UNUSED |
| `nadi/bnn_core_rules.json` | 29,791 | other | `src/astro/rule_engine.py` (globbed, 0 `entries` loaded) | UNUSED |
| `nadi/nadi_jyotisha_volume_1_rules_v2.json` | 115,995 | other | `src/astro/rule_engine.py` (globbed, 0 `entries` loaded) | UNUSED |
| `phaladeepika/yogas_and_principles_pd.json` | 45,458 | other | `src/astro/rule_engine.py` (globbed, 0 `entries` loaded) | UNUSED |
| `places.db` | 101,642,240 | other | `src/storage/places_db.py` | USED |
| `prashna/prashna_nadi_parashari.json` | 6,773 | other | `src/astro/rule_engine.py` (globbed, 0 `entries` loaded) | UNUSED |

## Sample Entries (Verbatim)

### `data/bphs/bphs_verses_ch024.json`
```json
{"id": "BPHS_V_024_001", "source": {"book": "BPHS", "ch": 24, "v": "1"}, "chapter_title": "Effects of the Bhava Lords", "subject": "Lagn lord in Tanu Bhava", "statement_type": "effect", "condition_text": "Lord of the 1st house (Lagn) is placed in the 1st house (Tanu).", "effect_text": "Physical well-being and strength; intelligent but fickle-minded; two wives; unites with other women.", "effect_text_hi": "शरीर सुख और बल मिलता है; समझदार पर चंचल मन; दो पत्नियाँ; दूसरी स्त्रियों से भी संबंध बनते हैं।", "houses": [1], "planets": [], "signs": [], "lord_placement": {"lord_of_house": 1, "placed_in_house": 1}, "domains": ["health", "marriage", "relationships"], "sanskrit_terms": ["Lagn"], "software_use": null, "confidence": "clear", "note": null}
```

### `data/bphs/bphs_verses_ch034-037.json`
```json
{"id": "BPHS_V_034_001", "source": {"book": "BPHS", "ch": 34, "v": "1"}, "chapter_title": "Yoga Karakas", "subject": "Introduction to lordship-based effects", "statement_type": "narrative", "condition_text": null, "effect_text": "Effects derivable through Karakas have been told; now the effects arising from the lordships of Grahas over Bhavas follow.", "effect_text_hi": "कारकों से मिलने वाले फल बताए जा चुके; अब भावों के स्वामित्व से बनने वाले फल बताए जाते हैं।", "houses": [], "planets": [], "signs": [], "groups": [], "domains": [], "sanskrit_terms": ["Grah"], "software_use": null, "confidence": "clear", "note": null}
```

### `data/bphs/bphs_verses_ch038-042.json`
```json
{"id": "BPHS_V_038_001_01", "source": {"book": "BPHS", "ch": 38, "v": "1"}, "chapter_title": "Sūrya's Yogas", "subject": "Vesi Yog", "statement_type": "definition", "condition_text": "A Grah other than Candr is in the 2nd from Sūrya.", "effect_text": null, "effect_text_hi": null, "houses": [2], "planets": ["sun"], "signs": [], "groups": [], "domains": [], "sanskrit_terms": ["Vesi", "Vosi", "Abhayachari", "Yog", "Candr", "Grah", "Mangal", "Sūrya", "Ubhayachari"], "software_use": null, "confidence": "clear", "note": "The verse heading prints 'Abhayachari' and the text prints 'Ubhayachari'."}
```
