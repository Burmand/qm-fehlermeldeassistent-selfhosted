# Tests for checking, saving and listing defect reports (needs the database)
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from database import engine
from main import app
from models import Report

client = TestClient(app)

VALID_REPORT = {
    "line": 3,
    "station": 32,
    "defect_type": "Kratzer",
    "quantity": 5,
    "description": "Kratzer auf der Oberseite",
}


def count_reports() -> int:
    with Session(engine) as session:
        return session.scalar(select(func.count()).select_from(Report))


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


# The page builds the station map and the code list from this
def test_plant() -> None:
    data = client.get("/plant").json()
    stations = {line["line"]: line["stations"] for line in data["lines"]}

    assert list(stations) == [0, 1, 2, 3]
    assert sum(len(numbers) for numbers in stations.values()) == 50
    assert 42 not in stations[3] and 46 not in stations[3]
    assert len(data["codes"]) == 11


# A valid report gets a summary and the station ID, nothing is saved yet
def test_check_valid_report() -> None:
    before = count_reports()
    response = client.post("/reports/check", json=VALID_REPORT)

    assert response.status_code == 200
    assert response.json()["station_id"] == "L3_S32"
    assert "5 Teile" in response.json()["summary"]
    assert count_reports() == before

    response = client.post("/reports/check", json={**VALID_REPORT, "quantity": 1})
    assert "1 Teil." in response.json()["summary"]


# S42 does not exist on line 3 (test 7 of the v1 protocol)
def test_check_rejects_station_not_on_line() -> None:
    response = client.post("/reports/check", json={**VALID_REPORT, "station": 42})

    assert response.status_code == 422
    assert response.json()["detail"] == "Station 42 gibt es auf Linie 3 nicht. Gültig sind S29 bis S51 ohne S42 und S46."


# Values outside the fixed lists are rejected by the schema
def test_check_rejects_values_outside_lists() -> None:
    assert client.post("/reports/check", json={**VALID_REPORT, "defect_type": "Rost"}).status_code == 422
    assert client.post("/reports/check", json={**VALID_REPORT, "line": 4}).status_code == 422
    assert client.post("/reports/check", json={**VALID_REPORT, "quantity": 0}).status_code == 422
    assert client.post("/reports/check", json={**VALID_REPORT, "quantity": 1001}).status_code == 422


# A confirmed report is saved in PostgreSQL and shows up in the list
def test_create_and_list_report() -> None:
    response = client.post("/reports", json={**VALID_REPORT, "line": 0, "station": 0, "quantity": 2})
    assert response.status_code == 201
    saved = response.json()
    assert saved["station_id"] == "L0_S0"

    listed = client.get("/reports").json()
    assert saved["id"] in [report["id"] for report in listed]

    with Session(engine) as session:
        session.delete(session.get(Report, saved["id"]))
        session.commit()


# The save endpoint checks the station again, even without the check step
def test_create_rejects_wrong_station() -> None:
    before = count_reports()
    response = client.post("/reports", json={**VALID_REPORT, "line": 1, "station": 30})

    assert response.status_code == 422
    assert count_reports() == before
