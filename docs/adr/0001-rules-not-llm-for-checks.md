# ADR 0001: Consistency checks are deterministic rules, not an LLM

Status: accepted

## Context
A migration run must decide, for every record, whether it is loaded, loaded with a flag, or rejected. These
decisions end up in a test protocol that someone signs. Candidates: rule code, or an LLM that reads records and judges them.

## Decision
All checks are plain code driven by the mapping model: MaLo check digit (BDEW method), IBAN mod 97, mandatory fields,
foreign keys, monotonic meter readings, Abschlag vs. forecast consumption, fuzzy duplicates (RapidFuzz), overlapping
supply periods. The LLM is used only where language is the problem: proposing mappings from column descriptions and
summarising grouped log lines.

## Reasons
- Reproducible: the same input and model give the same Fehlerliste, so two Probeläufe can be compared line by line.
- Measurable: recall per error type against the error ledger is exact (PL-002: 733 of 734).
- LLM judges are optimistic. In an earlier project of mine, an LLM judge rated 85.5 % of answers correct when 74.8 %
  actually were. A check that overstates quality by ten points is not acceptable for a migration sign-off.
- Cost and speed: 47,509 records are checked in under 2 seconds without any API call.

## Consequences
New kinds of checks need code (one function in `src/sdm/checks.py`) plus a line in the model. Fuzzy cases (duplicates)
need a threshold, which lives in the model and is tested.
