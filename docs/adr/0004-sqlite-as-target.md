# ADR 0004: SQLite as a stand-in target system

Status: accepted

## Context
A real migration loads into the target ERP through its import interfaces. This project has no target system.

## Decision
A generic target schema (kunde, vertragskonto, marktlokation, zaehler, zaehlerstand, abschlag) in SQLite, one file per
Probelauf (`results/runs/PL-xxx/ziel.sqlite`, not committed). Keys are primary keys; every row keeps `quelle_zeile`
for traceability back to the export.

## Consequences
- Reconciliation queries run against a real database, and a test compares the row counts in SQLite with the
  reconciliation report.
- Target-side validation (e.g. a real ERP rejecting a record) is not simulated. In a real project that feedback would
  be one more source for the Fehlerliste.
