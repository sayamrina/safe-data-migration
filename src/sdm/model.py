"""The declarative mapping model: loading, transformations and generated mapping documentation."""
import hashlib
import html
from pathlib import Path

import yaml


def load_model(path: Path) -> dict:
    text = Path(path).read_text(encoding="utf-8")
    model = yaml.safe_load(text)
    model["_hash"] = hashlib.sha256(text.encode()).hexdigest()[:12]
    model["_pfad"] = str(path)
    return model


def repair_umlauts(s: str) -> str:
    """Undo UTF-8 text that was decoded as Latin-1 ("MÃ¼ller" -> "Müller")."""
    if "Ã" not in s:
        return s
    try:
        return s.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return s


TRANSFORMS = {
    "trim": lambda s: s.strip(),
    "gross": lambda s: s.upper(),
    "umlaut_reparieren": repair_umlauts,
    "leerzeichen_entfernen": lambda s: s.replace(" ", ""),
    "plz_fuenfstellig": lambda s: s.zfill(5) if s.isdigit() else s,
    "dezimal_komma": lambda s: s.replace(".", "").replace(",", "."),
    "offenes_ende": lambda s: "" if s.strip() == "31.12.9999" else s,
}

TRANSFORM_TEXT = {
    "trim": "Leerzeichen am Anfang und Ende entfernen",
    "gross": "in Großbuchstaben umwandeln",
    "umlaut_reparieren": "falsch kodierte Umlaute reparieren (MÃ¼ller → Müller)",
    "leerzeichen_entfernen": "alle Leerzeichen entfernen",
    "plz_fuenfstellig": "Postleitzahl links mit 0 auf 5 Stellen auffüllen",
    "dezimal_komma": "Dezimalkomma in Dezimalpunkt umwandeln",
    "offenes_ende": "31.12.9999 bedeutet unbefristet und wird leer",
}
RULE_TEXT = {
    "pflicht": "Pflichtfeld, darf nicht leer sein",
    "malo_pruefziffer": "MaLo-ID: 11 Ziffern, Prüfziffer nach BDEW",
    "iban": "IBAN-Prüfsumme (Modulo 97)",
    "referenz": "Verweis muss auf einen geladenen Datensatz zeigen",
}
CHECK_TEXT = {
    "dubletten": "Dublettensuche: gleiche Anschrift (PLZ, Hausnummer) und ähnlicher Name/Straße ab Ähnlichkeit {schwelle} %",
    "lieferzeitraum_ueberschneidung": "Lieferzeiträume derselben MaLo-ID dürfen sich nicht überschneiden",
    "zaehlerstand_monoton": "Zählerstände eines Zählers dürfen über die Zeit nicht sinken",
    "abschlag_plausibel": "Jahressumme der Abschläge muss zwischen {min_faktor}- und {max_faktor}-fachem der erwarteten Kosten liegen",
}
DATE_TEXT = {"%d.%m.%Y": "TT.MM.JJJJ", "%Y-%m-%d": "JJJJ-MM-TT", "%d.%m.%y": "TT.MM.JJ"}


def rule_label(r) -> str:
    if isinstance(r, dict):
        (name, target), = r.items()
        return f"Verweis auf {target}"
    return RULE_TEXT.get(r, r)


def mapping_rows(model: dict):
    """One row per target field, shared by the Markdown and HTML documentation."""
    for ent, spec in model["entitaeten"].items():
        for feld, f in spec["felder"].items():
            steps = [TRANSFORM_TEXT[t] for t in f.get("transform", [])]
            if f["typ"] == "datum":
                steps.append("Datum lesen: " + ", ".join(DATE_TEXT[x] for x in f["formate"]))
            if f.get("werte"):
                steps.append("Werte: " + ", ".join(f"{k} → {v}" for k, v in f["werte"].items()))
            yield {"entitaet": ent, "feld": feld, "typ": f["typ"], "quelle": f"{spec['quelle']}.{f['quelle']}",
                   "transform": "; ".join(steps) or "–", "regeln": "; ".join(rule_label(r) for r in f.get("regeln", [])) or "–",
                   "beschreibung": f.get("beschreibung", "")}


def checks_of(model: dict):
    for ent, spec in model["entitaeten"].items():
        for name, params in (spec.get("pruefungen") or {}).items():
            yield ent, CHECK_TEXT[name].format(**(params or {}))


def mapping_markdown(model: dict) -> str:
    out = [f"# Mapping-Dokumentation – Modell {model['version']}", "",
           f"Automatisch erzeugt aus `{Path(model['_pfad']).name}` (Hash `{model['_hash']}`). Nicht von Hand bearbeiten.", "",
           model["beschreibung"].strip(), ""]
    current = None
    for r in mapping_rows(model):
        if r["entitaet"] != current:
            current = r["entitaet"]
            spec = model["entitaeten"][current]
            out += ["", f"## {current} (Quelle: {spec['quelle']})", "",
                    "| Zielfeld | Typ | Quellspalte | Transformation | Regeln | Bedeutung |", "|---|---|---|---|---|---|"]
        out.append(f"| {r['feld']} | {r['typ']} | {r['quelle']} | {r['transform']} | {r['regeln']} | {r['beschreibung']} |")
    out += ["", "## Prüfungen über mehrere Datensätze", ""]
    out += [f"- **{ent}**: {text}" for ent, text in checks_of(model)]
    return "\n".join(out) + "\n"


def mapping_html(model: dict) -> str:
    e = html.escape
    rows, current = [], None
    for r in mapping_rows(model):
        if r["entitaet"] != current:
            if current:
                rows.append("</tbody></table>")
            current = r["entitaet"]
            rows.append(f"<h2>{e(current)} <small>Quelle: {e(model['entitaeten'][current]['quelle'])}</small></h2>"
                        "<table><thead><tr><th>Zielfeld</th><th>Typ</th><th>Quellspalte</th><th>Transformation</th>"
                        "<th>Regeln</th><th>Bedeutung</th></tr></thead><tbody>")
        rows.append("<tr>" + "".join(f"<td>{e(r[k])}</td>" for k in ("feld", "typ", "quelle", "transform", "regeln", "beschreibung")) + "</tr>")
    rows.append("</tbody></table>")
    checks = "".join(f"<li><b>{e(ent)}</b>: {e(t)}</li>" for ent, t in checks_of(model))
    return f"""<!doctype html><html lang="de"><head><meta charset="utf-8"><title>Mapping-Dokumentation {e(model['version'])}</title>
<style>body{{font-family:Barlow,Arial,sans-serif;color:#22282b;max-width:1100px;margin:32px auto;padding:0 16px;line-height:1.45}}
h1{{font-weight:600}}h2{{margin-top:28px;font-weight:600}}h2 small{{font-weight:400;color:#5b6468;font-size:.8em}}
table{{border-collapse:collapse;width:100%;font-size:.9rem}}th,td{{border-bottom:1px solid #cfd4d2;padding:6px 8px;text-align:left;vertical-align:top}}
th{{background:#e6e9e7}}</style></head><body>
<h1>Mapping-Dokumentation – Modell {e(model['version'])}</h1>
<p>Automatisch erzeugt aus <code>{e(Path(model['_pfad']).name)}</code> (Hash <code>{e(model['_hash'])}</code>). Synthetische Daten der fiktiven Stadtwerke Musterstadt.</p>
<p>{e(model['beschreibung'].strip())}</p>{''.join(rows)}<h2>Prüfungen über mehrere Datensätze</h2><ul>{checks}</ul></body></html>"""
