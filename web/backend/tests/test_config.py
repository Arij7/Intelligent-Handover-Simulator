from pathlib import Path

from app.core.config import REQUIRED_FUNCTIONS, load_settings, matlab_executable_name


def test_defaults_point_to_project_root_two_levels_above_backend():
    settings = load_settings({})
    assert settings.project_dir == settings.backend_dir.parents[1].resolve()
    assert settings.matlab_api_dir == settings.backend_dir / "matlab_api"
    assert settings.matlab_auto_start is True
    assert "http://localhost:5173" in settings.cors_origins


def test_environment_overrides():
    settings = load_settings(
        {
            "MATLAB_PROJECT_DIR": "C:/Projets/Intelligent-Handover-Simulator",
            "MATLAB_AUTO_START": "false",
            "MATLAB_LOCK_TIMEOUT": "30",
            "CORS_ORIGINS": "http://a.test, http://b.test",
        }
    )
    assert settings.matlab_auto_start is False
    assert settings.matlab_lock_timeout == 30.0
    assert settings.cors_origins == ("http://a.test", "http://b.test")
    assert settings.project_dir.name == "Intelligent-Handover-Simulator"


def test_matlab_path_contains_only_needed_directories():
    settings = load_settings({})
    names = [Path(d).name for d in settings.matlab_path_dirs]
    assert names == ["config", "propagation", "mobility", "handover", "matlab_api"]


def test_every_required_matlab_file_exists_on_disk(settings):
    for name in REQUIRED_FUNCTIONS:
        expected = settings.expected_dir(name) / f"{name}.m"
        assert expected.is_file(), f"Fichier MATLAB manquant : {expected}"


def test_matlab_executable_is_derived_from_matlab_root():
    settings = load_settings({"MATLAB_ROOT": "C:/Program Files/MATLAB/R2026b"})
    assert settings.matlab_root == "C:/Program Files/MATLAB/R2026b"
    assert settings.matlab_executable == Path("C:/Program Files/MATLAB/R2026b") / "bin" / matlab_executable_name()


def test_batch_timeout_and_defaults():
    assert load_settings({}).matlab_batch_timeout == 180.0
    assert load_settings({"MATLAB_BATCH_TIMEOUT": "45"}).matlab_batch_timeout == 45.0


def test_no_engine_option_remains_in_settings():
    assert not hasattr(load_settings({}), "matlab_start_options")
