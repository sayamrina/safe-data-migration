# Mapping-Dokumentation – Modell 2.0

Automatisch erzeugt aus `model.yaml` (Hash `ac5a88924a02`). Nicht von Hand bearbeiten.

Version 2 nach Probelauf 1: zusätzliches Datumsformat TT.MM.JJ, Umlaut-Reparatur, Abschlags-Plausibilisierung und unscharfe Dublettensuche.


## kunde (Quelle: geschaeftspartner)

| Zielfeld | Typ | Quellspalte | Transformation | Regeln | Bedeutung |
|---|---|---|---|---|---|
| kunden_nr | text | geschaeftspartner.GP_NR | Leerzeichen am Anfang und Ende entfernen | Pflichtfeld, darf nicht leer sein | Eindeutige Kundennummer der Person |
| nachname | text | geschaeftspartner.NAME1 | Leerzeichen am Anfang und Ende entfernen; falsch kodierte Umlaute reparieren (MÃ¼ller → Müller) | Pflichtfeld, darf nicht leer sein | Familienname des Kunden |
| vorname | text | geschaeftspartner.NAME2 | Leerzeichen am Anfang und Ende entfernen; falsch kodierte Umlaute reparieren (MÃ¼ller → Müller) | – | Vorname des Kunden |
| strasse | text | geschaeftspartner.STRAS | Leerzeichen am Anfang und Ende entfernen; falsch kodierte Umlaute reparieren (MÃ¼ller → Müller) | – | Straßenname der Postanschrift |
| hausnummer | text | geschaeftspartner.HSNR | Leerzeichen am Anfang und Ende entfernen | – | Hausnummer mit Zusatz |
| plz | text | geschaeftspartner.PSTLZ | Leerzeichen am Anfang und Ende entfernen; Postleitzahl links mit 0 auf 5 Stellen auffüllen | Pflichtfeld, darf nicht leer sein | Postleitzahl |
| ort | text | geschaeftspartner.ORT01 | Leerzeichen am Anfang und Ende entfernen; falsch kodierte Umlaute reparieren (MÃ¼ller → Müller) | – | Wohnort |
| land | text | geschaeftspartner.LAND1 | Leerzeichen am Anfang und Ende entfernen; in Großbuchstaben umwandeln | – | Land der Anschrift als ISO-Code |

## vertragskonto (Quelle: vertragskonten)

| Zielfeld | Typ | Quellspalte | Transformation | Regeln | Bedeutung |
|---|---|---|---|---|---|
| vk_nr | text | vertragskonten.VK_NR | Leerzeichen am Anfang und Ende entfernen | Pflichtfeld, darf nicht leer sein | Nummer des Kontos für Abrechnung und Zahlungen |
| kunden_nr | text | vertragskonten.GP_NR | Leerzeichen am Anfang und Ende entfernen | Pflichtfeld, darf nicht leer sein; Verweis auf kunde | Kunde, dem das Konto gehört |
| iban | text | vertragskonten.IBAN | alle Leerzeichen entfernen; in Großbuchstaben umwandeln | IBAN-Prüfsumme (Modulo 97) | Bankverbindung für die Lastschrift |
| zahlungsart | text | vertragskonten.ZAHLWEG | Leerzeichen am Anfang und Ende entfernen; Werte: E → lastschrift, U → ueberweisung | – | Wie der Kunde zahlt |

## marktlokation (Quelle: anlagen)

| Zielfeld | Typ | Quellspalte | Transformation | Regeln | Bedeutung |
|---|---|---|---|---|---|
| anlage_nr | text | anlagen.ANLAGE | Leerzeichen am Anfang und Ende entfernen | Pflichtfeld, darf nicht leer sein | Nummer des Lieferverhältnisses |
| malo_id | text | anlagen.MALO_ID | Leerzeichen am Anfang und Ende entfernen | Pflichtfeld, darf nicht leer sein; MaLo-ID: 11 Ziffern, Prüfziffer nach BDEW | Marktlokations-Identifikationsnummer der Entnahmestelle |
| vk_nr | text | anlagen.VK_NR | Leerzeichen am Anfang und Ende entfernen | Pflichtfeld, darf nicht leer sein; Verweis auf vertragskonto | Konto, über das die Lieferung abgerechnet wird |
| sparte | text | anlagen.SPARTE | Leerzeichen am Anfang und Ende entfernen; Werte: 01 → strom, 02 → gas | Pflichtfeld, darf nicht leer sein | Energieart Strom oder Gas |
| lieferbeginn | datum | anlagen.LIEFBEG | Datum lesen: TT.MM.JJJJ, JJJJ-MM-TT, TT.MM.JJ | Pflichtfeld, darf nicht leer sein | Erster Liefertag |
| lieferende | datum | anlagen.LIEFEND | 31.12.9999 bedeutet unbefristet und wird leer; Datum lesen: TT.MM.JJJJ, JJJJ-MM-TT, TT.MM.JJ | – | Letzter Liefertag, leer wenn unbefristet |
| jahresverbrauch_kwh | zahl | anlagen.JVERBR | – | – | Erwarteter Verbrauch pro Jahr in kWh |

## zaehler (Quelle: zaehler)

| Zielfeld | Typ | Quellspalte | Transformation | Regeln | Bedeutung |
|---|---|---|---|---|---|
| zaehler_nr | text | zaehler.ZAEHL_NR | Leerzeichen am Anfang und Ende entfernen | Pflichtfeld, darf nicht leer sein | Gerätenummer des Messgeräts |
| anlage_nr | text | zaehler.ANLAGE | Leerzeichen am Anfang und Ende entfernen | Pflichtfeld, darf nicht leer sein; Verweis auf marktlokation | Lieferverhältnis, in dem das Gerät eingebaut ist |
| obis | text | zaehler.OBIS | Leerzeichen am Anfang und Ende entfernen | Pflichtfeld, darf nicht leer sein | Kennzahl der gemessenen Größe |
| einbaudatum | datum | zaehler.EINBAU | Datum lesen: TT.MM.JJJJ, JJJJ-MM-TT, TT.MM.JJ | – | Datum des Geräteeinbaus |

## zaehlerstand (Quelle: ablesungen)

| Zielfeld | Typ | Quellspalte | Transformation | Regeln | Bedeutung |
|---|---|---|---|---|---|
| zaehler_nr | text | ablesungen.ZAEHL_NR | Leerzeichen am Anfang und Ende entfernen | Pflichtfeld, darf nicht leer sein; Verweis auf zaehler | Messgerät, an dem abgelesen wurde |
| ablesedatum | datum | ablesungen.ABL_DAT | Datum lesen: TT.MM.JJJJ, JJJJ-MM-TT, TT.MM.JJ | Pflichtfeld, darf nicht leer sein | Tag der Ablesung |
| stand | zahl | ablesungen.ZSTAND | – | Pflichtfeld, darf nicht leer sein | Abgelesener Wert des Zählwerks |
| ablesegrund | text | ablesungen.ABL_GRUND | Leerzeichen am Anfang und Ende entfernen; Werte: 01 → turnus, 02 → einzug, 03 → auszug | – | Anlass der Ablesung |

## abschlag (Quelle: abschlaege)

| Zielfeld | Typ | Quellspalte | Transformation | Regeln | Bedeutung |
|---|---|---|---|---|---|
| vk_nr | text | abschlaege.VK_NR | Leerzeichen am Anfang und Ende entfernen | Pflichtfeld, darf nicht leer sein; Verweis auf vertragskonto | Konto, zu dem die Vorauszahlung gehört |
| betrag_eur | zahl | abschlaege.ABSCHL_BTR | Dezimalkomma in Dezimalpunkt umwandeln | Pflichtfeld, darf nicht leer sein | Monatliche Vorauszahlung in Euro |
| faellig_am | datum | abschlaege.FAELLIG | Datum lesen: TT.MM.JJJJ, JJJJ-MM-TT, TT.MM.JJ | Pflichtfeld, darf nicht leer sein | Fälligkeitstag der Vorauszahlung |

## Prüfungen über mehrere Datensätze

- **kunde**: Dublettensuche: gleiche Anschrift (PLZ, Hausnummer) und ähnlicher Name/Straße ab Ähnlichkeit 90 %
- **marktlokation**: Lieferzeiträume derselben MaLo-ID dürfen sich nicht überschneiden
- **zaehlerstand**: Zählerstände eines Zählers dürfen über die Zeit nicht sinken
- **abschlag**: Jahressumme der Abschläge muss zwischen 0.5- und 2.0-fachem der erwarteten Kosten liegen
