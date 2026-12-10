# SDM – Safe Data Migration

**Live app:** https://safe-data-migration.streamlit.app\
**Project page:** https://sayamrina.github.io/safe-data-migration/

The interface switches between German and English (`?lang=en`).

A migration test bench for utility master data. It takes a legacy export of an energy utility (customers, contract
accounts, market locations, meters, meter readings, monthly instalments), maps it to a target schema through a
declarative model, checks every record with deterministic rules, loads it into a target database and reconciles
source against target. AI is used where language is the problem: proposing field mappings from a data catalogue
(with retrieval) and summarising thousands of log lines into a few root causes.

**All data is synthetic.** It belongs to "Stadtwerke Musterstadt", a utility that does not exist. Names, addresses,
IBANs and MaLo-IDs are generated; IBAN and MaLo check digits are arithmetically valid but belong to no one. Errors were
injected on purpose and written to an error ledger, so every run can be measured against ground truth.

The app and the generated reports are in German, the language of the people who would use them.

## What it does

| Step | What happens | Where |
|---|---|---|
| Legacy export | 6 CSV tables with legacy column names (GP_NR, NAME1, STRAS, PSTLZ, VK_NR, MALO_ID, LIEFBEG, ZAEHL_NR, OBIS, ABL_DAT, ZSTAND, ABSCHL_BTR …), 2,000 customers, electricity and gas, seeded and reproducible | `src/sdm/generate.py`, `data/legacy/` |
| Error ledger | 734 injected errors of 10 types, each with table, row and expected handling | `data/error_ledger.csv` |
| Datenkatalog | German description of every legacy column, used for retrieval | `docs/datenkatalog.md` |
| Profiling | null rate, value shapes (e.g. `99.99.99` vs `99.99.9999`), distributions, broken umlauts per column | `src/sdm/profile.py`, `results/profil.md` |
| Mapping model | target entities, fields, types, transformations, date formats, code lists, validation rules and cross-record checks in YAML; the pipeline reads only this | `mapping/model.yaml`, `mapping/model_v1.yaml` |
| Mapping docs | generated from the model (Markdown + HTML) | `docs/mapping/` |
| AI mapping suggestions | BM25 retrieves the top 5 catalogue entries per target field; an LLM proposes source column, transformation, rationale, confidence; a person accepts or edits; accepted suggestions can be written into a model draft | `src/sdm/suggest.py`, `results/mapping/` |
| ETL + checks | extract, transform per model, rule checks, load into SQLite; failing records go to a Fehlerliste with a reason | `src/sdm/pipeline.py`, `src/sdm/checks.py` |
| Probelauf + reconciliation | run ID, model version + hash, counts and sums before/after, recall per error type against the ledger, run-to-run diff | `results/runs/PL-00x/summary.json` |
| Test protocol | German HTML + PDF with acceptance criteria and sign-off fields | `results/runs/PL-00x/testprotokoll.*` |
| AI log analysis | JSON-lines log, deterministic grouping (follow-up errors counted with their root cause), LLM summarises groups into causes with recommendations | `src/sdm/logs.py`, `results/runs/PL-00x/log_analyse.json` |
| Data quality report | plain German for the business side: what is wrong, how many records, what to do | `results/runs/PL-00x/qualitaetsbericht.*` |

Checks implemented in code: MaLo-ID check digit (BDEW method, see below), IBAN mod 97, mandatory fields, orphan keys and
follow-up errors, monotonic meter readings, Abschlag vs. forecast consumption, fuzzy duplicates, overlapping supply
periods on the same MaLo-ID, unknown code values, unreadable dates and numbers.

## Results (stored runs)

Two Probeläufe on the same export. Model 1.0 is a first draft from the legacy specification; model 2.0 adds the date
format TT.MM.JJ, umlaut repair, fuzzy duplicate matching (threshold 90) and the Abschlag plausibility check.

| Error type | injected | PL-001 detected / handled as expected | PL-002 detected / handled as expected |
|---|---:|---:|---:|
| mixed date formats | 460 | 460 / 160 | 460 / 460 |
| broken umlauts (mojibake) | 60 | 0 / 0 | 60 / 60 |
| duplicates (spelling variants) | 40 | 32 / 32 | 40 / 40 |
| empty mandatory fields | 30 | 30 / 30 | 30 / 30 |
| decreasing meter readings | 30 | 28 / 28 | 29 / 29 |
| wrong MaLo check digit | 25 | 25 / 25 | 25 / 25 |
| invalid IBAN | 25 | 25 / 25 | 25 / 25 |
| implausible Abschlag | 25 | 0 / 0 | 25 / 25 |
| orphan keys | 24 | 24 / 24 | 24 / 24 |
| overlapping supply periods | 15 | 15 / 15 | 15 / 15 |
| **total** | **734** | **639 (87.1 %) / 339** | **733 (99.9 %) / 733** |

Unplanned findings (false alarms): 0 in both runs. The one reading missed in PL-002 belongs to a meter whose parent
record was rejected for another reason, so it appears as a follow-up error instead.

Reconciliation, PL-002: 47,509 source rows = 46,610 loaded + 899 rejected (every entity balances). Abschläge
4,223,604.00 € = 4,186,692.00 € loaded + 36,912.00 € rejected. In PL-001 the consumption check fails: readings with
TT.MM.JJ dates were rejected inside loaded meters, so 196,540 kWh of electricity went missing. PL-002 balances.

AI mapping suggestions, 33 target fields (3 of them have no source in the legacy system, to test whether the model
invents one):

| Case | Model | Accuracy | Invented source | Misspelled table name | Cost | Mean latency |
|---|---|---:|---:|---:|---:|---:|
| with table hint | gpt-5.6-luna | 100 % | 0 of 3 | 0 | $0.0054 | 2.69 s |
| with table hint | gpt-5.6-terra | 100 % | 0 of 3 | 0 | $0.0554 | 1.90 s |
| with table hint | gpt-4.1-mini | 100 % | 0 of 3 | 0 | $0.0086 | 1.61 s |
| with table hint | gpt-4o-mini | 97.0 % | 0 of 3 | 1 | $0.0033 | 1.55 s |
| without table hint | gpt-5.6-luna | 100 % | 0 of 3 | 0 | $0.0056 | 1.79 s |
| without table hint | gpt-5.6-terra | 100 % | 0 of 3 | 0 | $0.0556 | 1.87 s |
| without table hint | gpt-4.1-mini | 97.0 % | 0 of 3 | 0 | $0.0086 | 1.53 s |
| without table hint | gpt-4o-mini | 81.8 % | 0 of 3 | 5 | $0.0033 | 1.55 s |

gpt-5.6-luna is the default: it solves every field at a tenth of the cost of gpt-5.6-terra. Without the hint,
gpt-4o-mini wrote "anlangen" instead of "anlagen" five times and was more confident on wrong answers (0.98) than on
right ones (0.88). An earlier run of the same comparison gave gpt-4o-mini 87.9 % and gpt-4.1-mini 93.9 %, so the
older models also vary from run to run. That is why every suggestion is checked against the retrieved catalogue entries and a
person approves the mapping. Retrieval (BM25) had the gold column in the top 5 for 30 of 30 fields.

Total API spend for all stored results: under 0.20 USD.

## Run it

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt && pip install -e .

sdm generate                                            # synthetic export + error ledger (seed 42)
sdm profile                                             # results/profil.md
sdm run --probelauf 1 --modell mapping/model_v1.yaml    # first draft model
sdm run --probelauf 2                                   # mapping/model.yaml
sdm report --probelauf 1 && sdm report --probelauf 2    # test protocol + quality report (HTML, PDF if Chrome is found) + mapping docs
sdm diff 1 2                                            # run-to-run comparison

export OPENAI_API_KEY=...                               # only for the two AI steps
sdm suggest-mapping                                     # both models, with table hint
sdm suggest-mapping --ohne-tabellenhinweis              # harder case
sdm analyze-logs --probelauf 2                          # default model gpt-5.6-luna

pytest -q                                               # 30 tests, no API key needed
streamlit run app/streamlit_app.py
```

PDF output uses headless Chrome/Chromium; set `SDM_CHROME` to its path if it is not found. Without a browser the HTML
versions are written.

The app runs fully without an API key and shows the stored results. With a key (environment variable or
`.streamlit/secrets.toml` → `OPENAI_API_KEY`), a session can make 5 live calls (one field suggestion or one log
analysis each). Docker: `docker build -t sdm . && docker run -p 8501:8501 sdm`.

## Design decisions

- [ADR 0001](docs/adr/0001-rules-not-llm-for-checks.md) – checks are rules, not an LLM
- [ADR 0002](docs/adr/0002-declarative-mapping-model.md) – the mapping is a declarative model
- [ADR 0003](docs/adr/0003-retrieval-bm25.md) – BM25 for retrieval
- [ADR 0004](docs/adr/0004-sqlite-as-target.md) – SQLite as a stand-in target
- [ADR 0005](docs/adr/0005-log-analysis-grouping-first.md) – log analysis groups first, the LLM only explains

## Formats used

- **MaLo-ID**: 11 digits, first digit 1–9, check digit by the "Lok- und Waggon-Kennzeichnungsverfahren" as described in
  the BDEW-Anwendungshilfe *Identifikatoren in der Marktkommunikation*, version 1.2, chapters 3.3 and 8.1
  ([PDF](https://bdew.de/media/documents/AWH_Identifikatoren-in-der-Marktkommunikation_Version.1.2.pdf)). The worked
  example from that document (41373559241) is a unit test.
- **IBAN**: German IBAN, ISO 13616 mod 97.
- **OBIS**: `1-0:1.8.0` (electricity, active energy import, kWh), `7-0:3.0.0` (gas volume, m³).
- Consumption: electricity 1,500–5,000 kWh/a, gas 8,000–25,000 kWh/a (converted to m³ with 10.5 kWh/m³, simplified).

## Limits

- One legacy table per target entity; no joins across legacy tables in the model.
- The target is SQLite, not a real ERP import interface.
- Duplicate detection compares people at the same postcode and house number only.
- The error ledger is written by the same project that checks it. The checks never read the ledger, but the error types
  were chosen with the checks in mind. Real legacy data will contain problems nobody planned for; the profiling step
  is there to find those.

## Kurzfassung (Deutsch)

SDM ist eine Testbank für die Migration von Versorger-Stammdaten mit synthetischen Daten der erfundenen Stadtwerke
Musterstadt. Ein deklaratives Mapping-Modell steuert Transformation und Prüfungen; feste Regeln prüfen jeden Datensatz
(MaLo-Prüfziffer, IBAN, Pflichtfelder, Verweise, Zählerstände, Abschläge, Dubletten, Lieferzeiträume); jeder Probelauf
wird abgestimmt und mit Testprotokoll dokumentiert. KI schlägt das Mapping vor (mit Retrieval aus dem Datenkatalog) und
fasst Logs zu Ursachen zusammen. Ein Mensch gibt frei.

---

This app was built by Amrina, with AI as a supporting tool for coding.
