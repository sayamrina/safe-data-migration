"""Data profiling of the legacy export: null rate, formats (character patterns), value distributions."""
import json
import re
from collections import Counter
from pathlib import Path

from .pipeline import read_csv

TABLES = ["geschaeftspartner", "vertragskonten", "anlagen", "zaehler", "ablesungen", "abschlaege"]


def pattern(value: str) -> str:
    """Character shape of a value: digits -> 9, letters -> A, runs of letters collapsed ("12.03.24" -> "99.99.99")."""
    s = re.sub(r"\d", "9", value)
    s = re.sub(r"[^\W\d_]", "A", s)
    return re.sub(r"A{2,}", "A+", s)


def profile_column(values: list[str]) -> dict:
    n = len(values)
    filled = [v for v in values if v.strip()]
    patterns = Counter(pattern(v) for v in filled).most_common(4)
    numeric = [float(v.replace(",", ".")) for v in filled if re.fullmatch(r"-?\d+(,\d+)?", v)]
    col = {"zeilen": n, "leer": n - len(filled), "leer_quote": round((n - len(filled)) / n, 4),
           "verschieden": len(set(filled)),
           "formate": [{"muster": p, "anteil": round(c / max(len(filled), 1), 4)} for p, c in patterns],
           "haeufigste_werte": [{"wert": v, "anzahl": c} for v, c in Counter(filled).most_common(5)],
           "auffaellig_kodiert": sum("Ã" in v for v in filled)}
    if numeric and len(numeric) == len(filled):
        col |= {"min": min(numeric), "max": max(numeric), "mittel": round(sum(numeric) / len(numeric), 2)}
    return col


def profile(data_dir: Path) -> dict:
    out = {}
    for t in TABLES:
        rows = read_csv(data_dir / f"{t}.csv")
        out[t] = {c: profile_column([r[c] for r in rows]) for c in rows[0]}
    return out


def findings_text(col: dict) -> list[str]:
    notes = []
    if col["leer"]:
        notes.append(f"{col['leer']} leere Werte")
    if len(col["formate"]) > 1 and col["formate"][0]["anteil"] < 0.999 and col["verschieden"] > 20:
        notes.append("mehrere Formate: " + ", ".join(f"{f['muster']} ({f['anteil']:.1%})" for f in col["formate"][:3]))
    if col["auffaellig_kodiert"]:
        notes.append(f"{col['auffaellig_kodiert']} Werte mit defekten Umlauten (Ã)")
    return notes


def profile_markdown(prof: dict) -> str:
    out = ["# Datenprofil des Altsystem-Exports", "",
           "Synthetische Daten der fiktiven Stadtwerke Musterstadt. Muster: 9 = Ziffer, A = Buchstabe, A+ = mehrere Buchstaben.", ""]
    for t, cols in prof.items():
        n = next(iter(cols.values()))["zeilen"]
        out += [f"## {t} ({n} Zeilen)", "", "| Spalte | leer | verschieden | häufigstes Format | Auffälligkeiten |", "|---|---|---|---|---|"]
        for c, col in cols.items():
            top = col["formate"][0] if col["formate"] else {"muster": "–", "anteil": 0}
            out.append(f"| {c} | {col['leer_quote']:.1%} | {col['verschieden']} | `{top['muster']}` ({top['anteil']:.0%}) | "
                       f"{'; '.join(findings_text(col)) or '–'} |")
        out.append("")
    return "\n".join(out)


def write_profile(data_dir: Path, results: Path) -> dict:
    prof = profile(data_dir)
    (results / "profil.json").write_text(json.dumps(prof, ensure_ascii=False, indent=1), encoding="utf-8")
    (results / "profil.md").write_text(profile_markdown(prof), encoding="utf-8")
    return prof
