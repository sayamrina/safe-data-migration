"""Rule-based consistency checks across records. Deterministic code, no LLM (see docs/adr/0001).

Each check takes the transformed records of one entity as a list of (zeile, record), its parameters from the
model and the context {"geladen": {entity: records}, "abgelehnt": {entity: records}}, and returns findings as
tuples (zeile, feld, regel, wert, meldung).
"""
import re
from collections import defaultdict

from rapidfuzz import fuzz


def normalise_name(s: str) -> str:
    s = (s or "").lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        s = s.replace(a, b)
    return re.sub(r"[^a-z]", "", s)


def dubletten(records, params, ctx):
    """Same postcode + house number, and name/street similar above the threshold (0-100)."""
    felder = params["felder"]
    blocks = defaultdict(list)
    for zeile, r in records:
        blocks[(r.get("plz"), r.get("hausnummer"))].append((zeile, r))
    out = []
    for block in blocks.values():
        for i, (zeile, r) in enumerate(block):
            text = " ".join(normalise_name(r.get(f)) for f in felder)
            for z0, r0 in block[:i]:
                score = fuzz.ratio(text, " ".join(normalise_name(r0.get(f)) for f in felder))
                if score >= params["schwelle"]:
                    out.append((zeile, "nachname", "dublette", r.get("nachname"),
                                f"Dublettenverdacht zu Kunde {r0['kunden_nr']} (Ähnlichkeit {score:.0f} %)"))
                    break
    return out


def lieferzeitraum_ueberschneidung(records, params, ctx):
    by_malo = defaultdict(list)
    for zeile, r in records:
        by_malo[r["malo_id"]].append((zeile, r))
    out = []
    for rows in by_malo.values():
        rows.sort(key=lambda x: x[1]["lieferbeginn"])
        for (_, prev), (zeile, r) in zip(rows, rows[1:]):
            if prev["lieferende"] is None or r["lieferbeginn"] <= prev["lieferende"]:
                out.append((zeile, "lieferbeginn", "lieferzeitraum_ueberschneidung", r["lieferbeginn"],
                            f"MaLo {r['malo_id']}: Lieferbeginn {r['lieferbeginn']} liegt vor Lieferende "
                            f"{prev['lieferende'] or 'unbefristet'} von Anlage {prev['anlage_nr']}"))
    return out


def zaehlerstand_monoton(records, params, ctx):
    by_meter = defaultdict(list)
    for zeile, r in records:
        by_meter[r["zaehler_nr"]].append((zeile, r))
    out = []
    for rows in by_meter.values():
        rows.sort(key=lambda x: x[1]["ablesedatum"])
        highest = None
        for zeile, r in rows:
            if highest is not None and r["stand"] < highest:
                out.append((zeile, "stand", "zaehlerstand_ruecklaeufig", r["stand"],
                            f"Zähler {r['zaehler_nr']}: Stand {r['stand']:.0f} am {r['ablesedatum']} kleiner als vorher {highest:.0f}"))
            highest = r["stand"] if highest is None else max(highest, r["stand"])
    return out


def abschlag_plausibel(records, params, ctx):
    """Annual sum of Abschläge vs. expected cost from the forecast consumption of active supplies.
    Accounts with a rejected supply are skipped: their expected cost is unknown until that supply is fixed."""
    unknown = {m["vk_nr"] for _, m in ctx["abgelehnt"]["marktlokation"]}
    expected = defaultdict(float)
    for _, m in ctx["geladen"]["marktlokation"]:
        if m["lieferende"] is None and m["jahresverbrauch_kwh"]:
            if m["sparte"] == "strom":
                expected[m["vk_nr"]] += m["jahresverbrauch_kwh"] * params["preis_strom"] + params["grundpreis_strom"]
            else:
                expected[m["vk_nr"]] += m["jahresverbrauch_kwh"] * params["preis_gas"] + params["grundpreis_gas"]
    by_vk = defaultdict(list)
    for zeile, r in records:
        by_vk[r["vk_nr"]].append((zeile, r))
    out = []
    for vk_nr, rows in by_vk.items():
        if vk_nr in unknown or not expected.get(vk_nr):
            continue
        yearly = sum(r["betrag_eur"] for _, r in rows) / len(rows) * 12
        ratio = yearly / expected[vk_nr]
        if not params["min_faktor"] <= ratio <= params["max_faktor"]:
            first = min(z for z, _ in rows)
            out.append((first, "betrag_eur", "abschlag_unplausibel", rows[0][1]["betrag_eur"],
                        f"Konto {vk_nr}: Abschläge {yearly:.0f} €/Jahr, erwartet etwa {expected[vk_nr]:.0f} € (Faktor {ratio:.2f})"))
    return out


CHECKS = {f.__name__: f for f in (dubletten, lieferzeitraum_ueberschneidung, zaehlerstand_monoton, abschlag_plausibel)}
