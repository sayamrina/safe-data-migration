from sdm.validators import iban_check_digits, iban_valid, malo_check_digit, malo_valid


def test_malo_example_from_bdew_document():
    # worked example in the BDEW-Anwendungshilfe, chapter 8.1
    assert malo_check_digit("4137355924") == 1
    assert malo_valid("41373559241")


def test_malo_rejects_wrong_digit_length_and_leading_zero():
    assert not malo_valid("41373559242")
    assert not malo_valid("4137355924")
    assert not malo_valid("01373559241")
    assert not malo_valid("4137355924A")


def test_malo_check_digit_ten_becomes_zero():
    # sum is a multiple of 10 -> check digit 0
    first10 = next(f"{n:010d}" for n in range(4000000000, 4000001000) if malo_check_digit(f"{n:010d}") == 0)
    assert malo_valid(first10 + "0")


def test_iban_known_valid_and_swapped_digits():
    assert iban_valid("DE89370400440532013000")
    assert iban_valid("DE89 3704 0044 0532 0130 00")
    assert not iban_valid("DE89370400440532031000")
    assert not iban_valid("DE8937040044053201300")
    assert not iban_valid("AT611904300234573201")


def test_iban_check_digits_roundtrip():
    bban = "370400440532013000"
    assert iban_check_digits("DE", bban) == "89"
