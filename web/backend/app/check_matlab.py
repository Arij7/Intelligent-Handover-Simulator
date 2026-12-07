"""Verification en ligne de commande de MATLAB Batch (sans lancer FastAPI).

    python -m app.check_matlab              # lance matlab -batch, verifie le Path et execute une simulation
    python -m app.check_matlab --validate   # compare en plus aux CSV de reference
"""

import argparse
import json
import sys

from app.core.config import get_settings
from app.core.errors import IHSError
from app.core.matlab_manager import MatlabManager
from app.schemas.simulation import SimulationParams
from app.services import reference_service, simulation_service


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Test de connexion MATLAB (matlab.exe -batch)")
    parser.add_argument("--validate", action="store_true", help="comparer aux CSV de reference")
    args = parser.parse_args(argv)

    settings = get_settings()
    manager = MatlabManager(settings)
    print(f"Projet MATLAB : {settings.project_dir}")
    print(f"Executable MATLAB : {settings.matlab_executable}")
    print("Verification de MATLAB par matlab -batch (10 a 30 secondes par lancement)...")
    try:
        manager.start()
        status = manager.status()
        print(f"MATLAB pret : {status['version']} ({status['release']})")
        missing = [n for n, i in status["functions"].items() if not i["available"]]
        for name, info in status["functions"].items():
            print(f"  {'OK ' if info['available'] else 'KO '} {name:22s} {info['path']}")
        for warning in status["warnings"]:
            print(f"  ATTENTION : {warning}")
        if missing:
            return 1

        result = simulation_service.run_simulation(manager, SimulationParams(hysteresis=0))
        print(
            f"Simulation H = 0 dB : {result['handoverCount']} handover(s), positions "
            f"{result['metrics']['positions']} m, {len(result['samples'])} echantillons, "
            f"{result['engine']['elapsedMs']} ms"
        )

        if args.validate:
            report = reference_service.validate_against_matlab(manager, settings)
            for check in report["checks"]:
                print(f"  {'OK ' if check['passed'] else 'KO '} {check['name']} : "
                      f"attendu {check['expected']:g}, obtenu {check['actual']}")
            print("VALIDATION :", "REUSSIE" if report["passed"] else "ECHEC")
            return 0 if report["passed"] else 1
        return 0
    except IHSError as exc:
        print(f"ERREUR [{exc.code}] : {exc.message}", file=sys.stderr)
        if exc.hint:
            print(f"Conseil : {exc.hint}", file=sys.stderr)
        return 1
    finally:
        manager.shutdown()


if __name__ == "__main__":
    sys.exit(main())
