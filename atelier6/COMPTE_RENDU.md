# Compte rendu : Atelier 6, faire de LogiAI un package

**Nom :** EL ADRAOUI Abderrahmane  **Groupe :** G3

Au départ (branche `tp6`, `.venv` activé) : `python -m pytest` donne 54 passed.

## Étape 1 : constater le problème

Ce que j'avais prévu : un chemin la première fois, une erreur la deuxième.

```
> python -c "import logiai; print(logiai.__file__)"        (dans atelier6/)
C:\Users\eladr\Desktop\LogiAi\atelier6\logiai\__init__.py

> cd ..
> python -c "import logiai; print(logiai.__file__)"
C:\Users\eladr\Desktop\LogiAi\logiai\__init__.py
```

Surprise : pas d'erreur au début, mais c'est un piège. Le dossier parent est la racine de mon dépôt, qui contient encore le `logiai/` de l'Atelier 3. Python a donc importé **un autre** logiai, l'ancien, sans prévenir. Depuis un dossier qui n'a rien à voir (le Bureau), j'ai bien l'erreur attendue :

```
> cd C:\Users\eladr\Desktop
> python -c "import logiai; print(logiai.__file__)"
ModuleNotFoundError: No module named 'logiai'
```

Python trouve `logiai` seulement parce qu'il cherche dans le dossier courant.

> **Pour utiliser LogiAI, mon collègue doit** récupérer tout mon dossier, se placer dedans pour chaque commande, installer les dépendances à la main avec `requirements.txt` et avoir le modèle dans `models/`. Et s'il lance Python depuis un autre dossier, ça ne marche plus (ou pire, ça prend une autre version du code, comme ci-dessus).

## Étape 2 : pyproject.toml

J'ai repris la fiche. En vérifiant les imports de `logiai/`, j'ai trouvé `from dotenv import load_dotenv` dans `config.py`, donc j'ai ajouté `python-dotenv` aux dépendances.

```toml
[project]
name = "logiai"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = [
    "pandas>=2.0",
    "numpy",
    "scikit-learn>=1.3",
    "joblib",
    "python-dotenv",  # ajouté : config.py lit le fichier .env avec
]
```

Avec `tests/test_package.py` : `2 failed, 54 passed`. C'est normal, le package n'est pas encore installé.

## Étape 3 : installation en mode éditable

```
> pip install -e ".[api,dev]"
> pip show logiai
Name: logiai
Version: 0.1.0
> python -m pytest
FAILED tests/test_package.py::test_commande_declaree
1 failed, 55 passed
> cd C:\Users\eladr\Desktop
> python -c "import logiai; print(logiai.__file__)"
C:\Users\eladr\Desktop\LogiAi\atelier6\logiai\__init__.py
```

Maintenant l'import marche depuis n'importe où, et il pointe vers mon dossier de travail : c'est le principe du mode éditable.

## Étape 4 : la commande logiai-predict

La fonction qui prédit est la méthode `predict()` de la classe `Predictor` (dans `predict.py`). Elle renvoie un dictionnaire avec `probabilite_retard`. Mon `cli.py` :

```python
from logiai.config import ALERT_THRESHOLD, MODEL_PATH
from logiai.predict import Predictor
...
    # le modèle n'est pas dans le package, il faut qu'il soit dans LOGIAI_HOME/models
    if not MODEL_PATH.exists():
        print(f"Modèle introuvable : {MODEL_PATH}", file=sys.stderr)
        print("Définissez LOGIAI_HOME (dossier qui contient models/) ou lancez python -m logiai.train", file=sys.stderr)
        return 1

    proba = Predictor(MODEL_PATH).predict(livraison)["probabilite_retard"]

    texte = f"Probabilité de retard : {round(proba * 100)} %"
    if proba >= ALERT_THRESHOLD:
        texte += " (ALERTE)"
    print(texte)
    return 0
```

J'ai ajouté le test du modèle absent moi-même. Sans lui, le collègue de l'étape 5 aurait eu une longue trace d'erreur `FileNotFoundError` de joblib au lieu d'un message clair.

```
> logiai-predict livraison.json
Probabilité de retard : 73 % (ALERTE)
> python -m pytest
57 passed
```

### Question : pluie_mm = 500

| | Réponse |
|---|---|
| Commande `logiai-predict livraison_500mm.json` | `Probabilité de retard : 100 % (ALERTE)` |
| API `POST /v1/predict` (même fichier, bonne clé) | **422** : `pluie_mm` `Input should be less than or equal to 100` |

**Pourquoi ?** La validation est faite par le schéma Pydantic `Livraison` (`le=100`), et ce schéma n'est utilisé que par l'API. La commande lit le JSON et le donne directement au modèle, sans aucun contrôle. Le modèle (une régression logistique) ne sait pas qu'une valeur est absurde : il extrapole et répond 100 %. Une même livraison est donc refusée d'un côté et acceptée de l'autre. Pour corriger, il faudrait que la commande valide aussi avec `Livraison(**livraison)`, mais le schéma est dans `logiai.api`, qui dépend de pydantic, une dépendance optionnelle (`[api]`). Je l'ai laissé tel quel pour répondre à la question.

## Étape 5 : le wheel

### 5a. Ce qu'il y a dedans
```
> python -m zipfile -l dist/logiai-0.1.0-py3-none-any.whl
logiai/__init__.py
logiai/cli.py
logiai/config.py
logiai/dataset.py
logiai/predict.py
logiai/train.py
logiai/api/__init__.py
logiai/api/main.py
logiai/api/schemas.py
logiai/api/security.py
logiai-0.1.0.dist-info/METADATA
logiai-0.1.0.dist-info/WHEEL
logiai-0.1.0.dist-info/entry_points.txt
logiai-0.1.0.dist-info/top_level.txt
logiai-0.1.0.dist-info/RECORD
```
Il n'y a que le code : ni `models/`, ni `data/`, ni `tests/`, ni `.env`.

### 5b. La racine du projet
```python
ROOT = Path(os.environ.get("LOGIAI_HOME", Path.cwd()))
```
Avant, `ROOT` était calculé à partir de `__file__` (le dossier au-dessus du package). Une fois le package installé dans `site-packages`, ça donnerait `...\.venv\Lib\site-packages\` : le modèle n'y est évidemment pas. Après le changement : `pytest` donne toujours 57 passed, puis j'ai reconstruit le wheel.

### 5c. Je joue le collègue (venv vide dans `%TEMP%\essai`)

**Premier lancement**, sans `LOGIAI_HOME` :
```
Modèle introuvable : C:\Users\eladr\AppData\Local\Temp\essai\models\model.joblib
Définissez LOGIAI_HOME (dossier qui contient models/) ou lancez python -m logiai.train
```
C'est normal : le modèle n'est pas dans le wheel, et la commande le cherche dans le dossier courant (`essai`).

**Deuxième lancement**, avec `set LOGIAI_HOME=C:\Users\eladr\Desktop\LogiAi\atelier6` :
```
InconsistentVersionWarning: Trying to unpickle estimator StandardScaler from version 1.8.0 when using version 1.9.1 ...
(même avertissement pour OneHotEncoder, ColumnTransformer, LogisticRegression, Pipeline)
Probabilité de retard : 73 % (ALERTE)
```
La prédiction marche, mais avec un avertissement. Le wheel demande `scikit-learn>=1.3`, donc pip a installé la dernière version (1.9.1), alors que mon modèle a été entraîné avec la 1.8.0. Après `pip install -r requirements.txt` (qui fige `scikit-learn==1.8.0`), l'avertissement disparaît :
```
Probabilité de retard : 73 % (ALERTE)
```
C'est exactement la question 1 de l'ADR 005.

## Étape 6 : le package dans l'image Docker

```dockerfile
COPY pyproject.toml /tmp/build/
COPY logiai/ /tmp/build/logiai/
RUN pip install --no-cache-dir --no-deps /tmp/build && rm -rf /tmp/build
```
J'utilise `--no-deps` parce que les dépendances sont déjà installées juste avant avec `requirements.txt`, aux versions exactes. Sans cette option, pip pourrait en réinstaller d'autres en suivant les `>=` du pyproject.

```
> docker compose up -d --build
> docker compose ps
logiai-api   Up 7 seconds (healthy)
logiai-web   Up 1 second
> docker compose exec api python -c "import logiai; print(logiai.__file__)"
/usr/local/lib/python3.11/site-packages/logiai/__init__.py
> docker compose exec api ls /app
data
models
requirements.txt
```

- **Chemin de logiai dans le conteneur :** `/usr/local/lib/python3.11/site-packages/logiai/__init__.py`. C'est une vraie installation, il n'y a plus de dossier `logiai/` dans `/app`.
- Rien n'a changé pour l'utilisateur : sans clé, 401 ; avec la clé, 200 (port 8001) ; la page sur le port 8080 prédit toujours par Nginx (200, 73,2 %).
- Bonus : la commande est aussi disponible dans le conteneur. `docker compose exec api logiai-predict /tmp/l.json` (après un `docker cp`) affiche `Probabilité de retard : 73 % (ALERTE)`. Elle trouve le modèle grâce à `LOGIAI_HOME=/app`.

## Rendu

- ADR : `docs/adr/005-packaging.md`
- Étude de conception (section architecture) : `docs/etude-de-conception.md`
- `.gitignore` : j'ai ajouté `dist/`, `build/` et `*.egg-info/`, pour que `git status` ne les montre pas.

Lien de la pull request : https://github.com/eladraouiabderrahmane/LogiAi/pull/3
