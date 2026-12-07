import dataclasses
import threading
import time

import pytest

from app.core.errors import InconsistentResultError, MatlabBusyError, MatlabUnavailableError
from app.core.matlab_manager import MatlabManager
from app.services.simulation_service import as_list, build_run, compute_metrics, reconstruct_events
from tests.fakes import FakeBatchRunner, error_envelope, make_raw_run, ok_envelope

# ======================================================================
# Post-traitement des sorties MATLAB (fonctions pures)
# ======================================================================


def test_as_list_normalizes_matlab_scalars():
    assert as_list(None) == []
    assert as_list(502.0) == [502.0]
    assert as_list([1, 2]) == [1, 2]


def test_reconstruct_events_from_serving_cell_vector():
    serving = [1, 1, 2, 2, 1, 1]
    time_ = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5]
    position = [0.0, 2.0, 4.0, 6.0, 8.0, 10.0]
    rss1 = [-10.0, -11, -12, -13, -14, -15]
    rss2 = [-20.0, -19, -18, -17, -16, -15]
    events = reconstruct_events(time_, position, rss1, rss2, serving, hysteresis=3.0)
    assert [(e["from"], e["to"], e["position"], e["time"]) for e in events] == [
        (1, 2, 4.0, 0.2),
        (2, 1, 8.0, 0.4),
    ]
    assert [e["index"] for e in events] == [1, 2]
    assert events[0]["rss1"] == -12 and events[0]["rss2"] == -18
    assert all(e["hysteresis"] == 3.0 for e in events)


def test_metrics_follow_demo_definitions():
    events = [
        {"position": 4.0, "from": 1, "to": 2},
        {"position": 8.0, "from": 2, "to": 1},
    ]
    metrics = compute_metrics(events, [-10.0, -20.0], [-30.0, -40.0], [1, 2], midpoint=0.0)
    assert metrics["handoverCount"] == 2
    assert metrics["positions"] == [4.0, 8.0]
    assert metrics["firstHandoverPosition"] == 4.0
    assert metrics["handoverDelay"] == 4.0
    assert metrics["pingPongCount"] == 1
    assert metrics["meanServingRss"] == pytest.approx((-10.0 + -40.0) / 2)
    assert metrics["minServingRss"] == -40.0


def test_build_run_accepts_single_handover_emitted_as_scalar_by_matlab():
    raw = make_raw_run([251])
    assert not isinstance(raw["handoverPositions"], list)  # comme jsonencode
    run = build_run(raw)
    assert run["handoverCount"] == 1
    assert run["events"][0]["position"] == 502.0
    assert len(run["samples"]) == 501
    assert run["samples"][0]["serving"] == 1
    assert run["metrics"]["firstHandoverPosition"] == 502.0
    assert run["metrics"]["handoverDelay"] == pytest.approx(2.0)


def test_build_run_without_handover():
    raw = make_raw_run([])
    assert raw["handoverPositions"] == []
    run = build_run(raw)
    assert run["events"] == []
    assert run["metrics"]["firstHandoverPosition"] is None
    assert run["metrics"]["handoverDelay"] is None


def test_build_run_detects_count_mismatch():
    raw = make_raw_run([251])
    raw["handoverCount"] = 2
    with pytest.raises(InconsistentResultError):
        build_run(raw)


def test_build_run_detects_position_mismatch():
    raw = make_raw_run([251])
    raw["handoverPositions"] = 540.0
    with pytest.raises(InconsistentResultError):
        build_run(raw)


def test_build_run_detects_length_mismatch_and_bad_cells():
    raw = make_raw_run([251])
    raw["rss2"] = raw["rss2"][:-1]
    with pytest.raises(InconsistentResultError):
        build_run(raw)
    raw = make_raw_run([251])
    raw["servingCell"][10] = 3.0
    with pytest.raises(InconsistentResultError):
        build_run(raw)


# ======================================================================
# Gestionnaire MATLAB (executeur de matlab -batch simule)
# ======================================================================


def test_forwards_only_provided_fields_to_matlab(client_fake, fake_runner):
    response = client_fake.post(
        "/api/simulations/run",
        json={"hysteresis": 3, "ueSpeed": 20, "speedFactor": 5, "unknownField": "ignored"},
    )
    assert response.status_code == 200
    name, payload = fake_runner.calls[-1]
    assert name == "api_run_simulation"
    assert payload == {"hysteresis": 3.0, "ueSpeed": 20.0}


def test_empty_body_uses_matlab_defaults(client_fake, fake_runner):
    assert client_fake.post("/api/simulations/run", json={}).status_code == 200
    assert fake_runner.calls[-1][1] == {}
    assert client_fake.post("/api/simulations/run").status_code == 200
    assert fake_runner.calls[-1][1] == {}


def test_response_contract_for_frontend(client_fake):
    body = client_fake.post("/api/simulations/run", json={"hysteresis": 0}).json()
    assert body["source"] == "matlab"
    assert body["engine"]["matlabVersion"] == "99.9.0.0 (RFAKE)"
    assert body["handoverCount"] == 1
    assert len(body["samples"]) == 501
    sample = body["samples"][0]
    assert set(sample) == {"time", "position", "rss1", "rss2", "distance1", "distance2", "serving"}
    event = body["events"][0]
    assert set(event) == {"id", "index", "time", "position", "from", "to", "rss1", "rss2", "hysteresis"}
    assert (event["from"], event["to"]) == (1, 2)
    assert set(body["metrics"]) == {
        "handoverCount", "positions", "firstHandoverPosition", "handoverDelay",
        "pingPongCount", "meanServingRss", "minServingRss",
    }


@pytest.mark.parametrize(
    "payload",
    [
        {"ueSpeed": 0},
        {"ueSpeed": -5},
        {"hysteresis": -1},
        {"hysteresis": "abc"},
        {"startPosition": 500, "endPosition": 100},
        {"bs1Position": 10, "bs2Position": 10},
        {"noiseSeed": -1},
        {"txPower": 1e9},
    ],
)
def test_invalid_parameters_are_rejected_with_422(client_fake, fake_runner, payload):
    response = client_fake.post("/api/simulations/run", json=payload)
    assert response.status_code == 422
    assert fake_runner.calls == []  # MATLAB n'est jamais appele


def test_matlab_rejection_of_parameters_returns_422(settings):
    runner = FakeBatchRunner(
        settings,
        handlers={"api_run_simulation": lambda p: error_envelope("IHS:invalidParams", "timeStep trop petit")},
    )
    manager = MatlabManager(settings, runner=runner)
    from fastapi.testclient import TestClient

    from app.main import create_app

    client = TestClient(create_app(settings=settings, manager=manager))
    response = client.post("/api/simulations/run", json={})
    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "invalid_parameters"
    assert body["matlabIdentifier"] == "IHS:invalidParams"
    assert "timeStep" in body["detail"]


def test_other_matlab_errors_return_500(settings):
    runner = FakeBatchRunner(
        settings,
        handlers={"api_run_simulation": lambda p: error_envelope("MATLAB:undefinedFunction", "Fonction indefinie")},
    )
    manager = MatlabManager(settings, runner=runner)
    from fastapi.testclient import TestClient

    from app.main import create_app

    response = TestClient(create_app(settings=settings, manager=manager)).post("/api/simulations/run", json={})
    assert response.status_code == 500
    assert response.json()["code"] == "matlab_error"


def test_inconsistent_matlab_output_returns_500_not_silent_data(settings):
    def handler(payload):
        raw = make_raw_run([251])
        raw["handoverCount"] = 7
        return ok_envelope(raw)

    runner = FakeBatchRunner(settings, handlers={"api_run_simulation": handler})
    manager = MatlabManager(settings, runner=runner)
    from fastapi.testclient import TestClient

    from app.main import create_app

    response = TestClient(create_app(settings=settings, manager=manager)).post("/api/simulations/run", json={})
    assert response.status_code == 500
    assert response.json()["code"] == "inconsistent_matlab_result"


def test_launch_failure_returns_503_then_recovers_without_silent_fallback(settings):
    state = {"calls": 0}

    def handler(payload):
        state["calls"] += 1
        if state["calls"] == 1:
            raise OSError("lancement de MATLAB refuse")  # ex. strategie de securite Windows
        return ok_envelope(make_raw_run([251]))

    runner = FakeBatchRunner(settings, handlers={"api_run_simulation": handler})
    manager = MatlabManager(settings, runner=runner)
    from fastapi.testclient import TestClient

    from app.main import create_app

    client = TestClient(create_app(settings=settings, manager=manager))
    first = client.post("/api/simulations/run", json={})
    assert first.status_code == 503
    assert first.json()["code"] == "matlab_unavailable"
    assert "strategie de securite" in first.json()["hint"]
    assert manager.state == "unavailable"
    second = client.post("/api/simulations/run", json={})
    assert second.status_code == 200
    assert runner.probe_count == 2  # MATLAB est reverifie avant de reessayer, rien n'est simule en Python


def test_calls_are_serialized_by_the_lock(settings):
    active = {"now": 0, "max": 0}
    guard = threading.Lock()

    def handler(payload):
        with guard:
            active["now"] += 1
            active["max"] = max(active["max"], active["now"])
        time.sleep(0.03)
        with guard:
            active["now"] -= 1
        return ok_envelope(make_raw_run([251]))

    runner = FakeBatchRunner(settings, handlers={"api_run_simulation": handler})
    manager = MatlabManager(settings, runner=runner)
    manager.start()
    threads = [
        threading.Thread(target=manager.call_json, args=("api_run_simulation", {}))
        for _ in range(6)
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert active["max"] == 1


def test_busy_engine_returns_explicit_503(settings):
    fast = dataclasses.replace(settings, matlab_lock_timeout=0.05)
    runner = FakeBatchRunner(fast, handlers={"api_run_simulation": lambda p: ok_envelope(make_raw_run([251]))})
    manager = MatlabManager(fast, runner=runner)
    manager.start()
    manager._engine_lock.acquire()  # simule un calcul en cours
    try:
        with pytest.raises(MatlabBusyError):
            manager.call_json("api_run_simulation", {})
        assert manager.status()["busy"] is True
    finally:
        manager._engine_lock.release()


def test_start_in_progress_is_reported_immediately(settings):
    manager = MatlabManager(settings, runner=FakeBatchRunner(settings))
    manager._set_state("starting")
    with pytest.raises(MatlabUnavailableError) as info:
        manager.call_json("api_run_simulation", {})
    assert "verification" in info.value.message


# ======================================================================
# Vrai MATLAB (lance par matlab -batch ; sinon le test est saute)
# ======================================================================


@pytest.mark.matlab
@pytest.mark.parametrize("hysteresis,count,position", [(0, 1, 502), (3, 1, 550), (5, 1, 582)])
def test_real_matlab_reproduces_validated_handover_results(client_matlab, hysteresis, count, position):
    response = client_matlab.post("/api/simulations/run", json={"hysteresis": hysteresis})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["source"] == "matlab"
    assert body["algorithm"] == ("handover_rss" if hysteresis == 0 else "handover_hysteresis")
    assert body["handoverCount"] == count
    assert body["events"][0]["position"] == pytest.approx(position, abs=1e-6)
    assert (body["events"][0]["from"], body["events"][0]["to"]) == (1, 2)
    assert len(body["samples"]) == 501
    assert body["samples"][0]["position"] == 0 and body["samples"][-1]["position"] == 1000
    assert body["samples"][0]["serving"] == 1


@pytest.mark.matlab
def test_real_matlab_uses_defaults_from_parameters_m(client_matlab):
    body = client_matlab.post("/api/simulations/run", json={}).json()
    used = body["paramsUsed"]
    assert used["ueSpeed"] == 20 and used["txPower"] == 43 and used["frequencyGHz"] == 2
    assert used["pathLossExponent"] == 3.5 and used["referenceDistance"] == 1
    assert used["referencePathLoss"] == pytest.approx(38.4624, abs=1e-3)
    assert used["duration"] == 50 and used["timeStep"] == 0.1


@pytest.mark.matlab
def test_real_matlab_recomputes_time_vector_when_speed_changes(client_matlab):
    body = client_matlab.post("/api/simulations/run", json={"ueSpeed": 10, "hysteresis": 0}).json()
    assert body["paramsUsed"]["duration"] == 100
    assert len(body["samples"]) == 1001
    assert body["events"][0]["position"] == pytest.approx(501, abs=1.0)


@pytest.mark.matlab
@pytest.mark.parametrize("hysteresis,count", [(0, 25), (3, 1), (5, 1)])
def test_real_matlab_pingpong_noise_matches_validated_experiment(client_matlab, hysteresis, count):
    payload = {"hysteresis": hysteresis, "rssFluctuation": 1.5, "noiseSeed": 42}
    body = client_matlab.post("/api/simulations/run", json=payload).json()
    assert body["handoverCount"] == count
    assert body["noise"] == {"sigma": 1.5, "seed": 42, "applied": True}


@pytest.mark.matlab
def test_real_matlab_noise_is_reproducible(client_matlab):
    payload = {"hysteresis": 0, "rssFluctuation": 1.5, "noiseSeed": 7}
    first = client_matlab.post("/api/simulations/run", json=payload).json()
    second = client_matlab.post("/api/simulations/run", json=payload).json()
    assert first["samples"] == second["samples"]


@pytest.mark.matlab
def test_real_matlab_rejects_unreasonable_sampling_with_422(client_matlab):
    response = client_matlab.post("/api/simulations/run", json={"timeStep": 1e-7})
    assert response.status_code == 422
    assert response.json()["matlabIdentifier"] == "IHS:invalidParams"
