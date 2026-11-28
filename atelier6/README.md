# LogiAI : Atelier 6, faire de LogiAI un package

Suite de l'Atelier 5. LogiAI devient un vrai package Python (`pyproject.toml`), avec une commande `logiai-predict`, un wheel qu'on peut livrer, et une image Docker qui installe le package au lieu de copier le dossier.

## Installer pour développer

    python -m venv .venv
    .venv\Scripts\activate.bat
    pip install -r requirements.txt          # versions exactes (scikit-learn==1.8.0)
    pip install -e ".[api,dev]"
    python -m logiai.dataset
    python -m logiai.train
    python -m pytest

## La commande

    logiai-predict livraison.json
    Probabilité de retard : 73 % (ALERTE)

Hors du dossier du projet, il faut dire où sont `models/` et `data/` : `set LOGIAI_HOME=C:\chemin\vers\atelier6`.

## Construire et livrer le wheel

    pip install build
    python -m build
    # dist/logiai-0.1.0-py3-none-any.whl : seulement le code, il faut livrer models/ à côté

## Docker (comme à l'Atelier 5)

    copy .env.example .env      # puis mettez vos clés
    docker compose up -d --build

- Page : http://localhost:8080
- API : http://localhost:8001/docs

## Documents

- `COMPTE_RENDU.md`
- `docs/adr/005-packaging.md`
- `docs/etude-de-conception.md` (section architecture)
