# Tests for reading the catalogue PDF
from catalogue import listed_stations, read_chunks
from rules import KNOWN_CODES, station_exists


# The PDF has exactly the codes of the closed list, plus three general chunks
def test_catalogue_matches_closed_list() -> None:
    chunks = read_chunks()
    assert tuple(chunk.code for chunk in chunks if chunk.code) == KNOWN_CODES
    assert [chunk.title for chunk in chunks if chunk.code is None] == [
        "Fehlerkatalog Montage und Prüfung",
        "Aufbau der Codes",
        "Allgemeine Regel",
    ]


# Fields are joined, also when a value wraps onto the next line in the PDF
def test_code_entry_text() -> None:
    entry = next(chunk for chunk in read_chunks() if chunk.code == "M-204")
    assert entry.page == 2
    assert entry.title == "M-204 Durchmesser außerhalb der Toleranz"
    assert entry.text.startswith("Code: M-204\nBezeichnung: Durchmesser außerhalb der Toleranz\n")
    assert "Stationen: L3 S32, L3 S33" in entry.text
    assert "jeden Fall sofort an die Qualitätssicherung melden" in entry.text
    assert listed_stations(entry.text) == [32, 33]


# Every station named in the catalogue exists in the plant
def test_catalogue_stations_exist() -> None:
    for chunk in read_chunks():
        if chunk.code:
            assert listed_stations(chunk.text)
            assert all(station_exists(station) for station in listed_stations(chunk.text))
