"""AI mapping suggestions with retrieval over the Datenkatalog (BM25, see docs/adr/0003).

The LLM proposes a source column for each target field, with rationale and confidence. The result is a draft:
a person accepts or edits it before it goes into the mapping model. Evaluation is against a gold mapping.
"""
import json
import math
import re
import statistics
from collections import Counter
from pathlib import Path

import yaml

from .llm import chat_json

TOP_K = 5
STOPWORDS = {"der", "die", "das", "des", "dem", "den", "ein", "eine", "einer", "eines", "und", "oder", "in", "im", "zu",
             "zum", "zur", "für", "von", "vom", "mit", "bei", "auf", "an", "am", "ist", "wird", "nur", "auch", "nicht",
             "wenn", "wie", "pro", "über", "ohne", "bzw", "ggf", "z", "b"}


def load_catalog(path: Path) -> list[dict]:
    """Every '### tabelle.SPALTE' section of the Datenkatalog is one retrievable entry."""
    entries = []
    for block in re.split(r"^### ", path.read_text(encoding="utf-8"), flags=re.M)[1:]:
        head, _, body = block.partition("\n")
        body = body.split("\n## ")[0].strip()
        entries.append({"id": head.strip(), "text": body})
    return entries


def tokens(text: str) -> list[str]:
    """Lower-case word tokens cut to 6 characters: a crude stemmer that joins German inflections
    (monatliche/monatlicher) and many compounds (Abschlag/Abschlagsbetrag)."""
    text = text.lower().replace("_", " ")
    return [w[:6] for w in re.findall(r"[a-zäöüß0-9]+", text) if w not in STOPWORDS]


class BM25:
    def __init__(self, docs: list[str], k1: float = 1.5, b: float = 0.75):
        self.docs = [tokens(d) for d in docs]
        self.avg = sum(map(len, self.docs)) / len(self.docs)
        df = Counter(t for d in self.docs for t in set(d))
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}
        self.k1, self.b = k1, b

    def scores(self, query: str) -> list[float]:
        q = tokens(query)
        out = []
        for d in self.docs:
            tf = Counter(d)
            norm = self.k1 * (1 - self.b + self.b * len(d) / self.avg)
            out.append(sum(self.idf.get(t, 0) * tf[t] * (self.k1 + 1) / (tf[t] + norm) for t in q))
        return out


def load_targets(path: Path) -> list[dict]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))["felder"]


def retrieve(index: BM25, catalog: list[dict], target: dict, k: int = TOP_K, hint: bool = True) -> list[dict]:
    query = f"{target['quelltabelle'] if hint else ''} {target['entitaet']} {target['feld']} {target['beschreibung']}"
    s = index.scores(query)
    best = sorted(range(len(catalog)), key=lambda i: -s[i])[:k]
    return [{**catalog[i], "score": round(s[i], 2)} for i in best]


SYSTEM = (
    "Du bist Datenmigrations-Experte für Energieversorger. Du ordnest einem Feld im Zielschema die passende Spalte "
    "aus dem Altsystem zu. Nutze nur die gelieferten Katalogeinträge. Wenn keine Spalte wirklich passt, antworte mit "
    "quelle = null. Erfinde keine Spalten. Antworte als JSON: "
    '{"quelle": "tabelle.SPALTE" oder null, "transformation": "kurz, welche Umwandlung nötig ist", '
    '"begruendung": "ein bis zwei Sätze", "konfidenz": Zahl zwischen 0 und 1}'
)


def suggest_field(model: str, target: dict, sources: list[dict], hint: bool = True) -> dict:
    """hint=False hides which legacy table feeds the entity: the harder case when nobody has done that step yet."""
    source_hint = f" (Hauptquelle im Altsystem: Tabelle {target['quelltabelle']})" if hint else ""
    user = (f"Zielentität: {target['entitaet']}{source_hint}\n"
            f"Zielfeld: {target['feld']} – {target['beschreibung']}\n\nKatalogeinträge aus dem Altsystem:\n"
            + "\n".join(f"- {s['id']}: {s['text']}" for s in sources))
    answer, usage = chat_json(model, SYSTEM, user)
    quelle = answer.get("quelle")
    if quelle in ("null", "None", "", "keine"):
        quelle = None
    # guard: a suggestion must name one of the retrieved catalog entries (models sometimes misspell table names)
    return {"entitaet": target["entitaet"], "feld": target["feld"], "quelle": quelle,
            "quelle_im_katalog": quelle is None or quelle in [s_["id"] for s_ in sources],
            "transformation": answer.get("transformation", ""), "begruendung": answer.get("begruendung", ""),
            "konfidenz": answer.get("konfidenz"), "rag_quellen": [{"id": s["id"], "score": s["score"]} for s in sources],
            **usage}


def run_suggestions(model: str, targets_path: Path, catalog_path: Path, hint: bool = True) -> list[dict]:
    catalog = load_catalog(catalog_path)
    index = BM25([f"{c['id']} {c['text']}" for c in catalog])
    return [suggest_field(model, t, retrieve(index, catalog, t, hint=hint), hint) for t in load_targets(targets_path)]


def evaluate(suggestions: list[dict], targets: list[dict]) -> dict:
    gold = {(t["entitaet"], t["feld"]): t["gold"] for t in targets}
    correct = [s["quelle"] == gold[(s["entitaet"], s["feld"])] for s in suggestions]
    predicted = [s for s in suggestions if s["quelle"]]
    hits = [s for s in predicted if s["quelle"] == gold[(s["entitaet"], s["feld"])]]
    no_gold = [s for s in suggestions if gold[(s["entitaet"], s["feld"])] is None]
    with_gold = [s for s in suggestions if gold[(s["entitaet"], s["feld"])]]
    retrieved = [gold[(s["entitaet"], s["feld"])] in [r["id"] for r in s["rag_quellen"]] for s in with_gold]
    conf_ok = [s["konfidenz"] for s, c in zip(suggestions, correct) if c and s["konfidenz"] is not None]
    conf_bad = [s["konfidenz"] for s, c in zip(suggestions, correct) if not c and s["konfidenz"] is not None]
    lat = sorted(s["latenz_s"] for s in suggestions)
    return {
        "modell": suggestions[0]["modell"], "felder": len(suggestions),
        "accuracy": round(sum(correct) / len(correct), 3),
        "precision": round(len(hits) / len(predicted), 3) if predicted else None,
        "erfunden_bei_feld_ohne_quelle": sum(1 for s in no_gold if s["quelle"]), "felder_ohne_quelle": len(no_gold),
        "quelle_nicht_im_katalog": sum(1 for s in predicted if s["quelle"] not in [r["id"] for r in s["rag_quellen"]]),
        "retrieval_recall_at_k": round(sum(retrieved) / len(retrieved), 3), "k": TOP_K,
        "retrieval_platz_1": round(sum(gold[(s["entitaet"], s["feld"])] == s["rag_quellen"][0]["id"] for s in with_gold) / len(with_gold), 3),
        "konfidenz_richtig": round(statistics.mean(conf_ok), 2) if conf_ok else None,
        "konfidenz_falsch": round(statistics.mean(conf_bad), 2) if conf_bad else None,
        "kosten_usd": round(sum(s["kosten_usd"] for s in suggestions), 4),
        "latenz_mittel_s": round(statistics.mean(lat), 2), "latenz_p95_s": lat[int(0.95 * (len(lat) - 1))],
        "fehler": [{"feld": f"{s['entitaet']}.{s['feld']}", "vorschlag": s["quelle"], "gold": gold[(s["entitaet"], s["feld"])]}
                   for s, c in zip(suggestions, correct) if not c],
    }


def apply_to_model(model_path: Path, accepted: list[dict], out_path: Path) -> int:
    """Write accepted suggestions (entitaet, feld, quelle='tabelle.SPALTE') into a copy of the mapping model."""
    model = yaml.safe_load(model_path.read_text(encoding="utf-8"))
    changed = 0
    for s in accepted:
        ent = model["entitaeten"].get(s["entitaet"])
        if not ent or not s["quelle"] or s["feld"] not in ent["felder"]:
            continue
        table, col = s["quelle"].split(".")
        if table == ent["quelle"] and ent["felder"][s["feld"]]["quelle"] != col:
            ent["felder"][s["feld"]]["quelle"] = col
            changed += 1
    model["beschreibung"] = model["beschreibung"].strip() + " Entwurf mit übernommenen KI-Vorschlägen, vor Nutzung prüfen."
    out_path.write_text(yaml.safe_dump(model, allow_unicode=True, sort_keys=False, width=140), encoding="utf-8")
    return changed


def save(results_dir: Path, name: str, suggestions: list[dict], metrics: dict):
    results_dir.mkdir(parents=True, exist_ok=True)
    (results_dir / f"vorschlaege_{name}.json").write_text(
        json.dumps({"metriken": metrics, "vorschlaege": suggestions}, ensure_ascii=False, indent=1), encoding="utf-8")
