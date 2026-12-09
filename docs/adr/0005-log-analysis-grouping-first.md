# ADR 0005: Log analysis groups deterministically first; the LLM only explains the groups

Status: accepted

## Context
A Probelauf writes about 1,500 JSON log lines. Sending all lines to an LLM is expensive, slow, and the model would
have to count, which it does badly.

## Decision
1. Code groups the finding lines by level, rule, table and source column. Date problems are also split by the shape of
   the value (TT.MM.JJ vs. ISO). A Folgefehler (child rejected because its parent was rejected) is counted with the root
   cause of the parent, which the pipeline records when it rejects a record.
2. The LLM receives only the groups (about 15 to 20 lines of text) and returns causes, each with the list of group IDs,
   an explanation and a recommendation.
3. The count of each cause is recomputed from the group IDs. Counts from the model are never used. Groups the model
   leaves out are listed as not assigned.

## Results
gpt-5.6-luna is the default for this step since 9 Dec 2026. It assigned every group in PL-001 (9 causes) and PL-002
(10 causes) and kept ERROR, WARNING and INFO groups apart. Earlier, gpt-4o-mini merged rejected TT.MM.JJ dates (ERROR)
with automatically converted ISO dates (INFO) into one cause and left two groups unassigned; gpt-4.1-mini kept them
apart. One analysis with gpt-5.6-luna costs about 0.003 USD.

## Consequences
The quality of the summary depends on the grouping keys. A new kind of log line needs a sensible grouping key, not a
better prompt.
