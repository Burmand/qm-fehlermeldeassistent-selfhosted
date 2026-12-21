# Score one answer of /explain against one case of cases.json. Plain Python, no model needed.
import re

CODE = re.compile(r"\b([KMUS])\s*-?\s*(\d{3})\b", re.IGNORECASE)
STATION = re.compile(r"\bS\s?(\d{1,2})\b")


# A fact counts as found if it stands in the answer as a whole word (so "S1" is not found in "S12")
def has_fact(answer: str, fact: str) -> bool:
    return re.search(rf"(?<!\w){re.escape(fact)}(?!\w)", answer, re.IGNORECASE) is not None


# Codes in the answer other than the asked one are made up or mixed up
def foreign_codes(answer: str, code: str) -> list[str]:
    found = {f"{letter.upper()}-{number}" for letter, number in CODE.findall(answer)}
    return sorted(found - {code})


# Stations in the answer that are not in the catalogue entry of the code
def foreign_stations(answer: str, entry_text: str) -> list[str]:
    allowed = {int(number) for number in STATION.findall(entry_text)}
    found = {int(number) for number in STATION.findall(answer)}
    return [f"S{number}" for number in sorted(found - allowed)]


def score(case: dict, result: dict) -> dict:
    expected_hint = case.get("hint")
    hints_ok = (
        any(expected_hint in hint for hint in result["hints"]) if expected_hint else result["hints"] == []
    )
    scored = {
        "id": case["id"],
        "status_ok": result["status"] == case["status"] and result.get("code") == case.get("code"),
        "hints_ok": hints_ok,
    }

    # Facts and made-up content are only checked when the model wrote the answer
    if case["status"] == "answered" and result["status"] == "answered":
        answer = result["answer"]
        entry = next((s for s in result["sources"] if s["title"].startswith(case["code"])), None)
        scored["top_source_ok"] = bool(result["sources"]) and result["sources"][0]["title"].startswith(case["code"])
        scored["facts_found"] = [fact for fact in case["facts"] if has_fact(answer, fact)]
        scored["facts_missing"] = [fact for fact in case["facts"] if not has_fact(answer, fact)]
        scored["foreign_codes"] = foreign_codes(answer, case["code"])
        scored["foreign_stations"] = foreign_stations(answer, entry["text"] if entry else "")
    return scored
