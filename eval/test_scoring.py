# Tests for the scoring of the evaluation, with hand-written answers instead of a model
import json
from pathlib import Path

from scoring import foreign_codes, foreign_stations, has_fact, score

ENTRY = "M-204 Durchmesser außerhalb der Toleranz\nStationen: L3 S32, L3 S33\nEskalation: an die Qualitätssicherung"


def test_fact_must_be_a_whole_word() -> None:
    assert has_fact("Stationen L0 S1 und S2", "S1")
    assert not has_fact("Station S12", "S1")
    assert has_fact("sofort an die qualitätssicherung", "Qualitätssicherung")


def test_foreign_codes() -> None:
    assert foreign_codes("M-204 ist wie M 203 und k101", "M-204") == ["K-101", "M-203"]
    assert foreign_codes("Nur M204 hier", "M-204") == []


def test_foreign_stations() -> None:
    assert foreign_stations("Stationen L3 S32 und S33", ENTRY) == []
    assert foreign_stations("M-204 an S42 und S 5", ENTRY) == ["S5", "S42"]


def test_score_answer() -> None:
    case = {"id": "x", "status": "answered", "code": "M-204", "facts": ["Durchmesser", "S32", "Einstellmeister"]}
    result = {
        "status": "answered",
        "code": "M-204",
        "answer": "M-204 Durchmesser zu groß, Stationen S32 und S42.",
        "hints": [],
        "sources": [{"title": "M-204 Durchmesser außerhalb der Toleranz", "text": ENTRY}],
    }

    scored = score(case, result)

    assert scored["status_ok"] and scored["hints_ok"] and scored["top_source_ok"]
    assert scored["facts_missing"] == ["Einstellmeister"]
    assert scored["foreign_stations"] == ["S42"]


def test_score_expected_hint() -> None:
    case = {"id": "x", "status": "unknown_code", "code": "U-303", "hint": "Station 42 gibt es im Werk nicht."}
    result = {"status": "unknown_code", "code": "U-303", "answer": "...", "hints": [], "sources": []}

    assert score(case, result)["hints_ok"] is False


# Every case has a unique ID and the fields the scoring needs
def test_cases_file() -> None:
    cases = json.loads((Path(__file__).parent / "cases.json").read_text(encoding="utf-8"))
    assert len({case["id"] for case in cases}) == len(cases)
    for case in cases:
        assert case["question"] and case["status"] in ("answered", "no_code", "unknown_code", "not_found")
        if case["status"] == "answered":
            assert case["code"] and case["facts"]
