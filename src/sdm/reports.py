"""German reports per Probelauf: Testprotokoll (HTML + PDF) and Datenqualitätsbericht for the business side."""
import csv
import hashlib
import html
import json
import os
import shutil
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

from .pipeline import diff_runs

CHROME = os.environ.get("SDM_CHROME", "/root/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")
e = html.escape

TYPE_TEXT = {  # fehlertyp -> (Titel, was bedeutet das, was ist zu tun)
    "pflichtfeld_leer": ("Pflichtangabe fehlt", "Ein Feld, ohne das der Datensatz nicht nutzbar ist, ist leer (z. B. Nachname, Postleitzahl, Betrag).",
                         "Angabe im Altsystem nachtragen; danach wird der Datensatz im nächsten Probelauf übernommen."),
    "malo_pruefziffer": ("Marktlokations-ID ungültig", "Die Prüfziffer der MaLo-ID stimmt nicht. Mit einer falschen MaLo-ID scheitert die Marktkommunikation.",
                         "Richtige MaLo-ID beim Netzbetreiber erfragen und im Altsystem korrigieren."),
    "iban_ungueltig": ("IBAN fehlerhaft", "Die Prüfsumme der IBAN stimmt nicht, wahrscheinlich ein Tippfehler. Die Lastschrift würde scheitern.",
                       "IBAN beim Kunden erfragen. Der Datensatz wird übernommen, aber markiert."),
    "verwaist": ("Zuordnung fehlt", "Der Datensatz verweist auf einen Kunden, eine Anlage oder einen Zähler, den es nicht gibt.",
                 "Prüfen, ob der Datensatz gelöscht werden kann oder welcher Eintrag gemeint ist."),
    "folgefehler": ("Folgefehler", "Der Datensatz selbst ist in Ordnung, aber der übergeordnete Datensatz wurde abgelehnt.",
                    "Keine eigene Aktion: wird mit dem übergeordneten Fehler behoben."),
    "datumsformat": ("Datumsformat abweichend", "Ein Datum steht nicht im vereinbarten Format TT.MM.JJJJ (z. B. 31.12.24 oder 2024-12-31).",
                     "Kennt das Mapping-Modell das Format, wird es automatisch umgewandelt; sonst Format im Modell ergänzen (technische Aufgabe)."),
    "umlaut_defekt": ("Umlaute defekt", "Umlaute wurden beim Export falsch kodiert (MÃ¼ller statt Müller).",
                      "Wird automatisch repariert, sofern die Reparatur im Modell aktiv ist."),
    "dublette": ("Möglicher doppelter Kunde", "Dieselbe Person scheint zweimal angelegt zu sein (gleiche Anschrift, sehr ähnlicher Name).",
                 "Prüfen und Datensätze zusammenführen; der zweite Eintrag wird bis dahin nicht übernommen."),
    "lieferzeitraum_ueberschneidung": ("Lieferzeiträume überschneiden sich", "Für dieselbe Marktlokation beginnt eine neue Belieferung, bevor die alte endet.",
                                       "Ein- und Auszugsdatum mit dem Kunden bzw. Vormieter klären."),
    "zaehlerstand_ruecklaeufig": ("Zählerstand sinkt", "Ein Zählerstand ist kleiner als der vorherige. Häufig ein Ablese- oder Tippfehler.",
                                  "Ablesung prüfen, ggf. Foto anfordern. Der Wert wird übernommen, aber markiert."),
    "abschlag_unplausibel": ("Abschlag passt nicht zum Verbrauch", "Der monatliche Abschlag ist viel höher oder niedriger als der erwartete Verbrauch.",
                             "Abschlag mit dem Kunden prüfen und neu festsetzen. Der Wert wird übernommen, aber markiert."),
    "wert_unbekannt": ("Unbekannter Schlüsselwert", "Ein Code (z. B. Sparte) ist im Modell nicht vorgesehen.", "Code im Modell ergänzen oder im Altsystem korrigieren."),
    "zahl_unlesbar": ("Zahl nicht lesbar", "Ein Zahlenfeld enthält Text.", "Wert im Altsystem korrigieren."),
}

CSS = """
@page { size: A4; margin: 16mm 14mm; }
body { font-family: Barlow, "Helvetica Neue", Arial, sans-serif; color: #22282b; font-size: 10.5pt; line-height: 1.45; max-width: 980px; margin: 24px auto; padding: 0 16px; }
h1 { font-size: 20pt; font-weight: 600; margin: 0 0 4px; }
h2 { font-size: 13pt; font-weight: 600; margin: 22px 0 8px; padding-top: 6px; border-top: 2px solid #383e42; break-after: avoid; }
.sub { color: #5b6468; margin: 0 0 14px; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 10px; font-size: 9.5pt; break-inside: auto; }
th, td { border-bottom: 1px solid #cfd4d2; padding: 4px 6px; text-align: left; vertical-align: top; }
th { background: #e6e9e7; font-weight: 600; }
td.n, th.n { text-align: right; font-variant-numeric: tabular-nums; }
.ok { color: #1f6b3f; font-weight: 600; } .bad { color: #a32019; font-weight: 600; }
.meta td:first-child { width: 34%; color: #5b6468; }
.sign { display: grid; grid-template-columns: repeat(3, 1fr); gap: 18px; margin-top: 10px; }
.sign div { border-top: 1px solid #22282b; padding-top: 4px; font-size: 9pt; color: #5b6468; height: 70px; }
.note { font-size: 9pt; color: #5b6468; }
"""


def de(n, d=0) -> str:
    """German number format: 4.223.604,00"""
    s = f"{n:,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def pct(x) -> str:
    return de(x * 100, 1) + " %"


def read_fehlerliste(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter=";"))


def data_hash(data_dir: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(data_dir.glob("*.csv")):
        h.update(p.read_bytes())
    return h.hexdigest()[:12]


def criteria(s: dict) -> list[tuple[str, bool, str]]:
    a, led = s["abstimmung"], s["ledger"]
    rows = [
        ("K1 Mengenabstimmung: Quelle = geladen + abgelehnt (alle Entitäten)", all(c["aufgegangen"] for c in a["anzahlen"]), ""),
        ("K2 Summenabstimmung Abschläge aufgegangen", a["summen"][0]["aufgegangen"], ""),
        ("K3 Verbrauch: keine Ablesungen innerhalb geladener Zähler verloren", all(x["aufgegangen"] for x in a["summen"][1:]), ""),
        ("K4 Erkennungsrate gegen Fehlerkatalog mindestens 95 %", led["gesamt"]["recall"] >= 0.95, pct(led["gesamt"]["recall"])),
        ("K5 Richtig behandelt mindestens 95 %", led["gesamt"]["richtig_behandelt"] / led["gesamt"]["injiziert"] >= 0.95,
         pct(led["gesamt"]["richtig_behandelt"] / led["gesamt"]["injiziert"])),
        ("K6 Keine ungeplanten Befunde (Fehlalarme)", led["ungeplante_befunde"] == 0, str(led["ungeplante_befunde"])),
    ]
    return rows


def mark(ok: bool) -> str:
    return '<span class="ok">bestanden</span>' if ok else '<span class="bad">nicht bestanden</span>'


def protocol_html(s: dict, fehlerliste: list[dict], data_dir: Path, prev: tuple[dict, list[dict]] | None) -> str:
    a, led = s["abstimmung"], s["ledger"]
    crit = criteria(s)
    passed = all(ok for _, ok, _ in crit)
    counts = "".join(
        f"<tr><td>{e(c['entitaet'])}</td><td class=n>{de(c['quelle'])}</td><td class=n>{de(c['geladen'])}</td>"
        f"<td class=n>{de(c['abgelehnt'])}</td><td class=n>{de(c['davon_folgefehler'])}</td><td class=n>{de(c['warnungen'])}</td>"
        f"<td class=n>{de(c['korrekturen'])}</td><td>{mark(c['aufgegangen'])}</td></tr>" for c in a["anzahlen"])
    sums = "".join(
        f"<tr><td>{e(x['groesse'])}</td><td class=n>{de(x['quelle'], 2 if '€' in x['groesse'] else 0)}</td>"
        f"<td class=n>{de(x['ziel'], 2 if '€' in x['groesse'] else 0)}</td><td class=n>{de(x['abgelehnt'], 2 if '€' in x['groesse'] else 0)}</td>"
        f"<td>{mark(x['aufgegangen'])}</td></tr>" for x in a["summen"])
    rec = "".join(
        f"<tr><td>{e(TYPE_TEXT[r['fehlertyp']][0])}</td><td class=n>{r['injiziert']}</td><td class=n>{r['erkannt']}</td>"
        f"<td class=n>{pct(r['recall'])}</td><td class=n>{r['richtig_behandelt']}</td></tr>" for r in led["je_typ"])
    by_type = Counter((f["fehlertyp"], f["schwere"]) for f in fehlerliste)
    fl = "".join(f"<tr><td>{e(TYPE_TEXT[t][0])}</td><td>{e(sw)}</td><td class=n>{de(n)}</td></tr>"
                 for (t, sw), n in sorted(by_type.items(), key=lambda kv: -kv[1]))
    examples = "".join(f"<tr><td>{e(f['tabelle'])}</td><td class=n>{f['zeile']}</td><td>{e(f['schwere'])}</td><td>{e(f['meldung'])}</td></tr>"
                       for f in [f for f in fehlerliste if f["fehlertyp"] != "folgefehler"][:15])
    crit_rows = "".join(f"<tr><td>{e(t)}</td><td>{e(v)}</td><td>{mark(ok)}</td></tr>" for t, ok, v in crit)
    diff_html = ""
    if prev:
        d = diff_runs(prev[0], s, prev[1], fehlerliste)
        rows = "".join(f"<tr><td>{e(TYPE_TEXT[r['fehlertyp']][0])}</td><td class=n>{pct(r['recall_a'])}</td><td class=n>{pct(r['recall_b'])}</td>"
                       f"<td class=n>{r['richtig_a']}</td><td class=n>{r['richtig_b']}</td></tr>" for r in d["recall"])
        diff_html = (f"<h2>7. Vergleich mit {e(d['a'])} (Modell {e(prev[0]['modell']['version'])})</h2>"
                     f"<p>Einträge der Fehlerliste: {de(d['fehlerliste_geloest'])} gelöst, {de(d['fehlerliste_neu'])} neu, "
                     f"{de(d['fehlerliste_gleich'])} unverändert.</p><table><tr><th>Fehlertyp</th><th class=n>Erkennung {e(d['a'])}</th>"
                     f"<th class=n>Erkennung {e(d['b'])}</th><th class=n>richtig {e(d['a'])}</th><th class=n>richtig {e(d['b'])}</th></tr>{rows}</table>")
    return f"""<!doctype html><html lang="de"><head><meta charset="utf-8"><title>Testprotokoll {e(s['run_id'])}</title><style>{CSS}</style></head><body>
<h1>Testprotokoll Probelauf {e(s['run_id'])}</h1>
<p class="sub">Migration der Stammdaten, fiktive Stadtwerke Musterstadt. Alle Daten sind synthetisch.</p>
<table class="meta">
<tr><td>Datum der Durchführung</td><td>{e(s['zeitpunkt'].replace('T', ' '))}</td></tr>
<tr><td>Probelauf-ID</td><td>{e(s['run_id'])}</td></tr>
<tr><td>Mapping-Modell</td><td>{e(s['modell']['datei'])}, Version {e(s['modell']['version'])}, Hash {e(s['modell']['hash'])}</td></tr>
<tr><td>Quelldaten</td><td>6 CSV-Tabellen, Hash {data_hash(data_dir)}</td></tr>
<tr><td>Laufzeit</td><td>{de(s['dauer_s'], 2)} s</td></tr>
<tr><td>Gesamtergebnis</td><td>{mark(passed)}</td></tr>
</table>
<h2>1. Abnahmekriterien</h2><table><tr><th>Kriterium</th><th>Wert</th><th>Ergebnis</th></tr>{crit_rows}</table>
<h2>2. Mengenabstimmung</h2>
<table><tr><th>Entität</th><th class=n>Quelle</th><th class=n>geladen</th><th class=n>abgelehnt</th><th class=n>davon Folgefehler</th><th class=n>Warnungen</th><th class=n>Korrekturen</th><th>Abstimmung</th></tr>{counts}</table>
<h2>3. Summenabstimmung</h2>
<table><tr><th>Größe</th><th class=n>Quelle</th><th class=n>Ziel</th><th class=n>abgelehnt</th><th>Abstimmung</th></tr>{sums}</table>
<p class="note">Verbrauch = letzter minus erster Zählerstand je Zähler. "abgelehnt" = Verbrauch der nicht geladenen Zähler. Geht die Zeile nicht auf, sind innerhalb geladener Zähler Ablesungen verloren gegangen.</p>
<h2>4. Erkennung gegen den Fehlerkatalog</h2>
<table><tr><th>Fehlertyp</th><th class=n>eingebaut</th><th class=n>erkannt</th><th class=n>Erkennungsrate</th><th class=n>richtig behandelt</th></tr>{rec}
<tr><th>Gesamt</th><th class=n>{led['gesamt']['injiziert']}</th><th class=n>{led['gesamt']['erkannt']}</th><th class=n>{pct(led['gesamt']['recall'])}</th><th class=n>{led['gesamt']['richtig_behandelt']}</th></tr></table>
<p class="note">Der Fehlerkatalog wird beim Erzeugen der Testdaten geschrieben und enthält jeden absichtlich eingebauten Fehler. Ungeplante Befunde: {led['ungeplante_befunde']}.</p>
<h2>5. Fehlerliste (Zusammenfassung)</h2>
<table><tr><th>Fehlertyp</th><th>Schwere</th><th class=n>Anzahl</th></tr>{fl}</table>
<p class="note">Fehler = nicht übernommen. Warnung = übernommen und markiert. Vollständige Liste: fehlerliste.csv ({de(len(fehlerliste))} Einträge).</p>
<h2>6. Beispiele aus der Fehlerliste</h2>
<table><tr><th>Tabelle</th><th class=n>Zeile</th><th>Schwere</th><th>Meldung</th></tr>{examples}</table>
{diff_html}
<h2>{8 if prev else 7}. Freigabe</h2>
<div class="sign"><div>Durchgeführt (Name, Datum, Unterschrift)</div><div>Geprüft Fachbereich (Name, Datum, Unterschrift)</div><div>Freigabe Projektleitung (Name, Datum, Unterschrift)</div></div>
</body></html>"""


def quality_html(s: dict, fehlerliste: list[dict]) -> str:
    """Business-readable: what is wrong, how many records, what the Fachbereich has to do. No technical terms."""
    by_type = defaultdict(list)
    for f in fehlerliste:
        by_type[f["fehlertyp"]].append(f)
    kunden = next(c for c in s["abstimmung"]["anzahlen"] if c["entitaet"] == "kunde")
    korr = {k.split("|")[0]: n for k, n in s["befunde"].items() if k.endswith("|Korrektur")}
    sections = []
    for t, rows in sorted(by_type.items(), key=lambda kv: (kv[0] == "folgefehler", -len(kv[1]))):
        title, what, todo = TYPE_TEXT[t]
        sample = ", ".join(sorted({r["schluessel"] for r in rows}, key=lambda k: (len(k), k))[:12])
        sections.append(f"<h2>{e(title)}: {de(len(rows))} Datensätze</h2><p>{e(what)}</p><p><b>Was zu tun ist:</b> {e(todo)}</p>"
                        f"<p class='note'>Beispiele (Nummer oder Zeile): {e(sample)}{' …' if len(rows) > 12 else ''}</p>")
    auto = "".join(f"<li>{e(TYPE_TEXT[t][0])}: {de(n)} Werte automatisch korrigiert</li>" for t, n in korr.items())
    return f"""<!doctype html><html lang="de"><head><meta charset="utf-8"><title>Datenqualitätsbericht {e(s['run_id'])}</title><style>{CSS}</style></head><body>
<h1>Datenqualitätsbericht</h1>
<p class="sub">Probelauf {e(s['run_id'])} vom {e(s['zeitpunkt'][:10])}, fiktive Stadtwerke Musterstadt (synthetische Daten). Für den Fachbereich.</p>
<p>Von {de(kunden['quelle'])} Kundendatensätzen wurden {de(kunden['geladen'])} übernommen. Insgesamt brauchen
{de(len({(f['tabelle'], f['zeile']) for f in fehlerliste if f['fehlertyp'] != 'folgefehler'}))} Datensätze eine Klärung. Die Liste unten ist nach Häufigkeit sortiert.
Folgefehler stehen am Ende: Sie verschwinden, sobald der jeweilige Hauptfehler behoben ist.</p>
{''.join(sections)}
<h2>Automatisch korrigiert</h2><ul>{auto or '<li>keine</li>'}</ul>
</body></html>"""


def to_pdf(html_path: Path) -> Path | None:
    chrome = CHROME if os.path.exists(CHROME) else shutil.which("chromium") or shutil.which("google-chrome")
    if not chrome:
        return None
    pdf = html_path.with_suffix(".pdf")
    subprocess.run([chrome, "--headless=new", "--no-sandbox", "--no-pdf-header-footer", f"--print-to-pdf={pdf}",
                    html_path.resolve().as_uri()], check=True, capture_output=True, timeout=120)
    return pdf


def write_reports(run_dir: Path, data_dir: Path) -> list[Path]:
    s = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    fl = read_fehlerliste(run_dir / "fehlerliste.csv")
    prev_dir = run_dir.parent / f"PL-{s['probelauf'] - 1:03d}"
    prev = None
    if (prev_dir / "summary.json").exists():
        prev = (json.loads((prev_dir / "summary.json").read_text(encoding="utf-8")), read_fehlerliste(prev_dir / "fehlerliste.csv"))
    out = []
    for name, content in (("testprotokoll", protocol_html(s, fl, data_dir, prev)), ("qualitaetsbericht", quality_html(s, fl))):
        p = run_dir / f"{name}.html"
        p.write_text(content, encoding="utf-8")
        out += [p, to_pdf(p)]
    return [p for p in out if p]
