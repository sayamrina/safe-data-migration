import yaml

from sdm import ROOT
from sdm.suggest import BM25, apply_to_model, evaluate, load_catalog, load_targets, retrieve

TARGETS = load_targets(ROOT / "mapping" / "zielschema.yaml")
CATALOG = load_catalog(ROOT / "docs" / "datenkatalog.md")


def test_catalog_covers_every_legacy_column():
    import csv
    ids = {c["id"] for c in CATALOG}
    for p in (ROOT / "data" / "legacy").glob("*.csv"):
        cols = next(csv.reader(p.open(encoding="utf-8"), delimiter=";"))
        assert {f"{p.stem}.{c}" for c in cols} <= ids


def test_bm25_finds_gold_column_in_top5():
    index = BM25([f"{c['id']} {c['text']}" for c in CATALOG])
    hits = [t["gold"] in [r["id"] for r in retrieve(index, CATALOG, t)] for t in TARGETS if t["gold"]]
    assert all(hits)


def fake(entitaet, feld, quelle, rag):
    return {"entitaet": entitaet, "feld": feld, "quelle": quelle, "konfidenz": 0.9, "kosten_usd": 0.0, "latenz_s": 1.0,
            "modell": "test", "rag_quellen": [{"id": r, "score": 1} for r in rag]}


def test_evaluate_counts_invented_sources_and_misspellings():
    targets = [{"entitaet": "kunde", "feld": "plz", "gold": "geschaeftspartner.PSTLZ"},
               {"entitaet": "kunde", "feld": "email", "gold": None}]
    sug = [fake("kunde", "plz", "geschaeftspartnr.PSTLZ", ["geschaeftspartner.PSTLZ"]),
           fake("kunde", "email", "geschaeftspartner.ERDAT", ["geschaeftspartner.ERDAT"])]
    m = evaluate(sug, targets)
    assert m["accuracy"] == 0 and m["erfunden_bei_feld_ohne_quelle"] == 1 and m["quelle_nicht_im_katalog"] == 1


def test_accepted_suggestion_is_written_into_a_model_copy(tmp_path):
    out = tmp_path / "model_vorschlag.yaml"
    n = apply_to_model(ROOT / "mapping" / "model.yaml", [{"entitaet": "kunde", "feld": "ort", "quelle": "geschaeftspartner.STRAS"}], out)
    assert n == 1
    assert yaml.safe_load(out.read_text(encoding="utf-8"))["entitaeten"]["kunde"]["felder"]["ort"]["quelle"] == "STRAS"
