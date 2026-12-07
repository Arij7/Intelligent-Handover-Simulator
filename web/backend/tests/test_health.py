import dataclasses

import pytest

from app.core.errors import MatlabUnavailableError
from app.core.matlab_manager import MatlabManager
from tests.fakes import FakeBatchRunner


def test_application_starts_and_documents_all_endpoints(client_unavailable):
    response = client_unavailable.get("/openapi.json")
    assert response.status_code == 200
    paths = response.json()["paths"]
    for path in ("/api/health", "/api/simulations/run", "/api/analysis", "/api/reference", "/api/validate"):
        assert path in paths


def test_health_returns_503_with_explicit_body_when_matlab_unavailable(client_unavailable):
    response = client_unavailable.get("/api/health")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["backend"]["status"] == "ok"
    assert body["matlab"]["available"] is False
    assert body["matlab"]["state"] == "not_started"
    assert body["configuration"]["projectDir"]


@pytest.mark.parametrize(
    "method,url",
    [
        ("post", "/api/simulations/run"),
        ("post", "/api/analysis"),
        ("get", "/api/validate"),
    ],
)
def test_matlab_endpoints_return_503_when_matlab_unavailable(client_unavailable, method, url):
    response = getattr(client_unavailable, method)(url)
    assert response.status_code == 503
    body = response.json()
    assert body["code"] == "matlab_unavailable"
    assert "introuvable" in body["detail"]
    assert "MATLAB_ROOT" in body["hint"]

    health = client_unavailable.get("/api/health").json()
    assert health["matlab"]["state"] == "unavailable"
    assert health["matlab"]["error"] == body["detail"]


def test_health_ok_when_ready_reports_version_and_functions(client_fake, settings):
    response = client_fake.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["matlab"]["state"] == "ready"
    assert body["matlab"]["version"] == "99.9.0.0 (RFAKE)"
    functions = body["matlab"]["functions"]
    for name in ("parameters", "user_mobility", "calculate_both_rss", "handover_rss",
                 "handover_hysteresis", "api_run_simulation", "api_analysis"):
        assert functions[name]["available"] is True
        assert functions[name]["inExpectedDir"] is True
    assert body["configuration"]["projectDir"] == str(settings.project_dir)


def test_health_describes_matlab_batch_not_matlab_engine(client_fake, settings):
    body = client_fake.get("/api/health").json()
    assert body["matlab"]["mode"] == "matlab-batch"
    assert body["matlab"]["executable"] == str(settings.matlab_executable)
    assert body["matlab"]["executableExists"] is True
    configuration = body["configuration"]
    assert configuration["executionMode"] == "matlab-batch"
    assert configuration["matlabExecutable"] == str(settings.matlab_executable)
    assert configuration["matlabExecutableExists"] is True
    assert configuration["batchTimeoutSeconds"] == settings.matlab_batch_timeout
    assert all(item["exists"] for item in configuration["matlabPathDirs"])
    assert "engine" not in " ".join(configuration).lower()


def test_health_reports_missing_executable(client_unavailable):
    body = client_unavailable.get("/api/health").json()
    assert body["matlab"]["executableExists"] is False
    assert body["configuration"]["matlabExecutableExists"] is False


def test_only_required_directories_are_added_to_matlab_path(fake_manager, fake_runner, settings):
    probe = fake_runner.jobs[0]["job"]
    assert probe["operation"] == "probe"
    assert probe["paths"] == [str(d) for d in settings.matlab_path_dirs]
    for path in probe["paths"]:
        assert "node_modules" not in path
        assert "frontend" not in path
        assert ".git" not in path
    assert "genpath" not in fake_runner.jobs[0]["script"]


def test_missing_matlab_function_makes_manager_unavailable(settings):
    runner = FakeBatchRunner(settings, missing_functions=("handover_hysteresis",))
    manager = MatlabManager(settings, runner=runner)
    with pytest.raises(MatlabUnavailableError) as info:
        manager.start()
    assert "handover_hysteresis" in info.value.message
    assert manager.state == "unavailable"


def test_missing_project_directory_is_reported(settings, tmp_path):
    broken = dataclasses.replace(settings, project_dir=tmp_path / "inexistant")
    runner = FakeBatchRunner(broken)
    manager = MatlabManager(broken, runner=runner)
    with pytest.raises(MatlabUnavailableError) as info:
        manager.start()
    assert "introuvables" in info.value.message
    assert "MATLAB_PROJECT_DIR" in (info.value.hint or "")
    assert runner.jobs == []  # MATLAB n'est meme pas lance


def test_cors_preflight_allows_vite_origin(client_unavailable):
    response = client_unavailable.options(
        "/api/simulations/run",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"},
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_cors_preflight_rejects_unknown_origin(client_unavailable):
    response = client_unavailable.options(
        "/api/simulations/run",
        headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"},
    )
    assert response.status_code == 400


@pytest.mark.matlab
def test_real_matlab_health_lists_all_required_functions(client_matlab):
    response = client_matlab.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["matlab"]["state"] == "ready"
    assert body["matlab"]["version"]
    for name, info in body["matlab"]["functions"].items():
        assert info["available"], f"{name} introuvable : {info}"
        assert info["inExpectedDir"], f"{name} resolu hors du dossier attendu : {info}"
    assert body["matlab"]["warnings"] == []
