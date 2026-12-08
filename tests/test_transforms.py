from sdm.model import repair_umlauts
from sdm.pipeline import transform_field

V2_DATE = {"typ": "datum", "formate": ["%d.%m.%Y", "%Y-%m-%d", "%d.%m.%y"], "regeln": ["pflicht"]}
V1_DATE = {"typ": "datum", "formate": ["%d.%m.%Y", "%Y-%m-%d"], "regeln": ["pflicht"]}


def test_repair_umlauts():
    assert repair_umlauts("MÃ¼ller") == "Müller"
    assert repair_umlauts("SchÃ¤fer") == "Schäfer"
    assert repair_umlauts("Müller") == "Müller"


def test_date_main_format_needs_no_correction():
    assert transform_field("d", V2_DATE, "31.12.2024") == ("2024-12-31", [])


def test_date_short_year_is_corrected_in_v2_and_rejected_in_v1():
    val, fs = transform_field("d", V2_DATE, "31.12.24")
    assert val == "2024-12-31" and fs[0][0] == "datum_umgewandelt"
    val, fs = transform_field("d", V1_DATE, "31.12.24")
    assert val is None and [f[0] for f in fs] == ["datum_unlesbar"]


def test_decimal_comma_and_number():
    spec = {"typ": "zahl", "transform": ["dezimal_komma"]}
    assert transform_field("b", spec, "1.234,50")[0] == 1234.5


def test_open_end_becomes_empty():
    spec = {"typ": "datum", "transform": ["offenes_ende"], "formate": ["%d.%m.%Y"]}
    assert transform_field("e", spec, "31.12.9999") == (None, [])


def test_code_values_and_unknown_code():
    spec = {"typ": "text", "transform": ["trim"], "werte": {"01": "strom", "02": "gas"}}
    assert transform_field("s", spec, " 01 ")[0] == "strom"
    assert transform_field("s", spec, "03")[1][0][0] == "wert_unbekannt"


def test_mandatory_field_and_umlaut_correction_reported():
    spec = {"typ": "text", "transform": ["trim", "umlaut_reparieren"], "regeln": ["pflicht"]}
    assert transform_field("n", spec, "  ")[1][0][0] == "pflicht"
    val, fs = transform_field("n", spec, "KÃ¶hler")
    assert val == "Köhler" and fs[0][0] == "umlaut_repariert"
