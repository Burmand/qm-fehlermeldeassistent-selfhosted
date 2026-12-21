# Tests for the fixed rules from v1: code check and station check
import pytest

from rules import (
    KNOWN_CODES,
    find_code,
    find_defect_type,
    find_line,
    find_quantity,
    find_station,
    is_known_code,
    line_of_station,
    station_exists,
    station_id,
    station_on_line,
)


# Codes in other spellings are written the same way as in v1
@pytest.mark.parametrize(
    "text, code",
    [
        ("Was bedeutet Fehlercode M-204?", "M-204"),
        ("Was muss ich bei k102 tun?", "K-102"),
        ("Code u 301 an Station 24", "U-301"),
        ("Fehler M - 205 auf Linie 2", "M-205"),
    ],
)
def test_find_code(text: str, code: str) -> None:
    assert find_code(text) == code


# Text without a code, and station numbers are not mistaken for codes
@pytest.mark.parametrize("text", ["Was bedeutet der Code auf dem Prüfprotokoll?", "Linie 3, Station 42, 5 Teile"])
def test_find_code_without_code(text: str) -> None:
    assert find_code(text) is None


# Only the 11 catalogue codes pass the closed list
def test_known_codes() -> None:
    assert len(KNOWN_CODES) == 11
    assert all(is_known_code(code) for code in KNOWN_CODES)
    assert not is_known_code("U-303")
    assert not is_known_code("S-101")


@pytest.mark.parametrize(
    "text, station",
    [
        ("an Station 42", 42), ("station S32", 32), ("Station s 0", 0), ("Linie 3, 5 Teile", None),
        ("an Station drei", 3), ("Station sechs", 6), ("Station null", 0),
    ],
)
def test_find_station(text: str, station: int | None) -> None:
    assert find_station(text) == station


# S42, S46 and everything above S51 do not exist
@pytest.mark.parametrize("station, exists", [(0, True), (23, True), (24, True), (51, True), (42, False), (46, False), (52, False)])
def test_station_exists(station: int, exists: bool) -> None:
    assert station_exists(station) == exists


# The borders of every line
@pytest.mark.parametrize(
    "line, station, valid",
    [
        (0, 0, True), (0, 23, True), (0, 24, False),
        (1, 24, True), (1, 25, True), (1, 26, False),
        (2, 26, True), (2, 28, True), (2, 29, False),
        (3, 29, True), (3, 42, False), (3, 46, False), (3, 51, True), (3, 52, False),
        (4, 1, False),
    ],
)
def test_station_on_line(line: int, station: int, valid: bool) -> None:
    assert station_on_line(line, station) == valid


def test_station_id() -> None:
    assert station_id(3, 32) == "L3_S32"


# Lines as digits, with L, or as a word
@pytest.mark.parametrize(
    "text, line",
    [("Auf Linie 3 an Station 32", 3), ("linie L1", 1), ("Linie drei", 3), ("Linie null", 0), ("Station 32", None)],
)
def test_find_line(text: str, line: int | None) -> None:
    assert find_line(text) == line


# Number of parts as digits or words, singular and plural
@pytest.mark.parametrize(
    "text, quantity",
    [
        ("sind 2 Teile undicht", 2), ("zwei Teile", 2), ("ein Teil ist verkratzt", 1),
        ("5 Stück", 5), ("bei 12 Teilen", 12), ("Station 32", None),
    ],
)
def test_find_quantity(text: str, quantity: int | None) -> None:
    assert find_quantity(text) == quantity


# The synonyms of v1, and "Maßnahme" is not a Maßabweichung
@pytest.mark.parametrize(
    "text, defect_type",
    [
        ("2 Teile sind undicht", "Undichtigkeit"), ("das Teil leckt", "Undichtigkeit"),
        ("Gehäuse ist nicht dicht", "Undichtigkeit"), ("Oberseite verkratzt", "Kratzer"),
        ("Riefen an der Dichtfläche", "Kratzer"), ("Bohrung zu groß", "Maßabweichung"),
        ("außerhalb der Toleranz", "Maßabweichung"), ("Maßabweichung an Station 26", "Maßabweichung"),
        ("etwas anderes", "Sonstiges"), ("erste Maßnahme gemacht", None),
    ],
)
def test_find_defect_type(text: str, defect_type: str | None) -> None:
    assert find_defect_type(text) == defect_type


@pytest.mark.parametrize("station, line", [(0, 0), (23, 0), (24, 1), (27, 2), (32, 3), (42, None), (60, None)])
def test_line_of_station(station: int, line: int | None) -> None:
    assert line_of_station(station) == line
