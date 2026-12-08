"""Log analysis: deterministic grouping of log lines first, the LLM only explains the groups (docs/adr/0005)."""
import json
from collections import Counter, defaultdict
from pathlib import Path

from .llm import chat_json
from .profile import pattern


def group_log(log_path: Path) -> list[dict]:
    """Group finding lines by rule, table and column. Date problems are also split by the shape of the value
    (TT.MM.JJ vs. ISO). A Folgefehler is counted with the problem that caused it, not as its own group."""
    groups = defaultdict(lambda: {"direkt": [], "folgefehler": Counter()})
    for line in log_path.open(encoding="utf-8"):
        e = json.loads(line)
        if "regel" not in e:
            continue
        if e["regel"] == "referenz_abgelehnt" and e.get("ursache"):
            regel, _, col = e["ursache"].partition(" in ")
            tabelle, _, spalte = col.partition(".")
            groups[("ERROR", regel, tabelle, spalte, "")]["folgefehler"][e["tabelle"]] += 1
            continue
        detail = pattern(e["wert"]) if e["regel"].startswith("datum") else ""
        groups[(e["level"], e["regel"], e["tabelle"], e["quelle_spalte"], detail)]["direkt"].append(e)
    out = []
    ordered = sorted(groups.items(), key=lambda kv: -(len(kv[1]["direkt"]) + sum(kv[1]["folgefehler"].values())))
    for i, ((level, regel, tabelle, spalte, detail), g) in enumerate(ordered, 1):
        folge = sum(g["folgefehler"].values())
        out.append({"gruppe": f"G{i:02d}", "anzahl": len(g["direkt"]) + folge, "direkt": len(g["direkt"]),
                    "folgefehler": folge, "folgefehler_je_tabelle": dict(g["folgefehler"]), "level": level,
                    "regel": regel, "tabelle": tabelle, "quelle_spalte": spalte, "wertmuster": detail,
                    "beispiele": [l["meldung"] for l in g["direkt"][:3]]})
    return out


SYSTEM = (
    "Du analysierst das technische Log einer Datenmigration (Energieversorger, Altsystem nach Zielsystem). "
    "Die Logzeilen sind bereits deterministisch zu Gruppen zusammengefasst; die Anzahlen sind exakt. "
    "Level ERROR = Datensatz nicht übernommen, WARNING = übernommen und markiert, INFO = automatisch korrigiert. "
    "Fasse die Gruppen zu wenigen Grundursachen zusammen (höchstens 10). Eine Ursache = ein Problem mit einer Korrektur. "
    "Trenne ERROR, WARNING und INFO. 'folgefehler' = Kinddatensätze, die wegen dieses Problems ebenfalls abgelehnt wurden. "
    "Der Titel nennt das konkrete Problem mit Spalte. Beispiele: bei ERROR 'Datumsformat TT.MM.JJ in ABL_DAT nicht im Modell', "
    "bei INFO 'Datumsformat TT.MM.JJ in ABL_DAT automatisch umgewandelt' (INFO heißt: das Modell löst es bereits). Die Empfehlung sagt konkret, was zu ändern ist: welches Format, welche "
    "Transformation oder Regel im Mapping-Modell, oder welche Daten im Altsystem zu korrigieren sind, und wer das tut. "
    "Schreibe Deutsch, knapp. Antworte als JSON: "
    '{"ursachen": [{"titel": "...", "gruppen": ["G01", ...], "erklaerung": "...", '
    '"empfehlung": "konkrete Korrektur im Mapping-Modell oder im Altsystem", "prioritaet": "hoch|mittel|niedrig"}]}'
)


def analyse(log_path: Path, model: str) -> dict:
    groups = group_log(log_path)
    prompt = "\n".join(
        f"{g['gruppe']}: {g['direkt']}x {g['level']} regel={g['regel']} tabelle={g['tabelle']} spalte={g['quelle_spalte']}"
        f"{' muster=' + g['wertmuster'] if g['wertmuster'] else ''} folgefehler={g['folgefehler']} "
        f"| Beispiel: {g['beispiele'][0] if g['beispiele'] else '-'}" for g in groups[:40])
    answer, usage = chat_json(model, SYSTEM, prompt)
    by_id = {g["gruppe"]: g for g in groups}
    for u in answer.get("ursachen", []):
        # counts come from the deterministic groups, never from the model
        u["gruppen"] = [g for g in u.get("gruppen", []) if g in by_id]
        u["anzahl"] = sum(by_id[g]["anzahl"] for g in u["gruppen"])
    assigned = {g for u in answer.get("ursachen", []) for g in u["gruppen"]}
    total = sum(g["anzahl"] for g in groups)
    return {"logzeilen_gesamt": sum(1 for _ in log_path.open(encoding="utf-8")), "befundzeilen": total,
            "gruppen_an_llm": min(len(groups), 40),
            "gruppen": groups, "ursachen": sorted(answer.get("ursachen", []), key=lambda u: -u["anzahl"]),
            "nicht_zugeordnet": [g["gruppe"] for g in groups if g["gruppe"] not in assigned], "llm": usage}
