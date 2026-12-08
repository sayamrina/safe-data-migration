# Datenkatalog Altsystem – Stadtwerke Musterstadt (fiktiv)

Beschreibung aller Spalten im Export des Altsystems. Alle Daten sind synthetisch; die Stadtwerke Musterstadt gibt es nicht.
Export: CSV, Trennzeichen Semikolon, Zeichensatz UTF-8 (in einzelnen Feldern falsch kodiert), Datumsformat laut Spezifikation TT.MM.JJJJ.

Jeder Eintrag unten (`### TABELLE.SPALTE`) ist ein Abschnitt, den die Mapping-Vorschläge per Suche abrufen.

## Tabelle geschaeftspartner

Stammdaten der Geschäftspartner (Privatkunden). Ein Geschäftspartner ist eine Person.

### geschaeftspartner.GP_NR
Geschäftspartnernummer. Eindeutige Kundennummer der Person im Altsystem, 7 Ziffern, beginnt mit 1. Primärschlüssel.

### geschaeftspartner.NAME1
Namensfeld 1. Bei Personen der Familienname (Nachname). Pflichtfeld. Kann Umlaute enthalten.

### geschaeftspartner.NAME2
Namensfeld 2. Bei Personen der Vorname, auch Doppelvornamen mit Bindestrich.

### geschaeftspartner.STRAS
Straße der Postanschrift ohne Hausnummer.

### geschaeftspartner.HSNR
Hausnummer der Postanschrift, ggf. mit Zusatz (z. B. 12a).

### geschaeftspartner.PSTLZ
Postleitzahl der Anschrift, fünfstellig. Pflichtfeld.

### geschaeftspartner.ORT01
Ort bzw. Wohnort der Postanschrift.

### geschaeftspartner.LAND1
Länderschlüssel der Anschrift nach ISO 3166 (DE).

### geschaeftspartner.ERDAT
Erfassungsdatum: Tag, an dem der Datensatz im Altsystem angelegt wurde. Technisches Feld, wird nicht migriert.

## Tabelle vertragskonten

Vertragskonto: Konto, über das Abschläge und Rechnungen eines Geschäftspartners laufen.

### vertragskonten.VK_NR
Vertragskontonummer, 9 Ziffern, beginnt mit 5. Primärschlüssel des Vertragskontos.

### vertragskonten.GP_NR
Verweis auf den Geschäftspartner (Kontoinhaber), dem das Vertragskonto gehört. Fremdschlüssel auf geschaeftspartner.GP_NR.

### vertragskonten.IBAN
Internationale Bankkontonummer für das SEPA-Lastschriftmandat des Kunden. Nur gefüllt, wenn der Kunde am Einzugsverfahren teilnimmt. Deutsche IBAN, 22 Stellen, Prüfsumme nach ISO 13616 (Modulo 97).

### vertragskonten.ZAHLWEG
Zahlungsweg des Kontos: E = SEPA-Lastschrift (Einzug), U = Überweisung durch den Kunden.

## Tabelle anlagen

Anlage = Versorgung einer Marktlokation in einer Sparte für ein Vertragskonto in einem Zeitraum (Lieferverhältnis).

### anlagen.ANLAGE
Anlagennummer, 7 Ziffern, beginnt mit 3. Eindeutige Nummer des Lieferverhältnisses im Altsystem.

### anlagen.MALO_ID
Marktlokations-ID (MaLo-ID) nach BDEW: 11 Ziffern, erste Ziffer 1–9, letzte Ziffer ist eine Prüfziffer. Identifiziert die Entnahmestelle im Markt dauerhaft, auch über Kunden- und Lieferantenwechsel hinweg.

### anlagen.VK_NR
Vertragskonto, über das die Versorgung abgerechnet wird. Fremdschlüssel auf vertragskonten.VK_NR.

### anlagen.SPARTE
Sparte (Energieart) der Versorgung: 01 = Strom, 02 = Gas.

### anlagen.LIEFBEG
Lieferbeginn: erster Tag der Belieferung dieser Marktlokation über dieses Vertragskonto (Einzug oder Lieferantenwechsel).

### anlagen.LIEFEND
Lieferende: letzter Tag der Belieferung. 31.12.9999 bedeutet unbefristet, der Vertrag läuft noch.

### anlagen.JVERBR
Jahresverbrauchsprognose in kWh pro Jahr (auch bei Gas in kWh). Grundlage für die Berechnung der Abschläge.

## Tabelle zaehler

Messgeräte (Zähler), die einer Anlage zugeordnet sind.

### zaehler.ZAEHL_NR
Zählernummer (Gerätenummer), 8 Ziffern, beginnt mit 7. Eindeutige Nummer des Messgeräts.

### zaehler.ANLAGE
Anlage, in der der Zähler eingebaut ist. Fremdschlüssel auf anlagen.ANLAGE.

### zaehler.OBIS
OBIS-Kennzahl der Messgröße. 1-0:1.8.0 = Strom, Wirkarbeit Bezug gesamt in kWh; 7-0:3.0.0 = Gas, Volumen in m³ (Betriebskubikmeter). Pflichtfeld.

### zaehler.EINBAU
Einbaudatum des Zählers.

## Tabelle ablesungen

Zählerstände (Ablesungen) je Zähler.

### ablesungen.ZAEHL_NR
Zähler, an dem abgelesen wurde. Fremdschlüssel auf zaehler.ZAEHL_NR.

### ablesungen.ABL_DAT
Ablesedatum: Tag, an dem der Zählerstand abgelesen wurde.

### ablesungen.ZSTAND
Abgelesener Zählerstand (Zählwerksstand) in der Einheit der OBIS-Kennzahl: kWh bei Strom, m³ bei Gas. Steigt über die Zeit an.

### ablesungen.ABL_GRUND
Ablesegrund: 01 = Turnusablesung (Jahresablesung), 02 = Einzug, 03 = Auszug.

## Tabelle abschlaege

Abschlagsplan: monatliche Vorauszahlungen je Vertragskonto.

### abschlaege.VK_NR
Vertragskonto, zu dem der Abschlag gehört. Fremdschlüssel auf vertragskonten.VK_NR.

### abschlaege.ABSCHL_BTR
Monatlicher Abschlagsbetrag in Euro brutto, Dezimalkomma (z. B. 128,00).

### abschlaege.FAELLIG
Fälligkeitsdatum des Abschlags (Tag, an dem die Zahlung fällig ist).
