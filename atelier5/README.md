# LogiAI : Atelier 5, conteneuriser et déployer avec Docker

Suite de l'Atelier 4 : l'API (FastAPI) et la page web (Nginx) tournent chacune dans un conteneur, et une seule commande démarre l'ensemble.

    navigateur --> http://localhost:8080 (Nginx : page + /api/)  --réseau Docker-->  api:8000 (FastAPI + modèle)
                   http://localhost:8001 (accès direct à l'API : /docs, /health)

## Prérequis (une fois)

- Docker Desktop démarré (moteur Linux / WSL2).
- Un modèle entraîné dans `models/` : `python -m logiai.dataset` puis `python -m logiai.train`
  (environnement Python : `pip install -r requirements-dev.txt`).
- Vos clés : `copy .env.example .env` (macOS / Linux : `cp`), puis choisissez deux clés longues.

## Lancer

    docker compose up -d --build
    docker compose ps            # logiai-api doit être "healthy"

- Page : http://localhost:8080
- API : http://localhost:8001/docs et http://localhost:8001/health

## Arrêter

| Action | Commande |
|---|---|
| Arrêter sans supprimer | `docker compose stop` |
| Relancer | `docker compose start` |
| Supprimer conteneurs et réseau | `docker compose down` |
| Après modification du code | `docker compose up -d --build` |
| Après réentraînement du modèle | `docker compose restart api` (le modèle est monté en volume) |

## Tests

    pip install -r requirements-dev.txt
    python -m pytest

## Fichiers de l'atelier

- `.dockerignore`, `Dockerfile` : image de l'API (`.env` n'y entre jamais)
- `web/Dockerfile`, `nginx/default.conf` : page servie par Nginx, qui relaie `/api/` vers l'API
- `docker-compose.yml` : les deux services, le healthcheck et les volumes
- `docs/adr/004-docker.md` : modèle copié ou monté ? quels ports publier ?
- `COMPTE_RENDU.md` : le compte rendu
