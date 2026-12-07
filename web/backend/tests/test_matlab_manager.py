"""Tests du gestionnaire MATLAB Batch (matlab.exe -batch).

Tests unitaires : l'executeur est remplace (FakeBatchRunner ou petites fonctions) ; MATLAB n'est pas lance.
Le test de bout en bout lance un VRAI sous-processus, mais c'est un faux `matlab` (tests/fake_matlab.py).
"""

import dataclasses
import json
import os
import stat
import sys
import tempfile
import time
from pathlib import Path
from unittest import mock

import pytest

from app.core.errors import (
    MatlabBusyError,
    MatlabCallError,
    MatlabFunctionNotAllowedError,
    MatlabInvalidParamsError,
    MatlabTimeoutError,
    MatlabUnavailableError,
)
from app.core.matlab_manager import (
    ALLOWED_FUNCTIONS,
    BATCH_SCRIPT,
    BatchJob,
    BatchProcessResult,
    BatchTimeoutError,
    MatlabManager,
    matlab_quote,
    subprocess_runner,
)
from tests.fakes import FakeBatchRunner, error_envelope, make_raw_run, ok_envelope


def _runner_writing(settings, text: str | None, *, returncode: int = 0, log: str | None = None):
    """Executeur de test : verification normale, puis ecrit `text` dans output.json (rien si None)."""

    def runner(job: BatchJob, timeout: float) -> BatchProcessResult:
        if job.function == "probe":
            meta = json.loads(job.job_path.read_text(encoding="ascii"))
            functions = [
                {"name": n, "path": str(settings.expected_dir(n) / f"{n}.m")} for n in meta["required"]
            ]
            job.output_path.write_text(
                ok_envelope({"version": "V", "release": "R", "functions": functions}), encoding="utf-8"
            )
            return BatchProcessResult(0)
        if log is not None:
            job.log_path.write_text(log, encoding="utf-8")
        if text is not None:
            job.output_path.write_text(text, encoding="utf-8")
        return BatchProcessResult(returncode)

    return runner


def _ready_manager(settings, runner) -> MatlabManager:
    manager = MatlabManager(settings, runner=runner)
    manager.start()
    return manager


# ======================================================================
# Ligne de commande, script et fichiers temporaires
# ======================================================================


def test_command_line_is_batch_run_without_shell(settings, fake_runner):
    manager = _ready_manager(settings, fake_runner)
    manager.call_json("api_run_simulation", {"hysteresis": 3})
    argv = fake_runner.jobs[-1]["argv"]
    assert argv[0] == str(settings.matlab_executable)
    assert argv[1] == "-batch"
    assert argv[2].startswith("run('") and argv[2].endswith("ihs_batch.m')")
    assert argv[3] == "-logfile"
    assert len(argv) == 5


def test_subprocess_is_launched_with_argument_list_and_never_with_shell(tmp_path):
    job = BatchJob(["matlab", "-batch", "x"], tmp_path, tmp_path, tmp_path, tmp_path, tmp_path, tmp_path, "probe")
    with mock.patch("app.core.matlab_manager.subprocess.Popen") as popen:
        popen.return_value.communicate.return_value = ("out", "err")
        popen.return_value.returncode = 0
        result = subprocess_runner(job, 5)
    args, kwargs = popen.call_args
    assert args[0] == ["matlab", "-batch", "x"]
    assert kwargs["shell"] is False
    assert kwargs["cwd"] == str(tmp_path)
    assert (result.returncode, result.stdout, result.stderr) == (0, "out", "err")


def test_user_parameters_are_never_injected_into_script_or_command(settings, fake_runner):
    hostile = {"hysteresis": 3, "evil": "'); system('calc'); %", "other": 'a"b\\c'}
    manager = _ready_manager(settings, fake_runner)
    manager.call_json("api_run_simulation", hostile)
    snapshot = fake_runner.jobs[-1]
    assert snapshot["script"] == BATCH_SCRIPT  # script constant : aucun parametre
    assert "evil" not in snapshot["script"] and "system(" not in snapshot["script"]
    assert all("evil" not in part and "system(" not in part for part in snapshot["argv"])
    assert json.loads(snapshot["input"]) == hostile  # transmis uniquement par le fichier JSON


def test_generated_script_is_constant_and_ascii():
    BATCH_SCRIPT.encode("ascii")
    assert "api_run_simulation" in BATCH_SCRIPT and "api_analysis" in BATCH_SCRIPT
    assert "main(" not in BATCH_SCRIPT and "genpath" not in BATCH_SCRIPT
    assert "exit(0)" in BATCH_SCRIPT


def test_matlab_quote_doubles_apostrophes_and_keeps_windows_backslashes():
    assert matlab_quote(r"C:\Users\O'Brien\Temp\ihs_batch.m") == r"'C:\Users\O''Brien\Temp\ihs_batch.m'"
    assert matlab_quote("a b") == "'a b'"
    with pytest.raises(MatlabUnavailableError):
        matlab_quote("bad\npath")


def test_paths_with_accents_and_quotes_go_through_ascii_json(settings, tmp_path):
    tricky = tmp_path / "Léa d'Été"
    custom = dataclasses.replace(settings, project_dir=tricky)
    manager = MatlabManager(custom, runner=FakeBatchRunner(custom))
    work = tmp_path / "work"
    work.mkdir()
    job = manager._write_job_files(work, "api_run_simulation", {"ueSpeed": 20})
    raw = job.job_path.read_bytes()
    raw.decode("ascii")  # aucun octet non ASCII : les accents sont echappes (\u00e9)
    assert json.loads(raw)["paths"][0] == str(tricky / "config")
    assert json.loads(raw)["paths"][-1] == str(custom.matlab_api_dir)


def test_temporary_files_are_removed_after_success_and_after_failure(settings, fake_runner):
    manager = _ready_manager(settings, fake_runner)
    manager.call_json("api_run_simulation", {})
    failing = _ready_manager(settings, _runner_writing(settings, "{not json"))
    with pytest.raises(MatlabCallError):
        failing.call_json("api_run_simulation", {})
    for snapshot in fake_runner.jobs:
        assert not Path(snapshot["workdir"]).exists()


def test_only_allowed_matlab_functions_can_be_called(settings, fake_runner):
    assert ALLOWED_FUNCTIONS == {"api_run_simulation", "api_analysis"}
    manager = _ready_manager(settings, fake_runner)
    launches = len(fake_runner.jobs)
    for name in ("parameters", "main", "api_simulate", "probe", "api_run_simulation; delete(x)", ""):
        with pytest.raises(MatlabFunctionNotAllowedError):
            manager.call_json(name, {})
    assert len(fake_runner.jobs) == launches  # MATLAB n'a jamais ete lance


# ======================================================================
# Resultats, erreurs MATLAB et defaillances du processus
# ======================================================================


def test_result_json_written_by_matlab_is_returned(settings):
    runner = _runner_writing(settings, ok_envelope({"handoverCount": 1, "x": [1, 2]}))
    manager = _ready_manager(settings, runner)
    result, elapsed_ms = manager.call_json("api_run_simulation", {})
    assert result == {"handoverCount": 1, "x": [1, 2]}
    assert elapsed_ms >= 0


def test_matlab_ok_false_becomes_call_error_with_identifier(settings):
    manager = _ready_manager(settings, _runner_writing(settings, error_envelope("MATLAB:undefinedFunction", "Fonction indefinie")))
    with pytest.raises(MatlabCallError) as info:
        manager.call_json("api_run_simulation", {})
    assert info.value.identifier == "MATLAB:undefinedFunction"
    assert "Fonction indefinie" in info.value.message
    assert not isinstance(info.value, MatlabInvalidParamsError)


def test_matlab_invalid_params_becomes_422_error(settings):
    manager = _ready_manager(settings, _runner_writing(settings, error_envelope("IHS:invalidParams", "ueSpeed doit etre positif")))
    with pytest.raises(MatlabInvalidParamsError) as info:
        manager.call_json("api_run_simulation", {})
    assert info.value.http_status == 422


@pytest.mark.parametrize("text", ["{not json", '{"ok": tr', "", "[]", '{"result": {}}', '{"ok": true}', '{"ok": true, "result": 5}'])
def test_invalid_or_incomplete_output_is_rejected(settings, text):
    manager = _ready_manager(settings, _runner_writing(settings, text))
    with pytest.raises(MatlabCallError):
        manager.call_json("api_run_simulation", {})
    assert manager.state == "ready"  # la sortie est invalide, pas MATLAB


def test_missing_output_file_is_reported_with_matlab_log(settings):
    runner = _runner_writing(settings, None, returncode=3, log="Error: License checkout failed.")
    manager = _ready_manager(settings, runner)
    with pytest.raises(MatlabUnavailableError) as info:
        manager.call_json("api_run_simulation", {})
    assert "sans ecrire de resultat" in info.value.message
    assert "code 3" in info.value.message
    assert "License checkout failed" in info.value.message
    assert manager.state == "unavailable"


def test_process_launch_error_is_reported_without_bypass_advice(settings):
    state = {"n": 0}
    good = _runner_writing(settings, ok_envelope({"ok": 1}))

    def runner(job, timeout):
        if job.function == "probe":
            return good(job, timeout)
        raise PermissionError("[WinError 4551] Une strategie de controle d'application a bloque ce fichier")

    manager = _ready_manager(settings, runner)
    with pytest.raises(MatlabUnavailableError) as info:
        manager.call_json("api_run_simulation", {})
    assert "WinError 4551" in info.value.message
    assert "ne contourne aucune strategie de securite" in info.value.hint
    assert manager.state == "unavailable"
    assert manager.status()["error"] == info.value.message


def test_timeout_stops_the_process_and_returns_504_error(settings):
    good = _runner_writing(settings, ok_envelope({"ok": 1}))

    def runner(job, timeout):
        if job.function == "probe":
            return good(job, timeout)
        raise BatchTimeoutError("delai depasse")

    manager = _ready_manager(settings, runner)
    with pytest.raises(MatlabTimeoutError) as info:
        manager.call_json("api_run_simulation", {})
    assert info.value.http_status == 504 and info.value.code == "matlab_timeout"
    assert "MATLAB_BATCH_TIMEOUT" in info.value.hint
    assert manager.state == "ready"  # MATLAB est sain, seul ce calcul etait trop long


def test_timeout_value_comes_from_settings(settings, fake_runner):
    custom = dataclasses.replace(settings, matlab_batch_timeout=42.0)
    runner = FakeBatchRunner(custom, handlers=fake_runner.handlers)
    manager = _ready_manager(custom, runner)
    manager.call_json("api_run_simulation", {})
    assert runner.jobs[-1]["timeout"] == 42.0


def test_unavailable_manager_is_reverified_before_the_next_call(settings, fake_runner):
    manager = _ready_manager(settings, fake_runner)
    manager._set_state("unavailable", "panne simulee")
    manager.call_json("api_run_simulation", {})
    assert manager.state == "ready"
    assert fake_runner.probe_count == 2


def test_missing_executable_or_root_gives_explicit_hint(settings, tmp_path):
    none = dataclasses.replace(settings, matlab_executable=None)
    with pytest.raises(MatlabUnavailableError) as info:
        MatlabManager(none).start()
    assert "MATLAB_ROOT" in info.value.hint
    wrong = dataclasses.replace(settings, matlab_executable=tmp_path / "bin" / "matlab.exe")
    with pytest.raises(MatlabUnavailableError) as info:
        MatlabManager(wrong).start()
    assert "introuvable" in info.value.message


# ======================================================================
# Statut et concurrence
# ======================================================================


def test_status_lifecycle(settings, fake_runner):
    manager = MatlabManager(settings, runner=fake_runner)
    assert manager.status()["state"] == "not_started" and manager.status()["available"] is False
    manager.start()
    status = manager.status()
    assert status["state"] == "ready" and status["available"] is True
    assert status["version"] == "99.9.0.0 (RFAKE)" and status["release"] == "RFAKE"
    assert status["mode"] == "matlab-batch"
    assert status["executable"] == str(settings.matlab_executable) and status["executableExists"] is True
    assert status["startedAt"]
    assert all(info["available"] for info in status["functions"].values())
    manager.shutdown()
    assert manager.status()["state"] == "not_started"


def test_shutdown_then_call_reverifies_matlab(settings, fake_runner):
    manager = _ready_manager(settings, fake_runner)
    manager.shutdown()
    manager.call_json("api_run_simulation", {})
    assert fake_runner.probe_count == 2


def test_status_reports_busy_while_matlab_runs(settings):
    seen = {}

    def slow(payload):
        seen["busy"] = manager.status()["busy"]
        return ok_envelope(make_raw_run([251]))

    runner = FakeBatchRunner(settings, handlers={"api_run_simulation": slow})
    manager = _ready_manager(settings, runner)
    assert manager.status()["busy"] is False
    manager.call_json("api_run_simulation", {})
    assert seen["busy"] is True


def test_concurrent_calls_never_run_two_matlab_processes_at_once(settings):
    import threading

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

    manager = _ready_manager(settings, FakeBatchRunner(settings, handlers={"api_run_simulation": handler}))
    threads = [threading.Thread(target=manager.call_json, args=("api_run_simulation", {})) for _ in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert active["max"] == 1


def test_lock_wait_timeout_returns_busy_error(settings):
    fast = dataclasses.replace(settings, matlab_lock_timeout=0.05)
    manager = _ready_manager(fast, FakeBatchRunner(fast, handlers={"api_run_simulation": lambda p: ok_envelope({})}))
    manager._engine_lock.acquire()
    try:
        with pytest.raises(MatlabBusyError):
            manager.call_json("api_run_simulation", {})
    finally:
        manager._engine_lock.release()


# ======================================================================
# Executeur reel (vrais sous-processus, avec l'interprete Python comme programme)
# ======================================================================


def _job(tmp_path: Path, argv: list[str]) -> BatchJob:
    return BatchJob(argv, tmp_path, tmp_path / "s.m", tmp_path / "j", tmp_path / "i", tmp_path / "o", tmp_path / "l", "probe")


def test_subprocess_runner_captures_output_and_exit_code(tmp_path):
    code = "import sys; print('bonjour'); print('oups', file=sys.stderr); sys.exit(3)"
    result = subprocess_runner(_job(tmp_path, [sys.executable, "-c", code]), 30)
    assert (result.returncode, result.stdout.strip(), result.stderr.strip()) == (3, "bonjour", "oups")


def test_subprocess_runner_stops_a_process_that_exceeds_the_timeout(tmp_path):
    started = time.perf_counter()
    with pytest.raises(BatchTimeoutError):
        subprocess_runner(_job(tmp_path, [sys.executable, "-c", "import time; time.sleep(60)"]), 0.5)
    assert time.perf_counter() - started < 20


def test_subprocess_runner_raises_oserror_when_program_cannot_start(tmp_path):
    with pytest.raises(OSError):
        subprocess_runner(_job(tmp_path, [str(tmp_path / "inexistant" / "matlab.exe")]), 5)


# ======================================================================
# Bout en bout avec un faux executable `matlab` (POSIX)
# ======================================================================


@pytest.fixture
def fake_matlab_settings(settings, tmp_path):
    if os.name == "nt":
        pytest.skip("faux executable matlab : test POSIX uniquement")
    script = Path(__file__).with_name("fake_matlab.py")
    executable = tmp_path / "bin" / "matlab"
    executable.parent.mkdir()
    executable.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{script}" "$@"\n', encoding="ascii")
    executable.chmod(executable.stat().st_mode | stat.S_IXUSR)
    return dataclasses.replace(settings, matlab_executable=executable, matlab_batch_timeout=60.0)


def _leftover_dirs() -> set[str]:
    return {name for name in os.listdir(tempfile.gettempdir()) if name.startswith("ihs_matlab_")}


@pytest.mark.skipif(os.name == "nt", reason="faux executable matlab : POSIX uniquement")
def test_end_to_end_with_fake_matlab_process(fake_matlab_settings):
    before = _leftover_dirs()
    manager = MatlabManager(fake_matlab_settings)  # executeur reel : vrai sous-processus
    manager.start()
    status = manager.status()
    assert status["state"] == "ready" and status["version"] == "FAKE-MATLAB 1.0"
    assert all(i["available"] and i["inExpectedDir"] for i in status["functions"].values())

    result, elapsed_ms = manager.call_json("api_run_simulation", {"hysteresis": 3})
    assert result["handoverCount"] == 1 and result["paramsUsed"]["hysteresis"] == 3
    assert elapsed_ms > 0
    assert _leftover_dirs() == before  # repertoires temporaires supprimes


@pytest.mark.skipif(os.name == "nt", reason="faux executable matlab : POSIX uniquement")
def test_end_to_end_failure_modes_with_fake_matlab_process(fake_matlab_settings, monkeypatch):
    manager = MatlabManager(fake_matlab_settings)
    manager.start()

    for mode in ("badjson", "noresult"):  # sortie invalide : MATLAB reste considere sain
        monkeypatch.setenv("FAKE_MATLAB_MODE", mode)
        with pytest.raises(MatlabCallError):
            manager.call_json("api_run_simulation", {})
        assert manager.state == "ready"

    monkeypatch.setenv("FAKE_MATLAB_MODE", "error")
    with pytest.raises(MatlabInvalidParamsError):
        manager.call_json("api_run_simulation", {})

    monkeypatch.setenv("FAKE_MATLAB_MODE", "crash")  # code 3, aucun fichier de sortie
    with pytest.raises(MatlabUnavailableError) as info:
        manager.call_json("api_run_simulation", {})
    assert "code 3" in info.value.message and "License checkout failed" in info.value.message
    assert manager.state == "unavailable"

    monkeypatch.setenv("FAKE_MATLAB_MODE", "badjson")  # la re-verification echoue aussi
    with pytest.raises(MatlabUnavailableError) as info:
        manager.call_json("api_run_simulation", {})
    assert "verification de MATLAB a echoue" in info.value.message

    monkeypatch.setenv("FAKE_MATLAB_MODE", "ok")  # retour a la normale, sans intervention
    result, _ = manager.call_json("api_run_simulation", {"hysteresis": 5})
    assert result["paramsUsed"]["hysteresis"] == 5 and manager.state == "ready"


@pytest.mark.skipif(os.name == "nt", reason="faux executable matlab : POSIX uniquement")
def test_end_to_end_timeout_kills_fake_matlab_process(fake_matlab_settings, monkeypatch):
    manager = MatlabManager(fake_matlab_settings)
    manager.start()
    quick = dataclasses.replace(fake_matlab_settings, matlab_batch_timeout=0.5)
    manager._settings = quick
    monkeypatch.setenv("FAKE_MATLAB_MODE", "sleep")
    started = time.perf_counter()
    with pytest.raises(MatlabTimeoutError):
        manager.call_json("api_run_simulation", {})
    assert time.perf_counter() - started < 20


# ======================================================================
# Vrai MATLAB (lance par matlab -batch ; sinon le test est saute)
# ======================================================================


@pytest.mark.matlab
def test_real_matlab_batch_executes_wrapper_and_cleans_temp_files(real_manager):
    before = _leftover_dirs()
    result, elapsed_ms = real_manager.call_json("api_run_simulation", {"hysteresis": 3})
    assert result["handoverCount"] == 1
    assert result["paramsUsed"]["hysteresis"] == 3
    assert elapsed_ms > 0
    assert _leftover_dirs() == before
