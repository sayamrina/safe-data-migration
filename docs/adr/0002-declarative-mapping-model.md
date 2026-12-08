# ADR 0002: The mapping is a declarative model (YAML)

Status: accepted

## Context
Mappings change many times during a migration project, usually after a Probelauf shows a new data problem. If the
mapping lives in code, every change is a code change and the documentation falls behind.

## Decision
`mapping/model.yaml` describes target entities in load order, and per field: source column, type, transformations,
date formats, code value lists and validation rules. Cross-record checks and their parameters (duplicate threshold,
Abschlag factor) are also in the model. The pipeline reads only the model. The mapping documentation
(`docs/mapping/*.md|html`) is generated from it, and every Probelauf records the model version and a SHA-256 hash.

## Consequences
- Probelauf 1 (model 1.0) and Probelauf 2 (model 2.0) differ only in the YAML file; `diff mapping/model_v1.yaml
  mapping/model.yaml` shows exactly why recall went from 87.1 % to 99.9 %. A test (`test_changing_the_model_changes_behaviour_without_code`)
  removes one date format from the model and checks that behaviour changes.
- The model is limited to what the transformations and rules in code can express. That is deliberate: the vocabulary
  stays small and reviewable.
- One source table per target entity. Joins across legacy tables would need an extension.
