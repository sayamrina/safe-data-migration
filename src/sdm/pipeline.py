"""ETL pipeline for one Probelauf: extract CSV, transform per model, check, load into SQLite, reconcile."""
import csv
import json
import sqlite3
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from .checks import CHECKS
from .model import TRANSFORMS, load_model
from .validators import iban_valid, malo_valid

# rule -> (error type in the ledger vocabulary, severity). Fehler = not loaded, Warnung = loaded but flagged,
# Korrektur = repaired automatically.
RULES = {
    "pflicht": ("pflichtfeld_leer", "Fehler"),
    "malo_pruefziffer": ("malo_pruefziffer", "Fehler"),
    "iban": ("iban_ungueltig", "Warnung"),
    "referenz_fehlt": ("verwaist", "Fehler"),
    "referenz_abgelehnt": ("folgefehler", "Fehler"),
    "datum_unlesbar": ("datumsformat", "Fehler"),
    "datum_umgewandelt": ("datumsformat", "Korrektur"),
    "umlaut_repariert": ("umlaut_defekt", "Korrektur"),
    "wert_unbekannt": ("wert_unbekannt", "Fehler"),
    "zahl_unlesbar": ("zahl_unlesbar", "Fehler"),
    "dublette": ("dublette", "Fehler"),
    "lieferzeitraum_ueberschneidung": ("lieferzeitraum_ueberschneidung", "Fehler"),
    "zaehlerstand_ruecklaeufig": ("zaehlerstand_ruecklaeufig", "Warnung"),
    "abschlag_unplausibel": ("abschlag_unplausibel", "Warnung"),
}
HANDLING = {"korrigieren": "Korrektur", "ablehnen": "Fehler", "markieren": "Warnung"}
LEVEL = {"Fehler": "ERROR", "Warnung": "WARNING", "Korrektur": "INFO"}
FORMAT_NAME = {"%d.%m.%Y": "TT.MM.JJJJ", "%Y-%m-%d": "JJJJ-MM-TT", "%d.%m.%y": "TT.MM.JJ"}


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def parse_euro(s: str) -> float:
    return float(s.replace(".", "").replace(",", ".")) if s.strip() else 0.0


def transform_field(name: str, spec: dict, raw: str):
    """Returns (value, findings) where findings are (regel, wert, meldung)."""
    findings = []
    val = raw
    for t in spec.get("transform", []):
        new = TRANSFORMS[t](val)
        if t == "umlaut_reparieren" and new != val:
            findings.append(("umlaut_repariert", val, f"Umlaut repariert: '{val}' → '{new}'"))
        val = new
    if spec.get("werte") and val:
        if val in spec["werte"]:
            val = spec["werte"][val]
        else:
            findings.append(("wert_unbekannt", val, f"Wert '{val}' ist im Modell nicht erlaubt"))
    if spec["typ"] == "datum" and val:
        for i, f in enumerate(spec["formate"]):
            try:
                parsed = datetime.strptime(val.strip(), f).date().isoformat()
            except ValueError:
                continue
            if i > 0:
                findings.append(("datum_umgewandelt", val, f"Datum im Format {FORMAT_NAME[f]} umgewandelt: {val} → {parsed}"))
            val = parsed
            break
        else:
            allowed = ", ".join(FORMAT_NAME[f] for f in spec["formate"])
            findings.append(("datum_unlesbar", val, f"Datum '{val}' passt zu keinem Format im Modell ({allowed})"))
            val = None
    elif spec["typ"] == "zahl" and val:
        try:
            val = float(val)
        except ValueError:
            findings.append(("zahl_unlesbar", val, f"'{val}' ist keine Zahl"))
            val = None
    if val == "":
        val = None
    for r in spec.get("regeln", []):
        if r == "pflicht" and val is None and not any(f[0] == "datum_unlesbar" for f in findings):
            findings.append(("pflicht", raw, f"Pflichtfeld {name} ist leer"))
        elif r == "malo_pruefziffer" and val and not malo_valid(val):
            findings.append(("malo_pruefziffer", val, f"MaLo-ID {val}: Prüfziffer oder Aufbau falsch"))
        elif r == "iban" and val and not iban_valid(val):
            findings.append(("iban", val, f"IBAN {val}: Prüfsumme falsch"))
    return val, findings


def run(model_path: Path, probelauf: int, data_dir: Path, out_root: Path) -> dict:
    t0 = time.time()
    model = load_model(model_path)
    run_id = f"PL-{probelauf:03d}"
    out = out_root / run_id
    out.mkdir(parents=True, exist_ok=True)
    logf = (out / "log.jsonl").open("w", encoding="utf-8")

    def log(level, stage, meldung, **kw):
        logf.write(json.dumps({"ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"), "run_id": run_id,
                               "level": level, "stage": stage, **kw, "meldung": meldung}, ensure_ascii=False) + "\n")

    findings = []

    def add(ent, spec, zeile, key, feld, regel, wert, meldung, stage, ursache=""):
        typ, schwere = RULES[regel]
        quelle_spalte = spec["felder"][feld]["quelle"] if feld in spec["felder"] else ""
        f = {"run_id": run_id, "schwere": schwere, "fehlertyp": typ, "regel": regel, "entitaet": ent,
             "tabelle": spec["quelle"], "zeile": zeile, "schluessel": key, "feld": feld, "quelle_spalte": quelle_spalte,
             "wert": "" if wert is None else str(wert), "meldung": meldung, "ursache": ursache}
        findings.append(f)
        log(LEVEL[schwere], stage, meldung, entitaet=ent, tabelle=spec["quelle"], zeile=zeile, feld=feld,
            quelle_spalte=quelle_spalte, regel=regel, wert=f["wert"], ursache=ursache)

    log("INFO", "start", f"Probelauf {run_id} gestartet mit Modell {model['version']} ({model['_hash']})",
        modell=model["_pfad"])
    loaded, source_keys, raw_rows, rejected_rows, rejected_recs = {}, {}, {}, {}, {}
    # root cause of every rejected key, so a Folgefehler can name the original problem (e.g. MaLo check digit)
    root = defaultdict(dict)
    for ent, spec in model["entitaeten"].items():
        rows = read_csv(data_dir / f"{spec['quelle']}.csv")
        raw_rows[ent] = rows
        log("INFO", "extract", f"{spec['quelle']}.csv gelesen: {len(rows)} Zeilen", entitaet=ent, tabelle=spec["quelle"])
        key_field = spec.get("schluessel")
        if key_field:
            source_keys[ent] = {r[spec["felder"][key_field]["quelle"]].strip() for r in rows}
        loaded_keys = {e: {r[model["entitaeten"][e]["schluessel"]] for _, r in recs}
                       for e, recs in loaded.items() if model["entitaeten"][e].get("schluessel")}
        good, bad, all_recs = [], set(), {}
        for zeile, raw in enumerate(rows, 1):
            rec, cause = {}, None
            key = raw[spec["felder"][key_field]["quelle"]].strip() if key_field else ""
            for feld, fspec in spec["felder"].items():
                val, fs = transform_field(feld, fspec, raw[fspec["quelle"]])
                ref_cause = ""
                for r in fspec.get("regeln", []):
                    if isinstance(r, dict) and val is not None:
                        parent = r["referenz"]
                        if val not in loaded_keys[parent]:
                            if val in source_keys[parent]:
                                ref_cause = root[parent].get(val, "unbekannt")
                                fs.append(("referenz_abgelehnt", val, f"{feld} {val}: {parent} wurde abgelehnt "
                                           f"(Ursache: {ref_cause})"))
                            else:
                                fs.append(("referenz_fehlt", val, f"{feld} {val}: {parent} existiert nicht"))
                for regel, wert, meldung in fs:
                    ursache = ref_cause if regel == "referenz_abgelehnt" else ""
                    add(ent, spec, zeile, key or f"Zeile {zeile}", feld, regel, wert, meldung, "transform", ursache)
                    if RULES[regel][1] == "Fehler" and cause is None:
                        cause = ursache or f"{regel} in {spec['quelle']}.{fspec['quelle']}"
                rec[feld] = val
            all_recs[zeile] = rec
            if cause:
                bad.add(zeile)
                if key:
                    root[ent][key] = cause
            else:
                good.append((zeile, rec))
        loaded[ent] = good
        for check, params in (spec.get("pruefungen") or {}).items():
            for zeile, feld, regel, wert, meldung in CHECKS[check](good, params or {}, {"geladen": loaded, "abgelehnt": rejected_recs}):
                rec = all_recs[zeile]
                add(ent, spec, zeile, rec.get(key_field, f"Zeile {zeile}") if key_field else f"Zeile {zeile}",
                    feld, regel, wert, meldung, "pruefung")
                if RULES[regel][1] == "Fehler":
                    bad.add(zeile)
                    if key_field:
                        root[ent][rec[key_field]] = f"{regel} in {spec['quelle']}.{spec['felder'][feld]['quelle']}"
        loaded[ent] = [(z, r) for z, r in good if z not in bad]
        rejected_rows[ent] = bad
        rejected_recs[ent] = [(z, all_recs[z]) for z in sorted(bad)]
        log("INFO", "load", f"{ent}: {len(loaded[ent])} geladen, {len(bad)} abgelehnt", entitaet=ent)

    write_sqlite(out / "ziel.sqlite", model, loaded)
    summary = {
        "run_id": run_id, "probelauf": probelauf, "zeitpunkt": datetime.now().isoformat(timespec="seconds"),
        "modell": {"datei": Path(model["_pfad"]).name, "version": model["version"], "hash": model["_hash"],
                   "beschreibung": model["beschreibung"].strip()},
        "abstimmung": reconcile(model, raw_rows, loaded, rejected_rows, findings),
        "befunde": dict(Counter(f"{f['fehlertyp']}|{f['schwere']}" for f in findings)),
        "ledger": evaluate_against_ledger(findings, data_dir.parent / "error_ledger.csv"),
        "dauer_s": round(time.time() - t0, 2),
    }
    log("INFO", "ende", f"Probelauf {run_id} beendet in {summary['dauer_s']} s")
    logf.close()
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    with (out / "fehlerliste.csv").open("w", newline="", encoding="utf-8") as f:
        cols = ["run_id", "schwere", "fehlertyp", "entitaet", "tabelle", "zeile", "schluessel", "feld",
                "quelle_spalte", "wert", "meldung"]
        w = csv.DictWriter(f, fieldnames=cols, delimiter=";", extrasaction="ignore")
        w.writeheader()
        w.writerows(f for f in findings if f["schwere"] != "Korrektur")
    return summary


def write_sqlite(path: Path, model: dict, loaded: dict):
    path.unlink(missing_ok=True)
    con = sqlite3.connect(path)
    for ent, spec in model["entitaeten"].items():
        cols = list(spec["felder"])
        types = ["REAL" if spec["felder"][c]["typ"] == "zahl" else "TEXT" for c in cols]
        key = spec.get("schluessel")
        ddl = ", ".join(f"{c} {t}{' PRIMARY KEY' if c == key else ''}" for c, t in zip(cols, types))
        con.execute(f"CREATE TABLE {ent} ({ddl}, quelle_zeile INTEGER)")
        con.executemany(f"INSERT INTO {ent} VALUES ({', '.join('?' * (len(cols) + 1))})",
                        [[r[c] for c in cols] + [z] for z, r in loaded[ent]])
    con.commit()
    con.close()


def reconcile(model, raw_rows, loaded, rejected_rows, findings) -> dict:
    """Counts and sums before (source) and after (target). Source = loaded + rejected must hold for every entity."""
    by_ent = defaultdict(Counter)
    for f in findings:
        by_ent[f["entitaet"]][f["schwere"]] += 1
    folge = defaultdict(set)
    for f in findings:
        if f["fehlertyp"] == "folgefehler":
            folge[f["entitaet"]].add(f["zeile"])
    counts = []
    for ent in model["entitaeten"]:
        q, g, a = len(raw_rows[ent]), len(loaded[ent]), len(rejected_rows[ent])
        counts.append({"entitaet": ent, "quelle": q, "geladen": g, "abgelehnt": a, "davon_folgefehler": len(folge[ent]),
                       "warnungen": by_ent[ent]["Warnung"], "korrekturen": by_ent[ent]["Korrektur"], "aufgegangen": q == g + a})

    abs_col = model["entitaeten"]["abschlag"]["felder"]["betrag_eur"]["quelle"]
    src_sum = sum(parse_euro(r[abs_col]) for r in raw_rows["abschlag"])
    tgt_sum = sum(r["betrag_eur"] for _, r in loaded["abschlag"])
    rej_sum = sum(parse_euro(raw_rows["abschlag"][z - 1][abs_col]) for z in rejected_rows["abschlag"])

    # consumption = last minus first reading per meter, split by medium (kWh electricity, m³ gas)
    zf, sf = model["entitaeten"]["zaehler"]["felder"], model["entitaeten"]["zaehlerstand"]["felder"]
    src_obis = {r[zf["zaehler_nr"]["quelle"]]: r[zf["obis"]["quelle"]] for r in raw_rows["zaehler"]}
    src_series = defaultdict(list)
    for r in raw_rows["zaehlerstand"]:
        if r[sf["stand"]["quelle"]].strip():
            src_series[r[sf["zaehler_nr"]["quelle"]]].append(float(r[sf["stand"]["quelle"]]))
    tgt_obis = {r["zaehler_nr"]: r["obis"] for _, r in loaded["zaehler"]}
    tgt_series = defaultdict(list)
    for _, r in sorted(loaded["zaehlerstand"], key=lambda x: (x[1]["zaehler_nr"], x[1]["ablesedatum"])):
        tgt_series[r["zaehler_nr"]].append(r["stand"])

    def consumption(series, obis, prefix, meters=None):
        return round(sum(s[-1] - s[0] for m, s in series.items()
                         if obis.get(m, "").startswith(prefix) and (meters is None or m in meters)))

    sums = [
        {"groesse": "Abschläge gesamt (€)", "quelle": round(src_sum, 2), "ziel": round(tgt_sum, 2),
         "abgelehnt": round(rej_sum, 2), "aufgegangen": abs(src_sum - tgt_sum - rej_sum) < 0.005},
    ]
    for label, prefix in (("Verbrauch Strom (kWh)", "1-"), ("Verbrauch Gas (m³)", "7-")):
        # rejected meters explain part of the gap; any rest means single readings were lost inside loaded meters
        s, t = consumption(src_series, src_obis, prefix), consumption(tgt_series, tgt_obis, prefix)
        rej = s - consumption(src_series, src_obis, prefix, meters=set(tgt_obis))
        sums.append({"groesse": label, "quelle": s, "ziel": t, "abgelehnt": rej, "aufgegangen": s == t + rej})
    return {"anzahlen": counts, "summen": sums}


def evaluate_against_ledger(findings, ledger_path: Path) -> dict:
    """Recall per error type: was each injected error found (erkannt) and handled as expected (richtig behandelt)?"""
    ledger = read_csv(ledger_path)
    found = defaultdict(set)
    for f in findings:
        found[(f["tabelle"], f["zeile"], f["fehlertyp"])].add(f["schwere"])
    per_type = defaultdict(Counter)
    for e in ledger:
        k = (e["tabelle"], int(e["zeile"]), e["fehlertyp"])
        c = per_type[e["fehlertyp"]]
        c["injiziert"] += 1
        if k in found:
            c["erkannt"] += 1
            c["richtig_behandelt"] += HANDLING[e["erwartete_behandlung"]] in found[k]
    ledger_keys = {(e["tabelle"], int(e["zeile"]), e["fehlertyp"]) for e in ledger}
    unplanned = [f for f in findings if f["fehlertyp"] != "folgefehler"
                 and (f["tabelle"], f["zeile"], f["fehlertyp"]) not in ledger_keys]
    rows = [{"fehlertyp": t, "injiziert": c["injiziert"], "erkannt": c["erkannt"], "richtig_behandelt": c["richtig_behandelt"],
             "recall": round(c["erkannt"] / c["injiziert"], 3)} for t, c in sorted(per_type.items())]
    total = Counter()
    for r in rows:
        total.update({k: r[k] for k in ("injiziert", "erkannt", "richtig_behandelt")})
    return {"je_typ": rows, "gesamt": {**total, "recall": round(total["erkannt"] / total["injiziert"], 3)},
            "ungeplante_befunde": len(unplanned),
            "ungeplante_beispiele": [f["meldung"] for f in unplanned[:10]]}


def diff_runs(a: dict, b: dict, fl_a: list[dict], fl_b: list[dict]) -> dict:
    """What changed between two Probeläufe: recall per type, loaded counts, and the Fehlerliste itself."""
    ra = {r["fehlertyp"]: r for r in a["ledger"]["je_typ"]}
    rb = {r["fehlertyp"]: r for r in b["ledger"]["je_typ"]}
    recall = [{"fehlertyp": t, "recall_a": ra[t]["recall"], "recall_b": rb[t]["recall"],
               "richtig_a": ra[t]["richtig_behandelt"], "richtig_b": rb[t]["richtig_behandelt"]} for t in ra]
    ca = {c["entitaet"]: c for c in a["abstimmung"]["anzahlen"]}
    counts = [{"entitaet": c["entitaet"], "geladen_a": ca[c["entitaet"]]["geladen"], "geladen_b": c["geladen"],
               "abgelehnt_a": ca[c["entitaet"]]["abgelehnt"], "abgelehnt_b": c["abgelehnt"]} for c in b["abstimmung"]["anzahlen"]]
    key = lambda f: (f["tabelle"], f["zeile"], f["fehlertyp"])
    ka, kb = {key(f) for f in fl_a}, {key(f) for f in fl_b}
    return {"a": a["run_id"], "b": b["run_id"], "recall": recall, "anzahlen": counts,
            "fehlerliste_geloest": len(ka - kb), "fehlerliste_neu": len(kb - ka), "fehlerliste_gleich": len(ka & kb)}
