"""UI texts in German (default) and English. Data, the data catalogue and the generated reports stay German."""

T = {
    "de": {
        # hero
        "lead": "Eine Testbank für die Migration von Stammdaten eines Energieversorgers: Altdaten prüfen, Felder per\n"
                "     Modell abbilden, Probeläufe abstimmen und jede Abweichung begründen. KI schlägt das Mapping vor und fasst Logs\n"
                "     zusammen; die Prüfungen selbst sind feste Regeln.",
        "syn": "Alle Daten sind synthetisch und gehören zu den erfundenen Stadtwerken Musterstadt. Fehler wurden absichtlich\n"
               "     eingebaut und protokolliert, damit sich messen lässt, was die Migration findet.",
        "reg_src": "Datensätze im Altsystem-Export", "reg_src_unit": "6 Tabellen",
        "reg_ok": "übernommen in {run}", "model_v": "Modell {v}",
        "reg_bad": "abgelehnt, mit Grund in der Fehlerliste", "reg_bad_unit": "nichts geht stillschweigend verloren",
        "reg_led": "eingebaute Fehler erkannt", "reg_led_unit": "von {n} im Fehlerkatalog",
        "lang_label": "Sprache",
        "tabs": ["Daten", "Mapping", "Probelauf", "Logs", "Berichte"],
        "de_note": "",
        # Daten
        "data_intro": "Der Export des Altsystems: sechs CSV-Tabellen mit den kurzen Spaltennamen, wie sie dort heißen. "
                      "Das Profil zeigt je Spalte, wie viele Werte fehlen und in welchen Formaten sie vorkommen "
                      "(9 = Ziffer, A = Buchstabe, A+ = mehrere Buchstaben).",
        "table": "Tabelle", "rows_cols": "{r} Zeilen, {c} Spalten. Erste Zeilen:", "profile": "Profil",
        "p_col": "Spalte", "p_empty": "leer", "p_distinct": "verschieden", "p_formats": "Formate",
        "p_umlaut": "defekte Umlaute", "p_top": "häufigste Werte",
        "catalog_exp": "Datenkatalog: Beschreibung der Spalten (Grundlage für die KI-Vorschläge)",
        "ledger_exp": "Fehlerkatalog: welche Fehler absichtlich eingebaut wurden",
        "errtype": "Fehlertyp", "count": "Anzahl",
        # Mapping
        "map_intro": "Das Mapping ist ein Modell in einer YAML-Datei: Zielfeld, Quellspalte, Umwandlung, Prüfregeln. "
                     "Transformation und Prüfungen lesen nur dieses Modell. Wer es ändert, ändert das Verhalten, ohne Code anzufassen.",
        "model": "Modell", "model_v1": "Modell 1.0 (erster Entwurf)", "model_v2": "Modell 2.0 (nach Probelauf 1)",
        "m_entity": "Entität", "m_target": "Zielfeld", "m_type": "Typ", "m_source": "Quellspalte", "m_transform": "Umwandlung",
        "m_rules": "Regeln", "m_meaning": "Bedeutung",
        "changes_exp": "Was sich von Modell 1.0 zu 2.0 geändert hat",
        "changes": "- Datumsformat **TT.MM.JJ** zusätzlich erlaubt (ein Teilsystem hat Ablesedaten zweistellig exportiert)\n"
                   "- **Umlaut-Reparatur** für Namen, Straße und Ort (UTF-8-Text, der als Latin-1 gelesen wurde)\n"
                   "- Dublettensuche mit Ähnlichkeit **90 %** statt nur exakter Gleichheit\n"
                   "- neue Prüfung **Abschlag passt zum Jahresverbrauch** (Faktor 0,5 bis 2)",
        "ai_head": "KI-Vorschläge für das Mapping",
        "ai_intro": "Für jedes Zielfeld sucht BM25 die fünf passendsten Einträge im Datenkatalog. Das Sprachmodell wählt "
                    "daraus eine Quellspalte, begründet sie und schätzt seine Sicherheit. Drei Zielfelder haben im Altsystem keine "
                    "Quelle (E-Mail, Geburtsdatum, Messstellenbetreiber); dort ist \"keine Quelle\" die richtige Antwort. "
                    "Das Ergebnis ist ein Entwurf: Ein Mensch übernimmt oder ändert jeden Vorschlag.",
        "llm": "Sprachmodell", "case": "Fall", "hint_on": "mit Tabellenhinweis", "hint_off_hard": "ohne Tabellenhinweis (schwerer)",
        "hint_off": "ohne Tabellenhinweis",
        "s_accept": "übernehmen", "s_suggestion": "Vorschlag", "s_correct": "richtig", "s_conf": "Sicherheit", "s_reason": "Begründung",
        "no_source": "keine Quelle", "correct_help": "gegen das von Hand geprüfte Gold-Mapping",
        "stored_run": "Gespeicherter Lauf: {f} Felder, Accuracy {acc} %, Kosten {cost} USD. "
                      "Die Spalte 'richtig' kennt das Sprachmodell nicht.",
        "accept_btn": "Angehakte Vorschläge in einen Modellentwurf übernehmen",
        "accepted": "{k} Vorschläge übernommen, {n} Felder weichen vom aktuellen Modell 2.0 ab.",
        "draft_dl": "Modellentwurf herunterladen (YAML)",
        "field_sel": "Abgerufene Katalogeinträge für ein Feld ansehen",
        "rank": "Rang", "cat_entry": "Katalogeintrag", "text": "Text",
        "sugg_line": "**Vorschlag:** {s}. **Gold:** {g}. **Vorgeschlagene Umwandlung:** {t}",
        "live_btn": "Dieses Feld live neu vorschlagen lassen ({m})",
        "no_key": "Ohne API-Schlüssel zeigt die App die gespeicherten Ergebnisse.",
        "live_used": "Die {n} Live-Aufrufe dieser Sitzung sind verbraucht. Neu laden startet eine neue Sitzung.",
        "asking": "Frage das Sprachmodell…",
        "cmp_head": "Modellvergleich",
        "c_invented": "erfundene Quelle", "c_of": "{a} von {b}", "c_misspelt": "Tabellenname falsch geschrieben",
        "c_conf": "Sicherheit richtig / falsch", "c_cost": "Kosten (USD, 33 Felder)", "c_lat": "Latenz Mittel (s)", "c_p95": "Latenz p95 (s)",
        "cmp_note": "Die beiden GPT-5.6-Modelle lösen alle 33 Felder, mit und ohne Tabellenhinweis; gpt-5.6-luna kostet dabei "
                    "ein Zehntel von gpt-5.6-terra und ist deshalb voreingestellt. Ohne Hinweis fällt gpt-4o-mini auf 81,8 %: "
                    "Fünfmal schreibt es den Tabellennamen falsch (\"anlangen\" statt \"anlagen\"), und bei falschen Antworten ist es "
                    "sicherer als bei richtigen (0,98 gegenüber 0,88). Deshalb prüft der Code jeden Vorschlag gegen die abgerufenen Katalogeinträge, und "
                    "ein Mensch gibt das Mapping frei. Retrieval: Die richtige Spalte war in allen Fällen unter den Top 5.",
        # Probelauf
        "run_intro": "Ein Probelauf liest den Export, wendet das Modell an, prüft mit festen Regeln und lädt in eine "
                     "SQLite-Zieldatenbank. Danach wird abgestimmt: Quelle = geladen + abgelehnt, für Anzahlen und Summen. "
                     "Der Fehlerkatalog zeigt, wie viele der eingebauten Fehler gefunden und richtig behandelt wurden.",
        "run": "Probelauf", "run_fmt": "{r} (Modell {v})",
        "all_met": "Alle Abnahmekriterien erfüllt", "not_met": "{n} von {k} Abnahmekriterien nicht erfüllt",
        "run_meta": "{run} vom {ts}, Modell {v}\n                (Hash {h}), Laufzeit {d} s",
        "met": "erfüllt", "unmet": "nicht erfüllt",
        "recon": "Abstimmung",
        "a_entity": "Entität", "a_source": "Quelle", "a_loaded": "geladen", "a_rejected": "abgelehnt", "a_follow": "davon Folgefehler",
        "a_warn": "Warnungen", "a_fix": "Korrekturen", "a_ok": "geht auf",
        "a_size": "Größe", "a_target": "Ziel", "a_notloaded": "nicht geladen",
        "recon_cap": "Verbrauch = letzter minus erster Zählerstand je Zähler. Geht er nicht auf, sind in geladenen Zählern einzelne Ablesungen verloren gegangen.",
        "detect_head": "Erkennung gegen den Fehlerkatalog",
        "r_handled": "richtig behandelt", "r_injected": "eingebaut", "r_detected": "erkannt", "r_rate": "Erkennungsrate",
        "detect_cap": "Richtig behandelt = so wie im Katalog erwartet: korrigiert, abgelehnt oder übernommen und markiert. "
                      "Ein Datumsfehler, der abgelehnt statt korrigiert wird, gilt als erkannt, aber nicht richtig behandelt.",
        "errlist": "Fehlerliste", "severity": "Schwere", "all": "alle",
        "errlist_dl": "Fehlerliste {rid} herunterladen (CSV, {n} Einträge)",
        "cmp_runs": "Vergleich {a} mit {b}",
        "diff_line": "Fehlerliste: **{s}** Einträge gelöst, **{n}** neu, {u} unverändert.",
        "d_rec": "Erkennung {r}", "d_ok": "richtig {r}",
        "run_here": "Probelauf hier ausführen", "with_model": "Mit Modell", "run_btn": "Probelauf starten", "running": "Probelauf läuft…",
        "run_done": "Fertig in {d} s mit Modell {v}: {n} Datensätze geladen, {e} von {i} eingebauten Fehlern erkannt, {h} richtig behandelt. "
                    "Gleiche Eingabe und gleiches Modell ergeben dieselben Zahlen wie der gespeicherte Lauf.",
        # Logs
        "log_intro": "Jeder Probelauf schreibt ein technisches Log (JSON-Zeilen). Zuerst gruppiert Code die Zeilen nach "
                     "Regel, Tabelle und Spalte; Folgefehler zählen beim Problem, das sie ausgelöst hat. Erst dann fasst ein Sprachmodell "
                     "die Gruppen zu Ursachen mit Empfehlung zusammen. Die Anzahlen stammen aus den Gruppen, nicht vom Modell.",
        "log_of": "Log von",
        "log_line": "**{n}** Logzeilen, davon **{f}** Befunde in **{g}** Gruppen. Zusammenfassung von {m}: {c} USD, {s} s.",
        "groups": "Gruppen {g}", "of_follow": ", davon {n} Folgefehler", "prio": ", Priorität {p}",
        "lines": "Zeilen", "advice": "Empfehlung:",
        "colors": "Farbe: rot = nicht übernommen (ERROR), gelb = übernommen und markiert (WARNING), grün = automatisch korrigiert (INFO).",
        "unassigned": "Vom Sprachmodell keiner Ursache zugeordnet: ",
        "groups_exp": "Deterministische Gruppen (Eingabe für das Sprachmodell)", "raw_exp": "Ausschnitt aus dem Rohlog",
        "reanalyse": "Log jetzt neu analysieren (gpt-5.6-luna)", "analysing": "Analysiere…",
        # Berichte
        "rep_intro": "Zu jedem Probelauf entstehen ein Testprotokoll mit Abnahmekriterien und Freigabefeldern und ein "
                     "Datenqualitätsbericht für den Fachbereich, ohne Fachjargon. Die Mapping-Dokumentation wird aus dem Modell erzeugt.",
        "protocol": "Testprotokoll", "quality": "Datenqualitätsbericht",
        "map_doc": "Mapping-Dokumentation {v} (Markdown)", "profile_dl": "Datenprofil (Markdown)", "preview": "Vorschau",
        "foot": "Synthetische Daten der erfundenen Stadtwerke Musterstadt. Namen, Anschriften, IBANs und\n"
                "MaLo-IDs sind generiert; IBAN- und MaLo-Prüfziffern sind rechnerisch gültig, gehören aber zu niemandem.\n"
                "Gebaut von Amrina, mit KI als unterstützendem Werkzeug beim Programmieren.",
    },
    "en": {
        "lead": "A test bench for migrating a utility's master data: check legacy data, map fields with a model, "
                "reconcile trial runs and explain every deviation. AI suggests the mapping and summarises logs; "
                "the checks themselves are fixed rules.",
        "syn": "All data is synthetic and belongs to the fictional utility Stadtwerke Musterstadt. Errors were planted on purpose "
               "and logged, so we can measure what the migration finds.",
        "reg_src": "Records in the legacy export", "reg_src_unit": "6 tables",
        "reg_ok": "migrated in {run}", "model_v": "Model {v}",
        "reg_bad": "rejected, with a reason in the error list", "reg_bad_unit": "nothing gets lost silently",
        "reg_led": "planted errors detected", "reg_led_unit": "of {n} in the error catalogue",
        "lang_label": "Language",
        "tabs": ["Data", "Mapping", "Trial run", "Logs", "Reports"],
        "de_note": "The data, catalogue and reports are in German, as they would be for a German utility.",
        "data_intro": "The legacy system export: six CSV tables with the short column names used there. "
                      "The profile shows, for each column, how many values are missing and which formats occur "
                      "(9 = digit, A = letter, A+ = several letters).",
        "table": "Table", "rows_cols": "{r} rows, {c} columns. First rows:", "profile": "Profile",
        "p_col": "Column", "p_empty": "empty", "p_distinct": "distinct", "p_formats": "Formats",
        "p_umlaut": "broken umlauts", "p_top": "most frequent values",
        "catalog_exp": "Data catalogue: column descriptions (basis for the AI suggestions)",
        "ledger_exp": "Error catalogue: which errors were planted on purpose",
        "errtype": "Error type", "count": "Count",
        "map_intro": "The mapping is a model in a YAML file: target field, source column, conversion, validation rules. "
                     "Transformation and checks read only this model. Changing it changes the behaviour without touching code.",
        "model": "Model", "model_v1": "Model 1.0 (first draft)", "model_v2": "Model 2.0 (after trial run 1)",
        "m_entity": "Entity", "m_target": "Target field", "m_type": "Type", "m_source": "Source column", "m_transform": "Conversion",
        "m_rules": "Rules", "m_meaning": "Meaning",
        "changes_exp": "What changed from model 1.0 to 2.0",
        "changes": "- Date format **DD.MM.YY** also allowed (one subsystem exported reading dates with two-digit years)\n"
                   "- **Umlaut repair** for name, street and town (UTF-8 text that was read as Latin-1)\n"
                   "- Duplicate search with **90 %** similarity instead of exact matches only\n"
                   "- New check **advance payment fits annual consumption** (factor 0.5 to 2)",
        "ai_head": "AI suggestions for the mapping",
        "ai_intro": "For each target field, BM25 finds the five best matching entries in the data catalogue. The language model "
                    "picks a source column from them, gives a reason and rates its confidence. Three target fields have no source "
                    "in the legacy system (email, date of birth, metering point operator); there, \"no source\" is the right answer. "
                    "The result is a draft: a person accepts or changes every suggestion.",
        "llm": "Language model", "case": "Case", "hint_on": "with table hint", "hint_off_hard": "without table hint (harder)",
        "hint_off": "without table hint",
        "s_accept": "accept", "s_suggestion": "Suggestion", "s_correct": "correct", "s_conf": "Confidence", "s_reason": "Reason",
        "no_source": "no source", "correct_help": "against the hand-checked gold mapping",
        "stored_run": "Stored run: {f} fields, accuracy {acc} %, cost {cost} USD. "
                      "The language model does not see the 'correct' column.",
        "accept_btn": "Put ticked suggestions into a model draft",
        "accepted": "{k} suggestions accepted, {n} fields differ from the current model 2.0.",
        "draft_dl": "Download model draft (YAML)",
        "field_sel": "Show retrieved catalogue entries for a field",
        "rank": "Rank", "cat_entry": "Catalogue entry", "text": "Text",
        "sugg_line": "**Suggestion:** {s}. **Gold:** {g}. **Suggested conversion:** {t}",
        "live_btn": "Suggest this field again, live ({m})",
        "no_key": "Without an API key the app shows the stored results.",
        "live_used": "The {n} live calls for this session are used up. Reloading starts a new session.",
        "asking": "Asking the language model…",
        "cmp_head": "Model comparison",
        "c_invented": "invented source", "c_of": "{a} of {b}", "c_misspelt": "table name misspelt",
        "c_conf": "Confidence correct / wrong", "c_cost": "Cost (USD, 33 fields)", "c_lat": "Mean latency (s)", "c_p95": "Latency p95 (s)",
        "cmp_note": "Both GPT-5.6 models get all 33 fields right, with and without the table hint. gpt-5.6-luna costs a tenth "
                    "of gpt-5.6-terra, so it is the default. Without the hint, gpt-4o-mini drops to 81.8 %: five times it "
                    "misspells the table name (\"anlangen\" instead of \"anlagen\"), and it is more confident when wrong than when "
                    "right (0.98 vs 0.88). That is why the code checks every suggestion against the retrieved catalogue entries, "
                    "and a person approves the mapping. Retrieval: the right column was in the top 5 in every case.",
        "run_intro": "A trial run reads the export, applies the model, checks with fixed rules and loads into a "
                     "SQLite target database. Then it reconciles: source = loaded + rejected, for counts and sums. "
                     "The error catalogue shows how many planted errors were found and handled correctly.",
        "run": "Trial run", "run_fmt": "{r} (model {v})",
        "all_met": "All acceptance criteria met", "not_met": "{n} of {k} acceptance criteria not met",
        "run_meta": "{run} from {ts}, model {v}\n                (hash {h}), run time {d} s",
        "met": "met", "unmet": "not met",
        "recon": "Reconciliation",
        "a_entity": "Entity", "a_source": "Source", "a_loaded": "loaded", "a_rejected": "rejected", "a_follow": "of which follow-on errors",
        "a_warn": "Warnings", "a_fix": "Corrections", "a_ok": "balances",
        "a_size": "Quantity", "a_target": "Target", "a_notloaded": "not loaded",
        "recon_cap": "Consumption = last minus first reading per meter. If it does not balance, single readings were lost in loaded meters.",
        "detect_head": "Detection against the error catalogue",
        "r_handled": "handled correctly", "r_injected": "planted", "r_detected": "detected", "r_rate": "Detection rate",
        "detect_cap": "Handled correctly = as the catalogue expects: corrected, rejected, or migrated and flagged. "
                      "A date error that is rejected instead of corrected counts as detected but not handled correctly.",
        "errlist": "Error list", "severity": "Severity", "all": "all",
        "errlist_dl": "Download error list {rid} (CSV, {n} entries)",
        "cmp_runs": "Comparing {a} with {b}",
        "diff_line": "Error list: **{s}** entries resolved, **{n}** new, {u} unchanged.",
        "d_rec": "Detection {r}", "d_ok": "correct {r}",
        "run_here": "Run a trial run here", "with_model": "With model", "run_btn": "Start trial run", "running": "Trial run in progress…",
        "run_done": "Done in {d} s with model {v}: {n} records loaded, {e} of {i} planted errors detected, {h} handled correctly. "
                    "Same input and same model give the same numbers as the stored run.",
        "log_intro": "Every trial run writes a technical log (JSON lines). First, code groups the lines by rule, table and column; "
                     "follow-on errors count towards the problem that caused them. Only then does a language model summarise "
                     "the groups into causes with a recommendation. The counts come from the groups, not from the model.",
        "log_of": "Log of",
        "log_line": "**{n}** log lines, of which **{f}** findings in **{g}** groups. Summary by {m}: {c} USD, {s} s.",
        "groups": "Groups {g}", "of_follow": ", of which {n} follow-on errors", "prio": ", priority {p}",
        "lines": "lines", "advice": "Recommendation:",
        "colors": "Colour: red = not migrated (ERROR), yellow = migrated and flagged (WARNING), green = corrected automatically (INFO).",
        "unassigned": "Not assigned to a cause by the language model: ",
        "groups_exp": "Deterministic groups (input for the language model)", "raw_exp": "Excerpt from the raw log",
        "reanalyse": "Analyse the log again now (gpt-5.6-luna)", "analysing": "Analysing…",
        "log_note": "The causes below are stored model output and are in German, like the logs.",
        "rep_intro": "Each trial run produces a test protocol with acceptance criteria and sign-off fields, and a "
                     "data quality report for the business team, without jargon. The mapping documentation is generated from the model.",
        "protocol": "Test protocol", "quality": "Data quality report",
        "map_doc": "Mapping documentation {v} (Markdown)", "profile_dl": "Data profile (Markdown)", "preview": "Preview",
        "foot": "Synthetic data of the fictional utility Stadtwerke Musterstadt. Names, addresses, IBANs and "
                "market location IDs are generated; IBAN and MaLo check digits are valid but belong to no one. "
                "Built by Amrina, with AI as a supporting tool for coding.",
    },
}
T["de"]["log_note"] = ""

TABLE_EN = {"geschaeftspartner": "Business partners", "vertragskonten": "Contract accounts", "anlagen": "Installations / market locations",
            "zaehler": "Meters", "ablesungen": "Meter readings", "abschlaege": "Advance payments"}

TYPE_EN = {
    "pflichtfeld_leer": "Required value missing", "malo_pruefziffer": "Market location ID invalid", "iban_ungueltig": "IBAN invalid",
    "verwaist": "Reference missing", "folgefehler": "Follow-on error", "datumsformat": "Date format differs",
    "umlaut_defekt": "Broken umlauts", "dublette": "Possible duplicate customer",
    "lieferzeitraum_ueberschneidung": "Supply periods overlap", "zaehlerstand_ruecklaeufig": "Meter reading decreases",
    "abschlag_unplausibel": "Advance payment does not fit consumption", "wert_unbekannt": "Unknown code value",
    "zahl_unlesbar": "Number not readable",
}

CRIT_EN = {
    "K1": "K1 Count reconciliation: source = loaded + rejected (all entities)",
    "K2": "K2 Sum reconciliation of advance payments balances",
    "K3": "K3 Consumption: no readings lost within loaded meters",
    "K4": "K4 Detection rate against the error catalogue at least 95 %",
    "K5": "K5 Handled correctly at least 95 %",
    "K6": "K6 No unplanned findings (false alarms)",
}

SEVERITY_EN = {"Fehler": "Error", "Warnung": "Warning"}
