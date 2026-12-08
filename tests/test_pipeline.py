import csv
import json

import yaml

from sdm import ROOT
from sdm.logs import group_log
from sdm.model import load_model, mapping_markdown
from sdm.pipeline import diff_runs, run
from sdm.reports import read_fehlerliste, write_reports


def test_generator_is_reproducible(legacy, tmp_path):
    from sdm.generate import generate
    data, stats = legacy
    again = generate(tmp_path / "legacy", seed=7)
    assert stats == again
    assert (data / "anlagen.csv").read_bytes() == (tmp_path / "legacy" / "anlagen.csv").read_bytes()


def test_every_entity_reconciles(runs):
    _, s1, s2 = runs
    for s in (s1, s2):
        assert all(c["aufgegangen"] for c in s["abstimmung"]["anzahlen"])
        assert s["abstimmung"]["summen"][0]["aufgegangen"]   # Abschläge: source = target + rejected


def test_run2_detects_injected_errors(runs):
    _, s1, s2 = runs
    assert s2["ledger"]["gesamt"]["recall"] >= 0.99
    assert s2["ledger"]["ungeplante_befunde"] == 0
    assert s1["ledger"]["gesamt"]["richtig_behandelt"] < s2["ledger"]["gesamt"]["richtig_behandelt"]
    # model v1 loses readings with TT.MM.JJ dates, so consumption does not reconcile; v2 does
    assert not all(x["aufgegangen"] for x in s1["abstimmung"]["summen"][1:])
    assert all(x["aufgegangen"] for x in s2["abstimmung"]["summen"][1:])


def test_fehlerliste_has_a_reason_for_every_rejected_record(runs):
    out, s1, s2 = runs
    fl = read_fehlerliste(out / "PL-002" / "fehlerliste.csv")
    rejected = sum(c["abgelehnt"] for c in s2["abstimmung"]["anzahlen"])
    assert len({(f["tabelle"], f["zeile"]) for f in fl if f["schwere"] == "Fehler"}) == rejected
    assert all(f["meldung"] for f in fl)


def test_target_database_counts(runs):
    import sqlite3
    out, _, s2 = runs
    con = sqlite3.connect(out / "PL-002" / "ziel.sqlite")
    for c in s2["abstimmung"]["anzahlen"]:
        assert con.execute(f"SELECT COUNT(*) FROM {c['entitaet']}").fetchone()[0] == c["geladen"]


def test_run_diff(runs):
    out, s1, s2 = runs
    d = diff_runs(s1, s2, read_fehlerliste(out / "PL-001" / "fehlerliste.csv"), read_fehlerliste(out / "PL-002" / "fehlerliste.csv"))
    umlaut = next(r for r in d["recall"] if r["fehlertyp"] == "umlaut_defekt")
    assert umlaut["recall_a"] == 0 and umlaut["recall_b"] == 1
    assert d["fehlerliste_geloest"] > 0


def test_changing_the_model_changes_behaviour_without_code(legacy, tmp_path):
    data, _ = legacy
    model = yaml.safe_load((ROOT / "mapping" / "model.yaml").read_text(encoding="utf-8"))
    model["entitaeten"]["zaehlerstand"]["felder"]["ablesedatum"]["formate"].remove("%d.%m.%y")
    path = tmp_path / "model_test.yaml"
    path.write_text(yaml.safe_dump(model, allow_unicode=True, sort_keys=False), encoding="utf-8")
    s = run(path, 9, data, tmp_path / "runs")
    datum = next(r for r in s["ledger"]["je_typ"] if r["fehlertyp"] == "datumsformat")
    assert datum["richtig_behandelt"] < datum["injiziert"]


def test_log_grouping_counts_follow_up_errors_with_their_cause(runs):
    out, _, _ = runs
    groups = group_log(out / "PL-002" / "log.jsonl")
    lines = [json.loads(l) for l in (out / "PL-002" / "log.jsonl").open(encoding="utf-8") if '"regel"' in l]
    assert sum(g["anzahl"] for g in groups) == len(lines)
    malo = next(g for g in groups if g["regel"] == "malo_pruefziffer")
    assert malo["folgefehler"] > 0


def test_reports_and_mapping_doc(runs, legacy):
    out, _, _ = runs
    data, _ = legacy
    paths = write_reports(out / "PL-002", data)
    html = (out / "PL-002" / "testprotokoll.html").read_text(encoding="utf-8")
    assert "Testprotokoll Probelauf PL-002" in html and "Vergleich mit PL-001" in html and "Freigabe" in html
    assert any(p.name == "qualitaetsbericht.html" for p in paths)
    md = mapping_markdown(load_model(ROOT / "mapping" / "model.yaml"))
    assert "| malo_id |" in md and "TT.MM.JJ" in md
