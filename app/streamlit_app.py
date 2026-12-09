"""SDM – Safe Data Migration: Testbank für die Migration von Versorger-Stammdaten (synthetische Daten)."""
import csv
import html
import json
import os
import sys
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sdm.llm import DEFAULT_MODEL, PRICES  # noqa: E402
from sdm.model import load_model, mapping_rows  # noqa: E402
from sdm.reports import TYPE_TEXT, criteria, de  # noqa: E402

MAX_LIVE = 5
DATA, RES, RUNS = ROOT / "data" / "legacy", ROOT / "results", ROOT / "results" / "runs"
MODELS = {"Modell 1.0 (erster Entwurf)": ROOT / "mapping" / "model_v1.yaml", "Modell 2.0 (nach Probelauf 1)": ROOT / "mapping" / "model.yaml"}
TABLE_TEXT = {"geschaeftspartner": "Geschäftspartner", "vertragskonten": "Vertragskonten", "anlagen": "Anlagen / Marktlokationen",
              "zaehler": "Zähler", "ablesungen": "Ablesungen", "abschlaege": "Abschläge"}
e = html.escape

st.set_page_config(page_title="SDM – Safe Data Migration", page_icon="🔌", layout="wide")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Barlow:wght@400;500;600&family=Barlow+Semi+Condensed:wght@500;600;700&display=swap');
:root { --plate:#2f3538; --plate2:#3a4145; --plate-line:#4b5458; --on:#eef0ee; --onm:#aeb7b9;
        --page:#f3f4f2; --sheet:#ffffff; --cabinet:#e3e6e4; --rule:#cbd1ce; --ink:#1e2427; --muted:#5b6569;
        --drum:#151718; --digit:#f4f3ee; --red:#b3261e; --ok:#2c7548; --warn:#c98a00; }
html, body, .stApp, .stMarkdown, p, li, label, button, input, textarea, select, td, th { font-family: "Barlow", system-ui, sans-serif; }
[data-testid="stIconMaterial"], .material-symbols-rounded { font-family: "Material Symbols Rounded" !important; }
.stApp { background: var(--page); }
.block-container { padding-top: 3.2rem; padding-bottom: 4rem; max-width: 1180px; }
h1, h2, h3, h4 { font-family: "Barlow Semi Condensed", "Barlow", sans-serif !important; font-weight: 600 !important; color: var(--ink); letter-spacing: 0; }
h3 { font-size: 1.35rem !important; }

.pf-banner { background: var(--plate2); color: var(--onm); padding: 8px 18px; border-radius: 6px 6px 0 0; font-size: 0.88rem; border-bottom: 1px solid var(--plate-line); }
.pf-banner a { color: var(--on); }
.plate { background: var(--plate); color: var(--on); border-radius: 0 0 6px 6px; padding: 30px 30px 26px; margin-bottom: 22px; position: relative; }
.plate::before, .plate::after { content: ""; position: absolute; top: 14px; width: 9px; height: 9px; border-radius: 50%;
        background: radial-gradient(circle at 35% 35%, #7d878b, #3a4145); }
.plate::before { left: 12px; } .plate::after { right: 12px; }
.plate h1 { color: var(--on); font-size: clamp(2rem, 4.4vw, 3.1rem); line-height: 1.02; margin: 0 0 10px; padding: 0; font-weight: 700 !important; }
.plate p.lead { color: var(--on); font-size: 1.08rem; line-height: 1.5; max-width: 44rem; margin: 0 0 6px; }
.plate p.syn { color: var(--onm); font-size: 0.92rem; margin: 0 0 22px; max-width: 44rem; }
.registers { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 18px; border-top: 1px solid var(--plate-line); padding-top: 18px; }
.reg .label { font-size: 0.85rem; color: var(--onm); margin-bottom: 7px; line-height: 1.3; min-height: 2.3em; }
.drums { display: inline-flex; gap: 2px; padding: 4px; background: #0c0d0e; border-radius: 4px; box-shadow: inset 0 1px 3px rgba(0,0,0,.6); }
.drums i { font-style: normal; font-family: "Barlow Semi Condensed", sans-serif; font-weight: 600; font-size: 1.55rem; line-height: 1;
           width: 1.05em; padding: 6px 0 5px; text-align: center; color: var(--digit); font-variant-numeric: tabular-nums;
           background: linear-gradient(#2b2e30 0%, var(--drum) 22%, var(--drum) 78%, #2b2e30 100%); border-radius: 2px; }
.drums i.z { color: #6f7578; }
.drums.red i { background: linear-gradient(#d24b42 0%, var(--red) 22%, var(--red) 78%, #8a1c16 100%); color: #fff; }
.drums.red i.z { color: #f1b3ae; }
.reg .unit { font-size: 0.8rem; color: var(--onm); margin-top: 6px; }
@media (prefers-reduced-motion: no-preference) {
  .drums i { animation: roll .7s cubic-bezier(.2,.8,.2,1) both; animation-delay: calc(var(--d) * 70ms); }
  @keyframes roll { from { transform: translateY(-40%); opacity: 0; } to { transform: none; opacity: 1; } }
}

.stTabs [role="tablist"] { gap: 2px; border-bottom: 2px solid var(--plate); }
.stTabs [role="tab"] { padding: 9px 16px; background: var(--cabinet); border-radius: 4px 4px 0 0; }
.stTabs [aria-selected="true"] { background: var(--plate); }
.stTabs [aria-selected="true"] p { color: var(--on) !important; }
.stTabs [role="tab"] p { font-size: 1rem; font-weight: 600; font-family: "Barlow Semi Condensed", sans-serif; }
.stTabs [data-baseweb="tab-highlight"] { display: none; }

.intro { color: var(--muted); max-width: 52rem; font-size: 1rem; line-height: 1.5; margin: 4px 0 14px; }
.verdict { display: flex; gap: 12px; align-items: baseline; flex-wrap: wrap; padding: 12px 16px; border-left: 5px solid var(--ok);
           background: var(--sheet); margin: 6px 0 16px; }
.verdict.bad { border-left-color: var(--red); }
.verdict b { font-family: "Barlow Semi Condensed", sans-serif; font-size: 1.3rem; }
.crit { width: 100%; border-collapse: collapse; background: var(--sheet); font-size: 0.95rem; margin-bottom: 18px; }
.crit td { padding: 7px 10px; border-bottom: 1px solid var(--rule); vertical-align: top; }
.crit td.r { white-space: nowrap; font-weight: 600; text-align: right; }
.ok { color: var(--ok); } .bad { color: var(--red); }
.cause { display: grid; grid-template-columns: 5.2rem minmax(0, 1fr); gap: 16px; padding: 14px 0; border-top: 1px solid var(--rule); }
.cause .n { font-family: "Barlow Semi Condensed", sans-serif; font-size: 2rem; font-weight: 600; line-height: 1; text-align: right; font-variant-numeric: tabular-nums; }
.cause .n small { display: block; font-family: "Barlow", sans-serif; font-size: 0.75rem; font-weight: 400; color: var(--muted); margin-top: 4px; }
.cause h4 { margin: 0 0 4px; padding: 0; font-size: 1.15rem; }
.cause p { margin: 0 0 4px; line-height: 1.45; }
.cause .facts { color: var(--muted); font-size: 0.86rem; }
.lvl { display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 6px; }
.lvl.ERROR { background: var(--red); } .lvl.WARNING { background: var(--warn); } .lvl.INFO { background: var(--ok); }
.note { color: var(--muted); font-size: 0.88rem; }
.foot { color: var(--muted); font-size: 0.85rem; margin-top: 38px; border-top: 1px solid var(--rule); padding-top: 14px; }
@media (max-width: 760px) {
  .plate { padding: 24px 16px 20px; }
  .registers { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px 12px; }
  .drums i { font-size: 1.2rem; }
  .cause { grid-template-columns: 3.8rem minmax(0, 1fr); gap: 10px; }
  .cause .n { font-size: 1.5rem; }
  .stTabs [role="tab"] { padding: 8px 9px; }
}
</style>
""", unsafe_allow_html=True)


# ---------- data ----------------------------------------------------------------------------------------------------
@st.cache_data
def _read_json(path: str, mtime: float):
    return json.loads(Path(path).read_text(encoding="utf-8"))


@st.cache_data
def _read_table(path: str, mtime: float) -> pd.DataFrame:
    return pd.read_csv(path, sep=";", dtype=str, keep_default_na=False)


def read_json(path: str):  # the file's mtime is part of the cache key, so a new run is picked up
    return _read_json(path, Path(path).stat().st_mtime)


def read_table(path: str) -> pd.DataFrame:
    return _read_table(path, Path(path).stat().st_mtime)


def run_ids():
    return sorted(p.name for p in RUNS.iterdir() if (p / "summary.json").exists())


def api_key() -> bool:
    if os.environ.get("OPENAI_API_KEY"):
        return True
    try:
        key = st.secrets.get("OPENAI_API_KEY")
    except Exception:  # no secrets file in local runs
        key = None
    if key:
        os.environ["OPENAI_API_KEY"] = key
    return bool(key)


def live_left() -> int:
    return MAX_LIVE - st.session_state.setdefault("live_calls", 0)


def use_live_call():
    st.session_state["live_calls"] = st.session_state.get("live_calls", 0) + 1


def drums(n: int, places: int = 6, red: bool = False) -> str:
    s = str(n).zfill(places)
    lead = len(s) - len(str(n))
    cells = "".join(f'<i class="{"z" if i < lead else ""}" style="--d:{i}">{c}</i>' for i, c in enumerate(s))
    return f'<span class="drums{" red" if red else ""}" role="img" aria-label="{n}">{cells}</span>'


ids = run_ids()
latest = read_json(str(RUNS / ids[-1] / "summary.json"))
total_src = sum(c["quelle"] for c in latest["abstimmung"]["anzahlen"])
total_ok = sum(c["geladen"] for c in latest["abstimmung"]["anzahlen"])
total_bad = sum(c["abgelehnt"] for c in latest["abstimmung"]["anzahlen"])
led = latest["ledger"]["gesamt"]

st.markdown(f"""
<div class="pf-banner">This app was developed by Amrina as part of a portfolio.
<a href="https://sayamrina.github.io/" target="_blank" rel="noopener">View the portfolio</a></div>
<div class="plate">
  <h1>SDM – Safe Data Migration</h1>
  <p class="lead">Eine Testbank für die Migration von Stammdaten eines Energieversorgers: Altdaten prüfen, Felder per
     Modell abbilden, Probeläufe abstimmen und jede Abweichung begründen. KI schlägt das Mapping vor und fasst Logs
     zusammen; die Prüfungen selbst sind feste Regeln.</p>
  <p class="syn">Alle Daten sind synthetisch und gehören zu den erfundenen Stadtwerken Musterstadt. Fehler wurden absichtlich
     eingebaut und protokolliert, damit sich messen lässt, was die Migration findet.</p>
  <div class="registers">
    <div class="reg"><div class="label">Datensätze im Altsystem-Export</div>{drums(total_src)}<div class="unit">6 Tabellen</div></div>
    <div class="reg"><div class="label">übernommen in {e(latest['run_id'])}</div>{drums(total_ok)}<div class="unit">Modell {e(latest['modell']['version'])}</div></div>
    <div class="reg"><div class="label">abgelehnt, mit Grund in der Fehlerliste</div>{drums(total_bad, red=True)}<div class="unit">nichts geht stillschweigend verloren</div></div>
    <div class="reg"><div class="label">eingebaute Fehler erkannt</div>{drums(led['erkannt'], 4)}<div class="unit">von {led['injiziert']} im Fehlerkatalog</div></div>
  </div>
</div>
""", unsafe_allow_html=True)

tab_data, tab_map, tab_run, tab_log, tab_rep = st.tabs(["Daten", "Mapping", "Probelauf", "Logs", "Berichte"])

# ---------- Daten ---------------------------------------------------------------------------------------------------
with tab_data:
    st.markdown('<p class="intro">Der Export des Altsystems: sechs CSV-Tabellen mit den kurzen Spaltennamen, wie sie dort heißen. '
                'Das Profil zeigt je Spalte, wie viele Werte fehlen und in welchen Formaten sie vorkommen '
                '(9 = Ziffer, A = Buchstabe, A+ = mehrere Buchstaben).</p>', unsafe_allow_html=True)
    prof = read_json(str(RES / "profil.json"))
    table = st.selectbox("Tabelle", list(TABLE_TEXT), format_func=lambda t: f"{TABLE_TEXT[t]} ({t}.csv)")
    df = read_table(str(DATA / f"{table}.csv"))
    st.caption(f"{de(len(df))} Zeilen, {len(df.columns)} Spalten. Erste Zeilen:")
    st.dataframe(df.head(8), hide_index=True, width="stretch")
    rows = []
    for col, p in prof[table].items():
        rows.append({"Spalte": col, "leer": p["leer_quote"], "verschieden": p["verschieden"],
                     "Formate": ", ".join(f"{f['muster']} ({f['anteil']:.1%})" for f in p["formate"][:3]),
                     "defekte Umlaute": p["auffaellig_kodiert"],
                     "häufigste Werte": ", ".join(str(v["wert"]) for v in p["haeufigste_werte"][:3])})
    st.markdown("#### Profil")
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                 column_config={"leer": st.column_config.NumberColumn(format="percent")})
    with st.expander("Datenkatalog: Beschreibung der Spalten (Grundlage für die KI-Vorschläge)"):
        st.markdown("## " + (ROOT / "docs" / "datenkatalog.md").read_text(encoding="utf-8").split("\n## ", 1)[1])
    with st.expander("Fehlerkatalog: welche Fehler absichtlich eingebaut wurden"):
        ledger = read_table(str(ROOT / "data" / "error_ledger.csv"))
        cnt = ledger.groupby("fehlertyp").size().reset_index(name="Anzahl")
        cnt["Fehlertyp"] = cnt["fehlertyp"].map(lambda t: TYPE_TEXT[t][0])
        st.dataframe(cnt[["Fehlertyp", "Anzahl"]].sort_values("Anzahl", ascending=False), hide_index=True, width="stretch")
        st.dataframe(ledger.head(200), hide_index=True, width="stretch", height=260)

# ---------- Mapping -------------------------------------------------------------------------------------------------
with tab_map:
    st.markdown('<p class="intro">Das Mapping ist ein Modell in einer YAML-Datei: Zielfeld, Quellspalte, Umwandlung, Prüfregeln. '
                'Transformation und Prüfungen lesen nur dieses Modell. Wer es ändert, ändert das Verhalten, ohne Code anzufassen.</p>',
                unsafe_allow_html=True)
    choice = st.radio("Modell", list(MODELS), index=1, horizontal=True)
    model = load_model(MODELS[choice])
    mdf = pd.DataFrame(list(mapping_rows(model))).rename(columns={
        "entitaet": "Entität", "feld": "Zielfeld", "typ": "Typ", "quelle": "Quellspalte", "transform": "Umwandlung",
        "regeln": "Regeln", "beschreibung": "Bedeutung"})
    st.dataframe(mdf, hide_index=True, width="stretch", height=320)
    st.caption(f"{model['_pfad'].split('/')[-1]}, Hash {model['_hash']}. {model['beschreibung'].strip()}")
    with st.expander("Was sich von Modell 1.0 zu 2.0 geändert hat"):
        st.markdown("- Datumsformat **TT.MM.JJ** zusätzlich erlaubt (ein Teilsystem hat Ablesedaten zweistellig exportiert)\n"
                    "- **Umlaut-Reparatur** für Namen, Straße und Ort (UTF-8-Text, der als Latin-1 gelesen wurde)\n"
                    "- Dublettensuche mit Ähnlichkeit **90 %** statt nur exakter Gleichheit\n"
                    "- neue Prüfung **Abschlag passt zum Jahresverbrauch** (Faktor 0,5 bis 2)")
        st.code(Path(MODELS[choice]).read_text(encoding="utf-8")[:1800] + "\n…", language="yaml")

    st.markdown("### KI-Vorschläge für das Mapping")
    st.markdown('<p class="intro">Für jedes Zielfeld sucht BM25 die fünf passendsten Einträge im Datenkatalog. Das Sprachmodell wählt '
                'daraus eine Quellspalte, begründet sie und schätzt seine Sicherheit. Drei Zielfelder haben im Altsystem keine '
                'Quelle (E-Mail, Geburtsdatum, Messstellenbetreiber); dort ist "keine Quelle" die richtige Antwort. '
                'Das Ergebnis ist ein Entwurf: Ein Mensch übernimmt oder ändert jeden Vorschlag.</p>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    llm_name = c1.radio("Sprachmodell", list(PRICES), horizontal=True)
    hint = c2.radio("Fall", ["mit Tabellenhinweis", "ohne Tabellenhinweis (schwerer)"], horizontal=True) == "mit Tabellenhinweis"
    stored = read_json(str(RES / "mapping" / f"vorschlaege_{llm_name}{'' if hint else '_ohne_hinweis'}.json"))
    gold = {(t["entitaet"], t["feld"]): t["gold"] for t in yaml.safe_load((ROOT / "mapping" / "zielschema.yaml").read_text(encoding="utf-8"))["felder"]}
    sug = stored["vorschlaege"]
    edit = pd.DataFrame([{"übernehmen": s["quelle"] is not None and s.get("quelle_im_katalog", True),
                          "Zielfeld": f"{s['entitaet']}.{s['feld']}", "Vorschlag": s["quelle"] or "keine Quelle",
                          "richtig": s["quelle"] == gold[(s["entitaet"], s["feld"])], "Sicherheit": s["konfidenz"],
                          "Begründung": s["begruendung"]} for s in sug])
    edited = st.data_editor(edit, hide_index=True, width="stretch", height=320, disabled=["Zielfeld", "richtig", "Sicherheit", "Begründung"],
                            column_config={"Sicherheit": st.column_config.ProgressColumn(min_value=0, max_value=1, format="%.2f"),
                                           "richtig": st.column_config.CheckboxColumn(help="gegen das von Hand geprüfte Gold-Mapping")})
    m = stored["metriken"]
    st.caption(f"Gespeicherter Lauf: {m['felder']} Felder, Accuracy {de(m['accuracy'] * 100, 1)} %, Kosten {de(m['kosten_usd'], 4)} USD. "
               "Die Spalte 'richtig' kennt das Sprachmodell nicht.")
    if st.button("Angehakte Vorschläge in einen Modellentwurf übernehmen"):
        from sdm.suggest import apply_to_model
        accepted = [{"entitaet": r["Zielfeld"].split(".")[0], "feld": r["Zielfeld"].split(".")[1], "quelle": r["Vorschlag"]}
                    for _, r in edited.iterrows() if r["übernehmen"] and r["Vorschlag"] != "keine Quelle"]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "model_vorschlag.yaml"
            n = apply_to_model(ROOT / "mapping" / "model.yaml", accepted, out)
            st.session_state["draft"] = (n, len(accepted), out.read_text(encoding="utf-8"))
    if "draft" in st.session_state:
        n, k, text = st.session_state["draft"]
        st.success(f"{k} Vorschläge übernommen, {n} Felder weichen vom aktuellen Modell 2.0 ab.")
        st.download_button("Modellentwurf herunterladen (YAML)", text, "model_vorschlag.yaml", "text/yaml")

    field = st.selectbox("Abgerufene Katalogeinträge für ein Feld ansehen", [f"{s['entitaet']}.{s['feld']}" for s in sug])
    s = next(x for x in sug if f"{x['entitaet']}.{x['feld']}" == field)
    catalog = {c.split("\n", 1)[0].strip(): c.split("\n", 1)[1].split("\n## ")[0].strip()
               for c in (ROOT / "docs" / "datenkatalog.md").read_text(encoding="utf-8").split("### ")[1:]}
    st.dataframe(pd.DataFrame([{"Rang": i + 1, "Katalogeintrag": r["id"], "BM25": r["score"], "Text": catalog[r["id"]]}
                               for i, r in enumerate(s["rag_quellen"])]), hide_index=True, width="stretch")
    st.markdown(f"**Vorschlag:** {e(s['quelle'] or 'keine Quelle')}. **Gold:** {e(gold[(s['entitaet'], s['feld'])] or 'keine Quelle')}. "
                f"**Vorgeschlagene Umwandlung:** {e(s['transformation'] or '–')}")
    live = st.button(f"Dieses Feld live neu vorschlagen lassen ({llm_name})", disabled=not api_key() or live_left() <= 0)
    if not api_key():
        st.caption("Ohne API-Schlüssel zeigt die App die gespeicherten Ergebnisse.")
    elif live_left() <= 0:
        st.caption(f"Die {MAX_LIVE} Live-Aufrufe dieser Sitzung sind verbraucht. Neu laden startet eine neue Sitzung.")
    if live:
        from sdm.suggest import BM25, load_catalog, load_targets, retrieve, suggest_field
        cat = load_catalog(ROOT / "docs" / "datenkatalog.md")
        target = next(t for t in load_targets(ROOT / "mapping" / "zielschema.yaml") if f"{t['entitaet']}.{t['feld']}" == field)
        with st.spinner("Frage das Sprachmodell…"):
            res = suggest_field(llm_name, target, retrieve(BM25([f"{c['id']} {c['text']}" for c in cat]), cat, target, hint=hint), hint)
        use_live_call()
        st.json({k: res[k] for k in ("quelle", "transformation", "begruendung", "konfidenz", "kosten_usd", "latenz_s")})

    st.markdown("### Modellvergleich")
    rows = []
    for suffix, label in (("", "mit Tabellenhinweis"), ("_ohne_hinweis", "ohne Tabellenhinweis")):
        for r in read_json(str(RES / "mapping" / f"vergleich{suffix}.json")):
            rows.append({"Fall": label, "Modell": r["modell"], "Accuracy": r["accuracy"], "Precision": r["precision"],
                         "erfundene Quelle": f"{r['erfunden_bei_feld_ohne_quelle']} von {r['felder_ohne_quelle']}",
                         "Tabellenname falsch geschrieben": r.get("quelle_nicht_im_katalog", 0),
                         "Sicherheit richtig / falsch": f"{r['konfidenz_richtig']} / {r['konfidenz_falsch'] if r['konfidenz_falsch'] is not None else '–'}",
                         "Kosten (USD, 33 Felder)": r["kosten_usd"], "Latenz Mittel (s)": r["latenz_mittel_s"], "Latenz p95 (s)": r["latenz_p95_s"]})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                 column_config={"Accuracy": st.column_config.NumberColumn(format="percent"),
                                "Precision": st.column_config.NumberColumn(format="percent"),
                                "Kosten (USD, 33 Felder)": st.column_config.NumberColumn(format="%.4f")})
    st.markdown('<p class="note">Die beiden GPT-5.6-Modelle lösen alle 33 Felder, mit und ohne Tabellenhinweis; gpt-5.6-luna kostet dabei '
                'ein Zehntel von gpt-5.6-terra und ist deshalb voreingestellt. Ohne Hinweis fällt gpt-4o-mini auf 81,8 %: '
                'Fünfmal schreibt es den Tabellennamen falsch ("anlangen" statt "anlagen"), und bei falschen Antworten ist es '
                'sicherer als bei richtigen (0,98 gegenüber 0,88). Deshalb prüft der Code jeden Vorschlag gegen die abgerufenen Katalogeinträge, und '
                'ein Mensch gibt das Mapping frei. Retrieval: Die richtige Spalte war in allen Fällen unter den Top 5.</p>',
                unsafe_allow_html=True)

# ---------- Probelauf -----------------------------------------------------------------------------------------------
with tab_run:
    st.markdown('<p class="intro">Ein Probelauf liest den Export, wendet das Modell an, prüft mit festen Regeln und lädt in eine '
                'SQLite-Zieldatenbank. Danach wird abgestimmt: Quelle = geladen + abgelehnt, für Anzahlen und Summen. '
                'Der Fehlerkatalog zeigt, wie viele der eingebauten Fehler gefunden und richtig behandelt wurden.</p>', unsafe_allow_html=True)
    rid = st.radio("Probelauf", ids, index=len(ids) - 1, horizontal=True,
                   format_func=lambda r: f"{r} (Modell {read_json(str(RUNS / r / 'summary.json'))['modell']['version']})")
    s = read_json(str(RUNS / rid / "summary.json"))
    crit = criteria(s)
    passed = all(ok for _, ok, _ in crit)
    st.markdown(f"""<div class="verdict {'' if passed else 'bad'}"><b>{'Alle Abnahmekriterien erfüllt' if passed else
                f'{sum(not ok for _, ok, _ in crit)} von {len(crit)} Abnahmekriterien nicht erfüllt'}</b>
                <span class="note">{e(s['run_id'])} vom {e(s['zeitpunkt'][:16].replace('T', ' '))}, Modell {e(s['modell']['version'])}
                (Hash {e(s['modell']['hash'])}), Laufzeit {de(s['dauer_s'], 2)} s</span></div>""", unsafe_allow_html=True)
    st.markdown('<table class="crit">' + "".join(
        f"<tr><td>{e(t)}</td><td class='r'>{e(v)}</td><td class='r {'ok' if ok else 'bad'}'>{'erfüllt' if ok else 'nicht erfüllt'}</td></tr>"
        for t, ok, v in crit) + "</table>", unsafe_allow_html=True)

    st.markdown("#### Abstimmung")
    a = s["abstimmung"]
    st.dataframe(pd.DataFrame(a["anzahlen"]).rename(columns={
        "entitaet": "Entität", "quelle": "Quelle", "geladen": "geladen", "abgelehnt": "abgelehnt", "davon_folgefehler": "davon Folgefehler",
        "warnungen": "Warnungen", "korrekturen": "Korrekturen", "aufgegangen": "geht auf"}), hide_index=True, width="stretch")
    st.dataframe(pd.DataFrame(a["summen"]).rename(columns={"groesse": "Größe", "quelle": "Quelle", "ziel": "Ziel",
                 "abgelehnt": "nicht geladen", "aufgegangen": "geht auf"}), hide_index=True, width="stretch")
    st.caption("Verbrauch = letzter minus erster Zählerstand je Zähler. Geht er nicht auf, sind in geladenen Zählern einzelne Ablesungen verloren gegangen.")

    st.markdown("#### Erkennung gegen den Fehlerkatalog")
    rec = pd.DataFrame(s["ledger"]["je_typ"])
    rec["Fehlertyp"] = rec["fehlertyp"].map(lambda t: TYPE_TEXT[t][0])
    rec["richtig behandelt"] = rec["richtig_behandelt"] / rec["injiziert"]
    st.dataframe(rec[["Fehlertyp", "injiziert", "erkannt", "recall", "richtig behandelt"]].rename(
        columns={"injiziert": "eingebaut", "recall": "Erkennungsrate"}), hide_index=True, width="stretch",
        column_config={"Erkennungsrate": st.column_config.ProgressColumn(min_value=0, max_value=1, format="percent"),
                       "richtig behandelt": st.column_config.ProgressColumn(min_value=0, max_value=1, format="percent")})
    st.caption("Richtig behandelt = so wie im Katalog erwartet: korrigiert, abgelehnt oder übernommen und markiert. "
               "Ein Datumsfehler, der abgelehnt statt korrigiert wird, gilt als erkannt, aber nicht richtig behandelt.")

    st.markdown("#### Fehlerliste")
    fl = read_table(str(RUNS / rid / "fehlerliste.csv"))
    f1, f2 = st.columns(2)
    sev = f1.multiselect("Schwere", ["Fehler", "Warnung"], default=["Fehler", "Warnung"])
    types = f2.multiselect("Fehlertyp", sorted(fl["fehlertyp"].unique()), format_func=lambda t: TYPE_TEXT[t][0], placeholder="alle")
    view = fl[fl["schwere"].isin(sev) & (fl["fehlertyp"].isin(types) if types else True)]
    st.dataframe(view[["schwere", "fehlertyp", "tabelle", "zeile", "schluessel", "quelle_spalte", "wert", "meldung"]],
                 hide_index=True, width="stretch", height=300)
    st.download_button(f"Fehlerliste {rid} herunterladen (CSV, {de(len(fl))} Einträge)",
                       (RUNS / rid / "fehlerliste.csv").read_bytes(), f"fehlerliste_{rid}.csv", "text/csv")

    if len(ids) >= 2:
        st.markdown(f"#### Vergleich {ids[0]} mit {ids[-1]}")
        from sdm.pipeline import diff_runs
        sa, sb = read_json(str(RUNS / ids[0] / "summary.json")), read_json(str(RUNS / ids[-1] / "summary.json"))
        d = diff_runs(sa, sb, read_table(str(RUNS / ids[0] / "fehlerliste.csv")).to_dict("records"),
                      read_table(str(RUNS / ids[-1] / "fehlerliste.csv")).to_dict("records"))
        st.markdown(f"Fehlerliste: **{de(d['fehlerliste_geloest'])}** Einträge gelöst, **{de(d['fehlerliste_neu'])}** neu, "
                    f"{de(d['fehlerliste_gleich'])} unverändert.")
        dd = pd.DataFrame(d["recall"])
        dd["Fehlertyp"] = dd["fehlertyp"].map(lambda t: TYPE_TEXT[t][0])
        st.dataframe(dd[["Fehlertyp", "recall_a", "recall_b", "richtig_a", "richtig_b"]].rename(columns={
            "recall_a": f"Erkennung {ids[0]}", "recall_b": f"Erkennung {ids[-1]}", "richtig_a": f"richtig {ids[0]}",
            "richtig_b": f"richtig {ids[-1]}"}), hide_index=True, width="stretch",
            column_config={f"Erkennung {r}": st.column_config.NumberColumn(format="percent") for r in (ids[0], ids[-1])})

    st.markdown("#### Probelauf hier ausführen")
    live_model = st.radio("Mit Modell", list(MODELS), horizontal=True, key="live_model")
    if st.button("Probelauf starten"):
        from sdm.pipeline import run
        with tempfile.TemporaryDirectory() as tmp, st.spinner("Probelauf läuft…"):
            r = run(MODELS[live_model], 99, DATA, Path(tmp))
        st.session_state["live_run"] = r
    if "live_run" in st.session_state:
        r = st.session_state["live_run"]
        g = r["ledger"]["gesamt"]
        st.markdown(f"Fertig in {de(r['dauer_s'], 2)} s mit Modell {e(r['modell']['version'])}: {de(sum(c['geladen'] for c in r['abstimmung']['anzahlen']))} "
                    f"Datensätze geladen, {g['erkannt']} von {g['injiziert']} eingebauten Fehlern erkannt, {g['richtig_behandelt']} richtig behandelt. "
                    "Gleiche Eingabe und gleiches Modell ergeben dieselben Zahlen wie der gespeicherte Lauf.")

# ---------- Logs ----------------------------------------------------------------------------------------------------
with tab_log:
    st.markdown('<p class="intro">Jeder Probelauf schreibt ein technisches Log (JSON-Zeilen). Zuerst gruppiert Code die Zeilen nach '
                'Regel, Tabelle und Spalte; Folgefehler zählen beim Problem, das sie ausgelöst hat. Erst dann fasst ein Sprachmodell '
                'die Gruppen zu Ursachen mit Empfehlung zusammen. Die Anzahlen stammen aus den Gruppen, nicht vom Modell.</p>',
                unsafe_allow_html=True)
    lrid = st.radio("Log von", ids, index=len(ids) - 1, horizontal=True, key="log_run")
    la_path = RUNS / lrid / "log_analyse.json"
    la = st.session_state.get(f"la_{lrid}") or read_json(str(la_path))
    st.markdown(f"**{de(la['logzeilen_gesamt'])}** Logzeilen, davon **{de(la['befundzeilen'])}** Befunde in **{len(la['gruppen'])}** Gruppen. "
                f"Zusammenfassung von {e(la['llm']['modell'])}: {de(la['llm']['kosten_usd'], 4)} USD, {de(la['llm']['latenz_s'], 1)} s.")
    groups = {g["gruppe"]: g for g in la["gruppen"]}
    out = []
    for u in la["ursachen"]:
        lv = sorted({groups[g]["level"] for g in u["gruppen"]})
        folge = sum(groups[g]["folgefehler"] for g in u["gruppen"])
        facts = f"Gruppen {', '.join(u['gruppen'])}" + (f", davon {de(folge)} Folgefehler" if folge else "") + f", Priorität {u.get('prioritaet', '–')}"
        out.append(f"""<div class="cause"><div class="n">{de(u['anzahl'])}<small>Zeilen</small></div><div>
          <h4>{''.join(f'<span class="lvl {l}" title="{l}"></span>' for l in lv)}{e(u['titel'])}</h4>
          <p>{e(u.get('erklaerung', ''))}</p><p><b>Empfehlung:</b> {e(u.get('empfehlung', ''))}</p>
          <p class="facts">{e(facts)}</p></div></div>""")
    st.markdown("".join(out), unsafe_allow_html=True)
    st.caption("Farbe: rot = nicht übernommen (ERROR), gelb = übernommen und markiert (WARNING), grün = automatisch korrigiert (INFO).")
    if la["nicht_zugeordnet"]:
        st.caption("Vom Sprachmodell keiner Ursache zugeordnet: " + ", ".join(la["nicht_zugeordnet"]))
    with st.expander("Deterministische Gruppen (Eingabe für das Sprachmodell)"):
        st.dataframe(pd.DataFrame(la["gruppen"])[["gruppe", "anzahl", "direkt", "folgefehler", "level", "regel", "tabelle",
                                                  "quelle_spalte", "wertmuster"]], hide_index=True, width="stretch")
    with st.expander("Ausschnitt aus dem Rohlog"):
        lines = (RUNS / lrid / "log.jsonl").read_text(encoding="utf-8").splitlines()
        st.code("\n".join(lines[:4] + lines[200:206] + lines[-3:]), language="json")
    if st.button("Log jetzt neu analysieren (gpt-5.6-luna)", disabled=not api_key() or live_left() <= 0):
        from sdm.logs import analyse
        with st.spinner("Analysiere…"):
            st.session_state[f"la_{lrid}"] = analyse(RUNS / lrid / "log.jsonl", "gpt-5.6-luna")
        use_live_call()
        st.rerun()

# ---------- Berichte ------------------------------------------------------------------------------------------------
with tab_rep:
    st.markdown('<p class="intro">Zu jedem Probelauf entstehen ein Testprotokoll mit Abnahmekriterien und Freigabefeldern und ein '
                'Datenqualitätsbericht für den Fachbereich, ohne Fachjargon. Die Mapping-Dokumentation wird aus dem Modell erzeugt.</p>',
                unsafe_allow_html=True)
    brid = st.radio("Probelauf", ids, index=len(ids) - 1, horizontal=True, key="rep_run")
    c1, c2, c3 = st.columns(3)
    for col, name, label in ((c1, "testprotokoll", "Testprotokoll"), (c2, "qualitaetsbericht", "Datenqualitätsbericht")):
        pdf = RUNS / brid / f"{name}.pdf"
        if pdf.exists():
            col.download_button(f"{label} {brid} (PDF)", pdf.read_bytes(), f"{name}_{brid}.pdf", "application/pdf")
        col.download_button(f"{label} {brid} (HTML)", (RUNS / brid / f"{name}.html").read_bytes(), f"{name}_{brid}.html", "text/html")
    for v in ("1.0", "2.0"):
        p = ROOT / "docs" / "mapping" / f"mapping_v{v}.md"
        if p.exists():
            c3.download_button(f"Mapping-Dokumentation {v} (Markdown)", p.read_bytes(), p.name, "text/markdown")
    c3.download_button("Datenprofil (Markdown)", (RES / "profil.md").read_bytes(), "profil.md", "text/markdown")
    which = st.radio("Vorschau", ["Datenqualitätsbericht", "Testprotokoll"], horizontal=True)
    components.html((RUNS / brid / f"{'qualitaetsbericht' if which == 'Datenqualitätsbericht' else 'testprotokoll'}.html").read_text(encoding="utf-8"),
                    height=640, scrolling=True)

st.markdown("""<div class="foot">Synthetische Daten der erfundenen Stadtwerke Musterstadt. Namen, Anschriften, IBANs und
MaLo-IDs sind generiert; IBAN- und MaLo-Prüfziffern sind rechnerisch gültig, gehören aber zu niemandem.
Gebaut von Amrina, mit KI als unterstützendem Werkzeug beim Programmieren.</div>""", unsafe_allow_html=True)
