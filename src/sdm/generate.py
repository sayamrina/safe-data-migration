"""Synthetic legacy export of the fictional utility "Stadtwerke Musterstadt".

Every name, address, IBAN and MaLo-ID is generated. Known errors are injected on purpose and
written to an error ledger (ground truth), so a migration run can be measured against it.
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

from .validators import iban_check_digits, malo_check_digit

N_CUSTOMERS = 2000
GAS_FACTOR = 10.5          # kWh per m³ (Brennwert x Zustandszahl), simplified
PRICE_STROM = 0.36         # €/kWh incl. VAT, plus base price per year
BASE_STROM = 150
PRICE_GAS = 0.11
BASE_GAS = 180
LAST_READING_YEAR = 2025

NACHNAMEN = ["Müller", "Schmidt", "Schneider", "Fischer", "Weber", "Meyer", "Wagner", "Becker", "Schulz", "Hoffmann",
             "Schäfer", "Koch", "Bauer", "Richter", "Klein", "Wolf", "Schröder", "Neumann", "Schwarz", "Zimmermann",
             "Braun", "Krüger", "Hofmann", "Hartmann", "Lange", "Schmitt", "Werner", "Krause", "Meier", "Lehmann",
             "Köhler", "Jäger", "Möller", "Günther", "Böhm", "Vogel", "Fuchs", "Keller", "Frank", "Berger",
             "Kühn", "Pohl", "Engel", "Horn", "Busch", "Bergmann", "Thomas", "Voigt", "Sauer", "Arnold",
             "Lorenz", "Ludwig", "Jung", "Hahn", "Schubert", "Vogt", "Roth", "Beck", "Graf", "Dietrich",
             "Kaya", "Yılmaz", "Nowak", "Kowalski", "Popescu", "Nguyen", "Rossi", "Ivanova"]
VORNAMEN = ["Anna", "Lena", "Sophie", "Marie", "Laura", "Julia", "Sabine", "Petra", "Monika", "Ursula", "Jürgen",
            "Hans-Peter", "Karl-Heinz", "Thomas", "Michael", "Andreas", "Stefan", "Jörg", "Günter", "Lukas", "Jonas",
            "Leon", "Felix", "Paul", "Elif", "Mehmet", "Fatma", "Ewa", "Piotr", "Mai", "Giulia", "Björn", "Dörte",
            "Käthe", "Uwe", "Heike", "Ralf", "Tanja", "Nils", "Merle"]
STRASSEN = ["Hauptstraße", "Bahnhofstraße", "Lindenweg", "Mühlenweg", "Schulstraße", "Am Gänseberg", "Gartenstraße",
            "Kirchgasse", "Birkenallee", "Brückenstraße", "Talstraße", "Rosenweg", "Am Lärchenhang", "Schützenstraße",
            "Wiesengrund", "Fröbelstraße", "Goethestraße", "Ahornweg", "Am Sägewerk", "Kastanienallee"]
ORTE = [("12345", "Musterstadt"), ("12347", "Musterstadt-Nord"), ("12349", "Beispieldorf")]

# The wrong encoding of a UTF-8 export read as Latin-1: "Müller" -> "MÃ¼ller".
def mojibake(s: str) -> str:
    return s.encode("utf-8").decode("latin-1")


def fmt(d: date) -> str:
    return d.strftime("%d.%m.%Y")


def make_malo(rnd: random.Random) -> str:
    first10 = str(rnd.randint(4, 9)) + "".join(str(rnd.randint(0, 9)) for _ in range(9))
    return first10 + str(malo_check_digit(first10))


def make_iban(rnd: random.Random) -> str:
    bban = "".join(str(rnd.randint(0, 9)) for _ in range(18))
    return "DE" + iban_check_digits("DE", bban) + bban


def generate(out_dir: Path, seed: int = 42) -> dict:
    rnd = random.Random(seed)
    out_dir.mkdir(parents=True, exist_ok=True)
    gp, vk, anl, zae, abl, abs_ = [], [], [], [], [], []
    ledger = []

    def log(typ, tabelle, row_index, spalte, detail, behandlung):
        ledger.append({"fehler_id": f"E{len(ledger) + 1:04d}", "fehlertyp": typ, "tabelle": tabelle,
                       "zeile": row_index + 1, "spalte": spalte, "detail": detail, "erwartete_behandlung": behandlung})

    # --- clean core data -------------------------------------------------------------------------------------------
    used_addr = set()
    for i in range(N_CUSTOMERS):
        while True:
            plz, ort = rnd.choice(ORTE)
            addr = (rnd.choice(STRASSEN), str(rnd.randint(1, 140)) + rnd.choice(["", "", "", "a", "b"]), plz)
            if addr not in used_addr:
                used_addr.add(addr)
                break
        gp.append({"GP_NR": str(1000001 + i), "NAME1": rnd.choice(NACHNAMEN), "NAME2": rnd.choice(VORNAMEN),
                   "STRAS": addr[0], "HSNR": addr[1], "PSTLZ": plz, "ORT01": ort, "LAND1": "DE",
                   "ERDAT": fmt(date(2008, 1, 1) + timedelta(days=rnd.randint(0, 5000)))})
        zahlweg = rnd.choice(["E", "E", "E", "U"])
        vk.append({"VK_NR": str(500000001 + i), "GP_NR": gp[-1]["GP_NR"],
                   "IBAN": make_iban(rnd) if zahlweg == "E" else "", "ZAHLWEG": zahlweg})

    anlage_nr = 3000001
    zaehler_nr = 70000001
    active_cost = {}   # VK_NR -> expected annual cost of active supply

    def add_supply(vk_nr, sparte, beg, end, malo=None, jverbr=None):
        nonlocal anlage_nr, zaehler_nr
        if jverbr is None:
            jverbr = rnd.randint(1500, 5000) if sparte == "01" else rnd.randint(8000, 25000)
        anl.append({"ANLAGE": str(anlage_nr), "MALO_ID": malo or make_malo(rnd), "VK_NR": vk_nr, "SPARTE": sparte,
                    "LIEFBEG": fmt(beg), "LIEFEND": fmt(end) if end else "31.12.9999", "JVERBR": str(jverbr)})
        obis = "1-0:1.8.0" if sparte == "01" else "7-0:3.0.0"
        zae.append({"ZAEHL_NR": str(zaehler_nr), "ANLAGE": str(anlage_nr), "OBIS": obis, "EINBAU": fmt(beg)})
        # readings: move-in, every 31.12 inside the period, move-out
        unit_per_year = jverbr if sparte == "01" else jverbr / GAS_FACTOR
        stand = rnd.randint(100, 40000)
        stops = [(beg, "02")]
        stops += [(date(y, 12, 31), "01") for y in range(beg.year, LAST_READING_YEAR + 1)
                  if date(y, 12, 31) > beg and (end is None or date(y, 12, 31) < end)]
        if end:
            stops.append((end, "03"))
        prev = beg
        for d, grund in stops:
            stand += round(unit_per_year * (d - prev).days / 365 * rnd.uniform(0.9, 1.1))
            abl.append({"ZAEHL_NR": str(zaehler_nr), "ABL_DAT": fmt(d), "ZSTAND": str(stand), "ABL_GRUND": grund})
            prev = d
        if end is None:
            cost = jverbr * PRICE_STROM + BASE_STROM if sparte == "01" else jverbr * PRICE_GAS + BASE_GAS
            active_cost[vk_nr] = active_cost.get(vk_nr, 0) + cost
        anlage_nr += 1
        zaehler_nr += 1
        return anl[-1]

    # 120 customers moved out (their supply ended); a new customer took over the same MaLo the next day.
    customers = list(range(N_CUSTOMERS))
    rnd.shuffle(customers)
    moved_out, moved_in = customers[:120], customers[120:240]
    handover = {}
    for a, b in zip(moved_out, moved_in):
        beg = date(2019, 1, 1) + timedelta(days=rnd.randint(0, 900))
        end = beg + timedelta(days=rnd.randint(300, 900))
        old = add_supply(vk[a]["VK_NR"], "01", beg, end)
        handover[b] = (old["MALO_ID"], end, len(anl) - 1)
    for i in range(N_CUSTOMERS):
        if i in moved_out:
            continue
        if i in handover:
            malo, old_end, _ = handover[i]
            add_supply(vk[i]["VK_NR"], "01", old_end + timedelta(days=1), None, malo=malo)
        else:
            add_supply(vk[i]["VK_NR"], "01", date(2019, 1, 1) + timedelta(days=rnd.randint(0, 2000)), None)
        if rnd.random() < 0.4:
            add_supply(vk[i]["VK_NR"], "02", date(2019, 1, 1) + timedelta(days=rnd.randint(0, 2000)), None)

    for v in vk:
        if v["VK_NR"] in active_cost:
            monthly = round(active_cost[v["VK_NR"]] / 12 * rnd.uniform(0.95, 1.1))
            for m in range(1, 13):
                abs_.append({"VK_NR": v["VK_NR"], "ABSCHL_BTR": f"{monthly},00", "FAELLIG": fmt(date(2026, m, 15))})

    # --- inject known errors (each on a distinct row) --------------------------------------------------------------
    taken = set()

    def pick(table_name, rows, n, cond=lambda i, r: True):
        idx = [i for i, r in enumerate(rows) if (table_name, i) not in taken and cond(i, r)]
        chosen = sorted(rnd.sample(idx, n))
        taken.update((table_name, i) for i in chosen)
        return chosen

    # handover pairs and the rows that belong to moved-out customers stay clean (keeps ground truth unambiguous)
    for b, (_, _, old_idx) in handover.items():
        taken.add(("anlagen", old_idx))
    moved_out_gp = {gp[a]["GP_NR"] for a in moved_out}

    # 1 overlapping supply periods: new Lieferbeginn before old Lieferende on the same MaLo
    new_rows = {r["MALO_ID"]: i for i, r in enumerate(anl) if r["LIEFEND"] == "31.12.9999"}
    for b in rnd.sample(sorted(handover), 15):
        malo, old_end, _ = handover[b]
        i = new_rows[malo]
        taken.add(("anlagen", i))
        anl[i]["LIEFBEG"] = fmt(old_end - timedelta(days=rnd.randint(10, 60)))
        log("lieferzeitraum_ueberschneidung", "anlagen", i, "LIEFBEG",
            f"MaLo {malo}: Lieferbeginn {anl[i]['LIEFBEG']} vor Lieferende {fmt(old_end)}", "ablehnen")
    for b in handover:   # protect the remaining handover rows too
        taken.add(("anlagen", new_rows[handover[b][0]]))

    # 2 wrong MaLo check digit
    for i in pick("anlagen", anl, 25):
        good = anl[i]["MALO_ID"]
        anl[i]["MALO_ID"] = good[:10] + str((int(good[10]) + rnd.randint(1, 9)) % 10)
        log("malo_pruefziffer", "anlagen", i, "MALO_ID", f"{anl[i]['MALO_ID']} (richtig: {good})", "ablehnen")

    # 3 decreasing meter readings (not the first reading of a meter)
    first_of_meter = {}
    for i, r in enumerate(abl):
        first_of_meter.setdefault(r["ZAEHL_NR"], i)
    for i in pick("ablesungen", abl, 30, lambda i, r: first_of_meter[r["ZAEHL_NR"]] != i):
        prev = int(abl[i - 1]["ZSTAND"])
        abl[i]["ZSTAND"] = str(max(0, prev - rnd.randint(50, 900)))
        log("zaehlerstand_ruecklaeufig", "ablesungen", i, "ZSTAND", f"Zähler {abl[i]['ZAEHL_NR']}: {abl[i]['ZSTAND']} < {prev}", "markieren")

    # 4 mixed date formats in ABL_DAT (TT.MM.JJ from an old subsystem, ISO from a web form) and LIEFBEG (ISO)
    for i in pick("ablesungen", abl, 300):
        d = abl[i]["ABL_DAT"]
        abl[i]["ABL_DAT"] = d[:6] + d[8:]
        log("datumsformat", "ablesungen", i, "ABL_DAT", f"TT.MM.JJ: {abl[i]['ABL_DAT']}", "korrigieren")
    for i in pick("ablesungen", abl, 120):
        d = abl[i]["ABL_DAT"]
        abl[i]["ABL_DAT"] = f"{d[6:]}-{d[3:5]}-{d[:2]}"
        log("datumsformat", "ablesungen", i, "ABL_DAT", f"ISO: {abl[i]['ABL_DAT']}", "korrigieren")
    for i in pick("anlagen", anl, 40):
        d = anl[i]["LIEFBEG"]
        anl[i]["LIEFBEG"] = f"{d[6:]}-{d[3:5]}-{d[:2]}"
        log("datumsformat", "anlagen", i, "LIEFBEG", f"ISO: {anl[i]['LIEFBEG']}", "korrigieren")

    # 5 broken umlauts (mojibake) in names, streets and towns
    has_umlaut = lambda s: any(c in s for c in "äöüÄÖÜß")
    for i in pick("geschaeftspartner", gp, 60, lambda i, r: has_umlaut(r["NAME1"] + r["STRAS"])):
        col = "NAME1" if has_umlaut(gp[i]["NAME1"]) else "STRAS"
        gp[i][col] = mojibake(gp[i][col])
        log("umlaut_defekt", "geschaeftspartner", i, col, gp[i][col], "korrigieren")

    # 6 empty mandatory fields
    for i in pick("geschaeftspartner", gp, 10, lambda i, r: r["GP_NR"] not in moved_out_gp):
        gp[i]["NAME1"] = ""
        log("pflichtfeld_leer", "geschaeftspartner", i, "NAME1", "Nachname fehlt", "ablehnen")
    for i in pick("geschaeftspartner", gp, 10, lambda i, r: r["GP_NR"] not in moved_out_gp):
        gp[i]["PSTLZ"] = ""
        log("pflichtfeld_leer", "geschaeftspartner", i, "PSTLZ", "Postleitzahl fehlt", "ablehnen")
    for i in pick("zaehler", zae, 5):
        zae[i]["OBIS"] = ""
        log("pflichtfeld_leer", "zaehler", i, "OBIS", "OBIS-Kennzahl fehlt", "ablehnen")
    for i in pick("abschlaege", abs_, 5):
        abs_[i]["ABSCHL_BTR"] = ""
        log("pflichtfeld_leer", "abschlaege", i, "ABSCHL_BTR", "Betrag fehlt", "ablehnen")

    # 7 invalid IBAN (two digits swapped)
    for i in pick("vertragskonten", vk, 25, lambda i, r: r["ZAHLWEG"] == "E"):
        s = vk[i]["IBAN"]
        j = rnd.randint(4, 19)
        while s[j] == s[j + 1]:
            j = rnd.randint(4, 19)
        vk[i]["IBAN"] = s[:j] + s[j + 1] + s[j] + s[j + 2:]
        log("iban_ungueltig", "vertragskonten", i, "IBAN", vk[i]["IBAN"], "markieren")

    # 8 implausible Abschlag (decimal shift x10 or /10 on the whole schedule of a contract account)
    first_abs = {}
    for i, r in enumerate(abs_):
        first_abs.setdefault(r["VK_NR"], i)
    clean_vk = [v for v, s0 in first_abs.items() if not any(("abschlaege", j) in taken for j in range(s0, s0 + 12))]
    for vk_nr in rnd.sample(sorted(clean_vk), 25):
        factor = rnd.choice([10, 0.1])
        start = first_abs[vk_nr]
        for i in range(start, start + 12):
            abs_[i]["ABSCHL_BTR"] = f"{max(1, round(int(abs_[i]['ABSCHL_BTR'][:-3]) * factor))},00"
            taken.add(("abschlaege", i))
        log("abschlag_unplausibel", "abschlaege", start, "ABSCHL_BTR",
            f"VK {vk_nr}: Abschlag {abs_[start]['ABSCHL_BTR']} € (Faktor {factor})", "markieren")

    # 9 duplicates: the same person entered twice with a spelling variant, no own contract
    variants = [("ü", "ue"), ("ä", "ae"), ("ö", "oe"), ("Meyer", "Meier"), ("Schmidt", "Schmitt"), ("-", " "), ("ß", "ss")]
    for i in pick("geschaeftspartner", gp, 40):
        dup = dict(gp[i])
        for a, b in rnd.sample(variants, len(variants)):
            if a in dup["NAME1"] + dup["NAME2"] + dup["STRAS"]:
                dup["NAME1"], dup["NAME2"], dup["STRAS"] = (dup[k].replace(a, b) for k in ("NAME1", "NAME2", "STRAS"))
                break
        else:  # no variant applies: drop one letter in the first name
            k = rnd.randint(1, len(dup["NAME2"]) - 2)
            dup["NAME2"] = dup["NAME2"][:k] + dup["NAME2"][k + 1:]
        dup["GP_NR"] = str(1000001 + len(gp))
        dup["ERDAT"] = fmt(date(2021, 1, 1) + timedelta(days=rnd.randint(0, 1500)))
        gp.append(dup)
        taken.add(("geschaeftspartner", len(gp) - 1))
        log("dublette", "geschaeftspartner", len(gp) - 1, "NAME1", f"Dublette von GP {gp[i]['GP_NR']}", "ablehnen")

    # 10 orphan keys: rows that point to a parent that does not exist
    for k in range(8):
        vk.append({"VK_NR": str(500100001 + k), "GP_NR": str(1900001 + k), "IBAN": make_iban(rnd), "ZAHLWEG": "E"})
        log("verwaist", "vertragskonten", len(vk) - 1, "GP_NR", f"GP {vk[-1]['GP_NR']} existiert nicht", "ablehnen")
        zae.append({"ZAEHL_NR": str(79000001 + k), "ANLAGE": str(3900001 + k), "OBIS": "1-0:1.8.0", "EINBAU": "01.03.2022"})
        log("verwaist", "zaehler", len(zae) - 1, "ANLAGE", f"Anlage {zae[-1]['ANLAGE']} existiert nicht", "ablehnen")
        abl.append({"ZAEHL_NR": str(79500001 + k), "ABL_DAT": "31.12.2024", "ZSTAND": str(rnd.randint(1000, 9000)), "ABL_GRUND": "01"})
        log("verwaist", "ablesungen", len(abl) - 1, "ZAEHL_NR", f"Zähler {abl[-1]['ZAEHL_NR']} existiert nicht", "ablehnen")

    tables = {"geschaeftspartner": gp, "vertragskonten": vk, "anlagen": anl, "zaehler": zae,
              "ablesungen": abl, "abschlaege": abs_}
    for name, rows in tables.items():
        with (out_dir / f"{name}.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=";")
            w.writeheader()
            w.writerows(rows)
    ledger.sort(key=lambda e: (e["tabelle"], e["zeile"]))
    with (out_dir.parent / "error_ledger.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(ledger[0]), delimiter=";")
        w.writeheader()
        w.writerows(ledger)
    return {name: len(rows) for name, rows in tables.items()} | {"fehler_im_ledger": len(ledger)}
