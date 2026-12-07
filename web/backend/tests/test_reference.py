import dataclasses

import pytest

from app.core.errors import ReferenceFileError, ReferenceNotFoundError
from app.services import reference_service as svc


def test_hysteresis_is_parsed_from_scenario_names():
    assert svc.hysteresis_from_scenario("Sans hysteresis") == 0
    assert svc.hysteresis_from_scenario("H = 3 dB") == 3
    assert svc.hysteresis_from_scenario("H = 5 dB") == 5
    assert svc.hysteresis_from_scenario("h=2,5 dB") == 2.5
    with pytest.raises(ReferenceFileError):
        svc.hysteresis_from_scenario("Inconnu")


def test_reads_existing_historical_csv_files_without_modifying_them(settings):
    before = {p.name: p.read_bytes() for p in settings.results_dir.glob("*.csv")}
    reference = svc.read_reference(settings)
    assert reference["source"] == "matlab-results-csv"
    assert reference["handover"] == [
        {"hysteresis": 0.0, "handovers": 1, "position": 502.0},
        {"hysteresis": 3.0, "handovers": 1, "position": 550.0},
        {"hysteresis": 5.0, "handovers": 1, "position": 582.0},
    ]
    assert reference["pingPong"] == [
        {"hysteresis": 0.0, "handovers": 25},
        {"hysteresis": 3.0, "handovers": 1},
        {"hysteresis": 5.0, "handovers": 1},
    ]
    names = {p["parameter"] for p in reference["parameters"]}
    assert {"Position BS1", "Vitesse UE", "Frequence"} <= names
    after = {p.name: p.read_bytes() for p in settings.results_dir.glob("*.csv")}
    assert before == after


def test_missing_csv_raises_not_found(settings, tmp_path):
    empty = dataclasses.replace(settings, project_dir=tmp_path)
    with pytest.raises(ReferenceNotFoundError):
        svc.read_reference(empty)


def test_malformed_csv_raises_explicit_error(settings, tmp_path):
    (tmp_path / "results").mkdir()
    (tmp_path / "results" / svc.HANDOVER_CSV).write_text(
        "Scenario,Nombre_Handovers,Position_Handover_m\nH = 3 dB,un,550\n", encoding="utf-8"
    )
    broken = dataclasses.replace(settings, project_dir=tmp_path)
    with pytest.raises(ReferenceFileError):
        svc.read_handover_reference(broken.results_dir)


def test_csv_with_utf8_bom_is_supported(settings, tmp_path):
    (tmp_path / "results").mkdir()
    (tmp_path / "results" / svc.PINGPONG_CSV).write_bytes(
        "Scenario,Nombre_Handovers\nSans hysteresis,25\n".encode("utf-8-sig")
    )
    rows = svc.read_pingpong_reference(tmp_path / "results")
    assert rows == [{"hysteresis": 0.0, "handovers": 25}]


def test_reference_endpoint_works_without_matlab(client_unavailable):
    response = client_unavailable.get("/api/reference")
    assert response.status_code == 200
    body = response.json()
    assert [h["position"] for h in body["handover"]] == [502, 550, 582]
    assert [p["handovers"] for p in body["pingPong"]] == [25, 1, 1]


def test_reference_endpoint_returns_404_when_csv_missing(settings, tmp_path, make_client):
    from app.core.matlab_manager import MatlabManager
    from tests.fakes import FakeBatchRunner

    empty = dataclasses.replace(settings, project_dir=tmp_path)
    from fastapi.testclient import TestClient

    from app.main import create_app

    client = TestClient(create_app(settings=empty, manager=MatlabManager(empty, runner=FakeBatchRunner(empty))))
    response = client.get("/api/reference")
    assert response.status_code == 404
    assert response.json()["code"] == "reference_not_found"
