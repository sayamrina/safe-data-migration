from sdm.checks import abschlag_plausibel, dubletten, lieferzeitraum_ueberschneidung, zaehlerstand_monoton

FELDER = ["nachname", "vorname", "strasse", "hausnummer", "plz"]


def kunde(nr, nach, vor, str_="Mühlenweg", hnr="7", plz="12345"):
    return {"kunden_nr": nr, "nachname": nach, "vorname": vor, "strasse": str_, "hausnummer": hnr, "plz": plz}


def test_duplicate_spelling_variant_found_with_fuzzy_threshold():
    recs = [(1, kunde("1", "Müller", "Hans-Peter")), (2, kunde("2", "Mueller", "Hans Peter")),
            (3, kunde("3", "Schmidt", "Anna", hnr="9")), (4, kunde("4", "Schmitt", "Anna", hnr="9"))]
    exact = dubletten(recs, {"felder": FELDER, "schwelle": 100}, {})
    fuzzy = dubletten(recs, {"felder": FELDER, "schwelle": 90}, {})
    assert [f[0] for f in exact] == [2]          # umlaut/hyphen variant is equal after normalisation
    assert sorted(f[0] for f in fuzzy) == [2, 4]  # spelling variant needs the fuzzy threshold


def test_different_people_at_different_addresses_are_not_duplicates():
    recs = [(1, kunde("1", "Müller", "Anna")), (2, kunde("2", "Müller", "Anna", hnr="8"))]
    assert dubletten(recs, {"felder": FELDER, "schwelle": 90}, {}) == []


def test_overlapping_supply_period():
    recs = [(1, {"anlage_nr": "a", "malo_id": "m", "lieferbeginn": "2020-01-01", "lieferende": "2022-06-30"}),
            (2, {"anlage_nr": "b", "malo_id": "m", "lieferbeginn": "2022-06-01", "lieferende": None}),
            (3, {"anlage_nr": "c", "malo_id": "n", "lieferbeginn": "2020-01-01", "lieferende": "2021-01-31"}),
            (4, {"anlage_nr": "d", "malo_id": "n", "lieferbeginn": "2021-02-01", "lieferende": None})]
    assert [f[0] for f in lieferzeitraum_ueberschneidung(recs, {}, {})] == [2]


def test_decreasing_meter_reading_by_date_not_file_order():
    recs = [(1, {"zaehler_nr": "z", "ablesedatum": "2023-12-31", "stand": 900.0}),
            (2, {"zaehler_nr": "z", "ablesedatum": "2022-12-31", "stand": 500.0}),
            (3, {"zaehler_nr": "z", "ablesedatum": "2024-12-31", "stand": 850.0})]
    assert [f[0] for f in zaehlerstand_monoton(recs, {}, {})] == [3]


def test_abschlag_plausibility():
    params = {"preis_strom": 0.36, "grundpreis_strom": 150, "preis_gas": 0.11, "grundpreis_gas": 180,
              "min_faktor": 0.5, "max_faktor": 2.0}
    ctx = {"geladen": {"marktlokation": [(1, {"vk_nr": "ok", "sparte": "strom", "lieferende": None, "jahresverbrauch_kwh": 3000}),
                                         (2, {"vk_nr": "hoch", "sparte": "strom", "lieferende": None, "jahresverbrauch_kwh": 3000})]},
           "abgelehnt": {"marktlokation": []}}
    # expected cost 3000 * 0.36 + 150 = 1230 €/year = 102.5 €/month
    recs = [(i, {"vk_nr": "ok", "betrag_eur": 100.0}) for i in range(1, 13)]
    recs += [(i, {"vk_nr": "hoch", "betrag_eur": 1000.0}) for i in range(13, 25)]
    assert [f[0] for f in abschlag_plausibel(recs, params, ctx)] == [13]
