# Étude de conception : LogiAI

## 1. Besoin
_À rédiger._

## 2. Données
_À rédiger._

## 3. Modèle et métriques
_À rédiger._

## 4. Critères d'acceptation
_À rédiger._

## 5. Cycle de vie
_À rédiger._

## 6. Architecture

```
+----------------------------------------------------------------------------+
| MACHINE DU DEVELOPPEUR                                                     |
|                                                                            |
| python -m logiai.dataset  -->  data/livraisons.csv                         |
| python -m logiai.train    -->  models/model.joblib + model_info.json       |
|                                                                            |
| package logiai (pyproject.toml, version 0.1.0)                             |
|   config.py   ROOT = LOGIAI_HOME, sinon le dossier courant                 |
|   predict.py  Predictor : charge le modele et predit                       |
|   cli.py      commande  logiai-predict livraison.json                      |
|   api/        FastAPI, cle X-API-Key                                       |
|                                                                            |
| python -m build  -->  dist/logiai-0.1.0-py3-none-any.whl                   |
+----------------------------------------------------------------------------+
                 |  pip install --no-deps /tmp/build (code + pyproject, dans l'image de l'API)
                 v
+----------------------------------------------------------------------------+
| DOCKER COMPOSE (une commande : docker compose up -d --build)               |
|                                                                            |
| conteneur web (nginx:alpine)        conteneur api (python:3.11-slim)       |
|   index.html (la page)     /api/      uvicorn logiai.api.main:app          |
|   default.conf (proxy)  ---------->   logiai installe dans site-packages   |
|                          api:8000     /app/models  <-- volume ./models     |
|                                       /app/data    <-- volume ./data       |
|                                       cles : .env via env_file             |
|   port 8080                           port 8001                            |
+----------------------------------------------------------------------------+
        ^                                    ^
        | http://localhost:8080              | http://localhost:8001/docs
  navigateur (dispatcher)              developpeur / curl
```

Le même package `logiai` sert à trois endroits :
- **l'API** dans le conteneur `api`, où il est installé avec `pip install --no-deps` dans l'image ;
- **la commande `logiai-predict`**, qui prédit sans serveur, juste à partir d'un fichier JSON ;
- **l'entraînement** (`python -m logiai.train`), qui produit le modèle.

Le modèle et les données ne sont pas dans le package. Ils sont dans `models/` et `data/`, et on les retrouve grâce à `LOGIAI_HOME` (`/app` dans le conteneur). Nginx ne fait que servir la page et relayer `/api/` : c'est FastAPI qui vérifie la clé et qui prédit.

## 7. Choix technologiques
_À rédiger._

## 8. Risques et éthique
_À rédiger._

## 9. Limites
_À rédiger._
