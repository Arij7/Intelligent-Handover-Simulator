"""Fixtures communes.

- Tests `unit`   : MATLAB n'est pas lance ; l'executeur de `matlab -batch` est remplace
  par FakeBatchRunner (tests/fakes.py).
- Tests `matlab` : vrai MATLAB lance par `matlab.exe -batch` ; saute automatiquement s'il est
  indisponible. Chaque appel demarre un processus MATLAB : comptez 10 a 30 s par appel.
  Lancer uniquement les tests unitaires : pytest -m "not matlab"
  Lancer uniquement les tests MATLAB    : pytest -m matlab
"""

import dataclasses

import pytest

from app.core.config import Settings, load_settings
from app.core.errors import MatlabUnavailableError
from app.core.matlab_manager import MatlabManager
from tests.fakes import FakeBatchRunner, make_raw_analysis, make_raw_run, ok_envelope


def pytest_collection_modifyitems(config, items):
    """Tout test non marque `matlab` est un test unitaire."""
    for item in items:
        if "matlab" not in item.keywords:
            item.add_marker(pytest.mark.unit)


@pytest.fixture(scope="session")
def settings(tmp_path_factory) -> Settings:
    """Reglages des tests unitaires : vrai projet MATLAB (chemins, CSV) mais faux executable."""
    root = tmp_path_factory.mktemp("fake_matlab_root")
    executable = root / "bin" / "matlab.exe"
    executable.parent.mkdir()
    executable.write_text("", encoding="ascii")  # existe, n'est jamais lance par les tests unitaires
    return dataclasses.replace(
        load_settings(),
        matlab_auto_start=False,
        matlab_root=str(root),
        matlab_executable=executable,
    )


@pytest.fixture(scope="session")
def real_settings() -> Settings:
    """Reglages pour les tests `matlab` : executable reel (MATLAB_ROOT / PATH / .env)."""
    return dataclasses.replace(load_settings(), matlab_auto_start=False)


# ----------------------------------------------------------------- doubles


@pytest.fixture
def fake_runner(settings) -> FakeBatchRunner:
    return FakeBatchRunner(
        settings,
        handlers={
            "api_run_simulation": lambda payload: ok_envelope(
                make_raw_run([251], hysteresis=payload.get("hysteresis", 3.0))
            ),
            "api_analysis": lambda payload: ok_envelope(
                make_raw_analysis(
                    clean_changes={0: [251], 3: [275], 5: [291]},
                    noisy_changes={0: list(range(10, 260, 10)), 3: [275], 5: [291]},
                )
            ),
        },
    )


@pytest.fixture
def fake_manager(settings, fake_runner):
    manager = MatlabManager(settings, runner=fake_runner)
    manager.start()
    yield manager
    manager.shutdown()


@pytest.fixture
def unavailable_manager(settings, tmp_path):
    """MATLAB indisponible : l'executable configure n'existe pas."""
    broken = dataclasses.replace(settings, matlab_executable=tmp_path / "absent" / "matlab.exe")
    return MatlabManager(broken)


# ------------------------------------------------------------ clients HTTP


@pytest.fixture
def make_client():
    def _make(manager):
        from fastapi.testclient import TestClient  # import tardif : fastapi + httpx

        from app.main import create_app

        return TestClient(create_app(settings=manager.settings, manager=manager))

    return _make


@pytest.fixture
def client_fake(make_client, fake_manager):
    return make_client(fake_manager)


@pytest.fixture
def client_unavailable(make_client, unavailable_manager):
    return make_client(unavailable_manager)


# -------------------------------------------------------------- vrai MATLAB


@pytest.fixture(scope="session")
def real_manager(real_settings):
    manager = MatlabManager(real_settings)
    try:
        manager.start()
    except MatlabUnavailableError as exc:
        pytest.skip(f"MATLAB Batch indisponible : {exc.message}")
    yield manager
    manager.shutdown()


@pytest.fixture
def client_matlab(make_client, real_manager):
    return make_client(real_manager)
