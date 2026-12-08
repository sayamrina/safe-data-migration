# ADR 0003: BM25 for retrieving Datenkatalog entries

Status: accepted

## Context
The AI mapping suggestions retrieve the relevant Datenkatalog entries (one per legacy column, 31 entries) before the
LLM chooses a source column. Options: OpenAI embeddings (text-embedding-3-small) or BM25.

## Decision
BM25, implemented in about 25 lines, with German stopwords and a crude 6-character prefix stemmer.

## Reasons
- The catalog is small and written in controlled domain vocabulary (Lieferbeginn, Abschlag, Zählerstand), which is
  where lexical retrieval works well.
- Measured on the 30 target fields that have a source: the gold column is in the top 5 for 30 of 30 (recall@5 = 100 %)
  and on rank 1 for 27 of 30, with and without the table hint. Embeddings cannot do better than 100 % recall@5.
- Offline, deterministic, free, and unit-tested (`test_bm25_finds_gold_column_in_top5`). The app shows the BM25 score
  for each retrieved entry, so a reviewer can see why an entry was offered.

## Consequences
A larger or multilingual catalog (thousands of columns, English and German mixed) would justify embeddings or a hybrid.
The switch is local to `retrieve()`.
