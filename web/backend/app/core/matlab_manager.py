"""Execution de MATLAB par `matlab.exe -batch` (sans MATLAB Engine for Python).

Principe : chaque appel lance un processus MATLAB isole qui execute un wrapper
(api_run_simulation ou api_analysis), puis se termine.

    Python  --(job.json, input.json)-->  matlab -batch "run('ihs_batch.m')"  --(output.json)-->  Python

- Aucun parametre utilisateur n'est ecrit dans une expression MATLAB : le script genere est
  constant ; les parametres et les chemins transitent par des fichiers JSON (ASCII, echappes).
- Le seul texte injecte dans la ligne de commande est le chemin du script temporaire,
  entre apostrophes MATLAB doublees si besoin ; `shell=True` n'est jamais utilise.
- Seules les fonctions de ALLOWED_FUNCTIONS peuvent etre appelees.
- Les appels sont serialises par un threading.Lock ; chaque appel a un timeout.
- Le repertoire temporaire est supprime a la fin de chaque appel.

Le module ne contient aucun algorithme de simulation.
"""

import json
import logging
import os
import re
import subprocess
import tempfile
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import REQUIRED_FUNCTIONS, Settings
from .errors import (
    MatlabBusyError,
    MatlabCallError,
    MatlabFunctionNotAllowedError,
    MatlabInvalidParamsError,
    MatlabTimeoutError,
    MatlabUnavailableError,
)

log = logging.getLogger("ihs.matlab")

EXECUTION_MODE = "matlab-batch"

# Fonctions MATLAB appelables depuis l'API (liste blanche).
ALLOWED_FUNCTIONS = frozenset({"api_run_simulation", "api_analysis"})
# Operation interne de verification (jamais exposee a l'API) : version et fonctions du Path.
PROBE = "probe"

_IDENTIFIER = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")

# Script execute par `matlab -batch`. Il est CONSTANT : il ne contient ni parametre ni chemin.
# Tout est lu dans job.json / input.json, situes dans le meme dossier temporaire.
BATCH_SCRIPT = """\
% ihs_batch.m - script genere par le backend FastAPI (ne pas editer).
% Il ne contient aucun parametre : tout est lu dans job.json et input.json (meme dossier).
% Code de sortie : 0 = resultat ecrit (meme si ok:false), 2 = ecriture impossible.
ihsHere    = fileparts(mfilename('fullpath'));
ihsOut     = fullfile(ihsHere, 'output.json');
ihsPart    = [ihsOut '.part'];
ihsAllowed = {'api_run_simulation', 'api_analysis'};
try
    ihsJob = jsondecode(fileread(fullfile(ihsHere, 'job.json')));
    addpath(ihsJob.paths{:});
    switch ihsJob.operation
        case 'probe'
            ihsNames = ihsJob.required;
            ihsFuncs = cell(1, numel(ihsNames));
            for ihsI = 1:numel(ihsNames)
                ihsFuncs{ihsI} = struct('name', ihsNames{ihsI}, 'path', which(ihsNames{ihsI}));
            end
            ihsResult = struct();
            ihsResult.version   = version;
            ihsResult.release   = version('-release');
            ihsResult.functions = ihsFuncs;
            ihsJson = jsonencode(struct('ok', true, 'result', ihsResult));
        case ihsAllowed
            ihsPayload = fileread(fullfile(ihsHere, 'input.json'));
            ihsJson    = feval(ihsJob.operation, ihsPayload);
        otherwise
            error('IHS:batch:functionNotAllowed', 'Fonction non autorisee : %s', ihsJob.operation);
    end
catch ME
    ihsJson = jsonencode(struct('ok', false, ...
        'error', struct('identifier', ME.identifier, 'message', ME.message)));
end
ihsFid = fopen(ihsPart, 'w');
if ihsFid < 0
    exit(2);
end
fwrite(ihsFid, unicode2native(ihsJson, 'UTF-8'), 'uint8');
fclose(ihsFid);
movefile(ihsPart, ihsOut, 'f');
exit(0);
"""

BLOCKED_HINT = (
    "Verifiez dans PowerShell que la commande suivante fonctionne : "
    "& \"<MATLAB_ROOT>\\bin\\matlab.exe\" -batch \"disp(version)\". "
    "Le backend ne contourne aucune strategie de securite Windows."
)

# --------------------------------------------------------------------- execution


@dataclass(frozen=True)
class BatchJob:
    """Tout ce qu'il faut pour lancer et recuperer un appel MATLAB."""

    argv: list[str]
    workdir: Path
    script_path: Path
    job_path: Path
    input_path: Path
    output_path: Path
    log_path: Path
    function: str


@dataclass
class BatchProcessResult:
    returncode: int
    stdout: str = ""
    stderr: str = ""


class BatchTimeoutError(Exception):
    """Levee par un executeur quand le processus depasse le timeout (il a ete arrete)."""


BatchRunner = Callable[[BatchJob, float], BatchProcessResult]


def _no_window_flag() -> int:
    return getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0


def _kill_process_tree(process: subprocess.Popen) -> None:
    """Arrete matlab.exe ET ses processus fils (le lanceur MATLAB peut en creer)."""
    if os.name == "nt":
        try:
            subprocess.run(
                ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=_no_window_flag(),
                check=False,
                timeout=30,
            )
        except (OSError, subprocess.SubprocessError):
            pass
    if process.poll() is None:
        process.kill()


def subprocess_runner(job: BatchJob, timeout: float) -> BatchProcessResult:
    """Executeur reel : lance job.argv sans shell et attend au plus `timeout` secondes."""
    process = subprocess.Popen(  # noqa: S603 - argv fixe, jamais de shell
        job.argv,
        cwd=str(job.workdir),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=_no_window_flag(),
        shell=False,
    )
    try:
        stdout, stderr = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        _kill_process_tree(process)
        try:
            process.communicate(timeout=10)
        except (subprocess.TimeoutExpired, OSError, ValueError):
            pass
        raise BatchTimeoutError(f"Delai de {timeout:g} s depasse") from None
    except BaseException:
        _kill_process_tree(process)
        raise
    return BatchProcessResult(process.returncode, stdout or "", stderr or "")


# --------------------------------------------------------------------- utilitaires


def matlab_quote(text: str) -> str:
    """Litteral MATLAB entre apostrophes (les apostrophes sont doublees)."""
    if any(ord(c) < 32 for c in text):
        raise MatlabUnavailableError("Caractere de controle interdit dans un chemin MATLAB.")
    return "'" + text.replace("'", "''") + "'"


def _same_dir(a: str | Path, b: str | Path) -> bool:
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def _tail(path: Path, limit: int = 1500) -> str:
    try:
        text = path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""
    return text[-limit:]


# --------------------------------------------------------------------- gestionnaire


class MatlabManager:
    """Cycle de vie (verification) et appels serialises de MATLAB en mode batch."""

    def __init__(self, settings: Settings, runner: BatchRunner | None = None):
        self._settings = settings
        self._runner: BatchRunner = runner or subprocess_runner
        self._engine_lock = threading.Lock()  # serialise tous les lancements de MATLAB
        self._state_lock = threading.Lock()  # protege uniquement les champs d'etat
        self._state = "not_started"  # not_started | starting | ready | unavailable
        self._error: str | None = None
        self._hint: str | None = None
        self._info: dict[str, Any] = {}
        self._started_at: str | None = None

    @property
    def settings(self) -> Settings:
        return self._settings

    # ------------------------------------------------------------------ etat

    @property
    def state(self) -> str:
        with self._state_lock:
            return self._state

    def _set_state(self, state: str, error: str | None = None, hint: str | None = None) -> None:
        with self._state_lock:
            self._state = state
            self._error = error
            self._hint = hint

    def status(self) -> dict[str, Any]:
        """Etat courant, sans jamais prendre le verrou d'execution (ne bloque pas)."""
        executable = self._settings.matlab_executable
        with self._state_lock:
            info = dict(self._info)
            return {
                "state": self._state,
                "available": self._state == "ready",
                "busy": self._engine_lock.locked() and self._state != "starting",
                "mode": EXECUTION_MODE,
                "executable": str(executable) if executable else None,
                "executableExists": bool(executable and executable.is_file()),
                "error": self._error,
                "hint": self._hint,
                "version": info.get("version"),
                "release": info.get("release"),
                "startedAt": self._started_at,
                "functions": info.get("functions", {}),
                "warnings": info.get("warnings", []),
            }

    # ------------------------------------------------------------- verification

    def start(self) -> None:
        """Verifie MATLAB : un lancement de `matlab -batch` (10 a 30 s) controle la version et le Path."""
        self._acquire()
        try:
            self._start_locked()
        finally:
            self._engine_lock.release()

    def start_safely(self) -> None:
        """Version pour thread d'arriere-plan : l'erreur est enregistree, jamais levee."""
        try:
            self.start()
        except MatlabUnavailableError as exc:
            log.warning("MATLAB indisponible : %s", exc.message)

    def _acquire(self) -> None:
        if not self._engine_lock.acquire(timeout=self._settings.matlab_lock_timeout):
            raise MatlabBusyError(
                "MATLAB est occupe par un autre calcul. Reessayez dans un instant.",
                hint="Augmentez MATLAB_LOCK_TIMEOUT dans .env si les calculs sont longs.",
            )

    def _check_prerequisites(self) -> Path:
        executable = self._settings.matlab_executable
        if executable is None:
            raise MatlabUnavailableError(
                "Aucun executable MATLAB configure.",
                hint="Definissez MATLAB_ROOT dans backend/.env (ex. C:/Program Files/MATLAB/R2026b).",
            )
        if not executable.is_file():
            raise MatlabUnavailableError(
                f"L'executable MATLAB est introuvable : {executable}",
                hint="Verifiez MATLAB_ROOT dans backend/.env : le fichier bin/matlab.exe doit exister.",
            )
        missing = [str(d) for d in self._settings.matlab_path_dirs if not d.is_dir()]
        if missing:
            raise MatlabUnavailableError(
                "Dossiers MATLAB introuvables : " + "; ".join(missing),
                hint="Verifiez MATLAB_PROJECT_DIR dans backend/.env : il doit pointer vers "
                "le dossier qui contient config/, propagation/, mobility/ et handover/.",
            )
        return executable

    def _info_from_probe(self, result: dict[str, Any]) -> dict[str, Any]:
        reported: dict[str, str] = {}
        for entry in result.get("functions") or []:
            if isinstance(entry, dict) and isinstance(entry.get("name"), str):
                reported[entry["name"]] = str(entry.get("path") or "")
        functions: dict[str, Any] = {}
        warnings: list[str] = []
        for name in REQUIRED_FUNCTIONS:
            located = reported.get(name, "")
            expected = self._settings.expected_dir(name)
            available = bool(located)
            in_expected = available and _same_dir(Path(located).parent, expected)
            if available and not in_expected:
                warnings.append(
                    f"{name} est resolu vers {located} au lieu de {expected} (fichier masque ?)"
                )
            functions[name] = {
                "available": available,
                "path": located or None,
                "expectedDir": str(expected),
                "inExpectedDir": in_expected,
            }
        return {
            "version": str(result.get("version") or "") or None,
            "release": str(result.get("release") or "") or None,
            "functions": functions,
            "warnings": warnings,
        }

    def _start_locked(self) -> None:
        self._set_state("starting")
        log.info("Verification de MATLAB (matlab -batch)...")
        try:
            self._check_prerequisites()
            result, _elapsed = self._execute(PROBE, None)
            info = self._info_from_probe(result)
        except MatlabUnavailableError as exc:
            self._set_state("unavailable", exc.message, exc.hint)
            raise
        except MatlabTimeoutError as exc:
            self._set_state("unavailable", exc.message, exc.hint)
            raise MatlabUnavailableError(exc.message, hint=exc.hint) from exc
        except MatlabCallError as exc:
            message = f"La verification de MATLAB a echoue : {exc.message}"
            self._set_state("unavailable", message, None)
            raise MatlabUnavailableError(message) from exc

        missing = [n for n, i in info["functions"].items() if not i["available"]]
        if missing:
            message = "Fonctions MATLAB introuvables apres configuration du Path : " + ", ".join(missing)
            hint = "Verifiez MATLAB_PROJECT_DIR et la presence de web/backend/matlab_api/*.m."
            self._set_state("unavailable", message, hint)
            raise MatlabUnavailableError(message, hint=hint)

        with self._state_lock:
            self._info = info
            self._started_at = datetime.now(timezone.utc).isoformat()
        self._set_state("ready")
        log.info("MATLAB pret : %s", info.get("version"))

    def shutdown(self) -> None:
        """Aucun processus persistant : remet simplement le gestionnaire a zero.

        Un calcul en cours n'est pas interrompu (il se termine seul : MATLAB quitte apres -batch).
        """
        if not self._engine_lock.acquire(timeout=5):
            log.warning("Arret : un calcul MATLAB est en cours ; il se terminera de lui-meme.")
            return
        try:
            self._set_state("not_started")
        finally:
            self._engine_lock.release()

    # ---------------------------------------------------------------- appels

    def call_json(self, function_name: str, payload: dict[str, Any]) -> tuple[dict[str, Any], float]:
        """Execute une fonction api_* dans un processus MATLAB et retourne (resultat, duree_ms).

        Leve MatlabFunctionNotAllowedError, MatlabUnavailableError (503), MatlabTimeoutError (504),
        MatlabInvalidParamsError (422) ou MatlabCallError (500).
        """
        if function_name not in ALLOWED_FUNCTIONS:
            raise MatlabFunctionNotAllowedError(
                f"Fonction MATLAB non autorisee : {function_name!r}",
                hint="Fonctions autorisees : " + ", ".join(sorted(ALLOWED_FUNCTIONS)),
            )
        if self.state == "starting":
            raise MatlabUnavailableError(
                "MATLAB est en cours de verification (10 a 30 secondes au premier lancement).",
                hint="Reessayez dans un instant ; GET /api/health indique l'etat de MATLAB.",
            )
        self._acquire()
        try:
            if self.state != "ready":
                self._start_locked()
            return self._execute(function_name, payload)
        finally:
            self._engine_lock.release()

    def _write_job_files(self, workdir: Path, function: str, payload: dict[str, Any] | None) -> BatchJob:
        script_path = workdir / "ihs_batch.m"
        job_path = workdir / "job.json"
        input_path = workdir / "input.json"
        output_path = workdir / "output.json"
        log_path = workdir / "matlab.log"

        if function != PROBE and function not in ALLOWED_FUNCTIONS:
            raise MatlabFunctionNotAllowedError(f"Fonction MATLAB non autorisee : {function!r}")
        if not _IDENTIFIER.match(function):
            raise MatlabFunctionNotAllowedError(f"Nom de fonction MATLAB invalide : {function!r}")

        # Attention : "function" est un mot reserve MATLAB (jsondecode le renommerait en xFunction).
        job: dict[str, Any] = {
            "operation": function,
            "paths": [str(d) for d in self._settings.matlab_path_dirs],
        }
        if function == PROBE:
            job["required"] = list(REQUIRED_FUNCTIONS)
        # json.dumps echappe les caracteres non ASCII et les antislashs : aucun probleme de chemin Windows.
        job_path.write_text(json.dumps(job, allow_nan=False), encoding="ascii")
        input_path.write_text(json.dumps(payload or {}, allow_nan=False), encoding="ascii")
        script_path.write_text(BATCH_SCRIPT, encoding="ascii", newline="\n")

        executable = self._settings.matlab_executable
        argv = [
            str(executable),
            "-batch",
            f"run({matlab_quote(str(script_path))})",
            "-logfile",
            str(log_path),
        ]
        return BatchJob(argv, workdir, script_path, job_path, input_path, output_path, log_path, function)

    def _execute(self, function: str, payload: dict[str, Any] | None) -> tuple[dict[str, Any], float]:
        """Un lancement de MATLAB : fichiers temporaires -> processus -> lecture et validation du JSON."""
        timeout = self._settings.matlab_batch_timeout
        with tempfile.TemporaryDirectory(prefix="ihs_matlab_", ignore_cleanup_errors=True) as tmp:
            job = self._write_job_files(Path(tmp), function, payload)
            started = time.perf_counter()
            try:
                process = self._runner(job, timeout)
            except BatchTimeoutError as exc:
                raise MatlabTimeoutError(
                    f"MATLAB n'a pas termine {function} en {timeout:g} s : le processus a ete arrete.",
                    hint="Augmentez MATLAB_BATCH_TIMEOUT dans .env si le calcul est legitimement long.",
                ) from exc
            except OSError as exc:
                message = f"Impossible de lancer MATLAB ({job.argv[0]}) : {exc}"
                self._set_state("unavailable", message, BLOCKED_HINT)
                raise MatlabUnavailableError(message, hint=BLOCKED_HINT) from exc
            except Exception as exc:  # noqa: BLE001 - toute defaillance de l'executeur
                message = f"Echec de l'execution de MATLAB ({type(exc).__name__}) : {exc}"
                self._set_state("unavailable", message, None)
                raise MatlabUnavailableError(message) from exc
            elapsed_ms = (time.perf_counter() - started) * 1000.0

            if not job.output_path.is_file():
                details = _tail(job.log_path) or (process.stderr or process.stdout or "").strip()[-1500:]
                message = (
                    f"MATLAB s'est termine (code {process.returncode}) sans ecrire de resultat "
                    f"pour {function}." + (f" Sortie MATLAB : {details}" if details else "")
                )
                hint = "Consultez la sortie MATLAB ci-dessus ; verifiez la licence et le lancement manuel de matlab -batch."
                self._set_state("unavailable", message, hint)
                raise MatlabUnavailableError(message, hint=hint)

            try:
                text = job.output_path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as exc:
                raise MatlabCallError(f"Lecture impossible du resultat de {function} : {exc}") from exc

        if process.returncode != 0:
            log.warning("MATLAB a rendu le code %s apres avoir ecrit un resultat (%s).", process.returncode, function)
        return self._decode_envelope(text, function), elapsed_ms

    @staticmethod
    def _decode_envelope(text: str, function: str) -> dict[str, Any]:
        try:
            envelope = json.loads(text)
        except (TypeError, ValueError) as exc:
            raise MatlabCallError(f"Resultat de {function} non JSON ou incomplet : {exc}") from exc
        if not isinstance(envelope, dict) or "ok" not in envelope:
            raise MatlabCallError(f"Resultat de {function} inattendu (objet JSON avec 'ok' attendu).")

        if not envelope.get("ok"):
            error = envelope.get("error") or {}
            identifier = str(error.get("identifier") or "")
            message = str(error.get("message") or "Erreur MATLAB sans message.")
            if identifier == "IHS:invalidParams":
                raise MatlabInvalidParamsError(message, identifier=identifier)
            raise MatlabCallError(message, identifier=identifier)

        result = envelope.get("result")
        if not isinstance(result, dict):
            raise MatlabCallError(f"Resultat de {function} sans champ 'result'.")
        return result
