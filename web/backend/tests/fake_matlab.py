"""Substitut de matlab.exe pour les tests de bout en bout (POSIX). N'execute AUCUN MATLAB.

Il imite le contrat fichier de `matlab -batch "run('<dossier>/ihs_batch.m')" -logfile <log>` :
il lit job.json et input.json dans le dossier du script et ecrit output.json.
Le comportement est choisi par la variable FAKE_MATLAB_MODE :
ok | crash | sleep | badjson | noresult | error

Ce fichier n'est jamais utilise par l'application.
"""

import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # dossier backend/


def main(argv: list[str]) -> int:
    command = argv[argv.index("-batch") + 1]
    match = re.fullmatch(r"run\('(.*)'\)", command)
    if not match:
        print("commande -batch inattendue : " + command, file=sys.stderr)
        return 9
    script = match.group(1).replace("''", "'")
    workdir = os.path.dirname(script)
    log = argv[argv.index("-logfile") + 1] if "-logfile" in argv else None

    def say(text: str) -> None:
        if log:
            with open(log, "a", encoding="utf-8") as handle:
                handle.write(text + "\n")

    mode = os.environ.get("FAKE_MATLAB_MODE", "ok")
    say(f"FAKE MATLAB mode={mode}")
    with open(os.path.join(workdir, "job.json"), encoding="ascii") as handle:
        job = json.load(handle)

    if mode == "crash":
        say("License checkout failed (simule)")
        return 3
    if mode == "sleep":
        time.sleep(60)

    if mode == "badjson":
        text = "{not json"
    elif mode == "noresult":
        text = json.dumps({"ok": True})
    elif mode == "error":
        text = json.dumps({"ok": False, "error": {"identifier": "IHS:invalidParams", "message": "refuse par le faux MATLAB"}})
    elif job["operation"] == "probe":
        functions = []
        for name in job["required"]:
            found = ""
            for directory in job["paths"]:
                candidate = os.path.join(directory, name + ".m")
                if os.path.isfile(candidate):
                    found = candidate
                    break
            functions.append({"name": name, "path": found})
        text = json.dumps({"ok": True, "result": {"version": "FAKE-MATLAB 1.0", "release": "RFAKE", "functions": functions}})
    else:
        from tests.fakes import make_raw_run

        with open(os.path.join(workdir, "input.json"), encoding="ascii") as handle:
            payload = json.load(handle)
        raw = make_raw_run([251], hysteresis=payload.get("hysteresis", 3.0))
        text = json.dumps({"ok": True, "result": raw})

    out = os.path.join(workdir, "output.json")
    with open(out + ".part", "w", encoding="utf-8") as handle:
        handle.write(text)
    os.replace(out + ".part", out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
