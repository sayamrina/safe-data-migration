"""Command line: sdm generate | profile | suggest-mapping | run | report | analyze-logs | diff"""
import argparse
import json
from pathlib import Path

from . import ROOT

DATA = ROOT / "data" / "legacy"
RESULTS = ROOT / "results"
RUNS = RESULTS / "runs"


def main(argv=None):
    p = argparse.ArgumentParser(prog="sdm", description="SDM – Safe Data Migration: Testbank für Versorger-Stammdaten")
    sub = p.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate", help="synthetischen Altsystem-Export und Fehlerkatalog erzeugen")
    g.add_argument("--seed", type=int, default=42)
    sub.add_parser("profile", help="Datenprofil erstellen")
    s = sub.add_parser("suggest-mapping", help="KI-Mapping-Vorschläge mit RAG erzeugen und gegen Gold-Mapping auswerten")
    s.add_argument("--modelle", nargs="+", default=["gpt-5.6-luna", "gpt-5.6-terra", "gpt-4.1-mini", "gpt-4o-mini"])
    s.add_argument("--uebernehmen", action="store_true", help="Vorschläge des ersten Modells nach mapping/model_vorschlag.yaml schreiben")
    s.add_argument("--ohne-tabellenhinweis", action="store_true", help="schwerer Fall: Quelltabelle der Entität nicht verraten")
    r = sub.add_parser("run", help="Probelauf ausführen")
    r.add_argument("--probelauf", type=int, required=True)
    r.add_argument("--modell", default=str(ROOT / "mapping" / "model.yaml"))
    rep = sub.add_parser("report", help="Testprotokoll, Qualitätsbericht und Mapping-Dokumentation erzeugen")
    rep.add_argument("--probelauf", type=int, required=True)
    a = sub.add_parser("analyze-logs", help="Log eines Probelaufs gruppieren und per KI nach Ursachen zusammenfassen")
    a.add_argument("--probelauf", type=int, required=True)
    a.add_argument("--llm", default="gpt-5.6-luna")
    d = sub.add_parser("diff", help="zwei Probeläufe vergleichen")
    d.add_argument("a", type=int)
    d.add_argument("b", type=int)
    args = p.parse_args(argv)

    if args.cmd == "generate":
        from .generate import generate
        print(json.dumps(generate(DATA, args.seed), indent=1))
    elif args.cmd == "profile":
        from .profile import write_profile
        write_profile(DATA, RESULTS)
        print(f"Datenprofil: {RESULTS / 'profil.md'}")
    elif args.cmd == "suggest-mapping":
        from .suggest import apply_to_model, evaluate, load_targets, run_suggestions, save
        targets_path = ROOT / "mapping" / "zielschema.yaml"
        hint = not args.ohne_tabellenhinweis
        suffix = "" if hint else "_ohne_hinweis"
        rows = []
        for m in args.modelle:
            sug = run_suggestions(m, targets_path, ROOT / "docs" / "datenkatalog.md", hint)
            met = evaluate(sug, load_targets(targets_path)) | {"tabellenhinweis": hint}
            save(RESULTS / "mapping", m + suffix, sug, met)
            rows.append({k: v for k, v in met.items() if k != "fehler"})
            print(json.dumps(met, ensure_ascii=False))
            if args.uebernehmen and m == args.modelle[0]:
                n = apply_to_model(ROOT / "mapping" / "model.yaml", sug, ROOT / "mapping" / "model_vorschlag.yaml")
                print(f"{n} Felder geändert in mapping/model_vorschlag.yaml")
        (RESULTS / "mapping" / f"vergleich{suffix}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    elif args.cmd == "run":
        from .pipeline import run
        s = run(Path(args.modell), args.probelauf, DATA, RUNS)
        print(f"{s['run_id']}: Modell {s['modell']['version']} ({s['modell']['hash']}), "
              f"Erkennung {s['ledger']['gesamt']['recall']:.1%}, richtig behandelt "
              f"{s['ledger']['gesamt']['richtig_behandelt']}/{s['ledger']['gesamt']['injiziert']}, {s['dauer_s']} s")
    elif args.cmd == "report":
        from .model import load_model, mapping_html, mapping_markdown
        from .reports import write_reports
        run_dir = RUNS / f"PL-{args.probelauf:03d}"
        for p_ in write_reports(run_dir, DATA):
            print(p_)
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        model_file = ROOT / "mapping" / summary["modell"]["datei"]
        model = load_model(model_file)
        if model["_hash"] != summary["modell"]["hash"]:
            print(f"Hinweis: {model_file.name} hat sich seit dem Probelauf geändert")
        model["_pfad"] = model_file.name
        docs = ROOT / "docs" / "mapping"
        docs.mkdir(exist_ok=True)
        stem = f"mapping_v{model['version']}"
        (docs / f"{stem}.md").write_text(mapping_markdown(model), encoding="utf-8")
        (docs / f"{stem}.html").write_text(mapping_html(model), encoding="utf-8")
        print(docs / f"{stem}.md")
    elif args.cmd == "analyze-logs":
        from .logs import analyse
        run_dir = RUNS / f"PL-{args.probelauf:03d}"
        res = analyse(run_dir / "log.jsonl", args.llm)
        (run_dir / "log_analyse.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        for u in res["ursachen"]:
            print(f"{u['anzahl']:>5}  {u['titel']}")
        print(f"Kosten: ${res['llm']['kosten_usd']}, {res['llm']['latenz_s']} s")
    elif args.cmd == "diff":
        from .pipeline import diff_runs
        from .reports import read_fehlerliste
        da, db = RUNS / f"PL-{args.a:03d}", RUNS / f"PL-{args.b:03d}"
        load = lambda d: json.loads((d / "summary.json").read_text(encoding="utf-8"))
        res = diff_runs(load(da), load(db), read_fehlerliste(da / "fehlerliste.csv"), read_fehlerliste(db / "fehlerliste.csv"))
        (RESULTS / f"diff_PL-{args.a:03d}_PL-{args.b:03d}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
