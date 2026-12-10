# Prioritized To-Do List

### 1. Yoga Citation & `Phala Deepika` Fix (Current Follow-Up)

* **Pick a single source-citation policy:** Decide which classical texts are approved sources for yoga citations and quotes (e.g., BPHS verse files vs. `Phala Deepika`), and keep unverified items explicitly marked `"source not verified"` rather than inventing or assuming quotes.

* **Extract & validate structured `Phala Deepika` rules (if adopting it):** Parse target chapters (such as Ch. 6–7 on Yogas and Raja Yogas) into your structured rule format with exact chapter/verse citations, `confidence`, and `note` fields when translations or commentaries differ (such as *Neecha Bhanga Raja Yoga* in Ch. 7 v. 26–30).

* **Wire verified citations & chart-match evidence cleanly:** Separate *what chart condition triggered* (`Evidence:` / matched chart facts) from *classical source verification* (`source_quote` / citation status) in `src/astro/yogas.py`, exports, and `ui/src/components/YogasTab.tsx`.

* **Verify UI, exports, and tests:** Confirm `YogasTab.tsx` and `src/export/markdown.py` handle `None`/empty `source_quote` cleanly without crashing, and run `pytest` on the affected test suites.

---

### 2. Remaining Playbook & Handoff Tasks (`adk_kundali_analysis_playbook_v0.1.md` & Handoff)

* **Confirm playbook & routing details with the owner:**
  * Confirm the A5 question-routing table (houses, planets, and domains per area) and the Hindi response style to use.
  * Ensure `docs/adk_kundali_analysis_playbook_v0.1.md` contains strictly Part A instructions in the agent prompt (keeping Part B owner notes out of the agent instruction).

* **Tighten live ADK agent compliance against Part A:**
  * Enforce the exact A6 answer order (including the `3. Classical rules` section heading), cautious phrasing (`"indicates"`, `"tends to"`, `"may"`), explicit status wording (`verified`, `partially_verified`, `not_evaluated` / `classical_only`), and no financial, medical, legal, or death/lifespan predictions.
  * Check multi-call rule querying behavior on split questions like the A7 trading-loss example.

* **Build the 20-question evaluation set:** Create a fixed set of ~20 questions with expected tool calls/filters and expected status wording, and review outputs across English and Hindi.

* **Extract rules for additional timing & strength layers:** Add structured rules and evaluators for Dasha results, Gochar, Ashtakavarga, Shadbala, and Vargas (currently Gemini reports Dasha/Gochar facts and notes that no classical rule for those periods is loaded yet).

* **Expand yoga evaluators & multi-book support:** Add evaluators for remaining untested rule conditions (308 conditions noted as not yet evaluated) and keep multi-book sources separated by book with explicit agreement/conflict reporting.

* **Complete full test & UI verification:** Run an un-cancelled full `pytest` pass after changes and wire the chart-page "Chat with AI" UI when ready.
