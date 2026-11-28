# ADR 004 : conteneuriser LogiAI avec Docker

**Contexte :** l'API et la page doivent démarrer avec une seule commande (`docker compose up -d --build`), sur une machine sans environnement Python, avec la page sur le port 8080 et l'API sur le 8001.

## Décision 1 : le modèle est-il copié dans l'image (COPY) ou monté en volume ?

- **Notre choix : les deux, avec des rôles différents.**
  - Le `Dockerfile` fait `COPY models/ ./models/` : l'image `logiai:1.0` est autonome. Lancée seule avec `docker run`, elle prédit tout de suite, puisqu'elle contient le code, les bibliothèques et le modèle avec lequel elle a été testée.
  - Le `docker-compose.yml` monte `./models:/app/models` (et `./data:/app/data`). Ce montage **masque** la copie de l'image : l'API lit le modèle présent sur le disque. Après `python -m logiai.train`, il suffit de `docker compose restart api`, sans reconstruire l'image (vérifié : la date de `model.joblib` change dans le conteneur dès la fin de l'entraînement).
- **Ce que l'autre option ferait perdre :**
  - **COPY seul :** chaque réentraînement imposerait de reconstruire l'image (`up --build`) puis de redémarrer. On perdrait la rapidité du cycle « réentraîner, tester ». En contrepartie, on gagnerait une image versionnée qui ne dépend d'aucun fichier extérieur.
  - **Volume seul (pas de COPY) :** l'image ne fonctionnerait plus sans le dossier `models/` de l'hôte. Un `docker run` sur une autre machine renverrait 503 « Modèle non chargé ». On perdrait la portabilité, qui est le but de l'atelier.
- **Précaution :** `model.joblib` doit être relu avec la version de scikit-learn qui l'a produit. Elle est donc figée dans `requirements.txt` (`scikit-learn==1.8.0`). Avec le volume, un modèle entraîné sous Windows est chargé par le Python du conteneur, et seule cette version figée garantit que les deux sont compatibles.

## Décision 2 : quels ports publier, 8080 seulement ou aussi 8001 ?

- **Notre choix : 8080 et 8001 en développement** (configuration du TP). Le port 8080 est l'entrée normale (Nginx : la page et `/api/`). Le 8001 donne un accès direct à l'API pour Swagger (`/docs`), `curl` et le débogage.
- **Ce que l'autre option ferait perdre ou gagner :**
  - **8001 publié :** un visiteur peut **contourner Nginx** et atteindre FastAPI directement, y compris `/docs` et `/openapi.json`, qui décrivent toute l'API. Tout ce qu'on ajouterait plus tard dans Nginx (limitation de débit, HTTPS, journalisation centralisée, filtrage) serait contourné. La clé protège toujours `/v1`, mais elle devient la seule barrière.
  - **8080 seul :** on perdrait l'accès direct pratique pour Swagger et les tests. On peut le retrouver en partie autrement. `http://localhost:8080/api/docs` affiche Swagger par Nginx, grâce à une règle qui relaie aussi `/openapi.json`. Mais son bouton « Try it out » appelle `/v1/...` sans le préfixe `/api` : pour l'utiliser, il faudrait lancer uvicorn avec `--root-path /api`. Sinon, `docker compose exec api ...` reste possible. Le service `api` reste joignable par `web` sur le réseau interne Docker.
- **En production :** ne publier que 8080 (supprimer le bloc `ports:` du service `api`), et mettre HTTPS devant Nginx.
