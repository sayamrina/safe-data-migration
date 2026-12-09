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
from i18n import CRIT_EN, SEVERITY_EN, T, TABLE_EN, TYPE_EN  # noqa: E402

MAX_LIVE = 5
DATA, RES, RUNS = ROOT / "data" / "legacy", ROOT / "results", ROOT / "results" / "runs"
MODELS = {"model_v1": ROOT / "mapping" / "model_v1.yaml", "model_v2": ROOT / "mapping" / "model.yaml"}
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
.st-key-lang { margin: -10px 0 -6px auto; }
.st-key-lang button[aria-checked="true"] { background: var(--plate) !important; border-color: var(--plate) !important; }
.st-key-lang button[aria-checked="true"] p { color: var(--on) !important; }
.st-key-lang button p { font-family: "Barlow Semi Condensed", sans-serif; font-weight: 600; font-size: 0.85rem; }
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


if "lang" not in st.session_state:  # ?lang=en opens the English interface
    st.session_state["lang"] = "en" if st.query_params.get("lang") == "en" else "de"
LANG = st.session_state["lang"]
EN = LANG == "en"


def sync_lang():
    if st.session_state["lang"] == "en":
        st.query_params["lang"] = "en"
    else:
        st.query_params.pop("lang", None)


def t(key: str, **kw) -> str:
    return T[LANG][key].format(**kw) if kw else T[LANG][key]


def num(n, d=0) -> str:  # German or English number format
    return f"{n:,.{d}f}" if EN else de(n, d)


def type_name(ft: str) -> str:
    return TYPE_EN[ft] if EN else TYPE_TEXT[ft][0]


def de_note():
    if EN:
        st.markdown(f'<p class="note">{t("de_note")}</p>', unsafe_allow_html=True)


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
  <p class="lead">{t('lead')}</p>
  <p class="syn">{t('syn')}</p>
  <div class="registers">
    <div class="reg"><div class="label">{t('reg_src')}</div>{drums(total_src)}<div class="unit">{t('reg_src_unit')}</div></div>
    <div class="reg"><div class="label">{t('reg_ok', run=e(latest['run_id']))}</div>{drums(total_ok)}<div class="unit">{t('model_v', v=e(latest['modell']['version']))}</div></div>
    <div class="reg"><div class="label">{t('reg_bad')}</div>{drums(total_bad, red=True)}<div class="unit">{t('reg_bad_unit')}</div></div>
    <div class="reg"><div class="label">{t('reg_led')}</div>{drums(led['erkannt'], 4)}<div class="unit">{t('reg_led_unit', n=led['injiziert'])}</div></div>
  </div>
</div>
""", unsafe_allow_html=True)

st.segmented_control(t("lang_label"), ["de", "en"], required=True, format_func=str.upper, key="lang", on_change=sync_lang,
                     label_visibility="collapsed")
tab_data, tab_map, tab_run, tab_log, tab_rep = st.tabs(t("tabs"))

# ---------- Daten ---------------------------------------------------------------------------------------------------
with tab_data:
    st.markdown(f'<p class="intro">{t("data_intro")}</p>', unsafe_allow_html=True)
    de_note()
    prof = read_json(str(RES / "profil.json"))
    table = st.selectbox(t("table"), list(TABLE_TEXT), format_func=lambda x: f"{(TABLE_EN if EN else TABLE_TEXT)[x]} ({x}.csv)", key=f"table-{LANG}")
    df = read_table(str(DATA / f"{table}.csv"))
    st.caption(t("rows_cols", r=num(len(df)), c=len(df.columns)))
    st.dataframe(df.head(8), hide_index=True, width="stretch")
    rows = []
    for col, p in prof[table].items():
        rows.append({t("p_col"): col, t("p_empty"): p["leer_quote"], t("p_distinct"): p["verschieden"],
                     t("p_formats"): ", ".join(f"{f['muster']} ({f['anteil']:.1%})" for f in p["formate"][:3]),
                     t("p_umlaut"): p["auffaellig_kodiert"],
                     t("p_top"): ", ".join(str(v["wert"]) for v in p["haeufigste_werte"][:3])})
    st.markdown("#### " + t("profile"))
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                 column_config={t("p_empty"): st.column_config.NumberColumn(format="percent")})
    with st.expander(t("catalog_exp")):
        st.markdown("## " + (ROOT / "docs" / "datenkatalog.md").read_text(encoding="utf-8").split("\n## ", 1)[1])
    with st.expander(t("ledger_exp")):
        ledger = read_table(str(ROOT / "data" / "error_ledger.csv"))
        cnt = ledger.groupby("fehlertyp").size().reset_index(name=t("count"))
        cnt[t("errtype")] = cnt["fehlertyp"].map(type_name)
        st.dataframe(cnt[[t("errtype"), t("count")]].sort_values(t("count"), ascending=False), hide_index=True, width="stretch")
        st.dataframe(ledger.head(200), hide_index=True, width="stretch", height=260)

# ---------- Mapping -------------------------------------------------------------------------------------------------
with tab_map:
    st.markdown(f'<p class="intro">{t("map_intro")}</p>', unsafe_allow_html=True)
    choice = st.radio(t("model"), list(MODELS), index=1, horizontal=True, format_func=t, key=f"map_model-{LANG}")
    model = load_model(MODELS[choice])
    mdf = pd.DataFrame(list(mapping_rows(model))).rename(columns={
        "entitaet": t("m_entity"), "feld": t("m_target"), "typ": t("m_type"), "quelle": t("m_source"), "transform": t("m_transform"),
        "regeln": t("m_rules"), "beschreibung": t("m_meaning")})
    st.dataframe(mdf, hide_index=True, width="stretch", height=320)
    st.caption(f"{model['_pfad'].split('/')[-1]}, Hash {model['_hash']}. {model['beschreibung'].strip()}")
    with st.expander(t("changes_exp")):
        st.markdown(t("changes"))
        st.code(Path(MODELS[choice]).read_text(encoding="utf-8")[:1800] + "\n…", language="yaml")

    st.markdown("### " + t("ai_head"))
    st.markdown(f'<p class="intro">{t("ai_intro")}</p>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    llm_name = c1.radio(t("llm"), list(PRICES), horizontal=True, key="llm")
    hint = c2.radio(t("case"), [True, False], horizontal=True, key=f"hint-{LANG}",
                    format_func=lambda h: t("hint_on") if h else t("hint_off_hard"))
    stored = read_json(str(RES / "mapping" / f"vorschlaege_{llm_name}{'' if hint else '_ohne_hinweis'}.json"))
    gold = {(t["entitaet"], t["feld"]): t["gold"] for t in yaml.safe_load((ROOT / "mapping" / "zielschema.yaml").read_text(encoding="utf-8"))["felder"]}
    sug = stored["vorschlaege"]
    C_ACC, C_TGT, C_SUG, C_OK, C_CONF = t("s_accept"), t("m_target"), t("s_suggestion"), t("s_correct"), t("s_conf")
    edit = pd.DataFrame([{C_ACC: s["quelle"] is not None and s.get("quelle_im_katalog", True),
                          C_TGT: f"{s['entitaet']}.{s['feld']}", C_SUG: s["quelle"] or t("no_source"),
                          C_OK: s["quelle"] == gold[(s["entitaet"], s["feld"])], C_CONF: s["konfidenz"],
                          t("s_reason"): s["begruendung"]} for s in sug])
    edited = st.data_editor(edit, hide_index=True, width="stretch", height=320, disabled=[C_TGT, C_OK, C_CONF, t("s_reason")],
                            column_config={C_CONF: st.column_config.ProgressColumn(min_value=0, max_value=1, format="%.2f"),
                                           C_OK: st.column_config.CheckboxColumn(help=t("correct_help"))})
    m = stored["metriken"]
    st.caption(t("stored_run", f=m['felder'], acc=num(m['accuracy'] * 100, 1), cost=num(m['kosten_usd'], 4)))
    if st.button(t("accept_btn"), key="accept"):
        from sdm.suggest import apply_to_model
        accepted = [{"entitaet": r[C_TGT].split(".")[0], "feld": r[C_TGT].split(".")[1], "quelle": r[C_SUG]}
                    for _, r in edited.iterrows() if r[C_ACC] and r[C_SUG] != t("no_source")]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "model_vorschlag.yaml"
            n = apply_to_model(ROOT / "mapping" / "model.yaml", accepted, out)
            st.session_state["draft"] = (n, len(accepted), out.read_text(encoding="utf-8"))
    if "draft" in st.session_state:
        n, k, text = st.session_state["draft"]
        st.success(t("accepted", k=k, n=n))
        st.download_button(t("draft_dl"), text, "model_vorschlag.yaml", "text/yaml", key="draft_dl")

    field = st.selectbox(t("field_sel"), [f"{s['entitaet']}.{s['feld']}" for s in sug], key="field")
    s = next(x for x in sug if f"{x['entitaet']}.{x['feld']}" == field)
    catalog = {c.split("\n", 1)[0].strip(): c.split("\n", 1)[1].split("\n## ")[0].strip()
               for c in (ROOT / "docs" / "datenkatalog.md").read_text(encoding="utf-8").split("### ")[1:]}
    st.dataframe(pd.DataFrame([{t("rank"): i + 1, t("cat_entry"): r["id"], "BM25": r["score"], t("text"): catalog[r["id"]]}
                               for i, r in enumerate(s["rag_quellen"])]), hide_index=True, width="stretch")
    st.markdown(t("sugg_line", s=e(s['quelle'] or t('no_source')), g=e(gold[(s['entitaet'], s['feld'])] or t('no_source')),
                  t=e(s['transformation'] or '–')))
    live = st.button(t("live_btn", m=llm_name), disabled=not api_key() or live_left() <= 0, key="live_field")
    if not api_key():
        st.caption(t("no_key"))
    elif live_left() <= 0:
        st.caption(t("live_used", n=MAX_LIVE))
    if live:
        from sdm.suggest import BM25, load_catalog, load_targets, retrieve, suggest_field
        cat = load_catalog(ROOT / "docs" / "datenkatalog.md")
        target = next(t for t in load_targets(ROOT / "mapping" / "zielschema.yaml") if f"{t['entitaet']}.{t['feld']}" == field)
        with st.spinner(t("asking")):
            res = suggest_field(llm_name, target, retrieve(BM25([f"{c['id']} {c['text']}" for c in cat]), cat, target, hint=hint), hint)
        use_live_call()
        st.json({k: res[k] for k in ("quelle", "transformation", "begruendung", "konfidenz", "kosten_usd", "latenz_s")})

    st.markdown("### " + t("cmp_head"))
    rows = []
    for suffix, label in (("", t("hint_on")), ("_ohne_hinweis", t("hint_off"))):
        for r in read_json(str(RES / "mapping" / f"vergleich{suffix}.json")):
            rows.append({t("case"): label, t("model"): r["modell"], "Accuracy": r["accuracy"], "Precision": r["precision"],
                         t("c_invented"): t("c_of", a=r['erfunden_bei_feld_ohne_quelle'], b=r['felder_ohne_quelle']),
                         t("c_misspelt"): r.get("quelle_nicht_im_katalog", 0),
                         t("c_conf"): f"{r['konfidenz_richtig']} / {r['konfidenz_falsch'] if r['konfidenz_falsch'] is not None else '–'}",
                         t("c_cost"): r["kosten_usd"], t("c_lat"): r["latenz_mittel_s"], t("c_p95"): r["latenz_p95_s"]})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                 column_config={"Accuracy": st.column_config.NumberColumn(format="percent"),
                                "Precision": st.column_config.NumberColumn(format="percent"),
                                t("c_cost"): st.column_config.NumberColumn(format="%.4f")})
    st.markdown(f'<p class="note">{t("cmp_note")}</p>', unsafe_allow_html=True)

# ---------- Probelauf -----------------------------------------------------------------------------------------------
with tab_run:
    st.markdown(f'<p class="intro">{t("run_intro")}</p>', unsafe_allow_html=True)
    rid = st.radio(t("run"), ids, index=len(ids) - 1, horizontal=True, key=f"run_sel-{LANG}",
                   format_func=lambda r: t("run_fmt", r=r, v=read_json(str(RUNS / r / 'summary.json'))['modell']['version']))
    s = read_json(str(RUNS / rid / "summary.json"))
    crit = criteria(s)
    passed = all(ok for _, ok, _ in crit)
    st.markdown(f"""<div class="verdict {'' if passed else 'bad'}"><b>{t('all_met') if passed else
                t('not_met', n=sum(not ok for _, ok, _ in crit), k=len(crit))}</b>
                <span class="note">{t('run_meta', run=e(s['run_id']), ts=e(s['zeitpunkt'][:16].replace('T', ' ')), v=e(s['modell']['version']),
                h=e(s['modell']['hash']), d=num(s['dauer_s'], 2))}</span></div>""", unsafe_allow_html=True)
    st.markdown('<table class="crit">' + "".join(
        f"<tr><td>{e(CRIT_EN[k[:2]] if EN else k)}</td><td class='r'>{e(v.replace(',', '.') if EN else v)}</td>"
        f"<td class='r {'ok' if ok else 'bad'}'>{t('met') if ok else t('unmet')}</td></tr>"
        for k, ok, v in crit) + "</table>", unsafe_allow_html=True)

    st.markdown("#### " + t("recon"))
    a = s["abstimmung"]
    st.dataframe(pd.DataFrame(a["anzahlen"]).rename(columns={
        "entitaet": t("a_entity"), "quelle": t("a_source"), "geladen": t("a_loaded"), "abgelehnt": t("a_rejected"),
        "davon_folgefehler": t("a_follow"), "warnungen": t("a_warn"), "korrekturen": t("a_fix"), "aufgegangen": t("a_ok")}),
        hide_index=True, width="stretch")
    st.dataframe(pd.DataFrame(a["summen"]).rename(columns={"groesse": t("a_size"), "quelle": t("a_source"), "ziel": t("a_target"),
                 "abgelehnt": t("a_notloaded"), "aufgegangen": t("a_ok")}), hide_index=True, width="stretch")
    st.caption(t("recon_cap"))

    st.markdown("#### " + t("detect_head"))
    rec = pd.DataFrame(s["ledger"]["je_typ"])
    rec[t("errtype")] = rec["fehlertyp"].map(type_name)
    rec[t("r_handled")] = rec["richtig_behandelt"] / rec["injiziert"]
    st.dataframe(rec[[t("errtype"), "injiziert", "erkannt", "recall", t("r_handled")]].rename(
        columns={"injiziert": t("r_injected"), "erkannt": t("r_detected"), "recall": t("r_rate")}), hide_index=True, width="stretch",
        column_config={t("r_rate"): st.column_config.ProgressColumn(min_value=0, max_value=1, format="percent"),
                       t("r_handled"): st.column_config.ProgressColumn(min_value=0, max_value=1, format="percent")})
    st.caption(t("detect_cap"))

    st.markdown("#### " + t("errlist"))
    fl = read_table(str(RUNS / rid / "fehlerliste.csv"))
    f1, f2 = st.columns(2)
    sev = f1.multiselect(t("severity"), ["Fehler", "Warnung"], default=["Fehler", "Warnung"], key=f"sev-{LANG}",
                         format_func=lambda x: SEVERITY_EN[x] if EN else x)
    types = f2.multiselect(t("errtype"), sorted(fl["fehlertyp"].unique()), format_func=type_name, placeholder=t("all"), key=f"types-{LANG}")
    view = fl[fl["schwere"].isin(sev) & (fl["fehlertyp"].isin(types) if types else True)]
    st.dataframe(view[["schwere", "fehlertyp", "tabelle", "zeile", "schluessel", "quelle_spalte", "wert", "meldung"]],
                 hide_index=True, width="stretch", height=300)
    st.download_button(t("errlist_dl", rid=rid, n=num(len(fl))),
                       (RUNS / rid / "fehlerliste.csv").read_bytes(), f"fehlerliste_{rid}.csv", "text/csv", key="fl_dl")

    if len(ids) >= 2:
        st.markdown("#### " + t("cmp_runs", a=ids[0], b=ids[-1]))
        from sdm.pipeline import diff_runs
        sa, sb = read_json(str(RUNS / ids[0] / "summary.json")), read_json(str(RUNS / ids[-1] / "summary.json"))
        d = diff_runs(sa, sb, read_table(str(RUNS / ids[0] / "fehlerliste.csv")).to_dict("records"),
                      read_table(str(RUNS / ids[-1] / "fehlerliste.csv")).to_dict("records"))
        st.markdown(t("diff_line", s=num(d['fehlerliste_geloest']), n=num(d['fehlerliste_neu']), u=num(d['fehlerliste_gleich'])))
        dd = pd.DataFrame(d["recall"])
        dd[t("errtype")] = dd["fehlertyp"].map(type_name)
        st.dataframe(dd[[t("errtype"), "recall_a", "recall_b", "richtig_a", "richtig_b"]].rename(columns={
            "recall_a": t("d_rec", r=ids[0]), "recall_b": t("d_rec", r=ids[-1]), "richtig_a": t("d_ok", r=ids[0]),
            "richtig_b": t("d_ok", r=ids[-1])}), hide_index=True, width="stretch",
            column_config={t("d_rec", r=r): st.column_config.NumberColumn(format="percent") for r in (ids[0], ids[-1])})

    st.markdown("#### " + t("run_here"))
    live_model = st.radio(t("with_model"), list(MODELS), horizontal=True, key=f"live_model-{LANG}", format_func=t)
    if st.button(t("run_btn"), key="run_btn"):
        from sdm.pipeline import run
        with tempfile.TemporaryDirectory() as tmp, st.spinner(t("running")):
            r = run(MODELS[live_model], 99, DATA, Path(tmp))
        st.session_state["live_run"] = r
    if "live_run" in st.session_state:
        r = st.session_state["live_run"]
        g = r["ledger"]["gesamt"]
        st.markdown(t("run_done", d=num(r['dauer_s'], 2), v=e(r['modell']['version']), n=num(sum(c['geladen'] for c in r['abstimmung']['anzahlen'])),
                      e=g['erkannt'], i=g['injiziert'], h=g['richtig_behandelt']))

# ---------- Logs ----------------------------------------------------------------------------------------------------
with tab_log:
    st.markdown(f'<p class="intro">{t("log_intro")}</p>', unsafe_allow_html=True)
    lrid = st.radio(t("log_of"), ids, index=len(ids) - 1, horizontal=True, key="log_run")
    la_path = RUNS / lrid / "log_analyse.json"
    la = st.session_state.get(f"la_{lrid}") or read_json(str(la_path))
    st.markdown(t("log_line", n=num(la['logzeilen_gesamt']), f=num(la['befundzeilen']), g=len(la['gruppen']), m=e(la['llm']['modell']),
                  c=num(la['llm']['kosten_usd'], 4), s=num(la['llm']['latenz_s'], 1)))
    if EN:
        st.markdown(f'<p class="note">{t("log_note")}</p>', unsafe_allow_html=True)
    groups = {g["gruppe"]: g for g in la["gruppen"]}
    out = []
    for u in la["ursachen"]:
        lv = sorted({groups[g]["level"] for g in u["gruppen"]})
        folge = sum(groups[g]["folgefehler"] for g in u["gruppen"])
        facts = t("groups", g=', '.join(u['gruppen'])) + (t("of_follow", n=num(folge)) if folge else "") + t("prio", p=u.get('prioritaet', '–'))
        out.append(f"""<div class="cause"><div class="n">{num(u['anzahl'])}<small>{t('lines')}</small></div><div>
          <h4>{''.join(f'<span class="lvl {l}" title="{l}"></span>' for l in lv)}{e(u['titel'])}</h4>
          <p>{e(u.get('erklaerung', ''))}</p><p><b>{t('advice')}</b> {e(u.get('empfehlung', ''))}</p>
          <p class="facts">{e(facts)}</p></div></div>""")
    st.markdown("".join(out), unsafe_allow_html=True)
    st.caption(t("colors"))
    if la["nicht_zugeordnet"]:
        st.caption(t("unassigned") + ", ".join(la["nicht_zugeordnet"]))
    with st.expander(t("groups_exp")):
        st.dataframe(pd.DataFrame(la["gruppen"])[["gruppe", "anzahl", "direkt", "folgefehler", "level", "regel", "tabelle",
                                                  "quelle_spalte", "wertmuster"]], hide_index=True, width="stretch")
    with st.expander(t("raw_exp")):
        lines = (RUNS / lrid / "log.jsonl").read_text(encoding="utf-8").splitlines()
        st.code("\n".join(lines[:4] + lines[200:206] + lines[-3:]), language="json")
    if st.button(t("reanalyse"), disabled=not api_key() or live_left() <= 0, key="reanalyse"):
        from sdm.logs import analyse
        with st.spinner(t("analysing")):
            st.session_state[f"la_{lrid}"] = analyse(RUNS / lrid / "log.jsonl", "gpt-5.6-luna")
        use_live_call()
        st.rerun()

# ---------- Berichte ------------------------------------------------------------------------------------------------
with tab_rep:
    st.markdown(f'<p class="intro">{t("rep_intro")}</p>', unsafe_allow_html=True)
    de_note()
    brid = st.radio(t("run"), ids, index=len(ids) - 1, horizontal=True, key="rep_run")
    c1, c2, c3 = st.columns(3)
    for col, name, label in ((c1, "testprotokoll", t("protocol")), (c2, "qualitaetsbericht", t("quality"))):
        pdf = RUNS / brid / f"{name}.pdf"
        if pdf.exists():
            col.download_button(f"{label} {brid} (PDF)", pdf.read_bytes(), f"{name}_{brid}.pdf", "application/pdf", key=f"{name}_pdf")
        col.download_button(f"{label} {brid} (HTML)", (RUNS / brid / f"{name}.html").read_bytes(), f"{name}_{brid}.html", "text/html",
                            key=f"{name}_html")
    for v in ("1.0", "2.0"):
        p = ROOT / "docs" / "mapping" / f"mapping_v{v}.md"
        if p.exists():
            c3.download_button(t("map_doc", v=v), p.read_bytes(), p.name, "text/markdown", key=f"map_doc_{v}")
    c3.download_button(t("profile_dl"), (RES / "profil.md").read_bytes(), "profil.md", "text/markdown", key="profile_dl")
    which = st.radio(t("preview"), ["qualitaetsbericht", "testprotokoll"], horizontal=True, key=f"preview-{LANG}",
                     format_func=lambda x: t("quality") if x == "qualitaetsbericht" else t("protocol"))
    components.html((RUNS / brid / f"{which}.html").read_text(encoding="utf-8"),
                    height=640, scrolling=True)

st.markdown(f'<div class="foot">{t("foot")}</div>', unsafe_allow_html=True)
