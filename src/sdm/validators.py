"""Format checks for German energy and payment identifiers."""


def malo_check_digit(first10: str) -> int:
    """Check digit of a Marktlokations-ID (MaLo-ID).

    Source: BDEW-Anwendungshilfe "Identifikatoren in der Marktkommunikation", Version 1.2,
    chapter 3.3 and 8.1 ("Lok- und Waggon-Kennzeichnungsverfahren"):
      a) sum of the digits in odd positions
      b) sum of the digits in even positions, multiplied by 2
      c) a + b
      d) difference of c to the next multiple of 10 (10 becomes 0)
    Worked example in the document: 4137355924 -> check digit 1 (MaLo-ID 41373559241).
    https://bdew.de/media/documents/AWH_Identifikatoren-in-der-Marktkommunikation_Version.1.2.pdf
    """
    odd = sum(int(d) for d in first10[0::2])
    even = sum(int(d) for d in first10[1::2]) * 2
    return (10 - (odd + even) % 10) % 10


def malo_valid(malo: str) -> bool:
    """11 digits, first digit 1-9 (Vergabestelle), last digit = check digit."""
    return (len(malo) == 11 and malo.isdigit() and malo[0] != "0"
            and malo_check_digit(malo[:10]) == int(malo[10]))


def iban_check_digits(country: str, bban: str) -> str:
    """ISO 13616 check digits: move country + '00' to the end, letters -> numbers, 98 - (n mod 97)."""
    n = int("".join(str(int(c, 36)) for c in bban + country + "00"))
    return f"{98 - n % 97:02d}"


def iban_valid(iban: str) -> bool:
    """German IBAN: DE + 2 check digits + 18 digits, mod 97 == 1."""
    iban = iban.replace(" ", "").upper()
    if len(iban) != 22 or not iban.startswith("DE") or not iban[2:].isdigit():
        return False
    rearranged = iban[4:] + iban[:4]
    return int("".join(str(int(c, 36)) for c in rearranged)) % 97 == 1
