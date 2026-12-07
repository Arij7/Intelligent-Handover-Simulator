import pytest

from app.services import reference_service
from tests.fakes import make_raw_analysis, ok_envelope

# ======================================================================
# Pipeline /api/analysis avec executeur matlab -batch simule
# ======================================================================


def test_analysis_response_matches_frontend_contract(client_fake):
    response = client_fake.post("/api/analysis", json={})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["source"] == "matlab"
    assert set(body) >= {"resolutionMeters", "pingPongSigma", "noiseSeed", "midpoint", "diffCurve", "configs", "engine"}
    assert body["midpoint"] == 500
    assert body["resolutionMeters"] == pytest.approx(2.0)
    assert [c["hysteresis"] for c in body["configs"]] == [0, 3, 5]
    assert len(body["diffCurve"]) == 501
    assert set(body["diffCurve"][0]) == {"position", "diff"}
    for config in body["configs"]:
        assert set(config["clean"]) == {"handoverCount", "events", "metrics"}  # pas de fuite de champs internes
        assert "pingPongCount" in config["noisy"]["metrics"]
    assert [c["clean"]["metrics"]["firstHandoverPosition"] for c in body["configs"]] == [502, 550, 582]
    assert [c["noisy"]["handoverCount"] for c in body["configs"]] == [25, 1, 1]


def test_analysis_forwards_only_provided_fields(client_fake, fake_runner):
    client_fake.post("/api/analysis", json={"ueSpeed": 20, "pingPongSigma": 1.5, "hysteresis": 3})
    name, payload = fake_runner.calls[-1]
    assert name == "api_analysis"
    assert payload == {"ueSpeed": 20.0, "pingPongSigma": 1.5, "hysteresis": 3.0}


@pytest.mark.parametrize("payload", [{"pingPongSigma": 0}, {"ueSpeed": -1}, {"noiseSeed": 1.5}])
def test_analysis_rejects_invalid_parameters(client_fake, payload):
    assert client_fake.post("/api/analysis", json=payload).status_code == 422


# ======================================================================
# /api/validate : logique de comparaison (executeur simule)
# ======================================================================


def _fake_matching_reference(settings, deviate: str | None = None):
    """Fabrique une reponse MATLAB simulee qui reprend les valeurs lues dans les CSV."""
    reference = reference_service.read_reference(settings)
    step = 2.0
    clean, noisy = {}, {}
    for ref in reference["handover"]:
        index = int(round(ref["position"] / step))
        if deviate == "position" and ref["hysteresis"] == 3:
            index += 1
        clean[int(ref["hysteresis"])] = [index]
    for ref in reference["pingPong"]:
        count = ref["handovers"] + (1 if deviate == "pingpong" and ref["hysteresis"] == 0 else 0)
        noisy[int(ref["hysteresis"])] = [10 * (i + 1) for i in range(count)]
    return make_raw_analysis(clean, noisy, step=step)


def _client_returning(settings, make_client, raw):
    from app.core.matlab_manager import MatlabManager
    from tests.fakes import FakeBatchRunner

    runner = FakeBatchRunner(settings, handlers={"api_analysis": lambda payload: ok_envelope(raw)})
    manager = MatlabManager(settings, runner=runner)
    manager.start()
    return make_client(manager)


def test_validate_passes_when_matlab_matches_reference_files(settings, make_client):
    client = _client_returning(settings, make_client, _fake_matching_reference(settings))
    body = client.get("/api/validate").json()
    assert body["passed"] is True
    assert len(body["checks"]) == 9  # 3 comptages + 3 positions + 3 ping-pong
    assert all(check["passed"] for check in body["checks"])


@pytest.mark.parametrize("deviation", ["position", "pingpong"])
def test_validate_fails_instead_of_adjusting_references(settings, make_client, deviation):
    client = _client_returning(settings, make_client, _fake_matching_reference(settings, deviate=deviation))
    body = client.get("/api/validate").json()
    assert body["passed"] is False
    failed = [c for c in body["checks"] if not c["passed"]]
    assert len(failed) == 1
    assert failed[0]["actual"] != failed[0]["expected"]


# ======================================================================
# Vrai MATLAB
# ======================================================================


@pytest.mark.matlab
def test_real_matlab_analysis_reproduces_validated_results(client_matlab):
    response = client_matlab.post("/api/analysis", json={})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["source"] == "matlab"
    assert [c["hysteresis"] for c in body["configs"]] == [0, 3, 5]
    assert [c["clean"]["handoverCount"] for c in body["configs"]] == [1, 1, 1]
    assert [c["clean"]["metrics"]["firstHandoverPosition"] for c in body["configs"]] == pytest.approx([502, 550, 582])
    assert [c["noisy"]["handoverCount"] for c in body["configs"]] == [25, 1, 1]
    assert body["pingPongSigma"] == 1.5 and body["noiseSeed"] == 42


@pytest.mark.matlab
def test_real_matlab_validate_endpoint_passes(client_matlab):
    body = client_matlab.get("/api/validate").json()
    failed = [c for c in body["checks"] if not c["passed"]]
    assert body["passed"] is True, failed
