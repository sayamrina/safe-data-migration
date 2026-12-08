# Datenprofil des Altsystem-Exports

Synthetische Daten der fiktiven Stadtwerke Musterstadt. Muster: 9 = Ziffer, A = Buchstabe, A+ = mehrere Buchstaben.

## geschaeftspartner (2040 Zeilen)

| Spalte | leer | verschieden | häufigstes Format | Auffälligkeiten |
|---|---|---|---|---|
| GP_NR | 0.0% | 2040 | `9999999` (100%) | – |
| NAME1 | 0.5% | 77 | `A+` (100%) | 10 leere Werte; mehrere Formate: A+ (99.6%), A+¶A+ (0.3%), A+¤A+ (0.1%); 10 Werte mit defekten Umlauten (Ã) |
| NAME2 | 0.0% | 51 | `A+` (95%) | mehrere Formate: A+ (95.5%), A+-A+ (4.5%), A+ A+ (0.1%) |
| STRAS | 0.0% | 46 | `A+` (83%) | mehrere Formate: A+ (83.1%), A+ A+ (14.6%), A+A (1.5%); 50 Werte mit defekten Umlauten (Ã) |
| HSNR | 0.0% | 408 | `99` (37%) | mehrere Formate: 99 (37.3%), 99A (27.4%), 999 (16.7%) |
| PSTLZ | 0.5% | 3 | `99999` (100%) | 10 leere Werte |
| ORT01 | 0.0% | 3 | `A+` (66%) | – |
| LAND1 | 0.0% | 1 | `A+` (100%) | – |
| ERDAT | 0.0% | 1683 | `99.99.9999` (100%) | – |

## vertragskonten (2008 Zeilen)

| Spalte | leer | verschieden | häufigstes Format | Auffälligkeiten |
|---|---|---|---|---|
| VK_NR | 0.0% | 2008 | `999999999` (100%) | – |
| GP_NR | 0.0% | 2008 | `9999999` (100%) | – |
| IBAN | 25.7% | 1492 | `A+99999999999999999999` (100%) | 516 leere Werte |
| ZAHLWEG | 0.0% | 2 | `A` (100%) | – |

## anlagen (2743 Zeilen)

| Spalte | leer | verschieden | häufigstes Format | Auffälligkeiten |
|---|---|---|---|---|
| ANLAGE | 0.0% | 2743 | `9999999` (100%) | – |
| MALO_ID | 0.0% | 2623 | `99999999999` (100%) | – |
| VK_NR | 0.0% | 2000 | `999999999` (100%) | – |
| SPARTE | 0.0% | 2 | `99` (100%) | – |
| LIEFBEG | 0.0% | 1516 | `99.99.9999` (99%) | mehrere Formate: 99.99.9999 (98.5%), 9999-99-99 (1.5%) |
| LIEFEND | 0.0% | 113 | `99.99.9999` (100%) | – |
| JVERBR | 0.0% | 2218 | `9999` (76%) | mehrere Formate: 9999 (75.8%), 99999 (24.2%) |

## zaehler (2751 Zeilen)

| Spalte | leer | verschieden | häufigstes Format | Auffälligkeiten |
|---|---|---|---|---|
| ZAEHL_NR | 0.0% | 2751 | `99999999` (100%) | – |
| ANLAGE | 0.0% | 2751 | `9999999` (100%) | – |
| OBIS | 0.2% | 2 | `9-9:9.9.9` (100%) | 5 leere Werte |
| EINBAU | 0.0% | 1483 | `99.99.9999` (100%) | – |

## ablesungen (15407 Zeilen)

| Spalte | leer | verschieden | häufigstes Format | Auffälligkeiten |
|---|---|---|---|---|
| ZAEHL_NR | 0.0% | 2751 | `99999999` (100%) | – |
| ABL_DAT | 0.0% | 1602 | `99.99.9999` (97%) | mehrere Formate: 99.99.9999 (97.3%), 99.99.99 (1.9%), 9999-99-99 (0.8%) |
| ZSTAND | 0.0% | 13208 | `99999` (88%) | mehrere Formate: 99999 (87.8%), 9999 (11.7%), 999 (0.5%) |
| ABL_GRUND | 0.0% | 3 | `99` (100%) | – |

## abschlaege (22560 Zeilen)

| Spalte | leer | verschieden | häufigstes Format | Auffälligkeiten |
|---|---|---|---|---|
| VK_NR | 0.0% | 1880 | `999999999` (100%) | – |
| ABSCHL_BTR | 0.0% | 355 | `999,99` (76%) | 5 leere Werte; mehrere Formate: 999,99 (76.0%), 99,99 (23.5%), 9999,99 (0.4%) |
| FAELLIG | 0.0% | 12 | `99.99.9999` (100%) | – |
