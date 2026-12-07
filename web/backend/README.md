# Intelligent Handover Simulator : backend FastAPI

```
React (Vite) ──HTTP/JSON──► FastAPI ──► MatlabManager ──► matlab.exe -batch ──► MATLAB ──► tes fonctions .m
  :5173                      :8000      (Python)           (un processus        (wrappers   config/ propagation/
                                                            par appel)           api_*.m)    mobility/ handover/
```

**MATLAB est le moteur de calcul.** Ce backend n'implémente aucun algorithme de simulation : il reçoit les
paramètres de React, lance MATLAB (`matlab.exe -batch`) qui exécute les fonctions existantes (`parameters`, `user_mobility`,
`calculate_both_rss`, `handover_rss`, `handover_hysteresis`), reconstruit les événements de handover à partir de
`serving_cell` et renvoie le tout en JSON.

- **Pas de MATLAB Engine for Python.** Aucun paquet MATLAB n'est installé côté Python : seul `matlab.exe` est lancé, comme depuis PowerShell.
  Cela évite l'importation d'extensions natives (`matlab.engine`) qui peut être bloquée par une stratégie Windows (Code Integrity / Application Control).
  Le backend ne désactive ni ne contourne aucune protection Windows.
- Si MATLAB est indisponible, l'API répond **HTTP 503** avec un message explicite. Elle ne bascule **jamais** sur un autre moteur.
- Le mode « Démo JS » du frontend reste séparé et doit rester clairement identifié côté interface.
- `main.m` n'est jamais exécuté (il ouvre des figures et réécrit `results/*.csv`). Les CSV de `results/` sont lus en lecture seule.
- Aucun fichier MATLAB existant n'est modifié.

## Comment fonctionne un appel

Pour chaque requête (`/api/simulations/run`, `/api/analysis`, `/api/validate`), `MatlabManager` :

1. crée un **dossier temporaire isolé** ;
2. y écrit `input.json` (les paramètres validés par FastAPI), `job.json` (fonction autorisée et dossiers MATLAB à ajouter au Path) et un script `ihs_batch.m` **constant** ;
3. lance `matlab.exe -batch "run('<dossier>/ihs_batch.m')" -logfile <dossier>/matlab.log` (liste d'arguments, **sans `shell=True`**, avec timeout) ;
4. le script ajoute au Path **uniquement** `config`, `propagation`, `mobility`, `handover` et `web/backend/matlab_api`, lit `input.json`, appelle `api_run_simulation` ou `api_analysis` (liste blanche) et écrit `output.json` ;
5. Python lit et **valide** `output.json` (JSON complet, `ok`, `result`), contrôle la cohérence des événements, puis **supprime** le dossier temporaire.

Aucun paramètre utilisateur n'est jamais écrit dans une expression MATLAB : ils ne transitent que par des fichiers JSON.
Les appels sont **sérialisés** par un verrou (`threading.Lock`) : un seul processus MATLAB à la fois.

> **Performance.** Chaque appel démarre MATLAB : comptez **plusieurs secondes** (souvent 5 à 20 s) par simulation ou analyse.
> C'est un choix de fiabilité (processus isolé, aucun état partagé). Le frontend rejoue ensuite la trace calculée en animation,
> donc ce délai ne se produit qu'au clic sur *Start* ou à l'ouverture d'une analyse.

---

## 1. Prérequis

| Élément | Version |
|---|---|
| Windows | 11 |
| MATLAB | R2026b, licence active, `matlab.exe -batch` fonctionnel dans PowerShell |
| Python | 3.10 à 3.14 (ta version 3.14.6 convient) |
| Projet MATLAB | dépôt `Intelligent-Handover-Simulator` |

Python n'est utilisé que pour FastAPI : `pydantic >= 2.12` (premier Pydantic compatible Python 3.14), `fastapi >= 0.120`, `uvicorn >= 0.38`
(fixés dans `requirements.txt`). **MATLAB Engine for Python n'est plus nécessaire** : si tu l'as installé, tu peux le laisser, il n'est pas utilisé.

## 2. Où placer le backend

```
Intelligent-Handover-Simulator/
├── config/  propagation/  mobility/  handover/  visualization/  tests/  results/  main.m
└── web/
    ├── frontend/
    └── backend/          <- ce dossier
```

Le backend retrouve automatiquement la racine du projet (deux niveaux au-dessus de `backend/`).

## 3. Test préalable de MATLAB Batch (sans Python)

Dans PowerShell :

```powershell
& "C:\Program Files\MATLAB\R2026b\bin\matlab.exe" -batch "disp(version)"
```

Doit afficher `26.2.0.3433840 (R2026b) Update 1` puis rendre la main. Si cette commande échoue, le backend ne pourra pas fonctionner : corrige d'abord MATLAB.

## 4. Installation

Ouvre PowerShell dans `web\backend`.

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass   # seulement si PowerShell bloque le script
.\run_backend.ps1 -Setup
```

Équivalent manuel :

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

> Si une dépendance ne s'installe pas sur Python 3.14, installe Python 3.13 **à côté** (installeur python.org, sans désinstaller le 3.14)
> puis `.\run_backend.ps1 -Setup -PythonVersion 3.13`. Vérifie les versions installées avec `py -0`.

### Configuration

```powershell
Copy-Item .env.example .env      # fait automatiquement par run_backend.ps1
notepad .env
```

| Variable | Rôle | Défaut |
|---|---|---|
| `MATLAB_ROOT` | dossier d'installation ; le backend lance `<MATLAB_ROOT>/bin/matlab.exe` | `matlab` du PATH, sinon `C:/Program Files/MATLAB/R2026b` |
| `MATLAB_PROJECT_DIR` | racine du projet MATLAB | détectée (`backend/../..`) |
| `MATLAB_AUTO_START` | vérifie MATLAB en arrière-plan au lancement de l'API | `true` |
| `MATLAB_BATCH_TIMEOUT` | durée maximale d'un lancement de MATLAB (s) ; au-delà, processus arrêté et HTTP 504 | `180` |
| `MATLAB_LOCK_TIMEOUT` | attente maximale d'un autre calcul en cours (s) avant HTTP 503 | `120` |
| `CORS_ORIGINS`, `CORS_ORIGIN_REGEX` | origines React autorisées (localhost, tout port) | Vite 5173 |

Utilise des `/` dans les chemins Windows (`C:/Program Files/MATLAB/R2026b`).

## 5. Test de connexion MATLAB (avant de lancer l'API)

```powershell
.\run_backend.ps1 -CheckMatlab               # vérifie matlab.exe, le Path et exécute une simulation H = 0 dB
.\run_backend.ps1 -CheckMatlab -Validate     # compare en plus aux CSV : 502/550/582 m et 25/1/1
```

Résultat attendu : toutes les fonctions en `OK`, puis `Simulation H = 0 dB : 1 handover(s), positions [502.0] m`,
puis `VALIDATION : REUSSIE`. Chaque lancement de MATLAB prend plusieurs secondes.

## 6. Lancer le backend

```powershell
.\run_backend.ps1                # http://127.0.0.1:8000
```

- Ne lance **pas** uvicorn avec `--workers` : les appels MATLAB sont sérialisés dans un seul processus Python.
- Au démarrage, MATLAB est vérifié en arrière-plan : `/api/health` indique `starting`, puis `ready` (réponse 200).
- `-Reload` existe mais relance la vérification de MATLAB à chaque modification de code : à éviter pour tester MATLAB.

## 7. Tester avec PowerShell et Swagger

Backend lancé, dans un **deuxième** PowerShell :

```powershell
# 1. État (503 tant que la vérification de MATLAB n'est pas terminée, puis 200)
Invoke-RestMethod http://127.0.0.1:8000/api/health | ConvertTo-Json -Depth 6

# 2. Simulation réelle, H = 3 dB : attendu handoverCount = 1, position 550
$run = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/simulations/run -ContentType "application/json" -Body '{"hysteresis": 3}'
$run.handoverCount; $run.events[0].position; $run.engine

# 3. Analyse comparative H = 0/3/5 : positions 502/550/582 et, avec bruit, 25/1/1
$an = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/analysis -ContentType "application/json" -Body '{}'
$an.configs | ForEach-Object { "{0} dB : clean={1} m, bruit={2} handovers" -f $_.hysteresis, $_.clean.metrics.firstHandoverPosition, $_.noisy.handoverCount }

# 4. Validation contre results/*.csv (passed doit valoir True)
(Invoke-RestMethod http://127.0.0.1:8000/api/validate).passed
```

Swagger : <http://127.0.0.1:8000/docs> (`GET /api/health`, `GET /api/reference`, `POST /api/simulations/run` avec `{"hysteresis": 3}`, `POST /api/analysis` avec `{}`, `GET /api/validate`).

## 8. Tests automatiques

```powershell
.\run_backend.ps1 -Test          # tests unitaires, SANS MATLAB (exécuteur de matlab -batch remplacé par un double de test)
.\run_backend.ps1 -TestMatlab    # tests avec le VRAI MATLAB lancé par matlab -batch (plusieurs minutes)
```

Équivalent : `pytest -m "not matlab"` et `pytest -m matlab`. Les tests marqués `matlab` sont **sautés automatiquement**, avec la raison affichée,
si MATLAB Batch est indisponible.

| Fichier | Contenu |
|---|---|
| `test_matlab_manager.py` | ligne de commande sans shell, script constant, aucune injection de paramètres, fichiers temporaires supprimés, liste blanche, JSON valide/invalide/incomplet, `ok:false`, sortie absente, erreur de lancement, timeout, verrou, statut ; exécuteur réel (sous-processus) ; **bout en bout avec un faux `matlab`** (POSIX) |
| `test_health.py` | `/api/health` (200 et 503), exécutable, Path MATLAB, fonctions manquantes, CORS |
| `test_simulation.py` | reconstruction des événements, cohérence, erreurs 422/500/503, **H = 0/3/5 réels** |
| `test_analysis.py` | contrat JSON de l'analyse, logique de `/api/validate`, **ping-pong réel 25/1/1** |
| `test_reference.py` | lecture des CSV, fichiers manquants ou mal formés |
| `test_config.py` | chemins, variables d'environnement, présence de tous les `.m` requis |

Les doubles de test (`tests/fakes.py`, `tests/fake_matlab.py`) ne sont **jamais** importés par l'application et ne produisent aucun résultat en mode MATLAB.

## 9. Endpoints et contrat JSON

| Méthode | URL | Rôle | MATLAB requis |
|---|---|---|---|
| GET | `/api/health` | état du backend et de MATLAB Batch (200 ou 503) | non |
| POST | `/api/simulations/run` | une simulation complète | oui (1 lancement de MATLAB) |
| POST | `/api/analysis` | H = 0 / 3 / 5 dB, sans puis avec bruit | oui (1 lancement de MATLAB) |
| GET | `/api/reference` | contenu de `results/*.csv` | non |
| GET | `/api/validate` | MATLAB actuel vs CSV de référence | oui (1 lancement de MATLAB) |

### Paramètres acceptés (tous optionnels)

Un champ omis prend la valeur de `config/parameters.m` : les défauts ne sont pas dupliqués en Python.
Les noms sont ceux de `DEFAULT_PARAMS` du frontend ; les champs inconnus (`speedFactor`, etc.) sont ignorés.

| Champ JSON | Champ MATLAB (`params`) | Remarque |
|---|---|---|
| `bs1Position`, `bs2Position` | `BS1_position`, `BS2_position` | m |
| `startPosition`, `endPosition` | `UE_start`, `UE_end` | m |
| `ueSpeed` | `UE_speed` | m/s |
| `timeStep` | `time_step` | s |
| `duration` | `duration` | s ; défaut : distance / vitesse |
| `txPower` | `transmit_power` | dBm |
| `frequencyGHz` | `frequency` | converti en Hz |
| `pathLossExponent` | `path_loss_exponent` | |
| `referenceDistance` | `reference_distance` | m |
| `hysteresis` | argument `H` | `0` appelle `handover_rss`, `> 0` appelle `handover_hysteresis` |
| `rssFluctuation` | écart-type du bruit (dB) | `0` = aucun bruit |
| `noiseSeed` | `rng(seed)` | défaut **42** |
| `pingPongSigma` | bruit de l'expérience ping-pong | défaut **1.5** dB (`/api/analysis`) |

`reference_path_loss`, `duration` et `time` sont recalculés par le wrapper avec les formules de `parameters.m`
(`c = 3e8`), puisque `parameters()` ne prend aucun argument.

### Réponse de `POST /api/simulations/run`

```json
{
  "source": "matlab",
  "algorithm": "handover_hysteresis",
  "samples": [{"time": 0, "position": 0, "rss1": 4.54, "rss2": -100.46,
               "distance1": 0, "distance2": 1000, "serving": 1}],
  "events": [{"id": "ho-1", "index": 1, "time": 27.5, "position": 550, "from": 1, "to": 2,
              "rss1": -91.38, "rss2": -88.32, "hysteresis": 3}],
  "handoverCount": 1,
  "metrics": {"handoverCount": 1, "positions": [550], "firstHandoverPosition": 550,
              "handoverDelay": 50, "pingPongCount": 0, "meanServingRss": -74.7, "minServingRss": -91.3},
  "noise": {"sigma": 0, "seed": 42, "applied": false},
  "paramsUsed": {"ueSpeed": 20, "txPower": 43, "referencePathLoss": 38.4624},
  "engine": {"matlabVersion": "26.2.0.3433840 (R2026b) Update 1", "matlabRelease": "2026b", "elapsedMs": 9800.0}
}
```

Cet exemple illustre le **format** (extrait d'une trace H = 3 dB, tronquée) ; en production, tous les nombres viennent de MATLAB.
Les noms (`samples`, `events`, `metrics`, `handoverCount`) sont ceux du modèle JS du frontend, avec en plus `distance1/2`, `algorithm`, `paramsUsed` et `engine` (informations sur l'exécution MATLAB ; `elapsedMs` inclut le démarrage du processus MATLAB, soit plusieurs secondes).

### Réponse de `POST /api/analysis`

Même structure que `analyzeLocal()` du frontend : `resolutionMeters`, `pingPongSigma`, `midpoint`, `diffCurve[]`,
`configs[]` (`hysteresis`, `clean{handoverCount, events, metrics}`, `noisy{handoverCount, events, metrics}`), avec en plus `source: "matlab"`,
`noiseSeed` et `engine`.

### Erreurs

```json
{"detail": "message lisible", "code": "matlab_unavailable", "hint": "conseil"}
```

| HTTP | `code` | Cause |
|---|---|---|
| 422 | (validation FastAPI) ou `invalid_parameters` | paramètre hors limites ; refus de MATLAB (`IHS:invalidParams`) |
| 503 | `matlab_unavailable` | `matlab.exe` introuvable ou non lançable, dossiers MATLAB introuvables, MATLAB en cours de vérification, sortie MATLAB absente |
| 503 | `matlab_busy` | un autre calcul MATLAB dure plus que `MATLAB_LOCK_TIMEOUT` |
| 504 | `matlab_timeout` | le processus MATLAB a dépassé `MATLAB_BATCH_TIMEOUT` et a été arrêté |
| 500 | `matlab_error` | erreur MATLAB inattendue |
| 500 | `inconsistent_matlab_result` | les événements reconstruits ne correspondent pas à `handover_positions` / `handover_count` de MATLAB |
| 404 | `reference_not_found` | CSV de `results/` introuvable |

## 10. Intégration avec le frontend (à faire dans la prochaine étape)

Le frontend n'a **pas** été modifié dans cette livraison. Le contrat est prêt ; voici ce qu'il restera à brancher :

1. **Deux modes séparés**, choisis explicitement par l'utilisateur (sélecteur MATLAB / Démo JS), sans repli automatique : si l'API répond 503, afficher l'erreur et proposer de passer en Démo JS.
2. **Live Simulation en mode MATLAB** : au clic sur *Start*, `POST /api/simulations/run`, puis React **rejoue** `samples` et `events` pas à pas (Start / Pause / Resume / Reset agissent sur la lecture). Changer H, la vitesse ou la puissance relance un calcul MATLAB.
3. **Analysis et Performance** : `POST /api/analysis` ; remplacer `MATLAB_REFERENCE` par `GET /api/reference`.
4. **Valeurs par défaut du bruit** : mettre `pingPongSigma = 1.5` et `noiseSeed = 42` dans le frontend (il utilise 2 et 2024 aujourd'hui) pour retrouver 25 / 1 / 1. Le bruit est généré par `rng(seed)` / `randn` de MATLAB ; le générateur du mode Démo JS est différent, ses séquences ne peuvent donc pas coïncider.
5. **Badges** distincts : « MATLAB · calculé » (réponse de l'API), « MATLAB · fichier CSV » (`/api/reference`), « Démo JS ».
6. Le proxy `vite.config.js` (`/api` vers `http://localhost:8000`) est déjà en place ; CORS autorise aussi Vite directement.

## 11. Problèmes fréquents

| Symptôme | Cause probable | Solution |
|---|---|---|
| `/api/health` : 503 « L'executable MATLAB est introuvable » | mauvais `MATLAB_ROOT` | corriger `.env` : `<MATLAB_ROOT>/bin/matlab.exe` doit exister |
| 503 « Impossible de lancer MATLAB ... WinError 4551 » | stratégie Windows (Code Integrity / Application Control) bloquant le lancement | tester `matlab -batch "disp(version)"` dans PowerShell ; faire autoriser `matlab.exe` par l'administrateur de la machine. Le backend ne contourne aucune protection |
| 503 « s'est terminé (code N) sans écrire de résultat » | licence, démarrage MATLAB impossible, chemin avec caractères spéciaux | lire la sortie MATLAB incluse dans le message ; lancer la commande à la main |
| 504 `matlab_timeout` | calcul plus long que `MATLAB_BATCH_TIMEOUT` ou MATLAB bloqué | augmenter `MATLAB_BATCH_TIMEOUT` ; le processus a été arrêté |
| 503 « Dossiers MATLAB introuvables » | mauvais `MATLAB_PROJECT_DIR` | corriger `.env` : doit contenir `config/`, `propagation/`… |
| 503 « Fonctions MATLAB introuvables » | `matlab_api/*.m` absents ou mal placés | vérifier `web/backend/matlab_api/` |
| Chaque requête prend plusieurs secondes | un processus MATLAB est lancé par appel | comportement attendu (voir « Performance ») |
| 503 `matlab_busy` | un autre calcul MATLAB dure trop longtemps | augmenter `MATLAB_LOCK_TIMEOUT` |
| 422 « Parametre ... invalide » | paramètre refusé | lire `detail` (limites listées dans `/docs`) |
| `/api/validate` : `passed: false` | MATLAB ne reproduit pas les CSV | **ne modifie pas les CSV** ; le rapport indique la vérification en échec |
| Nom d'utilisateur Windows avec accents | le dossier temporaire contient des caractères non ASCII | les chemins du backend passent par du JSON ASCII ; si MATLAB échoue quand même, définir la variable `TEMP` vers un dossier ASCII (ex. `C:\Temp`) |
| `.\run_backend.ps1` bloqué par PowerShell | politique d'exécution | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` |
| CORS : requête bloquée dans le navigateur | origine non autorisée | ajouter l'URL dans `CORS_ORIGINS` |

## 12. Notes de conception

- **Un processus MATLAB par appel**, sérialisé par un verrou : fiabilité et cohérence avant performance. Aucun état MATLAB n'est partagé entre deux requêtes.
- **Réponse en JSON par `jsonencode`** côté MATLAB, écrite dans un fichier puis validée : pas de conversion de types fragile ; les vecteurs à un seul élément sont normalisés côté Python.
- **Mot réservé** : la clé `function` est interdite dans `job.json` (réservée par MATLAB) ; elle s'appelle `operation`.
- **Contrôle croisé** : les événements reconstruits à partir de `serving_cell` doivent égaler `handover_positions` et `handover_count` de MATLAB, sinon HTTP 500.
- **Bruit** : `rng(seed)` puis `randn` sur `rss1`, puis sur `rss2`, dans cet ordre, comme `tests/test_pingpong.m` ; l'état du générateur est restauré après l'appel.
- **`TTT`** existe dans `parameters.m` mais n'est utilisé par aucune fonction de handover : il n'est donc pas exposé.
- **Arrêt de l'API** : il n'y a pas de processus persistant ; un calcul en cours à l'arrêt se termine de lui-même (MATLAB quitte après `-batch`).

## 13. Structure

```
backend/
├── app/
│   ├── main.py                    application FastAPI, CORS, gestion des erreurs
│   ├── check_matlab.py            test de MATLAB Batch en ligne de commande
│   ├── core/    config.py  errors.py  matlab_manager.py   (matlab -batch, fichiers temporaires, verrou)
│   ├── api/     deps.py  routes/{health,simulation,analysis,reference}.py
│   ├── schemas/ simulation.py  analysis.py
│   └── services/ simulation_service.py  analysis_service.py  reference_service.py
├── matlab_api/                    wrappers MATLAB (aucun fichier existant du projet modifié)
│   ├── api_run_simulation.m  api_analysis.m  api_simulate.m  api_decode_params.m  api_get_number.m
├── tests/                         dont fakes.py et fake_matlab.py (doubles de test)
├── requirements.txt  requirements-dev.txt  pytest.ini  .env.example  .gitignore  run_backend.ps1  README.md
```
