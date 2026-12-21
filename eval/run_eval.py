# Send every case of cases.json to /explain of a running stack and write a report.
# Usage: python eval/run_eval.py [--base-url http://localhost:8000] [--label before]
import argparse
import json
import statistics
import time
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

from scoring import score

HERE = Path(__file__).parent


def post(base_url: str, path: str, body: dict) -> dict:
    request = urllib.request.Request(
        base_url + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=600) as response:
        return json.loads(response.read())


def get(base_url: str, path: str) -> dict:
    with urllib.request.urlopen(base_url + path, timeout=30) as response:
        return json.loads(response.read())


# Sum up all cases into the numbers of the report
def summarize(rows: list[dict]) -> dict:
    answered = [row for row in rows if "facts_found" in row]
    facts_total = sum(len(row["facts_found"]) + len(row["facts_missing"]) for row in answered)
    model_seconds = [row["seconds"] for row in answered]
    return {
        "cases": len(rows),
        "status_ok": sum(row["status_ok"] for row in rows),
        "hints_ok": sum(row["hints_ok"] for row in rows),
        "answered": len(answered),
        "top_source_ok": sum(row["top_source_ok"] for row in answered),
        "fact_recall": round(sum(len(row["facts_found"]) for row in answered) / facts_total, 3) if facts_total else None,
        "answers_with_foreign_codes": sum(bool(row["foreign_codes"]) for row in answered),
        "answers_with_foreign_stations": sum(bool(row["foreign_stations"]) for row in answered),
        "median_seconds": round(statistics.median(model_seconds), 1) if model_seconds else None,
        "max_seconds": round(max(model_seconds), 1) if model_seconds else None,
    }


def write_report(path: Path, health: dict, summary: dict, rows: list[dict], label: str) -> None:
    lines = [
        f"# Evaluation: {health['chat_model']}" + (f" ({label})" if label else ""),
        "",
        (
            f"Date {date.today():%d.%m.%Y}, chat model `{health['chat_model']}` ({health['llm_provider']}), "
            f"embedding model `{health['embed_model']}`."
        ),
        "",
        "| Measure | Result |",
        "|---|---|",
        f"| right status and code | {summary['status_ok']} of {summary['cases']} |",
        f"| right station hints | {summary['hints_ok']} of {summary['cases']} |",
        f"| entry of the code found first | {summary['top_source_ok']} of {summary['answered']} |",
        f"| catalogue facts in the answers | {summary['fact_recall']:.0%} |",
        f"| answers with a code that was not asked | {summary['answers_with_foreign_codes']} of {summary['answered']} |",
        f"| answers with a station not in the entry | {summary['answers_with_foreign_stations']} of {summary['answered']} |",
        f"| time per model answer, median and max | {summary['median_seconds']} s, {summary['max_seconds']} s |",
        "",
        "| Case | Status | Hint | Missing facts | Made up | Time |",
        "|---|---|---|---|---|---|",
    ]
    for row in rows:
        made_up = ", ".join(row.get("foreign_codes", []) + row.get("foreign_stations", []))
        lines.append(
            f"| {row['id']} | {'ok' if row['status_ok'] else 'wrong'} | {'ok' if row['hints_ok'] else 'wrong'} "
            f"| {', '.join(row.get('facts_missing', []))} | {made_up} | {row['seconds']} s |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://localhost:8000")
    # The label goes into the file name, so runs before and after a change are both kept
    parser.add_argument("--label", default="")
    args = parser.parse_args()

    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
    health = get(args.base_url, "/health")
    print(f"{len(cases)} cases against {health['chat_model']}")

    rows = []
    for case in cases:
        start = time.perf_counter()
        try:
            result = post(args.base_url, "/explain", {"question": case["question"]})
        except urllib.error.HTTPError as error:
            # For example 503 when the model times out. The case counts as failed, the run goes on.
            result = {"status": f"error {error.code}", "answer": "", "hints": [], "sources": []}
        row = score(case, result)
        row["seconds"] = round(time.perf_counter() - start, 1)
        row["answer"] = result["answer"]
        rows.append(row)
        print(f"{case['id']}: {row['seconds']} s, missing {row.get('facts_missing', [])}")

    summary = summarize(rows)
    name = health["chat_model"].replace(":", "-").replace("/", "-") + (f"_{args.label}" if args.label else "")
    results = HERE / "results"
    results.mkdir(exist_ok=True)
    write_report(results / f"{name}.md", health, summary, rows, args.label)
    (results / f"{name}.json").write_text(
        json.dumps({"health": health, "summary": summary, "cases": rows}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
